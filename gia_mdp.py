"""Kern: die Welt mit fünf Zuständen (Aufbau nach Young und Sutton 2020; Belohnungen siehe gia_constants.FAELLE).

In A wählt man links (B, dann D) oder rechts (C, dann E), danach ist alles fest. B und E teilen ein Gewicht, C und D teilen eines, A hat ein eigenes.
Bewerten heißt: gewichtete kleinste Quadrate mit der Besuchsverteilung der Politik (ohne Stichproben, ohne Bootstrapping). Verbessern heißt:
ein Schritt Vorausschau mit bekanntem Modell. Eine Politik ist hier nur die Wahl in A: 0 = links, 1 = rechts. Weich (ε-gierig) heißt:
rechts mit Wahrscheinlichkeit ρ = ε/2 (links gewählt) oder ρ = 1 − ε/2 (rechts gewählt).
"""

from dataclasses import dataclass

LINKS, RECHTS = 0, 1
NAMEN = ("links", "rechts")
ZUSTAENDE = ("A", "B", "C", "D", "E")
GLEICHSTAND_TOLERANZ = 1e-12

GETEILT, TABELLE = "geteilt", "tabelle"
MERKMALE = (GETEILT, TABELLE)
MERKMAL_NAMEN = {GETEILT: "geteilte Gewichte", TABELLE: "Tabelle (ein Gewicht je Zustand)"}


@dataclass(frozen=True)
class Fall:
    """Belohnungen auf den Pfaden: B→D (a), D→Ende (b), C→E (c), E→Ende (d). Die Belohnung beim Verlassen von A ist 0."""
    a: float
    b: float
    c: float
    d: float


def wahre_werte(fall: Fall) -> dict:
    """Wahrer Wert von B, C, D, E (von dort aus sind alle Wege fest)."""
    return {"B": fall.a + fall.b, "C": fall.c + fall.d, "D": fall.b, "E": fall.d}


def wert_a(fall: Fall, rho: float) -> float:
    v = wahre_werte(fall)
    return (1 - rho) * v["B"] + rho * v["C"]


def rho_der_politik(politik: int, eps: float) -> float:
    """Wahrscheinlichkeit für rechts bei ε-gierigem Handeln um die Politik herum."""
    return 1 - eps / 2 if politik == RECHTS else eps / 2


def besuche(rho: float) -> dict:
    """Erwartete Besuche je Episode (Start in A)."""
    return {"A": 1.0, "B": 1.0 - rho, "C": rho, "D": 1.0 - rho, "E": rho}


def gruppen(merkmale: str) -> dict:
    """Zustand -> Gewichtsname."""
    if merkmale == TABELLE:
        return {s: s for s in ZUSTAENDE}
    return {"A": "A", "B": "BE", "C": "CD", "D": "CD", "E": "BE"}


def schaetzung(fall: Fall, rho: float, merkmale: str) -> dict:
    """Gewichtete kleinste Quadrate bei Gruppenmerkmalen: je Gruppe das mit den Besuchen gewichtete Mittel der wahren Werte.
    Ein nie besuchter Zustand mit eigenem Gewicht hat keinen Schätzwert (None)."""
    v = wahre_werte(fall)
    v["A"] = wert_a(fall, rho)
    d = besuche(rho)
    g = gruppen(merkmale)
    summe, gewicht = {}, {}
    for s in ZUSTAENDE:
        summe[g[s]] = summe.get(g[s], 0.0) + d[s] * v[s]
        gewicht[g[s]] = gewicht.get(g[s], 0.0) + d[s]
    return {s: (summe[g[s]] / gewicht[g[s]] if gewicht[g[s]] > 0 else None) for s in ZUSTAENDE}


def abstand(fall: Fall, rho: float, merkmale: str):
    """Schätzwert rechts minus Schätzwert links (q(rechts) − q(links)); positiv heißt: gierig wählt rechts. None, falls unbestimmt."""
    hut = schaetzung(fall, rho, merkmale)
    if hut["B"] is None or hut["C"] is None:
        return None
    return hut["C"] - hut["B"]


def raender(fall: Fall, merkmale: str) -> tuple:
    """Abstand an den beiden Rändern ρ = 0 und ρ = 1. Bei der Tabelle ist er für jedes ρ in (0, 1) derselbe (an den Rändern ist ein
    Zustand unbesucht), darum dort ρ = 0,5."""
    rho0, rho1 = (0.0, 1.0) if merkmale == GETEILT else (0.5, 0.5)
    return abstand(fall, rho0, merkmale), abstand(fall, rho1, merkmale)


def gierig(delta):
    """Gierige Wahl zum Abstand: RECHTS, LINKS oder None (Gleichstand oder unbestimmt)."""
    if delta is None or abs(delta) < GLEICHSTAND_TOLERANZ:
        return None
    return RECHTS if delta > 0 else LINKS


def naechste_politik(fall: Fall, politik: int, merkmale: str, eps: float):
    return gierig(abstand(fall, rho_der_politik(politik, eps), merkmale))


@dataclass(frozen=True)
class Runde:
    """Eine Runde: bewertete Politik, ρ, wahre Werte, Schätzwerte, Abstand und die daraus gierig gewählte Politik (None: Gleichstand)."""
    nummer: int
    politik: int
    rho: float
    werte: dict
    schaetz: dict
    delta: float | None
    naechste: int | None


FIXPUNKT, PENDELT, GLEICHSTAND = "fixpunkt", "pendelt", "gleichstand"


def verlauf(fall: Fall, start: int, merkmale: str, eps: float):
    """Abwechselnd bewerten und gierig werden, bis die Politik bei sich bleibt, sich wiederholt oder ein Gleichstand auftritt.

    Rückgabe (runden, ende, endpolitik): ende ist FIXPUNKT, PENDELT oder GLEICHSTAND; endpolitik nur beim Fixpunkt."""
    runden, gesehen, politik = [], [], start
    while True:
        rho = rho_der_politik(politik, eps)
        werte = wahre_werte(fall)
        werte["A"] = wert_a(fall, rho)
        delta = abstand(fall, rho, merkmale)
        neu = gierig(delta)
        runden.append(Runde(len(runden) + 1, politik, rho, werte, schaetzung(fall, rho, merkmale), delta, neu))
        gesehen.append(politik)
        if neu is None:
            return runden, GLEICHSTAND, None
        if neu == politik:
            return runden, FIXPUNKT, politik
        if neu in gesehen:
            return runden, PENDELT, None
        politik = neu


def guete(fall: Fall, politik: int) -> float:
    """Wahrer Ertrag der harten Politik ab A."""
    v = wahre_werte(fall)
    return v["C"] if politik == RECHTS else v["B"]


def beste_politiken(fall: Fall) -> tuple:
    beste = max(guete(fall, LINKS), guete(fall, RECHTS))
    return tuple(p for p in (LINKS, RECHTS) if guete(fall, p) == beste)


@dataclass(frozen=True)
class Analyse:
    """Beide Startpolitiken auf einmal: je Start (ende, endpolitik)."""
    ergebnis: dict   # Start -> (ende, endpolitik)

    @property
    def endpolitiken(self) -> tuple:
        return tuple(sorted({p for e, p in self.ergebnis.values() if e == FIXPUNKT}))

    @property
    def pendelt(self) -> bool:
        return any(e == PENDELT for e, _ in self.ergebnis.values())

    @property
    def gleichstand(self) -> bool:
        return any(e == GLEICHSTAND for e, _ in self.ergebnis.values())


def analysiere(fall: Fall, merkmale: str, eps: float) -> Analyse:
    res = {}
    for start in (LINKS, RECHTS):
        _, ende, politik = verlauf(fall, start, merkmale, eps)
        res[start] = (ende, politik)
    return Analyse(res)


# --- Feld der vier Fälle (E3) ------------------------------------------------------------------------------------------------------------------

KLASSE_ABSEITS = "abseits"                # alles endet in der schlechteren Politik
KLASSE_BESTE = "beste"                    # alles endet in einer besten Politik
KLASSE_ZWEI = "zwei"                      # zwei Fixpunkte, je nach Start
KLASSE_PENDELN = "pendeln"
KLASSE_GLEICHSTAND = "gleichstand"
KLASSEN = (KLASSE_BESTE, KLASSE_ABSEITS, KLASSE_ZWEI, KLASSE_PENDELN, KLASSE_GLEICHSTAND)


def klasse(fall: Fall, merkmale: str, eps: float) -> str:
    """Ausgang beider Starts zusammengefasst. a = 0 oder c = 0 gilt als Gleichstand (ohne Erkundung ist dann mindestens eine Politik unentschieden)."""
    if merkmale == GETEILT and (fall.a == 0 or fall.c == 0):
        return KLASSE_GLEICHSTAND
    an = analysiere(fall, merkmale, eps)
    if an.gleichstand:
        return KLASSE_GLEICHSTAND
    if an.pendelt:
        return KLASSE_PENDELN
    if len(an.endpolitiken) == 2:
        return KLASSE_ZWEI
    return KLASSE_BESTE if an.endpolitiken[0] in beste_politiken(fall) else KLASSE_ABSEITS


def schwelle_rho(fall: Fall):
    """ρ in [0, 1], an dem der Abstand der geteilten Gewichte null ist: ρ·c = (1 − ρ)·a, also ρ = a / (a + c). None, falls keine oder jedes ρ."""
    if fall.a + fall.c == 0:
        return None
    rho = fall.a / (fall.a + fall.c)
    return rho if 0 <= rho <= 1 else None
