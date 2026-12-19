"""Stage the store as Markdown pages and JSON exports for Zensical. Every page is generated
from the data: change the data or this file, never a staged page."""

import datetime
import json
import shutil
from collections import defaultdict
from pathlib import Path

from . import queue, schema
from .cli import status_data

SITE_URL = "https://conf.spin.systems/listings/"
SPLIT = 300  # an event programme longer than this gets one page per programme file

ESC = str.maketrans({c: "\\" + c for c in "\\`*_[]#|"} | {"<": "&lt;", ">": "&gt;"})


def md(text):
    """Text as literal Markdown inline content."""
    return " ".join(str(text).split()).translate(ESC)


def para(text):
    """Prose as literal Markdown paragraphs."""
    blocks = [b for b in str(text).strip().split("\n\n") if b.strip()]
    return "\n\n".join(md(b) for b in blocks)


def front(title, description):
    return f'---\ntitle: "{title.replace(chr(34), "")}"\ndescription: "{description.replace(chr(34), "")}"\n---\n\n'


def name_at(v, year=None):
    names = v["names"]
    if year is not None:
        for n in reversed(names):
            if n.get("from", 0) <= year <= n.get("to", 9999):
                return n
    return names[-1]


def dates(e):
    s, t = e.get("start"), e.get("end")
    if s is None:
        return ""
    if s == schema.UNKNOWN:
        return "unknown"
    if t in (None, schema.UNKNOWN) or t == s:
        return s.isoformat()
    return f"{s.isoformat()} – {t.isoformat()}"


def place(e):
    p = e.get("place")
    if p is None:
        return ""
    if p == schema.UNKNOWN:
        return "unknown"
    return f"{p['city']}, {p['country']}"


def tag_links(tags, depth):
    up = "../" * depth
    return ", ".join(f"[{t}]({up}tags/{t}/index.md)" for t in tags)


def jsonable(x):
    if isinstance(x, (datetime.date, datetime.datetime)):
        return x.isoformat()
    if isinstance(x, dict):
        return {k: jsonable(v) for k, v in x.items()}
    if isinstance(x, list):
        return [jsonable(v) for v in x]
    return x


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jsonable(obj), ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")


def item_md(it):
    authors = ", ".join(md(a) for a in it["authors"])
    links = " ".join(f"[{k}]({('https://doi.org/' + v) if k == 'doi' else ('https://arxiv.org/abs/' + v) if k == 'arxiv' else v})"
                     for k, v in sorted(it.get("links", {}).items()))
    head = f"- **{md(it['title'])}**"
    if it["kind"] != "paper":
        head += f" ({it['kind']})"
    if it.get("award"):
        head += f" · {md(it['award'])}"
    lines = [head]
    if authors:
        lines.append(f"  {authors}")
    if links:
        lines.append(f"  {links}")
    if it.get("abstract"):
        lines.append(f'  <details markdown="1"><summary>Abstract</summary>\n\n  {md(it["abstract"])}\n\n  </details>')
    return "\n".join(lines)


def programme_md(items):
    out, session = [], None
    for it in items:
        s = it.get("session")
        if s != session:
            out.append(f"\n### {md(s)}\n" if s else "\n### Other\n")
            session = s
        out.append(item_md(it))
    return "\n".join(out)


def stage(s, docs, root, today=None):
    """Write every page and export of the store into docs/, with the queue as of today (the
    commit's date, so a commit always builds the same site). Returns the llms.txt sections."""
    if docs.exists():
        shutil.rmtree(docs)
    docs.mkdir(parents=True)
    shutil.copytree(root / "site" / "assets", docs / "assets")
    cfg = queue.settings(root)
    st = status_data(s, cfg["lease_minutes"], queue.items(s, today, cfg.get("reenumerate_days", 0)))
    counts = st["store"]
    venue_pages = []

    by_tag = defaultdict(lambda: {"venues": [], "events": []})
    by_year = defaultdict(list)
    hosted = defaultdict(list)
    for vid, eid, e in s.events():
        if "colocated" in e:
            hosted[e["colocated"]].append(f"{vid}/{eid}")
    for vid, v in sorted(s.venues.items()):
        n = name_at(v)
        events = v.get("event", [])
        for t in v.get("tags", []):
            by_tag[t]["venues"].append(vid)
        desc = f"{n['acronym']}, {n['name']}: every recorded event, with dates, places and programmes."
        lines = [front(n["acronym"], desc), f"# {md(n['acronym'])}: {md(n['name'])}\n"]
        meta = [f"**Kind:** {v['kind']}"]
        if len(v["names"]) > 1:
            meta.append("**Names:** " + "; ".join(
                f"{md(x['acronym'])}, {md(x['name'])} ({x.get('from', '?')}–{x.get('to', '')})" for x in v["names"]))
        if v.get("organisers"):
            meta.append("**Organisers:** " + ", ".join(md(o) for o in v["organisers"]))
        if v.get("frequency"):
            meta.append(f"**Frequency:** {v['frequency']}")
        if v.get("homepage") not in (None, schema.UNKNOWN):
            meta.append(f"**Homepage:** <{v['homepage']}>")
        if v.get("dblp") not in (None, schema.UNKNOWN):
            meta.append(f"**dblp:** [{v['dblp']}](https://dblp.org/db/{v['dblp']}/index.html)")
        if v.get("tags"):
            meta.append("**Tags:** " + tag_links(v["tags"], 2))
        lines.append("  \n".join(meta) + "\n")
        if v.get("overview"):
            lines.append("## Overview\n\n" + para(v["overview"]) + "\n")
        lines.append("## Events\n\n| Event | Dates | Place | Mode | Programme |\n|---|---|---|---|---|")
        for e in events:
            eid = schema.event_id(e)
            n_items = len(s.programmes.get(f"{vid}/{eid}", ()))
            ref = e.get("programme")
            prog = ("no listing" if ref == schema.UNKNOWN else f"{n_items}/{ref['count']}" if ref
                    else (str(n_items) if n_items else ""))
            status = "" if e["status"] == "held" else f" ({e['status']})"
            lines.append(f"| [{eid}]({eid}/index.md){status} | {dates(e)} | {md(place(e))} | {e.get('mode', '')} | {prog} |")
            by_year[e["year"]].append((e.get("start") if isinstance(e.get("start"), datetime.date) else datetime.date(e["year"], 12, 31), vid, eid, e))
            for t in e.get("tags", []):
                by_tag[t]["events"].append(f"{vid}/{eid}")
            _event_page(s, docs, vid, v, e, hosted)
        (docs / "venues" / vid).mkdir(parents=True, exist_ok=True)
        (docs / "venues" / vid / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        venue_pages.append((f"venues/{vid}/index.md", desc))
        dump(docs / "data" / "venues" / f"{vid}.json", v)

    # venue index
    rows = ["| Venue | Name | Kind | Years | Events | Tags |", "|---|---|---|---|---|---|"]
    summary = []
    for vid, v in sorted(s.venues.items()):
        n = name_at(v)
        years = [e["year"] for e in v.get("event", [])]
        span = f"{min(years)}–{max(years)}" if years else ""
        rows.append(f"| [{md(n['acronym'])}]({vid}/index.md) | {md(n['name'])} | {v['kind']} | {span} | {len(years)} | {', '.join(v.get('tags', []))} |")
        summary.append({"id": vid, "acronym": n["acronym"], "name": n["name"], "kind": v["kind"],
                        "years": sorted(years), "tags": v.get("tags", [])})
    (docs / "venues").mkdir(exist_ok=True)
    (docs / "venues" / "index.md").write_text(
        front("Venues", "Every venue in the listings, A to Z.") + "# Venues\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    dump(docs / "data" / "index.json", {"schema": schema.SCHEMA_VERSION, "venues": summary})

    # tags
    trows = ["| Tag | Description | Venues | Events |", "|---|---|---|---|"]
    for tid, t in sorted(s.tags.items()):
        u = by_tag[tid]
        trows.append(f"| [{md(t['label'])}]({tid}/index.md) | {md(t['description'])} | {len(u['venues'])} | {len(u['events'])} |")
        page = [front(t["label"], f"Venues and events tagged {t['label']}."), f"# {md(t['label'])}\n", para(t["description"]) + "\n"]
        if "broader" in t:
            page.append(f"Part of [{t['broader']}](../{t['broader']}/index.md).\n")
        page.append("## Venues\n")
        page += [f"- [{vid}](../../venues/{vid}/index.md)" for vid in sorted(u["venues"])] or ["None yet."]
        page.append("\n## Events\n")
        page += [f"- [{x}](../../venues/{x}/index.md)" for x in sorted(u["events"])] or ["None yet."]
        (docs / "tags" / tid).mkdir(parents=True, exist_ok=True)
        (docs / "tags" / tid / "index.md").write_text("\n".join(page) + "\n", encoding="utf-8")
    (docs / "tags").mkdir(exist_ok=True)
    (docs / "tags" / "index.md").write_text(
        front("Tags", "The closed vocabulary of topics used for discovery.") + "# Tags\n\n" + "\n".join(trows) + "\n", encoding="utf-8")

    # years
    yrows = ["| Year | Events |", "|---|---|"]
    for y in sorted(by_year, reverse=True):
        evs = sorted(by_year[y], key=lambda x: (x[0], x[1], x[2]))
        yrows.append(f"| [{y}]({y}/index.md) | {len(evs)} |")
        page = [front(str(y), f"Every recorded event in {y}, by date."), f"# {y}\n",
                "| Event | Dates | Place |", "|---|---|---|"]
        for _, vid, eid, e in evs:
            page.append(f"| [{md(name_at(s.venues[vid], y)['acronym'])} {eid}](../../venues/{vid}/{eid}/index.md) | {dates(e)} | {md(place(e))} |")
        (docs / "years" / str(y)).mkdir(parents=True, exist_ok=True)
        (docs / "years" / str(y) / "index.md").write_text("\n".join(page) + "\n", encoding="utf-8")
    (docs / "years").mkdir(exist_ok=True)
    (docs / "years" / "index.md").write_text(
        front("Years", "Events by year.") + "# Years\n\n" + "\n".join(yrows) + "\n", encoding="utf-8")

    # progress
    q = st["queue"]
    prog = [front("Progress", "How far the listings have got, and what the queue holds."), "# Progress\n",
            "Counted from the data at this publication.\n",
            "| | Done | Of |", "|---|---|---|",
            f"| Sources enumerated | {counts['sources_enumerated']} | {counts['sources']} |",
            f"| Pages mined | {counts['pages_mined']} | {counts['pages']} |",
            f"| Venues | {counts['venues']} | |",
            f"| Events | {counts['events']} | |",
            f"| Programmes with an official count | {counts['programmes_with_count']} | {counts['events_held']} |",
            f"| Programmes with no official listing | {counts['programmes_unlisted']} | |",
            f"| Programme items indexed | {counts['programme_items']} | {counts['programme_items_declared']} |",
            f"| Mentions recorded | {counts['mentions']} | |",
            f"| Tags | {counts['tags']} | |",
            "\n## Queue\n", "| Kind | Items |", "|---|---|"]
    prog += [f"| {k} | {q.get(k, 0)} |" for k in queue.KINDS]
    (docs / "progress").mkdir(exist_ok=True)
    (docs / "progress" / "index.md").write_text("\n".join(prog) + "\n", encoding="utf-8")
    dump(docs / "data" / "progress.json", {"queue": q, "store": counts})

    (docs / "index.md").write_text(
        front("Listings", "Conferences and workshops met in Louis Maddox's reading: every year each "
              "was held, with its dates, place and full programme.")
        + "# Listings\n\n"
        f'<p class="tally"><span><b>{counts["venues"]}</b> venues</span> <span><b>{counts["events"]}</b> events</span> '
        f'<span><b>{counts["programme_items"]}</b> programme items</span></p>\n\n'
        '<div class="doors" markdown>\n\n'
        "[Venues<span>A to Z</span>](venues/index.md)\n"
        "[Years<span>by date held</span>](years/index.md)\n"
        "[Tags<span>by topic</span>](tags/index.md)\n\n"
        "</div>\n\n"
        f"[Progress](progress/index.md) · [llms.txt]({SITE_URL}llms.txt) · "
        f"[JSON]({SITE_URL}data/index.json) · [Data on GitHub](https://github.com/qu-conf/pen)\n"
        "{ .quiet }\n",
        encoding="utf-8")
    return venue_pages


def _event_page(s, docs, vid, v, e, hosted):
    eid = schema.event_id(e)
    key = f"{vid}/{eid}"
    n = name_at(v, e["year"])
    title = f"{n['acronym']} {eid}"
    items = s.programmes.get(key, [])
    out = [front(title, f"{n['acronym']} {eid}: dates, place and programme."), f"# {md(title)}\n"]
    meta = [f"**Venue:** [{md(n['name'])}](../index.md)", f"**Status:** {e['status']}"]
    if e.get("ordinal"):
        meta.append(f"**Edition:** {e['ordinal']}")
    if dates(e):
        meta.append(f"**Dates:** {dates(e)}")
    if place(e):
        meta.append(f"**Place:** {md(place(e))}")
    if e.get("mode"):
        meta.append(f"**Mode:** {e['mode']}")
    if e.get("url") not in (None, schema.UNKNOWN):
        meta.append(f"**Website:** <{e['url']}>")
    if e.get("colocated"):
        h = e["colocated"]
        meta.append(f"**Co-located with:** [{h}](../../../venues/{h}/index.md)")
    if hosted.get(key):
        meta.append("**Co-located events:** " + ", ".join(f"[{x}](../../../venues/{x}/index.md)" for x in sorted(hosted[key])))
    if e.get("tags"):
        meta.append("**Tags:** " + tag_links(e["tags"], 3))
    out.append("  \n".join(meta) + "\n")
    if e.get("theme"):
        out.append("## Theme\n\n" + para(e["theme"]) + "\n")
    ref = e.get("programme")
    if ref or items:  # "unknown" is truthy: the page says no listing was found
        out.append("## Programme\n")
        if ref == schema.UNKNOWN:
            out.append("No official programme listing was found.\n")
        elif ref:
            out.append(f"{len(items)} of {ref['count']} items indexed, from <{ref['source']}>.\n")
        d = docs / "venues" / vid / eid
        if len(items) > SPLIT:
            files = sorted((s.root / "data" / "programmes" / vid / eid).glob("*.jsonl"))
            start = 0
            for f in files:
                k = len([ln for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()])
                part = items[start:start + k]
                start += k
                out.append(f"- [{f.stem}]({f.stem}/index.md): {k} items")
                (d / f.stem).mkdir(parents=True, exist_ok=True)
                (d / f.stem / "index.md").write_text(
                    front(f"{title}: {f.stem}", f"{title} programme, part {f.stem}.")
                    + f"# {md(title)}: {md(f.stem)}\n" + programme_md(part) + "\n", encoding="utf-8")
        else:
            out.append(programme_md(items))
        dump(docs / "data" / "programmes" / vid / f"{eid}.json", items)
    d = docs / "venues" / vid / eid
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("\n".join(out) + "\n", encoding="utf-8")


CONFIG = '''[project]
site_name = "conf⠶listings"
site_description = "Conference and workshop listings with full programmes."
site_url = "{site_url}"
docs_dir = "docs"
site_dir = "site"
copyright = '<a href="https://conf.spin.systems/">conf.spin.systems</a> · <a href="https://github.com/qu-conf/pen">qu-conf/pen</a>'
extra_css = ["assets/site.css?v={css_version}"]
nav = [
  {{ "Home" = "index.md" }},
  {{ "Venues" = "venues/index.md" }},
  {{ "Years" = "years/index.md" }},
  {{ "Tags" = "tags/index.md" }},
  {{ "Progress" = "progress/index.md" }},
]

[project.theme]
font = false
features = ["navigation.top", "toc.follow", "search.highlight"]

[project.theme.palette]
scheme = "default"
primary = "custom"
accent = "custom"

[project.extra]
homepage = "https://conf.spin.systems/"
generator = false

[project.markdown_extensions.toc]
permalink = true
[project.markdown_extensions.tables]
[project.markdown_extensions.md_in_html]
[project.markdown_extensions.attr_list]
[project.markdown_extensions.sane_lists]

[project.plugins.search]

[project.plugins.llmstxt]
full_output = "llms-full.txt"
markdown_description = """
Conference and workshop listings: each venue with every year it was held, dates, places,
themes, tags and full programmes. Each link below is the Markdown version of a page; the whole
store is also available as JSON at {site_url}data/index.json.
"""

[project.plugins.llmstxt.sections]
{sections}
'''


def config(venue_pages, site_url=SITE_URL):
    def entry(path, desc):
        return "  { " + json.dumps(path) + " = " + json.dumps(desc) + " },"
    overview = [("index.md", "The listings' home: counts, and the ways in."),
                ("venues/index.md", "Every venue in the listings, A to Z."),
                ("years/index.md", "Events by year."),
                ("tags/index.md", "The closed vocabulary of topics used for discovery."),
                ("progress/index.md", "How far the listings have got, and what the queue holds.")]
    sections = '"Overview" = [\n' + "\n".join(entry(*x) for x in overview) + "\n]\n"
    if venue_pages:
        sections += '"Venues" = [\n' + "\n".join(entry(*x) for x in venue_pages) + "\n]\n"
    import hashlib
    css = (Path(__file__).resolve().parent.parent / "site" / "assets" / "site.css").read_bytes()
    return CONFIG.format(site_url=site_url, sections=sections, css_version=hashlib.sha256(css).hexdigest()[:8])
