# =============================================================================
# Dashboard de anexos · Fracción carbonácea del PM en Colombia
# Punto de entrada de Streamlit: registra una pantalla por notebook (01–09).
# Ejecutar:  python -m streamlit run app.py   (desde la carpeta del dashboard)
# =============================================================================
import streamlit as st

st.set_page_config(page_title="Anexos · PMCF en Colombia", layout="wide")

paginas = {
    "Inicio": [st.Page("paginas/inicio.py", title="Mapa de estaciones", url_path="inicio", default=True)],
    "Mediciones de superficie": [
        st.Page("paginas/n01_cobertura.py", title="01 · Cobertura de datos", url_path="cobertura"),
        st.Page("paginas/n02_resumen.py", title="02 · Resumen de concentraciones", url_path="resumen"),
        st.Page("paginas/n05_urbana.py", title="05 · Escala urbana", url_path="urbana"),
    ],
    "Escala nacional y regional": [
        st.Page("paginas/n03_cams.py", title="03 · CAMS, ERA5 y FIRMS", url_path="nacional"),
        st.Page("paginas/n04_edgar.py", title="04 · Emisiones EDGAR", url_path="edgar"),
        st.Page("paginas/n06_regional.py", title="06 · Escala regional", url_path="regional"),
    ],
    "Relaciones y exposición": [
        st.Page("paginas/n07_temporal.py", title="07 · Relación temporal", url_path="temporal"),
        st.Page("paginas/n08_espacial.py", title="08 · Relación espacial", url_path="espacial"),
        st.Page("paginas/n09_exposicion.py", title="09 · Exposición potencial", url_path="exposicion"),
    ],
}
nav = st.navigation(paginas)
with st.sidebar:
    st.caption("Anexos del trabajo de investigación de maestría · Universidad de Antioquia")
nav.run()
