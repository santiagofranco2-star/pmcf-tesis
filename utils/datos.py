"""Lectura en caché de dashboard/datos y reglas de agregación de los notebooks 01–09."""
import json

import numpy as np
import pandas as pd
import streamlit as st

from utils.estilo import DATOS, CORTE_BOG, CONFINAMIENTO, PALETA


# ---------- Lectura ----------
@st.cache_data
def leer(nombre):
    ruta = DATOS / nombre
    if nombre.endswith(".parquet"):
        df = pd.read_parquet(ruta)
        for c in df.columns:
            if isinstance(df[c].dtype, pd.CategoricalDtype):
                df[c] = df[c].astype(str)
        return df
    if nombre.endswith(".csv"):
        return pd.read_csv(ruta)
    with open(ruta, encoding="utf-8") as fh:
        return json.load(fh)


@st.cache_data
def estaciones():
    e = leer("estaciones.csv")
    e["categoria"] = e["categoria"].fillna("")
    e["nota"] = e["nota"].fillna("")
    return e


@st.cache_data
def con_dato(variables=None):
    """Estaciones con al menos un día válido de alguna de las variables."""
    d = diario()
    d = d[d["valido"]]
    if variables:
        d = d[d["variable"].isin(list(variables))]
    return sorted(d["estacion"].unique())


@st.cache_data
def colores_estacion():
    e = estaciones()
    return {n: PALETA[i % len(PALETA)] for i, n in enumerate(e["estacion"])}


@st.cache_data
def horario(variables, estaciones=None):
    """Series horarias de las variables (tupla) y, si se indican, de las estaciones (tupla)."""
    filtros = [("variable", "in", list(variables))]
    if estaciones:
        filtros.append(("estacion", "in", list(estaciones)))
    df = pd.read_parquet(DATOS / "horario.parquet", filters=filtros)
    for c in ("red", "estacion", "variable"):
        df[c] = df[c].astype(str)
    return df


@st.cache_data
def diario():
    return leer("diario.parquet")


# ---------- Reglas de los notebooks ----------
def filtrar(df, solo_validado=True, recortar_pm=True, sin_confinamiento=False, ventana=None):
    """Aplica a una tabla larga (red, estacion, variable, fecha, valor) las reglas opcionales:
    · Bogotá solo en el periodo validado (≥ 2022-01-01).
    · PM2.5 recortado al periodo con BC de la misma estación (Acopi con el de Celsia).
    · Sin el confinamiento (2020-03-25 a 2020-08-31).
    · Ventana de fechas (inicio, fin)."""
    out = df
    if solo_validado:
        out = out[~((out["red"] == "BOG") & (out["fecha"] < CORTE_BOG))]
    if recortar_pm and (out["variable"] == "PM25").any():
        bc = diario()                                  # días con algún dato de BC (como en 02 y 05)
        bc = bc[bc["variable"] == "BC"]
        if solo_validado:
            bc = bc[~((bc["red"] == "BOG") & (bc["fecha"] < CORTE_BOG))]
        lim = bc.groupby("estacion")["fecha"].agg(["min", "max"])
        if "Celsia" in lim.index:
            lim.loc["Acopi"] = lim.loc["Celsia"]
        pm = out[out["variable"] == "PM25"]
        ini = pm["estacion"].map(lim["min"])
        fin = pm["estacion"].map(lim["max"]) + pd.Timedelta(hours=23)
        keep = pm["fecha"].between(ini, fin)
        out = pd.concat([out[out["variable"] != "PM25"], pm[keep]])
    if sin_confinamiento:
        out = out[~out["fecha"].between(*CONFINAMIENTO)]
    if ventana is not None:
        out = out[out["fecha"].between(pd.Timestamp(ventana[0]),
                                        pd.Timestamp(ventana[1]) + pd.Timedelta(hours=23))]
    return out


def a_mensual(dia_validos):
    """Promedio mensual de días válidos; mes válido con ≥ 65 % de días válidos (05, 08)."""
    d = dia_validos.copy()
    d["mes"] = d["fecha"].dt.to_period("M").dt.to_timestamp()
    g = (d.groupby(["red", "estacion", "variable", "mes"])["valor"]
           .agg(valor="mean", n_dias="size").reset_index())
    g["valido"] = g["n_dias"] >= np.ceil(0.65 * g["mes"].dt.days_in_month)
    return g.rename(columns={"mes": "fecha"})


def completar_meses(m):
    """Inserta los meses faltantes como NaN para que las líneas se corten en los huecos."""
    partes = []
    for (e, v), g in m.groupby(["estacion", "variable"]):
        idx = pd.date_range(g["fecha"].min(), g["fecha"].max(), freq="MS")
        g2 = g.set_index("fecha").reindex(idx)
        g2.index.name = "fecha"
        g2["estacion"], g2["variable"] = e, v
        partes.append(g2.reset_index())
    return pd.concat(partes, ignore_index=True) if partes else m


def serie_pm_de(estacion):
    """Estación de la que se toma el PM2.5 (Celsia no mide PM2.5: se usa Acopi, como en 05)."""
    return "Acopi" if estacion == "Celsia" else estacion


def promedio_ponderado(df, por, valor="valor", peso="dias"):
    """Promedio de valores mensuales ponderado por los días de cada mes."""
    t = df.assign(_vp=df[valor] * df[peso])
    g = t.groupby(por)
    return (g["_vp"].sum() / g[peso].sum()).rename(valor).reset_index()
