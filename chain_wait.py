"""v12c (Dec 10 2026): how long chain.yml waits before it starts the next "Scrape jobs" run.

GitHub drops most of this repo's scheduled runs: from Nov 26 it fired 1-2 of the 4 daily schedules, and on Dec 10 evening none
of the 4 hourly tries (20:41-23:41 UTC) started while the 6-hourly watchdog ran 3-5 hours late. So each real feed run books the
next one itself: its last job starts chain.yml, which waits CHAIN_HOURS from the published feed's ran_at, then starts
"Scrape jobs". The wait never goes under MIN_WAIT (a failed or stale feed is retried, but not in a tight loop) nor over
MAX_WAIT (the job must end inside GitHub's limits). Unreadable or missing feed_status.json: MIN_WAIT.
Writes wait=<seconds> to $GITHUB_OUTPUT.   python -I chain_wait.py
"""
import json
import os
import sys
from datetime import datetime, timezone

CHAIN_HOURS = 5.0        # about 4-5 feed runs a day, around the clock
MIN_WAIT = 90 * 60       # after a failed run (ran_at unchanged) the retry comes 90 minutes later, not at once
MAX_WAIT = 285 * 60      # chain.yml's job allows 300 minutes


def wait_seconds(status_text, now):
    try:
        ran = datetime.fromisoformat(json.loads(status_text)["ran_at"].replace("Z", "+00:00"))
    except Exception as e:
        return MIN_WAIT, f"feed_status unreadable ({type(e).__name__}): retry in {MIN_WAIT // 60} min"
    if ran.tzinfo is None:
        ran = ran.replace(tzinfo=timezone.utc)
    left = (ran.timestamp() + CHAIN_HOURS * 3600) - now.timestamp()
    wait = int(max(MIN_WAIT, min(MAX_WAIT, left)))
    return wait, f"feed published {ran.isoformat()}; next run due in {left / 60:.0f} min; waiting {wait // 60} min"


def main():
    try:
        with open("feed_status.json", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""
    wait, why = wait_seconds(text, datetime.now(timezone.utc))
    print(why)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"wait={wait}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
