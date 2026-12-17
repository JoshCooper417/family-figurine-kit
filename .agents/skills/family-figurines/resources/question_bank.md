# Stage 1 grilling guide

Keep Stage 1 fast and conversational — usually **2 rounds of 3–5 questions**. Never dump a long questionnaire, and
skip anything the user already told you or doesn't care about.

## Rules of thumb

1. **Propose a concrete default + 1-line reason** for every question so the user can react quickly.
2. **Surface real conflicts out loud** (e.g., drop-resistant vs. photoreal resin; tight budget vs. per-part bureau
   minimums; small figures vs. toddlers at home; tight deadline vs. vendor lead times).
3. **Ask for photos/examples, not adjectives** (daylight hair photo, outfit photo, 1–2 style references).
4. **End with a quick read-back** before recording `--gate brief`.

## What actually moves the needle

1. **Object, people, relationships & deadline:** What are we making (standalone figures, game set, functional object), who is in it (including who belongs together in couples/subgroups and rough real-world heights if using true relative heights — never guess heights from group photos), and when do you need it in hand?
2. **Budget, trade-offs, material & finish (no ties):** What's your all-in ceiling, how do you rank **color fidelity, fine detail, durability, cost, deadline**, and how will the pieces be handled (`display`, `gently handled`, or `kid play`)? Walk through material & finish options from `resources/vendors_and_processes.md` — **Default:** JLC3DP WJP (full-color UV inkjet resin) Standard in **Matte** (crisp details, vivid color, rigid, strong value — verify live; flag **WJP Full-Color Tough Resin** or **MJF Color nylon** if drop-resistance outranks stiffness, **Mimaki inkjet** for top skin tones on higher budget, or **Multi-color FDM filament / painted SLA resin** for tight budgets/kid play; note glossy clearcoat adds `~0.1–0.2 mm`/face).
3. **Style & size:** What visual vibe (e.g., Pixar-like vinyl vs. realistic) and target size? Make clear a **wide range of sizes works** depending on the object and budget (`~40–60 mm` compact game pieces, `~70–90 mm` tabletop sets, `~100–150 mm+` display statues — print volume scales by height³). *(Default for ~50–90 mm stylized sets: true-relative heights, lean `2.0–3.0 mm` solid plinth — flat standing base — sized before the pilot, chunkier stylized proportions `~3.8–4.4` heads tall [total height ÷ head height; lower = cuter vinyl-toy look] for adults and larger head ratios for kids; taller `120 mm+` pieces carry realistic proportions easily.)*
4. **Per-person identity must-haves:** Signature items that MUST be in 2D before 3D (glasses — sculpted chunky/face-flush rather than wire rims, headwear, cultural or religious items, outfits/palette, poses, pets/props) — plus anything to avoid exaggerating.
5. **Pre-mortem:** *"Imagine it arrives and you're disappointed. What went wrong?"* Turn each answer into a check.
6. **Privacy, 2D image tool & photo intake (only collect shipping when ready to quote/order):** Confirm which 2D image backend may see raw photos (default: built-in `generate_image` tool; 3D vendors receive stylized art only) and whether to delete raw images after (`Shift+D` `.zip` shortcut if photos live in Google Photos).
7. **3D generator (Meshy) & API key setup (for Stage 3):** Explain clearly for first-timers: **Meshy** (`meshy.ai`) is a separate third-party AI service that turns our approved 2D turnaround drawings (never raw photos) into printable 3D models. It charges in **credits** (~30 credits per textured figure/re-roll — verify live); API calls require a paid plan, so once we finish the `$0` 2D lineup, you'll buy **1 month of Meshy Pro (`~$20/mo` monthly — not annual — for 1,000 credits, enough for ~25–30+ tries)** and include that `~$20` in your budget. Don't subscribe yet — wait until Stage 3 starts, and cancel right after ordering in Stage 5. Ask how they prefer to share the API key when it's time: an **owner-only private Google Doc** (great for multi-chat cloud projects; never shared), platform secret prompt, or local `.env` on desktop (never paste keys in chat).

## Only dig deeper when triggered

- **Non-standalone object (chess set, holder, candle/flame, moving parts):** Check `resources/modules/` for an existing starting blueprint, then research every rule and safety limit live (heat/flame needs metal/glass/high-temp bases; exact sockets/bases built in OpenSCAD/CadQuery) and note sources in `object_module.md`.
- **Kids under 3 in the home:** Flag the small-parts choking hazard (~57 × 32 mm cylinder) and treat small figures as out-of-reach display pieces.
