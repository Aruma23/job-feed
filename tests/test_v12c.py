"""v12c (Dec 10 2026): each real feed run books the next one (chain.yml), because GitHub drops most scheduled runs."""
import os
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chain_wait  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")


def read(name):
    with open(os.path.join(WF, name), encoding="utf-8") as f:
        return f.read()


def perms_of(j):
    lines = j.split("\n"); i = next(k for k, l in enumerate(lines) if l.strip() == "permissions:")
    out = []
    for l in lines[i + 1:]:
        m = re.match(r"^ {6}([a-z][\w-]*): (\S+)", l)
        if not m:
            break
        out.append((m.group(1), m.group(2)))
    return out


def job(text, name):
    m = re.search(r"(?ms)^  %s:\s*(#.*?)?\n(.*?)(?=^  [a-z_]+:\s*(#.*)?\n|\Z)" % re.escape(name), text)
    return m.group(2) if m else ""


class Wait(unittest.TestCase):
    now = datetime(2026, 12, 11, 1, 0, tzinfo=timezone.utc)

    def status(self, ran):
        return '{"ran_at": "%s"}' % ran.isoformat()

    def test_waits_until_chain_hours_after_the_published_feed(self):
        ran = self.now - timedelta(minutes=30)                      # booked at the end of a 30-minute run
        w, _ = chain_wait.wait_seconds(self.status(ran), self.now)
        self.assertEqual(w, int(chain_wait.CHAIN_HOURS * 3600 - 30 * 60))

    def test_never_longer_than_the_job_allows(self):
        w, _ = chain_wait.wait_seconds(self.status(self.now), self.now)
        self.assertEqual(w, chain_wait.MAX_WAIT)

    def test_a_stale_or_failed_feed_is_retried_later_not_at_once(self):
        w, _ = chain_wait.wait_seconds(self.status(self.now - timedelta(hours=9)), self.now)
        self.assertEqual(w, chain_wait.MIN_WAIT)

    def test_unreadable_status(self):
        for text in ("", "{", '{"ran_at": 5}', "{}"):
            self.assertEqual(chain_wait.wait_seconds(text, self.now)[0], chain_wait.MIN_WAIT)

    def test_z_and_naive_times(self):
        w1, _ = chain_wait.wait_seconds('{"ran_at": "2026-12-11T00:30:00Z"}', self.now)
        w2, _ = chain_wait.wait_seconds('{"ran_at": "2026-12-11T00:30:00"}', self.now)
        self.assertEqual(w1, w2)


class Workflows(unittest.TestCase):
    def test_chain_is_started_by_hand_or_by_the_feed_only(self):
        t = read("chain.yml")
        on = re.search(r"(?ms)^on:\s*\n(.*?)^\S", t).group(1)
        self.assertEqual(re.findall(r"(?m)^  ([a-z_]+):", on), ["workflow_dispatch"])

    def test_one_booking_at_a_time(self):
        t = read("chain.yml")
        self.assertRegex(t, r"(?ms)^concurrency:\s*\n\s+group: chain\s*\n\s+cancel-in-progress: true")

    def test_chain_asks_only_for_what_it_needs_and_fits_the_job_limit(self):
        t = read("chain.yml"); j = job(t, "book")
        self.assertEqual(sorted(perms_of(j)), [("actions", "write"), ("contents", "read")])
        mins = int(re.search(r"timeout-minutes: (\d+)", j).group(1))
        self.assertLessEqual(mins, 360)
        self.assertGreaterEqual(mins * 60, chain_wait.MAX_WAIT + 10 * 60)
        self.assertIn("gh workflow run scrape.yml", j)
        self.assertIn('select(.status != "completed")', j)              # never starts a second run beside a running one

    def test_scrape_books_after_every_real_try_and_never_after_a_turned_away_one(self):
        t = read("scrape.yml"); j = job(t, "book")
        self.assertTrue(j, "scrape.yml has no book job")
        self.assertRegex(j, r"needs: \[gate, publish\]")
        self.assertIn("always() && needs.gate.outputs.run == 'true'", j)
        self.assertEqual(perms_of(j), [("actions", "write")])
        self.assertIn("gh workflow run chain.yml", j)

    def test_the_hourly_schedule_stays_as_the_fallback(self):
        self.assertRegex(read("scrape.yml"), r'cron: "41 0-2,11-23 \* \* \*"')


if __name__ == "__main__":
    unittest.main()
