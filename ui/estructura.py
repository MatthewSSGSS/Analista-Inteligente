"""🏢 Estructura: cómo va cada jefe, supervisor, agente y punto de venta.

Es la vista de la Estructura comercial (`core/estructura.py`): se suben
varios archivos —estructura, puntos, metas, ventas— en «🧰 Herramientas
avanzadas», se cruzan solos y la tabla cruzada pasa a ser el archivo activo
del Análisis Completo. Esta vista recibe esa tabla YA filtrada por la barra
lateral (el único motor de filtros) y la recorre por niveles:

- se elige un nivel y a alguien (buscando por nombre, código o cédula);
- se ve su cadena de mando hacia arriba —todas, si depende de dos jefes—,
  cómo va contra la meta y contra lo que debería llevar hoy, y lo que tiene
  debajo con semáforo; un clic en una fila baja a ese nivel.

La selección vive fuera de los widgets (`estructura_seleccion`) porque la
barra de vistas solo dibuja la vista activa y Streamlit borra el estado de
los widgets que no se dibujaron (ver ui/layouts/tabs.py).
"""
from __future__ import annotations

from core.idioma import fecha_corta, pct, t
from core.consolidar import SIN_CRUCE

from core.diagnostics import miles
import html
import traceback

import pandas as pd
import streamlit as st

from core import estructura as E
from core.loader import load_workbook
from core.territorio import cifra
from ui.components.cards import kpi_card
from ui.components.section import decision_strip, section_header
from ui.layouts.tabs import VISTA_ESTRUCTURA, ir_a

_CLAVE_RES = "estructura_resultado"
_CLAVE_LIBROS = "estructura_libros"
_CLAVE_AJUSTES = "estructura_ajustes"
_CLAVE_ERROR = "estructura_error"
_CLAVE_SEL = "estructura_seleccion"      # {"nivel": ..., "nodo": ... | None}
_W_NIVEL = "estructura_w_nivel"
_W_NODO = "estructura_w_nodo"
_TODOS = "— Todos —"


# ── Barra lateral: subir y cruzar ─────────────────────────────────────────
def cruzar_libros(libros: list[dict], ajustes: dict) -> None:
    """Cruza y deja el resultado como archivo activo del panel."""
    res = E.cruzar(libros, ajustes)
    st.session_state[_CLAVE_LIBROS] = libros
    st.session_state[_CLAVE_AJUSTES] = ajustes
    st.session_state[_CLAVE_RES] = res
    st.session_state[_CLAVE_ERROR] = None
    st.session_state.workbook = E.libro_unificado(res)
    st.session_state.filters = {}
    nivel = "jefe" if "jefe" in res["niveles"] else res["niveles"][0]
    _seleccionar(nivel, None)
    ir_a(VISTA_ESTRUCTURA)


def render_cargador_estructura() -> None:
    """Bloque de «🧰 Herramientas avanzadas»: varios archivos → un cruce."""
    st.markdown(f'<p class="sidebar-section-label">{t("🏢 Estructura comercial")}</p>', unsafe_allow_html=True)
    st.caption(t("Sube los archivos del equipo (estructura, puntos de venta, metas, ventas…): se cruzan solos "
               "por código, cédula y nombre, y el resultado se abre en el panel."))
    subidas = st.file_uploader(
        t("Archivos a cruzar"), type=["xlsx", "xls", "xlsb", "xlsm", "csv"], accept_multiple_files=True,
        key="estructura_uploads",
        help=t("Pueden ser 2, 4 o los que sean, cada uno con sus propias columnas."),
    )
    if subidas and st.button(t("Cruzar archivos"), width="stretch", key="estructura_cruzar_btn"):
        with st.spinner(t("Leyendo los archivos y cruzándolos…")):
            try:
                cruzar_libros([load_workbook(f) for f in subidas], {})
            except Exception as exc:
                st.session_state[_CLAVE_ERROR] = (str(exc), traceback.format_exc())
            else:
                st.rerun()
    res = st.session_state.get(_CLAVE_RES)
    if res and (st.session_state.get("workbook") or {}).get("estructura"):
        st.success(t("Cruce abierto · {n} archivos · ver «{vista}»", n=len(res["archivos"]), vista=t(VISTA_ESTRUCTURA)))
    error = st.session_state.get(_CLAVE_ERROR)
    if error:
        st.error(t("No se pudieron cruzar los archivos: {error}", error=error[0]))
        with st.expander(t("Detalle técnico (cópialo si necesitas ayuda)")):
            st.code(error[1], language=None)


# ── Selección (fuera de los widgets) ──────────────────────────────────────
def _seleccionar(nivel: str, nodo) -> None:
    """Cambia la selección. Pensada para callbacks: escribe también las
    claves de los widgets, cosa que Streamlit solo permite antes de dibujarlos."""
    st.session_state[_CLAVE_SEL] = {"nivel": nivel, "nodo": nodo}
    st.session_state[_W_NIVEL] = nivel
    st.session_state[f"{_W_NODO}_{nivel}"] = nodo if nodo is not None else _TODOS


def _al_elegir_fila(clave_tabla: str, nivel: str, nodos: list) -> None:
    filas = (st.session_state.get(clave_tabla) or {}).get("selection", {}).get("rows", [])
    if filas and filas[0] < len(nodos):
        _seleccionar(nivel, nodos[filas[0]])


# ── Formato ───────────────────────────────────────────────────────────────
def _nombre(nivel: str) -> str:
    """«jefe», «supervisor»… pero «PDV» se queda en mayúsculas."""
    return t(E.ETIQUETAS[nivel]) if nivel == "pdv" else t(E.ETIQUETAS[nivel]).lower()


def _pct(v) -> str:
    return "—" if v is None or pd.isna(v) else pct(v * 100, decimales=0)


def _num(v) -> str:
    return "—" if v is None or pd.isna(v) else cifra(float(v))


def _tono(fila: dict, c) -> str:
    cu = fila.get("Cumplimiento")
    if cu is None or pd.isna(cu):
        return "neutral"
    ref = c["esperado"] if c else 1.0
    return "positive" if cu >= ref else "negative"


_CSS = """
<style>
.estr-rutas{display:flex;flex-direction:column;gap:6px;margin:2px 0 14px}
.estr-ruta{display:flex;flex-wrap:wrap;align-items:center;gap:6px;font-size:13px;color:var(--muted)}
.estr-paso{background:var(--panel-2);border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:var(--text)}
.estr-paso small{color:var(--muted);margin-right:4px;font-size:10.5px;text-transform:uppercase;letter-spacing:.06em}
.estr-paso.actual{border-color:var(--accent,var(--red));font-weight:750}
.estr-sep{opacity:.5}
.estr-datos{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px;font-size:12.5px}
.estr-datos span{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:4px 10px}
.estr-datos b{color:var(--muted);font-weight:700;margin-right:4px}
</style>
"""


# ── La vista ──────────────────────────────────────────────────────────────
def render_estructura(df: pd.DataFrame, res: dict | None) -> None:
    """`df` es la tabla cruzada con los filtros de la barra lateral ya aplicados."""
    if not res:
        st.info(t('Sube los archivos en «🧰 Herramientas avanzadas › 🏢 Estructura comercial» para empezar.'))
        return
    st.markdown(_CSS, unsafe_allow_html=True)
    niveles = [n for n in res["niveles"] if E.columna(n) in df.columns]
    if not niveles or df.empty:
        st.info(t('Con los filtros actuales no queda nadie de la estructura a la vista.'))
        return

    medidas = [m for m in (res.get("medidas") or []) if m in df.columns]
    principal = E.medida_principal(res)
    c = E.corte(df, res, principal)
    subtitulo = t('{valor1} archivos cruzados', valor1=len(res['archivos']))
    if c:
        subtitulo += t(' · datos al {fecha} (día {dia} de {dias_mes})',
            fecha=fecha_corta(c['fecha']),
            dia=c['dia'],
            dias_mes=c['dias_mes'])
    _conclusion_estructura(df, res, niveles, principal, c, subtitulo)

    _avisos(res)
    _lo_que_entendi(res)
    if c and c["varios_meses"]:
        st.caption(t(
            'Los archivos traen varios meses: el cumplimiento se mide sobre {fecha:%m/%Y}, el mes de los '
            'datos más recientes (la meta es mensual).',
            fecha=c['fecha']))

    medida = principal
    if len(medidas) > 1:
        medida = st.selectbox(t('Medir por'), medidas, index=medidas.index(principal) if principal in medidas else 0,
                              key="estructura_medida",
                              help=t('La meta se compara contra esta medida.'))
    if not medidas:
        st.caption(t('Los archivos no traen una columna de resultados (ventas, avance…): se muestran solo metas.'))

    # Selección guardada → valores iniciales de los widgets.
    sel = st.session_state.get(_CLAVE_SEL) or {}
    nivel_def = sel.get("nivel") if sel.get("nivel") in niveles else ("jefe" if "jefe" in niveles else niveles[0])
    if st.session_state.get(_W_NIVEL) not in niveles:
        st.session_state[_W_NIVEL] = nivel_def
    col_n, col_b = st.columns([1.3, 2])
    with col_n:
        nivel = st.radio(t('Ver'), niveles, key=_W_NIVEL, horizontal=True, format_func={n: t(E.ETIQUETAS[n]) for n in niveles}.__getitem__)
    nodos = E.nodos_de(df, nivel)
    codigos = res.get("codigos", {}).get(nivel, {})
    clave_nodo = f"{_W_NODO}_{nivel}"
    opciones = [_TODOS] + nodos
    if st.session_state.get(clave_nodo) not in opciones:
        guardado = sel.get("nodo") if sel.get("nivel") == nivel else None
        st.session_state[clave_nodo] = guardado if guardado in nodos else _TODOS
    with col_b:
        nodo = st.selectbox(
            t('Buscar {valor1}', valor1=_nombre(nivel)), opciones, key=clave_nodo,
            format_func={n: (t(_TODOS) if n == _TODOS else t(SIN_CRUCE) if n == SIN_CRUCE else
                               n if not codigos.get(n) or codigos[n] == n else f"{n} · {codigos[n]}")
                         for n in opciones}.__getitem__,
            help=t('Escribe parte del nombre, el código o la cédula.'),
        )
    nodo = None if nodo == _TODOS else nodo
    st.session_state[_CLAVE_SEL] = {"nivel": nivel, "nodo": nodo}

    if nodo is None:
        _panorama(df, res, nivel, medida, c)
    else:
        _ficha(df, res, nivel, nodo, medida)
    _metas_sugeridas_ui(df, res, medida)
    _descargar_informe(df, res, medida)


def _conclusion_estructura(df, res, niveles, medida, c, subtitulo) -> None:
    """La conclusión de la estructura (plantilla de lectura): cómo va el total contra la meta y contra lo que
    debería llevar hoy, y cuántos del primer nivel van atrasados (sobre TODOS los de ese nivel)."""
    from ui.components import plantilla as P
    P.estilos()
    cadena = " › ".join(t(E.ETIQUETAS[n]) for n in niveles)
    real, meta = E.total_real(df, res, medida, c), E.meta_total(df, res)
    cu = real / meta if real is not None and meta else None
    resumen = E.resumen_por_nivel(df, res, niveles[0], medida, c) if niveles else pd.DataFrame()
    plural = E.plural(niveles[0]) if niveles else ""
    atrasados = int(resumen["Estado"].astype(str).str.startswith("🔴").sum()) if len(resumen) else 0
    if cu is not None:
        titular = t('La estructura va en **{valor1}** de su meta', valor1=_pct(cu)) + (t(' (lo normal hoy: {valor1})',
            valor1=_pct(c['esperado'])) if c else "")
        titular += (t('; {atrasados} de {valor2} {plural} van atrasados.',
            atrasados=atrasados,
            valor2=len(resumen),
            plural=plural) if len(resumen) else ".")
        tono = "bien" if cu >= (c["esperado"] if c else 1) else ("alerta" if cu >= (c["esperado"] if c else 1) * 0.9 else "mal")
    else:
        titular = t('{valor1} {plural} con {valor3} de {valor4}.',
            valor1=len(resumen),
            plural=plural,
            valor3=_num(real),
            valor4=medida or t('resultado')) if len(resumen) else t('La estructura comercial.')
        tono = "neutro"
    st.markdown(P.conclusion(t('Estructura comercial · {cadena}', cadena=cadena), titular, subtitulo, tono,
                             lado_html=P.medidor(cu, c["esperado"] if c else None, _pct(cu), t('de la meta')) if cu is not None else ""),
                unsafe_allow_html=True)
    cifras = [{"etiqueta": t('Real ({medida})', medida=medida) if medida else t('Real'), "valor": _num(real), "nota": "", "tono": ""}]
    if meta:
        cifras.append({"etiqueta": t('Meta'), "valor": _num(meta), "nota": t('debería ir en {valor1}',
            valor1=_pct(c['esperado'])) if c else "", "tono": ""})
    if len(resumen):
        cifras.append({"etiqueta": plural.capitalize(), "valor": miles(len(resumen)), "nota": t('{atrasados} atrasados',
            atrasados=atrasados),
                       "tono": "mal" if atrasados else "bien"})
    cifras.append({"etiqueta": t('Registros'), "valor": miles(len(df)), "nota": t('{valor1} archivos cruzados',
        valor1=len(res['archivos'])), "tono": ""})
    st.markdown(P.cifras(cifras), unsafe_allow_html=True)


def _metas_sugeridas_ui(df: pd.DataFrame, res: dict, medida) -> None:
    """Fase 3: repartir la meta de un nivel entre los de abajo en proporción a su potencial
    (core/estructura.metas_sugeridas). El gerente elige a quiénes, cuánto repartir y cuánto pesa cada factor."""
    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    niveles = [n for n in res["niveles"] if E.columna(n) in df.columns]
    if len(niveles) < 2:
        return
    st.markdown(P.titulo(t('🎯 Metas sugeridas'), t('repartir una meta según el potencial de cada uno')), unsafe_allow_html=True)
    a, b = st.columns(2)
    hijos = niveles[1:]
    nivel = a.selectbox(t('Repartir entre'), hijos, format_func={n: E.plural(n).capitalize() for n in hijos}.__getitem__, key="est_ms_nivel")
    padre_nivel = niveles[niveles.index(nivel) - 1]
    opciones = [None] + E.nodos_de(df, padre_nivel)
    padre = b.selectbox(t('De qué {valor1}', valor1=_nombre(padre_nivel)), opciones, key=f"est_ms_padre_{nivel}",
                        format_func={x: (t("Todos los {valor1}", valor1=E.plural(nivel)) if x is None else x)
                                     for x in opciones}.__getitem__)
    with st.popover(t('⚖️ Cuánto pesa cada factor y cuánto repartir')):
        pesos = {k: st.slider(t(E.NOMBRE_FACTOR[k]).capitalize(), 0, 100, int(v * 100), 5, key=f"est_ms_peso_{k}") / 100
                 for k, v in E.PESOS_METAS.items()}
        manual = st.number_input(t('Meta a repartir (vacío = la meta actual)'), min_value=0.0, value=None,
                                 key=f"est_ms_total_{nivel}_{padre}", placeholder=t('la meta actual'))
    r = E.metas_sugeridas(df, res, nivel, medida, manual, (padre_nivel, padre) if padre else None, pesos)
    if r is None:
        st.caption(t(
            'No hay con qué repartir: hacen falta al menos dos y un factor que los distinga (ventas por '
            'mes, puntos de venta o ciudad).'))
        return
    tabla = r["tabla"]
    col = E.ETIQUETAS[nivel]
    tope = float(tabla[["Meta actual", "Meta sugerida"]].max().max() or 1)
    filas = []
    for _, x in tabla.head(12).iterrows():
        meta, sugerida = x["Meta actual"], x["Meta sugerida"]
        desvio = meta / sugerida - 1 if sugerida and pd.notna(meta) and pd.notna(sugerida) else 0
        tono = "mal" if desvio > E.UMBRAL_DESVIO else "alerta" if desvio < -E.UMBRAL_DESVIO else "bien"
        filas.append({"nombre": str(x[col]), "valor": _num(x["Meta sugerida"]), "w": float(x["Meta sugerida"] or 0) / tope * 100,
                      "tono": tono, "nota": t('meta actual {valor1} · {Lectura}',
                          valor1=_num(x['Meta actual']),
                          Lectura=x['Lectura']),
                      "var": "" if pd.isna(x["Meta actual"]) or not x["Meta sugerida"] else
                      f"{x['Meta actual'] / x['Meta sugerida'] - 1:+.0%}",
                      "var_tono": tono if tono != "bien" else ""})
    P.grilla([P.tarjeta(t('Meta sugerida por {valor1}', valor1=t(col).lower()), G.barras_h(filas),
                        sub=t('la barra es la sugerida · a la derecha, cuánto se aparta la meta actual'), ancha=True,
                        lectura=r["texto"])])
    with P.detalle(t('📋 El reparto completo, en tabla')):
        st.dataframe(_sin_colas(tabla), hide_index=True, width="stretch", column_config={
            col: st.column_config.TextColumn(t(col)),
            "Lectura": st.column_config.TextColumn(t("Lectura")),
            "Puntos de venta": st.column_config.NumberColumn(t("Puntos de venta"), format="localized"),
            "Parte del potencial": st.column_config.ProgressColumn(t('Parte del potencial'), format="percent", min_value=0,
                                                                   max_value=float(tabla["Parte del potencial"].max())),
            **{c: st.column_config.NumberColumn(t(c), format="localized") for c in
               ("Vende al mes", "Población", "Meta actual", "Meta sugerida", "Diferencia") if c in tabla}},
                     )
        st.download_button(t('⬇️ Descargar el reparto (CSV)'), tabla.rename(columns=t).to_csv(index=False).encode("utf-8-sig"),
                           file_name=t("metas_sugeridas_{nivel}.csv", nivel=nivel), mime="text/csv", key="est_ms_csv")


def _descargar_informe(df: pd.DataFrame, res: dict, medida) -> None:
    """Fase 4: el informe Excel de la estructura, nivel por nivel (ui/report_estructura.py)."""
    from ui.components.descarga import preparar_y_descargar
    from ui.report_estructura import build_estructura_excel
    st.markdown("")
    preparar_y_descargar(
        "est_excel", (len(df), str(medida), tuple(res.get("archivos") or [])),
        lambda: build_estructura_excel(df, res, medida), t("informe_estructura.xlsx"),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        preparar=t('⚙️ Preparar el informe de la estructura (Excel)'), descargar=t('⬇️ Descargar el informe de la estructura'),
        ayuda=t(
            'Una hoja por nivel con real, meta, cumplimiento, lo que debería llevar hoy, proyección y '
            'semáforo; las metas sugeridas y lo que no cruzó.'), primario=True)


def _avisos(res: dict) -> None:
    avisos = res.get("avisos") or []
    if not avisos:
        st.markdown(decision_strip(t('✅ Todo cruzó: cada punto y cada persona quedó con su cadena de mando.'),
                                   tone="positive"), unsafe_allow_html=True)
        return
    graves = sum(1 for a in avisos if a["tipo"] == "error")
    titulo = t('⚠️ Lo que no cruzó o no cuadra ({valor1})', valor1=len(avisos)) if graves or any(
        a["tipo"] == "aviso" for a in avisos) else t('ℹ️ Notas del cruce ({valor1})', valor1=len(avisos))
    with st.expander(titulo, expanded=bool(graves)):
        for a in avisos:
            icono = {"error": "🔴", "aviso": "🟡"}.get(a["tipo"], "ℹ️")
            st.markdown(f"{icono} {html.escape(str(a['texto']))}")
            if a.get("ejemplos"):
                st.caption(t('Ej.: ') + " · ".join(html.escape(str(e)) for e in a["ejemplos"]))


def _lo_que_entendi(res: dict) -> None:
    """Qué es cada columna de cada archivo, con la opción de corregirlo."""
    with st.expander(t('🔍 Lo que entendí de cada archivo'), expanded=False):
        st.caption(t(
            'Si alguna columna quedó mal, cámbiala y pulsa «Volver a cruzar». Lo que diga «(supuesto)» se '
            'dedujo sin que el encabezado lo dijera.'))
        etiquetas = {r: E.etiqueta_rol(r) for r in E.ROLES}
        por_etiqueta = {v: k for k, v in etiquetas.items()}
        cambios = {}
        for i, m in enumerate(res.get("mapeo") or []):
            st.markdown(t('**{valor1}** · hoja {valor2} · {valor3} filas — se usa como: {valor4}',
                valor1=html.escape(str(m['archivo'])),
                valor2=html.escape(str(m['hoja'])),
                valor3=miles(m['filas']),
                valor4=html.escape(str(m['uso']))))
            tabla = pd.DataFrame([{"Columna": str(x["columna"]),
                                   "Es": etiquetas.get(x["rol"], x["rol"]),
                                   "Cómo se supo": t("supuesto") if x["supuesto"] else t('por el encabezado o los datos')}
                                  for x in m["columnas"]])
            editada = st.data_editor(
                tabla, hide_index=True, width="stretch", key=f"estructura_mapeo_{i}",
                disabled=["Columna", "Cómo se supo"],
                column_config={"Columna": st.column_config.TextColumn(t("Columna")),
                               "Cómo se supo": st.column_config.TextColumn(t("Cómo se supo")),
                               "Es": st.column_config.SelectboxColumn(t("Es"), options=list(etiquetas.values()),
                                                                       required=True)},
            )
            for (_, antes), (_, despues) in zip(tabla.iterrows(), editada.iterrows()):
                if antes["Es"] != despues["Es"]:
                    cambios[(m["archivo"], str(m["hoja"]), antes["Columna"])] = por_etiqueta[despues["Es"]]
        libros = st.session_state.get(_CLAVE_LIBROS)
        if st.button(t('🔁 Volver a cruzar'), disabled=not cambios or not libros, key="estructura_recruzar"):
            ajustes = dict(st.session_state.get(_CLAVE_AJUSTES) or {})
            ajustes.update(cambios)
            try:
                cruzar_libros(libros, ajustes)
            except Exception as exc:
                st.error(t('No se pudo cruzar con esos cambios: {exc}', exc=exc))
            else:
                st.rerun()


def _sin_colas(tabla: pd.DataFrame) -> pd.DataFrame:
    """Las cifras sin decimales de sobra: 3.183.133 y no 3.183.133,333. Si son pequeñas (unidades por día), con uno."""
    tabla = tabla.copy()
    for c in ("Real", "Meta", "Debería llevar", "Proyección al cierre", "Faltante", "Por día", "Presupuesto",
              "Compartido", "Vende al mes", "Meta actual", "Meta sugerida", "Diferencia"):
        if c in tabla:
            v = pd.to_numeric(tabla[c], errors="coerce").astype("float64")
            tabla[c] = v.round(0 if v.abs().max() >= 100 else 1)
    return tabla


def _tabla_resumen(resumen: pd.DataFrame, nivel: str, c) -> tuple[pd.DataFrame, dict]:
    col = E.columna(nivel)
    tabla = pd.DataFrame({col: resumen[col].map(lambda v: t(SIN_CRUCE) if v == SIN_CRUCE else v),
                          "Estado": resumen["Estado"].map(t)})
    tabla["Real"] = resumen["Real"]
    hay_meta = resumen["Meta"].notna().any()
    if hay_meta:
        tabla["Meta"] = resumen["Meta"]
        tabla["Cumplimiento"] = resumen["Cumplimiento"] * 100
        if c:
            tabla["Debería llevar"] = resumen["Esperado hoy"]
            tabla["Proyección al cierre"] = resumen["Proyección cierre"]
            tabla["Cierre proyectado"] = resumen["Cumplimiento proyectado"] * 100
        tabla["Faltante"] = resumen["Faltante"]
        if c and "Faltante por día" in resumen:
            tabla["Por día"] = resumen["Faltante por día"]
    if resumen["Presupuesto"].notna().any():
        tabla["Presupuesto"] = resumen["Presupuesto"]
    if (resumen["Compartido"] > 0).any():
        tabla["Compartido"] = resumen["Compartido"]
    de = int(resumen["De"].max()) if len(resumen) else 0
    tabla[f"Puesto (de {de})"] = resumen["Puesto"]
    numeros = {k: st.column_config.NumberColumn(t(k), format="localized") for k in
               ("Real", "Meta", "Debería llevar", "Proyección al cierre", "Faltante", "Por día", "Presupuesto",
                "Compartido")}
    config = {**numeros, col: st.column_config.TextColumn(t(col)),
              "Estado": st.column_config.TextColumn(t("Estado"))}
    config[f"Puesto (de {de})"] = st.column_config.NumberColumn(
        t('Puesto (de {de})', de=de), format="%d", help=t('Entre los {de} de este grupo, no solo los que se ven arriba.',
            de=de))
    if "Cumplimiento" in tabla:
        config["Cumplimiento"] = st.column_config.ProgressColumn(
            t('Cumplimiento'), format="%.0f%%", min_value=0, max_value=max(100.0, float(tabla["Cumplimiento"].max() or 0)),
            help=t('Real ÷ meta del mes.'))
    if "Cierre proyectado" in tabla:
        config["Cierre proyectado"] = st.column_config.NumberColumn(
            t('Cierre proyectado'), format="%.0f%%", help=t('Cumplimiento con que cerraría el mes a este ritmo.'))
    if "Debería llevar" in tabla:
        config["Debería llevar"] = st.column_config.NumberColumn(
            t('Debería llevar'), format="localized",
            help=t('Meta × día {dia} de {dias_mes}: lo que debería llevar hoy para cumplir.',
                dia=c['dia'],
                dias_mes=c['dias_mes']))
    if "Compartido" in tabla:
        config["Compartido"] = st.column_config.NumberColumn(
            t('Compartido'), format="localized",
            help=t('Parte del real que viene de alguien que también está con otro superior: cuenta completa para ambos.'))
    return tabla, config


def _tabla_navegable(resumen: pd.DataFrame, nivel: str, c, clave: str, titulo: str) -> None:
    if resumen.empty:
        st.caption(t('No hay nadie en este nivel con los filtros actuales.'))
        return
    orden = resumen.sort_values(["Cumplimiento", "Real"], ascending=[True, True], na_position="last")
    tabla, config = _tabla_resumen(orden.reset_index(drop=True), nivel, c)
    tabla = _sin_colas(tabla)
    nodos = list(orden[E.columna(nivel)])
    st.markdown(section_header(titulo, compact=True,
                               subtitle=t('Ordenado del que va peor al que va mejor · clic en una fila para abrirla')),
                unsafe_allow_html=True)
    st.dataframe(tabla, width="stretch", hide_index=True, column_config=config, key=clave,
                 on_select=lambda: _al_elegir_fila(clave, nivel, nodos), selection_mode="single-row")
    de = int(orden["De"].max())
    rotulos = {k: t("Puesto (de {de})", de=de) if k == f"Puesto (de {de})" else t(k) for k in tabla.columns}
    datos = tabla.rename(columns=rotulos).to_csv(index=False).encode("utf-8-sig")
    st.download_button(t('⬇️ Descargar esta tabla (CSV)'), datos,
                       file_name=t("estructura_{nivel}.csv", nivel=t(E.columna(nivel)).lower()), mime="text/csv",
                       key=f"{clave}_csv")


def _panorama(df, res, nivel, medida, c) -> None:
    """Sin nadie elegido: todos los del nivel."""
    resumen = E.resumen_por_nivel(df, res, nivel, medida, c)
    if resumen.empty:
        st.caption(t('No hay nadie en este nivel con los filtros actuales.'))
        return
    real = E.total_real(df, res, medida, c)
    meta = E.meta_total(df, res)
    filas = resumen["Estado"].value_counts()
    k = st.columns(4)
    k[0].markdown(kpi_card(f"{E.plural(nivel).capitalize()}", miles(len(resumen))), unsafe_allow_html=True)
    k[1].markdown(kpi_card(t('Real ({medida})', medida=medida) if medida else t('Real'), _num(real)), unsafe_allow_html=True)
    if meta:
        cu = real / meta if real is not None and meta else None
        tono = "neutral" if cu is None else ("positive" if cu >= (c["esperado"] if c else 1) else "negative")
        k[2].markdown(kpi_card(t('Cumplimiento'), _pct(cu), delta=t('meta {valor1}', valor1=_num(meta))
                               + (t(' · debería ir en {valor1}', valor1=_pct(c['esperado'])) if c else ""), tone=tono),
                      unsafe_allow_html=True)
    else:
        k[2].markdown(kpi_card(t('Meta'), "—", delta=t('sin meta para este nivel')), unsafe_allow_html=True)
    rojos = int(sum(v for e, v in filas.items() if e.startswith("🔴")))
    k[3].markdown(kpi_card(t('Atrasados'), t('{rojos} de {valor2}', rojos=rojos, valor2=len(resumen)), tone="negative" if rojos else "positive"),
                  unsafe_allow_html=True)
    _tabla_navegable(resumen, nivel, c, f"estructura_tabla_{nivel}", t('Cómo va cada {valor1}',
        valor1=_nombre(nivel)))


def _rutas_html(f: dict) -> str:
    lineas = []
    for camino in f["rutas"] or [[]]:
        pasos = [f'<span class="estr-paso"><small>{t(E.ETIQUETAS[n])}</small>{html.escape(str(v))}</span>'
                 for n, v in camino]
        pasos.append(f'<span class="estr-paso actual"><small>{t(E.ETIQUETAS[f["nivel"]])}</small>'
                     f'{html.escape(str(f["nodo"]))}</span>')
        lineas.append('<div class="estr-ruta">' + '<span class="estr-sep">›</span>'.join(pasos) + "</div>")
    return '<div class="estr-rutas">' + "".join(lineas) + "</div>"


def _ficha(df, res, nivel, nodo, medida) -> None:
    f = E.ficha(df, res, nivel, nodo, medida)
    fila, c = f["fila"], f["corte"]
    st.markdown(_rutas_html(f), unsafe_allow_html=True)
    if len(f["rutas"]) > 1:
        st.caption(t('Depende de {valor1} cadenas de mando a la vez: sus resultados cuentan completos para cada una.',
            valor1=len(f['rutas'])))

    # Subir: un botón por cada superior directo.
    directos = []
    for camino in f["rutas"]:
        if camino and camino[-1] not in directos:
            directos.append(camino[-1])
    if directos:
        botones = st.columns(min(len(directos), 4) + 1)
        for i, (n_p, p) in enumerate(directos[:4]):
            botones[i].button(f"⬆️ {t(E.ETIQUETAS[n_p])}: {p}", key=f"estructura_subir_{n_p}_{p}",
                              on_click=_seleccionar, args=(n_p, p), width="stretch")
        botones[-1].button(t('↩️ Ver todos'), key="estructura_todos", on_click=_seleccionar, args=(nivel, None),
                           width="stretch")

    if f["datos"] or f["codigo"]:
        datos = ({"Código": f["codigo"]} if f["codigo"] and f["codigo"] != nodo else {}) | f["datos"]
        rotulos = {"Código", "Ciudad", "Departamento"}
        st.markdown('<div class="estr-datos">' + "".join(
            f"<span><b>{html.escape(t(k) if k in rotulos else str(k))}</b>{html.escape(str(v))}</span>"
            for k, v in datos.items()) + "</div>",
            unsafe_allow_html=True)

    if not fila:
        st.caption(t('No tiene resultados con los filtros actuales.'))
        return
    tono = _tono(fila, c)
    puesto = fila.get("Puesto")
    grupo = t('{valor1}.º de {valor2} {valor3}',
        valor1=int(puesto),
        valor2=int(fila['De']),
        valor3=E.plural(nivel)) if pd.notna(puesto) else None
    k = st.columns(5)
    k[0].markdown(kpi_card(t('Real ({medida})', medida=medida) if medida else t('Real'), _num(fila["Real"]), delta=grupo),
                  unsafe_allow_html=True)
    origen = fila.get("Origen meta") or None
    k[1].markdown(kpi_card(t('Meta'), _num(fila["Meta"]), delta=t("declarada") if origen == "declarada" else origen), unsafe_allow_html=True)
    k[2].markdown(kpi_card(t('Cumplimiento'), _pct(fila["Cumplimiento"]),
                           delta=t('debería ir en {valor1}', valor1=_pct(c['esperado'])) if c else None, tone=tono),
                  unsafe_allow_html=True)
    if c:
        k[3].markdown(kpi_card(t('Cierre proyectado'), _pct(fila.get("Cumplimiento proyectado")),
                               delta=t('{valor1} a este ritmo', valor1=_num(fila.get('Proyección cierre'))), tone=tono),
                      unsafe_allow_html=True)
    else:
        k[3].markdown(kpi_card(t('Faltante'), _num(fila.get("Faltante"))), unsafe_allow_html=True)
    if pd.notna(fila.get("Presupuesto")):
        costo = (t('{valor1} por unidad lograda', valor1=_num(fila['Presupuesto'] / fila['Real']))
                 if fila["Real"] and pd.notna(fila["Real"]) else None)
        k[4].markdown(kpi_card(t('Presupuesto'), _num(fila["Presupuesto"]), delta=costo), unsafe_allow_html=True)
    else:
        k[4].markdown(kpi_card(t('Faltante'), _num(fila.get("Faltante")),
                               delta=t('{valor1} por día', valor1=_num(fila.get('Faltante por día'))) if c and pd.notna(
                                   fila.get("Faltante por día")) else None), unsafe_allow_html=True)

    st.markdown(decision_strip(_lectura(fila, c, nivel), tone=tono if tono != "neutral" else "neutral"),
                unsafe_allow_html=True)
    if f["descuadre"]:
        d = f["descuadre"]
        hijos = t(E.PLURALES.get(f["hijo"] or "", ""))
        st.warning(t('Su meta declarada ({valor1}) no es igual a la suma de la de sus {hijos} ({valor3}): diferencia de {valor4}.',
            valor1=_num(d['declarada']),
            hijos=hijos,
            valor3=_num(d['suma']),
            valor4=_num(d['declarada'] - d['suma'])))
    if fila.get("Compartido", 0) and fila["Compartido"] > 0:
        st.caption(t('De su real, {valor1} viene de gente que también está con otro superior.',
            valor1=_num(fila['Compartido'])))

    if f["hijo"]:
        _tabla_navegable(f["debajo"], f["hijo"], c, f"estructura_tabla_{nivel}_{nodo}_{f['hijo']}",
                         t('Sus {valor1}', valor1=E.plural(f['hijo'])))
    else:
        _registros_pdv(df, res, nivel, nodo, medida)


def _lectura(fila: dict, c, nivel: str) -> str:
    """Una frase con el veredicto, la cifra y qué hace falta."""
    cu, meta = fila.get("Cumplimiento"), fila.get("Meta")
    if cu is None or pd.isna(cu):
        return t('Sin meta para este {valor1}: se muestra solo su resultado.', valor1=_nombre(nivel))
    if not c:
        if cu >= 1:
            return t('Cumplió: lleva {valor1} de la meta.', valor1=_pct(cu))
        return t('Lleva {valor1} de la meta; le faltan {valor2}.',
            valor1=_pct(cu),
            valor2=_num(fila['Faltante']))
    texto = (t('Lleva {valor1} de la meta al día {dia} de {dias_mes} (debería ir en {valor4}). A este ritmo cerraría en {valor5}.',
        valor1=_pct(cu),
        dia=c['dia'],
        dias_mes=c['dias_mes'],
        valor4=_pct(c['esperado']),
        valor5=_pct(fila.get('Cumplimiento proyectado'))))
    falta, por_dia = fila.get("Faltante"), fila.get("Faltante por día")
    if falta and falta > 0 and por_dia and pd.notna(por_dia):
        texto += t(' Para cumplir necesita {valor1} por día los {valor2} días que quedan.',
            valor1=_num(por_dia),
            valor2=c['dias_mes'] - c['dia'])
    elif falta == 0 and meta:
        texto += t(' Ya cumplió la meta del mes.')
    return texto


def _registros_pdv(df, res, nivel, nodo, medida) -> None:
    """Un PDV no tiene a nadie debajo: se muestran sus registros."""
    col = E.columna(nivel)
    suyas = df[df[col] == nodo]
    fecha = res.get("fecha")
    visibles = [x for x in ([fecha] if fecha else []) + (res.get("medidas") or []) if x in suyas.columns]
    if not visibles or suyas.empty:
        return
    registros = suyas[visibles]
    if fecha:
        registros = registros[registros[fecha].notna()].sort_values(fecha, ascending=False)
    if registros.empty:
        st.caption(t('Este punto no tiene registros de resultados en los archivos.'))
        return
    st.markdown(section_header(t('Sus registros'), compact=True), unsafe_allow_html=True)
    st.dataframe(registros, width="stretch", hide_index=True,
                 column_config={m: st.column_config.NumberColumn(m, format="localized")
                                for m in res.get("medidas") or [] if m in registros})
