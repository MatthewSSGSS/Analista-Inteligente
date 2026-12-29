"""Vista para anotar compromisos y revisar su resultado contra el archivo."""
from __future__ import annotations

from core.idioma import fecha_larga, t

from datetime import date, timedelta
import html
from textwrap import shorten

import streamlit as st

from core import compromisos as C
from core.diagnostics import _fmt
from ui import memoria as M
from ui.components import plantilla as P


_TONO = {"cumplido": "bien", "en_curso": "alerta", "vencido": "mal", "sin_datos": "neutro"}
_ORDEN = {"vencido": 0, "en_curso": 1, "sin_datos": 2, "cumplido": 3}


def _evaluar_lista(compromisos, df, schema, metrica):
    return [{**c, **C.evaluar(c, df, schema, metrica)} for c in compromisos]


def _fecha(texto):
    try:
        f = date.fromisoformat(str(texto))
        return fecha_larga(f)
    except (TypeError, ValueError):
        return t("Sin fecha")


def _anotar(sugerencia, df, schema, metrica):
    comp = C.nuevo(sugerencia.get("tipo", "libre"), sugerencia.get("objetivo"),
                   sugerencia.get("que"), sugerencia.get("responsable"),
                   (date.today() + timedelta(days=7)).isoformat(), df, schema, metrica,
                   sugerencia.get("columna"), propuesta=sugerencia.get("propuesta"))
    mem = M.memoria()
    M.guardar({**mem, "compromisos": [*(mem.get("compromisos") or []), comp]})
    st.rerun()


def render_compromisos(df, schema, dashboard, workbook=None, sheet=None, filtros=None):
    """Presenta conclusión, compromisos y un formulario para anotar acciones."""
    P.estilos()
    # Una tarjeta por compromiso: el borde (del contenedor, no de cada pieza) lleva el color de su estado.
    st.markdown(
        "<style>div[class*='st-key-comp_vencido_'],div[class*='st-key-comp_en_curso_'],"
        "div[class*='st-key-comp_cumplido_'],div[class*='st-key-comp_sin_datos_']{border:1px solid var(--line);"
        "border-left-width:5px;border-radius:14px;padding:12px 14px;background:var(--panel)}"
        "div[class*='st-key-comp_vencido_']{border-left-color:var(--red)}"
        "div[class*='st-key-comp_en_curso_']{border-left-color:var(--amber)}"
        "div[class*='st-key-comp_cumplido_']{border-left-color:var(--green)}"
        "div[class*='st-key-comp_sin_datos_']{border-left-color:var(--muted)}"
        ".comp-t{font-weight:750;color:var(--text)}.comp-e{font-size:11px;font-weight:800;text-transform:uppercase;"
        "letter-spacing:.04em;margin-left:8px;color:var(--muted)}.comp-m{font-size:12.5px;color:var(--muted);"
        "margin:4px 0}.comp-r{font-size:13.5px;color:var(--text)}</style>", unsafe_allow_html=True)
    metrica = dashboard.get("metrica_principal") or dashboard.get("metric")
    if not metrica:
        from core.resumen_dia import metrica_principal
        metrica = metrica_principal(df, schema, dashboard)
    mem = M.memoria()
    compromisos = list(mem.get("compromisos") or [])
    from ui import cache_datos as CD
    fecha = next((c for c in schema.get("dates", []) if c in df.columns), None)
    clave = CD.firma(df, schema, metrica, fecha, None, "compromisos", date.today(), CD.firma_registros(compromisos))
    evaluados = CD.calculo(clave, _evaluar_lista, (compromisos, df, schema, metrica))
    lectura = C.lectura(evaluados)
    st.markdown(P.conclusion(t("Compromisos"), lectura["titular"],
                             t("Lo acordado se contrasta con los días posteriores al compromiso."),
                             lectura["estado"]), unsafe_allow_html=True)
    cifras = lectura["cifras"]
    st.markdown(P.cifras([
        {"etiqueta": t("Dieron resultado"), "valor": str(cifras["cumplidos"]), "tono": "bien"},
        {"etiqueta": t("En curso"), "valor": str(cifras["en_curso"]), "tono": "alerta"},
        {"etiqueta": t("Vencidos"), "valor": str(cifras["vencidos"]), "tono": "mal"},
        {"etiqueta": t("Valor recuperado"), "valor": _fmt(cifras["valor"]), "tono": "bien"},
    ]), unsafe_allow_html=True)
    if lectura["que_hacer"]:
        st.markdown(P.titulo(t("Qué hacer"), t("Retomar estos acuerdos vencidos")), unsafe_allow_html=True)
        st.markdown(P.acciones([{"titulo": c.get("que") or t("Retomar compromiso"),
                                 "texto": f"{c.get('responsable') or t('Sin responsable')} · "
                                          f"{c.get('objetivo') or t('Sin objetivo')}",
                                 "tono": "mal"} for c in lectura["que_hacer"]]), unsafe_allow_html=True)

    st.markdown(P.titulo(t("Compromisos"), t("{n} anotados", n=len(evaluados))), unsafe_allow_html=True)
    for i, c in sorted(enumerate(evaluados), key=lambda x: (_ORDEN.get(x[1]["estado"], 9), x[0])):
        estado = c["estado"]
        with st.container(key=f"comp_{estado}_{i}"):
            etiqueta = {"vencido": t("Venció"), "en_curso": t("En curso"), "cumplido": t("Dio resultado"),
                        "sin_datos": t("Sin datos aún")}.get(estado, estado)
            datos = t("Responsable: {responsable} · vence el {fecha}",
                      responsable=c.get("responsable") or t("sin asignar"), fecha=_fecha(c.get("vence")))
            st.markdown(
                f'<div class="comp-t">{html.escape(c.get("que") or t("Compromiso"))}'
                f'<span class="comp-e">{html.escape(etiqueta)}</span></div>'
                f'<div class="comp-m">{html.escape(datos)}</div>'
                f'<div class="comp-r">{html.escape(str(c.get("resultado") or ""))}</div>', unsafe_allow_html=True)
            b1, b2, _ = st.columns([1, 1, 4])
            if estado != "cumplido" and b1.button(t("✔ Cerrar"), key=f"comp_cerrar_{c['id']}"):
                mem = M.memoria()
                actualizados = [dict(x, cerrado_a_mano=True)
                                if x.get("id") == c["id"] else x for x in mem.get("compromisos", [])]
                M.guardar({**mem, "compromisos": actualizados})
                st.rerun()
            if b2.button(t("🗑 Quitar"), key=f"comp_quitar_{c['id']}"):
                mem = M.memoria()
                M.guardar({**mem, "compromisos": [x for x in mem.get("compromisos", [])
                                                    if x.get("id") != c["id"]]})
                st.rerun()

    st.markdown(P.titulo(t("➕ Anotar un compromiso")), unsafe_allow_html=True)
    propuestas = CD.calculo((clave, 16), C.sugeridos, (df, schema, metrica, dashboard, 16))
    sugerencias = C.sin_repetir(propuestas, compromisos)[:8]
    for i, sugerencia in enumerate(sugerencias):
        texto = str(sugerencia.get("que") or sugerencia.get("objetivo") or t("Compromiso"))
        if st.button(shorten(texto, 110, placeholder="…"), key=f"comp_sug_{i}", width="stretch"):
            _anotar(sugerencia, df, schema, metrica)
    with st.form("comp_form_libre"):
        que = st.text_input(t("Qué se acordó"), key="comp_que")
        responsable = st.text_input(t("Responsable"), key="comp_responsable")
        objetivo = st.text_input(t("Objetivo opcional"), key="comp_objetivo")
        vence = st.date_input(t("Fecha de vencimiento"), value=date.today() + timedelta(days=7), key="comp_vence")
        enviar = st.form_submit_button(t("Guardar compromiso"))
    if enviar and que.strip():
        comp = C.nuevo("libre", objetivo, que, responsable, vence.isoformat(), df, schema, metrica)
        M.guardar({**M.memoria(), "compromisos": [*compromisos, comp]})
        st.rerun()
    M.panel_memoria("comp_mem")
