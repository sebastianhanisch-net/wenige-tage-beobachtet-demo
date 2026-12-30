"""Reiter „Gewinn nur ungefähr bekannt“: der Plan, der im schlechtesten Fall am meisten sichert.

Der Betreiber kennt den Fahrpreis g_t jeder Linie und damit seinen Schaden (1 + theta) * g_t. Unbekannt ist nur, wie viel der Person eine
unkontrollierte Fahrt wert ist: irgendwo in [g_t - d, g_t + d] (nicht unter 0). Zugesagt wird der schlechteste Fall; bei Gleichstand wählt die Person
gegen den Betreiber. Verfahren nach Kiekintveld, Islam, Kreinovich (2013), hier um den Verzicht und eine Reserve von 0,001 Euro ergänzt:
Halbierung über den garantierten Wert, je Schritt eine Prüfung ohne Löser."""

from __future__ import annotations

import numpy as np

import wtb_constants as C

SCHRITTE = 45


def spanne(g, d: float) -> tuple[np.ndarray, np.ndarray]:
    g = np.asarray(g, dtype=float)
    return np.maximum(g - d, 0.0), g + d


def garantierter_wert(g, lo, hi, c, s: float = C.STRAFE, theta: float = C.THETA_REITER) -> float:
    """Schlechtester Betreiberwert des Plans c über alle Gewinne in [lo, hi], Gleichstand gegen den Betreiber."""
    g, c = np.asarray(g, dtype=float), np.asarray(c, dtype=float)
    u_lo = lo * (1 - c) - s * c
    u_hi = hi * (1 - c) - s * c
    r = max(float(u_lo.max()), 0.0)                        # so viel erreicht die Person sicher
    betreiber = s * c - (1 + theta) * g * (1 - c)
    werte = [float(b) for b, h in zip(betreiber, u_hi) if h >= r - 1e-9]
    if float(u_lo.max()) <= 1e-9:
        werte.append(0.0)                                   # Verzicht möglich
    return min(werte)


def _plan_fuer(g, lo, hi, wert: float, s: float, theta: float, k: float, reserve: float):
    """Plan mit der kleinsten Kontrollsumme, der `wert` garantiert, oder None, wenn die Summe über k liegt."""
    n = len(g)
    a = np.clip((wert + (1 + theta) * g) / (s + (1 + theta) * g), 0.0, 1.0)      # reicht für betreiber >= wert
    beste_summe, bester = np.inf, None
    for schwellenlinie in range(-1, n):
        if schwellenlinie < 0:
            r = 0.0                                                             # niemand muss etwas erreichen, Verzicht bleibt möglich
        else:
            t = schwellenlinie
            r = lo[t] * (1 - a[t]) - s * a[t]
            if r < 0:
                continue
        unten = np.clip((lo - r) / (lo + s), 0.0, 1.0)                           # keine Linie bringt sicher mehr als die Schwelle
        aus = np.clip((hi - r + reserve) / (hi + s), 0.0, 1.0)                   # Linie auch im günstigsten Fall unter der Schwelle
        c = np.maximum(unten, np.minimum(a, aus))
        if schwellenlinie >= 0:
            c[schwellenlinie] = a[schwellenlinie]
            if unten[schwellenlinie] > a[schwellenlinie] + 1e-12:
                continue
        summe = float(c.sum())
        if summe < beste_summe:
            beste_summe, bester = summe, c
    return bester if beste_summe <= k + 1e-12 else None


def robuster_plan(g=C.GEWINNE, d: float = 0.0, s: float = C.STRAFE, theta: float = C.THETA_REITER, k: float = 1.0,
                  reserve: float = C.RESERVE) -> tuple[float, np.ndarray]:
    """(garantierter Wert, Plan) für die Spanne ± d Euro."""
    g = np.asarray(g, dtype=float)
    lo, hi = spanne(g, d)
    c0 = _plan_fuer(g, lo, hi, 0.0, s, theta, k, reserve)
    if c0 is not None:
        return 0.0, c0
    unten, oben = float(-(1 + theta) * g.max()) - 1.0, 0.0
    plan = None
    for _ in range(SCHRITTE):
        mitte = (unten + oben) / 2
        c = _plan_fuer(g, lo, hi, mitte, s, theta, k, reserve)
        if c is None:
            oben = mitte
        else:
            unten, plan = mitte, c
    return unten, plan
