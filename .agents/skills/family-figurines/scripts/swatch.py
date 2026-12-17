#!/usr/bin/env python3
"""Measure colors from a photo region and compare generated art against them.

`extract` samples a region (box or mask), sorts its pixels by lightness and reports the colors at the 10th, 50th and
90th lightness percentiles (shadow, mid, highlight). Use a DAYLIGHT reference: shadowed crops push hair darker and
redder. `--card` writes a swatch card (crop + chips + hex) to show the customer for confirmation.

`compare` measures the same region on a candidate image and reports CIEDE2000 distance from a target swatch.

Examples:
  python3 swatch.py extract people/maya/refs/hair_day.jpg --box 410 120 690 300 --name hair \\
      --spec people/maya/spec.yaml --card people/maya/2d/swatch_hair.png
  python3 swatch.py compare people/maya/2d/r1_c2.png --box 300 60 520 200 --spec people/maya/spec.yaml --name hair
  python3 swatch.py compare cand.png --box 300 60 520 200 --target-hex "#7a5a3f" --max-de 8
Exit codes for compare: 0 within --max-de, 1 outside.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_font, load_yaml, save_yaml, sha256_file  # noqa: E402

# ---------- color math ----------

_M = np.array([[0.4124564, 0.3575761, 0.1804375],
               [0.2126729, 0.7151522, 0.0721750],
               [0.0193339, 0.1191920, 0.9503041]])
_WHITE = np.array([0.95047, 1.0, 1.08883])  # D65


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """rgb: (..., 3) in 0-255 -> Lab (..., 3)."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = lin @ _M.T / _WHITE
    eps, kappa = 216 / 24389, 24389 / 27
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16) / 116)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def ciede2000(lab1, lab2) -> float:
    L1, a1, b1 = map(float, lab1)
    L2, a2, b2 = map(float, lab2)
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dh = h2p - h1p
        if dh > 180:
            dh -= 360
        elif dh < -180:
            dh += 360
        dhp = dh
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp) / 2)
    Lbp = (L1 + L2) / 2
    Cbp = (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    else:
        if abs(h1p - h2p) <= 180:
            hbp = (h1p + h2p) / 2
        elif h1p + h2p < 360:
            hbp = (h1p + h2p + 360) / 2
        else:
            hbp = (h1p + h2p - 360) / 2
    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dtheta = 30 * np.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / np.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dtheta)) * Rc
    return float(np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh)))


def hex_of(rgb) -> str:
    r, g, b = (int(round(x)) for x in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_of_hex(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


# ---------- sampling ----------

def region_pixels(img_path: Path, box, mask_path):
    img = ImageOps.exif_transpose(Image.open(img_path)).convert("RGBA")
    arr = np.asarray(img)
    keep = arr[..., 3] > 16  # ignore transparent pixels
    if mask_path:
        m = Image.open(mask_path).convert("L").resize(img.size)
        keep &= np.asarray(m) > 127
    if box:
        x0, y0, x1, y1 = box
        bm = np.zeros(keep.shape, bool)
        bm[max(0, y0):y1, max(0, x0):x1] = True
        keep &= bm
    px = arr[..., :3][keep].astype(np.float64)
    if len(px) < 50:
        sys.exit(f"error: only {len(px)} pixels in region; check --box/--mask")
    return img, px


def lightness_percentiles(px: np.ndarray, pcts=(10, 50, 90), band=2.0):
    lab = srgb_to_lab(px)
    order = np.argsort(lab[:, 0])
    n = len(order)
    out = {}
    for p in pcts:
        lo = int(max(0, (p - band) / 100 * n))
        hi = int(min(n, (p + band) / 100 * n)) or 1
        sel = order[lo:max(hi, lo + 1)]
        rgb = px[sel].mean(axis=0)
        out[p] = rgb
    return out, lab


def describe(rgb: np.ndarray) -> dict:
    r, g, b = rgb
    lab = srgb_to_lab(rgb)
    return {
        "hex": hex_of(rgb),
        "rgb": [round(float(x), 1) for x in rgb],
        "lab": [round(float(x), 2) for x in lab],
        "r_over_g": round(float(r / max(g, 1e-6)), 3),
        "g_over_b": round(float(g / max(b, 1e-6)), 3),
    }


# ---------- swatch card ----------

def write_card(img: Image.Image, box, stats: dict, name: str, out: Path) -> None:
    crop = img.crop(tuple(box)) if box else img
    crop = crop.convert("RGB")
    if max(crop.size) < 200 and min(crop.size) > 0:
        scale = min(4.0, 240.0 / max(crop.size))
        crop = crop.resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))), Image.LANCZOS)
    crop.thumbnail((360, 360))
    W, H = max(760, 20 + crop.width + 30 + 360), max(crop.height, 300) + 80
    card = Image.new("RGB", (W, H), "white")
    card.paste(crop, (20, 60))
    d = ImageDraw.Draw(card)
    f_title, f = load_font(22), load_font(16)
    d.text((20, 18), f"{name}: confirm this matches in daylight", fill="black", font=f_title)
    x = 20 + crop.width + 30
    for i, key in enumerate(("p10", "p50", "p90")):
        y = 60 + i * 90
        d.rectangle([x, y, x + 120, y + 70], fill=stats[key]["hex"], outline="#888")
        label = {"p10": "shadow", "p50": "main", "p90": "highlight"}[key]
        d.text((x + 140, y + 12), f"{label}  {stats[key]['hex']}", fill="black", font=f)
        d.text((x + 140, y + 38), f"R/G {stats[key]['r_over_g']}  G/B {stats[key]['g_over_b']}", fill="#555", font=f)
    out.parent.mkdir(parents=True, exist_ok=True)
    card.save(out)


# ---------- commands ----------

def cmd_extract(a: argparse.Namespace) -> None:
    src = Path(a.image)
    img, px = region_pixels(src, a.box, a.mask)
    pcts, _ = lightness_percentiles(px)
    stats = {f"p{k}": describe(v) for k, v in pcts.items()}
    result = {
        "name": a.name,
        "source": str(src),
        "source_sha256": sha256_file(src),
        "box": a.box,
        "mask": a.mask,
        "pixels": int(len(px)),
        **stats,
        "p50_hex": stats["p50"]["hex"],
        "confirmed": False,
    }
    if a.card:
        write_card(img, a.box, stats, a.name, Path(a.card))
        result["card"] = a.card
    if a.spec:
        spec_path = Path(a.spec)
        spec = load_yaml(spec_path)
        sw = spec.get("swatches") or {}
        sw[a.name] = result
        spec["swatches"] = sw
        save_yaml(spec_path, spec)
    print(json.dumps(result, indent=2))


def cmd_compare(a: argparse.Namespace) -> None:
    if a.target_hex:
        target = rgb_of_hex(a.target_hex)
    elif a.spec and a.name:
        sw = (load_yaml(Path(a.spec)).get("swatches") or {}).get(a.name)
        if not sw:
            sys.exit(f"error: no swatch {a.name!r} in {a.spec}")
        if not sw.get("confirmed"):
            print(f"warning: swatch {a.name!r} not yet confirmed by the customer", file=sys.stderr)
        target = np.array(sw["p50"]["rgb"])
    else:
        sys.exit("error: give --target-hex, or --spec with --name")
    _, px = region_pixels(Path(a.image), a.box, a.mask)
    pcts, _ = lightness_percentiles(px)
    cand = pcts[50]
    de = ciede2000(srgb_to_lab(cand), srgb_to_lab(target))
    ok = de <= a.max_de
    print(json.dumps({
        "image": a.image,
        "candidate_p50": describe(cand),
        "target": describe(target),
        "delta_e_2000": round(de, 2),
        "max_de": a.max_de,
        "pass": ok,
    }, indent=2))
    sys.exit(0 if ok else 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def region_args(p):
        p.add_argument("image")
        p.add_argument("--box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="region in image pixels")
        p.add_argument("--mask", help="optional mask PNG (white = keep), same aspect as the image")

    e = sub.add_parser("extract", help="measure a swatch from a reference photo")
    region_args(e)
    e.add_argument("--name", required=True, help="hair | skin | eyes | outfit_main | ...")
    e.add_argument("--spec", help="person spec.yaml to write the swatch into")
    e.add_argument("--card", help="write a swatch card PNG for customer confirmation")
    e.set_defaults(func=cmd_extract)

    c = sub.add_parser("compare", help="compare a candidate region to a target swatch")
    region_args(c)
    c.add_argument("--target-hex")
    c.add_argument("--spec")
    c.add_argument("--name")
    c.add_argument("--max-de", type=float, default=8.0, help="CIEDE2000 threshold (default 8 for stylized art)")
    c.set_defaults(func=cmd_compare)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
