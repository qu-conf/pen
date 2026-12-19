---
name: index-programme
description: Use for a `programme:<venue>/<event>` item in qu-conf/pen. From the event's own website, fill in the event's dates, place, mode and address, record the programme's size, index every item on it (title, authors, kind, session, abstract, links), then write the event's theme and tags.
---

# Index a programme

Everything about one event comes from **the event's own website**, its `url`: the
accepted-papers, programme or schedule page, and each paper's or talk's own page where the
programme links to it. If `url` is absent, find the event's site first: the venue's
`homepage`, its list of past editions, or the conference organiser's archive
(conf.researchr.org, usenix.org/conference, the society's site).

1. **The event.** From its website: `url`, `start`, `end`, `place` (city and ISO country
   code), `mode`. A value the site does not give and no other page of the event gives is
   `"unknown"`: write it, do not release the item for it. Before 2020, an event held at a
   named venue with no mention of remote attendance is `in-person`.
2. **Count before indexing.** Fetch the programme page whole (`curl`, saved to a file) and
   count every item on it: papers, keynotes, invited talks, tutorials, posters, demos,
   panels. Set `programme = { count = N, source = "<that page's address>" }` and land
   this at once: from then on a shortfall shows. If the site has no programme at all (some
   old sites are gone: try the Internet Archive's copy of the site's address), set
   `programme = "unknown"`.
3. **Index every item**, in the programme's order, one JSON object per line in
   `data/programmes/<venue>/<event>/`; a large programme is split by track or day
   (`01-research.jsonl`). Write the lines with a script that parses the saved page, never by
   retyping. `title` and `authors` as listed, `kind`, `session`, `abstract` as published
   (from the item's own page on the site, or the paper's DOI page it links to), `links`
   (`doi`, `url`, `pdf`, `arxiv`, `openreview`, `video`, `slides`, `code`) as the site gives
   them, `award`. Check the script's line count against N.
4. **Land as you go**: a few hundred items at a time, then `python3 -m pen land` and renew
   with `python3 -m pen claim ITEM`.
5. **Theme and tags.** With the programme in, write the event's `theme`, a short paragraph on
   what that year's programme was about and what was new, and its `tags` (at most 8, from
   `data/tags/`; `[]` if none fits). Then `python3 -m pen done programme:<venue>/<event>`,
   commit (`Index programme:popl/2024 (120 of 120)`) and land.

Items stay as published: titles and abstracts unchanged, and no item left out because it
seemed minor.
