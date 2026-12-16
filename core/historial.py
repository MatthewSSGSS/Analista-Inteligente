"""Memoria del análisis: lo que se encontró cada mes, para decir qué cambió.

El análisis a fondo (core/profundo) dice cómo está el negocio HOY. Lo que el área de analítica
hacía a mano cada mes era lo otro: comparar con el informe anterior. ¿Qué es nuevo? ¿Qué se
resolvió? ¿Qué sigue igual y desde cuándo? ¿Al que estaba bajo la meta le sirvió el plan?

Una «foto» es el resumen de un análisis (mes, indicadores, hallazgos y cómo iba cada segmento).
Las fotos salen de dos lugares, y se juntan:

1. **De los propios datos**: si el archivo trae los meses anteriores (lo normal en una base que
   se va acumulando), se vuelve a correr el análisis cortando los datos en cada mes anterior.
   No hay que guardar nada.
2. **De la memoria guardada**: si el archivo de este mes solo trae este mes, la comparación sale
   de la foto que se guardó el mes pasado (en la base de datos del equipo si está configurada, o
   en el archivo «memoria_analista.json» que se descarga y se vuelve a subir). Si para un mes hay
   las dos, manda la guardada: es lo que se le dijo al comité ese mes, aunque después se hayan
   corregido datos.

La memoria también guarda las reglas de «🔔 Mis alertas» (core/mis_alertas.py): un solo archivo.
Sin Streamlit: la UI decide dónde se guarda.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

import pandas as pd

VERSION = 1
MAX_SEGMENTOS = 400          # por dimensión, en cada foto (lo demás no cabe en una memoria liviana)
MAX_FOTOS = 36               # tres años de meses por métrica y hoja
PROBLEMAS = {"dejo", "depende", "cae", "meta", "negativa", "calidad"}
BUENAS = {"sube"}

_NOMBRE_TIPO = {"calidad": "calidad del dato", "dejo": "dejó de registrar", "depende": "depende de uno",
                "cae": "cae más que el grupo", "meta": "bajo la meta", "negativa": "indicador malo alto",
                "palanca": "volumen vs. precio", "sube": "crece más que el grupo", "concentracion": "concentración"}


# ── Fotos ─────────────────────────────────────────────────────────────────
def clave_hallazgo(h: dict) -> str:
    """Lo que identifica a un hallazgo de un mes a otro: qué pasa, en qué dimensión y a quién.
    El texto cambia cada mes (las cifras), la clave no."""
    clave = f"{h.get('tipo')}|{h.get('dimension') or ''}|{h.get('segmento') or ''}"
    if h.get("tipo") == "negativa":
        clave += "|" + str(h.get("titulo", "")).rsplit("exceso de", 1)[-1].strip()
    return clave


def _num(v) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if pd.notna(f) and abs(f) != float("inf") else None


def foto(r: dict, archivo: str = "", hoja: str = "", origen: str = "datos") -> Optional[dict]:
    """El resumen guardable de un análisis a fondo. None si el análisis no tiene meses que comparar."""
    ctx = (r or {}).get("contexto")
    if not ctx or ctx.get("mes_b") is None:
        return None
    indicadores = [{"metrica": t["metrica"], "columna": t.get("columna"), "mes": _num(t.get("mes")),
                    "vs_mes_anterior": _num(t.get("vs_mes_anterior")), "vs_anio_pasado": _num(t.get("vs_anio_pasado")),
                    "cumplimiento_mes": _num(t.get("cumplimiento_mes")), "peor_si_sube": bool(t.get("peor_si_sube"))}
                   for t in r.get("tablero") or []]
    hallazgos = [{"clave": clave_hallazgo(h), "tipo": h["tipo"], "titulo": h["titulo"], "severidad": h["severidad"],
                  "impacto": _num(h.get("impacto")) or 0.0, "dimension": h.get("dimension"),
                  "segmento": h.get("segmento"), "accion": h.get("accion") or ""}
                 for h in r.get("hallazgos") or []]
    segmentos = {}
    for info in r.get("dimensiones") or []:
        tabla = info.get("tabla")
        if tabla is None or not len(tabla):
            continue
        filas = {}
        for reg in tabla.head(MAX_SEGMENTOS).to_dict("records"):
            filas[str(reg["segmento"])] = {"mes": _num(reg.get("mes")), "cumplimiento": _num(reg.get("cumplimiento_mes")),
                                           "posicion": int(reg["posicion"]) if reg.get("posicion") is not None else None}
        segmentos[str(info["dimension"])] = {"etiqueta": info["etiqueta"], "n": int(info["n"]), "valores": filas}
    return {"version": VERSION, "mes": str(ctx["mes_b"]), "metrica": str(r.get("metrica")), "archivo": archivo,
            "hoja": hoja, "origen": origen, "generado": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "indicadores": indicadores, "hallazgos": hallazgos, "segmentos": segmentos}


def fotos_desde_datos(df: pd.DataFrame, schema: dict, r_actual: dict, meses_atras: int = 2,
                      archivo: str = "", hoja: str = "", analizar=None) -> list[dict]:
    """La foto de este mes y la de los `meses_atras` anteriores, rehaciendo el análisis con los datos
    cortados en cada mes. Solo si el archivo trae esos meses; nunca inventa un mes."""
    if analizar is None:
        from .profundo import analisis_profundo
        analizar = lambda parte, esquema, metrica, corte: analisis_profundo(parte, esquema, metrica=metrica)
    actual = foto(r_actual, archivo, hoja)
    if actual is None:
        return []
    fotos = [actual]
    col = (r_actual.get("contexto") or {}).get("columna")
    if not col or col not in df.columns:
        return fotos
    meses = pd.to_datetime(df[col], errors="coerce").dt.to_period("M")
    mes_b = pd.Period(actual["mes"], "M")
    for k in range(1, meses_atras + 1):
        corte = mes_b - k
        parte = df[meses <= corte]
        if parte.empty or meses[meses <= corte].nunique() < 2:
            break
        try:
            r = analizar(parte, schema, r_actual.get("metrica"), corte)
        except Exception:
            break
        f = foto(r, archivo, hoja)
        if f is None or f["mes"] != str(corte):
            break
        fotos.append(f)
    return fotos


# ── Memoria (lo que se guarda entre meses) ────────────────────────────────
def memoria_vacia() -> dict:
    return {"app": "Analista Inteligente", "tipo": "memoria", "version": VERSION,
            "fotos": [], "alertas": [], "compromisos": []}


def leer_memoria(contenido: bytes | str | dict | None) -> dict:
    """Memoria desde el archivo .json (o lo que guardó la base). Lo que no se entiende se ignora."""
    if not contenido:
        return memoria_vacia()
    try:
        datos = contenido if isinstance(contenido, dict) else json.loads(
            contenido.decode("utf-8-sig") if isinstance(contenido, bytes) else contenido)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("El archivo no es una memoria del Analista (se espera el .json que descarga la app).")
    if not isinstance(datos, dict) or datos.get("tipo") != "memoria":
        raise ValueError("El archivo no es una memoria del Analista (se espera el .json que descarga la app).")
    mem = memoria_vacia()
    mem["fotos"] = [f for f in datos.get("fotos") or [] if isinstance(f, dict) and f.get("mes") and f.get("metrica")]
    mem["alertas"] = [a for a in datos.get("alertas") or [] if isinstance(a, dict) and a.get("id")]
    mem["compromisos"] = [c for c in datos.get("compromisos") or []
                          if isinstance(c, dict) and c.get("id")]
    return mem


def exportar_memoria(mem: dict) -> bytes:
    return json.dumps(mem, ensure_ascii=False, indent=1, default=str).encode("utf-8")


def _misma_serie(a: dict, b: dict) -> bool:
    return a.get("metrica") == b.get("metrica") and (a.get("hoja") or "") == (b.get("hoja") or "")


def guardar_foto(mem: dict, f: dict) -> dict:
    """Agrega (o reemplaza) la foto de ese mes, esa métrica y esa hoja. Devuelve una memoria nueva."""
    if not f:
        return mem
    nueva = dict(mem)
    otras = [x for x in mem.get("fotos") or [] if not (_misma_serie(x, f) and x["mes"] == f["mes"])]
    otras.append(dict(f, origen="guardada"))
    misma = sorted([x for x in otras if _misma_serie(x, f)], key=lambda x: x["mes"])[-MAX_FOTOS:]
    nueva["fotos"] = [x for x in otras if not _misma_serie(x, f)] + misma
    return nueva


def juntar(fotos_datos: list[dict], mem: dict) -> list[dict]:
    """Todas las fotos de la misma serie (métrica y hoja), una por mes, de la más reciente a la más
    vieja. Si un mes está guardado y también sale de los datos, manda la guardada; el mes ACTUAL
    siempre sale de los datos (es lo que se está mirando)."""
    if not fotos_datos:
        return []
    actual = fotos_datos[0]
    por_mes = {f["mes"]: f for f in fotos_datos[1:]}
    for f in mem.get("fotos") or []:
        if _misma_serie(f, actual) and f["mes"] < actual["mes"]:
            por_mes[f["mes"]] = f
    return [actual] + [por_mes[m] for m in sorted(por_mes, reverse=True)]


def otras_series(mem: dict, actual: Optional[dict]) -> list[str]:
    """Qué hay en la memoria que NO es de esta métrica y hoja (para explicar por qué no se usa)."""
    if not actual:
        return []
    return sorted({f"{f.get('metrica')} · hoja «{f.get('hoja') or '—'}»" for f in mem.get("fotos") or []
                   if not _misma_serie(f, actual)})


# ── Comparación ───────────────────────────────────────────────────────────
def _como_salio(h: dict, ahora: Optional[dict]) -> tuple[str, str]:
    """Un problema que ya no aparece no siempre está resuelto: el detector exige que algo se SALGA de
    lo normal, y quien pasó de 62 % a 71 % ya no se sale tanto pero sigue lejos de la meta."""
    c = (ahora or {}).get("cumplimiento")
    v = (ahora or {}).get("mes")
    if h["tipo"] == "dejo":
        if v:
            return "resuelto", "volvió a registrar"
        return "vigilar", "sigue sin registros este mes"
    if h["tipo"] in {"meta", "cae", "depende"} and c is not None:
        cifra = f"{c * 100:.0f}%"
        if c >= 1:
            return "resuelto", f"ya cumple la meta ({cifra})"
        if h["tipo"] != "depende" and c < 0.95:
            return "vigilar", f"salió de la lista, pero va al {cifra} de la meta"
        return "resuelto", f"mejoró ({cifra} de la meta)"
    return "resuelto", "ya no aparece"


def _racha(clave: str, fotos: list[dict]) -> int:
    """En cuántos meses SEGUIDOS (hasta el actual) aparece el hallazgo."""
    n = 0
    esperado = pd.Period(fotos[0]["mes"], "M")
    for f in fotos:
        if pd.Period(f["mes"], "M") != esperado:
            break
        if not any(h["clave"] == clave for h in f.get("hallazgos") or []):
            break
        n += 1
        esperado -= 1
    return n


def _segmento(f: dict, dim, seg) -> Optional[dict]:
    return ((f.get("segmentos") or {}).get(str(dim)) or {}).get("valores", {}).get(str(seg))


def comparar(fotos: list[dict]) -> Optional[dict]:
    """Qué cambió entre la foto actual (fotos[0]) y la del mes anterior a ella.

    {"actual", "anterior", "salto" (meses entre una y otra), "nuevos", "resueltos", "siguen",
     "ya_no_destacan", "indicadores", "seguimiento", "resumen"}"""
    if not fotos or len(fotos) < 2:
        return None
    actual, anterior = fotos[0], fotos[1]
    salto = (pd.Period(actual["mes"], "M") - pd.Period(anterior["mes"], "M")).n
    ant = {h["clave"]: h for h in anterior.get("hallazgos") or []}
    act = {h["clave"]: h for h in actual.get("hallazgos") or []}
    nuevos = [act[k] for k in act if k not in ant and act[k]["tipo"] != "calidad"]
    siguen = [dict(act[k], meses=_racha(k, fotos)) for k in act if k in ant and act[k]["tipo"] != "calidad"]
    resueltos, ya_no = [], []
    for k, h in ant.items():
        if k in act or h["tipo"] in {"calidad", "concentracion", "palanca"}:
            continue
        if h["tipo"] in BUENAS:
            ya_no.append(h)
            continue
        if h["tipo"] not in PROBLEMAS:
            continue
        ahora = _segmento(actual, h.get("dimension"), h.get("segmento")) if h.get("segmento") else None
        antes = _segmento(anterior, h.get("dimension"), h.get("segmento")) if h.get("segmento") else None
        estado, nota = _como_salio(h, ahora)
        resueltos.append(dict(h, ahora=ahora, antes=antes, estado=estado, nota=nota))
    # ¿Sirvió? Cómo se movió cada problema del mes pasado (siga o no en la lista), una vez por segmento.
    seguimiento, vistos = [], set()
    for k, h in ant.items():
        if h["tipo"] not in PROBLEMAS or h["tipo"] in {"calidad", "negativa"} or not h.get("segmento"):
            continue
        if (h.get("dimension"), h["segmento"]) in vistos:
            continue
        vistos.add((h.get("dimension"), h["segmento"]))
        antes = _segmento(anterior, h.get("dimension"), h.get("segmento"))
        ahora = _segmento(actual, h.get("dimension"), h.get("segmento"))
        if not antes and not ahora:
            continue
        seguimiento.append({"titulo": h["titulo"], "tipo": h["tipo"], "dimension": h.get("dimension"),
                            "segmento": h["segmento"], "sigue": k in act,
                            "mes_antes": (antes or {}).get("mes"), "mes_ahora": (ahora or {}).get("mes"),
                            "cumplimiento_antes": (antes or {}).get("cumplimiento"),
                            "cumplimiento_ahora": (ahora or {}).get("cumplimiento"),
                            "posicion_antes": (antes or {}).get("posicion"), "posicion_ahora": (ahora or {}).get("posicion")})
    ind_ant = {i["metrica"]: i for i in anterior.get("indicadores") or []}
    indicadores = [{"metrica": i["metrica"], "antes": (ind_ant.get(i["metrica"]) or {}).get("mes"), "ahora": i.get("mes"),
                    "cumplimiento_antes": (ind_ant.get(i["metrica"]) or {}).get("cumplimiento_mes"),
                    "cumplimiento_ahora": i.get("cumplimiento_mes"), "peor_si_sube": i.get("peor_si_sube")}
                   for i in actual.get("indicadores") or []]
    orden = {"alta": 0, "media": 1, "positiva": 2, "baja": 3}
    nuevos.sort(key=lambda h: (orden.get(h["severidad"], 9), -h["impacto"]))
    siguen.sort(key=lambda h: (-h["meses"], orden.get(h["severidad"], 9), -h["impacto"]))
    partes = []
    problemas_nuevos = [h for h in nuevos if h["tipo"] in PROBLEMAS]
    if problemas_nuevos:
        partes.append(f"{len(problemas_nuevos)} problema{'s' if len(problemas_nuevos) != 1 else ''} nuevo{'s' if len(problemas_nuevos) != 1 else ''}")
    resueltos.sort(key=lambda h: (h["estado"] != "resuelto", -h["impacto"]))
    ok = [h for h in resueltos if h["estado"] == "resuelto"]
    vigilar = [h for h in resueltos if h["estado"] != "resuelto"]
    if ok:
        partes.append(f"{len(ok)} resuelto{'s' if len(ok) != 1 else ''}")
    if vigilar:
        partes.append(f"{len(vigilar)} salió de la lista pero hay que vigilar{'los' if len(vigilar) != 1 else 'lo'}"
                      if len(vigilar) == 1 else f"{len(vigilar)} salieron de la lista pero hay que vigilarlos")
    problemas_siguen = [h for h in siguen if h["tipo"] in PROBLEMAS]
    if problemas_siguen:
        largos = [h for h in problemas_siguen if h["meses"] >= 3]
        partes.append(f"{len(problemas_siguen)} sigue{'n' if len(problemas_siguen) != 1 else ''} igual"
                      + (f" ({len(largos)} desde hace 3 meses o más)" if largos else ""))
    buenos = [h for h in nuevos if h["tipo"] in BUENAS]
    if buenos:
        partes.append(f"{len(buenos)} buena{'s' if len(buenos) != 1 else ''} noticia{'s' if len(buenos) != 1 else ''} nueva{'s' if len(buenos) != 1 else ''}")
    resumen = ("Frente al informe de " + mes_txt(anterior["mes"]) + ": " + (", ".join(partes) if partes
                                                                            else "nada cambió en los hallazgos") + ".")
    return {"actual": actual, "anterior": anterior, "salto": salto, "nuevos": nuevos, "resueltos": resueltos,
            "siguen": siguen, "ya_no_destacan": ya_no, "indicadores": indicadores, "seguimiento": seguimiento,
            "resumen": resumen, "meses_historial": len(fotos)}


_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre"]


def mes_txt(mes: str, corto: bool = False) -> str:
    try:
        p = pd.Period(mes, "M")
    except Exception:
        return str(mes)
    nombre = _MESES[p.month - 1]
    return f"{nombre[:3]} {p.year}" if corto else f"{nombre} de {p.year}"


def nombre_tipo(tipo: str) -> str:
    return _NOMBRE_TIPO.get(tipo, tipo)


# ── La lectura para la vista (plantilla: conclusión, cifras, temas, qué hacer) ──
def _fmt_corto(v) -> str:
    from core.diagnostics import _fmt
    return _fmt(v)


def _pct_txt(v) -> str:
    return "—" if v is None else f"{v * 100:.0f} %"


def lectura_mes_a_mes(c: dict, textos: Optional[dict] = None) -> dict:
    """Lo que «📅 Mes a mes» cuenta, en datos planos (textos con **negrita**):

    {"estado", "titular", "texto", "cifras", "nuevos", "resueltos", "siguen", "buenas",
     "sirvio", "sirvio_resumen", "indicadores", "acciones"}. `textos`: {clave → texto del
    hallazgo este mes} (el detalle de cada nuevo)."""
    textos = textos or {}
    act, ant = c["actual"], c["anterior"]
    nuevos_p = [h for h in c["nuevos"] if h["tipo"] in PROBLEMAS]
    buenos = [h for h in c["nuevos"] if h["tipo"] in BUENAS]
    ok = [h for h in c["resueltos"] if h["estado"] == "resuelto"]
    siguen = [h for h in c["siguen"] if h["tipo"] in PROBLEMAS]
    largos = [h for h in siguen if h["meses"] >= 3]
    if not nuevos_p and not largos:
        estado = "bien"
    elif len(nuevos_p) > len(ok) or len(largos) >= 2:
        estado = "mal"
    else:
        estado = "alerta"

    def _tono_nuevo(h):
        return "bien" if h["tipo"] in BUENAS else ("mal" if h["severidad"] == "alta" else "alerta")

    nuevos = [{"chip": "Buena noticia" if h["tipo"] in BUENAS else nombre_tipo(h["tipo"]), "titulo": h["titulo"],
               "texto": textos.get(h["clave"], ""), "tono": _tono_nuevo(h)} for h in c["nuevos"]]
    resueltos = [{"chip": "Resuelto" if h["estado"] == "resuelto" else "Vigilar", "titulo": h["titulo"],
                  "texto": str(h.get("nota") or "").capitalize(), "tono": "bien" if h["estado"] == "resuelto" else "alerta"}
                 for h in c["resueltos"]]
    siguen_items = [{"chip": f"{h['meses']} meses", "titulo": h["titulo"],
                     "texto": (f"Qué hacer: {h['accion']}" if h.get("accion") else ""),
                     "tono": "mal" if h["meses"] >= 3 else "alerta"} for h in siguen]

    sirvio, mejoraron = [], 0
    for s in c["seguimiento"]:
        a, b = s["cumplimiento_antes"], s["cumplimiento_ahora"]
        if a is not None and b is not None:
            mejor = b > a
            cifra = f"cumplimiento {_pct_txt(a)} → **{_pct_txt(b)}**"
        elif s["mes_antes"] is not None and s["mes_ahora"] is not None:
            mejor = s["mes_ahora"] > s["mes_antes"]
            cifra = f"{_fmt_corto(s['mes_antes'])} → **{_fmt_corto(s['mes_ahora'])}**"
        else:
            continue
        mejoraron += int(mejor)
        puesto = (f" · puesto {s['posicion_antes']}.º → {s['posicion_ahora']}.º"
                  if s["posicion_antes"] and s["posicion_ahora"] else "")
        sirvio.append({"chip": "Mejoró" if mejor else "Empeoró", "titulo": str(s["segmento"]),
                       "texto": f"{nombre_tipo(s['tipo']).capitalize()} en {mes_txt(ant['mes'])}: {cifra}{puesto}"
                                + ("" if s["sigue"] else " · ya salió de la lista"),
                       "tono": "bien" if mejor else "mal"})
    sirvio_resumen = (f"**{mejoraron} de {len(sirvio)}** problemas de {mes_txt(ant['mes'])} mejoraron este mes."
                      if sirvio else "")

    indicadores = []
    for i in c["indicadores"]:
        if i["antes"] is None or i["ahora"] is None or not i["antes"]:
            continue
        cambio = i["ahora"] / i["antes"] - 1
        bueno = (cambio <= 0) if i.get("peor_si_sube") else (cambio >= 0)
        indicadores.append({"chip": f"{cambio * 100:+.0f} %", "titulo": str(i["metrica"]),
                            "texto": f"{mes_txt(ant['mes'], True)}: {_fmt_corto(i['antes'])} → "
                                     f"{mes_txt(act['mes'], True)}: **{_fmt_corto(i['ahora'])}**"
                                     + (" · aquí bajar es bueno" if i.get("peor_si_sube") else ""),
                            "tono": "bien" if bueno else "mal"})

    acciones = []
    for h in largos[:3]:
        acciones.append({"titulo": f"Cambiar de estrategia: {h['titulo']}",
                         "texto": f"Lleva **{h['meses']} meses** en la lista: lo que se viene haciendo no está funcionando."
                                  + (f" {h['accion']}" if h.get("accion") else ""), "tono": "mal"})
    for h in [h for h in nuevos_p if h["severidad"] == "alta"][:5 - len(acciones)]:
        acciones.append({"titulo": h["titulo"], "texto": h.get("accion") or "Es nuevo este mes: revisarlo antes de que se vuelva costumbre.",
                         "tono": "alerta"})

    cifras = [{"etiqueta": "Problemas nuevos", "valor": str(len(nuevos_p)), "nota": f"aparecieron en {mes_txt(act['mes'], True)}",
               "tono": "mal" if nuevos_p else "bien"},
              {"etiqueta": "Resueltos", "valor": str(len(ok)), "nota": "salieron de la lista y se recuperaron",
               "tono": "bien" if ok else ""},
              {"etiqueta": "Siguen abiertos", "valor": str(len(siguen)),
               "nota": (f"el más viejo lleva {max(h['meses'] for h in siguen)} meses" if siguen else "ninguno"),
               "tono": "mal" if largos else ("alerta" if siguen else "bien")}]
    if sirvio:
        cifras.append({"etiqueta": "¿Sirvió lo hecho?", "valor": f"{mejoraron} de {len(sirvio)}", "nota": "problemas que mejoraron",
                       "tono": "bien" if mejoraron * 2 >= len(sirvio) else "mal"})
    if buenos:
        cifras.append({"etiqueta": "Buenas noticias", "valor": str(len(buenos)), "nota": "nuevas este mes", "tono": "bien"})
    texto = (f"Se compara el análisis de {mes_txt(act['mes'])} con el de {mes_txt(ant['mes'])} "
             f"({'de los datos del archivo' if ant.get('origen') == 'datos' else 'de la memoria guardada'}).")
    if c["salto"] > 1:
        texto += f" Entre uno y otro hay {c['salto'] - 1} mes(es) sin informe."
    return {"estado": estado, "titular": c["resumen"], "texto": texto, "cifras": cifras, "nuevos": nuevos,
            "resueltos": resueltos, "siguen": siguen_items, "buenas": [h for h in c["siguen"] if h["tipo"] in BUENAS],
            "sirvio": sirvio, "sirvio_resumen": sirvio_resumen, "indicadores": indicadores, "acciones": acciones,
            "n_nuevos": len(nuevos_p)}
