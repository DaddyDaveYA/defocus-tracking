"""Grouped CV splits. Never split randomly by frame: neighbouring frames of the
same sphere are near-duplicates and would leak into the test fold."""
import numpy as np


def leave_one_group_out(groups):
    """Yield (held_out_name, train_idx, test_idx) for each unique group."""
    groups = np.asarray(groups)
    for g in sorted(np.unique(groups)):
        test = np.flatnonzero(groups == g)
        train = np.flatnonzero(groups != g)
        yield g, train, test


def loso(df):
    """Leave-one-sphere-out (9 folds). Primary protocol."""
    return list(leave_one_group_out(df["sphere"]))


def losesso(df):
    """Leave-one-session-out (7 folds). Stricter: S1A/S1B and S7A/S7B share
    illumination + slide, so LOSO still lets a sibling sphere into training."""
    return list(leave_one_group_out(df["session"]))


def cross_contrast(df):
    """2 folds: train on high-contrast spheres -> test on low, and vice versa.
    Not a model-selection protocol; it measures how much the lamp setting matters."""
    return list(leave_one_group_out(df["contrast"]))


def within_contrast(df):
    """Leave-one-sphere-out, but train only on spheres from the same illumination
    regime. Tests whether the above/below-focus cue is consistent within one
    lamp/condenser setting. (Low-contrast folds train on just 2 spheres.)"""
    out = []
    for held, _, test in leave_one_group_out(df["sphere"]):
        c = df["contrast"].iloc[test[0]]
        train = np.flatnonzero((df["sphere"] != held).values & (df["contrast"] == c).values)
        out.append((held, train, test))
    return out


SCHEMES = {"loso": loso, "losesso": losesso, "contrast": cross_contrast, "within": within_contrast}
