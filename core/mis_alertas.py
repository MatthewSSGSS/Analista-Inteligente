"""Alertas a la medida del área: «avísame si un supervisor baja del 90 % de la meta».

Las alertas automáticas (core/alerts, core/profundo) deciden solas qué es raro. Estas las define
quien usa la app, con SU criterio: un umbral de cumplimiento, una caída frente al año pasado,
quien deje de registrar. Se evalúan sobre el mismo análisis a fondo (core/profundo), así que las
cifras son exactamente las que se ven en la app y en el Excel.

Una regla:
    {"id", "nombre", "dimension": columna o "__total__", "indicador", "operador": "<" | ">",
     "umbral": número (los porcentajes como fracción: 0.9 = 90 %), "metrica": solo para el total,
     "activa": bool}

Lo mal escrito («Tunjaa») no dispara alertas: no es otra ciudad, es Tunja escrita mal.
Sin Streamlit: las reglas viven en la memoria del análisis (core/historial).
"""
from __future__ import annotations

from .diagnostics import miles
import re
import uuid
from typing import Optional

import pandas as pd

TOTAL = "__total__"

# indicador → (cómo se lee, tipo: "pct" | "valor" | "marca", columna en la tabla de la dimensión)
INDICADORES = {
    "cumplimiento_mes": ("cumplimiento de la meta del mes", "pct", "cumplimiento_mes"),
    "cumplimiento_acumulado": ("cumplimiento de la meta del año", "pct", "cumplimiento_acumulado"),
    "vs_mes_anterior": ("variación frente al mes anterior", "pct", "vs_mes_anterior"),
    "vs_anio_pasado": ("variación frente al mismo mes del año pasado", "pct", "vs_anio_pasado"),
    "acumulado_vs": ("acumulado del año frente al año pasado", "pct", "acumulado_vs"),
    "participacion": ("participación en el total", "pct", "participacion"),
    "mes": ("valor del mes", "valor", "mes"),
    "dejo": ("deja de registrar", "marca", "dejaron"),
    "cae": ("cae más que el grupo", "marca", "caen"),
    "bajo_meta": ("está bajo la meta 3 meses seguidos", "marca", "bajo_meta"),
}
_PERSONA = re.compile(r"asesor|vendedor|agente|supervisor|jefe|gerente|ejecutiv|promotor|coordinador", re.I)


def nueva_regla(dimension: str, indicador: str, operador: str = "<", umbral: Optional[float] = None,
                metrica: Optional[str] = None, nombre: str = "") -> dict:
    if indicador not in INDICADORES:
        raise ValueError(f"Indicador desconocido: {indicador}")
    if INDICADORES[indicador][1] != "marca" and umbral is None:
        raise ValueError("Falta el umbral.")
    if operador not in {"<", ">"}:
        raise ValueError("El operador es «<» o «>».")
    return {"id": uuid.uuid4().hex[:10], "nombre": nombre.strip(), "dimension": dimension, "indicador": indicador,
            "operador": operador, "umbral": None if umbral is None else float(umbral), "metrica": metrica,
            "activa": True}


def _cifra(valor: float, tipo: str) -> str:
    if tipo == "pct":
        return f"{valor * 100:.1f}%".replace(".", ",")
    a = abs(valor)
    if a >= 1e9:
        return f"{valor / 1e9:.1f} mil M".replace(".", ",")
    if a >= 1e6:
        return f"{valor / 1e6:.1f} M".replace(".", ",")
    return miles(valor)


def describir(regla: dict, etiquetas: Optional[dict] = None, metrica_txt: str = "") -> str:
    """«Cada supervisor con cumplimiento de la meta del mes por debajo de 90,0%»."""
    etiquetas = etiquetas or {}
    nombre, tipo, _ = INDICADORES.get(regla.get("indicador"), (regla.get("indicador"), "valor", None))
    if regla.get("dimension") == TOTAL:
        quien = f"El total de {str(regla.get('metrica') or metrica_txt).lower()}".strip()
    else:
        quien = f"Cada {str(etiquetas.get(regla.get('dimension'), regla.get('dimension'))).lower()}"
    if tipo == "marca":
        frase = f"{quien} que {nombre}"
    else:
        lado = "por debajo de" if regla.get("operador") == "<" else "por encima de"
        frase = f"{quien} con {nombre} {lado} {_cifra(float(regla.get('umbral') or 0), tipo)}"
    return regla.get("nombre") or frase


def _cumple(valor, operador, umbral) -> bool:
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return False
    if pd.isna(v):
        return False
    return v < umbral if operador == "<" else v > umbral


def evaluar(reglas: list[dict], r: dict) -> list[dict]:
    """Qué reglas se disparan con este análisis.

    Una fila por regla: {"regla", "texto" (la regla en palabras), "aplica" (False si el archivo no
    tiene esa dimensión o indicador, con "motivo"), "disparos": [{"segmento", "valor", "cifra"}]}."""
    dims = {i["dimension"]: i for i in r.get("dimensiones") or []}
    etiquetas = {d: i["etiqueta"] for d, i in dims.items()}
    mal_escritos = {(e["columna"], str(e["valor"])) for e in (r.get("calidad") or {}).get("errores") or []}
    tablero = {t["metrica"]: t for t in r.get("tablero") or []}
    principal = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    salida = []
    for regla in reglas or []:
        if not regla.get("activa", True):
            continue
        nombre, tipo, col = INDICADORES.get(regla.get("indicador"), (None, None, None))
        fila = {"regla": regla, "texto": describir(regla, etiquetas, principal["metrica"] if principal else ""),
                "aplica": True, "motivo": "", "disparos": []}
        if nombre is None:
            fila.update(aplica=False, motivo="Indicador desconocido.")
        elif regla.get("dimension") == TOTAL:
            t = tablero.get(regla.get("metrica")) or principal
            if t is None or tipo == "marca" or col == "participacion":
                fila.update(aplica=False, motivo="Ese indicador no aplica al total.")
            else:
                v = t.get(col)
                if v is None:
                    fila.update(aplica=False, motivo=f"Este archivo no da para calcular {nombre}.")
                elif _cumple(v, regla["operador"], float(regla["umbral"])):
                    fila["disparos"].append({"segmento": f"Total · {t['metrica']}", "valor": float(v),
                                             "cifra": _cifra(float(v), tipo)})
        elif regla.get("dimension") not in dims:
            fila.update(aplica=False, motivo=f"Este archivo no tiene la columna «{regla.get('dimension')}».")
        elif tipo == "marca":
            mov = (r.get("movimientos") or {}).get(col) or {}
            # Los detectores no repiten a los miembros de un grupo ya marcado: se cuentan aquí también.
            vistos = []
            for items in mov.values():
                for it in items:
                    for d, miembros in (it.get("incluye") or {}).items():
                        if d == regla["dimension"]:
                            vistos += [(m, f"dentro de {it['segmento']}") for m in miembros]
            vistos += [(it["segmento"], "") for it in mov.get(regla["dimension"], [])]
            for seg, nota in vistos:
                if (regla["dimension"], str(seg)) not in mal_escritos:
                    fila["disparos"].append({"segmento": str(seg), "valor": None, "cifra": nota})
        else:
            tabla = dims[regla["dimension"]]["tabla"]
            if col not in tabla.columns or tabla[col].isna().all():
                fila.update(aplica=False, motivo=f"Este archivo no da para calcular {nombre} por "
                                                 f"{etiquetas[regla['dimension']].lower()}.")
            else:
                for reg in tabla.to_dict("records"):
                    if (regla["dimension"], str(reg["segmento"])) in mal_escritos:
                        continue
                    if _cumple(reg.get(col), regla["operador"], float(regla["umbral"])):
                        fila["disparos"].append({"segmento": str(reg["segmento"]), "valor": float(reg[col]),
                                                 "cifra": _cifra(float(reg[col]), tipo)})
                fila["disparos"].sort(key=lambda d: d["valor"], reverse=regla["operador"] == ">")
        salida.append(fila)
    return salida


def sugerencias(r: dict) -> list[dict]:
    """Reglas típicas para ESTE archivo, listas para agregar con un clic."""
    dims = r.get("dimensiones") or []
    personas = sorted([i for i in dims if _PERSONA.search(f"{i['dimension']} {i['etiqueta']}")], key=lambda i: i["n"])
    # «Avísame si un supervisor baja del 90 %»: el supervisor primero si existe; si no, el nivel más alto.
    personas.sort(key=lambda i: 0 if re.search(r"supervisor", f"{i['dimension']} {i['etiqueta']}", re.I) else 1)
    salida = []
    con_meta = any("cumplimiento_mes" in i["tabla"].columns and i["tabla"]["cumplimiento_mes"].notna().any() for i in dims)
    anual = bool((r.get("contexto") or {}).get("anual"))
    if personas and con_meta:
        salida.append(nueva_regla(personas[0]["dimension"], "cumplimiento_mes", "<", 0.9))
    if personas:
        fina = max(personas, key=lambda i: i["n"])
        salida.append(nueva_regla(fina["dimension"], "dejo"))
    if dims and anual:
        gruesa = min(dims, key=lambda i: i["n"])
        salida.append(nueva_regla(gruesa["dimension"], "vs_anio_pasado", "<", -0.10))
    principal = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    if principal and principal.get("vs_mes_anterior") is not None:
        salida.append(nueva_regla(TOTAL, "vs_mes_anterior", "<", -0.05, metrica=principal["metrica"]))
    for t in r.get("tablero") or []:
        if t.get("derivada") and t.get("peor_si_sube") and t.get("mes") is not None:
            salida.append(nueva_regla(TOTAL, "mes", ">", round(float(t["mes"]) * 1.2, 2), metrica=t["metrica"]))
            break
    return salida


# ── La lectura para la vista (plantilla: conclusión, cifras, lo que saltó, qué hacer) ──
def lectura_alertas(resultados: list[dict], reglas: list[dict], n_sugeridas: int = 0) -> dict:
    """Lo que «🔔 Mis alertas» cuenta arriba, en datos planos (textos con **negrita**):
    {"estado", "titular", "cifras", "saltaron", "sin_novedad", "no_aplican", "acciones"}."""
    activas = [a for a in reglas or [] if a.get("activa", True)]
    disparadas = [x for x in resultados if x["disparos"]]
    casos = sum(len(x["disparos"]) for x in disparadas)
    if not reglas:
        estado = "neutro"
        titular = "Todavía no tienes alertas: crea la primera o agrega una de las sugeridas para este archivo."
    elif disparadas:
        estado = "mal"
        titular = (f"Saltaron **{len(disparadas)} de tus {len(activas)}** alertas, con **{casos} caso"
                   f"{'s' if casos != 1 else ''}** para revisar.")
    else:
        estado = "bien"
        titular = f"Ninguna de tus {len(activas)} alertas saltó: todo dentro de lo que pediste."

    def _quienes(x, n=12):
        partes = [d["segmento"] + (f" ({d['cifra']})" if d.get("cifra") else "") for d in x["disparos"][:n]]
        return ", ".join(partes) + (f" y {len(x['disparos']) - n} más" if len(x["disparos"]) > n else "")

    saltaron = [{"chip": f"{len(x['disparos'])} caso{'s' if len(x['disparos']) != 1 else ''}", "titulo": x["texto"],
                 "texto": _quienes(x), "tono": "mal"} for x in disparadas]
    sin_novedad = [{"chip": "Sin novedad", "titulo": x["texto"], "texto": "", "tono": "bien"}
                   for x in resultados if x["aplica"] and not x["disparos"]]
    no_aplican = [{"chip": "No aplica", "titulo": x["texto"], "texto": x["motivo"], "tono": "neutro"}
                  for x in resultados if not x["aplica"]]
    acciones = []
    for x in disparadas[:5]:
        primeros = [d["segmento"] for d in x["disparos"][:3]]
        acciones.append({"titulo": f"Revisar a {', '.join(primeros)}" + ("…" if len(x["disparos"]) > 3 else ""),
                         "texto": f"Saltó «{x['texto']}».", "tono": "mal",
                         "monto": f"{len(x['disparos'])} caso{'s' if len(x['disparos']) != 1 else ''}"})
    cifras = [{"etiqueta": "Alertas activas", "valor": str(len(activas)), "nota": f"de {len(reglas or [])} creadas",
               "tono": ""},
              {"etiqueta": "Saltaron", "valor": str(len(disparadas)), "nota": "con el análisis de hoy",
               "tono": "mal" if disparadas else ("bien" if reglas else "")},
              {"etiqueta": "Casos", "valor": str(casos), "nota": "personas, zonas o indicadores", "tono": "mal" if casos else ""},
              {"etiqueta": "Sugeridas", "valor": str(n_sugeridas), "nota": "listas para agregar", "tono": ""}]
    return {"estado": estado, "titular": titular, "cifras": cifras, "saltaron": saltaron, "sin_novedad": sin_novedad,
            "no_aplican": no_aplican, "acciones": acciones, "n_saltaron": len(disparadas)}
