"""AppTest: Standard, jeder Knopf, jeder Regler an seinen Grenzen, jede Radio-Option, Permalink, PDF."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gia_constants as C
import gia_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(params=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_standard_laedt_und_zeigt_die_verdikte_aller_experimente():
    at = _app()
    alle = " ".join(m.value for art in (at.success, at.info, at.warning) for m in art)
    for stueck in ("Ins Abseits", "Weicher handeln ändert nichts", "n = 4 Zustände", "Alle 16 Startpolitiken enden in der schlechtesten",
                   "Alle 16 Startpolitiken enden in einer besten Politik"):
        assert stueck in alle, stueck


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _app().button]):
        at = _app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("fall", list(C.FAELLE))
@pytest.mark.parametrize("merkmale", C.MERKMALE)
@pytest.mark.parametrize("start", C.STARTS)
def test_alle_kombinationen_der_radios(fall, merkmale, start):
    at = _app({"fall": fall, "merkmale": merkmale, "start": start})
    assert at.radio(key="fall_radio").value == fall and at.radio(key="merkmale_radio").value == merkmale
    for s in at.slider:                                     # Runde-Regler: auch ans Ende
        if s.label == "Runde":
            s.set_value(s.max).run()
    assert not at.exception


def test_jeder_regler_an_seinen_grenzen():
    labels = [s.label for s in _app().slider]
    assert labels, "keine Regler gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _app()
            s = at.slider[index]
            wert = s.min if edge == "min" else s.max
            s.set_value(int(wert) if isinstance(s.value, int) else wert).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


@pytest.mark.parametrize("fall", list(C.FAELLE))
@pytest.mark.parametrize("eps", [C.EPS_MIN, 0.5, C.EPS_MAX])
def test_epsilon_an_den_grenzen_bei_jedem_fall(fall, eps):
    at = _app({"fall": fall})
    at.slider(key="e2_eps").set_value(eps).run()
    assert not at.exception


@pytest.mark.parametrize("a, c", [(0, 0), (0, -1), (1, 0), (-3, -3), (3, 3), (2, -2), (-3, 3)])
def test_feld_randfaelle(a, c):
    at = _app()
    at.slider(key="e3_a").set_value(a)
    at.slider(key="e3_c").set_value(c)
    at.run()
    assert not at.exception


def test_permalink_begrenzt_unbekannte_werte():
    at = _app({"fall": "pendeln", "merkmale": "tabelle", "start": "links"})
    assert at.radio(key="fall_radio").value == "pendeln" and at.radio(key="start_radio").value == "links"
    at = _app({"fall": "unsinn", "start": "oben"})
    assert at.radio(key="fall_radio").value == P.SETTING_SPECS["fall_radio"].default
    assert at.radio(key="start_radio").value == P.SETTING_SPECS["start_radio"].default


def test_pdf_erst_nach_klick():
    at = _app()
    assert not at.get("download_button")
    at.button(key="pdf_button").click().run()
    assert not at.exception
    assert at.get("download_button")
    # nach geänderter Einstellung verschwindet der alte Download wieder
    at.radio(key="start_radio").set_value("links").run()
    assert not at.get("download_button")


@pytest.mark.parametrize("key, wert", [("e2_eps", 0.5), ("e3_a", -2), ("e4_n", 6)])
def test_pdf_verfaellt_auch_bei_den_reglern_der_experimente(key, wert):
    at = _app()
    at.button(key="pdf_button").click().run()
    assert at.get("download_button")
    at.slider(key=key).set_value(wert).run()
    assert not at.exception and not at.get("download_button")
