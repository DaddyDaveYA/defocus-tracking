"""Train the deployable CNNs on ALL spheres (no held-out set) and save them to models/.
Accuracy estimates come from the cross-validation runs (experiments.cnn), not from here.

Run from repo root:  python -m experiments.train_final [--seeds 3]
Writes models/cnn_signed_s<k>.pt, models/cnn_abs_s<k>.pt, models/cnn_config.json
"""
import argparse
import json
import time
from dataclasses import asdict

import numpy as np
import torch

from defocus import cnn, data

MODELS = data.ROOT / "models" / "legacy_100um"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--targets", nargs="+", default=["signed", "abs"])
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    cfg = cnn.Config()
    df, imgs = data.load()
    X = cnn.prepare(imgs, cfg, dev)
    MODELS.mkdir(exist_ok=True)
    for target in args.targets:
        z = df["z_rel"].values.astype(np.float32)
        if target == "abs":
            z = np.abs(z)
        for s in range(args.seeds):
            t0 = time.time()
            model = cnn.train(X, z, cfg, seed=s, device=dev)
            torch.save(model.state_dict(), MODELS / f"cnn_{target}_s{s}.pt")
            fit = np.abs(cnn.predict(model, X, cfg) - z).mean()
            print(f"{target} seed {s}: train MAE {fit:.1f} ({time.time() - t0:.0f}s)")
    meta = {"config": {k: (list(v) if isinstance(v, tuple) else v) for k, v in asdict(cfg).items()},
            "seeds": args.seeds, "targets": args.targets, "n_train": len(df),
            "spheres": sorted(df["sphere"].unique()), "dataset": data.DATA_DIR.relative_to(data.ROOT).as_posix()}
    with open(MODELS / "cnn_config.json", "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
