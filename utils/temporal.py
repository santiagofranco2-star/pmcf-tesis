"""Mapas de CAMS, ERA5 y FIRMS por mes individual, por temporada de un año y por temporada
acumulada 2020–2025 (pantallas 03 y 06)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from utils.datos import leer
from utils.estilo import MESES, ESTACIONES_ANIO, num
from utils.mapas import fronteras, malla, puntos

# variable: (archivo, columna, título de la barra, escala, aditiva, logarítmica)
FUENTES = {
    "CAMS EAC4": {
        "BC AOD": ("cams_mensual.parquet", "BC AOD", "BC AOD", "YlOrBr", False, False),
        "OM AOD": ("cams_mensual.parquet", "OM AOD", "OM AOD", "YlGn", False, False),
        "AOD": ("cams_mensual.parquet", "AOD", "AOD", "Blues", False, False),
        "PM2.5": ("cams_mensual.parquet", "PM2.5", "PM2.5 (µg/m³)", "Reds", False, False),
    },
    "ERA5": {
        "Altura de la capa límite": ("era5_mensual.parquet", "BLH", "BLH (m)", "Viridis", False, False),
        "Temperatura": ("era5_mensual.parquet", "T", "T (°C)", "RdYlBu_r", False, False),
        "Humedad relativa": ("era5_mensual.parquet", "HR", "HR (%)", "BrBG", False, False),
        "Velocidad del viento": ("era5_mensual.parquet", "VV", "VV (m/s)", "Blues", False, False),
        "Radiación solar": ("era5_mensual.parquet", "RS", "RS (W/m²)", "YlOrRd", False, False),
        "Precipitación": ("era5_mensual.parquet", "PP", "PP (mm)", "Blues", True, False),
    },
    "FIRMS (VIIRS)": {
        "Focos de calor": ("focos_malla.parquet", "Focos", "Focos", "YlOrRd", True, True),
    },
}


@st.cache_data
def serie_mensual(archivo, variable):
    """Tabla mes, lat, lon, valor, dias de una variable."""
    df = leer(archivo)
    if archivo == "focos_malla.parquet":
        df = df.rename(columns={"focos": "valor"}).assign(variable="Focos")
    df = df[df["variable"] == variable][["mes", "lat", "lon", "valor"]].copy()
    df["mes"] = pd.to_datetime(df["mes"])
    df["dias"] = df["mes"].dt.days_in_month
    return df


def _anio_temporada(meses, temporada):
    """Año de la temporada (diciembre cuenta en el DEF del año siguiente)."""
    anio = meses.dt.year
    if temporada == "DEF":
        anio = anio + (meses.dt.month == 12).astype(int)
    return anio


def _agregar(df, aditiva, por_anio=None):
    """Promedio ponderado por días (variables intensivas) o suma (aditivas) por celda."""
    if df.empty:
        return pd.DataFrame(columns=["lat", "lon", "valor"])
    if aditiva:
        s = df.groupby(["lat", "lon"])["valor"].sum()
        if por_anio:
            s = s / por_anio
        return s.rename("valor").reset_index()
    t = df.assign(vp=df["valor"] * df["dias"]).groupby(["lat", "lon"])
    return (t["vp"].sum() / t["dias"].sum()).rename("valor").reset_index()


def _escala(paneles, logaritmica, divergente=False):
    v = pd.concat([p["valor"] for p in paneles if len(p)]) if paneles else pd.Series(dtype=float)
    if logaritmica:
        v = np.log10(v[v > 0])
    if v.empty:
        return 0, 1
    if divergente:
        m = np.nanquantile(np.abs(v), 0.99)
        return -m, m
    return np.nanquantile(v, 0.01), np.nanquantile(v, 0.99)


def _traza(p, zmin, zmax, escala, titulo, log, mostrar_barra, unidad_hover):
    if log:
        p = p[p["valor"] > 0].assign(valor=np.log10(p.loc[p["valor"] > 0, "valor"]))
    x, y, z = malla(p, "valor") if len(p) else ([], [], [[]])
    kw = {}
    if log:
        lo, hi = int(np.floor(zmin)), int(np.ceil(zmax))
        tv = list(range(lo, hi + 1))
        kw = dict(tickvals=tv, ticktext=[num(10 ** t, 0 if t >= 0 else 2) for t in tv])
        hover = "%{y:.2f}°, %{x:.2f}°: %{customdata:,.1f} " + unidad_hover + "<extra></extra>"
        cd = np.power(10, z) if len(p) else None
    else:
        hover = "%{y:.2f}°, %{x:.2f}°: %{z:.3f} " + unidad_hover + "<extra></extra>"
        cd = None
    return go.Heatmap(x=x, y=y, z=z, zmin=zmin, zmax=zmax, colorscale=escala, customdata=cd,
                      showscale=mostrar_barra, colorbar=dict(title=titulo, **kw), hovertemplate=hover)


def _ejes(fig, dominio, n, filas, cols):
    for k in range(1, n + 1):
        r, c = (k - 1) // cols + 1, (k - 1) % cols + 1
        fig.update_xaxes(range=list(dominio["lon"]), showticklabels=False, showgrid=False, zeroline=False,
                         constrain="domain", row=r, col=c)
        fig.update_yaxes(range=list(dominio["lat"]), showticklabels=False, showgrid=False, zeroline=False,
                         constrain="domain", scaleanchor=f"x{k if k > 1 else ''}", row=r, col=c)


def mapa_temporal(clave, fuentes=None, dominio=None, receptores=None, cuencas=False):
    """Controles y mapas. fuentes: lista de claves de FUENTES; dominio: dict lon/lat."""
    fuentes = fuentes or list(FUENTES)
    dominio = dominio or dict(lon=(-79.5, -66), lat=(-4.5, 12.75))
    c1, c2, c3 = st.columns([1, 1.3, 1.7])
    fuente = c1.selectbox("Fuente", fuentes, key=f"{clave}_fuente") if len(fuentes) > 1 else fuentes[0]
    nombre = c2.selectbox("Variable", list(FUENTES[fuente]), key=f"{clave}_var_{fuente}")
    modo = c3.radio("Agregación", ["Mes individual", "Temporada de un año", "Temporada acumulada 2020–2025"],
                    key=f"{clave}_modo")
    archivo, var, titulo, escala, aditiva, log = FUENTES[fuente][nombre]
    df = serie_mensual(archivo, var)
    df = df[df["lat"].between(*dominio["lat"]) & df["lon"].between(*dominio["lon"])]
    meses = list(pd.to_datetime(sorted(df["mes"].unique())))
    unidad = titulo.split("(")[-1].rstrip(")") if "(" in titulo else ""

    if modo == "Mes individual":
        d1, d2 = st.columns([3, 1])
        mes = d1.select_slider("Mes", meses, value=pd.Timestamp("2020-03-01") if pd.Timestamp("2020-03-01") in meses else meses[0],
                               format_func=lambda m: f"{MESES[m.month - 1]} {m.year}", key=f"{clave}_mes")
        anom = d2.radio("Mostrar", ["Valor del mes", "Anomalía"], key=f"{clave}_anom")
        p = df[df["mes"] == mes][["lat", "lon", "valor"]]
        if anom == "Anomalía":
            ref = df[df["mes"].dt.month == mes.month].groupby(["lat", "lon"])["valor"].mean().rename("ref")
            p = p.join(ref, on=["lat", "lon"]).assign(valor=lambda x: x["valor"] - x["ref"])
            zmin, zmax = _escala([p], False, divergente=True)
            tr = _traza(p, zmin, zmax, "RdBu_r", "Anomalía " + titulo, False, True, unidad)
        else:
            zmin, zmax = _escala([p], log)
            tr = _traza(p, zmin, zmax, escala, titulo + (" (total del mes)" if aditiva else ""), log, True, unidad)
        fig = go.Figure(tr)
        fronteras(fig, cuencas=cuencas)
        if receptores is not None:
            puntos(fig, receptores)
        fig.update_xaxes(range=list(dominio["lon"]), showgrid=False, zeroline=False, ticksuffix="°",
                         constrain="domain")
        fig.update_yaxes(range=list(dominio["lat"]), showgrid=False, zeroline=False, ticksuffix="°",
                         constrain="domain", scaleanchor="x")
        fig.update_layout(height=600, template="plotly_white", separators=",.", font=dict(family="Arial"),
                          margin=dict(l=40, r=10, t=30, b=30),
                          title=f"{nombre} · {MESES[mes.month - 1]} {mes.year}" +
                                (" (anomalía respecto al mismo mes de 2020–2025)" if anom == "Anomalía" else ""))
        st.plotly_chart(fig, key=f"{clave}_fig_mes")
        st.caption(("Total del mes" if aditiva else "Promedio del mes") +
                   ". Anomalía = valor del mes − promedio del mismo mes calendario en todos los años.")
        return

    temporadas = list(ESTACIONES_ANIO)
    paneles, titulos = [], []
    if modo == "Temporada de un año":
        anio = st.select_slider("Año", list(range(2020, 2026)), value=2020, key=f"{clave}_anio")
        for t in temporadas:
            sub = df[df["mes"].dt.month.isin(ESTACIONES_ANIO[t])]
            sub = sub[_anio_temporada(sub["mes"], t) == anio]
            n_meses = sub["mes"].nunique()
            paneles.append(_agregar(sub, aditiva))
            titulos.append(f"{t} {anio}" + (f" ({n_meses} de {len(ESTACIONES_ANIO[t])} meses)"
                                             if 0 < n_meses < len(ESTACIONES_ANIO[t]) else ""))
        nota = (f"Suma de los meses de cada temporada de {anio}" if aditiva else
                f"Promedio de los meses de cada temporada de {anio} (ponderado por días)") + \
               ". DEF incluye diciembre del año anterior."
    else:
        unidad_ac = "Promedio por año"
        if aditiva:
            unidad_ac = st.radio("Valor", ["Promedio por año", "Total 2020–2025"], horizontal=True,
                                 key=f"{clave}_ac")
        for t in temporadas:
            sub = df[df["mes"].dt.month.isin(ESTACIONES_ANIO[t])]
            n_anios = _anio_temporada(sub["mes"], t).nunique() if len(sub) else 1
            paneles.append(_agregar(sub, aditiva, por_anio=n_anios if unidad_ac.startswith("Promedio") else None))
            titulos.append(t)
        nota = ("Suma de todos los meses de la temporada" + (" dividida por el número de años"
                if unidad_ac.startswith("Promedio") else "") if aditiva else
                "Promedio de todos los meses de la temporada en 2020–2025 (ponderado por días)") + "."

    zmin, zmax = _escala(paneles, log)
    filas, cols = 2, 3
    fig = make_subplots(rows=filas, cols=cols, subplot_titles=titulos, horizontal_spacing=0.02,
                        vertical_spacing=0.06)
    for k, p in enumerate(paneles, 1):
        r, c = (k - 1) // cols + 1, (k - 1) % cols + 1
        fig.add_trace(_traza(p, zmin, zmax, escala, titulo, log, k == 1, unidad), row=r, col=c)
        fronteras(fig, row=r, col=c, cuencas=cuencas)
        if receptores is not None:
            puntos(fig, receptores, row=r, col=c, nombre=False)
    _ejes(fig, dominio, len(paneles), filas, cols)
    fig.update_xaxes(visible=False, row=2, col=3)
    fig.update_yaxes(visible=False, row=2, col=3)
    fig.update_layout(height=820, template="plotly_white", separators=",.", font=dict(family="Arial"),
                      margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig, key=f"{clave}_fig_temp")
    st.caption(nota + " Escala de color común a todos los paneles.")
