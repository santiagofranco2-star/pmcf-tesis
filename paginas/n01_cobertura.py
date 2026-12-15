# =============================================================================
# 01 · Cobertura de datos (notebook 01_cobertura_datos)
# Tabla A1 por estación y contaminante (fecha inicial y final, datos horarios,
# días válidos ≥ 16 h y cobertura), con el periodo indicativo (< 2022) y el
# validado (≥ 2022) de Bogotá separados, y matrices de cobertura anual y
# mensual (% de días válidos), con el umbral del 65 % resaltado.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.datos import diario, estaciones, horario
from utils.estilo import REDES, VARIABLES, CORTE_BOG, num
from utils.filtros import selector_estaciones

st.title("01 · Cobertura de datos")
st.caption("Inventario de las mediciones de superficie depuradas (notebook 01). "
           "Un día es válido con ≥ 16 h con dato (65 %).")

VARS_A1 = ["BC", "BB", "BCuv", "OC", "EC", "PM25"]
ORDEN_VAR = {v: i for i, v in enumerate(VARS_A1)}
e = estaciones()

with st.sidebar:
    st.header("Filtros")
    sel_est = selector_estaciones("cob", por_defecto=e["estacion"].tolist())
    sel_var = st.multiselect("Contaminantes", VARS_A1, default=VARS_A1,
                             format_func=lambda v: VARIABLES[v]["nombre"], key="cob_var")
    ventana = st.slider("Ventana de estudio", min_value=pd.Timestamp("2018-10-01").date(),
                        max_value=pd.Timestamp("2025-12-31").date(),
                        value=(pd.Timestamp("2018-10-01").date(), pd.Timestamp("2025-12-31").date()),
                        format="DD/MM/YYYY", key="cob_ventana")
    separar_bog = st.checkbox("Separar en Bogotá el periodo indicativo (< 2022)", value=True)

if not sel_est or not sel_var:
    st.info("Elija al menos una estación y un contaminante.")
    st.stop()

ini, fin = pd.Timestamp(ventana[0]), pd.Timestamp(ventana[1])
d = diario()
d = d[d["estacion"].isin(sel_est) & d["variable"].isin(sel_var) & d["fecha"].between(ini, fin)]
if d.empty:
    st.warning("No hay datos para la selección.")
    st.stop()

# ---------- Tabla A1 ----------
es_bog = (d["red"] == "BOG").to_numpy()
d = d.assign(Periodo=np.where(es_bog & separar_bog,
                              np.where(d["fecha"] < CORTE_BOG, "Indicativo", "Validado"),
                              np.where(es_bog, "Completo", "Validado")))


@st.cache_data
def horas_por_serie(ini, fin, separar):
    """Primera y última hora con dato y número de datos horarios por serie (Tabla A1, celda 11)."""
    h = horario(tuple(VARS_A1))
    h = h[h["fecha"].between(ini, fin + pd.Timedelta(hours=23))]
    bog = (h["red"] == "BOG").to_numpy()
    per = np.where(bog & separar, np.where(h["fecha"] < CORTE_BOG, "Indicativo", "Validado"),
                   np.where(bog, "Completo", "Validado"))
    return (h.assign(Periodo=per).groupby(["red", "estacion", "variable", "Periodo"])["fecha"]
             .agg(["min", "max", "size"]))


hs = horas_por_serie(ini, fin, separar_bog)
filas = []
for (red, est, var, per), g in d.groupby(["red", "estacion", "variable", "Periodo"]):
    v = g[g["valido"]]
    if v.empty or (red, est, var, per) not in hs.index:
        continue
    h0, h1, nh = hs.loc[(red, est, var, per)]
    a, b = v["fecha"].min(), v["fecha"].max()
    filas.append({"_r": list(REDES).index(red), "Matriz": REDES[red], "Estación": est,
                  "_v": ORDEN_VAR[var], "Contaminante": VARIABLES[var]["nombre"], "Periodo": per,
                  "Fecha inicial": h0.date(), "Fecha final": h1.date(), "Datos horarios": int(nh),
                  "Cobertura horaria (%)": 100 * nh / ((h1 - h0) / pd.Timedelta(hours=1) + 1),
                  "Días válidos": len(v), "Cobertura diaria (%)": 100 * len(v) / ((b - a).days + 1)})
A1 = (pd.DataFrame(filas).sort_values(["_r", "Estación", "_v", "Periodo"])
        .drop(columns=["_r", "_v"]).reset_index(drop=True))

t1, t2, t3, t4 = st.tabs(["Tabla A1", "Cobertura anual", "Cobertura mensual", "Criterios"])

with t1:
    st.caption("Fechas y cobertura horaria: primera y última hora con dato de cada serie dentro de la "
               "ventana (anexo A1, notebook 01, celda 11). Cobertura diaria: días válidos entre el primer y "
               "el último día válido (celda 8).")
    vista = A1.copy()
    for c in ["Cobertura horaria (%)", "Cobertura diaria (%)"]:
        vista[c] = vista[c].map(lambda x: num(x, 1))
    vista["Datos horarios"] = vista["Datos horarios"].map(lambda x: num(x, 0))
    st.dataframe(vista, hide_index=True, width="stretch",
                 height=min(38 * (len(vista) + 1), 700))
    st.download_button("Descargar Tabla A1 (CSV)",
                       A1.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="A1_cobertura_estaciones.csv", mime="text/csv")


# ---------- Matrices de cobertura ----------
LIMITES = [0, 25, 50, 65, 80, 90, 100]
COLORES = ["#fdd0a2", "#fdae6b", "#f16913", "#c6dbef", "#6baed6", "#2171b5"]


def escala_discreta():
    esc = []
    for i, c in enumerate(COLORES):
        esc += [[LIMITES[i] / 100, c], [LIMITES[i + 1] / 100, c]]
    return esc


def matriz(frec):
    """% de días válidos por fila (estación · contaminante) y periodo (año o mes)."""
    v = d.copy()
    v["per"] = v["fecha"].dt.to_period(frec).dt.start_time
    val = v[v["valido"]].groupby(["red", "estacion", "variable", "per"]).size()
    filas_idx = (d[["red", "estacion", "variable"]].drop_duplicates()
                 .assign(_r=lambda x: x["red"].map(list(REDES).index),
                         _v=lambda x: x["variable"].map(ORDEN_VAR))
                 .sort_values(["_r", "estacion", "_v"]))
    pers = pd.period_range(ini, fin, freq=frec).start_time
    z = np.zeros((len(filas_idx), len(pers)))
    for i, f in enumerate(filas_idx.itertuples()):
        for j, p in enumerate(pers):
            a = max(ini, p)
            b = min(fin, (p.to_period(frec) + 1).start_time - pd.Timedelta(days=1))
            n = val.get((f.red, f.estacion, f.variable, p), 0)
            z[i, j] = 100 * n / ((b - a).days + 1)
    etiquetas = [f"{f.estacion} · {VARIABLES[f.variable]['nombre']}" for f in filas_idx.itertuples()]
    return z, etiquetas, pers, filas_idx


def dibujar(z, etiquetas, x, xt, texto=True, filas_idx=None):
    zz = np.where(z > 0, z, np.nan)
    fig = go.Figure(go.Heatmap(
        z=zz, x=xt, y=etiquetas, zmin=0, zmax=100, colorscale=escala_discreta(),
        xgap=1, ygap=1, text=np.where(z > 0, np.round(z).astype(int).astype(str), ""),
        texttemplate="%{text}" if texto else None, textfont=dict(size=9),
        hovertemplate="%{y}<br>%{x}: %{z:.0f} % de días válidos<extra></extra>",
        colorbar=dict(title="Días válidos (%)", tickvals=LIMITES)))
    # Separadores entre matrices y marca del periodo indicativo de Bogotá
    reds = filas_idx["red"].tolist()
    for i in range(1, len(reds)):
        if reds[i] != reds[i - 1]:
            fig.add_hline(y=i - 0.5, line=dict(color="black", width=2))
    if separar_bog and "BOG" in reds:
        filas_bog = [i for i, r in enumerate(reds) if r == "BOG"]
        cols_ind = [j for j, p in enumerate(x) if p < CORTE_BOG]
        if cols_ind:
            fig.add_shape(type="rect", x0=-0.5, x1=max(cols_ind) + 0.5,
                          y0=min(filas_bog) - 0.5, y1=max(filas_bog) + 0.5, xref="x", yref="y",
                          line=dict(color="#444", width=1.5, dash="dot"),
                          fillcolor="rgba(120,120,120,0.12)")
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=11))
    fig.update_xaxes(side="top", type="category")
    fig.update_layout(height=max(420, 20 * len(etiquetas) + 140), template="plotly_white",
                      margin=dict(l=10, r=10, t=60, b=10), font=dict(family="Arial"),
                      separators=",.")
    return fig


with t2:
    z, et, pers, fi = matriz("Y")
    fig = dibujar(z, et, pers, [str(p.year) for p in pers], filas_idx=fi)
    st.plotly_chart(fig, key="cob_anual")
    st.caption("Tonos naranjas: < 65 % de días válidos; azules: ≥ 65 %. Celdas en blanco: sin datos. "
               "El recuadro punteado marca el periodo indicativo de Bogotá (< 2022).")

with t3:
    z, et, pers, fi = matriz("M")
    fig = dibujar(z, et, pers, [p.strftime("%m/%Y") for p in pers], texto=False, filas_idx=fi)
    fig.update_xaxes(tickangle=-90, tickfont=dict(size=9))
    st.plotly_chart(fig, key="cob_mensual")
    st.caption("Pase el cursor por cada celda para ver el porcentaje de días válidos del mes.")

with t4:
    st.markdown("""
- **Base:** `series_horarias_PMCF.parquet`, generada por el notebook 01 con las series depuradas.
- **Depuración:** se descartan valores negativos y %BB fuera de 0–100 %. Los máximos de PM2.5 > 200 µg/m³ se revisan, pero no se eliminan.
- **Aetalómetros del Valle de Aburrá:** datos por minuto (ng/m³) promediados a escala horaria con ≥ 39 de 60 minutos (65 %) y convertidos a µg/m³. BC = 880 nm (BC6), BCuv = 370 nm (BC1), %BB = BC_bio / BC · 100.
- **OC y EC (TCA, cada 20 min):** se descartan ceros y registros > 100 µg/m³; el promedio horario exige ≥ 2 de 3 registros.
- **PM2.5 de 2025 en CEN-TRAF e ITA-CJUS:** se completa con el archivo crudo de SIATA.
- **Celsia:** BCuv = canal BC1 (370 nm) del equipo de la CVC; su PM2.5 de referencia es Acopi.
- **Día válido:** ≥ 16 h con dato. **Bogotá:** el periodo antes de 2022 es indicativo; el de 2022 en adelante, validado.
""")
