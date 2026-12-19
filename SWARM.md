# Swarm

A swarm is a number of fresh, independent agent sessions working the queue at once, each told
only `take one`. They choose, claim, do and land their own work (AGENTS.md). The session that
starts them is the **custodian**: it owns their lifecycle and nothing else. It allocates no
work, holds no claim, and edits no data while it has custody.

Settings are in [swarm.toml](swarm.toml), read from `origin/master` at each step. Anyone may
lower a number; raising one is Louis's call.

## Why claims cannot pile up

The queue is computed from what the data lacks, and a claim is only a lease on one item. It
has no status, it lapses by itself after `lease_minutes`, an agent holds at most one, and the
claim file leaves master in the same commit as the work. So there is nothing to close: an
abandoned item is free again within the lease, and finished work leaves no record to tidy
except, at worst, a claim file `python3 -m pen tidy` removes.

## Starting (`swarm`)

1. Fetch master. `python3 -m pen status` shows the queue; stop if nothing is available or
   `quiet_at` has passed.
2. Launch `min(swarm_size, claude_swarm_size, max_live, available items)` sibling sessions on
   `qu-conf/pen`, each with the prompt `take one` and nothing else. In Claude Code these are
   native cloud siblings (`create_session`), never subagents of the custodian. Stop at the
   first refusal and count it; do not probe past it (a sibling-50 refusal is known).
3. Arm one checkpoint `checkpoint_minutes` ahead (`send_later`), whose message carries the
   custody record: run start, launches so far, and each live sibling's session id. The
   record lives in that message, so custody survives compaction.

## Each checkpoint

1. `python3 -m pen status`: progress, live and lapsed claims.
2. For each sibling, read its session (`get_session`):
   - running: leave it;
   - idle or completed: it has departed if its last message is a `DEPARTED` line, it holds no
     live claim under its name, and its session reports no unpushed work. Archive it. If it
     reports unpushed work, send it one request to land or push it, and check again at the
     next checkpoint; if it still has some, record the incident and leave it unarchived.
3. **Refill**, when `refill` is true: while available items exceed the siblings running, the
   siblings running are fewer than `max_live`, launches are fewer than `max_launches`, the
   run is younger than `run_hours` and not quiet, launch another `take one` sibling.
4. `python3 -m pen tidy` when claims show as finished or lapsed.
5. Re-arm the next checkpoint with the updated custody record, and check that it is armed.

## Ending

Custody ends when `run_hours` have passed or the queue has nothing available, and every
sibling has been archived or recorded as an incident. Then:

1. `python3 -m pen tidy`, and `python3 -m pen status` for the final counts.
2. **Publish** the latest master commit whose `check` run is green: take `PEN_COMMIT` and
   `PEN_DIGEST` from that run's summary, set them in the `pages` job of
   `qu-conf/qu-conf.gitlab.io` on `www` (message `Publish listings <short sha>`) and the same
   on `master` with `[skip ci]`; after about four minutes check once that
   https://conf.spin.systems/listings/ serves it.
3. Leave no checkpoint armed. Report: launches, items landed by kind, the status line,
   incidents, and `READY TO ARCHIVE` only if every sibling is archived and nothing of the
   custodian's is unpushed.

A custodian may also publish at a checkpoint, at most once an hour, the same way.
