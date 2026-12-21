"""Mensajes breves del día, con las mismas cifras del Tablero."""
from __future__ import annotations

from .gramatica import singular

import pandas as pd

from . import como_vamos as CV
from .diagnostics import _fmt, _mes


def _nombre(valor, dim, schema):
    if pd.isna(valor):
        return ""
    nombre = str(valor).strip()
    if not nombre or nombre.lower() in {"nan", "<na>", "none"} or "<" in nombre:
        return ""
    from .territorio_plan import PERSONA_RE
    if PERSONA_RE.search(str(dim)):
        partes = nombre.split()
        cargos = {"asesor", "asesora", "supervisor", "supervisora", "vendedor", "vendedora", "agente"}
        if len(partes) > 1 and partes[0].casefold() not in cargos and partes[1].isalpha():
            return partes[0].strip(".,")
    return nombre


def _tono(fila, cv):
    if pd.isna(fila.get("meta")) or not fila.get("meta"):
        return "neutro"
    cumplimiento = float(fila["cumplimiento"] or 0)
    esperado = float(cv["ritmo"]["parte"]) if cv["corte"]["parcial"] else 1.0
    ratio = cumplimiento / esperado if esperado else 0.0
    return "bien" if ratio >= 1 else "alerta" if ratio >= CV.UMBRAL_CERCA else "mal"


def _historia(fila, cv):
    variacion = fila.get("var_anterior")
    if variacion is None or pd.isna(variacion):
        return "No hay meta ni un mes anterior comparable para medir tu historia."
    mes = _mes(cv["mes_anterior"].to_timestamp())
    alcance = "al mismo día" if cv["corte"]["parcial"] else ""
    return f"Llevas {_p(abs(float(variacion)))} {'más' if variacion >= 0 else 'menos'} que " \
        f"{mes}{' ' + alcance if alcance else ''}."


def _p(x) -> str:
    """Porcentaje como en el resto del panel: «54 %»."""
    return f"{float(x) * 100:.0f} %"


def _mensaje_persona(fila, cv, puesto, n, schema, dim, clientes_por_resp):
    nombre = _nombre(fila["nombre"], dim, schema)
    if not nombre:
        return None
    tono = _tono(fila, cv)
    from .territorio_plan import PERSONA_RE
    persona = bool(PERSONA_RE.search(str(dim)))
    inicio = f"{nombre}," if persona else f"{nombre}:"
    meta = fila.get("meta")
    lineas = [inicio]
    if meta is not None and not pd.isna(meta) and meta > 0:
        pct = float(fila["cumplimiento"] or 0)
        if cv["corte"]["parcial"]:
            normal = float(cv["ritmo"]["parte"])
            relacion = "adelante" if tono == "bien" else "cerca" if tono == "alerta" else "atrás"
            lineas.append(f"Vas en {_p(pct)} de tu meta; lo normal a hoy es {_p(normal)}: vas {relacion}.")
            proy = fila.get("cumplimiento_proyectado")
            if tono == "bien" and proy is not None and not pd.isna(proy):
                lineas.append(f"A este ritmo cierras en ≈ {_fmt(fila['proyeccion'])} ({_p(proy)} de tu meta).")
            if tono in ("mal", "alerta"):
                falta = max(float(meta) - float(fila["real"]), 0.0)
                dias = int(cv["ritmo"].get("dias_restantes",
                                          cv["corte"]["dias_mes"] - cv["corte"]["dia"]))
                if dias:
                    por_dia = fila.get("por_dia")
                    por_dia = float(por_dia) if por_dia is not None and not pd.isna(por_dia) else falta / dias
                    lineas.append(f"Te faltan {_fmt(falta)}: {_fmt(por_dia)} por día en los "
                                  f"{dias} días que quedan.")
                    # Lo concreto: cuánto vende hoy por día frente a lo que necesita (contra SU ritmo).
                    ritmo = fila.get("ritmo_dia")
                    if ritmo is not None and not pd.isna(ritmo) and float(ritmo) > 0:
                        veces = por_dia / float(ritmo)
                        lineas.append(f"Hasta hoy llevas {_fmt(ritmo)} por día: necesitas "
                                      + (f"{veces:.1f} veces ese ritmo." if veces >= 1.05 else "mantenerlo."))
                    elif tono == "mal":
                        lineas.append("Aún no hay ventas tuyas este mes: arranca hoy con tus clientes de mayor valor.")
        else:
            lineas.append(f"Cerraste {_mes(cv['corte']['mes'].to_timestamp())} en {_p(pct)} de tu meta.")
        # El puesto motiva a quien va bien o cerca; a quien va atrás le sirve más el «cuánto por día».
        if puesto is not None and tono != "mal":
            lineas.append(f"Vas {puesto}.º de {n} en el grupo.")
    else:
        lineas.append(_historia(fila, cv))
    dormidos = clientes_por_resp.get(str(fila["nombre"]), [])
    if dormidos:
        detalles = [f"{x['cliente']} ({x['que_decirle']})" if x.get("que_decirle") else x["cliente"]
                    for x in dormidos[:3]]
        lineas.append("Tus clientes por llamar: " + ", ".join(detalles) + ".")
    return {"nombre": str(fila["nombre"]), "tono": tono, "cumplimiento":
            None if meta is None or pd.isna(meta) else float(fila["cumplimiento"]),
            "texto": "\n".join(lineas), "_orden": (float(fila["cumplimiento"])
                if meta is not None and not pd.isna(meta) else float(fila.get("var_anterior") or 0))}


def mensajes_del_dia(df, schema, metas=None, metrica=None, dim=None, dashboard=None, _resumen=None,
                     _analisis_clientes=None, _cliente_compartido=False) -> dict | None:
    """Redacta un mensaje por integrante y otro para el grupo, sin tocar Streamlit."""
    if df is None or df.empty:
        return None
    from .explorador import columna_fecha
    from .resumen_dia import metrica_principal, resumen_del_dia, _jugadas
    from .sin_cruce import sin_actor

    df = sin_actor(df)
    fecha = columna_fecha(df, schema)
    if not fecha:
        return None
    metrica = metrica or metrica_principal(df, schema, dashboard)
    dim = dim if dim in df.columns else CV.dimension_sugerida(df, schema, metas)
    cv = CV.como_vamos(df, fecha, metrica, metas, dim)
    if cv is None or cv.get("por_dim") is None or not len(cv["por_dim"]):
        return None
    por_dim = cv["por_dim"].copy()
    por_dim = por_dim[por_dim["nombre"].astype(str).ne("(sin cruce)")]
    por_dim = por_dim[~por_dim["nombre"].astype(str).str.lower().isin(["nan", "<na>", "none", ""])]
    resumen_clientes = {}
    try:
        from .clientes import analisis_clientes, columna_cliente, columna_responsable
        cliente = columna_cliente(df, schema)
        if cliente:
            responsable = columna_responsable(df, schema, cliente)
            analisis = (_analisis_clientes if _cliente_compartido else
                        analisis_clientes(df, schema, metrica, cliente, responsable))
            if analisis:
                for llamada in analisis["llamar"]:
                    resumen_clientes.setdefault(str(llamada.get("responsable") or ""), []).append(llamada)
    except (KeyError, TypeError, ValueError):
        resumen_clientes = {}
    ranking = por_dim[por_dim["meta"].notna() & por_dim["meta"].gt(0)]
    ranking = ranking.sort_values("cumplimiento", ascending=False, na_position="last")
    posiciones = {str(f["nombre"]): i for i, (_, f) in enumerate(ranking.iterrows(), 1)}
    personas = [_mensaje_persona(f, cv, posiciones.get(str(f["nombre"])), len(ranking), schema,
                                 dim, resumen_clientes) for _, f in por_dim.iterrows()]
    personas = [p for p in personas if p]
    personas.sort(key=lambda p: (0 if p["tono"] == "mal" else 1 if p["tono"] == "alerta" else 2,
                                 p["_orden"]))
    n = len(ranking)
    al_dia = sum(p["tono"] == "bien" for p in personas)
    cerca = sum(p["tono"] == "alerta" for p in personas)
    atras = sum(p["tono"] == "mal" for p in personas)
    titulo = (_resumen if _resumen is not None else
              resumen_del_dia(df, schema, dashboard, metas, metrica, dim, _cv=cv))
    jugadas = _jugadas(dashboard)[:2]
    mejores = ranking.head(3)
    peores = ranking.tail(3).sort_values("cumplimiento", na_position="first")
    lineas = [titulo["titular"] if titulo else "Así va el grupo hoy.",
              f"Al día: {al_dia} de {n}; cerca: {cerca}; atrás: {atras}."]
    # Va para todo el equipo: se reconoce a los que van adelante con nombre; a los atrasados no se los
    # expone en público (cada uno recibe su mensaje con lo que le falta por día).
    if n:
        lineas.append("Van adelante: " + ", ".join(
            f"{_nombre(f['nombre'], dim, schema)} ({_p(float(f['cumplimiento']))})"
            for _, f in mejores.iterrows() if float(f["cumplimiento"] or 0) >= float(cv["ritmo"]["parte"])) + "."
            if any(float(f["cumplimiento"] or 0) >= float(cv["ritmo"]["parte"]) for _, f in mejores.iterrows())
            else "Nadie va adelante todavía: es el momento de apretar.")
        if atras:
            lineas.append(f"{atras} necesita{'n' if atras != 1 else ''} un empujón esta semana; "
                          "a cada uno le llega su cifra por día.")
    for j in jugadas:
        titulo_j = j.get("titulo") or j.get("accion")
        if titulo_j:
            lineas.append(f"Jugada: {titulo_j}" + (f" (vale {j['monto']} al mes)" if j.get("monto") else "") + ".")
    c = cv["corte"]
    return {"dim": dim, "corte_texto": c["texto"], "parcial": c["parcial"],
            "grupo": {"titulo": "Mensaje para el grupo", "texto": "\n".join(lineas[:8])},
            "personas": [{k: v for k, v in p.items() if k != "_orden"} for p in personas],
            "resumen": {"al_dia": al_dia, "cerca": cerca, "atras": atras, "n": n}}


def lectura_mensajes(m) -> dict:
    """Texto para la conclusión y cifras de la plantilla de lectura."""
    if not m:
        return {"estado": "neutro", "titular": "No hay mensajes para este corte", "texto": "",
                "cifras": []}
    r = m["resumen"]
    from .inicio import tono_equipo
    filas = [{"tono": p["tono"]} for p in m["personas"] if p["cumplimiento"] is not None]
    estado = tono_equipo(filas)[0] if filas else "neutro"
    titular = f"{len(m['personas'])} mensajes listos: {r['al_dia']} van al día y " \
        f"{r['cerca'] + r['atras']} necesitan un empujón."
    return {"estado": estado, "titular": titular,
            "texto": f"Corte: {m['corte_texto']}. Grupo completo por {singular(m['dim'])}.",
            "cifras": [{"etiqueta": "Al día", "valor": str(r["al_dia"]), "tono": "bien"},
                       {"etiqueta": "Cerca", "valor": str(r["cerca"]), "tono": "alerta"},
                       {"etiqueta": "Atrás", "valor": str(r["atras"]), "tono": "mal"}]}
