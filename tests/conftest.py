"""Gemeinsame Hilfen der Tests (DEMO-PLAYBOOK §1b): der Ordner der App auf dem Pfad."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
