"""Vista de oportunidades de mezcla entre personas y productos."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.brechas import brechas, lectura_brechas
from core.diagnostics import _fmt
from core.sin_cruce import sin_actor
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui import cache_datos as CD
from core.idioma import pct, t


def _tabla_calor(matriz: pd.DataFrame, partes: pd.DataFrame, partes_grupo: pd.Series) -> str:
    columnas = list(matriz.columns)
    encabezado = "".join(f"<th>{G.e(c)}</th>" for c in columnas)
    filas = []
    personas = [p for p in matriz.index if p != "Equipo"]
    for persona in personas + ["Equipo"]:
        equipo = persona == "Equipo"
        celdas = []
        for producto in columnas:
            parte = float(partes_grupo.get(producto, 0.0)) if equipo else float(
                partes.at[persona, producto]) if persona in partes.index else 0.0
            indice = 1.0 if equipo else matriz.at[persona, producto]
            if pd.isna(indice):
                indice = 0.0
            fondo = ("color-mix(in srgb,var(--red) 18%,var(--panel))" if indice < 0.6 else
                     "color-mix(in srgb,var(--green) 18%,var(--panel))" if indice > 1.4 else
                     "var(--panel)")
            celdas.append(f'<td style="background:{fondo}">{pct(parte * 100, 0)}</td>')
        etiqueta = t("Equipo") if equipo else G.e(persona)
        filas.append(f"<tr class={'equipo' if equipo else ''}><th>{etiqueta}</th>{''.join(celdas)}</tr>")
    return ('<div class="br-tabla-scroll"><table class="br-tabla"><thead><tr>'
            + f'<th>{G.e(t("Persona"))}</th>' + encabezado + "</tr></thead><tbody>" + "".join(filas) + "</tbody></table></div>")


def _formato_estilos() -> None:
    st.markdown("""<style>
.br-tabla-scroll{width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}
.br-tabla{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%;font-size:12.5px}
.br-tabla th,.br-tabla td{padding:9px 12px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}
.br-tabla thead th{color:var(--muted);font-weight:750;background:var(--panel-3)}
.br-tabla th:first-child{text-align:left;position:sticky;left:0;background:var(--panel);z-index:1}
.br-tabla .equipo th,.br-tabla .equipo td{font-weight:800;border-top:2px solid var(--line)}
.br-nota{color:var(--muted);font-size:12px;line-height:1.5}
</style>""", unsafe_allow_html=True)


def render_brechas(df, schema, dashboard=None):
    """Dibuja la lectura, los gráficos y los ajustes plegados de brechas."""
    P.estilos()
    _formato_estilos()
    base = sin_actor(df)
    metrica = (dashboard or {}).get("primary_metric")
    fecha = next((c for c in schema.get("dates", []) if c in base), None)
    clave = CD.firma(base, schema, metrica, fecha)
    inicial = CD.brechas(clave, base, schema, metrica, None, None, 3)
    if inicial is None:
        st.info(t("No hay fecha, persona y producto suficientes para comparar la mezcla."))
        return
    opciones_persona = list(dict.fromkeys([inicial["persona"]] + [
        c for c in schema.get("categorical", []) + schema.get("ids", [])
        if c in base.columns and 2 <= base[c].nunique() <= 30]))
    # Los ajustes se dibujan al final (plantilla: la conclusión primero); manda lo elegido la vuelta anterior.
    persona = st.session_state.get("br_persona")
    if persona not in opciones_persona:
        persona = opciones_persona[0]
        st.session_state["br_persona"] = persona
    prod_opciones = list(dict.fromkeys(([inicial["producto"]] if inicial["producto"] != persona else []) + [
        c for c in schema.get("categorical", []) + schema.get("ids", [])
        if c in base.columns and c != persona and 3 <= base[c].nunique() <= 30]))
    if not prod_opciones:
        st.info(t("No hay otra columna categórica para usar como producto."))
        return
    producto = st.session_state.get("br_producto")
    if producto not in prod_opciones:
        producto = prod_opciones[0]
        st.session_state["br_producto"] = producto
    meses = st.session_state.get("br_meses", 3)
    if meses not in (1, 3, 6):
        meses = 3
        st.session_state["br_meses"] = meses

    def _ajustes():
        with st.expander(t("⚙️ Ajustar brechas"), expanded=False):
            col1, col2, col3 = st.columns(3)
            col1.selectbox(t("Columna de persona"), opciones_persona, key="br_persona")
            col2.selectbox(t("Columna de producto"), prod_opciones, key="br_producto")
            col3.selectbox(t("Meses completos"), [1, 3, 6], key="br_meses")
    clave = CD.firma(base, schema, metrica, fecha, persona, producto, meses)
    b = CD.brechas(clave, base, schema, metrica, persona, producto, meses)
    if b is None:
        st.info(t("Con estas columnas no hay datos completos para comparar la mezcla."))
        _ajustes()
        return
    lectura = lectura_brechas(b)
    st.markdown(P.conclusion(t("Oportunidad de mezcla"), lectura["titular"], lectura["texto"],
                             lectura["estado"], lado_html=P.numero(_fmt(b["total_mes"]), t(
                                 "al mes en juego",
                             ))),
                unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)

    top = b["oportunidades"][:8]
    maximo = max((o["valor_mes"] for o in top), default=1) or 1
    barras = G.barras_h([{"nombre": f"{o['persona']} · {o['producto']}",
                          "valor": _fmt(o["valor_mes"]), "w": o["valor_mes"] / maximo * 100,
                          "tono": "alerta", "nota": t("{parte} % frente al {grupo} % del equipo", parte=f"{o['parte'] * 100:.0f}", grupo=f"{o['parte_grupo'] * 100:.0f}")}
                         for o in top])
    st.markdown(P.tarjeta(t("Las brechas que más valen"), barras,
                          sub=t("Valor mensual al cerrar la mitad de la diferencia"),
                          lectura=[t("Las barras comparan persona y producto; el grupo de referencia incluye todas las personas visibles.")]), unsafe_allow_html=True)
    st.markdown(P.tarjeta(t("Mezcla de cada uno frente al equipo"),
                          _tabla_calor(b["matriz"], b["partes_persona"], b["partes_grupo"]),
                          sub=t("Cada celda muestra la parte de la venta de esa persona en el producto.")),
                unsafe_allow_html=True)
    fortalezas = b["fortalezas"][:12]
    quien = ("<div class='pl-items'>" + "".join(
        f"<div class='pl-item bien'><div class='top'><span class='chip'>{t('Enseña')}</span>"
        f"<span class='t'>{G.e(f['producto'])}: {G.e(f['persona'])}</span></div>"
        "<p>" + t("{parte} % de su venta frente al {grupo} % del equipo.",
                  parte=f"{f['parte'] * 100:.0f}", grupo=f"{f['parte_grupo'] * 100:.0f}") + "</p></div>"
        for f in fortalezas) + "</div>" if fortalezas else
        f'<div class="pl-vacio">{t("Nadie supera el 150 % de la participación del equipo.")}</div>')
    st.markdown(P.tarjeta(t("Quién enseña qué"), quien), unsafe_allow_html=True)
    st.markdown(P.tarjeta(t("Qué hacer"), P.acciones([
        {"titulo": t(
            "{producto} con {persona}",
            producto=a['producto'],
            persona=a['persona'],
        ), "texto": a["que_hacer"],
         "monto": t("{valor} al mes", valor=a['valor']), "tono": "alerta"} for a in lectura["que_hacer"]
    ])), unsafe_allow_html=True)
    st.caption(t("Periodo: {meses} meses completos · venta mensual del grupo: {ventas}.", meses=b['meses'], ventas=_fmt(b['venta_mensual_grupo'])))
    _ajustes()
