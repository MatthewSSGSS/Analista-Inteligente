"""«💾 Guardar este análisis» y «🗂️ Informes guardados» (barra lateral).

Guardar: se le pone un nombre y queda en la carpeta del computador (`core/guardados`). Abrir: el análisis vuelve
tal cual se guardó —datos, columnas corregidas, lo que se dejó fuera, archivos unidos— con los filtros libres, sin
necesidad del archivo original.
"""
from __future__ import annotations

from core.idioma import idioma, t

from core.diagnostics import miles
from datetime import datetime

import streamlit as st

from core import guardados as G
from ui.components import iconos

# Lo que «🧩 Archivos unidos» necesita además del libro para volver a unir con otros ajustes (ui/archivos.py).
_CLAVES_VARIOS = ("varios_libros", "varios_ajustes", "varios_errores")


def _fecha(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%m/%d/%Y %H:%M" if idioma() == "en" else "%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return str(iso or "")


def _fecha_de_ficha(texto):
    if idioma() == "en":
        try:
            return datetime.strptime(texto, "%d/%m/%Y").strftime("%m/%d/%Y")
        except (TypeError, ValueError):
            return texto
    return texto


def _abrir(ident: str) -> None:
    try:
        contenido = G.abrir(ident)
    except Exception as e:      # un informe dañado o de otra versión no puede tumbar la app
        st.session_state["guardados_error"] = ("No se pudo abrir el informe: {error}", {"error": str(e)})
        return
    libro, hoja = contenido["libro"], contenido.get("hoja")
    hojas = libro.get("sheets") or {}
    if hoja in hojas:
        # El selector de hoja abre en la primera: la del informe va primero.
        libro["sheets"] = {hoja: hojas[hoja], **{k: v for k, v in hojas.items() if k != hoja}}
    ficha = contenido.get("ficha") or {}
    libro["guardado"] = {"nombre": ficha.get("nombre") or ident, "guardado": ficha.get("guardado")}
    st.session_state.workbook = libro
    st.session_state.pop("selector_hoja", None)
    st.session_state.filters = {}          # se abre con los filtros libres
    # Y sin lo que quedó en los controles de filtro de la sesión (mismas claves que «✕ Limpiar filtros»).
    for k in list(st.session_state.keys()):
        if str(k).startswith(("filter_", "person_filter_", "period_filter_")):
            st.session_state.pop(k, None)
    extra = contenido.get("extra") or {}
    for clave in _CLAVES_VARIOS:
        if clave in extra:
            st.session_state[clave] = extra[clave]
        else:
            st.session_state.pop(clave, None)
    st.session_state.pop("guardados_error", None)


def _borrar(ident: str) -> None:
    if st.session_state.get("guardados_borrar") == ident:
        G.borrar(ident)
        st.session_state.pop("guardados_borrar", None)
    else:
        st.session_state["guardados_borrar"] = ident     # el primer clic pide confirmar


def lista(abierto: bool = False) -> None:
    """La lista de informes guardados con «Abrir» y «Borrar»."""
    fichas = G.listar()
    with st.expander(iconos.nombre(t("🗂️ Informes guardados ({n})", n=len(fichas))), expanded=abierto and bool(fichas),
                     icon=":material/inventory_2:"):
        if st.session_state.get("guardados_error"):
            mensaje, valores = st.session_state["guardados_error"]
            st.error(t(mensaje, **valores))
        if not fichas:
            st.caption(t("Aún no hay informes guardados. Abre un archivo y usa «💾 Guardar este análisis»."))
        for f in fichas:
            periodo = " · " + t("{desde} a {hasta}", desde=_fecha_de_ficha(f["desde"]), hasta=_fecha_de_ficha(f["hasta"])) if f.get("desde") else ""
            st.markdown(f"**{f['nombre']}**")
            st.caption(t("{archivo} · {n} registros{periodo} · guardado el {fecha}", archivo=f.get("archivo") or "",
                         n=miles(f.get("registros", 0)), periodo=periodo, fecha=_fecha(f.get("guardado"))))
            a, b = st.columns([3, 1])
            a.button(t("Abrir"), key=f"guardado_abrir_{f['id']}", width="stretch", type="primary",
                     on_click=_abrir, args=(f["id"],))
            confirmar = st.session_state.get("guardados_borrar") == f["id"]
            b.button("🗑️", key=f"guardado_borrar_{f['id']}", width="stretch", on_click=_borrar, args=(f["id"],),
                     help=t("Otro clic lo borra del computador.") if confirmar else t("Borrar este informe guardado"))
            if confirmar:
                st.caption(t("¿Borrar «{nombre}»? Pulsa 🗑️ otra vez para confirmarlo.", nombre=f["nombre"]))
        if G.en_la_nube():
            st.caption(t("⚠️ La app está en la nube: estos informes se borran cuando se reinicia o se actualiza. "
                       "Para conservarlos, usa la app en tu computador."))
        else:
            st.caption(t("Se guardan en esta carpeta del computador: {carpeta}", carpeta=G.carpeta()))


def tarjetas_inicio(maximo: int = 6) -> None:
    """Sin archivo abierto: los informes guardados más recientes, a un clic (en la barra lateral quedaban escondidos)."""
    fichas = G.listar()[:maximo]
    if not fichas:
        return
    st.markdown(t("#### 🗂️ O abre un informe guardado"))
    st.caption(t("Se abren sin el archivo original, con los filtros libres."))
    columnas = st.columns(min(3, len(fichas)))
    for i, f in enumerate(fichas):
        with columnas[i % len(columnas)].container(border=True, key=f"guardado_tarjeta_{f['id']}"):
            st.markdown(f"**{f['nombre']}**")
            periodo = (t("{desde} a {hasta}", desde=_fecha_de_ficha(f["desde"]), hasta=_fecha_de_ficha(f["hasta"]))
                       if f.get("desde") else t("sin fechas"))
            st.caption(t("{n} registros · {periodo}  \nGuardado el {fecha}", n=miles(f.get("registros", 0)),
                         periodo=periodo, fecha=_fecha(f.get("guardado"))))
            st.button(t("Abrir"), key=f"guardado_inicio_{f['id']}", type="primary", width="stretch",
                      on_click=_abrir, args=(f["id"],))


def _guardar(nombre: str, libro: dict, hoja: str) -> None:
    # El nombre que está escrito AHORA: el de `args` es el de la pasada anterior (escribir y pulsar «Guardar» de una
    # vez guardaba con el nombre viejo).
    nombre = (st.session_state.get("guardar_nombre") or nombre or "").strip() or nombre
    extra = {k: st.session_state[k] for k in _CLAVES_VARIOS if st.session_state.get(k)}
    libro_a_guardar = {k: v for k, v in libro.items() if k not in {"guardado", "automatico"}}
    libro_a_guardar["sheets"] = {
        nombre_hoja: {k: v for k, v in item.items() if k not in {"_revision_organizar", "_organizar_hecho"}}
        for nombre_hoja, item in libro["sheets"].items()
    }
    try:
        ficha = G.guardar(nombre, libro_a_guardar, hoja, extra)
    except Exception as e:
        st.session_state["guardar_aviso"] = ("error", "No se pudo guardar: {error}", {"error": str(e)})
    else:
        libro["guardado"] = {"nombre": ficha["nombre"], "guardado": ficha["guardado"]}
        st.session_state["guardar_aviso"] = (
            "ok", "Guardado «{nombre}». Ábrelo cuando quieras en «🗂️ Informes guardados», sin el archivo.",
            {"nombre": ficha["nombre"]},
        )


def panel_guardar(libro: dict, hoja: str) -> None:
    """«💾 Guardar este análisis»: nombre y botón."""
    actual = (libro or {}).get("guardado") or {}
    with st.expander(iconos.nombre(t("💾 Guardar este análisis")), icon=":material/save:"):
        nombre = st.text_input(t("Nombre del informe"), value=actual.get("nombre") or G.nombre_sugerido(libro, hoja),
                               key="guardar_nombre", max_chars=80)
        if nombre.strip() and G.existe(nombre):
            st.caption(t("Ya hay un informe con ese nombre: se reemplaza por este."))
        # Se guarda en el `on_click` (antes de dibujar la página): así la lista «🗂️ Informes guardados», que
        # está más arriba en el menú, ya cuenta el nuevo en esta misma pasada (antes seguía diciendo «(0)»).
        st.button(t("Guardar"), key="guardar_btn", type="primary", width="stretch", disabled=not nombre.strip(),
                  on_click=_guardar, args=(nombre, libro, hoja))
        aviso = st.session_state.pop("guardar_aviso", None)
        if aviso:
            (st.success if aviso[0] == "ok" else st.error)(t(aviso[1], **aviso[2]))
        st.caption(t("Se guardan los datos, las columnas corregidas y lo que dejaste fuera; los filtros no."))
