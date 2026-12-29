"""Varios archivos → una sola base para analizar, lleguen como lleguen.

El área de analítica no trabaja con UN Excel: arma su informe con varios.
Las ventas de cada mes (o de cada canal) vienen en archivos separados, la
estructura —qué asesor está con qué supervisor y en qué región— en otro, los
puntos o productos en otro, y las metas en otro más. El informe se hacía a
mano: copiar y pegar los meses uno debajo del otro, BUSCARV para traer el
supervisor y la región, otra tabla dinámica para cruzar con las metas.

Este módulo hace ese trabajo sin suponer ninguna empresa ni ningún esquema
(hoy un operador de telefonía, mañana una aerolínea o una fábrica):

1. **Qué es cada tabla.** Por su forma y su nombre, cada hoja de cada archivo
   es una de tres cosas:
   - *movimientos* (resultados: ventas, altas, despachos, gastos…): tiene
     cifras que se suman y casi siempre una fecha o un periodo;
   - *metas* (presupuesto, objetivo, cuota): cifras de lo que se esperaba
     lograr, por alguien y por mes;
   - *maestro* (estructura, catálogo, listado de puntos o personas): una fila
     por código o nombre con sus datos (supervisor, región, categoría…).
   Una hoja que es el resumen de otra del mismo archivo no se suma dos veces.
2. **Los pedazos de una misma tabla se apilan.** «Ventas octubre.xlsx» y
   «Ventas noviembre.xlsx» son la misma tabla: se ponen una debajo de la
   otra. Si un archivo no trae fecha, el periodo se toma de su nombre
   («Corte 18-11-2026», «NOV-26», «202611»). Un mes que viene en dos archivos
   (el acumulado a octubre y el de octubre) se toma una sola vez —del archivo
   que lo trae más completo— y se dice.
3. **Los maestros se cruzan por los valores**, no por el nombre de la
   columna: «Cod Asesor» en las ventas y «Cédula» en la estructura son la
   misma llave si sus valores coinciden. Un código como número en un archivo
   y como texto con ceros a la izquierda en otro es el mismo código. Lo que
   no cruza se dice con nombre y cifra («14 códigos, el 3 % de las ventas,
   no están en Estructura»), nunca se borra en silencio. Los maestros se
   encadenan: el punto trae al asesor y el asesor trae al supervisor.
4. **Las metas se unen al real en el grano en que se fijaron** (por asesor y
   mes, por región, una total…), y se reconoce qué cifra mide cada meta (por
   el nombre y por la escala). Quien tiene meta y no vendió aparece con cero;
   quien vendió sin meta se avisa.

El resultado es un libro con la misma forma que `core/loader.load_workbook`
(«Consolidado», «Metas vs real», los maestros), así que todo el panel
—filtros, Inicio, A fondo, Exportar— trabaja sobre él sin saber que vino de
varios archivos. «📍 Cómo vamos» (`core/como_vamos.py`) usa además las metas
tal como se fijaron.

Sin Streamlit: recibe libros ya leídos por `core/loader.load_workbook`.
"""
from __future__ import annotations

from .idioma import aviso, t as traducir

from .diagnostics import miles
import re
import unicodedata
from collections import Counter
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd

from .abreviaturas import nombre_legible, nombre_para_buscar
from .dates import MONTHS, extract_year_hint
from .encabezados import BAJA_INGLES, CUMPLIMIENTO_INGLES, META_INGLES, palabras_ingles
from .estructura import clave
from .explorador import columna_fecha
from .numeric import numeric_valid
from .performance import META_RE, PALABRAS_VENTA

# ── Roles de una tabla ─────────────────────────────────────────────────────
HECHOS, METAS, MAESTRO, APARTE, IGNORAR = "hechos", "metas", "maestro", "aparte", "ignorar"
ROLES = [HECHOS, METAS, MAESTRO, APARTE, IGNORAR]
ETIQUETA_ROL = {
    HECHOS: "📈 Movimientos / resultados",
    METAS: "🎯 Metas / presupuesto",
    MAESTRO: "📇 Maestro (estructura, catálogo)",
    APARTE: "📄 Movimientos, en hoja aparte",
    IGNORAR: "🚫 No usar",
}

HOJA_BASE = "Consolidado"
HOJA_METAS = "Metas vs real"
COLUMNA_ARCHIVO = "Archivo de origen"  # idioma: no
COLUMNA_FUENTE = "Fuente"
COLUMNA_FECHA = "Fecha"
SIN_CRUCE = "(sin cruce)"
CONTEO = "Registros"           # cuando la meta es de cantidad de filas (altas, visitas…)

UMBRAL_CRUCE = 0.5             # parte de las filas que debe encontrar su dato en el maestro
UMBRAL_LLAVE = 0.9             # valores distintos / filas para ser la llave de un maestro
UMBRAL_MISMA_TABLA = 0.5       # columnas compartidas para ser pedazos de la misma tabla

_NOMBRE_METAS = re.compile(r"\bmeta|objetivo|presup|ppto|cuota|" + palabras_ingles(META_INGLES))
_NOMBRE_MAESTRO = re.compile(r"maestr|estructura|catalog|listado|directorio|planta|nomina|homolog|equivalen|"
                             r"jerarq|organigrama|\bbase de (asesor|client|punto|product|vendedor|tienda)|"
                             + palabras_ingles("masters?|lookup|directory|roster|reference table|hierarchy"))
_PORCENTAJE = re.compile(r"%|cumpl|\bcump\b|porc|ratio|tasa|particip|promedio|\bprom\b|precio|ticket|"
                         + palabras_ingles(CUMPLIMIENTO_INGLES + "|average|unit price"))
_NOMBRE_LLAVE = re.compile(r"\bcod|codigo|cedula|\bcc\b|\bnit\b|\bid\b|identific|documento|\bsku\b|referencia")
_VACIAS = {"de", "del", "la", "el", "los", "las", "y", "en", "por", "a", "al"}  # idioma: no


# ── Normalización ─────────────────────────────────────────────────────────
def _norm(texto) -> str:
    s = unicodedata.normalize("NFKD", str(texto))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = re.sub(r"[_\-./]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def canon(columna) -> str:
    """La forma comparable de un encabezado: «COD_ASESOR», «Cód. asesor» y
    «Código del asesor» son la misma columna."""
    palabras = [p for p in _norm(nombre_legible(columna)).split() if p not in _VACIAS]
    return " ".join(palabras) or _norm(columna)


def _palabras(texto) -> set:
    return {p for p in re.findall(r"[a-zñ0-9]+", _norm(nombre_legible(texto))) if p not in _VACIAS and len(p) > 1}


# ── Periodo en el nombre del archivo ──────────────────────────────────────
_MESES = {mes: n for mes, n in MONTHS.items() if len(mes) > 4 or mes in {"june", "july"}}
_MESES_CORTOS = {mes: n for mes, n in MONTHS.items() if mes not in _MESES}
_MESES_CORTOS["set"] = 9


def periodo_de_nombre(*textos) -> Optional[tuple]:
    """(fecha, «dia» | «mes») que nombra un archivo u hoja, o None.

    «Corte 18-11-2026» → (2026-11-18, día): los datos llegan hasta ese día.
    «Ventas noviembre 2026», «NOV-26», «2026_11», «202611» → (2026-11-01, mes).
    Un mes sin año toma el año que se nombre en cualquiera de los textos; si
    no hay ninguno, el más reciente en que ese mes ya empezó.
    """
    completo = " ".join(str(t) for t in textos if t)
    if not completo.strip():
        return None
    texto = re.sub(r"\.(xlsx|xlsm|xlsb|xls|csv)\b", " ", completo, flags=re.I)
    # Fecha completa: 18-11-2026, 18/11/26, 2026-11-18
    m = re.search(r"(?<!\d)(20\d{2})[-_./](\d{1,2})[-_./](\d{1,2})(?!\d)", texto)
    if m:
        try:
            return pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3))), "dia"
        except ValueError:
            pass
    m = re.search(r"(?<!\d)(\d{1,2})[-_./](\d{1,2})[-_./](20\d{2}|\d{2})(?!\d)", texto)
    if m:
        anio = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
        try:
            return pd.Timestamp(anio, int(m.group(2)), int(m.group(1))), "dia"
        except ValueError:
            pass
    # Año y mes en números: 2026-11, 2026_11, 202611, 11-2026
    m = re.search(r"(?<!\d)(20\d{2})[-_. ]?(0[1-9]|1[0-2])(?!\d)", texto)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1), "mes"  # idioma: no
    m = re.search(r"(?<!\d)(0?[1-9]|1[0-2])[-_. ](20\d{2})(?!\d)", texto)
    if m:
        return pd.Timestamp(int(m.group(2)), int(m.group(1)), 1), "mes"  # idioma: no
    # Mes con nombre
    plano = _norm(texto)
    anio = extract_year_hint(plano)
    for token in re.finditer(r"([a-z]+)\s*(\d{2}(?!\d))?", plano):
        palabra, dos = token.group(1), token.group(2)
        mes = _MESES.get(palabra)
        if mes is None and palabra in _MESES_CORTOS and (anio or dos):
            mes = _MESES_CORTOS[palabra]
        if mes is None:
            continue
        a = anio
        if a is None and dos and 15 <= int(dos) <= 60:
            a = 2000 + int(dos)
        if a is None:
            hoy = pd.Timestamp.today()
            a = hoy.year if mes <= hoy.month else hoy.year - 1
        return pd.Timestamp(int(a), mes, 1), "mes"  # idioma: no
    return None


_HOJA_GENERICA = re.compile(r"^(hoja|sheet|data|datos|base|bd|export|reporte|report|tabla|table|csv|consulta)\s*\d*$")


def _nombre_propio(t: dict) -> str:
    """Lo que nombra a una tabla: su hoja, si el archivo tiene varias y la hoja
    dice algo («Devoluciones»); si no, el archivo."""
    if "›" in str(t.get("id", "")) and not _HOJA_GENERICA.match(_norm(t["hoja"])):
        return str(t["hoja"])
    return str(t["archivo"])


def _nombre_de_grupo(archivo: str, hoja: str = "") -> str:
    """«Ventas noviembre 2026.xlsx» → «Ventas»: el nombre sin el periodo."""
    base = re.sub(r"\.(xlsx|xlsm|xlsb|xls|csv)$", "", str(archivo), flags=re.I)
    palabras = re.split(r"[\s_\-.]+", base)
    fuera = set(_MESES) | set(_MESES_CORTOS) | {"corte", "al", "a", "de", "del", "mes", "acumulado", "acum",  # idioma: no
                                                 "final", "v", "version", "copia", "copy"}
    limpias = [p for p in palabras if p and not re.fullmatch(r"\d+", p) and _norm(p) not in fuera]
    nombre = " ".join(limpias).strip() or base
    return nombre[:40]


# ── Inventario: cada hoja de cada archivo ─────────────────────────────────
def _numericas(df: pd.DataFrame, schema: dict) -> list:
    ids = set(schema.get("ids", [])) | set(schema.get("dates", []))
    salida = []
    for c in schema.get("metrics", []):
        if c in df.columns and c not in ids:
            salida.append(c)
    return salida


def _dimensiones(df: pd.DataFrame, schema: dict) -> list:
    fechas = set(schema.get("dates", []))
    metricas = set(_numericas(df, schema))
    marcadas = set(schema.get("ids", [])) | set(schema.get("categorical", [])) | set(schema.get("text", [])) \
        | set(schema.get("geography", []))
    return [c for c in df.columns if c in marcadas and c not in fechas and c not in metricas]


def _es_meta(columna) -> bool:
    return bool(META_RE.search(_norm(nombre_para_buscar(columna))))


def _es_porcentaje(columna, serie: pd.Series) -> bool:
    if _PORCENTAJE.search(_norm(nombre_para_buscar(columna))):
        return True
    v = pd.to_numeric(serie, errors="coerce").dropna()
    return bool(len(v) >= 5 and v.between(0, 1.5).mean() > 0.97 and (v % 1 != 0).mean() > 0.5)


def _meses_en_columnas(df: pd.DataFrame) -> list:
    from visualization.charts import month_columns
    return month_columns(df)


def _llave(df: pd.DataFrame, dims: list, schema: dict) -> Optional[str]:
    """La columna que identifica cada fila de un maestro (código, cédula o nombre único)."""
    mejor = None
    ids = set(schema.get("ids", []))
    for c in dims:
        serie = df[c].dropna()
        if len(serie) < 2:
            continue
        claves = [clave(v) for v in serie.unique()]
        distintos = len({k for k in claves if k is not None})
        if distintos < 2:
            continue
        unicidad = distintos / max(len(serie), 1)
        if unicidad < UMBRAL_LLAVE:
            continue
        puntaje = (unicidad, 1 if (c in ids or _NOMBRE_LLAVE.search(_norm(c))) else 0, distintos)
        if mejor is None or puntaje > mejor[0]:
            mejor = (puntaje, c)
    return mejor[1] if mejor else None


def _rol_sugerido(t: dict) -> tuple[str, str]:
    df, schema = t["df"], t["schema"]
    nombre = _norm(f"{t['archivo']} {t['hoja']}")
    numericas = t["numericas"]
    metas = [c for c in numericas if _es_meta(c)]
    reales = [c for c in numericas if c not in metas and not _es_porcentaje(c, df[c])]
    t["metas_cols"], t["reales"] = metas, reales
    if str(t["hoja"]).startswith("Gráfico · "):
        return IGNORAR, aviso("son los números de un gráfico del archivo: repiten datos de otra hoja")
    if t.get("oculta"):
        return IGNORAR, aviso("es una hoja oculta en Excel (suelen ser hojas de trabajo)")
    if df.empty or not len(df.columns):
        return IGNORAR, aviso("no trae datos")
    if metas and not reales:
        return METAS, aviso('trae {columnas} y ningún resultado', columnas=', '.join(f'«{c}»' for c in metas[:3]))
    if _NOMBRE_METAS.search(nombre) and not metas and (reales or t["meses_cols"]):
        return METAS, aviso("el archivo o la hoja se llama de metas o presupuesto")
    if reales and (t["fecha"] or t["periodo"] or t["meses_cols"]):
        extra = aviso(" (y su meta)") if metas else ""
        cuando = aviso('fecha en «{columna}»', columna=t['fecha']) if t["fecha"] else (
            aviso("el periodo está en el nombre") if t["periodo"] else aviso("los meses vienen en columnas"))
        return HECHOS, aviso('trae cifras{meta} ({cifras}) y {tiempo}',
                           meta=extra,
                           cifras=', '.join(f'«{c}»' for c in reales[:3]),
                           tiempo=cuando)
    if (t["fecha"] and not reales and t["filas"] >= 20 and not _NOMBRE_MAESTRO.search(nombre)
            and pd.to_datetime(df[t["fecha"]], errors="coerce").nunique() >= 3):
        return HECHOS, aviso('cada fila es un registro con fecha («{columna}»): se cuentan (altas, visitas, pedidos…)',
                           columna=t['fecha'])
    if t["llave"] and (not reales or _NOMBRE_MAESTRO.search(nombre)):
        return MAESTRO, aviso('una fila por «{columna}» con sus datos', columna=t['llave'])
    if reales:
        return HECHOS, aviso('trae cifras ({columnas}), sin fecha ni periodo',
                           columnas=', '.join(f'«{c}»' for c in reales[:3]))
    if t["dims"]:
        return MAESTRO, aviso("trae datos descriptivos (sin cifras que sumar)")
    return IGNORAR, aviso("no trae cifras ni una columna que sirva para cruzar")


def inventario(libros: list[dict]) -> list[dict]:
    """Una entrada por hoja usable de cada archivo, con su rol sugerido."""
    tablas = []
    for wb in libros:
        archivo = str(wb.get("filename") or "archivo")  # idioma: no
        ocultas = set(wb.get("ocultas") or set())
        hojas = wb.get("sheets") or {}
        visibles = [h for h in hojas if h not in ocultas]
        for hoja, item in hojas.items():
            df = item.get("processed")
            if not isinstance(df, pd.DataFrame):
                continue
            schema = (item.get("profile") or {}).get("schema") or {}
            t = {
                "id": f"{archivo} › {hoja}" if len(hojas) > 1 else archivo,
                "archivo": archivo, "hoja": str(hoja), "df": df, "schema": schema,
                "log": list((item.get("profile") or {}).get("cleaning_log") or []),
                "oculta": hoja in ocultas and bool(visibles),
                "fecha": columna_fecha(df, schema),
                "periodo": periodo_de_nombre(archivo, hoja if len(hojas) > 1 else ""),
                "numericas": _numericas(df, schema),
                "dims": _dimensiones(df, schema),
                "meses_cols": _meses_en_columnas(df) if not columna_fecha(df, schema) else [],
                "filas": len(df),
            }
            t["llave"] = _llave(df, t["dims"], schema)
            t["rol"], t["motivo"] = _rol_sugerido(t)
            t["grupo"] = _nombre_de_grupo(_nombre_propio(t))
            tablas.append(t)
    _marcar_resumenes(tablas)
    return tablas


def _marcar_resumenes(tablas: list[dict]) -> None:
    """Dentro de un mismo archivo, una hoja chica con las mismas cifras que la
    base es su resumen (tabla dinámica, «Dash»): sumarla otra vez duplicaría."""
    por_archivo: dict = {}
    for t in tablas:
        if t["rol"] == HECHOS:
            por_archivo.setdefault(t["archivo"], []).append(t)
    for grupo in por_archivo.values():
        if len(grupo) < 2:
            continue
        base = max(grupo, key=lambda x: x["filas"])
        cifras_base = {canon(c) for c in base["reales"]}
        for t in grupo:
            if t is base:
                continue
            comunes = [c for c in t["reales"] if canon(c) in cifras_base]
            if not comunes or t["filas"] > base["filas"] * 0.2:
                continue
            # Es su resumen solo si suma lo mismo que la base: una hoja chica de
            # devoluciones con su propio «Valor» es otra cosa, no un resumen.
            igual = False
            for c in comunes:
                cb = next(x for x in base["reales"] if canon(x) == canon(c))
                a = float(pd.to_numeric(t["df"][c], errors="coerce").sum())
                b = float(pd.to_numeric(base["df"][cb], errors="coerce").sum())
                if b and abs(a / b - 1) <= 0.02:
                    igual = True
                    break
            if igual:
                t["rol"] = IGNORAR
                t["motivo"] = (aviso('es un resumen de «{tabla}»: suma lo mismo con {filas} filas contra {total}; sumarla otra vez '
                                   'duplicaría',
                                   tabla=base['hoja'],
                                   filas=miles(t['filas']),
                                   total=miles(base['filas'])))


# ── Utilidades de cruce ───────────────────────────────────────────────────
def _mapa_claves(serie: pd.Series) -> pd.Series:
    """La clave comparable de cada fila (calculada una vez por valor distinto)."""
    unicos = serie.dropna().unique()
    mapa = {v: clave(v) for v in unicos}
    return serie.map(mapa)


def _conteo_claves(serie: pd.Series) -> Counter:
    cuenta = Counter()
    for v, n in serie.dropna().value_counts().items():
        k = clave(v)
        if k is not None:
            cuenta[k] += int(n)
    return cuenta


def _nombre_libre(nombre: str, usados) -> str:
    if nombre not in usados:
        return nombre
    i = 2
    while f"{nombre} ({i})" in usados:
        i += 1
    return f"{nombre} ({i})"


def _ejemplos(valores, n: int = 6) -> str:
    lista = [str(v) for v in valores][:n]
    return ", ".join(f"«{v}»" for v in lista) + ("…" if len(valores) > n else "")


def _cifra(v: float) -> str:
    try:
        from .diagnostics import _fmt
        return _fmt(v)
    except Exception:
        return miles(v)


# ── Paso 2: apilar los pedazos de una misma tabla ─────────────────────────
def _a_largo_por_meses(t: dict, nombre_valor: str) -> pd.DataFrame:
    """Meses como columnas (Ene, Feb…) → una fila por elemento y mes."""
    df = t["df"]
    meses = t["meses_cols"]
    anio = extract_year_hint(t["archivo"], t["hoja"]) or (t["periodo"][0].year if t["periodo"] else None) \
        or datetime.now().year
    cols = {c: n for n, c in meses}
    dims = [c for c in t["dims"] if c not in cols]
    largo = df[dims + list(cols)].melt(id_vars=dims, value_vars=list(cols), var_name="_mes", value_name=nombre_valor)
    largo[COLUMNA_FECHA] = [pd.Timestamp(int(anio), int(cols[m]), 1) for m in largo["_mes"]]
    largo[nombre_valor] = numeric_valid(largo[nombre_valor])
    return largo.dropna(subset=[nombre_valor]).drop(columns="_mes")


def _preparar_hechos(t: dict, nombres: dict) -> tuple[pd.DataFrame, Optional[str]]:
    """La tabla con encabezados unificados y una columna de fecha (la suya o la del nombre)."""
    if t["meses_cols"] and not t["fecha"]:
        valor = t["reales"][0] if len(t["reales"]) == 1 else "Valor"
        df = _a_largo_por_meses(t, valor)
        fecha = COLUMNA_FECHA
    else:
        df = t["df"].copy()
        fecha = t["fecha"]
        if fecha is None and t["periodo"]:
            df[COLUMNA_FECHA] = t["periodo"][0]
            fecha = COLUMNA_FECHA
    df = df.rename(columns={c: nombres.get(canon(c), c) for c in df.columns})
    fecha = nombres.get(canon(fecha), fecha) if fecha else None
    df = df.loc[:, ~df.columns.duplicated()]
    return df, fecha


_CONTRARIO = re.compile(r"devolu|anulac|anulad|cancelac|revers|nota(s)? (de )?credito|\bbajas?\b|churn|desconex|"
                        r"retiro|reclam|queja|garantia|perdida|merma" + "|" + palabras_ingles(BAJA_INGLES))


def _misma_tabla(a: dict, b: dict) -> bool:
    # Devoluciones, anulaciones o bajas no son pedazos de las ventas aunque tengan las mismas columnas.
    ra = bool(_CONTRARIO.search(_norm(_nombre_propio(a))))
    rb = bool(_CONTRARIO.search(_norm(_nombre_propio(b))))
    if ra != rb:
        return False
    ca = {canon(c) for c in a["df"].columns}
    cb = {canon(c) for c in b["df"].columns}
    if not ca or not cb:
        return False
    cifras_a, cifras_b = {canon(c) for c in a["reales"]}, {canon(c) for c in b["reales"]}
    if (cifras_a or cifras_b) and not (cifras_a & cifras_b):
        return False
    return len(ca & cb) / len(ca | cb) >= UMBRAL_MISMA_TABLA


def _apilar(grupo: list[dict], nombres: dict, avisos: list) -> tuple[pd.DataFrame, Optional[str], list]:
    """Pone los pedazos uno debajo del otro, con el archivo de origen, y toma
    cada mes una sola vez."""
    partes, fecha_comun, notas = [], None, []
    for t in grupo:
        df, fecha = _preparar_hechos(t, nombres)
        if fecha and fecha_comun is None:
            fecha_comun = fecha
        if fecha and fecha_comun and fecha != fecha_comun:
            if fecha_comun in df.columns:
                df = df.drop(columns=[fecha_comun])
            df = df.rename(columns={fecha: fecha_comun})
        df[COLUMNA_ARCHIVO] = t["id"]
        partes.append(df)
    if fecha_comun:
        partes = _un_mes_una_vez(partes, grupo, fecha_comun, notas)
    tabla = pd.concat(partes, ignore_index=True, sort=False) if partes else pd.DataFrame()
    if len(grupo) > 1:
        archivos = sorted({t["archivo"] for t in grupo})
        notas.insert(0, aviso('{n} tablas de «{nombre}» se pusieron una debajo de la otra ({tablas}): son la misma tabla en '
                            'pedazos.',
                            n=len(grupo),
                            nombre=grupo[0]['grupo'],
                            tablas=_ejemplos(archivos, 4)))
    avisos.extend(notas)
    return tabla, fecha_comun, notas


def _huellas(df: pd.DataFrame, columnas: list) -> Counter:
    """Cada fila como texto comparable (1001 = «0001001», 40000 = 40000.0)."""
    partes = []
    for c in columnas:
        serie = df[c]
        if pd.api.types.is_datetime64_any_dtype(serie):
            partes.append(serie.dt.strftime("%Y-%m-%d").fillna(""))
        elif pd.api.types.is_numeric_dtype(serie):
            partes.append(pd.to_numeric(serie, errors="coerce").round(4).astype(float).astype(str))
        else:
            mapa = {v: (clave(v) or "") for v in serie.dropna().unique()}
            partes.append(serie.map(mapa).fillna(""))
    if not partes:
        return Counter()
    filas = partes[0].astype(str)
    for p in partes[1:]:
        filas = filas + "|" + p.astype(str)
    return Counter(filas.tolist())


def _mismos_datos(a: pd.DataFrame, b: pd.DataFrame, ta: dict, tb: dict) -> bool:
    """¿Dos pedazos del mismo mes son los mismos datos (repetidos o un corte
    más nuevo) o datos distintos que se suman (Norte y Sur)?"""
    cortes = [t["periodo"] and t["periodo"][1] == "dia" and not t["fecha"] for t in (ta, tb)]
    if all(cortes):
        return True     # dos cortes del mismo mes por nombre: «corte 15» y «corte 18»
    comunes = [c for c in a.columns if c in b.columns and c != COLUMNA_ARCHIVO]
    if not comunes or a.empty or b.empty:
        return False
    ha, hb = _huellas(a, comunes), _huellas(b, comunes)
    iguales = sum(min(n, hb[k]) for k, n in ha.items() if k in hb)
    return iguales / min(len(a), len(b)) >= 0.5


def _un_mes_una_vez(partes: list[pd.DataFrame], grupo: list[dict], fecha: str, notas: list) -> list[pd.DataFrame]:
    """Un mes que viene en dos pedazos se toma una vez SI son los mismos datos
    (el acumulado que repite agosto, el mismo archivo subido dos veces, dos
    cortes del mes): del corte más reciente o, si no, del más completo. Si son
    datos distintos del mismo mes (la regional Norte y la Sur), se suman."""
    if len(partes) < 2:
        return partes
    meses = [pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M") for df in partes]
    todos = Counter(m for serie in meses for m in serie.dropna().unique())
    repetidos = [m for m, n in todos.items() if n > 1]
    salida = [df.copy() for df in partes]

    def _orden(i, mes):
        t = grupo[i]
        corte = t["periodo"][0] if (t["periodo"] and t["periodo"][1] == "dia" and not t["fecha"]) else pd.Timestamp.min
        return (corte, int((meses[i] == mes).sum()), i)

    for mes in sorted(repetidos):
        con_mes = sorted([i for i in range(len(partes)) if (meses[i] == mes).any()],
                         key=lambda i: _orden(i, mes), reverse=True)
        quedan: list = []
        for i in con_mes:
            del_i = partes[i][meses[i] == mes]
            igual = next((k for k in quedan if _mismos_datos(del_i, partes[k][meses[k] == mes], grupo[i], grupo[k])), None)
            if igual is None:
                quedan.append(i)
                continue
            salida[i] = salida[i][~(meses[i].reindex(salida[i].index) == mes)]
            notas.append(aviso('{periodo} venía repetido en «{primera}» y en «{segunda}» (los mismos datos): se tomó una sola vez, '
                             'de «{elegida}» ({filas} filas), para no contarlo doble.',
                             periodo=mes.strftime('%m/%Y'),
                             primera=grupo[i]['id'],
                             segunda=grupo[igual]['id'],
                             elegida=grupo[igual]['id'],
                             filas=miles(int((meses[igual] == mes).sum()))))
        if len(quedan) > 1:
            notas.append(aviso('{periodo} viene en {n} archivos con datos distintos ({archivos}): se suman.',
                             periodo=mes.strftime('%m/%Y'),
                             n=len(quedan),
                             archivos=_ejemplos([grupo[k]['id'] for k in quedan], 4)))
    return salida


def _columna_de_conteo(t: dict, avisos: list) -> None:
    """Un registro sin cifras (cada fila es un alta, una visita, un pedido) se
    cuenta: se le agrega una columna con su nombre («Altas») y 1 por fila. Así
    una meta «Meta altas» la reconoce por el nombre, y al juntarlo con otras
    tablas se cuentan solo sus filas, no las de las demás."""
    palabras = [p for p in re.split(r"\s+", t["grupo"]) if p]
    nombre = (palabras[0].capitalize() if palabras and len(palabras[0]) > 2 else CONTEO)
    if nombre in t["df"].columns or canon(nombre) in {canon(c) for c in t["df"].columns}:
        nombre = CONTEO
    t["df"] = t["df"].assign(**{nombre: 1})
    t["reales"] = [nombre]
    t["numericas"] = list(t["numericas"]) + [nombre]
    t["conteo"] = nombre
    avisos.append(aviso('«{tabla}» no trae cifras: cada fila es un registro, así que se agregó «{columna}» = 1 por fila para '
                      'contarlas.',
                      tabla=t['id'],
                      columna=nombre))


# ── Paso 3: cruzar los maestros ───────────────────────────────────────────
def _mejor_cruce(base: pd.DataFrame, base_dims: list, m: dict, ya_usadas: set) -> Optional[dict]:
    """La pareja (columna de la base, llave del maestro) que más filas cruza."""
    mdf = m["df"]
    candidatas_m = []
    for c in m["dims"]:
        serie = mdf[c].dropna()
        if len(serie) < 2:
            continue
        cuenta = _conteo_claves(serie)
        if len(cuenta) < 2 or len(cuenta) / max(len(serie), 1) < 0.8:
            continue
        candidatas_m.append((c, set(cuenta)))
    if not candidatas_m:
        return None
    mejor = None
    for b in base_dims:
        if b not in base.columns:
            continue
        cuenta_b = _conteo_claves(base[b])
        total = sum(cuenta_b.values())
        if total == 0 or len(cuenta_b) < 2:
            continue
        for c, llaves in candidatas_m:
            if (b, m["id"], c) in ya_usadas:
                continue
            cruzan = sum(n for k, n in cuenta_b.items() if k in llaves)
            cobertura = cruzan / total
            distintos = sum(1 for k in cuenta_b if k in llaves)
            if cobertura < UMBRAL_CRUCE or distintos < 2:
                continue
            es_codigo = 1 if (_NOMBRE_LLAVE.search(_norm(c)) or c in set(m["schema"].get("ids", []))) else 0
            puntaje = (round(cobertura, 3), es_codigo, distintos)
            if mejor is None or puntaje > mejor["puntaje"]:
                sin = [(k, n) for k, n in cuenta_b.items() if k not in llaves]
                mejor = {"puntaje": puntaje, "base": b, "llave": c, "cobertura": cobertura,
                         "filas_sin": total - cruzan, "total": total, "sin_cruce": sorted(sin, key=lambda x: -x[1])}
    return mejor


def _valor_por_llave(mdf: pd.DataFrame, llave: str, col: str) -> tuple[pd.Series, int]:
    """El valor de `col` para cada llave del maestro: el más frecuente si la
    llave se repite con valores distintos (y cuántas llaves tenían conflicto)."""
    x = pd.DataFrame({"_k": _mapa_claves(mdf[llave]), "v": mdf[col]}).dropna(subset=["_k", "v"])
    if x.empty:
        return pd.Series(dtype=object), 0
    distintos = x.groupby("_k")["v"].nunique()
    conflictos = int((distintos > 1).sum())
    conteo = x.groupby(["_k", "v"], sort=False).size().reset_index(name="n")
    conteo = conteo.sort_values("n", kind="stable").drop_duplicates("_k", keep="last")
    return conteo.set_index("_k")["v"], conflictos


def _enriquecer(base: pd.DataFrame, base_dims: list, maestros: list[dict], avisos: list) -> tuple[pd.DataFrame, list]:
    """Trae a la base los datos de cada maestro que cruce. Se repite mientras
    haya cruces nuevos: el punto trae al asesor y el asesor trae al supervisor."""
    cruces = []
    pendientes = list(maestros)
    dims = list(base_dims)
    usados: set = set()
    for _ in range(len(maestros) + 1):
        hubo = False
        for m in list(pendientes):
            c = _mejor_cruce(base, dims, m, usados)
            if c is None:
                continue
            pendientes.remove(m)
            hubo = True
            claves_base = _mapa_claves(base[c["base"]])
            agregadas, completadas, renombradas, conflictos = [], [], [], 0
            origen: dict = {}
            for col in m["df"].columns:
                if col == c["llave"] or col not in (set(m["dims"]) | set(m["numericas"])):
                    continue
                valores, conf = _valor_por_llave(m["df"], c["llave"], col)
                conflictos = max(conflictos, conf)
                nuevos = claves_base.map(valores)
                existente = next((b for b in base.columns if canon(b) == canon(col)), None)
                if existente is not None and existente != c["base"]:
                    a, b_ = _conteo_claves(base[existente]), _conteo_claves(m["df"][col])
                    parecidos = len(set(a) & set(b_)) / max(min(len(a), len(b_)), 1)
                    if parecidos >= 0.3:
                        vacias = base[existente].isna() & nuevos.notna()
                        if vacias.any():
                            base.loc[vacias, existente] = nuevos[vacias]
                            completadas.append(existente)
                        continue
                    nombre = _nombre_libre(f"{col} ({m['grupo']})", base.columns)
                    renombradas.append(nombre)
                elif existente == c["base"]:
                    continue
                else:
                    nombre = _nombre_libre(str(col), base.columns)
                if col in m["dims"]:
                    nuevos = nuevos.astype(object).where(nuevos.notna(), SIN_CRUCE if c["cobertura"] < 1 else None)
                base[nombre] = nuevos
                agregadas.append(nombre)
                origen[nombre] = col
                if col in m["dims"]:
                    dims.append(nombre)
            usados.add((c["base"], m["id"], c["llave"]))
            info = {"maestro": m["id"], "grupo": m["grupo"], "columna_base": c["base"], "llave": c["llave"],
                    "cobertura": c["cobertura"], "filas_sin": c["filas_sin"], "total": c["total"],
                    "sin_cruce": c["sin_cruce"][:30], "agregadas": agregadas, "completadas": completadas,
                    "conflictos": conflictos, "origen": origen}
            cruces.append(info)
            frase = (aviso('«{maestro}» se cruzó por «{columna}» = «{llave}»: el {parte} % de las filas encontró su dato',
                         maestro=m['id'],
                         columna=c['base'],
                         llave=c['llave'],
                         parte=format(c['cobertura'] * 100, '.0f')))
            extra = aviso(" y se agregaron {columnas}", columnas=_ejemplos(agregadas, 5)) if agregadas else ""
            avisos.append(aviso("{frase}{extra}.", frase=frase, extra=extra))
            if c["filas_sin"]:
                avisos.append(aviso('{n} valor(es) de «{columna}» no están en «{maestro}» ({filas} filas, el {parte} %): {ejemplos}. '
                                  'Quedan como «{marca}».',
                                  n=len(c['sin_cruce']),
                                  columna=c['base'],
                                  maestro=m['id'],
                                  filas=miles(c['filas_sin']),
                                  parte=format(c['filas_sin'] / c['total'] * 100, '.1f'),
                                  ejemplos=_ejemplos([k for k, _ in c['sin_cruce']]),
                                  marca=SIN_CRUCE))
            if conflictos:
                avisos.append(aviso('En «{maestro}», {n} «{llave}» aparecen más de una vez con datos distintos: se tomó el valor más '
                                  'frecuente de cada uno.',
                                  maestro=m['id'],
                                  n=conflictos,
                                  llave=c['llave']))
        if not hubo:
            break
    for m in pendientes:
        avisos.append(aviso('«{tabla}» no se pudo cruzar: ninguna de sus columnas comparte valores con la base (se revisó por '
                          'código, cédula y nombre). Queda como hoja aparte.',
                          tabla=m['id']))
    return base, cruces


# ── Paso 4: las metas ─────────────────────────────────────────────────────
def _metas_largas(t: dict, nombres: dict) -> tuple[pd.DataFrame, list, Optional[str]]:
    """La tabla de metas con una fila por elemento y mes: (tabla, series, fecha)."""
    df = t["df"]
    numericas = [c for c in t["numericas"] if not _es_porcentaje(c, df[c]) or _es_meta(c)]
    series = [c for c in numericas if _es_meta(c)] or numericas
    if t["meses_cols"] and not t["fecha"]:
        nombre = series[0] if len(series) == 1 and series[0] not in [c for _, c in t["meses_cols"]] else "Meta"
        largo = _a_largo_por_meses(t, nombre)
        return largo.rename(columns={c: nombres.get(canon(c), c) for c in largo.columns}), [nombre], COLUMNA_FECHA
    tabla = df.copy()
    fecha = t["fecha"]
    if fecha is None and t["periodo"]:
        tabla[COLUMNA_FECHA] = t["periodo"][0].to_period("M").to_timestamp()
        fecha = COLUMNA_FECHA
    ren = {c: nombres.get(canon(c), c) for c in tabla.columns}
    tabla = tabla.rename(columns=ren)
    tabla = tabla.loc[:, ~tabla.columns.duplicated()]
    return tabla, [ren.get(s, s) for s in series], (ren.get(fecha, fecha) if fecha else None)


def _dims_de_meta(tabla: pd.DataFrame, t: dict, base: pd.DataFrame, base_dims: list,
                  nombres: dict) -> list[tuple[str, str, float]]:
    """(columna de la meta, columna de la base, cobertura) para cada dimensión que cruza."""
    salida = []
    for d in t["dims"]:
        d2 = nombres.get(canon(d), d)
        if d2 not in tabla.columns:
            continue
        cuenta_m = _conteo_claves(tabla[d2])
        if not cuenta_m:
            continue
        mejor = None
        for b in base_dims:
            if b not in base.columns:
                continue
            llaves_b = set(_conteo_claves(base[b]))
            if not llaves_b:
                continue
            comunes = sum(1 for k in cuenta_m if k in llaves_b)
            cobertura = comunes / len(cuenta_m)
            mismo_nombre = 1 if canon(b) == canon(d2) else 0
            puntaje = (round(cobertura, 3), mismo_nombre, -len(llaves_b))
            if cobertura >= UMBRAL_CRUCE and comunes >= 1 and (mejor is None or puntaje > mejor[0]):
                mejor = (puntaje, b, cobertura)
        if mejor:
            salida.append((d2, mejor[1], mejor[2]))
    return salida


def _grano(tabla: pd.DataFrame, pares: list, fecha: Optional[str]) -> list:
    """Las dimensiones que hacen única cada meta: la más fina primero, y se
    agregan otras solo si con ella sola la meta se repite."""
    if not pares:
        return []
    ordenados = sorted(pares, key=lambda p: -tabla[p[0]].nunique())
    elegidos = [ordenados[0]]
    por = [fecha] if fecha else []
    for p in ordenados[1:]:
        cols = [e[0] for e in elegidos] + por
        if not tabla.duplicated(subset=cols).any():
            break
        # Solo se agrega si distingue: una región que es atributo del asesor no hace falta.
        if tabla.duplicated(subset=cols + [p[0]]).sum() < tabla.duplicated(subset=cols).sum():
            elegidos.append(p)
    # Una misma columna de la base no se usa dos veces (código y nombre del mismo asesor).
    vistos, salida = set(), []
    for p in elegidos:
        if p[1] not in vistos:
            vistos.add(p[1])
            salida.append(p)
    return salida


def _que_mide(serie_meta: str, t: dict, metas: pd.DataFrame, base: pd.DataFrame, reales: list,
              claves_meta: list, fecha_meta: Optional[str], fecha_base: Optional[str]) -> tuple[str, str]:
    """Qué cifra de la base mide esta meta: por el nombre y por la escala."""
    palabras_meta = (_palabras(serie_meta) | _palabras(t["grupo"])) - {"meta", "metas", "objetivo", "presupuesto",  # idioma: no
                                                                         "ppto", "cuota", "target", "budget", "goal",
                                                                         "mensual", "mes", "total"}  # idioma: no
    total_meta = float(pd.to_numeric(metas[serie_meta], errors="coerce").sum())
    meses_meta = None
    if fecha_meta and fecha_base:
        meses_meta = set(pd.to_datetime(metas[fecha_meta], errors="coerce").dt.to_period("M").dropna())
    if meses_meta and fecha_base:
        en_meses = pd.to_datetime(base[fecha_base], errors="coerce").dt.to_period("M").isin(meses_meta)
        base_m = base[en_meses]
    else:
        base_m = base
    if base_m.empty:
        base_m = base
    candidatas = []
    for r in reales + [CONTEO]:
        if r == CONTEO:
            total = float(len(base_m))
            palabras = set()
        else:
            total = float(pd.to_numeric(base_m[r], errors="coerce").sum())
            palabras = _palabras(r)
        cerca = min(total, total_meta) / max(total, total_meta) if total > 0 and total_meta > 0 else 0.0
        nombre = len(palabras_meta & palabras)
        candidatas.append((nombre, round(cerca, 3) if cerca >= 0.05 else 0, r))
    con_nombre = [c for c in candidatas if c[0] > 0 and c[2] != CONTEO]
    if con_nombre:
        n, cerca, r = max(con_nombre, key=lambda c: (c[0], c[1]))
        return r, aviso('por el nombre («{meta}» ↔ «{metrica}»)', meta=serie_meta, metrica=r)
    if palabras_meta & PALABRAS_VENTA:
        # «Meta ventas» habla de la venta aunque la columna se llame «Valor neto»: que el costo se le
        # parezca más en tamaño no la vuelve su meta.
        from .semantic_engine import classify_column
        ventas = [c for c in candidatas if c[1] > 0 and c[2] != CONTEO
                  and classify_column(base[c[2]], str(c[2]))["semantic_type"] == "revenue"]
        if ventas:
            r = max(ventas, key=lambda c: c[1])[2]
            return r, aviso('por el nombre («{meta}» ↔ «{metrica}»)', meta=serie_meta, metrica=r)
    if not candidatas:
        return reales[0] if reales else CONTEO, aviso("es la única cifra")
    _, cerca, r = max(candidatas, key=lambda c: (c[1], c[2] != CONTEO))
    if cerca == 0:
        r = reales[0] if reales else CONTEO
        return r, aviso("no se pudo saber por el nombre ni por la escala: se tomó la cifra principal (cámbialo si no es)")
    if r == CONTEO:
        return r, aviso("la meta está a la escala de la cantidad de registros (altas, visitas…): se cuentan filas")
    return r, aviso('por la escala: la meta y «{metrica}» tienen el mismo tamaño', metrica=r)


def _atributos(base: pd.DataFrame, claves: list, dims: list) -> list:
    """Columnas de la base que dependen de la llave (el supervisor y la región
    de cada asesor): viajan a la tabla de metas para filtrar y subir de nivel."""
    if not claves:
        return []
    salida = []
    muestra = base if len(base) <= 200_000 else base.sample(200_000, random_state=0)
    for d in dims:
        if d in claves or d not in muestra.columns or d == COLUMNA_ARCHIVO:
            continue
        x = muestra[claves + [d]].dropna()
        if x.empty:
            continue
        distintos = x.groupby(claves, observed=True)[d].nunique()
        if len(distintos) and (distintos <= 1).mean() >= 0.95 and x[d].nunique() < len(distintos) + 1:
            salida.append(d)
    return salida


def _armar_metas(t: dict, base: pd.DataFrame, base_dims: list, fecha_base: Optional[str], reales: list,
                 nombres: dict, ajustes: dict, avisos: list) -> list[dict]:
    tabla, series, fecha_meta = _metas_largas(t, nombres)
    pares = _dims_de_meta(tabla, t, base, base_dims, nombres)
    grano = _grano(tabla, pares, fecha_meta)
    claves_meta = [p[0] for p in grano]
    claves_base = [p[1] for p in grano]
    sin_cruzar = [d for d in t["dims"] if nombres.get(canon(d), d) not in claves_meta
                  and nombres.get(canon(d), d) not in [p[0] for p in pares]]
    if fecha_meta is None:
        # Sin periodo: la meta es la del último mes con datos.
        if fecha_base and fecha_base in base.columns:
            ultimo = pd.to_datetime(base[fecha_base], errors="coerce").max()
            if pd.notna(ultimo):
                tabla[COLUMNA_FECHA] = ultimo.to_period("M").to_timestamp()
                fecha_meta = COLUMNA_FECHA
                avisos.append(aviso('«{tabla}» no dice de qué mes es la meta: se tomó como la del último mes con datos ({mes}). Si es de '
                                  'otro mes, ponlo en el nombre del archivo.',
                                  tabla=t['id'],
                                  mes=ultimo.strftime('%m/%Y')))
    salida = []
    for s in series:
        if s not in tabla.columns:
            continue
        sid = f"{t['id']} · {s}"
        elegida = (ajustes.get("meta_metrica") or {}).get(sid)
        if elegida and (elegida in reales or elegida == CONTEO):
            metrica, como = elegida, aviso("elegida a mano")
        else:
            metrica, como = _que_mide(s, t, tabla, base, reales, claves_meta, fecha_meta, fecha_base)
        largo = tabla[claves_meta + ([fecha_meta] if fecha_meta else []) + [s]].copy()
        largo["Meta"] = pd.to_numeric(largo[s], errors="coerce")
        largo = (largo.drop(columns=[s]) if s != "Meta" else largo).dropna(subset=["Meta"])
        largo = largo.rename(columns=dict(zip(claves_meta, claves_base)))
        if fecha_meta:
            largo["_mes"] = pd.to_datetime(largo[fecha_meta], errors="coerce").dt.to_period("M")
            largo = largo.drop(columns=[fecha_meta])
        else:
            largo["_mes"] = pd.NaT
        repetidas = int(largo.duplicated(subset=claves_base + ["_mes"]).sum())
        if repetidas:
            avisos.append(aviso('En «{tabla}», {n} metas se repiten para el mismo {columna} y mes: se sumaron.',
                              tabla=t['id'],
                              n=repetidas,
                              columna=' y '.join(claves_base) or 'total'))
        salida.append({"id": sid, "tabla": t["id"], "serie": s, "metrica": metrica, "como": como,
                       "claves": claves_base, "metas": largo, "sin_cruzar": sin_cruzar,
                       "coberturas": {p[1]: p[2] for p in grano}})
        quien = aviso('por {columnas}', columnas=' y '.join(f'«{b}»' for b in claves_base)) if claves_base else aviso("total (sin desglose)")
        avisos.append(aviso('Meta «{meta}» de «{tabla}»: {grano} y por mes; mide «{metrica}» ({razon}).',
                          meta=s,
                          tabla=t['id'],
                          grano=quien,
                          metrica=metrica,
                          razon=como))
    if sin_cruzar:
        avisos.append(aviso('En «{tabla}», {columna} no se encontró en la base: la meta se usa sin ese desglose.',
                          tabla=t['id'],
                          columna=_ejemplos(sin_cruzar, 4)))
    return salida


def _real_vs_meta(base: pd.DataFrame, fecha: Optional[str], serie: dict, dims: list,
                  ultimo_mes, cruces: Optional[list] = None, maestros: Optional[dict] = None) -> tuple[pd.DataFrame, list]:
    """Una fila por (llave, mes) con lo real y la meta, más los atributos de la llave."""
    claves = [c for c in serie["claves"] if c in base.columns]
    metrica = serie["metrica"]
    metas = serie["metas"].copy()
    avisos = []
    # Llaves comparables en las dos tablas.
    b = base[claves].copy() if claves else pd.DataFrame(index=base.index)
    for c in claves:
        b[c] = _mapa_claves(base[c])
        metas[c] = _mapa_claves(metas[c])
    b["_mes"] = pd.to_datetime(base[fecha], errors="coerce").dt.to_period("M") if fecha else pd.NaT
    b["_real"] = 1.0 if metrica == CONTEO else pd.to_numeric(base[metrica], errors="coerce").fillna(0)
    meses_meta = set(metas["_mes"].dropna())
    if meses_meta:
        b = b[b["_mes"].isin(meses_meta)]
    real = b.groupby(claves + ["_mes"], dropna=False, observed=True)["_real"].sum().reset_index() if claves \
        else b.groupby(["_mes"], dropna=False)["_real"].sum().reset_index()
    meta = metas.groupby(claves + ["_mes"], dropna=False, observed=True)["Meta"].sum().reset_index() if claves \
        else metas.groupby(["_mes"], dropna=False)["Meta"].sum().reset_index()
    tabla = real.merge(meta, on=claves + ["_mes"], how="outer")
    if ultimo_mes is not None:
        tabla = tabla[tabla["_mes"].isna() | (tabla["_mes"] <= ultimo_mes)]
    tabla["_real"] = tabla["_real"].fillna(0.0)
    sin_meta = tabla[tabla["Meta"].isna() & (tabla["_real"] != 0)]
    con_meta_sin_real = tabla[tabla["Meta"].notna() & (tabla["_real"] == 0)]
    if claves and len(sin_meta):
        parte = sin_meta["_real"].sum() / max(tabla["_real"].sum(), 1e-9)
        nombres = sin_meta[claves[0]].dropna().unique()
        avisos.append(aviso('{n} «{columna}» tienen resultado pero no meta ({parte} % de lo real): {ejemplos}.',
                          n=len(nombres),
                          columna=claves[0],
                          parte=format(parte * 100, '.1f'),
                          ejemplos=_ejemplos(nombres)))
    if claves and len(con_meta_sin_real):
        nombres = con_meta_sin_real[claves[0]].dropna().unique()
        avisos.append(aviso('{n} «{columna}» tienen meta y ningún resultado (quedan en cero): {ejemplos}.',
                          n=len(nombres),
                          columna=claves[0],
                          ejemplos=_ejemplos(nombres)))
    # Volver a los nombres como vienen escritos en la base (no la clave comparable).
    for c in claves:
        originales = pd.DataFrame({"k": _mapa_claves(base[c]), "v": base[c]}).dropna().drop_duplicates("k")
        mapa = dict(zip(originales["k"], originales["v"]))
        metas_orig = serie["metas"][[c]].copy()
        metas_orig["k"] = _mapa_claves(metas_orig[c])
        for k, v in zip(metas_orig["k"], metas_orig[c]):
            mapa.setdefault(k, v)
        tabla[c] = tabla[c].map(lambda k: mapa.get(k, k))
    # Atributos de la llave (supervisor, región…).
    for a in _atributos(base, claves, dims):
        x = base[claves + [a]].dropna()
        x = x.groupby(claves, observed=True)[a].agg(lambda s: s.mode().iloc[0] if len(s.mode()) else s.iloc[0])
        x = x.reset_index()
        tabla = tabla.merge(x, on=claves, how="left")
    # Quien tiene meta y no vendió no está en la base: sus datos (supervisor,
    # región) se traen del maestro que se cruzó por esa misma llave.
    # En cadena, en el orden en que se cruzaron: el punto trae al asesor y el
    # asesor trae al supervisor.
    if claves:
        for cr in cruces or []:
            mdf = (maestros or {}).get(cr["maestro"])
            if cr["columna_base"] not in tabla.columns or mdf is None:
                continue
            k = _mapa_claves(tabla[cr["columna_base"]].where(tabla[cr["columna_base"]] != SIN_CRUCE))
            for nombre, col in (cr.get("origen") or {}).items():
                if nombre not in tabla.columns or col not in mdf.columns:
                    continue
                valores, _ = _valor_por_llave(mdf, cr["llave"], col)
                faltan = tabla[nombre].isna()
                if faltan.any():
                    tabla.loc[faltan, nombre] = k[faltan].map(valores)
    return tabla, avisos


# ── Todo junto ────────────────────────────────────────────────────────────
def _legible(nombre) -> int:
    """«Cod Asesor» se lee mejor que «COD_ASESOR»."""
    s = str(nombre)
    return 0 if ("_" in s or (s.isupper() and len(s) > 3)) else 1


def _nombres_comunes(tablas: list[dict]) -> dict:
    """canon → el nombre con que se mostrará: el que más tablas usan y, a
    igualdad, el más legible («Cod Asesor» y no «COD_ASESOR»)."""
    votos: dict = {}
    for t in tablas:
        if t["rol"] == IGNORAR:
            continue
        for c in t["df"].columns:
            votos.setdefault(canon(c), Counter())[c] += 2 if t["rol"] == HECHOS else 1
    return {k: max(cuenta, key=lambda c: (cuenta[c], _legible(c), -len(str(c)))) for k, cuenta in votos.items()}


def consolidar(libros: list[dict], ajustes: Optional[dict] = None) -> dict:
    """Junta los archivos en una base. Ver el docstring del módulo.

    `ajustes` = {"roles": {id_tabla: rol}, "meta_metrica": {id_serie: métrica}}
    para corregir lo que se entendió."""
    ajustes = ajustes or {}
    tablas = inventario(libros)
    for t in tablas:
        rol = (ajustes.get("roles") or {}).get(t["id"])
        if rol in ROLES and rol != t["rol"]:
            t["rol"], t["motivo"] = rol, aviso("elegido a mano")
    avisos: list = []
    for t in tablas:
        if t["rol"] in (HECHOS, APARTE) and not t["reales"] and not t["meses_cols"]:
            _columna_de_conteo(t, avisos)
    hechos = [t for t in tablas if t["rol"] == HECHOS]
    if not hechos:
        # Sin movimientos, la tabla más grande con cifras hace de base.
        con_cifras = [t for t in tablas if t["rol"] in (APARTE, METAS, MAESTRO) and t["numericas"]]
        if not con_cifras:
            raise ValueError(traducir("Ninguno de los archivos trae cifras que analizar (ventas, cantidades, valores…): "
                             "solo hay listados. Sube también el archivo con los resultados."))
        elegido = max(con_cifras, key=lambda x: x["filas"])
        elegido["rol"], elegido["motivo"] = HECHOS, aviso("la tabla más grande con cifras (no había otra de resultados)")
        hechos = [elegido]
    nombres = _nombres_comunes(tablas)

    # Paso 2: grupos de la misma tabla.
    grupos: list[list[dict]] = []
    for t in sorted(hechos, key=lambda x: -x["filas"]):
        for g in grupos:
            if _misma_tabla(g[0], t):
                g.append(t)
                break
        else:
            grupos.append([t])
    apiladas = []
    for g in grupos:
        g.sort(key=lambda x: (x["periodo"][0] if x["periodo"] else pd.Timestamp.min, x["archivo"], x["hoja"]))
        tabla, fecha, _ = _apilar(g, nombres, avisos)
        apiladas.append({"grupo": g[0]["grupo"], "tablas": [x["id"] for x in g], "df": tabla, "fecha": fecha})
    principal = max(apiladas, key=lambda a: len(a["df"]))
    base, fecha_base = principal["df"], principal["fecha"]
    aparte = []
    unidas = [principal["grupo"]]
    for a in apiladas:
        if a is principal:
            continue
        comunes = {canon(c) for c in a["df"].columns} & {canon(c) for c in base.columns} - {canon(COLUMNA_ARCHIVO)}
        if a["fecha"] and fecha_base and len(comunes - {canon(a["fecha"]), canon(fecha_base)}) >= 1:
            df = a["df"].rename(columns={a["fecha"]: fecha_base})
            chocan = [c for c in df.columns if c in base.columns and c not in (fecha_base, COLUMNA_ARCHIVO)
                      and pd.api.types.is_numeric_dtype(df[c]) and c in _todas_numericas(tablas)]
            if chocan:
                df = df.rename(columns={c: f"{c} · {a['grupo']}" for c in chocan})
                avisos.append(aviso('«{tabla}» trae {columnas} con el mismo nombre que otra tabla de la base: se deja aparte («{origen} ·'
                                  ' {otra}») para no sumarlas como si fueran lo mismo.',
                                  tabla=a['grupo'],
                                  columnas=_ejemplos(chocan, 3),
                                  origen=chocan[0],
                                  otra=a['grupo']))
            if COLUMNA_FUENTE not in base.columns:
                base[COLUMNA_FUENTE] = principal["grupo"]
            df[COLUMNA_FUENTE] = a["grupo"]
            base = pd.concat([base, df], ignore_index=True, sort=False)
            unidas.append(a["grupo"])
            visibles = [c for c in df.columns if canon(c) in comunes and c != fecha_base][:3]
            avisos.append(aviso('«{tabla}» se juntó con «{base}» en la misma base (comparten la fecha y {columnas}); la columna '
                              '«{origen}» dice de cuál viene cada fila.',
                              tabla=a['grupo'],
                              base=principal['grupo'],
                              columnas=_ejemplos(visibles, 3),
                              origen=COLUMNA_FUENTE))
        else:
            aparte.append(a)
            avisos.append(aviso('«{tabla}» no comparte fecha ni columnas con «{base}»: queda en una hoja aparte.',
                              tabla=a['grupo'],
                              base=principal['grupo']))
    for t in tablas:
        if t["rol"] == APARTE:
            df, fecha = _preparar_hechos(t, nombres)
            aparte.append({"grupo": t["grupo"], "tablas": [t["id"]], "df": df, "fecha": fecha})

    # Paso 3: maestros.
    ids = _todas_ids(tablas, nombres)
    base_dims = [c for c in base.columns if c not in (fecha_base, COLUMNA_ARCHIVO)
                 and (c in ids or not pd.api.types.is_numeric_dtype(base[c]))
                 and not pd.api.types.is_datetime64_any_dtype(base[c])]
    maestros = []
    for t in tablas:
        if t["rol"] != MAESTRO:
            continue
        m = dict(t)
        m["df"] = t["df"].rename(columns={c: nombres.get(canon(c), c) for c in t["df"].columns})
        m["df"] = m["df"].loc[:, ~m["df"].columns.duplicated()]
        m["dims"] = [nombres.get(canon(c), c) for c in t["dims"]]
        m["numericas"] = [nombres.get(canon(c), c) for c in t["numericas"]]
        maestros.append(m)
    base, cruces = _enriquecer(base, base_dims, maestros, avisos)
    agregadas = [c for x in cruces for c in x["agregadas"]]
    base_dims = list(dict.fromkeys(base_dims + [c for c in agregadas if not pd.api.types.is_numeric_dtype(base[c])]))

    # Paso 4: metas.
    reales = [c for c in base.columns if c in _todas_reales(tablas, nombres) or
              any(c == f"{r} · {g}" for r in _todas_reales(tablas, nombres) for g in unidas)]
    reales = [c for c in reales if c in base.columns and pd.api.types.is_numeric_dtype(base[c])]
    ultimo_mes = None
    if fecha_base:
        f = pd.to_datetime(base[fecha_base], errors="coerce").dropna()
        ultimo_mes = f.max().to_period("M") if len(f) else None
    metas, hojas_metas = [], {}
    for t in tablas:
        if t["rol"] != METAS:
            continue
        for s in _armar_metas(t, base, base_dims, fecha_base, reales, nombres, ajustes, avisos):
            tabla, notas = _real_vs_meta(base, fecha_base, s, base_dims, ultimo_mes, cruces,
                                         {m["id"]: m["df"] for m in maestros})
            avisos.extend(notas)
            s["real_vs_meta"] = tabla
            metas.append(s)
    hojas_metas = _hojas_de_metas(metas)

    usadas = sorted({t["archivo"] for t in tablas if t["rol"] != IGNORAR})
    limpieza = []
    for t in tablas:
        if t["rol"] == IGNORAR:
            continue
        for linea in t["log"][:12]:
            limpieza.append(aviso("{tabla}: {nota}", tabla=t["id"], nota=linea))
    return {
        "tablas": [{k: v for k, v in t.items() if k not in ("df", "schema")} | {"columnas": list(t["df"].columns)}
                   for t in tablas],
        "base": base,
        "fecha": fecha_base,
        "grupos": [{"grupo": a["grupo"], "tablas": a["tablas"], "filas": len(a["df"])} for a in apiladas],
        "unidas": unidas,
        "aparte": aparte,
        "cruces": cruces,
        "maestros": {m["id"]: m["df"] for m in maestros},
        "nombres_maestros": {m["id"]: m["grupo"] for m in maestros},
        "metas": metas,
        "hojas_metas": hojas_metas,
        "reales": reales,
        "dims": base_dims,
        "avisos": avisos,
        "limpieza": limpieza,
        "archivos": usadas,
        "ultimo_mes": ultimo_mes,
        "ajustes": ajustes,
    }


def _todas_numericas(tablas: list[dict]) -> set:
    return {c for t in tablas for c in t["numericas"]}


def _todas_reales(tablas: list[dict], nombres: dict) -> list:
    salida = []
    for t in tablas:
        if t["rol"] in (HECHOS,):
            for c in t.get("reales") or []:
                salida.append(nombres.get(canon(c), c))
            if t["meses_cols"] and not t["fecha"] and len(t.get("reales") or []) != 1:
                salida.append("Valor")
    return list(dict.fromkeys(salida))


def _todas_ids(tablas: list[dict], nombres: dict) -> set:
    return {nombres.get(canon(c), c) for t in tablas for c in t["schema"].get("ids", [])}


def _hojas_de_metas(metas: list[dict]) -> dict:
    """Una hoja por grano de meta, con cada cifra y su meta lado a lado
    («Ventas» y «Meta Ventas»), para que el panel las compare solo."""
    por_grano: dict = {}
    for s in metas:
        por_grano.setdefault(tuple(s["claves"]), []).append(s)
    hojas = {}
    for claves, series in por_grano.items():
        tabla = None
        for s in series:
            x = s["real_vs_meta"].copy()
            nombre_real = s["metrica"]
            nombre_meta = f"Meta {nombre_real}"  # idioma: no
            if tabla is not None and nombre_real in tabla.columns:
                nombre_real = f"{nombre_real} ({s['serie']})"
                nombre_meta = f"Meta {nombre_real}"  # idioma: no
            x = x.rename(columns={"_real": nombre_real, "Meta": nombre_meta})
            if tabla is None:
                tabla = x
            else:
                llaves = list(claves) + ["_mes"]
                extra = [c for c in x.columns if c not in tabla.columns or c in llaves]
                tabla = tabla.merge(x[extra], on=llaves, how="outer")
        tabla[COLUMNA_FECHA] = tabla["_mes"].map(lambda p: p.to_timestamp() if isinstance(p, pd.Period) else pd.NaT)
        tabla = tabla.drop(columns="_mes")
        primeras = [COLUMNA_FECHA] + list(claves)
        tabla = tabla[primeras + [c for c in tabla.columns if c not in primeras]]
        nombre = HOJA_METAS if len(por_grano) == 1 else f"Metas por {', '.join(claves) or 'total'}"[:31]
        hojas[nombre] = tabla.sort_values(primeras).reset_index(drop=True)
    return hojas


def libro_consolidado(res: dict) -> dict:
    """El resultado con la forma de `core/loader.load_workbook`, para cargarlo
    como archivo activo: «Consolidado», las metas, lo que quedó aparte y los
    maestros. `consolidado` lleva el resultado para «🧩 Archivos» y «📍 Cómo vamos»."""
    from .columnas import aplicar_papeles
    from .profile import profile_sheet

    archivos = res.get("archivos") or []
    nombre = traducir("{n} archivos unidos", n=len(archivos)) if len(archivos) != 1 else archivos[0]
    hojas: dict = {}

    def _perfilar(hoja: str, tabla: pd.DataFrame, log: list, titulo: str):
        item = profile_sheet(tabla.reset_index(drop=True), context={"sheet_name": hoja, "workbook_name": nombre,
                                                                    "faltantes_son_cero": True},
                             structural_log=log)
        schema = item["profile"]["schema"]
        if COLUMNA_ARCHIVO in item["processed"].columns:
            # El archivo de origen se puede ver y filtrar, pero no es una dimensión del negocio.
            try:
                df2, schema2 = aplicar_papeles(item["processed"], schema, {COLUMNA_ARCHIVO: "Texto"})
                item["processed"], item["profile"]["schema"] = df2, schema2
                schema2.pop("papeles_usuario", None)
            except ValueError:
                pass
        item["profile"]["relationships"] = []
        item["profile"]["titulo"] = titulo
        hojas[hoja] = item

    log_base = [aviso('Base armada con {n} archivo(s): {archivos}.', n=len(archivos), archivos=', '.join(archivos))] + res["avisos"][:40]
    titulo = aviso("Consolidado · {fuentes}", fuentes=", ".join(res.get("unidas") or []))
    _perfilar(HOJA_BASE, res["base"], log_base, titulo)
    for hoja, tabla in (res.get("hojas_metas") or {}).items():
        _perfilar(hoja, tabla, [aviso("Lo real sumado al grano de la meta (cada fila: quién y mes), con su meta al lado.")],
                  aviso("Metas contra lo real"))
    for a in res.get("aparte") or []:
        hoja = _nombre_libre(f"Aparte · {a['grupo']}"[:31], hojas)
        _perfilar(hoja, a["df"], [aviso('Tabla que no se juntó con la base: {tabla}.', tabla=', '.join(a['tablas']))], a["grupo"])
    for mid, tabla in (res.get("maestros") or {}).items():
        corto = (res.get("nombres_maestros") or {}).get(mid) or mid.split(" › ")[-1]
        hoja = _nombre_libre(f"Maestro · {corto}"[:31], hojas)
        if len(tabla) and len(tabla.columns):
            _perfilar(hoja, tabla, [aviso('Maestro «{tabla}», tal como vino.', tabla=mid)], mid)
    tam = float(sum(i["processed"].memory_usage(deep=True).sum() for i in hojas.values())) / 1024 / 1024
    return {
        "filename": nombre,
        "size_mb": tam,
        "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sheets": hojas,
        "ocultas": set(),
        "relationships": {h: [] for h in hojas},
        "avisos": [],
        "imagenes": [],
        "consolidado": res,
    }


def metas_para(res: dict, metrica: str, dim: Optional[str] = None) -> tuple[Optional[pd.DataFrame], Optional[dict]]:
    """Las metas de `metrica` como las usa «📍 Cómo vamos»: una fila por llave y
    mes con «_mes», «Meta» y los atributos de la llave (supervisor, región…).
    Si hay varias (por supervisor y por punto), la que se fijó a ese nivel
    (`dim`) y, si no, la más detallada."""
    series = [s for s in (res or {}).get("metas") or [] if s["metrica"] == metrica]
    if not series:
        return None, None
    declaradas = [s for s in series if dim and s["claves"] == [dim]]
    s = declaradas[0] if declaradas else max(series, key=lambda x: (len(x["claves"]), len(x["real_vs_meta"])))
    tabla = s["real_vs_meta"]
    tabla = tabla[tabla["Meta"].notna()].drop(columns=["_real"], errors="ignore").copy()
    tabla["Meta"] = pd.to_numeric(tabla["Meta"], errors="coerce")
    return tabla, s
