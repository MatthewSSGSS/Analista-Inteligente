"""«🏠 Resumen del día»: la primera pantalla del panel (sección «Cómo vamos»).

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
from core.resumen_dia import metas_disponibles, metrica_principal, resumen_del_dia
from ui.components import graficos_svg as G
from ui.layouts.tabs import VISTA_ATACAR, VISTA_COMO_VAMOS, VISTA_CUADRO, ir_a
from visualization.charts import metric_candidates

_CSS = """<style>
.rd-hero{position:relative;overflow:hidden;border-radius:24px;padding:26px 30px;color:#eef1f7;margin:2px 0 12px;
  --rd-claro:color-mix(in srgb,var(--vista,#4f46e5) 50%,#fff);
  background:radial-gradient(760px 360px at 92% -20%,color-mix(in srgb,var(--vista,#4f46e5) 55%,transparent) 0%,transparent 60%),
    radial-gradient(600px 420px at -10% 120%,#0b2a33 0%,transparent 55%),linear-gradient(160deg,#0a0e17 0%,#0d1220 55%,#0a0d15 100%);
  box-shadow:0 24px 60px rgba(8,10,20,.22),inset 0 0 0 1px rgba(255,255,255,.06);
  display:grid;grid-template-columns:minmax(0,1fr) 210px;gap:26px;align-items:center;animation:rd-entra .6s ease both}
.rd-ceja{display:flex;flex-wrap:wrap;align-items:center;gap:10px;font-size:11px;font-weight:750;letter-spacing:.1em;
  text-transform:uppercase;color:#8f97aa}
.rd-estado{display:inline-flex;align-items:center;gap:7px;padding:4px 11px;border-radius:999px;background:rgba(255,255,255,.07);
  border:1px solid rgba(255,255,255,.12);color:#fff;letter-spacing:.04em}
.rd-estado i{width:8px;height:8px;border-radius:50%;background:#9aa3b5;animation:rd-pulso 2s infinite;--c:154,163,181}
.rd-estado.bien i{background:#3ecf8e;--c:62,207,142}.rd-estado.mal i{background:#ff5b6c;--c:255,91,108}
.rd-estado.alerta i{background:#f0a63e;--c:240,166,62}
.rd-titular{font-family:var(--font-display,"Sora",sans-serif);font-size:clamp(21px,2.3vw,29px);line-height:1.25;font-weight:800;
  color:#fff!important;margin:12px 0 10px;animation:rd-escribe 2.2s steps(46) .2s both}
.rd-titular::after{content:"";display:inline-block;width:3px;height:.95em;margin-left:6px;vertical-align:-2px;
  background:var(--rd-claro);animation:rd-cursor .8s steps(2) infinite}
.rd-frase{font-size:14.5px;line-height:1.6;color:#cdd3df!important;margin:0 0 6px;max-width:760px}
.rd-frase b{color:#fff}
.rd-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.rd-chip{font-size:12.5px;padding:5px 11px;border-radius:999px;background:rgba(255,255,255,.07);color:#dde2ec}
.rd-chip b{margin-left:4px}.rd-chip b.bien{color:#3ecf8e}.rd-chip b.mal{color:#ff8794}
/* Streamlit envuelve el texto de los títulos en un <span> y el tema pinta todo
   <span> con var(--text): sin esto, el titular salía oscuro sobre el recuadro oscuro. */
.rd-hero .rd-titular,.rd-hero .rd-titular *{color:#fff!important}
.rd-hero .rd-ceja>span:first-child{color:#8f97aa!important}
.rd-hero .rd-estado,.rd-hero .rd-estado *{color:#fff!important}
.rd-hero .rd-frase,.rd-hero .rd-frase span{color:#cdd3df!important}
.rd-hero .rd-frase b{color:#fff!important}
.st-key-rd_acciones [data-testid="stPopover"]{order:9;margin-left:auto}
.rd-anillo-wrap{display:flex;flex-direction:column;align-items:center;gap:6px}
.rd-anillo-svg{width:190px;height:190px}
.rd-anillo{animation:rd-llena 1.8s cubic-bezier(.4,0,.2,1) .3s both}
.rd-anillo-t{font-family:var(--font-display,"Sora",sans-serif);font-size:27px;font-weight:800;fill:#fff}
.rd-anillo-s{font-size:9.5px;fill:#aeb7c8}
.rd-anillo-nota{font-size:11.5px;color:#aeb7c8;text-align:center}
.rd-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:0 0 14px}
.rd-kpi{position:relative;overflow:hidden;background:var(--panel);border:1px solid var(--line);border-radius:16px;
  padding:14px 16px 12px;box-shadow:var(--shadow-md);animation:rd-entra .6s ease both;transition:transform .2s ease,box-shadow .2s ease}
.rd-kpi:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.rd-kpi::after{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:var(--vista);transform-origin:left;
  animation:rd-crece 1s cubic-bezier(.2,.8,.2,1) .4s both}
.rd-kpi.bien::after{background:var(--green)}.rd-kpi.mal::after{background:var(--red)}.rd-kpi.alerta::after{background:var(--amber)}
.rd-kpi small{display:block;font-size:12px;font-weight:650;color:var(--muted)}
.rd-kpi .v{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:25px;font-weight:800;color:var(--text);
  font-variant-numeric:tabular-nums;margin:2px 0}
.rd-kpi.bien .v{color:var(--green-strong)}.rd-kpi.mal .v{color:var(--red)}
.rd-kpi .n{font-size:12px;color:var(--muted)}
.rd-spark{display:block;width:100%;height:22px;margin-top:6px}
.rd-fila{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-auto-flow:row dense;gap:14px;margin:0 0 14px}
.rd-card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 18px 12px;box-shadow:var(--shadow-md);
  min-width:0;display:flex;flex-direction:column;gap:8px;animation:rd-entra .7s ease both}
.rd-ancha{grid-column:span 2}.rd-toda{grid-column:1/-1}
.rd-card .rd-h{margin:0;font-size:14.5px;font-weight:750;color:var(--text)!important;font-family:var(--font-display,"Sora",sans-serif)}
.rd-card .rd-sub{font-size:11.5px;color:var(--muted);margin-top:-4px}
.rd-svg{width:100%;height:auto;display:block;overflow:visible}
.rd-grid{stroke:var(--line-soft);stroke-width:1}
.rd-eje{font-size:10.5px;fill:var(--muted)}.rd-fuerte{fill:var(--text);font-weight:700}
.rd-meta{stroke:var(--muted);stroke-width:1.3;stroke-dasharray:4 5;opacity:.8}
.rd-esperado{fill:none;stroke:var(--amber);stroke-width:1.8;stroke-dasharray:6 5}
.rd-anterior{fill:none;stroke:var(--soft);stroke-width:1.6;stroke-dasharray:2 4;opacity:.8}
.rd-area{fill:color-mix(in srgb,var(--vista) 14%,transparent)}
.rd-linea{fill:none;stroke:var(--vista);stroke-width:3;stroke-linejoin:round;stroke-linecap:round}
.rd-proy{fill:none;stroke:var(--purple);stroke-width:2.2;stroke-dasharray:2 6;stroke-linecap:round}
.rd-proy-t{fill:var(--purple);font-weight:700}
.rd-punto{fill:var(--panel);stroke:var(--vista);stroke-width:2.5}
.rd-onda{fill:none;stroke:var(--vista);stroke-width:1.5;transform-box:fill-box;transform-origin:center;animation:rd-onda 2.2s ease-out 2s infinite}
.rd-hover{fill:transparent;cursor:crosshair}.rd-hover:hover{fill:color-mix(in srgb,var(--vista) 25%,transparent)}
.rd-revela{animation:rd-revela 1.8s cubic-bezier(.4,0,.2,1) .3s both}
.rd-barra,.rd-col,.rd-sem{fill:color-mix(in srgb,var(--vista) 70%,var(--panel));transform-box:fill-box;transform-origin:bottom;
  animation:rd-sube .7s cubic-bezier(.2,.8,.2,1) both}
.rd-barra.finde{fill:color-mix(in srgb,var(--vista) 28%,var(--panel))}
.rd-barra.hoy,.rd-col.mejor{fill:var(--vista)}
.rd-col.parcial{stroke:var(--vista);stroke-width:1.2;stroke-dasharray:3 3}
.rd-sem{fill:color-mix(in srgb,var(--soft) 45%,var(--panel))}.rd-sem.arriba{fill:var(--vista)}
.rd-prom{stroke:var(--amber);stroke-width:1.3;stroke-dasharray:5 4}
.rd-metam{stroke:var(--text);stroke-width:2}
.rd-diag{stroke:var(--line);stroke-dasharray:4 4}
.rd-hbarras{display:flex;flex-direction:column;gap:9px}
.rd-hfila{display:grid;grid-template-columns:minmax(90px,1.15fr) minmax(90px,2fr) minmax(46px,auto) minmax(0,auto);gap:10px;
  align-items:center;font-size:13px;color:var(--text)}
.rd-hnom{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rd-pista{position:relative;height:9px;border-radius:99px;background:var(--panel-3)}
.rd-hbarra{display:block;height:100%;border-radius:99px;background:var(--vista);transform-origin:left;
  animation:rd-crece 1.1s cubic-bezier(.2,.8,.2,1) both}
.rd-hbarra.bien{background:var(--green)}.rd-hbarra.mal{background:var(--red)}.rd-hbarra.alerta{background:var(--amber)}
.rd-marca{position:absolute;top:-4px;width:2px;height:17px;background:var(--text);border-radius:1px}
.rd-hval{text-align:right;font-variant-numeric:tabular-nums}
.rd-hval.mal{color:var(--red)}.rd-hval.bien{color:var(--green-strong)}
.rd-var{font-size:11.5px;font-weight:700;color:var(--muted);text-align:right;min-width:44px}
.rd-var.bien{color:var(--green-strong)}.rd-var.mal{color:var(--red)}
.rd-dona{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.rd-dona svg{width:132px;height:132px;flex-shrink:0}
.rd-arco{animation:rd-aparece .6s ease both}
.rd-leyenda{flex:1 1 150px;display:flex;flex-direction:column;gap:7px}
.rd-ley{display:grid;grid-template-columns:10px minmax(0,1fr) auto auto;gap:8px;align-items:center;font-size:12.5px;color:var(--text)}
.rd-ley i{width:10px;height:10px;border-radius:3px}.rd-ley span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rd-ley em{font-style:normal;font-weight:700;font-size:11.5px;color:var(--muted);min-width:40px;text-align:right}
.rd-ley em.bien{color:var(--green-strong)}.rd-ley em.mal{color:var(--red)}
.rd-mov{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.rd-mov .rd-h4{margin:0 0 6px;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)!important}
.rd-mov div.f{display:flex;justify-content:space-between;gap:8px;font-size:13px;padding:6px 0;border-top:1px solid var(--line-soft);color:var(--text)}
.rd-mov div.f b.bien{color:var(--green-strong)}.rd-mov div.f b.mal{color:var(--red)}
.rd-jug{display:grid;grid-template-columns:26px minmax(0,1fr) auto;gap:10px;align-items:start;padding:8px 0;border-top:1px solid var(--line-soft)}
.rd-jug:first-of-type{border-top:0}
.rd-jug .num{width:26px;height:26px;border-radius:8px;background:var(--vista);color:#fff;font-weight:800;font-size:12.5px;
  display:flex;align-items:center;justify-content:center}
.rd-jug b{display:block;font-size:13.5px;color:var(--text)}.rd-jug span{font-size:12.5px;color:var(--muted);line-height:1.45}
.rd-jug .m{font-weight:800;color:var(--green-strong);white-space:nowrap;font-size:13.5px}
.rd-dice{margin:4px 0 0 16px!important;padding:0!important}
.rd-dice li{font-size:12.8px!important;line-height:1.5!important;color:var(--text);margin-bottom:3px!important}
.rd-leg{display:flex;flex-wrap:wrap;gap:12px;font-size:11.5px;color:var(--muted)}
.rd-leg i{display:inline-block;width:16px;height:0;border-top:3px solid var(--vista);vertical-align:middle;margin-right:5px}
.rd-leg i.esp{border-top:2px dashed var(--amber)}.rd-leg i.ant{border-top:2px dotted var(--soft)}.rd-leg i.pro{border-top:2px dotted var(--purple)}
.rd-alertas{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin:0 0 14px}
.rd-alerta{display:flex;gap:10px;align-items:flex-start;background:var(--red-soft);border-radius:14px;padding:10px 14px;font-size:13px;
  color:var(--text);line-height:1.45}
.rd-alerta i{width:9px;height:9px;border-radius:50%;background:var(--red);margin-top:5px;flex-shrink:0;animation:rd-pulso 2s infinite;--c:224,34,63}
.rd-pie,.rd-pie *{font-size:12px!important;color:var(--muted)!important;margin:-4px 0 10px;line-height:1.5}
.rd-inact{font-size:12.5px;color:var(--text);background:var(--amber-soft);border-radius:10px;padding:8px 10px}
@keyframes rd-entra{from{opacity:0;transform:translateY(12px)}}
@keyframes rd-crece{from{transform:scaleX(0)}}
@keyframes rd-sube{from{transform:scaleY(0)}}
@keyframes rd-revela{from{clip-path:inset(-30px 100% -30px -30px)}to{clip-path:inset(-30px -30px -30px -30px)}}
@keyframes rd-escribe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes rd-cursor{50%{opacity:0}}
@keyframes rd-llena{from{stroke-dasharray:0 999}}
@keyframes rd-aparece{from{opacity:0}}
@keyframes rd-onda{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.4);opacity:0}}
@keyframes rd-pulso{0%{box-shadow:0 0 0 0 rgba(var(--c),.55)}70%{box-shadow:0 0 0 9px rgba(var(--c),0)}100%{box-shadow:0 0 0 0 rgba(var(--c),0)}}
@media (max-width:1024px){.rd-fila{grid-template-columns:repeat(2,minmax(0,1fr))}.rd-ancha{grid-column:1/-1}}
@media (max-width:640px){.rd-hero{grid-template-columns:1fr;padding:20px 18px}.rd-anillo-svg{width:150px;height:150px}
  .rd-fila{grid-template-columns:1fr}.rd-ancha{grid-column:auto}.rd-mov{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){.rd-hero *,.rd-kpi,.rd-card,.rd-card *,.rd-kpi::after{animation:none!important}}
</style>"""


def _card(titulo: str, cuerpo: str, sub: str = "", clase: str = "", lectura=None) -> str:
    sub_html = f'<div class="rd-sub">{G.e(sub)}</div>' if sub else ""
    return (f'<section class="rd-card {clase}"><div class="rd-h">{G.e(titulo)}</div>{sub_html}{cuerpo}'
            f'{G.que_dice(lectura or [])}</section>')


def _fila(tarjetas: list) -> None:
    tarjetas = [t for t in tarjetas if t]
    if tarjetas:
        st.markdown('<div class="rd-fila">' + "".join(tarjetas) + "</div>", unsafe_allow_html=True)


def _hero(d: dict) -> str:
    c = d["corte"]
    estado_txt = {"bien": "Adelante", "alerta": "Cerca", "mal": "Atrás", "neutro": "Sin meta"}.get(d["estado"], "")
    if not d["hay_meta"]:
        estado_txt = {"bien": "Sube", "mal": "Baja"}.get(d["estado"], "Estable")
    ceja = (f"Corte {c['texto']} · quedan {c['restantes']} días" if c["parcial"] else f"{c['mes']} · mes cerrado")
    frases = "".join(f'<p class="rd-frase">{G.negrita(f)}</p>' for f in d["frases"][:2])
    chips = "".join(f'<span class="rd-chip">{G.e(x["t"])}<b class="{x["tono"]}">{G.e(x["v"])}</b></span>'
                    for x in d["chips"])
    anillo = ""
    if d["anillo"]:
        a = d["anillo"]
        nota = "la marca blanca es lo normal hoy" if a.get("esperado") is not None else ""
        anillo = (f'<div class="rd-anillo-wrap">{G.anillo(a["valor"], a.get("esperado"), a["texto"], a["sub"])}'
                  f'<span class="rd-anillo-nota">{G.e(nota)}</span></div>')
    return (f'<div class="rd-hero"><div><div class="rd-ceja"><span>{G.e(ceja)}</span><span class="rd-estado {d["estado"]}">'
            f'<i></i>{G.e(estado_txt)}</span></div><h1 class="rd-titular">{G.e(d["titular"])}</h1>{frases}'
            f'<div class="rd-chips">{chips}</div></div>{anillo}</div>')


def _kpis(d: dict) -> str:
    salida = []
    for i, k in enumerate(d["kpis"]):
        spark = G.sparkline(k["spark"]) if k.get("spark") else ""
        salida.append(f'<div class="rd-kpi {k["tono"]}" style="animation-delay:{0.1 + i * 0.06:.2f}s">'
                      f'<small>{G.e(k["etiqueta"])}</small><span class="v">{G.e(k["valor"])}</span>'
                      f'<span class="n">{G.e(k["nota"])}</span>{spark}</div>')
    return '<div class="rd-kpis">' + "".join(salida) + "</div>"


def _curva(b: dict, etiqueta: str) -> str:
    if not b:
        return ""
    leyenda = ('<div class="rd-leg"><span><i></i>este mes</span>'
               + ('<span><i class="esp"></i>lo esperado para la meta</span>' if b["meta_curva"] else "")
               + (f'<span><i class="ant"></i>{G.e(b["nombre_anterior"])}</span>' if b["anterior"] else "")
               + ('<span><i class="pro"></i>proyección</span>' if b["proyeccion"] else "") + "</div>")
    return _card(f"Cómo se llenó el mes · {etiqueta} acumulado", G.linea_acumulada(b, _fmt) + leyenda,
                 clase="rd-ancha", lectura=b["lectura"])


def _diaria(b: dict, dias_mes: int) -> str:
    if not b:
        return ""
    return _card("Lo de cada día", G.barras_diarias(b["dias"], dias_mes, _fmt),
                 sub="los fines de semana, más suaves · la línea es el promedio del mes", clase="rd-ancha",
                 lectura=b["lectura"])


def _por_dim(b: dict) -> str:
    if not b:
        return ""
    sub = (f"cumplimiento de cada uno · la línea es lo normal hoy · {b['n']} en total" if b["con_meta"]
           else f"lo de cada uno este mes · {b['n']} en total")
    return _card(f"Por {b['dim']}", G.barras_h(b["filas"], b.get("marca"), "Lo normal hoy"), sub=sub,
                 lectura=b["lectura"])


def _movimientos(b: dict) -> str:
    if not b:
        return ""
    def _lista(filas):
        return "".join(f'<div class="f"><span>{G.e(x["nombre"])}</span><b class="{x["tono"]}">{G.e(x["delta"])}</b></div>'
                       for x in filas) or '<div class="f"><span>—</span></div>'
    cuerpo = (f'<div class="rd-mov"><div><div class="rd-h4">Empujan</div>{_lista(b["suben"])}</div>'
              f'<div><div class="rd-h4">Frenan</div>{_lista(b["bajan"])}</div></div>')
    return _card(f"Quién empuja y quién frena · por {b['dim']}", cuerpo,
                 sub=f"frente a {b['contra']} {b['como']}", lectura=b["lectura"])


def _mezcla(b: dict) -> str:
    if not b:
        return ""
    return _card(f"Mezcla por {b['dim']}", G.dona(b["filas"]), sub="participación del mes · cambio vs el mes anterior",
                 lectura=b["lectura"])


def _semana(b: dict) -> str:
    if not b:
        return ""
    return _card("Por día de la semana", G.barras_semana(b["dias"]),
                 sub=f"promedio diario de las últimas {b['semanas']} semanas", lectura=b["lectura"])


def _concentracion(b: dict) -> str:
    if not b:
        return ""
    extra = ""
    if b.get("inactivos"):
        i = b["inactivos"]
        extra = (f'<div class="rd-inact">Sin movimiento este mes: {G.e(", ".join(i["nombres"]))}'
                 f'{"…" if i["n"] > len(i["nombres"]) else ""}</div>')
    return _card(f"Concentración · {b['dim']}", G.pareto(b["puntos"], b["parte"]) + extra,
                 sub=f"qué parte del mes hacen los {b['n']} que movieron algo", lectura=b["lectura"])


def _tendencia(b: dict) -> str:
    if not b:
        return ""
    return _card("Los últimos meses", G.columnas_meses(b["meses"], _fmt),
                 sub="el mes en curso va rayado (a medias) · la raya negra es la meta", clase="rd-ancha",
                 lectura=b["lectura"])


def _jugadas(jugadas: list) -> str:
    if not jugadas:
        return ""
    filas = "".join(f'<div class="rd-jug"><span class="num">{i + 1}</span><div><b>{G.e(j["titulo"])}</b>'
                    f'<span>{G.e(j["accion"])}' + (f' · {G.e(", ".join(j["quienes"]))}' if j["quienes"] else "")
                    + f'</span></div><span class="m">{G.e(j["monto"])}</span></div>' for i, j in enumerate(jugadas))
    return _card("Qué hacer hoy", filas, sub="las jugadas que más valen, en plata")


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
    with st.popover("⚙️ Ajustar la lectura"):
        metrica = st.selectbox("Cifra", opciones, index=opciones.index(sugerida) if sugerida in opciones else 0,
                               key="rd_metrica", help="«Registros» cuenta filas (altas, visitas, pedidos…).")
        dim = st.selectbox("Desglosar por", dims, key="rd_dim", format_func=lambda c: "Automático" if c is None else str(c))
    return metrica, dim


def render_resumen_dia(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None,
                       sheet: str | None = None, filtros: dict | None = None) -> bool:
    fecha = columna_fecha(df, schema)
    if not fecha or df is None or df.empty:
        return False
    st.markdown(_CSS, unsafe_allow_html=True)
    # El recuadro va arriba aunque su contenido dependa de los controles, que
    # viven en la fila de botones de abajo (a la derecha, en «Ajustar»).
    hueco_hero = st.empty()
    acciones = st.container(key="rd_acciones", horizontal=True, gap="small", vertical_alignment="center")
    with acciones:
        metrica, dim = _controles(df, schema, dashboard)
    metas, origen, aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    d = resumen_del_dia(df, schema, dashboard, metas, metrica, dim)
    if d is None:
        hueco_hero.empty()
        return False
    b = d["bloques"]
    hueco_hero.markdown(_hero(d), unsafe_allow_html=True)
    with acciones:
        if d["jugadas"]:
            st.button(f"🎯 Qué atacar ({len(d['jugadas'])} jugadas)", key="rd_ir_atacar", type="primary",
                      on_click=ir_a, args=(VISTA_ATACAR,))
        st.button("📊 Cómo va cada uno", key="rd_ir_cuadro", on_click=ir_a, args=(VISTA_CUADRO,))
        st.button("📆 Avance del mes en detalle", key="rd_ir_avance", on_click=ir_a, args=(VISTA_COMO_VAMOS,))
    st.markdown(_kpis(d), unsafe_allow_html=True)
    if d["alertas"]:
        st.markdown('<div class="rd-alertas">' + "".join(
            f'<div class="rd-alerta"><i></i><span><b>{G.e(a["titulo"])}</b> · {G.e(a["texto"])}</span></div>'
            for a in d["alertas"][:3]) + "</div>", unsafe_allow_html=True)
    dias_mes = d["corte"]["dias_mes"]
    # Una sola grilla de tres columnas que se acomoda sola (dense): si un bloque
    # no aplica a este archivo (sin datos diarios no hay curva), los demás suben
    # a ocupar su lugar en vez de dejar una tarjeta sola en su fila.
    _fila([_curva(b["curva"], d["etiqueta"]), _por_dim(b["por_dim"]), _diaria(b["diaria"], dias_mes),
           _movimientos(b["movimientos"]), _mezcla(b["mezcla"]), _semana(b["semana"]),
           _concentracion(b["concentracion"]), _tendencia(b["tendencia"]), _jugadas(d["jugadas"])])
    notas = []
    if d["como_ritmo"] and d["corte"]["parcial"]:
        notas.append(f"Lo normal a hoy: {d['como_ritmo']}.")
    if origen:
        notas.append(f"Meta: {origen}.")
    if notas:
        st.markdown(f'<p class="rd-pie">{G.e(" ".join(notas))}</p>', unsafe_allow_html=True)
    if aviso:
        st.caption(aviso)
    return True
