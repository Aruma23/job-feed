"""Feed v12 (Dec 10 2026): Workday recovery. From Dec 2 the daily Workday read fell from ~335 boards to 17-23 a run while
adapter_health said "ok", and good-fit Workday rows fell 109 -> 27. Each test below fails on the v11 code."""
import os
import sys
import time
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import ats  # noqa: E402
import discover as D  # noqa: E402


def http_error(code, retry_after=None):
    def opener(req, timeout=None):
        opener.calls += 1
        raise urllib.error.HTTPError(req.full_url, code, "slow down", {"Retry-After": retry_after} if retry_after else {}, None)
    opener.calls = 0
    return opener


class Breaker(unittest.TestCase):
    def setUp(self):
        ats.reset_run()

    def tearDown(self):
        ats.reset_run()

    def test_a_throttling_workday_host_is_left_alone_for_the_rest_of_the_run(self):
        op = http_error(429, "30")
        with mock.patch.object(ats.time, "sleep"):
            with self.assertRaises(ats.Throttled):
                ats.http("https://acme1.wd1.myworkdayjobs.com/wday/cxs/acme1/Site/jobs", data={"q": 1}, opener=op)
            self.assertEqual(op.calls, ats.BREAKER_LIMIT, "stops after BREAKER_LIMIT throttled answers, not 3 tries + waits")
            with self.assertRaises(ats.Throttled):
                ats.http("https://acme1.wd1.myworkdayjobs.com/wday/cxs/acme1/Site/jobs", data={"q": 2}, opener=op)
        self.assertEqual(op.calls, ats.BREAKER_LIMIT, "a left-alone host is not asked again this run")
        self.assertIn("acme1.wd1.myworkdayjobs.com", ats.BROKEN)

    def test_other_hosts_keep_the_old_retry_rule(self):
        op = http_error(429, "1")
        with mock.patch.object(ats.time, "sleep"):
            with self.assertRaises(ats.HttpError) as e:
                ats.http("https://boards-api.greenhouse.io/v1/boards/zz-v12/jobs", opener=op)
        self.assertNotIsInstance(e.exception, ats.Throttled)
        self.assertEqual(op.calls, 3)
        self.assertEqual(ats.BROKEN, set())

    def test_a_new_run_starts_with_no_host_left_alone(self):
        ats.BROKEN.add("x.wd1.myworkdayjobs.com")
        ats.DEADLINE = time.time() - 1
        ats.reset_run()
        self.assertEqual((ats.BROKEN, ats.DEADLINE), (set(), 0.0))

    def test_no_retry_sleeps_past_the_sweep_deadline(self):
        op = http_error(500)
        ats.DEADLINE = time.time() + 0.5
        with mock.patch.object(ats.time, "sleep") as sl:
            with self.assertRaises(ats.HttpError):
                ats.http("https://boards-api.greenhouse.io/v1/boards/zz-v12b/jobs", opener=op)
        self.assertEqual(op.calls, 1, "the backoff (1.5-2.5 s) would end past the deadline: no retry")
        self.assertFalse([c for c in sl.call_args_list if c.args and c.args[0] >= 1])


def posting(i):
    return {"externalPath": f"/job/New-York/FP-A-Analyst_R{i}", "title": "FP&A Analyst", "locationsText": "New York, NY", "postedOn": "Posted Today"}


class WorkdayRead(unittest.TestCase):
    def setUp(self):
        ats.reset_run()

    def tearDown(self):
        ats.reset_run()

    def fake(self, fail_on=None, exc=None):
        calls = []

        def get(url, data=None, **kw):
            calls.append((url, (data or {}).get("searchText")))
            if data is not None and fail_on is not None and len([c for c in calls if c[1] is not None]) == fail_on:
                raise exc
            if data is None:
                return {"jobPostingInfo": {"jobDescription": "<p>Own the monthly forecast.</p>"}}
            n = len(calls)
            return {"total": 1, "jobPostings": [posting(n)]}
        return get, calls

    def test_throttling_stops_the_whole_board_and_keeps_what_was_read(self):
        get, calls = self.fake(fail_on=2, exc=ats.Throttled("acme.wd1.myworkdayjobs.com"))
        out = ats.workday("acme|wd1|Site", lambda j: True, get)
        self.assertEqual(len(out), 1)
        self.assertEqual(out.cut, "throttled")
        self.assertEqual(out.searches, [1, len(ats.WORKDAY_SEARCHES)])
        self.assertEqual(len([c for c in calls if c[1] is not None]), 2, "was 6: every search hit the same throttled host")

    def test_a_429_after_retries_also_stops_the_board(self):
        get, calls = self.fake(fail_on=2, exc=ats.HttpError(429, "u"))
        out = ats.workday("acme|wd1|Site", lambda j: True, get)
        self.assertEqual((out.cut, len([c for c in calls if c[1] is not None])), ("throttled", 2))

    def test_throttled_before_anything_is_read_is_not_a_read(self):
        get, _ = self.fake(fail_on=1, exc=ats.Throttled("h"))
        with self.assertRaises(ats.Throttled):
            ats.workday("acme|wd1|Site", lambda j: True, get)

    def test_no_new_search_starts_past_the_deadline(self):
        get, calls = self.fake()
        ats.DEADLINE = time.time() - 1
        out = ats.workday("acme|wd1|Site", lambda j: True, get)
        self.assertEqual((len(calls), out.cut), (0, "out of time"))

    def test_a_full_read_says_so_and_counts_each_search(self):
        get, _ = self.fake()
        out = ats.workday("acme|wd1|Site", lambda j: True, get)
        self.assertEqual((out.cut, out.searches), ("", [6, 6]))
        self.assertEqual(sorted(out.qstats), sorted(ats.WORKDAY_SEARCHES))
        self.assertTrue(all(v == [1, 1] for v in out.qstats.values()))


class SweepCounts(unittest.TestCase):
    def test_throttled_and_partial_boards_stay_due_and_are_not_failures(self):
        boards = {"workday:t|wd1|S": {"added": "2026-11-01", "company": "T", "ok": "2026-12-01"},
                  "workday:p|wd1|S": {"added": "2026-11-01", "company": "P", "ok": "2026-12-01"},
                  "workday:f|wd1|S": {"added": "2026-11-01", "company": "F", "ok": "2026-12-01"}}
        db = {"boards": boards, "run": 0}
        keep = ats.fetch_board

        def fetch(b, want, get=None):
            if b.startswith("workday:t"):
                raise ats.Throttled("t.wd1.myworkdayjobs.com")
            out = ats.Jobs([])
            out.complete = False
            out.cut = "throttled" if b.startswith("workday:p") else ""
            out.qstats = {"FP&A": [2, 1]}
            return out
        ats.fetch_board = fetch
        try:
            stats = {}
            D.sweep(db, "2026-12-10", stats, get=None, seconds=5)
        finally:
            ats.fetch_board = keep
        h = stats["adapter_health"]["workday"]
        self.assertEqual((h["read"], h["throttled"], h["partial"]), (2, 1, 1))
        self.assertEqual(boards["workday:t|wd1|S"].get("fails", 0), 0, "throttled is not the board's failure")
        self.assertEqual(boards["workday:t|wd1|S"]["ok"], "2026-12-01")
        self.assertEqual(boards["workday:p|wd1|S"]["ok"], "2026-12-01", "a partial read keeps the board due")
        self.assertEqual(boards["workday:p|wd1|S"]["part"], "2026-12-10")
        self.assertEqual(boards["workday:f|wd1|S"]["ok"], "2026-12-10")
        self.assertEqual(stats["workday_searches"]["FP&A"], {"requests": 4, "kept": 2})
        self.assertEqual(ats.DEADLINE, 0.0, "the deadline doesn't outlive the sweep")


class StarvedHealth(unittest.TestCase):
    def db(self, prov, n, days_old):
        return {"boards": {f"{prov}:b{i}": {"nyc": 3, "ok": f"2026-12-{10 - days_old:02d}"} for i in range(n)}}

    def per(self, **kw):
        h = {"due": 0, "read": 0, "failed": 0, "drops": 0, "repeated": 0, "kept": 0, "no_desc": 0, "no_loc": 0, "no_link": 0,
             "skipped": 0, "new": 0, "late": 0, "throttled": 0, "partial": 0}
        h.update(kw)
        return h

    def test_the_dec_10_workday_numbers_are_degraded_and_red(self):
        import watchdog
        db = self.db("workday", 40, 9)
        health, bad = D.adapter_health(db, "2026-12-10", {"workday": self.per(due=23, read=23, late=367, throttled_requests=33)})
        w = health["workday"]
        self.assertEqual(w["state"], "degraded", "was ok: only a system reading zero boards was flagged")
        self.assertIn("read 23 of 390 boards due (6%)", w["why"])
        self.assertIn("40 of 40 NYC-listing boards 4+ days old", w["why"])
        self.assertEqual(w["coverage"], 0.06)
        from datetime import datetime, timezone
        status = {"ran_at": "2026-12-10T01:43:20+00:00", "direct": {"adapter_health": health}}
        found = watchdog.check(status, [], datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc))
        ids = {f["key"]: f["level"] for f in found}
        self.assertEqual(ids.get("system-starved-workday"), "red", "was amber noise at best: named, red, in the inbox")

    def test_a_rotating_system_that_stays_fresh_is_not_degraded(self):
        db = self.db("ashby", 40, 1)
        health, _ = D.adapter_health(db, "2026-12-10", {"ashby": self.per(due=729, read=723, late=1099)})
        self.assertEqual(health["ashby"]["state"], "ok", "Ashby's tail rotates every 1-3 days on purpose")

    def test_a_daily_system_reading_most_of_its_boards_is_ok(self):
        db = self.db("workday", 40, 9)
        health, _ = D.adapter_health(db, "2026-12-10", {"workday": self.per(due=300, read=300, late=20)})
        self.assertEqual(health["workday"]["state"], "ok")


class KeepUnreadBoardJobs(unittest.TestCase):
    def test_absence_is_only_observed_by_a_read_after_the_job_was_seen(self):
        import scrape
        db = {"boards": {"workday:a|wd1|S": {"ok": "2026-11-30"}, "workday:b|wd1|S": {"ok": "2026-12-08"}}}
        row = {"last_seen": "2026-12-02"}
        self.assertEqual(scrape.unread_since(db, "workday:a|wd1|S", row), "2026-11-30", "not read since it was seen: keep")
        self.assertEqual(scrape.unread_since(db, "workday:b|wd1|S", row), "", "read after and missing: the KEEP_DAYS rule")
        self.assertEqual(scrape.unread_since(db, "workday:gone|wd1|S", row), "", "a board the feed dropped: the KEEP_DAYS rule")

    def test_best_fit_checked_on_its_own_page_the_rest_kept_unconfirmed(self):
        import scrape
        url = "https://acme.wd1.myworkdayjobs.com/Site/job/New-York/FP-A_R{}"
        unread = [(f"workday:R{i}", {"id": f"workday:R{i}", "job_url": url.format(i), "fit_score": str(fit), "last_seen": "2026-12-02"},
                   "2026-11-30") for i, fit in ((1, 90), (2, 80), (3, 50))]

        def get(u, **kw):
            if u.endswith("R1"):
                raise ats.HttpError(404, u)
            return {"jobPostingInfo": {}}
        rows, closed = {}, []
        n, gone, up, checks = scrape.keep_unread(unread, rows, closed, "2026-12-10", get, budget=2)
        self.assertEqual((n, gone, up, checks), (1, 1, 1, 2))
        self.assertEqual(closed, ["workday:R1"])
        self.assertEqual(rows["workday:R2"]["_confirm"], "current")
        self.assertEqual(rows["workday:R3"]["_unread_since"], "2026-11-30", "past the check budget: kept, with the reason")

    def test_the_reason_reaches_freshness_why_and_the_job_stays_unconfirmed(self):
        import freshness
        row = {"id": "workday:R3", "_unread_since": "2026-11-30", "last_seen": "2026-12-02", "age_days": "20"}
        freshness.assess(row, {"f": "2026-11-20"}, {}, "2026-12-10")
        self.assertIn("its board hasn't been read since 2026-11-30", row["freshness_why"])
        self.assertEqual(freshness.confirm(row, "2026-12-10"), "unconfirmed", "held at C, never auto-queued")


class EndToEnd(unittest.TestCase):
    def test_a_throttled_board_keeps_its_good_job_past_keep_days(self):
        import json
        import shutil
        import tempfile
        import freshness
        import scrape
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "boards.json"), "w") as f:
                json.dump({"boards": {"workday:t|wd1|Ext": {"company": "T", "src": "seed", "ok": "2026-11-28", "nyc": 2}}}, f)
            prev = [{c: "" for c in scrape.COLS} | {"id": "workday:R1", "site": "workday", "title": "FP&A Analyst", "company": "T",
                    "location": "New York, NY", "job_url": "https://t.wd1.myworkdayjobs.com/Ext/job/NY/FPA_R1", "fit_score": "88",
                    "last_seen": "2026-12-02", "first_seen": "2026-11-20"}]

            def api(url, data=None, **k):
                raise ats.HttpError(429, url)
            out, held, stats, closed = scrape.direct_step([], prev, "2026-12-10", os.path.join(d, "boards.json"), api, lambda u: u,
                                                          lambda u: (_ for _ in ()).throw(OSError("offline")))
            self.assertEqual([r["id"] for r in out], ["workday:R1"], "was []: dropped 4 days after it was last seen, like a closing")
            self.assertEqual(closed, [])
            self.assertEqual(stats["kept_unread_board"], 1)
            self.assertEqual(stats["adapter_health"]["workday"]["throttled"], 1)
            self.assertEqual(freshness.confirm(out[0], "2026-12-10"), "unconfirmed")
        finally:
            shutil.rmtree(d, ignore_errors=True)
            ats.reset_run()


if __name__ == "__main__":
    unittest.main()
