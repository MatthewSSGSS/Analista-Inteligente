"""Las lecturas de la fase 2 conservan los datos al cambiar el idioma."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from numbers import Real
import re

import pandas as pd

from idioma_test import archivo, check, recorrer
from core.anio_vs_anio import comparar_tabla
from core.como_vamos import como_vamos
from core.contexto import contraste_meta
from core.cuadro_comparativo import base_de_comparacion, cuadro_comparativo
from core.dashboard_engine import build_dashboard
from core.forecast import lectura_proyeccion
from core.idioma import en_idioma
from core.inicio import lo_que_tienes_que_saber
from core.loader import load_workbook
from core.mis_alertas import evaluar, lectura_alertas, nueva_regla
from core.profundo import analisis_profundo
from core.resumen_dia import lectura_del_avance, metas_disponibles, resumen_del_dia
from herramientas.textos_sin_traducir import limpio

_ESPANOL = re.compile(
    r"[áéíóúñü¿¡]|\b(?:de|la|los|las|que|del|meta|mes|cierra|faltan|avance|comparar|"
    r"registros|hoja|promedio|archivo|cumplimiento|anterior|sugeridas|cierre|pronóstico|"
    r"cae|caen|crece|crecen|sube|baja|subida|contrario|hacer|vendió|clientes|cada|con|sin|por|más|menos)\b|\bfrente a\b",
    re.IGNORECASE,
)
_VISTAS = {
    "Inicio", "🧭 Tablero del mes", "📆 Avance del mes", "🔔 Mis alertas",
    "🔮 Proyección", "📊 Cómo va cada uno",
}
# Identificadores del motor y claves de protocolo que viajan junto con los datos del gráfico.
_ESTADOS = {
    "alerta", "bien", "mal", "neutro", "cerrado", "calendario", "historico", "habiles_lv",
    "habiles_ls", "bueno", "medio", "malo", "baja", "alta", "media", "valor", "marca",
    "meta", "sin_meta", "real", "actual", "anterior", "en_curso", "mes", "anio", "futuro",
    "✅ Al día", "🟡 Cerca", "🔴 Atrasado", "⚪ Sin meta", "tablero", "equipo", "porque",
    "cierre", "jugadas", "barras", "curva", "progreso", "movimientos", "tendencia", "suavizado",
    "estacional", "proyeccion", ">= ", "<", ">", "suma", "desconocido",
}


def _hoja():
    return load_workbook(archivo())["sheets"]["Sales"]


def _recorrer(valor, ruta=()):
    """Enumera hojas de la estructura con su ruta, incluso dentro de DataFrames."""
    if isinstance(valor, pd.DataFrame):
        for columna, serie in valor.items():
            yield from _recorrer(serie, (*ruta, columna))
    elif isinstance(valor, pd.Series):
        for i, dato in enumerate(valor):
            yield from _recorrer(dato, (*ruta, i))
    elif isinstance(valor, Mapping):
        for clave, dato in valor.items():
            yield from _recorrer(dato, (*ruta, clave))
    elif isinstance(valor, (tuple, list)):
        for i, dato in enumerate(valor):
            yield from _recorrer(dato, (*ruta, i))
    else:
        yield ruta, valor


def _cifras(lecturas):
    return {ruta: "NaN" if pd.isna(valor) else valor for ruta, valor in _recorrer(lecturas)
            if isinstance(valor, (Real, date, pd.Period))}


def _datos(df):
    return sorted({*map(str, df.columns), *(
        str(v) for columna in df.select_dtypes(exclude="number") for v in df[columna].dropna().unique()
    )}, key=len, reverse=True)


def _espanol(textos, datos):
    hallados = set()
    patron = re.compile("|".join(r"(?<!\w)" + re.escape(dato) + r"(?!\w)" for dato in datos if len(dato) > 1),
                        re.IGNORECASE)
    for bruto in textos:
        # «Español» es el nombre propio del idioma; «sube», «baja» y «cae» solos son estados internos del motor.
        if bruto in {"Español", "sube", "baja", "cae"}:
            continue
        texto = limpio(bruto)
        sin_datos = patron.sub(" ", texto)
        if _ESPANOL.search(sin_datos):
            hallados.add(texto)
    return sorted(hallados)


def _lecturas(df, perfil, parcial=True):
    schema = perfil["schema"]
    metrica, fecha, dimension = "Revenue", "Date", "Region"
    if not parcial:
        # La última fecha del archivo cae en el último día de julio.
        df = df.copy()
        ultimo = df[fecha].max()
        df.loc[df[fecha] == ultimo, fecha] = ultimo + pd.offsets.MonthEnd(0)
    metas, _, _ = metas_disponibles(df, schema, metrica, fecha)
    dashboard = build_dashboard(df, perfil)
    avance = como_vamos(df, fecha, metrica, metas, dimension)
    tablero = resumen_del_dia(df, schema, dashboard, metas, metrica, dimension, _cv=avance)
    cuadro = cuadro_comparativo(df, schema, dimension, metrica)
    reglas = [nueva_regla(dimension, "cumplimiento_mes", "<", 1.0)]
    # El id identifica a la regla, que es la misma al cambiar de idioma.
    reglas[0]["id"] = "r20"
    alertas = evaluar(reglas, analisis_profundo(df, schema, metrica))
    return {
        "tablero": tablero, "avance": avance, "lectura_avance": lectura_del_avance(avance, metrica),
        "anio": comparar_tabla(df, schema, metrica, metas, dimension),
        "proyeccion": lectura_proyeccion(df, schema, metrica, metas),
        "cuadro": cuadro, "base_cuadro": base_de_comparacion(cuadro),
        "inicio": lo_que_tienes_que_saber(tablero, dashboard),
        "alertas": lectura_alertas(alertas, reglas),
    }


def motores():
    hoja = _hoja()
    df, perfil = hoja["processed"], hoja["profile"]
    for parcial in (True, False):
        with en_idioma("es"):
            es = _lecturas(df, perfil, parcial)
        with en_idioma("en"):
            en = _lecturas(df, perfil, parcial)
        check(f"Cifras y fechas idénticas (parcial={parcial})", _cifras(es) == _cifras(en))
        textos = (v for ruta, v in _recorrer(en) if isinstance(v, str) and v not in _ESTADOS and ruta[-1] != "grain")
        pendientes = _espanol(textos, _datos(df))
        check(f"Cero español en las lecturas (parcial={parcial}): {pendientes}", not pendientes)
    check("Titular inglés del mes cerrado", en["tablero"]["titular"] == "July 2026 closed at 81% of goal.")
    check("Titular inglés de año contra año", en["anio"]["titular"] ==
          "2026 is at 75% of goal (Jan–Jul), above 70% in 2025.")
    check("Titular inglés de proyección", en["proyeccion"]["titular"] == "August 2026 is forecast at ≈ **22.2K**, 1% below July 2026.")
    with en_idioma("en"):
        contraste = contraste_meta(pd.Series({"North": 100, "South": 15}),
                                   pd.Series({"North": 200, "South": 10}))
    check("Contraste inglés de meta", contraste["texto"] ==
          "**South** leads at 150% of goal (15 of 10). **North** sells more (100), but is at **50%** of goal (200).")


def pantallas():
    datos = _datos(_hoja()["processed"]) + ["Trading.xlsx", "Sales", "Sample"]
    vistas = set()
    for vista, textos in recorrer("en", comprobar=False, solo_lecturas=True):
        if vista in _VISTAS:
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{vista} en inglés: {pendientes}", not pendientes)
    check("Las seis vistas se ejecutaron sin excepciones", vistas == _VISTAS)


if __name__ == "__main__":
    motores()
    pantallas()
