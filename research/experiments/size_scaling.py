"""Does the size formula work?   z(D) = s * z_100(image shrunk by s),   s = D / 100 µm

(predict.py --diameter uses this formula; see its docstring for the reasoning.)

We have no real 50-150 µm spheres yet, so test spheres of other sizes are synthesized from each
held-out sphere's in-focus frame: resize it by s (a bigger or smaller sharp sphere), then blur it by
that sphere's own measured blur rate x |z| (defocus.simulate). The blur radius in px does NOT scale
with sphere size; that is the physics the formula has to undo.

Model: |z| CNN trained on the real 100 µm sweeps of the other sessions (leave-one-session-out),
so every test sphere is unseen. Each synthetic image is scored two ways:
    formula: shrink by s -> model -> multiply by s
    naive:   run the 100 µm model on it as is (what happens without the formula)

Caveat: under the blur model the formula is exact apart from pixel resampling, so this checks the
code, pixel/resolution effects and the model on simulated images. Diffraction, and materials that
look different, only show up with a real sweep of another size.

Run from repo root:
    ../.venv/Scripts/python -u -m experiments.size_scaling            # 2 seeds, ~12 min on the 3050 Ti
Writes results/size_scaling/{preds.csv,summary.csv,pred_vs_true.png}.
"""
import argparse
import sys
import time

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from defocus import cnn, data, simulate, splits  # noqa: E402

from legacy_predict import SIZE, normalize_size  # noqa: E402

OUT = data.ROOT / "results" / "size_scaling"
DIAMETERS = (50, 75, 100, 125, 150)          # µm; reference is 100
Z_STEP = 10
Z_MAX_REF = 200                              # training range at 100 µm; scales with s
SIM = simulate.SimConfig()


def resize_sphere(base_f, s):
    """Float SIZE crop (background 0) -> same-size crop with the sphere s times larger."""
    n = int(round(SIZE * s))
    big = cv2.resize(base_f, (n, n), interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    if n >= SIZE:
        a = (n - SIZE) // 2
        return big[a:a + SIZE, a:a + SIZE]
    out = np.zeros((SIZE, SIZE), np.float32)
    a = (SIZE - n) // 2
    out[a:a + n, a:a + n] = big
    return out


def synth_sphere(base_img, base_abs_z, rate, D):
    """Synthetic |z| sweep of a D µm sphere. Returns (|z| array, uint8 crops)."""
    s = D / data.DEFAULT_DIAMETER_UM
    sharp = resize_sphere(simulate.to_float(base_img), s)
    zs = np.arange(0, Z_MAX_REF * s + 1e-6, Z_STEP)     # the formula's range: what the model learned, x s
    crops = [simulate.to_uint8(simulate.blur(sharp, rate * max(z - base_abs_z, 0.0), SIM)) for z in zs]
    return zs.astype(float), np.stack(crops)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--epochs", type=int, default=cnn.Config.epochs)
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config(epochs=args.epochs)
    df, imgs = data.load()
    signed = data.load_labels()
    rates = simulate.fit_blur_rate(signed, imgs, SIM)
    rate_of = dict(zip(rates.sphere, rates.blur_rate))
    y = df.z_rel.abs().values.astype(np.float32)
    X = cnn.prepare(imgs, cfg, dev)
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    t0 = time.time()
    for held, tr, te in splits.losesso(df):
        models = [cnn.train(X[torch.as_tensor(tr, device=dev)], y[tr], cfg, seed=k, device=dev)
                  for k in range(args.seeds)]

        def run(crops):
            Xt = cnn.prepare(crops, cfg, dev)
            return np.mean([cnn.predict(m, Xt, cfg) for m in models], 0)

        for name in signed.iloc[te].sphere.unique():
            pos = np.flatnonzero(signed.sphere.values == name)
            b = simulate.pick_base(signed.iloc[pos], SIM)
            if b is None or name not in rate_of:
                continue
            base_abs_z = abs(signed.z_rel.values[pos[b]])
            for D in DIAMETERS:
                s = D / data.DEFAULT_DIAMETER_UM
                zs, crops = synth_sphere(imgs[pos[b]], base_abs_z, rate_of[name], D)
                formula = s * run(np.stack([normalize_size(c, s) for c in crops]))
                naive = run(crops)
                for z, pf, pn in zip(zs, formula, naive):
                    rows.append(dict(session=held, sphere=name, contrast=signed.contrast.values[pos[0]],
                                     diameter_um=D, z_true=z, formula=pf, naive=pn))
        print(f"held {held:<9} done ({time.time() - t0:.0f}s)", flush=True)

    res = pd.DataFrame(rows)
    res.to_csv(OUT / "preds.csv", index=False)
    summ = []
    for (D, grp), g in [((D, "all"), g) for D, g in res.groupby("diameter_um")] + \
                       [((D, c), g) for (D, c), g in res.groupby(["diameter_um", "contrast"])]:
        r = dict(diameter_um=D, group=grp, n=len(g), z_max=g.z_true.max())
        for m in ("formula", "naive"):
            e = g[m] - g.z_true
            r[f"{m}_MAE"] = np.abs(e).mean()
            r[f"{m}_bias"] = e.mean()
            r[f"{m}_slope"] = np.polyfit(g.z_true, g[m], 1)[0]
        summ.append(r)
    summ = pd.DataFrame(summ).sort_values(["group", "diameter_um"])
    summ.round(2).to_csv(OUT / "summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(summ.round(2).to_string(index=False))

    fig, axs = plt.subplots(1, len(DIAMETERS), figsize=(4 * len(DIAMETERS), 4), sharey=False)
    for ax, D in zip(axs, DIAMETERS):
        g = res[res.diameter_um == D]
        for name, gs in g.groupby("sphere"):
            ax.plot(gs.z_true, gs.formula, ".-", ms=3, lw=0.6, alpha=0.7)
        ax.plot(g.z_true, g.naive, "x", color="0.6", ms=3, label="no formula")
        lim = g.z_true.max() * 1.15
        ax.plot([0, lim], [0, lim], "k--", lw=0.8)
        ax.set(title=f"{D} µm  (formula MAE {np.abs(g.formula - g.z_true).mean():.1f})",
               xlabel="true |z|", ylabel="predicted |z|", xlim=(0, lim), ylim=(0, lim * 1.3))
        ax.legend(loc="upper left", fontsize=7)
    fig.suptitle("Size formula on synthetic spheres (colored = formula per held-out sphere, grey x = no formula)")
    fig.tight_layout()
    fig.savefig(OUT / "pred_vs_true.png", dpi=110)


if __name__ == "__main__":
    main()
