# =============================================================================
# 06 · Escala regional (notebook 06_escala_regional)
#   · Meses seleccionados para las retrotrayectorias (máxima influencia y
#     contraste) en la serie mensual del %BB de los receptores.
#   · Focos de calor VIIRS por cuenca: ciclo anual, años destacados y resumen.
#   · Densidad de focos por mes, por temporada de un año y por temporada
#     acumulada 2020–2025 (celdas de 0,25°).
#   · Retrotrayectorias HYSPLIT (120 h) por mes del periodo 2020–2025.
#   · CWT del %BB (malla de 1°, celdas con < 10 trayectorias enmascaradas,
#     escala 0–20 %) por mes del año o por mes simulado.
#   · Perfiles verticales.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.datos import leer, diario, filtrar, a_mensual, completar_meses, estaciones
from plotly.subplots import make_subplots

from utils.estilo import MESES, num, aplicar_estilo, ejes_fecha, rgba
from utils.mapas import fronteras, malla, puntos, encuadre
from utils.temporal import mapa_temporal

st.title("06 · Escala regional")
st.caption("Quemas de biomasa regionales y transporte hacia los receptores (notebook 06).")

COLOR_CUENCA = {"Magdalena": "#1f77b4", "Orinoco": "#ff7f0e", "Norte de la Amazonia": "#2ca02c"}
e = estaciones()
REC = e[e["estacion"].isin(["CEN-TRAF", "Fontibón", "Celsia"])]
DOM = dict(lon=(-85, -55), lat=(-10, 18))

t1, t2, t3, t5, t4, t6 = st.tabs(["Meses seleccionados", "Focos por cuenca", "Densidad de focos",
                                  "Retrotrayectorias", "CWT del %BB", "Perfiles verticales"])

# ---------- Meses seleccionados ----------
with t1:
    ms = leer("regional_meses_seleccionados.csv")
    vista = ms.copy()
    for c in ["%BB", "BC_bio (µg/m³)", "BC (µg/m³)", "Percentil del %BB"]:
        vista[c] = vista[c].map(lambda x: num(x, 1 if c != "BC_bio (µg/m³)" else 2))
    st.dataframe(vista, hide_index=True, width="stretch")
    d = diario()
    d = d[d["valido"] & d["estacion"].isin(REC["estacion"]) & (d["variable"] == "BB")]
    d = filtrar(d, solo_validado=True, recortar_pm=False)
    m = a_mensual(d)
    m = completar_meses(m[m["valido"]][["estacion", "variable", "fecha", "valor"]])
    fig = go.Figure()
    colores = {"CEN-TRAF": "#1f77b4", "Fontibón": "#d62728", "Celsia": "#2ca02c"}
    for est in REC["estacion"]:
        s = m[m["estacion"] == est]
        fig.add_trace(go.Scatter(x=s["fecha"], y=s["valor"], name=est, mode="lines+markers",
                                 line=dict(color=colores[est], width=1.5), marker=dict(size=4)))
        sel = ms[ms["Receptor"].replace({"Fontibon": "Fontibón"}) == est]
        for r in sel.itertuples():
            f = pd.Timestamp(r.Mes + "-01")
            v = s.loc[s["fecha"] == f, "valor"]
            if len(v):
                fig.add_trace(go.Scatter(x=[f], y=v, mode="markers", showlegend=False,
                                         marker=dict(size=13, symbol="star",
                                                     color="#ff7f0e" if "Máx" in r.Tipo else "#1f77b4",
                                                     line=dict(color="black", width=1)),
                                         hovertext=f"{est} · {r.Mes} · {r.Tipo}", hoverinfo="text"))
    aplicar_estilo(fig, titulo_y="%BB mensual (%)", alto=420)
    ejes_fecha(fig)
    st.plotly_chart(fig, key="reg_meses")
    st.caption("Promedios mensuales del %BB (≥ 65 % de días válidos; Bogotá desde 2022). "
               "Estrellas: naranja = máxima influencia de la quema; azul = mes de contraste.")

# ---------- Focos por cuenca ----------
with t2:
    fm = leer("focos_mensuales.parquet")
    fm["anio"], fm["m"] = fm["mes"].dt.year, fm["mes"].dt.month
    anios = sorted(fm["anio"].unique())
    destacados = st.multiselect("Años destacados", anios, default=[2020, 2024], key="reg_anios")
    cols = st.columns(3)
    for c, (cu, g) in zip(cols, fm.groupby("cuenca", sort=False)):
        est_m = g.groupby("m")["focos"].agg(["mean", "std"]).reindex(range(1, 13))
        fig = go.Figure(go.Bar(x=MESES, y=est_m["mean"], name="Media 2020–2025",
                               marker_color=rgba(COLOR_CUENCA[cu], 0.45),
                               error_y=dict(type="data", array=est_m["std"], color="#555", thickness=1)))
        for a, dash in zip(destacados, ["solid", "dash", "dot", "dashdot"]):
            s = g[g["anio"] == a].set_index("m")["focos"].reindex(range(1, 13))
            fig.add_trace(go.Scatter(x=MESES, y=s, name=str(a), mode="lines+markers",
                                     line=dict(color="black", dash=dash, width=1.4), marker=dict(size=4)))
        aplicar_estilo(fig, titulo_y="Focos por mes" if c is cols[0] else None, alto=400)
        fig.update_yaxes(tickformat=",d")
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.18, x=0))
        c.markdown(f"**{cu}**")
        c.plotly_chart(fig, key=f"reg_focos_{cu}")
    st.caption("Barras: media mensual 2020–2025 ± desviación estándar entre años (2025: enero–agosto). "
               "VIIRS NOAA-20, incendios de vegetación de confianza alta y nominal.")
    an = (fm.assign(f_frp=fm["focos"] * fm["frp"].fillna(0),
                    dic_abr=np.where(fm["m"].isin([12, 1, 2, 3, 4]), fm["focos"], 0))
            .groupby(["cuenca", "anio"])
            .agg(Focos=("focos", "sum"), f_frp=("f_frp", "sum"), dic_abr=("dic_abr", "sum")).reset_index())
    an["FRP media (MW)"] = an["f_frp"] / an["Focos"]
    an["% dic–abr"] = 100 * an["dic_abr"] / an["Focos"]
    vista = an[["cuenca", "anio", "Focos", "FRP media (MW)", "% dic–abr"]].rename(
        columns={"cuenca": "Cuenca", "anio": "Año"})
    vista["Focos"] = vista["Focos"].map(lambda x: num(x, 0))
    vista["FRP media (MW)"] = vista["FRP media (MW)"].map(lambda x: num(x, 1))
    vista["% dic–abr"] = vista["% dic–abr"].map(lambda x: num(x, 1))
    st.dataframe(vista, hide_index=True, width="stretch")

# ---------- Densidad de focos ----------
with t3:
    mapa_temporal("reg_focos", fuentes=["FIRMS (VIIRS)"], dominio=DOM, receptores=REC, cuencas=True)
    st.caption("Focos VIIRS (NOAA-20) de vegetación con confianza alta y nominal, en celdas de 0,25°. "
               "Línea discontinua azul: cuencas del Magdalena, Orinoco y norte de la Amazonia.")

# ---------- CWT ----------
cwt = leer("cwt.parquet")
cwt_cal = leer("cwt_mes_del_anio.parquet")
combos = cwt[["receptor", "mes"]].drop_duplicates().sort_values(["receptor", "mes"])
with t4:
    c1, c2, c3, c4 = st.columns(4)
    rec = c1.selectbox("Receptor", sorted(combos["receptor"].unique()), key="reg_cwt_rec")
    vista_cwt = c2.radio("Vista", ["Mes del año (escala común)", "Mes simulado"], key="reg_cwt_vista")
    nivel = c3.radio("Nivel de llegada", [500, 1500], format_func=lambda n: f"{num(n, 0)} m",
                     horizontal=True, key="reg_cwt_niv")
    capa = c4.radio("Capa", ["CWT del %BB", "Tiempo de residencia"], key="reg_cwt_capa")

    def traza_cwt(s_, mostrar):
        if capa.startswith("CWT"):
            s_ = s_[s_["valida"]]
            x, y, z = malla(s_, "cwt") if len(s_) else ([], [], [[]])
            return go.Heatmap(x=x, y=y, z=z, zmin=0, zmax=20, colorscale="YlOrRd", showscale=mostrar,
                              colorbar=dict(title="CWT del %BB (%)"),
                              hovertemplate="%{y:.1f}°, %{x:.1f}°: %{z:.1f} %<extra></extra>")
        s_ = s_.assign(lr=np.log10(s_["residencia_pct"]))
        x, y, z = malla(s_, "lr") if len(s_) else ([], [], [[]])
        ticks = [-2, -1, 0, 1]
        return go.Heatmap(x=x, y=y, z=z, zmin=-2.5, zmax=1, colorscale="Blues", showscale=mostrar,
                          colorbar=dict(title="Residencia (%)", tickvals=ticks,
                                        ticktext=[num(10 ** t, 2 if t < 0 else 0) for t in ticks]),
                          hovertemplate="%{y:.1f}°, %{x:.1f}°: %{z:.2f} (log10 %)<extra></extra>")

    if vista_cwt.startswith("Mes del año"):
        sc = cwt_cal[(cwt_cal["receptor"] == rec) & (cwt_cal["nivel_m"] == nivel)]
        titulos = []
        for m_ in range(1, 13):
            a_ = sc.loc[sc["mes_cal"] == m_, "anios"]
            titulos.append(f"{MESES[m_ - 1]} ({a_.iloc[0]})" if len(a_) else f"{MESES[m_ - 1]} · sin simulación")
        fig = make_subplots(rows=3, cols=4, subplot_titles=titulos, horizontal_spacing=0.01,
                            vertical_spacing=0.05)
        primero = True
        for m_ in range(1, 13):
            r, c = (m_ - 1) // 4 + 1, (m_ - 1) % 4 + 1
            s_ = sc[sc["mes_cal"] == m_]
            if len(s_):
                fig.add_trace(traza_cwt(s_, primero), row=r, col=c)
                primero = False
            fronteras(fig, row=r, col=c, cuencas=True)
            puntos(fig, REC[REC["estacion"] == rec], row=r, col=c, nombre=False)
            k = m_
            fig.update_xaxes(range=list(DOM["lon"]), visible=False, constrain="domain", row=r, col=c)
            fig.update_yaxes(range=list(DOM["lat"]), visible=False, constrain="domain",
                             scaleanchor=f"x{k if k > 1 else ''}", row=r, col=c)
        fig.update_layout(height=900, template="plotly_white", separators=",.", font=dict(family="Arial"),
                          margin=dict(l=5, r=5, t=40, b=5))
        st.plotly_chart(fig, key="reg_cwt_cal")
        st.caption("CWT por mes calendario uniendo las retrotrayectorias de todos los años simulados de ese mes "
                   "(entre paréntesis). Escala común 0–20 %. Los meses sin simulación quedan vacíos: al agregar "
                   "trayectorias en PMCF_analisis\\trayectorias y volver a correr la celda 8 del notebook de "
                   "preparación, se completan.")
    else:
        mes = st.selectbox("Mes", combos.loc[combos["receptor"] == rec, "mes"].tolist(), key="reg_cwt_mes")
        ver_focos = st.checkbox("Mostrar los focos de calor del mes", value=True, key="reg_cwt_focos")
        s_ = cwt[(cwt["receptor"] == rec) & (cwt["mes"] == mes) & (cwt["nivel_m"] == nivel)]
        fig = go.Figure(traza_cwt(s_, True))
        if ver_focos:
            fz = leer("focos_malla.parquet")
            f = fz[fz["mes"] == pd.Timestamp(mes + "-01")]
            fig.add_trace(go.Scatter(x=f["lon"], y=f["lat"], mode="markers", name="Focos (celda de 0,25°)",
                                     marker=dict(size=np.clip(np.sqrt(f["focos"]) / 2, 1.5, 7), color="black",
                                                 opacity=0.35, line=dict(width=0)), hoverinfo="skip"))
        fronteras(fig, cuencas=True)
        puntos(fig, REC[REC["estacion"] == rec])
        encuadre(fig, DOM["lon"], DOM["lat"], alto=640)
        st.plotly_chart(fig, key="reg_cwt")
        rs = leer("tray_resumen.csv")
        rs = rs[(rs["Receptor"] == rec) & (rs["Mes"] == mes) & (rs["Nivel (m)"] == nivel)]
        if len(rs):
            r = rs.iloc[0]
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Trayectorias", num(r["Trayectorias"], 0))
            m2.metric("%BB medio a la llegada", num(r["%BB medio a la llegada"], 1) + " %")
            for mc, cu in zip([m3, m4, m5], ["Magdalena", "Orinoco", "Norte de la Amazonia"]):
                mc.metric(f"Residencia sobre {cu}", num(r.get(cu, np.nan), 1) + " %")
    st.caption("CWT_ij = Σ(C·τ)/Στ con C = %BB horario en el receptor a la hora de llegada (hora local); "
               "retrotrayectorias de 120 h; celdas de 1° con < 10 trayectorias distintas enmascaradas.")

# ---------- Retrotrayectorias ----------
with t5:
    tm = leer("tray_muestra.parquet")
    disp_t = tm[["receptor", "mes"]].drop_duplicates()
    c1, c2 = st.columns([1, 2])
    rec_t = c1.selectbox("Receptor", sorted(tm["receptor"].unique()), key="reg_tr_rec")
    nivel_t = c1.radio("Nivel de llegada", [500, 1500], format_func=lambda n: f"{num(n, 0)} m",
                       horizontal=True, key="reg_tr_niv")
    color_bb = c1.checkbox("Colorear por el %BB a la llegada", value=False, key="reg_tr_bb")
    simulados = set(disp_t.loc[disp_t["receptor"] == rec_t, "mes"])
    todos = [f"{a_}-{m_:02d}" for a_ in range(2020, 2026) for m_ in range(1, 13)]
    defecto = sorted(simulados)[:2]
    sel_m = c2.multiselect("Meses (2020–2025)", todos, default=defecto, key=f"reg_tr_mes_{rec_t}",
                           format_func=lambda m: f"{MESES[int(m[5:]) - 1]} {m[:4]}" + ("" if m in simulados else " · sin simular"))
    tabla_d = pd.DataFrame([[("●" if f"{a_}-{m_:02d}" in simulados else "") for m_ in range(1, 13)]
                            for a_ in range(2020, 2026)], index=range(2020, 2026), columns=MESES)
    c2.caption("Meses con retrotrayectorias simuladas (●):")
    c2.dataframe(tabla_d, width="stretch")
    faltan = [m for m in sel_m if m not in simulados]
    if faltan:
        st.info("Sin retrotrayectorias simuladas para: " + ", ".join(
            f"{MESES[int(m[5:]) - 1]} {m[:4]}" for m in faltan) + ". Para agregarlas, simular el mes con HYSPLIT "
            "(notebook 06) y volver a correr la celda 8 de 00_preparar_dashboard.")
    fig = go.Figure()
    paleta = ["#ff7f0e", "#1f77b4", "#2ca02c", "#9467bd", "#8c564b", "#e377c2"]
    for k, mes_t in enumerate([m for m in sel_m if m in simulados]):
        s = tm[(tm["receptor"] == rec_t) & (tm["mes"] == mes_t) & (tm["nivel_m"] == nivel_t)]
        s = s.sort_values(["lanz", "edad_h"], ascending=[True, False])
        etiqueta_m = f"{MESES[int(mes_t[5:]) - 1]} {mes_t[:4]}"
        if color_bb:
            for _, g in s.groupby("lanz"):
                c = g["C"].iloc[0]
                if pd.isna(c):
                    continue
                v = min(c, 25) / 25
                fig.add_trace(go.Scatter(x=g["lon"], y=g["lat"], mode="lines", showlegend=False,
                                         line=dict(width=0.8, color=f"rgba({int(255*v)},{int(80*(1-v))},{int(200*(1-v))},0.6)"),
                                         hoverinfo="skip"))
        else:
            xs, ys = [], []
            for _, g in s.groupby("lanz"):
                xs += g["lon"].tolist() + [None]
                ys += g["lat"].tolist() + [None]
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name=etiqueta_m,
                                     line=dict(width=0.6, color=rgba(paleta[k % len(paleta)], 0.35)), hoverinfo="skip"))
            media = s.groupby("edad_h")[["lat", "lon"]].mean()
            fig.add_trace(go.Scatter(x=media["lon"], y=media["lat"], mode="lines", name=f"{etiqueta_m} · media",
                                     line=dict(width=3, color=paleta[k % len(paleta)])))
    fronteras(fig, cuencas=True)
    puntos(fig, REC[REC["estacion"] == rec_t])
    encuadre(fig, DOM["lon"], DOM["lat"], alto=640)
    st.plotly_chart(fig, key="reg_tray")
    st.caption("Retrotrayectorias HYSPLIT de 120 h lanzadas cada 6 h (muestra para el dibujo; el CWT usa "
               "todas las horarias). " + ("Color: rojo = %BB alto (≥ 25 %), azul = bajo." if color_bb else ""))

# ---------- Perfiles ----------
with t6:
    pf = leer("tray_perfiles.parquet")
    c1, c2, c3 = st.columns(3)
    rec_p = c1.selectbox("Receptor", sorted(pf["receptor"].unique()), key="reg_pf_rec")
    meses_p = sorted(pf.loc[pf["receptor"] == rec_p, "mes"].unique())
    sel_p = c2.multiselect("Meses", meses_p, default=meses_p[:2], key=f"reg_pf_mes_{rec_p}")
    nivel_p = c3.radio("Nivel de llegada", [500, 1500], format_func=lambda n: f"{num(n, 0)} m",
                       horizontal=True, key="reg_pf_niv")
    fig = go.Figure()
    for k, mes_p in enumerate(sel_p):
        s = pf[(pf["receptor"] == rec_p) & (pf["mes"] == mes_p) & (pf["nivel_m"] == nivel_p)].sort_values("edad_h")
        c = paleta[k % 4]
        x = -s["edad_h"]
        fig.add_trace(go.Scatter(x=list(x) + list(x)[::-1], y=list(s["alt_p75"]) + list(s["alt_p25"])[::-1],
                                 fill="toself", fillcolor=rgba(c, 0.15), line=dict(width=0),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=x, y=s["alt_med"], name=f"{mes_p} · altura (mediana)",
                                 line=dict(color=c, width=2)))
        fig.add_trace(go.Scatter(x=x, y=s["cm_med"], name=f"{mes_p} · capa de mezcla",
                                 line=dict(color=c, width=1.5, dash="dash")))
    aplicar_estilo(fig, titulo_y="Altura sobre el suelo (m)", titulo_x="Horas de retroceso", alto=460)
    st.plotly_chart(fig, key="reg_perfil")
    if sel_p:
        tab = (pf[(pf["receptor"] == rec_p) & (pf["mes"].isin(sel_p)) & (pf["nivel_m"] == nivel_p)]
               .groupby("mes")["pct_en_cm"].mean().reset_index())
        tab = pd.DataFrame({"Mes": tab["mes"],
                            "% de puntos dentro de la capa de mezcla (promedio en 120 h)":
                                tab["pct_en_cm"].map(lambda v: num(v, 1))})
        st.dataframe(tab, hide_index=True)
    st.caption("Línea continua: mediana de la altura de las trayectorias; banda: P25–P75; "
               "línea discontinua: mediana de la altura de la capa de mezcla.")
