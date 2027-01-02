"""Piezas de lectura compartidas: el recuadro oscuro con el titular, las cifras
clave y las tarjetas con gráfico y «qué dice».

Las usan «🏠 Inicio» y «🧭 Tablero del mes» para verse como una sola
herramienta. Solo dibujan: reciben datos planos de `core/resumen_dia.py` /
`core/inicio.py` y escapan todo el texto.
"""
from __future__ import annotations

import streamlit as st

from core.idioma import t

from ui.components import ampliar as ampliable
from ui.components import graficos_svg as G
from ui.components.origen import atributo

_CSS = """<style>
.rd-hero{position:relative;overflow:hidden;border-radius:24px;padding:26px 30px;color:#eef1f7;margin:2px 0 12px;
  --rd-claro:color-mix(in srgb,var(--vista,#4f46e5) 50%,#fff);
  background:radial-gradient(760px 380px at 92% -20%,color-mix(in srgb,var(--vista,#4f46e5) 66%,transparent) 0%,transparent 62%),
    radial-gradient(620px 420px at -8% 125%,rgba(34,211,238,.26) 0%,transparent 58%),linear-gradient(150deg,#070b18 0%,#0c1330 55%,#070b18 100%);
  box-shadow:0 24px 60px rgba(8,10,20,.22),inset 0 0 0 1px rgba(255,255,255,.06);
  display:grid;grid-template-columns:minmax(0,1fr) 290px;gap:30px;align-items:center;animation:rd-entra .6s ease both}
.rd-hero>*{position:relative;z-index:1}
.rd-hero::before,.ini-cab::before{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(rgba(148,163,255,.10) 1px,transparent 1px) 0 0/100% 32px,linear-gradient(90deg,rgba(148,163,255,.10) 1px,transparent 1px) 0 0/32px 100%;
  -webkit-mask-image:radial-gradient(90% 130% at 88% 0,#000,transparent 72%);mask-image:radial-gradient(90% 130% at 88% 0,#000,transparent 72%)}
.rd-hero::after,.ini-cab::after{content:"";position:absolute;top:0;left:0;width:46%;height:2px;pointer-events:none;
  background:linear-gradient(90deg,transparent,#22d3ee,color-mix(in srgb,var(--vista,#4f46e5) 60%,#fff),transparent);animation:rd-barrido 6s ease-in-out infinite}
@keyframes rd-barrido{0%{transform:translateX(-110%)}60%,100%{transform:translateX(330%)}}
.rd-ceja{font-family:var(--font-mono);display:flex;flex-wrap:wrap;align-items:center;gap:10px;font-size:11px;font-weight:750;letter-spacing:.1em;
  text-transform:uppercase;color:#8f97aa}
.rd-estado{display:inline-flex;align-items:center;gap:7px;padding:4px 11px;border-radius:999px;background:rgba(255,255,255,.07);
  border:1px solid rgba(255,255,255,.12);color:#fff;letter-spacing:.04em}
.rd-estado i{width:8px;height:8px;border-radius:50%;background:#9aa3b5;animation:rd-pulso 2s infinite;--c:154,163,181}
.rd-estado.bien i{background:#3ecf8e;--c:62,207,142}.rd-estado.mal i{background:#ff5b6c;--c:255,91,108}
.rd-estado.alerta i{background:#f0a63e;--c:240,166,62}
.rd-titular{font-family:var(--font-display,"Sora",sans-serif);font-size:clamp(21px,2.3vw,29px);line-height:1.25;font-weight:800;
  color:#fff!important;margin:12px 0 10px;animation:rd-escribe 2.2s steps(46) .2s both}
/* Fuera del flujo: si el titular llena el renglón, el cursor no abre otro vacío */
.rd-titular::after{content:"";position:absolute;width:3px;height:.95em;margin:0 -9px 0 6px;vertical-align:-2px;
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
.rd-med-svg{width:min(100%,240px);height:auto;overflow:visible}
.rd-medidores{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.rd-med-mini{width:250px;max-width:100%;justify-self:center}
.rd-med-mini .rd-med-t{font-size:17px}.rd-med-mini .rd-med-s{font-size:8.5px}.rd-med-mini .rd-med-s.nombre{font-size:9.5px;font-weight:700;fill:var(--text)}
.rd-med-aguja{transform-box:fill-box;transform-origin:0px 0px;animation:rd-med-gira 1.4s cubic-bezier(.2,.8,.2,1) .2s both}
.rd-med-aguja line{stroke:var(--text);stroke-width:2.5;stroke-linecap:round}.rd-med-eje{fill:var(--text)}
.rd-med-meta{stroke:var(--text);stroke-width:3;stroke-linecap:round}.rd-med-pista{stroke:var(--panel-3)}.rd-hero .rd-med-pista{stroke:rgba(255,255,255,.12)}.rd-med-t{font-family:var(--font-display,"Sora",sans-serif);font-size:20px;font-weight:800;fill:var(--text)}
.rd-med-s{font-size:9px;fill:var(--muted)}.rd-med-tick{stroke:var(--muted);stroke-width:1;opacity:.55}.rd-med-tick.larga{stroke-width:1.8;opacity:.9}.rd-hero .rd-med-tick{stroke:#aeb7c8}
.rd-hero .rd-med-aguja line,.rd-hero .rd-med-eje{stroke:#fff;fill:#fff}.rd-hero .rd-med-t,.rd-hero .rd-med-s{fill:#fff}.rd-hero .rd-med-meta{stroke:#fff}
.rd-anillo-svg{width:190px;height:190px}.rd-anillo-wrap .rd-med-svg{width:290px;max-width:100%}
.rd-anillo{animation:rd-llena 1.8s cubic-bezier(.4,0,.2,1) .3s both}
.rd-anillo-t{font-family:var(--font-display,"Sora",sans-serif);font-size:27px;font-weight:800;fill:#fff}
.rd-anillo-s{font-size:9.5px;fill:#aeb7c8}
.rd-anillo-nota{font-size:11.5px;color:#aeb7c8;text-align:center}
.rd-cierre{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:6px 0 4px}.rd-cierre .rd-med-svg{flex:0 0 240px;width:240px}
.rd-cierre>.rd-hbarras{flex:1 1 100%}
.rd-cierre-c{flex:1 1 180px;display:grid;gap:6px}.rd-cierre-c div{display:flex;justify-content:space-between;gap:10px;border-bottom:1px dashed var(--line);padding:3px 0;font-size:13px}
.rd-cierre-c span{color:var(--muted)}.rd-cierre-c b{white-space:nowrap}.rd-cierre-c div:first-child b{font-size:18px;color:var(--vista-txt,var(--vista))}
.rd-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:0 0 14px}
.rd-kpi{position:relative;overflow:hidden;background:var(--panel);border:1px solid var(--line);border-radius:16px;
  padding:14px 16px 12px;box-shadow:var(--shadow-md);animation:rd-entra .6s ease both;transition:transform .2s ease,box-shadow .2s ease}
[data-origen]{cursor:pointer}[data-origen]:focus-visible{outline:3px solid color-mix(in srgb,var(--vista,#4f46e5) 55%,transparent);outline-offset:3px;border-radius:12px}
.rd-kpi[data-origen]:hover{border-color:color-mix(in srgb,var(--vista) 55%,var(--line))}
.rd-kpi[data-origen]>small::before{content:"";display:inline-block;width:11px;height:11px;margin-right:6px;vertical-align:-1px;background:var(--vista-txt,var(--vista));
  -webkit-mask:var(--or-lupa) center/contain no-repeat;mask:var(--or-lupa) center/contain no-repeat}
.rd-kpis,.or-pista{--or-lupa:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round'%3E%3Ccircle cx='6.5' cy='6.5' r='4.6'/%3E%3Cpath d='M10.2 10.2 14.6 14.6'/%3E%3C/svg%3E")}
.rd-hfila[data-origen]{border-radius:8px;transition:background .15s ease}.rd-hfila[data-origen]:hover{background:color-mix(in srgb,var(--vista) 8%,transparent)}
.rd-kpi:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.rd-kpi::after{content:"";position:absolute;left:0;right:0;top:0;height:3px;background:var(--vista);transform-origin:left;
  animation:rd-crece 1s cubic-bezier(.2,.8,.2,1) .4s both}
.rd-kpi.bien::after{background:var(--green)}.rd-kpi.mal::after{background:var(--red)}.rd-kpi.alerta::after{background:var(--amber)}
.rd-kpi.bien,.rd-kpi.mal,.rd-kpi.alerta{border-color:color-mix(in srgb,var(--rd-t) 30%,var(--line));
  background:linear-gradient(180deg,color-mix(in srgb,var(--rd-t) 9%,var(--panel)) 0%,var(--panel) 75%)}
.rd-kpi.bien{--rd-t:var(--green)}.rd-kpi.mal{--rd-t:var(--red)}.rd-kpi.alerta{--rd-t:var(--amber)}
.rd-kpi.bien::after,.rd-kpi.mal::after,.rd-kpi.alerta::after{height:5px}
.rd-kpi.bien::before,.rd-kpi.mal::before,.rd-kpi.alerta::before{position:absolute;top:11px;right:12px;font-size:10px;
  font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:2px 8px;border-radius:999px;color:var(--rd-t);
  background:color-mix(in srgb,var(--rd-t) 14%,transparent)}
.rd-kpi.bien::before{content:"● Bien"}.rd-kpi.alerta::before{content:"● En riesgo"}.rd-kpi.mal::before{content:"● Mal"}
.rd-kpi.bien small,.rd-kpi.mal small,.rd-kpi.alerta small{padding-right:78px}
.rd-kpi small{display:block;font-size:12px;font-weight:650;color:var(--muted)}
/* En una tarjeta angosta la etiqueta de estado va encima: al lado partía las palabras («Cumplimi-ento») */
.rd-kpi{container-type:inline-size}
@container (max-width:165px){
  .rd-kpi.bien::before,.rd-kpi.mal::before,.rd-kpi.alerta::before{position:static;display:inline-block;margin:0 0 6px}
  .rd-kpi.bien small,.rd-kpi.mal small,.rd-kpi.alerta small{padding-right:0}}
.rd-kpi .v{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:25px;font-weight:800;color:var(--text);
  font-variant-numeric:tabular-nums;margin:2px 0}
.rd-kpi.bien .v{color:var(--green-strong)}.rd-kpi.mal .v{color:var(--red)}.rd-kpi.alerta .v{color:var(--amber-strong)}
.rd-kpi .n{font-size:12px;color:var(--muted)}
.rd-spark{display:block;width:100%;height:22px;margin-top:6px}
/* Dos columnas: con tres, cada gráfico quedaba en un cuadro donde no se leía. Lo ancho va a toda la pantalla. */
.rd-fila{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-flow:row dense;gap:18px;margin:0 0 18px}
.rd-card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:20px 24px 18px;box-shadow:var(--shadow-md);
  min-width:0;display:flex;flex-direction:column;gap:12px;animation:rd-entra .7s ease both;position:relative;
  transition:border-color .2s ease,box-shadow .2s ease}
/* Esquinas de instrumento: dos ángulos finos del color de la sección */
.rd-card::before,.rd-card::after{content:"";position:absolute;width:20px;height:20px;pointer-events:none;
  border:2px solid var(--vista);opacity:.55;transition:opacity .2s ease,width .25s ease,height .25s ease}
.rd-card::before{top:-1px;left:-1px;border-right:0;border-bottom:0;border-top-left-radius:18px}
.rd-card::after{bottom:-1px;right:-1px;border-left:0;border-top:0;border-bottom-right-radius:18px}
.rd-card:hover{border-color:color-mix(in srgb,var(--vista) 38%,var(--line));box-shadow:var(--shadow-lg)}
.rd-card:hover::before,.rd-card:hover::after{opacity:1;width:34px;height:34px}
.rd-ancha{grid-column:span 2}.rd-toda{grid-column:1/-1}
.rd-card .rd-h{margin:0;font-size:17px;font-weight:750;color:var(--text)!important;font-family:var(--font-display,"Sora",sans-serif)}
.rd-card .rd-h{display:flex;align-items:center;gap:9px}
.rd-card .rd-h::before{content:"";flex:none;width:4px;height:19px;border-radius:2px;background:linear-gradient(180deg,var(--vista),#22d3ee)}
.rd-card .rd-sub{font-size:13px;color:var(--muted);margin-top:-6px}
.rd-svg{width:100%;height:auto;display:block;overflow:visible}
.rd-desliza{width:100%}
@media (max-width:640px){
  .rd-desliza{overflow-x:auto;overflow-y:hidden;direction:rtl;scrollbar-width:thin;-webkit-overflow-scrolling:touch;
    mask-image:linear-gradient(to right,transparent 0,#000 14px)}
  .rd-desliza>.rd-svg{direction:ltr;min-width:780px}
  .rd-desliza .rd-eje{font-size:15px}.rd-desliza .rd-celda-t{font-size:14px}}
.rd-grid{stroke:var(--line-soft);stroke-width:1}
.rd-eje{font-size:12.5px;fill:var(--muted)}.rd-med-svg .rd-eje{font-size:10px}.rd-card>.rd-svg .rd-eje{font-size:14.5px}
.rd-halo{paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}.rd-val{font-size:13.5px}.rd-fuerte{fill:var(--text);font-weight:700}
.rd-meta{stroke:var(--muted);stroke-width:1.3;stroke-dasharray:4 5;opacity:.8}
.rd-esperado{fill:none;stroke:var(--amber);stroke-width:1.8;stroke-dasharray:6 5}
.rd-anterior{fill:none;stroke:var(--soft);stroke-width:1.6;stroke-dasharray:2 4;opacity:.8}
.rd-area{fill:color-mix(in srgb,var(--vista) 14%,transparent)}
.rd-linea{fill:none;stroke:var(--vista);stroke-width:3.6;stroke-linejoin:round;stroke-linecap:round}
.rd-proy{fill:none;stroke:var(--purple);stroke-width:2.2;stroke-dasharray:2 6;stroke-linecap:round}
.rd-proy-t{fill:var(--purple);font-weight:700}
.rd-punto{fill:var(--panel);stroke:var(--vista);stroke-width:2.5}
.rd-onda{fill:none;stroke:var(--vista);stroke-width:1.5;transform-box:fill-box;transform-origin:center;animation:rd-onda 2.2s ease-out 2s infinite}
.rd-hover{fill:transparent;cursor:crosshair}.rd-hover:hover{fill:color-mix(in srgb,var(--vista) 25%,transparent)}
.rd-revela{animation:rd-revela 1.8s cubic-bezier(.4,0,.2,1) .3s both}
.rd-barra,.rd-col,.rd-sem{fill:color-mix(in srgb,var(--vista) 70%,var(--panel));transform-box:fill-box;transform-origin:bottom;
  animation:rd-sube .7s cubic-bezier(.2,.8,.2,1) both}
.rd-barra.finde{opacity:.42}
.rd-barra.hoy,.rd-col.mejor{fill:var(--vista)}
.rd-col.parcial{stroke:var(--vista);stroke-width:1.2;stroke-dasharray:3 3}
.rd-rango{stroke:var(--purple,#7c3aed);stroke-width:2;stroke-linecap:round}
.rd-sem{fill:color-mix(in srgb,var(--soft) 45%,var(--panel))}.rd-sem.arriba{fill:var(--vista)}
.rd-prom{stroke:var(--amber);stroke-width:1.3;stroke-dasharray:5 4}
.rd-col.bien{fill:var(--green)}.rd-col.alerta{fill:var(--amber)}.rd-col.mal{fill:var(--red)}
.rd-anio{fill:var(--muted);stroke:var(--panel);stroke-width:1}.rd-tendencia{fill:none;stroke:var(--vista);stroke-width:1.4;opacity:.8}
.rd-ley-meses{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:8px;font-size:12.5px;color:var(--muted);line-height:1.4}
line.rd-falta{stroke:var(--amber);stroke-width:3;stroke-linecap:round}line.rd-falta.bien{stroke:var(--green)}text.rd-falta{fill:var(--amber-strong);font-size:13px;font-weight:700}text.rd-falta.bien{fill:var(--green-strong)}
.rd-guia{fill:none;stroke:var(--soft);stroke-width:1;opacity:.55}.rd-grande{font-size:17px}.rd-dona-t{font-family:var(--font-display,"Sora",sans-serif);font-size:17px;font-weight:800;fill:var(--text)}
.rd-dona-s{font-size:7px;font-weight:600;fill:var(--muted)}.rd-dona-aro{fill:none;stroke:var(--line);stroke-width:1;stroke-dasharray:1 3}
.rd-metam{fill:none;stroke:var(--text);stroke-width:1.8;opacity:.7}
.rd-pulso{fill:none;stroke-width:4;stroke-linejoin:round;stroke-linecap:round;
  filter:drop-shadow(0 5px 7px color-mix(in srgb,var(--vista) 42%,transparent))}
.rd-tallo{stroke:color-mix(in srgb,var(--vista) 30%,transparent);stroke-width:1;stroke-dasharray:1 4;stroke-linecap:round}
.rd-tallo.parcial{stroke:var(--vista);opacity:.7}
.rd-nodo{fill:var(--vista);stroke:var(--panel);stroke-width:2;transform-box:fill-box;transform-origin:center;
  animation:rd-brota .45s cubic-bezier(.2,1.5,.4,1) both}
.rd-nodo.bien{fill:var(--green)}.rd-nodo.alerta{fill:var(--amber)}.rd-nodo.mal{fill:var(--red)}
.rd-nodo.parcial{fill:var(--panel);stroke:var(--vista);stroke-width:2.4}
.rd-nodo.futuro{fill:var(--panel);stroke:var(--purple);stroke-width:2.4}
.rd-nodo.ant{fill:var(--soft);stroke-width:1.4}.rd-nodo.ant.parcial{fill:var(--panel);stroke:var(--soft)}
.rd-anterior.ancho{stroke-width:2;stroke-dasharray:4 5;opacity:.95}
.rd-porvenir{fill:color-mix(in srgb,var(--purple) 7%,transparent)}
.rd-abanico{fill:color-mix(in srgb,var(--purple) 20%,transparent);animation:rd-aparece 1s ease 1.2s both}
.rd-lleva{stroke:var(--vista);stroke-width:4;stroke-linecap:round;opacity:.55}
.rd-celda{fill:var(--panel-3)}.rd-celda-t{font-size:12.5px;font-weight:750;fill:var(--muted);font-variant-numeric:tabular-nums}
.rd-celda.bien{fill:color-mix(in srgb,var(--green) 17%,transparent)}.rd-celda-t.bien{fill:var(--green-strong)}
.rd-celda.alerta{fill:color-mix(in srgb,var(--amber) 19%,transparent)}.rd-celda-t.alerta{fill:var(--amber-strong)}
.rd-celda.mal{fill:color-mix(in srgb,var(--red) 16%,transparent)}.rd-celda-t.mal{fill:var(--red)}
.rd-celda.parcial{fill:transparent;stroke:color-mix(in srgb,var(--vista) 45%,transparent);stroke-dasharray:3 3}
/* La guía: al pasar el cursor por un mes se marca la columna y sale su cifra */
.rd-zona{fill:transparent}.rd-cruz{stroke:var(--vista);stroke-width:1.2;opacity:0}
.rd-mes .rd-val{opacity:0;paint-order:stroke;stroke:var(--panel);stroke-width:3px;stroke-linejoin:round}
.rd-mes .rd-val.fijo,.rd-mes:hover .rd-val{opacity:1}
.rd-mes:hover .rd-zona{fill:color-mix(in srgb,var(--vista) 8%,transparent)}.rd-mes:hover .rd-cruz{opacity:.75}
.rd-mes .rd-zona,.rd-mes .rd-cruz,.rd-mes .rd-val{transition:opacity .15s ease,fill .15s ease}
.rd-mu{display:inline-block;width:16px;height:0;border-top:3px solid var(--vista);border-radius:2px;margin-right:6px;vertical-align:3px}
.rd-mu.meta{border-top:2px solid var(--text)}.rd-mu.prom{border-top:2px dashed var(--amber)}
.rd-mu.pasado{border-top:2px dotted var(--soft)}.rd-mu.futuro{border-top:2px dotted var(--purple)}
.rd-mu.hueco{width:9px;height:9px;border:2px solid var(--vista);border-radius:50%;vertical-align:-1px}
.rd-col.act{fill:var(--vista)}.rd-col.ant{fill:color-mix(in srgb,var(--soft) 55%,var(--panel))}
.rd-pt{stroke:var(--panel);stroke-width:1.5}.rd-pt.bien{fill:var(--green)}.rd-pt.alerta{fill:var(--amber)}.rd-pt.mal{fill:var(--red)}
.rd-sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.rd-sw.act{background:var(--vista)}.rd-sw.ant{background:color-mix(in srgb,var(--soft) 55%,var(--panel))}
.rd-sw.lin-ant{height:0;border-top:2px dashed var(--soft);border-radius:0;vertical-align:3px}
.rd-aa-tit{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin:26px 0 10px;padding-top:16px;
  border-top:1px solid var(--line)}
.rd-aa-tit span{font-size:12px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--vista-txt,var(--vista))}
.rd-aa-tit b{font-size:17px;color:var(--text);font-weight:700}
.rd-aas{display:flex;flex-direction:column;gap:3px;font-size:14px}
/* En una tarjeta ancha las listas van en columnas, no en renglones larguísimos */
.rd-card .rd-svg{max-height:360px}.rd-card .rd-desliza>.rd-svg{max-height:520px}
.rd-ancha .pl-items,.rd-toda .pl-items{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));align-items:start}
[data-testid="stMarkdownContainer"]:has(>.rd-card),[data-testid="stMarkdownContainer"]:has(>.rd-fila){margin-bottom:0!important}
.rd-hero .rd-eje{fill:#aeb7c8}
.rd-aa{display:grid;grid-template-columns:minmax(0,1fr) repeat(4,auto);
  gap:10px;white-space:nowrap;align-items:center;padding:6px 4px;border-bottom:1px solid var(--line-soft);color:var(--text)}
.rd-aa>span:not(.n){text-align:right;font-variant-numeric:tabular-nums}
.rd-aa.cab{font-size:11px;color:var(--muted);font-weight:700;border-bottom:1px solid var(--line)}
.rd-aa .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.rd-aa .c{font-weight:700}.rd-aa .v{color:var(--muted)}
.rd-aa .d{font-weight:700;border-radius:999px;padding:1px 8px;justify-self:end;font-size:12px}
.rd-aa .bien{color:var(--green)}.rd-aa .alerta{color:var(--amber)}.rd-aa .mal{color:var(--red)}
.rd-aa .d.bien{background:color-mix(in srgb,var(--green) 12%,transparent)}
.rd-aa .d.alerta{background:color-mix(in srgb,var(--amber) 14%,transparent)}
.rd-aa .d.mal{background:color-mix(in srgb,var(--red) 12%,transparent)}
.rd-diag{stroke:var(--line);stroke-dasharray:4 4}
.rd-hbarras{display:flex;flex-direction:column;gap:13px}
.rd-hfila{display:grid;grid-template-columns:minmax(90px,1.15fr) minmax(90px,2.2fr) minmax(46px,auto) minmax(0,auto);gap:14px;
  align-items:center;font-size:14.5px;color:var(--text)}
/* Las filas comparten columnas: todas las barras arrancan y terminan en el mismo sitio, se comparan de una */
@supports (grid-template-columns:subgrid){
  .rd-hbarras{display:grid;grid-template-columns:fit-content(38%) minmax(90px,1fr) auto auto;column-gap:14px;row-gap:13px}
  .rd-hfila{grid-column:1/-1;grid-template-columns:subgrid;gap:14px}}
/* Cifras completas al lado de la barra (¿De dónde sale?, ¿Por qué no cuadra?): en el teléfono el nombre va arriba, entero */
@media (max-width:640px){
  .or-barras .rd-hbarras{display:flex;flex-direction:column;gap:14px}
  .or-barras .rd-hfila{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px}
  .or-barras .rd-hnom{grid-column:1/-1;white-space:normal}.or-barras .rd-pista{grid-column:1/-1}
  .or-barras .rd-hval{text-align:left}}
.rd-hnom{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rd-pista{position:relative;height:20px;border-radius:7px;background:var(--panel-3)}
/* Barra lisa y gruesa: el color entero dice el estado y la punta encendida, dónde termina */
.rd-hbarra{display:block;height:100%;border-radius:7px;--b:var(--vista);transform-origin:left;
  background:linear-gradient(90deg,color-mix(in srgb,var(--b) 68%,var(--panel)),var(--b));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.28),0 3px 10px color-mix(in srgb,var(--b) 28%,transparent);
  animation:rd-crece 1.1s cubic-bezier(.2,.8,.2,1) both}
.rd-hbarra.bien{--b:var(--green)}.rd-hbarra.mal{--b:var(--red)}.rd-hbarra.alerta{--b:var(--amber)}
.rd-marca{position:absolute;top:-5px;width:3px;height:30px;margin-left:-1.5px;background:var(--text);border-radius:2px;box-shadow:0 0 0 2px var(--panel)}
.rd-hval{text-align:right;font-variant-numeric:tabular-nums}
.rd-hval.mal{color:var(--red)}.rd-hval.bien{color:var(--green-strong)}
.rd-var{font-size:13px;font-weight:700;color:var(--muted);text-align:right;min-width:44px}
.rd-var.bien{color:var(--green-strong)}.rd-var.mal{color:var(--red)}
.rd-dona{display:flex;align-items:center;gap:28px;flex-wrap:wrap;justify-content:center;flex:1}
.rd-dona svg{width:220px;height:220px;flex-shrink:0}
.rd-arco{animation:rd-aparece .6s ease both}
.rd-leyenda{flex:1 1 190px;display:flex;flex-direction:column;gap:11px}
.rd-ley{display:grid;grid-template-columns:10px minmax(0,1fr) auto auto;gap:10px;align-items:center;font-size:14.5px;color:var(--text)}
.rd-ley i{width:10px;height:10px;border-radius:3px}.rd-ley span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rd-ley em{font-style:normal;font-weight:700;font-size:13px;color:var(--muted);min-width:46px;text-align:right}
.rd-ley em.bien{color:var(--green-strong)}.rd-ley em.mal{color:var(--red)}
.rd-mov{display:flex;flex-direction:column;gap:10px}.rd-mov .rd-hbarras{margin-bottom:10px}
.rd-mov .rd-h4{margin:0 0 6px;font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)!important}
.rd-jug{display:grid;grid-template-columns:26px minmax(0,1fr) auto;gap:10px;align-items:start;padding:8px 0;border-top:1px solid var(--line-soft)}
.rd-jug:first-of-type{border-top:0}
.rd-jug .num{width:26px;height:26px;border-radius:8px;background:var(--vista);color:#fff;font-weight:800;font-size:12.5px;
  display:flex;align-items:center;justify-content:center}
.rd-jug b{display:block;font-size:13.5px;color:var(--text)}.rd-jug span{font-size:12.5px;color:var(--muted);line-height:1.45}
.rd-jug .m{font-weight:800;color:var(--green-strong);white-space:nowrap;font-size:13.5px}
.rd-dice{margin:4px 0 0 16px!important;padding:0!important}
.rd-dice li{font-size:14px!important;line-height:1.5!important;color:var(--text);margin-bottom:3px!important}
.rd-leg{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:var(--muted)}
.rd-leg i{display:inline-block;width:16px;height:0;border-top:3px solid var(--vista);vertical-align:middle;margin-right:5px}
.rd-leg i.esp{border-top:2px dashed var(--amber)}.rd-leg i.ant{border-top:2px dotted var(--soft)}.rd-leg i.pro{border-top:2px dotted var(--purple)}
.rd-alertas{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin:0 0 14px}
.rd-alerta{display:flex;gap:10px;align-items:flex-start;background:var(--red-soft);border-radius:14px;padding:10px 14px;font-size:13px;
  color:var(--text);line-height:1.45}
.rd-alerta i{width:9px;height:9px;border-radius:50%;background:var(--red);margin-top:5px;flex-shrink:0;animation:rd-pulso 2s infinite;--c:224,34,63}
.rd-pie,.rd-pie *{font-size:12px!important;color:var(--muted)!important;margin:-4px 0 10px;line-height:1.5}
.rd-inact{font-size:12.5px;color:var(--text);background:var(--amber-soft);border-radius:10px;padding:8px 10px}
@keyframes rd-entra{from{opacity:0;transform:translateY(12px)}}
@keyframes rd-brota{from{transform:scale(0)}}
@keyframes rd-crece{from{transform:scaleX(0)}}
@keyframes rd-sube{from{transform:scaleY(0)}}
@keyframes rd-revela{from{clip-path:inset(-30px 100% -30px -30px)}to{clip-path:inset(-30px -30px -30px -30px)}}
@keyframes rd-escribe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes rd-cursor{50%{opacity:0}}
@keyframes rd-llena{from{stroke-dasharray:0 999}}
@keyframes rd-med-gira{from{transform:rotate(var(--rd-start))}}
@keyframes rd-aparece{from{opacity:0}}
@keyframes rd-onda{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.4);opacity:0}}
@keyframes rd-pulso{0%{box-shadow:0 0 0 0 rgba(var(--c),.55)}70%{box-shadow:0 0 0 9px rgba(var(--c),0)}100%{box-shadow:0 0 0 0 rgba(var(--c),0)}}
@media (max-width:860px){.rd-fila{grid-template-columns:minmax(0,1fr)}.rd-ancha{grid-column:auto}}
@media (max-width:1100px){.rd-hero{grid-template-columns:minmax(0,1fr) 220px}}
@media (max-width:640px){.rd-hero{grid-template-columns:1fr;padding:20px 18px}.rd-anillo-svg{width:150px;height:150px}.rd-anillo-wrap .rd-med-svg{width:230px}.rd-card{padding:16px 15px 14px}.rd-hfila{font-size:13.5px}
  .rd-fila{grid-template-columns:1fr}.rd-ancha{grid-column:auto}
  .rd-kpi.bien::before,.rd-kpi.mal::before,.rd-kpi.alerta::before{position:static;display:inline-block;margin:0 0 6px}
  .rd-kpi.bien small,.rd-kpi.mal small,.rd-kpi.alerta small{padding-right:0}
  .rd-kpi{padding:12px 13px}.rd-kpi .v{font-size:22px}}
@media (prefers-reduced-motion:reduce){.rd-med-aguja{animation:none!important}.rd-hero *,.rd-hero::after,.ini-cab::after,.rd-kpi,.rd-card,.rd-card *,.rd-kpi::after{animation:none!important}}
</style>"""


def estilos_css() -> str:
    """Conserva los estilos y localiza los tres rótulos contenidos en CSS."""
    return (_CSS.replace("● Bien", t("● Bien")).replace("● En riesgo", t("● En riesgo"))
            .replace("● Mal", t("● Mal")))


def card(titulo: str, cuerpo: str, sub: str = "", clase: str = "", lectura=None) -> str:
    sub_html = f'<div class="rd-sub">{G.e(sub)}</div>' if sub else ""
    ampliar = ampliable.boton() if ampliable.es_grafica(cuerpo) else ""
    return (f'<section class="rd-card {clase}">{ampliar}<div class="rd-h">{G.e(titulo)}</div>{sub_html}{cuerpo}'
            f'{G.que_dice(lectura or [])}</section>')


def _ancho(tarjeta: str) -> int:
    """1 = media pantalla, 2 = toda. Una evolución (`rd-desliza`) siempre va a todo el ancho."""
    clases = tarjeta[:tarjeta.find(">")]
    return 2 if "rd-toda" in clases or "rd-ancha" in clases or "rd-desliza" in tarjeta else 1


def _a_lo_ancho(tarjeta: str) -> str:
    return tarjeta if "rd-toda" in tarjeta[:tarjeta.find(">")] else tarjeta.replace('class="rd-card', 'class="rd-card rd-toda', 1)


def sin_huecos(tarjetas: list) -> list:
    """Acomodo en dos columnas: las evoluciones y las tarjetas anchas van a toda la pantalla, las demás en
    parejas, y la que queda sin pareja se estira (dejaba media pantalla vacía)."""
    salida = [_a_lo_ancho(x) if _ancho(x) == 2 else x for x in tarjetas]
    medias = [i for i, x in enumerate(salida) if _ancho(x) == 1]
    if len(medias) % 2:
        salida[medias[-1]] = _a_lo_ancho(salida[medias[-1]])
    return salida


def fila(tarjetas: list) -> None:
    tarjetas = sin_huecos([t for t in tarjetas if t])
    if tarjetas:
        st.markdown('<div class="rd-fila">' + "".join(tarjetas) + "</div>", unsafe_allow_html=True)


def hero(d: dict) -> str:
    c = d["corte"]
    estado_txt = {"bien": "Adelante", "alerta": "Cerca", "mal": "Atrás", "neutro": "Sin meta"}.get(d["estado"], "")
    if not d["hay_meta"]:
        estado_txt = {"bien": "Sube", "mal": "Baja"}.get(d["estado"], "Estable")
    ceja = (t("Corte {fecha} · quedan {n} días", fecha=c["texto"], n=c["restantes"])
            if c["parcial"] else t("{mes} · mes cerrado", mes=c["mes"]))
    frases = "".join(f'<p class="rd-frase">{G.negrita(f)}</p>' for f in d["frases"][:2])
    chips = "".join(f'<span class="rd-chip">{G.e(x["t"])}<b class="{x["tono"]}">{G.e(x["v"])}</b></span>'
                    for x in d["chips"])
    anillo = ""
    if d["anillo"]:
        a = d["anillo"]
        nota = t("la marca blanca es lo normal hoy") if a.get("esperado") is not None else ""
        anillo = (f'<div class="rd-anillo-wrap"{atributo(a.get("origen"))}>{G.medidor(a["valor"], a.get("esperado"), a["texto"], a["sub"])}'
                  f'<span class="rd-anillo-nota">{G.e(nota)}</span>{ampliable.boton()}</div>')
    return (f'<div class="rd-hero"><div><div class="rd-ceja"><span>{G.e(ceja)}</span><span class="rd-estado {d["estado"]}">'
            f'<i></i>{G.e(t(estado_txt))}</span></div><h1 class="rd-titular">{G.e(d["titular"])}</h1>{frases}'
            f'<div class="rd-chips">{chips}</div></div>{anillo}</div>')


def kpis(d: dict) -> str:
    salida = []
    for i, k in enumerate(d["kpis"]):
        spark = G.sparkline(k["spark"]) if k.get("spark") else ""
        salida.append(f'<div class="rd-kpi {k["tono"]}"{atributo(k.get("origen"))} style="animation-delay:{0.1 + i * 0.06:.2f}s">'
                      f'<small>{G.e(k["etiqueta"])}</small><span class="v">{G.e(k["valor"])}</span>'
                      f'<span class="n">{G.e(k["nota"])}</span>{spark}</div>')
    return '<div class="rd-kpis">' + "".join(salida) + "</div>"
