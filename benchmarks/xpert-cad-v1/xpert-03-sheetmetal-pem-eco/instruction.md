# Engineering Change Order (`ECO-SM01-RevB`) — Sheet-Metal Chassis & Clinched PEM Nut Upgrade

## Role & Context
You are the Mechanical Design Engineer executing **ECO-SM01-RevB** on the multi-body formed sheet-metal electronics chassis assembly **`SM-01.STEP`** (6 solids: 1 formed cold-rolled steel chassis + 5 clinched PEM nuts).

All engineering change dimensions, PEM fastener profile specifications, wall orientations, and cutout coordinates are specified **exclusively** in the 2D orthographic ECO engineering drawing PDF (which has no embedded text layer — render it to PNG using `pdftoppm` and inspect the views visually).

## Workspace Inputs (Read-Only — Do Not Modify)
- `/workspace/cad/SM-01.STEP` — Baseline 6-solid Rev A sheet-metal chassis + clinched PEM nut assembly (units: mm).
- `/workspace/drawings/ECO-SM01-RevB_Drawing.pdf` — Official Rev B 2D orthographic ECO engineering drawing (Top View `+Z`, Back Wall View `+Y`, Section Detail A, and General Notes).

## Task Objectives
1. **Inspect the Drawing & Baseline B-Rep Assembly:**
   - Render `ECO-SM01-RevB_Drawing.pdf` to high-resolution PNG(s) and read all dimensions, coordinates, wall assignments, and notes.
   - Inspect `/workspace/cad/SM-01.STEP` in CadQuery to verify the baseline coordinate frame, wall thicknesses, and the 6 solid bodies (chassis + 5 PEM nuts).
2. **Execute All Rev B 3D B-Rep Modifications Surgically (`/workspace/output/SM-01_RevB.STEP`):**
   - **Outer PEM Station Upgrade:** Enlarge the chassis base-plate mounting holes at the specified outer stations and replace ONLY those outer PEM solid bodies with the new stepped M4 PEM solid bodies per **Detail A** in the drawing.
   - **Untouched Fastener Preservation:** Retain the specified center PEM nut solid body **completely unmodified** from Rev A.
   - **Asymmetric Back-Wall Power Inlet & Ground-Lug Cutouts:** Cut the rectangular IEC C14 through-cutout, its 2 mounting holes, and the asymmetric ground-lug hole strictly through the wall and coordinates specified in the drawing.
   - **Zero Collateral Damage:** Preserve all existing chassis bends, flanges, ventilation slots on the `-X` wall, and the untouched `-Y` front wall. Export a valid **6-solid** multi-body STEP file at `/workspace/output/SM-01_RevB.STEP`.
3. **Compute Engineering Summary (`/workspace/output/eco_summary.json`):**
   - Compute exact volumes (`mm^3`) and masses (`kg`, using cold-rolled steel density `7.85 g/cm^3` = `7.85e-6 kg/mm^3`) directly from your output B-rep geometry.

## Deliverables
Write both files under `/workspace/output/`:

1. `/workspace/output/SM-01_RevB.STEP` — Valid 6-solid multi-body STEP assembly.
2. `/workspace/output/eco_summary.json` — Structured JSON report with the following schema:
```json
{
  "eco_id": "<eco id>",
  "solid_count": 0,
  "chassis_volume_mm3": 0.0,
  "untouched_pem_station_xy": [0.0, 0.0],
  "untouched_pem_volume_mm3": 0.0,
  "upgraded_m4_pem_stations_xy": [[0.0, 0.0]],
  "upgraded_m4_pem_unit_volume_mm3": 0.0,
  "total_assembly_volume_mm3": 0.0,
  "total_assembly_mass_kg": 0.0,
  "iec_cutout_wall": "<+Y or -Y>",
  "iec_cutout_center_xz": [0.0, 0.0],
  "ground_lug_center_xz": [0.0, 0.0]
}
```
