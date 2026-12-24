# JLC3DP integration guide (default full-color bureau)

Verified live through 2026-12. Prices, UI defaults, coupons, duties, and materials change: **always re-verify live on [jlc3dp.com](https://jlc3dp.com/3d-printing-quote) in each session** (Hard Rail #1).

## 1. Default material & finish selections

### Full-color figurines — `WJP (Resin)` (full-color UV inkjet resin)
- **Default (`Full Color Resin` — Standard, Matte):** Best default for display or gently handled figurines. Crisp details, vivid matte color, rigid and dimensionally accurate.
- **Alternative (`Full Color Tough Resin`):** Higher impact resistance / flexibility for more frequent handling, at the cost of a softer, slightly more warp-prone material. Only pick when durability outranks rigidity/dimensional crispness (ideally compare side-by-side on a pilot).
- **CRITICAL UI TRAP — `Surface Finish: Yes (Oil Spraying)` is ON by default:**
  - When selecting `WJP (Resin)` → `Full Color Resin` → `Multicolor`, JLC3DP auto-enables **`Surface Finish: Yes (Oil Spraying)`**.
  - *Oil Spraying* is a **high-gloss clear coat** that adds `~0.10–0.20 mm` per surface — turning matte collectible vinyl glossy and risking interference/binding in tight mating sockets.
  - **Always switch `Surface Finish` → `No` (Matte) on every figurine row** on initial upload **AND re-verify after any `Replace File` upload** (file replacement can reset material/finish dropdowns).

### Structural / CAD bases & accessories — `MJF (Nylon)` (Multi Jet Fusion sintered nylon)
- **`PA12-HP Nylon` (`Dyed Black`):** Clean, seamless matte charcoal finish, strong, consistent tolerances (`±0.15–0.30 mm` on through-holes), and bundles in the same cart as WJP figurines so mating parts share one shipment and calibrated fit.

## 2. Geometry & upload rules (verify live)

- **No hollow WJP parts:** JLC3DP explicitly bans hollow WJP parts and adds an engineering surcharge (observed `+$8+`/part). Design figurines solid, and size solid plinths (flat standing bases) leanly *before* your pilot (`2.0–3.0 mm` matched to strength/socket) rather than trying to hollow later.
- **No sprue-connected multi-part trees** (multiple figures linked on one runner): Upload each figurine piece as its own `.3mf`.
- **Large-size surcharge cutoff (`>= 250 mm`):** Verify JLC3DP's live special-charges page — parts with any dimension `>= 250 mm` can trigger a large-size surcharge (observed `+$8/part` + extra lead time), so keep multi-figure display bases/plaques `< 250 mm` when practical.
- **Upload batching limits:** Drag-and-drop caps at **`≤ 10` files per upload** and **`< 100 MB` per file**.
  - Stage clean upload folders with zero reference clutter — e.g., `Batch_A_Figurines/` (`≤ 10` `.3mf` files) and `Batch_B_Bases/` (`.stl` files), tucking `.scad`, preview `.glb`, and proof PNGs into `reference/`.
- **Color sanity check:** Confirm every uploaded `.3mf` renders in **full color** (never grey) with exact `mm` bounding-box dimensions in JLC3DP's 3D viewer. Keep an OBJ+PNG zip handy as fallback if the viewer ever drops `.3mf` texture.

## 3. Coupons & discounts (always check live)

Quote baseline budgets **without promos** first (treat discounts as a bonus), then check live before paying:
- **Quote-footer claim buttons:** JLC3DP frequently surfaces instant claimable coupons (`Save $X` buttons) directly in the cart/quote footer.
- **JLCONE Desktop app / account coupons:** Check the JLCONE desktop app and Account Center → Coupons for active 3D-printing vouchers or seasonal promos.
- **Single-cart bundling:** Put figurines and any matching JLC3DP CAD bases in **one single cart** so you never pay international express shipping twice.

## 4. DFM (vendor printability review) & `Replace File` flow

JLC3DP manually reviews full-color character models in Materialise Magics (recommending `≥ 1.0 mm` minimum wall thickness, `≥ 2.0 mm` optimal) and emails a thin-wall heatmap when features dip below `1.0 mm`.

- **Run `scripts/check_3mf.py --thin-walls` before uploading** to catch genuinely fragile `< 0.8 mm` unsupported cantilevers (like floating glasses rims/lenses or thin straps) upfront.
- **Two responses to a DFM email:**
  1. **Accept benign thin tips:** If the red heatmap hits only solid-backed surface bevels (`0.20–0.38 mm` shirt collars, hair tips, ear rims) while load-bearing necks/ankles are solid, verify with an inward-normal raycast + Z-slice on the exact `.3mf` so you can confidently reply *"OK to proceed as-is"* without triggering a needless re-upload cycle.
  2. **Reinforce and replace (ALL cross-sectional axes!):** If the heatmap flags genuinely fragile floating parts (e.g., eyewear rims, straps, handles, thin props, or loops), reinforce the `.3mf`, validate with `check_3mf.py`, and ask JLC3DP to unlock **`Replace File`** on ONLY the affected part IDs. **Critical cross-section rule:** thickening **one axis alone** (e.g., front-to-back depth `≥ 1.0 mm`) is **insufficient** if the perpendicular width stays `< 0.7–0.8 mm` across an unsupported air gap — thin spans still snap in transit. Enforce **`≥ 0.8–1.0 mm` across BOTH cross-sectional axes**, and/or fuse the fragile span cleanly into the adjacent body surface to eliminate unsupported air gaps.
  3. **Thin-wall waiver = zero warranty recourse:** Only reply *"OK to proceed as-is"* on solid-backed surface bevels. Signing a thin-wall risk waiver on a still-floating `< 0.5 mm` span carries real transit-breakage risk and voids free-reprint warranty claims if that span snaps.
- **Fast unlock path:** If the DFM engineer hasn't replied within 1–2 hours during China business hours (Mon–Fri GMT+8), paste the part IDs into JLC3DP's **24/7 Online Live Chat** to unlock `Replace File` in 2–5 minutes.
- **After replacing files:** Double-check `Full Color Resin (Standard)` and `Surface Finish: No (Matte)` did not reset, and refresh any shareable `3DViewer.net` preview `.glb` so links stay synchronized with the printed files.

## 5. Post-review fees, DDP shipping & final price buffer

- **Verify live destination DDP import tariff % in Stage 1:** On international B2C orders (e.g., China → US), JLC3DP's live tariff policy can require **Express DDP** with a substantial pre-collected advance import tariff (check JLC3DP's live tariff FAQ during Stage 1 pricing — separate from the post-review buffer below).
- **Budget a `10–15%` buffer over the pre-review cart quote:** On complex full-color figurine orders, JLC3DP may add manual **`"special printing"` engineering surcharges** (observed `~$3`/part) *after* DFM review, which also cascade into percentage-based DDP duties, plus destination state sales tax applied only at the final payment screen (observed `+12.7%` total jump from pre-review quote to paid receipt).
- **DDP vs. DAP:** For international personal orders, select **Express DDP** (Duties & Taxes Prepaid) over **DAP** (bill-on-delivery) when available, and verify live personal / non-business (no EIN tax ID) informal customs ceilings and carrier rules for the destination country.
- **Reconcile final paid receipt:** After payment, save the paid receipt screenshot/PDF to `05_quotes_and_orders/` and reconcile the exact final USD total in `ledger.jsonl`.
