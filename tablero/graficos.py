"""Gráficos de Plotly del tablero."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PALETA = ["#1D4E89", "#E4572E", "#17A398", "#F3A712", "#6C4AB6", "#A8201A", "#4C956C", "#5C6B73"]
FUENTE = "Fuente: BCRP. Elaborado con perudatos."


def _base(fig: go.Figure, titulo_y: str = "") -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=480,
        margin={"l": 10, "r": 10, "t": 30, "b": 10},
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "top", "y": -0.18, "x": 0},
        font={"family": "Inter, -apple-system, Segoe UI, sans-serif", "size": 13},
        yaxis_title=titulo_y,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#EEF0F3", zeroline=True, zerolinecolor="#C9CED6")
    return fig


def lineas(df: pd.DataFrame, nombres: dict[str, str], titulo_y: str = "") -> go.Figure:
    """Una línea por serie, con selector de rango."""
    fig = go.Figure()
    for i, col in enumerate(df.columns):
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[col],
                name=nombres.get(col, col),
                mode="lines",
                line={"width": 2.2, "color": PALETA[i % len(PALETA)]},
                connectgaps=False,
                hovertemplate="%{y:,.2f}",
            )
        )
    fig = _base(fig, titulo_y)
    fig.update_xaxes(
        rangeslider={"visible": True, "thickness": 0.06},
        rangeselector={
            "buttons": [
                {"count": 1, "label": "1a", "step": "year", "stepmode": "backward"},
                {"count": 5, "label": "5a", "step": "year", "stepmode": "backward"},
                {"count": 10, "label": "10a", "step": "year", "stepmode": "backward"},
                {"step": "all", "label": "Todo"},
            ]
        },
    )
    return fig


def doble_eje(df: pd.DataFrame, izquierda: str, derecha: str, nombres: dict[str, str]) -> go.Figure:
    """Dos series con escalas distintas: una en cada eje vertical."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for col, secundario, color in ((izquierda, False, PALETA[0]), (derecha, True, PALETA[1])):
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[col],
                name=nombres.get(col, col),
                mode="lines",
                line={"width": 2.2, "color": color},
                hovertemplate="%{y:,.2f}",
            ),
            secondary_y=secundario,
        )
    fig = _base(fig)
    fig.update_yaxes(
        title_text=nombres.get(izquierda, izquierda),
        secondary_y=False,
        title_font={"color": PALETA[0], "size": 12},
    )
    fig.update_yaxes(
        title_text=nombres.get(derecha, derecha),
        secondary_y=True,
        title_font={"color": PALETA[1], "size": 12},
        showgrid=False,
    )
    return fig


def dispersion(df: pd.DataFrame, x: str, y: str, nombres: dict[str, str]) -> go.Figure:
    """X contra Y, coloreado por año, con recta de mínimos cuadrados."""
    pares = df[[x, y]].dropna()
    fig = go.Figure(
        go.Scatter(
            x=pares[x],
            y=pares[y],
            mode="markers",
            marker={
                "size": 8,
                "color": pares.index.year,
                "colorscale": "Blues",
                "showscale": True,
                "colorbar": {"title": "Año", "thickness": 12},
                "line": {"width": 0.5, "color": "#FFFFFF"},
            },
            text=pares.index.strftime("%Y-%m-%d"),
            hovertemplate="%{text}<br>X: %{x:,.2f}<br>Y: %{y:,.2f}<extra></extra>",
            showlegend=False,
        )
    )
    if len(pares) >= 3:
        pendiente, intercepto = np.polyfit(pares[x], pares[y], 1)
        xs = np.linspace(pares[x].min(), pares[x].max(), 50)
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=pendiente * xs + intercepto,
                mode="lines",
                line={"color": PALETA[1], "width": 2, "dash": "dash"},
                name=f"Tendencia: y = {pendiente:,.3f}x + {intercepto:,.2f}",
                hoverinfo="skip",
            )
        )
    fig = _base(fig)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text=nombres.get(x, x), showgrid=True, gridcolor="#EEF0F3")
    fig.update_yaxes(title_text=nombres.get(y, y))
    return fig
