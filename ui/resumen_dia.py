"""«🧭 Tablero del mes»: el tablero de la sección «¿Cómo vamos?» (antes «Resumen del día»).

Todo el cálculo vive en `core/resumen_dia.py`; aquí solo se dibuja. La
pantalla es una consola de lectura: un recuadro oscuro con el titular del
día y el anillo de cumplimiento, las cifras clave y, debajo, bloques con
gráfico y «qué dice» cada uno (curva del mes, cada día, desglose con
semáforo, quién empuja y quién frena, mezcla, día de la semana,
concentración, últimos meses y qué hacer hoy).

Devuelve False cuando la tabla no tiene fecha (no hay «mes en curso»): quien
la llama dibuja entonces el Inicio de siempre (`ui/home.render_home`).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core.anio_vs_anio import años_disponibles
from core.diagnostics import _fmt
from core.explorador import columna_fecha
from core.inicio import semaforo_secciones
from core.resumen_dia import metas_disponibles, metrica_principal
from ui.components import graficos_svg as G
from ui.components import iconos
from ui.components.lectura import estilos_css, card as _card, fila as _fila, hero as _hero, kpis as _kpis
from ui import cache_datos as CD
from ui import procedencia
from ui.components.origen import en_resumen
from ui.memoria import memoria as _memoria
from ui.layouts.tabs import VISTA_ANIOS, VISTA_ATACAR, VISTA_COMO_VAMOS, VISTA_CUADRO, encender, ir_a
from visualization.charts import metric_candidates
from core.idioma import pct as porcentaje, puntos, t as traducir


def _curva(b: dict, etiqueta: str) -> str:
    if not b:
        return ""
    leyenda = (f'<div class="rd-leg"><span><i></i>{traducir("este mes")}</span>'
               + (f'<span><i class="esp"></i>{traducir("lo esperado para la meta")}</span>' if b["meta_curva"] else "")
               + (f'<span><i class="ant"></i>{G.e(b["nombre_anterior"])}</span>' if b["anterior"] else "")
               + (f'<span><i class="pro"></i>{traducir("proyección")}</span>' if b["proyeccion"] else "") + "</div>")
    return _card(traducir("Cómo se llenó el mes · {metrica} acumulado", metrica=etiqueta), G.linea_acumulada(b, _fmt) + leyenda,
                 clase="rd-ancha", lectura=b["lectura"])


def _diaria(b: dict, dias_mes: int) -> str:
    if not b:
        return ""
    return _card(traducir("Lo de cada día"), G.barras_diarias(b["dias"], dias_mes, _fmt),
                 sub=traducir("los fines de semana, más suaves · la línea es el promedio del mes"), clase="rd-ancha",
                 lectura=b["lectura"])


def _por_dim(b: dict) -> str:
    if not b:
        return ""
    sub = (traducir("cumplimiento de cada uno · la línea es lo normal hoy · {total} en total", total=b['n']) if b["con_meta"]
           else traducir("lo de cada uno este mes · {total} en total", total=b['n']))
    return _card(traducir("Por {dimension}", dimension=b['dim']), G.barras_h(b["filas"], b.get("marca"), traducir("Lo normal hoy")), sub=sub,
                 lectura=b["lectura"])


def _medidores_dim(b: dict) -> str:
    if not b or not b.get("medidores"):
        return ""
    dim = b.get("medidores_dim") or b["dim"]
    return _card(traducir("Cada {dimension} contra su meta", dimension=dim), G.fila_medidores(b["medidores"]),
                 sub=traducir("la raya es lo normal hoy · verde va al día, ámbar cerca, rojo atrasado"))


def _movimientos(b: dict) -> str:
    if not b:
        return ""
    cuerpo = G.empujan_y_frenan(b)
    return _card(traducir("Quién empuja y quién frena · por {dimension}", dimension=b['dim']), cuerpo,
                 sub=traducir("frente a {mes} {corte}", mes=b['contra'], corte=b['como']), lectura=b["lectura"])


def _mezcla(b: dict) -> str:
    if not b:
        return ""
    return _card(traducir("Mezcla por {dimension}", dimension=b['dim']), G.dona(b["filas"]), sub=traducir("participación del mes · cambio vs el mes anterior"),
                 lectura=b["lectura"])


def _semana(b: dict) -> str:
    if not b:
        return ""
    return _card(traducir("Por día de la semana"), G.barras_semana(b["dias"]),
                 sub=traducir("promedio diario de las últimas {semanas} semanas", semanas=b['semanas']), lectura=b["lectura"])


def _concentracion(b: dict) -> str:
    if not b:
        return ""
    extra = ""
    if b.get("inactivos"):
        i = b["inactivos"]
        nota = traducir("Sin movimiento este mes: {nombres}{resto}",
                        nombres=", ".join(i["nombres"]),
                        resto="…" if i["n"] > len(i["nombres"]) else "")
        extra = f'<div class="rd-inact">{G.e(nota)}</div>'
    return _card(traducir("Concentración · {dimension}", dimension=b['dim']), G.pareto(b["puntos"], b["parte"]) + extra,
                 sub=traducir("qué parte del mes hacen los {total} que movieron algo", total=b['n']), lectura=b["lectura"])


def _tendencia(b: dict) -> str:
    if not b:
        return ""
    return _card(traducir("Los últimos meses"), G.columnas_meses(b["meses"], _fmt),
                 sub=traducir("cada punto es un mes contra su meta · el mes en curso va hueco"), clase="rd-ancha",
                 lectura=b["lectura"])


def _jugadas(jugadas: list) -> str:
    if not jugadas:
        return ""
    filas = "".join(f'<div class="rd-jug"><span class="num">{i + 1}</span><div><b>{G.e(j["titulo"])}</b>'
                    f'<span>{G.e(j["accion"])}' + (f' · {G.e(", ".join(j["quienes"]))}' if j["quienes"] else "")
                    + f'</span></div><span class="m">{G.e(j["monto"])}</span></div>' for i, j in enumerate(jugadas))
    return _card(traducir("Qué hacer hoy"), filas, sub=traducir("las jugadas que más valen, en plata"))


def _controles(df: pd.DataFrame, schema: dict, dashboard: dict) -> tuple:
    opciones = [m for m in metric_candidates(df, schema) if m in df.columns] + [CV.CONTEO]
    opciones = list(dict.fromkeys(opciones))
    sugerida = metrica_principal(df, schema, dashboard)
    if st.session_state.get("rd_metrica") not in opciones:
        st.session_state.pop("rd_metrica", None)
    dims = [None] + [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                     | set(schema.get("geography", [])) and 2 <= df[c].nunique(dropna=True) <= 60]
    if st.session_state.get("rd_dim") not in dims:
        st.session_state.pop("rd_dim", None)
    with st.popover(iconos.nombre(traducir("⚙️ Ajustar la lectura")), icon=":material/tune:"):
        metrica = st.selectbox(traducir("Cifra"), opciones, index=opciones.index(sugerida) if sugerida in opciones else 0,
                               key="rd_metrica", format_func=lambda m: traducir(m) if m == CV.CONTEO else m,
                               help=traducir("«Registros» cuenta filas (altas, visitas, pedidos…)."))
        dim = st.selectbox(traducir("Desglosar por"), dims, key="rd_dim", format_func=lambda c: traducir("Automático") if c is None else str(c))
    return metrica, dim


def render_resumen_dia(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None,
                       sheet: str | None = None, filtros: dict | None = None) -> bool:
    fecha = columna_fecha(df, schema)
    if not fecha or df is None or df.empty:
        return False
    st.markdown(estilos_css(), unsafe_allow_html=True)
    # El recuadro va arriba aunque su contenido dependa de los controles, que
    # viven en la fila de botones de abajo (a la derecha, en «Ajustar»).
    hueco_hero = st.empty()
    acciones = st.container(key="rd_acciones", horizontal=True, gap="small", vertical_alignment="center")
    with acciones:
        metrica, dim = _controles(df, schema, dashboard)
    metas, origen, aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas))
    d = CD.resumen_del_dia(clave, df, schema, dashboard, metas, metrica, dim)
    if d is None:
        hueco_hero.empty()
        return False
    d = en_resumen(d)
    b = d["bloques"]
    encender(semaforo_secciones(d, df, _memoria().get("compromisos"), schema=schema))
    hueco_hero.markdown(_hero(d), unsafe_allow_html=True)
    with acciones:
        if d["jugadas"]:
            st.button(iconos.nombre(traducir("🎯 Qué atacar ({cantidad} jugadas)", cantidad=len(d['jugadas']))), key="rd_ir_atacar",
                      type="primary", icon=iconos.de(VISTA_ATACAR),
                      on_click=ir_a, args=(VISTA_ATACAR,))
        st.button(iconos.nombre(traducir("📊 Cómo va cada uno")), key="rd_ir_cuadro", icon=iconos.de(VISTA_CUADRO), on_click=ir_a, args=(VISTA_CUADRO,))
        st.button(iconos.nombre(traducir("📆 Avance del mes en detalle")), key="rd_ir_avance", icon=iconos.de(VISTA_COMO_VAMOS), on_click=ir_a, args=(VISTA_COMO_VAMOS,))
        años = años_disponibles(pd.to_datetime(df[fecha], errors="coerce"))
        if len(años) >= 2:
            st.button(iconos.nombre(traducir("🆚 Comparar {anio} con {anterior}", anio=años[-1], anterior=años[-2])), key="rd_ir_anio",
                      icon=iconos.de(VISTA_ANIOS),
                      on_click=ir_a, args=(VISTA_ANIOS,))
    st.markdown(_kpis(d), unsafe_allow_html=True)
    st.markdown(procedencia.pista(), unsafe_allow_html=True)
    if d["alertas"]:
        st.markdown('<div class="rd-alertas">' + "".join(
            f'<div class="rd-alerta"><i></i><span><b>{G.e(a["titulo"])}</b> · {G.e(a["texto"])}</span></div>'
            for a in d["alertas"][:3]) + "</div>", unsafe_allow_html=True)
    dias_mes = d["corte"]["dias_mes"]
    # Una sola grilla de tres columnas que se acomoda sola (dense): si un bloque
    # no aplica a este archivo (sin datos diarios no hay curva), los demás suben
    # a ocupar su lugar en vez de dejar una tarjeta sola en su fila.
    if (b.get("por_dim") or {}).get("medidores"):
        st.markdown(_medidores_dim(b["por_dim"]), unsafe_allow_html=True)
    _fila([_curva(b["curva"], d["etiqueta"]), _por_dim(b["por_dim"]), _diaria(b["diaria"], dias_mes),
           _movimientos(b["movimientos"]), _mezcla(b["mezcla"]), _semana(b["semana"]),
           _concentracion(b["concentracion"]), _tendencia(b["tendencia"]), _jugadas(d["jugadas"])])
    notas = []
    if d["como_ritmo"] and d["corte"]["parcial"]:
        notas.append(traducir("Lo normal a hoy: {ritmo}.", ritmo=d['como_ritmo']))
    if origen:
        notas.append(traducir("Meta: {origen}.", origen=origen))
    if notas:
        st.markdown(f'<p class="rd-pie">{G.e(" ".join(notas))}</p>', unsafe_allow_html=True)
    if aviso:
        st.caption(aviso)
    procedencia.activar(procedencia.contexto(df, schema, workbook, sheet, filtros, metrica, metas, dim=d["dim"], origen_meta=origen))
    return True
