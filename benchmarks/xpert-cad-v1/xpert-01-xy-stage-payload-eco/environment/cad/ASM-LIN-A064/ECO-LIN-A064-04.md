# Engineering Change Order: ECO-LIN-A064-04

- **Assembly:** `ASM-LIN-A064` (Precision XY Linear Stage with Rotary Payload Adapter)
- **Effective Revision:** Rev B (from Baseline Rev A)
- **Reason for Change:** Customer optical metrology head payload upgrade requires upsizing the rotary-plate clamping fasteners from M8 to M10 and adding two precision dowel-pin alignment bores for repeatable zero-index reassembly.

## Approved Engineering Changes

1. **Clamping Interface Upgrade (`LIN-A064-P03` ↔ `LIN-A064-P15`, M8 → M10):**
   - **Upper Y-Carriage (`LIN-A064-P03.STEP`):**
     - Upsize the rotary-plate clamping holes that mate with `LIN-A064-P15`'s curved slots from **Ø8.0 mm × 16.0 mm deep** to **Ø10.0 mm × 20.0 mm deep** (measured downward from `P03`'s top mating face at `Z = 136.5 mm`, i.e., `Z = 116.5..136.5 mm`).
     - Leave all other holes and features on `LIN-A064-P03` completely untouched.
   - **Rotary Payload Adapter Plate (`LIN-A064-P15.STEP`):**
     - Widen the 4 curved clamping slots from **9.0 mm wide** (M8 clearance) to **11.0 mm wide** (ISO 273 medium clearance for M10), symmetric about the original slot pitch circle radius, preserving the original angular travel and rounded slot ends through the full plate thickness (`Z = 136.5..156.0 mm`).
     - Leave all other holes, pockets, and the bottom pilot spigot on `LIN-A064-P15` completely untouched.

2. **Precision Dowel-Pin Alignment Feature (`LIN-A064-P15` + `LIN-A064-P03`):**
   - Add **2× Ø6.0 mm** coaxial dowel-pin holes at **`(X = 0.0, Y = +52.0)`** and **`(X = 0.0, Y = -52.0)`**:
     - Through **`LIN-A064-P15`** (`Z = 136.5..156.0 mm`, full plate thickness).
     - Blind into **`LIN-A064-P03`** to **12.0 mm depth** from `P03`'s top mating face (`Z = 124.5..136.5 mm`).

3. **Hardware & BOM Roll-Up (`bom.csv`):**
   - Replace `FAST-M8-25` (`ISO 4762 M8x25 Socket Head Cap Screw`, qty 4) with `FAST-M10-30` (`ISO 4762 M10x30 Socket Head Cap Screw`, `AISI 4140 Steel`, density `7850`, qty `4`, unit mass `0.0290 kg`, total mass `0.1160 kg`).
   - Add `PIN-6-30` (`ISO 2338 Ø6x30 Dowel Pin`, `AISI 4140 Steel`, density `7850`, qty `2`, unit mass `0.0067 kg`, total mass `0.0134 kg`).
   - Recompute `unit_mass_kg` and `total_mass_kg` (rounded to 4 decimal places) for every machined part from its updated 3D CAD solid volume and material density (`mass_kg = volume_mm3 * 1e-9 * density_kg_m3`).

4. **Assembly & Preservation Requirements:**
   - All 6 non-affected structural parts (`P01`, `P02`, `P04`, `P04B`, `P14`, `P14B`) must remain **geometrically identical** to the Rev A baseline.
   - Export a combined 8-solid 3D assembly file `assembly.step` containing all 8 machined parts (`P01`, `P02`, `P03`, `P04`, `P04B`, `P14`, `P14B`, `P15`) in their global assembly coordinates.
