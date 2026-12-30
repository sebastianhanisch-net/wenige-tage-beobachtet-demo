"""Orakel für den robusten Plan: Aufzählung aller Fälle (Schwellenlinie, Menge der zugesagten Linien), je Fall ein LP, ohne Halbierung: in kleinen Spielen in
Brüchen mit eigenem Simplex (tests/exact_lp.py, Kopie aus kontrollspiel-demo), im Beispiel mit fünf Linien mit scipy (Laufzeit). Dazu die Bewertung
gegen alle Ecken der Spanne."""

import itertools
from fractions import Fraction as Fr

import numpy as np
import pytest
from scipy.optimize import linprog

import wtb_constants as C
import wtb_plan as P
import wtb_robust as R
from exact_lp import lp_max_exact
from wtb_rng import SplitMix64

ETA = Fr(1, 1000)


def _lp_scipy(ziel, A, b, _aeq, _beq):
    res = linprog([-float(x) for x in ziel], A_ub=[[float(x) for x in z] for z in A], b_ub=[float(x) for x in b],
                  bounds=[(0, None)] * len(ziel), method="highs")
    return None if res.status != 0 else (-res.fun, res.x)


def robust_faelle(g, s, th, d, loese=lp_max_exact):
    """Höchster zusagbarer Wert bei Gewinnen in [g - d, g + d] (nicht unter 0), über alle Fälle; `loese` = Bruch-Simplex oder scipy."""
    n = len(g)
    lo = [max(Fr(x) - d, Fr(0)) for x in g]
    hi = [Fr(x) + d for x in g]
    gross = (1 + th) * max(g) + 1
    best = None
    for schwelle in [-1] + list(range(n)):
        for maske in range(2 ** n):
            menge = [t for t in range(n) if maske >> t & 1]
            if schwelle >= 0 and schwelle not in menge:
                continue
            A, b = [[Fr(1)] * n + [Fr(0)]], [Fr(1)]
            for t in range(n):
                z = [Fr(0)] * (n + 1)
                z[t] = Fr(1)
                A.append(z)
                b.append(Fr(1))

            def rz():
                z = [Fr(0)] * (n + 1)
                if schwelle < 0:
                    return z, Fr(0)
                z[schwelle] = -(lo[schwelle] + s)
                return z, lo[schwelle]

            zeile, konstante = rz()
            if schwelle >= 0:
                A.append([-x for x in zeile])
                b.append(konstante)
            else:
                z = [Fr(0)] * (n + 1)
                z[n] = Fr(1)
                A.append(z)
                b.append(gross)                                                   # Wert höchstens 0 (Verzicht)
            for t in range(n):
                z = [-x for x in zeile]                                           # lo_t - (lo_t + s) c_t <= r
                z[t] += -(lo[t] + s)
                A.append(z)
                b.append(konstante - lo[t])
                if t in menge:
                    z = [Fr(0)] * (n + 1)
                    z[n] = Fr(1)
                    z[t] = -(s + (1 + th) * g[t])
                    A.append(z)
                    b.append(gross - (1 + th) * g[t])
                else:
                    z = [-x for x in zeile]                                       # hi_t - (hi_t + s) c_t <= r - eta
                    z[t] += -(hi[t] + s)
                    A.append(z)
                    b.append(konstante - ETA - hi[t])
            res = loese([Fr(0)] * n + [Fr(1)], A, b, [], [])
            if res is not None:
                wert = res[0] - (gross if isinstance(res[0], Fr) else float(gross))
                if best is None or wert > best:
                    best = wert
    return best


@pytest.mark.parametrize("d", [Fr(0), Fr(1, 10), Fr(1, 4), Fr(1, 2), Fr(3, 4), Fr(1)])
def test_robuster_wert_im_beispiel_gegen_bruchrechnung(d):
    erwartet = robust_faelle(C.GEWINNE, Fr(C.STRAFE), Fr(1, 2), d, loese=_lp_scipy)
    wert, plan = R.robuster_plan(C.GEWINNE, float(d))
    assert wert == pytest.approx(float(erwartet), abs=1e-6)
    lo, hi = R.spanne(C.GEWINNE, float(d))
    assert R.garantierter_wert(C.GEWINNE, lo, hi, plan) == pytest.approx(wert, abs=1e-6)
    assert plan.sum() <= 1 + 1e-9


def test_robuster_wert_in_zufallsspielen_gegen_bruchrechnung():
    zufall = SplitMix64(9)
    for _ in range(12):
        n = 2 + zufall.below(2)
        g = [2 + zufall.below(9) for _ in range(n)]
        s = 5 + zufall.below(10)
        d = Fr(zufall.below(5), 4)
        erwartet = robust_faelle(g, Fr(s), Fr(1, 2), d)
        assert R.robuster_plan(g, float(d), s=s)[0] == pytest.approx(float(erwartet), abs=1e-6), (g, s, d)


def test_bewertung_gegen_alle_ecken_und_ziehungen():
    """Kein Gewinn innerhalb der Spanne unterbietet die Zusage, und eine Ecke erreicht sie (bis auf die Reserve)."""
    zufall = SplitMix64(4)
    g = np.array(C.GEWINNE, float)
    for d in (0.1, 0.5, 1.0):
        wert, c = R.robuster_plan(g, d)
        lo, hi = R.spanne(g, d)

        def antwort(gewinne):
            ug = gewinne * (1 - c) - C.STRAFE * c
            ub = C.STRAFE * c - 1.5 * g * (1 - c)
            bestes = max(float(ug.max()), 0.0)
            kandidaten = [float(b) for u, b in zip(ug, ub) if u >= bestes - 1e-9]
            if bestes <= 1e-9:
                kandidaten.append(0.0)
            return min(kandidaten)                                                  # Gleichstand gegen den Betreiber

        ecken = [antwort(np.where(np.array(e), hi, lo)) for e in itertools.product([0, 1], repeat=5)]
        assert min(ecken) >= wert - 1e-6 and min(ecken) <= wert + 0.01
        for _ in range(200):
            gu = lo + np.array([zufall.random() for _ in range(5)]) * (hi - lo)
            assert antwort(gu) >= wert - 1e-6


@pytest.mark.parametrize("d", [0.0, 0.1, 0.2, 5 / 13, 0.5, 1.0])
def test_handrechnung_zwei_linien(d):
    """Fahrpreise 10 und 5, Strafe 5: vorsichtig -35/13; robust max(-5/2 - d/2, -35/13); Lehrbuch-Plan bei ungünstigem Gleichstand -3."""
    g, s = (10.0, 5.0), 5.0
    assert P.vorsichtiger_plan(g, s, 0.5)[0] == pytest.approx(-35 / 13)
    c, _ = P.lehrbuchplan(g, s)
    assert c == pytest.approx([0.6, 0.4])
    lo, hi = R.spanne(g, 0.0)
    assert R.garantierter_wert(g, lo, hi, c, s=s) == pytest.approx(-3.0)
    erwartet = max(-2.5 - d / 2, -35 / 13)
    assert R.robuster_plan(g, d, s=s, reserve=1e-9)[0] == pytest.approx(erwartet, abs=1e-6)


def test_eigenschaften_im_beispiel():
    vorsichtig = P.vorsichtiger_plan(C.GEWINNE, C.STRAFE, 0.5)[0]
    werte = [R.robuster_plan(C.GEWINNE, i * 0.05)[0] for i in range(41)]
    assert all(w >= vorsichtig - 1e-6 for w in werte)
    assert all(b <= a + 1e-6 for a, b in zip(werte, werte[1:]))                    # nie größer bei größerer Spanne
    lehrbuch = P.bewerten(C.GEWINNE, C.STRAFE, 0.5, P.lehrbuchplan(C.GEWINNE, C.STRAFE)[0])[0]
    assert werte[0] == pytest.approx(lehrbuch, abs=0.002)
    assert werte[-1] == pytest.approx(vorsichtig, abs=1e-6)
