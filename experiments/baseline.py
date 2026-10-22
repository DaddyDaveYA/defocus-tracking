"""Baseline: radial intensity profile + sharpness features -> regression.

Run from repo root:  python -m experiments.baseline
Writes results/baseline/<scheme>/<model>__<features>/{preds.csv,summary.json,pred_vs_true.png}
and results/baseline/comparison.json.
"""
import json
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from defocus import data, evaluate, features, splits

OUT = data.ROOT / "results" / "baseline"
SEED = 0


def make_model(name):
    if name == "ridge":
        # alpha picked by an inner leave-one-sphere-out on the training spheres only
        return GridSearchCV(make_pipeline(StandardScaler(), Ridge()),
                            {"ridge__alpha": np.logspace(-2, 3, 11)},
                            cv=LeaveOneGroupOut(), scoring="neg_mean_absolute_error")
    if name == "rf":
        return RandomForestRegressor(n_estimators=500, min_samples_leaf=2, max_features=0.33,
                                     n_jobs=-1, random_state=SEED)
    if name == "hgb":
        return HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=15,
                                             min_samples_leaf=8, l2_regularization=1.0, random_state=SEED)
    raise ValueError(name)


def run_cv(X, df, folds, model_name):
    pred = np.full(len(df), np.nan)
    for held, tr, te in folds:
        m = make_model(model_name)
        if model_name == "ridge":
            m.fit(X[tr], df["z_rel"].values[tr], groups=df["sphere"].values[tr])
        else:
            m.fit(X[tr], df["z_rel"].values[tr])
        pred[te] = m.predict(X[te])
    return pred


def main():
    t0 = time.time()
    df, imgs = data.load()
    feats = features.build_feature_table(imgs)
    print(f"features for {len(df)} crops in {time.time() - t0:.1f}s")

    # save the feature table for later poking around
    OUT.mkdir(parents=True, exist_ok=True)
    X_all, cols = feats["both"]
    pd.concat([df, pd.DataFrame(X_all, columns=cols)], axis=1).to_csv(OUT / "features.csv", index=False)

    comparison = {}
    for scheme, fn in splits.SCHEMES.items():
        folds = fn(df)
        for fset in ["raw", "norm", "both"]:
            X, _ = feats[fset]
            for model_name in ["ridge", "rf", "hgb"]:
                key = f"{model_name}__{fset}"
                pred = run_cv(X, df, folds, model_name)
                res = df.assign(pred=pred)
                summ = evaluate.summarize(res)
                d = OUT / scheme / key
                d.mkdir(parents=True, exist_ok=True)
                res.to_csv(d / "preds.csv", index=False)
                evaluate.save_summary(summ, d / "summary.json")
                evaluate.plot_pred_vs_true(res, d / "pred_vs_true.png", f"{key}  [{scheme}]")
                comparison.setdefault(scheme, {})[key] = summ
                o = summ["overall"]
                print(f"[{scheme}] {key:<14} MAE {o['mae']:6.1f}  RMSE {o['rmse']:6.1f}  "
                      f"signflip {summ['sign_flip_rate(|z|>30)']:.2f}  |z|-MAE {summ['abs_z_mae']:5.1f}")

    with open(OUT / "comparison.json", "w") as f:
        json.dump(comparison, f, indent=2)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
