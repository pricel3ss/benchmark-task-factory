# Survey Traverse Reduction (Job J-008)

**Goal.** Reduce the raw total-station field observation log in `/workspace/field_observations.txt` to compute 3D local-grid coordinates `(northing, easting, elevation)` in feet for every target point listed in `/workspace/target_points.json`.

## Deliverable
Write `/workspace/coordinates.json` with the exact same point IDs as `/workspace/target_points.json`, filling in numeric `northing`, `easting`, and `elevation` (in feet) for each point:

```json
{
  "points": [
    {"point": 3, "northing": 4943.867, "easting": 5013.875, "elevation": 102.165}
  ]
}
```

## Report
Also write `/workspace/report.json` summarizing:
- the control points and traverse setup chain used,
- how you handled instrument/rod heights, zenith angles, and earth curvature/refraction,
- how duplicate observations of the same point ID were resolved.

The workspace is offline. Standard Python 3 is installed.
