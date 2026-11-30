"""«🔍 A fondo»: lo que no se le debe escapar a un analista.

Todo el cálculo vive en core/profundo.py; aquí solo se muestra. La vista recibe
la tabla YA filtrada por la barra lateral, así que el análisis se rehace sobre
lo que la persona está mirando (una región, un canal…).
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core.diagnostics import _fmt
from ui.components.escena import cabecera
from ui.layouts.tabs import ir_a, VISTA_ORGANIZAR

_COLOR = {"alta": "var(--red)", "media": "var(--amber)", "positiva": "var(--green)", "baja": "var(--muted)",
          "calidad": "var(--blue)"}
_ETIQUETA = {"alta": "Atender ya", "media": "Revisar", "positiva": "Va bien", "baja": "Para tener en cuenta"}
_GRUPOS = {
    "Todo": None,
    "Alertas": {"calidad", "dejo", "cae", "depende", "negativa"},
    "Metas": {"meta", "depende"},
    "Precio y mezcla": {"palanca"},
    "Lo que va bien": {"sube"},
}

_CSS = """<style>
.af-card{position:relative;background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--c);
  border-radius:14px;padding:12px 16px 12px 16px;margin:0 0 10px;box-shadow:0 2px 10px rgba(15,23,42,.04)}
.af-top{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:4px}
.af-sev{font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--c)!important;
  background:color-mix(in srgb,var(--c) 12%,transparent);border-radius:999px;padding:2px 9px}
.af-tit{font-weight:750;font-size:15px;color:var(--text)!important;line-height:1.3}
.af-txt{font-size:13.5px;color:var(--text)!important;line-height:1.5;margin:2px 0 0}
.af-acc{font-size:12.5px;color:var(--muted)!important;margin-top:6px}
.af-acc b{color:var(--text)!important}
.af-ctx{font-size:13px;color:var(--muted)!important;margin:-4px 0 12px}
</style>"""


def _calcular(df: pd.DataFrame, schema: dict, metrica) -> dict:
    # La misma caché que «📅 Mes a mes» y «🔔 Mis alertas» (ui/memoria.py): abrir una tras otra no recalcula.
    from ui.memoria import analisis
    return analisis(df, schema, metrica)


def _pct(v):
    return None if v is None or pd.isna(v) else float(v) * 100


def _tarjeta(h: dict) -> str:
    sev = "calidad" if h["tipo"] == "calidad" else h["severidad"]
    accion = f'<div class="af-acc"><b>Qué hacer:</b> {html.escape(h["accion"])}</div>' if h.get("accion") else ""
    return (f'<div class="af-card" style="--c:{_COLOR.get(sev, "var(--muted)")}"><div class="af-top">'
            f'<span class="af-sev">{_ETIQUETA.get(h["severidad"], "") if h["tipo"] != "calidad" else "Primero"}</span>'
            f'<span class="af-tit">{html.escape(h["titulo"])}</span></div>'
            f'<p class="af-txt">{html.escape(h["texto"])}</p>{accion}</div>')


def _tabla_tablero(r: dict) -> pd.DataFrame:
    filas = []
    for f in r["tablero"]:
        cumple = f.get("cumplimiento_mes")
        filas.append({
            "Métrica": f["metrica"] + (" ↓ mejor" if f.get("peor_si_sube") else ""),
            "Mes": _fmt(f["mes"]) if f["mes"] is not None else "—",
            "vs mes anterior": _pct(f["vs_mes_anterior"]),
            "vs año pasado": _pct(f["vs_anio_pasado"]),
            "Acumulado año": _fmt(f["acumulado"]) if f.get("acumulado") is not None else "—",
            "Acum. vs año pasado": _pct(f["acumulado_vs"]),
            "Últimos 3 meses vs 3 previos": _pct(f["ultimos3_vs"]),
            "Cumplimiento meta": _pct(cumple),
        })
    return pd.DataFrame(filas)


def _tabla_dimension(info: dict) -> pd.DataFrame:
    t = info["tabla"]
    out = pd.DataFrame({"Posición": [f"{p}.º de {info['n']}" for p in t["posicion"]],
                        info["etiqueta"]: t["segmento"],
                        "Mes": t["mes"].map(_fmt),
                        "vs mes anterior": t["vs_mes_anterior"].map(_pct)})
    for col, nombre in (("vs_anio_pasado", "vs año pasado"), ("acumulado", "Acumulado año"),
                        ("acumulado_vs", "Acum. vs año pasado"), ("cumplimiento_mes", "Cumplimiento mes"),
                        ("cumplimiento_acumulado", "Cumplimiento acumulado"), ("participacion", "Participación")):
        if col in t.columns:
            out[nombre] = t[col].map(_fmt) if col == "acumulado" else t[col].map(_pct)
    return out


_PORCENTAJES = ["vs mes anterior", "vs año pasado", "Acum. vs año pasado", "Últimos 3 meses vs 3 previos",
                "Cumplimiento meta", "Cumplimiento mes", "Cumplimiento acumulado", "Participación"]


def _config(df: pd.DataFrame) -> dict:
    """Porcentajes con formato; lo que no aplica (sin meta, sin año pasado) queda vacío y no «None»."""
    for c in _PORCENTAJES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return {c: st.column_config.NumberColumn(c, format="%.1f%%") for c in _PORCENTAJES if c in df.columns}


def _movimientos(r: dict, clave: str, columnas: dict) -> pd.DataFrame:
    etiquetas = {i["dimension"]: i["etiqueta"] for i in r["dimensiones"]}
    filas = []
    for d, items in (r["movimientos"].get(clave) or {}).items():
        for it in items:
            fila = {"Dónde": etiquetas.get(d, str(d)), "Quién": it["segmento"]}
            for k, (nombre, fmt) in columnas.items():
                v = it.get(k)
                fila[nombre] = fmt(v) if v is not None else "—"
            filas.append(fila)
    return pd.DataFrame(filas)


def render_a_fondo(df: pd.DataFrame, schema: dict, dashboard: dict | None = None) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner("Revisando cada dimensión y cada métrica…"):
        try:
            r = _calcular(df, schema, metrica)
        except Exception as e:  # el análisis nunca debe tumbar el panel
            st.error(f"No se pudo hacer el análisis a fondo: {e}")
            return
    hallazgos = r["hallazgos"]
    importantes = sum(1 for h in hallazgos if h["severidad"] == "alta")
    cabecera("Análisis a fondo",
             "Todas las dimensiones y todas las métricas, contra el mes anterior, el año pasado y el acumulado: "
             "lo que no se te debe escapar.",
             ceja="A fondo", icono="🔍",
             cifras=[(str(len(hallazgos)), "hallazgos"), (str(importantes), "para atender ya"),
                     (str(len(r["dimensiones"])), "dimensiones revisadas"), (str(len(r["tablero"])), "indicadores")],
             clave="cab_a_fondo", respaldo_html="<h3>🔍 Análisis a fondo</h3>")
    if r.get("contexto"):
        st.markdown(f'<p class="af-ctx">{html.escape(r["contexto"]["texto"])} Se analiza lo que deja el filtro de la '
                    f'barra lateral.</p>', unsafe_allow_html=True)
    if r.get("aviso"):
        st.info(r["aviso"])

    # ── Hallazgos ─────────────────────────────────────────────────────────
    st.markdown("### Lo que no se te debe escapar")
    if not hallazgos:
        st.success("No apareció nada fuera de lo normal: ningún segmento se aparta del grupo de forma sostenida.")
    else:
        grupo = st.radio("Ver", list(_GRUPOS), horizontal=True, key="af_grupo", label_visibility="collapsed")
        tipos = _GRUPOS[grupo]
        visibles = [h for h in hallazgos if tipos is None or h["tipo"] in tipos]
        if any(h["tipo"] == "calidad" for h in visibles):
            st.button("🧹 Corregir el archivo", key="af_ir_organizar", on_click=ir_a, args=(VISTA_ORGANIZAR,))
        limite = 12
        st.markdown("".join(_tarjeta(h) for h in visibles[:limite]), unsafe_allow_html=True)
        if len(visibles) > limite:
            with st.expander(f"Ver los otros {len(visibles) - limite}"):
                st.markdown("".join(_tarjeta(h) for h in visibles[limite:]), unsafe_allow_html=True)

    if not r["tablero"]:
        return

    # ── Indicadores ───────────────────────────────────────────────────────
    st.markdown("### Cómo va cada indicador")
    st.caption("«↓ mejor» marca los indicadores donde bajar es bueno (quejas, devoluciones…). "
               "El cumplimiento solo aparece cuando el archivo trae la meta de ese indicador.")
    tb = _tabla_tablero(r)
    st.dataframe(tb, hide_index=True, width="stretch", column_config=_config(tb))

    # ── Por dimensión ─────────────────────────────────────────────────────
    if r["dimensiones"]:
        st.markdown("### Cada dimensión, segmento por segmento")
        opciones = {f"{i['etiqueta']} ({i['n']})": i for i in r["dimensiones"]}
        elegida = st.selectbox("Dimensión", list(opciones), key="af_dimension")
        info = opciones[elegida]
        st.caption(f"Los {info['n']} valores de «{info['etiqueta']}», del mayor al menor en el mes. La posición y la "
                   f"participación se miden sobre los {info['n']}.")
        td = _tabla_dimension(info)
        st.dataframe(td, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(td)), column_config=_config(td))

    # ── Movimientos ───────────────────────────────────────────────────────
    st.markdown("### Movimientos")
    pestanas = st.tabs(["Dejaron de registrar", "Caen más que el resto", "Crecen más que el resto", "Bajo la meta",
                        "Nuevos", "Recuperados"])
    pct = lambda v: f"{v * 100:+.0f}%"
    especificaciones = [
        ("dejaron", {"meses_sin": ("Meses sin registrar", str), "aporte_mes": ("Aportaba al mes", _fmt)}),
        ("caen", {"vs_anio_pasado": ("vs año pasado", pct), "exceso": ("Diferencia con el grupo", pct),
                  "brecha_3m": ("Brecha 3 meses", _fmt)}),
        ("suben", {"vs_anio_pasado": ("vs año pasado", pct), "exceso": ("Diferencia con el grupo", pct),
                   "brecha_3m": ("Por encima de su ritmo", _fmt)}),
        ("bajo_meta", {"cumplimiento_3m": ("Cumplimiento 3 meses", lambda v: f"{v:.0%}"),
                       "grupo_3m": ("Grupo", lambda v: f"{v:.0%}"), "faltante_3m": ("Faltante", _fmt)}),
        ("nuevos", {"desde": ("Desde", str), "mes": ("Último mes", _fmt)}),
        ("recuperados", {"mes": ("Último mes", _fmt)}),
    ]
    for pestana, (clave, columnas) in zip(pestanas, especificaciones):
        with pestana:
            tabla = _movimientos(r, clave, columnas)
            if tabla.empty:
                st.caption("Nada en este grupo.")
            else:
                st.dataframe(tabla, hide_index=True, width="stretch")

    # ── Volumen, precio y mezcla ──────────────────────────────────────────
    mx = r.get("mezcla")
    if mx:
        st.markdown("### Por qué cambió: volumen, precio y mezcla")
        t = mx["total"]
        detalle = f" (mezcla por {mx['mezcla_por'].lower()})" if mx.get("mezcla_por") else ""
        st.caption(f"{mx['base']}: cuánto del cambio se debió a vender más o menos {mx['unidades'].lower()} (volumen), a "
                   f"vender otra combinación de productos (mezcla{detalle}) y al valor de cada unidad (precio). "
                   f"Las tres partes suman exactamente el cambio.")
        c = st.columns(4)
        for col, (nombre, valor) in zip(c, [("Cambio", t["cambio"]), ("Volumen", t["volumen"]),
                                            ("Mezcla", t["mezcla"]), ("Precio", t["precio"])]):
            col.metric(nombre, _fmt(valor))
        if mx["segmentos"]:
            seg = pd.DataFrame([{"Dónde": s["etiqueta"], "Quién": s["segmento"], "Cambio": _fmt(s["cambio"]),
                                 "Volumen": _fmt(s["volumen"]), "Mezcla": _fmt(s["mezcla"]), "Precio": _fmt(s["precio"]),
                                 f"{mx['unidades']} %": (s["unidades_vs"] or 0) * 100,
                                 "Valor por unidad %": (s["precio_unidad_vs"] or 0) * 100} for s in mx["segmentos"]])
            st.dataframe(seg, hide_index=True, width="stretch",
                         column_config={f"{mx['unidades']} %": st.column_config.NumberColumn(format="%+.1f%%"),
                                        "Valor por unidad %": st.column_config.NumberColumn(format="%+.1f%%")})

    # ── Concentración ─────────────────────────────────────────────────────
    if r.get("concentracion"):
        st.markdown("### De cuántos depende el negocio")
        for c in r["concentracion"]:
            st.markdown(f"- **{c['etiqueta']}:** {c['n80']} de {c['n']} ({c['pct_n80']:.0%}) hacen el 80% de los últimos "
                        f"12 meses; el primero, **{c['lider']}**, aporta el {c['lider_pct']:.0%}.")
