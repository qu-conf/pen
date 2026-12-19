# Agent instructions: pen

pen is the store behind conf.spin.systems/listings. Read [docs/LEXICON.md](docs/LEXICON.md)
once; the schema is [docs/SCHEMA.md](docs/SCHEMA.md).

## `take one`

You were told `take one`: follow [.claude/skills/take-one/SKILL.md](.claude/skills/take-one/SKILL.md).
In short: `python3 -m pen next` leases the highest-weight available item; the skill for its
kind says how to do it; your data and the removal of your claim land on master together with
`python3 -m pen land`. Take another while you have room to do it well, then depart.

| item | skill |
|---|---|
| `source:<id>` | [enumerate-source](.claude/skills/enumerate-source/SKILL.md) |
| `page:<source>/<slug>` | [mine-page](.claude/skills/mine-page/SKILL.md) |
| `venue:<id>` | [complete-venue](.claude/skills/complete-venue/SKILL.md) |
| `programme:<venue>/<event>` | [index-programme](.claude/skills/index-programme/SKILL.md) |

`swarm` (start a swarm, as its custodian): [SWARM.md](SWARM.md).

## Rules

- **Never record from a summary.** Agents have full network access: fetch the raw text with
  the shell (`git clone`, `curl`) and record only what that text says. Programmes come from
  each event's own website, and a paper's details from its own page there or the page it
  links to (a DOI, arXiv, OpenReview). A web-fetch tool that
  answers through a model is for finding addresses, never for what you record.
- **Drop nothing.** Every venue a page mentions is recorded, whatever its field; every item
  of an official programme is indexed. Relevance is already decided by where the page came
  from. A gap is left absent for the next agent, never filled with a guess; `"unknown"` only
  after you looked.
- **The schema is closed.** `python3 -m pen check` must pass; a schema change is a pull request
  that migrates every record and is Louis's decision (docs/SCHEMA.md).
- **Data lands directly on master** with `python3 -m pen land`; code, docs and schema changes
  go through a pull request with the `check` workflow green.
- Commits are by `Louis Maddox <louismmx@gmail.com>`, author and committer, with no AI
  attribution in messages, trailers or PR text. `pen` commits as Louis itself; set
  `git config user.name "Louis Maddox"` and `user.email louismmx@gmail.com` for your own.
- Programme items carry their abstracts in full, as published: the listings are a personal,
  non-commercial historical record. Full papers and pages are never copied in.
