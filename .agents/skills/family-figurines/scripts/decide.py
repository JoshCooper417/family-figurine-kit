#!/usr/bin/env python3
"""Record and check customer approvals at gates.

Gates: brief, person:<name>, lineup, 3d-proof, order, unboxing.
Record a gate ONLY after the customer has approved it in their own words. Never record on their behalf.

Examples:
  python3 decide.py record SESSION --gate lineup --version v3 --by "Alex" --quote "looks great, go to 3D"
  python3 decide.py record SESSION --gate person:maya --version front-r2 --by "Alex" --quote "yes, #2"
  python3 decide.py record SESSION --gate lineup --status rejected --by "Alex" --quote "arms look too thick"
  python3 decide.py status SESSION
  python3 decide.py require SESSION --gate lineup      # exit 0 if approved, 1 if not
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    GATES,
    append_jsonl_locked,
    iter_people,
    gate_approved,
    latest_decision,
    load_brief,
    now_iso,
    read_jsonl,
    session_dir,
)


def valid_gate(g: str) -> str:
    if g in GATES or (g.startswith("person:") and len(g) > len("person:")):
        return g
    raise argparse.ArgumentTypeError(f"unknown gate {g!r}; use one of {', '.join(GATES)} or person:<name>")


def cmd_record(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    brief = load_brief(sess)
    if not a.quote.strip():
        sys.exit("error: --quote must hold the customer's own words of approval or rejection")
    rec = {
        "time": now_iso(),
        "gate": a.gate,
        "status": a.status,
        "version": a.version,
        "brief_version": brief.get("version"),
        "by": a.by,
        "quote": a.quote,
        "note": a.note,
    }
    append_jsonl_locked(sess / "decisions.jsonl", rec)
    print(f"recorded {a.gate} = {a.status} ({a.version})")


def cmd_status(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    rows = read_jsonl(sess / "decisions.jsonl")
    latest: dict[str, dict] = {}
    for r in rows:
        latest[r["gate"]] = r
    order = list(GATES)
    persons = [f"person:{p.name}" for p, _ in iter_people(sess)]
    persons += sorted(g for g in latest if g.startswith("person:") and g not in persons)
    for g in ["brief", *persons, *order[1:]]:
        r = latest.get(g)
        if r:
            print(f"{g:22} {r['status']:9} {r.get('version') or '':14} {r['time']}  by {r.get('by')}")
        else:
            print(f"{g:22} {'pending':9}")


def cmd_require(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    if gate_approved(sess, a.gate):
        d = latest_decision(sess, a.gate)
        print(f"ok: {a.gate} approved ({d.get('version')}) at {d.get('time')}")
        sys.exit(0)
    print(f"blocked: gate {a.gate} is not approved")
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("record", help="record a customer decision at a gate")
    r.add_argument("session")
    r.add_argument("--gate", required=True, type=valid_gate)
    r.add_argument("--status", default="approved", choices=["approved", "rejected", "revoked"])
    r.add_argument("--version", default="", help='what was approved, e.g. "v3" for lineup (must match lineup/vN), "v1" for brief, "exports/v1" for 3d-proof')
    r.add_argument("--by", required=True, help="who approved")
    r.add_argument("--quote", required=True, help="the customer's own words")
    r.add_argument("--note", default="")
    r.set_defaults(func=cmd_record)

    s = sub.add_parser("status", help="show the latest decision per gate")
    s.add_argument("session")
    s.set_defaults(func=cmd_status)

    q = sub.add_parser("require", help="exit 0 if the gate is approved, else 1")
    q.add_argument("session")
    q.add_argument("--gate", required=True, type=valid_gate)
    q.set_defaults(func=cmd_require)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
