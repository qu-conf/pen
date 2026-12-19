---
name: complete-venue
description: Use for a `venue:<id>` item in qu-conf/pen. Create or complete a venue file - names through its history, the list of every event it has held, overview and tags - from the venue's own website.
---

# Complete a venue

The item's reason lists what is missing. Fill it from the venue's own website (its list of
past editions or history page), the steering committee's or society's page, and each
edition's own site, read raw. An encyclopaedia article is a lead to these, not a source of
record.

1. **The venue.** `kind`, every name it has carried with the years (`names`, oldest first; a
   rename is the same venue), `organisers`, `homepage`, `dblp`, `frequency`.
2. **Every event**, from the first to the latest announced, in chronological order: `year`,
   `status`, `ordinal` when numbered, and `url` where the list of editions gives it. The
   rest of each event (dates, place, mode, programme) is its own `programme:` item, done from
   the event's website: do not fill it here. For an annual venue every year between the first and the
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
5. `dblp` is the venue's dblp key if its website or a search shows one, else `"unknown"`;
   `homepage` likewise. Write `"unknown"` after looking rather than giving the item back.

A venue item is quick: the list of editions and a paragraph. Missing events come first,
because their programmes cannot be indexed until the events exist. Commit as `Complete venue:<id>` (or
`Add venue:<id>`), with `python3 -m pen done venue:<id>` once nothing is missing.
