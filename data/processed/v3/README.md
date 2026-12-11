# 100 µm sphere defocus dataset (v3)

710 crops, 17 spheres from 8 sweeps: the 9 v1 spheres plus all 8 usable spheres from Sphere_8.
Same format and preprocessing as v1: 384x384 8-bit PNG, flat-field corrected (background = 128),
each sphere re-centered per frame. Target is `z_rel` = z_stage - focus_offset.

## What changed from v2
- Added S8G and S8H, the bottom-right pair that v2 left out. They are close (218-226 px between centers)
  but not touching, and stayed in place through the sweep.
- Fixed focus offsets for close pairs. `research/tools/qc.py` let a sphere's centroid slide onto its neighbour, so
  both spheres of a pair reported one focus curve. That gave S8G/S8H +8.2 instead of +3.3/+3.5. S8B/S8C
  move from +4.9 to +5.4/+4.2. Every other offset is unchanged, and all crops carried over from v2 are
  byte-identical.

## Sphere_8 (2026-11-06)
One field, locked SpinView settings (Mono8, exposure/gain/gamma fixed, background ~159), 5-step out to ±60
then 10-step to ±200. High-contrast regime (like Sphere7).

| id | frames | z range | focus offset | notes |
|----|--------|---------|--------------|-------|
| S8A | 53 | ±200, step 5/10 | +6.9 | |
| S8B | 32 | -200..+110, step 10 | +5.4 | close to S8C; frames after S8C moved are dropped |
| S8C | 32 | -200..+110, step 10 | +4.2 | slid ~35 px toward S8B at the +110 -> +120 step |
| S8D | 53 | ±200, step 5/10 | +4.8 | slid ~40 px sideways at the same step; re-centered fine |
| S8E | 53 | ±200, step 5/10 | +2.3 | |
| S8F | 53 | ±200, step 5/10 | +5.1 | |
| S8G | 53 | ±200, step 5/10 | +3.3 | close pair with S8H |
| S8H | 53 | ±200, step 5/10 | +3.5 | close pair with S8G |

Excluded from Sphere_8: the center sphere (1016,993) next to a fiber, and (1332,64) cut off by the top edge.

Capture order was 0..+100, -10..-200, +110..+200, then the 5-step fill-ins. The movement at +110 -> +120 did
not change focus: fill-in frames sit within ~1 unit of the earlier sharpness curve for every sphere.

The neighbour is inside the 384 px crop for S8G/S8H but mostly outside the central 256 px the CNN uses.
`features.refine_center` (baseline only) can be pulled toward it.

## Rebuilding
`research/tools/qc.py <root> qc.json [session ...]`, then `research/tools/build_dataset.py <root> qc.json <out> [session ...]`.
KEEP/ZMAX/SKIP_ODD5 in build_dataset.py hold the per-sphere choices above. The zip's folder is `Sphere 8`;
extract it as `Sphere_8`. v1 spheres are copied from v1 rather than rebuilt.
