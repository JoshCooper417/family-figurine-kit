#!/usr/bin/env python3
"""Create a new session folder, or add people to an existing one.

A session holds everything about one project (one family, one object). The kit itself never stores
session data.

Examples:
  python3 new_session.py create "Rivera chess set" --people alex,sam,maya,leo
  python3 new_session.py add-person sessions/2026-11-rivera-chess-set --people grandma
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import RESOURCES, load_yaml, save_yaml  # noqa: E402

SUBDIRS = ["people", "lineup", "meshes", "exports", "quotes", "photos_raw", "notes"]

GITIGNORE = """# Raw family photos and reference crops never go into git
photos_raw/
people/*/refs/
*.heic
*.HEIC
*.lock
"""


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "session"


def add_people(sess: Path, names: list[str]) -> list[Path]:
    created = []
    template = load_yaml(RESOURCES / "person_spec_template.yaml")
    brief_path = sess / "brief.yaml"
    brief = load_yaml(brief_path)
    order = brief.get("lineup_order") or []
    for raw in names:
        name = slugify(raw)
        pdir = sess / "people" / name
        if (pdir / "spec.yaml").exists():
            print(f"skip: {name} already exists")
            continue
        (pdir / "refs").mkdir(parents=True, exist_ok=True)
        (pdir / "2d").mkdir(exist_ok=True)
        spec = dict(template)
        spec["name"] = raw.strip()
        save_yaml(pdir / "spec.yaml", spec)
        if name not in order:
            order.append(name)
        created.append(pdir)
    brief["lineup_order"] = order
    save_yaml(brief_path, brief)
    return created


def cmd_create(args: argparse.Namespace) -> None:
    root = Path(args.root).expanduser().resolve()
    slug = f"{dt.date.today():%Y-%m}-{slugify(args.name)}"
    sess = root / slug
    if sess.exists():
        sys.exit(f"error: {sess} already exists")
    sess.mkdir(parents=True)
    for d in SUBDIRS:
        (sess / d).mkdir()
    (sess / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    brief = load_yaml(RESOURCES / "brief_template.yaml")
    brief["session"] = args.name
    brief["changelog"][0]["date"] = f"{dt.date.today():%Y-%m-%d}"
    save_yaml(sess / "brief.yaml", brief)
    shutil.copy(RESOURCES / "object_module_template.md", sess / "object_module.md")
    (sess / "decisions.jsonl").touch()
    (sess / "ledger.jsonl").touch()

    if args.people:
        add_people(sess, [p for p in args.people.split(",") if p.strip()])

    print(f"created {sess}")
    print("next: put raw photos in photos_raw/ (gitignored), then run stage 1 with the question bank.")


def cmd_add_person(args: argparse.Namespace) -> None:
    sess = Path(args.session).expanduser().resolve()
    if not (sess / "brief.yaml").exists():
        sys.exit(f"error: {sess} is not a session folder")
    created = add_people(sess, [p for p in args.people.split(",") if p.strip()])
    for c in created:
        print(f"added {c}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create", help="create a new session folder")
    c.add_argument("name", help='human name for the project, e.g. "Rivera chess set"')
    c.add_argument("--people", default="", help="comma-separated names")
    c.add_argument("--root", default="sessions", help="parent folder for sessions (default: ./sessions)")
    c.set_defaults(func=cmd_create)

    a = sub.add_parser("add-person", help="add people to an existing session")
    a.add_argument("session")
    a.add_argument("--people", required=True, help="comma-separated names")
    a.set_defaults(func=cmd_add_person)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
