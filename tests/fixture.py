"""A small fictional store for tests. Nothing in it describes a real venue."""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

VENUE = '''schema = 1
id = "tconf"
kind = "conference"
names = [{ acronym = "TCONF", name = "Test Conference", from = 2020 }]
frequency = "annual"
homepage = "https://tconf.example/"
dblp = "conf/tconf"
tags = ["testing"]
overview = """
A fictional venue.
"""

[[event]]
year = 2020
status = "held"
start = 2020-05-01
end = 2020-05-03
place = { city = "Testville", country = "GB" }
mode = "in-person"
url = "https://tconf.example/2020/"
tags = ["testing"]
theme = "Fixtures."
programme = { count = 3, source = "https://tconf.example/2020/programme" }

[[event]]
year = 2022
status = "held"
'''

WORKSHOP = '''schema = 1
id = "tws"
kind = "workshop"
names = [{ acronym = "TWS", name = "Test Workshop" }]

[[event]]
year = 2022
status = "held"
colocated = "tconf/2022"
'''


def item(n):
    return {"title": f"Paper {n}", "authors": ["A. Author"], "kind": "paper",
            "links": {"doi": f"10.1234/t.{n}"}}


def make(dest):
    dest = Path(dest)
    for name in ("pen", "site", "build.py", "swarm.toml", ".gitignore"):
        src = ROOT / name
        (shutil.copytree if src.is_dir() else shutil.copy)(src, dest / name)
    d = dest / "data"
    for sub in ("venues", "sources", "pages/blog", "tags", "programmes/tconf/2020"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "venues/tconf.toml").write_text(VENUE)
    (d / "venues/tws.toml").write_text(WORKSHOP)
    (d / "tags/testing.toml").write_text('id = "testing"\nlabel = "Testing"\ndescription = "Tests."\n')
    (d / "sources/blog.toml").write_text(
        'schema = 1\nid = "blog"\nname = "A blog"\nkind = "blog"\nurl = "https://blog.example/"\nhow = "List posts."\n')
    (d / "pages/blog/one.toml").write_text(
        'schema = 1\nurl = "https://blog.example/one/"\nmined = 2026-12-19\nmentions = ["tconf/2020", "tconf/2021", "other/2019"]\n')
    (d / "pages/blog/two.toml").write_text('schema = 1\nurl = "https://blog.example/two/"\n')
    (d / "programmes/tconf/2020/main.jsonl").write_text(
        "".join(json.dumps(item(n)) + "\n" for n in (1, 2)))
    return dest
