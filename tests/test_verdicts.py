"""Verdikte an von Hand gesetzten Werten: jeder Zweig, die Art und jede Zahl im Text."""

import gia_evaluation as ev
import gia_mdp as M


def test_zahlen_in_deutscher_schreibweise():
    assert ev.zahl(2) == "2,00" and ev.zahl(-1.5, 1) == "−1,5" and ev.zahl(-0.001) == "0,00"
    assert ev.zahl(59798, 0) == "59\u202f798"
    assert ev.vorzeichen(2) == "+2,00" and ev.vorzeichen(-2) == "−2,00" and ev.vorzeichen(0) == "0,00"
    assert ev.anteil(57, 59798, 2) == "0,10 %" and ev.anteil(1, 0) == "–"
    assert ev.bessere(0, 2) == M.RECHTS and ev.bessere(3, 1) == M.LINKS and ev.bessere(1, 1) is None


def test_ablauf_ins_abseits_nennt_beide_werte():
    art, text = ev.verdict_ablauf(M.RECHTS, M.FIXPUNKT, M.LINKS, M.LINKS, 0, 2)
    assert art == "warning"
    assert "Ins Abseits" in text and "Vom Start rechts führt gierig zu **links** und bleibt dort" in text
    assert "(wahrer Wert 0,00), obwohl rechts 2,00 brächte" in text and "Auch vom anderen Start" in text
    # ohne Fixpunkt des anderen Starts kein Satz darüber
    assert "Auch vom anderen Start" not in ev.verdict_ablauf(M.RECHTS, M.FIXPUNKT, M.LINKS, None, 0, 2)[1]


def test_ablauf_beste_politik():
    art, text = ev.verdict_ablauf(M.LINKS, M.FIXPUNKT, M.RECHTS, M.RECHTS, 0, 2)
    assert art == "success" and "Gierig findet die bessere Politik" in text and "(wahrer Wert 2,00 statt 0,00)" in text


def test_ablauf_zwei_fixpunkte_pendeln_gleich_gut_gleichstand():
    art, text = ev.verdict_ablauf(M.LINKS, M.FIXPUNKT, M.LINKS, M.RECHTS, 1, 3)
    assert art == "info" and "Zwei Fixpunkte" in text and "bleibt bei links (wahrer Wert 1,00)" in text and "rechts (wahrer Wert 3,00)" in text
    art, text = ev.verdict_ablauf(M.LINKS, M.PENDELT, None, None, 0, 2)
    assert art == "warning" and "Pendeln" in text and "links 0,00, rechts 2,00" in text
    art, text = ev.verdict_ablauf(M.LINKS, M.FIXPUNKT, M.LINKS, M.LINKS, 1, 1)
    assert art == "info" and "Gleich gut" in text and "1,00 wert" in text
    art, text = ev.verdict_ablauf(M.LINKS, M.GLEICHSTAND, None, None, 0, 0)
    assert art == "info" and "Gleichstand" in text


def test_weich_konstanter_abstand():
    art, text = ev.verdict_weich(-1, -1, -1, -1, 0.01, M.RECHTS)
    assert art == "warning" and "ändert nichts" in text and "gleich −1,00" in text and "immer links" in text and "ε = 0,01" in text
    art, _ = ev.verdict_weich(2, 2, 2, 2, 0.01, M.RECHTS)
    assert art == "success"
    art, _ = ev.verdict_weich(2, 2, 2, 2, 0.01, None)
    assert art == "info"
    art, text = ev.verdict_weich(0, 0, 0, 0, 0.5, None)
    assert art == "info" and "nie entscheiden" in text


def test_weich_gleiches_vorzeichen():
    art, text = ev.verdict_weich(1, 3, 1.2, 2.8, 0.2, M.LINKS)
    assert art == "warning" and "nicht die Wahl" in text and "+1,00" in text and "+3,00" in text and "immer rechts" in text


def test_weich_wechsel_des_vorzeichens():
    art, text = ev.verdict_weich(1, -1, 0.99, -0.99, 0.01, M.RECHTS)               # Pendelfall
    assert art == "warning" and "Mischung" in text and "ρ = 0,50" in text
    assert "nach der links gewählten Politik rechts, nach der rechts gewählten links" in text
    art, text = ev.verdict_weich(-1, 3, -0.99, 2.98, 0.01, M.RECHTS)               # zwei Fixpunkte mit Schwelle 1/4
    assert art == "info" and "Zwei Fixpunkte und eine Schwelle" in text and "ρ = 0,25" in text
    art, text = ev.verdict_weich(0, -3, -0.015, -2.985, 0.01, M.RECHTS)
    assert art == "info" and "ρ = 0" in text
    art, text = ev.verdict_weich(1, -1, 0.0, 0.0, 1.0, M.RECHTS)
    assert art == "info" and "Gleichstand" in text and "genau auf der Schwelle ρ = 0,50" in text and "unentschieden" in text
    art, text = ev.verdict_weich(-1, 1, 0.0, 0.0, 1.0, M.RECHTS)                  # zwei Fixpunkte, Regler am Ende
    assert art == "info" and "Gleichstand" in text and "Zwei Fixpunkte" not in text


def test_weich_mischung_nennt_das_epsilon_der_schwelle():
    text = ev.verdict_weich(1, -3, 0.98, -2.98, 0.01, M.RECHTS)[1]                # a = −1, c = −3: Schwelle ρ = 0,25
    assert "ρ = 0,25" in text and "nur bei ε = 0,50 genau dort" in text


def test_feld_alle_klassen():
    art, text = ev.verdict_feld("abseits", 1, -1, 0.01, 0, 2, (M.LINKS,), False)
    assert art == "warning" and "Ins Abseits" in text and "bei links" in text and "links 0,00, rechts 2,00" in text
    art, text = ev.verdict_feld("beste", -1, 1, 0.01, -2, 4, (M.RECHTS,), False)
    assert art == "success" and "Beste Politik gefunden" in text and "bei rechts" in text
    art, text = ev.verdict_feld("beste", 3, -1, 0.01, 2, 2, (M.LINKS,), False)
    assert art == "info" and "Gleich gut" in text
    art, text = ev.verdict_feld("zwei", 1, 1, 0.01, 0, 4, (0, 1), False)
    assert art == "info" and "Zwei Fixpunkte" in text
    art, text = ev.verdict_feld("pendeln", -1, -1, 0.01, -2, 2, (), True)
    assert art == "warning" and "Pendeln" in text


def test_feld_gleichstand_nennt_was_mit_epsilon_passiert():
    art, text = ev.verdict_feld("gleichstand", 0, -1, 0.01, -1, 2, (M.LINKS,), False)
    assert art == "info" and "a = 0, c = −1: Eine Belohnung ist null" in text and "enden beide Starts bei links" in text
    assert "nach der links gewählten Politik unentschieden" in text
    text = ev.verdict_feld("gleichstand", 1, 0, 0.01, 0, 3, (0, 1), False)[1]
    assert "nach der rechts gewählten Politik unentschieden" in text and "bleiben beide Politiken" in text
    assert "pendelt" in ev.verdict_feld("gleichstand", 0, 0, 0.01, -1, 3, (), True)[1]
    text = ev.verdict_feld("gleichstand", 0, 0, 0.01, -1, 3, (), False)[1]
    assert "Beide Belohnungen sind null" in text and "bleibt es beim Gleichstand" in text


ZELLE = {"gezaehlt": 1000, "beste": 800, "schlechteste": 5, "darstellbar": 4, "pendeln": 20}


def test_haeufigkeit():
    art, text = ev.verdict_haeufigkeit(ZELLE, 4, 3)
    assert art == "warning"
    for stueck in ("n = 4", "g = 3", "1\u202f000", "in derselben besten Politik bei 800 (80,0 %)", "5 (0,50 %)", "bei 4 trotz", "20 Fällen (2,0 %)"):
        assert stueck in text, stueck
    assert ev.verdict_haeufigkeit({**ZELLE, "schlechteste": 0}, 4, 3)[0] == "info"


def test_beispiel():
    art, text = ev.verdict_beispiel([1, 1, 1], [2.0, 0.0])
    assert art == "warning" and "Alle 3 Startpolitiken enden in der schlechtesten" in text and "0,00" in text and "2,00" in text
    assert ev.verdict_beispiel([0, 0], [2.0, 0.0])[0] == "success"
    art, text = ev.verdict_beispiel([0, 1], [2.0, 0.0])
    assert art == "info" and "Gemischt" in text
    assert ev.verdict_beispiel([None, 1], [2.0, 0.0])[0] == "info"
