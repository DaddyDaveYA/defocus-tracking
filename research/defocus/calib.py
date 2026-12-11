"""Calibration-stack matching (GDPT-style): no training, just look-up.

Every labelled sweep is a "calibration stack": images of one sphere at known z. To estimate the z of a
new crop, compare it with every image in every stack, find the best-matching z in each stack (with
sub-step interpolation), then combine the best few stacks.

Reference: Barnkob & Rossi, General Defocusing Particle Tracking (GDPT); DefocusTracker. See
reports/Defocus sphere z datasets.md for why this is worth having next to the CNN.

Typical use
    bank = CalibrationBank(CalibConfig())
    bank.add_dataset(df_train, imgs_train)          # rows of a labels.csv + their crops
    pred = bank.predict(imgs_test, meta=df_test)    # DataFrame: z, score, sign_agree, ...
    bank.save("models/calib_bank.npz"); CalibrationBank.load(...)

Things you will likely change later are all in CalibConfig. Sphere size is handled through a
`diameter_um` column on the metadata (see data.DIAMETER_UM); with size_tol set, a query is only
matched against stacks of a similar size.
"""
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from defocus import features


@dataclass
class CalibConfig:
    # --- what gets compared -------------------------------------------------------------------
    mode: str = "image"         # "image": 2D template of the central window; "radial": 1D radial profile
    window: int = 256           # central window (px of the 384 crop) used in "image" mode;
                                #   must hold the sphere plus its blur halo (raise it for 150 µm spheres)
    pool: int = 4               # downsample factor in "image" mode (256 -> 64x64 templates)
    r_max: int = 160            # radial mode: profile out to this radius (px), in steps of r_step
    r_step: int = 2
    normalize: str = "ncc"      # "ncc": zero-mean, unit-norm (ignores brightness/contrast gain)
                                # "raw": background-subtracted only (keeps absolute darkness)
    # --- how the answer is formed ---------------------------------------------------------------
    top_k: int = 3              # median z of the k best-matching reference stacks
    subpixel: bool = True       # parabola through the best z and its two neighbours
    # --- which references are allowed ---------------------------------------------------------
    same_contrast: bool = False  # only stacks from the query's illumination regime ("contrast" column)
    size_tol: float | None = 0.15  # only stacks within ±15% of the query's diameter_um; None = ignore size
    stack_key: str = "sphere"   # metadata column that defines one stack (one sphere's sweep)
    extra: dict = field(default_factory=dict)  # free slot for experiments; saved with the bank


def _templates(imgs, cfg, device):
    """uint8 (N,H,W) crops, background 128 -> float (N, D) vectors."""
    x = torch.as_tensor(np.asarray(imgs), dtype=torch.float32, device=device)
    x = (x - 128.0) / 128.0                                  # background -> 0, sphere dark -> negative
    if cfg.mode == "image":
        H = x.shape[-1]
        a = (H - cfg.window) // 2
        x = x[:, a:a + cfg.window, a:a + cfg.window]
        if cfg.pool > 1:
            x = F.avg_pool2d(x[:, None], cfg.pool)[:, 0]
        v = x.reshape(len(x), -1)
    elif cfg.mode == "radial":
        c = (x.shape[-1] - 1) / 2
        v = torch.stack([torch.as_tensor(features.radial_profile(im, c, c, cfg.r_max, cfg.r_step)[1],
                                         dtype=torch.float32) for im in x.cpu().numpy()]).to(device)
    else:
        raise ValueError(f"unknown mode {cfg.mode!r}")
    if cfg.normalize == "ncc":
        v = v - v.mean(1, keepdim=True)
        v = v / v.norm(dim=1, keepdim=True).clamp_min(1e-8)
    elif cfg.normalize == "raw":
        v = v / np.sqrt(v.shape[1])
    else:
        raise ValueError(f"unknown normalize {cfg.normalize!r}")
    return v


def _peak(z, s, subpixel):
    """Best z of one stack's similarity curve s(z) (z sorted), with optional parabolic refinement."""
    i = int(np.argmax(s))
    if not subpixel or i == 0 or i == len(z) - 1:
        return float(z[i]), float(s[i])
    x, y = z[i - 1:i + 2], s[i - 1:i + 2]
    a, b, c = np.polyfit(x, y, 2)                             # handles uneven steps (5/10/15)
    if a >= 0:
        return float(z[i]), float(s[i])
    zp = float(np.clip(-b / (2 * a), x[0], x[2]))
    return zp, float(np.polyval([a, b, c], zp))


class CalibrationBank:
    def __init__(self, cfg=None, device=None):
        self.cfg = cfg or CalibConfig()
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.stacks = []    # dicts: name, z (sorted), T (n_z, D) tensor, meta (dict)

    # ----------------------------------------------------------------------------- building
    def add_stack(self, name, z, imgs, meta=None):
        z = np.asarray(z, float)
        order = np.argsort(z)
        T = _templates(np.asarray(imgs)[order], self.cfg, self.device)
        self.stacks.append(dict(name=str(name), z=z[order], T=T, meta=dict(meta or {})))

    def add_dataset(self, df, imgs, z_col="z_rel"):
        """One stack per value of cfg.stack_key. Row i of df must describe imgs[i].
        Metadata (session, contrast, diameter_um) is kept with each stack."""
        keep = [c for c in ("session", "contrast", "diameter_um") if c in df]
        keys = df[self.cfg.stack_key].values
        for name in sorted(set(keys)):
            pos = np.flatnonzero(keys == name)
            first = df.iloc[pos[0]]
            meta = {c: (first[c].item() if hasattr(first[c], "item") else first[c]) for c in keep}
            self.add_stack(name, df[z_col].values[pos], imgs[pos], meta)
        return self

    # ----------------------------------------------------------------------------- matching
    def _allowed(self, q):
        ok = []
        for st in self.stacks:
            m = st["meta"]
            if self.cfg.same_contrast and q.get("contrast") is not None and m.get("contrast") != q.get("contrast"):
                continue
            if (self.cfg.size_tol is not None and q.get("diameter_um") is not None
                    and m.get("diameter_um") is not None
                    and abs(m["diameter_um"] / q["diameter_um"] - 1) > self.cfg.size_tol):
                continue
            ok.append(st)
        return ok

    def predict(self, imgs, meta=None):
        """imgs: uint8 (N,H,W). meta: optional DataFrame (same order) with contrast / diameter_um.
        Returns DataFrame: z, score (similarity of best stack), sign_agree (fraction of the top-k on
        the same side as z), refs (names of the top-k stacks), n_refs (stacks allowed)."""
        Q = _templates(imgs, self.cfg, self.device)
        metas = [{}] * len(Q) if meta is None else meta.to_dict("records")
        # similarity of every query with every image of every stack. NCC: dot product of unit vectors.
        # raw: minus the squared distance (|q|^2 is the same for all candidates, so it is dropped)
        if self.cfg.normalize == "ncc":
            sims = [(Q @ st["T"].T).cpu().numpy() for st in self.stacks]
        else:
            sims = [(2 * Q @ st["T"].T - (st["T"] ** 2).sum(1)).cpu().numpy() for st in self.stacks]
        rows = []
        for i, q in enumerate(metas):
            allowed = {id(st) for st in self._allowed(q)}
            cand = []
            for st, S in zip(self.stacks, sims):
                if id(st) in allowed:
                    cand.append((*_peak(st["z"], S[i], self.cfg.subpixel), st["name"]))
            if not cand:
                rows.append(dict(z=np.nan, score=np.nan, sign_agree=np.nan, refs="", n_refs=0))
                continue
            cand.sort(key=lambda c: -c[1])
            top = cand[:self.cfg.top_k]
            z = float(np.median([c[0] for c in top]))
            rows.append(dict(z=z, score=top[0][1],
                             sign_agree=float(np.mean([np.sign(c[0]) == np.sign(z) for c in top])),
                             refs=";".join(c[2] for c in top), n_refs=len(cand)))
        return pd.DataFrame(rows)

    # ----------------------------------------------------------------------------- persistence
    def save(self, path):
        np.savez_compressed(
            path, cfg=np.array(repr(asdict(self.cfg))),
            names=np.array([s["name"] for s in self.stacks]),
            metas=np.array([repr(s["meta"]) for s in self.stacks]),
            **{f"z_{i}": s["z"] for i, s in enumerate(self.stacks)},
            **{f"T_{i}": s["T"].cpu().numpy() for i, s in enumerate(self.stacks)})

    @classmethod
    def load(cls, path, device=None):
        import ast
        d = np.load(path, allow_pickle=False)
        bank = cls(CalibConfig(**ast.literal_eval(str(d["cfg"]))), device)
        for i, (name, meta) in enumerate(zip(d["names"], d["metas"])):
            bank.stacks.append(dict(name=str(name), z=d[f"z_{i}"], meta=ast.literal_eval(str(meta)),
                                    T=torch.as_tensor(d[f"T_{i}"], device=bank.device)))
        return bank
