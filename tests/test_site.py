import json
import tempfile
import unittest
from pathlib import Path

from pen import site, store
from tests import fixture


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = fixture.make(self.tmp.name)
        self.docs = self.root / "_stage" / "docs"
        self.pages = site.stage(store.load(self.root), self.docs, self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, rel):
        return (self.docs / rel).read_text(encoding="utf-8")

    def test_every_venue_event_tag_and_year_has_a_page(self):
        for rel in ("venues/tconf/index.md", "venues/tconf/2020/index.md", "venues/tconf/2022/index.md",
                    "venues/tws/2022/index.md", "tags/testing/index.md", "years/2020/index.md",
                    "years/2022/index.md", "progress/index.md", "index.md"):
            self.assertTrue((self.docs / rel).exists(), rel)
        self.assertEqual([p for p, _ in self.pages], ["venues/tconf/index.md", "venues/tws/index.md"])

    def test_event_page_carries_structure_and_programme(self):
        page = self.read("venues/tconf/2020/index.md")
        self.assertIn("**Dates:** 2020-05-01 – 2020-05-03", page)
        self.assertIn("**Place:** Testville, GB", page)
        self.assertIn("2 of 3 items indexed", page)
        self.assertIn("**Paper 1**", page)
        self.assertIn("[doi](https://doi.org/10.1234/t.1)", page)
        self.assertIn("[tws/2022]", self.read("venues/tconf/2022/index.md"))
        self.assertIn("**Co-located with:** [tconf/2022]", self.read("venues/tws/2022/index.md"))

    def test_venue_table_lists_every_event(self):
        page = self.read("venues/tconf/index.md")
        self.assertIn("| [2020](2020/index.md) | 2020-05-01 – 2020-05-03 | Testville, GB | in-person | 2/3 |", page)
        self.assertIn("| [2022](2022/index.md) |", page)

    def test_exports_are_the_data(self):
        data = json.loads(self.read("data/programmes/tconf/2020.json"))
        self.assertEqual([x["title"] for x in data], ["Paper 1", "Paper 2"])
        index = json.loads(self.read("data/index.json"))
        self.assertEqual([v["id"] for v in index["venues"]], ["tconf", "tws"])

    def test_text_is_escaped(self):
        self.assertEqual(site.md("a *b* <c> | d"), "a \\*b\\* &lt;c&gt; \\| d")

    def test_staging_is_deterministic(self):
        first = {p.relative_to(self.docs): p.read_bytes() for p in self.docs.rglob("*") if p.is_file()}
        site.stage(store.load(self.root), self.docs, self.root)
        second = {p.relative_to(self.docs): p.read_bytes() for p in self.docs.rglob("*") if p.is_file()}
        self.assertEqual(first, second)

    def test_config_lists_venues_for_llms_txt(self):
        cfg = site.config(self.pages)
        self.assertIn('"venues/tconf/index.md"', cfg)
        self.assertIn("[project.plugins.llmstxt]", cfg)


if __name__ == "__main__":
    unittest.main()
