# =============================================================================
# 05 · Escala urbana (notebook 05_escala_urbana)
# Para las estaciones elegidas (por defecto, las del cuerpo del documento):
#   · Variación histórica: promedios mensuales (≥ 65 % de días válidos).
#   · Ciclos anual y semanal: mediana y P25–P75 de los promedios diarios.
#   · Ciclo diario: mediana y P25–P75 de los datos horarios por hora local.
#   · OC/EC en CEN-TRAF e ITA-CJUS (pareado, EC > 0,1 µg/m³).
#   · ΔC = BCuv (370 nm) − BC (880 nm) y su relación con el %BB.
# Bogotá desde 2022, PM2.5 en el periodo con BC (Celsia → Acopi) y sin el
# confinamiento (2020-03-25 a 2020-08-31), todo como opción. Temporada de
# quema: febrero–marzo.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import spearmanr

from utils.datos import (diario, horario, filtrar, a_mensual, completar_meses,
                         colores_estacion, estaciones, serie_pm_de)
from utils.estilo import (VARIABLES, MESES, DIAS, QUEMA, QUEMA_TXT, num, rho_txt,
                          aplicar_estilo, ejes_fecha, etiqueta, rgba, sombrear_meses)
from utils.filtros import selector_estaciones

st.title("05 · Escala urbana")
st.caption("Series y ciclos de la PMCF en las estaciones de superficie (notebook 05).")

VARS = ["PM25", "BC", "BCuv", "BB", "BC_bio", "BC_comb", "OC", "EC"]
e = estaciones()
col = colores_estacion()

with st.sidebar:
    st.header("Filtros")
    sel = selector_estaciones("urb", por_defecto=e.loc[e["pmcf"], "estacion"].tolist())
    var = st.selectbox("Variable", VARS, index=1, format_func=lambda v: VARIABLES[v]["nombre"], key="urb_var")
    st.subheader("Criterios del documento")
    validado = st.checkbox("Bogotá solo en el periodo validado (≥ 2022)", value=True, key="urb_val")
    recorte = st.checkbox("PM2.5 en el periodo con BC", value=True, key="urb_rec")
    sin_conf = st.checkbox("Excluir el confinamiento en los ciclos", value=True, key="urb_conf")
    st.caption(f"Temporada de quema: {QUEMA_TXT}.")
    estad = st.radio("Estadístico de los ciclos", ["Mediana y P25–P75", "Media"], key="urb_estad")

if not sel:
    st.info("Elija al menos una estación.")
    st.stop()


def fuente(est, v):
    return serie_pm_de(est) if v == "PM25" else est


def preparar(df, v, conf):
    """Selecciona la variable para las estaciones elegidas (Celsia → Acopi en PM2.5),
    aplica los criterios y devuelve la tabla con el nombre de la estación elegida."""
    mapa = {}
    for s in sel:
        f = fuente(s, v)
        if f not in mapa:
            mapa[f] = s
    if v == "PM25" and "Acopi" in sel:
        mapa["Acopi"] = "Acopi"
    t = df[(df["variable"] == v) & df["estacion"].isin(mapa)]
    t = filtrar(t, solo_validado=validado, recortar_pm=recorte, sin_confinamiento=conf)
    return t.assign(estacion=t["estacion"].map(mapa))


dd = diario()
dd = dd[dd["valido"]]


def banda(fig, x, p25, p75, color, nombre):
    fig.add_trace(go.Scatter(x=list(x) + list(x)[::-1], y=list(p75) + list(p25)[::-1], fill="toself",
                             fillcolor=rgba(color, 0.15), line=dict(width=0), hoverinfo="skip",
                             showlegend=False, legendgroup=nombre))


def ciclo(t, clave, xs, etiquetas, titulo_x, dash=None, sufijo="", fig=None):
    fig = fig or go.Figure()
    for est in sel:
        s = t[t["estacion"] == est]
        if s.empty:
            continue
        g = s.groupby(clave)["valor"]
        if estad == "Media":
            c = pd.DataFrame({"m": g.mean(), "n": g.size()}).reindex(xs)
        else:
            c = pd.DataFrame({"m": g.median(), "p25": g.quantile(0.25), "p75": g.quantile(0.75),
                              "n": g.size()}).reindex(xs)
            b = c.dropna()
            banda(fig, [etiquetas[xs.index(i)] for i in b.index], b["p25"], b["p75"], col[est], est + sufijo)
        fig.add_trace(go.Scatter(x=etiquetas, y=c["m"], name=est + sufijo, legendgroup=est + sufijo,
                                 mode="lines+markers", line=dict(color=col[est], width=2, dash=dash),
                                 marker=dict(size=5), customdata=c["n"].fillna(0),
                                 hovertemplate="%{fullData.name}: %{y:.2f} (n = %{customdata:.0f})<extra></extra>"))
    aplicar_estilo(fig, titulo_y=etiqueta(var), titulo_x=titulo_x, alto=440)
    return fig


t1, t2, t3, t4, t5, t6 = st.tabs(["Variación histórica", "Ciclo anual", "Ciclo semanal",
                                  "Ciclo diario", "OC y EC", "ΔC (BCuv − BC)"])

# ---------- Variación histórica ----------
with t1:
    c1, c2 = st.columns(2)
    res = c1.radio("Resolución", ["Mensual (≥ 65 % de días)", "Diaria"], horizontal=True, key="urb_res")
    somb = c2.checkbox(f"Sombrear la temporada de quema ({QUEMA_TXT})", value=True)
    t = preparar(dd, var, conf=False)
    if t.empty:
        st.warning("Sin datos para la variable y las estaciones elegidas.")
    else:
        if res.startswith("Mensual"):
            m = a_mensual(t)
            m = completar_meses(m[m["valido"]][["estacion", "variable", "fecha", "valor", "n_dias"]])
            serie, xcol, extra = m, "fecha", "n_dias"
        else:
            serie, xcol, extra = t, "fecha", "n_horas"
        fig = go.Figure()
        for est in sel:
            s = serie[serie["estacion"] == est].sort_values("fecha")
            if s.empty:
                continue
            if res == "Diaria":
                s = s.set_index("fecha").reindex(pd.date_range(s["fecha"].min(), s["fecha"].max(),
                                                                freq="D")).rename_axis("fecha").reset_index()
            fig.add_trace(go.Scatter(x=s["fecha"], y=s["valor"], name=est, connectgaps=False,
                                     mode="lines+markers" if res.startswith("Mensual") else "lines",
                                     line=dict(color=col[est], width=1.6 if res.startswith("Mensual") else 0.9),
                                     marker=dict(size=4)))
        aplicar_estilo(fig, titulo_y=etiqueta(var), alto=460)
        ejes_fecha(fig)
        if somb:
            sombrear_meses(fig, t["fecha"].min(), t["fecha"].max(), QUEMA)
        st.plotly_chart(fig, key="urb_hist")
        st.caption("Líneas cortadas en los meses (o días) sin dato válido. "
                   + ("Celsia usa el PM2.5 de Acopi. " if var == "PM25" and "Celsia" in sel else ""))

# ---------- Ciclos anual y semanal ----------
with t2:
    t = preparar(dd, var, conf=sin_conf)
    t = t.assign(mes=t["fecha"].dt.month)
    st.plotly_chart(ciclo(t, "mes", list(range(1, 13)), MESES, "Mes"), key="urb_anual")
    st.caption("Promedios diarios válidos agrupados por mes calendario (todos los años).")

with t3:
    t = preparar(dd, var, conf=sin_conf)
    t = t.assign(dia=t["fecha"].dt.dayofweek)
    st.plotly_chart(ciclo(t, "dia", list(range(7)), DIAS, "Día de la semana"), key="urb_sem")
    st.caption("Promedios diarios válidos agrupados por día de la semana.")

# ---------- Ciclo diario ----------
with t4:
    modo = st.radio("Temporada", ["Todo el año", "Quema", "Resto del año", "Comparar"],
                    horizontal=True, key="urb_tdia")
    h = horario(tuple([var]), tuple(sorted({fuente(x, var) for x in sel})))
    t = preparar(h, var, conf=sin_conf)
    t = t.assign(hora=t["fecha"].dt.hour)
    q = t["fecha"].dt.month.isin(QUEMA)
    xs = list(range(24))
    if modo == "Comparar":
        fig = ciclo(t[q], "hora", xs, xs, "Hora local", sufijo=" · quema")
        fig = ciclo(t[~q], "hora", xs, xs, "Hora local", dash="dash", sufijo=" · resto", fig=fig)
    else:
        sub = {"Todo el año": t, "Quema": t[q], "Resto del año": t[~q]}[modo]
        fig = ciclo(sub, "hora", xs, xs, "Hora local")
    fig.update_xaxes(tickmode="array", tickvals=list(range(0, 24, 3)))
    st.plotly_chart(fig, key="urb_diario")
    st.caption(f"Datos horarios en hora local (UTC−5). Temporada de quema: {QUEMA_TXT}.")

# ---------- OC y EC ----------
with t5:
    st.caption("TCA de CEN-TRAF e ITA-CJUS. OC/EC pareado a escala horaria con EC > 0,1 µg/m³; "
               "promedio diario con ≥ 16 h pareadas.")
    h = horario(("OC", "EC", "BB"))
    h = filtrar(h, solo_validado=True, recortar_pm=False, sin_confinamiento=sin_conf)
    w = h[h["variable"].isin(["OC", "EC"])].pivot_table(index=["estacion", "fecha"], columns="variable",
                                                        values="valor").dropna()
    w = w[w["EC"] > 0.1].reset_index()
    if w.empty:
        st.warning("Sin datos de OC y EC.")
    else:
        w["ratio"] = w["OC"] / w["EC"]
        w["dia"] = w["fecha"].dt.floor("D")
        dia = w.groupby(["estacion", "dia"]).agg(OC=("OC", "mean"), EC=("EC", "mean"),
                                                 ratio=("ratio", "mean"), n=("OC", "size")).reset_index()
        dia = dia[dia["n"] >= 16]
        dia["Temporada"] = np.where(dia["dia"].dt.month.isin(QUEMA), "Quema", "Resto del año")
        bb = (h[h["variable"] == "BB"].assign(dia=lambda x: x["fecha"].dt.floor("D"))
              .groupby(["estacion", "dia"])["valor"].agg(["mean", "size"]))
        bb = bb[bb["size"] >= 16]["mean"].rename("BB")
        dia = dia.join(bb, on=["estacion", "dia"])
        ests = sorted(dia["estacion"].unique())
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            for est in ests:
                s = dia[dia["estacion"] == est]
                g = s.groupby(s["dia"].dt.month)["ratio"]
                c = pd.DataFrame({"m": g.median(), "p25": g.quantile(.25), "p75": g.quantile(.75)}).reindex(range(1, 13))
                banda(fig, MESES, c["p25"], c["p75"], col[est], est)
                fig.add_trace(go.Scatter(x=MESES, y=c["m"], name=est, mode="lines+markers", legendgroup=est,
                                         line=dict(color=col[est], width=2)))
            aplicar_estilo(fig, titulo_y="OC/EC", titulo_x="Mes", alto=380)
            st.markdown("**Ciclo anual de OC/EC** (mediana y P25–P75)")
            st.plotly_chart(fig, key="urb_ocec_anual")
        with c2:
            fig = go.Figure()
            for est in ests:
                s = w[w["estacion"] == est]
                g = s.groupby(s["fecha"].dt.hour)["ratio"]
                c = pd.DataFrame({"m": g.median(), "p25": g.quantile(.25), "p75": g.quantile(.75)}).reindex(range(24))
                banda(fig, list(range(24)), c["p25"], c["p75"], col[est], est)
                fig.add_trace(go.Scatter(x=list(range(24)), y=c["m"], name=est, mode="lines+markers",
                                         legendgroup=est, line=dict(color=col[est], width=2)))
            aplicar_estilo(fig, titulo_y="OC/EC", titulo_x="Hora local", alto=380)
            st.markdown("**Ciclo diario de OC/EC** (mediana y P25–P75)")
            st.plotly_chart(fig, key="urb_ocec_dia")

        est_sc = st.radio("Dispersión OC vs EC diarios", ests, horizontal=True, key="urb_ocec_est")
        s = dia[dia["estacion"] == est_sc]
        fig = go.Figure()
        for tmp, color in [("Quema", "#ff7f0e"), ("Resto del año", "#1f77b4")]:
            ss = s[s["Temporada"] == tmp]
            fig.add_trace(go.Scatter(x=ss["EC"], y=ss["OC"], mode="markers", name=f"{tmp} (n = {len(ss)})",
                                     marker=dict(color=color, size=5, opacity=0.6)))
        aplicar_estilo(fig, titulo_x="EC (µg/m³)", titulo_y="OC (µg/m³)", alto=420, hover="closest")
        st.plotly_chart(fig, key="urb_ocec_sc")

        filas = []
        for est in ests:
            s = dia[dia["estacion"] == est]
            for tmp, ss in [("Quema", s[s["Temporada"] == "Quema"]),
                            ("Resto del año", s[s["Temporada"] != "Quema"]), ("Total", s)]:
                x = ss.dropna(subset=["BB"])
                r, p = spearmanr(x["ratio"], x["BB"]) if len(x) >= 30 else (np.nan, np.nan)
                filas.append({"Estación": est, "Periodo": tmp, "Días": len(ss),
                              "OC (µg/m³)": num(ss["OC"].mean(), 2), "EC (µg/m³)": num(ss["EC"].mean(), 2),
                              "OC/EC medio": num(ss["ratio"].mean(), 2),
                              "OC/EC mediano": num(ss["ratio"].median(), 2),
                              "ρ (OC/EC, %BB)": rho_txt(r, p)})
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")

# ---------- ΔC ----------
with t6:
    st.caption("ΔC = BCuv (370 nm) − BC (880 nm), pareado a escala horaria y promediado por día "
               "(≥ 16 h). Bogotá desde 2022.")
    h = horario(("BC", "BCuv", "BB"), tuple(sel))
    h = filtrar(h, solo_validado=True, recortar_pm=False, sin_confinamiento=sin_conf)
    h = h[h["estacion"].isin(sel)]
    w = h.pivot_table(index=["estacion", "fecha"], columns="variable", values="valor")
    if not {"BC", "BCuv"} <= set(w.columns):
        st.warning("Las estaciones elegidas no tienen BC y BCuv.")
    else:
        w = w.dropna(subset=["BC", "BCuv"]).reset_index()
        if "BB" not in w.columns:
            w["BB"] = np.nan
        w["dC"] = w["BCuv"] - w["BC"]
        w["dia"] = w["fecha"].dt.floor("D")
        dia = w.groupby(["estacion", "dia"]).agg(dC=("dC", "mean"), n=("dC", "size"),
                                                 BB=("BB", "mean")).reset_index()
        dia = dia[dia["n"] >= 16]
        dia["quema"] = dia["dia"].dt.month.isin(QUEMA)
        filas = []
        for est in [x for x in sel if x in set(dia["estacion"])]:
            s = dia[dia["estacion"] == est]
            x = s.dropna(subset=["BB"])
            r, p = spearmanr(x["dC"], x["BB"]) if len(x) >= 30 else (np.nan, np.nan)
            filas.append({"Estación": est, "Días": len(s),
                          "ΔC quema (µg/m³)": num(s.loc[s["quema"], "dC"].median(), 3),
                          "ΔC resto (µg/m³)": num(s.loc[~s["quema"], "dC"].median(), 3),
                          "ΔC total (µg/m³)": num(s["dC"].median(), 3),
                          "Días quema": int(s["quema"].sum()), "Días resto": int((~s["quema"]).sum()),
                          "ρ (ΔC, %BB)": rho_txt(r, p)})
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
        fig = go.Figure()
        for est in [x for x in sel if x in set(dia["estacion"])]:
            s = dia[dia["estacion"] == est]
            g = s.groupby(s["dia"].dt.month)["dC"]
            c = pd.DataFrame({"m": g.median(), "p25": g.quantile(.25), "p75": g.quantile(.75)}).reindex(range(1, 13))
            banda(fig, MESES, c["p25"], c["p75"], col[est], est)
            fig.add_trace(go.Scatter(x=MESES, y=c["m"], name=est, mode="lines+markers", legendgroup=est,
                                     line=dict(color=col[est], width=2)))
        aplicar_estilo(fig, titulo_y="ΔC (µg/m³)", titulo_x="Mes", alto=420)
        fig.add_hline(y=0, line=dict(color="gray", width=0.8, dash="dot"))
        st.plotly_chart(fig, key="urb_dc")
        st.caption("Mediana y P25–P75 del ΔC diario por mes; la tabla muestra la mediana por temporada.")
