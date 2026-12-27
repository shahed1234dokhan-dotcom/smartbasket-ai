"""מוסיף את backend/ ו-frontend/ לנתיב החיפוש, כדי שהבדיקות ייבאו את smartbasket ואת ui_advice."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "backend", ROOT / "frontend"):
    sys.path.insert(0, str(folder))
