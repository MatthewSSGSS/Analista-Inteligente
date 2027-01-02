"""«¿De dónde sale este número?»: la ventana que se abre al tocar una cifra y la pantalla para armar cualquier otra.

- `activar`: lo llama cada vista con cifras tocables (Inicio, Tablero, Avance, Año contra año). Monta el oyente
  (`ui/web/origen.js`) y, si alguien tocó algo, abre la ventana con la cuenta.
- `render_procedencia`: la pantalla «🔗 ¿De dónde sale?»: se elige cifra, periodo y quién, y se ve lo mismo en grande.
- `render_cuenta`: el dibujo de la cuenta, común a las dos.

La cuenta la hace `core/procedencia.py`, desde los registros; aquí solo se dibuja.
"""
from __future__ import annotations

import html
import re

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core import procedencia as O
from core.diagnostics import miles
from core.explorador import columna_fecha
from core.filter_engine import describir_regla, periodo_recorta
from core.idioma import mes_y_anio, pct, t
from core.resumen_dia import metrica_principal
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui.components.escena import disponible, escena
from ui.layouts.tabs import VISTA_CUADRE, ir_a
from visualization.charts import metric_candidates

_PEDIDO = "origen_pedido"
_MAX_TABLA = 300

_CSS = """<style>
.or-top{display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 18px;margin:0 0 4px}
.or-cifra{font-family:var(--font-display,"Sora",sans-serif);font-size:clamp(34px,5vw,52px);font-weight:800;line-height:1;color:var(--vista-txt,var(--vista,#4f46e5))!important}
.or-que{font-size:15px;font-weight:700;color:var(--text)!important}.or-que small{display:block;font-size:12.5px;font-weight:500;color:var(--muted)!important}
.or-frase{font-size:15px;line-height:1.5;color:var(--text)!important;margin:8px 0 14px}
.or-cuenta{display:flex;flex-wrap:wrap;align-items:stretch;gap:10px;margin:0 0 12px}
.or-b{flex:1 1 170px;min-width:0;background:var(--panel-2,var(--panel));border:1px solid var(--line);border-radius:14px;padding:12px 14px;display:flex;flex-direction:column;gap:3px}
.or-b small{font-size:12px;line-height:1.35;font-weight:600;color:var(--muted)!important}
.or-b b{font-family:var(--font-display,"Sora",sans-serif);font-size:20px;font-variant-numeric:tabular-nums;color:var(--text)!important;overflow-wrap:anywhere;margin-top:auto}
.or-b span{font-size:12px;color:var(--muted)!important}
.or-b.fin{background:color-mix(in srgb,var(--vista,#4f46e5) 10%,var(--panel));border-color:color-mix(in srgb,var(--vista,#4f46e5) 45%,var(--line))}
.or-b.fin b{color:var(--vista-txt,var(--vista,#4f46e5))!important}
.or-s{display:flex;align-items:center;font-size:24px;font-weight:700;color:var(--muted)!important}
.or-check{display:flex;gap:10px;align-items:flex-start;border-radius:12px;padding:10px 14px;font-size:14px;line-height:1.45;margin:0 0 14px;color:var(--text)!important;
  background:color-mix(in srgb,var(--green) 11%,transparent);border:1px solid color-mix(in srgb,var(--green) 35%,transparent)}
.or-check.ojo{background:color-mix(in srgb,var(--amber) 12%,transparent);border-color:color-mix(in srgb,var(--amber) 40%,transparent)}
.or-check i{font-style:normal;font-weight:800;color:var(--green-strong)}.or-check.ojo i{color:var(--amber-strong)}
.or-notas{margin:0 0 14px;padding-left:18px;font-size:14px;line-height:1.55;color:var(--text)!important}.or-notas b{color:var(--text)!important}
.or-paso{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 14px;padding:8px 0;border-top:1px solid var(--line-soft)}
.or-paso:first-child{border-top:0}.or-paso .n{font-weight:800;font-variant-numeric:tabular-nums;color:var(--text)!important}
.or-paso .q{font-size:14px;color:var(--text)!important}.or-paso .q small{display:block;color:var(--muted)!important;font-size:12.5px}
.or-paso .b{grid-column:1/-1;height:7px;border-radius:4px;background:var(--panel-3)}.or-paso .b i{display:block;height:100%;min-width:3px;border-radius:4px;background:color-mix(in srgb,var(--vista,#4f46e5) 45%,var(--panel))}
.or-paso.fin .b i{background:var(--vista,#4f46e5)}
.or-pista{display:flex;align-items:center;gap:7px;font-size:13px;color:var(--muted)!important;margin:-6px 0 12px}
.or-pista i{width:13px;height:13px;flex:none;background:var(--vista-txt,var(--vista,#4f46e5));-webkit-mask:var(--or-lupa) center/contain no-repeat;mask:var(--or-lupa) center/contain no-repeat}
.st-key-or_oyente{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important}
@media (max-width:640px){.or-b{flex:1 1 100%}.or-s{width:100%;justify-content:center;font-size:20px;line-height:.8}}
</style>"""


# ── Lo que hay abierto ────────────────────────────────────────────────────
def contexto(df, schema, workbook, sheet, filtros, metrica, metas=None, modo="historico", dim=None, origen_meta="") -> dict:
    """Todo lo que la cuenta necesita saber de lo que está en pantalla."""
    return {"df": df, "schema": schema, "item": ((workbook or {}).get("sheets") or {}).get(sheet), "filtros": filtros or {},
            "metrica": metrica, "metas": metas, "modo": modo, "dim": dim, "origen_meta": origen_meta or ""}


def frases_de_filtros(df_base: pd.DataFrame, filtros: dict) -> list[str]:
    """Los filtros puestos, en palabras (el periodo solo si recorta algo)."""
    frases = [f for f in (describir_regla(c, r) for c, r in (filtros or {}).items() if not str(c).startswith("__")) if f]
    regla = (filtros or {}).get("__date__")
    if isinstance(regla, dict) and regla.get("column") in df_base.columns and periodo_recorta(df_base[regla["column"]], regla):
        frases.insert(0, describir_regla(t("Periodo"), {"op": "date_between", "value": [regla.get("start"), regla.get("end")]}))
    buscado = str(st.session_state.get("natural_query_search") or "").strip()
    return frases + ([t("Búsqueda «{consulta}»", consulta=buscado)] if buscado else [])


def pedir(pedido: str) -> None:
    """Para un `on_click`: abre la cuenta en la próxima ejecución."""
    st.session_state[_PEDIDO] = pedido


def _al_tocar() -> None:
    valor = getattr(st.session_state.get("origen_js"), "accion", None)
    if isinstance(valor, dict) and valor.get("pedido"):
        pedir(str(valor["pedido"])[:2000])


def pista() -> str:
    """La línea que enseña que las cifras se tocan. Vacía si este navegador o versión no las puede escuchar."""
    return f'<p class="or-pista"><i></i>{html.escape(t("Toca una cifra, una barra o un mes para ver de dónde sale."))}</p>' if disponible() else ""


def activar(ctx: dict) -> None:
    """Al final de una vista con cifras tocables: escucha y, si se tocó una, abre su cuenta."""
    st.markdown(_CSS, unsafe_allow_html=True)
    with st.container(key="or_oyente"):
        escena("origen", {}, clave="origen_js", al_cambiar=_al_tocar)
    pedido = st.session_state.pop(_PEDIDO, None)
    if pedido:
        _abrir(pedido, ctx)


def _abrir(pedido: str, ctx: dict) -> None:
    @st.dialog(t("¿De dónde sale este número?"), width="large")
    def _ventana():
        campos = O.leer_pedido(pedido)
        with st.spinner(t("Volviendo a sumar los registros…")):
            e = O.explicar(ctx["df"], ctx["schema"], ctx["metrica"], campos, ctx["metas"], ctx["modo"], ctx["dim"], campos.get("visto"))
        if e is None:
            st.info(t("Esa cifra no se puede abrir con los datos que están a la vista. Prueba quitando filtros."))
            return
        render_cuenta(e, ctx, "dlg")
        # Dentro de la ventana un clic solo la redibuja a ella: para cambiar de pantalla hay que volver a correr todo.
        if st.button(t("⚖️ ¿A otra persona le da distinto?"), key="or_no_cuadra"):
            ir_a(VISTA_CUADRE)
            st.rerun()

    _ventana()


# ── El dibujo ─────────────────────────────────────────────────────────────
def _bloques(e: dict) -> str:
    """La cuenta con sus cifras: [Ventas] ÷ [Meta] = [95 %]."""
    salida = []
    for pieza in re.findall(r"\{\d\}|[÷×−()]|\d+", e["plantilla"]):
        if pieza.startswith("{"):
            p = e["partes"][int(pieza[1])]
            detalle = (t("suma de {n} registros", n=miles(p["n"])) if p["tipo"] == "registros" else
                       t("{n} metas sumadas", n=miles(p["n"])) if p["tipo"] == "meta" else p.get("nota") or "")
            salida.append(f'<div class="or-b"><small>{G.e(p["nombre"])}</small><b>{G.e(p["texto"])}</b><span>{G.e(detalle)}</span></div>')
        else:
            salida.append(f'<span class="or-s">{G.e(pieza)}</span>')
    if len(salida) > 1:
        salida.append(f'<span class="or-s">=</span><div class="or-b fin"><small>{G.e(e["titulo"])}</small><b>{G.e(e["preciso"])}</b>'
                      f'<span>{G.e(t("el panel lo muestra como {cifra}", cifra=e["cifra"]))}</span></div>')
    return '<div class="or-cuenta">' + "".join(salida) + "</div>"


def _comprobacion(e: dict) -> str:
    n = sum(p["n"] for p in e["partes"] if p["tipo"] == "registros")
    if e["cuadra"] is False:
        return (f'<div class="or-check ojo"><i>!</i><span>'
                f'{G.e(t("Al volver a sumar da {cifra} y el panel muestra {visto}. Revisa si cambiaste un filtro o la cifra que se analiza.", cifra=e["cifra"], visto=e["visto"]))}</span></div>')
    texto = (t("Se volvieron a sumar los {n} registros, uno por uno, y da la misma cifra que muestra el panel.", n=miles(n)) if e["cuadra"]
             else t("Se sumaron los {n} registros, uno por uno.", n=miles(n)))
    return f'<div class="or-check"><i>✓</i><span>{G.e(texto)}</span></div>'


def _pasos(pasos: list[dict]) -> str:
    total = max(1, pasos[0]["n"])
    return '<div class="or-pasos">' + "".join(
        f'<div class="or-paso{" fin" if p.get("fin") else ""}"><span class="q">{G.e(p["texto"])}'
        + (f'<small>{G.e(p["nota"])}</small>' if p["nota"] else "") + f'</span><span class="n">{G.e(miles(p["n"]))}</span>'
        f'<span class="b"><i style="width:{min(100.0, p["n"] / total * 100):.1f}%"></i></span></div>' for p in pasos) + "</div>"


def _barras(filas: list[dict], total: float) -> str:
    """Cada quién con su parte; con meta, además su cumplimiento."""
    mayor = max((abs(f["valor"]) for f in filas), default=0) or 1.0
    return '<div class="or-barras">' + G.barras_h([{"nombre": f["nombre"], "valor": O.exacto(f["valor"], 0), "w": abs(f["valor"]) / mayor * 100,
                        "tono": "mal" if f["valor"] < 0 else "",
                        "var": (t("{valor} de su meta", valor=pct(f["valor"] / f["meta"] * 100, 0)) if f.get("meta") else
                                pct(f["valor"] / total * 100, 1) if total else ""),
                        "nota": t("{n} registros", n=miles(f["n"]))} for f in filas]) + "</div>"


def render_cuenta(e: dict, ctx: dict, clave: str, encabezado: bool = True) -> None:
    """La cifra, su cuenta, la comprobación, quiénes la forman, el recorrido, los registros y el Excel. Los estilos los
    pone quien llama (la ventana usa los de la página que tiene detrás)."""
    sub = e["preciso"] if e["preciso"] != e["cifra"] else str(e["etiqueta"])
    notas = "".join(f"<li>{G.negrita(n)}</li>" for n in e["notas"])
    if ctx.get("origen_meta") and any(p["tipo"] == "meta" for p in e["partes"]):
        notas += f'<li>{G.e(t("Meta: {origen}.", origen=ctx["origen_meta"]))}</li>'
    arriba = (f'<div class="or-top"><span class="or-cifra">{G.e(e["cifra"])}</span><span class="or-que">{G.e(e["titulo"])}<small>{G.e(sub)}</small></span></div>'
              if encabezado else "")          # la pantalla ya abre con la cifra en su conclusión
    st.markdown(f'{arriba}<p class="or-frase">{G.e(e["frase"])}</p>{_bloques(e)}{_comprobacion(e)}'
                + (f'<ul class="or-notas">{notas}</ul>' if notas else ""), unsafe_allow_html=True)
    total = e["partes"][0]["valor"]
    if e["por_dim"]:
        d = e["por_dim"]
        st.markdown(P.tarjeta(t("Quiénes la forman · por {dimension}", dimension=d["dim"]), _barras(d["filas"], total),
                              sub=t("suman {total}", total=O.exacto(total)), toda=True), unsafe_allow_html=True)
    if e["por_mes"]:
        st.markdown(P.tarjeta(t("Mes por mes"), _barras(e["por_mes"], total), sub=t("suman {total}", total=O.exacto(total)), toda=True),
                    unsafe_allow_html=True)
    pasos = O.recorrido(ctx["item"], ctx["df"], frases_de_filtros(ctx["item"]["processed"], ctx["filtros"]), e) if ctx.get("item") else []
    if pasos:
        st.markdown(P.tarjeta(t("Del archivo a esta cifra"), _pasos(pasos), sub=t("cuántos registros quedan en cada paso"), toda=True),
                    unsafe_allow_html=True)
    for i, p in enumerate(e["partes"]):
        if p["tipo"] == "numero":
            continue
        rotulo = (t("🧾 Ver los {n} registros · {nombre}", n=miles(p["n"]), nombre=p["nombre"]) if p["tipo"] == "registros"
                  else t("🎯 Ver las {n} metas · {nombre}", n=miles(p["n"]), nombre=p["nombre"]))
        with st.expander(rotulo):
            st.dataframe(O.registros(e, i, _MAX_TABLA), hide_index=True, width="stretch", key=f"or_tabla_{clave}_{i}")
            if p["n"] > _MAX_TABLA:
                st.caption(t("Van los {n} que más pesan. El Excel los trae todos.", n=_MAX_TABLA))
    _excel(e, pasos, clave)


def _excel(e: dict, pasos: list[dict], clave: str) -> None:
    """En dos pasos, pero sin `st.rerun()` de toda la página: dentro de la ventana la cerraría."""
    from core.idioma import idioma
    from ui.components.colores import color_elegido, informe_en_color
    firma = (O.texto_pedido(**e["pedido"]), str(e["metrica"]), e["resultado"], idioma(), color_elegido())
    hueco = st.empty()
    listo = st.session_state.get("or_excel")
    if not listo or listo[0] != firma:
        if not hueco.button(t("📥 Preparar el Excel con las fórmulas"), key=f"or_preparar_{clave}",
                            help=t("Trae los registros y la cuenta como fórmulas de Excel: cualquiera la puede comprobar.")):
            return
        from ui.report_cuadre import excel_cuenta
        with hueco, st.spinner(t("Armando el Excel…")), informe_en_color(color_elegido()):
            listo = st.session_state["or_excel"] = (firma, excel_cuenta(e, pasos))
    hueco.download_button(t("⬇️ Descargar el Excel"), listo[1], t("de_donde_sale.xlsx"),
                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"or_bajar_{clave}", type="primary")


# ── La pantalla ───────────────────────────────────────────────────────────
def render_procedencia(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict, sheet: str, filtros: dict, metas_de_vista) -> None:
    """`metas_de_vista(metrica)` → (metas, origen): las mismas del Tablero."""
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    fecha = columna_fecha(df, schema)
    f = pd.to_datetime(df[fecha], errors="coerce").dropna() if fecha else pd.Series(dtype="datetime64[ns]")
    if f.empty:
        st.markdown(P.conclusion(t("¿De dónde sale?"), t("Este archivo no tiene una fecha"),
                                 t("La cuenta se arma por meses. En «🔎 Columnas» puedes decir cuál columna es la fecha.")), unsafe_allow_html=True)
        return
    arriba = st.container()
    meses = list(pd.period_range(f.min(), f.max(), freq="M"))
    metricas = list(dict.fromkeys([m for m in metric_candidates(df, schema) if m in df.columns] + [CV.CONTEO]))
    grupos = set(schema.get("categorical", [])) | set(schema.get("ids", [])) | set(schema.get("geography", []))
    dims = [c for c in df.columns if c in grupos and 2 <= df[c].nunique(dropna=True) <= 2000]
    guardado = st.session_state.get("or_guardado", {})

    def lista(col, rotulo, clave, opciones, defecto, **kw):
        # Lo elegido sobrevive al cambio de vista (Streamlit borra los controles que no se dibujan).
        if st.session_state.get(clave) not in opciones:
            previo = guardado.get(clave)
            st.session_state[clave] = previo if previo in opciones else defecto
        return col.selectbox(rotulo, opciones, key=clave, **kw)

    principal = metrica_principal(df, schema, dashboard)
    c = CV.corte(df, fecha, principal)
    enero = pd.Period(year=c["mes"].year, month=1, freq="M") if c else meses[0]
    fila = st.container(key="or_controles").columns([1.3, 1, 1, 1.1, 1.5], vertical_alignment="bottom")
    nombre = lambda p: mes_y_anio(p, largo=True).capitalize()
    metrica = lista(fila[0], t("Cifra"), "or_metrica", metricas, principal if principal in metricas else metricas[0],
                    format_func=lambda m: t("Registros") if m == CV.CONTEO else str(m))
    desde = lista(fila[1], t("Desde"), "or_desde", meses, enero if enero in meses else meses[0], format_func=nombre)
    hasta = lista(fila[2], t("Hasta"), "or_hasta", meses, meses[-1], format_func=nombre)
    dim = lista(fila[3], t("De quién"), "or_dim", [None] + dims, None, format_func=lambda d: t("Todo el grupo") if d is None else str(d))
    valor = None
    if dim is not None:
        valores = sorted(df[dim].dropna().astype(str).unique(), key=str.casefold)
        valor = lista(fila[4], str(dim), "or_valor", valores, valores[0])
    st.session_state["or_guardado"] = {"or_metrica": metrica, "or_desde": desde, "or_hasta": hasta, "or_dim": dim, "or_valor": valor}
    metas, origen = metas_de_vista(metrica)
    from core.como_vamos import dimension_sugerida
    ctx = contexto(df, schema, workbook, sheet, filtros, metrica, metas, dim=dimension_sugerida(df, schema, metas), origen_meta=origen)
    e = O.explicar(df, schema, metrica, {"que": "libre", "desde": str(min(desde, hasta)), "hasta": str(max(desde, hasta)),
                                         "dim": dim, "valor": valor}, metas, dim_base=ctx["dim"])
    with arriba:
        if e is None:
            st.markdown(P.conclusion(t("¿De dónde sale?"), t("No hay registros con esa combinación"),
                                     t("Prueba con otro periodo o con otra persona."), "alerta"), unsafe_allow_html=True)
        else:
            st.markdown(P.conclusion(t("¿De dónde sale?"), t("{titulo}: **{cifra}**", titulo=e["titulo"], cifra=e["preciso"]),
                                     t("Elige abajo la cifra, el periodo y de quién. También puedes tocar cualquier tarjeta, barra o mes en "
                                       "Inicio, el Tablero, Avance y Año contra año.")), unsafe_allow_html=True)
    if e is not None:
        render_cuenta(e, ctx, "pan", encabezado=False)
