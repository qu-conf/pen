import re
import unittest
from pathlib import Path

from pen import schema

ROOT = Path(__file__).resolve().parent.parent

SECTIONS = {
    "Venue": schema.VENUE_REQUIRED + schema.VENUE_OPTIONAL,
    "Event": schema.EVENT_REQUIRED + schema.EVENT_OPTIONAL,
    "Programme item": schema.ITEM_REQUIRED + schema.ITEM_OPTIONAL,
    "Source": schema.SOURCE_REQUIRED + schema.SOURCE_OPTIONAL,
    "Page": schema.PAGE_REQUIRED + schema.PAGE_OPTIONAL,
    "Tag": schema.TAG_REQUIRED + schema.TAG_OPTIONAL,
    "Claim": schema.CLAIM_REQUIRED,
}


class DocsTests(unittest.TestCase):
    def test_schema_page_lists_exactly_the_schema(self):
        text = (ROOT / "docs" / "SCHEMA.md").read_text(encoding="utf-8")
        parts = re.split(r"^## (.+)$", text, flags=re.M)
        documented = {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}
        self.assertEqual(set(documented), set(SECTIONS))
        for name, fields in SECTIONS.items():
            rows = re.findall(r"^\| `(\w+)` \| ?(required|) ?\|", documented[name], flags=re.M)
            self.assertEqual([f for f, _ in rows], list(fields), name)
            n_required = sum(r == "required" for _, r in rows)
            self.assertTrue(all(r == "required" for _, r in rows[:n_required]), name)


if __name__ == "__main__":
    unittest.main()
