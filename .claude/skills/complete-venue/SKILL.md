---
name: complete-venue
description: Use for a `venue:<id>` item in qu-conf/pen. Create or complete a venue file - names through its history, every event with dates, place, mode and url, overview, tags - from primary sources.
---

# Complete a venue

The item's reason lists what is missing. Fill it from primary sources, read raw: the venue's
and each event's own site, its dblp index (`dblp.org/db/conf/<key>/`, which lists every
proceedings volume; `dblp.org/search/venue/api` finds the key), the publisher's proceedings pages, and the steering committee's or
society's history page. An encyclopaedia article is a lead to these, not a source of record.

1. **The venue.** `kind`, every name it has carried with the years (`names`, oldest first; a
   rename is the same venue), `organisers`, `homepage`, `dblp`, `frequency`.
2. **Every event**, from the first to the latest announced, in chronological order: `year`,
   `status`, `ordinal` when numbered, and for a held event `start`, `end`, `place` (city and
   ISO country code), `mode`, `url`. For an annual venue every year between the first and the
   last is an event; a year it did not meet is `status = "cancelled"` only if it was announced
   and cancelled, otherwise the venue is `irregular`. A year that appears in a page's mentions
   must be an event.
3. **Co-location.** A workshop or satellite event held with another event gets
   `colocated = "<venue>/<event>"`; its host's file is not edited for it.
4. **Overview and tags.** `overview` says, in a short paragraph or two, what the venue covers
   and how that changed: renames, splits, mergers, shifts of field. `tags` (at most 12) come
   from `data/tags/`; reuse before adding. A new tag is a file `data/tags/<id>.toml` with a
   `description` precise enough that two agents apply it alike, at the level of a track or
   session, likely to fit more than one venue.
5. **Leave the programme alone**: each event's `programme`, `theme` and event `tags` belong
   to its `programme:` item.

Large venues take more than one lease: land what you have (whole events at a time) and renew;
whatever is still missing keeps the item in the queue. Commit as `Complete venue:<id>` (or
`Add venue:<id>`), with `python3 -m pen done venue:<id>` once nothing is missing.
