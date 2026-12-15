# =============================================================================
# 04 · Emisiones EDGAR (notebook 04_EDGAR_nacional)
# Densidad de emisión antropogénica de BC y OC (EDGAR v8.1, t km-2 año-1,
# celdas de 0,1°) por año (2018–2022) o como promedio, y relación OC/BC;
# emisión anual de Colombia (kt/año); densidad en diez áreas urbanas (bloque
# de 3 × 3 celdas centrado en cada una) y su razón frente a la media nacional.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from utils.datos import leer
from utils.estilo import num, aplicar_estilo, PALETA
from utils.mapas import fronteras, malla, puntos, encuadre

st.title("04 · Emisiones EDGAR")
st.caption("EDGAR v8.1 (FT2022), 2018–2022. Celdas sin emisión en blanco.")

PERIODOS = ["2018", "2019", "2020", "2021", "2022", "Media 2018–2022"]
ci = leer("edgar_ciudades.csv")
CIUD = ci[ci["Área urbana"] != "Colombia (media)"][["Área urbana", "lat", "lon"]].drop_duplicates("Área urbana")


@st.cache_data
def malla_periodo(periodo):
    m = leer("edgar_malla.parquet")
    if periodo.startswith("Media"):
        return (m.groupby(["lat", "lon"])[["BC", "OC"]].sum() / m["anio"].nunique()).reset_index()
    return m[m["anio"] == int(periodo)][["lat", "lon", "BC", "OC"]]


t1, t2, t3 = st.tabs(["Mapa de densidad", "Emisión anual de Colombia", "Áreas urbanas"])

with t1:
    c1, c2, c3 = st.columns([1.2, 1, 1])
    periodo = c1.select_slider("Periodo", PERIODOS, value="Media 2018–2022", key="edgar_per")
    capa = c2.radio("Capa", ["BC", "OC", "OC/BC"], horizontal=True, key="edgar_capa")
    zoom = c3.selectbox("Encuadre", ["Dominio de CAMS"] + CIUD["Área urbana"].tolist(), key="edgar_zoom")
    em = malla_periodo(periodo)
    if capa == "OC/BC":
        em = em.assign(v=np.where(em["BC"] > 0, em["OC"] / em["BC"], np.nan))
        x, y, z = malla(em, "v")
        tr = go.Heatmap(x=x, y=y, z=z, zmin=0, zmax=5, zmid=2.5, colorscale="PuOr_r",
                        colorbar=dict(title="OC/BC"),
                        hovertemplate="%{y:.2f}°, %{x:.2f}°: OC/BC %{z:.2f}<extra></extra>")
    else:
        em = em.assign(v=np.where(em[capa] > 0, np.log10(em[capa].clip(lower=1e-12)), np.nan))
        x, y, z = malla(em, "v")
        ticks = [-3, -2, -1, 0]
        tr = go.Heatmap(x=x, y=y, z=z, zmin=-3, zmax=np.log10(3), colorscale=px.colors.sequential.Magma[::-1],
                        customdata=np.power(10, z),
                        colorbar=dict(title=f"{capa} (t km⁻² año⁻¹)", tickvals=ticks,
                                      ticktext=[num(10 ** t, 3 if t < 0 else 0) for t in ticks]),
                        hovertemplate="%{y:.2f}°, %{x:.2f}°: %{customdata:.4f} t km⁻² año⁻¹<extra></extra>")
    fig = go.Figure(tr)
    fronteras(fig)
    puntos(fig, CIUD.rename(columns={"Área urbana": "estacion"}), nombre=True)
    if zoom == "Dominio de CAMS":
        encuadre(fig, (-79.5, -66), (-4.5, 12.75), alto=640)
    else:
        c = CIUD[CIUD["Área urbana"] == zoom].iloc[0]
        encuadre(fig, (c["lon"] - 0.5, c["lon"] + 0.5), (c["lat"] - 0.5, c["lat"] + 0.5), alto=620)
    fig.update_layout(title=f"{capa} · {periodo}")
    st.plotly_chart(fig, key="edgar_mapa")
    st.caption("Escala de color logarítmica (BC y OC) o divergente centrada en 2,5 (OC/BC). "
               "Coordenadas EDGAR: esquina inferior izquierda + 0,05° (centro de celda). "
               "Triángulos: áreas urbanas (coordenada central aproximada).")

with t2:
    an = leer("edgar_anual.csv")
    an_y = an[pd.to_numeric(an["Año"], errors="coerce").notna()].copy()
    an_y["Año"] = an_y["Año"].astype(int)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=an_y["Año"], y=an_y["BC (kt/año)"], name="BC", marker_color="black"))
    fig.add_trace(go.Bar(x=an_y["Año"], y=an_y["OC (kt/año)"], name="OC", marker_color="#8c6d31"))
    fig.add_trace(go.Scatter(x=an_y["Año"], y=an_y["OC/BC"], name="OC/BC", mode="lines+markers",
                             line=dict(color="#d62728")), secondary_y=True)
    aplicar_estilo(fig, alto=420)
    fig.update_yaxes(title_text="Emisión (kt/año)", secondary_y=False)
    fig.update_yaxes(title_text="OC/BC", secondary_y=True, showgrid=False, range=[0, 3.5], tickmode="auto")
    fig.update_layout(barmode="group")
    st.plotly_chart(fig, key="edgar_anual")
    vista = an.copy()
    for c in vista.columns[1:]:
        dec = 1 if "Δ" in c else 2
        vista[c] = vista[c].map(lambda x, d=dec: num(x, d) if not pd.isna(x) else "–")
    st.dataframe(vista, hide_index=True, width="stretch")
    st.caption("Emisión de las celdas cuyo centro cae dentro de Colombia (notebook 04, celda 1).")

with t3:
    c1, c2 = st.columns([1, 1])
    per_c = c1.select_slider("Periodo", PERIODOS, value="Media 2018–2022", key="edgar_per_c")
    comp = c2.radio("Compuesto", ["BC", "OC"], horizontal=True, key="edgar_comp_c")
    col_d = f"{comp} (t km⁻² año⁻¹)"
    col_r = f"{comp} / media nacional"
    t = ci[ci["Periodo"] == per_c].sort_values(col_d, ascending=False)
    t_c = t[t["Área urbana"] != "Colombia (media)"]
    fig = go.Figure(go.Bar(x=t_c["Área urbana"], y=t_c[col_d], marker_color="black" if comp == "BC" else "#8c6d31",
                           text=t_c[col_r].map(lambda v: f"{num(v, 0)} ×"), textposition="outside",
                           hovertemplate="%{x}: %{y:.3f} t km⁻² año⁻¹<extra></extra>"))
    aplicar_estilo(fig, titulo_y=col_d, alto=420, leyenda=False, hover="closest")
    fig.update_yaxes(range=[0, 1.2 * t_c[col_d].max()])
    st.plotly_chart(fig, key="edgar_ciud_bar")
    st.caption("Etiqueta de cada barra: veces la densidad media de Colombia.")

    vista = t.drop(columns=["Periodo", "lat", "lon"]).copy()
    for c in vista.columns[1:]:
        vista[c] = vista[c].map(lambda x, c=c: num(x, 0) if "media nacional" in c
                                else (num(x, 3) if x < 0.1 else num(x, 2)))
    st.dataframe(vista, hide_index=True, width="stretch")

    st.markdown(f"**Densidad de {comp} por año en cada área urbana**")
    ty = ci[(ci["Periodo"] != "Media 2018–2022") & (ci["Área urbana"] != "Colombia (media)")].copy()
    ty["Año"] = ty["Periodo"].astype(int)
    fig = go.Figure()
    for k, (ciudad, g) in enumerate(ty.groupby("Área urbana", sort=False)):
        fig.add_trace(go.Scatter(x=g["Año"], y=g[col_d], name=ciudad, mode="lines+markers",
                                 line=dict(color=PALETA[k % len(PALETA)], width=2)))
    aplicar_estilo(fig, titulo_y=col_d, alto=420)
    fig.update_xaxes(dtick=1)
    st.plotly_chart(fig, key="edgar_ciud_anios")
    st.caption("Densidad media en un bloque de 3 × 3 celdas (0,3°) centrado en cada área urbana y su razón "
               "frente a la densidad media de Colombia (emisión nacional / área de Colombia), como en el "
               "notebook 04, celda 4.")
