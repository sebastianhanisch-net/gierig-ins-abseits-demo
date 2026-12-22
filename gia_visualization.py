"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import numpy as np
import plotly.graph_objects as go

import gia_constants as C
import gia_mdp as M
from gia_evaluation import anteil, vorzeichen, zahl

POS = {"A": (0.0, 0.0), "B": (1.7, 0.9), "D": (3.4, 0.9), "C": (1.7, -0.9), "E": (3.4, -0.9), "Ende": (5.1, 0.0)}


def _sperren(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _farbe(s: str, merkmale: str) -> str:
    if s == "A":
        return C.COLOR_A
    if merkmale == M.GETEILT:
        return C.COLOR_BE if s in "BE" else C.COLOR_CD
    return C.COLOR_EINZEL[s]


def build_graph(fall: M.Fall, runde, merkmale: str):
    """Die fünf Zustände: je Knoten wahrer Wert V und Schätzwert V̂; die bewertete Wahl in A dick, die gierige Wahl in Grün."""
    fig = go.Figure()
    kanten = [("A", "B", "links"), ("A", "C", "rechts"), ("B", "D", fall.a), ("D", "Ende", fall.b), ("C", "E", fall.c), ("E", "Ende", fall.d)]
    for von, nach, wert in kanten:
        x0, y0 = POS[von]
        x1, y1 = POS[nach]
        farbe, breite, strich = C.COLOR_SONST, 2, "solid"
        if von == "A":
            richtung = M.LINKS if nach == "B" else M.RECHTS
            if runde.politik == richtung:
                farbe, breite = "#555555", 6
            if runde.naechste == richtung:
                farbe, breite = C.COLOR_GEWAEHLT, 6
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", line=dict(color=farbe, width=breite, dash=strich), hoverinfo="skip",
                                 showlegend=False))
        if von != "A":
            fig.add_annotation(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=vorzeichen(wert, 0), showarrow=False,
                               bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222222", size=14))
        else:
            fig.add_annotation(x=x0 + (x1 - x0) * 0.55, y=y0 + (y1 - y0) * 0.55, text=f"{wert}: 0", showarrow=False,
                               bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222222", size=13))
    namen = ["A", "B", "C", "D", "E"]
    texte = []
    for s in namen:
        hut = runde.schaetz[s]
        texte.append(f"<b>{s}</b><br>V = {zahl(runde.werte[s])}<br>V̂ = {'–' if hut is None else zahl(hut)}")
    fig.add_trace(go.Scatter(
        x=[POS[s][0] for s in namen], y=[POS[s][1] for s in namen], mode="markers",
        marker=dict(size=34, color=[_farbe(s, merkmale) for s in namen], line=dict(color="#222222", width=1)),
        customdata=texte, hovertemplate="%{customdata}<extra></extra>", showlegend=False,
    ))
    fig.add_trace(go.Scatter(x=[POS["Ende"][0]], y=[POS["Ende"][1]], mode="markers", marker=dict(size=22, color="#222222", symbol="square"),
                             hoverinfo="skip", showlegend=False))
    for s in namen:
        x, y = POS[s]
        oben = y >= 0
        fig.add_annotation(x=x, y=y + (0.5 if oben else -0.5), text=texte[namen.index(s)], showarrow=False,
                           bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222222", size=13))
    fig.add_annotation(x=POS["Ende"][0], y=-0.3, text="Ende", showarrow=False, bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222222"))
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    fig.update_xaxes(range=[-0.6, 5.6], visible=False)
    fig.update_yaxes(range=[-1.85, 1.85], visible=False)
    return _sperren(fig)


def abstand_kurve(fall: M.Fall, merkmale: str, punkte: int = 101):
    """(ρ, Abstand) über ρ; bei der Tabelle ohne die Ränder (dort ist ein Zustand unbesucht)."""
    rho = np.linspace(0.0, 1.0, punkte) if merkmale == M.GETEILT else np.linspace(0.001, 0.999, punkte)
    return rho.tolist(), [M.abstand(fall, float(r), merkmale) for r in rho]


def build_delta(fall: M.Fall, merkmale: str, eps: float):
    rho, werte = abstand_kurve(fall, merkmale)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=rho, y=werte, mode="lines", line=dict(color=C.COLOR_BE, width=3), name="V̂(C) − V̂(B)",
                             hovertemplate="ρ = %{x:.2f}<br>Abstand %{y:.2f}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color="#888888", dash="dash"))
    xs = [M.rho_der_politik(M.LINKS, eps), M.rho_der_politik(M.RECHTS, eps)]
    fig.add_trace(go.Scatter(
        x=xs, y=[M.abstand(fall, x, merkmale) for x in xs], mode="markers+text", marker=dict(size=13, color=["#54a24b", "#e45756"]),
        text=["links gewählt", "rechts gewählt"], textposition=["top right", "bottom left"], name="ε-gierige Politiken", hoverinfo="x+y",
    ))
    stern = M.schwelle_rho(fall) if merkmale == M.GETEILT else None
    if stern is not None and 0 < stern < 1:
        fig.add_trace(go.Scatter(x=[stern], y=[0], mode="markers", marker=dict(size=13, color="#222222", symbol="x"), name="unentschieden",
                                 hovertemplate="ρ = %{x:.2f}<extra></extra>"))
    hoch = max(3.5, max(abs(w) for w in werte) + 0.5)
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25),
                      xaxis_title="ρ = Wahrscheinlichkeit, rechts zu gehen", yaxis_title="Schätzwert rechts − links")
    fig.update_xaxes(range=[-0.05, 1.05])
    fig.update_yaxes(range=[-hoch, hoch])
    return _sperren(fig)


def feld_klassen(eps: float):
    """Klasse je (a, c); Zeilen c, Spalten a."""
    werte = list(range(C.A_MIN, C.A_MAX + 1))
    return werte, [[M.klasse(M.Fall(a, C.FELD_B, c, C.FELD_D), M.GETEILT, eps) for a in werte] for c in werte]


def build_feld(eps: float, a: int, c: int):
    werte, klassen = feld_klassen(eps)
    reihenfolge = list(M.KLASSEN)
    n = len(reihenfolge)
    z = [[reihenfolge.index(k) for k in zeile] for zeile in klassen]
    skala = []
    for i, k in enumerate(reihenfolge):
        skala += [[i / n, C.COLOR_KLASSEN[k]], [(i + 1) / n, C.COLOR_KLASSEN[k]]]
    fig = go.Figure(go.Heatmap(
        x=werte, y=werte, z=z, zmin=-0.5, zmax=n - 0.5, colorscale=skala, showscale=False, xgap=2, ygap=2,
        customdata=[[C.KLASSEN_NAMEN[k] for k in zeile] for zeile in klassen],
        hovertemplate="a = %{x}, c = %{y}<br>%{customdata}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(x=[a], y=[c], mode="markers", marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(color="#111111", width=4)),
                             hoverinfo="skip", showlegend=False))
    for k in reihenfolge:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=12, color=C.COLOR_KLASSEN[k], symbol="square"),
                                 name=C.KLASSEN_NAMEN[k]))
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2),
                      xaxis_title="a (Belohnung B→D)", yaxis_title="c (Belohnung C→E)")
    fig.update_xaxes(range=[C.A_MIN - 0.5, C.A_MAX + 0.5], dtick=1)
    fig.update_yaxes(range=[C.A_MIN - 0.5, C.A_MAX + 0.5], dtick=1)
    return _sperren(fig)


KLASSEN_HAEUFIGKEIT = (
    ("beste", "alle Starts → dieselbe beste Politik", C.COLOR_KLASSEN["beste"]),
    ("mittlere", "alle Starts → dazwischen", "#72b7b2"),
    ("schlechteste", "alle Starts → schlechteste", C.COLOR_KLASSEN["abseits"]),
    ("mehrere", "verschiedene Endpolitiken je nach Start", C.COLOR_KLASSEN["zwei"]),
    ("pendeln", "pendelt bei mind. einem Start", C.COLOR_KLASSEN["pendeln"]),
)


def build_haeufigkeit(zelle: dict):
    m = zelle["gezaehlt"]
    namen = [n for _, n, _ in KLASSEN_HAEUFIGKEIT]
    werte = [100 * zelle[k] / m for k, _, _ in KLASSEN_HAEUFIGKEIT]
    fig = go.Figure(go.Bar(
        x=werte, y=namen, orientation="h", marker_color=[f for _, _, f in KLASSEN_HAEUFIGKEIT],
        text=[f"{zahl(zelle[k], 0)} ({anteil(zelle[k], m, 2)})" for k, _, _ in KLASSEN_HAEUFIGKEIT], textposition="outside",
        hovertemplate="%{y}: %{x:.2f} %<extra></extra>",
    ))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="Anteil der gezählten Instanzen in %")
    fig.update_xaxes(range=[0, 125])
    fig.update_yaxes(autorange="reversed")
    return _sperren(fig)
