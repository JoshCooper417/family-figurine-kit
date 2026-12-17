#!/usr/bin/env python3
"""Build the family lineup: every person at true printed height on one millimetre scale.

The lineup is the single picture of truth. It is built by code, never generated. Rebuild it whenever a person or
the brief changes; each build gets the next version number (lineup/vN.png + vN.json).

Inputs (from the session folder):
  brief.yaml          lineup_order, style.plinth.height_mm, style.head_to_body (optional targets by age band)
  people/*/spec.yaml  target_height_mm (total, including plinth), age, status,
                      locked_sheet.front (2D stage) or render_front (3D stage), head_box (optional)
People without an image yet are drawn as dashed placeholders at their target height.

Source modes:
  --source sheet   (default) locked 2D front views; the shared plinth is drawn by this script
  --source render  front renders of the 3D export files; renders already include the plinth

Examples:
  python3 lineup.py SESSION
  python3 lineup.py SESSION --source render --ppm 10
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import iter_people, load_brief, load_font, session_dir, sha256_file  # noqa: E402

AGE_BANDS = [("infant", 0, 2), ("toddler", 2, 5), ("child", 5, 13), ("teen", 13, 18), ("adult", 18, 200)]


def band_of(age) -> str | None:
    if age is None:
        return None
    for name, lo, hi in AGE_BANDS:
        if lo <= float(age) < hi:
            return name
    return None


def subject_bbox(img: Image.Image):
    """Bounding box of the subject: alpha if present, else pixels that differ from the corner background."""
    arr = np.asarray(img.convert("RGBA")).astype(np.int16)
    alpha = arr[..., 3]
    if (alpha < 250).mean() > 0.01:
        mask = alpha > 16
    else:
        h, w = alpha.shape
        k = max(4, min(h, w) // 40)
        corners = np.concatenate([
            arr[:k, :k, :3].reshape(-1, 3), arr[:k, -k:, :3].reshape(-1, 3),
            arr[-k:, :k, :3].reshape(-1, 3), arr[-k:, -k:, :3].reshape(-1, 3),
        ])
        bg = np.median(corners, axis=0)
        mask = np.abs(arr[..., :3] - bg).max(axis=-1) > 24
    rows = np.where(mask.sum(axis=1) > 2)[0]
    cols = np.where(mask.sum(axis=0) > 2)[0]
    if len(rows) == 0 or len(cols) == 0:
        return None
    return int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1


def next_version(out_dir: Path) -> int:
    nums = [int(m.group(1)) for p in out_dir.glob("v*.png") if (m := re.fullmatch(r"v(\d+)\.png", p.name))]
    return max(nums, default=0) + 1


def dashed_rect(d: ImageDraw.ImageDraw, box, color, dash=10, width=2):
    x0, y0, x1, y1 = box
    for x in range(int(x0), int(x1), dash * 2):
        d.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        d.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
    for y in range(int(y0), int(y1), dash * 2):
        d.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        d.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session")
    ap.add_argument("--source", choices=["sheet", "render"], default="sheet")
    ap.add_argument("--ppm", type=float, default=8.0, help="pixels per millimetre (default 8)")
    ap.add_argument("--gap-mm", type=float, default=10.0)
    ap.add_argument("--margin-mm", type=float, default=8.0)
    a = ap.parse_args()

    sess = session_dir(a.session)
    brief = load_brief(sess)
    ppm = a.ppm
    plinth_mm = float(((brief.get("style") or {}).get("plinth") or {}).get("height_mm") or 0)
    if ((brief.get("style") or {}).get("plinth") or {}).get("shape") == "none":
        plinth_mm = 0.0
    if a.source == "render":
        plinth_mm_draw = 0.0
    else:
        plinth_mm_draw = plinth_mm
    h2b_targets = (brief.get("style") or {}).get("head_to_body") or {}

    people = {p.name: (p, spec) for p, spec in iter_people(sess)}
    order = [n for n in (brief.get("lineup_order") or []) if n in people] + sorted(
        n for n in people if n not in (brief.get("lineup_order") or []))
    if not order:
        sys.exit("error: no people in this session yet (new_session.py add-person)")

    warnings: list[str] = []
    items = []
    for key in order:
        pdir, spec = people[key]
        name = spec.get("name") or key
        target = spec.get("target_height_mm")
        if not target:
            warnings.append(f"{name}: no target_height_mm; skipped")
            continue
        target = float(target)
        fig_mm = target - plinth_mm_draw
        rel = (spec.get("render_front") if a.source == "render" else (spec.get("locked_sheet") or {}).get("front")) or ""
        img_path = (pdir / rel) if rel else None
        species = str(spec.get("species") or "human").strip().lower()
        item = {"key": key, "name": name, "species": species, "age": spec.get("age"), "status": spec.get("status"),
                "target_height_mm": target, "figure_height_mm": round(fig_mm, 2), "plinth_mm": plinth_mm_draw,
                "image": None, "source": str(img_path) if img_path else None}
        if img_path and img_path.exists():
            img = ImageOps.exif_transpose(Image.open(img_path)).convert("RGBA")
            bb = subject_bbox(img)
            if not bb:
                warnings.append(f"{name}: could not find the subject in {rel}; drawn as placeholder")
            else:
                crop = img.crop(bb)
                scale = (fig_mm * ppm) / crop.height
                new = crop.resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), Image.LANCZOS)
                item.update(image=new, width_mm=round(new.width / ppm, 2), source_sha256=sha256_file(img_path))
                hb = spec.get("render_head_box") if a.source == "render" else spec.get("head_box")
                if hb:
                    x0, y0, x1, y1 = hb
                    item["head_width_mm"] = round((x1 - x0) * scale / ppm, 2)
                    item["head_height_mm"] = round((y1 - y0) * scale / ppm, 2)
                    item["heads_tall"] = round(fig_mm / item["head_height_mm"], 2) if item["head_height_mm"] else None
        elif rel:
            warnings.append(f"{name}: image {rel} not found; drawn as placeholder")
        if item["image"] is None:
            item["width_mm"] = round(fig_mm * 0.42, 2)
            item["placeholder"] = True
        items.append(item)

    if not items:
        for w in warnings:
            print(f"warning: {w}")
        sys.exit("error: nobody has a target_height_mm yet; set heights in people/*/spec.yaml during stage 1")

    # ---- checks ----
    with_head = [i for i in items if i.get("head_width_mm") and i.get("age") is not None and i.get("species", "human") == "human"]
    for older in with_head:
        for younger in with_head:
            if float(older["age"]) - float(younger["age"]) >= 1.5 and younger["head_width_mm"] > older["head_width_mm"]:
                warnings.append(
                    f"head order: {younger['name']} (age {younger['age']}) has a wider head "
                    f"({younger['head_width_mm']} mm) than {older['name']} (age {older['age']}, {older['head_width_mm']} mm)")
    for i in items:
        is_human = i.get("species", "human") == "human"
        b = band_of(i.get("age")) if is_human else None
        tgt = h2b_targets.get(i["key"])
        if tgt is None and b:
            tgt = h2b_targets.get(b)
        if tgt is not None and i.get("heads_tall"):
            try:
                tgt_val = float(tgt)
            except (TypeError, ValueError):
                tgt_val = None
            if tgt_val is not None and abs(i["heads_tall"] - tgt_val) > 0.4:
                label = f" ({b})" if b else ""
                warnings.append(f"{i['name']}: {i['heads_tall']} heads tall vs target {tgt_val:g}{label}")
        if is_human and i.get("image") is not None and i["width_mm"] > i["figure_height_mm"] * 1.2 and not (i.get("age") is not None and float(i["age"]) < 2):
            warnings.append(f"{i['name']}: wider than tall ({i['width_mm']} x {i['figure_height_mm']} mm); check the crop")
    for i in items:
        if i.get("status") == "locked" and i.get("placeholder"):
            warnings.append(f"{i['name']}: status is locked but there is no usable front image")
    pending = [i["name"] for i in items if i.get("placeholder")]
    if pending:
        warnings.append("placeholders (not locked yet): " + ", ".join(pending))

    # ---- draw ----
    m = a.margin_mm * ppm
    ruler_w = 16 * ppm
    gap = a.gap_mm * ppm
    tallest_mm = max(i["target_height_mm"] for i in items)
    label_h = 30 * ppm
    title_h = 10 * ppm
    f_title = load_font(int(4.2 * ppm))
    f_name = load_font(int(3.6 * ppm))
    f_small = load_font(int(2.6 * ppm))

    def label_lines(i):
        lines = [(i["name"], f_name, "#111"), (f"{i['target_height_mm']:g} mm", f_small, "#444")]
        if i.get("head_width_mm"):
            lines.append((f"head {i['head_width_mm']:.1f} mm", f_small, "#666"))
            if i.get("heads_tall"):
                lines.append((f"{i['heads_tall']:.1f} heads tall", f_small, "#666"))
        if i.get("status") and i.get("status") != "locked":
            lines.append((str(i["status"]), f_small, "#b06000"))
        return lines

    for i in items:
        text_w = max(f.getlength(t) for t, f, _ in label_lines(i)) if hasattr(f_small, "getlength") else 0
        i["_slot"] = max(i["width_mm"] * ppm + 4 * ppm, text_w + 2 * ppm)

    version = next_version(sess / "lineup")
    title = f"{brief.get('session', sess.name)}  ·  lineup v{version}  ·  brief v{brief.get('version')}  ·  {dt.date.today():%Y-%m-%d}  ·  {a.source}"
    title_w = f_title.getlength(title) if hasattr(f_title, "getlength") else 0

    max_lines = max(len(label_lines(i)) for i in items)
    label_h = (8 + 3.8 * max_lines) * ppm
    slots_w = m * 2 + ruler_w + sum(i["_slot"] for i in items) + gap * (len(items) - 1)
    W = int(max(slots_w, m * 2 + title_w + 4 * ppm))
    H = int(m * 2 + title_h + (tallest_mm + 6) * ppm + label_h)
    canvas = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(canvas)
    ground = m + title_h + (tallest_mm + 6) * ppm
    d.text((m, m * 0.6), title, fill="#222", font=f_title)

    # ruler
    rx = m + ruler_w * 0.55
    d.line([(rx, ground), (rx, ground - (tallest_mm + 5) * ppm)], fill="#444", width=2)
    for mm in range(0, int(tallest_mm) + 6):
        y = ground - mm * ppm
        if mm % 10 == 0:
            d.line([(rx - 2.5 * ppm, y), (rx, y)], fill="#444", width=2)
            d.text((rx - 3 * ppm, y), f"{mm}", fill="#444", font=f_small, anchor="rm")
        elif mm % 5 == 0:
            d.line([(rx - 1.6 * ppm, y), (rx, y)], fill="#888", width=1)
    d.text((rx, ground + 2 * ppm), "mm", fill="#444", font=f_small, anchor="mt")

    # pass 1: slots and height guides (drawn under every figure)
    x = m + ruler_w
    for i in items:
        i["_x"] = x
        top_y = ground - i["target_height_mm"] * ppm
        for gx in range(int(rx), int(x + i["_slot"]), 14):
            d.line([(gx, top_y), (gx + 6, top_y)], fill="#d6d6d6", width=1)
        x += i["_slot"] + gap

    # pass 2: plinths, figures, labels
    for i in items:
        x, slot = i["_x"], i["_slot"]
        w_px = i["width_mm"] * ppm
        cx = x + slot / 2
        if i["plinth_mm"] > 0:
            ph = i["plinth_mm"] * ppm
            pw = w_px + 4 * ppm
            d.rounded_rectangle([cx - pw / 2, ground - ph, cx + pw / 2, ground], radius=int(ph / 2), fill="#d9d4cc", outline="#9a948a")
        fig_bottom = ground - i["plinth_mm"] * ppm
        if i.get("image") is not None:
            im = i["image"]
            canvas.paste(im, (int(cx - im.width / 2), int(fig_bottom - im.height)), im)
        else:
            dashed_rect(d, (cx - w_px / 2, fig_bottom - i["figure_height_mm"] * ppm, cx + w_px / 2, fig_bottom), "#999")
            d.text((cx, fig_bottom - i["figure_height_mm"] * ppm / 2), "pending", fill="#999", font=f_small, anchor="mm")
        ly = ground + 3 * ppm
        for t, f, color in label_lines(i):
            d.text((cx, ly), t, fill=color, font=f, anchor="mt")
            ly += (5 if f is f_name else 3.8) * ppm
    d.line([(rx, ground), (W - m, ground)], fill="#444", width=2)

    out_dir = sess / "lineup"
    out_dir.mkdir(exist_ok=True)
    png = out_dir / f"v{version}.png"
    canvas.save(png)
    meta = {
        "version": f"v{version}",
        "date": f"{dt.datetime.now().astimezone():%Y-%m-%dT%H:%M:%S%z}",
        "brief_version": brief.get("version"),
        "source": a.source,
        "ppm": ppm,
        "plinth_mm": plinth_mm,
        "people": [{k: v for k, v in i.items() if k != "image" and not k.startswith("_")} for i in items],
        "warnings": warnings,
    }
    (out_dir / f"v{version}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"wrote {png}")
    for w in warnings:
        print(f"warning: {w}")


if __name__ == "__main__":
    main()
