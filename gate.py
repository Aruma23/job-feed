"""v12b (Dec 10 2026): whether a scheduled try of "Scrape jobs" should run.

GitHub fired only 1-2 of the 4 daily schedules from Nov 26 (run list: every run that started succeeded; the others never
started). scrape.yml now tries every hour in the day and this gate lets a scheduled try through only when the published feed
is GATE_HOURS old. "Run workflow" (workflow_dispatch) always runs. Unreadable or missing feed_status.json: run.
Writes run=true|false to $GITHUB_OUTPUT.   python -I gate.py
"""
import json
import os
import sys
from datetime import datetime, timezone

GATE_HOURS = 3.6        # four publishes a day across the 16 hourly tries (6:41am-9:41pm EST); a dropped try is made up next hour


def due(event, status_text, now):
    if event != "schedule":
        return True, f"{event or 'manual'}: always runs"
    try:
        ran = datetime.fromisoformat(json.loads(status_text)["ran_at"].replace("Z", "+00:00"))
    except Exception as e:
        return True, f"feed_status unreadable ({type(e).__name__}): run"
    if ran.tzinfo is None:
        ran = ran.replace(tzinfo=timezone.utc)
    age = (now - ran).total_seconds() / 3600
    return age >= GATE_HOURS, f"published feed is {age:.1f} h old (gate {GATE_HOURS} h)"


def main():
    try:
        with open("feed_status.json", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""
    run, why = due(os.environ.get("GITHUB_EVENT_NAME", ""), text, datetime.now(timezone.utc))
    print(("run: " if run else "skip: ") + why)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"run={'true' if run else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
