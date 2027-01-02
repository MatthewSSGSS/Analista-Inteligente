"""La plantilla de lectura: todas las vistas de análisis cuentan lo suyo igual.

Un gerente que aprende a leer una vista ya sabe leer todas. El orden es fijo:

1. **Conclusión** (`conclusion`): una frase con lo que hay que saber, su
   estado (bien / ojo / mal) y una línea de contexto.
2. **Cifras clave** (`cifras`): de 3 a 6 tarjetas.
3. **Gráficos con su «qué dice»** (`grilla` de `tarjeta`s): cada gráfico
   trae debajo, en palabras, lo que muestra.
4. **Qué hacer** (`que_hacer`): acciones concretas, con quién y cuánto.
5. **Detalle** (`detalle`): tablas, ajustes y descargas, plegados al final
   para quien quiera revisar las cifras.

Solo dibuja: recibe textos planos (con `**negrita**`) y escapa todo. Usa las
clases de `ui/components/lectura.py` (las mismas del Inicio y el tablero).
"""
from __future__ import annotations

from core.idioma import t

import streamlit as st

from ui.components import graficos_svg as G
from ui.components.lectura import estilos_css, card, fila, kpis

_CSS = """<style>
.pl-conc{position:relative;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:22px;align-items:center;
  background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--pl-c,var(--vista));border-radius:20px;
  padding:18px 22px;margin:4px 0 14px;box-shadow:var(--shadow-md);animation:rd-entra .5s ease both}
.pl-conc.bien{--pl-c:var(--green)}.pl-conc.mal{--pl-c:var(--red)}.pl-conc.alerta{--pl-c:var(--amber)}
.pl-conc.bien,.pl-conc.mal,.pl-conc.alerta{border-color:color-mix(in srgb,var(--pl-c) 35%,var(--line));
  background:linear-gradient(90deg,color-mix(in srgb,var(--pl-c) 10%,var(--panel)) 0%,var(--panel) 55%)}
.pl-ceja{display:flex;flex-wrap:wrap;align-items:center;gap:10px;font-size:11px;font-weight:800;letter-spacing:.09em;
  text-transform:uppercase;color:var(--muted)!important}
.pl-pild{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;letter-spacing:.04em;
  background:color-mix(in srgb,var(--pl-c,var(--vista)) 13%,transparent);color:var(--pl-c,var(--vista))!important}
.pl-pild i{width:7px;height:7px;border-radius:50%;background:var(--pl-c,var(--vista))}
.pl-tit{font-family:var(--font-display,"Sora",sans-serif);font-size:clamp(19px,1.9vw,24px);font-weight:800;line-height:1.3;
  color:var(--text)!important;margin:8px 0 6px}
.pl-tit b{color:var(--pl-c,var(--vista-txt,var(--vista)))!important}
.pl-txt{font-size:14px;line-height:1.6;color:var(--muted)!important;margin:0;max-width:880px}
.pl-txt b{color:var(--text)!important}
.pl-lado{display:flex;flex-direction:column;align-items:center;gap:4px;min-width:120px}
.pl-lado .rd-anillo-svg{width:132px;height:132px}
.pl-lado .rd-med-svg{width:240px}.pl-lado .rd-med-aguja line{stroke:var(--text)}.pl-lado .rd-med-eje{fill:var(--text)}
.pl-lado .rd-med-t,.pl-lado .rd-med-s{fill:var(--text)}.pl-lado .rd-med-meta{stroke:var(--text)}
.pl-lado{--rd-claro:var(--pl-c,var(--vista))}
.pl-lado .rd-anillo-t{fill:var(--text)}.pl-lado .rd-anillo-s{fill:var(--muted)}
.pl-lado .rd-anillo-svg>circle:first-of-type{stroke:var(--panel-3)}.pl-lado .rd-anillo-svg line{stroke:var(--text)}
.pl-num{font-family:var(--font-display,"Sora",sans-serif);font-size:40px;font-weight:800;line-height:1;color:var(--pl-c,var(--vista))!important}
.pl-num-s{font-size:12px;color:var(--muted)!important;text-align:center}
.pl-hacer{display:flex;flex-direction:column}
.pl-acc{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:10px;align-items:start;padding:10px 0;border-top:1px solid var(--line-soft)}
.pl-acc:first-child{border-top:0;padding-top:2px}
.pl-acc .n{width:28px;height:28px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-weight:800;
  font-size:12.5px;color:#fff!important;background:var(--vista)}
.pl-acc.mal .n{background:var(--red)}.pl-acc.alerta .n{background:var(--amber)}.pl-acc.bien .n{background:var(--green)}
.pl-acc .tt{display:block;font-size:15px;font-weight:750;color:var(--text)!important;line-height:1.35}
.pl-acc .tx{display:block;font-size:13.8px;color:var(--muted)!important;line-height:1.45}
.pl-acc .tx b{color:var(--text)!important}
.pl-acc .m{font-weight:800;font-size:13px;white-space:nowrap;color:var(--text)!important}
.pl-items{display:flex;flex-direction:column;gap:8px}
.pl-item{border:1px solid var(--line-soft);border-left:4px solid var(--c,var(--vista));border-radius:12px;padding:9px 12px;
  background:color-mix(in srgb,var(--c,var(--vista)) 4%,var(--panel))}
.pl-item .top{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.pl-item .chip{font-size:10.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;padding:2px 8px;border-radius:999px;
  color:var(--c,var(--vista))!important;background:color-mix(in srgb,var(--c,var(--vista)) 12%,transparent)}
.pl-item .t{font-weight:750;font-size:14.5px;color:var(--text)!important;line-height:1.35}
.pl-item p{font-size:13.6px;color:var(--muted)!important;line-height:1.5;margin:4px 0 0}
.pl-item p b{color:var(--text)!important}
.pl-item.mal{--c:var(--red)}.pl-item.alerta{--c:var(--amber)}.pl-item.bien{--c:var(--green)}.pl-item.info{--c:var(--blue)}
.pl-item.neutro{--c:var(--soft)}
.pl-vacio{font-size:13px;color:var(--muted)!important;padding:6px 0}
.pl-h{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:20px 0 8px}
.pl-h b{font-family:var(--font-display,"Sora",sans-serif);font-size:17px;font-weight:800;color:var(--text)!important}
.pl-h span{font-size:12.5px;color:var(--muted)!important}
[class*="st-key-pl_detalle"] [data-testid="stExpander"]{border-radius:16px!important}
@media (max-width:640px){.pl-conc{grid-template-columns:1fr;padding:16px}.pl-lado{align-items:center}}
@media (prefers-reduced-motion:reduce){.pl-conc{animation:none!important}}
</style>"""

_PILDORA = {"bien": "Va bien", "alerta": "Ojo", "mal": "Atención", "neutro": "", "info": ""}


def estilos() -> None:
    """Inyecta los estilos (dos llamadas: un `</style><style>` pegado rompe el segundo bloque)."""
    st.markdown(estilos_css(), unsafe_allow_html=True)
    st.markdown(_CSS, unsafe_allow_html=True)


def conclusion(ceja: str, titular: str, texto: str = "", tono: str = "neutro", pildora: str | None = None,
               lado_html: str = "") -> str:
    """La conclusión de la vista: ceja, estado, una frase y su contexto. `lado_html`: un
    anillo o un número grande a la derecha (ya armado con `anillo`/`numero`)."""
    pild = t(_PILDORA.get(tono, "")) if pildora is None else pildora
    pild_html = f'<span class="pl-pild"><i></i>{G.e(pild)}</span>' if pild else ""
    texto_html = f'<p class="pl-txt">{G.negrita(texto)}</p>' if texto else ""
    lado = f'<div class="pl-lado">{lado_html}</div>' if lado_html else ""
    return (f'<div class="pl-conc {G.e(tono)}"><div><div class="pl-ceja"><span>{G.e(ceja)}</span>{pild_html}</div>'
            f'<div class="pl-tit">{G.negrita(titular)}</div>{texto_html}</div>{lado}</div>')


def anillo(valor: float, esperado: float | None, texto: str, sub: str) -> str:
    return G.anillo(valor, esperado, texto, sub)


def medidor(valor: float, esperado: float | None, texto: str, sub: str, tope: float | None = None) -> str:
    return G.medidor(valor, esperado, texto, sub, tope)


def fila_medidores(filas: list[dict]) -> str:
    return G.fila_medidores(filas)


def numero(valor: str, sub: str = "") -> str:
    return f'<span class="pl-num">{G.e(valor)}</span>' + (f'<span class="pl-num-s">{G.e(sub)}</span>' if sub else "")


def cifras(lista: list[dict]) -> str:
    """[{etiqueta, valor, nota, tono, spark?}] → la fila de tarjetas de cifras."""
    return kpis({"kpis": [dict({"nota": "", "tono": "", "spark": []}, **k) for k in lista if k]})


def titulo(texto: str, sub: str = "") -> str:
    return f'<div class="pl-h"><b>{G.e(texto)}</b>' + (f"<span>{G.e(sub)}</span>" if sub else "") + "</div>"


def tarjeta(titulo_: str, cuerpo: str, sub: str = "", ancha: bool = False, toda: bool = False, lectura=None) -> str:
    return card(titulo_, cuerpo, sub=sub, clase="rd-toda" if toda else ("rd-ancha" if ancha else ""), lectura=lectura)


def grilla(tarjetas: list) -> None:
    fila(tarjetas)


def acciones(lista: list[dict]) -> str:
    """[{titulo, texto, tono?, monto?}] → lista numerada (el cuerpo de una tarjeta «Qué hacer»)."""
    if not lista:
        return f'<div class="pl-vacio">{t("Nada urgente por hacer aquí.")}</div>'
    return '<div class="pl-hacer">' + "".join(
        f'<div class="pl-acc {G.e(a.get("tono", ""))}"><span class="n">{i + 1}</span><div><span class="tt">{G.negrita(a["titulo"])}</span>'
        f'<span class="tx">{G.negrita(a.get("texto", ""))}</span></div><span class="m">{G.e(a.get("monto", ""))}</span></div>'
        for i, a in enumerate(lista)) + "</div>"


def items(lista: list[dict], vacio: str = "Nada por aquí.") -> str:
    """[{chip, titulo, texto, tono}] → tarjetitas con etiqueta de color (hallazgos, temas, alertas)."""
    if not lista:
        return f'<div class="pl-vacio">{G.e(t("Nada por aquí.") if vacio == "Nada por aquí." else vacio)}</div>'
    return '<div class="pl-items">' + "".join(
        f'<div class="pl-item {G.e(x.get("tono", "neutro"))}"><div class="top">'
        + (f'<span class="chip">{G.e(x["chip"])}</span>' if x.get("chip") else "")
        + f'<span class="t">{G.negrita(x["titulo"])}</span></div>'
        + (f'<p>{G.negrita(x["texto"])}</p>' if x.get("texto") else "") + "</div>" for x in lista) + "</div>"


def detalle(titulo_: str = "📋 Detalle completo: tablas, ajustes y descargas", abierto: bool = False):
    """El detalle plegado al final de la vista (úsese con `with`)."""
    return st.expander(t(titulo_), expanded=abierto)
