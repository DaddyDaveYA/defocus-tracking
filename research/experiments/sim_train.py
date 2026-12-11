"""Train on simulated sweeps, test on real ones: can one in-focus photo per sphere replace a sweep?

For each fold, every training sphere contributes only its in-focus frame. Its whole |z| sweep is
synthesized by disk blur (defocus.simulate), with the blur rate taken as the median of the training
spheres' fitted rates. The held-out sphere's real sweep is the test set, exactly as in
experiments.cnn, so the numbers compare directly with results/cnn/<scheme>_abs_v3.

Run from repo root:
    ../.venv/Scripts/python -u -m experiments.sim_train                 # losesso, 3 seeds, CNN + matcher
    ../.venv/Scripts/python -u -m experiments.sim_train --schemes loso --seeds 1 --methods matcher

Writes results/sim/<scheme>/<method>/{preds.csv,summary.json,pred_vs_true.png},
results/sim/blur_rates.csv and results/sim/comparison.csv.
Change the simulation in SIM below (or defocus.simulate.SimConfig); change the CNN in defocus.cnn.Config.
"""
import argparse
import time

import numpy as np
import pandas as pd
import torch

from defocus import cnn, data, evaluate, simulate, splits
from defocus.calib import CalibConfig, CalibrationBank

OUT = data.ROOT / "results" / "sim"
SIM = simulate.SimConfig()                       # edit here: kernel, z_grid, base_max_abs_z, ...
REAL_CNN = {"loso": "loso_abs_v3", "losesso": "losesso_abs_v3"}   # real-data |z| CNN, for comparison


def score_rows(res, scheme, method):
    rows = []
    for group, g in [("all", res), ("high contrast", res[res.contrast == "high"]),
                     ("low contrast", res[res.contrast == "low"])]:
        e = g.pred - g.z_rel
        rows.append(dict(scheme=scheme, method=method, group=group, n=len(g), MAE=np.abs(e).mean(),
                         RMSE=np.sqrt((e ** 2).mean()), bias=e.mean(),
                         MAE_near_30=np.abs(e[g.z_rel <= 30]).mean(), MAE_far_100=np.abs(e[g.z_rel > 100]).mean()))
    return rows


def save(res, scheme, method, extra=None):
    d = OUT / scheme / method
    d.mkdir(parents=True, exist_ok=True)
    res.to_csv(d / "preds.csv", index=False)
    s = evaluate.summarize(res)
    s.update(extra or {})
    evaluate.save_summary(s, d / "summary.json")
    evaluate.plot_pred_vs_true(res, d / "pred_vs_true.png", f"{method}, trained on simulated sweeps  [{scheme}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schemes", nargs="+", default=["losesso"], choices=list(splits.SCHEMES))
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=cnn.Config.epochs)
    ap.add_argument("--methods", nargs="+", default=["cnn", "matcher"], choices=["cnn", "matcher"])
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config(epochs=args.epochs)
    df, imgs = data.load()
    df["z_rel"] = df["z_rel"].abs()               # |z| only: the blur model has no sign
    OUT.mkdir(parents=True, exist_ok=True)
    rates = simulate.fit_blur_rate(df.assign(z_rel=data.load_labels().z_rel), imgs, SIM)
    rates.to_csv(OUT / "blur_rates.csv", index=False)
    rate_of = dict(zip(rates.sphere, rates.blur_rate))
    U = cnn.prepare(imgs, cfg, dev)
    print(f"{len(df)} real crops; blur rate per sphere {rates.blur_rate.min():.3f}-{rates.blur_rate.max():.3f}")

    rows = []
    for scheme in args.schemes:
        folds = splits.SCHEMES[scheme](df)
        pred_cnn = np.zeros((args.seeds, len(df)))
        pred_match = np.full(len(df), np.nan)
        t0 = time.time()
        for held, tr, te in folds:
            train_df = data.load_labels().iloc[tr]            # signed z, so the in-focus frame is found
            k = float(np.median([rate_of[s] for s in train_df.sphere.unique() if s in rate_of]))
            sim_df, sim_imgs = simulate.simulate_dataset(train_df.reset_index(drop=True), imgs[tr], SIM, k)
            if "cnn" in args.methods:
                Xs = cnn.prepare(sim_imgs, cfg, dev)
                for s in range(args.seeds):
                    m = cnn.train(Xs, sim_df.z_rel.values.astype(np.float32), cfg, seed=s, device=dev)
                    pred_cnn[s, te] = cnn.predict(m, U[torch.as_tensor(te, device=dev)], cfg)
            if "matcher" in args.methods:
                bank = CalibrationBank(CalibConfig(mode="image", normalize="ncc")).add_dataset(sim_df, sim_imgs)
                pred_match[te] = bank.predict(imgs[te], meta=df.iloc[te]).z.values
            msg = f"[{scheme}] held {held:<9} k={k:.3f} sim {len(sim_df)} imgs"
            if "cnn" in args.methods:
                msg += f"  CNN MAE {np.abs(pred_cnn[:, te].mean(0) - df.z_rel.values[te]).mean():5.1f}"
            if "matcher" in args.methods:
                msg += f"  matcher MAE {np.abs(pred_match[te] - df.z_rel.values[te]).mean():5.1f}"
            print(msg + f"  ({time.time() - t0:.0f}s)")
        if "cnn" in args.methods:
            res = df.assign(pred=pred_cnn.mean(0))
            save(res, scheme, "cnn", {"per_seed_mae": [float(np.abs(p - df.z_rel).mean()) for p in pred_cnn]})
            rows += score_rows(res, scheme, "CNN, simulated sweeps")
        if "matcher" in args.methods:
            res = df.assign(pred=pred_match)
            save(res, scheme, "matcher")
            rows += score_rows(res, scheme, "matcher, simulated stacks")
        real = data.ROOT / "results" / "cnn" / REAL_CNN.get(scheme, "") / "preds.csv"
        if scheme in REAL_CNN and real.exists():
            rows += score_rows(pd.read_csv(real), scheme, "CNN, real sweeps (for comparison)")
    table = pd.DataFrame(rows)
    table.round(2).to_csv(OUT / "comparison.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
