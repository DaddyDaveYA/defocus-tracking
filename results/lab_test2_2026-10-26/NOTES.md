# Lab blind test 2, 2026-10-26 (16:26–16:35)

10 Mono8 frames, one sphere (high contrast, darkness 0.83–0.89), all-sphere models from `experiments.train_final`.
Raw frames: `data/raw/test2_2026-10-26/` (gitignored). Per-model predictions + truth: `scored.csv`. Plot: `lab_test2.png`
(compares with test 1).

| | MAE | RMSE | sign right (\|true\| > 15) |
|---|---|---|---|
| signed ensemble | 128.3 | 155.2 | **2/9** (minus side mirrored to plus) |
| \|z\| ensemble (vs \|true\|) | 17.6 | 19.5 | – |
| \|z\| after 2-param recalibration, leave-one-out | **5.2** | 6.1 | – |

- **Signed models failed:** every minus-side frame (−25 to −145) was predicted as plus with about the right magnitude, a mirror
  image like S5 in cross-validation. Plus-side frames were pulled toward zero or negative.
- **Why:** the center-brightness sign cue changed between tests. In test 1 the sphere center was much brighter on the minus
  side (−0.24 at −85) than at focus (−0.41); in test 2 the minus side is as dark as focus (−0.62 to −0.67). The plus side
  darkens with distance in both, so the reading convention is consistent with training. The minus-side "lens spot"
  disappeared, which points to an illumination change between tests (raw frame brightness also rose from 162 to 173).
- **|z| models held up:** r = 0.996, slope 0.86 (test 1: 0.74 on the same basis), MAE 5 after a per-session linear recalibration.
- Model-free blur rate 0.132 px/unit (test 1: 0.120; training 0.137–0.184). Size-normalized 1.66 vs 1.62, so essentially
  unchanged. Blur-curve minimum at reading −2.7.
- Diagonal background streaks unchanged (0.87–1.05, same orientation, sphere at a different position): fixed in the optics.
