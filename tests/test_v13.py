"""v13 (Dec 19): Workday shares one rate slot across hosts; a provider refusing everyone (403) is left alone for the run."""
import io, unittest, urllib.error
import ats


def refuse(req, timeout=None):
    raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b""))


class V13(unittest.TestCase):
    def setUp(self):
        ats.reset_run()

    def test_workday_hosts_share_a_slot(self):
        self.assertEqual(ats._shared("abbott.wd5.myworkdayjobs.com")[0], "*myworkdayjobs.com")
        self.assertEqual(ats._shared("zillow.wd5.myworkdayjobs.com")[0], "*myworkdayjobs.com")
        self.assertIsNone(ats._shared("boards-api.greenhouse.io"))

    def test_provider_block_stops_after_limit(self):
        ats.LIMITS.insert(0, ("blocked.test", 1000))
        try:
            for i in range(ats.BLOCK_LIMIT):
                with self.assertRaises(ats.HttpError):
                    ats.http(f"https://x{i}.blocked.test/api", opener=refuse, tries=1)
            with self.assertRaises(ats.Throttled):
                ats.http("https://y.blocked.test/api", opener=refuse, tries=1)
        finally:
            ats.LIMITS.pop(0)

    def test_served_provider_is_not_blocked(self):
        ats.LIMITS.insert(0, ("mixed.test", 1000))
        try:
            ats._SERVED.add("mixed.test")
            for i in range(ats.BLOCK_LIMIT + 3):
                with self.assertRaises(ats.HttpError):
                    ats.http(f"https://m{i}.mixed.test/api", opener=refuse, tries=1)
            self.assertNotIn("mixed.test", ats.BROKEN)
        finally:
            ats.LIMITS.pop(0)

    def test_workday_403_stays_per_board(self):
        for i in range(ats.BLOCK_LIMIT + 2):
            with self.assertRaises(ats.HttpError):
                ats.http(f"https://t{i}.wd1.myworkdayjobs.com/x", opener=refuse, tries=1)
        self.assertFalse(any("myworkdayjobs" in k for k in ats.BROKEN))


if __name__ == "__main__":
    unittest.main()
