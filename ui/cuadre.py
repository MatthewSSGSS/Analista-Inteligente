"""«⚖️ ¿Por qué no cuadra?»: cuando el panel dice una cifra y otra persona tiene otra.

Dos caminos:
- **Tengo su cifra**: se escribe («100,8 %», «6,4 M») y se busca qué periodo, a quién le falta o qué registros la
  explican (`core/cuadre.py`).
- **Tengo su archivo**: se sube y la diferencia se reparte en causas que suman exactamente lo que falta
  (`core/cuadre_archivos.py`), con las filas de cada una y un Excel para mandarle a la otra persona.

Los archivos se comparan en este computador o servidor; no se guardan ni salen de la app.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import cuadre as Q
from core import cuadre_archivos as CA
from core.diagnostics import _fmt, miles
from core.explorador import columna_fecha
from core.filter_engine import apply_filters
from core.idioma import idioma, t, tn
from core.procedencia import exacto
from core.resumen_dia import metas_disponibles, metrica_principal
from ui import cache_datos as CD
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui.procedencia import frases_de_filtros
from ui.visita import en_vez_de_subir, es_visita

CLAVE_OTRO = "cuadre_otro"          # {"nombre", "libro"}: el archivo de la otra persona, solo en esta sesión
_TIPOS = ["xlsx", "xls", "xlsb", "xlsm", "csv"]
_MAX_TABLA = 300

_CSS = """<style>
.cu-h{display:flex;flex-direction:column;gap:12px;margin:0 0 14px}
.cu-c{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px 16px}
.cu-c .top{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;justify-content:space-between}
.cu-c .tit{font-size:16px;font-weight:700;color:var(--text)!important}.cu-c .tit i{font-style:normal;color:var(--vista-txt,var(--vista))!important;margin-right:8px}
.cu-c .val{font-family:var(--font-display,"Sora",sans-serif);font-size:19px;font-weight:800;font-variant-numeric:tabular-nums;color:var(--text)!important}
.cu-c .val small{display:block;font:500 12px var(--font-sans,inherit);text-align:right;color:var(--muted)!important}
.cu-c p,.cu-c li{font-size:14.5px;line-height:1.5;color:var(--text)!important;margin:6px 0 0}.cu-c p b,.cu-c li b{color:var(--text)!important}
.cu-c ul{margin:4px 0 0;padding-left:18px}.cu-c .hacer{color:var(--muted)!important}.cu-c .hacer b{color:var(--vista-txt,var(--vista))!important}
.cu-c .barra{height:10px;border-radius:5px;background:var(--panel-3);margin:10px 0 2px;overflow:hidden}
.cu-c .barra i{display:block;height:100%;min-width:4px;border-radius:5px;background:var(--vista,#4f46e5)}
.cu-c .barra.al-reves i{background:color-mix(in srgb,var(--vista,#4f46e5) 45%,var(--panel))}
.cu-t{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.cu-t th{font-size:12px;font-weight:600;color:var(--muted)!important;text-align:right;padding:6px 8px;border-bottom:1px solid var(--line)}
.cu-t td{font-size:14px;color:var(--text)!important;text-align:right;padding:8px;border-bottom:1px solid var(--line-soft)}
.cu-t th:first-child,.cu-t td:first-child{text-align:left}.cu-t tr:last-child td{border-bottom:0}
.cu-t .si{color:var(--green-strong)!important;font-weight:700}.cu-t .no{color:var(--amber-strong)!important;font-weight:700}
.cu-caja{overflow-x:auto}
</style>"""


def abrir_otro(nombre: str, libro: dict) -> None:
    """Deja listo el archivo de la otra persona (lo usan el cargador y el ejemplo)."""
    for k in [k for k in st.session_state if str(k).startswith("cuadre_") and k != "cuadre_subida"]:
        st.session_state.pop(k, None)
    st.session_state[CLAVE_OTRO] = {"nombre": nombre, "libro": libro}


def render_cuadre(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict, sheet: str, filtros: dict, en_uso: pd.DataFrame) -> None:
    """`df`: lo que está a la vista; `en_uso`: sin los filtros."""
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    cifra, archivo = st.tabs([t("🔢 Tengo su cifra"), t("📄 Tengo su archivo")],
                             default=t("📄 Tengo su archivo") if st.session_state.get(CLAVE_OTRO) else None)
    with cifra:
        _por_cifra(df, schema, dashboard, workbook, sheet, filtros, en_uso)
    with archivo:
        _por_archivo(df, schema, workbook, sheet, filtros)


# ── Tengo la otra cifra ───────────────────────────────────────────────────
def _resolver(texto, mundos, metrica, otras) -> dict:
    return Q.lectura(Q.buscar(texto, mundos, metrica, otras), texto)


def _por_cifra(df, schema, dashboard, workbook, sheet, filtros, en_uso) -> None:
    fecha, metrica = columna_fecha(df, schema), metrica_principal(df, schema, dashboard)
    if not fecha or not metrica:
        st.markdown(P.conclusion(t("¿Por qué no cuadra?"), t("Para buscar una cifra hace falta una fecha y una columna con valores"),
                                 t("Si tienes el otro archivo, súbelo en la otra pestaña: ahí no hace falta la fecha.")), unsafe_allow_html=True)
        return
    arriba = st.container()
    escrita = st.text_input(t("¿Qué cifra le da a la otra persona?"), key="cuadre_cifra", max_chars=60,
                            placeholder=t("Por ejemplo: 100,8 %  ·  6,4 M  ·  1.234.567"),
                            help=t("Escríbela como la ves en el otro informe. Entre más completa, más seguro el resultado."))
    lectura = Q.lectura({"lecturas": []}, "")
    if escrita.strip():
        item = workbook["sheets"][sheet]
        crudo = item["processed"]
        # Lo que se dejó por fuera también cuenta como explicación. El periodo no se aplica: lo de fuera suele SER un mes.
        columnas = {c: r for c, r in (filtros or {}).items() if not str(c).startswith("__") and c in crudo.columns}
        metas = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)[0]
        clave = CD.firma(df, schema, metrica, fecha, None, escrita.strip(), sheet, CD.firma_tabla(metas), len(en_uso), len(crudo), str(filtros),
                         str(item.get("depuracion")))

        def motor(*_):
            todas = metas_disponibles(en_uso, schema, metrica, fecha, workbook, sheet, {})[0] if len(en_uso) > len(df) else None
            mundos = Q.universos(df, schema, metrica, metas, en_uso, todas, apply_filters(crudo, columnas) if item.get("depuracion") else None,
                                 item["profile"]["schema"])
            r = _resolver(escrita, mundos, metrica, [m for m in schema.get("metrics", []) if m in df.columns])
            return r if r["hallazgos"] or r["tono"] == "neutro" else Q.en_otras_hojas(workbook, sheet, escrita) or r

        guardada = st.session_state.get("cuadre_busqueda")
        if guardada and guardada[0] == clave:
            lectura = guardada[1]
        else:
            with st.spinner(t("Probando periodos, personas y registros…")):
                lectura = motor()
            st.session_state["cuadre_busqueda"] = (clave, lectura)
    arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), lectura["titular"], lectura["texto"], lectura["tono"],
                                 pildora={"bien": t("Encontrada"), "alerta": t("Con estos datos no sale")}.get(lectura["tono"], "")),
                    unsafe_allow_html=True)
    if lectura["hallazgos"]:
        st.markdown('<div class="cu-h">' + "".join(_hallazgo(i, h) for i, h in enumerate(lectura["hallazgos"], 1)) + "</div>", unsafe_allow_html=True)
    elif not escrita.strip():
        st.markdown(P.tarjeta(t("Qué hace"), P.acciones([
            {"titulo": t("Busca el periodo"), "texto": t("Si el otro informe suma hasta noviembre y el tuyo hasta diciembre, te lo dice.")},
            {"titulo": t("Busca a quién le falta"), "texto": t("Una región, un canal o una persona que el otro no está contando.")},
            {"titulo": t("Busca los registros de más o de menos"), "texto": t("Filas repetidas, devoluciones, filtros puestos o lo que dejaste por fuera.")}]),
            toda=True), unsafe_allow_html=True)


def _hallazgo(i: int, h: dict) -> str:
    causas = "".join(f"<li>{G.negrita(c)}</li>" for c in h["causas"])
    pasos = "".join(f'<p class="hacer"><b>{G.e(t("Qué hacer:"))}</b> {G.negrita(p)}</p>' for p in h["pasos"])
    return (f'<div class="cu-c"><div class="top"><span class="tit"><i>{i}</i>{G.e(h["titulo"])}</span><span class="val">{G.e(h["valor"])}</span></div>'
            + (f"<ul>{causas}</ul>" if causas else f"<p>{G.e(t('Es la misma cifra que muestra el panel.'))}</p>")
            + (f"<p>{G.negrita(h['panel'])}</p>" if h["panel"] else "") + pasos + "</div>")


# ── Tengo el otro archivo ─────────────────────────────────────────────────
def _recibir() -> None:
    """El archivo de la otra persona, leído una sola vez."""
    if es_visita():
        from ui.guia import pedir_ejemplo
        if not st.session_state.get(CLAVE_OTRO):
            st.button(t("▶️ Probar con el ejemplo"), key="cuadre_ejemplo", on_click=pedir_ejemplo, args=("cuadre",), type="primary")
        en_vez_de_subir("visita_entrar_cuadre")
        return
    subida = st.file_uploader(t("El archivo de la otra persona"), type=_TIPOS, key="cuadre_subida",
                              help=t("Excel o CSV. No reemplaza el que tienes abierto y no se guarda."))
    if subida is None:
        return
    marca = (subida.name, subida.size, getattr(subida, "file_id", ""))
    if st.session_state.get("cuadre_marca") == marca:
        return
    from core.loader import load_workbook
    try:
        with st.spinner(t("Leyendo el otro archivo…")):
            libro = load_workbook(subida)
    except Exception:
        st.session_state["cuadre_marca"] = marca
        st.error(t("No pude leer ese archivo. Ábrelo en Excel, guárdalo como .xlsx y vuelve a subirlo."))
        return
    abrir_otro(subida.name, libro)
    st.session_state["cuadre_marca"] = marca


def _por_archivo(df, schema, workbook, sheet, filtros) -> None:
    arriba = st.container()
    _recibir()
    otro = st.session_state.get(CLAVE_OTRO)
    if not otro:
        arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), t("Sube el archivo con el que la otra persona sacó su cifra"),
                                     t("Te digo en qué mes, en quién y en cuánto se diferencian, con las filas exactas. Los nombres de las columnas "
                                       "pueden ser distintos.")), unsafe_allow_html=True)
        return
    libro = otro["libro"]
    a = {"df": df, "schema": schema}
    clave = CD.firma(df, schema, sheet, None, None, otro["nombre"], id(libro))
    hojas = [n for n, i in libro["sheets"].items() if isinstance(i, dict) and isinstance(i.get("processed"), pd.DataFrame) and len(i["processed"])]
    if not hojas:
        arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), t("El otro archivo no trae ninguna tabla con datos"), "", "alerta"), unsafe_allow_html=True)
        return
    st.caption(t("Comparando con **{archivo}**", archivo=otro["nombre"]))
    with st.expander(t("⚙️ Ajustar: hoja y columnas"), expanded=False):
        cols = st.columns(3)
        if st.session_state.get("cuadre_hoja") not in hojas:
            st.session_state["cuadre_hoja"] = CA.mejor_hoja(a, libro, sheet) or hojas[0]
        hoja = cols[0].selectbox(t("Hoja del otro archivo"), hojas, key="cuadre_hoja")
        b = {"df": libro["sheets"][hoja]["processed"], "schema": libro["sheets"][hoja]["profile"]["schema"]}
        pares = _guardado("cuadre_pares", (clave, hoja), lambda: CA.emparejar(a, b))
        mias, suyas = CA.metricas(df, schema), CA.metricas(b["df"], b["schema"])
        if mias and suyas:
            if st.session_state.get("cuadre_mia") not in mias:
                st.session_state["cuadre_mia"] = pares["metricas"][0][0] if pares["metricas"] else mias[0]
            mia = cols[1].selectbox(t("Tu cifra"), mias, key="cuadre_mia")
            sugerida = dict(pares["metricas"]).get(mia, suyas[0])
            llave = f"cuadre_suya_{mias.index(mia)}_{hojas.index(hoja)}"
            if st.session_state.get(llave) not in suyas:
                st.session_state[llave] = sugerida
            suya = cols[2].selectbox(t("La cifra del otro"), suyas, key=llave)
            pares = {**pares, "metricas": [(mia, suya)] + [p for p in pares["metricas"] if p[0] != mia and p[1] != suya]}
    if not mias or not suyas:
        arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), t("No hay una cifra que se pueda comparar"),
                                     t("Uno de los dos no trae columnas con valores. Prueba con otra hoja en «⚙️ Ajustar: hoja y columnas».")), unsafe_allow_html=True)
        return
    with st.spinner(t("Comparando los dos archivos…")):
        firma = (clave, hoja, tuple(pares["metricas"]), idioma())
        filas = _guardado("cuadre_totales", firma, lambda: CA.totales(a, b, pares))
        tipo = "real"
        if any(f["tipo"] == "meta" and f["metrica"] == mia for f in filas):
            tipo = st.segmented_control(t("Qué revisar"), ["real", "meta"], default="real", key="cuadre_tipo",
                                        format_func=lambda x: str(mia) if x == "real" else t("La meta")) or "real"
        r = _guardado("cuadre_resultado", (firma, mia, tipo), lambda: CA.comparar(a, b, pares, mia, tipo))
    if r is None:
        arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), t("No pude comparar esas dos columnas"),
                                     t("Elige otras en «⚙️ Ajustar: hoja y columnas».")), unsafe_allow_html=True)
        return
    L = CA.lectura(r, filas)
    arriba.markdown(P.conclusion(t("¿Por qué no cuadra?"), L["titular"], L["texto"], L["tono"],
                                 pildora=t("Cuadra") if L["tono"] == "bien" else t("No cuadra")), unsafe_allow_html=True)
    puestos = frases_de_filtros(workbook["sheets"][sheet]["processed"], filtros)
    if puestos:
        st.info(t("De tu archivo se compara solo lo que tienes filtrado: {filtros}.", filtros=" · ".join(puestos)))
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    if r["causas"]:
        st.markdown(P.titulo(t("Por qué no cuadran"), t("las causas suman exactamente la diferencia")), unsafe_allow_html=True)
        _causas(r)
    _donde(r)
    if len(filas) > 1:
        st.markdown(P.tarjeta(t("Qué cuadra y qué no"), _tabla_totales(filas), toda=True), unsafe_allow_html=True)
    _detalle(r, L, filas, workbook.get("filename") or sheet, otro["nombre"], (firma, mia, tipo))


def _guardado(nombre: str, firma, hacer):
    """Lo caro, una sola vez por comparación. En la sesión y no en la caché común: trae las tablas de dos archivos."""
    previo = st.session_state.get(nombre)
    if not previo or previo[0] != firma:
        previo = st.session_state[nombre] = (firma, hacer())
    return previo[1]


def _signo(v: float) -> str:
    return ("+" if v > 0 else "") + _fmt(v)


def _causas(r: dict) -> None:
    mayor = max((abs(c["monto"]) for c in r["causas"]), default=0) or 1.0
    salida = []
    for i, c in enumerate(r["causas"], 1):
        # Donde el texto no lo dice ya, cuántos registros son.
        cuantos = t("{n} registros", n=miles(c["n"])) if c["clave"] in ("meses", "corte", "elementos") else ""
        salida.append(
            f'<div class="cu-c"><div class="top"><span class="tit"><i>{i}</i>{G.e(c["titulo"])}</span>'
            f'<span class="val" title="{G.e(exacto(c["monto"]))}">{G.e(_signo(c["monto"]))}{f"<small>{G.e(cuantos)}</small>" if cuantos else ""}</span></div>'
            f'<div class="barra{" al-reves" if c["monto"] * r["dif"] < 0 else ""}"><i style="width:{abs(c["monto"]) / mayor * 100:.1f}%"></i></div>'
            f'<p>{G.negrita(c["texto"])}</p>'
            f'<p class="hacer"><b>{G.e(t("Qué hacer:"))}</b> {G.negrita(c["hacer"])}</p></div>')
    st.markdown('<div class="cu-h">' + "".join(salida) + "</div>", unsafe_allow_html=True)


def _barras(filas: list[dict]) -> str:
    """Solo los que no cuadran: cuánto tiene de más (o de menos) tu archivo en cada uno."""
    mayor = max((abs(f["dif"]) for f in filas), default=0) or 1.0
    return '<div class="or-barras">' + G.barras_h([{"nombre": f["nombre"], "valor": _signo(f["dif"]), "w": abs(f["dif"]) / mayor * 100,
                        "nota": t("Tu archivo: {a} · el otro: {b}", a=exacto(f["a"] or 0.0), b=exacto(f["b"] or 0.0))} for f in filas]) + "</div>"


def _donde(r: dict) -> None:
    tarjetas = []
    if r["por_mes"]:
        malos = [m for m in r["por_mes"] if not m["igual"]]
        bien = len(r["por_mes"]) - len(malos)
        if malos:
            malos = sorted(sorted(malos, key=lambda m: -abs(m["dif"]))[:12], key=lambda m: m["mes"])
            nota = tn(bien, "{n} mes cuadra exacto", "{n} meses cuadran exacto") if bien else t("ningún mes cuadra exacto")
            tarjetas.append(P.tarjeta(t("En qué meses"), _barras(malos), sub=nota, ancha=True))
    opciones = {d: x for d, x in r["por_dim"].items() if len(x) > 1 and (x["dif"].abs() > 0.005).any()}
    if opciones:
        from core.cuadre import es_codigo
        nombres = [d for d in opciones if not es_codigo(opciones[d]["nombre"])] or list(opciones)
        defecto = r["dim"] if r["dim"] in nombres else nombres[0]
        if st.session_state.get("cuadre_dim") not in nombres:
            st.session_state["cuadre_dim"] = defecto
        dim = st.selectbox(t("Ver la diferencia por"), nombres, key="cuadre_dim") if len(nombres) > 1 else nombres[0]
        x = opciones[dim]
        malos = x[x["dif"].abs() > 0.005]
        bien = len(x) - len(malos)
        nota = tn(bien, "{n} cuadra exacto", "{n} cuadran exacto") if bien else t("ninguno cuadra exacto")
        if len(malos) > 12:
            nota += " · " + t("van los {n} con más diferencia", n=12)
        tarjetas.append(P.tarjeta(t("En quién · por {dimension}", dimension=dim), _barras(malos.head(12).to_dict("records")), sub=nota, ancha=True))
    if tarjetas:
        P.grilla(tarjetas)
        st.markdown(f'<p class="rd-pie">{G.e(t("Con «+» tu archivo tiene de más; con «-», de menos."))}</p>', unsafe_allow_html=True)


def _tabla_totales(filas: list[dict]) -> str:
    cab = "".join(f"<th>{G.e(x)}</th>" for x in (t("Cifra"), t("Tu archivo"), t("El otro archivo"), t("Diferencia"), ""))
    cuerpo = "".join(
        f'<tr><td>{G.e(f["nombre"])}</td><td>{G.e(exacto(f["a"]))}</td><td>{G.e(exacto(f["b"]))}</td>'
        f'<td>{G.e("0" if f["igual"] else ("+" if f["dif"] > 0 else "") + exacto(f["dif"]))}</td>'
        f'<td class="{"si" if f["igual"] else "no"}">{G.e(t("✓ Cuadra") if f["igual"] else t("No cuadra"))}</td></tr>' for f in filas)
    return f'<div class="cu-caja"><table class="cu-t"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table></div>'


def _detalle(r, L, filas, mio, suyo, firma) -> None:
    for i, c in enumerate(r["causas"], 1):
        lados = [(x, CA.registros(r, c, x)) for x in ("a", "b")]
        lados = [(x, d) for x, d in lados if len(d)]
        if not lados:
            continue
        with st.expander(t("🧾 Ver las filas de la causa {n}: {causa}", n=i, causa=c["titulo"])):
            for x, d in lados:
                st.markdown(f'**{t("En tu archivo") if x == "a" else t("En el otro archivo")}** · {t("{n} filas", n=miles(len(d)))}')
                st.dataframe(d.head(_MAX_TABLA), hide_index=True, width="stretch", key=f"cuadre_filas_{i}_{x}")
                if len(d) > _MAX_TABLA:
                    st.caption(t("Van las primeras {n}. El Excel las trae todas.", n=miles(_MAX_TABLA)))
    from ui.components.descarga import preparar_y_descargar

    def armar():
        from ui.report_cuadre import excel_cuadre
        return excel_cuadre(r, L, filas, str(mio), str(suyo))

    preparar_y_descargar("cuadre_excel", firma, armar, t("por_que_no_cuadra.xlsx"),
                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         preparar=t("📥 Preparar el Excel para mandarlo"), descargar=t("⬇️ Descargar la comparación (Excel)"),
                         ayuda=t("Las causas, mes por mes, uno por uno y las filas exactas: para que la otra persona lo revise."), primario=True)
