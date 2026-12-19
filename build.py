"""Build conf.spin.systems/listings into _site/listings from the store.

    python3 build.py            check the store, stage the pages, run Zensical
    python3 build.py --stage    check and stage only (_stage/), without Zensical

The output is deterministic for a given commit: the sitemap's dates are the commit's date and
its gzip carries no timestamp, so the published digest can be checked against a rebuild."""

import datetime
import gzip
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from pen import queue, site, store

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / "_stage"
OUT = ROOT / "_site" / "listings"


def commit_date():
    r = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cs"], text=True, capture_output=True)
    return r.stdout.strip() or "1970-01-01"


def main(argv):
    s = store.load(ROOT)
    errors = s.errors + queue.consistency_errors(s)
    if errors:
        print("\n".join(errors))
        print(f"{len(errors)} store error(s): nothing built")
        return 1
    venue_pages = site.stage(s, STAGE / "docs", ROOT, datetime.date.fromisoformat(commit_date()))
    (STAGE / "zensical.toml").write_text(site.config(venue_pages), encoding="utf-8")
    print(f"staged {sum(1 for _ in (STAGE / 'docs').rglob('*.md'))} pages")
    if "--stage" in argv:
        return 0
    env = {**os.environ, "SOURCE_DATE_EPOCH": subprocess.run(
        ["git", "-C", str(ROOT), "log", "-1", "--format=%ct"], text=True, capture_output=True).stdout.strip() or "0"}
    r = subprocess.run(["zensical", "build", "--clean", "--strict"], cwd=STAGE, env=env)
    if r.returncode:
        return r.returncode
    built = STAGE / "site"
    sm = built / "sitemap.xml"
    if sm.exists():
        day = commit_date()
        text = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{day}</lastmod>", sm.read_text(encoding="utf-8"))
        sm.write_text(text, encoding="utf-8")
        with open(built / "sitemap.xml.gz", "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
                gz.write(text.encode("utf-8"))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(built), OUT)
    print(f"built {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
