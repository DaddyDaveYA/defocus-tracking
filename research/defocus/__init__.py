"""Research library (experiments only). The tool lives in defocus_z/ at the repo root; cnn, simulate, zcal
and sidecal here re-export it, so experiments and tool share one implementation."""
import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
