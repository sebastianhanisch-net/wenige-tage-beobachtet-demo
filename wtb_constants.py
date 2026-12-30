"""Konstanten: das Beispiel, die Reglerwerte, die Presets und die Farben."""

# --- Beispiel: Fahrkartenkontrolle mit fünf Linien und einem Kontrollteam ----------------------------------------------------------------------
LINIEN = ("A", "B", "C", "D", "E")
GEWINNE = (9, 7, 5, 4, 2)          # Euro: Fahrpreis je Linie, so viel ist eine unkontrollierte Fahrt der Person wert
STRAFE = 10                        # Euro, die die Person bei einer Kontrolle zahlt (bekommt der Betreiber)
TEAMS = 1                          # ein Team: je Tag genau eine kontrollierte Linie

# --- Reglerwerte ---------------------------------------------------------------------------------------------------------------------------------
N_WAHL = (1, 2, 3, 5, 10, 30, 100, 300, 1000)
THETA_WAHL = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)
SPANNE_WAHL = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0)
THETA_REITER = 0.5                 # im Reiter „Gewinn nur ungefähr“ fest; nur dafür ist er gemessen
DEFAULT_N = 100
DEFAULT_THETA = 0.5
DEFAULT_SPANNE = 0.25
SEED_MAX, DEFAULT_SEED = 999999, 7
RESERVE = 0.001                    # Euro: im Reiter ist eine ausgeschlossene Linie für die Person mindestens so viel schlechter
TOL_GLEICH = 0.005                 # Euro: kleinere Unterschiede zeigt die App als „gleich“

# Bester gefundener fester Plan für genau einen beobachteten Tag (Zufallssuche über die fünf Kontrollwahrscheinlichkeiten; kein bewiesenes Optimum)
PLAN_EIN_TAG = (0.537, 0.463, 0.0, 0.0, 0.0)

# --- Presets ---------------------------------------------------------------------------------------------------------------------------------------
PRESETS = {
    "Hundert Tage (Voreinstellung)": {"n": 100, "theta": 0.5, "seed": DEFAULT_SEED},
    "Drei Tage": {"n": 3, "theta": 0.5, "seed": DEFAULT_SEED},
    "Sehr lange (1.000 Tage)": {"n": 1000, "theta": 0.5, "seed": DEFAULT_SEED},
    "Nullsumme (kein Folgeschaden)": {"n": 100, "theta": 0.0, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Hundert Tage (Voreinstellung)": "Die Person hat 100 Tage zugeschaut. Der Lehrbuch-Plan bringt dann weniger, als der vorsichtige Plan sichert.",
    "Drei Tage": "Nur drei Tage gesehen: Der Lehrbuch-Plan liegt auch dann unter dem vorsichtigen Plan.",
    "Sehr lange (1.000 Tage)": "Auch nach 1.000 Tagen kommt der Lehrbuch-Plan nicht an sein Versprechen heran.",
    "Nullsumme (kein Folgeschaden)": "Ohne Folgeschaden sind alle drei Werte gleich: Die Festlegung schadet dann nicht.",
}

# --- Farben (hell und dunkel lesbar) ------------------------------------------------------------------------------------------------------------
FARBE_LEHRBUCH = "#3d85c6"
FARBE_VERSPROCHEN = "#8a8a8a"
FARBE_VORSICHTIG = "#e07b39"
FARBE_ROBUST = "#2f8f7f"
