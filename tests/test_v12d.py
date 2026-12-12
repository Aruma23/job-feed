"""Dec 12 2026 matching audit: the ranking fixes, each pinned to the case the audit found in the published feed.

1. Credentials: the gate only counts a CPA, CFA or similar the posting requires. One under "Preferred Qualifications", a "bonus",
   one being "pursued", a benefit, CPA as cost per acquisition and "a licensed CPA firm" are not requirements.
2. His profile (tracker Settings): no lead roles, and a posted top under $95,000 is out ($95,000-99,999 only for a senior role
   or a very strong fit).
3. Listing quality: Block's own domain is not a throwaway, and one opening under two names or on two sites is one row.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import priority  # noqa: E402
import reqs  # noqa: E402
import scrape  # noqa: E402
import target  # noqa: E402
import trust  # noqa: E402

DUTIES = ("Own the monthly forecast and the annual budget. Prepare variance analysis against plan and present it to "
          "business partners. Build driver-based models for headcount and revenue.\n")
GOOD = {"fit_score": "90", "freshness": "fresh", "trust": "verified", "region": "New York City", "status": "new",
        "seniority": "analyst", "employer_type": "direct", "fit_evidence": "grounded", "confirm": "current"}


def ranked(description, title="Senior Financial Analyst", **k):
    r = dict(GOOD, title=title, description=description, **k)
    r.update(reqs.requirements(title, description))
    r.update(k)
    return priority.score(r)


class CredentialsOnlyCountWhenRequired(unittest.TestCase):
    def test_a_preferred_section_is_not_a_requirement(self):
        amazon = ("**Basic Qualifications**\n\n* 3+ years of experience in forecasting, budgeting and variance analysis\n\n"
                  "**Preferred Qualifications**\n\n* 4+ years of participating in continuous improvement projects\n* MBA, or CPA\n")
        self.assertEqual(reqs.requirements("Sr. Financial Analyst", DUTIES + amazon)["education"],
                         "graduate degree (preferred); CPA (preferred)")
        self.assertEqual(ranked(DUTIES + amazon)[1], "A", "9 Amazon NYC roles were D for a preferred CPA")

    def test_pursuing_bonus_and_plus_are_soft(self):
        for line in ("You have started or are pursuing the CFA, CPA, or a similar credential.",
                     "Bonus: CFA Level I or higher.", "CPA is a plus.", "Progress toward the CFA designation."):
            self.assertIn("(preferred)", reqs.requirements("Financial Analyst", DUTIES + line)["education"], line)
            self.assertNotEqual(ranked(DUTIES + line, title="FP&A Analyst")[1], "D", line)

    def test_a_required_credential_still_fails_the_gate(self):
        for line in ("Requirements:\n- Active CPA license required.", "Must hold a CFA charter.", "Active CPA license required."):
            self.assertEqual(ranked(DUTIES + line)[1], "D", line)
            self.assertTrue(any("requires C" in w for _, w in ranked(DUTIES + line)[2]), line)

    def test_words_that_are_not_credentials(self):
        for line in ("Own CPA, ROAS and CAC targets across paid social and search.",
                     "Baker Tilly US, LLP is a licensed independent CPA firm that provides attest services.",
                     "Benefits\n- We cover the cost of CFA exams and study materials",
                     "We reimburse CPA exam fees.",
                     "Manage the Cutting for Approval (CFA) process with vendors."):
            self.assertEqual(reqs.requirements("Financial Analyst", DUTIES + line)["education"], "", line)


class HisLevelAndPayRules(unittest.TestCase):
    def test_lead_titles_are_out_and_a_lead_analyst_stays_at_the_edge(self):
        for t in ("Strategic Finance Lead", "Senior Lead, GTM Finance & Strategy", "Founding Strategic Finance Lead",
                  "Finance & Strategy Lead", "Strategic Workforce Planning Lead", "FP&A Lead"):
            self.assertEqual(target.off({"title": t, "description": DUTIES}), "level: lead", t)
        for t in ("Lead Financial Analyst, FP&A", "Lead Analyst, Business Operations & Strategy"):
            self.assertEqual(target.off({"title": t, "description": DUTIES}), "", t)
            self.assertEqual(ranked(DUTIES, title=t)[1], "B", f"{t}: kept, but not at the top")

    def test_a_top_under_95k_is_out(self):
        self.assertEqual(priority.FLOOR, 95000)
        tier = lambda hi, **k: priority.score(dict(GOOD, pay_low="60000", pay_high=str(hi), **k))[1]
        self.assertEqual(tier(86995), "D", "NYC OMB analysts ($60,764-86,995) ranked A")
        self.assertEqual(tier(94999), "D")
        self.assertEqual(tier(97000, fit_score="85"), "C", "$95-99k is for senior roles or very strong fits")
        self.assertEqual(tier(97000, fit_score="85", seniority="senior"), "A")
        self.assertEqual(tier(97000, fit_score="92"), "A")
        self.assertEqual(tier(120000), "A")
        self.assertEqual(tier(46), "A", "an hourly figure read as a year is unknown pay, not under the floor")


class ListingQuality(unittest.TestCase):
    def test_blocks_own_domain_is_not_a_throwaway(self):
        good, bad = trust.load_overrides(os.path.join(os.path.dirname(HERE), "domains.txt"))
        self.assertEqual(trust.domain_verdict("block.xyz", "Block", set(), good, bad)[0], "employer")
        self.assertEqual(trust.domain_verdict("acme.xyz", "Acme", set(), good, bad)[0], "suspicious", "others still are")

    def test_one_opening_under_two_names_is_one_row(self):
        text = "We are hiring a Senior Finance Analyst for our lifestyle brands. " * 10
        a = {"id": "li-1", "company": "Lucky Brand", "title": "Senior Finance Analyst FP&A", "description": text,
             "job_url": "https://www.linkedin.com/jobs/view/1"}
        b = {"id": "li-2", "company": "Aeropostale", "title": "Senior Finance Analyst FP&A", "description": text,
             "job_url": "https://www.linkedin.com/jobs/view/2"}
        gh = {"id": "greenhouse:77", "company": "Catalyst Brands", "title": "Senior Finance Analyst FP&A", "description": text,
              "job_url": "https://job-boards.greenhouse.io/catalyst/jobs/77"}
        rows, same = scrape.same_text([a, b, gh])
        self.assertEqual([r["id"] for r in rows], ["greenhouse:77"], "the employer's own board copy is kept")
        self.assertEqual(same["count"], 2)
        self.assertIn("li-1", rows[0]["source_ids"])

    def test_two_requisitions_with_one_text_stay_two(self):
        text = "Senior Financial Analyst supporting production finance across the portfolio. " * 10
        r1 = {"id": "greenhouse:1", "company": "NBCUniversal", "title": "Senior Financial Analyst", "description": text,
              "job_url": "https://job-boards.greenhouse.io/nbcu/jobs/1"}
        r2 = dict(r1, id="greenhouse:2", job_url="https://job-boards.greenhouse.io/nbcu/jobs/2")
        self.assertEqual(len(scrape.same_text([r1, r2])[0]), 2)
        short = dict(r1, description="Senior Financial Analyst.")
        self.assertEqual(len(scrape.same_text([short, dict(short, id="li-9", job_url="")])[0]), 2, "too little text to tell")

    def test_missing_workday_employers_are_seeded(self):
        import discover as D
        boards = dict(scrape.split_seeds(D.seeds(os.path.join(os.path.dirname(HERE), "seeds.txt")))[1])
        for k in ("workday:twitter|wd5|X", "workday:mwe|wd5|mwe_careers", "workday:vantagedc|wd1|Vantage",
                  "workday:diptyqueparis|wd103|DiptyqueCareers"):
            self.assertIn(k, boards)


if __name__ == "__main__":
    unittest.main()
