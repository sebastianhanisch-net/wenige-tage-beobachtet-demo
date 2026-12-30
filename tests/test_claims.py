"""Zahlen aus README, App-Texten und Preset-Hilfen neu gerechnet, dazu die vorgerechneten Zufallsspiele (data/zufall.json)."""

import re
from pathlib import Path

import numpy as np
import pytest

import make_zufall
import wtb_beobachtung as B
import wtb_constants as C
import wtb_evaluation as ev
import wtb_plan as P

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")


def _flach(text: str) -> str:
    """Zeilenumbrüche und Einrückungen weg, damit Sätze über Zeilen hinweg gefunden werden."""
    return re.sub(r"\s+", " ", text)


def _zahl(x: float) -> str:
    return ev.komma(x)


def _beispiel(n, theta, tabelle):
    return ev.analyse(n, theta, tabelle)


@pytest.fixture(scope="module")
def zufall():
    return ev.lade_zufall()


# --- Hauptaussage --------------------------------------------------------------------------------------------------------------------------------


def test_readme_werte_nach_n_tagen(tabelle):
    zeile = "| Lehrbuch-Plan | " + " | ".join(_zahl(r["wert"]) for r in ev.kurve(0.5, tabelle)) + " |"
    assert zeile in README
    assert "| Beobachtete Tage | " + " | ".join(ev.tausender(n) for n in C.N_WAHL) + " |" in README
    a = _beispiel(100, 0.5, tabelle)
    assert f"Versprochen sind {_zahl(a.versprochen)}, der vorsichtige Plan sichert {_zahl(a.vorsichtig)}." in README


def test_readme_tabelle_nach_folgeschaden(tabelle):
    for theta in (0.0, 0.5, 1.0, 2.0):
        a = _beispiel(100, theta, tabelle)
        assert f"| {ev.spanne_text(theta)} | {_zahl(a.versprochen)} | {_zahl(a.beobachtet)} | {_zahl(a.vorsichtig)} |" in README


def test_bei_jedem_folgeschaden_ueber_null_und_jeder_zahl_der_tage_unter_dem_vorsichtigen_plan(tabelle):
    for theta in C.THETA_WAHL[1:]:
        for n in C.N_WAHL:
            a = _beispiel(n, theta, tabelle)
            assert a.beobachtet < a.vorsichtig - C.TOL_GLEICH, (theta, n)
    assert "Bei jedem wählbaren θ über 0 und jeder wählbaren Zahl der Tage" in _flach(README)


def test_grenzwert_bei_beliebig_vielen_tagen():
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    wert = make_zufall.beobachtet(1, 50_000, 1_000_000, np.array(C.GEWINNE, float), C.STRAFE, 0.5, c)
    assert wert == pytest.approx(-4.376, abs=0.004)
    assert "bei −4,38 (Grenzwert" in _flach(README)
    assert "Bei Folgeschaden 0,5 bleibt der Lehrbuch-Plan auch bei beliebig vielen Tagen bei −4,38 Euro (Grenzwert, mit Stichproben gerechnet)." in APP
    assert wert < P.vorsichtiger_plan(C.GEWINNE, C.STRAFE, 0.5)[0]


def test_grund_die_linien_a_bis_d_sind_gleich_viel_wert():
    c, U = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    werte = np.array(C.GEWINNE) - (np.array(C.GEWINNE) + C.STRAFE) * c
    assert werte[:4] == pytest.approx([U] * 4) and werte[4] < U + 1e-9 and c[4] == 0
    assert "die Linien A bis D gleich viel wert" in _flach(README)


def test_zugeschnittener_plan_fuer_einen_tag(tabelle):
    c = np.array(C.PLAN_EIN_TAG)
    wert = float(B.exakte_wahl(1, C.GEWINNE, C.STRAFE, 0.5, c) @ P.betreiber_werte(C.GEWINNE, C.STRAFE, 0.5, c))
    assert _zahl(wert) == "−0,95" and c.sum() == pytest.approx(1.0)
    assert [round(100 * x) for x in c[:2]] == [54, 46] and not c[2:].any()
    assert _zahl(P.vorsichtiger_plan(C.GEWINNE, C.STRAFE, 0.5)[0]) == "−4,22"
    for text in (_flach(APP), _flach(README)):
        assert "54 % und 46 %" in text and "−0,95" in text and "kein bewiesenes Optimum" in text


def _abstandsplan(delta):
    """Lehrbuch-Plan mit Rand: die gewünschte Linie ist der Person `delta` Euro mehr wert als jede andere; die für den Betreiber beste Wahl."""
    g = np.array(C.GEWINNE, float)
    bester = (-np.inf, None)
    for ziel in range(len(g)):
        z = g + delta
        z[ziel] = g[ziel]
        try:
            u, c = P.niveau(z, g + C.STRAFE, 1.0, delta)
        except AssertionError:
            continue
        if u > g[ziel] + 1e-12 or c.sum() > 1 + 1e-9:
            continue
        wert = float(P.betreiber_werte(g, C.STRAFE, 0.5, c)[ziel])
        if wert > bester[0]:
            bester = (wert, c)
    return bester[1]


def test_sicherheitsrand_hilft_erst_ab_etwa_700_tagen():
    g = np.array(C.GEWINNE, float)
    vorsichtig = P.vorsichtiger_plan(g, C.STRAFE, 0.5)[0]
    plaene = [_abstandsplan(float(d)) for d in np.arange(0.05, 1.01, 0.05)]

    def wert(n, c):
        return make_zufall.beobachtet(2000 + n, 25_000, n, g, C.STRAFE, 0.5, c)

    for n in (100, 500):                                        # kein Rand des Rasters reicht über den vorsichtigen Plan
        assert max(wert(n, c) for c in plaene) < vorsichtig - 0.005, n
    # um die Schwelle herum sind die Abstände klein: dort mehr Ziehungen
    rand = _abstandsplan(0.35)
    assert make_zufall.beobachtet(2600, 200_000, 600, g, C.STRAFE, 0.5, rand) < vorsichtig - 0.003
    assert make_zufall.beobachtet(2700, 200_000, 700, g, C.STRAFE, 0.5, rand) > vorsichtig + 0.002
    assert max(wert(1000, c) for c in plaene) < vorsichtig + 0.05
    assert wert(1000, rand) > vorsichtig + 0.01                     # bei 1.000 Tagen reicht ein Rand von 0,35 Euro
    for text in (_flach(APP), _flach(README)):
        assert "erst ab etwa 700" in text and "bis 1 Euro" in text and "um weniger als 0,05 Euro" in text


# --- 100 Zufallsspiele ------------------------------------------------------------------------------------------------------------------------------


def test_zufallsspiele_feste_groessen_neu_gerechnet(zufall):
    assert (zufall["laeufe"], zufall["theta"], len(zufall["spiele"])) == (4000, 0.5, 100)
    for i, s in enumerate(zufall["spiele"]):
        g = make_zufall.fahrpreise(i)
        assert s["g"] == pytest.approx(list(g))
        assert g.min() >= 2 and g.max() <= 10
        c, U = P.lehrbuchplan(g, C.STRAFE)
        assert s["versprochen"] == pytest.approx(P.bewerten(g, C.STRAFE, 0.5, c)[0])
        assert s["vorsichtig"] == pytest.approx(P.vorsichtiger_plan(g, C.STRAFE, 0.5)[0])
        assert s["gleichzeitig"] == pytest.approx(make_zufall.gleichzeitig(g, C.STRAFE, 0.5, c, U))


@pytest.mark.parametrize("i", [0, 41, 99])
def test_zufallsspiele_stichproben_neu_gezogen(zufall, i):
    neu = make_zufall.spiel(i)
    for feld in ("beobachtet", "vorwissen"):
        for n, wert in neu[feld].items():
            assert zufall["spiele"][i][feld][n] == pytest.approx(wert, abs=1e-6), (i, feld, n)


def test_zufallsspiele_tabelle_im_readme(zufall):
    z = ev.zufall_zusammen(zufall)
    for zeile in ev.zufall_tabelle(z):
        assert "| " + " | ".join(zeile.values()) + " |" in README


def test_zufallsspiele_zusatzaussagen(zufall):
    z = ev.zufall_zusammen(zufall)
    assert [r["n"] for r in z["zeilen"]] == [1, 3, 10, 30, 100, 300, 1000, 10000]
    assert all(r["darueber"] == 0 for r in z["zeilen"])
    assert all(r["mittel"] < z["vorsichtig"] for r in z["zeilen"])
    assert (z["gleich_wie_vorsichtig"], z["gleichzeitig_hoeher"]) == (77, 23) and _zahl(z["gleichzeitig_abstand_max"]) == "0,37"
    assert min(s["gleichzeitig"] - s["vorsichtig"] for s in zufall["spiele"]) > -1e-9
    assert "in 77 gleich und in 23 höher (höchstens 0,37 Euro)" in _flach(README)


def test_gleichzeitiges_spiel_im_beispiel_wie_der_vorsichtige_plan():
    c, U = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    g = np.array(C.GEWINNE, float)
    assert make_zufall.gleichzeitig(g, C.STRAFE, 0.5, c, U) == pytest.approx(P.vorsichtiger_plan(g, C.STRAFE, 0.5)[0])
    assert "derselbe wie der des vorsichtigen Plans" in _flach(APP)


def test_vorwissen_aendert_die_mittel_kaum(zufall):
    for n in ("100", "1000"):
        mit = np.mean([s["vorwissen"][n] for s in zufall["spiele"]])
        ohne = np.mean([s["beobachtet"][n] for s in zufall["spiele"]])
        assert abs(mit - ohne) <= 0.03, n
    for text in (_flach(APP), _flach(README)):
        assert "bei 100 und 1.000 Tagen um höchstens 0,03 Euro" in text


def test_vorwissen_ist_ein_fuenftel_je_linie_mit_gewicht_zwei():
    assert make_zufall.VORWISSEN == 2.0 and len(C.GEWINNE) == 5


# --- Reiter ------------------------------------------------------------------------------------------------------------------------------------------


def test_readme_tabelle_der_spanne():
    for d in C.SPANNE_WAHL:
        robust, vorsichtig, _ = ev.spanne_werte(d)
        assert f"| {ev.spanne_text(d)} | {_zahl(robust)} | {_zahl(vorsichtig)} |" in README


def test_ab_etwa_065_euro_spanne_nichts_mehr():
    punkte = ev.spanne_punkte()
    assert all(b["robust"] <= a["robust"] + 1e-6 for a, b in zip(punkte, punkte[1:]))       # je breiter, desto weniger
    assert all(p["robust"] - p["vorsichtig"] < 1e-6 for p in punkte if p["spanne"] >= 0.65 - 1e-9)
    assert ev.spanne_werte(0.5)[0] - ev.spanne_werte(0.5)[1] > 0.04
    assert ev.spanne_werte(0.6)[0] - ev.spanne_werte(0.6)[1] > 0.01                         # darunter bringt es noch etwas
    assert "ab etwa ±0,65 Euro nichts mehr" in README


# --- App-Texte und Presets ---------------------------------------------------------------------------------------------------------------------------


def test_app_texte_nennen_die_konstanten():
    assert "Fahrpreise 9, 7, 5, 4 und 2 Euro" in APP and C.GEWINNE == (9, 7, 5, 4, 2)
    assert "**10 Euro Strafe**" in APP and C.STRAFE == 10
    assert "1,5 mal der Fahrpreis" in APP and C.THETA_REITER == 0.5
    assert "Reserve von 0,001 Euro" in _flach(APP) and C.RESERVE == 0.001
    assert "4.000 gezogene Beobachtungen" in APP and make_zufall.LAEUFE == 4000
    assert "zwischen 2 und 10 Euro" in APP


def test_preset_hilfen(tabelle):
    a = _beispiel(100, 0.5, tabelle)
    assert a.beobachtet < a.vorsichtig                                   # Hundert Tage: weniger, als der vorsichtige Plan sichert
    assert _beispiel(3, 0.5, tabelle).beobachtet < a.vorsichtig          # Drei Tage
    lang = _beispiel(1000, 0.5, tabelle)
    assert lang.beobachtet < lang.versprochen - 0.5                      # Sehr lange
    for n in C.N_WAHL:                                                   # Nullsumme
        b = _beispiel(n, 0.0, tabelle)
        assert max(abs(b.beobachtet - b.vorsichtig), abs(b.versprochen - b.vorsichtig)) <= C.TOL_GLEICH
    assert set(C.PRESET_HELP) == set(C.PRESETS)


def test_readme_nennt_die_reihe_und_die_nachbarn():
    for name in ("kontrollplaene", "streifen-im-netz", "gegnertypen", "kontrollansagen"):
        assert f"https://sebastianhanisch-{name}-demo.streamlit.app" in README
    assert "github.com/sebastianhanisch-net/wenige-tage-beobachtet-demo" in README
