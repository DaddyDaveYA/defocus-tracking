"""Two shareable summary figures from saved results (no retraining).

Run from repo root:  python -m experiments.summary_figures
Writes results/summary/distance_accuracy.png and results/summary/direction_accuracy.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from defocus import data, evaluate

RES = data.ROOT / "results"
OUT = RES / "summary"
BLUE, ORANGE = "#2a78d6", "#eb6834"          # validated categorical slots 1-2
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
TESTS = [("lab_test_2026-10-26", "blind test 1", BLUE, "o"),
         ("lab_test2_2026-10-26", "blind test 2", ORANGE, "^")]

plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white"})


def style(ax, lim, signed=False):
    lo = -lim if signed else 0
    ax.plot([lo, lim], [lo, lim], "--", color=INK2, lw=1, zorder=1, label="perfect prediction")
    ax.set_xlim(lo, lim)
    ax.set_ylim(lo, lim)
    ax.set_aspect("equal")
    ax.grid(color=GRID, lw=0.8, zorder=0)
    ax.tick_params(length=0)


def note(ax, text):
    ax.text(0.03, 0.97, text, transform=ax.transAxes, va="top", fontsize=9, color=INK,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GRID))


def loo_calibrated_mae(pred, true):
    e = []
    for i in range(len(true)):
        j = np.arange(len(true)) != i
        a, b = np.polyfit(pred[j], true[j], 1)
        e.append(a * pred[i] + b - true[i])
    return np.abs(e).mean()


def distance_figure():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.2))
    cv = pd.read_csv(RES / "cnn" / "loso_abs" / "preds.csv")
    for c, col, mk, lab in [("high", BLUE, "o", "high-contrast spheres"), ("low", ORANGE, "^", "low-contrast spheres")]:
        g = cv[cv.contrast == c]
        a.scatter(g.z_rel, g.pred, s=22, color=col, marker=mk, edgecolor="white", lw=0.6, zorder=3, label=lab)
    style(a, 240)
    m = evaluate.metrics(cv.pred - cv.z_rel)
    note(a, f"Each sphere predicted by a model\ntrained on the other 8\nMAE {m['mae']:.1f}   RMSE {m['rmse']:.1f}   (n = {m['n']})")
    a.set(title="Cross-validation: 9 held-out spheres", xlabel="true distance from focus (z units)",
          ylabel="predicted distance from focus")
    a.legend(loc="lower right", fontsize=8.5, frameon=False)

    lines = []
    for folder, lab, col, mk in TESTS:
        d = pd.read_csv(RES / folder / "scored.csv")
        x, y = d.true.abs().values, d.abs_mean.values
        r = np.corrcoef(x, y)[0, 1]
        k, c0 = np.polyfit(x, y, 1)
        b.scatter(x, y, s=40, color=col, marker=mk, edgecolor="white", lw=0.6, zorder=3, label=f"{lab} (r = {r:.3f})")
        xs = np.array([0, 200])
        b.plot(xs, k * xs + c0, color=col, lw=1.5, zorder=2)
        lines.append(f"{lab}: raw MAE {np.abs(y - x).mean():.0f}, calibrated {loo_calibrated_mae(y, x):.0f}")
    style(b, 200)
    note(b, "New spheres, true positions hidden until\nafter prediction. Solid lines = fit: the\nscale reads ~15–25% short, so each session\n"
            "needs a quick calibration.\n" + "\n".join(lines))
    b.set(title="Blind lab tests on new spheres", xlabel="true distance from focus (z units)",
          ylabel="predicted distance from focus")
    b.legend(loc="lower right", fontsize=8.5, frameon=False)
    fig.suptitle("Distance from focus: predicted vs. true (CNN, 3-model average)", fontsize=12.5, color=INK, x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(OUT / "distance_accuracy.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def direction_figure():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.8))
    cv = pd.read_csv(RES / "cnn" / "loso" / "preds.csv")
    for c, col, mk, lab in [("high", BLUE, "o", "high-contrast spheres"), ("low", ORANGE, "^", "low-contrast spheres")]:
        g = cv[cv.contrast == c]
        flips = evaluate.sign_flip_rate(g.z_rel.values, g.pred.values)
        a.scatter(g.z_rel, g.pred, s=22, color=col, marker=mk, edgecolor="white", lw=0.6, zorder=3,
                  label=f"{lab}: wrong side {flips:.0%}")
    style(a, 240, signed=True)
    a.set(title="Cross-validation: 9 held-out spheres", xlabel="true z (minus side < 0 < plus side of focus)",
          ylabel="predicted z")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1, fontsize=8.5, frameon=False)

    for folder, lab, col, mk in TESTS:
        d = pd.read_csv(RES / folder / "scored.csv")
        k = d.true.abs() > 15
        right = (np.sign(d.signed_mean[k]) == np.sign(d.true[k])).sum()
        b.scatter(d.true, d.signed_mean, s=40, color=col, marker=mk, edgecolor="white", lw=0.6, zorder=3,
                  label=f"{lab}: right side {right}/{k.sum()}")
    style(b, 200, signed=True)
    note(b, "Test 2 is mirrored: the brightness cue the\nmodel uses for the side of focus changed\nwith the illumination between tests.")
    b.set(title="Blind lab tests on new spheres", xlabel="true z (minus side < 0 < plus side of focus)", ylabel="predicted z")
    b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1, fontsize=8.5, frameon=False)
    fig.suptitle("Which side of focus: signed z, predicted vs. true (CNN, 3-model average)", fontsize=12.5, color=INK,
                 x=0.02, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(OUT / "direction_accuracy.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    distance_figure()
    direction_figure()
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
