"""Orakel für die Zählungen aus Experiment 4: eine Schleife je Instanz und Politik mit anderem Rechenweg als der vektorisierte Kern.

Werte und Besuche aus linearen Gleichungssystemen (statt Rekursion), Schätzwerte aus gewichteten kleinsten Quadraten (statt Gruppenmittel),
Zufallszahlen aus einem reinen Python-SplitMix64, Abläufe mit Merkliste. „Passende Gruppenwerte“ per Rastersuche statt Differenzbedingungen."""

import numpy as np
import pytest

import gia_haeufigkeit as H

MASKE = (1 << 64) - 1


def splitmix_rein(seed: int, idx: int) -> int:
    z = (seed + (idx + 1) * 0x9E3779B97F4A7C15) & MASKE
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASKE
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASKE
    return z ^ (z >> 31)


def instanz_rein(i, n, g):
    z = [splitmix_rein(H.SEED, (H.STROM << 48) | (i * 32 + k)) >> 32 for k in range(32)]
    nach = [[s + 1 + z[2 * s + a] % (n - s) for a in (0, 1)] for s in range(n)]
    r = [[z[2 * n + 2 * s + a] % 5 - 2 for a in (0, 1)] for s in range(n)]
    gruppe = [z[4 * n + s] % g for s in range(n)]
    return nach, r, gruppe


def uebergaenge(nach, r, p):
    n = len(nach)
    m = np.zeros((n, n))
    b = np.zeros(n)
    for s in range(n):
        for a, w in ((0, 1 - p[s]), (1, p[s])):
            b[s] += w * r[s][a]
            if nach[s][a] < n:
                m[s, nach[s][a]] += w
    return m, b


def werte_und_besuche(nach, r, p):
    n = len(nach)
    m, b = uebergaenge(nach, r, p)
    v = np.linalg.solve(np.eye(n) - m, b)
    d = np.linalg.solve(np.eye(n) - m.T, np.eye(n)[0])
    return v, d


def schaetzwerte(nach, r, gruppe, p):
    """Gewichte w = argmin Σ d (V − Φw)², nicht besuchte Gruppen bleiben 0 (kleinste Norm)."""
    v, d = werte_und_besuche(nach, r, p)
    phi = np.zeros((len(v), max(gruppe) + 1))
    phi[np.arange(len(v)), gruppe] = 1.0
    wurzel = np.sqrt(np.clip(d, 0, None))
    w = np.linalg.lstsq(phi * wurzel[:, None], v * wurzel, rcond=None)[0]
    return phi @ w


def gierig_rein(nach, r, hut):
    n = len(nach)
    hut = list(hut) + [0.0]
    neu = []
    for s in range(n):
        q0, q1 = r[s][0] + hut[nach[s][0]], r[s][1] + hut[nach[s][1]]
        if abs(q0 - q1) < 1e-9:
            return None
        neu.append(int(q1 > q0))
    return sum(a << s for s, a in enumerate(neu))


def zaehle_rein(n, g, versuche, eps=0.1):
    """Dieselben Zähler wie H.zaehle (ohne Tabelle und ohne „darstellbar“), in einer Schleife."""
    z = dict.fromkeys(("gezaehlt", "beste", "mittlere", "schlechteste", "mehrere", "pendeln"), 0)
    for i in range(versuche):
        nach, r, gruppe = instanz_rein(i, n, g)
        if len(set(gruppe)) == n or any(nach[s][0] == nach[s][1] and r[s][0] == r[s][1] for s in range(n)):
            continue
        anzahl = 1 << n
        naechste = {}
        for pol in range(anzahl):
            p = [eps / 2 + (1 - eps) * ((pol >> s) & 1) for s in range(n)]
            naechste[pol] = gierig_rein(nach, r, schaetzwerte(nach, r, gruppe, p))
        if any(v is None for v in naechste.values()):
            continue
        j = [werte_und_besuche(nach, r, [(pol >> s) & 1 for s in range(n)])[0][0] for pol in range(anzahl)]
        beste, schlechteste = max(j), min(j)
        if beste - schlechteste < 1e-9:
            continue
        z["gezaehlt"] += 1
        ziele, pendelt = set(), False
        for start in range(anzahl):
            pol, weg = start, []
            while pol not in weg:
                weg.append(pol)
                pol = naechste[pol]
            if naechste[pol] == pol:
                ziele.add(pol)
            else:
                pendelt = True
        if pendelt:
            z["pendeln"] += 1
        elif len(ziele) > 1:
            z["mehrere"] += 1
        else:
            guete = j[ziele.pop()]
            if guete >= beste - 1e-9:
                z["beste"] += 1
            elif abs(guete - schlechteste) < 1e-9:
                z["schlechteste"] += 1
            else:
                z["mittlere"] += 1
    return z


def test_die_zufallsinstanzen_gegen_reines_splitmix():
    for n, g, i in ((3, 2, 0), (4, 3, 93899), (6, 4, 4999)):
        nach, r, gruppe = H.instanzen(H.SEED, n, g, i, 1)
        assert (nach[0].tolist(), r[0].tolist(), gruppe[0].tolist()) == instanz_rein(i, n, g)


@pytest.mark.parametrize("n, g, versuche", [(3, 2, 800), (4, 3, 1200), (5, 3, 300), (6, 4, 150)])
def test_zaehlungen_gegen_die_schleife(n, g, versuche):
    schnell = H.zaehle(n, g, versuche, mit_tabelle=False)
    rein = zaehle_rein(n, g, versuche)
    for k, wert in rein.items():
        assert schnell[k] == wert, (n, g, k)


def test_gierig_endet_auch_bei_der_tabelle_nie_schlechter():
    """Tabelle mit ε = 0,1: in dieser Stichprobe endet jeder Start in einer besten Politik, sonst liegt ein Gleichstand vor (gemessen)."""
    z = H.zaehle(4, 3, 20000)
    assert z["tabelle_beste"] + z["tabelle_gleichstand"] == z["gezaehlt"]


def raster_waehlbar(nach, r, gruppe, beste, grenze=8.0, schritt=0.5):
    werte = np.arange(-grenze, grenze + schritt / 2, schritt)
    zahl_gruppen = max(3, max(gruppe) + 1)
    gitter = np.array(np.meshgrid(*([werte] * zahl_gruppen), indexing="ij")).reshape(zahl_gruppen, -1).T
    hut = np.concatenate([gitter[:, gruppe], np.zeros((len(gitter), 1))], axis=1)
    code = np.zeros(len(gitter), dtype=np.int64)
    ohne_gleichstand = np.ones(len(gitter), dtype=bool)
    for s in range(len(gruppe)):
        q0 = r[s][0] + hut[:, nach[s][0]]
        q1 = r[s][1] + hut[:, nach[s][1]]
        ohne_gleichstand &= np.abs(q0 - q1) > 1e-9
        code |= (q1 > q0).astype(np.int64) << s
    return bool((np.isin(code, list(beste)) & ohne_gleichstand).any())


def test_gruppennummer_gleich_zustandszahl_faellt_nicht_mit_dem_ende_zusammen():
    """Instanz 1746 (n = 3, g = 4): alle drei Zustände in Gruppe Nr. 3; diese darf nicht auf den Wert 0 des Endes gezwungen werden."""
    nach, r, gruppe = H.instanzen(H.SEED, 3, 4, 1746, 1)
    nach, r, gruppe = nach[0].tolist(), r[0].tolist(), gruppe[0].tolist()
    assert (nach, r, gruppe) == ([[2, 3], [2, 2], [3, 3]], [[-2, -1], [-2, 1], [1, 2]], [3, 3, 3])
    assert raster_waehlbar(nach, r, gruppe, [4, 6])
    assert H.waehlbar(nach, r, gruppe, [4, 6])
    assert H.waehlbar(nach, r, [0, 0, 0], [4, 6])


@pytest.mark.parametrize("n, g, anzahl, passend", [(4, 3, 57, 54), (3, 4, 69, 64)])
def test_passende_gruppenwerte_gegen_die_rastersuche(n, g, anzahl, passend):
    """Alle Instanzen, die bei allen Starts in der schlechtesten Politik enden: Differenzbedingungen gegen Raster."""
    nach, r, gruppe = H.instanzen(H.SEED, n, g, 0, H.VERSUCHE)
    maske = H.zulaessig(nach, r, gruppe)
    nach, r, gruppe = nach[maske], r[maske], gruppe[maske]
    naechste, gleich, guete = H.auswerten(nach, r, gruppe, H.EPS)
    ziel, fest = H.ablaeufe(naechste)
    bester, schlechtester = guete.max(axis=1), guete.min(axis=1)
    kandidaten = np.flatnonzero(
        ~gleich & (bester - schlechtester >= 1e-9) & fest.all(axis=1) & (H.verschiedene_ziele(ziel, fest) == 1)
        & (np.abs(guete[np.arange(len(nach)), ziel[:, 0]] - schlechtester) < 1e-9))
    assert len(kandidaten) == anzahl
    ja = 0
    for i in kandidaten:
        beste = [int(p) for p in np.flatnonzero(guete[i] >= bester[i] - 1e-9)]
        genau = H.waehlbar(nach[i].tolist(), r[i].tolist(), gruppe[i].tolist(), beste)
        assert genau == raster_waehlbar(nach[i].tolist(), r[i].tolist(), gruppe[i].tolist(), beste)
        ja += genau
    assert ja == passend
