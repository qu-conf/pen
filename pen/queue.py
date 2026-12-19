"""The queue, computed from the store. Nothing here is written by hand: an item exists while the
data shows something missing, and disappears when it is filled in."""

import datetime
import tomllib
from collections import Counter
from dataclasses import dataclass

from . import schema
from .store import ROOT

KINDS = ("source", "page", "venue", "programme")

# The order work is taken in. A venue whose file or events are missing comes before the
# programmes, because programmes need events to exist; a venue that only lacks its own details
# (overview, tags, homepage) comes after them, so the papers are never held up behind it.
RANK = {"source": 0, "page": 1, "venue-events": 2, "programme": 3, "venue": 4}


@dataclass(frozen=True)
class Item:
    id: str
    kind: str
    why: str
    weight: int  # higher first within a rank: pages' mentions, then (for an event) recency
    rank: int = -1

    def sort_key(self):
        return (self.rank if self.rank >= 0 else RANK[self.kind], -self.weight, self.id)


def settings(root=ROOT):
    with (root / "swarm.toml").open("rb") as f:
        return tomllib.load(f)


def mention_counts(store):
    """How many pages mention each venue and each event."""
    venue, event = Counter(), Counter()
    for p in store.pages.values():
        for m in p.get("mentions", []):
            v, _, e = m.partition("/")
            venue[v] += 1
            if e:
                event[m] += 1
    return venue, event


def venue_gaps(store, vid, v, mentioned_events):
    """What is missing from one venue's file, as short phrases, and whether any of it is an
    event that must exist before its programme can be indexed."""
    gaps, blocking = [], False
    have = {schema.event_id(e) for e in v.get("event", [])}
    missing = sorted(e.split("/", 1)[1] for e in mentioned_events if e.split("/", 1)[1] not in have)
    if missing:
        gaps.append("mentioned events missing: " + ", ".join(missing))
        blocking = True
    events = v.get("event", [])
    if not events:
        gaps.append("no events")
        blocking = True
    if v.get("frequency") == "annual" and events:
        years = {e["year"] for e in events}
        holes = [y for y in range(min(years), max(years) + 1) if y not in years]
        if holes:
            gaps.append("years missing: " + ", ".join(map(str, holes)))
            blocking = True
    for k in ("overview", "tags", "frequency", "homepage", "dblp"):
        if k not in v:
            gaps.append(f"no {k}")
    return gaps, blocking


def event_gaps(e):
    """What one event lacks; filled by its programme item, from the event's own website."""
    need = schema.EVENT_DETAILS if e["status"] == "held" else ("url",)
    return [k for k in need if k not in e]


def items(store, today=None, stale_days=0):
    """Every piece of work the data implies. A source also comes back stale_days after it was
    last enumerated (when today is given), so pages published since are listed."""
    out = []
    for sid, s in store.sources.items():
        if "enumerated" not in s:
            out.append(Item(f"source:{sid}", "source", "list every page of this source", 1))
        elif today is not None and stale_days and (today - s["enumerated"]).days >= stale_days:
            out.append(Item(f"source:{sid}", "source",
                            f"list pages added since {s['enumerated'].isoformat()} (keep every existing page file)", 1))
    for pid, p in store.pages.items():
        if "mined" not in p:
            out.append(Item(f"page:{pid}", "page", "read the whole page, record every venue it mentions", 1))
    vcount, ecount = mention_counts(store)
    by_venue = {}
    for m in ecount:
        by_venue.setdefault(m.split("/")[0], set()).add(m)
    for vid in sorted(set(vcount) | set(store.venues)):
        if vid not in store.venues:
            out.append(Item(f"venue:{vid}", "venue", "no venue file yet", vcount[vid], RANK["venue-events"]))
            continue
        gaps, blocking = venue_gaps(store, vid, store.venues[vid], by_venue.get(vid, ()))
        if gaps:
            rank = RANK["venue-events"] if blocking else RANK["venue"]
            out.append(Item(f"venue:{vid}", "venue", "; ".join(gaps), vcount[vid], rank))
    for vid, eid, e in store.events():
        key = f"{vid}/{eid}"
        details = event_gaps(e)
        whys = []
        if e["status"] == "held":
            have = len(store.programmes.get(key, ()))
            ref = e.get("programme")
            reading = [k for k in schema.EVENT_READING if k not in e]
            if ref is None:
                whys.append("find the programme on the event's website; record its count and address")
            elif ref != schema.UNKNOWN and have < ref["count"]:
                whys.append(f"{have} of {ref['count']} items indexed")
            elif reading:
                whys.append(f"programme complete; write the event's {' and '.join(reading)} from it")
        if details:
            whys.append("event details missing: " + ", ".join(details))
        if not whys:
            continue
        # events a page names come first, then the most recent
        weight = ecount[key] * 10000 + e["year"]
        out.append(Item(f"programme:{key}", "programme", "; ".join(whys), weight))
    return sorted(out, key=Item.sort_key)


def consistency_errors(store):
    """Errors that only show up across files: an over-full programme, a missing host event."""
    errs = []
    events = {f"{v}/{e}" for v, e, _ in store.events()}
    for vid, eid, e in store.events():
        key = f"{vid}/{eid}"
        ref = e.get("programme")
        have = len(store.programmes.get(key, ()))
        if ref == schema.UNKNOWN and have:
            errs.append(f"data/venues/{vid}.toml event {eid}: programme items exist but programme is \"unknown\"")
        elif ref is not None and ref != schema.UNKNOWN and have > ref["count"]:
            errs.append(f"data/programmes/{key}/: {have} items but programme.count is {ref['count']}")
        if ref is None and have:
            errs.append(f"data/venues/{vid}.toml event {eid}: programme items exist but no programme count")
        host = e.get("colocated")
        if host and host not in events:
            errs.append(f"data/venues/{vid}.toml event {eid}: colocated {host!r} is not an event in the store")
    return errs


# ---- claims (leases) ---------------------------------------------------------------------

def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def lease_state(claim, minutes, t=None):
    t = t or now()
    age = (t - claim["at"]).total_seconds() / 60
    return ("live" if age < minutes else "lapsed"), int(age)


def view(store, root=ROOT, t=None):
    """The queue as the swarm sees it now: items(store) with today's date and the settings."""
    cfg = settings(root)
    t = t or now()
    return items(store, t.date(), cfg.get("reenumerate_days", 0))


def available(store, minutes, t=None):
    """Queue items nobody holds a live lease on."""
    held = {i for i, c in store.claims.items() if lease_state(c, minutes, t)[0] == "live"}
    return [it for it in view(store, store.root, t) if it.id not in held]
