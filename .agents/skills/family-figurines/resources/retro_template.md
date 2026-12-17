# Retro: <session>

Multi-conversation projects capture lessons continuously in an owner-only **Running Retro Log** Google Doc inside
`06_unboxing_and_retro/` (or local `notes/retro_log.md`), then synthesize everything here after unboxing. Grade the
physical result first.

## 0. Running Retro Delta format (appended at every `handover`)

Read the `Running Retro Log` first so you do not repeat prior items. Append **only new findings** from the current
conversation (5–10 terse bullets max; skip if nothing new occurred) using
`gdocs mutate batch <DOC_ID> --md-file /tmp/retro_delta.md` (NEVER `--replace-all`):

```markdown
### YYYY-MM-DD — <Short Conversation Scope>

- **What bit us:** Bugs, wasted rounds/credits, CLI or tool traps, wrong assumptions (include root cause + fix).
- **What worked well:** Patterns, prompts, scripts, or workflows that saved time/credits or lifted quality.
- **Customer / family catches:** Anything the user or family spotted that the agent or critic missed.
- **Kit promotion candidates:** Generalizable rules, checks, or scripts for `figurine-kit` (zero family data).
```

## 1. Physical outcome (Stage 5 synthesis)

| Piece | Arrived intact? | Color vs lineup | Defects | Photo |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |

## 2. Numbers

| Metric | Value |
| --- | --- |
| Calendar days, brief to order |  |
| Customer checkpoints and median reply time |  |
| 2D rounds per person |  |
| 3D candidates per person |  |
| Meshy credits |  |
| Image-model spend |  |
| Print cost (pre-promo / paid) |  |
| All-in cost |  |

## 3. What the customer caught that the process should have

Each item becomes a new check, question or rule in the kit.

## 4. Promote to the kit

Keep core kit files (`SKILL.md`, `vendors_and_processes.md`, `object_module_template.md`) lean and domain-agnostic — **never** let one object's niche rules (heat, game pieces, cake pegs) pollute general figurine projects:

- [ ] **New object module (for ANY new functional object type — chess set, chanukiyah, cake topper, holder, etc.):** Extract all object-specific safety, thermal, cultural/game, hardware-tolerance, and CAD lessons into a family-scrubbed `resources/modules/<object-type>.md` (with a live-reverify header) so future sessions start ahead with zero context cost to unrelated projects.
- [ ] New general questions for `resources/question_bank.md`
- [ ] New general checks for `resources/critic_checklist.md` or existing `scripts/`
- [ ] Updated vendor/material facts and color shifts for `resources/vendors_and_processes.md` (or `resources/jlc3dp_guide.md`)
- [ ] Scratch scripts promoted into `scripts/` with `--help` ONLY if repeatedly reusable across projects

## 5. Close

- [ ] Single-use subscriptions cancelled (e.g. Meshy Pro)
- [ ] Raw photo images deleted inside `00_photos_raw/` if `privacy.delete_raw_photos_after` is true (**preserve** shared Approval/Review Google Docs!)
- [ ] Throwaway preview repos retired if used, and export packs archived to the shared folder
