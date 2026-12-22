"""Kern gegen die Handrechnung in Brüchen: Werte, Schätzwerte, gierige Wahl, die drei Fälle und die Vorzeichenregel."""

from fractions import Fraction as F

import pytest

import gia_constants as C
import gia_mdp as M

ABSEITS = C.FAELLE[C.ABSEITS]
PENDELN = C.FAELLE[C.PENDELN]
ZWEI = C.FAELLE[C.ZWEI]


def test_die_drei_faelle_haben_die_belohnungen_des_plans():
    assert (ABSEITS.a, ABSEITS.b, ABSEITS.c, ABSEITS.d) == (1, -1, -1, 3)
    assert (PENDELN.a, PENDELN.b, PENDELN.c, PENDELN.d) == (-1, 1, -1, 3)
    assert (ZWEI.a, ZWEI.b, ZWEI.c, ZWEI.d) == (1, 0, 1, 2)


def test_werte_im_hauptfall_links_null_rechts_zwei():
    assert M.wahre_werte(ABSEITS) == {"B": 1 + (-1), "D": -1, "C": -1 + 3, "E": 3}
    assert M.guete(ABSEITS, M.LINKS) == 0 and M.guete(ABSEITS, M.RECHTS) == 2
    assert M.beste_politiken(ABSEITS) == (M.RECHTS,)
    assert M.wert_a(ABSEITS, 0.25) == 0.75 * 0 + 0.25 * 2


def test_besuche_und_gruppen():
    d = M.besuche(0.25)
    assert d == {"A": 1.0, "B": 0.75, "C": 0.25, "D": 0.75, "E": 0.25}
    g = M.gruppen(M.GETEILT)
    assert g["B"] == g["E"] and g["C"] == g["D"] and len({g[s] for s in "ABCDE"}) == 3
    assert len(set(M.gruppen(M.TABELLE).values())) == 5


@pytest.mark.parametrize("rho", [F(1, 200), F(1, 4), F(1, 2), F(3, 4), F(199, 200)])
def test_schaetzwerte_sind_die_gewichteten_mittel(rho):
    v = M.wahre_werte(ABSEITS)
    be = ((1 - rho) * F(v["B"]) + rho * F(v["E"])) / ((1 - rho) + rho)
    cd = (rho * F(v["C"]) + (1 - rho) * F(v["D"])) / ((1 - rho) + rho)
    hut = M.schaetzung(ABSEITS, float(rho), M.GETEILT)
    assert hut["B"] == hut["E"] == pytest.approx(float(be), abs=1e-12)
    assert hut["C"] == hut["D"] == pytest.approx(float(cd), abs=1e-12)
    assert hut["A"] == pytest.approx(float(F(v["B"]) * (1 - rho) + F(v["C"]) * rho), abs=1e-12)


def test_tabelle_trifft_die_wahren_werte_und_laesst_unbesuchtes_leer():
    hut = M.schaetzung(ABSEITS, 0.3, M.TABELLE)
    assert [hut[s] for s in "BCDE"] == [0, 2, -1, 3]
    leer = M.schaetzung(ABSEITS, 0.0, M.TABELLE)
    assert leer["C"] is None and leer["E"] is None and leer["B"] == 0
    assert M.abstand(ABSEITS, 0.0, M.TABELLE) is None and M.gierig(None) is None


def test_im_hauptfall_ist_der_schaetzwert_links_fuer_jede_weiche_politik_um_eins_hoeher():
    for rho in (0.0, 0.005, 0.25, 0.5, 0.75, 0.995, 1.0):
        assert M.abstand(ABSEITS, rho, M.GETEILT) == pytest.approx(-1.0, abs=1e-12)


def test_im_hauptfall_fuehren_beide_starts_zu_links_der_schlechteren():
    for start in (M.LINKS, M.RECHTS):
        _, ende, politik = M.verlauf(ABSEITS, start, M.GETEILT, C.EPS)
        assert (ende, politik) == (M.FIXPUNKT, M.LINKS)
    assert M.guete(ABSEITS, M.LINKS) < M.guete(ABSEITS, M.RECHTS)


def test_pendelfall_wechselt_und_hat_bei_rho_einhalb_einen_gleichstand():
    runden, ende, politik = M.verlauf(PENDELN, M.LINKS, M.GETEILT, C.EPS)
    assert ende == M.PENDELT and politik is None
    assert [(r.politik, r.naechste) for r in runden] == [(M.LINKS, M.RECHTS), (M.RECHTS, M.LINKS)]
    assert M.abstand(PENDELN, 0.5, M.GETEILT) == pytest.approx(0.0, abs=1e-12)
    assert M.gierig(M.abstand(PENDELN, 0.5, M.GETEILT)) is None


def test_zwei_fixpunkte_wo_man_startet_bleibt_man():
    for start in (M.LINKS, M.RECHTS):
        runden, ende, politik = M.verlauf(ZWEI, start, M.GETEILT, C.EPS)
        assert (ende, politik, len(runden)) == (M.FIXPUNKT, start, 1)


def test_mit_tabelle_finden_alle_faelle_von_jedem_start_die_bessere_politik():
    for fall in (ABSEITS, PENDELN, ZWEI):
        for start in (M.LINKS, M.RECHTS):
            _, ende, politik = M.verlauf(fall, start, M.TABELLE, C.EPS)
            assert ende == M.FIXPUNKT and politik in M.beste_politiken(fall)


def test_vorzeichenregel_im_grenzfall_ohne_erkundung_ueber_das_ganze_raster():
    """Links bleibt bei sich genau bei a > 0, rechts genau bei c > 0 (ρ = 0 und ρ = 1)."""
    raster = (-3, -1, 1, 2)
    for a in raster:
        for b in raster:
            for c in raster:
                for d in raster:
                    fall = M.Fall(a, b, c, d)
                    assert (M.gierig(M.abstand(fall, 0.0, M.GETEILT)) == M.LINKS) == (a > 0)
                    assert (M.gierig(M.abstand(fall, 1.0, M.GETEILT)) == M.RECHTS) == (c > 0)


def test_mit_epsilon_gilt_die_schwelle_a_gegen_c_und_die_regel_nicht_bei_a_null():
    """Für ε > 0 entscheidet bei a = 0 die Erkundung: die Regel „links bleibt genau bei a > 0“ gilt nur im Grenzfall."""
    fall = M.Fall(0, -1, -1, 3)
    assert M.abstand(fall, 0.0, M.GETEILT) == 0.0
    assert M.abstand(fall, 0.005, M.GETEILT) == pytest.approx(0.005 * -1)
    _, ende, politik = M.verlauf(fall, M.LINKS, M.GETEILT, C.EPS)
    assert (ende, politik) == (M.FIXPUNKT, M.LINKS)          # a = 0, trotzdem bleibt links bei sich
    # allgemeine Schwelle: links gewählt bleibt links, wenn (1 − ε/2) a > (ε/2) c
    for a, c, eps in ((0.001, 3, 0.01), (0.02, 3, 0.01), (-0.001, -3, 0.01), (1, 2, 0.5), (0.5, 3, 0.5), (1, 2, 1.0)):
        fall = M.Fall(a, -1, c, 3)
        links_bleibt = M.naechste_politik(fall, M.LINKS, M.GETEILT, eps) == M.LINKS
        assert links_bleibt == ((1 - eps / 2) * a > (eps / 2) * c), (a, c, eps)


def test_klassen_des_feldes_im_ganzen_raster():
    """Bei |a|, |c| ≥ 1 und ε = 0,01 stimmt die Klasse mit den Vorzeichen überein; „abseits“ genau bei a > 0, c < 0, rechts besser."""
    for a in range(-3, 4):
        for c in range(-3, 4):
            fall = M.Fall(a, C.FELD_B, c, C.FELD_D)
            k = M.klasse(fall, M.GETEILT, C.EPS)
            links, rechts = a - 1, c + 3
            if a == 0 or c == 0:
                assert k == M.KLASSE_GLEICHSTAND
            elif a > 0 and c > 0:
                assert k == M.KLASSE_ZWEI
            elif a < 0 and c < 0:
                assert k == M.KLASSE_PENDELN
            elif links == rechts:
                assert k == M.KLASSE_BESTE                     # gleich gut: jede Politik ist beste
            elif a > 0:                                        # alles endet links
                assert k == (M.KLASSE_BESTE if links > rechts else M.KLASSE_ABSEITS)
            else:                                              # alles endet rechts
                assert k == (M.KLASSE_BESTE if rechts > links else M.KLASSE_ABSEITS)


def test_gleichstand_ohne_jeden_unterschied():
    fall = M.Fall(0, -1, 0, 3)
    runden, ende, politik = M.verlauf(fall, M.LINKS, M.GETEILT, C.EPS)
    assert (ende, politik, len(runden)) == (M.GLEICHSTAND, None, 1)
    assert M.klasse(fall, M.GETEILT, C.EPS) == M.KLASSE_GLEICHSTAND
    assert M.analysiere(fall, M.GETEILT, C.EPS).gleichstand


def test_schwelle_rho():
    assert M.schwelle_rho(M.Fall(1, 0, 1, 0)) == 0.5
    assert M.schwelle_rho(M.Fall(-1, 0, -3, 0)) == 0.25
    assert M.schwelle_rho(M.Fall(1, 0, -3, 0)) is None          # a, c verschiedenen Vorzeichens: nirgends null in [0, 1]
    assert M.schwelle_rho(M.Fall(1, 0, -1, 0)) is None          # Abstand konstant


def test_raender():
    assert M.raender(ABSEITS, M.GETEILT) == (-1.0, -1.0)
    assert M.raender(PENDELN, M.GETEILT) == (1.0, -1.0)
    assert M.raender(ABSEITS, M.TABELLE) == (2.0, 2.0)
