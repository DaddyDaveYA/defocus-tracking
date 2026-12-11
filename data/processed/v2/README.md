# 100 µm sphere defocus dataset (v2)

604 crops, 15 spheres from 8 sweeps (7 sessions in v1 + Sphere_8). Same format and preprocessing as v1:
384x384 8-bit PNG, flat-field corrected (background = 128), each sphere re-centered per frame.
Target is `z_rel` = z_stage - focus_offset.

## What's new vs v1
Sphere_8 (2026-11-06): one field, locked SpinView settings (Mono8, exposure/gain/gamma fixed,
background ~159), 5-step out to ±60 then 10-step to ±200. High-contrast regime (like Sphere7).

| id | frames | z range | focus offset | notes |
|----|--------|---------|--------------|-------|
| S8A | 53 | ±200, step 5/10 | +7 | |
| S8B | 32 | -200..+110, step 10 | +5 | pair with S8C, see below |
| S8C | 32 | -200..+110, step 10 | +5 | pair with S8B |
| S8D | 53 | ±200, step 5/10 | +5 | slid ~40 px sideways at +150 (in-plane, re-centered fine) |
| S8E | 53 | ±200, step 5/10 | +2 | |
| S8F | 53 | ±200, step 5/10 | +5 | |

Excluded from Sphere_8: the center sphere next to a fiber, the bottom-right pair (nearly touching),
and one sphere on the top edge.

S8B/S8C: these are magnetic spheres. S8C slid ~35 px toward S8B between the +110 and +120 frames
and stayed there. Only frames shot before that are kept (10-step sweep up to +110; the 5-step
fill-ins were shot later). With the pair that close, the baseline's radial-profile centering gets
dragged toward the neighbour and |z| errors jump to ~55.

v1 spheres S1A-S7B are byte-identical to data/processed/v1.

## Rebuilding
research/tools/qc.py <root> qc.json; research/tools/build_dataset.py <root> qc.json <out>. KEEP/ZMAX/SKIP_ODD5 in
build_dataset.py hold the per-sphere choices above.
