"""Vista de mensajes listos para copiar y enviar."""
from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core import mensajes as M
from core.explorador import columna_fecha
from core.idioma import en_idioma, idioma, t
from core.resumen_dia import metrica_principal, metas_disponibles
from ui.components import plantilla as P
from ui import cache_datos as CD


def _excel(personas):
    salida = io.BytesIO()
    filas = [{"Nombre": p["nombre"], "Estado": p["tono"],
              "Cumplimiento": p["cumplimiento"], "Mensaje": p["texto"]} for p in personas]
    with pd.ExcelWriter(salida, engine="openpyxl") as escritor:
        pd.DataFrame(filas, columns=["Nombre", "Estado", "Cumplimiento", "Mensaje"]).to_excel(
            escritor, index=False, sheet_name="Mensajes")
    return salida.getvalue()


_ESTADO = {"bien": "Va al día", "alerta": "Va cerca", "mal": "Va atrás", "neutro": "Sin meta"}


def _selector(opciones) -> None:
    with st.expander(t("⚙️ Para quiénes son los mensajes"), expanded=False):
        st.selectbox(t("Para quiénes"), opciones, key="mensajes_dim")


def render_mensajes(df, schema, dashboard, workbook=None, sheet=None, filtros=None):
    P.estilos()
    metrica = metrica_principal(df, schema, dashboard)
    fecha = columna_fecha(df, schema)
    metas, _, _ = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    opciones = [c for c in df.columns if c in set(schema.get("categorical", [])) |
                set(schema.get("ids", [])) | set(schema.get("geography", []))]
    if metas is not None:
        opciones += [c for c in metas.columns if c not in opciones and c not in ("_mes", "Meta")]
    opciones = list(dict.fromkeys(opciones))
    sugerida = CV.dimension_sugerida(df, schema, metas)
    if not opciones:
        st.info(t("No hay dimensiones para preparar mensajes individuales."))
        return
    # El selector va al final (plantilla: la conclusión primero); su valor de la vuelta anterior manda.
    actual = st.session_state.get("mensajes_dim")
    if actual not in opciones:
        actual = sugerida if sugerida in opciones else opciones[0]
        st.session_state["mensajes_dim"] = actual
    dim = actual
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas))
    m = CD.mensajes(clave, df, schema, metas, metrica, dim, dashboard)
    if not m:
        st.info(t("No hay datos suficientes para preparar los mensajes de este corte."))
        _selector(opciones)
        return
    lectura = M.lectura_mensajes(m)
    st.markdown(P.conclusion(t("Mensajes del día"), lectura["titular"], lectura["texto"], lectura["estado"]),
                unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)
    st.markdown(P.titulo(t("Para el grupo")), unsafe_allow_html=True)
    st.code(m["grupo"]["texto"], language=None, wrap_lines=True)
    sub = t("{n} personas · primero quienes más necesitan apoyo", n=len(m["personas"]))
    st.markdown(P.titulo(t("Mensajes individuales"), sub),
                unsafe_allow_html=True)
    # El borde izquierdo de cada tarjeta lleva el color de su estado (el semáforo del panel).
    st.markdown("<style>"
                "[class*=st-key-mensaje_bien_]{border-left:5px solid var(--green)!important}"
                "[class*=st-key-mensaje_alerta_]{border-left:5px solid var(--amber)!important}"
                "[class*=st-key-mensaje_mal_]{border-left:5px solid var(--red)!important}"
                "[class*=st-key-mensaje_neutro_]{border-left:5px solid var(--line)!important}"
                "</style>", unsafe_allow_html=True)
    for i, persona in enumerate(m["personas"]):
        with st.container(key=f"mensaje_{persona['tono']}_{i}", border=True):
            st.markdown(f"**{persona['nombre']}** · {t(_ESTADO.get(persona['tono'], ''))}")
            st.code(persona["texto"], language=None, wrap_lines=True)
    descarga = m
    if idioma() == "en":
        with en_idioma("es"):
            from core.gerencia import analisis_gerencial
            panel_es = {"gerencia": analisis_gerencial(df, schema, metrica=metrica)}
            clave_es = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas))
            descarga = CD.mensajes(clave_es, df, schema, metas, metrica, dim, panel_es)
    texto = descarga["grupo"]["texto"] + "\n\n" + "\n\n".join(p["texto"] for p in descarga["personas"])
    st.download_button(t("Descargar todos (.txt)"), texto, "mensajes_del_dia.txt", "text/plain",
                       key="mensajes_descargar_txt")
    st.download_button(t("Descargar (.xlsx)"), _excel(descarga["personas"]), "mensajes_del_dia.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       key="mensajes_descargar_excel")
    _selector(opciones)
