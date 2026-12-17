#!/usr/bin/env python3
"""Lean smoke and guardrail tests for the family-figurines kit.

Uses only synthetic fixtures inside temporary directories. Run with:
  python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw
import trimesh
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / ".agents" / "skills" / "family-figurines"
SCRIPTS = SKILL_DIR / "scripts"


def run_py(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )


def build_valid_textured_3mf(
    path: Path,
    height_mm: float = 50.0,
    radius_mm: float = 10.0,
    color: tuple[int, int, int] = (70, 130, 190),
    mesh: trimesh.Trimesh | None = None,
    texture_img: Image.Image | None = None,
    uv_per_face=None,
) -> None:
    """Export a watertight textured mesh via lib3mf using the .texture attachment gotcha."""
    import lib3mf  # type: ignore

    if mesh is None:
        mesh = trimesh.creation.cylinder(radius=radius_mm, height=height_mm, sections=24)
        mesh.apply_translation([0.0, 0.0, height_mm / 2.0])

    wrapper = lib3mf.get_wrapper()
    model = wrapper.CreateModel()
    model.SetUnit(lib3mf.ModelUnit.MilliMeter)
    mesh_obj = model.AddMeshObject()
    mesh_obj.SetName("synthetic")

    for v in mesh.vertices:
        pos = lib3mf.Position()
        pos.Coordinates[0], pos.Coordinates[1], pos.Coordinates[2] = map(float, v)
        mesh_obj.AddVertex(pos)
    for f in mesh.faces:
        tri = lib3mf.Triangle()
        tri.Indices[0], tri.Indices[1], tri.Indices[2] = map(int, f)
        mesh_obj.AddTriangle(tri)

    png_buf = io.BytesIO()
    im = texture_img if texture_img is not None else Image.new("RGB", (64, 64), color)
    im.save(png_buf, format="PNG")
    att = model.AddAttachment("/3D/Texture/albedo.texture", "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dtexture")
    att.ReadFromBuffer(png_buf.getvalue())
    tex = model.AddTexture2DFromAttachment(att)
    tex.SetContentType(lib3mf.TextureType.PNG)
    tgroup = model.AddTexture2DGroup(tex)
    tg_id = tgroup.GetResourceID()

    if uv_per_face is None:
        pids = []
        for u, v in ((0.2, 0.2), (0.8, 0.2), (0.5, 0.8)):
            tc = lib3mf.Tex2Coord()
            tc.U, tc.V = u, v
            pids.append(tgroup.AddTex2Coord(tc))
        first_pid = pids[0]
        for ti in range(len(mesh.faces)):
            tp = lib3mf.TriangleProperties()
            tp.ResourceID = tg_id
            tp.PropertyIDs[0], tp.PropertyIDs[1], tp.PropertyIDs[2] = pids[0], pids[1], pids[2]
            mesh_obj.SetTriangleProperties(ti, tp)
    else:
        uv_cache: dict[tuple[float, float], int] = {}
        first_pid = None
        for ti, tri_uvs in enumerate(uv_per_face):
            tp = lib3mf.TriangleProperties()
            tp.ResourceID = tg_id
            for k, (u, v) in enumerate(tri_uvs):
                key = (round(float(u), 6), round(float(v), 6))
                if key not in uv_cache:
                    tc = lib3mf.Tex2Coord()
                    tc.U, tc.V = key[0], key[1]
                    uv_cache[key] = tgroup.AddTex2Coord(tc)
                tp.PropertyIDs[k] = uv_cache[key]
                if first_pid is None:
                    first_pid = uv_cache[key]
            mesh_obj.SetTriangleProperties(ti, tp)
    mesh_obj.SetObjectLevelProperty(tg_id, first_pid)

    model.AddBuildItem(mesh_obj, wrapper.GetIdentityTransform())
    model.QueryWriter("3mf").WriteToFile(str(path))


class TestKit(unittest.TestCase):
    def test_no_private_data_or_secrets_in_kit(self):
        forbidden = re.compile(
            r"(?:drive|docs)\.google\.com/[^\s)\"']+"
            r"|\b(?:msy_[A-Za-z0-9]{8,}|sk-[A-Za-z0-9]{15,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{15,})\b"
            r"|[A-Za-z0-9._%+-]+@gmail\.com\b"
            r"|/(?:home|Users)/[A-Za-z0-9._-]+/",
            re.IGNORECASE,
        )
        hits = []
        for p in REPO_ROOT.rglob("*"):
            if not p.is_file():
                continue
            parts = set(p.relative_to(REPO_ROOT).parts)
            if parts & {".git", "sessions", "__pycache__", "tests"}:
                continue
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".glb", ".3mf", ".stl", ".zip"}:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            for idx, line in enumerate(text.splitlines(), 1):
                if forbidden.search(line):
                    hits.append(f"{p.relative_to(REPO_ROOT)}:{idx}: {line.strip()}")
        self.assertEqual(hits, [], "Private URLs, emails, paths, or secrets found in kit:\n" + "\n".join(hits))

    def test_core_scripts_support_help(self):
        expected = {"new_session.py", "swatch.py", "lineup.py", "decide.py", "ledger.py", "check_3mf.py", "board.py"}
        actual = {p.name for p in SCRIPTS.glob("*.py") if not p.name.startswith("_")}
        self.assertEqual(actual, expected)
        for name in sorted(actual):
            with self.subTest(script=name):
                res = run_py(name, "--help")
                self.assertEqual(res.returncode, 0, f"{name} --help failed: {res.stderr}")

    def test_session_swatch_lineup_decide_ledger_board_flow(self):
        with tempfile.TemporaryDirectory(prefix="kit_smoke_") as td:
            root = Path(td)
            self.assertEqual(
                run_py("new_session.py", "create", "Synthetic Set", "--people", "maya,alex",
                       "--root", str(root / "sessions")).returncode,
                0,
            )
            sess = next((root / "sessions").glob("*-synthetic-set"))

            # Set target heights and a low credit cap to verify ledger cap enforcement
            bp = sess / "brief.yaml"
            brief = yaml.safe_load(bp.read_text(encoding="utf-8"))
            brief["budget"]["caps"]["meshy_credits"] = 50
            bp.write_text(yaml.safe_dump(brief, sort_keys=False), encoding="utf-8")

            for person, h, age in (("maya", 45.0, 3), ("alex", 75.0, 34)):
                sp = sess / "people" / person / "spec.yaml"
                spec = yaml.safe_load(sp.read_text(encoding="utf-8"))
                spec["target_height_mm"] = h
                spec["age"] = age
                sp.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")

            # Swatch extract & compare
            sample = root / "hair.png"
            Image.new("RGB", (200, 200), (120, 88, 60)).save(sample)
            sp_maya = sess / "people" / "maya" / "spec.yaml"
            card = sess / "people" / "maya" / "2d" / "swatch_hair.png"
            self.assertEqual(
                run_py("swatch.py", "extract", str(sample), "--box", "20", "20", "180", "180",
                       "--name", "hair", "--spec", str(sp_maya), "--card", str(card)).returncode,
                0,
            )
            self.assertTrue(card.is_file())
            self.assertEqual(
                run_py("swatch.py", "compare", str(sample), "--box", "20", "20", "180", "180",
                       "--spec", str(sp_maya), "--name", "hair").returncode,
                0,
            )

            # Lineup v1 + board
            self.assertEqual(run_py("lineup.py", str(sess)).returncode, 0)
            self.assertEqual(run_py("board.py", str(sess)).returncode, 0)
            self.assertTrue((sess / "lineup" / "v1.png").is_file())
            self.assertTrue((sess / "board.html").is_file())

            # Ledger MUST block Stage 3 spend before lineup approval (exit 3)
            self.assertEqual(
                run_py("ledger.py", "check", str(sess), "--vendor", "meshy",
                       "--unit", "credits", "--amount", "30", "--stage", "3").returncode,
                3,
            )

            # Approve lineup v1 -> Stage 3 spend allowed within cap, refused over cap (exit 2)
            self.assertEqual(
                run_py("decide.py", "record", str(sess), "--gate", "lineup", "--version", "v1",
                       "--by", "Alex", "--quote", "lineup v1 looks great").returncode,
                0,
            )
            self.assertEqual(
                run_py("ledger.py", "add", str(sess), "--vendor", "meshy", "--unit", "credits",
                       "--amount", "30", "--stage", "3", "--what", "pilot cand1").returncode,
                0,
            )
            self.assertEqual(
                run_py("ledger.py", "check", str(sess), "--vendor", "meshy",
                       "--unit", "credits", "--amount", "30", "--stage", "3").returncode,
                2,
            )

            # Rebuilding lineup v2 re-locks Stage 3 spend (exit 3)
            self.assertEqual(run_py("lineup.py", str(sess)).returncode, 0)
            self.assertEqual(
                run_py("ledger.py", "check", str(sess), "--vendor", "meshy",
                       "--unit", "credits", "--amount", "10", "--stage", "3").returncode,
                3,
            )

            # Narrow 2-person lineup canvas must be wide enough to not clip the header title
            v1_im = Image.open(sess / "lineup" / "v1.png")
            self.assertGreaterEqual(v1_im.width, 900)

            # --source render must not apply 2D sheet head_box pixel coordinates onto 3D renders
            render_img = sess / "people" / "maya" / "2d" / "render_front.png"
            im = Image.new("RGBA", (400, 400), (255, 255, 255, 0))
            ImageDraw.Draw(im).rectangle([120, 40, 280, 360], fill=(80, 140, 200, 255))
            im.save(render_img)
            spec_m = yaml.safe_load(sp_maya.read_text(encoding="utf-8"))
            spec_m["head_box"] = [100, 50, 300, 250]
            spec_m["render_front"] = "2d/render_front.png"
            sp_maya.write_text(yaml.safe_dump(spec_m, sort_keys=False), encoding="utf-8")
            self.assertEqual(run_py("lineup.py", str(sess), "--source", "render").returncode, 0)
            v3_meta = json.loads((sess / "lineup" / "v3.json").read_text(encoding="utf-8"))
            maya_meta = next(p for p in v3_meta["people"] if p["key"] == "maya")
            self.assertNotIn("head_width_mm", maya_meta)

    def test_check_3mf_valid_and_color_spec_defects(self):
        with tempfile.TemporaryDirectory(prefix="kit_3mf_") as td:
            root = Path(td)
            good = root / "good.3mf"
            build_valid_textured_3mf(good, height_mm=50.0)

            r_ok = run_py("check_3mf.py", str(good), "--expect-height-mm", "50.0", "--json")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            rep = json.loads(r_ok.stdout)[0]
            self.assertTrue(rep["pass"])
            self.assertTrue(rep["info"]["has_color"])
            self.assertEqual(rep["info"]["lib3mf"], "loaded")
            self.assertIn("texel_density_px_per_mm", rep["info"])
            self.assertEqual(rep["info"]["dark_crush_pct"], 0.0)

            # Defect 1: wrong texture MIME type in [Content_Types].xml
            bad_ct = root / "bad_ct.3mf"
            with zipfile.ZipFile(good, "r") as zin, zipfile.ZipFile(bad_ct, "w") as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename == "[Content_Types].xml":
                        data = data.replace(
                            b"application/vnd.ms-package.3dmanufacturing-3dmodeltexture",
                            b"image/png",
                        )
                    zout.writestr(item, data)
            r1 = run_py("check_3mf.py", str(bad_ct), "--json")
            self.assertEqual(r1.returncode, 1)
            self.assertIn("[Content_Types].xml", " ".join(json.loads(r1.stdout)[0]["errors"]))

            # Defect 2: missing object-level pid/pindex (MISSINGOBJECTLEVELPID)
            bad_pid = root / "bad_pid.3mf"
            with zipfile.ZipFile(good, "r") as zin, zipfile.ZipFile(bad_pid, "w") as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename.endswith(".model"):
                        text = data.decode("utf-8")
                        text = re.sub(r'(<object\b[^>]*?)\s+pid="[^"]*"', r"\1", text)
                        text = re.sub(r'(<object\b[^>]*?)\s+pindex="[^"]*"', r"\1", text)
                        data = text.encode("utf-8")
                    zout.writestr(item, data)
            r2 = run_py("check_3mf.py", str(bad_pid), "--json")
            self.assertEqual(r2.returncode, 1)
            self.assertIn("MISSINGOBJECTLEVELPID", " ".join(json.loads(r2.stdout)[0]["errors"]))

            # Defect 3: missing p2/p3 on textured triangles (breaks Three.js / 3DViewer.net)
            bad_p23 = root / "bad_p23.3mf"
            with zipfile.ZipFile(good, "r") as zin, zipfile.ZipFile(bad_p23, "w") as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename.endswith(".model"):
                        text = data.decode("utf-8")
                        text = re.sub(r'\s+p2="[^"]*"\s+p3="[^"]*"', "", text, count=2)
                        data = text.encode("utf-8")
                    zout.writestr(item, data)
            r3 = run_py("check_3mf.py", str(bad_p23), "--json")
            self.assertEqual(r3.returncode, 1)
            self.assertIn("missing_p2_p3", " ".join(json.loads(r3.stdout)[0]["errors"]))

    def test_check_3mf_dark_crush_and_plinth_filter(self):
        with tempfile.TemporaryDirectory(prefix="kit_dark_") as td:
            root = Path(td)
            # Solid crushed-black texture should warn (exit 0) with dark_crush_pct == 100
            dark_path = root / "dark.3mf"
            build_valid_textured_3mf(dark_path, height_mm=40.0, color=(5, 5, 5))
            r_dark = run_py("check_3mf.py", str(dark_path), "--json")
            self.assertEqual(r_dark.returncode, 0, r_dark.stdout + r_dark.stderr)
            rep = json.loads(r_dark.stdout)[0]
            self.assertGreater(rep["info"]["dark_crush_pct"], 99.0)
            self.assertIn("dark-crush", " ".join(rep["warnings"]))

            # Split texture (left half crushed black, right half bright grey):
            # map bottom plinth faces (z <= 3 mm) to dark left half, figure faces (z > 3 mm) to bright right half
            split_im = Image.new("RGB", (64, 64), (180, 180, 180))
            ImageDraw.Draw(split_im).rectangle([0, 0, 31, 63], fill=(4, 4, 4))
            bot = trimesh.creation.cylinder(radius=10.0, height=3.0, sections=24)
            bot.apply_translation([0.0, 0.0, 1.5])
            top = trimesh.creation.cylinder(radius=6.0, height=30.0, sections=24)
            top.apply_translation([0.0, 0.0, 18.0])
            mesh = trimesh.util.concatenate([bot, top])
            n_bot = len(bot.faces)
            dark_uv = ((0.05, 0.2), (0.40, 0.2), (0.20, 0.8))
            bright_uv = ((0.55, 0.2), (0.95, 0.2), (0.75, 0.8))
            uv_faces = [dark_uv if i < n_bot else bright_uv for i in range(len(mesh.faces))]
            split_path = root / "split.3mf"
            build_valid_textured_3mf(split_path, mesh=mesh, texture_img=split_im, uv_per_face=uv_faces)

            r_all = run_py("check_3mf.py", str(split_path), "--json")
            self.assertEqual(r_all.returncode, 0)
            self.assertGreater(json.loads(r_all.stdout)[0]["info"]["dark_crush_pct"], 10.0)

            r_fig = run_py("check_3mf.py", str(split_path), "--plinth-z-mm", "3.5", "--json")
            self.assertEqual(r_fig.returncode, 0)
            rep_fig = json.loads(r_fig.stdout)[0]
            self.assertEqual(rep_fig["info"]["dark_crush_pct"], 0.0)
            self.assertNotIn("dark-crush", " ".join(rep_fig["warnings"]))

    def test_check_3mf_batch_plinth_consistency_soft_warning(self):
        with tempfile.TemporaryDirectory(prefix="kit_batch_") as td:
            root = Path(td)
            a = root / "a.3mf"
            b = root / "b.3mf"
            c = root / "c.3mf"
            build_valid_textured_3mf(a, height_mm=50.0, radius_mm=10.0, color=(70, 130, 190))
            build_valid_textured_3mf(b, height_mm=50.0, radius_mm=10.0, color=(70, 130, 190))
            build_valid_textured_3mf(c, height_mm=50.0, radius_mm=15.0, color=(200, 180, 150))

            # Matching pair: zero batch plinth warnings
            r_same = run_py("check_3mf.py", str(a), str(b), "--json")
            self.assertEqual(r_same.returncode, 0)
            for rep in json.loads(r_same.stdout):
                self.assertNotIn("batch plinth", " ".join(rep["warnings"]))

            # Mismatched third file: soft warnings ONLY (exit 0!)
            r_diff = run_py("check_3mf.py", str(a), str(b), str(c), "--json")
            self.assertEqual(r_diff.returncode, 0, r_diff.stdout + r_diff.stderr)
            reps = json.loads(r_diff.stdout)
            c_warns = " ".join(reps[2]["warnings"])
            self.assertIn("batch plinth footprint", c_warns)
            self.assertIn("batch plinth bottom RGB", c_warns)

    def test_check_3mf_thin_walls_flag(self):
        with tempfile.TemporaryDirectory(prefix="kit_tw_") as td:
            root = Path(td)
            solid = root / "solid.3mf"
            build_valid_textured_3mf(solid, height_mm=50.0, radius_mm=10.0)
            r_solid = run_py("check_3mf.py", str(solid), "--thin-walls", "--json")
            self.assertEqual(r_solid.returncode, 0, r_solid.stdout + r_solid.stderr)
            tw_solid = json.loads(r_solid.stdout)[0]["info"]["objects"][0]["thin_walls"]
            self.assertEqual(tw_solid["fragile_samples"], 0)
            self.assertNotIn("fragile thin walls", " ".join(json.loads(r_solid.stdout)[0]["warnings"]))

            # Cylinder + 0.3 mm cantilevered slab/fin -> triggers thin-wall warning cleanly
            cyl = trimesh.creation.cylinder(radius=10.0, height=50.0, sections=24)
            cyl.apply_translation([0.0, 0.0, 25.0])
            fin = trimesh.creation.box(extents=[0.3, 6.0, 8.0])
            fin.apply_translation([12.0, 0.0, 35.0])
            combo = trimesh.util.concatenate([cyl, fin])
            thin_path = root / "thin_fin.3mf"
            build_valid_textured_3mf(thin_path, mesh=combo)

            r_thin = run_py("check_3mf.py", str(thin_path), "--thin-walls", "--json")
            self.assertEqual(r_thin.returncode, 0, r_thin.stdout + r_thin.stderr)
            rep_thin = json.loads(r_thin.stdout)[0]
            tw = rep_thin["info"]["objects"][0]["thin_walls"]
            self.assertGreaterEqual(tw["fragile_samples"], 2)
            self.assertLess(tw["min_mm"], 0.4)
            self.assertIn("fragile thin walls", " ".join(rep_thin["warnings"]))

    def test_lineup_pet_and_non_numeric_head_to_body(self):
        with tempfile.TemporaryDirectory(prefix="kit_pet_") as td:
            root = Path(td)
            self.assertEqual(
                run_py("new_session.py", "create", "Pet Family", "--people", "toddler,dog",
                       "--root", str(root / "sessions")).returncode,
                0,
            )
            sess = next((root / "sessions").glob("*-pet-family"))

            bp = sess / "brief.yaml"
            brief = yaml.safe_load(bp.read_text(encoding="utf-8"))
            brief["style"]["head_to_body"] = {"toddler": 3.0, "pet": "stylized-vinyl", "dog": "cute"}
            bp.write_text(yaml.safe_dump(brief, sort_keys=False), encoding="utf-8")

            # Toddler (age 4, wide stylized head) + older dog (age 11, species: pet, wider-than-tall crop)
            t_img = sess / "people" / "toddler" / "2d" / "front.png"
            im_t = Image.new("RGBA", (200, 400), (255, 255, 255, 0))
            ImageDraw.Draw(im_t).rectangle([40, 20, 160, 380], fill=(90, 150, 210, 255))
            im_t.save(t_img)
            sp_t = sess / "people" / "toddler" / "spec.yaml"
            st = yaml.safe_load(sp_t.read_text(encoding="utf-8"))
            st.update({"age": 4, "target_height_mm": 50.0, "status": "locked",
                       "locked_sheet": {"front": "2d/front.png"}, "head_box": [40, 20, 160, 140]})
            sp_t.write_text(yaml.safe_dump(st, sort_keys=False), encoding="utf-8")

            d_img = sess / "people" / "dog" / "2d" / "front.png"
            im_d = Image.new("RGBA", (400, 240), (255, 255, 255, 0))
            ImageDraw.Draw(im_d).rectangle([20, 40, 380, 220], fill=(200, 160, 90, 255))
            im_d.save(d_img)
            sp_d = sess / "people" / "dog" / "spec.yaml"
            sd = yaml.safe_load(sp_d.read_text(encoding="utf-8"))
            sd.update({"species": "pet", "age": 11, "target_height_mm": 38.0, "status": "locked",
                       "locked_sheet": {"front": "2d/front.png"}, "head_box": [40, 40, 120, 110]})
            sp_d.write_text(yaml.safe_dump(sd, sort_keys=False), encoding="utf-8")

            res = run_py("lineup.py", str(sess))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            meta = json.loads((sess / "lineup" / "v1.json").read_text(encoding="utf-8"))
            joined = " ".join(meta["warnings"])
            self.assertNotIn("head order", joined)
            self.assertNotIn("wider than tall", joined)
            self.assertNotIn("heads tall", joined)


if __name__ == "__main__":
    unittest.main()
