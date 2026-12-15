"""Convenciones gráficas y diccionarios comunes del dashboard (mismos criterios que los notebooks 01–09)."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

RAIZ  = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"

REDES     = {"MED": "Valle de Aburrá", "BOG": "Bogotá", "CVC": "Cali–Yumbo"}
COLOR_RED = {"MED": "#1f77b4", "BOG": "#d62728", "CVC": "#2ca02c"}

VARIABLES = {
    "PM25":    dict(nombre="PM2.5",          unidad="µg/m³", dec=1),
    "BC":      dict(nombre="BC (880 nm)",    unidad="µg/m³", dec=2),
    "BCuv":    dict(nombre="BCuv (370 nm)",  unidad="µg/m³", dec=2),
    "BB":      dict(nombre="%BB",            unidad="%",     dec=1),
    "BC_bio":  dict(nombre="BCbb (biomasa)", unidad="µg/m³", dec=2),
    "BC_comb": dict(nombre="BCff (fósil)",   unidad="µg/m³", dec=2),
    "OC":      dict(nombre="OC",             unidad="µg/m³", dec=2),
    "EC":      dict(nombre="EC",             unidad="µg/m³", dec=2),
}
VARS_PMCF = ["BC", "BCuv", "BB", "BC_bio", "BC_comb", "OC", "EC"]

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
DIAS  = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

CORTE_BOG     = pd.Timestamp("2022-01-01")                       # periodo validado de Bogotá
CONFINAMIENTO = (pd.Timestamp("2020-03-25"), pd.Timestamp("2020-08-31 23:00"))
QUEMA         = [2, 3]                                            # temporada de quema
QUEMA_TXT     = "febrero–marzo"
ESTACIONES_ANIO = {"DEF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11],
                   "Feb–mar (quema)": [2, 3]}
DOCUMENTO     = ["CEN-TRAF", "ITA-CJUS", "Fontibón", "Ciudad Bolívar", "Celsia"]

# Colores fijos por estación (no cambian al añadir o quitar estaciones)
PALETA = (["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
           "#7f7f7f", "#bcbd22", "#17becf"] + px.colors.qualitative.Dark24
          + px.colors.qualitative.Alphabet)

# Escala verde → rojo (exposición) y quintiles Q1 (verde) a Q5 (rojo)
ESCALA_VR = "RdYlGn_r"
COLOR_Q   = ["#1a9850", "#91cf60", "#fee08b", "#fc8d59", "#d73027"]

NOTAS = {
    "datos": "Fuente: series_horarias_PMCF.parquet (01_cobertura_datos). Hora local (UTC−5).",
}


def etiqueta(var):
    v = VARIABLES[var]
    return f"{v['nombre']} ({v['unidad']})"


def num(v, dec=1):
    """Número con coma decimal y punto de miles (convención de los notebooks)."""
    if v is None or (isinstance(v, float) and np.isnan(v)) or pd.isna(v):
        return "–"
    return f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def rho_txt(r, p):
    """ρ con coma decimal y * si p < 0,05."""
    if pd.isna(r):
        return "–"
    return num(r, 2) + ("*" if (not pd.isna(p) and p < 0.05) else "")


def aplicar_estilo(fig, titulo_y=None, titulo_x=None, alto=430, leyenda=True, hover="x unified"):
    fig.update_layout(
        template="plotly_white", separators=",.", height=alto,
        font=dict(family="Arial", size=13), margin=dict(l=60, r=20, t=40, b=40),
        hovermode=hover, showlegend=leyenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showline=True, linecolor="black", ticks="outside", title_text=titulo_x)
    fig.update_yaxes(showline=True, linecolor="black", ticks="outside", title_text=titulo_y)
    return fig


def ejes_fecha(fig):
    """Fechas sin nombres de mes (Plotly los escribe en inglés)."""
    fig.update_xaxes(tickformatstops=[
        dict(dtickrange=[None, "M1"], value="%d/%m/%Y"),
        dict(dtickrange=["M1", "M12"], value="%m/%Y"),
        dict(dtickrange=["M12", None], value="%Y")])
    return fig


def sombrear_meses(fig, inicio, fin, meses, color="rgba(255,127,14,0.10)"):
    """Sombrea en una serie temporal los meses indicados (p. ej., la temporada de quema)."""
    rango = pd.date_range(pd.Timestamp(inicio).to_period("M").to_timestamp(),
                          pd.Timestamp(fin), freq="MS")
    for m in rango:
        if m.month in meses:
            fig.add_vrect(x0=m, x1=m + pd.offsets.MonthBegin(1), fillcolor=color,
                          line_width=0, layer="below")
    return fig


def rgba(hex_color, alfa):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alfa})"
