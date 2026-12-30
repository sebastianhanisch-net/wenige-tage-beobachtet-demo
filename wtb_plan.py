"""Die beiden Pläne aus einer Niveaugleichung (kein Löser).

Je Linie t: Fahrpreis g_t, Strafe s, Folgeschaden theta, Kontrollwahrscheinlichkeit c_t.
Betreiber: kontrolliert +s, sonst -(1 + theta) * g_t. Person: kontrolliert -s, sonst +g_t, Verzicht 0.

* Lehrbuch-Plan: das kleinste Niveau U >= 0, das mit den Teams erreichbar ist: c_t = max(0, (g_t - U) / (g_t + s)), Summe k. Für eine Person,
  die c genau kennt, ist damit jede Linie höchstens U wert. Er hängt nicht von theta ab.
* Vorsichtiger Plan: der höchste Wert v, den jede Linie dem Betreiber bringt: s * c_t - (1 + theta) * g_t * (1 - c_t) >= v."""

from __future__ import annotations

import numpy as np

TOL = 1e-7


def niveau(z, nenner, k: float = 1.0, untergrenze: float | None = None) -> tuple[float, np.ndarray]:
    """U mit Summe_t max(0, (z_t - U) / nenner_t) = k (mit `untergrenze`: U nicht darunter). Gibt (U, c)."""
    z = np.asarray(z, dtype=float)
    nenner = np.asarray(nenner, dtype=float)
    if untergrenze is not None and np.maximum(0.0, (z - untergrenze) / nenner).sum() <= k + 1e-12:
        u = float(untergrenze)
    else:
        ordnung = np.argsort(-z, kind="stable")
        u = None
        for anzahl in range(1, len(z) + 1):
            aktiv = ordnung[:anzahl]
            kandidat = (np.sum(z[aktiv] / nenner[aktiv]) - k) / np.sum(1.0 / nenner[aktiv])
            naechstes = z[ordnung[anzahl]] if anzahl < len(z) else -np.inf
            if naechstes - 1e-12 <= kandidat <= z[aktiv].min() + 1e-12:
                u = float(kandidat)
                break
        if u is None:
            raise ValueError("kein Niveau gefunden")
    return u, np.clip((z - u) / nenner, 0.0, 1.0)


def betreiber_werte(g, s: float, theta: float, c) -> np.ndarray:
    """Betreiberwert je Linie, falls die Person diese Linie wählt."""
    g, c = np.asarray(g, dtype=float), np.asarray(c, dtype=float)
    return c * s - (1.0 - c) * (1.0 + theta) * g


def gegner_werte(g, s: float, c) -> np.ndarray:
    g, c = np.asarray(g, dtype=float), np.asarray(c, dtype=float)
    return g - (g + s) * c


def bewerten(g, s: float, theta: float, c) -> tuple[float, int]:
    """Betreiberwert, wenn die Person c genau kennt; bei Gleichstand (Abstand <= 1e-7) entscheidet sie zugunsten des Betreibers.
    Gibt (Wert, Linie); Linie -1 = Verzicht."""
    ug = gegner_werte(g, s, c)
    ub = betreiber_werte(g, s, theta, c)
    bestes = max(float(ug.max()), 0.0)
    kandidaten = [(float(ub[t]), t) for t in range(len(ug)) if ug[t] >= bestes - TOL]
    if bestes <= TOL:
        kandidaten.append((0.0, -1))
    wert, linie = max(kandidaten)
    return wert, linie


def lehrbuchplan(g, s: float, k: float = 1.0) -> tuple[np.ndarray, float]:
    """(c, U) des Lehrbuch-Plans."""
    g = np.asarray(g, dtype=float)
    u, c = niveau(g, g + s, k, 0.0)
    return c, u


def vorsichtiger_plan(g, s: float, theta: float, k: float = 1.0) -> tuple[float, np.ndarray]:
    """(gesicherter Wert, c) des vorsichtigen Plans."""
    a = (1.0 + theta) * np.asarray(g, dtype=float)
    # s * c - a * (1 - c) = v  <=>  c = (v + a) / (s + a); mit u = -v ist das dieselbe Niveaugleichung
    u, c = niveau(a, s + a, k, None)
    return -u, c
