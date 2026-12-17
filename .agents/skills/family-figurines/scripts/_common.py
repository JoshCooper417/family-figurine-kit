"""Shared helpers for the family-figurines kit scripts. Not meant to be run directly."""
from __future__ import annotations

import datetime as _dt
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable

try:
    import yaml  # PyYAML
except ImportError:  # pragma: no cover
    sys.stderr.write("PyYAML is required: pip install pyyaml\n")
    raise

SKILL_DIR = Path(__file__).resolve().parent.parent
RESOURCES = SKILL_DIR / "resources"

GATES = ("brief", "lineup", "3d-proof", "order", "unboxing")  # plus person:<name>


def now_iso() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load_yaml(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_yaml(path: Path, data: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
    os.replace(tmp, path)


def session_dir(path: str | Path) -> Path:
    p = Path(path).expanduser().resolve()
    if not (p / "brief.yaml").exists():
        sys.exit(f"error: {p} is not a session folder (no brief.yaml). Create one with new_session.py.")
    return p


def load_brief(sess: Path) -> dict:
    return load_yaml(sess / "brief.yaml")


def iter_people(sess: Path) -> Iterable[tuple[Path, dict]]:
    people = sess / "people"
    if not people.exists():
        return []
    out = []
    for spec in sorted(people.glob("*/spec.yaml")):
        out.append((spec.parent, load_yaml(spec)))
    return out


def append_jsonl_locked(path: Path, record: dict) -> None:
    """Append one JSON line under an exclusive lock (safe with parallel workers)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with open(lock_path, "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def latest_decision(sess: Path, gate: str) -> dict | None:
    rows = [r for r in read_jsonl(sess / "decisions.jsonl") if r.get("gate") == gate]
    return rows[-1] if rows else None


def gate_approved(sess: Path, gate: str) -> bool:
    d = latest_decision(sess, gate)
    return bool(d and d.get("status") == "approved")


def latest_lineup_version(sess: Path, source: str = "sheet") -> str | None:
    """Latest lineup version (e.g. 'v4') built from the given source ('sheet' or 'render'), or None."""
    best = None
    for meta in (sess / "lineup").glob("v*.json"):
        try:
            d = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if d.get("source") != source:
            continue
        n = int(meta.stem[1:]) if meta.stem[1:].isdigit() else -1
        if best is None or n > best:
            best = n
    return f"v{best}" if best is not None else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_font(size: int):
    """Best-effort TrueType font at a given pixel size; falls back to PIL's default."""
    from PIL import ImageFont

    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()
