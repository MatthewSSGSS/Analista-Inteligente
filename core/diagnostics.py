"""Hallazgos con nombre propio: qué va mal, dónde, y cuánto vale.

Las alertas decían "se detectaron 164 observaciones atípicas". Es cierto y no
sirve para decidir nada: no dice qué punto de venta cayó, cuánto costó la
caída, ni por dónde empezar. Quien lee eso todavía tiene que ir a buscar los
datos a mano, que es justo lo que la herramienta debería ahorrarle.

Este módulo produce la otra mitad: el nombre, la cifra y el orden de
atención. Cada afirmación viene con su evidencia —la lista de nombres
concretos con su número—, y si no hay evidencia suficiente el hallazgo no se
emite. Preferimos callar antes que decir una generalidad.

Nada de esto asume un archivo concreto: la unidad de análisis (punto de
venta, ciudad, producto, asesor) se elige del propio archivo.
"""
from __future__ import annotations

import re
from typing import Optional

import numpy as np
import pandas as pd

from .etiquetas import recortar
from .encabezados import NEGATIVA_INGLES, palabras_ingles
from .idioma import idioma
from .idioma import pct as porcentaje, t as traducir, tn, unir_lista
from .idioma import t

ADITIVAS = {"revenue", "profit", "cost", "quantity", "discount", "tax"}

# Cuando el archivo no tiene ninguna columna numérica —una lista de tickets,
# de tareas, de asistencia— la métrica es contar filas. Sin esto, media
# herramienta se apagaba con esos archivos: no había nada que sumar, así que
# no había ningún hallazgo, aunque "este mes entraron 40% menos casos y tres
# responsables concentran los vencidos" sea exactamente lo que se necesita.
METRICA_CONTEO = "_registros"

# Estados que describen algo que salió mal. Se comparan sin tildes y en
# minúsculas, y la coincidencia es por palabra para que "cancelado" no se
# active con "no cancelado".
ESTADOS_MALOS = (
    "vencido", "vencida", "atrasado", "atrasada", "mora", "moroso", "pendiente",
    "cancelado", "cancelada", "anulado", "anulada", "rechazado", "rechazada",
    "inactivo", "inactiva", "suspendido", "suspendida", "bloqueado", "bloqueada",
    "error", "fallido", "fallida", "fallo", "devuelto", "devuelta", "perdido",
    "perdida", "agotado", "agotada", "sin stock", "incompleto", "incompleta",
    "ausente", "no", "retirado", "retirada", "abandonado", "churn", "overdue",
    "pending", "cancelled", "canceled", "rejected", "failed", "inactive",
    "blocked", "lost", "returned", "expired", "absent",
)

# Métricas donde el problema es tener MÁS, no menos: días de mora, quejas,
# devoluciones. Se reconocen por el nombre porque el tipo semántico no
# distingue "ventas" de "reclamos" — las dos son números que suben.
PEOR_SI_SUBE = re.compile(
    r"mora|atras|retras|demora|vencid|deuda|queja|reclamo|devoluc|error|falla|"
    r"fallo|incidenc|ausenc|rotaci|merma|perdid|reproces|cancelac|churn|"
    + palabras_ingles(NEGATIVA_INGLES),
    re.I,
)
# Qué columna nombra mejor "quién" va mal. La geografía y la unidad comercial
# van primero porque son las que se pueden accionar; lo demás sirve pero
# describe menos una decisión.
PRIORIDAD_DIMENSION = {
    "city": 0, "region": 1, "zone": 2, "department": 3, "state": 4, "country": 5,
    "product": 10, "category": 11, "brand": 12, "segment": 13,
    "customer": 14, "employee": 15, "channel": 16,
    # El estado va al final: describe en QUÉ situación está algo, no QUIÉN
    # responde por ello. Como unidad de análisis diría "los Vencidos cayeron",
    # que no es una frase sobre la que nadie pueda actuar.
    "status": 40,
}


def _fmt(v) -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)) or pd.isna(v):
        return "—"
    v = float(v)
    signo = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1_000_000_000:
        sufijo = "B" if idioma() == "en" else " mil M"
        return f"{signo}{v/1_000_000_000:.1f}{sufijo}"
    if v >= 1_000_000:
        return f"{signo}{v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"{signo}{v/1_000:.1f}K"
    # Con calificaciones y porcentajes, redondear a entero borra el hallazgo:
    # "3 frente a una mediana de 4" esconde que son 3,4 y 4,2.
    if v < 100 and v != int(v):
        return f"{signo}{v:,.1f}"
    return signo + miles(v)


def miles(n) -> str:
    """Entero redondeado con puntos de miles, o un guion si falta el dato."""
    try:
        if pd.isna(n):
            return "—"
        numero = f"{round(float(n)):,d}"
        return numero if idioma() == "en" else numero.replace(",", ".")
    except (OverflowError, ValueError):
        return "—"
    except TypeError:
        return str(n)


def _semantica(schema: dict) -> dict:
    return {x.get("column"): x.get("semantic_type") for x in schema.get("semantic", {}).get("columns", [])}


def _etiqueta(schema: dict, col) -> str:
    if col == METRICA_CONTEO:
        return t("registros")
    for x in schema.get("semantic", {}).get("columns", []):
        if x.get("column") == col:
            return str(x.get("display_name") or col)
    return str(col)


def _aditiva(schema: dict, metrica) -> bool:
    """¿Sumar tiene sentido para esta métrica? Contar filas siempre lo tiene."""
    return metrica == METRICA_CONTEO or _semantica(schema).get(metrica) in ADITIVAS


def _en_prosa(schema: dict, col) -> str:
    """La métrica escrita dentro de una frase.

    Se pasa a minúsculas solo cuando el nombre viene del motor semántico
    ("Ingresos" → "ingresos"). Si es el encabezado crudo del Excel se
    respeta tal cual: "DiasMora" en minúsculas queda como "diasmora", que
    no es una palabra y hace que la frase parezca un error.
    """
    etiqueta = _etiqueta(schema, col)
    if idioma() == "en":
        return traducir("registros") if col == METRICA_CONTEO else str(col)
    return etiqueta.lower() if etiqueta != str(col) or etiqueta.islower() else etiqueta


def _sin_tildes(texto) -> str:
    limpio = str(texto).strip().lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ü", "u")):
        limpio = limpio.replace(a, b)
    return limpio


def _lista(nombres: list) -> str:
    """"A", "A y B", "A, B y C" — sin comas colgando."""
    return unir_lista(map(str, nombres))


def _conc(n: int, singular: str, plural: str) -> str:
    """Concordancia: "1 cayó" / "5 cayeron", sin frases con el número pegado."""
    return singular if n == 1 else plural


def _pct(p: float) -> str:
    """Variación con signo: un decimal cuando es chica, para que -0,6% no se lea como -1%."""
    return f"{p:+.1f}%" if abs(p) < 10 else f"{p:+.0f}%"


def _mes(periodo) -> str:
    from .idioma import mes_y_anio

    try:
        return mes_y_anio(pd.Timestamp(periodo), largo=True)
    except Exception:
        return str(periodo)


def dimension_operativa(df: pd.DataFrame, schema: dict, metrica=None) -> Optional[str]:
    """La mejor columna para nombrar quién va mal. Ver `dimensiones_candidatas`."""
    candidatas = dimensiones_candidatas(df, schema, metrica)
    return candidatas[0] if candidatas else None


def dimensiones_candidatas(df: pd.DataFrame, schema: dict, metrica=None) -> list[str]:
    """Todas las columnas que sirven para nombrar la unidad, de mejor a peor.

    Se devuelve la lista completa y no solo la primera porque a veces la más
    detallada no es la más útil: si el descenso está repartido entre 400
    puntos, abrirlo por ciudad o por zona dice algo y abrirlo por punto no.
    Quien llama decide con cuál se queda.

    No sirve cualquier columna de texto. Se descartan los identificadores (una
    fila por valor no agrupa nada) y las columnas con un solo valor. Se
    permite bastante más variedad que en otros módulos —cientos de puntos de
    venta son normales— pero se exige que cada valor aparezca varias veces:
    si cada fila es su propio grupo, comparar periodos no significa nada.
    """
    # Se unen las dos listas en vez de preferir una. Con `or`, un archivo cuyo
    # motor semántico reconocía "Estado" y "Prioridad" pero no "Responsable"
    # se quedaba sin ver al responsable, y terminaba diciendo cosas como "los
    # Vencidos cayeron 20%", que no es una frase sobre la que nadie actúe.
    dims = list(schema.get("semantic", {}).get("dimensions") or [])
    dims += [c for c in schema.get("categorical", []) if c not in dims]
    # También se miran las columnas que el clasificador dejó como "texto".
    # Ese cajón recoge todo lo que tiene demasiados valores distintos para
    # ser una categoría dibujable —justo donde caen los nombres de punto de
    # venta cuando hay cientos—, y sin esto el archivo que más necesita el
    # diagnóstico se quedaba sin ninguna unidad con la que nombrarlo.
    dims += [c for c in schema.get("text", []) if c not in dims]
    dims += [c for c in schema.get("geography", []) if c not in dims]
    fechas, ids = set(schema.get("dates", [])), set(schema.get("ids", []))
    metricas = set(schema.get("metrics", []))
    candidatas = []
    filas = len(df)
    for c in dims:
        if c not in df.columns or c in fechas or c in ids or c in metricas or c == metrica:
            continue
        if str(c).startswith("_"):
            continue
        if str(c) == "Archivo de origen":  # consolidar.COLUMNA_ARCHIVO: de qué archivo vino, no una causa
            continue
        conteo = df[c].value_counts(dropna=True, sort=False)
        valores = {}
        for valor, filas_valor in conteo.items():
            limpio = str(valor).strip()
            if limpio:
                valores[limpio] = valores.get(limpio, 0) + int(filas_valor)
        distintos = len(valores)
        if distintos < 2 or distintos > 2000:
            continue
        if filas / max(distintos, 1) < 3:  # cada valor debe repetirse varias veces
            continue
        promedio_largo = sum(len(valor) * filas_valor for valor, filas_valor in valores.items()) \
            / sum(valores.values())
        if promedio_largo > 80:
            continue  # un comentario largo no es la unidad de nadie
        tipo = _semantica(schema).get(c, "")
        candidatas.append((PRIORIDAD_DIMENSION.get(tipo, 30), -distintos, c))
    if not candidatas:
        return []
    # A igual prioridad gana la de más valores: describe el archivo con más
    # detalle y por tanto señala un responsable más concreto.
    candidatas.sort(key=lambda x: (x[0], x[1]))
    return [c for _, _, c in candidatas]


def _tabla_por_periodo(df, schema, dim, metrica, columna_fecha) -> Optional[pd.DataFrame]:
    """Matriz periodo × segmento con el valor de la métrica en cada celda."""
    x = pd.DataFrame({
        "_periodo": pd.to_datetime(df[columna_fecha], errors="coerce"),
        "_segmento": recortar(df[dim]),
        "_valor": pd.to_numeric(df[metrica], errors="coerce"),
    }).dropna(subset=["_periodo", "_valor"])
    x = x[x["_segmento"].ne("") & ~x["_segmento"].str.lower().isin(("nan", "<na>"))]
    if x.empty:
        return None
    x["_periodo"] = x["_periodo"].dt.to_period("M").dt.start_time
    aditiva = _aditiva(schema, metrica)
    tabla = x.pivot_table(index="_periodo", columns="_segmento", values="_valor",
                          aggfunc="sum" if aditiva else "mean")
    tabla = tabla.sort_index()
    # En una métrica que se suma, "no aparece" significa "no hubo actividad",
    # que es un cero real y una señal importante. En un precio o una
    # calificación, en cambio, la ausencia no es un cero: es que no se midió.
    return tabla.fillna(0) if aditiva else tabla


def _periodo_parcial(df, columna_fecha, periodo=None) -> bool:
    """¿El último periodo está a medias? Si lo está, todo parece caer.

    No se compara contra el fin de mes del calendario: hay archivos que
    simplemente no registran los últimos días y saldrían marcados como
    incompletos todos los meses. Se compara contra el propio archivo — hasta
    qué día suele llegar cada mes — que es la única referencia honesta.
    """
    try:
        fechas = pd.to_datetime(df[columna_fecha], errors="coerce").dropna()
        if fechas.empty:
            return False
        ultimo_dia = fechas.groupby(fechas.dt.to_period("M")).max().dt.day
        if len(ultimo_dia) < 2:
            return False  # sin historia con qué comparar, no se afirma nada
        tipico = float(ultimo_dia.iloc[:-1].median())
        return bool(float(ultimo_dia.iloc[-1]) < tipico - 5)
    except Exception:
        return False


def _hallazgo(titulo, texto, implicacion, accion, evidencia, tipo, prioridad,
              confianza="Alta", objetivo=None) -> dict:
    return {
        "title": titulo, "finding": texto, "implication": implicacion,
        "action": accion, "evidence": evidencia, "kind": tipo,
        "priority": prioridad, "confidence": confianza,
        "target": objetivo or {},
    }


def _caida_por_segmento(df, schema, dim, metrica, columna_fecha, tabla) -> Optional[dict]:
    if tabla is None or len(tabla) < 2:
        return None
    from .executive import UMBRAL_CAMBIO

    ultimo, previo = tabla.iloc[-1], tabla.iloc[-2]
    activos = previo[previo > 0].index
    if not len(activos):
        return None
    delta = (ultimo - previo).reindex(activos).dropna()
    variacion = delta / previo.reindex(delta.index) * 100
    # Mismo umbral que el veredicto: una variación menor al 1% no es una caída.
    # Antes cualquier baja contaba, y el panel decía "los mayores retrocesos
    # son R4 y R5" por un -0,5% mientras el veredicto decía "estable".
    caidas = delta[(delta < 0) & (variacion <= -UMBRAL_CAMBIO)].sort_values()
    if caidas.empty:
        return None
    total_caida = float(caidas.sum())
    top = caidas.head(3)
    peso = float(top.sum() / total_caida * 100) if total_caida else 0
    etiqueta_m = _en_prosa(schema, metrica)
    parcial = _periodo_parcial(df, columna_fecha, tabla.index[-1])

    mes_base = _mes(tabla.index[-2])
    evidencia = []
    for nombre, valor in top.items():
        base = float(previo[nombre])
        pct = valor / base * 100 if base else 0
        evidencia.append({"nombre": str(nombre), "valor": _fmt(valor),
                          "detalle": t(
                              "{cambio} frente a {mes} · antes {base}",
                              cambio=_pct(pct),
                              mes=mes_base,
                              base=_fmt(base),
                          )})

    # En un porcentaje o un promedio el "total" del periodo es el promedio de
    # los segmentos: sumar ocho cumplimientos no da ningún número real.
    aditiva = _aditiva(schema, metrica)
    total_previo = float(previo.sum() if aditiva else previo.mean())
    cambio_total = float(ultimo.sum() if aditiva else ultimo.mean()) - total_previo
    pct_total = cambio_total / abs(total_previo) * 100 if total_previo else 0.0
    if peso < 25 and len(caidas) > 5:
        # La caída está repartida. Nombrar tres es dar una pista falsa: aquí
        # el hallazgo es justamente que no hay culpables concretos, y eso
        # cambia la decisión (se revisa el proceso, no el punto).
        return _hallazgo(
            t("Caída generalizada"),
            (
                traducir(
                    "{caen} de {total} cayeron frente a {mes} en {metrica}, y ninguno explica más del {parte} del "
                    "retroceso.",
                    caen=len(caidas),
                    total=len(activos),
                    mes=_mes(tabla.index[-2]),
                    metrica=etiqueta_m,
                    parte=porcentaje(abs(float(caidas.iloc[0] / total_caida * 100)), 0).replace(" %", "%"),
                )
            ),
            t(
                "La caída no viene de unos pocos casos, está repartida. Perseguir nombres uno por uno no "
                "la va a corregir.",
            ),
            t(
                "Buscar la causa común —periodo, precio, disponibilidad, un cambio de proceso— antes de "
                "fijar metas individuales.",
            ),
            evidencia,
            "warning",
            0,
            "Media" if parcial else "Alta",
            {"dimension": dim, "metric": metrica, "view": "evolución reciente"},  # idioma: no
        ) | {"codigo": "caida_generalizada"}
    nombres = _lista([e["nombre"] for e in evidencia])
    retroceso = traducir("El mayor retroceso es" if len(evidencia) == 1 else "Los mayores retrocesos son")
    if pct_total <= -UMBRAL_CAMBIO:
        plantilla = (
            "{nombres} explica el {parte} de la caída de {metrica} frente a {mes} (el total bajó {caida})."
            if len(evidencia) == 1 else
            "{nombres} explican el {parte} de la caída de {metrica} frente a {mes} (el total bajó {caida})."
        )
        texto = traducir(plantilla, nombres=nombres, parte=f"{peso:.0f}%", metrica=etiqueta_m,
                         mes=mes_base, caida=f"{abs(pct_total):.1f}%")
        implicacion = (t(
            "La caída no está repartida: {cantidad} de {total} {verbo}, y la mayor parte del daño viene de "
            "unos pocos. Una medida general no ataca el problema.",
            cantidad=len(caidas),
            total=len(activos),
            verbo=t(_conc(len(caidas), "bajó", "bajaron")),
        ))
    elif pct_total >= UMBRAL_CAMBIO:
        texto = tn(
            len(caidas),
            "El total subió {cambio} frente a {mes}, pero {n} de {total} cayó. {retroceso} {nombres}.",
            "El total subió {cambio} frente a {mes}, pero {n} de {total} cayeron. {retroceso} {nombres}.",
            cambio=f"{pct_total:.1f}%", mes=mes_base, total=len(activos), retroceso=retroceso, nombres=nombres,
        )
        implicacion = (t(
            "El crecimiento global está tapando retrocesos concretos. Sin abrir por segmento, estos casos "
            "no aparecen en ningún indicador.",
        ))
    else:
        texto = tn(
            len(caidas),
            "El total se mantuvo estable ({cambio} frente a {mes}), pero {n} de {total} cayó {umbral} o más. "
            "{retroceso} {nombres}.",
            "El total se mantuvo estable ({cambio} frente a {mes}), pero {n} de {total} cayeron {umbral} o más. "
            "{retroceso} {nombres}.",
            cambio=f"{pct_total:+.1f}%", mes=mes_base, total=len(activos), umbral=f"{UMBRAL_CAMBIO:.0f}%",
            retroceso=retroceso, nombres=nombres,
        )
        implicacion = (t(
            "Un total estable puede esconder segmentos que retroceden compensados por otros que suben. Sin "
            "abrir por segmento, estos casos no aparecen en ningún indicador.",
        ))
    if parcial:
        texto += traducir((" Ojo: el último periodo parece incompleto, así que parte de la caída puede ser solo "
            "eso."))

    peor = str(top.index[0])
    return _hallazgo(
        t("Dónde se concentra la caída"), texto, implicacion,
        t(
            "Empezar por {nombre}: es el mayor retroceso en cifras absolutas. Abrir su detalle y confirmar"
            " si es operación, precio o registro.",
            nombre=peor,
        ),
        evidencia, "warning", 0, "Media" if parcial else "Alta",
        {"dimension": dim, "metric": metrica, "filter_column": dim, "filter_value": peor,
         "view": f"{_etiqueta(schema, dim)}: {peor}"},
    ) | {"periodo_incompleto": parcial}


def _deterioro_sostenido(df, schema, dim, metrica, tabla, columna_fecha=None) -> Optional[dict]:
    if tabla is None:
        return None
    # Un último mes a medias no es «otra baja»: con 18 días de noviembre, cualquiera que bajó en
    # octubre «llevaba tres periodos seguidos a la baja». Se miran los tres últimos COMPLETOS.
    parcial = bool(columna_fecha) and len(tabla) >= 1 and _periodo_parcial(df, columna_fecha, tabla.index[-1])
    a_medias = tabla.index[-1] if parcial else None
    if parcial:
        tabla = tabla.iloc[:-1]
    if len(tabla) < 3:
        return None
    ventana = tabla.iloc[-3:]
    # Con cientos de segmentos, unos cuantos bajan tres veces seguidas por
    # puro azar. Se exige que el segmento pese algo —al menos lo que pesa el
    # segmento típico— para no llenar la alerta de casos irrelevantes que
    # además le quitan credibilidad a los que sí importan.
    piso = float(ventana.iloc[0].median())
    sostenidas = []
    for nombre in ventana.columns:
        v0, v1, v2 = [float(x) for x in ventana[nombre].tolist()]
        # v2 > 0 a propósito: quien terminó en cero no está deteriorándose,
        # se fue. De ese caso habla "Dejaron de registrar", y repetirlo aquí
        # llenaría el panel de tres alertas sobre el mismo nombre.
        if v0 <= 0 or v2 <= 0 or v0 < piso or not (v0 > v1 > v2):
            continue
        pct = (v2 - v0) / v0 * 100
        if pct <= -25:
            sostenidas.append((nombre, v0, v2, pct))
    if not sostenidas:
        return None
    if len(sostenidas) > max(3, len(ventana.columns) * 0.1):
        return None  # si le pasa a tantos, no es una señal sobre nadie en particular
    sostenidas.sort(key=lambda z: z[1] - z[2], reverse=True)
    top = sostenidas[:3]
    evidencia = [{"nombre": str(n), "valor": f"{_fmt(v0)} → {_fmt(v2)}", "detalle": t(
        "{cambio}% en 3 periodos",
        cambio=f"{pct:+.0f}",
    )}
                 for n, v0, v2, pct in top]
    etiqueta_m = _en_prosa(schema, metrica)
    peor = str(top[0][0])
    return _hallazgo(
        t("Deterioro sostenido"),
        (tn(len(evidencia),
            "{nombres} lleva tres periodos seguidos a la baja en {metrica} ({inicio} → {fin})",
            "{nombres} llevan tres periodos seguidos a la baja en {metrica} ({inicio} → {fin})",
            nombres=_lista([e["nombre"] for e in evidencia]), metrica=etiqueta_m,
            inicio=_mes(ventana.index[0]), fin=_mes(ventana.index[-1]))
         + (traducir("; {mes} no cuenta porque va a medias.", mes=_mes(a_medias)) if parcial else ".")),
        t(
            "Tres periodos consecutivos ya no es ruido: es una tendencia. Cuanto más tarde la revisión, "
            "más caro sale corregirla.",
        ),
        t(
            "Revisar {nombre} primero y decidir si se interviene o se acepta la salida. Una caída "
            "sostenida rara vez se corrige sola.",
            nombre=peor,
        ),
        evidencia, "warning", 1,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim, "filter_value": peor,
                  "view": f"{_etiqueta(schema, dim)}: {peor}"},
    )


def _dejaron_de_registrar(df, schema, dim, metrica, columna_fecha, tabla) -> Optional[dict]:
    if tabla is None or len(tabla) < 2:
        return None
    if not _aditiva(schema, metrica):
        return None  # en un promedio, "no aparece" no significa "dejó de operar"
    ultimo, previo = tabla.iloc[-1], tabla.iloc[-2]
    inactivos = previo[(previo > 0) & (ultimo <= 0)].sort_values(ascending=False)
    if inactivos.empty:
        return None
    if _periodo_parcial(df, columna_fecha, tabla.index[-1]):
        return None  # con el mes a medias, media base parecería inactiva
    total = float(inactivos.sum())
    top = inactivos.head(3)
    evidencia = [{"nombre": str(n), "valor": _fmt(v), "detalle": t(
        "su aporte en {mes}",
        mes=_mes(tabla.index[-2]),
    )}
                 for n, v in top.items()]
    etiqueta_m = _en_prosa(schema, metrica)
    if len(inactivos) == 1:
        texto = traducir(
            "{nombre} registró en {antes} y no tiene ninguna actividad en {ahora}. Aportaba {valor} de "
            "{metrica}.",
            nombre=top.index[0],
            antes=_mes(tabla.index[-2]),
            ahora=_mes(tabla.index[-1]),
            valor=_fmt(total),
            metrica=etiqueta_m,
        )
    else:
        texto = traducir(
            "{cantidad} que sí registraron en {antes} no tienen actividad en {ahora}. Sumaban {valor} "
            "de {metrica}.",
            cantidad=len(inactivos),
            antes=_mes(tabla.index[-2]),
            ahora=_mes(tabla.index[-1]),
            valor=_fmt(total),
            metrica=etiqueta_m,
        )
    return _hallazgo(
        t("Dejaron de registrar"), texto,
        t(
            "Una ausencia total no es una caída: o dejaron de operar, o dejaron de reportar. Las dos cosas"
            " requieren acción, pero distinta.",
        ),
        t(
            "Confirmar con {nombres} si es cierre, pausa o un problema de captura de datos.",
            nombres=_lista([e['nombre'] for e in evidencia]),
        ),
        evidencia, "warning", 1,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim,
                  "filter_value": str(top.index[0]), "view": f"{_etiqueta(schema, dim)}: {top.index[0]}"},
    )


def _incumplimiento_de_meta(df, schema, dim, metrica) -> Optional[dict]:
    """Quién no llegó a su meta, medido contra su propia meta.

    Cuando el archivo trae la meta, cualquier otra comparación sobra: es la
    única referencia que el negocio ya definió. Y evita la conclusión falsa
    de siempre —"el mejor es el que más vendió"— que solo mide tamaño: vender
    10 con meta de 4 es mejor desempeño que vender 100 con meta de 200.

    Se mide con `contexto.real_y_meta`, como el resto del panel: una meta repetida en cada fila de su dueño se
    toma UNA vez por dueño y mes (sumarla fila a fila la multiplicaba: «Región 4: 764 M de una meta de 17,2 mil
    M»), y solo en el último mes COMPLETO con meta: un mes a medias contra la meta entera siempre sale corto.
    Sin fecha no hay meses que separar: la meta de cada fila se suma como viene (lo de siempre).
    """
    from .contexto import columna_fecha, real_y_meta_ultimo_mes
    from .performance import columna_meta

    if not dim or dim not in df.columns or metrica == METRICA_CONTEO:
        return None
    fecha = columna_fecha(df, schema)
    periodos = (pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M").dropna()
                if fecha else pd.Series(dtype="period[M]"))
    cuando = ""
    if not periodos.empty:
        rm = real_y_meta_ultimo_mes(df, schema, metrica, dim, limpiar=recortar)
        if rm is None:
            return None
        cuando = traducir("En {mes}, ", mes=_mes(rm['mes'].to_timestamp()))
        resumen = pd.DataFrame({"_valor": rm["real"], "_meta": rm["meta"]})
    else:
        meta = columna_meta(df, schema, metrica)
        if meta is None:
            return None
        x = pd.DataFrame({"_segmento": recortar(df[dim]), "_valor": pd.to_numeric(df[metrica], errors="coerce"),
                          "_meta": pd.to_numeric(df[meta], errors="coerce")}).dropna()
        resumen = x[x["_segmento"].ne("")].groupby("_segmento")[["_valor", "_meta"]].sum()
    resumen = resumen[resumen["_meta"] > 0]
    if len(resumen) < 2:
        return None
    resumen["_cumplimiento"] = resumen["_valor"] / resumen["_meta"] * 100
    resumen = resumen.sort_values("_cumplimiento")
    incumplen = resumen[resumen["_cumplimiento"] < 100]
    if incumplen.empty:
        return None
    faltante = float((incumplen["_meta"] - incumplen["_valor"]).sum())
    peores = incumplen.head(3)
    evidencia = [{"nombre": str(n), "valor": f"{miles(f['_cumplimiento'])}%",
                  "detalle": t(
                      "{real} de una meta de {meta}",
                      real=_fmt(f['_valor']),
                      meta=_fmt(f['_meta']),
                  )}
                 for n, f in peores.iterrows()]
    etiqueta_m = _en_prosa(schema, metrica)
    lider = resumen.index[-1]
    return _hallazgo(
        t("Cumplimiento de meta"),
        (traducir("{fecha}{cantidad} de {total} no llegaron a su meta de {metrica}. Faltaron {falta} en total. El "
             "mejor cumplimiento es {lider}, con {cumplimiento}%.",
             fecha=cuando,
             cantidad=len(incumplen),
             total=len(resumen),
             metrica=etiqueta_m,
             falta=_fmt(faltante),
             lider=lider,
             cumplimiento=miles(resumen.iloc[-1]['_cumplimiento']))),
        t("Medido contra la meta de cada uno y no contra el total, que solo diría quién es más grande."),
        t(
            "Revisar con {nombres} si la meta era alcanzable o si el desempeño se quedó corto. Las dos "
            "cosas se corrigen, pero distinto.",
            nombres=_lista([e['nombre'] for e in evidencia]),
        ),
        evidencia, "warning", 1,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim,
                  "filter_value": str(peores.index[0]), "view": f"{_etiqueta(schema, dim)}: {peores.index[0]}"},
    )


def _rezago_frente_a_la_mediana(df, schema, dim, metrica) -> Optional[dict]:
    aditiva = _aditiva(schema, metrica)
    x = pd.DataFrame({
        "_segmento": recortar(df[dim]),
        "_valor": pd.to_numeric(df[metrica], errors="coerce"),
    }).dropna()
    x = x[x["_segmento"].ne("") & ~x["_segmento"].str.lower().isin(("nan", "<na>"))]
    if x.empty:
        return None
    g = x.groupby("_segmento")["_valor"].sum() if aditiva else x.groupby("_segmento")["_valor"].mean()
    g = g.replace([np.inf, -np.inf], np.nan).dropna()
    if len(g) < 4:
        return None
    mediana = float(g.median())
    if mediana <= 0:
        return None
    etiqueta_m = _en_prosa(schema, metrica)
    if aditiva:
        # En un total, la mitad de la mediana es un corte razonable: los
        # tamaños de segmento varían mucho y esa distancia sí es anómala.
        rezagados = g[g < mediana * 0.5].sort_values()
        if len(rezagados) < 2:
            return None
        brecha = float((mediana - rezagados).sum())
        # Solo vale la pena decirlo si cerrar la brecha mueve el resultado.
        # "2 de 1200 están rezagados" es cierto y no cambia ninguna decisión.
        if brecha < float(g.sum()) * 0.05:
            return None
        texto = traducir(
            "{atras} de {total} están por debajo de la mitad de la mediana ({mediana}) en {metrica}. "
            "Llevarlos a la mediana valdría {brecha}.",
            atras=len(rezagados),
            total=len(g),
            mediana=_fmt(mediana),
            metrica=etiqueta_m,
            brecha=_fmt(brecha),
        )
    else:
        # En un promedio —una calificación, un precio, un porcentaje— pedir la
        # mitad de la mediana no detecta nada: nadie califica 2 cuando el
        # resto califica 4,2. El corte se toma de la dispersión real entre
        # segmentos, así que se adapta a la escala de cada archivo.
        q1, q3 = g.quantile([0.25, 0.75])
        corte = float(mediana - 1.5 * (q3 - q1))
        if not np.isfinite(corte) or corte <= float(g.min()) - 1e-9:
            return None
        rezagados = g[g < corte].sort_values()
        if rezagados.empty:
            return None
        plantilla = (
            ("{nombres} queda claramente por debajo del resto en {metrica}: {valor} frente a una "
                "mediana de {mediana}.")
            if len(rezagados) == 1 else
            ("{nombres} quedan claramente por debajo del resto en {metrica}: {valor} frente a una "
                "mediana de {mediana}.")
        )
        texto = traducir(plantilla, nombres=_lista(rezagados.head(3).index), metrica=etiqueta_m,
                         valor=_fmt(rezagados.iloc[0]), mediana=_fmt(mediana))
    peores = rezagados.head(3)
    evidencia = [{"nombre": str(n), "valor": _fmt(v), "detalle": t(
        "{parte}% de la mediana",
        parte=f"{v/mediana*100:.0f}",
    )}
                 for n, v in peores.items()]
    return _hallazgo(
        t("Rezago frente a la mediana"), texto,
        t(
            "La distancia se mide contra la mediana y no contra el promedio a propósito: el promedio lo "
            "mueve el líder y hace parecer rezagado a medio archivo.",
        ),
        t(
            "Mirar qué tienen en común {nombres} antes de fijarles meta: puede ser tamaño, zona o surtido,"
            " y no desempeño.",
            nombres=_lista([e['nombre'] for e in evidencia]),
        ),
        evidencia, "warning", 2,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim,
                  "filter_value": str(peores.index[0]), "view": f"{_etiqueta(schema, dim)}: {peores.index[0]}"},
    )


def _concentracion(df, schema, dim, metrica) -> Optional[dict]:
    if not _aditiva(schema, metrica):
        return None
    x = pd.DataFrame({
        "_segmento": recortar(df[dim]),
        "_valor": pd.to_numeric(df[metrica], errors="coerce"),
    }).dropna()
    x = x[x["_segmento"].ne("")]
    g = x.groupby("_segmento")["_valor"].sum().sort_values(ascending=False)
    g = g[g > 0]
    if len(g) < 5:
        return None
    total = float(g.sum())
    if total <= 0:
        return None
    acumulado = (g.cumsum() / total)
    cuantos = int((acumulado < 0.8).sum()) + 1
    if cuantos > len(g) * 0.3:
        return None
    top = g.head(3)
    evidencia = [{"nombre": str(n), "valor": _fmt(v), "detalle": t(
        "{parte}% del total",
        parte=f"{v/total*100:.1f}",
    )}
                 for n, v in top.items()]
    etiqueta_m = _en_prosa(schema, metrica)
    return _hallazgo(
        t("Concentración de riesgo"),
        traducir("{cantidad} de {total} concentran el 80% de {metrica}. El primero solo, {lider}.",
            cantidad=cuantos,
            total=len(g),
            metrica=etiqueta_m,
            lider=porcentaje(top.iloc[0] / total * 100, 1).replace(" %", "%")),
        t(
            "Es una fortaleza y una exposición al mismo tiempo: perder uno de esos pocos mueve el "
            "resultado completo.",
        ),
        t(
            "Verificar qué tan estable es la relación con {nombres} y qué pasaría si uno se cae.",
            nombres=_lista([e['nombre'] for e in evidencia]),
        ),
        evidencia, "info", 3,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim,
                  "filter_value": str(top.index[0]), "view": f"{_etiqueta(schema, dim)}: {top.index[0]}"},
    )


def _columna_de_estado(df, schema, dim) -> Optional[tuple]:
    """Una columna de estado y cuáles de sus valores describen algo mal.

    Sirve para los archivos que no tienen nada que sumar: tickets, tareas,
    asistencia, cartera. Ahí el problema no es un número que baja, es una
    fila que dice "Vencido".
    """
    candidatas = list(schema.get("categorical", [])) + list(schema.get("semantic", {}).get("dimensions", []))
    mejor = None
    for c in dict.fromkeys(candidatas):
        if c not in df.columns or c == dim or str(c).startswith("_"):
            continue
        valores = recortar(df[c].dropna())
        valores = valores[valores.ne("")]
        if valores.empty or valores.nunique() > 12:
            continue
        malos = {v for v in valores.unique() if _sin_tildes(v) in ESTADOS_MALOS}
        if not malos:
            continue
        proporcion = float(valores.isin(malos).mean())
        if proporcion < 0.05 or proporcion > 0.9:
            continue  # ni anecdótico ni la norma del archivo
        if mejor is None or proporcion > mejor[2]:
            mejor = (c, malos, proporcion)
    return mejor


def _estados_problematicos(df, schema, dim) -> Optional[dict]:
    hallado = _columna_de_estado(df, schema, dim)
    if hallado is None:
        return None
    columna, malos, proporcion = hallado
    valores = df[columna].astype(str).str.strip()
    marca = valores.isin(malos)
    afectadas = int(marca.sum())
    if afectadas < 3:
        return None
    ordenados = sorted(malos)
    etiquetas = _lista(ordenados)
    # Con muchos estados distintos el título se vuelve una lista larga que no
    # cabe ni se lee; el detalle sigue en el texto del hallazgo.
    titulo = (
        traducir("Estado {estados}: quién concentra", estados=etiquetas)
        if len(ordenados) <= 2
        else traducir("Estados con problema: quién concentra")
    )

    evidencia = []
    peor = None
    if dim and dim in df.columns:
        base = pd.DataFrame({"_segmento": recortar(df[dim]), "_malo": marca})
        base = base[base["_segmento"].ne("")]
        resumen = base.groupby("_segmento")["_malo"].agg(["sum", "count", "mean"])
        # Se compara la TASA, no el total: el segmento más grande siempre
        # tendría más casos, y señalarlo por tamaño no es un hallazgo.
        resumen = resumen[resumen["count"] >= max(5, len(df) * 0.01)]
        resumen = resumen.sort_values("mean", ascending=False)
        if len(resumen) >= 2:
            for nombre, fila in resumen.head(3).iterrows():
                evidencia.append({"nombre": str(nombre), "valor": f"{fila['mean']*100:.0f}%",
                                  "detalle": t(
                                      "{cantidad} de {total}",
                                      cantidad=int(fila['sum']),
                                      total=int(fila['count']),
                                  )})
            peor = str(resumen.index[0])

    texto = traducir("{cantidad} de {total} registros están en estado {estados} ({parte}).",
                cantidad=miles(afectadas),
                total=miles(len(df)),
                estados=etiquetas,
                parte=porcentaje(proporcion * 100, 0).replace(" %", "%"))
    if peor:
        texto += traducir(" La tasa más alta es {nombre}, con {tasa}.",
                     nombre=peor,
                     tasa=porcentaje(resumen.iloc[0]['mean'] * 100, 0).replace(" %", "%"))
    return _hallazgo(
        titulo, texto,
        t(
            "El promedio del archivo esconde a quién le pasa: la tasa por responsable dice si es un "
            "problema general o de unos pocos.",
        ),
        (t("Revisar {nombre} primero: tiene la tasa más alta, no solo más casos.", nombre=peor)
         if peor else t(
             "Revisar los registros en estado {estados} y confirmar si es un problema de proceso o de "
             "registro.",
             estados=etiquetas,
         )),
        evidencia, "warning", 1,
        objetivo=({"dimension": dim, "filter_column": dim, "filter_value": peor,
                   "view": f"{_etiqueta(schema, dim)}: {peor}"} if peor else {"view": "datos"}),  # idioma: no
    )


def _exceso_en_metrica_negativa(df, schema, dim) -> Optional[dict]:
    """Quién está peor en una métrica donde subir es malo (mora, quejas)."""
    if not dim or dim not in df.columns:
        return None
    candidatas = [c for c in schema.get("metrics", []) if c in df.columns and PEOR_SI_SUBE.search(str(c))]
    if not candidatas:
        return None
    metrica = candidatas[0]
    x = pd.DataFrame({
        "_segmento": recortar(df[dim]),
        "_valor": pd.to_numeric(df[metrica], errors="coerce"),
    }).dropna()
    x = x[x["_segmento"].ne("")]
    if x.empty:
        return None
    resumen = x.groupby("_segmento")["_valor"].agg(["mean", "count"])
    resumen = resumen[resumen["count"] >= max(3, len(x) * 0.01)]
    if len(resumen) < 4:
        return None
    tipico = float(resumen["mean"].median())
    if tipico <= 0:
        return None
    resumen = resumen.sort_values("mean", ascending=False)
    if float(resumen.iloc[0]["mean"]) < tipico * 1.5:
        return None  # nadie se sale realmente de la norma
    evidencia = [{"nombre": str(n), "valor": _fmt(f["mean"]),
                  "detalle": t(
                      "{veces}× lo normal · {cantidad} registros",
                      veces=f"{f['mean']/tipico:.1f}",
                      cantidad=int(f['count']),
                  )}
                 for n, f in resumen.head(3).iterrows()]
    etiqueta_m = _en_prosa(schema, metrica)
    peor = str(resumen.index[0])
    return _hallazgo(
        traducir("Exceso en {metrica}", metrica=etiqueta_m),
        (traducir("{nombre} promedia {valor} en {metrica}, {veces} veces lo normal del archivo ({tipico}).",
             nombre=peor,
             valor=_fmt(resumen.iloc[0]['mean']),
             metrica=etiqueta_m,
             veces=f"{resumen.iloc[0]['mean'] / tipico:.1f}",
             tipico=_fmt(tipico))),
        t(
            "En esta métrica el problema es tener más, no menos. La comparación es contra la mediana del "
            "resto, no contra una meta inventada.",
        ),
        t("Empezar por {nombre}: es donde una corrección tiene más recorrido.", nombre=peor),
        evidencia, "warning", 1,
        objetivo={"dimension": dim, "metric": metrica, "filter_column": dim, "filter_value": peor,
                  "view": f"{_etiqueta(schema, dim)}: {peor}"},
    )


def _en_cero(df, schema, dim, metrica) -> Optional[dict]:
    """Filas en cero: sin stock, sin venta, sin horas. Un cero es una decisión."""
    # Se excluyen las métricas donde el cero es un valor legítimo de la escala
    # —una calificación de 0, una edad, un porcentaje— y no una ausencia.
    if metrica == METRICA_CONTEO or _semantica(schema).get(metrica) in {"rating", "percentage", "age"}:
        return None
    valores = pd.to_numeric(df[metrica], errors="coerce")
    validos = valores.dropna()
    if len(validos) < 10:
        return None
    en_cero = validos.eq(0)
    proporcion = float(en_cero.mean())
    if proporcion < 0.1 or proporcion > 0.9:
        return None
    etiqueta_m = _en_prosa(schema, metrica)
    evidencia = []
    peor = None
    if dim and dim in df.columns:
        base = pd.DataFrame({"_segmento": recortar(df[dim]), "_cero": valores.eq(0)}).dropna()
        base = base[base["_segmento"].ne("")]
        resumen = base.groupby("_segmento")["_cero"].agg(["sum", "count", "mean"])
        resumen = resumen[(resumen["count"] >= 3) & (resumen["sum"] > 0)].sort_values("mean", ascending=False)
        if len(resumen) >= 2:
            evidencia = [{"nombre": str(n), "valor": t("{parte}% en cero", parte=f"{f['mean']*100:.0f}"),
                          "detalle": t(
                              "{cantidad} de {total}",
                              cantidad=int(f['sum']),
                              total=int(f['count']),
                          )}
                         for n, f in resumen.head(3).iterrows()]
            peor = str(resumen.index[0])
    return _hallazgo(
        traducir("Registros en cero · {metrica}", metrica=etiqueta_m),
        (traducir("{ceros} de {total} registros tienen {metrica} en cero ({parte}).",
             ceros=miles(int(en_cero.sum())),
             total=miles(len(validos)),
             metrica=etiqueta_m,
             parte=porcentaje(proporcion * 100, 0).replace(" %", "%"))
         + (traducir(" El caso más marcado es {nombre}.", nombre=peor) if peor else "")),
        t(
            "Un cero no es un valor bajo, es una ausencia: agotado, sin operación o sin registrar. "
            "Mezclado con el resto, arrastra hacia abajo cualquier promedio.",
        ),
        (t(
            "Separar los ceros del análisis y confirmar en {nombre} si son reales o falta el dato.",
            nombre=peor,
        )
         if peor else t("Separar los ceros del análisis y confirmar si son reales o falta el dato.")),
        evidencia, "warning", 3,
        objetivo=({"dimension": dim, "metric": metrica, "filter_column": dim, "filter_value": peor,
                   "view": f"{_etiqueta(schema, dim)}: {peor}"} if peor else {"view": "datos"}),  # idioma: no
    )


def _columnas_incompletas(df, schema, dim) -> Optional[dict]:
    """Qué columna está vacía y en qué medida eso invalida el análisis."""
    if not len(df):
        return None
    faltantes = []
    for c in df.columns:
        if str(c).startswith("_") or str(c).startswith("__"):
            continue
        serie = df[c]
        vacio = serie.isna()
        if serie.dtype == object:
            texto = serie.astype(str).str.strip()
            vacio = vacio | texto.eq("") | texto.str.lower().isin({"nan", "none", "null", "-"})
        tasa = float(vacio.mean())
        if tasa >= 0.2:
            faltantes.append((c, tasa, int(vacio.sum())))
    if not faltantes:
        return None
    faltantes.sort(key=lambda z: z[1], reverse=True)
    evidencia = [{"nombre": _etiqueta(schema, c), "valor": t("{parte}% vacío", parte=f"{tasa*100:.0f}"),
                  "detalle": t(
                      "{cantidad} de {total} registros",
                      cantidad=miles(n),
                      total=miles(len(df)),
                  )} for c, tasa, n in faltantes[:3]]
    peor_col, peor_tasa, _ = faltantes[0]
    return _hallazgo(
        t("Datos que faltan"),
        (
            traducir(
                "{columna} está vacía en el {parte} de los registros",
                columna=_etiqueta(schema, peor_col),
                parte=porcentaje(peor_tasa * 100, 0).replace(" %", "%"),
            )
            + (
                traducir(
                    ", y hay {cantidad} columna(s) más en la misma situación.", cantidad=len(faltantes) - 1
                )
                if len(faltantes) > 1
                else "."
            )
        ),
        t(
            "Todo corte o ranking que use esa columna deja fuera esas filas sin avisar, así que el total "
            "por segmento no cuadra con el total del archivo.",
        ),
        t(
            "Decidir qué hacer con las filas sin {columna}: completarlas, excluirlas o reportarlas aparte."
            " Lo que no funciona es ignorarlas.",
            columna=_etiqueta(schema, peor_col),
        ),
        evidencia,
        "warning",
        5,
        objetivo={"view": "calidad"},
    )


def _identificador_repetido(df, schema) -> Optional[dict]:
    """Un identificador que se repite: un cruce mal hecho o un pegado doble.

    No se buscan filas idénticas sin más. En un archivo de pocas columnas
    —sede, asesor, calificación— dos filas iguales aparecen solas y no son
    ningún error; avisarlo sería ruido. En cambio, un número de factura o un
    código de producto repetido no tiene lectura inocente, y ahí sí el total
    de arriba está contando dos veces lo mismo.
    """
    if len(df) < 20:
        return None
    candidatas = [c for c in schema.get("ids", []) if c in df.columns]
    # También sirve cualquier columna que sea casi un identificador de hecho,
    # aunque el encabezado no lo diga.
    # Una cifra (ventas, valor) también tiene casi todos sus valores distintos, y que dos ventas valgan lo mismo no
    # es un pegado doble: las métricas no se infieren como identificador.
    cifras = set(schema.get("metrics", []))
    for c in df.columns:
        if str(c).startswith("_") or c in candidatas or c in set(schema.get("dates", [])) or c in cifras:
            continue
        serie = df[c].dropna()
        if len(serie) >= len(df) * 0.9 and serie.nunique() >= len(serie) * 0.9:
            candidatas.append(c)
    for columna in candidatas:
        valores = recortar(df[columna].dropna())
        valores = valores[valores.ne("")]
        if len(valores) < len(df) * 0.9:
            continue
        # Un identificador de TRANSACCIÓN (factura, radicado) es casi único y unas
        # pocas filas se repiten. El código de una ENTIDAD (punto de venta,
        # asesor) en una tabla con una fila por mes se repite por diseño: 268
        # códigos en 27.000 filas no es un pegado doble, es la forma del archivo.
        if valores.nunique() < len(valores) * 0.5:
            continue
        repetidos = valores[valores.duplicated(keep=False)]
        if repetidos.empty:
            continue
        conteo = repetidos.value_counts()
        sobrantes = int(len(repetidos) - conteo.size)
        if sobrantes < 3 or sobrantes / len(df) < 0.01:
            continue
        evidencia = [{"nombre": str(v), "valor": t(
            "{veces} veces",
            veces=int(n),
        ), "detalle": t("debería aparecer una vez")}
                     for v, n in conteo.head(3).items()]
        return _hallazgo(
            t("Identificador repetido"),
            (
                traducir(
                    "{columna} se repite: {cantidad} valores aparecen más de una vez, {filas} filas de más ({parte}"
                    " del archivo).",
                    columna=_etiqueta(schema, columna),
                    cantidad=miles(conteo.size),
                    filas=miles(sobrantes),
                    parte=porcentaje(sobrantes / len(df) * 100, 1).replace(" %", "%"),
                )
            ),
            t(
                "Un identificador repetido cuenta dos veces lo mismo: infla totales, rankings y "
                "participaciones sin que se note en ningún indicador.",
            ),
            t(
                "Confirmar si es un cruce repetido o si el identificador no es único de verdad. Si es lo "
                "primero, todos los totales están sobreestimados.",
            ),
            evidencia,
            "warning",
            2,
            objetivo={"view": "calidad"},
        )
    return None


def _atipicos_con_nombre(df, schema, dim, anomalias, metrica=None) -> Optional[dict]:
    if anomalias is None or not len(anomalias):
        return None
    a = anomalias[anomalias["tipo"].astype(str).str.contains("Outlier", na=False)]
    if a.empty:
        return None
    # La columna de meta queda fuera: un objetivo mucho más alto que el resto
    # no es un dato sospechoso, es una decisión de negocio, y reportarlo como
    # anomalía manda a "corregir" una meta que está bien puesta.
    from .performance import columna_meta

    meta = columna_meta(df, schema, metrica)
    if meta is not None:
        a = a[a["columna"].astype(str) != str(meta)]
        if a.empty:
            return None
    # Si el indicador que se está analizando tiene atípicos, ese es el que
    # importa: es sobre el que se está decidiendo.
    if metrica and metrica in set(a["columna"].astype(str)):
        a = a[a["columna"].astype(str) == str(metrica)]
    filas = pd.to_numeric(a["fila"], errors="coerce").dropna().astype(int)
    filas = [i for i in filas if i in df.index]
    # Un solo valor atípico no es un hallazgo, es una fila. Con menos de tres
    # no hay nada que priorizar y la alerta ocupa un lugar que le hace falta
    # a otra que sí cambia una decisión.
    if len(filas) < 3:
        return None

    columna = str(a["columna"].value_counts().index[0])
    evidencia, texto_donde = [], ""
    if dim and dim in df.columns:
        nombres = df.loc[filas, dim].astype(str).str.strip()
        conteo = nombres.value_counts()
        top = conteo.head(3)
        concentracion = float(top.sum() / len(filas) * 100)
        evidencia = [{"nombre": str(n), "valor": t(
            "{cantidad} casos",
            cantidad=int(v),
        ), "detalle": t(
            "{parte}% de los atípicos",
            parte=f"{v/len(filas)*100:.0f}",
        )}
                     for n, v in top.items()]
        if concentracion >= 40:
            texto_donde = traducir(" El {parte} está en {nombres}.",
                            parte=porcentaje(concentracion, 0).replace(" %", "%"),
                            nombres=_lista([e['nombre'] for e in evidencia]))

    detalle_mayor = ""
    if columna in df.columns:
        valores = pd.to_numeric(df.loc[filas, columna], errors="coerce").dropna()
        base = pd.to_numeric(df[columna], errors="coerce").dropna()
        if len(valores) and len(base) and float(base.median()) > 0:
            idx = valores.abs().idxmax()
            mayor, mediana = float(valores.loc[idx]), float(base.median())
            quien = traducir(" en {nombre}", nombre=df.loc[idx, dim]) if dim and dim in df.columns else ""
            # Un atípico puede estar muy por DEBAJO de la mediana. Decir
            # "0 veces la mediana" ahí era literalmente falso; la distancia se
            # expresa en la dirección en la que de verdad está.
            if abs(mayor) >= mediana:
                relacion = traducir("{veces} veces la mediana", veces=f"{abs(mayor) / mediana:.0f}")
                corto = t("{veces}× la mediana", veces=f"{abs(mayor)/mediana:.0f}")
            else:
                relacion = traducir("{veces} veces por debajo de la mediana",
                            veces=f"{mediana / max(abs(mayor), 1e-09):.0f}")
                corto = t("{veces}× por debajo", veces=f"{mediana/max(abs(mayor), 1e-9):.0f}")
            detalle_mayor = traducir(" El más extremo es {valor}{grupo}, {relacion} de la columna.",
                            valor=_fmt(mayor),
                            grupo=quien,
                            relacion=relacion)
            evidencia.append({"nombre": t("Valor más extremo"), "valor": _fmt(mayor),
                              "detalle": f"{corto}{quien}"})

    return _hallazgo(
        t("Valores atípicos: dónde están"),
        traducir("{cantidad} valores atípicos en {columna}.{grupos}{extremo}",
            cantidad=miles(len(filas)),
            columna=_etiqueta(schema, columna),
            grupos=texto_donde,
            extremo=detalle_mayor),
        t(
            "Si son errores de captura, están inflando promedios y rankings. Si son reales, son los casos "
            "que más enseñan. Lo que no se puede es dejarlos sin clasificar.",
        ),
        (t(
            "Revisar primero los pocos registros que concentran los atípicos: es donde una corrección "
            "cambia más el resultado.",
        )
         if evidencia else t(
             "Revisar los registros de mayor valor y confirmar si son eventos reales o errores de captura.",
         )),
        evidencia, "warning", 4,
        objetivo={"view": "anomalías"},  # idioma: no
    )


def _errores_de_captura(df, schema, anomalias) -> Optional[dict]:
    """Negativos donde no deberían existir y fechas ilegibles: errores duros."""
    if anomalias is None or not len(anomalias):
        return None
    tipos = anomalias["tipo"].astype(str)
    negativos = anomalias[tipos.str.contains("negativo", case=False, na=False)]
    fechas = anomalias[tipos.str.contains("Fecha", case=False, na=False)]
    evidencia = []
    partes = []
    if len(negativos):
        por_columna = negativos["columna"].value_counts()
        partes.append(traducir("{cantidad} valores negativos", cantidad=miles(len(negativos))))
        evidencia += [{"nombre": _etiqueta(schema, c), "valor": t("{cantidad} negativos", cantidad=int(v)),
                       "detalle": t("revisar signo o devoluciones")} for c, v in por_columna.head(2).items()]
    if len(fechas):
        por_columna = fechas["columna"].value_counts()
        partes.append(traducir("{cantidad} fechas ilegibles", cantidad=miles(len(fechas))))
        evidencia += [{"nombre": _etiqueta(schema, c), "valor": t("{cantidad} sin fecha", cantidad=int(v)),
                       "detalle": t(
                           "esas filas no entran en ninguna tendencia",
                       )} for c, v in por_columna.head(2).items()]
    if not partes:
        return None
    return _hallazgo(
        t("Errores de captura"),
        traducir("El archivo trae {problemas}.", problemas=_lista(partes)),
        t(
            "No son casos límite, son datos que no deberían existir: mientras estén ahí, cualquier total "
            "que los incluya está mal.",
        ),
        t(
            "Corregirlos en el origen. Son pocos y de arreglo mecánico, y arreglarlos mejora todos los "
            "indicadores a la vez.",
        ),
        evidencia, "warning", 5,
        objetivo={"view": "anomalías"},  # idioma: no
    )


def diagnosticar(df: pd.DataFrame, schema: dict, anomalias=None, metrica=None) -> list[dict]:
    """Los hallazgos accionables de este archivo, del más urgente al menos.

    Devuelve lista vacía sin drama cuando el archivo no da para más: un
    catálogo o una lista de referencia no tiene nada que diagnosticar, y
    llenar la pantalla de avisos vacíos es peor que no mostrar ninguno.
    """
    if df is None or not len(df):
        return []
    # Lo claramente mal escrito («Santa Martha») cuenta con su nombre correcto (core/organizar.lectura_corregida).
    from .organizar import lectura_corregida
    df = lectura_corregida(df, schema)[0]
    metricas = schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])
    metricas = [c for c in metricas if c in df.columns]
    if metrica not in metricas and schema.get("metrica_preferida") in metricas:
        metrica = schema["metrica_preferida"]  # la que eligió el usuario manda
    if metrica not in metricas:
        prioridad = ["revenue", "profit", "quantity", "cost", "price", "discount", "tax"]
        sem = _semantica(schema)
        # Una métrica donde subir es malo (días de mora, quejas) no sirve como
        # métrica principal: "la mora cayó 30%" leído como logro sería al revés.
        # Esas tienen su propio detector; aquí se prefiere cualquier otra.
        neutras = [m for m in metricas if not PEOR_SI_SUBE.search(str(m))]
        candidatas = neutras or metricas
        metrica = next((m for p in prioridad for m in candidatas if sem.get(m) == p),
                       candidatas[0] if candidatas else None)

    # Sin ninguna columna numérica, la métrica es contar filas. Es lo que
    # convierte una lista de tickets o de asistencia en algo analizable: los
    # mismos detectores funcionan sobre "cuántos casos" en vez de "cuánto".
    trabajo = df
    if metrica is None:
        trabajo = df.assign(**{METRICA_CONTEO: 1})
        metrica = METRICA_CONTEO

    hallazgos = []
    dim = dimension_operativa(trabajo, schema, metrica)
    fechas = [c for c in schema.get("dates", []) if c in df.columns]

    if dim:
        tabla = None
        if fechas:
            try:
                tabla = _tabla_por_periodo(trabajo, schema, dim, metrica, fechas[0])
            except Exception:
                tabla = None
        temporales = (_caida_por_segmento, _deterioro_sostenido, _dejaron_de_registrar)
        for fn, args in (
            (_caida_por_segmento, (trabajo, schema, dim, metrica, fechas[0] if fechas else None, tabla)),
            (_deterioro_sostenido, (trabajo, schema, dim, metrica, tabla, fechas[0] if fechas else None)),
            (_dejaron_de_registrar, (trabajo, schema, dim, metrica, fechas[0] if fechas else None, tabla)),
            (_incumplimiento_de_meta, (trabajo, schema, dim, metrica)),
            (_estados_problematicos, (trabajo, schema, dim)),
            (_exceso_en_metrica_negativa, (trabajo, schema, dim)),
            (_en_cero, (trabajo, schema, dim, metrica)),
            (_rezago_frente_a_la_mediana, (trabajo, schema, dim, metrica)),
            (_concentracion, (trabajo, schema, dim, metrica)),
        ):
            if tabla is None and fn in temporales:
                continue
            # Con meta declarada, el rezago contra la mediana sobra: compara
            # contra el promedio del grupo en vez de contra el compromiso que
            # cada uno tenía, que es la referencia que sí existe.
            if fn is _rezago_frente_a_la_mediana and any(
                h.get("codigo") == "incumplimiento_de_meta" for h in hallazgos
            ):
                continue
            try:
                encontrado = fn(*args)
            except Exception:
                encontrado = None
            if encontrado:
                encontrado.setdefault("codigo", fn.__name__.removeprefix("_"))
                hallazgos.append(encontrado)
    else:
        # Sin unidad con la que nombrar a nadie, todavía se puede decir qué
        # está mal en el archivo mismo.
        for fn, args in ((_estados_problematicos, (trabajo, schema, None)),
                         (_en_cero, (trabajo, schema, None, metrica))):
            try:
                encontrado = fn(*args)
            except Exception:
                encontrado = None
            if encontrado:
                encontrado.setdefault("codigo", fn.__name__.removeprefix("_"))
                hallazgos.append(encontrado)

    for fn, args in ((_atipicos_con_nombre, (df, schema, dim, anomalias, metrica)),
                     (_identificador_repetido, (df, schema)),
                     (_columnas_incompletas, (df, schema, dim)),
                     (_errores_de_captura, (df, schema, anomalias))):
        try:
            encontrado = fn(*args)
        except Exception:
            encontrado = None
        if encontrado:
            encontrado.setdefault("codigo", fn.__name__.removeprefix("_"))
            hallazgos.append(encontrado)

    hallazgos.sort(key=lambda h: h.get("priority", 99))
    return hallazgos
