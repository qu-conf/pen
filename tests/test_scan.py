import unittest

from pen.scan import scan


class ScanTests(unittest.TestCase):
    def test_finds_acronym_years_urls_and_words(self):
        text = ("Plain prose.\n"
                "Shown at POPL 2024 and SOSP '93.\n"
                "See https://www.usenix.org/conference/nsdi22/presentation/iyer for the talk.\n"
                "In Proceedings of the 12th thing.\n"
                "Nothing here either.\n")
        got = dict(scan(text))
        self.assertEqual(sorted(got), [2, 3, 4])
        self.assertIn("POPL 2024", got[2])
        self.assertIn("SOSP '93", got[2])
        self.assertTrue(any("nsdi22" in h for h in got[3]))


if __name__ == "__main__":
    unittest.main()
