# Object module: Modular oil-cup chanukiyah (Hanukkah menorah)

> [!IMPORTANT]
> Promoted from a physically pilot-tested multi-piece family chanukiyah project. **Re-verify every halachic rule, off-the-shelf cup dimension, material heat datasheet, and vendor tolerance live in your session** before building or ordering (Hard Rail #1).

## 1. What it is

- **Object:** A 9-piece modular chanukiyah (8 level main branches + 1 elevated *shamash* helper light) where custom full-color figurines stand behind burning pre-filled glass oil cups (*neironim*).
- **Modular architecture:** Each branch is a standalone custom CAD base block with a front stepped oil-cup socket and a rear recessed pocket that holds a flat-bottomed resin figurine plinth (letting figurines also display cleanly off the blocks year-round).

## 2. Hard halachic & functional invariants

Verify any religious/customary nuances with the user and live sources:

| Rule | Practical Geometry Invariant |
| --- | --- |
| **8 main lights dead-level in a straight row** | Print all 8 regular blocks from one identical master CAD file so every oil-cup floor sits at the exact same Z elevation and Y setback. |
| **Shamash unmistakably distinct in height** | Raise **only** the front cylindrical oil-cup pedestal (e.g., `+9.0 mm` above regular deck) while keeping the rear figurine pocket dead-level with the other 8 blocks. Raising the whole block or lifting the flame too high (`+16 mm`) puts the flame/cup right between paired figures at chest height and visually splits them; always verify with a dead-front eye-level clear-glass render. |
| **Distinct flames (never merge into a torch)** | Space cup centers generously (e.g., `~72 mm` block width gives `~46 mm` clear air gap between `Ø26 mm` glass cups; keep 9-block total width within the display surface, e.g. `648 mm` / `25.5 in`). |
| **Pre-filled glass oil cups (*neironim*) ONLY** | **Never burn bare wax tapers** inside thermoplastic sockets (`PA12-HP` / `ASA` / `ABS`). Intact glass oil cups hold the flame `~1 in` up inside glass and self-extinguish cleanly; a bare wax taper burning down inside bare nylon/plastic will melt or scorch the socket. |

## 3. Safety & thermal limits (verify datasheets live)

- **Never use PLA (`~55 °C` HDT — heat deflection temperature) for candle/oil-cup blocks.** Use high-temp bases such as **MJF `PA12-HP` Nylon** (`HDT ~175 °C`, `Tm ~187 °C`) or **ASA / ABS** (`HDT ≥ 95 °C`), or non-flammable stone/ceramic/metal.
- **Flame-to-figurine thermal setback:** Full-color UV resin softens around `50–65 °C` (standard WJP `~60–65 °C` HDT; avoid lower-HDT `Tough Resin` `~50–55 °C` or `PolyJet Vero` `~45–54 °C` close to flames unless burn-tested). Keep **`≥ 60–65 mm`** horizontal setback from oil-cup center to the nearest forward figurine surface (toes/hands).
- **Non-flammable display tray (mandatory whenever lit):** A cracked glass oil cup holds `9–12 mL` of oil while a shallow recessed cup ledge holds `< 2 mL`; always light on a glass, stone, marble, or metal tray, well out of reach of children under 3.
- **Anti-slip feet — use PU/silicone, NEVER felt:** Stick clear polyurethane/silicone grip pads (e.g., `3M Bumpon SJ5302` / `SJ5303`, 4 per block) into underside corner lands. Felt pads slide ~4.7× more easily and wick spilled lamp oil.

## 4. Pilot-validated modular CAD geometry (starting reference — verify live)

Keep regular and stepped-shamash blocks in **one parameterized master `.scad` file** (`MODE = "regular" | "shamash"`):

- **Block envelope:** `72.0 × 114.0 × 17.0 mm` regular (`~40.2 cm³`); stepped shamash adds a `Ø38.0 mm` front pedestal rising `+9.0 mm` to `26.0 mm` (`~44.1 cm³`, hollowed `2.5 mm` wall + internal gussets over a lower drain chimney).
- **Oil-cup socket (`y = 20.0 mm` from front):**
  - Flat recessed cup ledge **`Ø32.8 × 2.0 mm`** (`1.0 mm` wall + `1.0 × 45°` top drip chamfer) — accommodates both US and Israeli pre-filled glass cups (`20–30 mm` OD) plus standard refillable glass cups up to `32 mm`.
  - **Clean straight-drafted through-hole** (`Ø12.4 → Ø12.0 mm` inscribed across 3 centering lobes; relief bore `Ø14.2 → Ø13.8 mm`) with a true 360° **`1.8 × 45°` mouth lead-in chamfer** (`Ø16.0 mm` at ledge). Why through-hole: tighter MJF tolerance (`±0.15–0.30 mm`), zero blind-hole powder packing, clears regional `~11.0 mm` blown-glass pegs & fillets (`0.0°` flat seating on the ledge), and wipes clean easily.
  - **Domed cylindrical centering lobes (`R = 1.0 mm` at `90°, 210°, 330°`):** Terminate in hemispherical domes right below the `45°` mouth chamfer instead of sharp rectangular ribs, eliminating `< 0.8 mm` MJF chamfer slivers.
- **Rear figurine pocket (`y = 90.0 mm` from front, `70 mm` center-to-center setback):**
  - **`67.0 × 43.0 × 3.0 mm`** with `0.5 × 45°` top chamfer (`+0.50 mm`/side nominal drop-in clearance for a `66.0 × 42.0 × 3.5 mm` stadium plinth [rounded-rectangle base] → `+0.20–0.25 mm`/side worst-case across WJP + MJF shrinkage, crisp `0.5 mm` proud reveal).
  - *If split-sourcing FDM bases on a different printer:* widen radial pocket clearance to `≥ 0.4–0.5 mm`/side, consider a solid-bottom support-free `.stl` variant, and fit-test before printing the full batch.
- **Anti-warpage shell:** `2.0 mm` walls, `2.2 mm` decks, internal stiffening ribs down to `z = 4.0 mm`, underside corner cutouts (zero solid slabs `> 5 mm`), and four `13 × 13 mm` corner lands for PU pads.

## 5. Physical pilot burn-down & fit checklist (run before full batch)

Order **1 figurine + 1 regular block** first and verify all 5 checks in hand:
1. **Flatness & grip:** Check bare block bow on flat glass (`< 0.3 mm`), stick 4 PU pads, verify firm non-skitter grip.
2. **Plinth drop-in:** Confirm smooth tool-free drop-in with zero sanding and crisp reveal.
3. **Regional oil-cup fit & rim height:** Drop in the actual local/destination glass oil cups — verify `0.0°` dead-flat seating on the ledge, zero glass-fillet rock, peg clears the table, and measure rim height above the deck (to verify short/seated figures remain visible behind the glass).
4. **Daylight print QA:** Compare real resin colors, facial sculpt, and dark-clothing separation in daylight against renders and `.3mf` specs.
5. **Full ~2.5-hour dry burn-down test:** On a non-flammable tray, burn one oil cup completely dry to self-extinction (with gentle breeze toward the figure mid-burn). Confirm block ledge stays well below HDT with zero softening/glossing/scorch and figurine stays cool (`< 45–50 °C`).
