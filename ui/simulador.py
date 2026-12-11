"""«🧪 Simulador»: ¿cómo cerraría el mes si…? (core/simulador.py)

Con la plantilla de lectura: la conclusión y las cifras arriba (cambian con el escenario), el
tablero de palancas visible (es la herramienta, no un ajuste escondido) y debajo de dónde sale
la diferencia, quién la mueve, si es realista y qué tan confiable es la base.

Solo se ejecuta la vista activa y Streamlit olvida los widgets que no dibuja: el escenario se
guarda aparte (`sim_escenario`) para que sobreviva al cambiar de vista.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core import simulador as S
from core.diagnostics import _fmt
from core.explorador import columna_fecha
from core.resumen_dia import metas_disponibles
from ui import cache_datos as CD
from core.territorio_plan import columna_cuenta
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from visualization.charts import metric_candidates

_NORMAL = "Lo normal (la proyección)"
_CSS = """<style>
.st-key-sim_palancas{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 18px!important;
  box-shadow:var(--shadow-md);margin:4px 0 14px}
.sim-h{font-family:var(--font-display,"Sora",sans-serif);font-size:16px;font-weight:800;color:var(--text)!important;margin:0 0 2px}
.sim-s{font-size:12.5px;color:var(--muted)!important;margin:0 0 8px}
</style>"""


def _guardado() -> dict:
    return st.session_state.setdefault("sim_escenario", S.escenario_vacio() | {"tabla": None})


def _dims(df, schema, metas) -> list:
    fechas = set(schema.get("dates", []))
    candidatas = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                  and c not in fechas and 2 <= df[c].nunique(dropna=True) <= 200]
    con_meta = [c for c in candidatas if metas is not None and c in metas.columns]
    # Primero las que tienen meta, de la más detallada (las personas) a la más general; entre un
    # código y un nombre de lo mismo, el nombre (un gerente no lee «1001»).
    ids = set(schema.get("ids", []))

    def orden(c):
        return (c in ids or bool(pd.api.types.is_numeric_dtype(df[c])), -df[c].nunique())
    return sorted(con_meta, key=orden) + sorted([c for c in candidatas if c not in con_meta],
                                                key=lambda c: (c in ids, df[c].nunique()))


def _barras(filas: list) -> list:
    tope = max([abs(f["delta"]) for f in filas] or [1.0]) or 1.0
    return [{"nombre": f["nombre"], "valor": f["valor"], "w": abs(f["delta"]) / tope * 100,
             "tono": "bien" if f["delta"] > 0 else "mal"} for f in filas]


def render_simulador(df: pd.DataFrame, schema: dict, dashboard: dict | None = None, workbook: dict | None = None,
                     sheet: str | None = None, filtros: dict | None = None) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    fecha = columna_fecha(df, schema)
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns
                and not any(x in str(m).lower() for x in ("meta", "presupuesto", "objetivo", "%", "cumpl"))]
    if not fecha or not metricas:
        st.markdown(P.conclusion("Simulador", "Para simular el cierre hacen falta una fecha y una cifra que sumar.",
                                 "Este archivo no trae las dos cosas que el motor haya podido reconocer.", "alerta"),
                    unsafe_allow_html=True)
        return
    g = _guardado()
    preferida = schema.get("metrica_preferida") or (dashboard or {}).get("primary_metric")
    hueco_conc, hueco_cifras = st.empty(), st.empty()
    with st.container(key="sim_acciones", horizontal=True, gap="small", vertical_alignment="center"):
        ajustes = st.popover("⚙️ Qué simular")
        reiniciar = st.button("↺ Volver a la base", key="sim_reiniciar",
                              help="Quita todas las palancas: el cierre vuelve a la proyección del tablero.")
    if reiniciar:
        st.session_state["sim_escenario"] = g = S.escenario_vacio() | {"tabla": None}
        for k in [k for k in st.session_state if str(k).startswith("sim_w_")]:
            st.session_state.pop(k, None)
    metrica = ajustes.selectbox("Cifra", metricas, index=metricas.index(preferida) if preferida in metricas else 0,
                                key="sim_w_metrica")
    metas, _origen, _aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    dims = _dims(df, schema, metas)
    dim = ajustes.selectbox("Por persona o grupo", dims, key="sim_w_dim",
                            help="A quién se le pueden mover las palancas una por una. Primero las que tienen meta.") \
        if dims else None
    if dim is not None:
        metas, _origen, _aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros, dim)
    texto = [c for c in df.columns if c not in set(metricas) | set(schema.get("dates", []))]
    cuenta = columna_cuenta(df, texto, excluir=(dim,))
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas), cuenta)
    base = CD.base_simulacion(clave, df, fecha, metrica, metas, dim, cuenta)
    if base is None:
        hueco_conc.markdown(P.conclusion("Simulador", "No hay datos con fecha para simular.", tono="alerta"),
                            unsafe_allow_html=True)
        return
    if base.get("cerrado"):
        hueco_conc.markdown(P.conclusion(
            "Simulador", f"{CV._mes(base['corte']['mes'].to_timestamp()).capitalize()} ya está cerrado: no queda mes "
            "por simular.", "El simulador mueve lo que FALTA del mes en curso. Cuando lleguen datos del mes siguiente, "
            "podrás probar escenarios de cierre.", "neutro"), unsafe_allow_html=True)
        return
    # Si cambió la cifra o el desglose, las palancas por persona ya no aplican.
    firma = (str(metrica), str(dim))
    if g.get("firma") != firma:
        g.update(S.escenario_vacio() | {"tabla": None, "firma": firma})

    # ── Las palancas ──
    meses = base["meses"]
    etiqueta_mes = {m: CV._mes(pd.Period(m, "M").to_timestamp()) for m in meses}
    with st.container(key="sim_palancas"):
        st.markdown('<p class="sim-h">🎚️ Arma tu escenario</p><p class="sim-s">Todo se aplica a lo que falta del mes '
                    f"({base['restantes']} días). Lo que ya se vendió no cambia.</p>", unsafe_allow_html=True)
        a, b = st.columns(2, gap="large")
        g["global"] = a.slider("Todo el equipo, el resto del mes", -30, 50, int(round(g["global"] * 100)), 5,
                               format="%d %%", key="sim_w_global",
                               help="Más o menos que lo normal en los días que quedan, para todos.") / 100
        opciones_mes = [_NORMAL] + meses
        actual = g.get("como_mes_todos") if g.get("como_mes_todos") in meses else _NORMAL
        elegido = b.selectbox("Que todos terminen el mes como terminaron…", opciones_mes,
                              index=opciones_mes.index(actual), key="sim_w_todos",
                              format_func=lambda m: m if m == _NORMAL else etiqueta_mes[m],
                              help="Lo que cada uno vendió del día equivalente al cierre de ese mes, llevado a los días que quedan.")
        g["como_mes_todos"] = None if elegido == _NORMAL else elegido
        c1, c2, c3 = st.columns(3, gap="large")
        g["operaciones"] = c1.slider("Más (o menos) operaciones", -30, 50, int(round(g["operaciones"] * 100)), 5,
                                     format="%d %%", key="sim_w_ops", help="Visitas, pedidos o ventas que se cierran.") / 100
        g["ticket"] = c2.slider("Mayor (o menor) ticket", -30, 50, int(round(g["ticket"] * 100)), 5, format="%d %%",
                                key="sim_w_ticket", help="Cuánto vale en promedio cada operación (precio, mezcla, surtido).") / 100
        if base.get("inactivos") is not None:
            inac = base["inactivos"]
            g["reactivar"] = c3.slider(f"Reactivar clientes que no han comprado ({len(inac)})", 0, 100,
                                       int(round(g["reactivar"] * 100)), 10, format="%d %%", key="sim_w_react",
                                       help=(f"Compraban al menos 2 de los últimos 3 meses y este mes no. Juntos "
                                             f"compraban {_fmt(float(inac['promedio'].sum()))} al mes.")) / 100
        if base.get("mediana_cumpl"):
            g["a_la_mediana"] = st.toggle(
                f"Llevar a los rezagados al cumplimiento mediano del grupo ({base['mediana_cumpl'] * 100:.0f} % de su meta)",
                value=bool(g["a_la_mediana"]), key="sim_w_mediana",
                help="Cada uno contra SU meta: no se le pide a nadie vender lo que vende el más grande.")
        if dim:
            st.markdown(f'<p class="sim-s" style="margin-top:10px">Una por una, por {G.e(str(dim).lower())}: cambia el '
                        "ajuste del resto del mes o con qué mes termina.</p>", unsafe_allow_html=True)
            f = base["filas"]
            previa = g.get("tabla")
            ajuste = {n: 0 for n in f["nombre"]}
            termina = {n: _NORMAL for n in f["nombre"]}
            if isinstance(previa, pd.DataFrame) and "Nombre" in previa:
                ajuste.update(dict(zip(previa["Nombre"], previa["Ajuste %"])))
                termina.update(dict(zip(previa["Nombre"], previa["Terminar como"])))
            editable = pd.DataFrame({
                "Nombre": f["nombre"].astype(str), "Lleva": f["real"].map(_fmt),
                "Si sigue igual": f["proyeccion"].map(_fmt),
                "Meta": f["meta"].map(lambda v: _fmt(v) if pd.notna(v) else "—"), "Ajuste %": [ajuste[n] for n in f["nombre"]],
                "Terminar como": [termina[n] if termina[n] in opciones_mes else _NORMAL for n in f["nombre"]]})
            editado = st.data_editor(
                editable, key="sim_w_tabla", hide_index=True, width="stretch",
                disabled=["Nombre", "Lleva", "Si sigue igual", "Meta"],
                column_config={
                    "Si sigue igual": st.column_config.TextColumn(help="La proyección del tablero."),
                    "Ajuste %": st.column_config.NumberColumn(min_value=-100, max_value=300, step=5, format="%d %%",
                                                              help="Más o menos que lo normal en lo que falta del mes."),
                    "Terminar como": st.column_config.SelectboxColumn(options=opciones_mes)})
            g["tabla"] = editado[["Nombre", "Ajuste %", "Terminar como"]].copy()
            g["por_elemento"] = {str(n): float(v or 0) / 100 for n, v in zip(editado["Nombre"], editado["Ajuste %"]) if v}
            g["como_mes"] = {str(n): m for n, m in zip(editado["Nombre"], editado["Terminar como"]) if m in meses}

    sim = S.simular(base, g)
    L = S.lectura(base, sim, str(metrica))
    c = base["corte"]
    lado = (P.medidor(sim["cumpl"], None, f"{sim['cumpl'] * 100:.0f} %", f"de {_fmt(sim['meta'])}")
            if sim.get("cumpl") is not None else P.numero(_fmt(sim["cierre"]), "cierre simulado"))
    hueco_conc.markdown(P.conclusion(f"Simulador · corte {c['texto']} · quedan {base['restantes']} días", L["titular"],
                                     L["texto"], L["estado"], lado_html=lado), unsafe_allow_html=True)
    hueco_cifras.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)

    tarjetas = []
    if L["por_palanca"]:
        tarjetas.append(P.tarjeta("De dónde sale la diferencia", G.barras_h(_barras(L["por_palanca"])), ancha=True,
                                  sub="cuánto aporta cada palanca, en el orden en que se aplican"))
    if L["por_persona"]:
        tarjetas.append(P.tarjeta(f"Quién mueve el escenario · por {str(dim).lower()}" if dim else "Quién mueve el escenario",
                                  G.barras_h(L["por_persona"]), ancha=True,
                                  sub="lo que cambia el cierre de cada uno · en ámbar o rojo, lo que le pide más de lo que se le conoce",
                                  lectura=[f"{p['nombre']}: {p['nota']}" for p in L["por_persona"][:3]]))
    if L["realismo"]:
        tarjetas.append(P.tarjeta("¿Es realista?", P.items(L["realismo"]),
                                  sub="lo que el escenario pide contra lo mejor que se le conoce a cada uno"))
    if L["confianza"]:
        tarjetas.append(P.tarjeta("Qué tan confiable es la base", G.que_dice([L["confianza"]])))
    if not L["por_palanca"]:
        tarjetas.append(P.tarjeta("Cómo usarlo", G.que_dice([
            "Mueve una palanca arriba y la conclusión cambia sola.",
            "Lo que pidas a cada persona se compara con su mejor cierre de mes real: si es improbable, se avisa.",
            "«Volver a la base» deja todo como la proyección del tablero."])))
    P.grilla(tarjetas)

    with P.detalle("📋 El escenario completo, persona por persona"):
        t = sim["tabla"]
        st.dataframe(pd.DataFrame({
            "Nombre": t["nombre"], "Lleva": t["real"].map(_fmt), "Si sigue igual": t["cierre_base"].map(_fmt),
            "Con el escenario": t["cierre"].map(_fmt), "Diferencia": t["delta"].map(_fmt),
            "Meta": t["meta"].map(lambda v: _fmt(v) if pd.notna(v) else "—"),
            "Cumple (base → escenario)": [("—" if pd.isna(a) else f"{a * 100:.0f} % → {b * 100:.0f} %")
                                         for a, b in zip(t["cumpl_base"], t["cumpl"])],
            "Mejor cierre real": t["mejor_resto"].map(lambda v: _fmt(v) if pd.notna(v) else "—"),
            "¿Realista?": t["realismo"].map({"alcanzable": "Alcanzable", "exigente": "Exigente",
                                             "improbable": "Improbable", "sin_historia": "Sin historia"})}),
            hide_index=True, width="stretch")
        st.caption("La base es la proyección del tablero: lo que lleva cada uno ÷ lo que normalmente se lleva a esta "
                   "altura del mes. El simulador no conoce hechos que el archivo no trae (una campaña, un cierre de "
                   "tienda, un cambio de precio): contrástalo con lo que sabes del negocio.")
