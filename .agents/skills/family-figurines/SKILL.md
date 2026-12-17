---
name: family-figurines
description: Runs a reusable, agentic process for custom 3D-printed figures of family members and objects built around them (figurine sets, game sets, holders, cake toppers). Covers brief grilling and live pricing, 2D character sheets from photos, a millimetre family lineup, Meshy 3D generation, validated print exports, vendor quotes, Drive save/resume, and a customer-paid order. Use when starting or continuing a family figurine session, or when the user mentions family figurines, character sheets, the family lineup, Meshy, or ordering 3D prints of people.
---

# Family figurines

One kit, many sessions. This repo holds the reusable kit only — never family data (`sessions/` is gitignored).
The user attaches any parent Google Drive folder (named however they like); the skill creates its own project
subfolder (`YYYY-MM <Project Name>`, see `resources/drive_layout.md`) inside it and uses `sessions/<yyyy-mm>-<slug>/`
as local VM working scratch.

```
1 Brief & live price -> 2 People in 2D -> 2b Family lineup -> 3 3D & print files -> 4 Export & order -> 5 Deliver & retro
  HARD STOP: brief                         HARD STOP: lineup   HARD STOP: 3d-proof   HARD STOP: never pay
```

## How to work (dynamic agent, not rigid bureaucracy)

- **Optimize for the user's goal.** Only the four hard stops above and the rules in `AGENTS.md` are non-negotiable.
  Everything else here is a sensible default — if the user wants to skip a step, reuse old art, change style, or
  compress rounds, adapt immediately instead of getting stuck on unasked-for assumptions.
- **Write one-off scripts on the fly.** The kit intentionally ships only 7 small guardrail/truth scripts. For
  everything else (HEIC/HDR photo normalization, color/gaze/background repairs, live Meshy API calls, Blender/lib3mf
  mesh cleanup, turntable renders, OpenSCAD parts, Drive sync), write small throwaway scripts in `/tmp` or session
  scratch tailored to the exact problem in front of you. Only promote a script into the kit during a Stage 5 retro
  after it proves useful in real runs.
- **Lead with visuals (audience-aware):** Show side-by-side picks, the mm lineup, 3D proof renders, and zero-login `3DViewer.net` links directly — and state clearly how the user should view them (embedded `UserFacing: true` Markdown artifacts + Drive links on Cloud VMs, or opening `board.html` / image files directly in local mode). Keep **both chat replies and human docs** in plain English: explain choices clearly, keep internal filenames, CLI flags, and 3D/CAD shorthand out of user prose unless asked (confirm before creating a new shared Drive Doc; reserve technical blueprints for makers).

## Core guardrail scripts (7)

Run each with `--help` first. Paths are relative to this skill folder.

| Script | What it does |
| --- | --- |
| `scripts/new_session.py` | Create a local session folder from templates; add people |
| `scripts/swatch.py` | Optional daylight hair/skin/outfit color measurement (`extract` + swatch card) and CIEDE2000 comparison (`compare`) |
| `scripts/lineup.py` | Build the code-drawn mm-scale family lineup (`lineup/vN.png` + `vN.json`) with ruler, plinth, head readouts, and warnings |
| `scripts/decide.py` | Record and inspect customer gate approvals using their exact words (`record`, `status`, `require`) |
| `scripts/ledger.py` | Enforce spend caps and hard gates (`lineup` before Stage 3 spend; `3d-proof` before Stage 4 USD spend) |
| `scripts/check_3mf.py` | Validate the exact upload file: 3MF package/color spec, `missing_p2_p3`, watertightness, winding, height, dark-crush luma, batch plinth consistency, optional `--thin-walls`, `lib3mf` round-trip |
| `scripts/board.py` | Generate static `board.html` for local browser viewing (lineup, people, gates, spend, open questions) |

## Turn 1: Start or resume smoothly

Follow `resources/drive_layout.md`:

1. **Check whether a parent Google Drive folder is actually attached** (never assume Drive is linked if no folder is mounted; if none is attached, ask *"Google Drive or local-only workspace?"* up front) and inspect existing local `sessions/`.
   - **Starting fresh:** Run `scripts/new_session.py create "<name>"` (pass `--people ...` if you already know names, or add them with `new_session.py add-person` after Stage 1). If using Drive, create a new `YYYY-MM <Project Name>/` subfolder and its internal folders (`00_photos_raw/` through `06_unboxing_and_retro/`, plus `_state/`) inside the attached parent folder, create an owner-only `Running Retro Log — <Project Name>` Google Doc inside `06_unboxing_and_retro/` (saving its ID in `_state/drive_map.json`; local-only sessions use `notes/retro_log.md`), and share the link to `00_photos_raw/` along with the 3 quick photo tips (evenly lit frontal face, daylight hair, full-body outfit — plus the Google Photos `Shift+D` `.zip` shortcut if photos live in Google Photos).
   - **Resuming:** Check project subfolders inside the attached parent folder for `_state/brief.yaml` (if one matches or only one is open, resume it; if several exist, ask which one or whether to start a new one). Pull `_state/` (including `HANDOFF.md` if present, plus needed sheets/exports) into `sessions/<slug>/`, run `scripts/decide.py status SESSION`, and summarize in 1–2 lines where things stand and what's next. If `HANDOFF.md` ever disagrees with `ledger.jsonl`, `decisions.jsonl`, or live Drive files, **machine logs win**.
2. **Save at checkpoints:** Mirror updated state (`_state/`) and approved deliverables back into the project's Drive subfolder one file at a time, checking `_state/drive_map.json` and the folder listing before uploading so existing files update in place without creating duplicates. Regenerate `board.html` after major steps.
3. **Handover (fast `< 15s` transfer between siloed cloud conversations):** Each new conversation starts on a fresh VM without prior chat history. On `handover` (or before wrapping a long chat): (a) flush modified VM state, raw Meshy outputs, and approved deliverables to Drive (run heavy QA at checkpoints, not handover); (b) read the project's `Running Retro Log` Google Doc first to avoid repetition, then append ONLY new findings from this conversation (5–10 terse bullets across the 4 buckets in `resources/retro_template.md`, keeping kit-promotion candidates family-agnostic; skip if nothing new happened) without overwriting existing content; (c) do a clean full single-screen rewrite of `_state/HANDOFF.md` (zero stale archive tail) and give the user a short thin-pointer prompt pointing the next conversation to `_state/HANDOFF.md`.

## Stage 1 - Brief, materials & live price (HARD STOP: `brief`)

**Goal:** Clear requirements, ranked trade-offs (no ties), chosen material & finish, sourced object rules if needed, 2D/3D tooling & API key plan, and a real price range before generating anything.

1. Grill lightly and briskly using `resources/question_bank.md`: usually 2 rounds of 3–5 questions, each with a proposed default and 1-line reason, calling out conflicts out loud and asking the pre-mortem (*"Imagine you unbox it and you're disappointed — why?"*). Capture:
   - **Relationships & rough real heights** before Round 1 whenever using `true-relative` scale (never guess heights from perspective-skewed group photos).
   - **Material & finish choice** using the decision table in `resources/vendors_and_processes.md` (default: **JLC3DP WJP (full-color UV inkjet resin) Standard, Matte** — see `resources/jlc3dp_guide.md`; discuss Tough Resin, MJF nylon, Mimaki inkjet, or FDM filament alternatives based on handling and budget).
   - **Size & lean pre-pilot plinth (flat standing base):** Confirm target size (a wide range works — ~40–60 mm game pieces, ~70–90 mm tabletop, ~100–150 mm+ statues; note volume scales by height³) and size solid plinths leanly pre-pilot (`~2.0–3.0 mm` matched to strength/socket).
   - **2D image tool & 3D generator (Meshy) explained for newcomers:** Confirm which 2D image backend may see raw photos (default: built-in `generate_image` tool, see `resources/vendors_and_processes.md`, saved in `brief.privacy.raw_photos_may_go_to`). Explain **Meshy** in plain English up front so a first-timer isn't surprised later: Meshy (`meshy.ai`) is a separate third-party AI service that converts our approved 2D drawings (never raw photos) into printable 3D models; it runs on **credits** (verify live rates — typically ~30 credits per textured figure/re-roll), its free tier blocks API calls, and **1 month of Meshy Pro (`~$20/mo`, 1,000 monthly credits, billed monthly — not annual)** covers a whole family set (~25–30+ generations) and counts inside their project budget. Reassure them **Stages 1–2 are `$0`** — don't pay yet; wait until after approving the 2D lineup, then cancel right after ordering. Ask how they'd like to share the API key once Stage 3 starts (an **owner-only private Google Doc**, platform secret prompt, or local `.env` on desktop — never pasted in chat).
2. **Object module:** Only if the object is more than standalone figures, check `resources/modules/` for an existing blueprint (e.g., `chanukiyah.md`), then re-verify every real-world rule and safety limit live with cited sources and fill `object_module.md`.
3. **Live price probe:** Quote a stand-in figure (use the realistic volume heuristic in `resources/vendors_and_processes.md`, not a solid cylinder) at target sizes on 2–3 processes starting with **JLC3DP**, without promos. Record quotes in `quotes/` and `brief.price_probe`, then offer 2–3 packages scored against `tradeoffs_ranked`.
4. **Hard stop:** Read back the brief in plain language. When the user approves, record `decide.py record SESSION --gate brief --version v1 --by "<name>" --quote "<words>"` and save to Drive.

## Stage 2 - People in 2D

**Goal:** Clean, cohesive, print-friendly 2D reference views for each person.

**Default pacing (adapt if the user prefers):** Pilot one person through 3D + a real quote first, then the most different person (e.g. adult vs. child), **confirming the pilot actually matches target style and proportions before locking it as a set-wide anchor**, then parallelize the rest. *(For large multi-reviewer sets with 5+ people, see the optional Grouping Swarm pattern in `resources/drive_layout.md` §6.)*

**Pre-generation cast plan (3+ people):** Before launching parallel 2D subagents, write a quick Cast-Diversity & Pose Plan mapping distinct hairstyles/silhouettes, varied natural poses (relaxed arms at sides with fingers neatly together as the sturdy fallback; avoid clone poses unless intentional like game pieces), and outfit/value contrast between neighbors plus subtle accent variety.

For each person:
1. **Prep photos dynamically:** Pull raw photos from `00_photos_raw/` (or chat `.zip` upload) into gitignored `people/<name>/refs/`. Write a quick Python snippet (`pillow-heif` + Pillow `exif_transpose` + sRGB conversion) if any HEIC/HDR/P3 photo looks blank, rotated, or washed out; crop clean solo faces.
2. **Swatches (optional):** Use `swatch.py extract` on the pilot or whenever a hair/skin/outfit color is tricky or drifting (customer card confirmation is optional on large sets).
3. **Generate & self-repair:** Using the approved 2D image backend (`resources/vendors_and_processes.md`), generate 2–4 front candidates from that person's own solo photo collage + a **blank-headed body/style guide** (erase the pilot's head so their face doesn't bleed onto others; **never** pass another person's rendered face or a child's full body as an anchor for an adult). Apply matte-resin print defaults unless the user asks otherwise: plain white background, flat shadowless lighting (**subtle circular white eye catchlights ARE allowed**, with dark pupils/upper lashes protected while lifting dark clothing/hair above near-black), warm closed or subtle smiles at all heights (open teeth only if requested and pure-clay 3D looks smooth; avoid `< 50 mm`), chunky face-flush glasses frames if worn (never hairline wire rims), and scale-appropriate proportions (for small ~50–90 mm stylized sets: `~3.8–4.4` heads tall for adults — i.e. total height ÷ head height; lower = cuter vinyl-toy proportions — `~3.4` child, `~3.0` toddler, `~2.1` infant; taller 120 mm+ statues carry realistic proportions easily). Check against `resources/critic_checklist.md` (fresh subagent) and repair measurable defects in code rather than wasting re-prompts.
4. **Pick & single-shot 4-view turnaround:** Show 2–3 passing options side by side (never mark `front-approved` before the user sees and picks a front). From the pick, generate all 4 orthographic views (`front`, `3/4`, `side`, `back`) as a **2×2 or 1×4 grid in one single image call** (then crop into separate files), keeping reference panels free of text labels and visually verifying back hair/headwear scale before 3D. Fill `locked_sheet` and `head_box` in `spec.yaml`, record `decide.py record SESSION --gate person:<name> --version v1 --by "<name>" --quote "<words>"` when confirmed, rebuild `lineup.py` + `board.py`, and save approved sheets to Drive `01_2d_sheets/<person>/`.

## Stage 2b - Family lineup (HARD STOP: `lineup`)

**Goal:** Approve true millimetre heights and head proportions across the whole family **before spending 3D credits**.

1. Run `scripts/lineup.py SESSION` and read every warning (head width order by age, heads-tall ratios, placeholders). Fix what matters; during a 1-person pilot, placeholders for the rest are fine.
2. Show the lineup PNG (and save to Drive `02_lineups/`).
3. **Hard stop:** Record `decide.py record SESSION --gate lineup --version vN --by "<name>" --quote "<words>"` (use exact `"vN"` matching `lineup/vN.png`). Rebuilding a newer 2D lineup automatically re-locks Stage 3 spend in `ledger.py` until approved.

## Stage 3 - 3D & validated print files (HARD STOP: `3d-proof`)

**Goal:** Watertight, correctly colored, exact-height print files that pass `check_3mf.py`, plus budget-blind critic-cleared renders and shareable 3D previews made from those exact files.

1. **API key & live docs (golden path):** Right after `lineup` approval (never before spend approval), if the user hasn't set up Meshy yet, give them a quick 4-step walkthrough: (a) sign up at `https://www.meshy.ai` and subscribe to **1 month of Pro** (choose **monthly**, not annual — verify live pricing/credit count; free tier blocks API calls with HTTP 402); (b) open **API Keys** in Meshy's account settings (verify current dashboard path live) and generate a new key; (c) store it via `brief.yaml > models.three_d.api_key_source` — env/`.env`, platform secret prompt, or an **owner-only private Google Doc** (never stored in shared docs, git, or pasted in chat; strip markdown `\_` escapes when reading via `gdocs`, and never print the secret); (d) remind them we'll cancel Pro right after ordering in Stage 5. Verify live API docs (`https://docs.meshy.ai/en/api` + `resources/vendors_and_processes.md`), confirm paid access, and log the subscription (e.g. Meshy Pro `$20`) in `ledger.jsonl`.
2. **Generate solo 3D & archive immediately:** Write a lean script for the current live API (enforcing stylized images only — never `photos_raw/` or `refs/`). Run `ledger.py add` **before** every paid call. For multi-person bases, **generate every person solo** (native 2K texture each) instead of packing 2+ people into one 3D call unless the user explicitly wants a touching embrace and accepts lower face resolution. Immediately back up raw Meshy downloads to Drive `03_3d_wip/` before signed URLs expire. Run free printability analysis before spending credits on repair (repair strips texture).
3. **Post-process, assemble & triage fixes:** Follow `resources/vendors_and_processes.md` ("Stage 3 dynamic pipeline & gotchas") to orient upright (`+Z`), scale to `target_height_mm`, boolean-union onto the plinth via `Manifold3D` *(for multi-person bases only: leave a clean `~0.8 mm` air gap between figures, angle gently inward `±5°–13°` tuned to sculpt fullness, preserve native multi-2K textures `<= 2048 px per solo person` such as `4096×2048` pairs / `4096×4096` 3–4 people, and keep already-approved partner figures unchanged when re-rolling one person)*, and export `.3mf` via `lib3mf` or Blender (**never hand-written XML**; see `tests/test_kit.py::build_valid_textured_3mf` for a working `lib3mf` export reference). Apply **3-way fix triage**:
   - *Broken facial structure (mouth/eyes/jaw/likeness)* → re-roll that one solo person in 3D right away.
   - *Small localized tweak on a sound sculpt (nose tuck, dimple heal, hairline shift)* → 0-credit localized smooth mesh edit + mandatory bare-clay raking-light macro QA (never painted hairlines; paint headwear strictly to its 3D rim plane).
   - *Color/brightness drift vs. approved 2D* → 0-credit continuous feathered UV polish + `luma < 20` lift (protecting dark pupils/lashes); **never reopen approved 2D** for a 3D color fix.
   - *Major style pivot after approvals exist:* Stage experiments inside an isolated `experimental/<slug>/` sandbox (test a 0-credit mesh deformation first when possible, and compare stacked side-by-side) so approved files stay untouched.
   Build exact CAD parts in one parameterized OpenSCAD/CadQuery master file, and for functional objects run a fresh skeptical pre-order tolerance & DFM (vendor printability) audit plus an eye-level straight-on assembly render with true-size proxy hardware (`resources/object_module_template.md`).
4. **Validate, pilot volume check, critic-gate & share 3D preview:**
   - Run `scripts/check_3mf.py <file.3mf> --expect-height-mm <target> --plinth-z-mm <plinth_h> --thin-walls` on each piece (must PASS; **inspect all warnings too**, since `--thin-walls` and `dark-crush` emit warnings with exit code `0`), plus one batch run `scripts/check_3mf.py exports/vN/*.3mf` on multi-piece sets to check plinth footprint & color consistency.
   - **Pilot volume-drift check:** Right after exporting the pilot `.3mf` (and any CAD base `.stl`), compare actual measured `cm³` against the Stage 1 stand-in proxy estimate; if volume grew `> 15–20%`, re-check projected full-set cost against `budget.ceiling_usd` *before* batching the remaining cast.
   - Render proofs directly from the exact `.3mf` in headless Blender and clear the **Stage 3 Critic gates** in `resources/critic_checklist.md`: budget-blind solo critic (`< 7.5/10` hard veto), plus pre-lock **full-cohort 3-mode true-scale review** (Studio Matte / Pure Clay / Flat Unlit) on multi-person sets. Export a clean-CORS `3DViewer.net/#model=<url>` preview `.glb` (`resources/drive_layout.md` §5), set `render_front`, and run `scripts/lineup.py SESSION --source render` + `board.py`.
5. **Hard stop:** Show the proof renders, render lineup, and interactive `3DViewer.net` link. On approval, record `decide.py record SESSION --gate 3d-proof --version exports/vN --by "<name>" --quote "<words>"`. *(If you previously approved `3d-proof` for a 1-person pilot, record a fresh `3d-proof` approval for the full batch before placing the full order.)*

## Stage 4 - Export, quote and order (HARD STOP: never pay / never invent data)

1. Assemble a clean upload pack in `exports/vN/` (and Drive `04_exports/vN/`): keep the top level strictly to **only the exact vendor upload files** (split into `<= 10`-file batches if needed) + `UPLOAD_NOTE.txt` (`"Print in full color per embedded texture and attached reference images; do not print monochrome."`), tucking `.scad`, preview `.glb`, backup `_obj.zip`, proof PNGs, and `manifest.json` into `reference/`.
2. Quote from **actual measured `cm³` volumes and max Z** (starting with **JLC3DP** per `resources/jlc3dp_guide.md`, plus 1–2 alternatives from `resources/vendors_and_processes.md`, without promos). **Post-pilot freeze:** once a physical pilot passes fit/look checks, do not propose geometry-changing cost cuts (plinth thinning/rescaling) unless the user accepts a second pilot or fit risk (DFM thin-wall reinforcements exempt).
3. Follow `resources/checkout_protocol.md` (and `resources/jlc3dp_guide.md` on JLC3DP): verify cart settings Pre-Review (Phase A; warn about ~10–15% post-review fee/tax buffer), re-verify dropdowns and refresh preview `.glb`s after any DFM `Replace File`, hand off for the user to pay, then save the paid receipt to `05_quotes_and_orders/`, record `decide.py record SESSION --gate order --version <order-id> --by "<name>" --quote "<words>"`, and log the final paid USD amount once (or only the net delta if an estimate was already logged) via `ledger.py add SESSION --vendor <vendor> --unit usd --amount <usd> --stage 4 --what "<order summary>"`.

## Stage 5 - Deliver, unbox and retro

1. Run a **3-way diagnostic** (`resources/vendors_and_processes.md`) on unboxing photos vs. renders and measured `.3mf` files in `notes/unboxing.md` (saved to `06_unboxing_and_retro/`) and record `decide.py record SESSION --gate unboxing --version v1 --by "<name>" --quote "<words>"`.
2. Synthesize the accumulated `Running Retro Log` plus unboxing results using `resources/retro_template.md`, promoting only proven generalizable improvements back to `family-figurine-kit` via a clean, zero-family-data retro PR (run `python3 -m unittest discover -s tests -v` before opening the PR). **Object-module extraction rule:** whenever a session builds a new functional object type (chess set, chanukiyah, cake topper, holder, etc.), extract all object-specific safety, thermal, cultural/game, hardware-tolerance, and CAD lessons into a family-scrubbed `resources/modules/<object-type>.md` (marked live-reverify) so core kit files remain lean and domain-agnostic.
3. Close cleanly: remind the user to cancel single-use subscriptions (e.g., Meshy Pro), delete any throwaway preview repo, and if `privacy.delete_raw_photos_after` is true, trash **only raw photo image files** inside Drive `00_photos_raw/` (never trashing shared review/approval Google Docs).
