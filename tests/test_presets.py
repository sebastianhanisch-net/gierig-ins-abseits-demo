"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, und je Preset die erwartete Verdikt-Zeile in der App."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gia_constants as C
import gia_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")

ERWARTET = {
    C.DEFAULT_PRESET: ("warning", "Ins Abseits:** Vom Start rechts führt gierig zu **links**"),
    "Pendeln": ("warning", "Pendeln:** Vom Start links wechselt die gierige Politik"),
    "Zwei Fixpunkte": ("info", "Zwei Fixpunkte:** Start links bleibt bei links (wahrer Wert 1,00)"),
    "Gegenprobe: Tabelle": ("success", "Gierig findet die bessere Politik:** Vom Start rechts führt gierig zu **rechts**"),
}


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(ERWARTET)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed_options():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            assert preset[key] in P.SETTING_SPECS[state_key].options


def test_default_preset_equals_the_default_settings():
    assert C.PRESETS[C.DEFAULT_PRESET] == {k: P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items()}
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_je_preset_die_erwartete_verdikt_zeile(name):
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    art, stueck = ERWARTET[name]
    meldungen = [m.value for m in getattr(at, art)]
    assert any(stueck in m for m in meldungen), (name, meldungen)
