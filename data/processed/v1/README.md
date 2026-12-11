# 100 µm sphere defocus dataset (v1)

328 crops, 9 spheres from 7 sweeps. 384x384 px, 8-bit PNG, grayscale.

## Labels (labels.csv)
- `z_stage`: z from the filename (what you dialed in)
- `focus_offset`: where this sphere is actually sharpest, measured from its sharpness curve
- `z_rel` = z_stage - focus_offset  -> **use this as the training target**
- `cx, cy`: sphere center in the original full frame
- `session`, `source`: which sweep and file it came from

## Preprocessing
- Bayer-raw sweeps (Sphere_1/2/3/7) were converted to grayscale; Sphere_4/5/6 were already Mono8
- Each frame was flat-field corrected (divided by its smooth background), saved so background = 128
- Each sphere was re-centered in every frame

## Spheres
| id | sweep | frames | z range | focus offset |
|----|-------|--------|---------|--------------|
| S1A | Sphere_1 | 29 | ±210, step 15 | +4 |
| S1B | Sphere_1 | 29 | ±210, step 15 | +25 |
| S2 | Sphere_2 | 29 | ±210, step 15 | +8 |
| S3 | Sphere_3 | 24 | -210..+135, step 15 | -11 |
| S4 | Sphere_4 | 27 | ±195, step 15 | -4 |
| S5 | Sphere_5 | 51 | ±200, step 5/10 | -11 |
| S6 | Sphere_6 | 37 | -200..+60, step 5/10 | -1 |
| S7A | Sphere7 | 51 | ±200, step 5/10 | -3 |
| S7B | Sphere7 | 51 | ±200, step 5/10 | -2 |

Excluded: spheres touching the frame edge or touching each other.

## Train/test split
Split by sphere (e.g. leave-one-sphere-out), never randomly by frame.

## Rebuilding
research/tools/qc.py <root> qc.json   -> detects spheres, measures focus curves
research/tools/build_dataset.py <root> qc.json <out>   -> crops + labels
(set the KEEP dict in build_dataset.py for new sweeps)
