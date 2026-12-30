"""Rechnet data/zufall.json neu: 100 Fahrkartenspiele (fünf Linien, Fahrpreise gleichverteilt 2 bis 10 Euro, Strafe 10, Folgeschaden 0,5,
ein Team), je Spiel versprochener, vorsichtiger und gleichzeitiger Wert sowie der Wert gegen die zählende Person (4.000 Folgen je Zahl der Tage).
Braucht scipy (nur für dieses Skript und die Tests). Aufruf im Demo-Ordner: python tools/make_zufall.py"""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import wtb_beobachtung as B  # noqa: E402
import wtb_constants as C  # noqa: E402
import wtb_plan as P  # noqa: E402
from wtb_rng import SplitMix64  # noqa: E402

SPIELE, LAEUFE = 100, 4000
NS = (1, 3, 10, 30, 100, 300, 1000, 10000)
THETA = 0.5
ZIEL = ROOT / "data" / "zufall.json"


def fahrpreise(i: int) -> np.ndarray:
    """Fahrpreise des Spiels i aus einem eigenen Zufallsstrom."""
    seed = int.from_bytes(hashlib.sha256(f"plan4|spiel|{i}".encode("utf-8")).digest()[:8], "little")
    zufall = SplitMix64(seed)
    return np.array([2.0 + 8.0 * zufall.random() for _ in range(5)])


def gleichzeitig(g, s: float, theta: float, c, U: float) -> float:
    """Wert, wenn beide ziehen, ohne etwas zu sehen: die Person mischt über die Linien auf dem Niveau U mit Gewicht 1 / (s + (1 + theta) g)."""
    traeger = g - (g + s) * c >= U - 1e-7
    y = np.where(traeger, 1.0 / (s + (1 + theta) * g), 0.0)
    y /= y.sum()
    return float(np.dot(y, P.betreiber_werte(g, s, theta, c)))


def tage_je_linie(seed: int, laeufe: int, N: int, c: np.ndarray) -> np.ndarray:
    """h[Lauf, Linie]: Kontrolltage (multinomial), aus demselben Zufallsgenerator wie die App (vektorisiert)."""
    n = len(c)
    u = np.maximum(B.uniforme(seed, laeufe * 2 * n).reshape(2 * n, laeufe), 2.0 ** -60)
    h = np.zeros((laeufe, n), dtype=np.int64)
    rest = np.full(laeufe, N, dtype=np.int64)
    rest_p = float(np.sum(c))
    aktiv = [t for t in range(n) if c[t] > 1e-12]
    for t in aktiv[:-1]:
        h[:, t] = binom.ppf(u[t], rest, min(1.0, c[t] / rest_p)).astype(np.int64)
        rest -= h[:, t]
        rest_p -= c[t]
    h[:, aktiv[-1]] = rest
    return h


def beobachtet(seed: int, laeufe: int, N: int, g, s: float, theta: float, c) -> float:
    """Mittlerer Betreiberwert gegen die zählende Person (Gleichstand zugunsten des Betreibers)."""
    ub = P.betreiber_werte(g, s, theta, c)
    h = tage_je_linie(seed, laeufe, N, c)
    werte = g * N - (g + s) * h
    bestes = werte.max(axis=1)
    rang = np.array(B.rangfolge(g, s, theta, c), dtype=float)
    punkte = np.where(werte >= bestes[:, None] - 1e-7, rang[None, :], -1.0)
    wahl = punkte.argmax(axis=1)
    wahl[bestes <= 1e-7] = -1
    return float(np.where(wahl < 0, 0.0, ub[np.maximum(wahl, 0)]).mean())


NS_VORWISSEN = (1, 10, 100, 1000)
VORWISSEN = 2.0                      # Gewicht des Vorwissens in Tagen (je Linie ein Fünftel)


def mit_vorwissen(seed: int, laeufe: int, N: int, g, s: float, theta: float, c) -> float:
    """Wie `beobachtet`, aber die Person mischt ihre Häufigkeit mit einem Vorwissen (ein Fünftel je Linie, Gewicht 2 Tage)."""
    ub = P.betreiber_werte(g, s, theta, c)
    h = tage_je_linie(seed, laeufe, N, c)
    dichte = (h + VORWISSEN / len(g)) / (N + VORWISSEN)
    werte = g - (g + s) * dichte
    bestes = werte.max(axis=1)
    rang = np.array(B.rangfolge(g, s, theta, c), dtype=float)
    punkte = np.where(werte >= bestes[:, None] - 1e-7, rang[None, :], -1.0)
    wahl = punkte.argmax(axis=1)
    wahl[bestes <= 1e-7] = -1
    return float(np.where(wahl < 0, 0.0, ub[np.maximum(wahl, 0)]).mean())


def spiel(i: int, ns=NS, ns_vorwissen=NS_VORWISSEN) -> dict:
    g = fahrpreise(i)
    c, U = P.lehrbuchplan(g, C.STRAFE)
    v, _ = P.vorsichtiger_plan(g, C.STRAFE, THETA)
    return {
        "g": [float(x) for x in g],
        "versprochen": P.bewerten(g, C.STRAFE, THETA, c)[0],
        "vorsichtig": v,
        "gleichzeitig": gleichzeitig(g, C.STRAFE, THETA, c, U),
        "beobachtet": {str(N): beobachtet(100_000 + 17 * i + N, LAEUFE, N, g, C.STRAFE, THETA, c) for N in ns},
        "vorwissen": {str(N): mit_vorwissen(100_000 + 17 * i + N, LAEUFE, N, g, C.STRAFE, THETA, c) for N in ns_vorwissen},
    }


def main() -> None:
    spiele = [spiel(i) for i in range(SPIELE)]
    ZIEL.parent.mkdir(exist_ok=True)
    ZIEL.write_text(json.dumps({"laeufe": LAEUFE, "theta": THETA, "n": list(NS), "spiele": spiele}, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
