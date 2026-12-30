"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import wtb_constants as C
import wtb_evaluation as ev


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, hoehe=380):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    fig.update_yaxes(title_text="Wert für den Betreiber (Euro je Tag)", gridcolor="rgba(128,128,128,0.25)", zeroline=False)
    fig.update_xaxes(showgrid=False, zeroline=False)
    return lock_axes(fig)


def figur_kurve(zeilen, versprochen: float, vorsichtig: float, n: int):
    """Wert über der Zahl der beobachteten Tage (logarithmisch) mit Marke beim Reglerwert."""
    xs = [r["n"] for r in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[xs[0], xs[-1]], y=[versprochen, versprochen], mode="lines", name="versprochen",
                             line=dict(color=C.FARBE_VERSPROCHEN, width=2, dash="dash"), hovertemplate="versprochen: %{y:.2f} Euro<extra></extra>"))
    fig.add_trace(go.Scatter(x=[xs[0], xs[-1]], y=[vorsichtig, vorsichtig], mode="lines", name="vorsichtiger Plan",
                             line=dict(color=C.FARBE_VORSICHTIG, width=2.5, dash="dot"), hovertemplate="vorsichtiger Plan: %{y:.2f} Euro<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[r["wert"] for r in zeilen], mode="lines+markers", name="Lehrbuch-Plan gegen den zählenden Gegner",
                             line=dict(color=C.FARBE_LEHRBUCH, width=3), marker=dict(size=7),
                             hovertemplate="%{x} Tage: %{y:.2f} Euro<extra></extra>"))
    hier = next(r["wert"] for r in zeilen if r["n"] == n)
    fig.add_trace(go.Scatter(x=[n], y=[hier], mode="markers", name="gewählt", showlegend=False,
                             marker=dict(size=14, color=C.FARBE_LEHRBUCH, symbol="circle-open", line=dict(width=3)), hoverinfo="skip"))
    fig.update_xaxes(title_text="beobachtete Tage (logarithmisch)", type="log", tickmode="array", tickvals=xs, ticktext=[ev.tausender(x) for x in xs])
    werte = [r["wert"] for r in zeilen] + [versprochen, vorsichtig]
    rand = max(0.25, 0.1 * (max(werte) - min(werte)))
    fig.update_yaxes(range=[min(werte) - rand, max(werte) + rand])
    return _base(fig)


def figur_spanne(zeilen, d: float):
    """Garantierter Wert des robusten Plans und des vorsichtigen Plans über der Spanne."""
    xs = [r["spanne"] for r in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r["vorsichtig"] for r in zeilen], mode="lines", name="vorsichtiger Plan",
                             line=dict(color=C.FARBE_VORSICHTIG, width=2.5, dash="dot"), hovertemplate="± %{x:.2f} Euro: %{y:.2f} Euro<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[r["robust"] for r in zeilen], mode="lines", name="robuster Plan (garantiert)",
                             line=dict(color=C.FARBE_ROBUST, width=3), hovertemplate="± %{x:.2f} Euro: %{y:.2f} Euro<extra></extra>"))
    hier = min(zeilen, key=lambda r: abs(r["spanne"] - d))
    fig.add_trace(go.Scatter(x=[d], y=[hier["robust"]], mode="markers", showlegend=False, hoverinfo="skip",
                             marker=dict(size=14, color=C.FARBE_ROBUST, symbol="circle-open", line=dict(width=3))))
    fig.update_xaxes(title_text="Spanne ± Euro", tickmode="array", tickvals=list(C.SPANNE_WAHL), ticktext=[ev.spanne_text(x) for x in C.SPANNE_WAHL])
    werte = [r["robust"] for r in zeilen] + [zeilen[0]["vorsichtig"]]
    rand = max(0.1, 0.15 * (max(werte) - min(werte)))
    fig.update_yaxes(range=[min(werte) - rand, max(werte) + rand])
    return _base(fig, 340)
