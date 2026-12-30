"""Die Person, die nur zählt: Schätzwerte, Linienwahl, gezogene Tage und die exakte Wahrscheinlichkeit jeder Wahl.

Sie sieht N Tage, an jedem genau eine kontrollierte Linie (unabhängig gezogen mit den Wahrscheinlichkeiten c), h_t = Zahl der Tage auf Linie t.
Geschätzter Wert der Linie t mal N: g_t * N - (g_t + s) * h_t (ganze Zahl). Sie nimmt die Linie mit dem größten Wert, verzichtet, wenn keiner
positiv ist, und entscheidet Gleichstände zugunsten des Betreibers (siehe `rangfolge`)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import wtb_constants as C
import wtb_plan as P
from wtb_rng import SplitMix64

TABELLE = Path(__file__).resolve().parent / "data" / "wahl.json"


def rangfolge(g, s: float, theta: float, c) -> list[int]:
    """Rang je Linie für den Gleichstand (höher = bevorzugt): erst der höhere Betreiberwert, bei gleichem Wert die kleinere Kontrollwahrscheinlichkeit,
    dann die frühere Linie. Beim Lehrbuch-Plan hängt die Reihenfolge damit nicht an theta."""
    ub = P.betreiber_werte(g, s, theta, c)
    n = len(ub)
    ordnung = sorted(range(n), key=lambda t: (round(float(ub[t]), 9), -round(float(c[t]), 12), -t))
    rang = [0] * n
    for r, t in enumerate(ordnung):
        rang[t] = r
    return rang


def schaetzwerte(g, s, N: int, h) -> list:
    """Geschätzter Wert jeder Linie mal N (ganzzahlig bei ganzzahligen g und s)."""
    return [int(gt) * N - (int(gt) + int(s)) * int(ht) for gt, ht in zip(g, h)]


def waehle(werte, rang) -> int:
    """Gewählte Linie, -1 = Verzicht."""
    bestes = max(werte)
    if bestes <= 0:
        return -1
    return max((t for t, w in enumerate(werte) if w == bestes), key=lambda t: rang[t])


# --- gezogene Tage -------------------------------------------------------------------------------------------------------------------------------


def ziehe_tage(seed: int, N: int, c) -> list[int]:
    """Kontrollierte Linie an jedem der N Tage, aus dem eigenen Zufallsgenerator."""
    zufall = SplitMix64(int(seed))
    wahrscheinlichkeiten = [float(x) for x in c]
    return [zufall.choice(wahrscheinlichkeiten) for _ in range(N)]


def strichliste(seed: int, N: int, g=C.GEWINNE, s: float = C.STRAFE, theta: float = C.DEFAULT_THETA) -> dict:
    """Ein gezogenes Beispiel zum Lehrbuch-Plan: Tage je Linie, Schätzwerte und die Wahl der Person."""
    c, _ = P.lehrbuchplan(g, s)
    tage = ziehe_tage(seed, N, c)
    h = [tage.count(t) for t in range(len(g))]
    werte = schaetzwerte(g, s, N, h)
    return {"h": h, "werte": werte, "wahl": waehle(werte, rangfolge(g, s, theta, c)), "tage": tage}


# --- exakte Wahrscheinlichkeiten --------------------------------------------------------------------------------------------------------------


def _binomtafel(N: int, p: float) -> tuple[np.ndarray, np.ndarray]:
    """(T, Summen): T[n, k] = P(k Treffer in n Versuchen), n und k bis N; Summen[n, k] = P(höchstens k)."""
    T = np.zeros((N + 1, N + 1))
    T[0, 0] = 1.0
    for n in range(1, N + 1):
        T[n, 1:n + 1] = p * T[n - 1, 0:n]
        T[n, 0:n] += (1.0 - p) * T[n - 1, 0:n]
    return T, np.cumsum(T, axis=1)


def exakte_wahl(N: int, g, s: int, theta: float, c) -> np.ndarray:
    """P(Person wählt Linie t) für alle Linien, exakt (Summe über alle Zählergebnisse); der Rest bis 1 ist Verzicht.
    Ganzzahlige g und s, ein Team (Summe c = 1), höchstens vier Linien mit c > 0."""
    g = [int(x) for x in g]
    n = len(g)
    c = [float(x) for x in c]
    if abs(sum(c) - 1.0) > 1e-9:
        raise ValueError("ein Team mit voller Auslastung erwartet (Summe c = 1)")
    aktiv = [t for t in range(n) if c[t] > 1e-12]
    if len(aktiv) > 4:
        raise ValueError("höchstens vier Linien mit c > 0")
    rang = rangfolge(g, s, theta, c)
    tafeln: dict = {}

    def tafel(p):
        p = min(max(p, 0.0), 1.0)
        key = round(p, 15)
        if key not in tafeln:
            tafeln[key] = _binomtafel(N, p)
        return tafeln[key]

    def summe(S, r, k):
        """P(höchstens k bei r Versuchen), 0 für k < 0 (vektorisiert)."""
        k = np.minimum(k, r)
        return np.where(k >= 0, S[r, np.maximum(k, 0)], 0.0)

    def alle_erreichen(M, linien):
        """P(jede Linie bekommt mindestens ihre Schwelle), wenn M Tage mit den Anteilen der Linien (Summe 1) auf sie fallen."""
        if not linien:
            return 1.0 if M == 0 else 0.0
        if M < sum(s_min for _, s_min in linien):
            return 0.0
        (p_a, lo_a), weitere = linien[0], linien[1:]
        if not weitere:
            return 1.0
        rest_p = 1.0 - p_a
        if len(weitere) == 1:
            _, S = tafel(p_a)
            oben = M - weitere[0][1]
            return float(summe(S, M, np.array(oben)) - summe(S, M, np.array(lo_a - 1)))
        oben = M - sum(s_min for _, s_min in weitere)
        ha = np.arange(lo_a, oben + 1)
        gewichte = tafel(p_a)[0][M, ha]
        r = M - ha
        if len(weitere) == 2:
            (p_b, lo_b), (_, lo_d) = weitere
            _, Sb = tafel(p_b / rest_p)
            teil = summe(Sb, r, r - lo_d) - summe(Sb, r, np.full(len(r), lo_b - 1))
            return float(np.dot(gewichte, np.maximum(teil, 0.0)))
        anteile = [(p / rest_p, s_min) for p, s_min in weitere]
        return float(sum(float(g_h) * alle_erreichen(int(m), anteile) for g_h, m in zip(gewichte, r) if g_h > 1e-18))

    wahrscheinlich = np.zeros(n)
    for t in range(n):
        j = np.arange(N + 1) if t in aktiv else np.array([0])
        eigen = g[t] * N - (g[t] + s) * j                      # Schätzwert von t mal N
        if t not in aktiv:
            gewicht = np.ones(1)
        elif c[t] >= 1.0 - 1e-12:
            gewicht = (j == N).astype(float)
        else:
            gewicht = tafel(c[t])[0][N, j]
        gut = eigen > 0                                        # sonst Verzicht
        schwelle = {}
        for o in range(n):
            if o == t:
                continue
            grenz = g[o] * N - eigen                           # o darf t nicht schlagen
            m = g[o] + s
            if rang[t] > rang[o]:
                nötig = -((-grenz) // m)                       # h_o >= grenz / m
            else:
                nötig = grenz // m + 1                         # h_o > grenz / m
            nötig = np.maximum(nötig, 0)
            if c[o] <= 1e-12:
                gut = gut & (nötig <= 0)                       # nie kontrolliert: h_o = 0
            else:
                schwelle[o] = nötig
        andere = [o for o in aktiv if o != t]
        M = N - j
        rest = 1.0 - (c[t] if t in aktiv else 0.0)
        stellen = np.nonzero(gut & (gewicht > 1e-18))[0]
        anteil = np.zeros(len(j))
        for i in stellen:
            anteil[i] = alle_erreichen(int(M[i]), [(c[o] / rest, int(schwelle[o][i])) for o in andere])
        wahrscheinlich[t] = float(np.dot(gewicht, anteil))
    return wahrscheinlich


def lade_tabelle(pfad: Path = TABELLE) -> dict:
    """Die vorgerechnete Tabelle der Linienwahl beim Lehrbuch-Plan: {N: Array der Länge 5}."""
    daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    return {int(N): np.array(werte) for N, werte in daten["wahl"].items()}


def uniforme(seed: int, anzahl: int) -> np.ndarray:
    """Die ersten `anzahl` Werte von SplitMix64(seed).random(), vektorisiert (bitgleich)."""
    with np.errstate(over="ignore"):
        z = np.uint64(seed) + np.uint64(0x9E3779B97F4A7C15) * np.arange(1, anzahl + 1, dtype=np.uint64)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)
