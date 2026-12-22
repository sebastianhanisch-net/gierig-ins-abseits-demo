"""Jede Zahl der README wird hier nachgerechnet oder gegen die eingefrorenen Häufigkeiten geprüft."""

from pathlib import Path

import numpy as np
import pytest

import gia_constants as C
import gia_haeufigkeit as H
import gia_mdp as M
from gia_visualization import feld_klassen

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
TAB = H.lade_tabelle()


def tsd(k: int) -> str:
    return f"{k:,}".replace(",", " ")


def komma(x: float, stellen: int) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def steht(text: str):
    assert text in README, text


def test_die_drei_faelle_und_ihre_belohnungen():
    for name, key in (("„Ins Abseits“", C.ABSEITS), ("„Pendeln“", C.PENDELN), ("„Zwei Fixpunkte“", C.ZWEI)):
        f = C.FAELLE[key]
        werte = ", ".join(str(int(x)).replace("-", "−") for x in (f.a, f.b, f.c, f.d))
        steht(f"{name} ({werte})")


@pytest.mark.parametrize("rho", [0.0, 0.3, 1.0])
def test_naeherungswerte_wie_bei_young_und_sutton(rho):
    """Gewichte der Beispiele 1c („Ins Abseits“) und 1a („Pendeln“) bei Young und Sutton: 3ρ für B und E, 3ρ − 1 bzw. 1 + ρ für C und D."""
    for fall, cd in ((C.FAELLE[C.ABSEITS], 3 * rho - 1), (C.FAELLE[C.PENDELN], 1 + rho)):
        hut = M.schaetzung(fall, rho, M.GETEILT)
        assert (hut["B"], hut["C"]) == pytest.approx((3 * rho, cd))
    steht("Gewicht für B und E: 3ρ; für C und D: 3ρ − 1 bzw. 1 + ρ")


def test_ins_abseits_links_null_rechts_zwei_abstand_eins():
    fall = C.FAELLE[C.ABSEITS]
    assert (M.guete(fall, M.LINKS), M.guete(fall, M.RECHTS)) == (0, 2)
    for start in (M.LINKS, M.RECHTS):
        assert M.verlauf(fall, start, M.GETEILT, 0.01)[1:] == (M.FIXPUNKT, M.LINKS)
    for rho in (0, 0.005, 0.3, 0.5, 0.9, 1):
        assert M.abstand(fall, rho, M.GETEILT) == pytest.approx(-1)
    assert M.verlauf(fall, M.RECHTS, M.GETEILT, 1.0)[1:] == (M.FIXPUNKT, M.LINKS)      # auch für ε = 1
    steht("(wahrer Wert 0), obwohl rechts 2 wert ist")
    steht("Δ(ρ) = −1 für jedes ρ, also auch für ε = 1")


def test_pendeln_und_zwei_fixpunkte():
    p = C.FAELLE[C.PENDELN]
    assert M.verlauf(p, M.LINKS, M.GETEILT, 0.01)[1] == M.PENDELT and M.abstand(p, 0.5, M.GETEILT) == pytest.approx(0)
    z = C.FAELLE[C.ZWEI]
    for start in (M.LINKS, M.RECHTS):
        assert M.verlauf(z, start, M.GETEILT, 0.01)[1:] == (M.FIXPUNKT, start)
    assert (M.guete(z, M.LINKS), M.guete(z, M.RECHTS)) == (1, 3)
    steht("bei ρ = 0,5 ist gierig unentschieden")
    steht("wahrer Wert links 1, rechts 3")


def test_feld_der_belohnungen():
    werte, klassen = feld_klassen(C.EPS)
    alle = [k for zeile in klassen for k in zeile]
    zaehlung = {k: alle.count(k) for k in M.KLASSEN}
    assert len(alle) == 49
    assert zaehlung == {"beste": 15, "abseits": 3, "zwei": 9, "pendeln": 9, "gleichstand": 13}
    gleich_gut = sum(1 for a in werte for c in werte if a != 0 and c != 0 and M.klasse(M.Fall(a, C.FELD_B, c, C.FELD_D), M.GETEILT, C.EPS) == "beste"
                     and a - 1 == c + 3)
    assert gleich_gut == 3
    steht("(b = −1, d = 3, 49 Felder) liegen 13 auf „Gleichstand“ (a = 0 oder c = 0), 9 auf „zwei Fixpunkte“, 9 auf „pendelt“")
    steht("3 auf „endet in der schlechteren Politik“ und 15 auf „endet in einer besten Politik“ (davon 3 mit gleich guten Politiken)")


def test_zelle_vier_drei_neu_gerechnet_und_gleich_der_datei():
    z = H.zaehle(4, 3)
    assert z == TAB["zellen"]["4-3"]
    assert z["gezaehlt"] == 59798 and z["beste"] == 53565 and z["mittlere"] == 1771
    assert z["schlechteste"] == 57 and z["darstellbar"] == 54
    assert z["mehrere"] == 3005 and z["pendeln"] == 1400 and z["mehrere_alle"] == 3005 and z["schlechtere_alle"] == 1828
    assert z["beste"] + z["mittlere"] + z["schlechteste"] + z["mehrere"] + z["pendeln"] == z["gezaehlt"]
    steht(f"Für n = 4 und g = 3: {tsd(59798)} Instanzen gezählt.")
    for zeile in (f"| alle enden in derselben besten Politik | {tsd(53565)} |",
                  f"| alle enden in derselben Politik, weder beste noch schlechteste | {tsd(1771)} |",
                  f"| alle enden in der schlechtesten Politik | 57 ({komma(100 * 57 / 59798, 2)} %) |",
                  "| ... davon, obwohl passende Gruppenwerte eine beste Politik gäben | 54 |",
                  f"| verschiedene Fixpunkte je nach Start (ohne Pendeln) | {tsd(3005)} |",
                  f"| bei mindestens einem Start pendelt die Politik | {tsd(1400)} |"):
        steht(zeile)


def test_tabelle_im_erzeuger():
    z = TAB["zellen"]["4-3"]
    assert z["tabelle_beste"] == 59520 and z["tabelle_gleichstand"] == 278
    for zelle in TAB["zellen"].values():
        assert zelle["tabelle_beste"] + zelle["tabelle_gleichstand"] == zelle["gezaehlt"]
    steht(f"bei 278 von {tsd(59798)} Instanzen (n = 4, g = 3) bei irgendeiner Politik ein Gleichstand")
    steht(f"in {tsd(59520)} enden alle Starts in einer besten Politik")


def gezaehlte_instanzen(n: int, g: int, eps: float):
    """Die gezählten Instanzen einer Zelle mit Güte, gieriger Antwort und Gleichstand-Freiheit (wie H.zaehle)."""
    nach, r, gruppe = H.instanzen(H.SEED, n, g, 0, H.VERSUCHE)
    maske = H.zulaessig(nach, r, gruppe)
    nach, r, gruppe = nach[maske], r[maske], gruppe[maske]
    naechste, gleich, guete = H.auswerten(nach, r, gruppe, eps)
    z = ~gleich & (guete.max(axis=1) - guete.min(axis=1) >= H.TOL)
    return nach[z], r[z], naechste[z], guete[z]


def test_nach_wert_gezaehlt_und_verschiedene_fixpunkte_gleichen_werts():
    _, _, naechste, guete = gezaehlte_instanzen(4, 3, H.EPS)
    ziel, fest = H.ablaeufe(naechste)
    wert = np.take_along_axis(guete, ziel, axis=1)
    bester = guete.max(axis=1)[:, None]
    nach_wert = fest.all(axis=1) & (wert >= bester - H.TOL).all(axis=1)
    mehrere = fest.all(axis=1) & (H.verschiedene_ziele(ziel, fest) > 1)
    gleicher = mehrere & (wert.max(axis=1) - wert.min(axis=1) < H.TOL)
    assert (int(mehrere.sum()), int(gleicher.sum()), int((gleicher & nach_wert).sum())) == (3005, 298, 291)
    assert int(nach_wert.sum()) == 53856 == 53565 + 291
    steht(f"haben 298 der {tsd(3005)} Instanzen mit verschiedenen Fixpunkten an allen denselben Wert, 291 davon den besten")
    steht(f"{tsd(53856)} ({komma(100 * 53856 / 59798, 1)} %) von jedem Start in einer besten Politik")


def test_tabelle_bei_grosser_erkundung_auch_schlechter():
    nach, r, _, guete = gezaehlte_instanzen(4, 3, 0.3)
    naechste, gleich = H.tabelle_auswerten(nach, r, 0.3)
    ziel, fest = H.ablaeufe(naechste)
    schlechter = (fest & (np.take_along_axis(guete, ziel, axis=1) < guete.max(axis=1)[:, None] - H.TOL)).any(axis=1)
    assert (len(nach), int((schlechter & ~gleich).sum())) == (59798, 207)
    steht(f"bei ε = 0,3 dagegen in 207 von {tsd(59798)} Instanzen ohne Gleichstand")
    steht("(64 ja, 5 nein)")


def tabellenzeile(key: str) -> str:
    n, g = key.split("-")
    z, z2 = TAB["zellen"][key], TAB["zweiter_seed"]["zellen"][key]
    return (f"| {n} | {g} | {tsd(z['gezaehlt'])} | {komma(100 * z['beste'] / z['gezaehlt'], 1)} % | {tsd(z['schlechteste'])} "
            f"({komma(100 * z['schlechteste'] / z['gezaehlt'], 2)} %) | {tsd(z['darstellbar'])} | {komma(100 * z['pendeln'] / z['gezaehlt'], 1)} % | "
            f"{komma(100 * z2['schlechteste'] / z2['gezaehlt'], 2)} % |")


def test_tabelle_aller_zellen():
    assert set(TAB["zellen"]) == {f"{n}-{g}" for n in H.ZUSTAENDE for g in H.GRUPPEN}
    for key, z in TAB["zellen"].items():
        assert z["beste"] + z["mittlere"] + z["schlechteste"] + z["mehrere"] + z["pendeln"] == z["gezaehlt"], key
        assert z["darstellbar"] <= z["schlechteste"]
        steht(tabellenzeile(key))
    assert (TAB["seed"], TAB["versuche"], TAB["eps"], TAB["zweiter_seed"]["seed"]) == (1, 100_000, 0.1, 2)
    z, z2 = TAB["zellen"]["6-4"], TAB["zweiter_seed"]["zellen"]["6-4"]
    steht(f"mit Zufalls-Seed 1 {komma(100 * z['schlechteste'] / z['gezaehlt'], 2)} % und mit Zufalls-Seed 2 "
          f"{komma(100 * z2['schlechteste'] / z2['gezaehlt'], 2)} %")


def test_kleine_zellen_und_zweiter_seed_neu_gerechnet():
    assert H.zaehle(3, 2) == TAB["zellen"]["3-2"]
    assert H.zaehle(3, 3, seed=2) == TAB["zweiter_seed"]["zellen"]["3-3"]


def test_andere_epsilon():
    e = TAB["andere_eps"]
    assert set(e) == {"0.01", "0.3"}
    assert H.zaehle(4, 3, eps=0.3) == e["0.3"]
    for name, eps in (("0,01", "0.01"), ("0,3", "0.3")):
        z = e[eps]
        steht(f"ε = {name} enden {tsd(z['schlechteste'])} von {tsd(z['gezaehlt'])} Instanzen in der schlechtesten Politik")


@pytest.mark.parametrize("eps", [0.01, 0.1, 0.3, 1.0])
def test_das_beispiel_endet_von_allen_starts_in_der_schlechtesten(eps):
    a = H.beispiel_auswertung(eps)
    assert len(a["ziel"]) == 16 and all(z is not None for z in a["ziel"])
    assert {a["guete"][z] for z in a["ziel"]} == {0.0} and max(a["guete"]) == 2.0 and min(a["guete"]) == 0.0
    b = H.beispiel_auswertung(eps, tabelle=True)
    assert {b["guete"][z] for z in b["ziel"]} == {2.0}
    steht("Instanz Nummer 93 899")
    steht("(wahrer Wert 0), obwohl die beste 2 wert ist; das gilt für ε = 0,01, 0,1, 0,3 und 1")


def test_keine_links_auf_die_noch_nicht_vorhandenen_nachbarn_der_reihe():
    for name in ("Wohin TD läuft", "Steuern mit Näherung"):
        assert f"[{name}](" not in README
