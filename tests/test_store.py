import json
import tempfile
import unittest
from pathlib import Path

from pen import queue, store
from tests import fixture


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = fixture.make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def load(self):
        s = store.load(self.root)
        return s, s.errors + queue.consistency_errors(s)

    def test_enumerated_source_returns_when_stale(self):
        import datetime
        src = self.root / "data/sources/blog.toml"
        src.write_text(src.read_text() + "enumerated = 2026-12-01\n")
        s, errors = self.load()
        self.assertEqual(errors, [])
        ids = lambda today: {i.id for i in queue.items(s, today, 7)}
        self.assertNotIn("source:blog", {i.id for i in queue.items(s)})
        self.assertNotIn("source:blog", ids(datetime.date(2026, 12, 7)))
        self.assertIn("source:blog", ids(datetime.date(2026, 12, 8)))

    def test_unknown_programme_closes_the_item_but_forbids_items(self):
        v = self.root / "data/venues/tconf.toml"
        v.write_text(v.read_text() + 'programme = "unknown"\n')  # on the bare 2022 event
        s, errors = self.load()
        self.assertEqual(errors, [])
        why = {i.id: i.why for i in queue.items(s)}["programme:tconf/2022"]
        self.assertIn("theme and tags", why)
        v.write_text(v.read_text() + 'theme = "Unrecorded."\ntags = []\nstart = "unknown"\nend = "unknown"\n'
                     'place = "unknown"\nmode = "unknown"\nurl = "unknown"\n')
        s, errors = self.load()
        self.assertEqual(errors, [])
        self.assertNotIn("programme:tconf/2022", {i.id for i in queue.items(s)})
        d = self.root / "data/programmes/tconf/2022"
        d.mkdir(parents=True)
        (d / "main.jsonl").write_text(json.dumps(fixture.item(9)) + "\n")
        _, errors = self.load()
        self.assertTrue(any("unknown" in e for e in errors), errors)

    def test_leads_go_one_step(self):
        p = self.root / "data/pages/blog"
        (p / "lead.toml").write_text('schema = 1\nurl = "https://x.example/cv"\nfound_from = "blog/one"\n')
        _, errors = self.load()
        self.assertEqual(errors, [])
        (p / "lead-of-lead.toml").write_text('schema = 1\nurl = "https://y.example/"\nfound_from = "blog/lead"\n')
        _, errors = self.load()
        self.assertTrue(any("one step" in e for e in errors), errors)
        (p / "Bad_Name.toml").write_text('schema = 1\nurl = "https://z.example/"\n')
        _, errors = self.load()
        self.assertTrue(any("lower-case" in e for e in errors), errors)

    def test_fixture_is_valid(self):
        s, errors = self.load()
        self.assertEqual(errors, [])
        self.assertEqual(len(s.venues), 2)
        self.assertEqual(len(s.programmes["tconf/2020"]), 2)

    def test_queue_is_derived_from_gaps(self):
        s, _ = self.load()
        got = {i.id: i for i in queue.items(s)}
        self.assertIn("page:blog/two", got)
        self.assertNotIn("page:blog/one", got)
        self.assertIn("source:blog", got)
        self.assertIn("venue:other", got)                       # mentioned, no file
        self.assertIn("2021", got["venue:tconf"].why)           # mentioned event missing
        self.assertIn("years missing: 2021", got["venue:tconf"].why)
        self.assertEqual(got["programme:tconf/2020"].why, "2 of 3 items indexed")
        self.assertIn("programme:tconf/2022", got)              # held, no count yet
        order = [i.id for i in queue.items(s)]
        # a venue missing events comes before programmes; programmes before venue details
        self.assertLess(order.index("venue:tconf"), order.index("programme:tconf/2020"))
        self.assertLess(order.index("venue:other"), order.index("programme:tconf/2020"))
        self.assertIn("event details missing: start, end, place, mode, url", got["programme:tconf/2022"].why)

    def test_programmes_come_before_venue_details(self):
        s, _ = self.load()
        order = [i.id for i in queue.items(s)]
        self.assertNotIn("events", {i.id: i for i in queue.items(s)}["venue:tws"].why)
        self.assertGreater(order.index("venue:tws"), order.index("programme:tconf/2020"))
        self.assertGreater(order.index("venue:tws"), order.index("programme:tws/2022"))

    def test_filling_data_empties_the_queue_entry(self):
        p = self.root / "data/programmes/tconf/2020/main.jsonl"
        p.write_text(p.read_text() + json.dumps(fixture.item(3)) + "\n")
        s, errors = self.load()
        self.assertEqual(errors, [])
        self.assertNotIn("programme:tconf/2020", {i.id for i in queue.items(s)})

    def test_unknown_keys_are_rejected(self):
        p = self.root / "data/venues/tconf.toml"
        p.write_text(p.read_text().replace('kind = "conference"', 'kind = "conference"\nwebsite = "x"'))
        _, errors = self.load()
        self.assertTrue(any("unknown key(s) website" in e for e in errors), errors)

    def test_unknown_tags_and_kinds_are_rejected(self):
        p = self.root / "data/venues/tconf.toml"
        p.write_text(p.read_text().replace('tags = ["testing"]\noverview', 'tags = ["nope"]\noverview'))
        _, errors = self.load()
        self.assertTrue(any("tag 'nope'" in e for e in errors), errors)
        q = self.root / "data/programmes/tconf/2020/main.jsonl"
        q.write_text(json.dumps({"title": "T", "authors": [], "kind": "essay"}) + "\n")
        _, errors = self.load()
        self.assertTrue(any("'essay' is not one of" in e for e in errors), errors)

    def test_overfull_programme_and_bad_host(self):
        q = self.root / "data/programmes/tconf/2020/main.jsonl"
        q.write_text("".join(json.dumps(fixture.item(n)) + "\n" for n in range(5)))
        w = self.root / "data/venues/tws.toml"
        w.write_text(w.read_text().replace("tconf/2022", "tconf/2019"))
        _, errors = self.load()
        self.assertTrue(any("5 items but programme.count is 3" in e for e in errors), errors)
        self.assertTrue(any("'tconf/2019' is not an event" in e for e in errors), errors)

    def test_events_must_be_chronological_and_unique(self):
        p = self.root / "data/venues/tconf.toml"
        p.write_text(p.read_text() + '\n[[event]]\nyear = 2021\nstatus = "held"\n')
        _, errors = self.load()
        self.assertTrue(any("chronological" in e for e in errors), errors)

    def test_unknown_is_not_work(self):
        p = self.root / "data/venues/tws.toml"
        p.write_text(p.read_text().replace('colocated = "tconf/2022"',
            'colocated = "tconf/2022"\nstart = "unknown"\nend = "unknown"\nplace = "unknown"\n'
            'mode = "unknown"\nurl = "unknown"\ntheme = "Unknown in the fixture."\ntags = ["testing"]'))
        s, errors = self.load()
        self.assertEqual(errors, [])
        why = {i.id: i.why for i in queue.items(s)}.get("venue:tws", "")
        self.assertNotIn("event details missing", why)

    def test_real_store_checks(self):
        s = store.load(fixture.ROOT)
        self.assertEqual(s.errors + queue.consistency_errors(s), [])


if __name__ == "__main__":
    unittest.main()
