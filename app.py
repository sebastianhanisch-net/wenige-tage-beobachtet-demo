"""Nur wenige Tage gesehen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Fahrkartenkontrolle mit fünf Linien und einem Team. Die Person, die schwarzfährt, kennt die Kontrollwahrscheinlichkeiten nicht, sondern nur die
beobachteten Tage, und zählt. Die Demo zeigt, was dann vom Wert des Lehrbuch-Plans bleibt, gegen den vorsichtigen Plan. Ein zweiter Reiter dreht die
Frage um: Der Betreiber kennt den Gewinn der Person nur als Spanne. Die Wahl-Wahrscheinlichkeiten sind exakt vorgerechnet (data/wahl.json), alles
andere wird live gerechnet.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import wtb_beobachtung as B
import wtb_constants as C
import wtb_evaluation as ev
from wtb_layout import dunkles_design, kopf_css
from wtb_pdf_export import bericht
from wtb_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from wtb_visualization import figur_kurve, figur_spanne

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Nur wenige Tage gesehen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tabelle():
    return B.lade_tabelle()


@st.cache_data(show_spinner=False)
def _spanne_punkte():
    return ev.spanne_punkte()


@st.cache_data(show_spinner=False)
def _zufall():
    return ev.zufall_zusammen(ev.lade_zufall())


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in wtb_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("👁️ Nur wenige Tage gesehen")
st.markdown(
    """
Ein Betreiber kontrolliert mit **einem Team** fünf Linien (Fahrpreise 9, 7, 5, 4 und 2 Euro). Sein **Gegner**, eine Person, wählt je Tag eine Linie, auf
der sie ohne Fahrkarte fährt, oder verzichtet; wird sie erwischt, zahlt sie **10 Euro Strafe**. Der Betreiber legt fest, mit welcher **Kontrollwahrscheinlichkeit**
das Team auf jede Linie geht. Das Lehrbuch rechnet damit, dass die Person diese Wahrscheinlichkeiten genau kennt. Was bleibt vom versprochenen Wert,
wenn sie nur **wenige Tage gesehen** hat und zählt?

Weiter unten: **100 Zufallsspiele**, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    n = st.select_slider("Beobachtete Tage N", options=C.N_WAHL, key="n_wahl", format_func=ev.tausender,
                         help="So viele Tage hat die Person zugesehen, bevor sie einmal entscheidet. An jedem Tag ist genau eine Linie kontrolliert.")
    theta = st.select_slider("Folgeschaden θ", options=C.THETA_WAHL, key="theta_wahl", format_func=ev.spanne_text,
                             help="Fährt jemand unkontrolliert, verliert der Betreiber den Fahrpreis und dazu θ mal den Fahrpreis (etwa durch Nachahmer). "
                                  "Bei θ = 0 gewinnt die Person genau so viel, wie der Betreiber verliert. Im zweiten Reiter ist θ fest 0,5.")
    seed = st.number_input("Zufalls-Seed der Beobachtung", min_value=0, max_value=C.SEED_MAX, step=1, key="seed_input",
                           help="Bestimmt das gezogene Beispiel der beobachteten Tage (Strichliste). Die Ergebnisse in Euro hängen nicht davon ab.")
    st.button("🎲 Neu beobachten", width="stretch", on_click=randomize_seed, key="neu_beobachten")

n, theta, seed = int(n), float(theta), int(seed)
tabelle = _tabelle()
a = ev.analyse(n, theta, tabelle)
beispiel = B.strichliste(seed, n, theta=theta)

with st.expander("So schätzt der Gegner", expanded=True):
    st.markdown(
        """
1. **N Tage zusehen.** An jedem Tag ist genau eine Linie kontrolliert, unabhängig vom Vortag gezogen mit den Kontrollwahrscheinlichkeiten.
2. **Zählen.** Je Linie: an wie vielen der N Tage war das Team dort (h)? Die geschätzte Kontrollwahrscheinlichkeit ist h/N, ohne Vorwissen.
3. **Die beste Linie wählen.** Der geschätzte Gewinn einer Fahrt ist der Fahrpreis, wenn frei, sonst die Strafe als Verlust: Fahrpreis − (Fahrpreis + 10) · h/N.
   Die Person nimmt die Linie mit dem größten Wert; ist keiner positiv, verzichtet sie. Bei Gleichstand nimmt sie die, die dem Betreiber lieber ist.
        """
    )
    st.markdown(f"**Ein gezogenes Beispiel** mit {ev.tausender(n)} beobachteten {'Tag' if n == 1 else 'Tagen'} (Lehrbuch-Plan, Zufalls-Seed {seed}):")
    st.dataframe(ev.strich_zeilen(beispiel, n), hide_index=True, width="stretch")
    if beispiel["wahl"] < 0:
        st.caption("Keine Linie hat einen positiven geschätzten Gewinn: Die Person verzichtet.")
    else:
        st.caption(f"In diesem Beispiel wählt die Person Linie {C.LINIEN[beispiel['wahl']]}. Ein anderer Zufalls-Seed gibt andere Tage.")

reiter_tage, reiter_gewinn = st.tabs(["📅 Nur wenige Tage", "❓ Gewinn nur ungefähr bekannt"])

# --- Reiter 1: die zählende Person --------------------------------------------------------------------------------------------------------------------

with reiter_tage:
    st.markdown("## 🎯 Ergebnis")
    st.markdown(f"Wert für den Betreiber in Euro je Tag (negativ = Schaden), Folgeschaden θ = {ev.spanne_text(theta)}.")
    m1, m2, m3 = st.columns(3)
    abstand = a.beobachtet - a.vorsichtig
    m1.metric("Versprochen", ev.euro(a.versprochen), help="Wert des Lehrbuch-Plans, wenn die Person die Kontrollwahrscheinlichkeiten genau kennt und bei Gleichstand die Linie nimmt, die dem Betreiber lieber ist.")
    m2.metric("Gegner zählt Tage", ev.euro(a.beobachtet),
              delta=ev.euro(abstand).replace("−", "-") if abs(abstand) > C.TOL_GLEICH else None,   # st.metric erkennt nur "-" als negativ
              delta_color="normal", help="Erwarteter Wert des Lehrbuch-Plans, wenn die Person die Wahrscheinlichkeiten nur aus den beobachteten Tagen zählt. Der Pfeil zeigt den Abstand zum vorsichtigen Plan.")
    m3.metric("Vorsichtiger Plan", ev.euro(a.vorsichtig), help="So viel bringt jede Linie mindestens, was immer die Person gesehen hat.")

    kurve = ev.kurve(theta, tabelle)
    st.plotly_chart(figur_kurve(kurve, a.versprochen, a.vorsichtig, n), width="stretch", key="bild_kurve")
    st.caption("Waagrecht: versprochen (gestrichelt) und vorsichtiger Plan (gepunktet). Die Punkte sind die wählbaren Zahlen der Tage, dazwischen ist nur "
               "verbunden. Wie oft die Person welche Linie wählt, ist exakt vorgerechnet (Datei `data/wahl.json`); der Folgeschaden wird live eingesetzt.")
    pdf_bereich = st.container()
    st.markdown("Bei Folgeschaden 0,5 bleibt der Lehrbuch-Plan auch bei beliebig vielen Tagen bei −4,38 Euro (Grenzwert, mit Stichproben gerechnet).")
    st.markdown(
        "**Wer die Zahl der Tage kennt, kann es besser; der vorsichtige Plan ist die Zusage ohne diese Kenntnis.** Beispiel bei Folgeschaden 0,5: Für genau "
        "einen beobachteten Tag bringt ein darauf zugeschnittener Plan (nur A und B, mit 54 % und 46 %) −0,95 Euro je Tag statt −4,22. Er ist der beste "
        "in einer Zufallssuche gefundene Plan, kein bewiesenes Optimum."
    )

    st.markdown("## ❓ Kernfrage: Was bleibt vom versprochenen Wert?")
    art, text = ev.verdict_haupt(n, theta, a.versprochen, a.beobachtet, a.vorsichtig)
    getattr(st, art)(text)
    if theta > 0:
        st.markdown(ev.grund_text(a) + " " + ev.VORAUSSETZUNGEN)
    st.markdown("**Je Linie** (Wahl der Person bei " + f"{ev.tausender(n)} {'Tag' if n == 1 else 'Tagen'}, Erwartung über alle möglichen Beobachtungen):")
    zeilen_linien = ev.zeilen_linien(a)
    st.dataframe(zeilen_linien, hide_index=True, width="stretch")

    with pdf_bereich:
        stand = (n, theta)
        if st.button("📄 PDF erstellen", key="pdf_knopf"):
            zeilen_pdf = [("Beobachtete Tage N", ev.tausender(n)), ("Folgeschaden theta", ev.spanne_text(theta)), ("Versprochen", ev.euro(a.versprochen)),
                          ("Gegen den zählenden Gegner", ev.euro(a.beobachtet)), ("Vorsichtiger Plan (gesichert)", ev.euro(a.vorsichtig))]
            st.session_state["pdf"] = (bericht("Nur wenige Tage gesehen", zeilen_pdf, zeilen_linien, [text]), stand)
        if st.session_state.get("pdf", (None, None))[1] == stand:
            st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="nur_wenige_tage.pdf", mime="application/pdf", key="pdf_laden")

# --- Reiter 2: der Gewinn ist nur ungefähr bekannt ------------------------------------------------------------------------------------------------------

with reiter_gewinn:
    st.markdown("## ❓ Und wenn wir den Gewinn nur ungefähr kennen?")
    st.markdown(
        """
Oben schätzt die Person unsere Kontrollwahrscheinlichkeiten ungenau. Hier ist es umgekehrt. Angenommen (Modellannahme): Der Betreiber kennt den Fahrpreis
jeder Linie und damit seinen Schaden (1,5 mal der Fahrpreis, Folgeschaden hier **fest 0,5**) und die Strafe. Er weiß aber nicht, wie viel eine
unkontrollierte Fahrt der Person wert ist: **Fahrpreis ± Spanne**, jede Linie gleich unsicher. Lohnt es sich dann noch, den Gewinn zu schätzen?
        """
    )
    d = float(st.select_slider("Spanne ± Euro", options=C.SPANNE_WAHL, key="spanne_wahl", format_func=ev.spanne_text,
                               help="So weit kann der wahre Gewinn der Person über oder unter dem Fahrpreis liegen."))
    robust, vorsichtig, _plan = ev.spanne_werte(d)
    k1, k2 = st.columns(2)
    k1.metric("Garantiert, robuster Plan", ev.euro(robust), help="Schlechtester Fall über alle Gewinne in der Spanne; der beste Plan dafür.")
    k2.metric("Garantiert, vorsichtiger Plan", ev.euro(vorsichtig), help="Gleicht nur die eigenen Schäden aus und braucht keine Gewinne.")
    st.plotly_chart(figur_spanne(_spanne_punkte(), d), width="stretch", key="bild_spanne")
    st.caption("Folgeschaden fest 0,5. „Garantiert“ heißt schlechtester Fall, nicht Mittel. Je größer die Spanne, desto weniger bringt das Schätzen "
               "über den vorsichtigen Plan hinaus.")
    art_s, text_s = ev.verdict_spanne(d, robust, vorsichtig)
    getattr(st, art_s)(text_s)
    st.markdown(
        """
Die Zusage gilt, wenn die Person ihre Gewinne und die Kontrollwahrscheinlichkeiten genau kennt (nicht den heutigen Plan), verzichten darf und ihre Gewinne
wirklich in der Spanne liegen; ist die Spanne zu schmal gewählt, gilt keine Zusage. Anders als oben zählt hier ein Gleichstand **gegen** den Betreiber
(so auch Kiekintveld u. a. 2013); der Plan hält deshalb eine Reserve von 0,001 Euro.
        """
    )

st.markdown("---")

# --- Versuch: Zufallsspiele ------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Ist das nur dieses Beispiel? 100 Zufallsspiele")
z = _zufall()
st.markdown(f"Fünf Linien, Fahrpreise je Spiel zufällig zwischen 2 und 10 Euro, Strafe 10 Euro, Folgeschaden 0,5, ein Team. Vorgerechnet "
            f"(Datei `data/zufall.json`), je Spiel und Zahl der Tage 4.000 gezogene Beobachtungen.")
st.dataframe(ev.zufall_tabelle(z), hide_index=True, width="stretch")
art_z, text_z = ev.verdict_zufall(z)
getattr(st, art_z)(text_z)
st.caption("„Darunter“ heißt: um mehr als 0,05 Euro unter dem, was der vorsichtige Plan in diesem Spiel sichert.")

st.markdown("---")

# --- Grenzen ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet |
|---|---|
| **Die Person zählt nur rohe Häufigkeiten** | Vorsichtiges oder verrauschtes Wählen und Lernen über mehrere Entscheidungen sind nicht gemessen; beim Vorwissen ist nur eine Form gemessen (Gewicht 2 Tage, je Linie ein Fünftel): In den 100 Zufallsspielen ändert es die Mittel bei 100 und 1.000 Tagen um höchstens 0,03 Euro. |
| **Die Tage werden unabhängig gezogen** | Feste Quoten oder Umläufe (jede Linie genau so oft je Zeitraum) ändern, was N Tage verraten. Nicht gemessen. |
| **Ein Team, eine Person, eine Tat je Tag** | Linien ohne Fahrplan und Wege. Mehrere Sorten von Personen: [Verschiedene Gegner](https://sebastianhanisch-gegnertypen-demo.streamlit.app). |
| **Folgeschaden über 0** | Ohne Folgeschaden (Nullsumme) schadet die Festlegung nicht; mehr zum Schätzen in der Nullsumme: [Nullsummenspiel](https://sebastianhanisch-nullsummenspiel-demo.streamlit.app). |
| **Der vorsichtige Plan ist kein Höchstwert** | Er ist nur der, dessen Wert nicht von der Schätzung abhängt. Wer die Zahl der Tage kennt, findet bessere Pläne. |
| **Keine echten Daten** | Alle Euro-Werte sind erfunden. Die bekannte Arbeit TRUSTS zur Fahrkartenkontrolle rechnet ein anderes Spiel: viele Fahrgäste entscheiden, ob sie zahlen. |
"""
)
st.markdown(
    "Mehr zum Festlegen und zum Sicherheitsrand: [Kontrollspiel](https://sebastianhanisch-kontrollspiel-demo.streamlit.app). Wenn der Betreiber Kontrollen "
    "ansagt, auch als Bluff: [Ansagen, die auch als Bluff abschrecken](https://sebastianhanisch-kontrollansagen-demo.streamlit.app)."
)

with st.expander("Zwei Vergleiche, die hier kein eigenes Bild haben"):
    st.markdown(
        f"""
**Sicherheitsrand.** Macht man im Lehrbuch-Plan die gewünschte Linie etwas attraktiver als alle anderen, hilft die Festlegung im Beispiel (Folgeschaden 0,5,
Ränder bis 1 Euro) erst ab etwa 700 beobachteten Tagen knapp über den vorsichtigen Plan hinaus (auch bei 1.000 Tagen um weniger als 0,05 Euro).

**Gleichzeitiges Spiel.** Ziehen beide, ohne etwas zu sehen, ist der Wert im Beispiel derselbe wie der des vorsichtigen Plans. In den 100 Zufallsspielen ist er
in {z['gleich_wie_vorsichtig']} gleich, in {z['gleichzeitig_hoeher']} höher (höchstens {ev.euro(z['gleichzeitig_abstand_max'])}).
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Fahrpreise $g_t$, die Strafe $s$, der Folgeschaden $\theta$ und ein Team. Gesucht ist, was der Betreiber erhält, wenn die Person
seine Kontrollwahrscheinlichkeiten $c_t$ nur aus $N$ Tagen kennt.

| Symbol | Bedeutung |
|---|---|
| $t$ | Linie (A bis E) |
| $g_t$ | Fahrpreis, Gewinn der Person bei unkontrollierter Fahrt |
| $s$ | Strafe (10 Euro) |
| $\theta$ | Folgeschaden |
| $c_t$ | Kontrollwahrscheinlichkeit der Linie, $\sum_t c_t = 1$ |
| $U$ | Wert, den die Person im Lehrbuch-Plan höchstens erreicht |
| $h_t$ | Tage von $N$, an denen Linie $t$ kontrolliert war |

Betreiberwert, wenn die Person Linie $t$ wählt: $u_t = s\,c_t - (1+\theta)\,g_t\,(1-c_t)$.

**Lehrbuch-Plan** (Festlegen und beste Antwort, in der Literatur Stackelberg-Spiel): $c_t = \max\left(0, \frac{g_t - U}{g_t + s}\right)$ mit $U$ so, dass $\sum_t c_t = 1$.
**Vorsichtiger Plan:** der größte Wert $v$ mit $u_t \geq v$ für jede Linie, also $c_t = \max\left(0, \frac{v + (1+\theta) g_t}{s + (1+\theta) g_t}\right)$.

**Die zählende Person.** $(h_A, \dots, h_E)$ ist multinomialverteilt mit $N$ Tagen und den Wahrscheinlichkeiten $c_t$. Geschätzter Wert mal $N$: $g_t N - (g_t + s)\,h_t$
(ganze Zahl). Sie wählt das Maximum, verzichtet, wenn keines positiv ist, und entscheidet Gleichstände zugunsten des Betreibers.

$$\text{Wert}(N) = \sum_t \Pr(\text{Person wählt } t) \cdot u_t$$

Die Wahrscheinlichkeiten sind eine exakte Summe über alle Zählergebnisse. Sie hängen beim Lehrbuch-Plan nicht von $\theta$ ab; der vorsichtige Plan hängt von $\theta$ ab.

**Robuster Plan (zweiter Reiter).** Gewinn der Person in $[g_t - d,\, g_t + d]$, Schaden weiter aus $g_t$. Schwelle $r$ ist der höchste Wert, den die Person sicher erreicht
(mindestens 0). Zugesagt ist das Minimum von $u_t$ über alle Linien, deren bester Fall $r$ erreicht. Gesucht wird der höchste zusagbare Wert durch Halbierung; je Schritt
die kleinste Kontrollsumme, die ihn zusagt.

**Literatur.** Kiekintveld, Islam, Kreinovich: *Security games with interval uncertainty* (AAMAS 2013), Verfahren des robusten Plans, hier um Verzicht und Reserve ergänzt.
Muthukumar, Sahai: *Robust commitments and partial reputation* (arXiv 1905.11555), Satz 1: Hat der Festlegende nur zwei Aktionen, kann die Festlegung gegen
Stichproben dauerhaft unter dem Wert bei genauer Kenntnis bleiben (gelesen: Kurzfassung und Abschnitte 1 bis 4; das Beispiel hier hat fünf Linien und fällt nicht
unter den Satz).
        """
    )

sync_query_params({"n_wahl": n, "theta_wahl": theta, "seed_input": seed, "spanne_wahl": d})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
