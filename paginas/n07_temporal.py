# =============================================================================
# 07 · Relación temporal con la meteorología (notebook 07_relacion_temporal)
#   · Matriz de Spearman del documento: BC, BC_comb, BC_bio, %BB, OC y EC
#     diarios frente a BLH (ERA5) y T, HR y VV (SISAIRE), por estación y
#     temporada (febrero–marzo vs resto), con * si p < 0,05.
#   · Dispersión interactiva con cualquier variable de ERA5 o SISAIRE y ρ.
#   · Ciclo diario de la BLH en la celda de los receptores (meses horarios).
# Días con dato en ambas variables (n ≥ 30), sin confinamiento, Bogotá ≥ 2022.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy.stats import spearmanr

from utils.datos import leer, diario, filtrar
from utils.estilo import VARIABLES, QUEMA, QUEMA_TXT, num, rho_txt, aplicar_estilo, etiqueta, rgba

st.title("07 · Relación temporal con la meteorología")
st.caption("Correlación de Spearman entre los componentes diarios de la PMCF y la meteorología (notebook 07).")

METEO = {"BLH": "Altura de la capa límite (m)", "VV": "Velocidad del viento (m/s)",
         "T": "Temperatura (°C)", "HR": "Humedad relativa (%)", "RS": "Radiación solar (W/m²)",
         "PP": "Precipitación (mm/d)", "DV": "Dirección del viento (°)"}
COMP = ["BC", "BC_comb", "BC_bio", "BB", "OC", "EC"]

t1, t2, t3, t4 = st.tabs(["Matriz del documento", "Dispersión interactiva", "Ciclo diario de la BLH",
                          "Disponibilidad"])

with t1:
    sp = leer("temporal_spearman.csv")
    temps = sp["Temporada"].unique().tolist()
    sp["fila"] = sp["Estación"] + " · " + sp["Componente"].map(lambda c: VARIABLES.get(c, {"nombre": c})["nombre"])
    filas = sp["fila"].drop_duplicates().tolist()
    vars_m = [v for v in ["BLH", "T", "HR", "VV"] if v in set(sp["Variable"])]
    fig = make_subplots(rows=1, cols=len(temps), subplot_titles=temps, shared_yaxes=True,
                        horizontal_spacing=0.03)
    for k, tp in enumerate(temps, 1):
        s = sp[sp["Temporada"] == tp]
        z = s.pivot_table(index="fila", columns="Variable", values="ρ").reindex(index=filas, columns=vars_m)
        p = s.pivot_table(index="fila", columns="Variable", values="p").reindex(index=filas, columns=vars_m)
        n = s.pivot_table(index="fila", columns="Variable", values="n").reindex(index=filas, columns=vars_m)
        txt = np.vectorize(lambda r, pp: rho_txt(r, pp))(z.values, p.values)
        fig.add_trace(go.Heatmap(z=z.values, x=vars_m, y=filas, zmin=-0.8, zmax=0.8, colorscale="RdBu_r",
                                 text=txt, texttemplate="%{text}", textfont=dict(size=10),
                                 customdata=n.values, showscale=(k == len(temps)),
                                 colorbar=dict(title="ρ"), xgap=1, ygap=1,
                                 hovertemplate="%{y} · %{x}<br>ρ = %{z:.2f} (n = %{customdata})<extra></extra>"),
                      row=1, col=k)
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(height=max(450, 22 * len(filas) + 120), template="plotly_white",
                      separators=",.", margin=dict(l=10, r=10, t=50, b=10), font=dict(family="Arial"))
    st.plotly_chart(fig, key="tmp_matriz")
    st.caption("BLH de ERA5; T, HR y VV de SISAIRE (superficie). * p < 0,05. Tabla de "
               "R_relacion_temporal_meteorologia.xlsx (notebook 07, celda 8 v2).")

def dispersion():
    c1, c2, c3 = st.columns(3)
    d = diario()
    d = d[d["valido"]]
    cands = sorted(set(leer("era5_diario.parquet")["estacion"]) | set(leer("sisaire_diario.parquet")["estacion"]))
    est = c1.selectbox("Estación", cands, key="tmp_est")
    comps = [c for c in COMP if ((d["estacion"] == est) & (d["variable"] == c)).any()]
    comp = c2.selectbox("Componente", comps, format_func=lambda v: VARIABLES[v]["nombre"], key="tmp_comp")
    fuente = c3.radio("Meteorología", ["ERA5 (celda)", "SISAIRE (superficie)"], key="tmp_fuente")
    met = leer("era5_diario.parquet" if fuente.startswith("ERA5") else "sisaire_diario.parquet")
    met = met[met["estacion"] == est]
    vars_disp = [v for v in METEO if v in met.columns and met[v].notna().sum() > 0]
    c4, c5 = st.columns(2)
    if not vars_disp:
        st.warning("No hay meteorología de esa fuente para la estación.")
        return
    vm = c4.selectbox("Variable meteorológica", vars_disp, format_func=METEO.get, key="tmp_vm")
    c5.caption(f"Temporada de quema: {QUEMA_TXT}.")
    q = QUEMA
    s = filtrar(d[(d["estacion"] == est) & (d["variable"] == comp)], solo_validado=True,
                recortar_pm=False, sin_confinamiento=True)
    x = (s.set_index("fecha")["valor"].rename("comp").to_frame()
          .join(met.set_index("fecha")[vm].rename("met"), how="inner").dropna())
    x["quema"] = x.index.month.isin(q)
    filas = []
    fig = go.Figure()
    for nom, sub, color in [("Quema", x[x["quema"]], "#ff7f0e"), ("Resto del año", x[~x["quema"]], "#1f77b4"),
                            ("Todo el periodo", x, None)]:
        r, p = spearmanr(sub["met"], sub["comp"]) if len(sub) >= 30 else (np.nan, np.nan)
        filas.append({"Temporada": nom, "n (días)": len(sub), "ρ": rho_txt(r, p),
                      "p": num(p, 4) if not pd.isna(p) else "–"})
        if color:
            fig.add_trace(go.Scatter(x=sub["met"], y=sub["comp"], mode="markers",
                                     name=f"{nom} (ρ = {rho_txt(r, p)}, n = {len(sub)})",
                                     marker=dict(color=color, size=5, opacity=0.55)))
    aplicar_estilo(fig, titulo_x=METEO[vm], titulo_y=etiqueta(comp), alto=460, hover="closest")
    st.plotly_chart(fig, key="tmp_disp")
    st.dataframe(pd.DataFrame(filas), hide_index=True)
    st.caption("ρ solo con n ≥ 30 días con dato en ambas variables. Sin confinamiento; Bogotá desde 2022.")


with t2:
    dispersion()

with t3:
    er = leer("era5_receptores.parquet")
    er = er[er["horario"]]
    q = QUEMA
    recs = [r for r in ["CEN-TRAF", "Fontibón", "Celsia"] if r in set(er["receptor"])]
    fig = make_subplots(rows=1, cols=len(recs), subplot_titles=recs, shared_yaxes=True)
    resumen = []
    for k, rc in enumerate(recs, 1):
        s = er[er["receptor"] == rc]
        for nom, sub, color in [("Quema", s[s["local"].dt.month.isin(q)], "#ff7f0e"),
                                ("Resto del año", s[~s["local"].dt.month.isin(q)], "#1f77b4")]:
            g = sub.groupby(sub["local"].dt.hour)["BLH"]
            c = pd.DataFrame({"m": g.median(), "p25": g.quantile(.25), "p75": g.quantile(.75)}).reindex(range(24))
            h = list(range(24))
            fig.add_trace(go.Scatter(x=h + h[::-1], y=list(c["p75"]) + list(c["p25"])[::-1], fill="toself",
                                     fillcolor=rgba(color, 0.15), line=dict(width=0), hoverinfo="skip",
                                     showlegend=False), row=1, col=k)
            fig.add_trace(go.Scatter(x=h, y=c["m"], name=nom, legendgroup=nom, showlegend=(k == 1),
                                     line=dict(color=color, width=2)), row=1, col=k)
            resumen.append({"Receptor": rc, "Periodo": nom, "BLH mínima (m)": num(c["m"].min(), 0),
                            "BLH máxima (m)": num(c["m"].max(), 0), "Hora del máximo": int(c["m"].idxmax())})
    aplicar_estilo(fig, titulo_y="BLH (m)", alto=420)
    fig.update_xaxes(tickvals=list(range(0, 24, 3)), title_text="Hora local")
    st.plotly_chart(fig, key="tmp_blh")
    st.dataframe(pd.DataFrame(resumen), hide_index=True)
    st.caption(f"Mediana y P25–P75 de la BLH de ERA5 por hora local, solo en los meses con resolución horaria. "
               f"Quema: {QUEMA_TXT}.")

with t4:
    dp = leer("temporal_disponibilidad.csv")
    dp["Cobertura (%)"] = dp["Cobertura (%)"].map(lambda v: num(v, 1))
    st.dataframe(dp, hide_index=True, width="stretch")
