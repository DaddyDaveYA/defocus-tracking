# Lab blind test, 2026-10-26

10 Mono8 frames of one new sphere (high contrast, darkness 0.73–0.88), predicted blind with the
all-sphere models from `experiments.train_final`, then scored against the z readings.
Raw frames: `data/raw/test_2026-10-26/` (gitignored). Per-model predictions + truth: `scored.csv`. Plot: `lab_test.png`.

| | MAE | RMSE | bias | sign right (\|true\| > 15) |
|---|---|---|---|---|
| signed ensemble | 24.4 | 29.4 | −13.6 | 7/8 (miss: test4 at +18, ~14 from measured focus) |
| \|z\| ensemble (vs \|true\|) | 19.4 | 22.9 | −16.9 | – |
| after 2-param linear recalibration, leave-one-out | 8–9 | 9.5–11 | ~0 | – |

- Ranking is near perfect (r = 0.994); the error is almost all a **scale** problem: pred ≈ 0.70 × true (signed).
- Model-free check: edge-width blur grows at 0.120 px/unit for this sphere vs 0.137–0.184 for the 9 training
  spheres (0.76× the mean, lower than every one). The images themselves blur slower per z unit, so this is
  upstream of the model (readout units, medium, or condenser NA), not a training problem.
- The blur curve minimum is at reading +4, so the by-eye zero was good.
- Training spheres also vary in blur rate (Sphere7 lowest, Sphere_4/5/6 highest), matching the per-session slope
  differences in REPORT.md. Low-contrast sessions (likely more open condenser) blur fastest, which hints that
  condenser aperture sets the blur-per-z scale.
