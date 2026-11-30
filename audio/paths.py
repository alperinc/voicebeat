"""Where the app's editable files live: next to Voice Beat.exe when frozen, else the project root."""
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
