"""Orakel: ein anderer Rechenweg als die exakte Summe der Demo.

(1) Alle Tagesfolgen (Linien hoch N) einzeln in Brüchen aufzählen. (2) Alle Zählergebnisse mit Multinomialgewichten. (3) Eigene Stichprobe.
(4) Lineare Programme (scipy) gegen die Niveaugleichung der beiden Pläne."""

import itertools
from fractions import Fraction as Fr
from math import factorial

import numpy as np
import pytest
from scipy.optimize import linprog

import make_zufall
import wtb_beobachtung as B
import wtb_constants as C
import wtb_plan as P
from wtb_rng import SplitMix64


def _plan_brueche(g, s):
    """Lehrbuch-Plan in Brüchen: die Linien mit c > 0 sind die mit g über dem Niveau."""
    ordnung = sorted(range(len(g)), key=lambda t: -g[t])
    for k in range(1, len(g) + 1):
        aktiv = ordnung[:k]
        U = (sum(Fr(g[t], g[t] + s) for t in aktiv) - 1) / sum(Fr(1, g[t] + s) for t in aktiv)
        naechstes = g[ordnung[k]] if k < len(g) else -10 ** 9
        if naechstes <= U <= min(g[t] for t in aktiv):
            break
    U = max(U, Fr(0))
    return [max(Fr(0), (g[t] - U) / (g[t] + s)) for t in range(len(g))]


def _wahl_aus_zaehlung(g, s, N, h, c, theta=Fr(1, 2)):
    """Wahl der Person zu den Zählern h, in Brüchen: höchster geschätzter Wert, dann höherer Betreiberwert, kleinere Kontrolle, frühere Linie."""
    werte = [Fr(g[t]) - Fr(g[t] + s) * Fr(h[t], N) for t in range(len(g))]
    bestes = max(werte)
    if bestes <= 0:
        return -1
    def schluessel(t):
        ub = c[t] * s - (1 - c[t]) * (1 + theta) * g[t]
        return (ub, -c[t], -t)
    return max((t for t in range(len(g)) if werte[t] == bestes), key=schluessel)


def _brute_alle_folgen(g, s, N, c):
    probs = [Fr(0)] * len(g)
    for folge in itertools.product(range(len(g)), repeat=N):
        p = Fr(1)
        for t in folge:
            p *= c[t]
        if p == 0:
            continue
        t = _wahl_aus_zaehlung(g, s, N, [folge.count(x) for x in range(len(g))], c)
        if t >= 0:
            probs[t] += p
    return [float(p) for p in probs]


def _aufteilungen(N, teile):
    if teile == 1:
        yield (N,)
        return
    for a in range(N + 1):
        for rest in _aufteilungen(N - a, teile - 1):
            yield (a,) + rest


def _brute_zaehlungen(g, s, N, c):
    cf = [float(x) for x in c]
    probs = [0.0] * len(g)
    for h in _aufteilungen(N, len(g)):
        p = float(factorial(N))
        for t, k in enumerate(h):
            p *= cf[t] ** k / factorial(k)
        if p == 0.0:
            continue
        t = _wahl_aus_zaehlung(g, s, N, h, c)
        if t >= 0:
            probs[t] += p
    return probs


@pytest.mark.parametrize("N", [1, 2, 3, 4, 5, 6])
def test_exakte_summe_gegen_alle_tagesfolgen_in_bruechen(N):
    g, s = C.GEWINNE, C.STRAFE
    c = _plan_brueche(g, s)
    assert sum(c) == 1 and c[4] == 0
    assert [float(x) for x in c] == pytest.approx(P.lehrbuchplan(g, s)[0], abs=1e-12)
    assert B.exakte_wahl(N, g, s, 0.5, [float(x) for x in c]) == pytest.approx(_brute_alle_folgen(g, s, N, c), abs=1e-12)


@pytest.mark.parametrize("N", [10, 20, 30])
def test_exakte_summe_gegen_alle_zaehlergebnisse(N):
    g, s = C.GEWINNE, C.STRAFE
    c = _plan_brueche(g, s)
    assert B.exakte_wahl(N, g, s, 0.5, [float(x) for x in c]) == pytest.approx(_brute_zaehlungen(g, s, N, c), abs=1e-9)


def test_exakte_summe_in_zufaelligen_kleinen_spielen():
    zufall = SplitMix64(11)
    geprueft = 0
    for _ in range(200):
        n = 2 + zufall.below(3)
        g = [2 + zufall.below(9) for _ in range(n)]
        s = 2 + zufall.below(12)
        c = _plan_brueche(g, s)
        if sum(c) != 1 or P.lehrbuchplan(g, s)[1] <= 0:
            continue                                                             # alle Linien abschreckbar: nicht Gegenstand
        N = 1 + zufall.below(5)
        assert B.exakte_wahl(N, g, s, 0.5, [float(x) for x in c]) == pytest.approx(_brute_alle_folgen(g, s, N, c), abs=1e-10), (g, s, N)
        geprueft += 1
    assert geprueft > 100


@pytest.mark.parametrize("N", [100, 1000])
def test_tabelle_gegen_eigene_stichprobe(N, tabelle):
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    ub = P.betreiber_werte(C.GEWINNE, C.STRAFE, 0.5, c)
    stichprobe = make_zufall.beobachtet(777 + N, 100_000, N, np.array(C.GEWINNE, float), C.STRAFE, 0.5, c)
    assert stichprobe == pytest.approx(float(tabelle[N] @ ub), abs=0.01)


def test_plaene_gegen_lineare_programme_in_zufallsspielen():
    zufall = SplitMix64(5)
    for _ in range(40):
        n = 2 + zufall.below(5)
        g = np.array([2.0 + 8.0 * zufall.random() for _ in range(n)])
        s, theta = 1.0 + 15.0 * zufall.random(), 2.0 * zufall.random()
        # Lehrbuch: min U mit g - (g + s) c <= U, U >= 0, Summe c <= 1
        A = np.hstack([-np.diag(g + s), -np.ones((n, 1))])
        A = np.vstack([A, np.append(np.ones(n), 0.0)])
        res = linprog(np.append(np.zeros(n), 1.0), A_ub=A, b_ub=np.append(-g, 1.0), bounds=[(0, 1)] * n + [(0, None)], method="highs")
        assert P.lehrbuchplan(g, s)[1] == pytest.approx(res.fun, abs=1e-8)
        # vorsichtig: max v mit s c - (1 + theta) g (1 - c) >= v
        a = (1 + theta) * g
        A = np.hstack([-np.diag(s + a), np.ones((n, 1))])
        A = np.vstack([A, np.append(np.ones(n), 0.0)])
        res = linprog(np.append(np.zeros(n), -1.0), A_ub=A, b_ub=np.append(-a, 1.0), bounds=[(0, 1)] * n + [(None, None)], method="highs")
        assert P.vorsichtiger_plan(g, s, theta)[0] == pytest.approx(-res.fun, abs=1e-8)


def test_gleichzeitiges_spiel_ist_ein_gleichgewicht():
    """Die Person mischt so, dass der Betreiber zwischen den kontrollierten Linien gleichgültig ist und keine andere Linie lieber kontrolliert."""
    g = np.array(C.GEWINNE, float)
    s, theta = C.STRAFE, 0.5
    c, U = P.lehrbuchplan(g, s)
    traeger = g - (g + s) * c >= U - 1e-7
    y = np.where(traeger, 1.0 / (s + (1 + theta) * g), 0.0)
    y /= y.sum()
    zuwachs = y * (s + (1 + theta) * g)                  # Grenznutzen einer Kontrolle auf jeder Linie
    assert zuwachs[traeger] == pytest.approx(zuwachs[traeger][0]) and all(zuwachs[~traeger] <= zuwachs[traeger][0])
    assert make_zufall.gleichzeitig(g, s, theta, c, U) == pytest.approx(float(y @ P.betreiber_werte(g, s, theta, c)))
