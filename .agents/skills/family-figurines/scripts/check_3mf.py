#!/usr/bin/env python3
"""Validate the exact file you will send to a print vendor. Fails closed.

Checks a .3mf (package + color + mesh) or a .stl (mesh only):
  package   [Content_Types].xml, _rels/.rels points at the model, texture MIME types
            (must be application/vnd.ms-package.3dmanufacturing-3dmodeltexture, NOT image/png)
  color     texture2d paths exist; texture2dgroup -> texture2d ids resolve; triangles that carry pid/p1
            have an object-level pid/pindex (lib3mf rejects them otherwise: MISSINGOBJECTLEVELPID);
            explicit p1/p2/p3 on textured triangles (missing_p2_p3 breaks Three.js / 3DViewer.net);
            UV coords in [0,1]; property indices in range; Rec.709 dark-crush luma < 20 warning
            (optional --plinth-z-mm to evaluate figure triangles above the plinth); overall texel
            density (px/mm); soft batch plinth footprint & bottom-color consistency when >= 2 files
  mesh      boundary edges == 0 (watertight), non-manifold edges == 0, consistent winding,
            degenerate triangles, signed volume > 0, bounding box in mm
  walls     optional --thin-walls (pure-NumPy inward-normal raycast + tangent-plane bevel filter)
            to flag fragile unsupported thin walls / cantilevers below --thin-wall-mm (default 0.8 mm)
  size      file size (warns > 95 MB), texture resolution (warns > 4096 px) and alpha
  lib3mf    if the lib3mf Python package is installed, also loads the file with it and reports its warnings

Examples:
  python3 check_3mf.py exports/v1/maya.3mf --expect-height-mm 45 --thin-walls
  python3 check_3mf.py exports/v1/*.3mf --plinth-z-mm 3.5 --json
Exit code: 0 if every file passes, 1 if any file has errors.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path, PurePosixPath

import numpy as np

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MAT = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL_REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
TEXTURE_CT = "application/vnd.ms-package.3dmanufacturing-3dmodeltexture"
MODEL_CT = "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"
UNIT_TO_MM = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0, "inch": 25.4, "foot": 304.8, "meter": 1000.0}


class Report:
    def __init__(self, path: Path):
        self.path = path
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict = {}

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)

    def as_dict(self):
        return {"file": str(self.path), "pass": not self.errors, "errors": self.errors,
                "warnings": self.warnings, "info": self.info}


# ---------------- mesh & thin-wall checks ----------------

def _transform_verts_mm(verts: np.ndarray, to_mm: float = 1.0, transform: np.ndarray | None = None) -> np.ndarray:
    v = verts.astype(np.float64)
    if transform is not None:
        v = v @ transform[:3, :3].T + transform[:3, 3]
    return v * to_mm


def mesh_checks(rep: Report, verts: np.ndarray, tris: np.ndarray, label: str, to_mm: float = 1.0,
                transform: np.ndarray | None = None, v_mm: np.ndarray | None = None):
    if len(tris) == 0:
        rep.err(f"{label}: no triangles")
        return None
    if tris.max() >= len(verts) or tris.min() < 0:
        rep.err(f"{label}: triangle references a vertex index out of range")
        return None
    v = v_mm if v_mm is not None else _transform_verts_mm(verts, to_mm, transform)
    a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    degenerate = int((areas < 1e-10).sum()) + int(((tris[:, 0] == tris[:, 1]) | (tris[:, 1] == tris[:, 2]) | (tris[:, 0] == tris[:, 2])).sum())
    # directed edges
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    und = np.sort(e, axis=1)
    und_keys = und[:, 0].astype(np.int64) * (len(verts) + 1) + und[:, 1]
    counts = Counter(und_keys.tolist())
    boundary = sum(1 for k, n in counts.items() if n == 1)
    nonmanifold = sum(1 for k, n in counts.items() if n > 2)
    dir_keys = e[:, 0].astype(np.int64) * (len(verts) + 1) + e[:, 1]
    dir_counts = Counter(dir_keys.tolist())
    inconsistent = sum(1 for k, n in dir_counts.items() if n > 1)
    volume = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
    lo, hi = v.min(axis=0), v.max(axis=0)
    dims = (hi - lo).round(3).tolist()
    info = {"vertices": int(len(verts)), "triangles": int(len(tris)), "bbox_mm": dims,
            "volume_mm3": round(abs(volume), 2), "boundary_edges": boundary, "nonmanifold_edges": nonmanifold,
            "inconsistent_winding_edges": inconsistent, "degenerate_triangles": degenerate}
    if boundary:
        rep.err(f"{label}: {boundary} boundary edges (not watertight)")
    if nonmanifold:
        rep.err(f"{label}: {nonmanifold} non-manifold edges")
    if inconsistent:
        rep.err(f"{label}: {inconsistent} edges with inconsistent winding (flipped triangles)")
    if degenerate:
        rep.warn(f"{label}: {degenerate} degenerate triangles")
    if volume < 0:
        rep.err(f"{label}: negative signed volume (normals point inward)")
    if len(tris) > 400_000:
        rep.warn(f"{label}: {len(tris):,} triangles; far finer than printer resolution at figurine size, decimate to cut file size")
    return info


def _build_ray_grid(verts_f32: np.ndarray, tris_i32: np.ndarray, cell: float) -> dict:
    v0 = verts_f32[tris_i32[:, 0]]
    v1 = verts_f32[tris_i32[:, 1]]
    v2 = verts_f32[tris_i32[:, 2]]
    e1 = v1 - v0
    e2 = v2 - v0
    cross = np.cross(e1, e2)
    nl = np.linalg.norm(cross, axis=1)
    valid = nl > 1e-8
    normals = np.zeros_like(cross)
    normals[valid] = cross[valid] / nl[valid, None]
    centroids = (v0 + v1 + v2) / 3.0

    lo = verts_f32.min(axis=0) - 1e-3
    hi = verts_f32.max(axis=0) + 1e-3
    dims = np.maximum(1, np.ceil((hi - lo) / cell).astype(np.int32))
    nx, ny, nz = int(dims[0]), int(dims[1]), int(dims[2])

    t_lo = np.minimum(np.minimum(v0, v1), v2)
    t_hi = np.maximum(np.maximum(v0, v1), v2)
    c0 = np.clip(np.floor((t_lo - lo) / cell).astype(np.int32), 0, dims - 1)
    c1 = np.clip(np.floor((t_hi - lo) / cell).astype(np.int32), 0, dims - 1)
    span = c1 - c0 + 1
    vol = span[:, 0].astype(np.int64) * span[:, 1] * span[:, 2]

    large_idx = np.nonzero((vol > 27) & valid)[0].astype(np.int32)
    small = np.nonzero((vol <= 27) & valid)[0].astype(np.int32)
    one = vol[small] == 1
    idx1 = small[one]
    c_parts = [(c0[idx1, 0] * ny + c0[idx1, 1]) * nz + c0[idx1, 2]]
    t_parts = [idx1]
    multi = small[~one]
    if len(multi):
        mc0, mc1 = c0[multi], c1[multi]
        dx = mc1[:, 0] - mc0[:, 0] + 1
        dy = mc1[:, 1] - mc0[:, 1] + 1
        dz = mc1[:, 2] - mc0[:, 2] + 1
        cnt = dx * dy * dz
        rep_tri = np.repeat(multi, cnt)
        starts = np.cumsum(cnt) - cnt
        loc = np.arange(len(rep_tri), dtype=np.int32) - np.repeat(starts, cnt)
        rdz = np.repeat(dz, cnt)
        rdy = np.repeat(dy, cnt)
        oz = loc % rdz
        tmp = loc // rdz
        oy = tmp % rdy
        ox = tmp // rdy
        gx = np.repeat(mc0[:, 0], cnt) + ox
        gy = np.repeat(mc0[:, 1], cnt) + oy
        gz = np.repeat(mc0[:, 2], cnt) + oz
        c_parts.append((gx * ny + gy) * nz + gz)
        t_parts.append(rep_tri)

    all_cells = np.concatenate(c_parts) if c_parts else np.zeros(0, dtype=np.int32)
    all_tris = np.concatenate(t_parts) if t_parts else np.zeros(0, dtype=np.int32)
    if len(all_cells):
        ord_c = np.argsort(all_cells)
        all_cells = all_cells[ord_c]
        all_tris = all_tris[ord_c]
    cell_starts = np.searchsorted(all_cells, np.arange(nx * ny * nz + 1, dtype=np.int64), side="left")
    return {
        "v0": v0, "e1": e1, "e2": e2, "valid": valid, "normals": normals, "centroids": centroids,
        "lo": lo, "dims": dims, "cell": cell, "all_tris": all_tris, "cell_starts": cell_starts,
        "large_idx": large_idx,
    }


def _cast_exit_rays(g: dict, origins: np.ndarray, dirs: np.ndarray, max_d: float,
                    self_idx: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Pure-NumPy Möller-Trumbore inward raycast returning nearest exiting face distance < max_d."""
    n_rays = len(origins)
    min_t = np.full(n_rays, np.inf, dtype=np.float32)
    hit_tri = np.full(n_rays, -1, dtype=np.int32)
    if n_rays == 0:
        return min_t, hit_tri

    lo, dims, cell = g["lo"], g["dims"], g["cell"]
    ny, nz = int(dims[1]), int(dims[2])
    v0, e1, e2, normals = g["v0"], g["e1"], g["e2"], g["normals"]
    all_tris, cell_starts, large_idx = g["all_tris"], g["cell_starts"], g["large_idx"]

    ray_o = origins + dirs * 1e-4
    ray_end = origins + dirs * max_d
    r_lo = np.minimum(ray_o, ray_end)
    r_hi = np.maximum(ray_o, ray_end)

    def _test_pairs(pair_ray: np.ndarray, pair_tri: np.ndarray) -> None:
        if len(pair_ray) == 0:
            return
        if self_idx is not None:
            keep = pair_tri != self_idx[pair_ray]
            pair_ray, pair_tri = pair_ray[keep], pair_tri[keep]
            if len(pair_ray) == 0:
                return
        # Exiting solid into air: dot(ray_dir, n_hit) > 0.35
        keep = np.einsum("ij,ij->i", dirs[pair_ray], normals[pair_tri]) > 0.35
        pair_ray, pair_tri = pair_ray[keep], pair_tri[keep]
        if len(pair_ray) == 0:
            return

        ro, rd = ray_o[pair_ray], dirs[pair_ray]
        tv0, te1, te2 = v0[pair_tri], e1[pair_tri], e2[pair_tri]
        h = np.cross(rd, te2)
        det = np.einsum("ij,ij->i", te1, h)
        m = np.abs(det) > 1e-9
        if not m.any():
            return
        inv_d = 1.0 / det[m]
        s = ro[m] - tv0[m]
        u = np.einsum("ij,ij->i", s, h[m]) * inv_d
        m2 = (u >= -1e-5) & (u <= 1.0 + 1e-5)
        if not m2.any():
            return
        q = np.cross(s[m2], te1[m][m2])
        v = np.einsum("ij,ij->i", rd[m][m2], q) * inv_d[m2]
        m3 = (v >= -1e-5) & (u[m2] + v <= 1.0 + 1e-5)
        if not m3.any():
            return
        t = np.einsum("ij,ij->i", te2[m][m2][m3], q[m3]) * inv_d[m2][m3]
        m4 = (t > 1e-4) & (t < max_d)
        if not m4.any():
            return
        hr = pair_ray[m][m2][m3][m4]
        ht = pair_tri[m][m2][m3][m4]
        tt = t[m4]
        ord_t = np.argsort(tt)[::-1]
        hr, ht, tt = hr[ord_t], ht[ord_t], tt[ord_t]
        better = tt < min_t[hr]
        if better.any():
            min_t[hr[better]] = tt[better]
            hit_tri[hr[better]] = ht[better]

    rc0 = np.clip(np.floor((r_lo - lo) / cell).astype(np.int32), 0, dims - 1)
    rc1 = np.clip(np.floor((r_hi - lo) / cell).astype(np.int32), 0, dims - 1)
    dx = rc1[:, 0] - rc0[:, 0] + 1
    dy = rc1[:, 1] - rc0[:, 1] + 1
    dz = rc1[:, 2] - rc0[:, 2] + 1
    cnt = dx * dy * dz
    r_rep = np.repeat(np.arange(n_rays, dtype=np.int32), cnt)
    starts = np.cumsum(cnt) - cnt
    loc = np.arange(len(r_rep), dtype=np.int32) - np.repeat(starts, cnt)
    rdz = np.repeat(dz, cnt)
    rdy = np.repeat(dy, cnt)
    oz = loc % rdz
    tmp = loc // rdz
    oy = tmp % rdy
    ox = tmp // rdy
    rcell = ((np.repeat(rc0[:, 0], cnt) + ox) * ny + (np.repeat(rc0[:, 1], cnt) + oy)) * nz + (np.repeat(rc0[:, 2], cnt) + oz)

    tc = cell_starts[rcell + 1] - cell_starts[rcell]
    nz_m = tc > 0
    r_rep, rcell, tc = r_rep[nz_m], rcell[nz_m], tc[nz_m]
    cum = np.cumsum(tc, dtype=np.int64)
    pos, n_rc = 0, len(rcell)
    while pos < n_rc:
        bc = cum[pos - 1] if pos > 0 else 0
        end = max(pos + 1, int(np.searchsorted(cum, bc + 1_500_000, side="right")))
        c_rays, c_cells, c_cnt = r_rep[pos:end], rcell[pos:end], tc[pos:end]
        pair_ray = np.repeat(c_rays, c_cnt)
        ps = np.cumsum(c_cnt) - c_cnt
        ploc = np.arange(len(pair_ray), dtype=np.int32) - np.repeat(ps, c_cnt)
        pair_tri = all_tris[np.repeat(cell_starts[c_cells], c_cnt) + ploc]
        _test_pairs(pair_ray, pair_tri)
        pos = end

    if len(large_idx):
        lt_lo = np.minimum(np.minimum(v0[large_idx], v0[large_idx] + e1[large_idx]), v0[large_idx] + e2[large_idx])
        lt_hi = np.maximum(np.maximum(v0[large_idx], v0[large_idx] + e1[large_idx]), v0[large_idx] + e2[large_idx])
        for i0 in range(0, n_rays, 2000):
            i1 = min(n_rays, i0 + 2000)
            ov = ((r_hi[i0:i1, None, :] >= lt_lo[None, :, :]) & (r_lo[i0:i1, None, :] <= lt_hi[None, :, :])).all(axis=2)
            rr, ll = np.nonzero(ov)
            if len(rr):
                _test_pairs((rr + i0).astype(np.int32), large_idx[ll])

    return min_t, hit_tri


def thin_wall_check(rep: Report, v_mm: np.ndarray, tris: np.ndarray, label: str,
                    thresh_mm: float = 0.8, n_samples: int = 25000) -> dict:
    """Detect fragile thin walls/cantilevers (< thresh_mm) while filtering solid-backed micro-bevels."""
    verts_f32 = v_mm.astype(np.float32)
    tris_i32 = tris.astype(np.int32)
    g = _build_ray_grid(verts_f32, tris_i32, float(max(thresh_mm, 0.5)))
    v_idx = np.nonzero(g["valid"])[0].astype(np.int32)
    if len(v_idx) == 0:
        return {"threshold_mm": thresh_mm, "sampled": 0, "thin_samples": 0, "fragile_samples": 0}

    if len(v_idx) > n_samples:
        s_idx = v_idx[np.floor(np.arange(n_samples) * (len(v_idx) / n_samples)).astype(np.int32)]
    else:
        s_idx = v_idx

    t1, h1 = _cast_exit_rays(g, g["centroids"][s_idx], -g["normals"][s_idx], thresh_mm, self_idx=s_idx)
    thin_mask = (h1 >= 0) & (t1 < thresh_mm)
    thin_count = int(thin_mask.sum())
    if thin_count == 0:
        return {
            "threshold_mm": thresh_mm, "sampled": int(len(s_idx)),
            "thin_samples": 0, "fragile_samples": 0, "fragile_pct": 0.0,
            "wire_samples": 0, "sheet_samples": 0, "top_clusters": [],
        }

    # Pass 2: probe 4 orthogonal tangent directions from midpoint M to filter solid-backed bevels
    th_idx = np.nonzero(thin_mask)[0]
    th_tris = s_idx[th_idx]
    th_t = t1[th_idx]
    mid = g["centroids"][th_tris] - g["normals"][th_tris] * (0.5 * th_t[:, None])
    n = g["normals"][th_tris]
    up = np.where((np.abs(n[:, 2]) < 0.9)[:, None],
                  np.array([0.0, 0.0, 1.0], dtype=np.float32),
                  np.array([1.0, 0.0, 0.0], dtype=np.float32))
    u = np.cross(n, up)
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-8)
    v = np.cross(n, u)

    tu_p, _ = _cast_exit_rays(g, mid, u, thresh_mm)
    tu_m, _ = _cast_exit_rays(g, mid, -u, thresh_mm)
    tv_p, _ = _cast_exit_rays(g, mid, v, thresh_mm)
    tv_m, _ = _cast_exit_rays(g, mid, -v, thresh_mm)

    dots = np.einsum("ij,ij->i", g["normals"][th_tris], g["normals"][h1[th_idx]])
    u_thick = np.minimum(tu_p, thresh_mm) + np.minimum(tu_m, thresh_mm)
    v_thick = np.minimum(tv_p, thresh_mm) + np.minimum(tv_m, thresh_mm)
    is_wire = (u_thick < thresh_mm) | (v_thick < thresh_mm)
    is_bevel_u = (np.minimum(tu_p, tu_m) < 0.25) & (np.maximum(tu_p, tu_m) >= thresh_mm)
    is_bevel_v = (np.minimum(tv_p, tv_m) < 0.25) & (np.maximum(tv_p, tv_m) >= thresh_mm)
    is_sheet = (dots < -0.85) & (~is_bevel_u) & (~is_bevel_v) & (~is_wire)
    fragile = is_wire | is_sheet

    frag_cnt = int(fragile.sum())
    wire_cnt = int(is_wire.sum())
    sheet_cnt = int(is_sheet.sum())
    res = {
        "threshold_mm": thresh_mm,
        "sampled": int(len(s_idx)),
        "thin_samples": thin_count,
        "fragile_samples": frag_cnt,
        "fragile_pct": round(100.0 * frag_cnt / len(s_idx), 2),
        "wire_samples": wire_cnt,
        "sheet_samples": sheet_cnt,
        "top_clusters": [],
    }
    if frag_cnt > 0:
        pts = g["centroids"][th_tris[fragile]]
        ts = th_t[fragile]
        res["min_mm"] = round(float(ts.min()), 3)
        res["p10_mm"] = round(float(np.percentile(ts, 10)), 3)
        res["median_mm"] = round(float(np.median(ts)), 3)
        vox = np.floor((pts - g["lo"]) / 4.0).astype(np.int32)
        keys = (vox[:, 0].astype(np.int64) * 1000 + vox[:, 1]) * 1000 + vox[:, 2]
        uk, cnt = np.unique(keys, return_counts=True)
        clusters = []
        for c, k in sorted(zip(cnt, uk), reverse=True)[:5]:
            m = keys == k
            clusters.append({
                "samples": int(c),
                "center_mm": [round(float(x), 1) for x in pts[m].mean(axis=0)],
                "min_mm": round(float(ts[m].min()), 3),
                "median_mm": round(float(np.median(ts[m])), 3),
            })
        res["top_clusters"] = clusters
        if frag_cnt >= 2:
            top0 = clusters[0]
            rep.warn(
                f"{label}: {frag_cnt}/{len(s_idx)} ({res['fragile_pct']}%) sampled faces are fragile thin walls "
                f"< {thresh_mm} mm (wire={wire_cnt}, sheet={sheet_cnt}, min={res['min_mm']} mm, med={res['median_mm']} mm; "
                f"largest cluster {top0['samples']} hits near {top0['center_mm']} mm @ med {top0['median_mm']} mm)"
            )
    return res


# ---------------- STL ----------------

def read_stl(data: bytes):
    if len(data) >= 84:
        n = struct.unpack("<I", data[80:84])[0]
        if 84 + n * 50 == len(data):
            rec = np.frombuffer(data[84:], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n)
            pts = rec["v"].reshape(-1, 3)
            return weld(pts)
    pts = []
    for line in data.decode("utf-8", "ignore").splitlines():
        s = line.strip().split()
        if s[:1] == ["vertex"]:
            pts.append([float(x) for x in s[1:4]])
    return weld(np.array(pts, dtype=np.float64))


def weld(pts: np.ndarray):
    q = np.round(pts.astype(np.float64), 5)
    uniq, inv = np.unique(q, axis=0, return_inverse=True)
    return uniq, inv.reshape(-1, 3)


def check_stl(path: Path, rep: Report, thin_walls: bool = False, thin_wall_mm: float = 0.8):
    verts, tris = read_stl(path.read_bytes())
    v_mm = _transform_verts_mm(verts, 1.0, None)
    info = mesh_checks(rep, verts, tris, "mesh", v_mm=v_mm)
    rep.info["mesh"] = info
    if thin_walls and info is not None:
        rep.info["thin_walls"] = thin_wall_check(rep, v_mm, tris, "mesh", thresh_mm=thin_wall_mm)
    rep.warn("STL carries no color; use it only for single-color fallback")


# ---------------- 3MF ----------------

def parse_transform(s: str | None) -> np.ndarray | None:
    if not s:
        return None
    m = [float(x) for x in s.split()]
    if len(m) != 12:
        return None
    t = np.eye(4)
    t[:3, :3] = np.array([[m[0], m[3], m[6]], [m[1], m[4], m[7]], [m[2], m[5], m[8]]])
    t[:3, 3] = [m[9], m[10], m[11]]
    return t


def _sample_rgb_at_uv(rgb: np.ndarray, uv: np.ndarray) -> np.ndarray:
    """Sample uint8 RGB image (H, W, 3) at 3MF UV coords (u in [0,1], v=0 bottom -> v=1 top)."""
    h, w = rgb.shape[:2]
    px = np.clip(np.rint(uv[:, 0] * (w - 1)).astype(np.int32), 0, w - 1)
    py = np.clip(np.rint((1.0 - uv[:, 1]) * (h - 1)).astype(np.int32), 0, h - 1)
    return rgb[py, px]


def check_3mf(path: Path, rep: Report, plinth_z_mm: float | None = None,
              thin_walls: bool = False, thin_wall_mm: float = 0.8):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        rep.err("not a valid zip/3MF package")
        return
    names = set(z.namelist())
    norm = {n.lstrip("/"): n for n in names}

    # content types
    ct_defaults, ct_overrides = {}, {}
    if "[Content_Types].xml" not in names:
        rep.err("missing [Content_Types].xml")
    else:
        ct = ET.fromstring(z.read("[Content_Types].xml"))
        for el in ct:
            tag = el.tag.split("}")[-1]
            if tag == "Default":
                ct_defaults[el.get("Extension", "").lower()] = el.get("ContentType")
            elif tag == "Override":
                ct_overrides[el.get("PartName", "").lstrip("/")] = el.get("ContentType")

    def content_type(part: str):
        part = part.lstrip("/")
        if part in ct_overrides:
            return ct_overrides[part]
        return ct_defaults.get(PurePosixPath(part).suffix.lstrip(".").lower())

    # root relationship -> model part
    model_part = None
    if "_rels/.rels" not in names:
        rep.err("missing _rels/.rels")
    else:
        rels = ET.fromstring(z.read("_rels/.rels"))
        for r in rels:
            if r.get("Type") == MODEL_REL:
                model_part = r.get("Target", "").lstrip("/")
        if not model_part:
            rep.err("_rels/.rels has no 3D model relationship")
    if model_part is None:
        model_part = "3D/3dmodel.model"
    if model_part not in norm:
        rep.err(f"model part {model_part} not found in package")
        return
    if content_type(model_part) != MODEL_CT:
        rep.err(f"model part content type is {content_type(model_part)!r}, expected {MODEL_CT}")

    root = ET.fromstring(z.read(norm[model_part]))
    unit = root.get("unit", "millimeter")
    to_mm = UNIT_TO_MM.get(unit, 1.0)
    rep.info["unit"] = unit
    res = root.find(f"{{{CORE}}}resources")
    if res is None:
        rep.err("model has no <resources>")
        return

    # textures and property groups
    textures: dict[str, str] = {}
    tex_rgb: dict[str, np.ndarray] = {}
    for t in res.findall(f"{{{MAT}}}texture2d"):
        tid, tpath = t.get("id"), (t.get("path") or "").lstrip("/")
        textures[tid] = tpath
        if tpath not in norm:
            rep.err(f"texture2d {tid}: {tpath} missing from package")
            continue
        ctype = content_type(tpath)
        if ctype != TEXTURE_CT:
            rep.err(f"texture {tpath} registered as {ctype!r} in [Content_Types].xml; must be {TEXTURE_CT}")
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(z.read(norm[tpath])))
            rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
            tex_rgb[tid] = rgb
            rep.info.setdefault("textures", []).append({"path": tpath, "size": list(im.size), "mode": im.mode,
                                                        "kb": round(z.getinfo(norm[tpath]).file_size / 1024)})
            if max(im.size) > 4096:
                rep.warn(f"texture {tpath} is {im.size[0]}x{im.size[1]}; <= 2048 px per solo person or 4096 for multi-person atlases is plenty at figurine scale")
            if im.mode in ("RGBA", "LA"):
                rep.warn(f"texture {tpath} has an alpha channel; some printer software mishandles it")
        except Exception as ex:  # noqa: BLE001
            rep.warn(f"could not open texture {tpath}: {ex}")

    groups: dict[str, int] = {}
    group_uv: dict[str, tuple[str | None, np.ndarray]] = {}
    for g in res.findall(f"{{{MAT}}}texture2dgroup"):
        gid, texid = g.get("id"), g.get("texid")
        if texid not in textures:
            rep.err(f"texture2dgroup {gid} references missing texture2d {texid}")
        uv = np.array([[float(c.get("u")), float(c.get("v"))] for c in g.findall(f"{{{MAT}}}tex2coord")], dtype=np.float32) if len(g) else np.zeros((0, 2), dtype=np.float32)
        groups[gid] = len(uv)
        group_uv[gid] = (texid, uv)
        if len(uv) and ((uv < -1e-6) | (uv > 1 + 1e-6)).any():
            rep.warn(f"texture2dgroup {gid}: {int(((uv < 0) | (uv > 1)).any(axis=1).sum())} UV coords outside [0,1]")
    colorgroups = {g.get("id"): len(g) for g in res.findall(f"{{{MAT}}}colorgroup")}
    basemats = {g.get("id"): len(g) for g in res.findall(f"{{{CORE}}}basematerials")}
    prop_sizes = {**groups, **colorgroups, **basemats}

    # build items -> transforms
    transforms = {}
    build = root.find(f"{{{CORE}}}build")
    if build is None or not len(build):
        rep.err("model has no <build> items (nothing would print)")
    else:
        for item in build:
            transforms[item.get("objectid")] = parse_transform(item.get("transform"))

    has_color = False
    total_uv_px2 = 0.0
    total_uv_mm2 = 0.0
    dark_area_mm2 = 0.0
    eval_area_mm2 = 0.0
    bottom_rgbs: list[np.ndarray] = []
    bottom_xy_pts: list[np.ndarray] = []

    objects = res.findall(f"{{{CORE}}}object")
    rep.info["objects"] = []
    for obj in objects:
        oid = obj.get("id")
        mesh = obj.find(f"{{{CORE}}}mesh")
        if mesh is None:
            continue
        vs = mesh.find(f"{{{CORE}}}vertices")
        ts = mesh.find(f"{{{CORE}}}triangles")
        verts = np.array([[float(v.get("x")), float(v.get("y")), float(v.get("z"))] for v in vs], dtype=np.float64)
        tri_els = list(ts)
        n_tris = len(tri_els)
        tris = np.empty((n_tris, 3), dtype=np.int64)
        obj_pid = obj.get("pid")
        obj_pindex = obj.get("pindex")

        uses_props = False
        missing_p2_p3 = 0
        unknown_gid_reported = False
        oob_reported = False
        # Group textured triangles by gid for fast vectorized UV/luma/density checks
        tex_tri_indices: dict[str, list[int]] = {}
        tex_tri_pids: dict[str, list[tuple[int, int, int]]] = {}

        for i, t_el in enumerate(tri_els):
            att = t_el.attrib
            tris[i, 0] = int(att["v1"])
            tris[i, 1] = int(att["v2"])
            tris[i, 2] = int(att["v3"])
            pid = att.get("pid")
            p1, p2, p3 = att.get("p1"), att.get("p2"), att.get("p3")
            if pid is not None or p1 is not None:
                uses_props = True
            gid = pid or obj_pid
            if gid is not None and (uses_props or obj_pid in groups):
                if gid not in prop_sizes:
                    if not unknown_gid_reported:
                        rep.err(f"object {oid}: triangle {i} references unknown property group {gid}")
                        unknown_gid_reported = True
                    continue
                n_prop = prop_sizes[gid]
                if gid in groups:
                    if p1 is None or p2 is None or p3 is None:
                        missing_p2_p3 += 1
                    else:
                        i1, i2, i3 = int(p1), int(p2), int(p3)
                        if not (0 <= i1 < n_prop and 0 <= i2 < n_prop and 0 <= i3 < n_prop):
                            if not oob_reported:
                                rep.err(f"object {oid}: triangle {i} property index out of range for group {gid} (size {n_prop})")
                                oob_reported = True
                        else:
                            tex_tri_indices.setdefault(gid, []).append(i)
                            tex_tri_pids.setdefault(gid, []).append((i1, i2, i3))
                else:
                    for pval in (p1, p2, p3):
                        if pval is not None and not (0 <= int(pval) < n_prop):
                            if not oob_reported:
                                rep.err(f"object {oid}: triangle {i} property index out of range for group {gid} (size {n_prop})")
                                oob_reported = True
                            break

        if uses_props:
            has_color = True
            if obj_pid is None:
                rep.err(f"object {oid}: triangles carry pid/p1 but the object has no object-level pid "
                        f"(lib3mf: MISSINGOBJECTLEVELPID; printer software may drop all color)")
            elif obj_pindex is None:
                rep.err(f"object {oid}: object-level pid without pindex")
        if missing_p2_p3:
            rep.err(
                f"object {oid}: {missing_p2_p3} textured triangles omit explicit p1/p2/p3 "
                f"(missing_p2_p3; Three.js/3DViewer.net misrender solid-swatch UVs as corrupt brown — jitter identical UV corners by 1e-5)"
            )

        v_mm = _transform_verts_mm(verts, to_mm, transforms.get(oid)) if len(verts) else verts
        info = mesh_checks(rep, verts, tris, f"object {oid}", to_mm, transforms.get(oid), v_mm=v_mm)
        if info:
            info["id"] = oid
            info["colored"] = uses_props
            if thin_walls:
                tw = thin_wall_check(rep, v_mm, tris, f"object {oid}", thresh_mm=thin_wall_mm)
                info["thin_walls"] = tw
            rep.info["objects"].append(info)

            # Geometry quantities for UV density, dark-crush luma, and plinth metadata
            min_z = float(v_mm[:, 2].min())
            bot_v = v_mm[v_mm[:, 2] <= min_z + 0.5]
            if len(bot_v) >= 3:
                bottom_xy_pts.append(bot_v[:, :2])

            a = v_mm[tris[:, 0]]
            b = v_mm[tris[:, 1]]
            c = v_mm[tris[:, 2]]
            tri_cross = np.cross(b - a, c - a)
            tri_norm_len = np.linalg.norm(tri_cross, axis=1)
            tri_areas = 0.5 * tri_norm_len
            tri_centroids = (a + b + c) / 3.0
            tri_nz = np.divide(tri_cross[:, 2], tri_norm_len, out=np.zeros_like(tri_norm_len), where=tri_norm_len > 1e-12)

            for gid, tidx_list in tex_tri_indices.items():
                texid, uv_arr = group_uv[gid]
                if texid not in tex_rgb or not len(uv_arr):
                    continue
                rgb = tex_rgb[texid]
                h_px, w_px = rgb.shape[:2]
                tidx = np.asarray(tidx_list, dtype=np.int64)
                pids = np.asarray(tex_tri_pids[gid], dtype=np.int64)
                uv0 = uv_arr[pids[:, 0]]
                uv1 = uv_arr[pids[:, 1]]
                uv2 = uv_arr[pids[:, 2]]
                areas_g = tri_areas[tidx]
                cent_g = tri_centroids[tidx]

                # 1. Overall texel density (exclude zero-area solid-swatch UVs)
                du1 = (uv1 - uv0) * np.array([w_px, h_px], dtype=np.float32)
                du2 = (uv2 - uv0) * np.array([w_px, h_px], dtype=np.float32)
                uv_px2 = 0.5 * np.abs(du1[:, 0] * du2[:, 1] - du1[:, 1] * du2[:, 0])
                real_uv = (uv_px2 > 1e-3) & (areas_g > 1e-10)
                if real_uv.any():
                    total_uv_px2 += float(uv_px2[real_uv].sum())
                    total_uv_mm2 += float(areas_g[real_uv].sum())

                # 2. Vectorized Rec.709 dark-crush luma < 20 (optional --plinth-z-mm filter)
                if plinth_z_mm is not None:
                    luma_mask = cent_g[:, 2] > (min_z + plinth_z_mm)
                else:
                    luma_mask = np.ones(len(tidx), dtype=bool)
                if luma_mask.any():
                    a_eval = areas_g[luma_mask]
                    u0, u1, u2 = uv0[luma_mask], uv1[luma_mask], uv2[luma_mask]
                    uc = (u0 + u1 + u2) / 3.0
                    # Sample centroid + 3 interior points per triangle (avoids UV gutter bleed)
                    dark_frac = np.zeros(len(a_eval), dtype=np.float64)
                    for sp in (uc, (2.0 * u0 + uc) / 3.0, (2.0 * u1 + uc) / 3.0, (2.0 * u2 + uc) / 3.0):
                        px_rgb = _sample_rgb_at_uv(rgb, sp).astype(np.float32)
                        luma = 0.2126 * px_rgb[:, 0] + 0.7152 * px_rgb[:, 1] + 0.0722 * px_rgb[:, 2]
                        dark_frac += (luma < 20.0)
                    dark_frac *= 0.25
                    dark_area_mm2 += float((dark_frac * a_eval).sum())
                    eval_area_mm2 += float(a_eval.sum())

                # 3. Bottom-face RGB for batch plinth consistency
                bot_m = (cent_g[:, 2] <= min_z + 0.5) & (tri_nz[tidx] < -0.5)
                if bot_m.any():
                    uc_bot = (uv0[bot_m] + uv1[bot_m] + uv2[bot_m]) / 3.0
                    bottom_rgbs.append(_sample_rgb_at_uv(rgb, uc_bot))

    if total_uv_mm2 > 0:
        density = math.sqrt(total_uv_px2 / total_uv_mm2)
        rep.info["texel_density_px_per_mm"] = round(density, 1)
        if density < 15.0:
            rep.warn(f"low overall texel density {density:.1f} px/mm (< 15 px/mm; textured detail may print blurry)")

    if eval_area_mm2 > 0:
        dark_pct = 100.0 * dark_area_mm2 / eval_area_mm2
        rep.info["dark_crush_pct"] = round(dark_pct, 2)
        if plinth_z_mm is not None:
            rep.info["dark_crush_plinth_z_mm"] = plinth_z_mm
        if dark_pct > 0.5:
            scope = f"above plinth ({plinth_z_mm} mm)" if plinth_z_mm is not None else "textured surface"
            rep.warn(f"dark-crush: {dark_pct:.2f}% of {scope} has Rec.709 luma < 20 (full-color resin prints muddy/black; lift shadows to luma >= 28)")

    if bottom_xy_pts:
        all_bot_xy = np.concatenate(bottom_xy_pts, axis=0)
        span_xy = all_bot_xy.max(axis=0) - all_bot_xy.min(axis=0)
        plinth_info: dict = {"footprint_mm": [round(float(span_xy[0]), 2), round(float(span_xy[1]), 2)]}
        if bottom_rgbs:
            med_rgb = np.median(np.concatenate(bottom_rgbs, axis=0), axis=0)
            plinth_info["bottom_rgb"] = [int(round(float(c))) for c in med_rgb]
        rep.info["plinth"] = plinth_info

    if not has_color:
        rep.warn("no triangle-level color or texture found: this will print in a single color")
    rep.info["has_color"] = has_color
    rep.info["file_mb"] = round(path.stat().st_size / 1e6, 2)
    if rep.info["file_mb"] > 95:
        rep.warn(f"file is {rep.info['file_mb']} MB; many vendor uploaders cap uploads at ~100 MB")

    # optional lib3mf round-trip
    try:
        import lib3mf  # type: ignore

        wrapper = lib3mf.get_wrapper()
        model = wrapper.CreateModel()
        reader = model.QueryReader("3mf")
        reader.ReadFromFile(str(path))
        nw = reader.GetWarningCount()
        for i in range(nw):
            msg, code = reader.GetWarning(i)
            rep.warn(f"lib3mf warning {code}: {msg}")
        rep.info["lib3mf"] = "loaded"
    except ImportError:
        rep.info["lib3mf"] = "not installed (pip install lib3mf for an extra round-trip check)"
    except Exception as ex:  # noqa: BLE001
        rep.err(f"lib3mf failed to load the file: {ex}")


def check_batch_plinths(reports: list[Report]) -> None:
    """Soft-warn when plinth footprint (> 0.5 mm) or bottom RGB (dist > 12) differs across a multi-file batch."""
    fps = [(r, r.info["plinth"]["footprint_mm"]) for r in reports if r.info.get("plinth", {}).get("footprint_mm")]
    if len(fps) >= 2:
        med_x = float(np.median([fp[0] for _, fp in fps]))
        med_y = float(np.median([fp[1] for _, fp in fps]))
        for r, (dx, dy) in fps:
            if abs(dx - med_x) > 0.5 or abs(dy - med_y) > 0.5:
                r.warn(f"batch plinth footprint {dx:.2f}x{dy:.2f} mm differs from batch median {med_x:.2f}x{med_y:.2f} mm (OK only if mixed base sizes are intentional)")

    rgbs = [(r, r.info["plinth"]["bottom_rgb"]) for r in reports if r.info.get("plinth", {}).get("bottom_rgb")]
    if len(rgbs) >= 2:
        med_rgb = np.median(np.array([c for _, c in rgbs], dtype=np.float64), axis=0)
        med_int = [int(round(float(c))) for c in med_rgb]
        for r, rgb in rgbs:
            dist = float(np.linalg.norm(np.array(rgb, dtype=np.float64) - med_rgb))
            if dist > 12.0:
                r.warn(f"batch plinth bottom RGB {rgb} differs from batch median {med_int} (dist {dist:.1f} > 12; verify consistent base color across set)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--expect-height-mm", type=float, help="expected Z height; error if off by more than --tol-mm")
    ap.add_argument("--tol-mm", type=float, default=0.5)
    ap.add_argument("--plinth-z-mm", type=float, help="exclude triangles <= min_z + plinth_z_mm from dark-crush luma check")
    ap.add_argument("--thin-walls", action="store_true", help="run pure-NumPy inward-normal raycast + bevel filter for thin walls")
    ap.add_argument("--thin-wall-mm", type=float, default=0.8, help="thin-wall warning threshold in mm (default: 0.8)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = ap.parse_args()

    reports = []
    for f in a.files:
        p = Path(f)
        rep = Report(p)
        if not p.exists():
            rep.err("file not found")
        elif p.suffix.lower() == ".3mf":
            check_3mf(p, rep, plinth_z_mm=a.plinth_z_mm, thin_walls=a.thin_walls, thin_wall_mm=a.thin_wall_mm)
        elif p.suffix.lower() == ".stl":
            check_stl(p, rep, thin_walls=a.thin_walls, thin_wall_mm=a.thin_wall_mm)
        else:
            rep.err("unsupported file type (use .3mf or .stl)")
        if a.expect_height_mm is not None:
            objs = rep.info.get("objects") or ([rep.info["mesh"]] if rep.info.get("mesh") else [])
            if objs:
                z = max(o["bbox_mm"][2] for o in objs if o)
                rep.info["height_mm"] = z
                if abs(z - a.expect_height_mm) > a.tol_mm:
                    rep.err(f"height {z} mm differs from expected {a.expect_height_mm} mm")
        reports.append(rep)

    if len(reports) >= 2:
        check_batch_plinths(reports)

    if a.json:
        print(json.dumps([r.as_dict() for r in reports], indent=2))
    else:
        for r in reports:
            print(f"{'PASS' if not r.errors else 'FAIL'}  {r.path}")
            for o in r.info.get("objects", []) or ([r.info["mesh"]] if r.info.get("mesh") else []):
                if o:
                    print(f"      {o['triangles']:,} tris, bbox {o['bbox_mm']} mm, volume {o['volume_mm3']:,} mm3")
            for e in r.errors:
                print(f"  error: {e}")
            for w in r.warnings:
                print(f"  warning: {w}")
    sys.exit(0 if all(not r.errors for r in reports) else 1)


if __name__ == "__main__":
    main()
