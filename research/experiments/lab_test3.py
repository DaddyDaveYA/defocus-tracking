"""Score every algorithm on the 2026-11-06 dense-field test frames against the true readings.

Run from repo root:  python -m experiments.lab_test3
Writes results/lab_test3_2026-11-06/{per_sphere.csv, per_frame.csv, metrics.csv, direction.csv, blur.json}.

Baselines are trained here on all of v3 with the same fixed settings as experiments.baseline. The
readings play no part in training or in choosing settings.
"""
import json
import re

import cv2
import numpy as np
import pandas as pd
import torch
from scipy.optimize import curve_fit

from defocus import cnn, data, features
from experiments.baseline import make_model
from legacy_predict import collect

FRAMES = "data/raw/test3_2026-11-06"
TRUE = {1: 81, 2: 115, 3: 30, 4: -20, 5: -45, 6: 150, 7: -110, 8: -68, 9: -170, 10: 95}
OUT = data.ROOT / "results" / "lab_test3_2026-11-06"
HYBRID = "CNN hybrid (|z| size + signed direction)"
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def load_cnns(folder):
    meta = json.load(open(data.ROOT / folder / "cnn_config.json"))
    c = meta["config"]
    c["contrast"] = tuple(c["contrast"])
    cfg = cnn.Config(**c)
    nets = {}
    for t in meta["targets"]:
        nets[t] = []
        for s in range(meta["seeds"]):
            m = cnn.DefocusNet().to(DEV)
            m.load_state_dict(torch.load(data.ROOT / folder / f"cnn_{t}_s{s}.pt", map_location=DEV))
            nets[t].append(m.eval())
    return cfg, nets


def loo_offset_mae(pred, true):
    """MAE after removing a constant offset fitted on the other frames."""
    return float(np.mean([abs(pred[i] - true[i] - np.delete(pred - true, i).mean()) for i in range(len(true))]))


def loo_linear_mae(pred, true):
    """MAE after a slope + offset correction fitted on the other frames."""
    e = []
    for i in range(len(true)):
        a, b = np.polyfit(np.delete(pred, i), np.delete(true, i), 1)
        e.append(a * pred[i] + b - true[i])
    return float(np.abs(e).mean())


def boot_ci(err, n=10000, seed=0):
    idx = np.random.default_rng(seed).integers(0, len(err), (n, len(err)))
    return np.percentile(np.abs(err)[idx].mean(1), [2.5, 97.5]).tolist()


def score(name, group, signed, s):
    """s: per-sphere frame with columns n, truth and `pred`, truth already |z| for distance models."""
    fr = s.groupby("n").agg(pred=("pred", "median"), truth=("truth", "first"))
    p, t = fr.pred.values, fr.truth.values
    e, es = p - t, s.pred.values - s.truth.values
    k, c = np.polyfit(t, p, 1)
    r = float(np.corrcoef(t, p)[0, 1])
    lo, hi = boot_ci(e)
    return dict(
        algorithm=name, group=group, target="signed z" if signed else "|z|",
        # accuracy
        MAE=np.abs(e).mean(), MAE_lo=lo, MAE_hi=hi, RMSE=np.sqrt((e ** 2).mean()), median_AE=np.median(np.abs(e)),
        max_AE=np.abs(e).max(), bias=e.mean(), MAPE=(np.abs(e) / np.abs(t)).mean() * 100,
        within_5=(np.abs(e) <= 5).mean() * 100, within_10=(np.abs(e) <= 10).mean() * 100,
        within_20=(np.abs(e) <= 20).mean() * 100,
        sphere_MAE=np.abs(es).mean(), sphere_RMSE=np.sqrt((es ** 2).mean()),
        sphere_within_10=(np.abs(es) <= 10).mean() * 100,
        # precision
        error_SD=e.std(ddof=1), between_sphere_SD=s.groupby("n").pred.std().mean(),
        # agreement with truth
        slope=k, intercept=c, r=r, R2=1 - (e ** 2).sum() / ((t - t.mean()) ** 2).sum(),
        offset_corrected_MAE=loo_offset_mae(p, t), linear_corrected_MAE=loo_linear_mae(p, t),
        offset_within_5=np.mean([abs(p[i] - t[i] - np.delete(e, i).mean()) <= 5 for i in range(len(t))]) * 100,
        n_frames=len(fr), n_spheres=len(s))


def direction(name, group, s):
    """Above/below focus treated as a two-class problem, per sphere and per frame."""
    rows = []
    fr = s.groupby("n").agg(pred=("pred", "median"), truth=("truth", "first")).reset_index()
    for level, d in [("sphere", s), ("frame", fr)]:
        yt, yp = d.truth.values > 0, d.pred.values > 0
        tp, tn = (yt & yp).sum(), (~yt & ~yp).sum()
        fp, fn = (~yt & yp).sum(), (yt & ~yp).sum()
        safe = lambda a, b: float(a / b) if b else float("nan")
        pp, rp = safe(tp, tp + fp), safe(tp, tp + fn)
        pm, rm = safe(tn, tn + fn), safe(tn, tn + fp)
        rows.append(dict(algorithm=name, group=group, level=level, n=len(d), accuracy=(tp + tn) / len(d),
                         precision_plus=pp, recall_plus=rp, precision_minus=pm, recall_minus=rm,
                         f1_plus=safe(2 * pp * rp, pp + rp), f1_minus=safe(2 * pm * rm, pm + rm),
                         TP=int(tp), FN=int(fn), FP=int(fp), TN=int(tn)))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = list(collect([FRAMES], 3000))
    infos, crops = zip(*items)
    crops = np.stack(crops)
    base = pd.DataFrame([dict(file=i["file"], sphere=i["sphere"], cx=i["cx"], cy=i["cy"]) for i in infos])
    base["n"] = [int(re.sub(r"\D", "", f)) for f in base.file]
    base["true"] = base.n.map(TRUE).astype(float)

    preds, model_sd = {}, {}   # preds: name -> (group, signed?, values)
    for tag, folder, group in [("CNN", "models/legacy_100um", "CNN, new (17 spheres)"), ("Old CNN", "models/legacy_100um/v1", "CNN, old (9 spheres)")]:
        cfg, nets = load_cnns(folder)
        X = cnn.prepare(crops, cfg, DEV)
        for t, ms in nets.items():
            signed = t == "signed"
            vals = [cnn.predict(m, X, cfg) for m in ms]
            label = "signed" if signed else "|z|"
            if tag == "CNN":
                for s, v in enumerate(vals):
                    preds[f"{tag} {label} model {s + 1}"] = (group, signed, v)
            preds[f"{tag} {label} (3-model avg)"] = (group, signed, np.mean(vals, axis=0))
            if tag == "CNN":
                model_sd[label] = float(np.median(np.std(vals, axis=0, ddof=1)))
            else:
                model_sd[f"old {label}"] = float(np.median(np.std(vals, axis=0, ddof=1)))
    # size from the |z| models, direction from the signed models (neither is fitted to anything new)
    preds[HYBRID] = ("CNN, new (17 spheres)", True,
                     preds["CNN |z| (3-model avg)"][2] * np.sign(preds["CNN signed (3-model avg)"][2]))

    # hand-crafted baselines, trained on all of v3 with the fixed settings
    df, imgs = data.load()
    F_train = features.build_feature_table(imgs)["raw"][0]
    F_test = features.build_feature_table(crops)["raw"][0]
    names = {"ridge": "Ridge", "rf": "Random forest", "hgb": "Gradient boosting"}
    for key, nice in names.items():
        for signed, label in [(True, "signed"), (False, "|z|")]:
            y = df.z_rel.values if signed else np.abs(df.z_rel.values)
            m = make_model(key)
            if key == "ridge":
                m.fit(F_train, y, groups=df.sphere.values)
            else:
                m.fit(F_train, y)
            preds[f"{nice} {label}"] = ("Baseline (hand-crafted features)", signed, m.predict(F_test))

    rows, dirs = [], []
    wide = base.copy()
    for name, (group, signed, v) in preds.items():
        wide[name] = v
        s = base.assign(pred=v, truth=base.true if signed else base.true.abs())
        rows.append(score(name, group, signed, s))
        if signed and name != HYBRID:      # the hybrid's direction is the signed average's
            dirs += direction(name, group, s)
    metrics = pd.DataFrame(rows)
    wide.round(2).to_csv(OUT / "per_sphere.csv", index=False)
    metrics.round(3).to_csv(OUT / "metrics.csv", index=False)
    pd.DataFrame(dirs).round(3).to_csv(OUT / "direction.csv", index=False)
    wide.groupby("n")[list(preds)].median().assign(true=pd.Series(TRUE)).round(2).to_csv(OUT / "per_frame.csv")

    # model-free checks: where is this field actually sharpest, and how fast does blur grow?
    hyp = lambda z, w0, k, z0: np.sqrt(w0 ** 2 + (k * (z - z0)) ** 2)
    w = []
    for c in crops:
        f = (c.astype(np.float32) - 128) / 128
        r_, p_ = features.radial_profile(f, 192.0, 192.0)
        w.append(features.sharpness_features(c, p_, r_)["edge_width"])
    b = base.assign(edge=w)
    fr = b.groupby("n").agg(edge=("edge", "median"), true=("true", "first")).sort_values("true")
    (w0, k, z0), cov = curve_fit(hyp, fr.true.values, fr.edge.values, p0=[4, 0.14, 0])
    blur = dict(w0=float(w0), blur_rate=float(k), focus_at_reading=float(z0), focus_se=float(np.sqrt(cov[2, 2])),
                edge_by_reading={str(int(t)): round(float(v), 2) for t, v in zip(fr.true, fr.edge)},
                model_to_model_sd=model_sd)
    json.dump(blur, open(OUT / "blur.json", "w"), indent=2)

    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(metrics[["algorithm", "target", "MAE", "MAE_lo", "MAE_hi", "RMSE", "bias", "MAPE", "within_10", "error_SD",
                   "between_sphere_SD", "slope", "intercept", "r", "offset_corrected_MAE", "linear_corrected_MAE",
                   "sphere_MAE"]].round(2).to_string(index=False))
    print(pd.DataFrame(dirs)[["algorithm", "level", "n", "accuracy", "precision_plus", "recall_plus", "precision_minus",
                              "recall_minus", "TP", "FN", "FP", "TN"]].round(2).to_string(index=False))
    print(blur)


if __name__ == "__main__":
    main()
