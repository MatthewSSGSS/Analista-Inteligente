"""«🆚 Año contra año»: este año al lado del anterior, en ejecución y en cumplimiento de meta.

Antes era el final del Tablero del mes y nadie la encontraba; ahora tiene su pestaña en «¿Cómo vamos?». Arriba se elige qué
año, contra cuál y hasta qué mes; luego la conclusión, las cifras y las gráficas en el orden en que se preguntan: cuánto
se hizo cada mes, quién subió o bajó, si se cumplió la meta y cómo cerraría el año.

Las cifras salen de `core/anio_vs_anio.comparar_tabla`, la misma de Exportar: lo elegido se guarda en
`st.session_state["rd_aa_preferencias"]` y los informes salen con esos años.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core.anio_vs_anio import años_disponibles, comparar_tabla, detalle_mensual, en_palabras
from core.diagnostics import _fmt, miles
from core.explorador import columna_fecha
from core.idioma import mes_largo, pct, puntos, t
from core.resumen_dia import metas_disponibles, metrica_principal
from ui import cache_datos as CD
from ui import procedencia
from core.procedencia import texto_pedido
from ui.components.origen import en_kpis
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from visualization.charts import metric_candidates


def _elegir(cols: list, años: list[int], corte: dict) -> tuple[int, int, int]:
    """«Comparar 2026 contra 2025 · hasta noviembre». Lo elegido sobrevive al cambio de vista."""
    guardado = st.session_state.get("rd_aa_preferencias", {})

    def _lista(col, rotulo, clave, validas, defecto, cambiar=False, **kw):
        # El valor se ESCRIBE en el estado; borrarlo no basta: el navegador seguía mostrando el anterior
        # («hasta diciembre» en un año que va por noviembre).
        if cambiar or st.session_state.get(clave) not in validas:
            st.session_state[clave] = defecto
        return col.selectbox(rotulo, validas, key=clave, **kw)

    foco = guardado.get("anio")
    a = _lista(cols[0], t("Comparar"), "rd_aa_anio", años, foco if foco in años else años[-1])
    otros = [x for x in años if x != a]
    contra = guardado.get("contra", a - 1)
    aa = _lista(cols[1], t("contra"), "rd_aa_contra", otros, contra if contra in otros else min(otros, key=lambda x: abs(x - a)))
    ultimo = corte["mes"].month - int(corte["parcial"]) if a == corte["mes"].year else 12
    meses = list(range(1, ultimo + 1)) if ultimo else [0]
    mismo = guardado.get("anio") == a
    defecto = guardado.get("hasta", ultimo) if mismo else ultimo
    hasta = _lista(cols[2], t("Acumulado hasta"), "rd_aa_hasta", meses, min(max(defecto, meses[0]), ultimo), cambiar=not mismo,
                   format_func=lambda n: mes_largo(n).capitalize() if n else t("Sin meses cerrados"))
    st.session_state["rd_aa_preferencias"] = {"anio": a, "contra": aa, "hasta": hasta}
    return a, aa, hasta


def _ajustes(lugar, df: pd.DataFrame, schema: dict, dashboard: dict) -> tuple:
    """La cifra y el desglose, plegados: casi siempre sirven los que elige el panel."""
    opciones = list(dict.fromkeys([m for m in metric_candidates(df, schema) if m in df.columns] + [CV.CONTEO]))
    grupos = set(schema.get("categorical", [])) | set(schema.get("ids", [])) | set(schema.get("geography", []))
    dims = [None] + [c for c in df.columns if c in grupos and 2 <= df[c].nunique(dropna=True) <= 60]
    guardado = st.session_state.get("aa_ajustes", {})
    sugerida = guardado.get("metrica", metrica_principal(df, schema, dashboard))
    dim = guardado.get("dim")
    for clave, validas in (("aa_metrica", opciones), ("aa_dim", dims)):
        if st.session_state.get(clave) not in validas:
            st.session_state.pop(clave, None)
    with lugar.popover(t("⚙️ Ajustar la lectura"), width="stretch"):
        metrica = st.selectbox(t("Cifra"), opciones, index=opciones.index(sugerida) if sugerida in opciones else 0,
                               key="aa_metrica", format_func=lambda m: t(m) if m == CV.CONTEO else m,
                               help=t("«Registros» cuenta filas (altas, visitas, pedidos…)."))
        dim = st.selectbox(t("Desglosar por"), dims, index=dims.index(dim) if dim in dims else 0, key="aa_dim",
                           format_func=lambda c: t("Automático") if c is None else str(c))
    st.session_state["aa_ajustes"] = {"metrica": metrica, "dim": dim}
    return metrica, dim


def _tocable(b: dict) -> dict:
    """Cada mes y cada elemento abren su cuenta (ui/procedencia.py)."""
    a, aa, p = b["anio"], b["anio_ant"], b.get("por_dim")
    meses = [dict(m, origen=texto_pedido(que="mes", periodo=f"{a}-{m['n']:02d}", visto=_fmt(m["real"]))) if m["real"] is not None else m  # idioma: no
             for m in b["meses"]]
    if p:
        que, cifra = ("aa_cumpl", "cumpl_txt") if p["con_meta"] else ("aa_ejec", "real_txt")
        p = {**p, "filas": [dict(f, origen=texto_pedido(que=que, dim=p["dim"], valor=f["nombre"], anio=a, contra=aa, hasta_mes=b["hasta"], visto=f[cifra]))
                            if f.get("cumpl" if p["con_meta"] else "real") else f for f in p["filas"]]}
    return {**b, "meses": meses, "por_dim": p}


def _tarjetas(b: dict) -> list:
    """Cuánto se hizo cada mes, quién subió o bajó, si se cumplió la meta y cómo cerraría el año."""
    a, aa, acum = b["anio"], b["anio_ant"], b.get("acumulado") or {}
    sub = (t("{rango}: {real} contra {anterior} · {cambio}", rango=acum["rango"], real=_fmt(acum["real"]),
             anterior=_fmt(acum["real_ant"]), cambio=pct(acum["var"] * 100, 1, signo=True).replace(",", "."))
           if acum.get("var") is not None else t("mes a mes"))
    tarjetas = [P.tarjeta(t("Ejecución {anio} contra {anterior}", anio=a, anterior=aa), G.anios_columnas(b["meses"], _fmt, a, aa),
                          sub=sub, ancha=True, lectura=b["lectura_ejecucion"])]
    p = b.get("por_dim")
    if p:
        sub = (t("cumplimiento de su meta, {rango} de cada año · los {total}, el que más retrocede arriba",
                 rango=acum.get("rango", ""), total=p["n"]) if p["con_meta"]
               else t("{rango} de cada año · los {total}, el que más cae arriba", rango=acum.get("rango", ""), total=p["n"]))
        cuerpo = G.anios_por_elemento(p["filas"], p["con_meta"], a, aa)
        if p.get("resto"):
            cuerpo += t("<div class=\"rd-sub\">y {cantidad} más</div>", cantidad=p["resto"])
        tarjetas.append(P.tarjeta(t("Cada {dimension} frente a {anio}", dimension=p["dim"].lower(), anio=aa), cuerpo,
                                  sub=sub, lectura=p["lectura"]))
    if b.get("hay_meta"):
        tarjetas.append(P.tarjeta(t("Cumplimiento de meta {anio} contra {anterior}", anio=a, anterior=aa),
                                  G.cumplimiento_anios(b["meses"], a, aa), ancha=True, lectura=b["lectura_cumplimiento"],
                                  sub=t("cada mes contra la meta de su año · el mes a medias no se juzga")))
    tarjetas.append(_cierre_anio(b))
    return tarjetas


def _cierre_anio(b: dict) -> str:
    """¿Cómo cerraría el año? El cierre estimado contra la meta del año (medidor) o, sin ella, contra el anterior."""
    proy = b.get("proyeccion")
    if not proy:
        return ""
    if proy.get("estimado") is None:
        return P.tarjeta(t("¿Cómo cerraría {anio}?", anio=b['anio']), "", lectura=[proy["lectura"]])
    a, aa = b["anio"], b["anio_ant"]
    lado = (G.medidor(proy["cumpl"], None, pct(proy["cumpl"] * 100, 0), t("de la meta de {anio}",
                            anio=a))
            if proy.get("cumpl") is not None else "")
    filas = [(t("Cierre estimado"), _fmt(proy["estimado"]))]
    if proy.get("meta"):
        filas.append((t("Meta de {anio}", anio=a), _fmt(proy["meta"])))
    if proy.get("real_ant") is not None:
        var = proy.get("var")
        filas.append((f"{aa}", _fmt(proy["real_ant"]) + (f" ({pct(var * 100, 1, signo=True).replace(',', '.')})"
                                                         if var is not None else "")))
    bajo, alto = _fmt(proy.get("minimo")), _fmt(proy.get("maximo"))
    if proy.get("minimo") is not None and bajo != alto:
        filas.append((t("Rango probable"), f"{bajo} – {alto}"))
    cifras = "".join(f'<div><span>{G.e(nombre)}</span><b>{G.e(v)}</b></div>' for nombre, v in filas)
    lectura = [proy["lectura"]] + ([proy["nota_meta"]] if proy.get("nota_meta") else [])
    if not lado and proy.get("real_ant"):
        # Sin meta para el medidor, los dos años como barras en la misma escala.
        mayor = max(proy["estimado"], proy["real_ant"])
        lado = G.barras_h([{"nombre": str(a), "valor": "≈ " + _fmt(proy["estimado"]), "w": proy["estimado"] / mayor * 100,
                            "var": pct(proy["var"] * 100, 1, signo=True).replace(",", ".") if proy.get("var") is not None else "",
                            "var_tono": "bien" if (proy.get("var") or 0) >= 0 else "mal", "nota": t("Cierre estimado")},
                           {"nombre": str(aa), "valor": _fmt(proy["real_ant"]), "w": proy["real_ant"] / mayor * 100}])
        cifras = "".join(f'<div><span>{G.e(nombre)}</span><b>{G.e(v)}</b></div>' for nombre, v in filas
                         if nombre not in (t("Cierre estimado"), str(aa)))
    return P.tarjeta(t("¿Cómo cerraría {anio}?", anio=a), f'<div class="rd-cierre">{lado}<div class="rd-cierre-c">{cifras}</div></div>',
                 sub=t("lo que ya se vendió + lo estimado para los meses que faltan"), lectura=lectura)


def _detalle(b: dict) -> None:
    a, aa = b["anio"], b["anio_ant"]
    if b.get("hay_meta"):
        P.grilla([P.tarjeta(t("Cumplimiento acumulado en el año"), G.cumplimiento_acumulado_anios(b["meses"], a, aa),
                            sub=t("enero a cada mes completo con meta"), ancha=True)])
    tabla = detalle_mensual(b)

    def _pct(v):
        return pct(v * 100, 1)

    formatos = {col: (_pct if col.startswith("%") or col == t("Variación") else miles) for col in tabla if col != t("Mes")}
    formatos[t("Δ pp")] = lambda v: puntos(v * 100, 1, signo=True)

    def _atenuar(fila):
        posterior = fila.name < 12 and b["meses"][fila.name]["fuera_corte"]
        return ["color: #64748b" if posterior else "" for _ in fila]

    st.dataframe(tabla.style.format(formatos, na_rep="—").apply(_atenuar, axis=1), hide_index=True, width="stretch")


def render_anios(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None, sheet: str | None = None,
                 filtros: dict | None = None) -> None:
    P.estilos()
    fecha = columna_fecha(df, schema)
    años = años_disponibles(pd.to_datetime(df[fecha], errors="coerce")) if fecha and len(df) else []
    if len(años) < 2:
        # La pestaña existe porque el archivo trae varios años: si ahora hay uno, lo recortó un filtro.
        st.markdown(P.conclusion(t("Año contra año"), t("Con los filtros que tienes puestos solo queda un año"),
                                 t("Quita el filtro de periodo en «🎚️ Filtros» para poder comparar.")), unsafe_allow_html=True)
        return
    cols = st.container(key="aa_controles").columns([1, 1, 1.2, 1], vertical_alignment="bottom")
    hueco = st.container()
    metrica, dim = _ajustes(cols[3], df, schema, dashboard)
    a, aa, hasta = _elegir(cols, años, CV.corte(df, fecha, metrica))
    metas, origen, aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas))
    if dim is None:       # el mismo desglose que elige el Tablero
        dim = (CD.resumen_del_dia(clave, df, schema, dashboard, metas, metrica, None) or {}).get("dim")
    b = CD.calculo((clave, a, aa, hasta), comparar_tabla, (df, schema, metrica, metas, dim, a, aa, hasta, 12))
    if not b:
        hueco.info(t("No hay datos suficientes para comparar {anio} con {anterior}.", anio=a, anterior=aa))
        return
    acum = b.get("acumulado") or {}
    lado = ""
    if acum.get("cumpl") is not None:
        lado = P.medidor(acum["cumpl"], None, pct(acum["cumpl"] * 100, 0), t("de la meta de {anio}", anio=a))
    with hueco:
        st.markdown(P.conclusion(t("{anio} contra {anterior}", anio=a, anterior=aa),
                                 b["titular"].replace(" %", "\u00a0%"),   # «103 %» no se parte en dos renglones
                                 en_palabras(b), b["estado"] or "neutro", lado_html=lado), unsafe_allow_html=True)
        tarjetas = en_kpis(b["kpis"], anio=a, contra=aa, hasta_mes=hasta)
        st.markdown(P.cifras([dict(k, valor=k["valor"].replace(" pp", " " + t("puntos"))) for k in tarjetas]) + procedencia.pista(),
                    unsafe_allow_html=True)
        P.grilla(_tarjetas(_tocable(b)))
    with P.detalle("📋 Detalle mes a mes"):
        _detalle(b)
    if origen:
        st.markdown(f'<p class="rd-pie">{G.e(t("Meta: {origen}.", origen=origen))}</p>', unsafe_allow_html=True)
    if aviso:
        st.caption(aviso)
    procedencia.activar(procedencia.contexto(df, schema, workbook, sheet, filtros, metrica, metas, dim=dim, origen_meta=origen))
