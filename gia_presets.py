"""Permalink (Begrenzen) und Presets. Der Zufall steckt nur in den eingefrorenen Häufigkeiten (E4), darum kein Seed-Regler."""

from dataclasses import dataclass

import streamlit as st

import gia_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: str
    options: tuple

    @property
    def lo(self):
        return self.options[0]

    @property
    def hi(self):
        return self.options[-1]


_STANDARD = C.PRESETS[C.DEFAULT_PRESET]
SETTING_SPECS = {
    "fall_radio": SettingSpec("fall", str, _STANDARD["fall"], tuple(C.FAELLE)),
    "merkmale_radio": SettingSpec("merkmale", str, _STANDARD["merkmale"], C.MERKMALE),
    "start_radio": SettingSpec("start", str, _STANDARD["start"], C.STARTS),
}
PRESET_KEYS = {"fall": "fall_radio", "merkmale": "merkmale_radio", "start": "start_radio"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; unbekannte Werte werden ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp and qp[spec.url_param] in spec.options:
            st.session_state[state_key] = qp[spec.url_param]
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
