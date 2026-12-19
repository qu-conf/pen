"""python3 -m pen <command>: check the store, show the queue and progress, take and release
claims, and land work on master."""

import argparse
import json
import subprocess
import sys
from collections import Counter

from . import queue, store as store_mod
from .store import ROOT, claim_path

AUTHOR = ["-c", "user.name=Louis Maddox", "-c", "user.email=louismmx@gmail.com"]


def git(*args, check=True, capture=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], text=True,
                       capture_output=capture)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return r


def me(by=None):
    """This checkout's agent name: --by if given, else one made once and kept in .git/pen-by."""
    if by:
        return by
    from pathlib import Path
    path = ROOT / Path(git("rev-parse", "--git-dir").stdout.strip()) / "pen-by"
    if not path.exists():
        import secrets
        path.write_text(f"agent-{secrets.token_hex(4)}\n", encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def load_checked():
    s = store_mod.load(ROOT)
    errors = s.errors + queue.consistency_errors(s)
    return s, errors


def cmd_check(a):
    s, errors = load_checked()
    for e in errors:
        print(e)
    n_items = sum(map(len, s.programmes.values()))
    print(f"{len(errors)} error(s); {len(s.venues)} venues, {sum(1 for _ in s.events())} events, "
          f"{n_items} programme items, {len(s.sources)} sources, {len(s.pages)} pages, {len(s.tags)} tags")
    return 1 if errors else 0


def cmd_todo(a):
    refresh(a)
    s, _ = load_checked()
    minutes = queue.settings(ROOT)["lease_minutes"]
    its = queue.available(s, minutes) if not a.all else queue.view(s, s.root)
    if a.kind:
        its = [i for i in its if i.kind == a.kind]
    its = its[: a.limit] if a.limit else its
    if a.json:
        print(json.dumps([i.__dict__ for i in its], indent=1))
    else:
        for i in its:
            print(f"{i.id}\t{i.weight}\t{i.why}")
    return 0


def status_data(s, minutes, its=None):
    its = queue.view(s, s.root) if its is None else its
    live, lapsed, leftover = [], [], []
    queued = {i.id for i in its}
    for item, c in sorted(s.claims.items()):
        st, age = queue.lease_state(c, minutes)
        row = {"item": item, "by": c["by"], "age_minutes": age}
        if item not in queued:
            leftover.append(row)
        elif st == "live":
            live.append(row)
        else:
            lapsed.append(row)
    events = list(s.events())
    held = [x for x in events if x[2]["status"] == "held"]
    declared = sum(e["programme"]["count"] for _, _, e in events if isinstance(e.get("programme"), dict))
    return {
        "queue": dict(Counter(i.kind for i in its)),
        "queue_total": len(its),
        "available": len(its) - len(live),
        "store": {
            "sources": len(s.sources),
            "sources_enumerated": sum("enumerated" in x for x in s.sources.values()),
            "pages": len(s.pages),
            "pages_mined": sum("mined" in x for x in s.pages.values()),
            "mentions": sum(len(x.get("mentions", [])) for x in s.pages.values()),
            "venues": len(s.venues),
            "events": len(events),
            "events_held": len(held),
            "programmes_with_count": sum(isinstance(e.get("programme"), dict) for _, _, e in events),
            "programmes_unlisted": sum(e.get("programme") == "unknown" for _, _, e in events),
            "programme_items": sum(map(len, s.programmes.values())),
            "programme_items_declared": declared,
            "tags": len(s.tags),
        },
        "claims": {"live": live, "lapsed": lapsed, "finished": leftover},
    }


def cmd_status(a):
    refresh(a)
    s, errors = load_checked()
    minutes = queue.settings(ROOT)["lease_minutes"]
    d = status_data(s, minutes)
    if a.json:
        print(json.dumps(d, indent=1))
        return 0
    st = d["store"]
    q = d["queue"]
    print(f"queue: {d['queue_total']} items ({', '.join(f'{k} {q.get(k, 0)}' for k in queue.KINDS)}); "
          f"{d['available']} available")
    print(f"sources {st['sources_enumerated']}/{st['sources']} enumerated · pages {st['pages_mined']}/{st['pages']} mined "
          f"· {st['mentions']} mentions · {st['venues']} venues · {st['events']} events ({st['events_held']} held) "
          f"· programmes counted {st['programmes_with_count']}/{st['events_held']} · items {st['programme_items']}"
          f"/{st['programme_items_declared']} · {st['tags']} tags")
    c = d["claims"]
    print(f"claims: {len(c['live'])} live, {len(c['lapsed'])} lapsed, {len(c['finished'])} finished but not removed "
          f"(lease {minutes} min)")
    for row in c["live"]:
        print(f"  live    {row['item']}  {row['by']}  {row['age_minutes']} min")
    for row in c["lapsed"]:
        print(f"  lapsed  {row['item']}  {row['by']}  {row['age_minutes']} min")
    for row in c["finished"]:
        print(f"  done    {row['item']}  {row['by']}")
    if errors:
        print(f"{len(errors)} store error(s): run python3 -m pen check")
    return 0


def push_with_retry(message_on_conflict):
    for _ in range(8):
        r = git("push", "origin", "HEAD:master", check=False)
        if r.returncode == 0:
            return True
        git("fetch", "-q", "origin", "master")
        rb = git("rebase", "origin/master", check=False)
        if rb.returncode:
            git("rebase", "--abort", check=False)
            raise SystemExit(message_on_conflict)
    raise SystemExit("push failed eight times; fetch, rebase and try again")


def sync():
    git("fetch", "-q", "origin", "master")
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise SystemExit("working tree has uncommitted changes; commit or stash them first")
    git("rebase", "-q", "origin/master")


def quiet(settings):
    q = settings.get("quiet_at", "")
    if not q:
        return False
    import datetime
    t = datetime.datetime.fromisoformat(q.replace("Z", "+00:00"))
    return queue.now() >= t


def refresh(a):
    """Bring a clean checkout up to origin/master so views show the shared state."""
    if getattr(a, "local", False):
        return
    if git("fetch", "-q", "origin", "master", check=False).returncode:
        print("(could not fetch: showing local state)", file=sys.stderr)
        return
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip() or \
            git("merge", "-q", "--ff-only", "origin/master", check=False).returncode:
        print("(local changes or commits: showing local state, not origin/master)", file=sys.stderr)


def take(item, by):
    if quiet(queue.settings(ROOT)):
        raise SystemExit("the swarm is quiet (quiet_at in swarm.toml): no new claims")
    sync()
    s, _ = load_checked()
    minutes = queue.settings(ROOT)["lease_minutes"]
    avail = {i.id for i in queue.available(s, minutes)}
    held = s.claims.get(item)
    renewing = held is not None and held["by"] == by and item in {i.id for i in queue.view(s, s.root)}
    if item not in avail and not renewing:
        raise SystemExit(f"{item} is not available (not in the queue, or someone holds a live claim)")
    mine = [i for i, c in s.claims.items()
            if c["by"] == by and queue.lease_state(c, minutes)[0] == "live" and i != item]
    if mine:
        raise SystemExit(f"{by} already holds {mine[0]}; finish or release it first")
    path = claim_path(ROOT, item)
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = queue.now().isoformat().replace("+00:00", "Z")
    path.write_text(f'item = "{item}"\nby = "{by}"\nat = {stamp}\n', encoding="utf-8")
    git("add", str(path))
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        print(f"renewed {item} as {by}: lease {minutes} minutes from {stamp}")
        return
    git(*AUTHOR, "commit", "-q", "-m", f"{'Renew' if renewing else 'Claim'} {item}")
    try:
        push_with_retry(f"lost the race for {item}: someone else claimed it first")
    except SystemExit:
        # Drop the unpushed claim commit that lost, so the next sync() starts from origin/master.
        git("reset", "-q", "--hard", "origin/master", check=False)
        raise
    print(f"{'renewed' if renewing else 'claimed'} {item} as {by}: lease {minutes} minutes from {stamp}")


def cmd_claim(a):
    take(a.item, me(a.by))
    return 0


def cmd_next(a):
    sync()
    s, _ = load_checked()
    minutes = queue.settings(ROOT)["lease_minutes"]
    for it in queue.available(s, minutes):
        if a.kind and it.kind != a.kind:
            continue
        try:
            take(it.id, me(a.by))
            print(it.why)
            return 0
        except SystemExit as exc:
            print(exc, file=sys.stderr)
    print("nothing available")
    return 1


def cmd_done(a):
    path = claim_path(ROOT, a.item)
    if path.exists():
        git("rm", "-q", str(path))
        print(f"staged removal of {path.relative_to(ROOT)}; include it in your commit")
    else:
        print("no claim file for that item")
    return 0


def cmd_release(a):
    sync()
    path = claim_path(ROOT, a.item)
    if not path.exists():
        print("no claim file for that item")
        return 0
    git("rm", "-q", str(path))
    git(*AUTHOR, "commit", "-q", "-m", f"Release {a.item}")
    push_with_retry("release conflicted; fetch and try again")
    print(f"released {a.item}")
    return 0


def cmd_tidy(a):
    sync()
    s, _ = load_checked()
    minutes = queue.settings(ROOT)["lease_minutes"]
    queued = {i.id for i in queue.view(s, s.root)}
    gone = [i for i, c in s.claims.items()
            if i not in queued or queue.lease_state(c, minutes)[0] == "lapsed"]
    if not gone:
        print("nothing to tidy")
        return 0
    for i in gone:
        git("rm", "-q", str(claim_path(ROOT, i)))
    git(*AUTHOR, "commit", "-q", "-m", f"Remove {len(gone)} finished or lapsed claim(s)")
    push_with_retry("tidy conflicted; fetch and try again")
    print(f"removed {len(gone)} claim(s)")
    return 0


def cmd_land(a):
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise SystemExit("commit your work first (and include `python3 -m pen done ITEM`)")
    for _ in range(8):
        git("fetch", "-q", "origin", "master")
        rb = git("rebase", "-q", "origin/master", check=False)
        if rb.returncode:
            git("rebase", "--abort", check=False)
            raise SystemExit("your commits conflict with master; resolve by rebasing by hand")
        s, errors = load_checked()
        if errors:
            for e in errors:
                print(e)
            raise SystemExit("the store does not check; fix it before landing")
        if git("push", "origin", "HEAD:master", check=False).returncode == 0:
            print("landed on master:", git("rev-parse", "--short", "HEAD").stdout.strip())
            return 0
    raise SystemExit("push failed eight times")


def cmd_scan(a):
    from .scan import scan
    text = open(a.file, encoding="utf-8").read() if a.file != "-" else sys.stdin.read()
    hits = scan(text)
    for n, h in hits:
        print(f"{n}\t" + " · ".join(h))
    print(f"{len(hits)} line(s) to account for", file=sys.stderr)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m pen")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="validate the whole store").set_defaults(fn=cmd_check)
    t = sub.add_parser("todo", help="the queue, without items under a live claim")
    t.add_argument("--kind", choices=queue.KINDS)
    t.add_argument("--limit", type=int, default=0)
    t.add_argument("--all", action="store_true", help="include claimed items")
    t.add_argument("--json", action="store_true")
    t.add_argument("--local", action="store_true", help="do not fetch origin/master first")
    t.set_defaults(fn=cmd_todo)
    st = sub.add_parser("status", help="progress, queue sizes and every claim")
    st.add_argument("--json", action="store_true")
    st.add_argument("--local", action="store_true", help="do not fetch origin/master first")
    st.set_defaults(fn=cmd_status)
    c = sub.add_parser("claim", help="lease one item")
    c.add_argument("item")
    c.add_argument("--by", help="your agent name (default: this checkout's, see `whoami`)")
    c.set_defaults(fn=cmd_claim)
    n = sub.add_parser("next", help="lease the first available item")
    n.add_argument("--by", help="your agent name (default: this checkout's, see `whoami`)")
    n.add_argument("--kind", choices=queue.KINDS)
    n.set_defaults(fn=cmd_next)
    d = sub.add_parser("done", help="stage removal of your claim for your final commit")
    d.add_argument("item")
    d.set_defaults(fn=cmd_done)
    r = sub.add_parser("release", help="give an item back without finishing it")
    r.add_argument("item")
    r.set_defaults(fn=cmd_release)
    sub.add_parser("whoami", help="this checkout's agent name").set_defaults(fn=lambda a: print(me()) or 0)
    sc = sub.add_parser("scan", help="lines of a raw text that may name a venue, to check mentions against")
    sc.add_argument("file", help="a file, or - for standard input")
    sc.set_defaults(fn=cmd_scan)
    sub.add_parser("tidy", help="remove finished and lapsed claims").set_defaults(fn=cmd_tidy)
    sub.add_parser("land", help="rebase on master, check, push").set_defaults(fn=cmd_land)
    a = p.parse_args(argv)
    return a.fn(a)
