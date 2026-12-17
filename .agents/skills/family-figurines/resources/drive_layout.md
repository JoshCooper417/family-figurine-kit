# Google Drive layout, naming & save/resume conventions

GitHub (`figurine-kit`) holds the reusable kit only (`sessions/` is gitignored). On Google Drive, the user simply
attaches **any parent folder** named however they want (for example `Family Projects/` or `3D Printing/`). The skill
creates and manages its own project subfolder inside it, mirrored locally on the VM under `sessions/<yyyy-mm>-<slug>/`
while working.

## 1. Parent folder vs. project subfolder

- **User provides:** any existing parent Drive folder attached to the Antigravity Project (named whatever they like).
- **Skill creates:** one project subfolder inside that parent folder via `gdrive mutate mkdir`, named
  `YYYY-MM <Project Name>` (for example `2026-12 Rivera Chess Set`), plus its internal layout below.
- One parent Drive folder can hold as many figurine projects as you want over time — the user never has to pre-create
  or manually name project folders.

## 2. Folder layout inside the project subfolder

The agent creates these folders automatically when starting a new project so human-visible deliverables stay clean and
machine state stays tucked away in `_state/`:

```text
<User's Parent Drive Folder>/
└── YYYY-MM <Project Name>/
    ├── 00_photos_raw/            # (local: photos_raw/) Customer drops raw phone photos here; trash at Stage 5 if agreed
    ├── 01_2d_sheets/             # (local: people/<p>/2d/) Stylized 2D outputs only (never raw photos): <person>_front.png, etc.
    ├── 02_lineups/               # (local: lineup/) Code-built mm-scale lineups: v1.png + v1.json, v2.png + v2.json
    ├── 03_3d_wip/                # (local: meshes/) Raw Meshy downloads (archive immediately before URLs expire) & scratch meshes
    ├── 04_exports/               # (local: exports/) Vendor-ready print packs: v1/ root holds ONLY upload files + UPLOAD_NOTE.txt; reference/ holds .scad, solo .glb, proofs, manifest.json
    ├── 05_quotes_and_orders/     # (local: quotes/) quote_matrix.md, quote screenshots, order confirmation & receipt PDF
    ├── 06_unboxing_and_retro/    # (local: notes/) Running Retro Log (owner-only Google Doc), unboxing photos, unboxing.md, retro.md
    └── _state/                   # (local: session root sessions/<slug>/) Synced metadata for smooth resume across Cloud VMs:
        ├── HANDOFF.md            #   Compact single-screen live snapshot, authoritative Drive IDs & next-turn actions
        ├── brief.yaml            #   brief.yaml, object_module.md, decisions.jsonl, ledger.jsonl, board.html (local browser view),
        ├── object_module.md      #   drive_map.json, and people/<person>/spec.yaml
        ├── decisions.jsonl
        ├── ledger.jsonl
        ├── board.html
        ├── drive_map.json        #   JSON dict mapping Drive-relative paths -> Drive IDs, e.g. {"_state/brief.yaml": "<id>", "00_photos_raw/": "<id>"}
        └── people/<person>/spec.yaml
```

If no Drive folder is attached (for example on a local laptop), keep all session files under local gitignored `sessions/<yyyy-mm>-<slug>/` (using the local folder names shown above, and appending running retro deltas to `notes/retro_log.md`).

## 3. File naming rules & clean export packs

- **Person slugs:** lowercase ASCII `a-z0-9-` (e.g. `maya`, `alex`, `grandma-ruth`).
- **2D candidates (ephemeral on VM unless user asks to keep):** `<person>_r<round>_c<num>.png`.
- **Locked 2D views (`01_2d_sheets/<person>/`):** `<person>_front.png`, `<person>_3q.png`, `<person>_side.png`, `<person>_back.png`, plus optional swatch cards `swatch_<attr>.png`.
- **Lineups (`02_lineups/`):** `v1.png` + `v1.json`, `v2.png` + `v2.json` (auto-numbered by `scripts/lineup.py`).
- **Clean vendor upload packs (`04_exports/v<N>/`):**
  - Keep the top level of `04_exports/v<N>/` restricted strictly to **only the exact files the user uploads** (e.g., `<piece>.3mf`, `<part>.stl`, or `Batch_A/` + `Batch_B/` subfolders when exceeding a bureau's drag-and-drop cap) plus `UPLOAD_NOTE.txt` — zero clutter so nobody accidentally uploads a scratch file.
  - Tuck `.scad` sources, solo/preview `.glb`, backup `_obj.zip`, 4-view proof renders, and `manifest.json` cleanly inside `04_exports/v<N>/reference/`.

## 4. Smooth save, resume & document standards (Antigravity Cloud VMs)

Each new conversation in an Antigravity Project boots a fresh VM, so Drive is the durable memory across conversations:

- **Turn 1 start or resume:** List the attached parent Drive folder (`gdrive readonly ls <parent_id>`).
  - **Starting a new project:** Run `scripts/new_session.py create "<name>"` (with `--people ...` once known), create `YYYY-MM <Project Name>/` and its subfolders (`00_photos_raw/` through `06_unboxing_and_retro/` + `_state/`) inside the attached parent folder via `gdrive mutate mkdir`, create an owner-only Google Doc `Running Retro Log — <Project Name>` inside `06_unboxing_and_retro/` (never share publicly; initialize with the append-only 4-bucket protocol from `resources/retro_template.md`), save all folder/doc IDs in `sessions/<slug>/drive_map.json` (synced to `_state/drive_map.json`), and give the user the direct Drive link to `00_photos_raw/` so they can drop photos right in.
  - **Google Photos intake shortcut:** Direct Google Photos API scraping and remote-browser login are unsupported, and unlisted shared albums expose raw family photos via public URL. If the user's photos live in Google Photos, recommend selecting photos/albums in Google Photos web, pressing **`Shift+D`** to download one `.zip`, and dragging it into chat so the agent unzips and saves privately.
  - **Resuming an existing project:** Look for subfolders inside the attached parent folder that contain `_state/brief.yaml` (if one matches or only one is open, resume it; if several exist, ask which one or whether to start a new one). Pull `_state/` (including `HANDOFF.md` if present, plus needed sheets or exports) into `sessions/<slug>/`, run `scripts/decide.py status sessions/<slug>`, and summarize in 1–2 lines where things stand and what's next. **Truth hierarchy:** if `HANDOFF.md` prose ever conflicts with `ledger.jsonl`, `decisions.jsonl`, or live Drive files, **machine logs and live Drive win**.
  - **If the user already dropped raw photos into the parent folder:** Move or copy them into the new project's `00_photos_raw/` (confirming before moving anything out of a shared parent folder).
- **Checkpoint save (no duplicate files, no rate-limit spikes):**
  - Save updated state and approved deliverables to Drive at every checkpoint (and before wrapping a conversation), one file at a time.
  - Check `_state/drive_map.json` **and** the target Drive folder listing before uploading: if a file with the same name already exists, update it in place (`gdrive mutate update <file_id> <local_path>`) rather than creating duplicates.
  - Never upload throwaway drafts or raw scratch files into `01_2d_sheets/` or `04_exports/`.
- **Handover & Running Retro Log (fast `< 15s` transfer across conversation silos):**
  1. **Flush VM → Drive:** Sync modified `_state/` files, raw Meshy outputs, and approved deliverables (run heavy QA at checkpoints, not during handover).
  2. **Append Retro Delta:** Read `06_unboxing_and_retro/Running Retro Log` first to avoid repetition, then append ONLY new findings from this conversation (5–10 terse bullets max across the 4 buckets in `resources/retro_template.md`, keeping kit-promotion candidates family-agnostic; skip if nothing new happened) without replacing prior content so user notes and comments stay intact.
  3. **Full single-screen rewrite of `_state/HANDOFF.md` + thin-pointer prompt:** Keep `HANDOFF.md` compact (one crisp screen) and rewrite it cleanly top-to-bottom on handover so stale numbers never linger in lower sections. Give the user a short 5–10 line prompt pointing the next chat to Drive `_state/HANDOFF.md`.
- **Owner-only API key Google Doc (when chosen in Stage 1):**
  - If the user opts to store a 3D generator API key in a private Google Doc for smooth cloud-session resume, keep that Doc **strictly owner-only** outside any shared family folders (`00_photos_raw/`, review folders). Pin its ID **only** in private `_state/` files (`HANDOFF.md` / `drive_map.json`) — never link or paste it into any shared family doc or git.
  - Read it only after Stage 3 spend approval, load into a `0600` temp file or env var without printing the secret, and strip markdown `\_` escapes before calling the API.
- **Audience-split documentation & visual QA:**
  - **Agent docs (`_state/`):** Exhaustive and structured for cold-start LLMs.
  - **Human docs (3 distinct modes):**
    1. *Family review & decision packs:* Viciously concise, photo-first, zero CAD/3D jargon; cut soft/blurry test renders.
    2. *Checkout guides:* Step-by-step exact filenames, settings, and programmatically verified calendar dates/weekdays.
    3. *Maker / fabricator specs (only when handing CAD to a friend or shop):* Clean technical orthographic/cross-section blueprints.
  - **In-chat viewing vs. Drive Docs:** On cloud VMs the user cannot open VM `file://` URLs (and `board.html` uses relative `<img src>` paths meant for local browsers). Default Cloud visual reviews and diagnostic reports to a `UserFacing: true` Markdown artifact with embedded PNGs + Drive links (never raw local paths in chat), and confirm before creating a new shared Google Doc.
  - **Google Doc image & layout QA:** When embedding 5+ rendered/photo plates in a Google Doc, encode plates as high-quality JPEGs (`~2000 px`, `quality=94`, 4:4:4) rather than giant lossless PNGs to avoid Google's `10 MB` PDF export limit. Visually inspect every exported PDF/PNG page before sharing to catch clipped tables, awkward page breaks, or formatting errors.
- **Stage 5 privacy cleanup trap:** When `privacy.delete_raw_photos_after` is true, trash **only the raw image files** inside `00_photos_raw/` — never trash the folder itself if shared family review/approval Google Docs live inside it.
- **Reusing a person from a prior project (only if the user asks):** Copy their `01_2d_sheets/<person>/` and `spec.yaml` from a sibling project subfolder in the same parent Drive folder and flag age/likeness freshness for kids.

## 5. Zero-login shareable 3D previews (`3DViewer.net`)

Interactive spin-around links (`https://3dviewer.net/#model=<url>`) are far better than static PNGs alone for catching nose/mouth/silhouette issues on phones and desktops with zero login:
- Export a single lightweight stylized-only `.glb` in **meters** (never raw photos!) with cleanly named, toggleable top-level nodes (e.g., `<Piece>_Figurine`, `<Object_Base>`, scale prop) and JPEG-compressed textures (`< 50 MB`, 0 errors in `gltf-validator` if installed).
- **Host ONLY on persistent, clean-CORS URLs:** Dropbox, Cloudflare R2 / S3 (`Access-Control-Allow-Origin: *`), or — **with explicit user consent** — a separate throwaway public GitHub repo via `raw.githubusercontent.com` (e.g. `https://3dviewer.net/#model=https://raw.githubusercontent.com/<owner>/<repo>/main/<piece>.glb`; stylized 3D previews only; delete repo in Stage 5).
- **Avoid broken preview hosts:** Google Drive (blocks CORS), `geometryviewer.com` (expires/404s within <24h), `filebin.net` (HTML cookie interstitial), and VM `localhost` (unreachable from the user's browser).
- **Post-DFM sync:** Whenever any final print `.3mf` changes during vendor DFM review, refresh the matching preview `.glb` so the shared link never shows stale geometry.

## 6. Optional pattern for large / multi-reviewer sets (5+ people or multiple approvers)

Keep simple 1–4 person projects lightweight (single-reviewer chat + `board.html`). For large multi-family sets where several reviewers upload photos and approve pieces asynchronously:
- **Nested grouping folders + Single-Document Approval Docs:** Organize `00_photos_raw/` into one subfolder per piece/group (with per-person photo folders inside) and create **one persistent Approval Google Doc** inside each group folder. Never recreate or replace-all a doc once reviewers have commented — prepend new rounds and update its sign-off table in place so comment threads stay anchored.
- **Sweep BOTH comments and Sign-Off Tables:** Reviewers often type `"Approved"` straight into a table cell instead of leaving a comment. Sweep concurrently across docs (`ThreadPoolExecutor`), honor reviewer requests to leave specific comment threads open/unresolved, and if an image-anchored comment returns `quotedFileContent: null`, export `.docx` to inspect which embedded image it anchors to.
- **Staged 3D spend gate & canonical live showcase:** When a group's 2D is approved, stage its exact credit cost for a quick user `"go"` before calling the 3D API. Optionally maintain **one canonical live gallery doc** + **one unchanging assembled-set `3DViewer.net` URL** that updates in place whenever a piece locks for print.
