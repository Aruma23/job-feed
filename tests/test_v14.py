"""v14 (Dec 19): more qualified jobs reach the apply runner.

1. reqs.pay_from_text reads ranges it used to miss: a second figure without "$", figures without commas, one "k" for both,
   a US range beside a Canadian one, and a single stated salary. Strictness is kept (pay words, money words, places).
2. ats.greenhouse falls back to the job's pay-transparency box (pay_input_ranges) when the description has no figure.
3. harvest rechecks Greenhouse and Lever boards with no local job after 10 days (14 when empty) instead of 30.
4. discover.title_kind keeps strong finance titles whose qualifier names the team they support ("..., Engineering").
5. Greenhouse boards on the EU host are read (they answered 404 on the US API and were marked gone); Sony Music's moved board.
"""
import unittest

import ats
import discover as D
import harvest
import reqs


class PayFromText(unittest.TestCase):
    def test_new_forms(self):
        cases = {
            "The base pay range for this position is $115,000 -125,000 per year": ("115000", "125000"),
            "The estimated salary for this role is $125,000-150,000.": ("125000", "150000"),
            "Annual base salary range: $95000 - $115000": ("95000", "115000"),
            "Compensation: $100–115k base salary, plus equity": ("100000", "115000"),
            "Compensation: $130k-190k total annual cash compensation plus equity": ("130000", "190000"),
            "The estimated base salary range for this role is $120,000 – $140,000 USD / $168,000 - $196,000 CAD, plus": ("120000", "140000"),
            "- $90-100k base plus variable": ("90000", "100000"),
            "The base salary for this role is $120,000 per year.": ("120000", "120000"),
        }
        for text, want in cases.items():
            self.assertEqual(reqs.pay_from_text(text), want, text)

    def test_still_strict(self):
        for text in [
            "Competitive annual salary in Canada ranging from CA$125,000 to CA$155,000, depending on experience",
            "Employees are also eligible for a $1,200 annual corporate compliance bonus",
            "We have raised $50M and our revenue is $10B. Salary $120,000 to $140,000",
            "A sign-on bonus of $20,000. Salary of $100,000",
            "Base salary of $100,000 in Denver; base salary of $120,000 in New York",   # two single figures: don't guess
            "The salary range is $100 - $150",                                        # hourly or shorthand: don't guess
            "Alpaca is backed by $400 million in funding. Monthly stipend: USD $150 per month",
        ]:
            self.assertEqual(reqs.pay_from_text(text), ("", ""), text)

    def test_old_forms_unchanged(self):
        self.assertEqual(reqs.pay_from_text("Salary range: $95,000 - $120,000 per year"), ("95000", "120000"))
        self.assertEqual(reqs.pay_from_text("Pay range: $50 - $60 per hour"), ("104000", "124800"))
        self.assertEqual(reqs.pay_from_text("The salary range for New York is $110,000 - $130,000. California: $120,000 - $140,000"),
                         ("110000", "130000"))


class GreenhousePayBox(unittest.TestCase):
    def setUp(self):
        ats.reset_run()

    def api(self, ranges, calls):
        def get(url, data=None, **k):
            calls.append(url)
            if "pay_transparency=true" in url:
                return {"id": 7, "pay_input_ranges": ranges}
            if url.endswith("/jobs?content=true"):
                return {"jobs": [{"id": 7, "title": "Senior FP&A Analyst", "company_name": "Acme", "location": {"name": "New York, NY"},
                                  "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/7", "first_published": "2026-12-15",
                                  "content": "&lt;p&gt;Own the forecast and budget.&lt;/p&gt;"}]}
            raise ats.HttpError(404, url)
        return get

    def test_box_fills_missing_pay(self):
        calls = []
        jobs = ats.greenhouse("acme", lambda j: True, self.api([{"min_cents": 11000000, "max_cents": 13500000, "currency_type": "USD",
                                                                  "title": "NYC"}], calls))
        self.assertEqual((jobs[0]["pay_min"], jobs[0]["pay_max"], jobs[0]["interval"]), ("110000", "135000", "yearly"))
        self.assertEqual(sum("pay_transparency" in c for c in calls), 1)

    def test_box_left_alone_when_unclear(self):
        self.assertIsNone(ats.pay_of_ranges([]))
        self.assertIsNone(ats.pay_of_ranges([{"min_cents": 9000000, "max_cents": 12000000, "currency_type": "CAD"}]))
        self.assertIsNone(ats.pay_of_ranges([{"min_cents": 9000000, "max_cents": 12000000, "currency_type": "USD"},
                                             {"min_cents": 11000000, "max_cents": 14000000, "currency_type": "USD"}]))
        self.assertIsNone(ats.pay_of_ranges([{"min_cents": 5000, "max_cents": 6000, "currency_type": "USD"}]), "hourly-looking")
        self.assertEqual(ats.pay_of_ranges([{"min_cents": 9000000, "max_cents": 12000000}]), ("90000", "120000"))

    def test_no_lookup_when_text_has_pay_or_job_unwanted(self):
        calls = []
        ats.greenhouse("acme", lambda j: False, self.api([], calls))
        self.assertFalse(any("pay_transparency" in c for c in calls), "unwanted jobs get no extra request")

    def test_lookups_are_capped(self):
        calls = []
        old = ats.GH_PAY_MAX
        ats.GH_PAY_MAX = 0
        try:
            jobs = ats.greenhouse("acme", lambda j: True, self.api([{"min_cents": 11000000, "max_cents": 13500000}], calls))
        finally:
            ats.GH_PAY_MAX = old
        self.assertNotIn("pay_max", jobs[0])
        self.assertFalse(any("pay_transparency" in c for c in calls))


class Rechecks(unittest.TestCase):
    def test_greenhouse_and_lever_sooner(self):
        r = {"status": "other", "checked": "2026-12-01"}
        self.assertTrue(harvest.due_for_check(r, "2026-12-11", "greenhouse:acme"))
        self.assertTrue(harvest.due_for_check(r, "2026-12-11", "lever:acme"))
        self.assertFalse(harvest.due_for_check(r, "2026-12-10", "greenhouse:acme"))
        self.assertFalse(harvest.due_for_check(r, "2026-12-11", "ashby:acme"), "other systems keep 30 days")
        self.assertFalse(harvest.due_for_check(r, "2026-12-11", "workable:acme"))
        e = {"status": "empty", "checked": "2026-12-01"}
        self.assertFalse(harvest.due_for_check(e, "2026-12-14", "greenhouse:acme"))
        self.assertTrue(harvest.due_for_check(e, "2026-12-15", "greenhouse:acme"))
        g = {"status": "gone", "checked": "2026-12-01"}
        self.assertFalse(harvest.due_for_check(g, "2026-12-30", "greenhouse:acme"), "gone waits 60 days on Greenhouse")
        self.assertFalse(harvest.due_for_check(g, "2027-03-01", "lever:acme"), "and 120 elsewhere")


class DeptQualifiers(unittest.TestCase):
    def test_kept(self):
        for t in ["Senior Financial Analyst, Engineering", "FP&A Analyst - Engineering & Product", "Financial Analyst for Engineering",
                  "Finance & Strategy Analyst, Office of the Chief Executive", "Financial Analyst (Compliance)"]:
            self.assertEqual(D.title_kind(t), "strong", t)

    def test_still_dropped(self):
        for t in ["Software Engineer, Finance", "Senior Manager, FP&A, Engineering", "Financial Analyst, Tax", "Engineering Financial Analyst",
                  "Chief of Staff, Finance", "Director, Financial Planning", "Financial Analyst, Engineering Manager Support",
                  "Financial Analyst Intern, Engineering"]:
            self.assertEqual(D.title_kind(t), "", t)


class GreenhouseEU(unittest.TestCase):
    """5. Boards on Greenhouse's EU host answer 404 on the US API; they were marked gone. A 404 now tries the EU API."""
    def setUp(self):
        ats.reset_run()

    def fake(self, calls):
        def get(url, data=None, **k):
            calls.append(url)
            if url.startswith("https://boards-api.eu.greenhouse.io/v1/boards/euco/jobs"):
                return {"jobs": [{"id": 9, "title": "Senior Financial Analyst", "company_name": "EuCo", "location": {"name": "New York, NY"},
                                  "absolute_url": "https://job-boards.eu.greenhouse.io/euco/jobs/9", "first_published": "2026-12-15",
                                  "content": "Salary range: $100,000 - $120,000 per year"}]}
            raise ats.HttpError(404, url)
        return get

    def test_eu_board_is_read(self):
        calls = []
        jobs = ats.greenhouse("euco", lambda j: True, self.fake(calls))
        self.assertEqual(jobs[0]["id"], "greenhouse:9")
        self.assertIn("eu.greenhouse.io", jobs[0]["url"])
        self.assertEqual(jobs[0]["pay_max"], "120000")
        ats.greenhouse("euco", lambda j: True, self.fake(calls))
        self.assertEqual(sum(c.startswith("https://boards-api.greenhouse.io/v1/boards/euco/") for c in calls), 1,
                         "once found on the EU host, the US host is not asked again this run")

    def test_peek_finds_eu_board_and_gone_stays_gone(self):
        self.assertEqual(len(ats.peek("greenhouse:euco", self.fake([]))), 1)
        with self.assertRaises(ats.HttpError):
            ats.peek("greenhouse:nobody", self.fake([]))

    def test_board_of_and_harvest_prefix(self):
        self.assertEqual(ats.board_of("https://job-boards.eu.greenhouse.io/outbraininc/jobs/4634487101"), "greenhouse:outbraininc")
        self.assertEqual(harvest.PREFIXES[-1], ("greenhouse", "io,greenhouse,eu,job-boards)/"), "appended, so saved indexes still mean the same")
        g = {"status": "gone", "checked": "2026-11-01"}
        self.assertTrue(harvest.due_for_check(g, "2026-12-31", "greenhouse:euco"))
        self.assertFalse(harvest.due_for_check(g, "2026-12-31", "lever:euco"))

    def test_seed_board_for_moved_sony_board(self):
        import discover
        import scrape
        _, boards = scrape.split_seeds(discover.seeds())
        self.assertIn(("greenhouse:sonymusicentertainment", "Sony Music Entertainment"), boards)


if __name__ == "__main__":
    unittest.main()
