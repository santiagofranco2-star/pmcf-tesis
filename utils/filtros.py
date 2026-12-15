"""Selectores compartidos del panel lateral."""
import streamlit as st

from utils.estilo import REDES, VARIABLES
from utils.datos import estaciones


def selector_estaciones(clave, disponibles=None, por_defecto=None, etiqueta="Estaciones"):
    """Matrices (redes) → estaciones. Al elegir una matriz se agregan todas sus estaciones;
    luego se pueden quitar o añadir estaciones sueltas."""
    e = estaciones()
    if disponibles is not None:
        e = e[e["estacion"].isin(disponibles)]
    red_de = dict(zip(e["estacion"], e["red"]))
    k_red, k_est = f"{clave}_redes", f"{clave}_est"
    if k_est not in st.session_state:
        defecto = e["estacion"].tolist() if por_defecto is None else por_defecto
        st.session_state[k_est] = [x for x in defecto if x in red_de]

    def al_cambiar_redes():
        sel = st.session_state[k_red]
        act = [x for x in st.session_state[k_est] if (not sel) or red_de[x] in sel]
        for r in sel:
            act += [x for x in e.loc[e["red"] == r, "estacion"] if x not in act]
        st.session_state[k_est] = act

    redes = [r for r in REDES if r in set(e["red"])]
    sel = st.multiselect("Matrices", redes, format_func=REDES.get, key=k_red,
                         on_change=al_cambiar_redes, placeholder="Todas")
    opciones = e.loc[e["red"].isin(sel) if sel else e.index.notna(), "estacion"].tolist()
    st.session_state[k_est] = [x for x in st.session_state[k_est] if x in opciones]
    return st.multiselect(etiqueta, opciones, key=k_est,
                          format_func=lambda x: f"{x} · {REDES[red_de[x]]}",
                          placeholder="Elija una o varias")


def selector_variable(clave, opciones, por_defecto=None, multiple=False, etiqueta="Variable"):
    fmt = lambda v: VARIABLES[v]["nombre"]
    if multiple:
        return st.multiselect(etiqueta, opciones, default=por_defecto or opciones,
                              format_func=fmt, key=clave)
    idx = opciones.index(por_defecto) if por_defecto in opciones else 0
    return st.selectbox(etiqueta, opciones, index=idx, format_func=fmt, key=clave)
