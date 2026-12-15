# =============================================================================
# 08 · Relación espacial con el entorno (notebook 08_relacion_espacial)
#   · Dispersión de la mediana (ene. 2022 – ago. 2025) de BC, BCff, BCbb y
#     %BB frente a variables del entorno en 500 m, 1 km y 2 km, con ρ de
#     Spearman (n = 10 estaciones con ≥ 12 meses válidos de BC).
#   · Tabla de Spearman del documento (tres radios, robustez, consistencia).
#   · Entorno de 1 km de cada estación: vías OSM por jerarquía y coberturas
#     CORINE, con las variables del entorno.
# =============================================================================
import json

import folium
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import spearmanr
from streamlit_folium import st_folium

from utils.datos import leer, estaciones
from utils.estilo import COLOR_RED, REDES, VARIABLES, num, rho_txt, aplicar_estilo

st.title("08 · Relación espacial con el entorno")
st.caption("Medianas de la PMCF por estación frente a las variables del entorno urbano (notebook 08).")

COBERTURAS = {"f_urbano": ("Urbana", "#e31a1c"), "f_industrial_comercial": ("Industrial-comercial", "#6a3d9a"),
              "f_otras_artificiales": ("Otras artificiales", "#fb9a99"), "f_verde_urbana": ("Verde urbana", "#b2df8a"),
              "f_agricola": ("Agrícola", "#ffd92f"), "f_bosque_seminatural": ("Bosque y seminatural", "#1b7837"),
              "f_agua": ("Agua", "#1f78b4")}
COL_CLC = {v[0]: v[1] for v in COBERTURAS.values()}


def composicion(z):
    """Fracciones de cobertura (%) que suman el 100 % del buffer (resto = sin clasificar)."""
    c = pd.DataFrame({COBERTURAS[k][0]: 100 * z[k] for k in COBERTURAS})
    c["Sin clasificar"] = (100 - c.sum(axis=1)).clip(lower=0).round(6)
    return c


ENTORNO = {"f_urbano": ("Fracción urbana", "–"), "f_industrial_comercial": ("Fracción industrial-comercial", "–"),
           "vias_total_km_km2": ("Densidad vial total", "km/km²"),
           "vias_arterial_km_km2": ("Densidad de vías arteriales", "km/km²"),
           "dist_via_arterial_m": ("Distancia a vía arterial", "m"),
           "dens_hab_km2": ("Densidad poblacional", "hab/km²"), "f_verde": ("Fracción verde", "–")}
COMP = {"BC": "BC", "BC_comb": "BCff (fósil)", "BC_bio": "BCbb (biomasa)", "BB": "%BB"}

zv = leer("entorno_variables.parquet")
md = leer("medianas.parquet")
e = estaciones()

t1, t2, t3 = st.tabs(["Dispersión y ρ", "Tabla del documento", "Entorno de 1 km"])

with t1:
    c1, c2, c3 = st.columns(3)
    comp = c1.selectbox("Componente (mediana)", list(COMP), format_func=COMP.get, key="esp_comp")
    var = c2.selectbox("Variable del entorno", list(ENTORNO), format_func=lambda v: ENTORNO[v][0], key="esp_var")
    radio = c3.radio("Radio", [500, 1000, 2000], index=1, horizontal=True,
                     format_func=lambda r: f"{num(r, 0)} m" if r < 1000 else f"{r // 1000} km", key="esp_radio")
    todas = st.checkbox("Incluir las estaciones con < 12 meses válidos (solo descriptivo)", value=False)
    x = md.merge(zv[zv["radio_m"] == radio][["estacion", var]], on="estacion", how="left")
    base = x[x["Incluida"]]
    r, p = spearmanr(base[var], base[comp]) if len(base) >= 4 else (np.nan, np.nan)
    fig = go.Figure()
    for red, g in x.groupby("red"):
        inc = g[g["Incluida"]]
        fig.add_trace(go.Scatter(x=inc[var], y=inc[comp], mode="markers+text", name=REDES[red],
                                 text=inc["estacion"], textposition="top center", textfont=dict(size=10),
                                 marker=dict(size=11, color=COLOR_RED[red], line=dict(color="black", width=1))))
        if todas:
            exc = g[~g["Incluida"]]
            if len(exc):
                fig.add_trace(go.Scatter(x=exc[var], y=exc[comp], mode="markers+text",
                                         name=f"{REDES[red]} (descriptiva)", text=exc["estacion"],
                                         textposition="bottom center", textfont=dict(size=9, color="#777"),
                                         marker=dict(size=10, color="white", line=dict(color=COLOR_RED[red], width=1.5))))
    u = ENTORNO[var][1]
    aplicar_estilo(fig, titulo_x=ENTORNO[var][0] + (f" ({u})" if u != "–" else ""),
                   titulo_y=f"{COMP[comp]} ({VARIABLES[comp]['unidad']})", alto=480, hover="closest")
    st.markdown(f"**ρ de Spearman = {rho_txt(r, p)}** (n = {len(base)} estaciones)")
    st.plotly_chart(fig, key="esp_disp")
    st.caption("Medianas de enero de 2022 a agosto de 2025 (días ≥ 16 h; meses ≥ 65 % de días válidos). "
               "ρ con las estaciones incluidas (≥ 12 meses válidos de BC). * p < 0,05.")

with t2:
    sp = leer("espacial_spearman.csv")
    pres = pd.DataFrame({
        "Componente": sp["Componente"].map(lambda c: COMP.get(c, c)), "Variable": sp["Variable"],
        "ρ 500 m": [rho_txt(a, b) for a, b in zip(sp["ρ 500 m"], sp["p 500 m"])],
        "ρ 1 km": [rho_txt(a, b) for a, b in zip(sp["ρ 1000 m"], sp["p 1000 m"])],
        "ρ 2 km": [rho_txt(a, b) for a, b in zip(sp["ρ 2000 m"], sp["p 2000 m"])],
        "Rango sin una estación": [f"{num(a, 2)} a {num(b, 2)}" for a, b in zip(sp["ρ mín (excl.)"], sp["ρ máx (excl.)"])],
        "ρ Bogotá": sp["ρ Bogotá"].map(lambda v: num(v, 2)),
        "Consistente": sp["Consistente"].map({True: "Sí", False: "No"})})
    st.dataframe(pres, hide_index=True, width="stretch", height=min(38 * (len(pres) + 1), 760))
    st.caption("Consistente = mismo signo en los tres radios, al excluir cada estación y solo con Bogotá. "
               "Tabla de R_relacion_espacial.xlsx (notebook 08, celda 2).")

with t3:
    vias = leer("entorno_vias.geojson")
    clc = leer("entorno_clc.geojson")
    ests = sorted({f["properties"]["estacion"] for f in vias["features"]})
    c1, c2 = st.columns([1, 2])
    est = c1.selectbox("Estación", ests, index=ests.index("CEN-TRAF") if "CEN-TRAF" in ests else 0, key="esp_est")
    fila = e[e["estacion"] == est].iloc[0]
    zr = zv[(zv["estacion"] == est)].set_index("radio_m")
    with c1:
        if 1000 in zr.index:
            z1 = zr.loc[1000]
            st.metric("Densidad vial total (1 km)", f"{num(z1['vias_total_km_km2'], 1)} km/km²")
            st.metric("Distancia a vía arterial", f"{num(z1['dist_via_arterial_m'], 0)} m")
        mm = md[md["estacion"] == est]
        if len(mm):
            st.metric("Mediana %BB", num(mm["BB"].iloc[0], 1) + " %")
            st.metric("Mediana BCff", f"{num(mm['BC_comb'].iloc[0], 2)} µg/m³")
        st.caption(f"Categoría: {fila['categoria']}")
    with c2:
        m = folium.Map(location=[fila["lat"], fila["lon"]], zoom_start=15, tiles="OpenStreetMap",
                       control_scale=True)
        COL_VIA = {"Arterial": ("#000000", 3), "Secundaria": ("#ff7f00", 2), "Local": ("#636363", 1)}
        fc = {"type": "FeatureCollection", "features": [f for f in clc["features"] if f["properties"]["estacion"] == est]}
        folium.GeoJson(fc, name="Coberturas CORINE",
                       style_function=lambda f: {"fillColor": COL_CLC.get(f["properties"]["clase"], "#ccc"),
                                                 "color": "none", "fillOpacity": 0.35},
                       tooltip=folium.GeoJsonTooltip(["clase"], aliases=["Cobertura"])).add_to(m)
        fv = {"type": "FeatureCollection", "features": [f for f in vias["features"] if f["properties"]["estacion"] == est]}
        folium.GeoJson(fv, name="Vías OSM",
                       style_function=lambda f: {"color": COL_VIA[f["properties"]["clase"]][0],
                                                 "weight": COL_VIA[f["properties"]["clase"]][1], "opacity": 0.9},
                       tooltip=folium.GeoJsonTooltip(["clase"], aliases=["Vía"])).add_to(m)
        for rr, dash in [(500, "5,5"), (1000, None)]:
            folium.Circle([fila["lat"], fila["lon"]], radius=rr, color="black", weight=1.2, fill=False,
                          dash_array=dash).add_to(m)
        folium.CircleMarker([fila["lat"], fila["lon"]], radius=7, color="black", fill=True,
                            fill_color="white", fill_opacity=1, tooltip=est).add_to(m)
        folium.LayerControl(collapsed=False).add_to(m)
        st_folium(m, key=f"esp_map_{est}", height=520, use_container_width=True, returned_objects=[])
        st.caption("Coberturas CORINE en siete grupos (colores como en la barra de composición). "
                   "Vías: negro = arteriales; naranja = secundarias; gris = locales. Círculos de 500 m y 1 km.")

    st.subheader(f"Composición de la cobertura de la tierra · {est}")
    filas_c = []
    for rr in [500, 1000, 2000]:
        if rr in zr.index:
            cc = composicion(zr.loc[[rr]]).iloc[0]
            filas_c.append(cc.rename(f"{num(rr, 0)} m" if rr < 1000 else f"{rr // 1000} km"))
    if filas_c:
        comp_e = pd.DataFrame(filas_c)
        fig = go.Figure()
        for clase in comp_e.columns:
            if comp_e[clase].sum() <= 0:
                continue
            fig.add_trace(go.Bar(y=comp_e.index, x=comp_e[clase], name=clase, orientation="h",
                                 marker_color=COL_CLC.get(clase, "#cccccc"),
                                 hovertemplate="%{y}: %{x:.1f} %<extra>" + clase + "</extra>"))
        aplicar_estilo(fig, titulo_x="Cobertura (%)", alto=300, hover="closest")
        fig.update_layout(barmode="stack", legend=dict(orientation="h", yanchor="top", y=-0.35, x=0,
                                                       traceorder="normal"))
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(fig, key=f"esp_comp_{est}")

    st.subheader("Composición de la cobertura por estación (100 %)")
    radio_c = st.radio("Radio", [500, 1000, 2000], index=1, horizontal=True,
                       format_func=lambda r: f"{num(r, 0)} m" if r < 1000 else f"{r // 1000} km", key="esp_rc")
    zc = zv[zv["radio_m"] == radio_c].set_index("estacion")
    comp_t = composicion(zc).sort_values("Urbana")
    fig = go.Figure()
    for clase in comp_t.columns:
        if comp_t[clase].sum() <= 0:
            continue
        fig.add_trace(go.Bar(y=comp_t.index, x=comp_t[clase], name=clase, orientation="h",
                             marker_color=COL_CLC.get(clase, "#cccccc"),
                             hovertemplate="%{y}: %{x:.1f} %<extra>" + clase + "</extra>"))
    aplicar_estilo(fig, titulo_x="Cobertura (%)", alto=560, hover="closest")
    fig.update_layout(barmode="stack", legend=dict(orientation="h", yanchor="top", y=-0.1, x=0,
                                                   traceorder="normal"))
    fig.update_xaxes(range=[0, 100])
    st.plotly_chart(fig, key="esp_comp_todas")
    st.caption("Grupos CORINE de a11_variables_zona (notebook 08): urbana (1.1), industrial-comercial (1.2.1), "
               "otras artificiales (1.2–1.3), verde urbana (1.4), agrícola (2), bosque y seminatural (3) y agua "
               "(4–5). Cada barra suma el 100 % del buffer.")

    st.subheader("Variables del entorno por estación")
    radio_t = st.radio("Radio de la tabla", [500, 1000, 2000], index=1, horizontal=True,
                       format_func=lambda r: f"{num(r, 0)} m" if r < 1000 else f"{r // 1000} km", key="esp_rt")
    tb = zv[zv["radio_m"] == radio_t][["region", "estacion", "categoria", "vias_total_km_km2",
                                        "vias_arterial_km_km2", "vias_secundaria_km_km2", "vias_local_km_km2",
                                        "f_urbano", "f_industrial_comercial", "f_verde", "dens_hab_km2",
                                        "dist_via_arterial_m"]].copy()
    tb["region"] = tb["region"].map(REDES)
    for c in ["f_urbano", "f_industrial_comercial", "f_verde"]:
        tb[c] = (100 * tb[c]).map(lambda v: num(v, 0))
    for c in ["vias_total_km_km2", "vias_arterial_km_km2", "vias_secundaria_km_km2", "vias_local_km_km2"]:
        tb[c] = tb[c].map(lambda v: num(v, 1))
    tb["dens_hab_km2"] = tb["dens_hab_km2"].map(lambda v: num(v, 0))
    tb["dist_via_arterial_m"] = tb["dist_via_arterial_m"].map(lambda v: num(v, 0))
    tb.columns = ["Matriz", "Estación", "Categoría", "Vías total (km/km²)", "Arteriales", "Secundarias",
                  "Locales", "Urbana (%)", "Industrial-comercial (%)", "Verde (%)", "Densidad (hab/km²)",
                  "Distancia a vía arterial (m)"]
    st.dataframe(tb, hide_index=True, width="stretch")
