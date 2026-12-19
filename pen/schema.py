"""The closed schema of the store. Every key of every record is declared here; anything else
is an error. Changing this file means migrating every existing record in the same commit
(docs/SCHEMA.md)."""

import datetime
import re

SCHEMA_VERSION = 1

UNKNOWN = "unknown"
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
EVENT_SLUG = ID
URL = re.compile(r"https?://\S+")
DBLP = re.compile(r"(conf|journals)/[A-Za-z0-9_-]+")
COUNTRY = re.compile(r"[A-Z]{2}")
TEXT_LOC = re.compile(r"(github:[\w.-]+/[\w.-]+@[\w./-]+:\S*|https?://\S+)")

VENUE_KINDS = ("conference", "symposium", "workshop", "meetup", "school")
FREQUENCIES = ("annual", "biennial", "irregular")
EVENT_STATUS = ("held", "cancelled", "planned")
MODES = ("in-person", "virtual", "hybrid", UNKNOWN)
ITEM_KINDS = ("paper", "short-paper", "poster", "demo", "keynote", "invited-talk", "tutorial",
              "panel", "talk", "other")
LINK_KEYS = ("doi", "url", "pdf", "arxiv", "openreview", "video", "slides", "code")
SOURCE_KINDS = ("blog", "site", "person", "group", "list")
MAX_VENUE_TAGS = 12
MAX_EVENT_TAGS = 8


class Invalid(Exception):
    pass


def _fail(where, msg):
    raise Invalid(f"{where}: {msg}")


def _str(where, v, pattern=None, allow_unknown=False, prose=False):
    if not isinstance(v, str) or not v.strip():
        _fail(where, "must be a non-empty string")
    body = v[:-1] if prose and v.endswith("\n") else v  # a TOML multi-line string ends in one newline
    if body != body.strip():
        _fail(where, "has surrounding whitespace")
    if not prose and "\n" in v:
        _fail(where, "must be a single line")
    if allow_unknown and v == UNKNOWN:
        return
    if pattern is not None and not pattern.fullmatch(v):
        _fail(where, f"{v!r} does not match {pattern.pattern}")


def _int(where, v, lo=None):
    if not isinstance(v, int) or isinstance(v, bool):
        _fail(where, "must be an integer")
    if lo is not None and v < lo:
        _fail(where, f"must be at least {lo}")


def _date(where, v):
    if v == UNKNOWN:
        return
    if isinstance(v, datetime.datetime) or not isinstance(v, datetime.date):
        _fail(where, 'must be a TOML date (2024-01-17) or "unknown"')


def _day(where, v):
    if isinstance(v, datetime.datetime) or not isinstance(v, datetime.date):
        _fail(where, "must be a TOML date (2026-12-19)")


def _enum(where, v, allowed):
    if v not in allowed:
        _fail(where, f"{v!r} is not one of {', '.join(allowed)}")


def _keys(where, d, required, optional):
    if not isinstance(d, dict):
        _fail(where, "must be a table")
    extra = set(d) - set(required) - set(optional)
    if extra:
        _fail(where, f"unknown key(s) {', '.join(sorted(extra))}")
    missing = [k for k in required if k not in d]
    if missing:
        _fail(where, f"missing key(s) {', '.join(missing)}")


def _list(where, v, each, max_len=None, nonempty=False, unique=False):
    if not isinstance(v, list):
        _fail(where, "must be a list")
    if nonempty and not v:
        _fail(where, "must not be empty")
    if max_len is not None and len(v) > max_len:
        _fail(where, f"has {len(v)} entries, at most {max_len} allowed")
    if unique and len(set(map(str, v))) != len(v):
        _fail(where, "has duplicate entries")
    for i, x in enumerate(v):
        each(f"{where}[{i}]", x)


def _tags(where, v, cap):
    _list(where, v, lambda w, x: _str(w, x, ID), max_len=cap, unique=True)


# ---- venues and events -------------------------------------------------------------------

def check_name(where, d):
    _keys(where, d, ("acronym", "name"), ("from", "to"))
    _str(f"{where}.acronym", d["acronym"])
    _str(f"{where}.name", d["name"])
    for k in ("from", "to"):
        if k in d:
            _int(f"{where}.{k}", d[k], 1800)


def check_place(where, v):
    if v == UNKNOWN:
        return
    _keys(where, v, ("city", "country"), ())
    _str(f"{where}.city", v["city"], allow_unknown=True)
    _str(f"{where}.country", v["country"], COUNTRY, allow_unknown=True)


def check_programme_ref(where, d):
    if d == UNKNOWN:  # looked, and there is no official listing to count
        return
    if not isinstance(d, dict):
        _fail(where, 'must be { count, source } or "unknown"')
    _keys(where, d, ("count", "source"), ())
    _int(f"{where}.count", d["count"], 0)
    _str(f"{where}.source", d["source"], URL)


EVENT_REQUIRED = ("year", "status")
EVENT_OPTIONAL = ("slug", "ordinal", "start", "end", "place", "mode", "url", "colocated",
                  "tags", "theme", "programme")
EVENT_DETAILS = ("start", "end", "place", "mode", "url")  # completing the venue fills these
EVENT_READING = ("theme", "tags")  # indexing the programme fills these, from the programme


def event_id(e):
    return f"{e['year']}-{e['slug']}" if "slug" in e else str(e["year"])


def check_event(where, e):
    _keys(where, e, EVENT_REQUIRED, EVENT_OPTIONAL)
    _int(f"{where}.year", e["year"], 1800)
    _enum(f"{where}.status", e["status"], EVENT_STATUS)
    if "slug" in e:
        _str(f"{where}.slug", e["slug"], EVENT_SLUG)
    if "ordinal" in e:
        _int(f"{where}.ordinal", e["ordinal"], 1)
    for k in ("start", "end"):
        if k in e:
            _date(f"{where}.{k}", e[k])
    if isinstance(e.get("start"), datetime.date) and isinstance(e.get("end"), datetime.date):
        if e["end"] < e["start"]:
            _fail(where, "ends before it starts")
    if "place" in e:
        check_place(f"{where}.place", e["place"])
    if "mode" in e:
        _enum(f"{where}.mode", e["mode"], MODES)
    if "url" in e:
        _str(f"{where}.url", e["url"], URL, allow_unknown=True)
    if "colocated" in e:
        _str(f"{where}.colocated", e["colocated"], re.compile(r"[a-z0-9-]+/[0-9]{4}(-[a-z0-9-]+)?"))
    if "tags" in e:
        _tags(f"{where}.tags", e["tags"], MAX_EVENT_TAGS)
    if "theme" in e:
        _str(f"{where}.theme", e["theme"], prose=True)
    if "programme" in e:
        check_programme_ref(f"{where}.programme", e["programme"])


VENUE_REQUIRED = ("schema", "id", "kind", "names")
VENUE_OPTIONAL = ("organisers", "homepage", "dblp", "frequency", "tags", "overview", "event")


def check_venue(where, v, stem):
    _keys(where, v, VENUE_REQUIRED, VENUE_OPTIONAL)
    if v["schema"] != SCHEMA_VERSION:
        _fail(f"{where}.schema", f"must be {SCHEMA_VERSION}")
    _str(f"{where}.id", v["id"], ID)
    if v["id"] != stem:
        _fail(f"{where}.id", f"must equal the file name {stem!r}")
    _enum(f"{where}.kind", v["kind"], VENUE_KINDS)
    _list(f"{where}.names", v["names"], check_name, nonempty=True)
    if "organisers" in v:
        _list(f"{where}.organisers", v["organisers"], lambda w, x: _str(w, x), unique=True)
    if "homepage" in v:
        _str(f"{where}.homepage", v["homepage"], URL, allow_unknown=True)
    if "dblp" in v:
        _str(f"{where}.dblp", v["dblp"], DBLP, allow_unknown=True)
    if "frequency" in v:
        _enum(f"{where}.frequency", v["frequency"], FREQUENCIES)
    if "tags" in v:
        _tags(f"{where}.tags", v["tags"], MAX_VENUE_TAGS)
    if "overview" in v:
        _str(f"{where}.overview", v["overview"], prose=True)
    events = v.get("event", [])
    _list(f"{where}.event", events, check_event)
    ids = [event_id(e) for e in events]
    if len(set(ids)) != len(ids):
        _fail(f"{where}.event", "has duplicate event identifiers")
    if ids != sorted(ids):
        _fail(f"{where}.event", "events must be in chronological order")


# ---- programme items ---------------------------------------------------------------------

ITEM_REQUIRED = ("title", "authors", "kind")
ITEM_OPTIONAL = ("session", "abstract", "links", "award")


def check_item(where, d):
    _keys(where, d, ITEM_REQUIRED, ITEM_OPTIONAL)
    _str(f"{where}.title", d["title"])
    _list(f"{where}.authors", d["authors"], lambda w, x: _str(w, x))
    _enum(f"{where}.kind", d["kind"], ITEM_KINDS)
    for k in ("session", "award"):
        if k in d:
            _str(f"{where}.{k}", d[k])
    if "abstract" in d:
        _str(f"{where}.abstract", d["abstract"], prose=True)
    if "links" in d:
        links = d["links"]
        _keys(f"{where}.links", links, (), LINK_KEYS)
        for k, x in links.items():
            if k == "doi":
                _str(f"{where}.links.doi", x, re.compile(r"10\.\d{4,9}/\S+"))
            elif k == "arxiv":
                _str(f"{where}.links.arxiv", x, re.compile(r"\d{4}\.\d{4,5}(v\d+)?|[a-z-]+(\.[A-Z]{2})?/\d{7}"))
            else:
                _str(f"{where}.links.{k}", x, URL)


# ---- sources, pages, tags, claims --------------------------------------------------------

SOURCE_REQUIRED = ("schema", "id", "name", "kind", "url", "how")
SOURCE_OPTIONAL = ("text", "enumerated")


def check_source(where, d, stem):
    _keys(where, d, SOURCE_REQUIRED, SOURCE_OPTIONAL)
    if d["schema"] != SCHEMA_VERSION:
        _fail(f"{where}.schema", f"must be {SCHEMA_VERSION}")
    _str(f"{where}.id", d["id"], ID)
    if d["id"] != stem:
        _fail(f"{where}.id", f"must equal the file name {stem!r}")
    _str(f"{where}.name", d["name"])
    _enum(f"{where}.kind", d["kind"], SOURCE_KINDS)
    _str(f"{where}.url", d["url"], URL)
    _str(f"{where}.how", d["how"], prose=True)
    if "text" in d:
        _str(f"{where}.text", d["text"], TEXT_LOC)
    if "enumerated" in d:
        _day(f"{where}.enumerated", d["enumerated"])


MENTION = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(/[0-9]{4}(-[a-z0-9-]+)?)?")
PAGE_REQUIRED = ("schema", "url")
PAGE_OPTIONAL = ("title", "text", "found_from", "mined", "mentions")


def check_page(where, d):
    _keys(where, d, PAGE_REQUIRED, PAGE_OPTIONAL)
    if d["schema"] != SCHEMA_VERSION:
        _fail(f"{where}.schema", f"must be {SCHEMA_VERSION}")
    _str(f"{where}.url", d["url"], URL)
    if "title" in d:
        _str(f"{where}.title", d["title"])
    if "text" in d:
        _str(f"{where}.text", d["text"], TEXT_LOC)
    if "found_from" in d:
        _str(f"{where}.found_from", d["found_from"], re.compile(r"[a-z0-9-]+/[a-z0-9-]+"))
    if "mined" in d:
        _day(f"{where}.mined", d["mined"])
    if "mentions" in d:
        if "mined" not in d:
            _fail(where, "has mentions but no mined date")
        _list(f"{where}.mentions", d["mentions"], lambda w, x: _str(w, x, MENTION), unique=True)


TAG_REQUIRED = ("id", "label", "description")
TAG_OPTIONAL = ("broader",)
CLAIM_REQUIRED = ("item", "by", "at")


def check_tag(where, d, stem):
    _keys(where, d, TAG_REQUIRED, TAG_OPTIONAL)
    _str(f"{where}.id", d["id"], ID)
    if d["id"] != stem:
        _fail(f"{where}.id", f"must equal the file name {stem!r}")
    _str(f"{where}.label", d["label"])
    _str(f"{where}.description", d["description"], prose=True)
    if "broader" in d:
        _str(f"{where}.broader", d["broader"], ID)


def check_claim(where, d):
    _keys(where, d, CLAIM_REQUIRED, ())
    _str(f"{where}.item", d["item"])
    _str(f"{where}.by", d["by"])
    if not isinstance(d["at"], datetime.datetime) or d["at"].tzinfo is None:
        _fail(f"{where}.at", "must be a TOML offset datetime (2026-12-19T12:00:00Z)")
