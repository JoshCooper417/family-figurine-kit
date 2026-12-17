#!/usr/bin/env python3
"""Spend ledger with hard caps and gate checks. Log BEFORE every paid call; refuse if it would break a cap.

Caps come from brief.yaml > budget.caps, keyed <vendor>_<unit> (e.g. meshy_credits) or plain "usd".
Gate rules enforced here:
  - stage 3 spend (3D generation) requires the customer's approval of the LATEST 2D lineup version
  - stage 4 spend in usd (print orders) requires the '3d-proof' gate approved

Examples:
  python3 ledger.py check SESSION --vendor meshy --unit credits --amount 30 --stage 3
  python3 ledger.py add   SESSION --vendor meshy --unit credits --amount 30 --stage 3 \\
                          --what "multi-image-to-3d maya cand1" --task-id 0193... --balance-before 1000
  python3 ledger.py add   SESSION --vendor xometry --unit usd --amount 180.00 --stage 4 --what "order"
  python3 ledger.py summary SESSION
Exit codes: 0 ok, 2 over cap, 3 gate not approved.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    append_jsonl_locked, gate_approved, latest_decision, latest_lineup_version, load_brief, now_iso, read_jsonl,
    session_dir,
)

STAGE_GATES = {3: "lineup"}
USD_STAGE_GATES = {4: "3d-proof"}


def cap_for(brief: dict, vendor: str, unit: str):
    caps = (brief.get("budget") or {}).get("caps") or {}
    if unit == "usd":
        cap = caps.get("usd")
        if cap is None:
            cap = (brief.get("budget") or {}).get("ceiling_usd")
        return cap
    return caps.get(f"{vendor}_{unit}")


def spent(rows: list[dict], vendor: str, unit: str) -> float:
    if unit == "usd":
        return sum(float(r["amount"]) for r in rows if r["unit"] == "usd")
    return sum(float(r["amount"]) for r in rows if r["unit"] == unit and r["vendor"] == vendor)


def evaluate(sess: Path, vendor: str, unit: str, amount: float, stage: int) -> tuple[int, str]:
    brief = load_brief(sess)
    gate = STAGE_GATES.get(stage)
    if unit == "usd" and stage in USD_STAGE_GATES:
        gate = USD_STAGE_GATES[stage]
    if gate and not gate_approved(sess, gate):
        return 3, f"blocked: stage {stage} spend needs the '{gate}' gate approved (decide.py record)"
    if gate == "lineup":
        latest = latest_lineup_version(sess, "sheet")
        approved = (latest_decision(sess, "lineup") or {}).get("version")
        if latest and approved != latest:
            return 3, (f"blocked: lineup {latest} is the latest 2D lineup but the customer approved {approved}; "
                       f"get {latest} approved before spending on 3D")
    rows = read_jsonl(sess / "ledger.jsonl")
    cap = cap_for(brief, vendor, unit)
    total = spent(rows, vendor, unit)
    if cap is None:
        return 0, f"ok (no cap set for {vendor}_{unit}; set one in brief.yaml > budget.caps): {total} + {amount}"
    if total + amount > float(cap):
        return 2, f"over cap: {total} spent + {amount} > cap {cap} for {'usd' if unit == 'usd' else vendor + '_' + unit}"
    return 0, f"ok: {total} + {amount} <= cap {cap} (remaining after: {float(cap) - total - amount:g})"


def cmd_check(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    code, msg = evaluate(sess, a.vendor, a.unit, a.amount, a.stage)
    print(msg)
    sys.exit(code)


def cmd_add(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    code, msg = evaluate(sess, a.vendor, a.unit, a.amount, a.stage)
    if code != 0:
        print(msg)
        sys.exit(code)
    rec = {
        "time": now_iso(),
        "vendor": a.vendor,
        "unit": a.unit,
        "amount": a.amount,
        "stage": a.stage,
        "what": a.what,
        "task_id": a.task_id,
        "balance_before": a.balance_before,
        "balance_after": a.balance_after,
    }
    append_jsonl_locked(sess / "ledger.jsonl", rec)
    print(f"logged: {a.vendor} {a.amount} {a.unit} (stage {a.stage}) - {msg}")


def cmd_summary(a: argparse.Namespace) -> None:
    sess = session_dir(a.session)
    brief = load_brief(sess)
    rows = read_jsonl(sess / "ledger.jsonl")
    by = defaultdict(float)
    for r in rows:
        by[(r["vendor"], r["unit"])] += float(r["amount"])
    if not by:
        print("no spend logged")
    for (vendor, unit), total in sorted(by.items()):
        cap = cap_for(brief, vendor, unit) if unit != "usd" else None
        tail = f" / cap {cap}" if cap is not None else ""
        print(f"{vendor:14} {unit:8} {total:10g}{tail}")
    usd_total = sum(v for (vend, u), v in by.items() if u == "usd")
    usd_cap = cap_for(brief, "", "usd")
    print(f"{'ALL':14} {'usd':8} {usd_total:10g}" + (f" / cap {usd_cap}" if usd_cap is not None else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, hlp in (("check", cmd_check, "check a spend without logging it"), ("add", cmd_add, "check and log a spend")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("session")
        p.add_argument("--vendor", required=True)
        p.add_argument("--unit", required=True, help="credits | usd | other unit name")
        p.add_argument("--amount", required=True, type=float)
        p.add_argument("--stage", required=True, type=int, choices=[1, 2, 3, 4, 5])
        if name == "add":
            p.add_argument("--what", required=True)
            p.add_argument("--task-id", default="")
            p.add_argument("--balance-before", type=float, default=None)
            p.add_argument("--balance-after", type=float, default=None)
        p.set_defaults(func=fn)
    s = sub.add_parser("summary", help="totals per vendor and unit")
    s.add_argument("session")
    s.set_defaults(func=cmd_summary)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
