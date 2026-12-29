"""Reconoce referencias explícitas de una pregunta a los datos del panel.

Este módulo convierte palabras, nombres de columnas, meses y porcentajes en
entidades estructuradas usando reglas reproducibles, para que el agente pueda
entender la pregunta sin enviar los datos a un servicio de inteligencia artificial.
"""
from dataclasses import dataclass
from datetime import datetime
import re
import unicodedata

import pandas as pd

from .dates import MONTHS


_SIGNOS = "¿?¡!.,;:"
_MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_ABREVIATURAS = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "sept": 9, "set": 9, "oct": 10, "nov": 11,
    "dic": 12,
}
_VALORES_IGNORADOS = {"sin cruce", "vacio", "nan", "none", ""}
_BAJAS = {"baja", "bajar", "bajara", "cae", "caer", "cayera", "menos",
          "reduce", "reducir", "disminuye"}
_BAJAS_INGLES = re.compile(
    r"\b(?:sell(?:s|ing)? less|drop(?:s|ped)?|fall(?:s)?|decrease(?:s|d)?|decline(?:s|d)?|"
    r"reduce(?:s|d)?|lower(?:s|ed)?|less)(?:\s+(?:by|than|to))?\s*$"
)
_MES_COMO_VERBO = {"may", "march", "mar"}

_NOMBRES_EQUIVALENTES = (
    {"producto", "product", "item"}, {"categoria", "category", "categories"},
    {"canal", "channel"}, {"region", "territory", "territories"},
    {"ciudad", "city", "cities"}, {"cliente", "customer", "client"},
    {"tienda", "store", "outlet"}, {"asesor", "vendedor", "sales rep", "salesperson"},
    {"supervisor", "team lead"}, {"jefe", "gerente", "manager"}, {"marca", "brand"},
)




def normalizar(texto) -> str:
    """Pasa a minúsculas, quita tildes y signos externos y deja espacios simples."""
    if texto is None:
        return ""
    texto = unicodedata.normalize("NFKD", str(texto).lower())
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    texto = re.sub(r"[" + re.escape(_SIGNOS) + r"]", " ", texto)
    return " ".join(texto.split())


@dataclass
class Entidades:
    """Referencias detectadas en una pregunta del gerente."""

    valores: list[tuple[str, str]]
    dimensiones: list[str]
    meses: list[pd.Period]
    porcentaje: float | None
    metrica: str | None


def _ignorado(normalizado: str) -> bool:
    """Marcadores («(sin cruce)», «(vacío)») y valores de menos de 3 letras no son entidades."""
    return normalizado.strip("()[] ") in _VALORES_IGNORADOS or len(re.sub(r"\W", "", normalizado)) < 3


def _patron(palabras):
    return re.compile(r"\b" + re.escape(palabras) + r"\b")


def _columnas_valores(df, schema):
    nombres = []
    for grupo in ("categorical", "geography", "ids"):
        for columna in schema.get(grupo, []) or []:
            if columna in df.columns and columna not in nombres:
                nombres.append(columna)
    return [columna for columna in nombres
            if not pd.api.types.is_numeric_dtype(df[columna].dtype)
            and df[columna].nunique(dropna=True) <= 3000]


def _coincidencias_valores(pregunta, df, columnas):
    candidatas = []
    for columna in columnas:
        for valor in df[columna].dropna().unique():
            original = str(valor)
            normalizado = normalizar(original)
            if _ignorado(normalizado):
                continue
            for coincidencia in _patron(normalizado).finditer(pregunta):
                candidatas.append((coincidencia.start(), coincidencia.end(), columna,
                                   original, len(normalizado)))

    # Una frase más específica ocupa primero su posición en la pregunta.
    aceptadas = []
    for inicio, fin, columna, valor, largo in sorted(
            candidatas, key=lambda item: (-item[4], item[0], item[1])):
        if any(inicio < otro_fin and fin > otro_inicio
               for otro_inicio, otro_fin, *_resto in aceptadas):
            continue
        aceptadas.append((inicio, fin, columna, valor, largo))

    # Los nombres de pila solo se usan si esa columna no tuvo valor completo.
    for columna in columnas:
        if any(item[2] == columna for item in aceptadas):
            continue
        comienzos = {}
        for valor in df[columna].dropna().unique():
            original = str(valor)
            normalizado = normalizar(original)
            if _ignorado(normalizado):
                continue
            primera = normalizado.split()[0]
            if len(primera) >= 3:
                comienzos.setdefault(primera, set()).add(original)
        for primera, valores in comienzos.items():
            if len(valores) != 1:
                continue
            for coincidencia in _patron(primera).finditer(pregunta):
                inicio, fin = coincidencia.span()
                if not any(inicio < otro_fin and fin > otro_inicio
                           for otro_inicio, otro_fin, *_resto in aceptadas):
                    aceptadas.append((inicio, fin, columna, next(iter(valores)), len(primera)))

    salida = []
    vistos = set()
    for _inicio, _fin, columna, valor, _largo in sorted(aceptadas, key=lambda item: item[0]):
        clave = (columna, valor)
        if clave not in vistos:
            salida.append(clave)
            vistos.add(clave)
    return salida


def _plurales(palabra):
    return {palabra + "s", palabra + "es"}


def _menciona_columna(pregunta, columna):
    nombre = normalizar(columna)
    formas = {nombre}
    formas.update(next((grupo for grupo in _NOMBRES_EQUIVALENTES if nombre in grupo), ()))
    formas |= {plural for forma in formas for plural in _plurales(forma)}
    if not nombre:
        return False
    ultima = nombre.split()[-1]
    formas.add(ultima)
    formas.update(_plurales(nombre))
    formas.update(_plurales(ultima))
    return any(_patron(forma).search(pregunta) for forma in formas)


def _ultima_fecha(df, schema):
    fechas = schema.get("dates", []) or []
    if not fechas or fechas[0] not in df.columns:
        return None
    serie = pd.to_datetime(df[fechas[0]], errors="coerce").dropna()
    return serie.max() if not serie.empty else None


def _meses_mencionados(pregunta, df, schema):
    ultima_fecha = _ultima_fecha(df, schema)
    ultimo_periodo = ultima_fecha.to_period("M") if ultima_fecha is not None else None
    encontrados = []
    meses = MONTHS | _ABREVIATURAS
    meses_regex = "|".join(sorted(meses, key=len, reverse=True))
    patron = re.compile(r"\b(" + meses_regex + r")\b(?:[\s.-]+(?:de\s+)?(\d{4})|[-'](\d{2}))?\b")
    for coincidencia in patron.finditer(pregunta):
        nombre, anio_largo, anio_corto = coincidencia.groups()
        anio = anio_largo or anio_corto
        mes = meses[nombre]
        inicio = pregunta[:coincidencia.start()].rstrip()
        indica_mes = bool(re.search(r"\b(?:en|de|in|during|for|through|since|from|until)\s*$", inicio))
        if not anio and nombre not in _MESES and (
                nombre in _MES_COMO_VERBO or nombre in _ABREVIATURAS or len(nombre) <= 3
        ) and not (indica_mes or pregunta.strip() == nombre):
            continue
        if anio:
            completo = int(anio) + (2000 if len(anio) == 2 else 0)
            periodo = pd.Period(f"{completo:04d}-{mes:02d}", freq="M")
        elif ultimo_periodo is not None:
            periodo = ultimo_periodo
            while periodo.month != mes:
                periodo -= 1
        else:
            periodo = pd.Period(f"{datetime.now().year:04d}-{mes:02d}", freq="M")
        encontrados.append((coincidencia.start(), periodo))

    relativas = ((r"\b(?:este mes|mes actual|mes en curso|this month|current month)\b", 0),
                 (r"\b(?:mes pasado|mes anterior|last month|previous month)\b", -1))
    if ultimo_periodo is not None:
        for expresion, desplazamiento in relativas:
            for coincidencia in re.finditer(expresion, pregunta):
                encontrados.append((coincidencia.start(), ultimo_periodo + desplazamiento))
    salida = []
    for _posicion, periodo in sorted(encontrados, key=lambda item: item[0]):
        if periodo not in salida:
            salida.append(periodo)
    return salida


def _porcentaje(pregunta):
    patron = re.compile(r"(?<![\w.])([+-]?\d+(?:[,.]\d+)?)\s*(?:%|por\s+ciento\b|per\s*cent\b)")
    encontrado = None
    for coincidencia in patron.finditer(pregunta):
        numero = float(coincidencia.group(1).replace(",", ".")) / 100
        prefijo = pregunta[:coincidencia.start()].rstrip()
        anterior = re.search(r"([a-z]+|-)\s*$", prefijo)
        sufijo = pregunta[coincidencia.end():].lstrip()
        baja = ((anterior and anterior.group(1) in _BAJAS) or _BAJAS_INGLES.search(prefijo)
                or re.match(r"^(?:less|lower)\b", sufijo))
        if coincidencia.group(1).startswith("-") or (baja and not coincidencia.group(1).startswith("+")):
            numero = -abs(numero)
        encontrado = numero
        break
    return encontrado


def entender(pregunta: str, df: pd.DataFrame, schema: dict) -> Entidades:
    """Reconoce valores, dimensiones, meses, cambios porcentuales y métricas."""
    texto = normalizar(pregunta)
    columnas = _columnas_valores(df, schema)
    valores = _coincidencias_valores(texto, df, columnas)

    # Dimensiones = columnas por las que se agrupa: ni las cifras ni las fechas.
    no_dimension = set(schema.get("metrics", []) or []) | set(schema.get("dates", []) or [])
    dimensiones = []
    for columna in df.columns:
        if columna not in no_dimension and _menciona_columna(texto, columna):
            dimensiones.append(columna)

    metrica = next((columna for columna in schema.get("metrics", []) or []
                    if columna in df.columns and _menciona_columna(texto, columna)), None)
    return Entidades(valores, dimensiones, _meses_mencionados(texto, df, schema),
                     _porcentaje(str(pregunta).lower()), metrica)
