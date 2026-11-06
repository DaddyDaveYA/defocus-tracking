"""PDF scorecard for the 2026-11-06 test frames. Run experiments.lab_test3 first.

Run from repo root:  python -m experiments.lab_test3_report
Writes results/lab_test3_2026-11-06/lab_test3_report.pdf
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from defocus import data

OUT = data.ROOT / "results" / "lab_test3_2026-11-06"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"     # validated categorical slots 1-3
INK, INK2, GRID, SOFT = "#0b0b0b", "#52514e", "#e4e3df", "#f4f3f0"
GROUP_COLOR = {"CNN, new (17 spheres)": BLUE, "CNN, old (9 spheres)": ORANGE, "Baseline (hand-crafted features)": AQUA}
GROUP_MARK = {"CNN, new (17 spheres)": "o", "CNN, old (9 spheres)": "^", "Baseline (hand-crafted features)": "s"}
FRAME = {1: "1", **{n: f"pic{n}" for n in range(2, 11)}}
AVG, ABS_AVG, OLD = "CNN signed (3-model avg)", "CNN |z| (3-model avg)", "Old CNN signed (3-model avg)"
HYBRID = "CNN hybrid (|z| size + signed direction)"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white"})

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor(INK)),
    "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.HexColor(INK2), spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=colors.HexColor(INK), spaceBefore=11, spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=colors.HexColor(INK), spaceAfter=5),
    "note": ParagraphStyle("note", fontName="Helvetica", fontSize=8, leading=10.8, textColor=colors.HexColor(INK2), spaceBefore=3, spaceAfter=7),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=7.8, leading=9.6, textColor=colors.HexColor(INK)),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=7.8, leading=9.6, textColor=colors.HexColor(INK)),
    "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=7.5, leading=9.2, alignment=TA_CENTER, textColor=colors.HexColor(INK)),
    "headl": ParagraphStyle("headl", fontName="Helvetica-Bold", fontSize=7.5, leading=9.2, textColor=colors.HexColor(INK)),
    "num": ParagraphStyle("num", fontName="Helvetica", fontSize=7.8, leading=9.6, alignment=TA_CENTER, textColor=colors.HexColor(INK)),
    "numb": ParagraphStyle("numb", fontName="Helvetica-Bold", fontSize=7.8, leading=9.6, alignment=TA_CENTER, textColor=colors.HexColor(INK)),
    "tile": ParagraphStyle("tile", fontName="Helvetica-Bold", fontSize=19, leading=23, alignment=TA_CENTER, textColor=colors.HexColor(INK)),
    "tilel": ParagraphStyle("tilel", fontName="Helvetica", fontSize=7.8, leading=10, alignment=TA_CENTER, textColor=colors.HexColor(INK2)),
}
WIDTH = letter[0] - 1.4 * inch


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def table(rows, widths, extra=()):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor(INK2)),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor(GRID)),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(SOFT)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), *extra]))
    return t


def metric_table(m, cols, first="Algorithm", first_w=2.05 * inch, widths=None):
    """cols: list of (header, column, fmt, rule) where rule says what counts as best: 'low', 'high', 'zero', 'one' or None."""
    best = {}
    for _, c, _, rule in cols:
        if rule == "low":
            best[c] = m[c].min()
        elif rule == "high":
            best[c] = m[c].max()
        elif rule == "zero":
            best[c] = m[c].abs().min()
        elif rule == "one":
            best[c] = (m[c] - 1).abs().min()
    rows = [[Paragraph(first, S["headl"])] + [Paragraph(h, S["head"]) for h, *_ in cols]]
    for _, r in m.iterrows():
        row = [Paragraph(esc(r.algorithm), S["cell"])]
        for _, c, fmt, rule in cols:
            v = r[c]
            is_best = (rule in ("low", "high") and np.isclose(v, best[c])) or \
                      (rule == "zero" and np.isclose(abs(v), best[c])) or (rule == "one" and np.isclose(abs(v - 1), best[c]))
            text = fmt(r) if callable(fmt) else format(v, fmt)
            row.append(Paragraph(text, S["numb" if is_best else "num"]))
        rows.append(row)
    widths = widths or {}
    even = (WIDTH - first_w - sum(widths.values())) / (len(cols) - len(widths))
    return table(rows, [first_w] + [widths.get(c, even) for _, c, *_ in cols])


def fig_overview(sph, path):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw=dict(width_ratios=[1, 1.5]))
    fr = sph.groupby("n").agg(true=("true", "first"), new=(AVG, "median"), old=(OLD, "median"))
    a.scatter(sph.true, sph[AVG], s=14, color=BLUE, alpha=0.3, lw=0, zorder=2, label="each sphere")
    a.scatter(fr.true, fr.new, s=50, color=BLUE, edgecolor="white", lw=0.8, zorder=4, label="frame median")
    a.plot([-200, 200], [-200, 200], "--", color=INK2, lw=1, zorder=1, label="perfect prediction")
    k, c = np.polyfit(fr.true, fr.new, 1)
    xs = np.array([-200, 200])
    a.plot(xs, k * xs + c, color=BLUE, lw=1.5, zorder=3, label=f"fit: pred = {k:.2f} x true {c:+.1f}")
    a.set(xlim=(-200, 200), ylim=(-200, 200), xlabel="true reading (z units)", ylabel="predicted z",
          title="New CNN (signed average): predicted vs. true")
    a.set_aspect("equal")
    a.grid(color=GRID, lw=0.8, zorder=0)
    a.tick_params(length=0)
    a.legend(loc="upper left", fontsize=7.5, frameon=False)

    order = fr.sort_values("true")
    x = np.arange(len(order))
    for off, col, name, mk, lab in [(-0.14, BLUE, AVG, "o", "new CNN (signed avg)"), (0.14, ORANGE, OLD, "^", "old CNN (signed avg)")]:
        g = sph.assign(err=sph[name] - sph.true).groupby("n").err
        lo, hi, med = g.min().reindex(order.index), g.max().reindex(order.index), g.median().reindex(order.index)
        b.vlines(x + off, lo, hi, color=col, lw=1.4, zorder=2)
        b.scatter(x + off, med, s=42, color=col, marker=mk, edgecolor="white", lw=0.8, zorder=3, label=lab)
    b.axhline(0, color=INK2, lw=1, ls="--", zorder=1)
    b.set_xticks(x, [f"{int(t):+d}" for t in order.true])
    b.set(xlabel="true reading of each frame (sorted)", ylabel="error: predicted - true",
          title="Error by frame (marker = median, bar = range across spheres)")
    b.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    b.tick_params(length=0)
    b.legend(loc="upper right", fontsize=7.5, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_scores(m, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9))
    for ax, tgt, title in [(axes[0], "signed z", "Signed z: size and direction"), (axes[1], "|z|", "|z|: size only (note the different scale)")]:
        g = m[m.target == tgt].sort_values("MAE", ascending=False)
        y = np.arange(len(g))
        ax.barh(y, g.MAE, height=0.55, color=[GROUP_COLOR[v] for v in g.group], zorder=2)
        ax.errorbar(g.MAE, y, xerr=[g.MAE - g.MAE_lo, g.MAE_hi - g.MAE], fmt="none", ecolor=INK2, lw=0.9, capsize=2, zorder=3)
        for yi, (hi, v) in enumerate(zip(g.MAE_hi, g.MAE)):
            ax.text(hi + g.MAE_hi.max() * 0.02, yi, f"{v:.1f}", va="center", fontsize=7.5, color=INK)
        ax.set_yticks(y, [a.replace(HYBRID, "CNN hybrid (|z| + direction)") for a in g.algorithm], fontsize=7.5)
        ax.set_xlim(0, g.MAE_hi.max() * 1.14)
        ax.set(xlabel="frame-level MAE (z units), with 95% CI", title=title)
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        ax.tick_params(length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUP_COLOR.values()]
    fig.legend(handles, list(GROUP_COLOR), loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    fig.savefig(path, dpi=200)
    plt.close(fig)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor(INK2))
    canvas.drawString(0.7 * inch, 0.45 * inch, "Blind test, 2026-11-06. Errors are in z units (focus readout, likely µm; not yet confirmed).")
    canvas.drawRightString(letter[0] - 0.7 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


def main():
    m = pd.read_csv(OUT / "metrics.csv")
    d = pd.read_csv(OUT / "direction.csv")
    sph = pd.read_csv(OUT / "per_sphere.csv")
    blur = json.load(open(OUT / "blur.json"))
    fig_overview(sph, OUT / "fig_overview.png")
    fig_scores(m, OUT / "fig_scores.png")

    row = lambda name: m[m.algorithm == name].iloc[0]
    avg, hyb, ab, old = row(AVG), row(HYBRID), row(ABS_AVG), row(OLD)
    dir_row = lambda name, level: d[(d.algorithm == name) & (d.level == level)].iloc[0]
    sph_dir = dir_row(AVG, "sphere")
    zero = -avg.intercept / avg.slope

    st = [Paragraph("Blind Test Scorecard: Defocus z Models", S["title"]),
          Paragraph(f"Test set: Test_Data3 (same images as Test_Data2) &nbsp;·&nbsp; 10 frames, {int(avg.n_spheres)} sphere readings "
                    "&nbsp;·&nbsp; 2026-11-06 &nbsp;·&nbsp; David Balogh", S["sub"])]

    tile = lambda big, small: [Paragraph(big, S["tile"]), Paragraph(small, S["tilel"])]
    st.append(Table([[tile("10 / 10", f"frames on the correct side of focus ({sph_dir.TP + sph_dir.TN} of {sph_dir.n} spheres)"),
                      tile(f"{avg.MAE:.1f}", "average error, new CNN signed models, as measured"),
                      tile(f"{avg.error_SD:.1f}", "spread of that error from frame to frame (SD)"),
                      tile(f"{avg.offset_corrected_MAE:.1f}", "average error once a constant offset is removed")]],
                    colWidths=[WIDTH / 4] * 4,
                    style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(SOFT)),
                                      ("LINEAFTER", (0, 0), (2, 0), 3, colors.white), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                      ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)])))

    st.append(Paragraph("Bottom line", S["h1"]))
    bullets = [
        f"<b>The new CNNs got every frame's direction right and their errors barely vary.</b> Every signed-average error is "
        f"between {(sph.groupby('n')[AVG].median() - sph.groupby('n').true.first()).min():.0f} and "
        f"{(sph.groupby('n')[AVG].median() - sph.groupby('n').true.first()).max():.0f}, with a slope of {avg.slope:.2f} against the true reading. "
        f"That is a constant offset, not scatter.",
        f"<b>Best overall: the hybrid</b> (size from the |z| models, direction from the signed models): MAE {hyb.MAE:.1f}, "
        f"or {hyb.offset_corrected_MAE:.1f} with the offset removed.",
        f"<b>The new CNNs are far more consistent than the old ones.</b> Spheres in the same frame agree to {avg.between_sphere_SD:.1f} (SD), "
        f"against {old.between_sphere_SD:.1f} for the old CNNs. By raw frame MAE the old CNN looks slightly better "
        f"({old.MAE:.1f} vs. {avg.MAE:.1f}), but the confidence intervals overlap and its frame medians hide individual spheres that miss badly.",
        "<b>Hand-crafted baselines work for distance only.</b> Their signed versions are poor (MAE 37-74), but "
        f"their |z| versions have the lowest raw |z| error ({row('Random forest |z|').MAE:.1f}).",
        "<b>Main limit:</b> these frames come from the same session as the Sphere_8 training sweep, apparently at the same settings, and there are only 10 frames. "
        "This is not yet evidence for a different day or a changed setup.",
    ]
    st.append(ListFlowable([ListItem(Paragraph(b, S["body"]), leftIndent=11) for b in bullets], bulletType="bullet", start="•", leftIndent=11, bulletFontSize=8))
    st.append(Paragraph("Scores across all algorithms", S["h1"]))
    st.append(Image(str(OUT / "fig_scores.png"), width=WIDTH, height=WIDTH * 3.9 / 10))
    st.append(PageBreak())

    st.append(Paragraph("Frame by frame", S["h1"]))
    rows = [[Paragraph(h, S["head"]) for h in ["Frame", "True z", "CNN signed", "Error", "CNN |z|", "Error vs. |true|", "Hybrid", "Error",
                                               "Correct side", "Spheres", "Between-<br/>sphere SD"]]]
    g = sph.groupby("n")
    errs, aerrs, herrs = [], [], []
    for n in sorted(sph.n.unique()):
        s = g.get_group(n)
        t = s.true.iloc[0]
        p, q, h = s[AVG].median(), s[ABS_AVG].median(), s[HYBRID].median()
        errs.append(p - t)
        aerrs.append(q - abs(t))
        herrs.append(h - t)
        rows.append([Paragraph(x, S["num"]) for x in
                     [FRAME[n], f"{t:+.0f}", f"{p:+.1f}", f"{p - t:+.1f}", f"{q:.1f}", f"{q - abs(t):+.1f}", f"{h:+.1f}", f"{h - t:+.1f}",
                      "yes" if np.sign(p) == np.sign(t) else "NO", str(len(s)), f"{s[AVG].std():.1f}"]])
    rows.append([Paragraph(x, S["numb"]) for x in
                 ["MAE", "", "", f"{np.abs(errs).mean():.1f}", "", f"{np.abs(aerrs).mean():.1f}", "", f"{np.abs(herrs).mean():.1f}", "10/10",
                  str(len(sph)), f"{avg.between_sphere_SD:.1f}"]])
    st.append(table(rows, [WIDTH / 11] * 11, extra=[("LINEABOVE", (0, -1), (-1, -1), 0.8, colors.HexColor(INK2))]))
    st.append(Paragraph("Predictions are the median across the spheres in a frame, each from the average of 3 models. "
                        "All spheres in a frame are compared with that frame's single reading.", S["note"]))

    st.append(Paragraph("What the errors look like", S["h1"]))
    st.append(Image(str(OUT / "fig_overview.png"), width=WIDTH, height=WIDTH * 3.8 / 10))
    st.append(Paragraph("In the right panel the new CNN's markers sit in a flat line near -10, while the old CNN's bars show individual spheres "
                        "landing far from their frame, sometimes on the wrong side of focus.", S["note"]))
    st.append(Paragraph("Where the -10 offset comes from", S["h1"]))
    st.append(Paragraph(
        f"Predictions cross zero at your reading of about <b>+{zero:.1f}</b>, meaning the model places best focus about 10 units above your zero. "
        f"A separate check that uses no model agrees with that direction: fitting rim blur against your readings puts the blur minimum at "
        f"<b>+{blur['focus_at_reading']:.1f} ± {blur['focus_se']:.1f}</b>. Training labels define zero at peak sharpness, which sat about 2 units above "
        f"the blur minimum on the Sphere_8 spheres, so on the models' definition this field's focus is near <b>+8</b>. "
        "Most of the offset therefore looks like a difference in where zero was set, leaving about 2 units as model bias. "
        "This is an estimate: a short fine-focus series around zero would measure it directly.", S["body"]))
    st.append(Paragraph(
        f"<b>The distance scale now matches.</b> Rim blur grows at {blur['blur_rate']:.3f} px per unit here, inside the {0.135:.3f}-{0.155:.3f} range of the "
        "Sphere_8 training spheres. The two October tests blurred more slowly (0.120 and 0.132) and read 15-25% short; "
        f"this test's slope is {avg.slope:.2f}. Scale looks tied to having training data from matching settings.", S["body"]))
    st.append(Paragraph(
        "<b>Why |z| models look noisier than they are.</b> They only output a positive distance, so a constant offset folds: too low on the plus side, "
        "too high on the minus side. That is why their error SD is about 8 and subtracting an offset does not help. "
        f"Giving them a direction (the hybrid row) reveals an error SD of {hyb.error_SD:.1f}.", S["body"]))

    sp = d[d.level == "sphere"].merge(d[d.level == "frame"][["algorithm", "accuracy"]].rename(columns={"accuracy": "frame_acc"}), on="algorithm").sort_values(["accuracy"], ascending=False)
    dirc = [("Frames correct", "frame_acc", lambda r: f"{r.frame_acc * 10:.0f}/10", "high"), ("Sphere accuracy", "accuracy", lambda r: f"{r.accuracy * 100:.1f}%", "high"),
            ("Precision<br/>(plus)", "precision_plus", ".2f", "high"), ("Recall<br/>(plus)", "recall_plus", ".2f", "high"),
            ("Precision<br/>(minus)", "precision_minus", ".2f", "high"), ("Recall<br/>(minus)", "recall_minus", ".2f", "high"),
            ("F1<br/>(plus)", "f1_plus", ".2f", "high"), ("F1<br/>(minus)", "f1_minus", ".2f", "high"),
            ("TP / FN / FP / TN", "TP", lambda r: f"{r.TP} / {r.FN} / {r.FP} / {r.TN}", None)]
    st.append(KeepTogether([
        Paragraph("Direction: plus or minus side of focus", S["h1"]),
        Paragraph("Here precision and recall have their classification meanings, treating plus and minus as two classes. "
                  "Only signed models predict a direction.", S["body"]),
        metric_table(sp, dirc, first_w=1.6 * inch, widths={"TP": 0.95 * inch}),
        Paragraph("Precision, recall, F1 and the counts are per sphere (n = 85: 42 plus, 43 minus). TP = plus called plus, FN = plus called minus, "
                  "FP = minus called plus, TN = minus called minus. Bold marks the best value in each column.", S["note"])]))

    acc = [("MAE (95% CI)", "MAE", lambda r: f"{r.MAE:.1f} <font size=6.8>({r.MAE_lo:.1f}-{r.MAE_hi:.1f})</font>", "low"),
           ("RMSE", "RMSE", ".1f", "low"), ("Median abs. error", "median_AE", ".1f", "low"), ("Max abs. error", "max_AE", ".1f", "low"),
           ("Bias", "bias", "+.1f", "zero"), ("Mean % error", "MAPE", ".1f", "low"), ("Frames within ±10", "within_10", lambda r: f"{r.within_10:.0f}%", "high"),
           ("Sphere<br/>MAE", "sphere_MAE", ".1f", "low")]
    for i, (tgt, title) in enumerate([("signed z", "Signed z (size and direction), compared with the true reading"), ("|z|", "|z| (size only), compared with the absolute true reading")]):
        head = [Paragraph("Accuracy: how close to the true value", S["h1"])] if i == 0 else []
        st.append(KeepTogether(head + [Paragraph(f"<b>{esc(title)}</b>", S["body"]), metric_table(m[m.target == tgt].sort_values("MAE"), acc, widths={"MAE": 0.95 * inch}), Spacer(1, 7)]))
    st.append(Paragraph("Sorted by MAE; bold marks the best value in each column, within each table. All columns are per frame (n = 10) except sphere MAE (n = 85). "
                        "Raw accuracy charges the models for the zero offset, so the same models score much better on the next table's corrected columns.", S["note"]))

    prec = [("Error SD", "error_SD", ".1f", "low"), ("Between-<br/>sphere SD", "between_sphere_SD", ".1f", "low"), ("Slope", "slope", ".2f", "one"),
            ("Intercept", "intercept", "+.1f", "zero"), ("r", "r", ".3f", "high"), ("R<super>2</super>", "R2", ".3f", "high"),
            ("MAE, offset removed", "offset_corrected_MAE", ".1f", "low"), ("Within ±5, offset removed", "offset_within_5", lambda r: f"{r.offset_within_5:.0f}%", "high"),
            ("MAE, slope + offset removed", "linear_corrected_MAE", ".1f", "low")]
    for i, (tgt, title) in enumerate([("signed z", "Signed z"), ("|z|", "|z| (corrected columns understate these models, because the offset folds)")]):
        head = [Paragraph("Precision: how repeatable, regardless of offset", S["h1"])] if i == 0 else []
        st.append(KeepTogether(head + [Paragraph(f"<b>{esc(title)}</b>", S["body"]), metric_table(m[m.target == tgt].sort_values("error_SD"), prec), Spacer(1, 7)]))
    sd = blur["model_to_model_sd"]
    st.append(Paragraph(f"Corrections are fitted on the other 9 frames and tested on the 10th, so no frame helps correct itself. "
                        f"Model-to-model spread (median SD between the 3 trained copies, per sphere): new signed {sd['signed']:.1f}, new |z| {sd['|z|']:.1f}, "
                        f"old signed {sd['old signed']:.1f}, old |z| {sd['old |z|']:.1f}.", S["note"]))

    defs = [("MAE", "Average size of the error, ignoring sign. The easiest single number: \"off by this much on average.\""),
            ("95% CI", "Range for the MAE from resampling the 10 frames. Wide ranges mean the score is uncertain."),
            ("RMSE", "Like MAE, but large misses count extra. Much larger than MAE means a few bad misses."),
            ("Bias", "Average signed error. Non-zero means the model runs consistently high or low."),
            ("Mean % error", "Error as a share of the true value, averaged. Near-focus frames count heavily because their true values are small."),
            ("Error SD", "Spread of the frame errors around their own average. This is precision: how repeatable, ignoring a constant offset."),
            ("Between-sphere SD", "Disagreement between spheres in the same frame, which share one reading. Measures single-sphere precision with no reference to the truth."),
            ("Slope, intercept", "Straight-line fit of predicted against true. Slope 1 means the scale is right; the intercept is the constant offset."),
            ("r, R<super>2</super>", "r: how well predictions follow a straight line. R<super>2</super>: share of the variation explained, and it does penalize offsets."),
            ("Offset removed", "Error after subtracting a constant, fitted on the other 9 frames. Estimates accuracy after a one-point calibration."),
            ("Precision (direction)", "Of the spheres called plus (or minus), the share that really were."),
            ("Recall (direction)", "Of the spheres that really were plus (or minus), the share called correctly.")]
    st.append(KeepTogether([Paragraph("What each metric means", S["h1"]),
                            table([[Paragraph("Metric", S["headl"]), Paragraph("Meaning", S["headl"])]] + [[Paragraph(a, S["cellb"]), Paragraph(b, S["cell"])] for a, b in defs],
                                  [1.25 * inch, WIDTH - 1.25 * inch])]))

    st.append(Paragraph("Method and limits", S["h1"]))
    limits = [
        "<b>Blind:</b> CNN predictions were reported before the readings were shared. The baselines were trained afterward, with unchanged settings; the readings played no part in training.",
        "<b>Training data:</b> new CNNs and baselines use all 17 spheres (710 images); old CNNs use the original 9 spheres. These test frames were in neither set. "
        "Their sphere layout matches the Sphere_8 field no better than chance, so they appear to be different spheres.",
        "<b>Same session:</b> shot about 35 minutes after the Sphere_8 sweep, apparently at the same settings (background brightness 160 vs. 161, and matching blur rate). "
        "That makes this a best case. It says nothing yet about a new day or changed illumination.",
        "<b>Small sample:</b> 10 frames. Spheres in one frame share a reading and are not independent, so confidence intervals resample frames, not spheres.",
        "<b>Truth is a knob reading:</b> one reading per frame, assumed to apply to every sphere. Spheres in the training field differed in focus by a few units, and knob backlash adds error, so differences below about 2-3 units are not meaningful.",
        "<b>Spheres used:</b> 85 of the detected spheres; those within 192 px of the frame edge cannot be cropped and were skipped. Baselines can also be disturbed by close neighbours, because their centering step can drift toward one; the CNNs use a tighter view.",
    ]
    st.append(ListFlowable([ListItem(Paragraph(b, S["body"]), leftIndent=11) for b in limits], bulletType="bullet", start="•", leftIndent=11, bulletFontSize=8))

    doc = SimpleDocTemplate(str(OUT / "lab_test3_report.pdf"), pagesize=letter, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.7 * inch, title="Blind Test Scorecard: Defocus z Models", author="David Balogh")
    doc.build(st, onFirstPage=footer, onLaterPages=footer)
    print("wrote", OUT / "lab_test3_report.pdf")


if __name__ == "__main__":
    main()
