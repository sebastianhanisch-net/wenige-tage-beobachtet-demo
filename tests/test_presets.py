"""Presets und Permalink: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen."""

import wtb_constants as C
import wtb_presets as P


def test_jedes_preset_hat_eine_hilfe_und_alle_regler():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_sind_waehlbar():
    for preset in C.PRESETS.values():
        assert preset["n"] in C.N_WAHL and preset["theta"] in C.THETA_WAHL and 0 <= preset["seed"] <= C.SEED_MAX


def test_standard_preset_gleich_standardeinstellungen():
    erstes = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        assert erstes[key] == P.SETTING_SPECS[state_key].default


def test_vorgaben_sind_waehlbar():
    for spec in P.SETTING_SPECS.values():
        if spec.bereich:
            assert spec.lo <= spec.default <= spec.hi
        else:
            assert spec.default in spec.wahl


def test_preset_schluessel_sind_regler_der_seitenleiste():
    assert set(P.PRESET_KEYS.values()) < set(P.SETTING_SPECS)
    assert set(P.SETTING_SPECS) - set(P.PRESET_KEYS.values()) == {"spanne_wahl"}


def test_url_namen_sind_eindeutig():
    namen = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(namen) == len(set(namen))
