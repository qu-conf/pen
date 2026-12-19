---
name: mine-page
description: Use for a `page:<source>/<slug>` item in qu-conf/pen. Read the whole raw page and record every venue and event it mentions, and its leads, checked line by line against `pen scan`.
---

# Mine a page

Mining reads a page whole and records every venue or event it refers to, so that each can be
completed and indexed. It fails by dropping things, so the reading is checked mechanically.

1. **Get the raw text.** From the page's `text` (a file in a git repository, read from a clone),
   else the whole page fetched with `curl` and saved to a file. Never a web-fetch answer. A
   cited paper's metadata comes from its DOI (Crossref), arXiv (export.arxiv.org) or dblp. Read the source's `how` for what belongs to the page (for exp, the post,
   its prolegomenon, and the metadata of the paper it is about).
2. **Read it through, in order**, including references, footnotes, link targets and figure
   captions. Each venue or event met is a mention:
   - an event when the page or its link gives the year (`SOSP 1993`, a DOI or URL of a
     proceedings paper, `usenix.org/conference/nsdi22/...`): `sosp/1993`, `nsdi/2022`;
   - a venue alone when no year is given: `popl`;
   - a paper the page cites counts through the venue it appeared at; a preprint counts only if
     its own metadata (the arXiv comments or journal-ref, a DOI) names a venue;
   - a co-located workshop is its own venue (`popl/2024` is not `pldi-workshop/2024`).
   Journals are not venues; leave them out.
3. **Identify each venue.** Look in `data/venues/` first (`grep -ril` the acronym and the
   full name across files, since NIPS is `neurips`), and use the existing id. A new venue's id
   is its current acronym in lower case, words joined by hyphens; find its current name before
   choosing it. The venue file itself is a later `venue:` item: do not create it here.
4. **Check against the scan.** `python3 -m pen scan FILE` prints every line that might name
   a venue. Account for every one: it is covered by a mention, or it plainly is not a venue
   (a journal, a company, a year in prose). Add whatever you missed.
5. **Record leads.** A page this one links to that will name further venues (a CV, a
   publication list, a group's or speaker's page) becomes a page record of the same source:
   `data/pages/<source>/<slug>.toml` with `schema`, `url`, `title` and `found_from =
   "<source>/<this slug>"`. Not for a page that is itself a lead (leads go one step), and not
   for a venue's own site, which is a mention.
6. **Write it.** In the page record, `mentions` lists every mention once, in the order first
   met, and `mined` is today. Commit as `Mine page:<source>/<slug> (N mentions, M leads)` with
   `python3 -m pen done page:<source>/<slug>`, and land.

A page with no venue at all is mined with `mentions = []`.
