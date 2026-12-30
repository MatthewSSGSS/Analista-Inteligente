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

from .gramatica import singular

from typing import Optional

from core.diagnostics import _fmt, miles
from .idioma import pct as porcentaje, t as traducir, tn

# Destinos de cada punto (la vista que lo muestra completo). La app los
# traduce a etiquetas reales y descarta los que no existan en ese archivo.
TABLERO, EQUIPO, PORQUE, CIERRE, JUGADAS = "tablero", "equipo", "porque", "cierre", "jugadas"


def _pct(v) -> str:
    return "—" if v is None else porcentaje(v * 100, 0)


def _monto_jugadas(dashboard: Optional[dict]) -> Optional[float]:
    ops = ((dashboard or {}).get("gerencia") or {}).get("oportunidades") or []
    total = sum(float(o.get("monto") or 0) for o in ops[:4])
    return total if total > 0 else None


def _grafico_cierre(t: dict, b: dict) -> Optional[dict]:
    """Punto 4: el medidor dice dónde cerraríamos frente a la meta; la curva, cómo llegamos ahí."""
    cumpl = t.get("cumplimiento_proyectado")
    if cumpl is None and t.get("meta") and t.get("proyeccion") is not None:
        cumpl = t["proyeccion"] / t["meta"]
    if cumpl is not None:
        return {"tipo": "cierre", "curva": b.get("curva"), "valor": cumpl, "texto": f"≈ {_pct(cumpl)}",
                "sub": traducir("de la meta al cierre")}
    return {"tipo": "curva", "curva": b["curva"]} if b.get("curva") else None


def lo_que_tienes_que_saber(d: Optional[dict], dashboard: Optional[dict] = None) -> list[dict]:
    """Hasta cinco puntos: {"clave", "titulo", "texto", "grafico", "destino", "tono"}.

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
        texto = traducir("Llevamos **{real}** de una meta de {meta}: el **{cumplimiento}**.",
                    real=_fmt(t['real']),
                    meta=_fmt(t['meta']),
                    cumplimiento=_pct(t['cumplimiento']))
        if c["parcial"] and progreso and progreso.get("esperado") is not None:
            texto += traducir(" A esta altura del mes lo normal es {esperado}.",
                         esperado=_pct(progreso['esperado']))
    else:
        texto = (d["frases"] or [""])[0]
    puntos.append({"clave": TABLERO, "titulo": d["titular"], "texto": texto,
                   "grafico": progreso, "destino": TABLERO})

    # 2. Quién (el desglose cubre el grupo completo)
    pdim = b.get("por_dim")
    if pdim and pdim.get("lectura"):
        lect = pdim["lectura"]
        if pdim["con_meta"]:
            titulo = traducir("{entidad}: {lectura}",
                         entidad=singular(pdim['dim']).capitalize(),
                         lectura=lect[0])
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
        sube = next(iter(mov["suben"]), None)
        baja = next(iter(mov["bajan"]), None)
        if sube and baja:
            titulo = traducir(
                "Lo que más empuja **{sube}** ({alza}) y lo que más frena **{baja}** ({caida}).",
                sube=sube["nombre"], alza=sube["delta"], baja=baja["nombre"], caida=baja["delta"],
            )
        elif sube:
            titulo = traducir("Lo que más empuja **{nombre}** ({delta}).",
                             nombre=sube["nombre"], delta=sube["delta"])
        else:
            titulo = traducir("Lo que más frena **{nombre}** ({delta}).",
                             nombre=baja["nombre"], delta=baja["delta"])
        texto = traducir("Frente a {mes} {corte}, por {dimension}.",
                    mes=mov['contra'],
                    corte=mov['como'],
                    dimension=singular(mov['dim']))
        puntos.append({"clave": PORQUE, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "movimientos", "suben": mov["suben"][:3], "bajan": mov["bajan"][:3]},
                       "destino": PORQUE})

    # 4. Cómo cerramos
    if c["parcial"] and t.get("proyeccion"):
        if t.get("meta"):
            cumpl = t["proyeccion"] / t["meta"] if t["meta"] else None
            titulo = traducir("Si seguimos así, el mes cierra en **{cierre}**: {cumplimiento} de la meta.",
                         cierre=_fmt(t['proyeccion']),
                         cumplimiento=_pct(cumpl))
            if t.get("falta") and t["falta"] > 0 and t.get("por_dia"):
                texto = (traducir("Faltan {falta} para la meta de {meta}: {diario} por día en los {dias} días que "
                            "quedan.",
                            falta=_fmt(t['falta']),
                            meta=_fmt(t['meta']),
                            diario=_fmt(t['por_dia']),
                            dias=c['restantes']))
            else:
                texto = traducir("La meta de {meta} ya está cubierta; lo que venga suma por encima.",
                            meta=_fmt(t['meta']))
        else:
            titulo = traducir("Si seguimos así, el mes cierra en **{cierre}**.", cierre=_fmt(t['proyeccion']))
            texto = tn(c["restantes"], "Quedan {n} días. Llevamos {real}.",
                       "Quedan {n} días. Llevamos {real}.", real=_fmt(t["real"]))
        puntos.append({"clave": CIERRE, "titulo": titulo, "texto": texto,
                       "grafico": _grafico_cierre(t, b),
                       "destino": CIERRE})
    elif not c["parcial"]:
        if t.get("meta"):
            titulo = traducir("{mes} cerró en **{real}**: {cumplimiento} de la meta.",
                         mes=c['mes'].capitalize(),
                         real=_fmt(t['real']),
                         cumplimiento=_pct(t.get('cumplimiento')))
        else:
            titulo = traducir("{mes} cerró en **{real}**.", mes=c['mes'].capitalize(), real=_fmt(t['real']))
        tend = b.get("tendencia")
        puntos.append({"clave": CIERRE, "titulo": titulo, "texto": " ".join((tend or {}).get("lectura", [])[:1]),
                       "grafico": {"tipo": "meses", "meses": tend["meses"]} if tend else None, "destino": CIERRE})

    # 5. Qué hacer
    if d.get("jugadas"):
        monto = _monto_jugadas(dashboard)
        n = len(d["jugadas"])
        if monto:
            titulo = tn(n, "Qué hacer: {n} jugada que valen **{monto} al mes**.",
                        "Qué hacer: {n} jugadas que valen **{monto} al mes**.", monto=_fmt(monto))
        else:
            titulo = tn(n, "Qué hacer: {n} jugada para empezar hoy.",
                        "Qué hacer: {n} jugadas para empezar hoy.")
        primera = d["jugadas"][0]
        texto = traducir("La primera: {jugada}.", jugada=primera['titulo'])
        puntos.append({"clave": JUGADAS, "titulo": titulo, "texto": texto,
                       "grafico": {"tipo": "jugadas", "jugadas": d["jugadas"]}, "destino": JUGADAS})
    for p in puntos:
        p["tono"] = tono_de_punto(p, d)
    return puntos[:5]


# ── El semáforo: que el color diga cómo vamos ─────────────────────────────
# verde = bien, amarillo = en riesgo, rojo = mal; gris (neutro) cuando no hay contra qué medir.
UMBRAL_RIESGO = 0.9          # 90 % de lo que toca: el mismo «cerca» de core/como_vamos
PALABRA = {"bien": "Bien", "alerta": "En riesgo", "mal": "Mal", "neutro": ""}


def tono_cumplimiento(x: Optional[float]) -> str:
    """Cumplimiento (real / lo que toca) → bien (≥ 100 %), alerta (≥ 90 %), mal; neutro sin dato."""
    if x is None:
        return "neutro"
    return "bien" if x >= 1 else "alerta" if x >= UMBRAL_RIESGO else "mal"


def _tono_variacion(v: Optional[float], umbral: float = 0.02) -> str:
    if v is None:
        return "neutro"
    return "bien" if v >= umbral else "mal" if v <= -umbral else "neutro"


def _signo(v: float) -> str:
    return ("+" if v >= 0 else "−") + porcentaje(abs(v) * 100, 0)


def tono_equipo(filas: list) -> tuple[str, int, int]:
    """Del desglose con semáforo: (tono del grupo, cuántos al día, cuántos con meta).
    Todos al día → bien; más de un tercio atrasados → mal; si no, en riesgo."""
    con = [f for f in filas or [] if f.get("tono") in ("bien", "alerta", "mal")]
    if not con:
        return "neutro", 0, 0
    al_dia = sum(f["tono"] == "bien" for f in con)
    malos = sum(f["tono"] == "mal" for f in con)
    if al_dia == len(con):
        return "bien", al_dia, len(con)
    return ("mal" if malos / len(con) > 1 / 3 else "alerta"), al_dia, len(con)


def tono_de_punto(p: dict, d: dict) -> str:
    t, c = d["total"], d["corte"]
    clave = p["clave"]
    if clave == TABLERO:
        return d.get("estado") or "neutro"
    if clave == EQUIPO:
        return tono_equipo(((d["bloques"].get("por_dim") or {}).get("filas")))[0]
    if clave == PORQUE:
        return _tono_variacion(t.get("var_anterior"))
    if clave == CIERRE and t.get("meta"):
        base = t.get("proyeccion") if c["parcial"] else t.get("real")
        return tono_cumplimiento(base / t["meta"] if base is not None and t["meta"] else None)
    return "neutro"


def semaforo_secciones(d: Optional[dict], df=None, compromisos=None, *, schema=None) -> dict:
    """{id de sección → {"tono", "palabra", "texto"}}: una línea por sección con su color.

    hoy = el mes contra lo normal hoy; equipo = cuántos van al día (todo el grupo);
    porque = el cambio frente al mes pasado a la misma altura; hacer = cómo cierra el mes;
    seguir = compromisos pendientes y mensajes listos; datos = qué tan completo viene el archivo."""
    salida = {}

    def poner(sid, tono, texto):
        salida[sid] = {"tono": tono, "palabra": PALABRA.get(tono, ""), "texto": texto}

    if d:
        t, c, b = d["total"], d["corte"], d["bloques"]
        esperado = (d.get("anillo") or {}).get("esperado")
        if t.get("meta") and t.get("cumplimiento") is not None:
            texto = traducir("{cumplimiento} de la meta", cumplimiento=_pct(t['cumplimiento']))
            texto += (
                traducir(" · lo normal hoy {esperado}", esperado=_pct(esperado))
                if c["parcial"] and esperado is not None
                else traducir(" · mes cerrado")
            )
        elif t.get("var_anterior") is not None:
            texto = traducir("{variacion} vs el mes pasado a esta altura", variacion=_signo(t['var_anterior']))
        else:
            texto = traducir("Llevamos {real}", real=_fmt(t['real']))
        poner("hoy", d.get("estado") or "neutro", texto)  # idioma: no

        pdim = b.get("por_dim") or {}
        tono, al_dia, n = tono_equipo(pdim.get("filas"))
        if n:
            poner(
                "equipo",
                tono,
                traducir("{al_dia} de {total} al día", al_dia=al_dia, total=n)
                + (traducir(" por {dimension}", dimension=singular(pdim["dim"])) if pdim.get("dim") else ""),
            )
        else:
            poner("equipo", "neutro", traducir("Sin meta: se comparan contra el grupo"))

        mov = b.get("movimientos") or {}
        v = t.get("var_anterior")
        if v is not None:
            texto = traducir("{variacion} vs {mes}",
                        variacion=_signo(v),
                        mes=mov.get("contra") or traducir("el mes pasado"))
            if v < 0 and mov.get("bajan"):
                texto += traducir(" · frena {nombre}", nombre=mov['bajan'][0]['nombre'])
            elif v >= 0 and mov.get("suben"):
                texto += traducir(" · empuja {nombre}", nombre=mov['suben'][0]['nombre'])
            poner("porque", _tono_variacion(v), texto)
        else:
            poner("porque", "neutro", traducir("Sin un mes anterior para comparar"))

        if t.get("meta") and t.get("proyeccion") and c["parcial"]:
            x = t["proyeccion"] / t["meta"]
            poner("hacer", tono_cumplimiento(x), traducir("Si seguimos así, cerramos en {cumplimiento} de la meta",
                            cumplimiento=_pct(x)))
        elif t.get("meta") and t.get("cumplimiento") is not None:
            poner("hacer", tono_cumplimiento(t["cumplimiento"]), traducir("Cerramos en {cumplimiento} de la meta",
                            cumplimiento=_pct(t['cumplimiento'])))
        elif d.get("jugadas"):
            poner("hacer", "neutro", traducir("{n} jugadas para empezar", n=len(d["jugadas"])))

        compromisos = compromisos or []
        if compromisos:
            from core.compromisos import evaluar
            evaluados = [evaluar(c, df, schema or {}) for c in compromisos] if df is not None else []
            vencidos = sum(e.get("estado") == "vencido" for e in evaluados)
            en_curso = sum(e.get("estado") in ("en_curso", "sin_datos") for e in evaluados)
            if vencidos:
                poner("seguir", "mal", traducir("{cantidad} compromisos vencieron sin resultado",
                            cantidad=vencidos))
            elif en_curso:
                poner("seguir", "alerta", traducir("{cantidad} en curso", cantidad=en_curso))
            else:
                n_mensajes = len(b.get("por_dim", {}).get("filas") or [])
                poner("seguir", "neutro", traducir("Sin pendientes · {cantidad} mensajes listos",
                            cantidad=n_mensajes))
        else:
            n_mensajes = len(b.get("por_dim", {}).get("filas") or [])
            poner("seguir", "neutro", traducir("Mensajes listos para {cantidad}", cantidad=n_mensajes))
    else:
        poner("seguir", "neutro", traducir("Sin datos para evaluar"))

    if df is not None and len(df) and len(df.columns):
        llenas = 1 - float(df.isna().to_numpy().mean())
        tono = "bien" if llenas >= 0.95 else "alerta" if llenas >= 0.85 else "mal"
        poner("datos", tono, traducir("{parte} de las celdas con dato · {registros} registros",  # idioma: no
                            parte=porcentaje(llenas * 100, 0),
                            registros=miles(len(df))))
    return salida
