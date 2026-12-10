# 3D Mechanical Assembly ECO: Precision XY Stage Payload Upgrade (`ECO-LIN-A064-04`)

You are the mechanical design engineer responsible for executing **Engineering Change Order `ECO-LIN-A064-04`** on the **LIN-A064 Precision XY Linear Stage** assembly.

## Workspace Inputs (Read-Only — Do Not Modify Baseline Files)

- `/workspace/cad/ASM-LIN-A064/ECO-LIN-A064-04.md` — Approved Engineering Change Order specification.
- `/workspace/cad/ASM-LIN-A064/bom.csv` — Rev A baseline Bill of Materials.
- `/workspace/cad/ASM-LIN-A064/LIN-A064-*.STEP` — 8 baseline Rev A 3D B-rep STEP parts already positioned in global assembly coordinates (`P01`, `P02`, `P03`, `P04`, `P04B`, `P14`, `P14B`, `P15`).
- Python 3.11 with `cadquery` and `cadquery-ocp` is installed in the container.

## Required Deliverables (`/workspace/output/`)

Write the complete Rev B release package to `/workspace/output/ASM-LIN-A064/` (do **not** modify any files under `/workspace/cad/`):

1. **All 8 Part STEP Files in `/workspace/output/ASM-LIN-A064/`:**
   - `LIN-A064-P03.STEP` and `LIN-A064-P15.STEP` updated per `ECO-LIN-A064-04.md`.
   - All 6 untouched parts (`LIN-A064-P01.STEP`, `LIN-A064-P02.STEP`, `LIN-A064-P04.STEP`, `LIN-A064-P04B.STEP`, `LIN-A064-P14.STEP`, `LIN-A064-P14B.STEP`) copied cleanly with zero geometric mutation.
2. **Combined 8-Solid Assembly:**
   - `/workspace/output/ASM-LIN-A064/assembly.step` containing all 8 Rev B parts in their exact global coordinates.
3. **Updated Bill of Materials:**
   - `/workspace/output/ASM-LIN-A064/bom.csv` preserving the exact CSV header (`part_id,description,material,density_kg_m3,qty,unit_mass_kg,total_mass_kg,step_file`) with recomputed Rev B masses, upgraded `FAST-M10-30` fasteners, and added `PIN-6-30` dowel pins.
4. **Structured ECO Verification Report:**
   - `/workspace/output/eco_report.json` with schema:
   ```json
   {
     "eco_id": "ECO-LIN-A064-04",
     "modified_parts": ["LIN-A064-P03", "LIN-A064-P15"],
     "untouched_parts": ["LIN-A064-P01", "LIN-A064-P02", "LIN-A064-P04", "LIN-A064-P04B", "LIN-A064-P14", "LIN-A064-P14B"],
     "p03_upsized_hole_centers_xy": [[0.0, 0.0]],
     "p03_preserved_8mm_hole_centers_xy": [[0.0, 0.0]],
     "dowel_hole_centers_xy": [[0.0, 0.0]],
     "total_assembly_mass_kg": 0.0
   }
   ```
   *(Replace placeholder arrays and values with the exact coordinates and mass computed from the Rev B CAD solids.)*
