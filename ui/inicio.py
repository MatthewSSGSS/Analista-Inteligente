"""«🏠 Inicio»: la portada del panel, pensada para el gerente.

Dos partes, una debajo de la otra:

1. **Lo que tienes que saber hoy**: hasta cinco puntos numerados (cómo vamos,
   quién, por qué, cómo cerramos, qué hacer), cada uno con su gráfico y un
   botón a la vista donde se ve completo. Se lee en dos minutos, en orden.
2. **¿Qué quieres revisar?**: el mapa del panel. Cada sección es una tarjeta
   con su pregunta, qué trae y sus vistas; un clic la abre. Quien se pierde
   vuelve aquí (el botón «🏠 Inicio» está siempre en el menú y en la ruta).

Las cifras salen de `core/resumen_dia.resumen_del_dia` (las mismas del
tablero) y los puntos de `core/inicio.lo_que_tienes_que_saber`. Devuelve
False cuando el archivo no tiene fecha: la app dibuja el Inicio de siempre.
"""
from __future__ import annotations

from core.idioma import idioma, mes_largo, t

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core.diagnostics import _fmt
from core.explorador import columna_fecha
from core.inicio import PALABRA, semaforo_secciones
from core.resumen_dia import metas_disponibles, metrica_principal
from ui import cache_datos as CD
from ui.components import graficos_svg as G
from ui.components.lectura import estilos_css, kpis
from ui.layouts.tabs import abrir_seccion, ir_a
from ui.memoria import memoria as _memoria

_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

_CSS = """<style>
.ini-cab{position:relative;overflow:hidden;border-radius:22px;padding:22px 28px;margin:2px 0 14px;color:#eef1f7;
  background:radial-gradient(700px 300px at 95% -30%,color-mix(in srgb,var(--vista,#4f46e5) 55%,transparent) 0%,transparent 60%),
    radial-gradient(520px 380px at -10% 130%,#0b2a33 0%,transparent 55%),linear-gradient(160deg,#0a0e17 0%,#0d1220 60%,#0a0d15 100%);
  box-shadow:0 20px 50px rgba(8,10,20,.2),inset 0 0 0 1px rgba(255,255,255,.06);animation:rd-entra .6s ease both}
.ini-cab .ceja,.ini-cab .ceja *{font-size:11px;font-weight:750;letter-spacing:.1em;text-transform:uppercase;color:#8f97aa!important}
.ini-cab .titulo,.ini-cab .titulo *{font-family:var(--font-display,"Sora",sans-serif);font-size:clamp(22px,2.4vw,30px);
  font-weight:800;color:#fff!important;margin:8px 0 4px;line-height:1.2}
.ini-cab .sub,.ini-cab .sub *{font-size:14px;color:#cdd3df!important}
.ini-cab .rd-chips{margin-top:12px}
.ini-cab .rd-chip,.ini-cab .rd-chip *{color:#dde2ec!important}
.ini-cab .rd-chip b.bien{color:#3ecf8e!important}.ini-cab .rd-chip b.mal{color:#ff8794!important}
[class*="st-key-ini_p_"],[class*="st-key-ini_s_"]{--tono:var(--vista);--tono-suave:transparent}
[class*="st-key-ini_p_"][class*="_bien"],[class*="st-key-ini_s_"][class*="_bien"]{--tono:var(--green);--tono-suave:var(--green-soft)}
[class*="st-key-ini_p_"][class*="_alerta"],[class*="st-key-ini_s_"][class*="_alerta"]{--tono:var(--amber);--tono-suave:var(--amber-soft)}
[class*="st-key-ini_p_"][class*="_mal"],[class*="st-key-ini_s_"][class*="_mal"]{--tono:var(--red);--tono-suave:var(--red-soft)}
[class*="st-key-ini_p_"]{background:linear-gradient(90deg,var(--tono-suave) 0%,var(--panel) 38%);border:1px solid var(--line);
  border-left:6px solid var(--tono);border-radius:20px;
  padding:18px 20px 16px!important;box-shadow:var(--shadow-md);margin-bottom:12px;animation:rd-entra .6s ease both}
.ini-punto{display:grid;grid-template-columns:44px minmax(0,1fr);gap:14px;align-items:start}
.ini-num{width:40px;height:40px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-weight:800;
  font-size:17px;color:#fff!important;background:var(--tono);
  box-shadow:0 8px 18px color-mix(in srgb,var(--tono) 35%,transparent)}
.ini-estado{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:800;letter-spacing:.06em;
  text-transform:uppercase;padding:3px 10px;border-radius:999px;margin-bottom:6px;color:var(--tono)!important;
  background:color-mix(in srgb,var(--tono) 13%,transparent)}
.ini-estado i{width:8px;height:8px;border-radius:50%;background:var(--tono)}
.ini-tit{font-family:var(--font-display,"Sora",sans-serif);font-size:18px;font-weight:750;line-height:1.35;color:var(--text)!important;margin:0 0 6px}
.ini-tit b{color:var(--tono)!important}
.ini-txt{font-size:14px;line-height:1.6;color:var(--muted)!important;margin:0}
.ini-txt b{color:var(--text)!important}
.ini-graf{display:flex;justify-content:center;align-items:center;min-height:100%}
.ini-graf .rd-anillo-svg{width:150px;height:150px}.ini-graf .rd-med-svg{width:190px;max-width:100%}
.ini-graf{--rd-claro:var(--tono)}.ini-graf .rd-anillo-t{fill:var(--text)}.ini-graf .rd-anillo-s{fill:var(--muted)}
.ini-graf .rd-anillo-svg>circle:first-of-type{stroke:var(--panel-3)}.ini-graf .rd-anillo-svg line{stroke:var(--text)}
.ini-nota{font-size:11.5px;color:var(--muted)!important;text-align:center;margin-top:4px}
.ini-graf>div{width:100%}
.ini-par{display:grid;grid-template-columns:200px minmax(0,1fr);gap:12px;align-items:center;width:100%}
.ini-par .ini-med{text-align:center}.ini-par .ini-med .rd-med-svg{width:200px;max-width:100%}
.ini-par .ini-curva{min-width:0;width:100%}
[class*="st-key-ini_p_"] .stButton button{border-radius:999px!important;font-weight:700!important;margin-left:58px;
  background:color-mix(in srgb,var(--vista) 10%,var(--panel))!important;border:1px solid color-mix(in srgb,var(--vista) 30%,transparent)!important}
[class*="st-key-ini_p_"] .stButton button p{color:var(--vista)!important;font-weight:700!important}
[class*="st-key-ini_p_"] .stButton button:hover{background:var(--vista)!important}
[class*="st-key-ini_p_"] .stButton button:hover p{color:#fff!important}
.ini-h2{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:22px 0 10px}
.ini-h2 b{font-family:var(--font-display,"Sora",sans-serif);font-size:20px;font-weight:800;color:var(--text)!important}
.ini-h2 span{font-size:13px;color:var(--muted)!important}
[class*="st-key-ini_s_"]{background:var(--panel);border:1px solid var(--line);border-top:5px solid var(--tono);border-radius:18px;
  padding:16px 18px 16px!important;box-shadow:var(--shadow-md);height:100%;gap:12px!important;
  transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease}
[class*="st-key-ini_s_"] [data-testid="stMarkdown"],[class*="st-key-ini_s_"] [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
[class*="st-key-ini_s_"]>[data-testid="stElementContainer"]:last-child{margin-top:auto;padding-top:6px}
[data-testid="stLayoutWrapper"]:has(>[class*="st-key-ini_s_"]){flex:1 1 auto!important;height:auto!important}
[class*="st-key-ini_s_"]:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg);border-color:color-mix(in srgb,var(--vista) 45%,var(--line))}
.ini-sec .ic{font-size:26px;line-height:1}
.ini-sec .t{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:16.5px;font-weight:800;color:var(--text)!important;margin:8px 0 2px}
.ini-sec .d{display:block;font-size:13px;color:var(--muted)!important;line-height:1.45;min-height:38px}
.ini-sec{padding-bottom:8px}
.ini-sec .vs{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.ini-sem{display:flex;align-items:flex-start;gap:9px;margin-top:12px;padding:9px 12px;border-radius:12px;
  background:var(--tono-suave);border:1px solid color-mix(in srgb,var(--tono) 30%,transparent)}
.ini-sem i{flex:none;width:10px;height:10px;border-radius:50%;margin-top:4px;background:var(--tono);
  box-shadow:0 0 0 4px color-mix(in srgb,var(--tono) 20%,transparent)}
.ini-sem b{font-size:12.5px;font-weight:800;color:var(--tono)!important;margin-right:4px}
.ini-sem span{font-size:12.5px;line-height:1.4;color:var(--text)!important}
.ini-sec .vs span{font-size:11.5px;padding:3px 9px;border-radius:999px;background:var(--panel-3);color:var(--text)!important}
[class*="st-key-ini_s_"] .stButton button{width:100%;border-radius:12px!important;font-weight:700!important}
.ini-jug{display:flex;flex-direction:column;gap:2px}
@media (max-width:640px){.ini-punto{grid-template-columns:34px minmax(0,1fr)}.ini-num{width:32px;height:32px;font-size:14px}
  .ini-par{grid-template-columns:minmax(0,1fr)}
  [class*="st-key-ini_p_"] .stButton button{margin-left:0}
  /* Apiladas, las dos columnas del punto conservaban el espacio «large» de la fila del PC */
  [class*="st-key-ini_p_"] [data-testid="stHorizontalBlock"]{gap:.5rem!important}
  [class*="st-key-ini_p_"]{padding:14px 14px 12px!important}
  .ini-tit{font-size:16.5px}.ini-txt{font-size:13.5px}.ini-punto{margin-bottom:4px}}
@media (prefers-reduced-motion:reduce){.ini-cab,[class*="st-key-ini_p_"]{animation:none!important}}
</style>"""


def _fecha_larga(ts) -> str:
    ts = pd.Timestamp(ts)
    if idioma() == "en":
        return f"{t(_DIAS[ts.dayofweek])}, {mes_largo(ts.month)} {ts.day}"
    return f"{_DIAS[ts.dayofweek]} {ts.day} de {mes_largo(ts.month)}"


def _grafico(g: dict | None) -> str:
    if not g:
        return ""
    tipo = g["tipo"]
    if tipo == "progreso":
        nota = '<div class="ini-nota">la raya es lo normal a esta altura</div>' if g.get("esperado") is not None else ""
        return G.medidor(g["valor"], g.get("esperado"), g["texto"], g["sub"]) + nota
    if tipo == "barras":
        return G.barras_h(g["filas"], g.get("marca"), "Lo normal hoy")
    if tipo == "curva":
        return G.linea_acumulada(g["curva"], _fmt)
    if tipo == "cierre":
        medidor = G.medidor(g["valor"], None, g["texto"], g["sub"])
        curva = G.linea_acumulada(g["curva"], _fmt) if g.get("curva") else ""
        if not curva:
            return medidor
        return (f'<div class="ini-par"><div class="ini-med">{medidor}</div>'
                f'<div class="ini-curva">{curva}</div></div>')
    if tipo == "meses":
        return G.columnas_meses(g["meses"], _fmt)
    if tipo == "movimientos":
        def _lista(filas):
            return "".join(f'<div class="f"><span>{G.e(x["nombre"])}</span><b class="{x["tono"]}">{G.e(x["delta"])}</b></div>'
                           for x in filas) or '<div class="f"><span>—</span></div>'
        return (f'<div class="rd-mov"><div><div class="rd-h4">{t("Empujan")}</div>{_lista(g["suben"])}</div>'
                f'<div><div class="rd-h4">{t("Frenan")}</div>{_lista(g["bajan"])}</div></div>')
    if tipo == "jugadas":
        return "".join(f'<div class="rd-jug"><span class="num">{i + 1}</span><div><b>{G.e(j["titulo"])}</b>'
                       f'<span>{G.e(j["accion"])}</span></div><span class="m">{G.e(j["monto"])}</span></div>'
                       for i, j in enumerate(g["jugadas"][:4]))
    return ""


_BOTON = {"tablero": "Ver el tablero del mes", "equipo": "Ver cómo va cada uno", "porque": "Ver por qué pasó",
          "cierre": "Ver la proyección", "jugadas": "Ver qué atacar"}


def _cabecera(d: dict, n: int) -> str:
    c = d["corte"]
    fecha = _fecha_larga(c.get("fecha_corte") or pd.Timestamp.now())
    ceja = (t("Corte {fecha} · quedan {n} días del mes", fecha=c["texto"], n=c["restantes"]) if c["parcial"]
            else t("{mes} · mes cerrado", mes=c["mes"]))
    chips = "".join(f'<span class="rd-chip">{G.e(x["t"])}<b class="{x["tono"]}">{G.e(x["v"])}</b></span>'
                    for x in d["chips"])
    return (f'<div class="ini-cab"><div class="ceja">{G.e(ceja)}</div>'
            f'<div class="titulo">{t("Lo que tienes que saber hoy")}</div>'
            f'<div class="sub">{G.e(fecha.capitalize())} · {t("{n} puntos · {minutos} minutos de lectura", n=n, minutos=max(1, round(n * 0.4)))} · '
            f'{G.e(d["etiqueta"])}</div><div class="rd-chips">{chips}</div></div>')


def render_inicio(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None,
                  sheet: str | None = None, filtros: dict | None = None, destinos: dict | None = None,
                  mapa: list | None = None) -> bool:
    """`destinos`: {clave del punto → etiqueta de la vista} (solo las que existen).
    `mapa`: [{"id", "icono", "titulo", "desc", "vistas": [etiquetas]}], las secciones."""
    fecha = columna_fecha(df, schema)
    if not fecha or df is None or df.empty:
        return False
    destinos = destinos or {}
    # La misma cifra que se eligió en el tablero, si se eligió alguna.
    metrica = st.session_state.get("rd_metrica")
    if metrica != CV.CONTEO and metrica not in df.columns:
        metrica = metrica_principal(df, schema, dashboard)
    metas, _origen, _aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    dimension = st.session_state.get("rd_dim")
    clave = CD.firma(df, schema, metrica, fecha, dimension, CD.firma_tabla(metas))
    d = CD.resumen_del_dia(clave, df, schema, dashboard, metas, metrica, dimension)
    if d is None:
        return False
    puntos = CD.puntos_inicio(clave, d, dashboard)
    d["corte"]["fecha_corte"] = pd.to_datetime(df[fecha], errors="coerce").max()

    # Dos llamadas: un `</style><style>` pegado corta el segundo bloque y su CSS sale como texto.
    st.markdown(estilos_css(), unsafe_allow_html=True)
    st.markdown(_CSS, unsafe_allow_html=True)
    st.markdown(_cabecera(d, len(puntos)), unsafe_allow_html=True)
    st.markdown(kpis(d), unsafe_allow_html=True)

    for i, p in enumerate(puntos):
        grafico = _grafico(p["grafico"])
        tono = p.get("tono") or "neutro"
        with st.container(key=f"ini_p_{i}_{tono}"):
            izq, der = st.columns([1.35, 1], gap="large", vertical_alignment="center") if grafico else (st.container(), None)
            pildora = (f'<span class="ini-estado"><i></i>{t(PALABRA[tono])}</span>' if PALABRA.get(tono) else "")
            izq.markdown(f'<div class="ini-punto"><span class="ini-num">{i + 1}</span><div>{pildora}'
                         f'<p class="ini-tit">{G.negrita(p["titulo"])}</p>'
                         f'<p class="ini-txt">{G.negrita(p["texto"])}</p></div></div>', unsafe_allow_html=True)
            destino = destinos.get(p["destino"])
            if destino:
                izq.button(f"{t(_BOTON.get(p['destino'], 'Ver más'))} →", key=f"ini_ir_{i}", on_click=ir_a, args=(destino,))
            if der is not None:
                der.markdown(f'<div class="ini-graf"><div>{grafico}</div></div>', unsafe_allow_html=True)

    if mapa:
        ayuda = t("Cada sección responde una pregunta. Ábrela y usa «Siguiente →» "
                  "al final de cada vista para recorrerla.")
        st.markdown(f'<div class="ini-h2"><b>{t("¿Qué quieres revisar?")}</b><span>{ayuda}</span></div>',
                    unsafe_allow_html=True)
        semaforo = semaforo_secciones(d, df, _memoria().get("compromisos"), schema=schema)
        por_fila = 3
        for k in range(0, len(mapa), por_fila):
            cols = st.columns(por_fila, gap="medium")
            for col, s in zip(cols, mapa[k:k + por_fila]):
                est = semaforo.get(s["id"])
                tono = est["tono"] if est else "neutro"
                with col.container(key=f"ini_s_{s['id']}_{tono}"):
                    vistas = "".join(f"<span>{G.e(t(v))}</span>" for v in s["vistas"][:6])
                    linea = ('<div class="ini-sem"><i></i><span>' + (f'<b>{G.e(t(est["palabra"]))}</b>' if est["palabra"] else "")
                             + f'{G.e(est["texto"])}</span></div>') if est else ""
                    st.markdown(f'<div class="ini-sec"><span class="ic">{G.e(s["icono"])}</span>'
                                f'<span class="t">{G.e(t(s["titulo"]))}</span><span class="d">{G.e(t(s["desc"]))}</span>'
                                f'{linea}<div class="vs">{vistas}</div></div>', unsafe_allow_html=True)
                    st.button(t("Abrir {seccion} →", seccion=t(s["titulo"])), key=f"ini_abrir_{s['id']}", on_click=abrir_seccion,
                              args=(s["id"],))
    return True
