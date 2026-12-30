"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Schwelle und jede Zahl im Text."""

import numpy as np
import pytest

import wtb_constants as C
import wtb_evaluation as ev


def test_zahlen_mit_komma_und_minus():
    assert ev.komma(-3.739) == "−3,74" and ev.komma(2.0216) == "2,02" and ev.komma(-0.0001) == "0,00"
    assert ev.euro(-4.2196) == "−4,22 Euro"
    assert ev.tausender(10000) == "10.000" and ev.spanne_text(0.25) == "0,25" and ev.spanne_text(1.0) == "1"


def test_tage_wort_einzahl_und_mehrzahl():
    assert ev.tage_wort(1) == "1 beobachteten Tag" and ev.tage_wort(1000) == "1.000 beobachteten Tagen"


@pytest.mark.parametrize("h, text", [(0, "–"), (3, "|||"), (5, "|||||"), (12, "||||| ||||| ||")])
def test_strichliste_in_fuenferbloecken(h, text):
    assert ev.striche(h) == text


def test_strichzeilen_zahlen_ab_30_tagen():
    beispiel = {"h": [10, 20, 0, 0, 0], "werte": [1, 2, 3, 4, 5], "wahl": 4}
    zeilen = ev.strich_zeilen(beispiel, 30)
    assert zeilen[0]["Tage mit Kontrolle"] == "||||| |||||" and zeilen[0]["geschätzte Kontrollwahrscheinlichkeit"] == "33,3 %"
    assert [z["Wahl"] for z in zeilen] == ["", "", "", "", "← diese Linie"]
    assert ev.strich_zeilen(beispiel, 100)[1]["Tage mit Kontrolle"] == "20"


def test_darunter_ist_eine_warnung_mit_allen_drei_zahlen():
    art, text = ev.verdict_haupt(100, 0.5, -3.74, -4.37, -4.22)
    assert art == "warning"
    for teil in ("Unter dem vorsichtigen Plan", "100 beobachteten Tagen", "−4,37 Euro", "−4,22 Euro", "−3,74 Euro"):
        assert teil in text


def test_darueber_und_gleich_und_schwelle():
    assert ev.verdict_haupt(1000, 0.5, -1.0, -1.0, -2.0)[0] == "success"
    assert ev.verdict_haupt(5, 0.5, -1.0, -2.0 - C.TOL_GLEICH / 2, -2.0)[0] == "info"
    assert ev.verdict_haupt(5, 0.5, -1.0, -2.0 - 2 * C.TOL_GLEICH, -2.0)[0] == "warning"
    assert ev.verdict_haupt(5, 0.5, -1.0, -2.0 + 2 * C.TOL_GLEICH, -2.0)[0] == "success"


def test_ohne_folgeschaden_alle_drei_gleich_nur_wenn_wirklich_gleich():
    art, text = ev.verdict_haupt(10, 0.0, -2.0216, -2.0216, -2.0216)
    assert art == "info" and "Alle drei Werte sind gleich" in text and "−2,02 Euro" in text
    assert ev.verdict_haupt(10, 0.0, -2.0, -3.0, -2.0)[0] == "warning"
    assert "Alle drei" not in ev.verdict_haupt(10, 0.5, -2.0, -2.0, -2.0)[1]


def test_spannen_verdikt_drei_faelle():
    art, text = ev.verdict_spanne(0.0, -3.74, -4.22)
    assert art == "info" and "Spanne 0" in text and "0,48 Euro" in text
    art, text = ev.verdict_spanne(0.25, -4.01, -4.22)
    assert art == "success" and "0,21 Euro" in text and "± 0,25" in text
    art, text = ev.verdict_spanne(0.75, -4.22, -4.22)
    assert art == "info" and "**nichts**" in text and "± 0,75" in text


def test_zufalls_verdikt_beide_zweige():
    z = {"vorsichtig": -5.0, "zeilen": [{"n": 1, "mittel": -5.5, "darueber": 0}, {"n": 10, "mittel": -5.2, "darueber": 2}]}
    art, text = ev.verdict_zufall(z)
    assert art == "warning" and ": 2 (bei jeder gemessenen Zahl von 1 bis 10 Tagen)" in text
    z["zeilen"][1]["mittel"] = -4.0
    assert ev.verdict_zufall(z)[0] == "info"


def test_zusammenfassung_zaehlt_mit_schwelle():
    daten = {"n": [1], "spiele": [
        {"g": [], "versprochen": -1.0, "vorsichtig": -2.0, "gleichzeitig": -2.0, "beobachtet": {"1": -2.04}},
        {"g": [], "versprochen": -1.0, "vorsichtig": -2.0, "gleichzeitig": -1.5, "beobachtet": {"1": -2.06}},
        {"g": [], "versprochen": -1.0, "vorsichtig": -2.0, "gleichzeitig": -2.0, "beobachtet": {"1": -1.9}},
    ]}
    z = ev.zufall_zusammen(daten)
    assert (z["spiele"], z["gleich_wie_vorsichtig"], z["gleichzeitig_hoeher"]) == (3, 2, 1)
    assert z["gleichzeitig_abstand_max"] == pytest.approx(0.5)
    assert z["zeilen"][0]["darunter"] == 1 and z["zeilen"][0]["darueber"] == 1
    assert z["zeilen"][0]["mittel"] == pytest.approx(-2.0)


def test_grund_text_nennt_die_kontrollierten_linien(tabelle):
    text = ev.grund_text(ev.analyse(100, 0.5, tabelle))
    assert "A, B, C und D" in text and "2,02 Euro" in text


def test_analyse_ohne_verzicht_und_mit_allen_zeilen(tabelle):
    a = ev.analyse(100, 0.5, tabelle)
    assert a.verzicht == pytest.approx(0.0, abs=1e-9)
    assert a.beobachtet == pytest.approx(float(np.dot(tabelle[100], a.betreiber)))
    assert [z["Linie"] for z in ev.zeilen_linien(a)] == list(C.LINIEN)
    assert ev.zeilen_linien(a)[0]["Kontrolle, Lehrbuch-Plan"] == "36,7 %"
    assert [r["n"] for r in ev.kurve(0.5, tabelle)] == list(C.N_WAHL)
