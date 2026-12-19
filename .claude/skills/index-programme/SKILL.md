---
name: index-programme
description: Use for a `programme:<venue>/<event>` item in qu-conf/pen. Record the official programme's count and source, index every item (title, authors, kind, session, abstract, links), then write the event's theme and tags from it.
---

# Index a programme

1. **Find the official listing**: the event site's accepted-papers or programme page, or the
   published proceedings' table of contents (ACM DL, USENIX, PMLR, LIPIcs, ACL Anthology,
   OpenReview). Prefer the most complete one that has abstracts and links. Read it raw: the
   page fetched whole with `curl`, the publisher's export, or an API (dblp for the table of
   contents, OpenReview, Crossref and OpenAlex for abstracts and DOIs). Every abstract is
   recorded in full where one is published.
2. **Count before indexing.** Set the event's `programme = { count = N, source = "<url>" }`,
   N being every item the listing contains: papers, keynotes, invited talks, tutorials,
   posters, panels. Land this first: from then on a shortfall shows. If no listing exists,
   set `programme = "unknown"`.
3. **Index every item**, in the listing's order, one JSON object per line in
   `data/programmes/<venue>/<event>/`; split a large programme by track or day
   (`01-research.jsonl`). `title`, `authors` as listed, `kind`, `session`, `abstract` as
   published, `links` (`doi`, `arxiv`, `url`, `pdf`, `openreview`, `video`, `slides`, `code`),
   `award`. Write the lines with a script from the raw listing rather than by hand, so nothing
   is retyped; check the script's output count against N.
4. **Land as you go**: a few hundred items, then `python3 -m pen land` and renew the claim.
5. **Theme and tags.** With the programme complete (or `"unknown"`), write the event's
   `theme`, a short paragraph on what that year's programme was about and what was new, and
   its `tags` (at most 8, from `data/tags/`; `[]` if none fits). Then
   `python3 -m pen done programme:<venue>/<event>`, commit and land.

Items stay as published: no rewording of titles or abstracts, and no item left out because it
seemed minor.
