#!/usr/bin/env python3
"""Write the session's family board: one static HTML page with the latest lineup, each person's status and swatches,
gate status, spend against caps, open questions and recent decisions. No server needed; open it in any browser.

Regenerate after every change (the agent should do this at the end of each step).

Example:
  python3 board.py SESSION            # writes SESSION/board.html
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import GATES, iter_people, load_brief, read_jsonl, session_dir  # noqa: E402

CSS = """
:root{--ink:#1d1d1f;--quiet:#6b6b70;--line:#e3e1dc;--bg:#faf9f6;--card:#fff;--ok:#1f7a4d;--warn:#b06000;--bad:#b3261e;--accent:#2f5fb3}
@media (prefers-color-scheme: dark){:root{--ink:#ececec;--quiet:#a3a3a8;--line:#3a3a3c;--bg:#161617;--card:#1f1f21;--ok:#5cc28f;--warn:#e0a050;--bad:#ef7f77;--accent:#86a8ff}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:1180px;margin:0 auto;padding:28px 24px 64px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 10px}
.sub{color:var(--quiet);margin:0 0 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi{font-size:22px;font-weight:600}.label{color:var(--quiet);font-size:13px}
.lineup{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px;overflow:auto}
.lineup img{max-width:100%;height:auto;display:block}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--quiet);font-weight:500}
.pill{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12px;border:1px solid currentColor}
.approved,.locked{color:var(--ok)}.pending,.drafting{color:var(--quiet)}.rejected,.revoked{color:var(--bad)}.front-approved{color:var(--accent)}
.chip{display:inline-block;width:18px;height:18px;border-radius:4px;border:1px solid var(--line);vertical-align:-4px;margin-right:4px}
.person img{width:100%;height:180px;object-fit:contain;background:#fff;border-radius:6px;border:1px solid var(--line)}
.warn{color:var(--warn)}
.bar{height:8px;background:var(--line);border-radius:99px;overflow:hidden;margin-top:6px}.bar>span{display:block;height:100%;background:var(--accent)}
footer{color:var(--quiet);font-size:12px;margin-top:32px}
"""


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def num(x: float) -> str:
    return f"{x:,.2f}".rstrip("0").rstrip(".") if x != int(x) else f"{int(x):,}"


def rel(path: Path, base: Path) -> str:
    return os.path.relpath(path, base).replace(os.sep, "/")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session")
    ap.add_argument("--out", help="output path (default SESSION/board.html)")
    a = ap.parse_args()
    sess = session_dir(a.session)
    out = Path(a.out) if a.out else sess / "board.html"
    base = out.parent.resolve()
    brief = load_brief(sess)
    decisions = read_jsonl(sess / "decisions.jsonl")
    ledger = read_jsonl(sess / "ledger.jsonl")
    latest = {}
    for d in decisions:
        latest[d["gate"]] = d

    # lineup
    lineups = sorted(((int(m.group(1)), p) for p in (sess / "lineup").glob("v*.png")
                      if (m := re.fullmatch(r"v(\d+)\.png", p.name))), key=lambda t: t[0])
    lineup_html = '<p class="sub">No lineup yet. Run lineup.py once the first person has a front view.</p>'
    lineup_warn = ""
    if lineups:
        n, png = lineups[-1]
        meta_p = png.with_suffix(".json")
        meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}
        appr = latest.get("lineup")
        state = "approved" if appr and appr.get("status") == "approved" and appr.get("version") == f"v{n}" else "pending"
        lineup_html = (f'<p class="sub">Lineup v{n} <span class="pill {state}">{state}</span> · brief v{esc(meta.get("brief_version"))}'
                       f' · {esc(meta.get("source", ""))}</p><div class="lineup"><img src="{esc(rel(png, base))}" alt="Family lineup v{n}"></div>')
        if meta.get("warnings"):
            lineup_warn = "<ul>" + "".join(f'<li class="warn">{esc(w)}</li>' for w in meta["warnings"]) + "</ul>"

    # gates
    people = list(iter_people(sess))
    order = brief.get("lineup_order") or []
    people.sort(key=lambda t: (order.index(t[0].name) if t[0].name in order else len(order), t[0].name))
    gate_rows = []
    for g in ["brief", *[f"person:{p.name}" for p, _ in people], *GATES[1:]]:
        d = latest.get(g)
        st = d["status"] if d else "pending"
        gate_rows.append(f'<tr><td>{esc(g)}</td><td><span class="pill {st}">{st}</span></td><td>{esc(d.get("version") if d else "")}</td>'
                         f'<td>{esc(d.get("by") if d else "")}</td><td>{esc((d.get("time") or "")[:16] if d else "")}</td></tr>')

    # people
    cards = []
    for pdir, spec in people:
        front = (spec.get("locked_sheet") or {}).get("front")
        cand = [c.get("path") for c in (spec.get("candidates") or []) if c.get("path")]
        img_rel = front or (cand[-1] if cand else None)
        img = f'<img src="{esc(rel(pdir / img_rel, base))}" alt="{esc(spec.get("name"))}">' if img_rel and (pdir / img_rel).exists() else '<div class="label">no image yet</div>'
        sw = spec.get("swatches") or {}
        chips = " ".join(
            f'<span title="{esc(k)}{" (confirmed)" if v.get("confirmed") else " (unconfirmed)"}"><span class="chip" style="background:{esc(v.get("p50_hex"))}"></span>{esc(k)}{"" if v.get("confirmed") else "?"}</span>'
            for k, v in sw.items() if isinstance(v, dict) and v.get("p50_hex"))
        checklist = ", ".join(esc(x) for x in (spec.get("identity_checklist") or [])) or '<span class="label">none listed</span>'
        st = spec.get("status") or "drafting"
        g = latest.get(f"person:{pdir.name}")
        flag = ""
        if st == "locked" and not (g and g.get("status") == "approved"):
            flag = '<div class="warn" style="margin-top:6px">Marked locked, but no customer approval is recorded for this person.</div>'
        if st == "locked" and not front:
            flag += '<div class="warn">Marked locked, but no locked front view is set.</div>'
        cards.append(
            f'<div class="card person">{img}<h3 style="margin:10px 0 2px">{esc(spec.get("name"))} <span class="pill {esc(st)}">{esc(st)}</span></h3>'
            f'<div class="label">age {esc(spec.get("age"))} · {esc(spec.get("target_height_mm"))} mm{(" · " + esc(spec.get("role"))) if spec.get("role") else ""}</div>'
            f'<div style="margin-top:8px">{chips or "<span class=label>no swatches yet</span>"}</div>'
            f'<div class="label" style="margin-top:6px">Identity: {checklist}</div>{flag}</div>')

    # spend
    caps = ((brief.get("budget") or {}).get("caps") or {})
    totals = defaultdict(float)
    for r in ledger:
        key = "usd" if r["unit"] == "usd" else f"{r['vendor']}_{r['unit']}"
        totals[key] += float(r["amount"])
    usd_cap = caps.get("usd") or (brief.get("budget") or {}).get("ceiling_usd")
    spend_cards = []
    keys = sorted(set(totals) | {k for k, v in caps.items() if v is not None and k != "usd"} | {"usd"})
    for k in keys:
        cap = usd_cap if k == "usd" else caps.get(k)
        val = totals.get(k, 0.0)
        pct = min(100, 100 * val / float(cap)) if cap else 0
        label = "USD spent" if k == "usd" else k.replace("_", " ")
        spend_cards.append(f'<div class="card"><div class="label">{esc(label)}</div><div class="kpi">{num(val)}</div>'
                           + f'<div class="label">{("of " + num(float(cap))) if cap else "no cap set"}</div>'
                           + (f'<div class="bar"><span style="width:{pct:.0f}%"></span></div>' if cap else "") + "</div>")

    # header facts
    obj = brief.get("object") or {}
    logistics = brief.get("logistics") or {}
    deadline = logistics.get("deadline")
    days_left = ""
    if deadline:
        try:
            days_left = f" · {(dt.date.fromisoformat(str(deadline)) - dt.date.today()).days} days to deadline ({esc(deadline)})"
        except ValueError:
            days_left = f" · deadline {esc(deadline)}"
    tr = brief.get("tradeoffs_ranked") or []
    oq = brief.get("open_questions") or []
    oq_html = "<ul>" + "".join(f"<li>{esc(q)}</li>" for q in oq) + "</ul>" if oq else '<p class="label">None open.</p>'
    recent = "".join(
        f'<tr><td>{esc((d.get("time") or "")[:16])}</td><td>{esc(d.get("gate"))}</td><td><span class="pill {esc(d.get("status"))}">{esc(d.get("status"))}</span></td>'
        f'<td>{esc(d.get("version"))}</td><td>&ldquo;{esc(d.get("quote"))}&rdquo;</td></tr>' for d in decisions[-8:][::-1])

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(brief.get('session'))} · family board</title><style>{CSS}</style></head><body><main>
<h1>{esc(brief.get('session') or sess.name)}</h1>
<p class="sub">{esc(obj.get('type'))}{(' · ' + esc(obj.get('description'))) if obj.get('description') else ''} · brief v{esc(brief.get('version'))}{days_left}</p>
<div class="grid">{''.join(spend_cards)}
<div class="card"><div class="label">Trade-offs, most important first</div><ol style="margin:6px 0 0 18px;padding:0">{''.join(f'<li>{esc(t)}</li>' for t in tr)}</ol></div></div>
<h2>Family lineup</h2>{lineup_html}{lineup_warn}
<h2>People</h2><div class="grid">{''.join(cards) or '<p class="label">No people yet.</p>'}</div>
<h2>Gates</h2><table><tr><th>Gate</th><th>Status</th><th>Version</th><th>By</th><th>When</th></tr>{''.join(gate_rows)}</table>
<h2>Open questions</h2>{oq_html}
<h2>Recent decisions</h2><table><tr><th>When</th><th>Gate</th><th>Status</th><th>Version</th><th>Customer's words</th></tr>{recent or '<tr><td colspan=5 class=label>None yet.</td></tr>'}</table>
<footer>Generated {dt.datetime.now():%Y-%m-%d %H:%M} by board.py from the session files. Do not edit by hand.</footer>
</main></body></html>"""
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
