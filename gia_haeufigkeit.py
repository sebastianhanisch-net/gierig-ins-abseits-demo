"""Zufallsinstanzen und vollständige Aufzählung: wie oft führt gieriges Verbessern mit geteilten Gewichten ins Abseits?

Erzeuger: n Zustände in fester Reihenfolge, je zwei Aktionen, Nachfolger immer weiter hinten (n = Ende), Belohnung ganzzahlig in −2..2,
γ = 1; jeder Zustand gehört zufällig zu einer von g Gruppen. Alles aus SplitMix64 (gia_rng), Zufalls-Seed und Strom fest.

Je Instanz werden alle 2ⁿ Politiken ε-gierig bewertet (exakte Werte, je Gruppe das mit den Besuchen gewichtete Mittel), gierig verbessert
(Belohnung plus geschätzter Wert des Nachfolgers) und die Abläufe von jedem Start verfolgt. Instanzen mit Gleichstand irgendwo werden verworfen.
Eine Politik ist eine Zahl: Bit s = Aktion in Zustand s. Die Güte einer Politik ist der wahre Ertrag der harten Politik ab Zustand 0.
"""

import json
from pathlib import Path

import numpy as np

import gia_rng

SEED = 1
STROM = 38
VERSUCHE = 100_000
EPS = 0.1
BLOCK = 32                       # Zufallszahlen je Instanz (reicht für n <= 6)
ZUSTAENDE = (3, 4, 5, 6)
GRUPPEN = (2, 3, 4)
STUECK = 5000                    # Instanzen je Rechenschritt
TOL = 1e-9
DATEI = Path(__file__).resolve().parent / "gia_haeufigkeit.json"
ZAEHLER = ("gezaehlt", "beste", "mittlere", "schlechteste", "mehrere", "pendeln", "zyklus_oder_mehrere",
           "mehrere_alle", "schlechtere_alle", "darstellbar", "tabelle_beste", "tabelle_gleichstand")


def instanzen(seed: int, n: int, g: int, erste: int, anzahl: int):
    """Instanzen Nummer erste..erste+anzahl−1. Rückgabe (nach (m,n,2), r (m,n,2), gruppe (m,n))."""
    idx = np.arange(erste, erste + anzahl)[:, None] * BLOCK + np.arange(BLOCK)[None, :]
    z = (gia_rng.roh(seed, STROM, 0, idx) >> np.uint64(32)).astype(np.int64)
    s = np.arange(n)
    nach = s[None, :, None] + 1 + z[:, : 2 * n].reshape(anzahl, n, 2) % (n - s)[None, :, None]
    r = z[:, 2 * n: 4 * n].reshape(anzahl, n, 2) % 5 - 2
    return nach, r, z[:, 4 * n: 5 * n] % g


def zulaessig(nach, r, gruppe) -> np.ndarray:
    """Instanzen, die keine Tabelle sind (nicht jeder Zustand allein in seiner Gruppe) und in denen keine zwei Aktionen gleich sind."""
    n = gruppe.shape[1]
    verschieden = 1 + (np.diff(np.sort(gruppe, axis=1), axis=1) != 0).sum(axis=1)
    gleich = ((nach[:, :, 0] == nach[:, :, 1]) & (r[:, :, 0] == r[:, :, 1])).any(axis=1)
    return (verschieden < n) & ~gleich


def politiken(n: int) -> np.ndarray:
    """(2ⁿ, n): Aktion je Zustand, Zeile = Zahl der Politik."""
    return (np.arange(2 ** n)[:, None] >> np.arange(n)[None, :]) & 1


def bewerten(nach, r, p):
    """p (k, n): Wahrscheinlichkeit für Aktion 1. Rückgabe (V, d) der Form (m, n+1, k): wahre Werte und erwartete Besuche ab Zustand 0."""
    m, n = nach.shape[0], nach.shape[1]
    k = p.shape[0]
    v = np.zeros((m, n + 1, k))
    d = np.zeros((m, n + 1, k))
    mm = np.arange(m)
    for s in range(n - 1, -1, -1):
        a = r[:, s, 0][:, None] + v[mm, nach[:, s, 0]]
        b = r[:, s, 1][:, None] + v[mm, nach[:, s, 1]]
        v[:, s] = (1 - p[:, s]) * a + p[:, s] * b
    d[:, 0] = 1.0
    for s in range(n):
        d[mm, nach[:, s, 0]] += d[:, s] * (1 - p[:, s])
        d[mm, nach[:, s, 1]] += d[:, s] * p[:, s]
    return v, d


def schaetzen(v, d, gruppe):
    """Je Gruppe das mit den Besuchen gewichtete Mittel der wahren Werte (Gruppe ohne Besuch: 0). Form (m, n+1, k), Ende = 0."""
    n = gruppe.shape[1]
    hut = np.zeros_like(v)
    for g in range(int(gruppe.max()) + 1):
        maske = (gruppe == g).astype(float)[:, :, None]
        gewicht = (d[:, :n] * maske).sum(axis=1)
        summe = (d[:, :n] * v[:, :n] * maske).sum(axis=1)
        wert = np.divide(summe, gewicht, out=np.zeros_like(summe), where=gewicht > 0)
        hut[:, :n] += maske * wert[:, None, :]
    return hut


def gierig_machen(nach, r, hut):
    """Rückgabe (naechste (m, k), gleichstand (m, n, k)): je Politik die gierige Antwort und wo sie unentschieden ist."""
    m, n = nach.shape[0], nach.shape[1]
    mm = np.arange(m)[:, None]
    q0 = r[:, :, 0][:, :, None] + hut[mm, nach[:, :, 0]]
    q1 = r[:, :, 1][:, :, None] + hut[mm, nach[:, :, 1]]
    naechste = ((q1 > q0) << np.arange(n)[None, :, None]).sum(axis=1)
    return naechste, np.abs(q0 - q1) < TOL


def ablaeufe(naechste):
    """Von jedem Start aus 2ⁿ Schritte: Rückgabe (ziel (m, k), fest (m, k)): Endpolitik und ob sie bei sich bleibt."""
    k = naechste.shape[1]
    cur = np.broadcast_to(np.arange(k), naechste.shape)
    for _ in range(k):
        cur = np.take_along_axis(naechste, cur, axis=1)
    return cur, np.take_along_axis(naechste, cur, axis=1) == cur


def verschiedene_ziele(ziel, fest) -> np.ndarray:
    """Zahl verschiedener Fixpunkte je Instanz."""
    t = np.sort(np.where(fest, ziel, -1), axis=1)
    neu = (t[:, 1:] != t[:, :-1]) & (t[:, 1:] >= 0)
    return neu.sum(axis=1) + (t[:, 0] >= 0)


def waehlbar(nach, r, gruppe, beste) -> bool:
    """Gibt es irgendwelche Gruppenwerte, mit denen gierig (ohne Gleichstand) eine der Politiken in `beste` herauskommt?

    Exakt über Differenzbedingungen: je Zustand w(Gruppe des anderen Nachfolgers) − w(Gruppe des gewählten) < r(gewählt) − r(anderer), Ende
    hat den Wert 0. Strikte Bedingungen mit ganzzahligen Schranken sind lösbar, wenn kein Kreis Summe ≤ 0 hat; geprüft mit Floyd-Warshall
    auf den Gewichten L·k − 1 (L größer als die Zahl der Bedingungen)."""
    n = len(gruppe)
    ende = -1                                                 # Knoten für den Wert 0; kein Zusammenfallen mit Gruppennummern (auch g > n)
    knoten = lambda s: ende if s == n else gruppe[s]
    skala = n + 2
    for politik in beste:
        d = {}
        for s in range(n):
            a = (politik >> s) & 1
            o = 1 - a
            x, y = knoten(nach[s][o]), knoten(nach[s][a])     # w[x] − w[y] < r[a] − r[o]
            gewicht = skala * int(r[s][a] - r[s][o]) - 1
            if gewicht < d.get((y, x), 10 ** 9):
                d[(y, x)] = gewicht
        namen = sorted({p for kante in d for p in kante})
        weit = {(u, v): (0 if u == v else 10 ** 9) for u in namen for v in namen}
        for kante, w in d.items():
            weit[kante] = min(weit[kante], w)
        for mitte in namen:
            for u in namen:
                for v in namen:
                    if weit[u, mitte] + weit[mitte, v] < weit[u, v]:
                        weit[u, v] = weit[u, mitte] + weit[mitte, v]
        if all(weit[u, u] >= 0 for u in namen):
            return True
    return False


def auswerten(nach, r, gruppe, eps: float):
    """Alle Politiken aller Instanzen: (naechste, gleichstand je Instanz, güte der harten Politiken)."""
    pol = politiken(nach.shape[1])
    v, d = bewerten(nach, r, eps / 2 + (1 - eps) * pol)
    naechste, gleich = gierig_machen(nach, r, schaetzen(v, d, gruppe))
    harte, _ = bewerten(nach, r, pol.astype(float))
    return naechste, gleich.any(axis=(1, 2)), harte[:, 0]


def tabelle_auswerten(nach, r, eps: float):
    """Dieselbe Rechnung mit einem Gewicht je Zustand. Gleichstand zählt nur an erreichbaren Zuständen (sonst Aktion 0)."""
    n = nach.shape[1]
    pol = politiken(n)
    v, d = bewerten(nach, r, eps / 2 + (1 - eps) * pol)
    naechste, gleich = gierig_machen(nach, r, v)              # Tabelle: Schätzwert = wahrer Wert
    erreichbar = d[:, :n] > 0
    return naechste, (gleich & erreichbar).any(axis=(1, 2))


def zaehle(n: int, g: int, versuche: int = VERSUCHE, seed: int = SEED, eps: float = EPS, mit_tabelle: bool = True) -> dict:
    """Zählt über `versuche` Instanzen. `gezaehlt` = ohne Gleichstand und mit verschieden guten Politiken (Nenner aller Anteile).

    Ausschließende Klassen: beste, mittlere, schlechteste (alle Starts in einer Politik), mehrere (verschiedene Fixpunkte je Start, ohne
    Pendeln), pendeln. Daneben, wie in der Vormessung gezählt: mehrere_alle (auch mit Pendeln bei anderem Start) und darstellbar
    (schlechteste, obwohl passende Gruppenwerte die beste Politik ergäben)."""
    summe = dict.fromkeys(ZAEHLER, 0)
    for erste in range(0, versuche, STUECK):
        anzahl = min(STUECK, versuche - erste)
        nach, r, gruppe = instanzen(seed, n, g, erste, anzahl)
        maske = zulaessig(nach, r, gruppe)
        nach, r, gruppe = nach[maske], r[maske], gruppe[maske]
        naechste, gleich, guete = auswerten(nach, r, gruppe, eps)
        bester, schlechtester = guete.max(axis=1), guete.min(axis=1)
        zaehlen = ~gleich & (bester - schlechtester >= TOL)
        nach, r, gruppe, naechste, guete = nach[zaehlen], r[zaehlen], gruppe[zaehlen], naechste[zaehlen], guete[zaehlen]
        bester, schlechtester = bester[zaehlen], schlechtester[zaehlen]
        m = len(nach)
        ziel, fest = ablaeufe(naechste)
        zyklus = ~fest.all(axis=1)
        anzahl_ziele = verschiedene_ziele(ziel, fest)
        eine = ~zyklus & (anzahl_ziele == 1)
        ende = ziel[:, 0]
        guete_ende = guete[np.arange(m), ende]
        ist_beste = eine & (guete_ende >= bester - TOL)
        ist_schlechteste = eine & (np.abs(guete_ende - schlechtester) < TOL)
        summe["gezaehlt"] += m
        summe["beste"] += int(ist_beste.sum())
        summe["schlechteste"] += int(ist_schlechteste.sum())
        summe["mittlere"] += int((eine & ~ist_beste & ~ist_schlechteste).sum())
        summe["mehrere"] += int((~zyklus & (anzahl_ziele > 1)).sum())
        summe["pendeln"] += int(zyklus.sum())
        summe["mehrere_alle"] += int((anzahl_ziele > 1).sum())
        summe["zyklus_oder_mehrere"] += int((zyklus | (anzahl_ziele > 1)).sum())
        summe["schlechtere_alle"] += int((eine & ~ist_beste).sum())
        for i in np.flatnonzero(ist_schlechteste):
            beste = np.flatnonzero(guete[i] >= bester[i] - TOL)
            summe["darstellbar"] += waehlbar(nach[i].tolist(), r[i].tolist(), gruppe[i].tolist(), [int(x) for x in beste])
        if mit_tabelle and m:
            t_naechste, t_gleich = tabelle_auswerten(nach, r, eps)
            t_ziel, t_fest = ablaeufe(t_naechste)
            t_guete = np.take_along_axis(guete, t_ziel, axis=1)
            t_beste = ~t_gleich & (t_fest & (t_guete >= bester[:, None] - TOL)).all(axis=1)
            summe["tabelle_beste"] += int(t_beste.sum())
            summe["tabelle_gleichstand"] += int(t_gleich.sum())
    return summe


def alle_zellen(versuche: int = VERSUCHE, seed: int = SEED, eps: float = EPS) -> dict:
    return {f"{n}-{g}": zaehle(n, g, versuche, seed, eps) for n in ZUSTAENDE for g in GRUPPEN}


def lade_tabelle(datei: Path = DATEI) -> dict:
    return json.loads(Path(datei).read_text(encoding="utf-8"))


# --- Das gefundene Beispiel ----------------------------------------------------------------------------------------------------------------

BEISPIEL_NUMMER = 93899
BEISPIEL_N = 4
BEISPIEL_G = 3


def beispiel(nummer: int = BEISPIEL_NUMMER, n: int = BEISPIEL_N, g: int = BEISPIEL_G):
    """Instanz `nummer` als Listen (nach, r, gruppe)."""
    nach, r, gruppe = instanzen(SEED, n, g, nummer, 1)
    return nach[0].tolist(), r[0].tolist(), gruppe[0].tolist()


def beispiel_auswertung(eps: float = EPS, tabelle: bool = False) -> dict:
    """Jede Startpolitik des Beispiels bis zum Ende verfolgt: je Start (Endpolitik oder None, Güte)."""
    nach, r, gruppe = beispiel()
    n = len(gruppe)
    if tabelle:
        gruppe = list(range(n))
    nach, r, gr = np.array([nach]), np.array([r]), np.array([gruppe])
    naechste, _, guete = auswerten(nach, r, gr, eps)
    ziel, fest = ablaeufe(naechste)
    return {
        "guete": guete[0].tolist(),
        "naechste": naechste[0].tolist(),
        "ziel": [int(ziel[0, s]) if fest[0, s] else None for s in range(2 ** n)],
    }
