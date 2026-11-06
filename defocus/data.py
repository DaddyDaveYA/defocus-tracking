"""Load the processed crops + labels."""
import os
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
# v3 = v1 + the 2026-11-06 session (Sphere_8, 8 spheres). Set DEFOCUS_DATA=v1 or v2 to reproduce older runs.
DATA_DIR = ROOT / "data" / "processed" / os.environ.get("DEFOCUS_DATA", "v3")

# Illumination regime per session (see data/processed/v3/README.md).
# Sphere_4/5/6 were shot with a different lamp/condenser setting -> gray, low contrast.
CONTRAST = {"Sphere_1": "high", "Sphere_2": "high", "Sphere_3": "high", "Sphere7": "high",
            "Sphere_4": "low", "Sphere_5": "low", "Sphere_6": "low",
            "Sphere_8": "high"}   # locked SpinView settings, background ~159, depth 0.85-0.91 like Sphere7


def load_labels(data_dir=DATA_DIR):
    df = pd.read_csv(Path(data_dir) / "labels.csv")
    df["contrast"] = df["session"].map(CONTRAST)
    return df.reset_index(drop=True)


def load_images(df, data_dir=DATA_DIR):
    """Return uint8 array (N, H, W) in the same row order as df."""
    imgs = [cv2.imread(str(Path(data_dir) / f), cv2.IMREAD_GRAYSCALE) for f in df["file"]]
    missing = [f for f, im in zip(df["file"], imgs) if im is None]
    if missing:
        raise FileNotFoundError(f"{len(missing)} crops missing, e.g. {missing[0]}")
    return np.stack(imgs)


def load(data_dir=DATA_DIR):
    df = load_labels(data_dir)
    return df, load_images(df, data_dir)
