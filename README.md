# Family figurine kit

A lean, reusable agent kit for turning family photos into custom 3D-printed figures and objects built around them
(standalone sets, game sets, holders, cake toppers), designed for Google Antigravity.

**Philosophy:** Strong agent with clear directional guidelines + a tiny set of guardrail scripts (`new_session`,
`swatch`, `lineup`, `decide`, `ledger`, `check_3mf`, `board`). Everything else (photo normalization, 2D repairs,
live Meshy API calls, Blender/lib3mf mesh prep, proof renders, CAD parts) is written dynamically by the agent on the
fly and promoted into the kit only after real project retros prove it's reusable.

## What you'll need before starting

- **Antigravity plugins (Cloud):** Connect the `gdrive`, `gdocs`, and `github` plugins before starting.
- **2D image generation (Stage 2):** Built-in `generate_image` tool (supports multi-image references out of the box) or an external image-generation API key if you prefer.
- **3D generation (Stage 3 — wait until 2D lineup is approved):** A separate **Meshy** account (`meshy.ai`, the AI service that converts our approved 2D character sheets into printable 3D models). Stages 1–2 are **$0**; right before Stage 3, subscribe to **1 month of Meshy Pro** (`~$20/mo` billed monthly, **1,000 credits** — each textured figure or re-roll costs ~30 credits, so one month covers ~25–30+ tries; Meshy's free plan blocks API calls with HTTP 402), create an API key in your Meshy account settings, and cancel in Stage 5 right after ordering prints.
- **Print bureau & timeline (Stage 4):** A free bureau account (default: **JLC3DP**). Full-color resin printing + manual printability review + international express shipping typically takes **2–4 weeks** (add extra buffer if ordering a 1-piece physical pilot first).

## How to run a new project (never copy this repo)

### Option A — Antigravity Cloud Project (recommended)

1. Create an Antigravity Project (or reuse one) and attach two resources:
   - **GitHub repo:** `JoshCooper417/family-figurine-kit` (auto-installs tools via `.agents/environment.json`, loads
     `AGENTS.md`, and exposes `/family-figurines`).
   - **Google Drive folder:** any parent folder named however you like (e.g. `Family Projects/` or `3D Printing/`).
2. Start a conversation and say: *"Start a new family figurine session for `<project>`."*
   - The skill creates its own `YYYY-MM <Project Name>/` subfolder and internal folders (`00_photos_raw/` through
     `06_unboxing_and_retro/` plus `_state/`; see `.agents/skills/family-figurines/resources/drive_layout.md`) inside
     your parent folder, saves state in place at every checkpoint so new conversations resume cleanly, and surfaces
     visual reviews as Antigravity artifacts (with `board.html` for local browsing).
   - Family data never enters git (`sessions/` is gitignored). When a project finishes, Stage 5's retro opens a PR
     back to `family-figurine-kit` with generalizable improvements only.

### Option B — Local workspace (macOS / Linux)

1. Clone this repo once and open it as your Antigravity workspace.
2. Install dependencies:
   `python3 -m pip install -r .agents/skills/family-figurines/requirements.txt`
   For Stages 2–3 and the full test suite, also install `pillow-heif`, `lib3mf`, `trimesh`, `manifold3d`, Blender, and OpenSCAD.
3. Keep API keys (e.g. `MESHY_API_KEY`) in a gitignored `.env` file. Sessions stay locally under gitignored
   `sessions/<yyyy-mm>-<name>/` and `board.html` opens in any browser.

## Layout

```text
family-figurine-kit/
  AGENTS.md                         hard rails + dynamic-agent principle
  .agents/
    environment.json                cloud VM dependency setup (Blender, OpenSCAD, Poppler, Python libs)
    skills/family-figurines/
      SKILL.md                      the 5-stage process and 4 hard stops
      scripts/                      7 lean guardrail/truth scripts (new_session, swatch, lineup, decide, ledger, check_3mf, board)
      resources/                    drive_layout, question_bank, templates, critic_checklist, vendors_and_processes, jlc3dp_guide, checkout, retro
        modules/                    reusable object modules promoted from past retros
  tests/                            smoke & guardrail tests (synthetic fixtures only)
```

## Testing the kit

```bash
python3 -m pip install -r .agents/skills/family-figurines/requirements.txt trimesh lib3mf
python3 -m unittest discover -s tests -v
```
