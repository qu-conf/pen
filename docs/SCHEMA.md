# Schema

`pen/schema.py` is the definition; this page describes it, and `tests/test_docs.py` fails if
the two list different fields. The schema is closed: an unknown key, kind, tag or pattern
mismatch fails `python3 -m pen check`, and nothing lands on master that does not check.

**Changing it.** The store is expected to grow large, so the schema is meant to stay put. A
change goes through a pull request that changes `pen/schema.py`, this page and every existing
record in the same commit, and Louis decides it. Adding an optional field is the only change
that needs no migration; anything else raises `SCHEMA_VERSION`. Records are never left at an
older version.

**Absent, `"unknown"`, present.** A field that is absent means nobody has looked. `"unknown"`
(where allowed) means someone looked and could not find it, and closes the gap. Only absence
puts work in the queue.

**Text.** Single-line strings have no surrounding whitespace. Prose (`overview`, `theme`,
`abstract`, `how`, `description`) may run over several lines, in paragraphs separated by a
blank line. Dates are TOML dates (`2024-01-17`).

## Venue

`data/venues/<id>.toml`, one per venue, holding every event of it.

| field | | |
|---|---|---|
| `schema` | required | `1` |
| `id` | required | the file name: the venue's current acronym in lower case, words joined by hyphens (`popl`, `neurips`, `ml-sys`) |
| `kind` | required | `conference`, `symposium`, `workshop`, `meetup` or `school` |
| `names` | required | every name it has carried, oldest first: `{ acronym, name, from?, to? }`, years inclusive |
| `organisers` | | societies or groups that run it (`ACM SIGPLAN`, `USENIX`) |
| `homepage` | | the venue's own permanent page, or `"unknown"` |
| `dblp` | | its dblp key (`conf/popl`), or `"unknown"` |
| `frequency` | | `annual`, `biennial` or `irregular` |
| `tags` | | at most 12 ids from `data/tags/` |
| `overview` | | prose: what the venue covers and how that has changed (renames, splits, shifts of field) |
| `event` | | the events, `[[event]]` tables, in chronological order |

## Event

An `[[event]]` table in its venue's file. Its identifier is `year`, or `year-slug`.

| field | | |
|---|---|---|
| `year` | required | the year it was held |
| `status` | required | `held`, `cancelled` or `planned` |
| `slug` | | only when the venue meets more than once in a year (`may`) |
| `ordinal` | | its number in the series (the 51st POPL: `51`) |
| `start` | | first day, or `"unknown"` |
| `end` | | last day, or `"unknown"` |
| `place` | | `{ city, country }` (ISO 3166 alpha-2), or `"unknown"`; a virtual event's place is its host city if one is named |
| `mode` | | `in-person`, `virtual`, `hybrid` or `unknown` |
| `url` | | the event's own site, or `"unknown"` |
| `colocated` | | the host event, `venue/event`, for a workshop held alongside it |
| `tags` | | at most 8 ids from `data/tags/`, for this year's emphasis |
| `theme` | | prose: what this year was about, as its programme shows |
| `programme` | | `{ count, source }`: the number of items the official listing has, and its URL; or `"unknown"` when no listing exists |

Completing a venue lists its events. Each event's own item, done from the event's website,
fills its `start`, `end`, `place`, `mode` and `url` (a cancelled or planned event needs only
`url`), then `programme` and every item of it, then `theme` and `tags`, written from the
indexed programme (`tags = []` when none applies). The queue leaves an event alone once all
of these are present.

## Programme item

One JSON object per line in `data/programmes/<venue>/<event>/*.jsonl`, in the official
listing's order. Files are read in name order; split a large programme by track or day
(`01-research.jsonl`, `02-industry.jsonl`). The number of lines across them never exceeds
the event's `programme.count`.

| field | | |
|---|---|---|
| `title` | required | as listed |
| `authors` | required | names as listed, in order (empty list for an untitled session item with no speakers) |
| `kind` | required | `paper`, `short-paper`, `poster`, `demo`, `keynote`, `invited-talk`, `tutorial`, `panel`, `talk` or `other` |
| `session` | | the session or track it was presented in |
| `abstract` | | the abstract as published |
| `links` | | any of `doi` (`10.1145/…`), `arxiv` (`2401.01234`), `url`, `pdf`, `openreview`, `video`, `slides`, `code` |
| `award` | | an award it received (`Distinguished Paper`) |

## Source

`data/sources/<id>.toml`: a site whose pages are mined.

| field | | |
|---|---|---|
| `schema` | required | `1` |
| `id` | required | the file name |
| `name` | required | its name |
| `kind` | required | `blog`, `site`, `person`, `group` or `list` |
| `url` | required | its home page |
| `how` | required | prose: how to list every page of it and where each page's raw text is |
| `text` | | where its raw text lives: `github:owner/repo@ref:path`, or a URL |
| `enumerated` | | the day every page was last listed; it returns to the queue `reenumerate_days` later |

## Page

`data/pages/<source>/<slug>.toml`: one document of a source, or a lead found on one.

| field | | |
|---|---|---|
| `schema` | required | `1` |
| `url` | required | its public address |
| `title` | | its title |
| `text` | | where its raw text lives, as for a source |
| `found_from` | | `source/slug` of the page that linked to it (a lead); a lead's own leads are not followed |
| `mined` | | the day it was read in full |
| `mentions` | | every venue (`popl`) or event (`popl/2024`) it refers to, unique, in the order first met |

## Tag

`data/tags/<id>.toml`: one topic of the closed vocabulary.

| field | | |
|---|---|---|
| `id` | required | the file name |
| `label` | required | as shown on the site |
| `description` | required | prose: what it covers, so two agents apply it alike |
| `broader` | | a broader tag's id |

## Claim

`claims/<kind>/<rest>.toml`: a lease on one queue item (SWARM.md).

| field | | |
|---|---|---|
| `item` | required | the queue item (`page:exp/dfa-exponential-width`) |
| `by` | required | the claiming agent's name |
| `at` | required | when it was taken, a TOML offset datetime |
