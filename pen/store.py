"""Load and check the whole store: every file against the closed schema, then the references
between files."""

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import schema
from .schema import Invalid

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Store:
    root: Path
    venues: dict = field(default_factory=dict)       # id -> venue dict
    programmes: dict = field(default_factory=dict)   # "venue/event" -> list of items
    sources: dict = field(default_factory=dict)      # id -> source dict
    pages: dict = field(default_factory=dict)        # "source/slug" -> page dict
    tags: dict = field(default_factory=dict)         # id -> tag dict
    claims: dict = field(default_factory=dict)       # item -> claim dict
    errors: list = field(default_factory=list)

    def events(self):
        for vid, v in self.venues.items():
            for e in v.get("event", []):
                yield vid, schema.event_id(e), e


def _toml(path, errors):
    try:
        with path.open("rb") as f:
            return tomllib.load(f)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        errors.append(f"{path}: {exc}")
        return None


def _rel(root, p):
    return p.relative_to(root).as_posix()


def load(root=ROOT):
    root = Path(root)
    s = Store(root)
    data = root / "data"

    def run(where, fn, *args):
        try:
            fn(where, *args)
            return True
        except Invalid as exc:
            s.errors.append(str(exc))
            return False

    for p in sorted((data / "venues").glob("*.toml")):
        d = _toml(p, s.errors)
        if d is not None and run(_rel(root, p), schema.check_venue, d, p.stem):
            s.venues[p.stem] = d
    for p in sorted((data / "sources").glob("*.toml")):
        d = _toml(p, s.errors)
        if d is not None and run(_rel(root, p), schema.check_source, d, p.stem):
            s.sources[p.stem] = d
    for p in sorted((data / "pages").glob("*/*.toml")):
        d = _toml(p, s.errors)
        if d is not None and run(_rel(root, p), schema.check_page, d):
            s.pages[f"{p.parent.name}/{p.stem}"] = d
    for p in sorted((data / "tags").glob("*.toml")):
        d = _toml(p, s.errors)
        if d is not None and run(_rel(root, p), schema.check_tag, d, p.stem):
            s.tags[p.stem] = d
    for vdir in sorted((data / "programmes").glob("*")):
        for edir in sorted(vdir.glob("*")):
            items = []
            for p in sorted(edir.glob("*.jsonl")):
                for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                    where = f"{_rel(root, p)}:{n}"
                    if not line.strip():
                        s.errors.append(f"{where}: blank line")
                        continue
                    try:
                        d = json.loads(line)
                    except json.JSONDecodeError as exc:
                        s.errors.append(f"{where}: {exc}")
                        continue
                    if run(where, schema.check_item, d):
                        items.append(d)
            others = [x.name for x in edir.iterdir() if x.suffix != ".jsonl"]
            if others:
                s.errors.append(f"{_rel(root, edir)}: only .jsonl files belong here, found {others}")
            s.programmes[f"{vdir.name}/{edir.name}"] = items
    for p in sorted((root / "claims").rglob("*.toml")):
        d = _toml(p, s.errors)
        if d is not None and run(_rel(root, p), schema.check_claim, d):
            expect = claim_path(root, d["item"])
            if expect != p:
                s.errors.append(f"{_rel(root, p)}: claim for {d['item']!r} belongs at {_rel(root, expect)}")
            else:
                s.claims[d["item"]] = d
    _cross(s)
    return s


def claim_path(root, item):
    kind, _, rest = item.partition(":")
    return Path(root) / "claims" / kind / f"{rest}.toml"


def _cross(s):
    events = {f"{v}/{e}" for v, e, _ in s.events()}
    for vid, eid, e in s.events():
        where = f"data/venues/{vid}.toml event {eid}"
        host = e.get("colocated")
        if host and host.split("/")[0] == vid:
            s.errors.append(f"{where}: an event cannot be co-located with its own venue")
        for t in e.get("tags", []):
            if t not in s.tags:
                s.errors.append(f"{where}: tag {t!r} is not in data/tags/")
    for vid, v in s.venues.items():
        for t in v.get("tags", []):
            if t not in s.tags:
                s.errors.append(f"data/venues/{vid}.toml: tag {t!r} is not in data/tags/")
    for tid, t in s.tags.items():
        if "broader" in t and t["broader"] not in s.tags:
            s.errors.append(f"data/tags/{tid}.toml: broader tag {t['broader']!r} does not exist")
    for key in s.programmes:
        if key not in events:
            s.errors.append(f"data/programmes/{key}/: no such event in data/venues/")
    for pid, p in s.pages.items():
        src = pid.split("/")[0]
        if src not in s.sources:
            s.errors.append(f"data/pages/{pid}.toml: source {src!r} is not in data/sources/")
        if not schema.ID.fullmatch(pid.split("/", 1)[1]):
            s.errors.append(f"data/pages/{pid}.toml: the file name must be lower-case words joined by hyphens")
        f = p.get("found_from")
        if f and f not in s.pages:
            s.errors.append(f"data/pages/{pid}.toml: found_from {f!r} is not a page")
        elif f and "found_from" in s.pages[f]:
            s.errors.append(f"data/pages/{pid}.toml: found_from {f!r} was itself found from another page; "
                            "leads go one step from a source's own pages")
