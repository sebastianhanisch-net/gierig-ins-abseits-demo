"""Orakel mit anderem Rechenweg als der Kern (ORACLE-PLAYBOOK).

Kern (gia_mdp): Gruppenmittel in geschlossener Form. Orakel: das volle MDP als Übergangsmatrix, wahre Werte und Besuche aus linearen
Gleichungssystemen, Gewichte aus den Normalgleichungen Φᵀ D Φ w = Φᵀ D v, alles in exakten Brüchen; die gierige Wahl und alle Abläufe per
Vollaufzählung."""

from fractions import Fraction as F
from itertools import product

import pytest

import gia_constants as C
import gia_mdp as M

A, B, CC, D, E = range(5)
NAME = {A: "A", B: "B", CC: "C", D: "D", E: "E"}
ZUSTAND = {v: k for k, v in NAME.items()}


def loese(matrix, rechts):
    """Gauß mit Brüchen (quadratisch, regulär)."""
    n = len(rechts)
    m = [[F(x) for x in zeile] + [F(rechts[i])] for i, zeile in enumerate(matrix)]
    for k in range(n):
        p = next(i for i in range(k, n) if m[i][k] != 0)
        m[k], m[p] = m[p], m[k]
        m[k] = [x / m[k][k] for x in m[k]]
        for i in range(n):
            if i != k and m[i][k] != 0:
                m[i] = [a - m[i][k] * c for a, c in zip(m[i], m[k])]
    return [m[i][n] for i in range(n)]


def mdp(fall, rho):
    """Übergangsmatrix P und Belohnungsvektor r der weichen Politik (rechts mit ρ)."""
    p = [[F(0)] * 5 for _ in range(5)]
    r = [F(0)] * 5
    p[A][B], p[A][CC] = 1 - rho, rho
    p[B][D] = F(1)
    r[B] = F(fall.a)
    r[D] = F(fall.b)
    p[CC][E] = F(1)
    r[CC] = F(fall.c)
    r[E] = F(fall.d)
    return p, r


def orakel(fall, rho, merkmale):
    """(wahre Werte, Schätzwerte) je Zustand; Schätzwert None, wenn die Gewichtsspalte nie besucht wird."""
    p, r = mdp(fall, rho)
    v = loese([[F(int(i == j)) - p[i][j] for j in range(5)] for i in range(5)], r)
    d = loese([[F(int(i == j)) - p[j][i] for j in range(5)] for i in range(5)], [F(int(i == A)) for i in range(5)])
    if merkmale == M.GETEILT:
        spalten = {A: 0, B: 1, E: 1, CC: 2, D: 2}
    else:
        spalten = {s: s for s in range(5)}
    k = 1 + max(spalten.values())
    phi = [[F(int(spalten[s] == j)) for j in range(k)] for s in range(5)]
    benutzt = [j for j in range(k) if sum(d[s] * phi[s][j] for s in range(5)) > 0]
    links = [[sum(d[s] * phi[s][i] * phi[s][j] for s in range(5)) for j in benutzt] for i in benutzt]
    rechts = [sum(d[s] * phi[s][i] * v[s] for s in range(5)) for i in benutzt]
    w = dict(zip(benutzt, loese(links, rechts)))
    hut = [w.get(spalten[s]) for s in range(5)]
    return v, hut


FAELLE = list(C.FAELLE.values()) + [M.Fall(*x) for x in product((-3, -1, 2), (-1, 0), (-2, 1), (0, 3))]
RHOS = (F(1, 200), F(1, 4), F(1, 2), F(199, 200))


@pytest.mark.parametrize("merkmale", M.MERKMALE)
def test_schaetzwerte_und_werte_gegen_die_normalgleichungen(merkmale):
    for fall in FAELLE:
        for rho in RHOS:
            v, hut = orakel(fall, rho, merkmale)
            kern = M.schaetzung(fall, float(rho), merkmale)
            werte = M.wahre_werte(fall)
            werte["A"] = M.wert_a(fall, float(rho))
            for s in range(5):
                assert werte[NAME[s]] == pytest.approx(float(v[s]), abs=1e-12)
                assert kern[NAME[s]] == pytest.approx(float(hut[s]), abs=1e-12)
            assert M.abstand(fall, float(rho), merkmale) == pytest.approx(float(hut[CC] - hut[B]), abs=1e-12)


def test_formel_des_abstands_gegen_das_orakel():
    for fall in FAELLE:
        for rho in RHOS:
            _, hut = orakel(fall, rho, M.GETEILT)
            assert hut[CC] - hut[B] == rho * F(fall.c) - (1 - rho) * F(fall.a)


@pytest.mark.parametrize("merkmale", M.MERKMALE)
def test_ablaeufe_gegen_die_vollaufzaehlung(merkmale):
    """Jede Politik einzeln bewerten (Orakel), gierig machen, und vom Start der Kette folgen; Vergleich mit verlauf()."""
    eps = F(1, 100)
    for fall in FAELLE:
        naechste = {}
        for politik in (M.LINKS, M.RECHTS):
            rho = 1 - eps / 2 if politik == M.RECHTS else eps / 2
            _, hut = orakel(fall, rho, merkmale)
            naechste[politik] = None if hut[CC] == hut[B] else int(hut[CC] > hut[B])
        for start in (M.LINKS, M.RECHTS):
            gesehen, p, ende = [], start, None
            while ende is None:
                gesehen.append(p)
                nx = naechste[p]
                if nx is None:
                    ende = (M.GLEICHSTAND, None)
                elif nx == p:
                    ende = (M.FIXPUNKT, p)
                elif nx in gesehen:
                    ende = (M.PENDELT, None)
                else:
                    p = nx
            assert M.analysiere(fall, merkmale, 0.01).ergebnis[start] == ende, (fall, merkmale, start)


def test_die_regel_a_und_c_gegen_das_orakel_im_grenzfall():
    """Links bleibt bei sich genau bei a > 0, rechts genau bei c > 0, hier mit ρ = 1e-9 statt 0 (Orakel in Brüchen)."""
    winzig = F(1, 10 ** 9)
    for a, c in product((-3, -1, 1, 2), repeat=2):
        fall = M.Fall(a, -1, c, 3)
        _, hut_l = orakel(fall, winzig, M.GETEILT)
        _, hut_r = orakel(fall, 1 - winzig, M.GETEILT)
        assert (hut_l[CC] < hut_l[B]) == (a > 0)
        assert (hut_r[CC] > hut_r[B]) == (c > 0)
