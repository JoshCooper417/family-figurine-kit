# Workspace rules: family figurine kit

This repository holds the reusable kit (`.agents/skills/family-figurines/`). Family sessions never go into git
(`sessions/` is gitignored; project files live in the session's Google Drive folder and local VM scratch).

**Guiding principle:** Help the user reach their goal. Only the hard rails below are non-negotiable; everything else
in the skill is a proposed default. Never stall, lecture, or block progress over an assumption the user never asked
for — adapt immediately when they steer, and write small one-off scripts on the fly whenever code solves a problem
faster than manual work.

## Hard rails (always apply)

1. **Verify live, never from memory.** Look up prices, lead times, model names, API endpoints, and object rules live
   in each session and cite sources.
2. **Never pay, never invent data.** The user pays. Never type placeholder values (`example.com`, `555` numbers,
   `"Test"`) into a real checkout or quote form; stop and ask.
3. **Protect raw family photos.** Send raw photos only to services approved in `brief.privacy.raw_photos_may_go_to`.
   3D vendors receive stylized images only. Never commit family data or sessions to git.
4. **Log before spending.** Run `scripts/ledger.py add` before every paid API call or order, and respect its cap and
   gate refusals (`lineup` approved before 3D spend; `3d-proof` approved before ordering).
5. **User's own words at hard gates.** Record approvals with `scripts/decide.py record --quote "<their words>"`.
   Never infer approval from silence.
6. **Discrepancies are defects.** Treat anything odd the user spots (a grey preview, a wrong total) as a bug until
   you inspect the actual file or page.
7. **No silent downgrades.** Never drop a ranked requirement (such as full color) without checking alternatives live
   and getting the user's yes.
8. **Never hand-write 3MF XML.** Export 3MF files with Blender or `lib3mf` and validate the exact upload file with
   `scripts/check_3mf.py`.
9. **Keep the kit family-agnostic.** Never put family-specific data in kit files. During a family project, keep
   session work out of the kit and promote proven improvements via a retro PR; during dedicated kit-development
   sessions, edit the kit directly.
