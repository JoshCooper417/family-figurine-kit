# Critic checklist (stages 2 & 3)

Run on every candidate before the customer sees it. Candidates that fail are repaired or regenerated, never shown.
The critic works from the files only: the candidate, the reference photos, the person spec, and the brief.
It does not see the generator's prompt or reasoning. Use a separate subagent or a fresh context if available.

## Stage 2 — 2D Candidates

### A. Deterministic checks (code)

| Check | How | Pass |
| --- | --- | --- |
| Hair, skin, eye, outfit colors | `swatch.py compare` on each region (pilot or tricky colors) | dE2000 <= 8 for stylized art (tighten if the customer is picky) |
| No crushed dark clothing/hair | Count pixels with all channels < 20 inside clothing/hair (excluding pupils/upper lashes) | < 0.5% of subject pixels |
| Clean background | Corners and edges are uniform (white or transparent) | Background variance low; no props or text |
| Flat lighting | Compare left vs right half lightness of the face region | Difference small; no hard cast shadows |
| Gaze | Iris centers relative to eye corners; both eyes look the same way | Irises centered (generators pull them inward: cross-eyed) |
| Resolution | Image size | Front sheet >= 1024 px tall |
| Silhouette at print size | Downscale subject to target height at 4 px/mm and view | Face and identity items still readable |

### B. Vision critic (separate context)

Ask these as yes/no with a one-line reason each:

1. Is this recognizably the person in the reference photos (face shape, hair, distinguishing features)?
2. Is every item in `identity_checklist` present and correct (including chunky, face-flush glasses frames if worn — never hairline/floating wire rims)?
3. Does it match the set's target style without bleeding another family member's face or mismatched age proportions?
4. Are head-to-body and waist/torso proportions natural for this person's age band (no pinched wasp-waists or accidental "lollipop" proportions)?
5. Any anatomy errors (extra or missing fingers, merged limbs, wrong details the customer called out)?
6. Any harsh baked cast shadows, rim lights, or specular glare across skin/clothes that would print as paint? *(Subtle circular white eye catchlights ARE allowed for matte resin; do not reject them.)*
7. Any thin features that will break at print size (loose hair strands, splayed fingers, thin sandal straps, hairline glasses)?
8. For turnarounds: are all 4 views consistent, free of stray text labels, and does back-view hair/headwear scale accurately match the reference photos?
9. Anything that would embarrass the person (exaggeration, unflattering detail)?

### C. Known generator failure modes (check every time)

- Irises pulled toward the nose (cross-eyed look); image-to-image re-prompts often fail to fix it, so repair in code.
- Face or proportion leakage when passing another person's rendered face or a child's full body as an anchor.
- Hair color drifts darker or redder from shadowed reference crops, then overshoots lighter when re-prompted. Fix by measuring a daylight swatch and remapping in code.
- One head-to-body ratio applied to all ages, or baked photo creases aging faces in 3D.
- Cultural or religious items dropped, simplified, or drawn oversized/domed in back view.
- Backgrounds with props, floor shadows, or stray text bleeding from labeled reference panels.
- Crushed pure-black hair or clothing that print as dark blobs (while lifting dark pixels globally without protecting pupils/upper lashes washes eyes out to flat grey).

### D. Repair before regenerate

Prefer deterministic fixes when the error is measurable: color remap to the swatch, iris re-centering inside the eye mask, background removal, local inpaint of one region. Regenerate only when the likeness or pose is wrong. Record every repair in `people/<name>/spec.yaml` under `candidates`.

---

## Stage 3 — 3D Proofs (Mandatory Before Family Review)

### E. Budget-blind solo 3D critic (hard veto)

- **Never mention 3D credit cost or frame re-rolling as "risky"** inside the critic prompt — cost framing triggers loss-aversion bias where critics rationalize bad faces.
- Compare the 3D proof renders directly against the raw reference photos and approved 2D sheet.
- **Automatic NO-GO veto:** Any single person scoring **`< 7.5 / 10`** on face likeness/warmth **OR** flagged as **`uncanny`, `startled`, `flat`, `pasted-on`, or `wrong age`** is an **automatic reject** — never overridden by *"it will soften at small print size."* Re-roll only the failing solo person (leaving passing partners locked at 0 credits).

### F. Pre-lock full-cohort 3-mode true-scale review (multi-person sets)

Solo piece critics can score individual figures 8.5–9.5/10 while missing set-wide drift. Before final print lock on any multi-person set, line up **all finished 3D figures side-by-side at true relative print scale** in three render modes:
1. **Studio Matte:** Checks realistic in-hand readability, cross-age style coherence (do kids and adults look like they belong in the same set?), pose variety (no accidental clones), and outfit/accent variety.
2. **Pure Untextured Clay:** Strips texture away to inspect sculpt volume, head proportions, chunky hair clumps, open-mouth pitting, and small parted mouths (deep cavities can read like sticking-out tongues in 3D).
3. **Flat Unlit Color (Shadeless Albedo):** Strips 3D lighting away to check head-vs-hand skin brightness consistency, readable closed-smile contrast, harsh dark neck/collar shadows, and dark-clothing separation (with dark pupils/lashes protected).

### G. Mandatory macro QA after surgical 3D edits

- **After any 0-credit facial mesh edit** (nose tuck, dimple heal, hairline shift): inspect a **raking-light untextured clay close-up** to catch creases, folded triangles, or pinholes invisible under textured renders.
- **After any thin-wall reinforcement** (e.g., eyewear rims, straps, handles, thin props, or loops): inspect **multi-angle solid renders** (never sparse point/wireframe z-buffers) to confirm clean geometry and open apertures. For any unsupported span or bridge, verify **both** cross-sectional axes (`≥ 0.8–1.0 mm` in depth **and** width), and/or fuse the span into the adjacent body surface so no `< 0.5 mm` section floats over an air gap.
