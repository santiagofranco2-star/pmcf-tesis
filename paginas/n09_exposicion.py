# =============================================================================
# 09 · Exposición potencial (notebook 09_exposicion_potencial)
#   · Mapa del índice de exposición local (IEL) y de sus componentes en la
#     malla de 250 m: P = w1·densidad vial + w2·proximidad industrial +
#     w3·(1 − proximidad vegetal), con los pesos locales de G1 (AHP, expertos);
#     IEL = P × densidad poblacional; quintiles conjuntos de las tres áreas.
#   · Población por nivel del IEL y caracterización de cada nivel.
#   · Pesos AHP (agregados y por experto) y población en la zona de influencia
#     vial (≤ 100, 300 y 500 m de una vía arterial).
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.datos import leer, estaciones
from utils.estilo import REDES, num, aplicar_estilo, ESCALA_VR, COLOR_Q

st.title("09 · Exposición potencial")
st.caption("Índice de exposición local (IEL) a la PMCF en las tres áreas urbanas (notebook 09).")

COL_Q = COLOR_Q                                  # verde (Q1) → rojo (Q5)
NIVELES = ["Q1 · Baja", "Q2 · Moderadamente baja", "Q3 · Media", "Q4 · Moderadamente alta", "Q5 · Alta"]
CAPAS = {"quintil_IEL": "Nivel del IEL (quintil)", "IEL": "IEL (P × hab/km²)", "P": "Peligro local P (0–1)",
         "dens_hab_km2": "Densidad poblacional (hab/km²)", "via_tot_n": "Densidad vial normalizada (C1)",
         "prox_ind": "Proximidad industrial (C2)", "prox_veg": "Proximidad a vegetación (C3)"}

t1, t2, t3, t4 = st.tabs(["Mapa", "Población por nivel", "Pesos AHP", "Zona de influencia vial"])

with t1:
    mi = leer("exposicion_malla.parquet")
    c1, c2 = st.columns([1, 2])
    reg = c1.radio("Área urbana", list(REDES), format_func=REDES.get, key="exp_reg")
    capa = c2.selectbox("Capa", list(CAPAS), format_func=CAPAS.get, key="exp_capa")
    s = mi[mi["region"] == reg]
    if capa in ("quintil_IEL", "IEL", "dens_hab_km2"):
        s = s[s["dens_hab_km2"] > 0]
    xs = np.sort(s["x"].unique())
    ys = np.sort(s["y"].unique())
    grid = s.pivot_table(index="y", columns="x", values=capa, aggfunc="first")
    if capa == "quintil_IEL":
        esc = []
        for i, c in enumerate(COL_Q):
            esc += [[i / 5, c], [(i + 1) / 5, c]]
        tr = go.Heatmap(x=grid.columns, y=grid.index, z=grid.values, zmin=0.5, zmax=5.5, colorscale=esc,
                        colorbar=dict(title="Nivel", tickvals=[1, 2, 3, 4, 5], ticktext=NIVELES),
                        hovertemplate="Q%{z:.0f}<extra></extra>")
    elif capa in ("IEL", "dens_hab_km2"):
        z = np.log10(grid.values.astype(float))
        ticks = [2, 3, 4, 5]
        tr = go.Heatmap(x=grid.columns, y=grid.index, z=z, colorscale=ESCALA_VR, customdata=grid.values,
                        colorbar=dict(title=CAPAS[capa], tickvals=ticks,
                                      ticktext=[num(10 ** t, 0) for t in ticks]),
                        hovertemplate="%{customdata:,.0f}<extra></extra>")
    else:
        tr = go.Heatmap(x=grid.columns, y=grid.index, z=grid.values, zmin=0, zmax=1, colorscale=ESCALA_VR,
                        colorbar=dict(title=CAPAS[capa]), hovertemplate="%{z:.2f}<extra></extra>")
    fig = go.Figure(tr)
    est = estaciones()
    est = est[(est["red"] == reg) & est["pmcf"]]
    fig.add_trace(go.Scatter(x=est["x"], y=est["y"], mode="markers+text", text=est["estacion"],
                             textposition="top right", textfont=dict(size=10),
                             marker=dict(symbol="circle", size=9, color="white", line=dict(color="black", width=1.5)),
                             hoverinfo="text", showlegend=False))
    fig.update_xaxes(showticklabels=False, showgrid=False, zeroline=False, constrain="domain")
    fig.update_yaxes(showticklabels=False, showgrid=False, zeroline=False, scaleanchor="x")
    fig.update_layout(height=680, template="plotly_white", separators=",.",
                      margin=dict(l=10, r=10, t=30, b=10), font=dict(family="Arial"))
    st.plotly_chart(fig, key="exp_mapa")
    st.caption("Malla de 250 m (EPSG:9377). Escala de verde (bajo) a rojo (alto). Quintiles del IEL calculados de "
               "forma conjunta para las tres áreas urbanas sobre las celdas habitadas. Círculos: estaciones de BC.")

with t2:
    pn = leer("iel_poblacion_nivel.csv")
    fig = go.Figure()
    for i, nv in enumerate(NIVELES):
        s = pn[pn["Nivel IEL"] == nv]
        fig.add_trace(go.Bar(y=s["Área urbana"], x=s["Población (%)"], name=nv, orientation="h",
                             marker_color=COL_Q[i], marker_line=dict(color="#555", width=0.5),
                             hovertemplate="%{y}: %{x:.1f} %<extra>" + nv + "</extra>"))
    aplicar_estilo(fig, titulo_x="Población (%)", alto=320, hover="closest")
    fig.update_layout(barmode="stack")
    st.plotly_chart(fig, key="exp_pob")
    vista = pn.copy()
    for c in vista.columns[2:]:
        dec = 1 if "%" in c or c.startswith("P ") else 0
        vista[c] = vista[c].map(lambda v: num(v, 2 if c.startswith("P ") else dec))
    st.dataframe(vista, hide_index=True, width="stretch")
    st.caption("Tabla R_IEL_poblacion_por_nivel.xlsx (notebook 09, celda 7d v2).")

with t3:
    cfg = leer("ahp_config.json")
    crit = cfg["criterios"]
    c1, c2 = st.columns(2)
    with c1:
        pg = cfg["pesos_globales"]
        fig = go.Figure(go.Bar(x=[pg[k] for k in crit], y=[f"{k} · {crit[k]}" for k in crit], orientation="h",
                               marker_color=[COLOR_Q[4]] * 3 + ["#1f77b4"] * 2,
                               text=[num(pg[k], 3) for k in crit], textposition="outside"))
        aplicar_estilo(fig, titulo_x="Peso global", alto=340, leyenda=False, hover="closest")
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(range=[0, 1.25 * max(pg.values())])
        fig.update_layout(title="Pesos globales (rojo: G1 fuentes locales; azul: G2 regionales)")
        st.plotly_chart(fig, key="exp_ahp")
    with c2:
        pl, gr = cfg["pesos_locales"], cfg["pesos_grupos"]
        st.markdown(f"""
**Estructura jerárquica**

- **G1 · Fuentes locales** (peso {num(gr['G1'], 3)}): C1 {num(pl['C1'], 3)}, C2 {num(pl['C2'], 3)}, C3 {num(pl['C3'], 3)}
- **G2 · Condiciones regionales y atmosféricas** (peso {num(gr['G2'], 3)}): C4 {num(pl['C4'], 3)}, C5 {num(pl['C5'], 3)}
- Razón de consistencia de G1: **{num(cfg['RC_G1'], 3)}**
- Expertos agregados: {cfg['n_expertos']} (excluidos: {cfg['n_excluidos']})
- {cfg['origen']}

El IEL usa solo los pesos locales de G1, porque G2 no varía dentro de cada área urbana.
""")
    ex = leer("ahp_expertos.csv")
    vista = ex.copy()
    for c in ["G1", "G2", "C1", "C2", "C3", "C4", "C5", "RC G1"]:
        vista[c] = vista[c].map(lambda v: num(v, 3))
    vista["Consistente"] = vista["Consistente"].map({True: "Sí", False: "No"})
    st.dataframe(vista, hide_index=True, width="stretch")
    st.caption("P1–P5: juicios de comparación por pares de cada experto (negativo = a favor del segundo "
               "criterio). Se considera consistente con RC < 0,10.")

with t4:
    zv = leer("poblacion_zona_vial.csv")
    fig = go.Figure()
    for c, color in [("Población ≤ 100 m de vía arterial (%)", COLOR_Q[4]),
                     ("Población ≤ 300 m de vía arterial (%)", COLOR_Q[3]),
                     ("Población ≤ 500 m de vía arterial (%)", COLOR_Q[2]),
                     ("Población ≤ 500 m de vía arterial o secundaria (%)", COLOR_Q[1])]:
        if c in zv.columns:
            fig.add_trace(go.Bar(x=zv["Área urbana"], y=zv[c], name=c.replace("Población ", ""),
                                 marker_color=color, text=zv[c].map(lambda v: num(v, 0)), textposition="outside"))
    aplicar_estilo(fig, titulo_y="Población (%)", alto=420, hover="closest")
    fig.update_layout(barmode="group")
    st.plotly_chart(fig, key="exp_vial")
    for nombre, arch in [("Población por área urbana", "poblacion_areas.csv"),
                         ("Coberturas CORINE en el entorno de 40 × 40 km (%)", "coberturas_clc.csv")]:
        st.subheader(nombre)
        t = leer(arch).copy()
        for c in t.columns[1:]:
            t[c] = t[c].map(lambda v: num(v, 1))
        st.dataframe(t, hide_index=True, width="stretch")
    st.caption("Zona de influencia vial según HEI (2010): distancia del centroide de cada manzana censal "
               "(DANE, CNPV 2018) a la vía arterial más cercana (OSM).")
