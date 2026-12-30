"""Randfälle: zwei Linien, Verzicht, Gleichstände, vollständige Abschreckung, Grenzen der Regler, PDF."""

import numpy as np
import pytest

import wtb_beobachtung as B
import wtb_constants as C
import wtb_evaluation as ev
import wtb_pdf_export as PDF
import wtb_plan as P
import wtb_robust as R


def test_zwei_linien_und_ein_tag(mini):
    g, s, theta = mini
    c, _ = P.lehrbuchplan(g, s)
    wahl = B.exakte_wahl(1, g, s, theta, c)          # am beobachteten Tag war genau eine Linie kontrolliert: er nimmt die andere
    assert wahl == pytest.approx([c[1], c[0]])


def test_vollstaendige_abschreckung_die_person_verzichtet_bei_genauer_kenntnis():
    c, U = P.lehrbuchplan((2, 2), 20)                # zwei billige Linien, hohe Strafe: ein Team schreckt beide ab
    assert U == pytest.approx(0.0, abs=1e-12) and c.sum() < 1
    wert, linie = P.bewerten((2, 2), 20, 0.5, c)
    assert wert >= 0 or linie >= 0
    assert R.robuster_plan((8, 5), 0.5, s=7)[0] == pytest.approx(0.0, abs=1e-9)


def test_verzicht_wenn_alle_schaetzwerte_hoechstens_null():
    assert B.waehle([0, 0], [0, 1]) == -1
    assert B.waehle([-1, -5], [0, 1]) == -1


def test_nie_gesehene_linie_behaelt_den_vollen_fahrpreis():
    werte = B.schaetzwerte(C.GEWINNE, C.STRAFE, 3, (3, 0, 0, 0, 0))
    assert werte[1] == 7 * 3 and werte[0] < 0


def test_ein_beobachteter_tag_gezogenes_beispiel():
    beispiel = B.strichliste(1, 1)
    assert sum(beispiel["h"]) == 1 and beispiel["wahl"] >= 0


def test_seed_grenzen():
    for seed in (0, C.SEED_MAX):
        assert sum(B.strichliste(seed, 1000)["h"]) == 1000


@pytest.mark.parametrize("theta", [min(C.THETA_WAHL), max(C.THETA_WAHL)])
@pytest.mark.parametrize("n", [min(C.N_WAHL), max(C.N_WAHL)])
def test_analyse_an_den_grenzen_der_regler(n, theta, tabelle):
    a = ev.analyse(n, theta, tabelle)
    assert np.isfinite([a.versprochen, a.beobachtet, a.vorsichtig]).all()
    assert a.beobachtet <= a.versprochen + 1e-9


def test_spanne_an_den_grenzen():
    for d in (min(C.SPANNE_WAHL), max(C.SPANNE_WAHL)):
        robust, vorsichtig, plan = ev.spanne_werte(d)
        assert robust >= vorsichtig - 1e-6 and plan.sum() <= 1 + 1e-9
    lo, hi = R.spanne((2, 9), 3.0)
    assert lo.min() == 0.0 and hi.tolist() == [5.0, 12.0]


def test_folgeschaden_null_macht_alle_drei_gleich(tabelle):
    for n in C.N_WAHL:
        a = ev.analyse(n, 0.0, tabelle)
        assert a.beobachtet == pytest.approx(a.versprochen, abs=1e-6) and a.vorsichtig == pytest.approx(a.versprochen, abs=1e-6)


def test_pdf_ersetzt_zeichen_die_die_schrift_nicht_kennt():
    assert PDF.latin1("−4,22 – θ ≤ „x“ →") == '-4,22 - theta <= "x" ->'
    daten = PDF.bericht("Titel – θ", [("Wert", "−1,00 Euro")], [{"Linie": "A", "Wahl": "← diese"}], ["**Unter** dem Plan „x“."])
    assert daten[:5] == b"%PDF-" and len(daten) > 800
