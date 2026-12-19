---
name: take-one
description: Use when told `take one` in qu-conf/pen. Lease the next queue item, do it with the skill for its kind, land it on master, repeat while there is room, then depart cleanly.
---

# Take one

1. **Start from master.** Clone or fetch `qu-conf/pen`, check out `master` at `origin/master`,
   set `git config user.name "Louis Maddox"` and `git config user.email louismmx@gmail.com`.
   Print `python3 -m pen whoami` in your first message: it is your name in every claim.
2. **Lease.** `python3 -m pen next` claims the highest-weight available item and prints why
   it is in the queue (the gaps to fill). Nothing available, or the swarm is quiet: depart.
3. **Do it** with the skill for its kind (AGENTS.md). Read raw text only; record everything
   the item asks for; leave absent what you could not reach, `"unknown"` what you looked for
   and could not find.
4. **Land.** `python3 -m pen check` passes; then `python3 -m pen done ITEM`, commit your data
   and the claim's removal together (`Mine page:exp/foo`, `Complete venue:popl`, `Index
   programme:popl/2024 (120 of 120)`), and `python3 -m pen land`. If the item is long, land
   your progress at least hourly and renew with `python3 -m pen claim ITEM`; whatever you land
   stays done for whoever comes next.
5. **Again.** Take another item while you have the context to do one well (about half your
   context left is a fair rule). Each item is finished or handed back before the next.
   Give an item back only when you cannot get any of it done. A value you looked for and
   could not find is `"unknown"`: write it and finish, since a released item is taken again
   by the next agent and the work never ends.
6. **Depart.** You hold no live claim (`python3 -m pen release ITEM` gives back one you cannot
   finish, after landing what you did), `git status` is clean and `git log origin/master..`
   is empty. End with one line: `DEPARTED <name>: <items landed>; released <items, why>;
   unpushed none`.

The queue is derived from the data: you never add or close an item by hand, only fill the
data it points at. A lapsed claim (over `lease_minutes`) frees its item for anyone.
