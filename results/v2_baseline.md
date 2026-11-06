# Baseline on dataset v2 (2026-11-06)

Hand-crafted features (radial profile + sharpness, `raw` set), same models/settings as experiments.baseline.
MAE in z units. "S8 unseen" = leave-one-session-out fold where Sphere_8 is held out, i.e. trained on
the 9 v1 spheres only and tested on a brand-new day.

| target | model | scheme | v1 data (REPORT.md) | v2, all spheres | v2, v1 spheres only | S8 spheres |
|---|---|---|---|---|---|---|
| \|z\| | hgb | LOSO | 7.6 | **5.5** | 7.1 | 3.7 |
| \|z\| | hgb | session-out | 10.5 | **8.3** | 7.4 | 9.3 (unseen day) |
| signed | rf | LOSO | 65.2 | 59.6 | 60.7 | 58.3 |
| signed | rf | session-out | 68.2 | 66.4 | 63.0 | 70.4 (unseen day), 36% sign flips |

- |z| transfers to a new session: trained only on v1, Sphere_8 comes out at ~9 MAE.
- Adding Sphere_8 also helps the old spheres a bit (session-out |z| 10.5 -> 7.4).
- The sign is still the problem (≈1/3 of frames beyond |z|>30 land on the wrong side on the new day).
