"""«⏰ Automático»: el panel abre solo una carpeta, se pone al día y avisa por correo, Teams o WhatsApp.

- `atender`: al entrar (y cuando el archivo cambia) abre los datos, como si alguien los acabara de subir.
- `estado_lateral`: en el menú, qué archivo es, de cuándo, y «Actualizar ahora». Mira la carpeta cada minuto.
- `recordar`: guarda lo corregido o dejado fuera, para repetirlo sobre el archivo nuevo.
- `render_automatico`: la pantalla con la carpeta, los canales, la hora y lo que pasó.

Solo se configura desde el computador donde corre la app: quien la abra por la red ve los datos, pero no puede apuntarla
a otra carpeta ni mandar mensajes a nombre de la empresa. Una visita (ui/visita.py) no toca nada de esto.
"""
from __future__ import annotations

import html
import pickle
import sys
from datetime import datetime, time

import streamlit as st

from core import automatico as A, avisos as AV, envios as E, fuentes as F, tarea_windows as T
from core.idioma import en_idioma, fecha_corta, idioma, t, tn, unir_lista
from ui.archivos import CLAVE_AJUSTES, CLAVE_ERRORES, CLAVE_LIBROS, olvidar
from ui.components import plantilla as P
from ui.layouts.tabs import VISTA_ALERTAS, VISTA_AUTOMATICO, ir_a
from ui.visita import entrar, es_visita

_PEDIDO = "auto_pedido"             # "abrir" | "forzar"
_ERROR = "auto_error"
_AVISO = "auto_aviso"
_VISTA_PREVIA = "auto_revision"
_IDIOMAS = {"es": "Español", "en": "English"}  # idioma: no
_SEGURIDAD = {"starttls": "STARTTLS (587)", "ssl": "SSL (465)", "ninguna": "Ninguna (servidor interno)"}

_CSS = """<style>
[class*="st-key-auto_paso_"]{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 20px!important;
  box-shadow:var(--shadow-md);margin:0 0 14px}
.auto-h{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.auto-h i{font-style:normal;width:28px;height:28px;border-radius:9px;display:grid;place-items:center;font-weight:800;font-size:14px;
  color:#fff!important;background:var(--vista)}
.auto-h b{font-family:var(--font-display,"Sora",sans-serif);font-size:17px;font-weight:800;color:var(--text)!important}
.auto-s{font-size:13.4px;color:var(--muted)!important;margin:4px 0 2px;line-height:1.5}
.auto-msj{overflow-wrap:anywhere;font-size:13.6px;line-height:1.55;color:var(--text)!important;background:var(--panel-2,rgba(148,163,184,.12));
  border:1px solid var(--line-soft,var(--line));border-left:4px solid var(--vista);border-radius:12px;padding:12px 14px;margin:2px 0 8px}
.auto-reg{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;font-size:13px}
.auto-reg span{color:var(--muted)!important;font-variant-numeric:tabular-nums;white-space:nowrap}
.auto-reg p{margin:0;color:var(--text)!important;line-height:1.45;overflow-wrap:anywhere}
[class*="st-key-auto_"] input::placeholder{opacity:.62!important;font-style:italic}
</style>"""


# ── Quién puede configurar ────────────────────────────────────────────────
def es_el_computador() -> bool:
    """¿Se abrió desde el mismo computador donde corre la app? Detrás de un servidor web intermedio no se puede saber,
    así que ahí la respuesta es no."""
    try:
        cabeceras = st.context.headers
        if cabeceras.get("X-Forwarded-For") or cabeceras.get("X-Real-Ip"):
            return False
        anfitrion = str(cabeceras.get("Host") or "localhost").rsplit(":", 1)[0].strip("[]")
        return anfitrion in {"localhost", "127.0.0.1", "::1"} and st.context.ip_address in (None, "127.0.0.1", "::1")
    except Exception:
        return False


def puede_configurar() -> bool:
    return not A.en_la_nube() and not es_visita() and es_el_computador()


# ── Abrir y actualizar ────────────────────────────────────────────────────
def pedir(forzar: bool = False) -> None:
    st.session_state[_PEDIDO] = "forzar" if forzar else "abrir"


def _soltar_rangos(viejo, nuevo, hoja: str) -> bool:
    """Los filtros por rango quedaron con los límites de los datos anteriores y dejarían por fuera justo lo que acaba de
    llegar. Un periodo que la persona eligió se respeta; «todo el archivo» vuelve a ser todo el archivo."""
    from core.filter_engine import periodo_recorta
    filtros, quitado = st.session_state.get("filters") or {}, False
    regla, clave = filtros.get("__date__"), f"period_filter_{hoja}"
    if isinstance(regla, dict):
        col, conservar = regla.get("column"), False
        if viejo is not None and nuevo is not None and col in viejo and col in nuevo and periodo_recorta(viejo[col], regla):
            fechas = nuevo[col].dropna()
            conservar = bool(len(fechas) and regla["start"].normalize() >= fechas.min().normalize()
                             and regla["end"].normalize() <= fechas.max().normalize())
            quitado = not conservar
        if not conservar:
            filtros.pop("__date__", None)
            st.session_state.pop(clave, None)
    for col in [c for c, r in filtros.items() if isinstance(r, dict) and r.get("op") in {"between", "date_between"}]:
        filtros.pop(col)
        quitado = True
    for k in list(st.session_state.keys()):
        if str(k).startswith("filter_") and str(k).endswith(("_desde", "_hasta", "_rango", "_vacios")):
            st.session_state.pop(k, None)
    return quitado


def _poner(d: dict) -> None:
    """Deja el libro abierto. Si ya estaba abierto el mismo, conserva la hoja y los filtros."""
    antes = st.session_state.get("workbook") or {}
    libro = d["libro"]
    libro["automatico"] = d["info"]
    mismo = (antes.get("automatico") or {}).get("fuente") == d["info"]["fuente"]
    hoja = st.session_state.get("active_sheet") if mismo else None
    quitado = False
    if hoja in libro["sheets"]:
        quitado = _soltar_rangos((antes["sheets"].get(hoja) or {}).get("processed"), libro["sheets"][hoja]["processed"], hoja)
    else:
        from ui.guia import _limpiar_filtros
        _limpiar_filtros()
        # El selector de hoja abre en la primera.
        libro["sheets"] = {d["hoja"]: libro["sheets"][d["hoja"]], **{k: v for k, v in libro["sheets"].items() if k != d["hoja"]}}
    st.session_state.workbook = libro
    if d["libros"]:
        st.session_state[CLAVE_LIBROS] = d["libros"]
        st.session_state[CLAVE_AJUSTES] = d["ajustes"]
        st.session_state[CLAVE_ERRORES] = d["errores"]
    else:
        olvidar()
    st.session_state["auto_guardado"] = _sello(libro)
    if mismo and not d["info"]["problema"]:
        st.session_state[_AVISO] = quitado


def atender(pantalla_de_carga) -> None:
    """Abre los datos automáticos si no hay nada abierto, o los vuelve a leer si cambiaron. Va arriba en app.py."""
    if es_visita() or A.en_la_nube():
        st.session_state.pop(_PEDIDO, None)
        return
    pedido = st.session_state.pop(_PEDIDO, None)
    if not pedido and not st.session_state.get("workbook") and not st.session_state.get(_ERROR):
        pedido = "abrir"
    if not pedido or not A.activo():
        return
    pantalla_de_carga(t("los datos automáticos"))
    try:
        d = A.leer(forzar=pedido == "forzar")
    except Exception as e:
        st.session_state[_ERROR] = str(e)
        pantalla_de_carga(None)
        return
    st.session_state.pop(_ERROR, None)
    _poner(d)
    st.session_state["armando"] = st.session_state.workbook["filename"]
    st.rerun()


# ── Lo que la persona decide se recuerda ──────────────────────────────────
def _sello(libro: dict) -> bytes:
    dec = A.decisiones_de(libro, st.session_state.get(CLAVE_AJUSTES), st.session_state.get("active_sheet"))
    return pickle.dumps(dec)


def recordar() -> None:
    libro = st.session_state.get("workbook")
    if not libro or not libro.get("automatico") or not puede_configurar():
        return
    sello = _sello(libro)
    if sello == st.session_state.get("auto_guardado"):
        return
    dec = pickle.loads(sello)
    # Una hoja que hoy no vino conserva lo suyo por si mañana vuelve.
    dec["hojas"] = {**{h: d for h, d in (A.decisiones().get("hojas") or {}).items() if h not in libro["sheets"]}, **dec["hojas"]}
    try:
        A.guardar_decisiones(dec)
        st.session_state["auto_guardado"] = sello
    except OSError:
        pass


# ── En el menú ────────────────────────────────────────────────────────────
def hace(iso: str) -> str:
    """«hace 5 minutos», «ayer a las 07:02», «el 03/01/2027»."""
    try:
        momento = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    ahora = datetime.now()
    minutos = int((ahora - momento).total_seconds() // 60)
    if minutos < 1:
        return t("hace un momento")
    if minutos < 60:
        return tn(minutos, "hace {n} minuto", "hace {n} minutos")
    dias = (ahora.date() - momento.date()).days
    if dias == 0:
        return t("hoy a las {hora}", hora=f"{momento:%H:%M}")
    if dias == 1:
        return t("ayer a las {hora}", hora=f"{momento:%H:%M}")
    return t("el {fecha}", fecha=fecha_corta(momento))


@st.fragment(run_every=60)
def _vigia() -> None:
    """Mira si el archivo cambió (sin leerlo) y, si cambió, pide que el panel se ponga al día."""
    info = (st.session_state.get("workbook") or {}).get("automatico")
    if not info:
        return
    ahora = A.huella_actual()
    if ahora and ahora != info["huella"] and ahora != st.session_state.get("auto_huella_vista"):
        # Un archivo guardado hace menos de 10 segundos puede estar a medio copiar o sincronizar.
        recien = datetime.now().timestamp() - max(h[2] for h in ahora) / 1e9
        if not 0 <= recien < 10:
            st.session_state["auto_huella_vista"] = ahora       # si no se deja leer, no insistir cada minuto
            pedir()
            st.rerun()
    st.caption(t("⏰ Se actualiza solo · archivo guardado {cuando}", cuando=hace(info["modificado"])))
    if info.get("problema"):
        st.warning(t("Sigues viendo la última lectura buena. La nueva no se pudo leer: {error}", error=info["problema"]))


def estado_lateral() -> None:
    """En el menú, debajo de la base abierta."""
    if es_visita() or not A.activo():
        return
    libro = st.session_state.get("workbook") or {}
    if libro.get("automatico"):
        _vigia()
        st.button(t("🔄 Actualizar ahora"), key="auto_ahora", width="stretch", on_click=pedir, args=(True,))
    elif libro:
        st.button(t("⏰ Volver a los datos automáticos"), key="auto_volver", width="stretch", on_click=pedir)


def avisar_cambio() -> None:
    """Un aviso corto cuando el panel se acaba de poner al día."""
    if _AVISO in st.session_state:
        quitado = st.session_state.pop(_AVISO)
        st.toast(t("Datos actualizados.") + (" " + t("Quité los rangos que tenías filtrados para que entre lo nuevo.") if quitado else ""), icon="⏰")


# ── Sin archivo abierto ───────────────────────────────────────────────────
def tarjeta_inicio() -> None:
    if es_visita() or A.en_la_nube():
        return
    error = st.session_state.get(_ERROR)
    if error:
        st.error(t("No se pudieron abrir los datos automáticos: {error}", error=error))
        st.button(t("Intentar otra vez"), key="auto_reintentar", on_click=_reintentar)
    if puede_configurar():
        with st.expander(t("⏰ ¿El archivo cambia seguido? Que el panel lo abra solo"), expanded=bool(error)):
            st.markdown(_CSS, unsafe_allow_html=True)
            _formulario_fuente("ini")


def _reintentar() -> None:
    st.session_state.pop(_ERROR, None)
    pedir()


# ── 1 · De dónde salen los datos ──────────────────────────────────────────
def _encontrado(ruta: str, modo: str) -> tuple[bool, str]:
    try:
        rutas = F.archivos_usados(ruta, modo)
    except (OSError, ValueError) as e:
        return False, str(e)
    ultimo = max(rutas, key=lambda r: r.stat().st_mtime)
    cuando = hace(datetime.fromtimestamp(ultimo.stat().st_mtime).isoformat())
    if len(rutas) == 1:
        return True, t("Encontré **{archivo}**, guardado {cuando}.", archivo=ultimo.name, cuando=cuando)
    return True, t("Encontré **{n} archivos** para unir. El más nuevo es **{archivo}**, guardado {cuando}.",
                   n=len(rutas), archivo=ultimo.name, cuando=cuando)


def _usar_sugerida(clave: str) -> None:
    st.session_state[f"auto_ruta_{clave}"] = st.session_state[f"auto_sug_{clave}"] or ""


def _activar(ruta: str, modo: str) -> None:
    from ui.memoria import pasar_al_computador
    cfg = A.config()
    cfg["fuente"] = {"activa": True, "ruta": str(F.ruta_de(ruta)), "modo": modo}
    cfg["avisos"]["idioma"] = cfg["avisos"]["idioma"] or idioma()
    A.guardar_config(cfg)
    pasar_al_computador()          # las alertas que ya había en la sesión pasan al computador: los avisos las leen de ahí
    st.session_state.pop(_ERROR, None)
    pedir()
    if st.session_state.get("workbook"):
        ir_a(VISTA_AUTOMATICO)


def _dejar() -> None:
    cfg = A.config()
    cfg["fuente"]["activa"] = False
    A.guardar_config(cfg)
    (st.session_state.get("workbook") or {}).pop("automatico", None)


def _formulario_fuente(clave: str) -> None:
    fuente = A.config()["fuente"]
    st.markdown(f'<p class="auto-s">{t("Sirve cualquier carpeta de este computador. Las de OneDrive y SharePoint también, si están sincronizadas: son las que ves en el Explorador de archivos.")}</p>', unsafe_allow_html=True)
    if f"auto_ruta_{clave}" not in st.session_state:
        st.session_state[f"auto_ruta_{clave}"] = fuente["ruta"]
    ruta = st.text_input(t("Carpeta o archivo"), key=f"auto_ruta_{clave}", placeholder=t("p. ej. {ejemplo}", ejemplo=r"C:\OneDrive\Excel"),
                         help=t("En el Explorador: clic derecho en la carpeta › «Copiar como ruta», y pégala aquí."))
    if st.session_state.get("auto_sugeridas") is None:
        if st.button(t("🔎 Buscar mis carpetas de OneDrive y SharePoint"), key=f"auto_buscar_{clave}"):
            with st.spinner(t("Buscando carpetas con Excel…")):
                st.session_state["auto_sugeridas"] = A.carpetas_sugeridas()
            st.rerun()
    elif st.session_state["auto_sugeridas"]:
        st.selectbox(t("Carpetas encontradas"), st.session_state["auto_sugeridas"], index=None, key=f"auto_sug_{clave}",
                     on_change=_usar_sugerida, args=(clave,), placeholder=t("Elige una…"))
    else:
        st.caption(t("No encontré carpetas de OneDrive o SharePoint con Excel en este computador. Pega la ruta arriba."))
    modos = {F.RECIENTE: t("El archivo más nuevo"), F.TODOS: t("Todos los archivos, unidos en una base")}
    modo = st.radio(t("Si es una carpeta, leer"), list(modos), format_func=modos.get, key=f"auto_modo_{clave}", horizontal=True,
                    index=list(modos).index(fuente["modo"]) if fuente["modo"] in modos else 0,
                    help=t("El más nuevo: cuando cada día llega el archivo completo. Todos: cuando cada mes, las metas o la "
                           "estructura vienen en su propio archivo."))
    bien, texto = _encontrado(ruta, modo) if ruta.strip() else (False, "")
    if texto:
        (st.success if bien else st.warning)(texto)
    st.caption(t("Quien abra este panel, también desde otro computador de la red, verá estos datos."))
    igual = fuente["activa"] and bien and (str(F.ruta_de(ruta)), modo) == (fuente["ruta"], fuente["modo"])
    a, b = st.columns(2)
    a.button(t("✓ Ya se abre sola") if igual else t("Abrir siempre esta carpeta"), key=f"auto_activar_{clave}", type="primary",
             width="stretch", disabled=not bien or igual, on_click=_activar, args=(ruta, modo))
    if fuente["activa"]:
        b.button(t("Dejar de abrirla sola"), key=f"auto_dejar_{clave}", width="stretch", on_click=_dejar)


# ── 2 · A dónde llegan los avisos ─────────────────────────────────────────
def _guardar_canal(canal: str, campos: dict) -> None:
    cfg = A.config()
    cfg["avisos"][canal] |= {k: st.session_state[v] for k, v in campos.items()}
    A.guardar_config(cfg)
    st.session_state["auto_msj_canal"] = (canal, "bien", t("Guardado."))


def _guardar_clave(canal: str, variable: str, widget: str) -> None:
    valor = str(st.session_state.get(widget) or "").strip()
    if not valor:
        return
    try:
        E.guardar_secreto(variable, valor)
    except OSError as e:
        st.session_state["auto_msj_canal"] = (canal, "mal", t("Windows no dejó guardar la clave: {error}", error=e))
    else:
        st.session_state["auto_msj_canal"] = (canal, "bien", t("Clave guardada en tu usuario de Windows."))
    st.session_state[widget] = ""          # que no quede escrita en la sesión


def _probar(canal: str) -> None:
    cfg = A.config()
    try:
        with en_idioma(cfg["avisos"]["idioma"] or idioma()):
            msj = AV.mensaje_de_prueba()
        AV.enviar(canal, msj, cfg)
    except E.ErrorDeEnvio as e:
        st.session_state["auto_msj_canal"] = (canal, "mal", str(e))
    else:
        st.session_state["auto_msj_canal"] = (canal, "bien", t("Mensaje de prueba enviado. Revisa que haya llegado."))


def _clave(canal: str, variable: str, etiqueta: str, ayuda: str) -> None:
    hay = bool(E.secreto(variable))
    if E.se_puede_guardar_secreto():
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        widget = f"auto_clave_{canal}"
        a.text_input(etiqueta, type="password", key=widget, help=ayuda, autocomplete="new-password",
                     placeholder=t("✓ Ya está guardada: escribe otra para cambiarla") if hay else "")
        b.button(t("Guardar clave"), key=f"auto_guardar_clave_{canal}", width="stretch", on_click=_guardar_clave,
                 args=(canal, variable, widget))
        st.caption(t("Queda en tu usuario de este computador (variable {variable}), no en los archivos de la app.", variable=variable))
    else:
        st.caption((t("✓ Clave encontrada en la variable {variable}.", variable=variable) if hay else
                    t("Pon la clave en la variable de entorno {variable} y reinicia la app.", variable=variable)) + " " + ayuda)


def _pie_canal(canal: str, campos: dict, cfg: dict) -> None:
    falta = AV.falta(canal, cfg)
    a, b = st.columns(2)
    a.button(t("Guardar"), key=f"auto_guardar_{canal}", type="primary", width="stretch", on_click=_guardar_canal,
             args=(canal, campos))
    b.button(t("Enviar mensaje de prueba"), key=f"auto_probar_{canal}", width="stretch", disabled=bool(falta), help=falta,
             on_click=_probar, args=(canal,))
    msj = st.session_state.get("auto_msj_canal")
    if msj and msj[0] == canal:
        (st.success if msj[1] == "bien" else st.error)(msj[2])
        st.session_state.pop("auto_msj_canal")


def _correo(cfg: dict) -> None:
    c = cfg["avisos"]["correo"]
    st.toggle(t("Avisar por correo"), value=c["activo"], key="auto_co_activo")
    st.text_input(t("Para (separa varios con coma)"), value=c["para"], key="auto_co_para", placeholder=t("p. ej. {ejemplo}", ejemplo="gerencia@empresa.com"))
    a, b = st.columns(2)
    a.text_input(t("Cuenta que envía"), value=c["remitente"], key="auto_co_remitente", placeholder=t("p. ej. {ejemplo}", ejemplo="reportes@empresa.com"))
    b.text_input(t("Servidor de correo"), value=c["servidor"], key="auto_co_servidor",
                 help=t("Microsoft 365: smtp.office365.com. Gmail: smtp.gmail.com. Otro: pregúntalo a IT."))
    a.selectbox(t("Seguridad"), list(_SEGURIDAD), index=list(_SEGURIDAD).index(c["seguridad"]) if c["seguridad"] in _SEGURIDAD else 0,
                format_func=lambda k: t(_SEGURIDAD[k]), key="auto_co_seguridad")
    b.number_input(t("Puerto"), value=int(c["puerto"]), min_value=1, max_value=65535, step=1, key="auto_co_puerto")
    _clave("correo", E.CLAVE_CORREO, t("Clave de esa cuenta"),
           t("Con verificación en dos pasos usa una «contraseña de aplicación», no la de siempre."))
    _pie_canal("correo", {"activo": "auto_co_activo", "para": "auto_co_para", "remitente": "auto_co_remitente",
                          "servidor": "auto_co_servidor", "seguridad": "auto_co_seguridad", "puerto": "auto_co_puerto"}, cfg)


def _teams(cfg: dict) -> None:
    st.toggle(t("Avisar en un canal de Teams"), value=cfg["avisos"]["teams"]["activo"], key="auto_te_activo")
    st.markdown(t("1. En Teams, en el canal: **⋯ › Flujos de trabajo**.\n2. Elige la plantilla que publica en el canal cuando "
                  "se recibe un **webhook**.\n3. Copia la dirección que te da al final y pégala aquí."))
    _clave("teams", E.CLAVE_TEAMS, t("Dirección del canal (https://…)"),
           t("Trátala como una clave: quien la tenga puede publicar en ese canal."))
    _pie_canal("teams", {"activo": "auto_te_activo"}, cfg)


def _whatsapp(cfg: dict) -> None:
    c = cfg["avisos"]["whatsapp"]
    st.info(t("Para que llegue solo, la empresa necesita una cuenta de **WhatsApp Business** en Meta con una plantilla aprobada "
              "que tenga un único campo, por ejemplo «Aviso del panel: {{1}}». Meta cobra estos mensajes. Mientras tanto, el "
              "botón «Abrir en WhatsApp» de abajo lo deja escrito y tú eliges a quién mandarlo."))
    st.toggle(t("Avisar por WhatsApp"), value=c["activo"], key="auto_wa_activo")
    st.text_input(t("Números, con el indicativo del país"), value=c["para"], key="auto_wa_para", placeholder=t("p. ej. {ejemplo}", ejemplo="573001234567"))
    a, b, d = st.columns([2, 2, 1])
    a.text_input(t("Identificador del teléfono"), value=c["telefono_id"], key="auto_wa_id",
                 help=t("«Phone number ID» en el panel de desarrolladores de Meta. No es el número."))
    b.text_input(t("Nombre de la plantilla"), value=c["plantilla"], key="auto_wa_plantilla")
    d.text_input(t("Idioma de la plantilla"), value=c["lengua"], key="auto_wa_lengua", help="es · es_CO · en · en_US")
    _clave("whatsapp", E.CLAVE_WHATSAPP, t("Clave de acceso (token)"), t("El token permanente de la app de Meta."))
    _pie_canal("whatsapp", {"activo": "auto_wa_activo", "para": "auto_wa_para", "telefono_id": "auto_wa_id",
                            "plantilla": "auto_wa_plantilla", "lengua": "auto_wa_lengua"}, cfg)


def _guardar_general() -> None:
    cfg = A.config()
    cfg["avisos"] |= {"idioma": st.session_state["auto_idioma"], "detalle": st.session_state["auto_detalle"],
                      "enlace": st.session_state["auto_enlace"].strip()}
    A.guardar_config(cfg)


def _mensaje_ejemplo(df, schema, metrica, cfg: dict) -> tuple[dict | None, bool]:
    """(el aviso que saldría con lo que hay abierto, si usa las reglas propias). Con alertas sugeridas cuando no hay."""
    from core.historial import mes_txt
    from core.mis_alertas import evaluar, sugerencias
    from ui.memoria import analisis, memoria
    r = analisis(df, schema, metrica)
    propias = [a for a in memoria().get("alertas") or [] if a.get("activa", True)]
    info = (st.session_state.workbook or {}).get("automatico") or {}
    with en_idioma(cfg["avisos"]["idioma"] or idioma()):
        mes = str((r.get("contexto") or {}).get("mes_b") or "")
        nov = AV.novedades(evaluar(propias or sugerencias(r), r), {}, mes)
        if not nov["casos"]:
            return None, bool(propias)
        return AV.mensaje(nov, mes_txt(mes) if mes else "", str(st.session_state.workbook["filename"]), info.get("modificado", ""),
                          cfg["avisos"]["detalle"], cfg["avisos"]["enlace"]), bool(propias)


def _ver_mensaje(msj: dict | None, propias: bool) -> None:
    st.markdown(P.titulo(t("Así llegaría"), t("con tus alertas y los datos de hoy") if propias else
                         t("ejemplo con alertas sugeridas: crea las tuyas en «🔔 Mis alertas»")), unsafe_allow_html=True)
    if msj is None:
        st.caption(t("Con los datos de hoy no saltó ninguna alerta, así que no llegaría nada."))
        return
    st.markdown(f'<div class="auto-msj">{html.escape(msj["texto"]).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
    st.link_button(t("Abrir en WhatsApp"), AV.enlace_whatsapp(msj), help=t("Lo deja escrito; tú eliges a quién y lo envías."))


# ── 3 · Cuándo se revisa ──────────────────────────────────────────────────
def _programar() -> None:
    hora = st.session_state["auto_hora"]
    cfg = A.config()
    cfg["tarea"] = {"hora": f"{hora:%H:%M}", "dias": st.session_state["auto_dias"], "cada_hora": st.session_state["auto_cada_hora"]}
    A.guardar_config(cfg)
    try:
        T.crear(cfg["tarea"]["hora"], cfg["tarea"]["dias"], cfg["tarea"]["cada_hora"])
    except ValueError as e:
        st.session_state["auto_msj_tarea"] = ("mal", str(e))
    else:
        st.session_state["auto_msj_tarea"] = ("bien", t("Listo: Windows lo hará solo, aunque la app esté cerrada."))


def _desprogramar() -> None:
    try:
        T.borrar()
    except ValueError as e:
        st.session_state["auto_msj_tarea"] = ("mal", str(e))


def _revisar(mandar: bool) -> None:
    with st.spinner(t("Revisando los datos y tus alertas…")):
        try:
            r = AV.correr(mandar)
        except Exception as e:
            r = {"estado": "mal", "resumen": str(e)}
    st.session_state[_VISTA_PREVIA] = (r["estado"], r["resumen"])


def _frase_horario(tarea: dict) -> str:
    dias = t("de lunes a viernes") if tarea["dias"] == "habiles" else t("todos los días")
    if tarea["cada_hora"]:
        return t("{dias}, cada hora desde las {hora}", dias=dias, hora=tarea["hora"])
    return t("{dias} a las {hora}", dias=dias, hora=tarea["hora"])


def _paso_horario(cfg: dict, programada) -> None:
    tarea = cfg["tarea"]
    a, b, c = st.columns([1, 1.4, 1.6], vertical_alignment="bottom")
    a.time_input(t("Hora"), value=time.fromisoformat(tarea["hora"]), key="auto_hora", step=1800)
    dias = {"habiles": t("De lunes a viernes"), "todos": t("Todos los días")}
    b.selectbox(t("Días"), list(dias), index=list(dias).index(tarea["dias"]), format_func=dias.get, key="auto_dias")
    c.checkbox(t("Y seguir cada hora hasta las 7 p. m."), value=tarea["cada_hora"], key="auto_cada_hora",
               help=t("Solo llega lo nuevo, así que revisar más seguido no repite mensajes."))
    if T.disponible():
        a, b = st.columns(2)
        a.button(t("Cambiar el horario") if programada else t("Programar en este computador"), key="auto_programar",
                 type="secondary" if programada else "primary", width="stretch", on_click=_programar)
        if programada:
            b.button(t("Quitar la revisión automática"), key="auto_desprogramar", width="stretch", on_click=_desprogramar)
        st.caption(t("Crea una tarea de Windows a tu nombre. El computador debe estar encendido y con tu sesión iniciada; si "
                     "estaba apagado a esa hora, lo hace al encenderse."))
    else:
        st.caption(t("En este sistema prográmalo con cron. Por ejemplo, de lunes a viernes a las 7:00:"))
        st.code(f'0 7 * * 1-5 "{sys.executable}" "{T.PROGRAMA}"', language=None)
    msj = st.session_state.pop("auto_msj_tarea", None)
    if msj:
        (st.success if msj[0] == "bien" else st.error)(msj[1])


# ── Lo que ha pasado ──────────────────────────────────────────────────────
def _registro() -> None:
    filas = A.registro()
    if not filas:
        st.caption(t("Todavía no hay nada: aquí queda cada lectura y cada aviso."))
        return
    marcas = {"bien": "🟢", "alerta": "🔔", "mal": "🔴"}
    cuerpo = ""
    for f in filas[:30]:
        campos = {k: t(v) if k == "canal" else v for k, v in (f.get("campos") or {}).items()}
        try:
            texto = t(f["texto"], **campos)
        except (KeyError, IndexError, ValueError):
            texto = f["texto"]
        cuerpo += f'<span>{marcas.get(f.get("tipo"), "")} {html.escape(hace(f.get("cuando")))}</span><p>{html.escape(texto)}</p>'
    st.markdown(f'<div class="auto-reg">{cuerpo}</div>', unsafe_allow_html=True)


# ── La pantalla ───────────────────────────────────────────────────────────
def _titulo(n: int, texto: str, sub: str) -> None:
    st.markdown(f'<div class="auto-h"><i>{n}</i><b>{html.escape(texto)}</b></div><p class="auto-s">{html.escape(sub)}</p>',
                unsafe_allow_html=True)


def _como_funciona() -> None:
    """Cuando aquí no se puede configurar (la nube, una visita, otro computador): qué hace, para saber si sirve."""
    P.grilla([P.tarjeta(t("Qué hace"), P.acciones([
        {"titulo": t("Abre los datos sola"), "texto": t("Eliges una carpeta, también de OneDrive o SharePoint, y el panel amanece con el último archivo.")},
        {"titulo": t("Repite tus correcciones"), "texto": t("Lo que arreglaste o dejaste fuera se aplica otra vez al archivo nuevo.")},
        {"titulo": t("Avisa lo que importa"), "texto": t("Cuando salta una de tus alertas, llega por correo, Teams o WhatsApp. Cada caso, una vez al mes.")},
    ]), ancha=True)])


def render_automatico(df, schema, metrica=None) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    cfg = A.config() if puede_configurar() else A._mezclar(A.POR_DEFECTO, {})
    ceja = t("Automático · que trabaje sola")
    if not puede_configurar():
        if A.en_la_nube():
            texto = t("Esta versión está en internet y no alcanza las carpetas de tu computador. Instala la app en un computador o servidor de la empresa para usarla.")
        elif es_visita():
            texto = t("Estás probando con datos inventados. Para configurarla con tus archivos, entra.")
        else:
            texto = t("Se configura desde el computador donde está instalada la app, abriéndola ahí mismo.")
        st.markdown(P.conclusion(ceja, t("El panel puede abrir los datos solo y avisarte cuando algo se sale de lo que pediste."),
                                 texto, "info"), unsafe_allow_html=True)
        if es_visita():
            st.button(t("Usar mis archivos →"), key="auto_entrar", on_click=entrar)
        _como_funciona()
        msj, propias = _mensaje_ejemplo(df, schema, metrica, cfg)
        _ver_mensaje(msj, propias)
        return

    activo, libro = A.activo(), st.session_state.workbook or {}
    info = libro.get("automatico") or {}
    canales = [c for c in AV.canales_activos(cfg) if not AV.falta(c, cfg)]
    programada = T.existe() if activo else False
    n_reglas = len(AV.reglas_guardadas()) if activo else 0
    nombres = unir_lista(t(AV.CANALES[c]) for c in canales)
    if not activo:
        estado, titular = "info", t("Hoy subes el archivo a mano. Elige una carpeta y el panel se pondrá al día solo.")
        texto = t("Son tres pasos: la carpeta, a dónde llegan los avisos y a qué hora. El primero ya sirve por sí solo.")
    elif info.get("problema"):
        estado, titular = "mal", t("La última versión del archivo no se pudo leer: sigues viendo la anterior.")
        texto = info["problema"]
    elif canales and programada and n_reglas:
        estado, titular = "bien", t("Todo funciona solo: el panel se actualiza y los avisos llegan por **{canales}**.", canales=nombres)
        texto = t("Se revisa {horario}. Solo llega lo nuevo.", horario=_frase_horario(cfg["tarea"]))
    else:
        estado, titular = "bien", t("El panel ya abre los datos solo y se pone al día cuando el archivo cambia.")
        faltan = ([] if canales else [t("decir a dónde llegan los avisos")]) + ([] if n_reglas else [t("crear una alerta")]) + (
            [] if programada else [t("programar la hora")])
        texto = t("Para que además te avise, falta {pasos}.", pasos=unir_lista(faltan))
    st.markdown(P.conclusion(ceja, titular, texto, estado), unsafe_allow_html=True)
    st.markdown(P.cifras([
        {"etiqueta": t("Archivo"), "valor": (info["archivos"][0] if len(info["archivos"]) == 1 else t("{n} archivos", n=len(info["archivos"]))) if info else "—",
         "nota": t("guardado {cuando}", cuando=hace(info["modificado"])) if info else t("sin carpeta elegida"), "tono": "bien" if info else ""},
        {"etiqueta": t("Última lectura"), "valor": hace(info["leido"]) if info else "—", "nota": t("se mira cada minuto") if info else ""},
        {"etiqueta": t("Alertas que vigila"), "valor": str(n_reglas), "nota": t("las de «🔔 Mis alertas»"), "tono": "bien" if n_reglas else ""},
        {"etiqueta": t("Avisos"), "valor": nombres or "—", "nota": _frase_horario(cfg["tarea"]) if programada else t("sin horario todavía"),
         "tono": "bien" if canales and programada else ""},
    ]), unsafe_allow_html=True)

    with st.container(key="auto_paso_1"):
        _titulo(1, t("De dónde salen los datos"), t("El archivo original no se toca: solo se lee."))
        _formulario_fuente("vista")
        if info.get("correcciones_fallidas"):
            st.warning(t("{n} correcciones no se pudieron repetir: el archivo nuevo ya no trae esas columnas.", n=info["correcciones_fallidas"]))
    with st.container(key="auto_paso_2"):
        _titulo(2, t("A dónde llegan los avisos"), t("Elige uno o varios. De tus archivos solo sale el texto del aviso, nunca los registros."))
        correo, teams, wa = st.tabs([t("✉️ Correo"), t("👥 Teams"), t("💬 WhatsApp")])
        with correo:
            _correo(cfg)
        with teams:
            _teams(cfg)
        with wa:
            _whatsapp(cfg)
        st.divider()
        a, b = st.columns([1, 2])
        a.selectbox(t("Idioma de los avisos"), list(_IDIOMAS), index=list(_IDIOMAS).index(cfg["avisos"]["idioma"] or idioma()),
                    format_func=_IDIOMAS.get, key="auto_idioma", on_change=_guardar_general)
        b.text_input(t("Dirección del panel (opcional)"), value=cfg["avisos"]["enlace"], key="auto_enlace", on_change=_guardar_general,
                     placeholder=t("p. ej. {ejemplo}", ejemplo="http://192.168.1.20:8501"), help=t("Pone en el aviso un botón para abrirlo."))
        st.toggle(t("Incluir nombres y cifras"), value=cfg["avisos"]["detalle"], key="auto_detalle", on_change=_guardar_general,
                  help=t("Apagado, el aviso solo dice cuántos casos hay, y los nombres se ven en el panel."))
        msj, propias = _mensaje_ejemplo(df, schema, metrica, cfg)
        _ver_mensaje(msj, propias)
        st.button(t("🔔 Crear o cambiar mis alertas"), key="auto_ir_alertas", on_click=ir_a, args=(VISTA_ALERTAS,))
    with st.container(key="auto_paso_3"):
        _titulo(3, t("Cuándo se revisa"), t("El panel abierto se actualiza siempre. Esto es para que revise y avise con la app cerrada."))
        if not activo:
            st.caption(t("Primero elige la carpeta en el paso 1."))
        else:
            _paso_horario(cfg, programada)
            a, b = st.columns(2)
            if a.button(t("Revisar sin enviar"), key="auto_revisar", width="stretch", help=t("Dice qué avisaría ahora mismo.")):
                _revisar(False)
            if b.button(t("Revisar y avisar ahora"), key="auto_avisar", width="stretch", disabled=not canales,
                        help=None if canales else t("Primero activa un canal en el paso 2.")):
                _revisar(True)
            revision = st.session_state.get(_VISTA_PREVIA)
            if revision:
                {"bien": st.success, "alerta": st.info, "mal": st.error}[revision[0]](revision[1])
    with P.detalle("🕒 Lo que ha pasado"):
        _registro()
