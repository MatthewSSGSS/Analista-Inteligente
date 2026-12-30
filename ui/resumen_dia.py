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
from core.diagnostics import _fmt
from core.explorador import columna_fecha
from core.resumen_dia import metas_disponibles, metrica_principal
from ui.components import graficos_svg as G
from core.diagnostics import miles
from ui.components.lectura import estilos_css, card as _card, fila as _fila, hero as _hero, kpis as _kpis
from ui import cache_datos as CD
from ui.layouts.tabs import VISTA_ATACAR, VISTA_COMO_VAMOS, VISTA_CUADRO, ir_a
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


def _anio(b: dict) -> list:
    """Este año contra el anterior: ejecución y cumplimiento, mes a mes, y cada uno contra sí mismo."""
    if not b:
        return []
    a, aa, acum = b["anio"], b["anio_ant"], b.get("acumulado") or {}
    ejec, cumpl = b["lectura_ejecucion"], b["lectura_cumplimiento"]
    sub_e = (traducir("{rango}: {real} contra {anterior} · {cambio}",
                     rango=acum["rango"], real=_fmt(acum["real"]), anterior=_fmt(acum["real_ant"]),
                     cambio=porcentaje(acum["var"] * 100, 1, signo=True).replace(",", "."))
             if acum.get("var") is not None else traducir("mes a mes"))
    tarjetas = [_card(traducir("Ejecución {anio} contra {anterior}", anio=a, anterior=aa), G.anios_columnas(b["meses"], _fmt, a, aa),
                      sub=sub_e, clase="rd-ancha", lectura=ejec)]
    if b.get("hay_meta"):
        tarjetas.append(_card(traducir("Cumplimiento de meta {anio} contra {anterior}", anio=a, anterior=aa), G.cumplimiento_anios(b["meses"], a, aa),
                              sub=traducir("cada mes contra la meta de su año · el mes a medias no se juzga"), clase="rd-ancha",
                              lectura=cumpl))
        tarjetas.append(_card(traducir("Cumplimiento acumulado en el año"),
                              G.cumplimiento_acumulado_anios(b["meses"], a, aa),
                              sub=traducir("enero a cada mes completo con meta"), clase="rd-ancha"))
    p = b.get("por_dim")
    if p:
        sub = (traducir("cumplimiento de su meta, {rango} de cada año · los {total}, el que más retrocede arriba",
                   rango=acum.get('rango', ''),
                   total=p['n'])
               if p["con_meta"] else traducir("{rango} de cada año · los {total}, el que más cae arriba",
                            rango=acum.get('rango', ''),
                            total=p['n']))
        cuerpo = G.anios_por_elemento(p["filas"], p["con_meta"], a, aa)
        if p.get("resto"):
            cuerpo += traducir("<div class=\"rd-sub\">y {cantidad} más</div>", cantidad=p['resto'])
        tarjetas.insert(1, _card(traducir("Cada {dimension} frente a {anio}",
                            dimension=p['dim'].lower(),
                            anio=aa), cuerpo, sub=sub, lectura=p["lectura"]))
    tarjetas.append(_cierre_anio(b))
    return tarjetas


def _cierre_anio(b: dict) -> str:
    """¿Cómo cerraría el año? El cierre estimado contra la meta del año (medidor) o, sin ella, contra el anterior."""
    proy = b.get("proyeccion")
    if not proy:
        return ""
    if proy.get("estimado") is None:
        return _card(traducir("¿Cómo cerraría {anio}?", anio=b['anio']), "", lectura=[proy["lectura"]])
    a, aa = b["anio"], b["anio_ant"]
    lado = (G.medidor(proy["cumpl"], None, porcentaje(proy["cumpl"] * 100, 0), traducir("de la meta de {anio}",
                            anio=a))
            if proy.get("cumpl") is not None else "")
    filas = [(traducir("Cierre estimado"), _fmt(proy["estimado"]))]
    if proy.get("meta"):
        filas.append((traducir("Meta de {anio}", anio=a), _fmt(proy["meta"])))
    if proy.get("real_ant") is not None:
        var = proy.get("var")
        filas.append((f"{aa}", _fmt(proy["real_ant"]) + (f" ({porcentaje(var * 100, 1, signo=True).replace(',', '.')})"
                                                         if var is not None else "")))
    bajo, alto = _fmt(proy.get("minimo")), _fmt(proy.get("maximo"))
    if proy.get("minimo") is not None and bajo != alto:
        filas.append((traducir("Rango probable"), f"{bajo} – {alto}"))
    cifras = "".join(f'<div><span>{G.e(t)}</span><b>{G.e(v)}</b></div>' for t, v in filas)
    lectura = [proy["lectura"]] + ([proy["nota_meta"]] if proy.get("nota_meta") else [])
    if not lado and proy.get("real_ant"):
        # Sin meta para el medidor, los dos años como barras en la misma escala.
        mayor = max(proy["estimado"], proy["real_ant"])
        lado = G.barras_h([{"nombre": str(a), "valor": "≈ " + _fmt(proy["estimado"]), "w": proy["estimado"] / mayor * 100,
                            "var": porcentaje(proy["var"] * 100, 1, signo=True).replace(",", ".") if proy.get("var") is not None else "",
                            "var_tono": "bien" if (proy.get("var") or 0) >= 0 else "mal", "nota": traducir("Cierre estimado")},
                           {"nombre": str(aa), "valor": _fmt(proy["real_ant"]), "w": proy["real_ant"] / mayor * 100}])
        cifras = "".join(f'<div><span>{G.e(t)}</span><b>{G.e(v)}</b></div>' for t, v in filas
                         if t not in (traducir("Cierre estimado"), str(aa)))
    return _card(traducir("¿Cómo cerraría {anio}?", anio=a), f'<div class="rd-cierre">{lado}<div class="rd-cierre-c">{cifras}</div></div>',
                 sub=traducir("lo que ya se vendió + lo estimado para los meses que faltan"), lectura=lectura)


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
    with st.popover(traducir("⚙️ Ajustar la lectura")):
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
    b = d["bloques"]
    hueco_hero.markdown(_hero(d), unsafe_allow_html=True)
    with acciones:
        if d["jugadas"]:
            st.button(traducir("🎯 Qué atacar ({cantidad} jugadas)", cantidad=len(d['jugadas'])), key="rd_ir_atacar", type="primary",
                      on_click=ir_a, args=(VISTA_ATACAR,))
        st.button(traducir("📊 Cómo va cada uno"), key="rd_ir_cuadro", on_click=ir_a, args=(VISTA_CUADRO,))
        st.button(traducir("📆 Avance del mes en detalle"), key="rd_ir_avance", on_click=ir_a, args=(VISTA_COMO_VAMOS,))
    st.markdown(_kpis(d), unsafe_allow_html=True)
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
    from core.anio_vs_anio import años_disponibles, comparar_tabla, detalle_mensual
    from core.idioma import mes_largo

    años = años_disponibles(pd.to_datetime(df[fecha], errors="coerce"))
    anio = None
    if len(años) >= 2:
        guardado = st.session_state.get("rd_aa_preferencias", {})
        cols = st.columns(3)
        foco = guardado.get("anio", años[-1])
        foco = foco if foco in años else años[-1]
        if st.session_state.get("rd_aa_anio") not in años:
            st.session_state.pop("rd_aa_anio", None)
        a = cols[0].selectbox(traducir("Comparar"), años, index=años.index(foco), key="rd_aa_anio")
        otros = [x for x in años if x != a]
        contra = guardado.get("contra", a - 1)
        contra = contra if contra in otros else min(otros, key=lambda x: abs(x - a))
        if st.session_state.get("rd_aa_contra") not in otros:
            st.session_state.pop("rd_aa_contra", None)
        aa = cols[1].selectbox(traducir("contra"), otros, index=otros.index(contra), key="rd_aa_contra")
        c = CV.corte(df, fecha, metrica)
        ultimo = c["mes"].month - int(c["parcial"]) if a == c["mes"].year else 12
        meses = list(range(1, ultimo + 1)) if ultimo else [0]
        defecto = guardado.get("hasta", ultimo) if guardado.get("anio") == a else ultimo
        if st.session_state.get("rd_aa_hasta") not in meses or guardado.get("anio") != a:
            st.session_state.pop("rd_aa_hasta", None)
        hasta = cols[2].selectbox(traducir("Acumulado hasta"), meses, index=meses.index(min(max(defecto, meses[0]), ultimo)),
                                  format_func=lambda n: mes_largo(n).capitalize() if n else traducir("Sin meses cerrados"),
                                  key="rd_aa_hasta")
        st.session_state["rd_aa_preferencias"] = {"anio": a, "contra": aa, "hasta": hasta}
        anio = CD.calculo((clave, a, aa, hasta), comparar_tabla,
                          (df, schema, metrica, metas, d["dim"], a, aa, hasta, 12))
    if anio:
        titulo_anio = traducir("📅 {anio} contra {anterior}", anio=anio["anio"], anterior=anio["anio_ant"])
        st.markdown(f'<div class="rd-aa-tit"><span>{G.e(titulo_anio)}</span>'
                    f'<b class="{anio["estado"]}">{G.e(anio["titular"])}</b></div>', unsafe_allow_html=True)
        st.markdown(_kpis({"kpis": [dict(k, spark=[]) for k in anio["kpis"]]}), unsafe_allow_html=True)
        _fila(_anio(anio))
        with st.expander(traducir("Detalle mes a mes")):
            tabla = detalle_mensual(anio)
            def pct(v):
                return porcentaje(v * 100, 1)

            formatos = {col: (pct if col.startswith("%") or col == traducir("Variación") else miles)
                        for col in tabla if col != traducir("Mes")}
            formatos[traducir("Δ pp")] = lambda v: puntos(v * 100, 1, signo=True)
            def atenuar(fila):
                i = fila.name
                posterior = i < 12 and anio["meses"][i]["fuera_corte"]
                return ["color: #64748b" if posterior else "" for _ in fila]
            st.dataframe(tabla.style.format(formatos, na_rep="—").apply(atenuar, axis=1),
                         hide_index=True, width="stretch")
    notas = []
    if d["como_ritmo"] and d["corte"]["parcial"]:
        notas.append(traducir("Lo normal a hoy: {ritmo}.", ritmo=d['como_ritmo']))
    if origen:
        notas.append(traducir("Meta: {origen}.", origen=origen))
    if notas:
        st.markdown(f'<p class="rd-pie">{G.e(" ".join(notas))}</p>', unsafe_allow_html=True)
    if aviso:
        st.caption(aviso)
    return True
