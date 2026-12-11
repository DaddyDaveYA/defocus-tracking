"""Small CNN regressor for z_rel from a single crop.

Crops are 2x average-pooled once (384 -> 192 px) and kept on the GPU; augmentation is
done per batch on the GPU. No blur augmentation on purpose: blur *is* the signal, so
shifts are whole-pixel only (no interpolation).
"""
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

Z_SCALE = 100.0     # targets are z_rel / Z_SCALE


@dataclass
class Config:
    pool: int = 2             # downsample factor applied once to the 384 px crops
    crop: int = 128           # network input size after pooling (= 256 original px)
    shift: int = 4            # max random translation (pooled px) during training
    epochs: int = 120
    batch: int = 32
    lr: float = 2e-3
    wd: float = 1e-4
    contrast: tuple = (0.5, 1.5)     # multiplies (I - background); covers low/high lamp regimes
    brightness: float = 0.08         # additive offset, in units of 128 grey levels
    noise: float = 0.04              # max gaussian noise std, same units
    tta: bool = True                 # average over the 8 flips/rot90s at test time
    amp: bool = False                # no speedup on the 3050 Ti at this size


def block(cin, cout):
    return nn.Sequential(
        nn.Conv2d(cin, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
        nn.Conv2d(cout, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
        nn.MaxPool2d(2))


class DefocusNet(nn.Module):
    def __init__(self, width=(16, 32, 64, 96, 128)):
        super().__init__()
        w = width
        self.stem = nn.Sequential(nn.Conv2d(1, w[0], 5, stride=2, padding=2, bias=False),
                                  nn.BatchNorm2d(w[0]), nn.ReLU(inplace=True))
        self.body = nn.Sequential(*[block(a, b) for a, b in zip(w[:-1], w[1:])])
        self.head = nn.Sequential(nn.Flatten(), nn.Dropout(0.2), nn.Linear(2 * w[-1], 64),
                                  nn.ReLU(inplace=True), nn.Linear(64, 1))

    def forward(self, x):
        x = self.body(self.stem(x))
        x = torch.cat([x.mean((2, 3)), x.amax((2, 3))], 1)
        return self.head(x).squeeze(1)


def prepare(imgs, cfg, device):
    """uint8 (N,H,W) numpy -> float (N,1,H/pool,W/pool) on device, background 0, ~unit scale."""
    x = torch.as_tensor(imgs[:, None], dtype=torch.float32, device=device)
    x = F.avg_pool2d(x, cfg.pool) if cfg.pool > 1 else x
    return (x - 128.0) / 128.0


def crop(x, size, dy=None, dx=None):
    """Center crop; optional per-sample integer offsets (vectorised gather)."""
    B, _, H, W = x.shape
    oy, ox = (H - size) // 2, (W - size) // 2
    if dy is None:
        return x[..., oy:oy + size, ox:ox + size]
    ar = torch.arange(size, device=x.device)
    iy = (oy + dy)[:, None] + ar          # (B, size)
    ix = (ox + dx)[:, None] + ar
    b = torch.arange(B, device=x.device)[:, None, None]
    return x[b, 0, iy[:, :, None], ix[:, None, :]].unsqueeze(1)


def augment(x, cfg):
    B = x.shape[0]
    dev = x.device
    dy = torch.randint(-cfg.shift, cfg.shift + 1, (B,), device=dev)
    dx = torch.randint(-cfg.shift, cfg.shift + 1, (B,), device=dev)
    x = crop(x, cfg.crop, dy, dx)
    # dihedral group: random rot90 + flip
    k = int(torch.randint(0, 4, (1,)))
    x = torch.rot90(x, k, (2, 3))
    if torch.rand(1) < 0.5:
        x = torch.flip(x, (3,))
    c = torch.empty(B, 1, 1, 1, device=dev).uniform_(*cfg.contrast)
    b = torch.empty(B, 1, 1, 1, device=dev).uniform_(-cfg.brightness, cfg.brightness)
    s = torch.empty(B, 1, 1, 1, device=dev).uniform_(0, cfg.noise)
    return x * c + b + torch.randn_like(x) * s


def dihedral(x):
    for k in range(4):
        r = torch.rot90(x, k, (2, 3))
        yield r
        yield torch.flip(r, (3,))


@torch.no_grad()
def predict(model, X, cfg, bs=64):
    model.eval()
    out = []
    for i in range(0, len(X), bs):
        x = crop(X[i:i + bs], cfg.crop)
        views = list(dihedral(x)) if cfg.tta else [x]
        with torch.autocast("cuda", enabled=cfg.amp and x.is_cuda):
            p = torch.stack([model(v).float() for v in views]).mean(0)
        out.append(p)
    return torch.cat(out).cpu().numpy() * Z_SCALE


torch.backends.cudnn.benchmark = True


def train(X_train, z_train, cfg, seed=0, device="cuda"):
    """X_train: output of prepare(), already on device. Fixed schedule, no
    early stopping (there is no validation set we could use without peeking)."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = DefocusNet().to(device)   # note: channels_last was 4x slower on the 3050 Ti
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.wd)
    n = len(X_train)
    steps = cfg.epochs * int(np.ceil(n / cfg.batch))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg.lr, total_steps=steps, pct_start=0.15)
    scaler = torch.amp.GradScaler(enabled=cfg.amp)
    y = torch.as_tensor(z_train / Z_SCALE, dtype=torch.float32, device=device)
    for ep in range(cfg.epochs):
        model.train()
        perm = torch.randperm(n, device=device)
        for i in range(0, n, cfg.batch):
            idx = perm[i:i + cfg.batch]
            if len(idx) < 2:
                continue
            x = augment(X_train[idx], cfg)
            with torch.autocast("cuda", enabled=cfg.amp):
                loss = F.smooth_l1_loss(model(x).float(), y[idx], beta=0.1)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
    return model
