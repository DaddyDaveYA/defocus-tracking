"""Small CNN with augmentation, evaluated on exactly the same grouped splits as
the baseline.

Run from repo root:  python -m experiments.cnn [--schemes loso losesso] [--seeds 3] [--epochs 120]
Writes results/cnn/<scheme>/{preds.csv,summary.json,pred_vs_true.png}; models/cnn_<scheme>_<fold>_s<seed>.pt
"""
import argparse
import json
import time

import numpy as np
import torch

from defocus import cnn, data, evaluate, splits

OUT = data.ROOT / "results" / "cnn"
MODELS = data.ROOT / "models" / "legacy_100um"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schemes", nargs="+", default=["loso", "losesso"])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=cnn.Config.epochs)
    ap.add_argument("--save-models", action="store_true")
    ap.add_argument("--tag", default="", help="suffix for the output folder")
    ap.add_argument("--target", choices=["signed", "abs"], default="signed",
                    help="abs = predict |z_rel| only (what you'd get with a one-sided working range)")
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config(epochs=args.epochs)
    df, imgs = data.load()
    if args.target == "abs":
        df["z_rel"] = df["z_rel"].abs()
        args.tag = args.tag or "_abs"
    U = cnn.prepare(imgs, cfg, dev)
    z = df["z_rel"].values.astype(np.float32)
    print(f"device {dev}, {len(df)} crops, cfg {cfg}")

    for scheme in args.schemes:
        folds = splits.SCHEMES[scheme](df)
        preds = np.zeros((args.seeds, len(df)))
        t0 = time.time()
        for held, tr, te in folds:
            tr_t = torch.as_tensor(tr, device=dev)
            for s in range(args.seeds):
                model = cnn.train(U[tr_t], z[tr], cfg, seed=s, device=dev)
                preds[s, te] = cnn.predict(model, U[torch.as_tensor(te, device=dev)], cfg)
                if args.save_models:
                    MODELS.mkdir(exist_ok=True)
                    torch.save(model.state_dict(), MODELS / f"cnn_{scheme}_{held}_s{s}.pt")
            m = evaluate.metrics(preds[:, te].mean(0) - z[te])
            print(f"[{scheme}] held {held:<9} MAE {m['mae']:6.1f}  RMSE {m['rmse']:6.1f}  ({time.time() - t0:.0f}s)")

        res = df.assign(pred=preds.mean(0))
        for s in range(args.seeds):
            res[f"pred_s{s}"] = preds[s]
        summ = evaluate.summarize(res)
        summ["per_seed_mae"] = [float(np.abs(preds[s] - z).mean()) for s in range(args.seeds)]
        summ["config"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in vars(cfg).items()}
        d = OUT / (scheme + args.tag)
        d.mkdir(parents=True, exist_ok=True)
        res.to_csv(d / "preds.csv", index=False)
        evaluate.save_summary(summ, d / "summary.json")
        evaluate.plot_pred_vs_true(res, d / "pred_vs_true.png", f"CNN ({args.seeds}-seed ensemble)  [{scheme}]")
        o = summ["overall"]
        print(f"[{scheme}] CNN ensemble  MAE {o['mae']:.1f}  RMSE {o['rmse']:.1f}  "
              f"signflip {summ['sign_flip_rate(|z|>30)']:.2f}  per-seed MAE {np.round(summ['per_seed_mae'], 1)}")


if __name__ == "__main__":
    main()
