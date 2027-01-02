"""Lo que comparten «🔍 A fondo», «📅 Mes a mes», «🔔 Mis alertas» e Inicio.

- `analisis()`: el análisis a fondo en caché. Las tres vistas lo usan con la misma llave, así
  abrir una después de otra no lo recalcula.
- La memoria del análisis (core/historial): fotos de cada mes y las reglas de alertas. Vive en
  `st.session_state["analista_memoria"]`; si la base de datos del equipo está configurada
  (core/db_engine, DATABASE_URL en los Secrets) se carga de ahí al abrir y se guarda ahí, y todo
  el equipo ve lo mismo. Si no, se descarga como «memoria_analista.json» y se vuelve a subir el
  mes siguiente.
- `aviso_alertas()`: la franja de Inicio cuando alguna regla propia se disparó.

No es una vista: no dibuja una pantalla completa, solo piezas que las vistas reutilizan.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core import historial as H
from core.mis_alertas import evaluar
from core.idioma import t as traducir, tn

_CLAVE = "analista_memoria"
_ORIGEN = "analista_memoria_origen"      # "base", "computador", "archivo" o "nueva"


def analisis(df: pd.DataFrame, schema: dict, metrica) -> dict:
    from ui.cache_datos import fondo
    return fondo(df, schema, metrica)


def fotos_de_los_datos(df: pd.DataFrame, schema: dict, metrica, archivo: str, hoja: str, meses_atras: int = 2) -> list:
    from ui.cache_datos import firma
    fecha = next((c for c in schema.get("dates", []) if c in df), None)
    clave = firma(df, schema, metrica, fecha)
    return _fotos(clave, df, schema, metrica, archivo, hoja, meses_atras)


@st.cache_data(show_spinner=False, max_entries=4, ttl=1800)
def _fotos(clave, _df, _schema, metrica, archivo, hoja, meses_atras):
    from ui.cache_datos import analisis_profundo
    actual = analisis_profundo(clave, _df, _schema, metrica, None)

    def analizar(parte, esquema, metrica_corte, corte):
        # La firma de todas las filas y el mes determinan el corte sin volver a firmar cada subconjunto.
        return analisis_profundo((clave, str(corte)), parte, esquema, metrica_corte, None)

    return H.fotos_desde_datos(_df, _schema, actual, meses_atras, archivo, hoja, analizar=analizar)


def _base_configurada() -> bool:
    try:
        from core import db_engine
        from ui.visita import es_visita
        return db_engine.is_configured() and not es_visita()      # sin sesión, nada del equipo
    except Exception:
        return False


def _en_el_computador() -> bool:
    """Con una carpeta automática, la memoria vive en el computador: los avisos leen de ahí las alertas aunque la app
    esté cerrada."""
    from core import automatico
    from ui.visita import es_visita
    return automatico.activo() and not es_visita() and not _base_configurada()


def _juntar(mem: dict, leida: dict) -> dict:
    """Las dos memorias en una: nada de lo que ya había se pierde."""
    for f in leida["fotos"]:
        mem = H.guardar_foto(mem, f)
    for clave in ("alertas", "compromisos"):
        ids = {x["id"] for x in mem.get(clave) or []}
        mem[clave] = (mem.get(clave) or []) + [x for x in leida.get(clave) or [] if x["id"] not in ids]
    return mem


def pasar_al_computador() -> None:
    """Al elegir una carpeta automática: lo que había en la sesión se suma a lo guardado en el computador."""
    from core import automatico
    if not _en_el_computador():
        return
    mem = dict(st.session_state.get(_CLAVE) or H.memoria_vacia())
    guardada = automatico.leer_memoria()
    try:
        guardar(_juntar(mem, H.leer_memoria(guardada)) if guardada else mem)
    except ValueError:
        guardar(mem)


def memoria() -> dict:
    """La memoria de esta sesión (de la base del equipo la primera vez, si hay base)."""
    if _CLAVE not in st.session_state:
        mem, origen = H.memoria_vacia(), "nueva"
        if _base_configurada():
            try:
                from core import db_engine
                guardada = db_engine.cargar_memoria()
                if guardada:
                    mem, origen = H.leer_memoria(guardada), "base"
            except Exception:
                pass
        elif _en_el_computador():
            from core import automatico
            guardada = automatico.leer_memoria()
            try:
                if guardada:
                    mem, origen = H.leer_memoria(guardada), "computador"
            except ValueError:
                pass
        st.session_state[_CLAVE] = mem
        st.session_state[_ORIGEN] = origen
    return st.session_state[_CLAVE]


def guardar(mem: dict) -> str:
    """Deja la memoria en la sesión y, si hay base del equipo, también allá. Devuelve dónde quedó."""
    st.session_state[_CLAVE] = mem
    if _base_configurada():
        try:
            from core import db_engine
            db_engine.guardar_memoria(H.exportar_memoria(mem).decode("utf-8"))
            return "base"
        except Exception as e:
            st.warning(traducir("No se pudo guardar en la base del equipo ({error}). Descarga la memoria para no "
                           "perderla.",
                           error=e))
    elif _en_el_computador():
        from core import automatico
        try:
            automatico.guardar_memoria(H.exportar_memoria(mem))
            return "computador"
        except OSError as e:
            st.warning(traducir("No se pudo guardar la memoria en el computador: {error}", error=e))
    return "sesion"


def panel_memoria(clave: str) -> None:
    """Subir y descargar la memoria (o, con base del equipo, decir que se guarda sola)."""
    mem = memoria()
    n_fotos, n_reglas = len(mem.get("fotos") or []), len(mem.get("alertas") or [])
    n_compromisos = len(mem.get("compromisos") or [])
    if _base_configurada():
        st.caption(traducir("🗄️ La memoria se guarda en la base del equipo: {meses} mes(es) guardado(s) y {alertas} "
                       "alerta(s) y {compromisos} compromiso(s). Todos los que abren la app ven lo mismo.",
                       meses=n_fotos,
                       alertas=n_reglas,
                       compromisos=n_compromisos))
        return
    if _en_el_computador():
        st.caption(traducir("💾 La memoria se guarda sola en este computador: {meses} meses, {alertas} alertas y {compromisos} "
                            "compromisos.", meses=n_fotos, alertas=n_reglas, compromisos=n_compromisos))
        return
    with st.expander(traducir("📂 Memoria del análisis · {meses} mes(es), {alertas} alertas, {compromisos} compromisos",
                         meses=n_fotos,
                         alertas=n_reglas,
                         compromisos=n_compromisos),
                     expanded=False):
        st.caption(traducir("Sin base de datos, la app no recuerda nada al cerrarla. Descarga la memoria (un archivo pequeño) y súbela el mes que viene junto con el archivo nuevo: trae los meses guardados y tus alertas y compromisos."))
        c1, c2 = st.columns(2)
        with c1:
            subida = st.file_uploader(traducir("Subir memoria (.json)"), type=["json"], key=f"{clave}_subir")
            if subida is not None and st.session_state.get(f"{clave}_ya") != (subida.name, subida.size):
                try:
                    leida = H.leer_memoria(subida.getvalue())
                    # Se juntan: lo guardado en esta sesión no se pierde al subir otra memoria.
                    mem = _juntar(mem, leida)
                    guardar(mem)
                    st.session_state[f"{clave}_ya"] = (subida.name, subida.size)
                    st.success(traducir("Memoria cargada: {meses} mes(es), {alertas} alerta(s) y {compromisos} "
                            "compromiso(s).",
                            meses=len(leida['fotos']),
                            alertas=len(leida['alertas']),
                            compromisos=len(leida['compromisos'])))
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with c2:
            st.download_button(traducir("⬇ Descargar memoria"), H.exportar_memoria(mem), "memoria_analista.json",
                               "application/json", key=f"{clave}_bajar", width="stretch",
                               help=traducir("Guárdala junto a tus informes. El mes que viene súbela aquí."))


def alertas_disparadas(df: pd.DataFrame, schema: dict, metrica) -> list[dict]:
    reglas = [a for a in memoria().get("alertas") or [] if a.get("activa", True)]
    if not reglas:
        return []
    try:
        return evaluar(reglas, analisis(df, schema, metrica))
    except Exception:
        return []


def aviso_alertas(df: pd.DataFrame, schema: dict, metrica, vista_alertas: str) -> None:
    """Franja en Inicio si alguna alerta propia se disparó (solo se calcula si hay reglas)."""
    from ui.layouts.tabs import ir_a
    resultados = [x for x in alertas_disparadas(df, schema, metrica) if x["disparos"]]
    if not resultados:
        return
    total = sum(len(x["disparos"]) for x in resultados)
    detalle = " · ".join(f"{html.escape(x['texto'])}: <b>{len(x['disparos'])}</b>" for x in resultados[:3])
    from core.mis_alertas import cantidad_casos

    mensaje = tn(
        len(resultados), "🔔 {n} alerta tuya se disparó ({casos}) — {detalle}",
        "🔔 {n} alertas tuyas se dispararon ({casos}) — {detalle}",
        casos=cantidad_casos(total), detalle=detalle,
    )
    st.markdown('<style>.mis-alertas-aviso{border:1px solid color-mix(in srgb,var(--amber) 45%,transparent);'
                'background:color-mix(in srgb,var(--amber) 10%,transparent);border-left:5px solid var(--amber);'
                'border-radius:12px;padding:10px 14px;margin:0 0 8px;font-size:13.5px;color:var(--text)}'
                '.mis-alertas-aviso b{color:var(--text)}</style>'
                f'<div class="mis-alertas-aviso">{mensaje}</div>', unsafe_allow_html=True)
    st.button(traducir("Ver mis alertas →"), key="inicio_ver_alertas", on_click=ir_a, args=(vista_alertas,))
