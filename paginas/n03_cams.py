# =============================================================================
# 03 · Escala nacional: CAMS, ERA5 y FIRMS (notebook 03_CAMS_nacional)
# (a) Mapas de CAMS (BC AOD, OM AOD, AOD, PM2.5), ERA5 (BLH, T, HR, VV, RS,
#     PP) y FIRMS (focos de calor) por mes individual, por temporada de un
#     año y por temporada acumulada 2020–2025 (DEF, MAM, JJA, SON y feb–mar),
#     con escala común entre paneles.
# (b) Contraste con las mediciones: celda más cercana, hora local, días con
#     ≥ 6 de 8 pasos de 3 h y mediciones ≥ 16 h; meses con ≥ 65 % de días;
#     Spearman diario y mensual. Bogotá desde 2022; PM2.5 en el periodo con BC.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy.stats import spearmanr

from utils.datos import leer, diario, filtrar, serie_pm_de
from utils.estilo import VARIABLES, MESES, num, rho_txt, aplicar_estilo, ejes_fecha, etiqueta
from utils.mapas import AREAS_URBANAS
from utils.temporal import mapa_temporal

st.title("03 · Escala nacional: CAMS, ERA5 y FIRMS")
st.caption("Reanálisis CAMS EAC4 (0,75°), ERA5 (0,25°) y focos de calor VIIRS/FIRMS (celdas de 0,25°), "
           "2020-01 a 2025-12 según la disponibilidad de cada fuente.")

UNID = {"BC AOD": "", "OM AOD": "", "AOD": "", "PM2.5": " (µg/m³)"}

t1, t3, t4 = st.tabs(["Mapas por mes y temporada", "Contraste con mediciones", "Tabla del documento"])

# ---------- (a) Mapas ----------
with t1:
    mapa_temporal("nac", receptores=AREAS_URBANAS)

# ---------- (b) Contraste ----------
with t3:
    PARES = {"BC AOD vs BC": ("BC AOD", "BC"), "OM AOD vs OC": ("OM AOD", "OC"),
             "PM2.5 de CAMS vs PM2.5 medido": ("PM2.5", "PM25"), "OM AOD vs %BB": ("OM AOD", "BB")}
    c1, c2, c3 = st.columns(3)
    par = c1.selectbox("Par", list(PARES), key="cams_par")
    vc, vs = PARES[par]
    d = diario()
    d = d[d["valido"]]
    candidatas = sorted(d.loc[d["variable"] == vs, "estacion"].unique().tolist() +
                        (["Celsia"] if vs == "PM25" else []))
    defecto = "CEN-TRAF" if "CEN-TRAF" in candidatas else candidatas[0]
    est = c2.selectbox("Estación", candidatas, index=candidatas.index(defecto), key="cams_est")
    res = c3.radio("Escala", ["Diaria", "Mensual"], horizontal=True, key="cams_res")

    fuente = serie_pm_de(est) if vs == "PM25" else est
    med = filtrar(d[(d["estacion"] == fuente) & (d["variable"] == vs)],
                  solo_validado=True, recortar_pm=True)
    med = med.set_index("fecha")["valor"].rename("Medido")
    cd = leer("cams_estaciones_diario.parquet")
    cd = cd[(cd["estacion"] == est) & (cd["variable"] == vc)]
    celda = cd["celda"].iloc[0].replace(", ", "; ").replace(".", ",").replace("-", "−") if len(cd) else "–"
    cams = cd.set_index("fecha")["valor"].rename("CAMS")
    par_d = pd.concat([cams, med], axis=1, sort=True).dropna()

    def mensual(s):
        n = s.resample("MS").count()
        return s.resample("MS").mean()[n >= np.ceil(0.65 * n.index.days_in_month)]

    par_m = pd.concat([mensual(par_d["CAMS"]), mensual(par_d["Medido"])], axis=1, sort=True).dropna()
    serie = par_d if res == "Diaria" else par_m
    if len(serie) < 6:
        st.warning("No hay suficientes datos pareados para este par y estación.")
    else:
        r, p = spearmanr(serie["CAMS"], serie["Medido"])
        m1, m2, m3 = st.columns(3)
        m1.metric("ρ de Spearman", rho_txt(r, p))
        m2.metric("n pareados", num(len(serie), 0))
        m3.metric("Celda de CAMS", celda)
        u = VARIABLES[vs]["unidad"]
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        x = serie.index
        if res == "Mensual":
            serie = serie.reindex(pd.date_range(x.min(), x.max(), freq="MS"))
            x = serie.index
        fig.add_trace(go.Scatter(x=x, y=serie["CAMS"], name=f"CAMS · {vc}",
                                 line=dict(color="#7f7f7f", width=1.4)), secondary_y=False)
        fig.add_trace(go.Scatter(x=x, y=serie["Medido"], name=f"{fuente} · {VARIABLES[vs]['nombre']}",
                                 line=dict(color="black", width=1.4)), secondary_y=True)
        aplicar_estilo(fig, alto=420)
        ejes_fecha(fig)
        fig.update_yaxes(title_text=vc + UNID[vc], secondary_y=False)
        fig.update_yaxes(title_text=etiqueta(vs), secondary_y=True, showgrid=False, tickmode="auto")
        st.plotly_chart(fig, key="cams_serie")
        sc = go.Figure(go.Scatter(x=serie["CAMS"], y=serie["Medido"], mode="markers", showlegend=False,
                                  marker=dict(size=5, color="#1f77b4", opacity=0.6),
                                  hovertemplate="CAMS %{x:.3f} · medido %{y:.2f}<extra></extra>"))
        aplicar_estilo(sc, titulo_x=vc + UNID[vc], titulo_y=etiqueta(vs), alto=380, hover="closest")
        st.plotly_chart(sc, key="cams_disp")
    st.caption("Bogotá desde 2022-01-01. El PM2.5 se recorta al periodo con BC de la estación "
               "(Celsia usa el PM2.5 de Acopi).")

# ---------- (c) Tabla ----------
with t4:
    tb = leer("cams_correlaciones.csv")
    pres = pd.DataFrame({
        "Estación": tb["Estación"], "CAMS": tb["CAMS"], "Medición": tb["Medición"],
        "Periodo": tb["Periodo"], "n (días)": tb["n días"],
        "ρ diaria": [rho_txt(r, p) for r, p in zip(tb["ρ diaria"], tb["p diaria"])],
        "n (meses)": tb["n meses"],
        "ρ mensual": [rho_txt(r, p) for r, p in zip(tb["ρ mensual"], tb["p mensual"])],
        "Mediana CAMS": tb["Mediana CAMS"].map(num), "Mediana medida": tb["Mediana medida"].map(num),
        "NMB (%)": tb["NMB (%)"].map(lambda x: num(x, 0))})
    st.dataframe(pres, hide_index=True, width="stretch")
    st.caption("Tabla de R_CAMS_vs_superficie.xlsx (notebook 03). * p < 0,05.")
