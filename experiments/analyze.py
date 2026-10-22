"""Where are the errors? Compares the best baseline and the CNN on the LOSO split,
plus a learning curve over number of training spheres (baseline only; cheap).

Run after experiments.baseline and experiments.cnn:  python -m experiments.analyze
Writes results/analysis/*.png and results/analysis/breakdown.json
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from defocus import data, evaluate, features
from experiments.baseline import make_model

RES = data.ROOT / "results"
OUT = RES / "analysis"


def best_baseline(scheme="loso"):
    comp = json.load(open(RES / "baseline" / "comparison.json"))[scheme]
    key = min(comp, key=lambda k: comp[k]["overall"]["mae"])
    return key, pd.read_csv(RES / "baseline" / scheme / key / "preds.csv")


def breakdown(df):
    d = evaluate.add_bins(df)
    d["abs_err"] = d["err"].abs()
    t = d.pivot_table(index=["contrast", "zone"], columns="side", values="abs_err",
                      aggfunc=["mean", "count"], observed=True)
    flips = (d.assign(flip=np.sign(d.pred) != np.sign(d.z_rel))
             .query("zone != 'near(<=30)'").groupby(["contrast", "side"])["flip"].mean())
    bias = d.groupby(["sphere"])["err"].mean()   # signed: >0 means predicts too high
    return t, flips, bias


def plot_errors(models, path):
    fig, axes = plt.subplots(1, len(models), figsize=(6.5 * len(models), 4.2), sharey=True)
    for ax, (name, df) in zip(np.atleast_1d(axes), models.items()):
        for c, col in [("high", "tab:blue"), ("low", "tab:orange")]:
            g = df[df.contrast == c]
            ax.scatter(g.z_rel, g.pred - g.z_rel, s=10, alpha=0.6, color=col, label=f"{c} contrast")
        # rolling median of |err|
        s = df.sort_values("z_rel")
        med = (s.pred - s.z_rel).abs().rolling(25, center=True, min_periods=8).median()
        ax.plot(s.z_rel, med, "k-", lw=1.5, label="rolling median |err|")
        ax.axhline(0, color="0.5", lw=0.7)
        ax.axvspan(-evaluate.NEAR, evaluate.NEAR, color="0.9", zorder=0)
        ax.set_title(name)
        ax.set_xlabel("true z_rel")
        ax.grid(alpha=0.3)
    np.atleast_1d(axes)[0].set_ylabel("pred - true")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def learning_curve(fset, model_name, reps=8, seed=0):
    """For each held-out sphere, train on k random other spheres, k = 2..8."""
    rng = np.random.default_rng(seed)
    df, imgs = data.load()
    X, _ = features.build_feature_table(imgs)[fset]
    spheres = sorted(df.sphere.unique())
    is_low = df.groupby("sphere").contrast.first().eq("low")
    rows = []
    for held in spheres:
        te = np.flatnonzero(df.sphere == held)
        others = [s for s in spheres if s != held]
        for k in range(2, len(others) + 1):
            for r in range(reps if k < len(others) else 1):
                pick = rng.choice(others, k, replace=False)
                tr = np.flatnonzero(df.sphere.isin(pick))
                m = make_model(model_name)
                if model_name == "ridge":
                    m.fit(X[tr], df.z_rel.values[tr], groups=df.sphere.values[tr])
                else:
                    m.fit(X[tr], df.z_rel.values[tr])
                err = m.predict(X[te]) - df.z_rel.values[te]
                rows.append(dict(held=held, k=k, rep=r, mae=np.abs(err).mean(),
                                 n_low=int(is_low[pick].sum())))
    return pd.DataFrame(rows)


def abs_target_baseline(feats, df, scheme="loso"):
    """Same features/models, but regress |z_rel|. Tells us how much of the error is
    just the above/below-focus ambiguity."""
    from defocus import splits
    from experiments.baseline import run_cv
    d = df.assign(z_rel=df.z_rel.abs())
    folds = splits.SCHEMES[scheme](d)
    out = {}
    for fset in ["raw", "norm"]:
        for mname in ["ridge", "rf", "hgb"]:
            pred = run_cv(feats[fset][0], d, folds, mname)
            r = d.assign(pred=pred)
            out[f"{mname}__{fset}"] = {"overall": evaluate.metrics(pred - d.z_rel),
                                       "by_contrast": {c: evaluate.metrics(g.pred - g.z_rel)
                                                       for c, g in r.groupby("contrast")}}
    return out


def sign_cue_plot(path, zs=(40, 80, 140)):
    """For each sphere: normalised radial profile at +z minus the one at -z.
    A usable sign cue would look the same for every sphere."""
    f = pd.read_csv(RES / "baseline" / "features.csv")
    pcols = [c for c in f.columns if c.startswith("pn")]
    r = np.array([int(c[2:]) for c in pcols])
    fig, axes = plt.subplots(1, len(zs), figsize=(5 * len(zs), 3.8), sharey=True)
    cmap = plt.get_cmap("tab10")
    for ax, z in zip(axes, zs):
        for i, (s, g) in enumerate(f.groupby("sphere")):
            gp, gm = g.iloc[(g.z_rel - z).abs().argmin()], g.iloc[(g.z_rel + z).abs().argmin()]
            if abs(gp.z_rel - z) > 10 or abs(gm.z_rel + z) > 10:
                continue
            ls = "--" if g.contrast.iloc[0] == "low" else "-"
            ax.plot(r, gp[pcols].values.astype(float) - gm[pcols].values.astype(float), ls, color=cmap(i), label=s)
        ax.axhline(0, color="k", lw=0.6)
        ax.axvline(78, color="0.6", lw=0.6, ls=":")
        ax.set_title(f"profile(+{z}) - profile(-{z})")
        ax.set_xlabel("radius (px)  [dotted = sphere edge]")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("difference (fraction of depth)")
    axes[-1].legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    bkey, base = best_baseline()
    models = {f"baseline ({bkey})": base}
    cnn_path = RES / "cnn" / "loso" / "preds.csv"
    if cnn_path.exists():
        models["CNN"] = pd.read_csv(cnn_path)

    for name, df in models.items():
        t, flips, bias = breakdown(df)
        print(f"\n=== {name} [loso] ===")
        print("mean |err| by contrast x zone x side:\n", t.round(1).to_string())
        print("sign-flip rate (|z|>30):\n", flips.round(2).to_string())
        print("signed bias per sphere:\n", bias.round(1).to_string())
        out[name] = {"abs_err_table": {str(k): {str(kk): vv for kk, vv in v.items()}
                                       for k, v in t.round(2).to_dict().items()},
                     "sign_flip": {str(k): v for k, v in flips.round(3).to_dict().items()},
                     "bias": bias.round(2).to_dict()}
    plot_errors(models, OUT / "error_vs_z.png")

    sign_cue_plot(OUT / "sign_cue.png")

    df, imgs = data.load()
    feats = features.build_feature_table(imgs)
    ab = abs_target_baseline(feats, df)
    print("\n|z| target (LOSO):")
    for k, v in ab.items():
        print(f"  {k:<12} MAE {v['overall']['mae']:5.1f}  RMSE {v['overall']['rmse']:5.1f}  "
              + "  ".join(f"{c} {m['mae']:.1f}" for c, m in v["by_contrast"].items()))
    out["abs_target_baseline"] = ab
    cnn_abs = RES / "cnn" / "loso_abs" / "summary.json"
    if cnn_abs.exists():
        out["abs_target_cnn"] = json.load(open(cnn_abs))
        o = out["abs_target_cnn"]
        print(f"  CNN          MAE {o['overall']['mae']:5.1f}  RMSE {o['overall']['rmse']:5.1f}  "
              + "  ".join(f"{c} {m['mae']:.1f}" for c, m in o["by_contrast"].items()))

    fset = bkey.split("__")[1]
    mname = bkey.split("__")[0]
    lc = learning_curve(fset, mname)
    lc.to_csv(OUT / "learning_curve.csv", index=False)
    g = lc.groupby("k").mae.agg(["mean", "median", "std"])
    print("\nlearning curve (MAE on held-out sphere vs # training spheres):\n", g.round(1).to_string())
    out["learning_curve"] = g.round(2).to_dict()
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    ax.errorbar(g.index, g["mean"], yerr=g["std"], fmt="o-", capsize=3, label="mean ± sd")
    ax.plot(g.index, g["median"], "s--", label="median")
    ax.set_xlabel("# training spheres")
    ax.set_ylabel("held-out MAE (z units)")
    ax.set_title(f"Learning curve: {bkey}")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "learning_curve.png", dpi=110)
    plt.close(fig)

    with open(OUT / "breakdown.json", "w") as f:
        json.dump(out, f, indent=2, default=str)


if __name__ == "__main__":
    main()
