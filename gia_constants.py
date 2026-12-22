"""Konstanten: die drei Fälle, Regler-Grenzen, Farben und Presets."""

from gia_mdp import GETEILT, LINKS, RECHTS, TABELLE, Fall

# Belohnungen (B→D, D→Ende, C→E, E→Ende). Aufbau nach Young und Sutton (2020); ABSEITS und PENDELN sind ihre Beispiele 1c und 1a,
# ZWEI ist selbst gewählt.
ABSEITS, PENDELN, ZWEI = "abseits", "pendeln", "zwei"
FAELLE = {
    ABSEITS: Fall(1, -1, -1, 3),
    PENDELN: Fall(-1, 1, -1, 3),
    ZWEI: Fall(1, 0, 1, 2),
}
FALL_NAMEN = {ABSEITS: "Ins Abseits", PENDELN: "Pendeln", ZWEI: "Zwei Fixpunkte"}

EPS = 0.01                                   # Vorgabe der Erkundung beim Bewerten
EPS_MIN, EPS_MAX, EPS_SCHRITT = 0.01, 1.0, 0.01
A_MIN, A_MAX = -3, 3                         # Belohnungen B→D und C→E im Feld-Experiment
FELD_B, FELD_D = -1, 3                       # D→Ende und E→Ende im Feld-Experiment (wie im Fall "Ins Abseits")

STARTS = ("links", "rechts")
START_NR = {"links": LINKS, "rechts": RECHTS}
MERKMALE = (GETEILT, TABELLE)

COLOR_BE = "#4c78a8"
COLOR_CD = "#f58518"
COLOR_A = "#9d9d9d"
COLOR_EINZEL = {"B": "#4c78a8", "C": "#f58518", "D": "#54a24b", "E": "#b279a2"}
COLOR_GEWAEHLT = "#2F6B65"
COLOR_SONST = "rgba(150,150,150,0.55)"
COLOR_KLASSEN = {"beste": "#2F6B65", "abseits": "#e45756", "zwei": "#f2cf5b", "pendeln": "#b279a2", "gleichstand": "#bab0ac"}
KLASSEN_NAMEN = {
    "beste": "endet in einer besten Politik",
    "abseits": "endet in der schlechteren",
    "zwei": "zwei Fixpunkte",
    "pendeln": "pendelt",
    "gleichstand": "Gleichstand (a = 0 oder c = 0)",
}

DEFAULT_PRESET = "Ins Abseits (Voreinstellung)"
PRESETS = {
    DEFAULT_PRESET: {"fall": ABSEITS, "merkmale": GETEILT, "start": "rechts"},
    "Pendeln": {"fall": PENDELN, "merkmale": GETEILT, "start": "links"},
    "Zwei Fixpunkte": {"fall": ZWEI, "merkmale": GETEILT, "start": "links"},
    "Gegenprobe: Tabelle": {"fall": ABSEITS, "merkmale": TABELLE, "start": "rechts"},
}
PRESET_HELP = {
    DEFAULT_PRESET: "Geteilte Gewichte; Start rechts. Die Politik wandert nach links, obwohl rechts mehr bringt.",
    "Pendeln": "Geteilte Gewichte; die gierige Politik wechselt zwischen links und rechts.",
    "Zwei Fixpunkte": "Geteilte Gewichte; beide Politiken bleiben bei sich, das Ergebnis hängt am Start.",
    "Gegenprobe: Tabelle": "Dieselben Belohnungen wie in der Voreinstellung, aber ein Gewicht je Zustand.",
}
