"""v12b (Dec 10 2026): GitHub fired only 1-2 of the 4 daily "Scrape jobs" schedules from Nov 26 (every run that started
succeeded; the rest never started). scrape.yml now tries hourly and gate.py lets a scheduled try through only when the
published feed is GATE_HOURS old; the watchdog doesn't count the turned-away tries as runs."""
import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import gate  # noqa: E402
import watchdog  # noqa: E402

NOW = datetime(2026, 12, 10, 19, 41, tzinfo=timezone.utc)


def status(hours_ago):
    return '{"ran_at": "%s"}' % (NOW - timedelta(hours=hours_ago)).isoformat()


class Gate(unittest.TestCase):
    def test_a_scheduled_try_runs_only_when_the_feed_is_old_enough(self):
        self.assertFalse(gate.due("schedule", status(1), NOW)[0], "published an hour ago: skip")
        self.assertTrue(gate.due("schedule", status(gate.GATE_HOURS + 0.1), NOW)[0])
        self.assertTrue(gate.due("schedule", status(18), NOW)[0], "Dec 10: 18 h old because the triggers never fired")

    def test_run_workflow_always_runs_and_a_missing_status_runs(self):
        self.assertTrue(gate.due("workflow_dispatch", status(0.1), NOW)[0])
        self.assertTrue(gate.due("schedule", "", NOW)[0])
        self.assertTrue(gate.due("schedule", '{"ran_at": "not a date"}', NOW)[0])

    def test_the_real_feed_status_reads(self):
        with open(os.path.join(HERE, "feed_status.json"), encoding="utf-8") as f:
            run, why = gate.due("schedule", f.read(), datetime.now(timezone.utc))
        self.assertIn("h old", why)

    def test_the_workflow_wires_the_gate_in(self):
        with open(os.path.join(HERE, ".github", "workflows", "scrape.yml"), encoding="utf-8") as f:
            wf = f.read()
        self.assertRegex(wf, r'cron: "41 0-2,11-23 \* \* \*"')
        self.assertRegex(wf, r"(?s)collect:.*?needs: gate\s+if: \$\{\{ needs\.gate\.outputs\.run == 'true' \}\}")
        self.assertRegex(wf, r"(?s)gate:.*?ref: main.*?run: python -I gate\.py")
        self.assertRegex(wf, r"(?s)publish:.*?needs\.collect\.result == 'success'", "a skipped collect never publishes")
        spec = re.search(r'cron: "41 ([0-9,-]+) \* \* \*"', wf).group(1)
        hours = sorted(h for part in spec.split(",") for a, b in [(part.split("-") + [part])[:2]] for h in range(int(a), int(b) + 1))
        self.assertEqual(hours, [0, 1, 2] + list(range(11, 24)), "hourly 6:41am-9:41pm New York (EST)")
        self.assertGreaterEqual(15 / gate.GATE_HOURS + 1, 4, "11:41 -> 02:41 UTC is 15 h: room for four publishes a day")


class WatchdogIgnoresTurnedAwayTries(unittest.TestCase):
    def run_(self, minutes, conclusion="success", n=1):
        t0 = NOW - timedelta(hours=n)
        return {"status": "completed", "conclusion": conclusion, "run_number": n, "created_at": t0.isoformat(),
                "run_started_at": t0.isoformat(), "updated_at": (t0 + timedelta(minutes=minutes)).isoformat()}

    def test_short_successes_are_gated_real_runs_and_failures_are_not(self):
        self.assertTrue(watchdog.gated(self.run_(0.5)))
        self.assertFalse(watchdog.gated(self.run_(36)), "a real run takes 15+ minutes")
        self.assertFalse(watchdog.gated(self.run_(1, "failure")), "a quick failure is a failure, not a skip")
        self.assertFalse(watchdog.gated({"status": "in_progress"}))

    def test_the_last_run_shown_is_a_real_one(self):
        runs = [self.run_(0.5, n=1), self.run_(0.6, n=2), self.run_(40, "failure", n=3), self.run_(35, n=4)]
        real = [r for r in runs if not watchdog.gated(r)]
        found = watchdog.check({"ran_at": NOW.isoformat(), "direct": {}}, real, NOW)
        self.assertIn("run-failed", {f["key"] for f in found}, "two turned-away tries don't hide the failed run behind them")


if __name__ == "__main__":
    unittest.main()
