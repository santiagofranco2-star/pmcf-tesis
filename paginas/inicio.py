# =============================================================================
# Inicio · mapa de estaciones e índice de pantallas
# Muestra las 16 estaciones de la base consolidada (15 con PMCF + Acopi) con
# un cuadro emergente de variables y periodos, y el índice que relaciona cada
# pantalla con su notebook (01–09).
# =============================================================================
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from utils.datos import estaciones, diario
from utils.estilo import REDES, COLOR_RED, VARIABLES

st.title("Fracción carbonácea del PM en Colombia · Anexos interactivos")
e = estaciones()
st.caption(f"{len(e)} estaciones de superficie · Trabajo de investigación de maestría · Universidad de Antioquia. "
           "Cada pantalla reproduce, de forma interactiva, uno de los notebooks de análisis (01–09).")

e = estaciones()
d = diario()
d = d[d["valido"]]
disp = (d.groupby(["estacion", "variable"])["fecha"].agg(["min", "max", "size"]).reset_index())


def emergente(fila):
    t = disp[disp["estacion"] == fila.estacion]
    t = t.assign(_o=t["variable"].map(list(VARIABLES).index)).sort_values("_o")
    filas = "".join(f"<tr><td>{VARIABLES[r.variable]['nombre']}</td>"
                    f"<td>{r.min:%m/%Y}–{r.max:%m/%Y}</td><td align='right'>{r.size:,}</td></tr>"
                    .replace(",", ".") for r in t.itertuples())
    nota = f"<br><i>{fila.nota}</i>" if isinstance(fila.nota, str) and fila.nota else ""
    return (f"<b>{fila.estacion}</b> · {REDES[fila.red]}<br>{fila.categoria}{nota}"
            "<table style='font-size:12px;margin-top:4px'><tr><th align='left'>Variable</th>"
            f"<th align='left'>Periodo</th><th>Días válidos</th></tr>{filas}</table>")


c1, c2 = st.columns([3, 2])
with c1:
    vista = st.radio("Vista", ["Colombia"] + list(REDES.values()), horizontal=True)
    m = folium.Map(tiles="OpenStreetMap", control_scale=True)
    sub = e if vista == "Colombia" else e[e["red_nombre"] == vista]
    if vista == "Colombia":
        m.fit_bounds([[-4.3, -79.1], [12.6, -66.8]])
    else:
        m.fit_bounds([[sub["lat"].min(), sub["lon"].min()], [sub["lat"].max(), sub["lon"].max()]],
                     padding=(40, 40), max_zoom=14)
    for f in sub.dropna(subset=["lat"]).itertuples():
        folium.CircleMarker([f.lat, f.lon], radius=8 if f.pmcf else 5, color="black",
                            weight=1.2 if f.pmcf else 0.8, fill=True,
                            fill_color=COLOR_RED[f.red] if f.pmcf else "white", fill_opacity=0.95,
                            tooltip=folium.Tooltip(emergente(f), sticky=True)).add_to(m)
        if vista != "Colombia" and f.pmcf:
            folium.Marker([f.lat, f.lon], icon=folium.DivIcon(html=(
                "<div style='font-size:11px;font-weight:600;white-space:nowrap;"
                f"transform:translate(12px,-8px)'>{f.estacion}</div>"))).add_to(m)
    st_folium(m, key=f"inicio_{vista}", height=520, use_container_width=True, returned_objects=[])

with c2:
    st.subheader("Pantallas")
    st.markdown("""
| Notebook | Pantalla |
|---|---|
| 01 | Cobertura de datos (Tabla A1) |
| 02 | Resumen de concentraciones |
| 03 | Escala nacional: CAMS, ERA5 y FIRMS |
| 04 | Emisiones EDGAR |
| 05 | Escala urbana: series y ciclos, OC/EC, ΔC |
| 06 | Escala regional: focos, retrotrayectorias, CWT |
| 07 | Relación temporal con la meteorología |
| 08 | Relación espacial con el entorno |
| 09 | Exposición potencial (IEL) |
""")
    st.caption("Círculos de color: estaciones con PMCF (BC, OC/EC); círculos blancos: estaciones de solo PM2.5. "
               "Al pasar el cursor se ven las variables, el periodo y los días válidos (≥ 16 h).")

st.subheader("Estaciones")
tabla = e[["red_nombre", "estacion", "categoria", "pmcf", "documento", "lat", "lon", "nota"]].rename(columns={
    "red_nombre": "Matriz", "estacion": "Estación", "categoria": "Categoría", "pmcf": "Mide PMCF",
    "documento": "En el cuerpo del documento", "lat": "Latitud", "lon": "Longitud", "nota": "Nota"})
st.dataframe(tabla, hide_index=True, width="stretch")
