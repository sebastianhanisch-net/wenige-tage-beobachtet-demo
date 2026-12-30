"""End-to-end über AppTest: Start, Kennzahlen, jedes Preset, jeder Regler an beiden Enden, Zufalls-Seed, Permalink, PDF."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import wtb_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _kennzahl(at, beginn):
    return next(m for m in at.metric if m.label.startswith(beginn))


def test_start_zeigt_die_drei_werte_und_die_warnung():
    at = _app()
    assert _kennzahl(at, "Versprochen").value == "−3,74 Euro"
    assert _kennzahl(at, "Gegner zählt Tage").value == "−4,37 Euro"
    assert _kennzahl(at, "Vorsichtiger Plan").value == "−4,22 Euro"
    assert _kennzahl(at, "Gegner zählt Tage").delta == "-0,15 Euro"   # ASCII-Minus: Pfeil nach unten, rot
    assert _kennzahl(at, "Garantiert, robuster Plan").value == "−4,01 Euro"
    assert any("Unter dem vorsichtigen Plan" in w.value for w in at.warning)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.select_slider(key="n_wahl").value == C.PRESETS[name]["n"]
    assert at.sidebar.select_slider(key="theta_wahl").value == C.PRESETS[name]["theta"]


def test_nullsumme_zeigt_alle_drei_gleich():
    at = _app(theta="0.0")
    assert any("Alle drei Werte sind gleich" in i.value for i in at.info)
    assert _kennzahl(at, "Versprochen").value == _kennzahl(at, "Vorsichtiger Plan").value == "−2,02 Euro"
    assert not _kennzahl(at, "Gegner zählt Tage").delta


@pytest.mark.parametrize("key, werte", [("n_wahl", (C.N_WAHL[0], C.N_WAHL[-1])), ("theta_wahl", (C.THETA_WAHL[0], C.THETA_WAHL[-1]))])
def test_regler_der_seitenleiste_an_beiden_enden(key, werte):
    for wert in werte:
        at = _app()
        at.sidebar.select_slider(key=key).set_value(wert).run()
        assert not at.exception, (key, wert, [str(e) for e in at.exception])


@pytest.mark.parametrize("wert", [C.SPANNE_WAHL[0], C.SPANNE_WAHL[-1]])
def test_regler_im_reiter_an_beiden_enden(wert):
    at = _app()
    at.select_slider(key="spanne_wahl").set_value(wert).run()
    assert not at.exception
    erwartet = "−3,74 Euro" if wert == 0 else "−4,22 Euro"
    assert _kennzahl(at, "Garantiert, robuster Plan").value == erwartet


@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_zufalls_seed_an_den_grenzen(seed):
    at = _app()
    at.sidebar.number_input(key="seed_input").set_value(seed).run()
    assert not at.exception


def test_neu_beobachten_aendert_die_tage_nicht_die_werte():
    at = _app()
    vorher = _kennzahl(at, "Gegner zählt Tage").value
    seed = at.sidebar.number_input(key="seed_input").value
    at.sidebar.button(key="neu_beobachten").click().run()
    assert not at.exception
    assert at.sidebar.number_input(key="seed_input").value != seed
    assert _kennzahl(at, "Gegner zählt Tage").value == vorher


def test_permalink_stellt_die_regler_ein_und_wird_geschrieben():
    at = _app(n="3", theta="2.0", seed="11", spanne="0.5")
    assert at.sidebar.select_slider(key="n_wahl").value == 3
    assert at.sidebar.select_slider(key="theta_wahl").value == 2.0
    assert at.sidebar.number_input(key="seed_input").value == 11
    assert at.select_slider(key="spanne_wahl").value == 0.5
    gesetzt = {k: (v[0] if isinstance(v, list) else v) for k, v in at.query_params.items()}
    assert gesetzt == {"n": "3", "theta": "2.0", "seed": "11", "spanne": "0.5"}


def test_permalink_mit_unsinn_faellt_auf_die_vorgaben_zurueck():
    at = _app(n="7", theta="nan", seed="99999999999", spanne="abc")
    assert at.sidebar.select_slider(key="n_wahl").value == C.DEFAULT_N
    assert at.sidebar.select_slider(key="theta_wahl").value == C.DEFAULT_THETA
    assert at.sidebar.number_input(key="seed_input").value == C.SEED_MAX
    assert at.select_slider(key="spanne_wahl").value == C.DEFAULT_SPANNE


def test_pdf_wird_erst_auf_klick_erzeugt_und_verfaellt_bei_aenderung():
    at = _app()
    assert "pdf" not in at.session_state
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert at.session_state["pdf"][0][:4] == b"%PDF"
    assert len(at.get("download_button")) == 1
    at.sidebar.select_slider(key="n_wahl").set_value(3).run()
    assert len(at.get("download_button")) == 0


def test_aufbau_der_seite():
    at = _app()
    assert at.title[0].value == "👁️ Nur wenige Tage gesehen"
    ueberschriften = [e.label for e in at.expander]
    assert ueberschriften[0] == "So schätzt der Gegner" and ueberschriften[-1] == "📐 Mathematische Formulierung"
    assert [t.label for t in at.tabs] == ["📅 Nur wenige Tage", "❓ Gewinn nur ungefähr bekannt"]
    assert any(h.value.startswith("🚧") for h in at.subheader) and any(h.value.startswith("🔬") for h in at.subheader)
    assert len(at.dataframe) == 3
