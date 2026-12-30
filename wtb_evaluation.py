"""Kennzahlen, Zeilen für Tabellen und die Verdikte (reine Funktionen: die App ruft st.<Art>(Text))."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import wtb_beobachtung as B
import wtb_constants as C
import wtb_plan as P
import wtb_robust as R

ZUFALL = Path(__file__).resolve().parent / "data" / "zufall.json"
TAGE_ZUFALL = (1, 10, 100, 1000)
VORAUSSETZUNGEN = ("Voraussetzungen: Der Gegner kennt Fahrpreise und Strafe, zählt nur rohe Häufigkeiten ohne Vorwissen, die Tage werden unabhängig "
                   "gezogen, er entscheidet einmal nach den N Tagen und darf verzichten; der Folgeschaden ist größer als 0.")


# --- Zahlen als Text ----------------------------------------------------------------------------------------------------------------------------


def komma(x: float, stellen: int = 2) -> str:
    """Dezimalkomma und typografisches Minus; -0,00 wird 0,00."""
    text = f"{x:.{stellen}f}".replace(".", ",")
    if text.startswith("-"):
        return "0" + text[2:] if set(text[1:]) <= {"0", ","} else "−" + text[1:]
    return text


def tausender(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def euro(x: float) -> str:
    return f"{komma(x)} Euro"


def tage_wort(n: int) -> str:
    """„1 beobachteten Tag“, „1.000 beobachteten Tagen“ (Dativ)."""
    return "1 beobachteten Tag" if n == 1 else f"{tausender(n)} beobachteten Tagen"


# --- Hauptansicht -------------------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Analyse:
    n: int
    theta: float
    c: np.ndarray            # Lehrbuch-Plan
    niveau: float            # so viel ist jede kontrollierte Linie der Person dort wert
    c_vorsichtig: np.ndarray
    versprochen: float
    linie_versprochen: int
    beobachtet: float
    vorsichtig: float
    wahl: np.ndarray         # P(Person wählt Linie t)
    verzicht: float
    betreiber: np.ndarray    # Betreiberwert je Linie im Lehrbuch-Plan


def analyse(n: int, theta: float, tabelle: dict) -> Analyse:
    """Wert des Lehrbuch-Plans gegen die zählende Person: vorgerechnete Wahl-Wahrscheinlichkeiten, Folgeschaden eingesetzt."""
    c, niveau = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    versprochen, linie = P.bewerten(C.GEWINNE, C.STRAFE, theta, c)
    vorsichtig, cv = P.vorsichtiger_plan(C.GEWINNE, C.STRAFE, theta)
    betreiber = P.betreiber_werte(C.GEWINNE, C.STRAFE, theta, c)
    wahl = tabelle[n]
    return Analyse(n, theta, c, niveau, cv, versprochen, linie, float(wahl @ betreiber), vorsichtig, wahl, max(0.0, 1.0 - float(wahl.sum())), betreiber)


def kurve(theta: float, tabelle: dict) -> list[dict]:
    """Je wählbarer Zahl der Tage der Wert des Lehrbuch-Plans gegen die zählende Person."""
    return [{"n": N, "wert": analyse(N, theta, tabelle).beobachtet} for N in C.N_WAHL]


def zeilen_linien(a: Analyse) -> list[dict]:
    return [
        {
            "Linie": C.LINIEN[t],
            "Fahrpreis": euro(C.GEWINNE[t]),
            "Kontrolle, Lehrbuch-Plan": f"{komma(100 * a.c[t], 1)} %",
            "Kontrolle, vorsichtiger Plan": f"{komma(100 * a.c_vorsichtig[t], 1)} %",
            "Wert, wenn gewählt (Lehrbuch)": euro(a.betreiber[t]),
            "Wahl der Person": f"{komma(100 * a.wahl[t], 1)} %",
        }
        for t in range(len(C.LINIEN))
    ]


def strich_zeilen(beispiel: dict, n: int) -> list[dict]:
    """Die gezogenen Tage als Strichliste mit Schätzung und Wahl."""
    zeilen = []
    for t, name in enumerate(C.LINIEN):
        h = beispiel["h"][t]
        wert = beispiel["werte"][t] / n
        zeilen.append({
            "Linie": name,
            "Tage mit Kontrolle": striche(h) if n <= 30 else tausender(h),
            "geschätzte Kontrollwahrscheinlichkeit": f"{komma(100 * h / n, 1)} %",
            "geschätzter Gewinn der Fahrt": euro(wert),
            "Wahl": "← diese Linie" if beispiel["wahl"] == t else "",
        })
    return zeilen


def striche(h: int) -> str:
    """Strichliste in Fünferblöcken; 0 wird „–“."""
    if h == 0:
        return "–"
    block, rest = divmod(h, 5)
    return " ".join(["|||||"] * block + (["|" * rest] if rest else []))


def verdict_haupt(n: int, theta: float, versprochen: float, beobachtet: float, vorsichtig: float) -> tuple[str, str]:
    """Unter, gleich oder über dem vorsichtigen Plan; bei theta = 0 sind alle drei Werte gleich."""
    gleich_alle = max(abs(versprochen - vorsichtig), abs(beobachtet - vorsichtig)) <= C.TOL_GLEICH
    if theta == 0 and gleich_alle:
        return "info", (f"**Alle drei Werte sind gleich** ({euro(vorsichtig)} je Tag): Ohne Folgeschaden (θ = 0) nimmt die Person dem Betreiber "
                        "genau das, was sie selbst gewinnt, und die Festlegung schadet auch bei wenigen Tagen nicht.")
    abstand = beobachtet - vorsichtig
    zahlen = (f"Nach {tage_wort(n)} bringt der Lehrbuch-Plan **{euro(beobachtet)}** je Tag; der vorsichtige Plan sichert "
              f"**{euro(vorsichtig)}**, versprochen waren {euro(versprochen)}.")
    if abstand < -C.TOL_GLEICH:
        return "warning", f"**Unter dem vorsichtigen Plan.** {zahlen} Wer die Zahl der Tage kennt, kann es besser."
    if abstand > C.TOL_GLEICH:
        return "success", f"**Über dem vorsichtigen Plan.** {zahlen}"
    return "info", f"**Gleich dem vorsichtigen Plan** (Unterschied unter {komma(C.TOL_GLEICH, 3)} Euro). {zahlen}"


def grund_text(a: Analyse) -> str:
    """Warum die Zählung schadet: mehrere Linien sind der Person im Lehrbuch-Plan gleich viel wert."""
    gleich = [C.LINIEN[t] for t in range(len(C.LINIEN)) if a.c[t] > 1e-12]
    return (f"Grund: Im Lehrbuch-Plan sind der Person die Linien {', '.join(gleich[:-1])} und {gleich[-1]} gleich viel wert ({euro(a.niveau)}). "
            "Dann entscheidet der Zufall ihrer Schätzung, welche sie nimmt, und nicht mehr die für den Betreiber günstigste.")


# --- Reiter: Gewinn nur ungefähr bekannt -------------------------------------------------------------------------------------------------------------


def spanne_werte(d: float) -> tuple[float, float, np.ndarray]:
    """(garantierter Wert des robusten Plans, gesicherter Wert des vorsichtigen Plans, robuster Plan) bei Folgeschaden THETA_REITER."""
    robust, plan = R.robuster_plan(C.GEWINNE, d)
    vorsichtig, _ = P.vorsichtiger_plan(C.GEWINNE, C.STRAFE, C.THETA_REITER)
    return robust, vorsichtig, plan


def spanne_punkte(schritt: float = 0.025) -> list[dict]:
    """Beide Werte auf einem feinen Raster der Spanne von 0 bis zur größten Stufe."""
    anzahl = int(round(max(C.SPANNE_WAHL) / schritt))
    zeilen = []
    for i in range(anzahl + 1):
        d = i * schritt
        robust, vorsichtig, _ = spanne_werte(d)
        zeilen.append({"spanne": d, "robust": robust, "vorsichtig": vorsichtig})
    return zeilen


def spanne_text(d: float) -> str:
    return f"{d:g}".replace(".", ",")


def verdict_spanne(d: float, robust: float, vorsichtig: float) -> tuple[str, str]:
    if d == 0:
        return "info", (f"Ist der Gewinn genau bekannt (Spanne 0), sichert der beste Plan **{euro(robust)}** je Tag, der vorsichtige "
                        f"{euro(vorsichtig)}: Das Wissen über die Gewinne ist hier {euro(robust - vorsichtig)} je Tag wert.")
    if robust - vorsichtig > C.TOL_GLEICH:
        return "success", (f"Bei ± {spanne_text(d)} Euro sichert das Schätzen noch **{euro(robust - vorsichtig)}** je Tag mehr als der vorsichtige Plan "
                           f"({euro(robust)} gegen {euro(vorsichtig)}).")
    return "info", (f"Bei ± {spanne_text(d)} Euro bringt das Schätzen **nichts** mehr: Der beste Plan für den schlechtesten Fall sichert so viel wie der "
                    f"vorsichtige ({euro(vorsichtig)} je Tag).")


# --- 100 Zufallsspiele (vorgerechnet) -----------------------------------------------------------------------------------------------------------------


def lade_zufall(pfad: Path = ZUFALL) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def zufall_zusammen(daten: dict) -> dict:
    """Mittel über die Spiele und Zählungen gegen den vorsichtigen Plan (Schwelle 0,05 Euro)."""
    spiele = daten["spiele"]
    vorsichtig = np.array([s["vorsichtig"] for s in spiele])
    gleichzeitig = np.array([s["gleichzeitig"] for s in spiele])
    zeilen = []
    for N in daten["n"]:
        werte = np.array([s["beobachtet"][str(N)] for s in spiele])
        zeilen.append({"n": N, "mittel": float(werte.mean()), "darunter": int(np.sum(werte < vorsichtig - 0.05)),
                       "darueber": int(np.sum(werte > vorsichtig + 0.05))})
    return {
        "spiele": len(spiele),
        "versprochen": float(np.mean([s["versprochen"] for s in spiele])),
        "vorsichtig": float(vorsichtig.mean()),
        "gleichzeitig": float(gleichzeitig.mean()),
        "gleich_wie_vorsichtig": int(np.sum(np.abs(gleichzeitig - vorsichtig) < 1e-9)),
        "gleichzeitig_hoeher": int(np.sum(gleichzeitig > vorsichtig + 1e-9)),
        "gleichzeitig_abstand_max": float(np.max(gleichzeitig - vorsichtig)),
        "zeilen": zeilen,
    }


def zufall_tabelle(z: dict) -> list[dict]:
    zeilen = [{"Person": "kennt die Wahrscheinlichkeiten (versprochen)", "Mittel über 100 Spiele": euro(z["versprochen"]), "Spiele unter dem vorsichtigen Plan": "–"}]
    for r in z["zeilen"]:
        if r["n"] in TAGE_ZUFALL:
            zeilen.append({"Person": f"zählt {tausender(r['n'])} {'Tag' if r['n'] == 1 else 'Tage'}", "Mittel über 100 Spiele": euro(r["mittel"]),
                           "Spiele unter dem vorsichtigen Plan": f"{r['darunter']} von {z['spiele']}"})
    zeilen.append({"Person": "vorsichtiger Plan (gesichert)", "Mittel über 100 Spiele": euro(z["vorsichtig"]), "Spiele unter dem vorsichtigen Plan": "–"})
    return zeilen


def verdict_zufall(z: dict) -> tuple[str, str]:
    schlechter = all(r["mittel"] < z["vorsichtig"] for r in z["zeilen"])
    darueber = max(r["darueber"] for r in z["zeilen"])
    if schlechter:
        return "warning", (f"**Nicht nur das Beispiel:** Bei jeder gemessenen Zahl der Tage liegt der Lehrbuch-Plan im Mittel unter dem vorsichtigen Plan. "
                           f"Spiele, in denen er um mehr als 0,05 Euro darüber liegt: {darueber} (bei jeder gemessenen Zahl von {tausender(z['zeilen'][0]['n'])} bis "
                           f"{tausender(z['zeilen'][-1]['n'])} Tagen).")
    return "info", "Der Lehrbuch-Plan liegt nicht bei jeder gemessenen Zahl der Tage im Mittel unter dem vorsichtigen Plan."
