# Visual 2D-Drawing-Driven 3D Assembly ECO (`ECO-LIN-A064-05`, Rev C)

You are the mechanical design engineer responsible for executing **Engineering Change Order `ECO-LIN-A064-05` (Rev C)** on the **LIN-A064 Precision XY Linear Stage** 3D assembly.

## Workspace Inputs (Read-Only — Do Not Modify Baseline Files)

- `/workspace/cad/ASM-LIN-A064/ECO-LIN-A064-05_RevC_Drawing.pdf` — Approved 2D Engineering Change Order drawing (plotted image PDF with no embedded text layer; `pymupdf`, `Pillow`, and `pdftoppm` are installed for rendering high-resolution visual crops).
- `/workspace/cad/ASM-LIN-A064/bom.csv` — Rev A baseline Bill of Materials.
- `/workspace/cad/ASM-LIN-A064/LIN-A064-*.STEP` — 8 baseline Rev A 3D B-rep STEP parts positioned in global assembly coordinates (`P01`, `P02`, `P03`, `P04`, `P04B`, `P14`, `P14B`, `P15`).
- Python 3.11 with `cadquery` and `cadquery-ocp` is installed in the container.

## Engineering Requirements

Read **every** geometric modification, asymmetric orientation/handedness requirement, untouched-part preservation rule, and BOM hardware change directly from `/workspace/cad/ASM-LIN-A064/ECO-LIN-A064-05_RevC_Drawing.pdf`, and release the complete **Rev C** package under `/workspace/output/` (do **not** modify any files in `/workspace/cad/`):

1. **All 8 Part STEP Files in `/workspace/output/ASM-LIN-A064/`:**
   - Modified parts updated strictly per `ECO-LIN-A064-05_RevC_Drawing.pdf`.
   - All untouched parts copied cleanly with zero geometric mutation.
2. **Combined 8-Solid Assembly:**
   - `/workspace/output/ASM-LIN-A064/assembly.step` containing all 8 Rev C parts in global assembly coordinates.
3. **Updated Bill of Materials:**
   - `/workspace/output/ASM-LIN-A064/bom.csv` preserving the exact CSV header (`part_id,description,material,density_kg_m3,qty,unit_mass_kg,total_mass_kg,step_file`) with recomputed Rev C masses (`mass_kg = volume_mm3 * 1e-9 * density_kg_m3`, 4 decimal places) and all hardware additions/replacements from the ECO drawing.
4. **Structured ECO Verification Report:**
   - `/workspace/output/eco_report.json` with exact schema (replace all placeholder values with the exact values from the Rev C release):
   ```json
   {
     "eco_id": "ECO-LIN-A064-05",
     "revision": "C",
     "modified_parts": ["<part_id>", "..."],
     "untouched_parts": ["<part_id>", "..."],
     "pin_a": {"x": 0.0, "y": 0.0, "diameter_mm": 0.0, "p03_depth_mm": 0.0},
     "pin_b": {"x": 0.0, "y": 0.0, "diameter_mm": 0.0, "p03_depth_mm": 0.0},
     "cable_notch_rim": "<+X or -X or +Y or -Y>",
     "total_assembly_mass_kg": 0.0
   }
   ```
