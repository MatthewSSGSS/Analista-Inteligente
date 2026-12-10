from __future__ import annotations

import os

import streamlit as st


def _cerebro():
    from core.agente import Cerebro, cerebro_desde_config

    config = st.session_state.get("agente_config")
    if config is not None:
        proveedor = config.get("proveedor", "Sin IA")
        if proveedor == "Sin IA" or not str(config.get("modelo", "")).strip():
            return None
        return Cerebro(
            {"Azure OpenAI": "azure", "OpenAI": "openai", "Ollama local": "ollama",
             "Otro compatible": "compatible"}.get(proveedor, "compatible"),
            str(config.get("modelo", "")).strip(),
            str(config.get("api_key", "")).strip() or None,
            str(config.get("base_url", "")).strip() or None,
            str(config.get("api_version", "")).strip() or None,
        )

    valores = dict(os.environ)
    try:
        valores.update(dict(st.secrets))
    except Exception:
        pass
    return cerebro_desde_config(valores)


def _guardar_sugerencia(pregunta):
    st.session_state["agente_pendiente"] = pregunta


def _ir_a(vista):
    from ui.layouts.tabs import ir_a
    ir_a(vista)


def _dibujar_respuesta(mensaje, i, vistas_disponibles):
    from ui.layouts.tabs import (VISTA_A_FONDO, VISTA_ATACAR, VISTA_CUADRO, VISTA_PROYECCION,
                                 VISTA_RESUMEN_DIA, VISTA_SEGUIMIENTO, VISTA_SIMULADOR)

    etiquetas = {
        "tablero": VISTA_RESUMEN_DIA,
        "equipo": VISTA_CUADRO,
        "a_fondo": VISTA_A_FONDO,
        "atacar": VISTA_ATACAR,
        "seguimiento": VISTA_SEGUIMIENTO,
        "proyeccion": VISTA_PROYECCION,
        "simulador": VISTA_SIMULADOR,
        "datos_uso": "✂️ Qué usar del archivo",
    }
    disponibles = set(etiquetas.values()) if vistas_disponibles is None else set(vistas_disponibles)
    with st.chat_message("assistant"):
        st.markdown(mensaje.get("content", ""))
        consultas = mensaje.get("consultas") or []
        if consultas:
            st.caption("Consulté: " + " · ".join(consultas))
        if mensaje.get("aviso"):
            st.caption("⚠️ " + str(mensaje["aviso"]))
        destinos = [(clave, etiquetas[clave]) for clave in mensaje.get("vistas", [])
                    if clave in etiquetas and etiquetas[clave] in disponibles]
        if destinos:
            columnas = st.columns(len(destinos))
            for columna, (clave, vista) in zip(columnas, destinos):
                columna.button(f"Ver en el panel: {vista}", key=f"ag_ver_{i}_{clave}",
                               on_click=_ir_a, args=(vista,), use_container_width=True)


def _guardar_configuracion():
    proveedor = st.session_state.get("ag_cfg_proveedor", "Sin IA")
    st.session_state["agente_config"] = {
        "proveedor": proveedor,
        "modelo": st.session_state.get("ag_cfg_modelo", "").strip(),
        "api_key": st.session_state.get("ag_cfg_clave", ""),
        "base_url": st.session_state.get("ag_cfg_url", "").strip(),
        "api_version": st.session_state.get("ag_cfg_version", "").strip(),
    }


def render_assistant(df, schema, profile, mode_info, dashboard, workbook=None, sheet=None, filtros=None,
                     depuracion=None, df_completo=None, vistas_disponibles=None):
    from core.agente import responder, sugerencias
    from core.agente_herramientas import Contexto
    from ui.components import plantilla as P

    P.estilos()
    cerebro = _cerebro()
    filas = len(df)
    if cerebro is None:
        ceja = "Asistente · modo privado"
        texto = (f"Responde con las cifras del panel ({filas:,} registros visibles con los filtros activos). "
                 "Sin IA: nada sale de este equipo.")
    else:
        ceja = f"Asistente · con IA ({cerebro.proveedor} · {cerebro.modelo})"
        texto = (f"Responde con las cifras del panel ({filas:,} registros visibles con los filtros activos). "
                 "La IA solo recibe los resultados de las consultas del panel, nunca las filas del archivo.")
    st.markdown(P.conclusion(ceja, "Pregúntale en tus palabras.", texto, "neutro"), unsafe_allow_html=True)

    nombre_archivo = (workbook or {}).get("filename") or st.session_state.get("workbook", {}).get("filename", "")
    clave = (str(nombre_archivo), str(sheet or ""), repr(sorted((filtros or {}).items())), filas,
             tuple(map(str, df.columns)))
    if st.session_state.get("agente_context_key") != clave:
        st.session_state["agente_context_key"] = clave
        st.session_state["agente_ctx"] = Contexto(
            df, schema, dashboard, workbook, sheet, filtros, depuracion, df_completo,
        )
        st.session_state["agente_chat"] = []
    ctx = st.session_state["agente_ctx"]
    chat = st.session_state.setdefault("agente_chat", [])
    st.session_state.pop("assistant_messages", None)  # la conversación del asistente viejo ya no se usa

    for i, mensaje in enumerate(chat):
        if mensaje.get("role") == "assistant":
            _dibujar_respuesta(mensaje, i, vistas_disponibles)
        else:
            with st.chat_message("user"):
                st.markdown(mensaje.get("content", ""))

    pendiente = st.session_state.pop("agente_pendiente", None)
    pregunta = st.chat_input("Pregúntale a tus datos…", key="ag_input") or pendiente
    if pregunta:
        st.session_state["agente_chat"].append({"role": "user", "content": pregunta, "vistas": [],
                                                  "consultas": [], "modo": "", "aviso": None})
        with st.chat_message("user"):
            st.markdown(pregunta)
        historial = [{"role": m["role"], "content": m["content"]}
                     for m in st.session_state["agente_chat"][:-1]]
        with st.spinner("Consultando el panel…"):
            respuesta = responder(pregunta, ctx, historial, cerebro=cerebro)
        turno = {"role": "assistant", "content": respuesta.texto, "vistas": respuesta.vistas,
                 "consultas": respuesta.consultas, "modo": respuesta.modo, "aviso": respuesta.aviso}
        st.session_state["agente_chat"].append(turno)
        _dibujar_respuesta(turno, len(st.session_state["agente_chat"]) - 1, vistas_disponibles)

    preguntas = sugerencias(ctx)
    if not st.session_state["agente_chat"]:
        st.markdown("**Puedes empezar por aquí**")
        st.caption("Preguntas basadas en las cifras y columnas de este archivo.")
        for inicio in range(0, len(preguntas), 3):
            columnas = st.columns(3)
            for j, sugerida in enumerate(preguntas[inicio:inicio + 3]):
                i = inicio + j
                columnas[j].button(sugerida, key=f"ag_sug_{i}", use_container_width=True,
                                   on_click=_guardar_sugerencia, args=(sugerida,))
    elif preguntas:
        with st.popover("💡 Ideas para preguntar"):
            for i, sugerida in enumerate(preguntas):
                st.button(sugerida, key=f"ag_sug_{i}", use_container_width=True,
                          on_click=_guardar_sugerencia, args=(sugerida,))

    with st.expander("⚙️ Conectar una IA (opcional)", expanded=False):
        actual = st.session_state.get("agente_config") or {}
        proveedores = ["Sin IA", "Azure OpenAI", "OpenAI", "Ollama local", "Otro compatible"]
        actual_proveedor = actual.get("proveedor", "Sin IA")
        indice = proveedores.index(actual_proveedor) if actual_proveedor in proveedores else 0
        st.selectbox("Proveedor", proveedores, index=indice, key="ag_cfg_proveedor")
        st.text_input("Modelo o despliegue", value=actual.get("modelo", ""), key="ag_cfg_modelo")
        st.text_input("Clave", value=actual.get("api_key", ""), type="password", key="ag_cfg_clave")
        st.text_input("URL (endpoint)", value=actual.get("base_url", ""), key="ag_cfg_url")
        if st.session_state.get("ag_cfg_proveedor", actual_proveedor) == "Azure OpenAI":
            st.text_input("Versión de API", value=actual.get("api_version", "2024-10-21"), key="ag_cfg_version")
        st.caption("Con Azure OpenAI de tu empresa, los datos quedan en su nube. Ollama corre en este equipo.")
        st.button("Guardar configuración", key="ag_config_guardar", on_click=_guardar_configuracion)
        if st.button("Limpiar conversación", key="ag_limpiar"):
            st.session_state["agente_chat"] = []
            st.rerun()
