"""Accuracy summary PDF for defocus z-tracking (run from defocus-tracking/)."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether)

OUT = "results/accuracy_summary_2026-12-04.pdf"
FIG = "results/summary/"
BLUE, BLUE_LIGHT, ORANGE = "#2a78d6", "#9ec5f4", "#eb6834"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})

# ---------------------------------------------------------------- blind test (45 µm, 2026-11-11)
d = pd.read_csv("results/blind_test_45um2_scored.csv")
rows = []
for (n, zt), x in d.groupby(["num", "zt"]):
    s = 1 if (x.z > 0).sum() >= (x.z < 0).sum() else -1
    zm = s * np.median(x.z_abs)
    rows.append(dict(frame=f"test{n}", true=zt, pred=zm, err=zm - zt, spheres=len(x),
                     side=x.side_ok.mean() * 100, absmae=np.mean(np.abs(x.z_abs - abs(zt)))))
fr = pd.DataFrame(rows).sort_values("true")
frame_mae, frame_med, frame_rmse = fr.err.abs().mean(), fr.err.abs().median(), np.sqrt((fr.err ** 2).mean())
sph_absmae, sph_side = np.mean(np.abs(d.z_abs - d.zt.abs())), d.side_ok.mean() * 100
far = fr[fr.true.abs() >= 30]
far_mae = far.err.abs().mean()

fig, ax = plt.subplots(figsize=(6.2, 3.6))
lim = [-210, 210]
ax.plot(lim, lim, color=INK2, lw=1, ls="--", zorder=1, label="perfect (pred = true)")
ax.scatter(d.zt + np.random.default_rng(0).uniform(-2, 2, len(d)), d.z, s=9, color=BLUE_LIGHT, lw=0, zorder=2,
           label="single sphere (21 per frame)")
ax.scatter(fr.true, fr.pred, s=46, color=BLUE, edgecolor="#fcfcfb", lw=1.5, zorder=3,
           label="frame result (median, side by majority)")
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("true z (focus-knob units)"); ax.set_ylabel("predicted z")
ax.legend(frameon=False, loc="upper left", fontsize=8)
fig.tight_layout(); fig.savefig(FIG + "blind_pred_vs_true.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- calibrate-at-zeroing on 8 old sessions
c = pd.read_csv("results/calib_sessions/summary.csv")
fig, ax = plt.subplots(figsize=(6.2, 2.9))
xs = np.arange(len(c)); w = 0.38
ax.bar(xs - w / 2 - 0.01, c.calib_absz_MAE, w, color=BLUE, label="calibrated per session (current method)")
ax.bar(xs + w / 2 + 0.01, c.old_absz_MAE, w, color=ORANGE, label="old fixed CNN (no calibration)")
for i, v in enumerate(c.calib_absz_MAE):
    ax.text(i - w / 2, v + 0.4, f"{v:.1f}", ha="center", fontsize=7, color=INK)
ax.set_xticks(xs, [f"{s.replace('Sphere_', 'S').replace('Sphere', 'S')}\n({k})" for s, k in zip(c.session, c.contrast)],
              fontsize=7.5)
ax.set_ylabel("|z| error, MAE (knob units)")
ax.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(FIG + "calib_sessions_mae.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- PDF
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=17, spaceAfter=2, textColor=INK)
SUB = ParagraphStyle("sub", parent=ss["Normal"], fontSize=9, textColor=INK2, alignment=1, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4, textColor=INK, keepWithNext=1)
P = ParagraphStyle("p", parent=ss["Normal"], fontSize=9, leading=12.5, textColor=INK)
SMALL = ParagraphStyle("s", parent=P, fontSize=8, leading=10.5, textColor=INK2)
CELL = ParagraphStyle("c", parent=P, fontSize=8, leading=10)


def table(data, widths, head_bg="#eef3fb", align_right_from=1):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8), ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(head_bg)),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor(INK2)),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor(GRID)),
        ("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return t


story = [Paragraph("Defocus z-tracking: accuracy", H1),
         Paragraph("2026-12-04 · z in focus-knob units", SUB)]

# 1. blind test
story += [Paragraph("Blind test: 45 µm spheres, 2026-11-11", H2),
          Paragraph("12 frames, 21 spheres/frame (252 total). Calibration frames: 0, +10 to +75, &minus;10 to &minus;50. "
                    "True z withheld until scoring.", SMALL), Spacer(1, 4)]
stats = [["", "MAE", "Median |err|", "RMSE", "Correct side"],
         ["Per frame", f"{frame_mae:.1f}", f"{frame_med:.1f}", f"{frame_rmse:.1f}", "11 / 12"],
         ["Per frame, |z| ≥ 30", f"{far_mae:.1f}", f"{far.err.abs().median():.1f}",
          f"{np.sqrt((far.err ** 2).mean()):.1f}", f"{len(far)} / {len(far)}"],
         ["Per sphere (|z|)", f"{sph_absmae:.1f}", f"{np.median(np.abs(d.z_abs - d.zt.abs())):.1f}",
          f"{np.sqrt(np.mean((d.z_abs - d.zt.abs()) ** 2)):.1f}", f"{sph_side:.1f}%"]]
story += [table(stats, [1.8 * inch, 0.8 * inch, 1.0 * inch, 0.8 * inch, 1.0 * inch]), Spacer(1, 6),
          Image(FIG + "blind_pred_vs_true.png", width=5.4 * inch, height=3.14 * inch)]
per = [["Frame", "True z", "Predicted", "Error", "Correct side"]]
for r in fr.itertuples():
    per.append([r.frame, f"{r.true:+.0f}", f"{r.pred:+.1f}", f"{r.err:+.1f}", f"{r.side:.0f}%"])
story += [Spacer(1, 6), table(per, [0.9 * inch, 0.8 * inch, 0.9 * inch, 0.8 * inch, 1.0 * inch])]

# 2. earlier sessions
sec2 = [Paragraph("Per-session calibration: 8 earlier 100 µm sessions", H2),
        Paragraph("Calibrated on each session's frames nearest 0, ±10, ±20, ±50, +75, ±150; scored on its other frames. "
                  "Old CNN = fixed model, no calibration.", SMALL), Spacer(1, 4)]
cs = [["Session", "Contrast", "Frames", "|z| MAE", "z MAE", "Correct side", "Old CNN |z| MAE", "Old CNN side"]]
for r in c.itertuples():
    cs.append([r.session, r.contrast, r.test_frames, f"{r.calib_absz_MAE:.1f}", f"{r.calib_z_MAE:.1f}",
               f"{r.calib_side_right * 100:.0f}%", f"{r.old_absz_MAE:.1f}", f"{r.old_side_right * 100:.0f}%"])
sec2 += [table(cs, [0.85 * inch, 0.65 * inch, 0.6 * inch, 0.65 * inch, 0.6 * inch, 0.9 * inch, 1.15 * inch, 0.95 * inch],
               align_right_from=2)]
story += [KeepTogether(sec2)]

# 3. tracker
story += [Paragraph("2D tracker integration, 2026-11-21", H2),
          Paragraph("Tracker GUI run offline on the 45 µm blind-test images, 6 spheres.", SMALL), Spacer(1, 4),
          table([["Measure", "Value"],
                 ["Tracker z vs. direct model (max difference)", "0.00 (72 robot-frames)"],
                 ["|z| MAE per robot", "5.1"],
                 ["Correct side per robot", "86%"],
                 ["Frame rate, z on / off", "5.0 / 5.9 fps"],
                 ["z update rate", "2.4 per s"],
                 ["z latency", "0.3–0.45 s"]], [3.0 * inch, 1.8 * inch])]
doc = SimpleDocTemplate(OUT, pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
                        topMargin=0.6 * inch, bottomMargin=0.6 * inch, title="Defocus z-tracking: accuracy summary")
doc.build(story)
print("wrote", OUT)
print(fr.to_string(index=False))
print("frame", frame_mae, frame_med, frame_rmse, "far", far_mae, "sphere", sph_absmae, sph_side)
