"""Mapas en ejes lon/lat (sin teselas): mallas regulares, fronteras, cuencas y estaciones."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.datos import leer


@st.cache_data
def _lineas(archivo, colombia=None):
    """Coordenadas de los contornos de un GeoJSON (con None entre anillos) para Scatter.
    colombia=True/False filtra la propiedad «colombia» de fronteras.geojson."""
    gj = leer(archivo)
    xs, ys = [], []
    for f in gj["features"]:
        if colombia is not None and bool(f["properties"].get("colombia")) != colombia:
            continue
        g = f["geometry"]
        if g is None:
            continue
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in polis:
            for anillo in p:
                arr = np.asarray(anillo)
                xs += list(arr[:, 0]) + [None]
                ys += list(arr[:, 1]) + [None]
    return xs, ys


def fronteras(fig, row=None, col=None, cuencas=False):
    """Países en gris, Colombia en negro (encima de los datos) y, opcionalmente, cuencas."""
    kw = dict(row=row, col=col) if row else {}
    x, y = _lineas("fronteras.geojson", colombia=False)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color="#8c8c8c", width=0.7),
                             hoverinfo="skip", showlegend=False), **kw)
    x, y = _lineas("fronteras.geojson", colombia=True)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color="black", width=1.4),
                             hoverinfo="skip", showlegend=False), **kw)
    if cuencas:
        x, y = _lineas("cuencas.geojson")
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name="Cuencas",
                                 line=dict(color="#1f77b4", width=1.1, dash="dash"),
                                 hoverinfo="skip", showlegend=False), **kw)
    return fig


def malla(df, valor, lat="lat", lon="lon"):
    """Tabla larga lat/lon/valor → ejes y matriz para go.Heatmap (malla regular)."""
    t = df.pivot_table(index=lat, columns=lon, values=valor, aggfunc="mean")
    return t.columns.values, t.index.values, t.values


def puntos(fig, est, row=None, col=None, nombre=True, color="white"):
    """Estaciones o receptores como triángulos blancos con borde negro (convención de la tesis)."""
    kw = dict(row=row, col=col) if row else {}
    fig.add_trace(go.Scatter(x=est["lon"], y=est["lat"], mode="markers+text" if nombre else "markers",
                             text=est["estacion"] if nombre else None, textposition="top right",
                             textfont=dict(size=11),
                             marker=dict(symbol="triangle-up", size=11, color=color,
                                         line=dict(color="black", width=1.3)),
                             hovertext=est["estacion"], hoverinfo="text", showlegend=False), **kw)
    return fig


def encuadre(fig, lon=(-79.5, -66), lat=(-4.5, 12.75), alto=560, row=None, col=None):
    kw = dict(row=row, col=col) if row else {}
    fig.update_xaxes(range=list(lon), showgrid=False, zeroline=False, ticksuffix="°",
                     constrain="domain", **kw)
    fig.update_yaxes(range=list(lat), showgrid=False, zeroline=False, ticksuffix="°",
                     constrain="domain", scaleanchor="x" if not row else None, **kw)
    fig.update_layout(height=alto, template="plotly_white", separators=",.",
                      margin=dict(l=40, r=10, t=40, b=30), font=dict(family="Arial", size=12),
                      legend=dict(orientation="h", yanchor="top", y=-0.04, xanchor="left", x=0))
    return fig


AREAS_URBANAS = pd.DataFrame({"estacion": ["Valle de Aburrá", "Bogotá", "Cali–Yumbo"],
                              "lat": [6.25, 4.65, 3.45], "lon": [-75.57, -74.10, -76.52]})
