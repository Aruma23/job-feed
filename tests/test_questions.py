"""questions.py (Dec 10 2026): the public Greenhouse question sheets for the test track."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import ats  # noqa: E402
import questions as Q  # noqa: E402

SHEET = {"absolute_url": "https://job-boards.greenhouse.io/acme/jobs/11",
         "questions": [{"label": "Will you now or in the future require sponsorship?", "required": True, "description": "<p>x</p>" * 200,
                        "fields": [{"name": "question_1", "type": "multi_value_single_select",
                                    "values": [{"label": "Yes", "value": 1}, {"label": "No", "value": 0}]}]},
                       {"label": "Resume/CV", "required": True, "fields": [{"name": "resume", "type": "input_file"}]}],
         "location_questions": [],
         "compliance": [{"type": "eeoc", "questions": [{"label": "Gender", "required": False,
                                                       "fields": [{"name": "gender", "type": "multi_value_single_select",
                                                                   "values": [{"label": "Male", "value": 1}, {"label": "Decline To Self Identify", "value": 3}]}]}]}],
         "demographic_questions": {"questions": [{"label": "Race", "required": False, "type": "multi_value_multi_select",
                                                   "answer_options": [{"label": "White"}, {"label": "I don't wish to answer"}]}]},
         "content": "<p>a long job description that must not be kept</p>"}


class Collect(unittest.TestCase):
    def test_sheets_are_trimmed_and_keyed_by_job(self):
        rows = [{"id": "greenhouse:11", "company": "Acme", "title": "FP&A Analyst", "fit_score": "90",
                 "job_url": "https://job-boards.greenhouse.io/acme/jobs/11"},
                {"id": "greenhouse:12", "company": "Beta Co", "title": "Analyst", "fit_score": "60",
                 "job_url": "https://www.beta.com/careers?gh_jid=12"},
                {"id": "lever:x", "company": "C", "title": "t", "fit_score": "99", "job_url": "https://jobs.lever.co/c/x"},
                {"id": "greenhouse:13", "company": "Nobody", "title": "t", "fit_score": "70", "job_url": "https://nobody.com/jobs?gh_jid=13"}]
        db = {"boards": {"greenhouse:betaco": {"company": "Beta Co"}}}
        asked = []

        def get(url):
            asked.append(url)
            if "/betaco/" in url:
                raise ats.HttpError(404, url)
            return SHEET
        jobs, stats = Q.collect(rows, db, get)
        self.assertEqual(stats, {"picked": 3, "saved": 1, "no_board": 1, "gone": 1, "failed": 0})
        self.assertTrue(any("/acme/jobs/11?questions=true" in u for u in asked), "the board comes from the link")
        self.assertTrue(any("/betaco/jobs/12?" in u for u in asked), "an employer page's gh_jid finds its board by company name")
        j = jobs["greenhouse:11"]
        self.assertEqual(j["questions"][0]["fields"][0]["values"], ["Yes", "No"])
        self.assertLessEqual(len(j["questions"][0]["description"]), Q.DESC_CAP)
        self.assertEqual(j["compliance"][0]["questions"][0]["label"], "Gender")
        self.assertEqual(j["demographic"][0]["values"], ["White", "I don't wish to answer"])
        self.assertNotIn("content", j, "the job description is not kept")


if __name__ == "__main__":
    unittest.main()
