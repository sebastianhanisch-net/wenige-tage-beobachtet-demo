"""Rechnet die vorgerechnete Tabelle data/wahl.json neu: je Zahl der Tage die exakte Wahrscheinlichkeit, mit der die zählende Person beim
Lehrbuch-Plan jede Linie wählt. Aufruf im Demo-Ordner: python tools/make_wahl.py"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import wtb_beobachtung as B  # noqa: E402
import wtb_constants as C  # noqa: E402
import wtb_plan as P  # noqa: E402


def main() -> None:
    c, _ = P.lehrbuchplan(C.GEWINNE, C.STRAFE)
    wahl = {}
    for N in C.N_WAHL:
        werte = B.exakte_wahl(N, C.GEWINNE, C.STRAFE, C.DEFAULT_THETA, c)
        wahl[str(N)] = [round(float(x), 12) for x in werte]
        print(N, wahl[str(N)])
    daten = {"gewinne": list(C.GEWINNE), "strafe": C.STRAFE, "plan": [round(float(x), 12) for x in c], "wahl": wahl}
    B.TABELLE.parent.mkdir(exist_ok=True)
    B.TABELLE.write_text(json.dumps(daten, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
