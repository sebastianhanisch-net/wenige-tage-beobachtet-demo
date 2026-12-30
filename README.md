# Nur wenige Tage gesehen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-wenige-tage-beobachtet-demo.streamlit.app/)** · [Code](https://github.com/sebastianhanisch-net/wenige-tage-beobachtet-demo)

Teil der Reihe „Kontrollen gegen Beobachter“ in den „Konzepte“-Demos der Website „Sebastian Hanisch – Operations Research und Machine Learning“. Verwandte Demos der Reihe:
[Nicht jeder Plan ist erlaubt](https://sebastianhanisch-kontrollplaene-demo.streamlit.app), [Streifen im Netz](https://sebastianhanisch-streifen-im-netz-demo.streamlit.app),
[Verschiedene Gegner](https://sebastianhanisch-gegnertypen-demo.streamlit.app) und [Ansagen, die auch als Bluff abschrecken](https://sebastianhanisch-kontrollansagen-demo.streamlit.app).

## Die Frage

Ein Betreiber kontrolliert mit einem Team fünf Linien und legt fest, mit welcher Kontrollwahrscheinlichkeit es auf jede geht. Das Lehrbuch rechnet damit, dass der Gegner
diese Wahrscheinlichkeiten genau kennt. Was bleibt vom versprochenen Wert, wenn er sie nur aus wenigen beobachteten Tagen schätzt?

## Modell

* Fünf Linien mit den Fahrpreisen 9, 7, 5, 4 und 2 Euro, Strafe 10 Euro, ein Team, erfundene Zahlen.
* Die Person wählt eine Linie oder verzichtet. Wird sie kontrolliert, verliert sie 10 Euro (der Betreiber bekommt sie), sonst gewinnt sie den Fahrpreis, und der Betreiber
  verliert das (1 + θ)-Fache des Fahrpreises (θ: Folgeschaden, Voreinstellung 0,5).
* **Lehrbuch-Plan:** Festlegung gegen genaue Kenntnis (Niveaugleichung). **Vorsichtiger Plan:** höchster Wert, den jede Linie bringt.
* **Schätzer:** N unabhängig gezogene Tage, je Linie zählen, Häufigkeit h/N ohne Vorwissen, beste Linie (oder Verzicht, wenn keine lohnt), einmal entscheiden.
  Gleichstände zugunsten des Betreibers.

Die Wahl-Wahrscheinlichkeiten der Linien werden exakt über alle Zählergebnisse gerechnet und als kleine Tabelle vorgerechnet (`data/wahl.json`, `tools/make_wahl.py`);
sie hängen beim Lehrbuch-Plan nicht von θ ab, θ wird live eingesetzt.

## Befunde (im Beispiel, Folgeschaden 0,5, Euro je Tag)

Versprochen sind −3,74, der vorsichtige Plan sichert −4,22. Gegen die zählende Person bringt der Lehrbuch-Plan:

| Beobachtete Tage | 1 | 2 | 3 | 5 | 10 | 30 | 100 | 300 | 1.000 |
|---|---|---|---|---|---|---|---|---|---|
| Lehrbuch-Plan | −4,73 | −4,54 | −4,35 | −4,40 | −4,37 | −4,38 | −4,37 | −4,37 | −4,38 |

Voraussetzungen: Die Person kennt Fahrpreise und Strafe, zählt nur rohe Häufigkeiten ohne Vorwissen, die Tage werden unabhängig gezogen, sie entscheidet einmal nach den
N Tagen und darf verzichten; der Folgeschaden ist größer als 0. Bei beliebig vielen Tagen bleibt der Lehrbuch-Plan bei −4,38 (Grenzwert, mit Stichproben gerechnet).

| Folgeschaden θ | versprochen | nach 100 Tagen | vorsichtiger Plan |
|---|---|---|---|
| 0 | −2,02 | −2,02 | −2,02 |
| 0,5 | −3,74 | −4,37 | −4,22 |
| 1 | −5,46 | −6,72 | −6,40 |
| 2 | −8,89 | −11,43 | −10,73 |

Bei jedem wählbaren θ über 0 und jeder wählbaren Zahl der Tage liegt der Lehrbuch-Plan im Beispiel unter dem vorsichtigen Plan. Ohne Folgeschaden (Nullsumme) schadet die
Festlegung nicht. Grund bei θ über 0: Im Lehrbuch-Plan sind der Person die Linien A bis D gleich viel wert; dann entscheidet der Zufall der Schätzung, welche sie nimmt.

**Wer die Zahl der Tage kennt, kann es besser; der vorsichtige Plan ist die Zusage ohne diese Kenntnis.** Für genau einen beobachteten Tag bringt ein darauf
zugeschnittener Plan (nur A und B, mit 54 % und 46 %) −0,95 statt −4,22 (bester in einer Zufallssuche gefundener Plan, kein bewiesenes Optimum).

### 100 Zufallsspiele

Fünf Linien, Fahrpreise je Spiel zufällig zwischen 2 und 10 Euro, sonst wie im Beispiel; je Spiel und Zahl der Tage 4.000 gezogene Beobachtungen (`data/zufall.json`).

| Person | Mittel über 100 Spiele | Spiele unter dem vorsichtigen Plan |
|---|---|---|
| kennt die Wahrscheinlichkeiten (versprochen) | −4,43 Euro | – |
| zählt 1 Tag | −5,52 Euro | 100 von 100 |
| zählt 10 Tage | −5,23 Euro | 94 von 100 |
| zählt 100 Tage | −5,21 Euro | 91 von 100 |
| zählt 1.000 Tage | −5,21 Euro | 91 von 100 |
| vorsichtiger Plan (gesichert) | −5,00 Euro | – |

„Unter“ heißt um mehr als 0,05 Euro; in keinem Spiel und bei keiner gemessenen Zahl von 1 bis 10.000 Tagen liegt der Lehrbuch-Plan um mehr als 0,05 darüber.
Mit einem Vorwissen im Gewicht von 2 Tagen (je Linie ein Fünftel) ändern sich die Mittel bei 100 und 1.000 Tagen um höchstens 0,03 Euro.

**Sicherheitsrand.** Macht man die gewünschte Linie im Lehrbuch-Plan etwas attraktiver als alle anderen (Ränder bis 1 Euro), kommt die Festlegung im Beispiel erst ab etwa
700 Tagen knapp über den vorsichtigen Plan (auch bei 1.000 Tagen um weniger als 0,05 Euro).

**Gleichzeitiges Spiel.** Im Beispiel sichert der vorsichtige Plan so viel wie das Spiel, in dem beide ohne Kenntnis voneinander ziehen; in den 100 Zufallsspielen ist
es in 77 gleich und in 23 höher (höchstens 0,37 Euro).

### Reiter: Wenn man den Gewinn der Person nur ungefähr kennt

Modellannahme: Der Betreiber kennt Fahrpreis, eigenen Schaden (1,5 mal der Fahrpreis, Folgeschaden fest 0,5) und Strafe, aber nicht den Wert einer unkontrollierten Fahrt
für die Person: Fahrpreis ± Spanne. Der robuste Plan maximiert den schlechtesten Fall.

| Spanne ± Euro | robuster Plan (garantiert) | vorsichtiger Plan |
|---|---|---|
| 0 | −3,74 | −4,22 |
| 0,1 | −3,87 | −4,22 |
| 0,25 | −4,01 | −4,22 |
| 0,5 | −4,17 | −4,22 |
| 0,75 | −4,22 | −4,22 |
| 1 | −4,22 | −4,22 |

Je breiter die Spanne, desto weniger bringt das Schätzen über den vorsichtigen Plan hinaus; ab etwa ±0,65 Euro nichts mehr. Die Zusage gilt, wenn die Person ihre Gewinne und
die Kontrollwahrscheinlichkeiten genau kennt (nicht den heutigen Plan), verzichten darf und ihre Gewinne wirklich in der Spanne liegen; ist die Spanne zu schmal gewählt,
gilt keine Zusage. Anders als oben zählt ein Gleichstand gegen den Betreiber; der Plan hält eine Reserve von 0,001 Euro.

## Ehrliche Grenzen

* Gemessen ist nur eine Person, die zählt und die beste Antwort auf ihre Schätzung wählt. Vorsichtiges oder verrauschtes Wählen und wiederholtes Lernen sind nicht gemessen.
* Feste Quoten oder Umläufe ändern, was N Tage verraten; nicht gemessen.
* Ein Team, eine Person, eine Tat; keine Fahrpläne und Wege.
* Keine Schwelle „ab so vielen Tagen“: Ob eine Festlegung lohnt, hängt an den Auszahlungen.
* Der vorsichtige Plan ist nicht der beste Plan gegen die zählende Person; er ist der, dessen Wert nicht von der Schätzung abhängt.
* Die Fahrkartenkontrolle ist ein erfundenes Vehikel. Die bekannte Arbeit TRUSTS rechnet ein anderes Spiel (viele Fahrgäste entscheiden, ob sie zahlen; Nullsumme).

## Literatur

Lesestufen: V = Volltext gelesen, T = Teile gelesen. Die Demo behauptet keine neue Erkenntnis.

* M. Muthukumar, A. Sahai (2019): *Robust commitments and partial reputation*, arXiv 1905.11555 (T: Kurzfassung, Abschnitte 1 bis 4). Satz 1: In Spielen mit 2 × n
  Aktionen kann die Festlegung gegen Stichproben dauerhaft unter dem Wert bei genauer Kenntnis bleiben. Das Beispiel hier hat fünf Linien und fällt nicht darunter;
  die Zahlen sind eigene Messung.
* A. Blum, N. Haghtalab, A. D. Procaccia (2014): *Lazy defenders are almost optimal against diligent attackers*, AAAI (T). In Nullsummen-Sicherheitsspielen
  bringt die Lehrbuch-Festlegung auch gegen wenige Beobachtungen mindestens ihren Wert und ist bei mäßig vielen fast optimal; in Allgemeinsumme gilt das nicht.
* B. An u. a. (2012): *Security games with limited surveillance*, AAAI (V). Mehr Beobachtungen können dem Verteidiger auch nützen (mit Vorwissen des Gegners).
* C. Kiekintveld, T. Islam, V. Kreinovich (2013): *Security games with interval uncertainty*, AAMAS (V). Verfahren des robusten Plans, hier um Verzicht und Reserve ergänzt.
* D. Korzhyk u. a. (2011): *Stackelberg vs. Nash in security games*, JAIR 41 (T).
* Z. Yin u. a. (2012): *TRUSTS: Scheduling randomized patrols for fare inspection* (T).

## Verifikation

153 Tests (`pytest tests`):

* **Kern** (`test_algorithm.py`): Handrechnung auf der Mini-Instanz (zwei Linien), vorgerechnete Tabelle gegen die neue Rechnung, Zufallsgenerator, Strichliste.
* **Orakel** (`test_oracle_wenige_tage_beobachtet.py`): alle Tagesfolgen in Brüchen, alle Zählergebnisse, eigene Stichprobe, lineare Programme gegen die Niveaugleichung.
* **Orakel robust** (`test_oracle_robust.py`): Aufzählung aller Fälle mit linearen Programmen (in kleinen Spielen mit eigenem Simplex in Brüchen), alle Ecken der Spanne.
* **Aussagen** (`test_claims.py`): Zahlen aus README, App-Texten und Preset-Hilfen; die vorgerechneten Zufallsspiele.
* **Verdikte, Randfälle, Presets, Layout, Oberfläche, Laufzeit-Importe, Neuladen:** `test_verdicts.py`, `test_edge_cases.py`, `test_presets.py`, `test_layout.py`,
  `test_app.py`, `test_runtime_imports.py`, `test_modul_frisch.py`, `test_footer.py`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `wtb_plan.py` | Lehrbuch-Plan, vorsichtiger Plan, Bewertung |
| `wtb_beobachtung.py` | Die zählende Person: exakte Wahl-Wahrscheinlichkeiten, gezogene Tage |
| `wtb_robust.py` | Robuster Plan bei ungefähr bekannten Gewinnen |
| `wtb_evaluation.py` | Kennzahlen, Tabellenzeilen, Verdikte |
| `wtb_visualization.py` | Plotly-Abbildungen |
| `wtb_pdf_export.py` | PDF-Bericht |
| `wtb_presets.py` / `wtb_constants.py` / `wtb_layout.py` | Permalink und Presets, feste Annahmen, fester Kopf |
| `wtb_rng.py` | SplitMix64 (Zufalls-Seed) |
| `tools/` | Erzeugen der Daten in `data/` (`make_wahl.py`, `make_zufall.py`) |
| `tests/` | siehe Verifikation |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 17834
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2 (Tests zusätzlich SciPy).

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
