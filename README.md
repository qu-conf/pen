# pen

The data and generator behind [conf.spin.systems/listings](https://conf.spin.systems/listings/):
conference and workshop listings mined from what Louis Maddox reads and writes, each venue with
every year it was held, its dates and place, and its full programme (titles, authors,
abstracts, links).

| | |
|---|---|
| [docs/LEXICON.md](docs/LEXICON.md) | what a venue, event, programme, source, page, mention, lead, tag and claim are |
| [docs/SCHEMA.md](docs/SCHEMA.md) | every field of every record (closed; checked on every push) |
| [AGENTS.md](AGENTS.md) | how an agent takes and finishes one piece of work |
| [SWARM.md](SWARM.md) | how a custodian runs a swarm of agents over the queue |

## Layout

```
data/venues/<venue>.toml                    a venue and all its events
data/programmes/<venue>/<event>/*.jsonl     one programme item per line
data/sources/<source>.toml                  a site whose pages are mined
data/pages/<source>/<slug>.toml             one page of it, and the venues it mentions
data/tags/<tag>.toml                        the closed tag vocabulary
claims/<kind>/<item>.toml                   live leases on queue items
pen/                                        schema, store, queue, claims, site (standard library)
build.py                                    the site, via Zensical
```

## Commands

```
python3 -m pen check        validate the whole store
python3 -m pen status       progress, queue sizes and every claim (fetches origin/master)
python3 -m pen todo         what is available to take, highest weight first
python3 -m pen next         lease the next available item
python3 -m pen scan FILE    lines of a raw text that may name a venue
python3 -m pen done ITEM    stage removal of your claim with your work
python3 -m pen land         rebase on master, check, push
python3 build.py            build _site/listings (needs zensical, requirements-site.txt)
python3 -m unittest discover -s tests -t .
```

The queue is never written by hand: it is computed from what the data lacks. Sources are
enumerated into pages, pages are mined for mentions, mentioned venues are completed with every
event, and each held event's programme is indexed in full.

## Publishing

`check` on master prints `PEN_COMMIT` and `PEN_DIGEST`. The pages job of
`qu-conf/qu-conf.gitlab.io` (branch `www`) builds pen at that commit in `python:3.13`, refuses
to deploy unless the build matches the digest, and serves it at `/listings/`; the same two
values go on its `master` with `[skip ci]`.
