"""«🏠 Inicio»: lo que un gerente tiene que saber hoy, en cinco puntos.

La portada del panel no repite el tablero: cuenta el día como lo contaría un
analista en una reunión, en orden y con un número cada punto (diseño 7,
«editorial»), y cada punto lleva a la vista donde se ve completo:

1. **Cómo vamos** — el titular del día (adelante / atrás de lo normal).
2. **Quién** — cuántos van al día y quiénes están atrasados (grupo completo).
3. **Por qué** — lo que más empuja y lo que más frena frente al mes pasado.
4. **Cómo cerramos** — la proyección contra la meta y lo que falta por día.
5. **Qué hacer** — las jugadas que más valen, en plata.

Todo sale de `core/resumen_dia.resumen_del_dia` (las mismas cifras del
tablero); aquí solo se ordena y se redacta. Textos planos con `**negrita**`:
la vista escapa todo. Sin Streamlit.
"""
from __future__ import annotations

from typing import Optional

from core.diagnostics import _fmt

# Destinos de cada punto (la vista que lo muestra completo). La app los
# traduce a etiquetas reales y descarta los que no existan en ese archivo.
TABLERO, EQUIPO, PORQUE, CIERRE, JUGADAS = "tablero", "equipo", "porque", "cierre", "jugadas"


def _pct(v) -> str:
    return "—" if v is None else f"{v * 100:.0f} %"


def _monto_jugadas(dashboard: Optional[dict]) -> Optional[float]:
    ops = ((dashboard or {}).get("gerencia") or {}).get("oportunidades") or []
    total = sum(float(o.get("monto") or 0) for o in ops[:4])
    return total if total > 0 else None


def lo_que_tienes_que_saber(d: Optional[dict], dashboard: Optional[dict] = None) -> list[dict]:
    """Hasta cinco puntos: {"clave", "titulo", "texto", "grafico", "destino"}.

    `grafico` es un dict con "tipo" (progreso | barras | movimientos | curva |
    jugadas) y los datos que necesita; None si el punto no lleva gráfico."""
    if not d:
        return []
    puntos: list[dict] = []
    t, c, b = d["total"], d["corte"], d["bloques"]

    # 1. Cómo vamos
    progreso = None
    if d.get("anillo"):
        a = d["anillo"]
        progreso = {"tipo": "progreso", "valor": a["valor"], "esperado": a.get("esperado"), "texto": a["texto"],
                    "sub": a["sub"]}
    # Una frase corta y en cifras; la explicación de cómo se calcula «lo normal» vive en el tablero.
    if t.get("meta") and t.get("cumplimiento") is not None:
        texto = f"Llevamos **{_fmt(t['real'])}** de una meta de {_fmt(t['meta'])}: el **{_pct(t['cumplimiento'])}**."
        if c["parcial"] and progreso and progreso.get("esperado") is not None:
            texto += f" A esta altura del mes lo normal es {_pct(progreso['esperado'])}."
    else:
        texto = (d["frases"] or [""])[0]
    puntos.append({"clave": TABLERO, "titulo": d["titular"], "texto": texto,
                   "grafico": progreso, "destino": TABLERO})

    # 2. Quién (el desglose cubre el grupo completo)
    pdim = b.get("por_dim")
    if pdim and pdim.get("lectura"):
        lect = pdim["lectura"]
        if pdim["con_meta"]:
            titulo = f"{pdim['dim']}: {lect[0]}"
            texto = " ".join(lect[1:3])
        else:
            titulo = lect[0]
            texto = " ".join(lect[1:2])
        puntos.append({"clave": EQUIPO, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "barras", "filas": pdim["filas"][:6], "marca": pdim.get("marca")},
                       "destino": EQUIPO})

    # 3. Por qué: lo que empuja y lo que frena
    mov = b.get("movimientos")
    if mov and (mov["suben"] or mov["bajan"]):
        partes = []
        if mov["suben"]:
            partes.append(f"empuja **{mov['suben'][0]['nombre']}** ({mov['suben'][0]['delta']})")
        if mov["bajan"]:
            partes.append(f"frena **{mov['bajan'][0]['nombre']}** ({mov['bajan'][0]['delta']})")
        titulo = "Lo que más " + " y lo que más ".join(partes) + "."
        texto = f"Frente a {mov['contra']} {mov['como']}, por {mov['dim']}."
        puntos.append({"clave": PORQUE, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "movimientos", "suben": mov["suben"], "bajan": mov["bajan"]},
                       "destino": PORQUE})

    # 4. Cómo cerramos
    if c["parcial"] and t.get("proyeccion"):
        if t.get("meta"):
            cumpl = t["proyeccion"] / t["meta"] if t["meta"] else None
            titulo = f"Si seguimos así, el mes cierra en **{_fmt(t['proyeccion'])}**: {_pct(cumpl)} de la meta."
            if t.get("falta") and t["falta"] > 0 and t.get("por_dia"):
                texto = (f"Faltan {_fmt(t['falta'])} para la meta de {_fmt(t['meta'])}: "
                         f"{_fmt(t['por_dia'])} por día en los {c['restantes']} días que quedan.")
            else:
                texto = f"La meta de {_fmt(t['meta'])} ya está cubierta; lo que venga suma por encima."
        else:
            titulo = f"Si seguimos así, el mes cierra en **{_fmt(t['proyeccion'])}**."
            texto = f"Quedan {c['restantes']} días. Llevamos {_fmt(t['real'])}."
        puntos.append({"clave": CIERRE, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "curva", "curva": b["curva"]} if b.get("curva") else None,
                       "destino": CIERRE})
    elif not c["parcial"]:
        if t.get("meta"):
            titulo = f"{c['mes'].capitalize()} cerró en **{_fmt(t['real'])}**: {_pct(t.get('cumplimiento'))} de la meta."
        else:
            titulo = f"{c['mes'].capitalize()} cerró en **{_fmt(t['real'])}**."
        tend = b.get("tendencia")
        puntos.append({"clave": CIERRE, "titulo": titulo, "texto": " ".join((tend or {}).get("lectura", [])[:1]),
                       "grafico": {"tipo": "meses", "meses": tend["meses"]} if tend else None, "destino": CIERRE})

    # 5. Qué hacer
    if d.get("jugadas"):
        monto = _monto_jugadas(dashboard)
        n = len(d["jugadas"])
        titulo = (f"Qué hacer: {n} jugada{'s' if n != 1 else ''} que valen **{_fmt(monto)} al mes**." if monto
                  else f"Qué hacer: {n} jugada{'s' if n != 1 else ''} para empezar hoy.")
        primera = d["jugadas"][0]
        texto = f"La primera: {primera['titulo']}."
        puntos.append({"clave": JUGADAS, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "jugadas", "jugadas": d["jugadas"]}, "destino": JUGADAS})
    return puntos[:5]
