"""Gierig ins Abseits - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lernen mit Merkmalen: Wer gierig nach Schätzwerten handelt, die sich Zustände über Gewichte teilen, kann ohne jedes Davonlaufen bei der
schlechteren Politik landen. Aufbau nach Young und Sutton (2020); die Belohnungen der Fälle „Ins Abseits“ und „Pendeln“ sind die ihrer
Beispiele, die von „Zwei Fixpunkte“ selbst gewählt.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import gia_constants as C
import gia_haeufigkeit as H
import gia_mdp as M
from gia_evaluation import anteil, verdict_ablauf, verdict_beispiel, verdict_feld, verdict_haeufigkeit, verdict_weich, vorzeichen, zahl
from gia_layout import dunkles_design, kopf_css
from gia_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from gia_visualization import build_delta, build_feld, build_graph, build_haeufigkeit

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gierig ins Abseits – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tabelle():
    return H.lade_tabelle()


@st.cache_data(show_spinner=False)
def _beispiel_ergebnis():
    return H.beispiel(), H.beispiel_auswertung(), H.beispiel_auswertung(tabelle=True)


def _meldung(art_text):
    art, text = art_text
    getattr(st, art)(text)
    return text


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gia_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🕳️ Gierig ins Abseits")
st.markdown(
    """
Statt für jeden Zustand einen eigenen Wert zu merken, lernt man oft **Gewichte über Merkmalen**: Zustände teilen sich ein Gewicht. Wer dann
**gierig** nach den besten so erreichbaren Schätzwerten handelt, kann bei der **schlechteren Politik** landen, auch wenn nichts davonläuft und
es Gewichte gäbe, mit denen er richtig handelte. Weiter unten: die Experimente (🔬), **🚧 Wo die Annahmen enden** und der Expander
**📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gierig-ins-abseits-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
An einer Weiche geht es **links** oder **rechts**, unterwegs gibt es Punkte. Statt für jede Station eine eigene Zahl zu lernen, teilen sich Stationen eine Zahl, ein **Gewicht**. Erst wird die aktuelle Fahrweise bewertet, dann wählt man **gierig** den höher geschätzten Weg.

Weil die gemeinsame Zahl zwei verschiedene Stationen mittelt, gewichtet nach Besuchen, kann der schlechtere Weg besser aussehen, egal wo man anfängt. Nichts läuft davon, und es gäbe Zahlen, mit denen man richtig wählte. Die Demo zeigt außerdem Pendeln, zwei Ruhepunkte und wie oft das bei Zufallsaufgaben passiert.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/gierig-ins-abseits-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Gierig ins Abseits", expanded=True):
    st.markdown(
        """
**Merkmale und Gewichte.** Ein Merkmal beschreibt einen Zustand (hier: zu welcher Gruppe er gehört), ein Gewicht ist die gelernte Zahl dazu.
Der Schätzwert eines Zustands ist das Gewicht seiner Gruppe. Zwei Zustände derselben Gruppe bekommen deshalb immer denselben Schätzwert.

1. **Die Welt:** Von **A** geht man **links** (über B nach D) oder **rechts** (über C nach E), danach ist der Weg fest. B und E teilen ein
   Gewicht, C und D teilen eines.
2. **Bewerten:** Die Gewichte werden so gewählt, dass der Fehler zu den wahren Werten möglichst klein ist, gewichtet mit den Besuchen: Ein
   selten besuchter Zustand zählt kaum. Stichproben und Bootstrapping (Schätzen mit dem eigenen Schätzwert) gibt es hier nicht.
3. **Gierig werden:** Ein Schritt Vorausschau mit bekanntem Modell: Man geht dorthin, wo der Schätzwert höher ist.
4. **Weich bewerten:** Bewertet wird die Politik mit kleiner Erkundung (ε), damit jeder Zustand besucht wird.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    fall_name = st.radio("Fall", tuple(C.FAELLE), format_func=C.FALL_NAMEN.get, key="fall_radio",
                         help="Welche Belohnungen auf den Pfaden liegen; sonst ist alles gleich.")
    merkmale = st.radio("Merkmale", C.MERKMALE, format_func=M.MERKMAL_NAMEN.get, key="merkmale_radio",
                        help="Geteilte Gewichte (B mit E, C mit D) oder ein eigenes Gewicht je Zustand.")
    start_name = st.radio("Startpolitik", C.STARTS, key="start_radio", help="Die erste Politik, die bewertet wird.")

sync_query_params({"fall_radio": fall_name, "merkmale_radio": merkmale, "start_radio": start_name})

fall = C.FAELLE[fall_name]
start = C.START_NR[start_name]
werte = M.wahre_werte(fall)
guete_l, guete_r = M.guete(fall, M.LINKS), M.guete(fall, M.RECHTS)
runden, ende, endpolitik = M.verlauf(fall, start, merkmale, C.EPS)
andere = M.analysiere(fall, merkmale, C.EPS).ergebnis[1 - start][1]

# --- Experiment 1: Ablauf ---------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wohin führt gierig?")
st.markdown(
    f"Belohnungen: B→D **{vorzeichen(fall.a, 0)}**, D→Ende **{vorzeichen(fall.b, 0)}**, C→E **{vorzeichen(fall.c, 0)}**, E→Ende "
    f"**{vorzeichen(fall.d, 0)}**, aus A heraus 0. Erkundung beim Bewerten: ε = {zahl(C.EPS)}."
)
m1, m2, m3 = st.columns(3)
m1.metric("Wahrer Wert links", zahl(guete_l))
m2.metric("Wahrer Wert rechts", zahl(guete_r))
if endpolitik is None:
    m3.metric("Gierig landet bei", "nirgends")
else:
    schluss = M.guete(fall, endpolitik)
    m3.metric("Gierig landet bei", M.NAMEN[endpolitik], delta=f"{vorzeichen(schluss - max(guete_l, guete_r))} gegen die beste",
              delta_color="off")

_meldung(verdict_ablauf(start, ende, endpolitik, andere, guete_l, guete_r))

if len(runden) > 1:
    nummer = st.slider("Runde", 1, len(runden), 1, key=f"runde_{fall_name}_{merkmale}_{start_name}",
                       help="Runde für Runde: bewerten, dann gierig werden.")
else:
    nummer = 1
runde = runden[nummer - 1]
st.plotly_chart(build_graph(fall, runde, merkmale), width="stretch", key=f"graph_{fall_name}_{merkmale}_{start_name}_{nummer}")
st.caption(
    f"Runde {runde.nummer}: bewertet wird **{M.NAMEN[runde.politik]}** (rechts mit ρ = {zahl(runde.rho, 3)}). V ist der wahre, V̂ der geschätzte "
    f"Wert. Grün: die daraus gierig gewählte Richtung"
    + (f" (**{M.NAMEN[runde.naechste]}**)." if runde.naechste is not None else " (Gleichstand: keine).")
)
zeilen = [
    {
        "Runde": r.nummer, "bewertet": M.NAMEN[r.politik], "ρ": zahl(r.rho, 3),
        "Schätzwert links (B)": zahl(r.schaetz["B"]), "Schätzwert rechts (C)": zahl(r.schaetz["C"]),
        "rechts − links": vorzeichen(r.delta), "gierig": "Gleichstand" if r.naechste is None else M.NAMEN[r.naechste],
    }
    for r in runden
]
st.dataframe(zeilen, hide_index=True, width="stretch")

if merkmale == M.GETEILT and endpolitik is not None and M.guete(fall, endpolitik) < max(guete_l, guete_r):
    st.caption(
        f"Gewichte, mit denen gierig richtig wählte, gibt es: mit w(BE) = V(B) = {zahl(werte['B'])} und w(CD) = V(C) = {zahl(werte['C'])} ginge es "
        f"zur besseren Seite. Die Anpassung an die {M.NAMEN[endpolitik]} gewählte Politik liefert sie nicht: dort bekommt ein selten besuchter "
        "Zustand fast den Wert seines häufig besuchten Partners."
    )

# --- Experiment 2: weicher handeln ------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 2: Hilft weicher handeln?")
st.caption(
    "ρ ist die Wahrscheinlichkeit, rechts zu gehen. Eine ε-gierige Politik liegt bei ρ = ε/2 (links gewählt) oder ρ = 1 − ε/2 (rechts gewählt); "
    "Fall und Merkmale kommen aus der Seitenleiste."
)
eps = st.slider("Erkundung ε", C.EPS_MIN, C.EPS_MAX, C.EPS, C.EPS_SCHRITT, key="e2_eps",
                help="Anteil der zufälligen Wahl in A. Bei ε = 1 wählt man nur noch zufällig.")
st.plotly_chart(build_delta(fall, merkmale, eps), width="stretch", key="delta_chart")
d0, d1 = M.raender(fall, merkmale)
dl = M.abstand(fall, M.rho_der_politik(M.LINKS, eps), merkmale)
dr = M.abstand(fall, M.rho_der_politik(M.RECHTS, eps), merkmale)
gut = None if guete_l == guete_r else (M.LINKS if guete_l > guete_r else M.RECHTS)
text_weich = _meldung(verdict_weich(d0, d1, dl, dr, eps, gut))

# --- Experiment 3: Feld der vier Fälle --------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 3: Belohnungen selbst setzen")
st.caption(
    f"Nur a (B→D) und c (C→E) ändern sich, D→Ende bleibt {vorzeichen(C.FELD_B, 0)} und E→Ende {vorzeichen(C.FELD_D, 0)}; geteilte Gewichte, "
    f"ε = {zahl(C.EPS)}. Der wahre Wert ist links a − 1 und rechts c + 3."
)
s1, s2 = st.columns(2)
a_wert = s1.slider("a (Belohnung B→D)", C.A_MIN, C.A_MAX, 1, key="e3_a")
c_wert = s2.slider("c (Belohnung C→E)", C.A_MIN, C.A_MAX, -1, key="e3_c")
feld = M.Fall(a_wert, C.FELD_B, c_wert, C.FELD_D)
an = M.analysiere(feld, M.GETEILT, C.EPS)
text_feld = _meldung(verdict_feld(
    M.klasse(feld, M.GETEILT, C.EPS), a_wert, c_wert, C.EPS, M.guete(feld, M.LINKS), M.guete(feld, M.RECHTS), an.endpolitiken, an.pendelt))
st.plotly_chart(build_feld(C.EPS, a_wert, c_wert), width="stretch", key="feld_chart")

# --- Experiment 4: Häufigkeit -----------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Experiment 4: Wie oft passiert das?")
tab = _tabelle()
st.caption(
    f"Zufallsinstanzen aus einem festen Erzeuger (Zufalls-Seed {tab['seed']}, {zahl(tab['versuche'], 0)} Ziehungen je Zelle, ε = {zahl(tab['eps'])}): "
    "n Zustände in fester Reihenfolge, zwei Aktionen, Nachfolger immer weiter hinten, Belohnungen −2 bis 2, jeder Zustand in einer von g Gruppen. "
    "Nicht gezählt sind Instanzen, in denen jeder Zustand seine eigene Gruppe hat, zwei Aktionen gleich sind, irgendwo ein Gleichstand auftritt "
    "oder alle Politiken gleich gut sind. Die Häufigkeiten gelten nur für diesen Erzeuger."
)
s3, s4 = st.columns(2)
n_wert = s3.slider("Zustände n", min(H.ZUSTAENDE), max(H.ZUSTAENDE), H.BEISPIEL_N, key="e4_n")
g_wert = s4.slider("Gruppen g (höchstens)", min(H.GRUPPEN), max(H.GRUPPEN), H.BEISPIEL_G, key="e4_g")
zelle = tab["zellen"][f"{n_wert}-{g_wert}"]
st.plotly_chart(build_haeufigkeit(zelle), width="stretch", key="haeufig_chart")
text_haeufig = _meldung(verdict_haeufigkeit(zelle, n_wert, g_wert))
zweit = tab["zweiter_seed"]["zellen"][f"{n_wert}-{g_wert}"]
st.caption(
    f"Mit Zufalls-Seed {tab['zweiter_seed']['seed']} enden in derselben Zelle {zahl(zweit['schlechteste'], 0)} von {zahl(zweit['gezaehlt'], 0)} "
    f"Instanzen in der schlechtesten Politik ({anteil(zweit['schlechteste'], zweit['gezaehlt'], 2)}). Mit einem Gewicht je Zustand enden in der "
    f"Zelle oben {zahl(zelle['tabelle_beste'], 0)} Instanzen von jedem Start in einer besten Politik; bei {zahl(zelle['tabelle_gleichstand'], 0)} "
    "tritt bei irgendeiner Politik ein Gleichstand auf (nicht mitgezählt)."
)

st.markdown(f"**Ein gefundenes Beispiel** aus dem Erzeuger (n = 4, g = 3, Instanz Nummer {zahl(H.BEISPIEL_NUMMER, 0)}): derselbe Befund ohne Handarbeit.")
(nach, r, gruppe), bsp, bsp_tab = _beispiel_ergebnis()
st.dataframe(
    [
        {"Zustand": s, "Gruppe": gruppe[s], "Aktion 0": f"nach {'Ende' if nach[s][0] == 4 else nach[s][0]}, Belohnung {vorzeichen(r[s][0], 0)}",
         "Aktion 1": f"nach {'Ende' if nach[s][1] == 4 else nach[s][1]}, Belohnung {vorzeichen(r[s][1], 0)}"}
        for s in range(4)
    ],
    hide_index=True, width="stretch",
)
_meldung(verdict_beispiel(bsp["ziel"], bsp["guete"]))
st.caption("Mit einem Gewicht je Zustand, dieselbe Instanz:")
_meldung(verdict_beispiel(bsp_tab["ziel"], bsp_tab["guete"]))

# --- PDF (erst nach Klick) --------------------------------------------------------------------------------------------------------------

st.markdown("---")
sig = (fall_name, merkmale, start_name, eps, a_wert, c_wert, n_wert, g_wert)      # jede Änderung verwirft ein altes PDF
if st.button("📄 PDF erstellen", key="pdf_button"):
    st.session_state["pdf"] = (sig, None)

if st.session_state.get("pdf", (None, None))[0] == sig:
    if st.session_state["pdf"][1] is None:
        from gia_pdf_export import bericht  # fpdf2 erst beim ersten PDF laden (langsamer Import)

        st.session_state["pdf"] = (sig, bericht("Gierig ins Abseits", [
            ("Einstellungen", [f"Fall: {C.FALL_NAMEN[fall_name]}", f"Merkmale: {M.MERKMAL_NAMEN[merkmale]}", f"Startpolitik: {start_name}"]),
            ("Ablauf", [" | ".join(f"{k}: {v}" for k, v in z.items()) for z in zeilen]),
            ("Ergebnis", [verdict_ablauf(start, ende, endpolitik, andere, guete_l, guete_r)[1]]),
            ("Weicher handeln", [text_weich]),
            ("Belohnungen selbst setzen", [text_feld]),
            ("Häufigkeit", [text_haeufig]),
        ]))
    st.download_button("⬇️ PDF herunterladen", st.session_state["pdf"][1], file_name="gierig_ins_abseits.pdf", mime="application/pdf")

# --- Grenzen ----------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Wenn sie nicht gilt | Wo mehr steht |
|---|---|---|
| Die Gruppen sind vorgegeben (B mit E, C mit D) | Mit einem Gewicht je Zustand wählt gierig in diesem Beispiel die bessere Seite (Experiment 1). | Merkmale sind eine Entwurfsentscheidung. |
| Bewertet wird exakt, ohne Stichproben | Mit echten Daten kommt Rauschen dazu; hier nicht gemessen. | [Die Lücke in den Logdaten](https://sebastianhanisch-abdeckungsluecke-demo.streamlit.app/) (ein anderes Problem: Datenlücken) |
| Verbessert wird mit bekanntem Modell | Ohne Modell schätzt man Werte je Zustand und Aktion; hier nicht gemessen. | Steuern mit Näherung (ein eigener Teil der Reihe) |
| Die Politik wird aus Werten abgeleitet | Verfahren, die die Politik direkt verschieben (Politikgradient mit vollen Rückgaben), zeigen nach Young und Sutton bei passend abnehmender Schrittweite weder Pendeln noch eine abstoßende beste Politik; lokale Optima sind trotzdem möglich (hier nicht nachgemessen). | [Policy Gradient / REINFORCE](https://sebastianhanisch-policy-gradient-demo.streamlit.app/) |
| Die Zahlen aus Experiment 4 gelten allgemein | Nein: sie hängen an diesem Erzeuger. | - |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gierig-ins-abseits-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine kleine Welt mit Zuständen, die Belohnungen auf den Wegen, eine Aufteilung der Zustände in Gruppen und eine Politik. Gesucht sind Gewichte, die die wahren Werte möglichst gut treffen, und die Politik, die daraus gierig folgt.

| Symbol | Bedeutung |
|---|---|
| $\pi$ | Politik: die Wahl in A, links oder rechts |
| $\rho$ | Wahrscheinlichkeit, rechts zu gehen |
| $d_\pi(s)$ | erwartete Besuche des Zustands $s$ je Episode |
| $V(s)$ | wahrer Wert des Zustands |
| $\phi(s)$, $w$ | Merkmale (Gruppe) und Gewichte |
| $a$, $c$ | Belohnungen auf B→D (links) und C→E (rechts) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/gierig-ins-abseits-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben: die fünf Zustände, die Belohnungen, die Gruppen und eine Politik. Gesucht: Gewichte $w$, die die wahren Werte so gut wie
möglich treffen, und die Politik, die daraus gierig folgt. Die Belohnung beim Verlassen von A ist 0, $\gamma = 1$.

| Symbol | Bedeutung |
|---|---|
| $\pi$ | Politik: die Wahl in A, links oder rechts |
| $\rho$ | Wahrscheinlichkeit, rechts zu gehen; $\varepsilon/2$ oder $1 - \varepsilon/2$ |
| $d_\pi(s)$ | erwartete Besuche von Zustand $s$ je Episode |
| $V(s)$ | wahrer Wert von Zustand $s$ |
| $\phi(s)$ | Merkmalsvektor (hier: zu welcher Gruppe $s$ gehört) |
| $w$ | Gewichtsvektor, ein Eintrag je Gruppe |
| $a, c$ | Belohnungen B→D und C→E |

**Bewerten** (gewichtete kleinste Quadrate):
$$ w(\pi) = \arg\min_w \sum_s d_\pi(s)\,\bigl(V(s) - \phi(s)^\top w\bigr)^2 $$

Bei Gruppenmerkmalen ist das je Gruppe das mit den Besuchen gewichtete Mittel:
$$ w_{BE} = (1-\rho)\,V(B) + \rho\,V(E), \qquad w_{CD} = \rho\,V(C) + (1-\rho)\,V(D) $$

**Gierig** (ein Schritt Vorausschau): rechts, wenn $\Delta = w_{CD} - w_{BE} > 0$. Mit $V(B) = a + V(D)$ und $V(C) = c + V(E)$ folgt
$$ \Delta(\rho) = \rho\,c - (1-\rho)\,a. $$

Daraus: Links gewählt bleibt links, wenn $(1-\varepsilon/2)\,a > (\varepsilon/2)\,c$; rechts gewählt bleibt rechts, wenn
$(1-\varepsilon/2)\,c > (\varepsilon/2)\,a$. Für $a, c \neq 0$ und hinreichend kleines $\varepsilon$ heißt das: links bleibt genau dann bei
sich, wenn $a > 0$, rechts genau dann, wenn $c > 0$.

**Literatur.** Young und Sutton (2020), arXiv 2010.15268 (nur über ein Hilfsmodell gelesen, Abschnitte 2 bis 5). Die Belohnungen der Fälle
„Ins Abseits“ und „Pendeln“ ergeben die dort für die Beispiele 1c und 1a angegebenen Näherungswerte; die von „Zwei Fixpunkte“ sind selbst
gewählt. Frühere Arbeiten zum Pendeln, nach dem Zitat dort: Gordon 1996, Bertsekas 2011 (nicht selbst gelesen).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
