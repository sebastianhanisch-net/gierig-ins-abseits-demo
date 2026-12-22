"""Erzeugt gia_haeufigkeit.json (E4): zählt je Zustandszahl n und Gruppenzahl g über 100 000 Zufallsinstanzen.

    python tools/baue_haeufigkeit.py            # schreiben
    python tools/baue_haeufigkeit.py --check    # neu rechnen und mit der Datei vergleichen (Abbruchcode 1 bei Abweichung)

Die Datei enthält außer dem Hauptlauf (Zufalls-Seed 1, ε = 0,1) zwei Gegenproben: einen zweiten Zufalls-Seed und andere ε für n = 4, g = 3.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gia_haeufigkeit as H  # noqa: E402

ZWEITER_SEED = 2
ANDERE_EPS = (0.01, 0.3)


def rechne() -> dict:
    daten = {"seed": H.SEED, "strom": H.STROM, "versuche": H.VERSUCHE, "eps": H.EPS, "zellen": H.alle_zellen()}
    daten["zweiter_seed"] = {"seed": ZWEITER_SEED, "zellen": H.alle_zellen(seed=ZWEITER_SEED)}
    daten["andere_eps"] = {str(e): H.zaehle(H.BEISPIEL_N, H.BEISPIEL_G, eps=e) for e in ANDERE_EPS}
    return daten


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    start = time.perf_counter()
    daten = rechne()
    print(f"Rechenzeit {time.perf_counter() - start:.1f} s")
    if args.check:
        gleich = H.lade_tabelle() == daten
        print("gia_haeufigkeit.json stimmt" if gleich else "ABWEICHUNG von gia_haeufigkeit.json")
        return 0 if gleich else 1
    H.DATEI.write_text(json.dumps(daten, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {H.DATEI}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
