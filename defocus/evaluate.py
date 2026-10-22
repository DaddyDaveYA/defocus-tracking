"""Metrics + plots shared by every experiment. All errors are in z units
(focus-knob units, believed to be µm)."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

NEAR = 30   # |z_rel| <= NEAR counts as "near focus"


def metrics(err):
    err = np.asarray(err, float)
    return {"n": int(err.size), "mae": float(np.abs(err).mean()),
            "rmse": float(np.sqrt((err ** 2).mean())), "median_ae": float(np.median(np.abs(err)))}


def sign_flip_rate(true, pred, min_abs=NEAR):
    """Fraction of frames with |true| > min_abs predicted on the wrong side of focus."""
    m = np.abs(true) > min_abs
    return float((np.sign(true[m]) != np.sign(pred[m])).mean()) if m.any() else float("nan")


def add_bins(df):
    d = df.copy()
    d["err"] = d["pred"] - d["z_rel"]
    d["side"] = np.where(d["z_rel"] < 0, "minus", "plus")
    d["zone"] = pd.cut(d["z_rel"].abs(), [-1, NEAR, 100, 1e9], labels=["near(<=30)", "mid(30-100)", "far(>100)"])
    return d


def summarize(df):
    """df needs columns z_rel, pred, sphere, session, contrast. Returns nested dict."""
    d = add_bins(df)
    out = {"overall": metrics(d["err"]),
           "sign_flip_rate(|z|>30)": sign_flip_rate(d["z_rel"].values, d["pred"].values),
           "abs_z_mae": float(np.abs(d["pred"].abs() - d["z_rel"].abs()).mean())}
    for col in ["sphere", "contrast", "side", "zone"]:
        out[f"by_{col}"] = {str(k): metrics(g["err"]) for k, g in d.groupby(col, observed=True)}
    out["per_sphere_sign_flip"] = {s: sign_flip_rate(g["z_rel"].values, g["pred"].values)
                                   for s, g in d.groupby("sphere")}
    return out


def save_summary(summary, path):
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)


def plot_pred_vs_true(df, path, title=""):
    """One panel per held-out sphere: predicted vs true z_rel."""
    spheres = sorted(df["sphere"].unique())
    nc = 3
    nr = int(np.ceil(len(spheres) / nc))
    fig, axes = plt.subplots(nr, nc, figsize=(4 * nc, 3.8 * nr), sharex=True, sharey=True)
    lim = 250
    for ax, s in zip(axes.flat, spheres):
        g = df[df["sphere"] == s].sort_values("z_rel")
        m = metrics(g["pred"] - g["z_rel"])
        col = "tab:orange" if g["contrast"].iloc[0] == "low" else "tab:blue"
        ax.plot([-lim, lim], [-lim, lim], "k--", lw=0.8)
        ax.axhline(0, color="0.8", lw=0.6)
        ax.axvline(0, color="0.8", lw=0.6)
        ax.plot(g["z_rel"], g["pred"], "o-", ms=3.5, lw=0.8, color=col)
        ax.set_title(f"{s} ({g['contrast'].iloc[0]})  MAE {m['mae']:.1f}  RMSE {m['rmse']:.1f}", fontsize=9)
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.grid(alpha=0.3)
    for ax in axes.flat[len(spheres):]:
        ax.axis("off")
    for ax in axes[-1]:
        ax.set_xlabel("true z_rel")
    for ax in axes[:, 0]:
        ax.set_ylabel("predicted z_rel")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def table(summary_by_model, key="overall"):
    """Small text table of overall metrics for several models."""
    rows = []
    for name, s in summary_by_model.items():
        m = s[key]
        rows.append(f"{name:<34} MAE {m['mae']:6.1f}  RMSE {m['rmse']:6.1f}  "
                    f"signflip {s['sign_flip_rate(|z|>30)']:.2f}  |z|-MAE {s['abs_z_mae']:5.1f}")
    return "\n".join(rows)
