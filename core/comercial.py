"""Lectura comercial por canal: dónde invertir, dónde intervenir, dónde salir.

Lo que una gerencia de ventas necesita para dirigir la estrategia no es el
ranking de quién vendió más —eso ya lo sabe— sino el cruce de dos preguntas
que casi nunca se miran juntas:

    ¿cuánto pesa este canal?   ×   ¿hacia dónde va?

Un canal grande que cae es una urgencia aunque siga siendo el número uno.
Uno pequeño que crece al 40% es una apuesta, no un rezagado. Mirados por
separado, el primero parece sano y el segundo prescindible, que es
exactamente la decisión al revés.

Este módulo arma esa matriz y, para cada canal, separa además de dónde viene
su movimiento: si hace más operaciones o si cada operación vale más. Son dos
palancas distintas —cobertura y precio/mezcla— y se accionan distinto.

Todo sale del propio archivo: la dimensión de canal se detecta, y si no hay
una columna que se llame así se usa la unidad de negocio que exista.
"""
from __future__ import annotations

import re
from string import Formatter
from typing import Optional

import pandas as pd

from .diagnostics import PEOR_SI_SUBE, _fmt, _lista, _mes
from .gramatica import cantidad_de, etiqueta_columna, singular
from .encabezados import RE_CANAL_INGLES
from .idioma import pct, t, tn

# Encabezados que nombran el canal de venta. Si ninguno aparece, se usa la
# unidad de negocio del archivo: la matriz funciona igual con puntos,
# regiones o productos, solo cambia de qué se está hablando.
CANAL_RE = re.compile(r"canal|segmento|linea|línea|modalidad|tipo de venta|fuerza"
    + "|" + RE_CANAL_INGLES, re.I)

# Cuánto tiene que moverse un canal para considerarlo en crecimiento o en
# caída. Es el mismo umbral del veredicto ejecutivo: por debajo hay ruido,
# no tendencia.
UMBRAL_MOVIMIENTO = 1.0

CUADRANTES = {
    "proteger": {
        "etiqueta": "Proteger y escalar",
        "orden": 2,
        "lectura": "Pesa y crece. Es donde el negocio ya está funcionando.",
        "accion": "Asegurar capacidad y stock antes de que el crecimiento tope con el límite operativo.",
    },
    "intervenir": {
        "etiqueta": "Intervenir ya",
        "orden": 0,
        "lectura": "Está perdiendo valor y requiere atención prioritaria.",
        "accion": "Diagnóstico esta semana: centrarse en recuperar el valor perdido frente al periodo anterior.",
    },
    "apostar": {
        "etiqueta": "Apostar",
        "orden": 3,
        "lectura": "Todavía pesa poco, pero crece. Es la apuesta del próximo año.",
        "accion": "Probar un aumento de cobertura acotado y medir si el crecimiento aguanta más volumen.",
    },
    "revisar": {
        "etiqueta": "Revisar continuidad",
        "orden": 1,
        "lectura": "Pesa poco y cae. Consume atención sin devolverla.",
        "accion": "Decidir explícitamente si se reactiva con un plan corto o se libera el recurso a otro canal.",
    },
    # Quinto estado, y el más frecuente en la práctica. Antes un canal que se
    # movía -0,5% caía como "proteger" o "revisar" según pesara, y en la
    # matriz aparecía una burbuja verde dentro de la zona roja: el fondo
    # partía en 0 y la clasificación en ±1%. Por debajo del umbral no hay
    # tendencia, y decirlo es más honesto que forzar una jugada.
    "estable": {
        "etiqueta": "Estable",
        "orden": 4,
        "lectura": "Se movió menos de 1% frente al periodo anterior: no hay tendencia que atender.",
        "accion": "Sostener y vigilar. El esfuerzo del periodo va donde sí hay movimiento.",
    },
}


def puntaje_salud(fila: dict) -> tuple[float, str]:
    """Qué tan bien va un canal, de 0 (mal) a 1 (bien), y contra qué se midió.

    Es lo que colorea el semáforo de rojo a verde. El color binario de antes
    (rojo si no llega a la meta, verde si llega) pintaba igual un 88% que un
    40%: todos los canales de un archivo real salían en rojo y el color dejó
    de distinguir nada. Una escala continua sí separa "casi" de "lejos".

    Referencia, en orden de preferencia:
    - Cumplimiento de meta: 80% o menos es rojo, 90% ámbar, 100% o más verde.
    - Si no hay meta, el crecimiento: -5% o menos rojo, 0% ámbar, +5% verde.
    """
    if fila.get("cumplimiento") is not None:
        return max(0.0, min(1.0, (float(fila["cumplimiento"]) - 80.0) / 20.0)), "meta"  # idioma: no
    if fila.get("crecimiento") is not None:
        return max(0.0, min(1.0, (float(fila["crecimiento"]) + 5.0) / 10.0)), "crecimiento"
    return 0.5, "sin_referencia"


def estado_salud(puntaje: float) -> str:
    """El puntaje en palabras, para no depender solo del color."""
    if puntaje >= 0.75:
        return t("Va bien")
    if puntaje >= 0.35:
        return t("Atención")
    return t("Crítico")


def columna_canal(df: pd.DataFrame, schema: dict, metrica=None) -> Optional[str]:
    """La columna que representa el canal de venta, o la unidad de negocio."""
    from .diagnostics import dimensiones_candidatas

    semantica = {x.get("column"): x.get("semantic_type")
                 for x in schema.get("semantic", {}).get("columns", [])}
    candidatas = dimensiones_candidatas(df, schema, metrica)
    # Prioridad: el tipo semántico "channel", luego el nombre, luego lo que haya.
    for c in candidatas:
        if semantica.get(c) == "channel":
            return c
    for c in candidatas:
        if CANAL_RE.search(str(c)):
            return c
    # Una matriz con 40 columnas no se lee; si la unidad es muy fina, no sirve
    # para una lectura de estrategia y es mejor no forzarla.
    for c in candidatas:
        if 2 <= df[c].astype(str).nunique() <= 25:
            return c
    return None


def _periodos(df, schema, canal, metrica) -> Optional[pd.DataFrame]:
    fechas = [c for c in schema.get("dates", []) if c in df.columns]
    if not fechas:
        return None
    x = pd.DataFrame({
        "_periodo": pd.to_datetime(df[fechas[0]], errors="coerce"),
        "_canal": df[canal].astype("string").str.strip(),
        "_valor": pd.to_numeric(df[metrica], errors="coerce"),
    }).dropna(subset=["_periodo", "_valor"])
    x["_canal"] = x["_canal"].mask(x["_canal"].str.lower().isin(("", "nan", "<na>")))
    if x.empty:
        return None
    x["_periodo"] = x["_periodo"].dt.to_period("M").dt.start_time
    return x


def _mezcla(sub: pd.DataFrame, ultimo, previo) -> dict:
    """De dónde viene el movimiento: más operaciones, o de mayor valor.

    Son dos palancas distintas. Crecer haciendo más operaciones se sostiene
    ampliando cobertura; crecer porque cada operación vale más se sostiene
    con mezcla o precio. Confundirlas hace que se invierta en lo que no era.
    """
    a = sub[sub["_periodo"] == previo]
    b = sub[sub["_periodo"] == ultimo]
    n_a, n_b = len(a), len(b)
    v_a, v_b = float(a["_valor"].sum()), float(b["_valor"].sum())
    ticket_a = v_a / n_a if n_a else 0.0
    ticket_b = v_b / n_b if n_b else 0.0
    vol_pct = ((n_b - n_a) / n_a * 100) if n_a else None
    tic_pct = ((ticket_b - ticket_a) / ticket_a * 100) if ticket_a else None
    palanca, detalle = None, None
    if vol_pct is not None and tic_pct is not None:
        if abs(vol_pct) >= abs(tic_pct) and abs(vol_pct) >= 5:
            palanca = "volumen"
            detalle = (t("más operaciones ({cambio})", cambio=f"{vol_pct:+.0f}%") if vol_pct > 0 else
                       t("menos operaciones ({cambio})", cambio=f"{vol_pct:+.0f}%"))
        elif abs(tic_pct) >= 5:
            palanca = "ticket"
            detalle = (t("cada operación vale más ({cambio})", cambio=f"{tic_pct:+.0f}%") if tic_pct > 0 else
                       t("cada operación vale menos ({cambio})", cambio=f"{tic_pct:+.0f}%"))
        else:
            palanca, detalle = "estable", t("sin cambio relevante en operaciones ni en valor por operación")
    return {"volumen_pct": vol_pct, "ticket_pct": tic_pct,
            "palanca": palanca, "mezcla": detalle,
            "operaciones": n_b, "ticket": ticket_b}


def matriz_comercial(df: pd.DataFrame, schema: dict, canal: Optional[str] = None,
                     metrica: Optional[str] = None) -> Optional[dict]:
    """La matriz peso × crecimiento por canal, con su acción recomendada."""
    from .performance import columna_meta

    if df is None or df.empty:
        return None
    from .sin_cruce import sin_actor
    df = sin_actor(df)  # «(sin cruce)» no es un canal ni una región
    metricas = [m for m in (schema.get("metrics") or []) if m in df.columns]
    if metrica not in metricas and schema.get("metrica_preferida") in metricas:
        metrica = schema["metrica_preferida"]  # la que eligió el usuario manda
    if metrica not in metricas:
        neutras = [m for m in metricas if not PEOR_SI_SUBE.search(str(m))]
        metrica = (neutras or metricas or [None])[0]
    if not metrica:
        return None
    canal = canal or columna_canal(df, schema, metrica)
    if not canal or canal not in df.columns:
        return None

    serie = _periodos(df, schema, canal, metrica)
    if serie is None or serie["_periodo"].nunique() < 2:
        return None
    periodos = sorted(serie["_periodo"].unique())
    ultimo, previo = periodos[-1], periodos[-2]
    # Un último mes a medias no se compara contra uno completo: 18 días de noviembre contra
    # octubre entero decían «Norte y Sur están cayendo −46 %, es la prioridad del periodo». Se
    # comparan los dos últimos COMPLETOS (como la lectura gerencial) y el de a medias va aparte.
    en_curso = None
    fechas_df = [c for c in schema.get("dates", []) if c in df.columns]
    if fechas_df:
        from .diagnostics import _periodo_parcial
        if _periodo_parcial(df, fechas_df[0]):
            if len(periodos) < 3:
                return None
            en_curso = periodos[-1]
            ultimo, previo = periodos[-2], periodos[-3]

    actual = serie[serie["_periodo"] == ultimo].groupby("_canal")["_valor"].sum()
    anterior = serie[serie["_periodo"] == previo].groupby("_canal")["_valor"].sum()
    canales = sorted(set(actual.index) | set(anterior.index))
    if len(canales) < 2:
        return None
    total_actual = float(serie.loc[serie["_periodo"] == ultimo, "_valor"].sum())
    # Las participaciones se reparten entre los canales identificados. El total del
    # periodo y su variación sí incluyen las ventas sin atribución.
    atribuido = float(actual.sum())
    if total_actual <= 0 or atribuido <= 0:
        return None

    # Meta por canal, si el archivo la trae: es la referencia que el negocio
    # ya definió y manda sobre cualquier comparación que inventemos aquí.
    meta_col = columna_meta(df, schema, metrica)
    metas = None
    if meta_col is not None:
        m = pd.DataFrame({"_canal": df[canal].astype("string").str.strip(),
                          "_meta": pd.to_numeric(df[meta_col], errors="coerce")}).dropna()
        fechas = [c for c in schema.get("dates", []) if c in df.columns]
        if fechas:
            m["_periodo"] = pd.to_datetime(df.loc[m.index, fechas[0]], errors="coerce").dt.to_period("M").dt.start_time
            m = m[m["_periodo"] == ultimo]
        metas = m.groupby("_canal")["_meta"].sum()
        metas = metas[metas > 0]

    filas = []
    for nombre in canales:
        valor = float(actual.get(nombre, 0.0))
        base = float(anterior.get(nombre, 0.0))
        participacion = valor / atribuido * 100
        crecimiento = ((valor - base) / abs(base) * 100) if base else None
        sub = serie[serie["_canal"] == nombre]
        mezcla = _mezcla(sub, ultimo, previo)
        cumplimiento = None
        if metas is not None and nombre in metas.index:
            cumplimiento = valor / float(metas[nombre]) * 100
        filas.append({
            "canal": str(nombre), "valor": valor, "anterior": base,
            "participacion": participacion, "crecimiento": crecimiento,
            "delta": valor - base, "cumplimiento": cumplimiento,
            "meta": float(metas[nombre]) if (metas is not None and nombre in metas.index) else None,
            **mezcla,
        })

    # El corte de "pesa mucho" es la participación media, no un número fijo:
    # con 4 canales el promedio es 25% y con 20 es 5%, y un umbral fijo
    # llamaría "pequeños" a todos en el segundo caso.
    corte_peso = 100.0 / len(filas)
    for fila in filas:
        crece = (fila["crecimiento"] or 0) >= UMBRAL_MOVIMIENTO
        cae = (fila["crecimiento"] or 0) <= -UMBRAL_MOVIMIENTO
        pesa = fila["participacion"] >= corte_peso
        fila["pesa"] = pesa
        if cae:
            clave = "intervenir" if pesa else "revisar"
        elif crece:
            clave = "proteger" if pesa else "apostar"
        else:
            clave = "estable"
        fila["cuadrante"] = clave
        fila["cuadrante_label"] = t(CUADRANTES[clave]["etiqueta"])
        fila["accion"] = t(CUADRANTES[clave]["accion"])

    creciendo = [f for f in filas if (f["crecimiento"] or 0) >= UMBRAL_MOVIMIENTO]
    cayendo = sorted((f for f in filas if (f["crecimiento"] or 0) <= -UMBRAL_MOVIMIENTO),
                     key=lambda f: f["delta"])
    # La pérdida monetaria manda. También se incluyen las caídas fuertes con
    # peso relevante, incluso si quedan por debajo de la participación media.
    en_riesgo = [f for f in cayendo if f["pesa"] or
                 ((f["crecimiento"] or 0) <= -5 and
                  f["participacion"] >= min(10, corte_peso / 2))]
    if cayendo and cayendo[0] not in en_riesgo:
        en_riesgo.insert(0, cayendo[0])
    for fila in en_riesgo:
        if fila["pesa"] or fila["participacion"] >= min(10, corte_peso / 2):
            fila["cuadrante"] = "intervenir"
            fila["cuadrante_label"] = t(CUADRANTES["intervenir"]["etiqueta"])
            fila["accion"] = t(CUADRANTES["intervenir"]["accion"])
    filas.sort(key=lambda f: (CUADRANTES[f["cuadrante"]]["orden"],
                              f["delta"] if f["cuadrante"] == "intervenir" else -f["participacion"]))
    total_anterior = float(serie.loc[serie["_periodo"] == previo, "_valor"].sum())
    crecimiento_total = ((total_actual - total_anterior) / abs(total_anterior) * 100) if total_anterior else None

    return {
        "canal": canal, "metrica": metrica, "meta_columna": meta_col,
        "periodo": ultimo, "periodo_anterior": previo,
        "periodo_label": _mes(ultimo), "periodo_anterior_label": _mes(previo),
        "en_curso": en_curso, "en_curso_label": _mes(en_curso) if en_curso is not None else None,
        "en_curso_total": (float(serie.loc[serie["_periodo"] == en_curso, "_valor"].sum())
                           if en_curso is not None else None),
        "total": total_actual, "total_anterior": total_anterior,
        "crecimiento_total": crecimiento_total,
        "corte_peso": corte_peso,
        "filas": filas,
        "en_riesgo": en_riesgo,
        "creciendo": creciendo, "cayendo": cayendo,
        "peso_en_riesgo": sum(f["participacion"] for f in en_riesgo),
        "titular": _titular(filas, en_riesgo, cayendo, crecimiento_total),
    }


def _titular(filas, en_riesgo, cayendo, crecimiento_total) -> str:
    """La frase con la que abre la lectura ante gerencia."""
    if en_riesgo:
        peso = sum(f["participacion"] for f in en_riesgo)
        nombres = _lista([f["canal"] for f in en_riesgo])
        uno = len(en_riesgo) == 1
        perdida = -sum(f["delta"] for f in en_riesgo)
        frase = tn(
            len(en_riesgo), "{canales} cae: pierde {valor} y pesa el {parte}.",
            "{canales} caen: pierden {valor} y pesan el {parte}.",
            canales=nombres, valor=_fmt(perdida), parte=pct(peso, 0),
        )
        if sum(f["participacion"] for f in cayendo) < 10:
            return frase + (t(" Pesa poco: revisar la continuidad.") if uno else
                            t(" Pesan poco en conjunto: revisar la continuidad."))
        return frase + t(" Prioridad: {canal}.", canal=en_riesgo[0]['canal'])
    if cayendo:
        # Si se dispone solo de crecimientos y participaciones, no se puede
        # atribuir un monto. Se conserva la lectura del peso del retroceso.
        peso = sum(f["participacion"] for f in cayendo)
        nombres = _lista([f["canal"] for f in cayendo])
        frase = tn(
            len(cayendo), "{canales} retrocede y pesa el {parte} del negocio.",
            "{canales} retroceden y pesan el {parte} del negocio.",
            canales=nombres, parte=f"{peso:.0f}%",
        )
        return frase + (t(" Revisar la continuidad.") if peso < 10 else t(" Revisar esta semana."))
    if (crecimiento_total or 0) >= UMBRAL_MOVIMIENTO:
        return (t(
            "Todos los canales sostienen o crecen y el total sube {cambio}%. La pregunta pasa a ser dónde "
            "poner capacidad antes de que el crecimiento tope.",
            cambio=f"{crecimiento_total:.1f}",
        ))
    grandes = sorted(filas, key=lambda f: f["participacion"], reverse=True)[:2]
    peso = sum(f["participacion"] for f in grandes)
    return (t(
        "Ningún canal se movió más de {umbral}% frente al periodo anterior. La lectura es de peso, no de "
        "tendencia: {canales} concentran el {parte}% del negocio.",
        umbral=f"{UMBRAL_MOVIMIENTO:.0f}",
        canales=_lista([f['canal'] for f in grandes]),
        parte=f"{peso:.0f}",
    ))


def _tono_palanca(fila: dict) -> str:
    """Si la palanca de un canal suma o resta, para pintarla con sentido."""
    palanca = fila.get("palanca")
    if palanca == "volumen" and fila.get("volumen_pct") is not None:
        return "bueno" if fila["volumen_pct"] > 0 else "malo"
    if palanca == "ticket" and fila.get("ticket_pct") is not None:
        return "bueno" if fila["ticket_pct"] > 0 else "malo"
    return "info"


def _jugada(fila: dict, tipo: str, impacto: float, tono: str, plantilla: str, **campos) -> dict:
    """Arma una jugada con su frase guardada por partes, cada una con su tono.

    Los tonos son tres, y cada uno tiene un color fijo en la interfaz: "malo"
    en rojo, "bueno" en verde e "info" en negro, más "enfasis" para el nombre
    del canal. Guardar la frase por partes permite pintar cada cifra según lo
    que significa sin que la interfaz tenga que volver a interpretar el texto.
    `texto` sigue siendo la frase entera, para quien la necesite sin colores.
    """
    partes = []
    for texto, campo, _, _ in Formatter().parse(t(plantilla)):
        if texto:
            partes.append((texto, "info"))
        if campo is not None:
            partes.append(campos[campo])
    return {
        "canal": fila["canal"], "tipo": tipo, "impacto": float(impacto), "tono": tono,
        "partes": partes, "texto": "".join(texto for texto, _ in partes),
        "palanca": fila.get("mezcla") or "", "palanca_tono": _tono_palanca(fila),
        "cuadrante": fila["cuadrante"],
    }


def oportunidades(matriz: dict, top: int = 4) -> list[dict]:
    """Las jugadas de recuperación primero y, dentro de cada grupo, por impacto.

    El impacto se estima en la moneda del archivo, no en adjetivos: recuperar
    lo que un canal perdió, o cerrar su brecha contra la meta. Poner la cifra
    al lado es lo que permite comparar dos jugadas y elegir.

    Cada jugada trae además su tono: una pérdida o una brecha es "malo", un
    canal que crece es "bueno" y sostener lo que ya pesa es "info".
    """
    if not matriz:
        return []
    anterior = matriz["periodo_anterior_label"]
    jugadas = []
    for fila in matriz["filas"]:
        canal = fila["canal"]
        if fila in matriz["en_riesgo"] and fila["delta"] < 0:
            campos = {"canal": (canal, "enfasis"), "mes": (anterior, "info"), "valor": (_fmt(fila["delta"]), "malo")}
            if fila["crecimiento"] is None:
                jugadas.append(_jugada(fila, "Recuperar", abs(fila["delta"]), "malo",
                                       "Recuperar lo que {canal} perdió frente a {mes}: {valor}.", **campos))
            else:
                jugadas.append(_jugada(fila, "Recuperar", abs(fila["delta"]), "malo",
                                       "Recuperar lo que {canal} perdió frente a {mes}: {valor}, una caída de {cambio}.",
                                       **campos, cambio=(f"{fila['crecimiento']:+.1f}%", "malo")))
        if fila["cumplimiento"] is not None and fila["cumplimiento"] < 100 and fila["meta"]:
            brecha = float(fila["meta"]) - fila["valor"]
            if brecha > 0:
                jugadas.append(_jugada(fila, "Cerrar brecha", brecha, "malo",
                                       "{canal} va en {cumplimiento} de su meta: faltan {brecha} para cerrarla.",
                                       canal=(canal, "enfasis"), cumplimiento=(f"{fila['cumplimiento']:.0f}%", "malo"),
                                       brecha=(_fmt(brecha), "malo")))
        if fila["cuadrante"] == "apostar" and (fila["crecimiento"] or 0) >= 10:
            jugadas.append(_jugada(fila, "Escalar", fila["valor"], "bueno",
                                   "{canal} crece {cambio} con solo {parte} del negocio: hay espacio para ampliarlo.",
                                   canal=(canal, "enfasis"), cambio=(f"{fila['crecimiento']:+.0f}%", "bueno"),
                                   parte=(f"{fila['participacion']:.1f}%", "info")))
    if not jugadas:
        for fila in sorted(matriz["filas"], key=lambda f: f["participacion"], reverse=True)[:2]:
            jugadas.append(_jugada(fila, "Sostener", fila["valor"], "info",
                                   "{canal} aporta el {parte} del negocio y está estable: la prioridad es que no empiece a caer.",
                                   canal=(fila["canal"], "enfasis"), parte=(f"{fila['participacion']:.1f}%", "info")))
    # Las recuperaciones prioritarias llevan el mismo orden que el titular.
    jugadas.sort(key=lambda j: (j["tipo"] != "Recuperar", -j["impacto"]))
    # Una misma jugada por canal: dos líneas del mismo canal compiten entre
    # ellas en la lista y desplazan a un canal que no aparece nunca.
    vistos, salida = set(), []
    for jugada in jugadas:
        if jugada["canal"] in vistos:
            continue
        vistos.add(jugada["canal"])
        salida.append(jugada)
        if len(salida) >= top:
            break
    return salida


# ── La lectura para la vista «📈 Canales» (plantilla: conclusión, cifras, gráficos, qué hacer) ──
_TONO_CUADRANTE = {"intervenir": "mal", "revisar": "alerta", "proteger": "bien", "apostar": "bien", "estable": "neutro"}


def lectura_canales(matriz: dict) -> Optional[dict]:
    """Lo que «📈 Canales» cuenta, en datos planos (textos con **negrita**). Las partes se miden
    sobre TODOS los canales (el total), no sobre los dibujados.

    {"estado", "titular", "texto", "cifras", "peso", "rumbo", "aporte", "mueve", "semaforo", "acciones"}"""
    if not matriz:
        return None
    filas = matriz["filas"]
    n = len(filas)
    crec = matriz["crecimiento_total"]
    estado = ("mal" if matriz["peso_en_riesgo"] >= 10 or any(f["pesa"] for f in matriz["en_riesgo"])
              else "alerta" if matriz["cayendo"] else "bien")
    texto = (t(
        "{mes} contra {anterior}, por {dimension}.",
        mes=matriz['periodo_label'].capitalize(),
        anterior=matriz['periodo_anterior_label'],
        dimension=singular(matriz['canal']),
    ))
    if matriz.get("en_curso_label"):
        texto += (t(
            " {mes} va a medias ({valor} hasta ahora): no se compara contra un mes completo.",
            mes=matriz['en_curso_label'].capitalize(),
            valor=_fmt(matriz['en_curso_total']),
        ))
    cifras = [{"etiqueta": f"{etiqueta_columna(matriz['metrica']).capitalize()} · {matriz['periodo_label']}", "valor": _fmt(matriz["total"]),
               "nota": t("{cambio} vs {mes}", cambio=t(
                   "{numero} %",
                   numero=f"{crec:+.1f}",
               ), mes=matriz["periodo_anterior_label"]) if crec is not None else "",
               "tono": "" if crec is None else ("bien" if crec >= 0 else "mal")},
              {"etiqueta": t("Crecen"), "valor": t(
                  "{cantidad} de {total}",
                  cantidad=len(matriz['creciendo']),
                  total=n,
              ),
               "nota": t(
                   "suben {umbral} % o más",
                   umbral=f"{UMBRAL_MOVIMIENTO:.0f}",
               ), "tono": "bien" if matriz["creciendo"] else ""},
              {"etiqueta": t("Caen"), "valor": t(
                  "{cantidad} de {total}",
                  cantidad=len(matriz['cayendo']),
                  total=n,
              ),
               "nota": t(
                   "bajan {umbral} % o más",
                   umbral=f"{UMBRAL_MOVIMIENTO:.0f}",
               ), "tono": "mal" if matriz["cayendo"] else ""},
              {"etiqueta": t("Negocio en riesgo"), "valor": pct(matriz['peso_en_riesgo'], 0),
               "nota": t(
                   "participación de los canales prioritarios en caída",
               ), "tono": "mal" if matriz["peso_en_riesgo"] else "bien"}]
    con_meta = [f for f in filas if f.get("cumplimiento") is not None]
    if con_meta:
        al_dia = sum(1 for f in con_meta if f["cumplimiento"] >= 100)
        cifras.append({"etiqueta": t("Cumplen la meta"), "valor": t(
            "{cantidad} de {total}",
            cantidad=al_dia,
            total=len(con_meta),
        ),
                       "nota": t(
                           "meta de «{columna}»",
                           columna=matriz['meta_columna'],
                       ), "tono": "bien" if al_dia == len(con_meta) else "alerta"})

    ordenadas = sorted(filas, key=lambda f: f["participacion"], reverse=True)
    peso = []
    for f in ordenadas[:6]:
        peso.append({"nombre": str(f["canal"]), "part": f["participacion"] / 100, "part_txt": pct(f['participacion'], 0),
                     "var": "" if f["crecimiento"] is None else pct(f["crecimiento"], 0, signo=True),
                     "tono": "" if f["crecimiento"] is None else ("bien" if f["crecimiento"] >= 0 else "mal")})
    if len(ordenadas) > 6:
        resto = sum(f["participacion"] for f in ordenadas[6:])
        peso.append({"nombre": t(
            "Otros ({cantidad})",
            cantidad=len(ordenadas) - 6,
        ), "part": resto / 100, "part_txt": pct(resto, 0),
                     "var": "", "tono": ""})

    tope = max((abs(f["crecimiento"]) for f in filas if f["crecimiento"] is not None), default=0) or 1
    rumbo = [{"nombre": str(f["canal"]), "valor": t(
        "nuevo",
    ) if f["crecimiento"] is None else pct(f["crecimiento"], 0, signo=True),
              "w": 0 if f["crecimiento"] is None else abs(f["crecimiento"]) / tope * 100,
              "tono": "" if f["crecimiento"] is None else ("bien" if f["crecimiento"] >= UMBRAL_MOVIMIENTO else
                                                           "mal" if f["crecimiento"] <= -UMBRAL_MOVIMIENTO else ""),
              "nota": t("pesa el {parte} · {valor}", parte=pct(f["participacion"], 0), valor=_fmt(f["valor"]))}
             for f in sorted(filas, key=lambda z: (z["crecimiento"] is None, -(z["crecimiento"] or 0)))]
    lectura_rumbo = []
    if matriz["creciendo"]:
        m = max(matriz["creciendo"], key=lambda f: f["crecimiento"])
        lectura_rumbo.append(t(
            "El que más crece: **{canal}** ({cambio}).",
            canal=m["canal"],
            cambio=pct(m["crecimiento"], 0, signo=True),
        ))
    if matriz["cayendo"]:
        m = matriz["cayendo"][0]
        lectura_rumbo.append(t(
            "El que más cae en valor: **{canal}** ({valor}, {cambio}), pesa el {parte} del total de {grupo}.",
            canal=m["canal"], valor=_fmt(m["delta"]), cambio=pct(m["crecimiento"], 0, signo=True),
            parte=pct(m["participacion"], 0), grupo=cantidad_de(n, matriz["canal"]),
        ))

    tope_d = max((abs(f["delta"]) for f in filas), default=0) or 1
    aporte = [{"nombre": str(f["canal"]), "valor": ("+" if f["delta"] >= 0 else "") + _fmt(f["delta"]),
               "w": abs(f["delta"]) / tope_d * 100, "tono": "bien" if f["delta"] >= 0 else "mal",
               "nota": f"{_fmt(f['anterior'])} → {_fmt(f['valor'])}"}
              for f in sorted(filas, key=lambda z: -z["delta"])]
    cambio = matriz["total"] - matriz["total_anterior"]
    lectura_aporte = [t(
        "El total cambió **{cambio}**; cada barra es lo que puso o quitó cada uno.",
        cambio=('+' if cambio >= 0 else '') + _fmt(cambio),
    )]

    mueve = []
    for f in sorted(filas, key=lambda z: z["participacion"], reverse=True):
        if f.get("volumen_pct") is None or f.get("ticket_pct") is None:
            continue
        etiqueta = {"volumen": t("Operaciones"), "ticket": t("Valor por operación")}
        mueve.append({
            "chip": etiqueta.get(f.get("palanca"), t("Estable")), "titulo": str(f["canal"]),
            "texto": t("{detalle} · operaciones {volumen}, valor por operación {precio}",
                       detalle=(f.get("mezcla") or t("sin cambio relevante")).capitalize(),
                       volumen=pct(f["volumen_pct"], 0, signo=True), precio=pct(f["ticket_pct"], 0, signo=True)),
            "tono": "" if f.get("palanca") == "estable" else ("bien" if (f["crecimiento"] or 0) >= 0 else "mal"),
        })

    semaforo = []
    for f in filas:
        cambio = "—" if f["crecimiento"] is None else pct(f["crecimiento"], 0, signo=True)
        parte = pct(f["participacion"], 0)
        if f.get("cumplimiento") is None:
            detalle = t("{cambio} · pesa el {parte}. {accion}", cambio=cambio, parte=parte, accion=f["accion"])
        else:
            detalle = t("{cambio} · pesa el {parte} · meta {meta}. {accion}",
                      cambio=cambio, parte=parte, meta=pct(f["cumplimiento"], 0), accion=f["accion"])
        semaforo.append({"chip": f["cuadrante_label"], "titulo": f"{f['canal']} · {_fmt(f['valor'])}",
                         "texto": detalle, "tono": _TONO_CUADRANTE.get(f["cuadrante"], "neutro")})

    acciones = []
    for j in oportunidades(matriz) or []:
        partes = "".join("" if t is None else str(t) for t, _ in j["partes"])
        acciones.append({"titulo": t(j["tipo"]), "texto": partes + (f" {str(j['palanca']).capitalize()}."
                                                                     if j.get("palanca") else ""),
                         "tono": {"malo": "mal", "bueno": "bien"}.get(j.get("tono"), ""), "monto": _fmt(j["impacto"])})
    return {"estado": estado, "titular": matriz["titular"], "texto": texto, "cifras": cifras, "peso": peso,
            "rumbo": rumbo, "lectura_rumbo": lectura_rumbo, "aporte": aporte, "lectura_aporte": lectura_aporte,
            "mueve": mueve, "semaforo": semaforo, "acciones": acciones[:5]}
