"""Kern gegen die Handrechnung der Mini-Instanz und gegen die Tabelle.

Handrechnung (zwei Linien, Fahrpreise 4 und 2, Strafe 2, theta = 0,5, ein Team):
Lehrbuch: 4 - 6 c1 = 2 - 4 c2 mit c1 + c2 = 1, also c = (3/5, 2/5) und Wert 2/5 für die Person. Betreiber: Linie 1 -6/5, Linie 2 -1; versprochen -1.
Vorsichtig: 8 c1 - 6 = 2 - 5 c1, also c1 = 8/13 und -14/13 auf beiden Linien.
N Tage, h = Tage auf Linie 1: Schätzwerte (4N - 6h)/N und (4h - 2N)/N; Linie 1, wenn h < 0,6 N, bei h = 0,6 N Linie 2 (lieber für den Betreiber)."""

from fractions import Fraction as Fr
from math import comb

import numpy as np
import pytest

import make_wahl
import wtb_beobachtung as B
import wtb_constants as C
import wtb_plan as P
from wtb_rng import SplitMix64


def _wert(N, g, s, theta, c):
    return float(B.exakte_wahl(N, g, s, theta, c) @ P.betreiber_werte(g, s, theta, c))


def test_lehrbuchplan_von_hand(mini):
    g, s, theta = mini
    c, U = P.lehrbuchplan(g, s)
    assert c == pytest.approx([0.6, 0.4]) and U == pytest.approx(0.4)
    assert P.betreiber_werte(g, s, theta, c) == pytest.approx([-1.2, -1.0])
    assert P.bewerten(g, s, theta, c) == (pytest.approx(-1.0), 1)


def test_vorsichtiger_plan_von_hand(mini):
    g, s, theta = mini
    v, c = P.vorsichtiger_plan(g, s, theta)
    assert v == pytest.approx(-14 / 13) and c == pytest.approx([8 / 13, 5 / 13])
    assert P.betreiber_werte(g, s, theta, c) == pytest.approx([-14 / 13, -14 / 13])


@pytest.mark.parametrize("N, erwartet", [(1, Fr(-27, 25)), (2, Fr(-141, 125)), (5, None)])
def test_wert_gegen_die_zaehlende_person_von_hand(mini, N, erwartet):
    g, s, theta = mini
    c, _ = P.lehrbuchplan(g, s)
    if erwartet is None:
        p = sum(comb(5, h) * Fr(3, 5) ** h * Fr(2, 5) ** (5 - h) for h in range(3))       # P(h <= 2); h = 3 ist der Gleichstand
        assert p == Fr(992, 3125)
        erwartet = p * Fr(-6, 5) + (1 - p) * -1
        assert float(erwartet) == pytest.approx(-1.063488, abs=1e-12)
    assert _wert(N, g, s, theta, c) == pytest.approx(float(erwartet), abs=1e-12)


def test_viele_tage_in_der_mini_instanz_liegen_unter_dem_vorsichtigen_plan(mini):
    g, s, theta = mini
    c, _ = P.lehrbuchplan(g, s)
    wert = _wert(1001, g, s, theta, c)
    assert wert == pytest.approx((-1.2 - 1.0) / 2, abs=0.01)
    assert wert < P.vorsichtiger_plan(g, s, theta)[0]


def test_wahl_bei_gleichstand_und_verzicht():
    rang = [0, 2, 1]
    assert B.waehle([5, 5, 1], rang) == 1
    assert B.waehle([5, 1, 5], rang) == 2
    assert B.waehle([0, -3, -1], rang) == -1
    assert B.waehle([1, 0, 0], rang) == 0


def test_rangfolge_hoeherer_betreiberwert_dann_kleinere_kontrolle():
    g, s = C.GEWINNE, C.STRAFE
    c, _ = P.lehrbuchplan(g, s)
    for theta in (0.0, 0.5, 2.0):
        rang = B.rangfolge(g, s, theta, c)
        assert rang[3] > rang[2] > rang[1] > rang[0]                 # unter den kontrollierten Linien: kleinere Kontrolle zuerst


def test_schaetzwerte_sind_ganze_zahlen():
    werte = B.schaetzwerte((9, 7), 10, 4, (1, 3))
    assert werte == [9 * 4 - 19, 7 * 4 - 51]


def test_tabelle_stimmt_mit_der_neuen_rechnung(tabelle):
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    assert set(tabelle) == set(C.N_WAHL)
    for N in C.N_WAHL:
        assert B.exakte_wahl(N, C.GEWINNE, C.STRAFE, C.DEFAULT_THETA, c) == pytest.approx(tabelle[N], abs=1e-9), N


def test_tabelle_summiert_zu_eins_ohne_verzicht_und_linie_e_nie(tabelle):
    for N, wahl in tabelle.items():
        assert wahl.sum() == pytest.approx(1.0, abs=1e-9), N
        assert wahl[4] == 0.0 and min(wahl) >= 0.0


def test_generator_schreibt_dieselbe_tabelle(tmp_path, monkeypatch, tabelle):
    ziel = tmp_path / "wahl.json"
    monkeypatch.setattr(B, "TABELLE", ziel)
    monkeypatch.setattr(C, "N_WAHL", (1, 10))
    make_wahl.main()
    neu = B.lade_tabelle(ziel)
    assert neu[1] == pytest.approx(tabelle[1]) and neu[10] == pytest.approx(tabelle[10])


def test_vektorisierter_zufall_ist_der_generator_der_app():
    rng = SplitMix64(12345)
    assert list(B.uniforme(12345, 50)) == [rng.random() for _ in range(50)]


def test_strichliste_zaehlt_die_gezogenen_tage():
    beispiel = B.strichliste(7, 100)
    assert sum(beispiel["h"]) == 100 and beispiel["h"][4] == 0 and len(beispiel["tage"]) == 100
    assert B.strichliste(7, 100) == beispiel
    assert B.strichliste(8, 100)["tage"] != beispiel["tage"]
    assert beispiel["tage"][:3] == B.strichliste(7, 3)["tage"]                  # dieselben Tage, nur mehr davon
    assert beispiel["werte"] == B.schaetzwerte(C.GEWINNE, C.STRAFE, 100, beispiel["h"])
    assert beispiel["werte"][beispiel["wahl"]] == max(beispiel["werte"])


def test_ziehung_trifft_die_wahrscheinlichkeiten():
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    tage = B.ziehe_tage(3, 20000, c)
    anteile = np.bincount(tage, minlength=5) / 20000
    assert anteile == pytest.approx(c, abs=0.012)


def test_linienwahl_des_lehrbuchplans_haengt_nicht_vom_folgeschaden_ab(tabelle):
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    for theta in C.THETA_WAHL:
        assert B.exakte_wahl(10, C.GEWINNE, C.STRAFE, theta, c) == pytest.approx(tabelle[10], abs=1e-9), theta


def test_umbenennen_der_linien_aendert_die_wahl_nur_mit():
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    reihenfolge = [4, 2, 0, 3, 1]
    g = [C.GEWINNE[t] for t in reihenfolge]
    c2 = np.array([c[t] for t in reihenfolge])
    a = B.exakte_wahl(7, C.GEWINNE, C.STRAFE, 0.5, c)
    b = B.exakte_wahl(7, g, C.STRAFE, 0.5, c2)
    assert b == pytest.approx([a[t] for t in reihenfolge], abs=1e-9)


def test_wert_nie_unter_dem_schlechtesten_linienwert(tabelle):
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    for theta in C.THETA_WAHL:
        ub = P.betreiber_werte(C.GEWINNE, C.STRAFE, theta, c)
        for n in C.N_WAHL:
            assert float(tabelle[n] @ ub) >= ub[c > 0].min() - 1e-9
