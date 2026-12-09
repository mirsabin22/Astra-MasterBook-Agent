import os
from pathlib import Path

# .../dashboard-agent/skill/messaging-dashboard/scripts/_env.py -> parents[3] = dashboard-agent
ROOT = Path(__file__).resolve().parents[3]

def _load():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    os.environ.setdefault("DASH_DATA_DIR", str(ROOT / "data"))

_load()