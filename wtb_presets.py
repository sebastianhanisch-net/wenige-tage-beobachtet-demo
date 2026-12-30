"""Permalink (Prüfen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben) und der Knopf „neu beobachten“."""

import random
from dataclasses import dataclass

import streamlit as st

import wtb_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    wahl: tuple          # erlaubte Werte; beim Zufalls-Seed nur die Grenzen (lo, hi)
    bereich: bool = False

    @property
    def lo(self):
        return self.wahl[0]

    @property
    def hi(self):
        return self.wahl[-1]


SETTING_SPECS = {
    "n_wahl": SettingSpec("n", int, C.DEFAULT_N, C.N_WAHL),
    "theta_wahl": SettingSpec("theta", float, C.DEFAULT_THETA, C.THETA_WAHL),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, (0, C.SEED_MAX), bereich=True),
    "spanne_wahl": SettingSpec("spanne", float, C.DEFAULT_SPANNE, C.SPANNE_WAHL),
}
# Die Presets legen nur die Regler der Seitenleiste fest; die Spanne im Reiter bleibt davon unberührt.
PRESET_KEYS = {"n": "n_wahl", "theta": "theta_wahl", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen. Zahlen außerhalb der Auswahl werden ignoriert, der Zufalls-Seed begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError, OverflowError):
                continue
            if spec.bereich:
                value = min(spec.hi, max(spec.lo, value))
            elif value not in spec.wahl:
                continue
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler der Seitenleiste: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen der Seitenleiste entsprechen, sonst None."""
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, SETTING_SPECS[state_key].default) == preset.get(key, SETTING_SPECS[state_key].default)
               for key, state_key in PRESET_KEYS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
