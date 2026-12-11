"""Calibration-stack matching baseline (no training), scored with the same grouped CV as the CNN.

Run from repo root:
    ../.venv/Scripts/python -m experiments.calib_match                      # every variant, loso + losesso
    ../.venv/Scripts/python -m experiments.calib_match --variants image_ncc --schemes losesso

For each fold the held-out sphere(s) are matched against the stacks of the training spheres only.
Writes results/calib/<scheme>/<variant>/{preds.csv,summary.json,pred_vs_true.png} and
results/calib/comparison.csv (one row per scheme x variant x contrast group, plus the CNN if its
results exist).

To try a new idea, add an entry to VARIANTS. Anything in defocus.calib.CalibConfig can be set there.
"""
import argparse
import json
import time

import numpy as np
import pandas as pd

from defocus import data, evaluate, splits
from defocus.calib import CalibConfig, CalibrationBank

OUT = data.ROOT / "results" / "calib"

# name -> CalibConfig overrides. Keep old entries so results stay reproducible; add new ones below.
VARIANTS = {
    "image_ncc": dict(mode="image", normalize="ncc"),
    "image_ncc_samecontrast": dict(mode="image", normalize="ncc", same_contrast=True),
    "radial_ncc": dict(mode="radial", normalize="ncc"),
    "radial_ncc_samecontrast": dict(mode="radial", normalize="ncc", same_contrast=True),
    "image_raw": dict(mode="image", normalize="raw"),
}
DEFAULT_SCHEMES = ["loso", "losesso"]
CNN_DIRS = {"loso": "loso_v3", "losesso": "losesso_v3"}   # results/cnn/<dir>/preds.csv, for the comparison


def run_cv(df, imgs, folds, cfg):
    out = pd.DataFrame(index=df.index, columns=["pred", "score", "sign_agree", "refs", "n_refs"])
    for held, tr, te in folds:
        bank = CalibrationBank(cfg).add_dataset(df.iloc[tr], imgs[tr])
        p = bank.predict(imgs[te], meta=df.iloc[te])
        out.iloc[te] = p[["z", "score", "sign_agree", "refs", "n_refs"]].values
    out["pred"] = out["pred"].astype(float)
    return df.join(out)


def group_rows(res, scheme, variant):
    rows = []
    for group, g in [("all", res), ("high contrast", res[res.contrast == "high"]),
                     ("low contrast", res[res.contrast == "low"])]:
        e = g.pred - g.z_rel
        rows.append(dict(scheme=scheme, method=variant, group=group, n=len(g),
                         MAE=np.abs(e).mean(), RMSE=np.sqrt((e ** 2).mean()),
                         abs_z_MAE=np.abs(g.pred.abs() - g.z_rel.abs()).mean(),
                         wrong_side=evaluate.sign_flip_rate(g.z_rel.values, g.pred.values)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=list(VARIANTS))
    ap.add_argument("--schemes", nargs="+", default=DEFAULT_SCHEMES, choices=list(splits.SCHEMES))
    args = ap.parse_args()

    df, imgs = data.load()
    print(f"{len(df)} crops, {df.sphere.nunique()} spheres, data {data.DATA_DIR.name}")
    rows = []
    for scheme in args.schemes:
        folds = splits.SCHEMES[scheme](df)
        for name in args.variants:
            t0 = time.time()
            cfg = CalibConfig(**VARIANTS[name])
            res = run_cv(df, imgs, folds, cfg)
            d = OUT / scheme / name
            d.mkdir(parents=True, exist_ok=True)
            res.to_csv(d / "preds.csv", index=False)
            summ = evaluate.summarize(res)
            summ["config"] = VARIANTS[name]
            evaluate.save_summary(summ, d / "summary.json")
            evaluate.plot_pred_vs_true(res, d / "pred_vs_true.png", f"calibration matching {name}  [{scheme}]")
            rows += group_rows(res, scheme, name)
            o = summ["overall"]
            print(f"[{scheme}] {name:<26} MAE {o['mae']:6.1f}  RMSE {o['rmse']:6.1f}  "
                  f"wrong side {summ['sign_flip_rate(|z|>30)']:.2f}  |z|-MAE {summ['abs_z_mae']:5.1f}  "
                  f"({time.time() - t0:.0f}s)")
        cnn = data.ROOT / "results" / "cnn" / CNN_DIRS.get(scheme, "") / "preds.csv"
        if scheme in CNN_DIRS and cnn.exists():
            c = pd.read_csv(cnn)
            if len(c) == len(df):
                rows += group_rows(c, scheme, "CNN signed (for comparison)")
    table = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    table.round(3).to_csv(OUT / "comparison.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
