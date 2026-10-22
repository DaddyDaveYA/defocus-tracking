"""Load the processed crops + labels."""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed" / "v1"

# Illumination regime per session (see data/processed/v1/README.md).
# Sphere_4/5/6 were shot with a different lamp/condenser setting -> gray, low contrast.
CONTRAST = {"Sphere_1": "high", "Sphere_2": "high", "Sphere_3": "high", "Sphere7": "high",
            "Sphere_4": "low", "Sphere_5": "low", "Sphere_6": "low"}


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
