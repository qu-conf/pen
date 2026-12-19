# Lexicon

These words mean one thing each, in the data, the code and the site.

**Venue.** A recurring gathering under one identity: POPL, NeurIPS, the London Software
Craftsmanship Club. One file, `data/venues/<id>.toml`, holds the venue and every event of it.
A rename does not make a new venue: NIPS and NeurIPS are one venue whose `names` list says
which name it carried in which years. Journals are not venues.

**Event.** One occurrence of a venue: POPL 2024, NeurIPS 1987. It is an `[[event]]` entry in
its venue's file, identified by its year, plus a `slug` when a venue meets more than once a
year (`lscc` 2024-may). Its full identifier is `venue/event`: `popl/2024`, `lscc/2024-may`.

**Co-located event.** An event held alongside another event, such as a workshop at POPL 2024.
If it recurs it is a venue of its own, and its event names its host with
`colocated = "popl/2024"`. The host's page lists it; the host's file does not.

**Programme.** Everything presented at one event: papers, talks, keynotes, posters, tutorials.
It lives in `data/programmes/<venue>/<event>/`, one JSON object per line, one line per
programme item, in the order the official listing gives them. Large programmes are split into
several `.jsonl` files there (by track or session); they are read in filename order. An
event's `programme.count` is the number of items the official listing contains, recorded
before indexing starts, so an incomplete programme is visible as a shortfall.

**Programme item.** One entry of a programme: its title, its authors in order, its kind
(paper, keynote, …), its session, its abstract and its links.

**Source.** A site whose pages are mined for mentions: the mibz2 blog, exp. One file,
`data/sources/<id>.toml`. Enumerating a source means listing every one of its pages as a
page record; `enumerated` records the date that was done.

**Page.** One document of a source: a blog post, a CV, a group's publication list. One file,
`data/pages/<source>/<slug>.toml`. Mining a page means reading its whole text and recording
every venue it mentions; `mined` records the date that was done.

**Lead.** A page that a mined page links to and that will name further venues: a CV, a
publication list, a research group's page, a speaker's profile. It becomes a page record of
the same source, with `found_from` naming the page that linked to it, and is mined like any
other. Leads go one step: a lead's own leads are not followed, which keeps the listings to
what Louis's reading actually touches. A link to a venue's or event's own site is a mention,
not a lead.

**Mention.** A venue or event that a page refers to: `popl/2024`, or `popl` when the page gives
no year. Mentions are recorded on the page, as identifiers in the store; a mention whose venue
or event is not yet in the store is work in the queue, not an error.

**Tag.** A topic from the closed vocabulary in `data/tags/`, used for discovery. A venue has at
most 12 and an event at most 8. Tags work at the level of tracks and sessions, never of single
papers, and a tag should apply to more than one venue. How a field changed over the years is
said in prose instead: a venue's `overview`, an event's `theme`.

**Unknown.** The string `"unknown"` in a field means someone looked and could not find it. An
absent field means nobody has looked yet. Only absence puts work in the queue.

**Queue.** The list of work, computed from the data by `python3 -m pen todo`. Nobody writes
it: an item exists while the data shows something missing and disappears once it is filled in.

**Claim.** A short lease on one queue item, a file in `claims/`. It lapses by itself after
`lease_minutes` (in `swarm.toml`). A claim has no status and is never closed by hand: when the
data is complete the item leaves the queue, and the claim with it.
