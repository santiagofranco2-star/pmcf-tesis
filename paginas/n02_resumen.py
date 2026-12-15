# =============================================================================
# 02 · Resumen de concentraciones (notebook 02_resumen_concentraciones)
# A partir de los promedios diarios válidos (≥ 16 h): días, mediana (P25–P75),
# media ± DE, mínimo y máximo diario por estación y contaminante. Por defecto,
# Bogotá solo en el periodo validado (≥ 2022) y el PM2.5 recortado al periodo
# con BC de cada estación (Acopi con el de Celsia), como en el documento.
# =============================================================================
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.datos import diario, filtrar, colores_estacion, estaciones
from utils.estilo import REDES, VARIABLES, COLOR_RED, num, aplicar_estilo, etiqueta
from utils.filtros import selector_estaciones

st.title("02 · Resumen de concentraciones")
st.caption("Estadísticos de los promedios diarios válidos (≥ 16 h con dato).")

VARS = ["PM25", "BC", "BCuv", "BB", "BC_bio", "BC_comb", "OC", "EC"]
ORDEN_VAR = {v: i for i, v in enumerate(VARS)}

with st.sidebar:
    st.header("Filtros")
    sel_est = selector_estaciones("res", por_defecto=estaciones()["estacion"].tolist())
    sel_var = st.multiselect("Contaminantes", VARS, default=["PM25", "BC", "BCuv", "BB"],
                             format_func=lambda v: VARIABLES[v]["nombre"], key="res_var")
    st.subheader("Criterios del documento")
    validado = st.checkbox("Bogotá solo en el periodo validado (≥ 2022)", value=True, key="res_val")
    recorte = st.checkbox("PM2.5 en el periodo con BC de cada estación", value=True, key="res_rec")

if not sel_est or not sel_var:
    st.info("Elija al menos una estación y un contaminante.")
    st.stop()

d = diario()
d = d[d["valido"] & d["estacion"].isin(sel_est) & d["variable"].isin(sel_var)]
d = filtrar(d, solo_validado=validado, recortar_pm=recorte)
if d.empty:
    st.warning("No hay días válidos para la selección.")
    st.stop()

filas = []
for (red, est, var), g in d.groupby(["red", "estacion", "variable"]):
    x = g["valor"]
    dec = VARIABLES[var]["dec"] if var != "PM25" else 1
    filas.append({"_r": list(REDES).index(red), "_v": ORDEN_VAR[var],
                  "Matriz": REDES[red], "Estación": est, "Variable": VARIABLES[var]["nombre"],
                  "Unidad": VARIABLES[var]["unidad"],
                  "Inicio": g["fecha"].min().strftime("%Y-%m"), "Fin": g["fecha"].max().strftime("%Y-%m"),
                  "Días": len(x), "Mediana": x.median(), "P25": x.quantile(0.25), "P75": x.quantile(0.75),
                  "Media": x.mean(), "DE": x.std(), "Mín": x.min(), "Máx": x.max(), "_dec": min(dec, 1)})
res = pd.DataFrame(filas).sort_values(["_r", "Estación", "_v"]).reset_index(drop=True)

t1, t2, t3 = st.tabs(["Tabla de estadísticos", "Distribución diaria", "Media, mínimo y máximo"])

with t1:
    pres = pd.DataFrame({
        "Matriz": res["Matriz"], "Estación": res["Estación"], "Variable": res["Variable"],
        "Unidad": res["Unidad"], "Inicio": res["Inicio"], "Fin": res["Fin"], "Días": res["Días"],
        "Mediana (P25–P75)": [f"{num(m)} ({num(a)}–{num(b)})"
                              for m, a, b in zip(res["Mediana"], res["P25"], res["P75"])],
        "Media ± DE": [f"{num(m)} ± {num(s)}" for m, s in zip(res["Media"], res["DE"])],
        "Máx. diario": res["Máx"].map(num)})
    st.dataframe(pres, hide_index=True, width="stretch", height=min(38 * (len(pres) + 1), 700))
    st.download_button("Descargar tabla numérica (CSV)",
                       res.drop(columns=["_r", "_v", "_dec"])
                          .to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="R_resumen_concentraciones.csv", mime="text/csv")

with t2:
    var = st.selectbox("Variable", sel_var, format_func=lambda v: VARIABLES[v]["nombre"], key="res_box")
    dv = d[d["variable"] == var]
    col = colores_estacion()
    fig = go.Figure()
    orden = res.loc[res["Variable"] == VARIABLES[var]["nombre"], "Estación"].tolist()
    for est in orden:
        g = dv[dv["estacion"] == est]
        fig.add_trace(go.Box(y=g["valor"], name=est, boxmean=True, marker_color=col[est],
                             line_width=1.2, marker_size=2, boxpoints="outliers"))
    aplicar_estilo(fig, titulo_y=etiqueta(var), alto=480, leyenda=False, hover="closest")
    st.plotly_chart(fig, key="res_box_fig")
    st.caption("Cajas: P25–P75 y mediana; línea discontinua: media; bigotes: 1,5 × RIC.")

with t3:
    st.caption("Formato de la tabla del documento (notebook 02, celda 2): media, mínimo y máximo "
               "de los promedios diarios.")
    piv = res.pivot_table(index=["Matriz", "Estación"], columns="Variable",
                          values=["Media", "Mín", "Máx"], sort=False)
    piv = piv.swaplevel(0, 1, axis=1)
    orden_v = [VARIABLES[v]["nombre"] for v in VARS if VARIABLES[v]["nombre"] in piv.columns.levels[0]]
    piv = piv.reindex(columns=pd.MultiIndex.from_product([orden_v, ["Media", "Mín", "Máx"]]))
    piv = piv.apply(lambda c: c.map(lambda x: num(x, 1)))
    piv.columns = [f"{a} · {b}" for a, b in piv.columns]
    st.dataframe(piv.reset_index(), hide_index=True, width="stretch")
