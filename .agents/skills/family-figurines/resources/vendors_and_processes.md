# Vendors, processes, formats and Meshy notes

Updated 2026-12-16. Prices, lead times, model names, coupons, and endpoints change: **re-verify everything live at the
start of each session** and update this file in the retro when something has changed.

## 2D image generation (Stage 2)

- **Default (built-in tool):** Use Antigravity's built-in `generate_image` tool (`ImagePaths` accepts up to 3 reference images — e.g., 1 solo photo collage + 1 blank-headed body/style guide; verify current reference-image limits live). No separate API key needed; record `"antigravity-generate-image"` (or the active image service) in `brief.privacy.raw_photos_may_go_to` once the user approves.
- **External API fallback & strict child privacy:** If a parent wants contractual zero-training guarantees (or is uncomfortable with consumer telemetry terms), verify live ToS/telemetry settings and offer either a paid zero-training API (e.g., Gemini API Paid Services or OpenAI Images, logging spend in `ledger.jsonl`) or **zero-photo generation from text + color swatches** for minors.

## Stage 1 material & finish decision guide (walk through with the user)

Use the user's handling mode (`display` / `gently handled` / `kid play`) and ranked trade-offs to recommend a material and finish:

| Use case / priority | Recommended process & material | What it gives up / watch-outs |
| --- | --- | --- |
| **Display or gently handled heirloom (Default)** | **JLC3DP WJP (full-color UV inkjet resin) — Standard `Full Color Resin` (Matte)** (see `resources/jlc3dp_guide.md`) | Crisp details, vivid matte color, rigid/accurate dimensions, strong value. Thin features `< 0.8 mm` still need reinforcement. |
| **More frequent handling / drop resistance + full color** | **WJP `Full Color Tough Resin`** (or **HP MJF (Multi Jet Fusion) Color PA12 nylon** for maximum toughness) | Tough Resin is more impact-resistant/flexible but softer and slightly more warp-prone (worth A/B testing on a pilot). MJF Color is rugged nylon but muted and grainy. |
| **Top museum-grade skin tones (higher budget)** | **Mimaki UV inkjet resin** (`3DUJ-553` above `76 mm`!) | Pricier; verify `3DUJ-2207` (`76 mm` max Z) vs. `3DUJ-553` (`305 mm` max Z) live. |
| **Kid play / tightest budget / home printer** | **Multi-color FDM (filament: PLA/PETG)** or **Single-color SLA (resin) + hand paint** | FDM gives flat color zones (not smooth photographic gradients); painted SLA adds manual labor. |

- **Finish default (`Matte` vs. `Glossy`):** Default to **Matte** for a natural vinyl/collectible look and exact dimensions. Glossy clearcoat ("Oil Spraying") looks shiny and adds `~0.10–0.20 mm`/face (avoid whenever pieces mate into tight sockets).

## Full-color process comparison

From one bureau's side-by-side print test of the same figurines
([FacFox](https://facfox.com/docs/kb/full-color-3d-printing-showdown-5-technologies-compared)). Per-cm3 rates
exclude per-part minimums, duties, and shipping.

| Process | Material | Color and detail | Durability | USD/cm3 |
| --- | --- | --- | --- | --- |
| Mimaki inkjet | UV Resin | Sharpest detail, most faithful skin tones | Fine features survived at 0.2 mm | 1.2-1.5 |
| WJP (Standard / Tough) | UV Resin | Most accurate color overall; crisp matte | Rigid (Standard) or impact-tolerant (Tough); keep walls ≥ 1.0 mm | 1.0-1.5 |
| PolyJet (Stratasys) | Vero resin | Lightest, most washed out of the five | Thin areas semi-translucent; brittle | 1.4-1.8 |
| CJP sandstone | Gypsum-like powder | Saturated but blurry; gritty | Display only; 0.2 mm walls failed | 1.0-1.4 |
| HP MJF color | PA12 nylon | Muted, greyish, grainy | Good durability | 4-5 |
| Multi-color FDM | PLA/PETG filament | Flat color regions, not gradients | Sturdy | Cheapest; home printer or print farm |

## Pricing & quoting discipline

- **Default starting bureau:** **JLC3DP** (`WJP Full Color Resin`, Matte — plus `MJF PA12-HP` nylon if ordering matching CAD bases). Always read **`resources/jlc3dp_guide.md`** before staging or ordering on JLC3DP.
- **Stage 1 stand-in volume heuristic:** Before Stage 3 meshes exist, a stylized standing human figurine is roughly **`10–15 cm³` at `70 mm` tall** (scaling by `(H/70)³`), plus its solid plinth (`footprint_area × plinth_height`). If uploading a Stage 1 stand-in `.stl` for instant quotes, build a quick capsule/head-torso proxy rather than a solid cylinder (a bounding cylinder overestimates volume 3–4×).
- **Per-part floors & volume scaling:** Many US bureaus charge a **per-part floor** (`$50–$80+`/piece on full-color resin), whereas bureaus like JLC3DP scale primarily by solid `cm³` volume (note print volume scales by **height³**).
- **Quote from measured files, verify primary sources:** Once you have real `.3mf`/`.stl` exports, quote from actual measured `cm³` volumes and max Z height (never Stage 1 guesses). Verify any AI/secondary vendor summary against primary vendor datasheets and tariff FAQs.
- **Cloud sandbox fallback:** If a remote browser sandbox cannot mount local `.stl`/`.3mf` files on instant-quote sites (e.g. Craftcloud), fall back to live published per-gram/`cm³` rate sheets or ask the user to upload.
- **Mating-part parity:** Prefer ordering tight-tolerance mating parts (e.g., figurine plinths + custom socketed bases) from **one bureau** for calibrated fit and single shipping. Only split-source across bureaus if you design wider clearance and run a physical fit-check.
- Quote **without promos** first (treat coupons as a bonus) and record quotes with dates, lead times, and arrival vs. deadline.

## Vendors to quote (starting list; extend in each retro)

| Vendor | Processes | Notes (re-verify live) |
| --- | --- | --- |
| **JLC3DP (Default)** | WJP Full Color / Tough Resin, MJF PA12-HP, SLA | Best baseline value + crisp matte WJP; see **`resources/jlc3dp_guide.md`** for `Oil Spraying` default trap, hollow/sprue bans, 10-file/100 MB caps, coupons, and DDP fees |
| FacFox / Mimaki specialist | Mimaki UV, WJP, MJF | Top color fidelity on Mimaki; **gotcha:** `Mimaki 3DUJ-2207` caps upright height at **`76 mm`** (require `3DUJ-553` above `76 mm`); verify WJP specs live |
| Craftcloud (marketplace) | PolyJet, MJF, FDM, SLA | Compares global/US shops; filter to domestic partners if avoiding customs |
| Xometry / fast domestic backup | PolyJet full color, MJF color, SLA | Higher per-part floors; identify a fast domestic bureau live if a tight deadline needs 1–2 piece emergency rescue |
| Local SLA/FDM shop | Single color / FDM | Schedule insurance or separate base printing |

## File formats

- Upload the validated **`.3mf`** (check full-color preview in the bureau's viewer) and keep an **OBJ+PNG zip** (or `.glb`) plus 4-view color reference PNGs as backup, with the note: `"Print in full color per embedded texture and attached reference images; do not print monochrome."`
- Stratasys GrabCAD Print reads color and texture from 3MF, OBJ, VRML, and glTF/GLB (`OBJ` textures must be PNG/JPEG/BMP/GIF; [GrabCAD](https://support.stratasys.com/en/Software/GrabCAD-Print/About/List-of-supported-file-formats)).

## 3MF pitfalls (common color-dropping bugs)

- Texture images must be registered in `[Content_Types].xml` as `application/vnd.ms-package.3dmanufacturing-3dmodeltexture`, not `image/png`.
- If triangles carry `pid`/`p1` properties, the object needs object-level `pid` and `pindex` (`MISSINGOBJECTLEVELPID` otherwise).
- If solid-color plinth triangles reuse one UV coordinate for all 3 corners, `lib3mf` omits `p2`/`p3`, causing Three.js / `3DViewer.net` to render corrupt brown plinths (`missing_p2_p3`).
- `scripts/check_3mf.py` validates all three plus watertightness, dark-crush luma, and optional `--thin-walls`. Export with `lib3mf` or Blender rather than hand-written XML.

## Stage 3 dynamic pipeline & gotchas (writing one-off 3D scripts)

**Minimal Meshy-GLB → print-ready `.3mf` pipeline:**
1. Load the Meshy `.glb` (glTF Y-up) with `trimesh`, rotate `+90°` around X to Z-up, orient front-facing, and scale uniformly so total height (figure + plinth) equals `target_height_mm`.
2. Build the solid plinth (flat standing base) in `trimesh` and boolean-union it onto the figure with `manifold3d` (`Manifold.compose` / `+`), preserving original texture UVs by tracking each output triangle's `original_id` and `face_id` back to the source mesh (paint new plinth triangles onto a solid swatch corner of the texture).
3. Export `.3mf` with `lib3mf` (see the working minimal example in `tests/test_kit.py::build_valid_textured_3mf`), then run `scripts/check_3mf.py`.
4. Render proof views directly from the `.3mf` in headless Blender and export a lightweight `.glb` for `3DViewer.net`.

**Key gotchas that save hours:**
- **`lib3mf` export:** Name texture attachments with a `.texture` extension (e.g. `/3D/Texture/albedo.texture`, `tex.SetContentType(lib3mf.TextureType.PNG)`), set `mesh_obj.SetObjectLevelProperty(tgroup_id, first_pid)`, pass 2 floats to `lib3mf.Tex2Coord(u, v)` (not a tuple), store exact returned property IDs from `AddTex2Coord`, and jitter identical solid-plinth UVs by `1e-5` inside a swatch island so `lib3mf` always writes explicit `p1`/`p2`/`p3`.
- **Headless Blender on Ubuntu:** System Blender links `/usr/bin/python3` without `numpy`/`PIL` (which breaks `bpy.ops.export_scene.gltf`) and omits OpenImageDenoise. Keep Blender scripts pure stdlib + `bpy`: load `.3mf` via `zipfile`/`ElementTree` + `from_pydata`, set `scene.cycles.use_denoising = False`, set camera `clip_start = 0.005` (default `0.1 m` clips close-ups), pass `--python-exit-code 1`, and skip `im.scale()` on packed GLTF pixel buffers. Run CPU Cycles jobs **sequentially** (concurrent jobs double render time and hit 10-min timeouts), and separate rendering from heavy mesh decimation with skip-if-exists / hash-keyed caches.
- **Strict Khronos `.glb` previews (`3DViewer.net`):** `trimesh`'s default GLB export drops `NORMAL`s and `bufferView.target`. Assemble preview GLBs in system Python in **meters** (glTF Y-up: `-90°` around X converts Z-up → Y-up) with explicit split smooth (figurine) + flat (plinth/CAD) normals, drop zero-area faces (`||n|| < 0.5`), deduplicate `(vertex_idx, quantized_uv)`, JPEG-compress preview textures (`q=92`, `< 50 MB` GitHub-safe), and verify with `gltf-validator` if installed (or load directly in `3DViewer.net`).
- **`manifold3d`, `OpenSCAD` & minimal-VM fallbacks:** Calling `manifold3d` `.as_original()` on the main textured figurine silently wipes its triangle `face_id` mapping (breaking UV recovery) — call `.as_original()` **only** on added solid plinth/backing meshes so figurine triangles keep their source face IDs. `openscad --export-format binstl` can produce non-manifold curved seams — export ASCII STL and convert to binary via `trimesh`. Minimal VMs omit `scipy`/`networkx`, breaking `trimesh.section()`/`split()` — use `trimesh.intersections.mesh_plane` + pure-Python BFS.
- **0-credit UV polish & localized mesh healing (when topology is sound):** Composite partial-opacity UV edits **once** and bake with continuous color-ramped feathered masks (never hard binary masks; avoid double-blending `alpha²` fade), shielding pupils/upper lashes via an eye mask (`L ≈ 22–26`) when lifting dark clothing (`luma < 20`). When healing a localized facial pit/dimple, relax folded triangles tangentially along the surface before projecting onto a smooth local polynomial surface fit, and always verify in raking-light untextured clay.

## Meshy (verify live at https://docs.meshy.ai/en/api before the first call of a session)

Verified live against [Meshy API docs](https://docs.meshy.ai/en/api/pricing):

- API needs a paid plan (Pro: $20/month, 1,000 credits). The balance endpoint (`GET /openapi/v1/balance`) is free
  and can return 200 while generation returns 402 on the free plan. Free-plan outputs are CC BY 4.0.
- Multi-Image to 3D (`POST /openapi/v1/multi-image-to-3d`): 1–4 views of the same subject; with `meshy-7.1` the
  first image is the front. Costs 20 credits mesh-only, 30 with 2K/4K textures, 35 with 8K (+5 for
  `geometry_resolution: "2k"`). Supports `texture_model: "meshy-7"` or `"meshy-n1"` (2K base color from reference
  images only, no PBR).
- `meshy-7` stops working for 3D generation on 2026-12-31 (stays available as a texture model); pin `meshy-7.1`
  or newer.
- Analyze Printability (`POST /openapi/v1/print/analyze`) is free (`0` credits) and checks watertightness,
  non-manifold edges, holes, and wall thickness at `intended_print_height_mm` for `fdm` (1.0 mm), `sla` (0.8 mm),
  or `full_color` (2.0 mm).
- Repair Printability (`POST /openapi/v1/print/repair`) costs 10 credits and **removes the texture**, so a
  Retexture call (`POST /openapi/v1/retexture`, 10 credits for 2K/4K or 15 for 8K; multi-view requires explicit
  `ai_model: "meshy-7"` or `"meshy-n1"`) follows.
- Multi-Color Print (10 credits) makes a 3MF with up to 16 color regions and slicer presets: only for the
  multi-color FDM route.
- Creative Lab Figure / Vinyl Figure (6 + 30 credits) go photo-to-figure but send raw photos to Meshy; check the
  privacy map first.
- Privacy policy does not say whether uploads train models; it uses a limited selection of customer inputs and
  outputs to evaluate models, with no opt-out described. Send stylized images only.
- **MCP vs. direct REST API:** Stick to direct REST API calls via Python so `ledger.py` and raw-photo privacy rails stay enforced in code.
- **Print & base sizing guidance:** SLA walls `>= 0.8 mm`, full-color resin walls `>= 1.0–2.0 mm` (process-dependent). Size solid figurine plinths **leanly before your pilot** (`~2.0–3.0 mm` matched to strength or mating socket depth; avoid needlessly bulky solid bases/cushions eating `> 35%` of total solid volume) — then **freeze mating and scale geometry once the physical pilot passes** unless the user chooses to run a second pilot (factory DFM thin-wall reinforcements exempt).

## Physical pilot & 3-way test diagnostic

Before a large full-color order with a new vendor, material, or custom mating base, order **1 pilot figure** (plus 1 mating base if functional) and run a **3-way diagnostic** when it lands:
1. Compare **(a) the physical print in natural daylight**, **(b) the on-screen renders**, and **(c) the measured `.3mf` file** (height, head ratio, resin grade, dark-color separation, plus mechanical fit if functional) to isolate whether any difference came from sculpt proportions, material grade, or printer color curve.
2. Record any vendor color shift in this file, and freeze verified mating/scale dimensions for the full batch.
