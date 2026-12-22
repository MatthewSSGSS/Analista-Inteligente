"""Excel ejecutivo descargable: el libro que se le manda a los jefes.

Antes el botón «Excel» de Exportar volcaba los datos, la tabla de
estadística y los hallazgos en tres hojas sin formato: nombres de columna y
números sueltos, nada que se pudiera reenviar. Este libro se arma para que
quien lo abra sin la app entienda cómo va el negocio y qué hacer:

1. **Resumen**: portada con los indicadores, el veredicto del último mes,
   por qué se movió, las prioridades y los dos gráficos principales, con un
   índice que lleva a cada hoja.
2. **Plan de acción**: los mismos planes de «🎯 Qué atacar» (core/planes),
   con pasos, cómo se mide, control semanal y el valor de cada frente.
3. **Tendencia**, **Por <dimensión>** y **Matriz**: evolución mensual, cómo
   va cada uno (core/cuadro_comparativo, con la referencia sobre el grupo
   COMPLETO) y cruces tipo dinámica con mapa de calor.
4. **Tabla dinámica**: tablas dinámicas REALES de Excel sobre la hoja Datos
   (se recalculan al abrir y se pueden reorganizar arrastrando campos).
5. **Hallazgos**, **Estadística** y **Datos**: el soporte, con los datos
   como tabla de Excel con filtros.
6. El libro del analista, del análisis a fondo (core/profundo, calculado UNA
   vez): **A fondo**, **Indicadores**, **Por dimensión**, **Movimientos**,
   **Fichas**, **Volumen, precio y mezcla**, **Proyección**, **Calidad del
   dato** y **Diccionario**. Cada tabla es una Tabla de Excel (filtros y
   orden por columna, varias por hoja).

No hay cálculo de negocio nuevo: cada hoja usa el mismo motor que su
pestaña en la app. Cada sección se arma por separado y, si el archivo no da
para ella (sin fechas no hay tendencia, sin dimensiones no hay ranking) o
falla, se omite sin tumbar el libro.
"""
from __future__ import annotations

from core.diagnostics import miles
from core.gramatica import singular

import io
import math
import re
from datetime import date, datetime

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import Cell, ERROR_CODES, ILLEGAL_CHARACTERS_RE
from openpyxl.utils.datetime import to_excel
from xml.sax.saxutils import escape
from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.text import CharacterProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.pivot.cache import (CacheDefinition, CacheField, CacheSource, Missing, Number, SharedItems, Text,
                                  WorksheetSource)
from openpyxl.pivot.table import (DataField, FieldItem, Location, PageField, PivotField, PivotTableStyle,
                                  RowColField, TableDefinition)
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.filters import AutoFilter
from openpyxl.worksheet.table import Table, TableColumn, TableStyleInfo

from core.cuadro_comparativo import CERCA_DE_META, cuadro_comparativo, opciones_de_comparacion
from core.dates import a_datetime
from core.inicio import lo_que_tienes_que_saber, tono_cumplimiento
from ui.report_estilo_excel import (barras_solidas, espanol, inicio, ordenar, personas_del_archivo,
                                   preparar_hojas, responsable, separar_plan)
from core.explorador import PERIODO, calculo_automatico, columna_fecha, tabla_cruzada, ultimo_incompleto
from core.numeric import numeric_valid
from ui.components.colores import tono as _en_color
from ui.labels import clean_display_text
from ui.report_base import fecha_larga, mes
from visualization.charts import dimension_candidates, metric_candidates

# ── Paleta ────────────────────────────────────────────────────────────────
# Tinta y rojo de marca (ui/styles/theme.py, modo claro) para la portada; los
# gráficos usan el azul de la serie 1 y un gris de comparación, para que el
# rojo no se lea como "malo" en cada barra. Los colores de estado (verde,
# ámbar, rojo) quedan reservados para el semáforo y siempre van con texto.
TINTA, MUTED, LINEA, ZEBRA, PANEL = "131826", "5B6473", "D8DCE6", "F6F7F9", "F1F3F7"
MARCA = "4F46E5"   # índigo neutro: el informe sirve a cualquier empresa
SERIE, GRIS = MARCA, "64748B"
CATEGORICA = [MARCA, "0891B2", "7C3AED", "475569", "818CF8", "155E75", "64748B"]
ESTADO = {  # tono → (texto, fondo)
    "bueno": ("0F7A4E", "E7F7EF"), "medio": ("A15C04", "FDF2E2"), "malo": ("C8001F", "FDEAEE"),
    "info": (MUTED, PANEL),
}
_ESTADO_PLAN = {"critico": ("Crítico", "malo"), "atencion": ("Atención", "medio"), "mejora": ("Mejora", "bueno")}
_TIPO_HALLAZGO = {"positive": ("Favorable", "bueno"), "warning": ("Atención", "medio"),
                  "negative": ("Negativo", "malo"), "info": ("Informativo", "info")}
_SEVERIDAD = {"alta": "malo", "media": "medio", "baja": "info", "oportunidad": "bueno"}

FMT_ENTERO, FMT_DECIMAL = "#,##0", "#,##0.00"
FMT_PCT, FMT_PCT_SIGNO = '0.0" "%', '+0.0" "%;-0.0" "%;0.0" "%'
FMT_SIGNO = "+#,##0;-#,##0;0"
FMT_FECHA = "dd/mm/yyyy"

MAX_FILAS_EXCEL = 1_048_575
UMBRAL_DATOS_XML = 50_000
MAX_POR_DIMENSION = 500     # filas de «cómo va cada uno» (el resto se resume)
MAX_ITEMS_DINAMICA = 300    # una dimensión con más valores no sirve de eje en la dinámica
LARGO_CELDA = 32_000

_fino = Side(style="thin", color=LINEA)
_BORDE = Border(bottom=_fino)
_CAJA = Border(left=_fino, right=_fino, top=_fino, bottom=_fino)


# ── Utilidades de texto y formato ─────────────────────────────────────────

def _texto(valor) -> str:
    """Texto limpio para una celda: sin HTML, sin negritas markdown y sin los
    caracteres de control que Excel rechaza (y que harían fallar el guardado)."""
    t = clean_display_text(valor).replace("**", "")
    return ILLEGAL_CHARACTERS_RE.sub("", t)[:LARGO_CELDA]


def _label(schema: dict, columna) -> str:
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("column") == columna:
            return str(item.get("display_name") or columna)
    return str(columna)


def _es_nulo(v) -> bool:
    """¿Celda vacía? Reconoce todos los vacíos de pandas: None, NaN, NaT y
    `pd.NA` (el de las columnas Int64/string con faltantes). Solo comparar con
    None y NaN dejaba pasar `pd.NA`: `float(pd.NA)` tumbaba el interactivo de
    un archivo real y `str(pd.NA)` creaba un grupo llamado «<NA>»."""
    try:
        return bool(pd.isna(v))
    except (TypeError, ValueError):
        return False  # una lista u otro objeto: no es un vacío


def _compacto(valor) -> str:
    from core.diagnostics import _fmt
    return espanol(_fmt(valor))



def _formato_compacto(maximo: float) -> str:
    """Formato de celda que muestra 559.3M sin perder el valor exacto: quien
    lo necesite completo lo ve en la barra de fórmulas o cambia el formato."""
    a = abs(maximo or 0)
    if a >= 1e9:
        return '#,##0.0,,," mil M"'
    if a >= 1e6:
        return '#,##0.0,,"M"'
    if a >= 1e5:
        return '#,##0," mil"'
    return FMT_ENTERO


def _formato_valores(valores) -> str:
    s = pd.to_numeric(pd.Series(list(valores)), errors="coerce").dropna()
    if s.empty:
        return FMT_ENTERO
    if float((s % 1 == 0).mean()) >= 0.98 or float(s.abs().median()) >= 1000:
        return FMT_ENTERO
    return FMT_DECIMAL


def _nombre_meta(columna: str) -> str:
    """«Meta» o «Presupuesto» tal cual; otro nombre, aclarado: «Meta (Cuota)»."""
    return columna if re.search(r"meta|presupuesto|objetivo|cuota|budget", columna, re.I) else f"Meta ({columna})"


def _nombre_hoja(wb: Workbook, base: str) -> str:
    limpio = re.sub(r"[\[\]:*?/\\']", " ", str(base)).strip() or "Hoja"
    limpio = re.sub(r"\s+", " ", limpio)[:31]
    nombre, i = limpio, 2
    usados = {ws.title.lower() for ws in wb.worksheets}
    while nombre.lower() in usados:
        sufijo = f" ({i})"
        nombre = limpio[:31 - len(sufijo)] + sufijo
        i += 1
    return nombre


def _num(v):
    """Número de Python para una celda, o None si no es un número finito."""
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _alto_fila(textos_y_anchos, minimo: float = 18.0) -> float:
    """Alto aproximado para que el texto ajustado se lea completo: Excel no
    recalcula el alto de una fila escrita desde fuera al abrir el archivo."""
    lineas = 1
    for texto, ancho in textos_y_anchos:
        if not texto:
            continue
        por_linea = max(8, int(ancho * 1.15))
        n = sum(max(1, math.ceil(len(parte) / por_linea)) for parte in str(texto).split("\n"))
        lineas = max(lineas, n)
    return max(minimo, min(400.0, lineas * 15.0 + 4))


# ── Piezas de hoja ────────────────────────────────────────────────────────

def _hoja(wb: Workbook, nombre: str, titulo: str, subtitulo: str = "", color: str = TINTA, ancho: int = 10,
          volver: bool = True):
    ws = wb.create_sheet(_nombre_hoja(wb, nombre))
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = color
    ws.column_dimensions["A"].width = 2
    ws.row_dimensions[1].height = 8
    c = ws.cell(row=2, column=2, value=titulo)
    c.font = Font(size=18, bold=True, color=_en_color("3730A3"))
    ws.row_dimensions[2].height = 31
    if subtitulo:
        s = ws.cell(row=3, column=2, value=subtitulo)
        s.font = Font(size=10, italic=True, color=MUTED)
    if volver:
        v = ws.cell(row=2, column=ancho + 1, value="← Volver a Inicio")
        v.hyperlink = "#'Inicio'!A1"
        v.font = Font(size=9, color=_en_color(SERIE), underline="single")
        v.alignment = Alignment(horizontal="right", vertical="center", shrink_to_fit=True)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def _seccion(ws, fila: int, texto: str, nota: str = "", ancho: int = 10) -> int:
    """Título de un bloque con su nota «cómo leerlo». Devuelve la fila siguiente."""
    c = ws.cell(row=fila, column=2, value=texto)
    c.font = Font(size=12, bold=True, color=TINTA)
    for col in range(2, 2 + ancho):
        ws.cell(row=fila, column=col).border = Border(bottom=Side(style="medium", color=_en_color(MARCA)))
    fila += 1
    if nota:
        n = ws.cell(row=fila, column=2, value=_texto(nota))
        n.font = Font(size=9, italic=True, color=MUTED)
        n.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=1 + ancho)
        ws.row_dimensions[fila].height = _alto_fila([(nota, ancho * 11)], 15)
        fila += 1
    return fila + 1


def _tabla(ws, fila: int, encabezados: list[str], filas: list[list], formatos: dict | None = None,
           anchos: dict | None = None, envolver: set | None = None, total: list | None = None,
           columna: int = 2) -> tuple[int, int]:
    """Tabla con encabezado oscuro, filas cebra y bordes suaves.

    `formatos` e `envolver` van por índice de columna (0 = primera). Devuelve
    (fila del encabezado, última fila escrita)."""
    formatos, envolver = formatos or {}, envolver or set()
    for j, h in enumerate(encabezados):
        c = ws.cell(row=fila, column=columna + j, value=h)
        c.font = Font(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=TINTA)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if anchos and j in anchos:
            # El ancho más grande que pida cualquier tabla de la hoja; el
            # predeterminado de openpyxl (13) no cuenta, o una columna «N.º»
            # nunca quedaría angosta.
            letra = get_column_letter(columna + j)
            fijados = ws.__dict__.setdefault("_anchos_tabla", {})
            fijados[letra] = max(fijados.get(letra, 0), anchos[j])
            ws.column_dimensions[letra].width = fijados[letra]
    ws.row_dimensions[fila].height = _alto_fila([(h, (anchos or {}).get(j, 12)) for j, h in enumerate(encabezados)], 20)
    ws.__dict__.setdefault("_primera_cabecera", fila)
    cabecera = fila
    for i, valores in enumerate(filas):
        fila += 1
        textos = []
        for j, v in enumerate(valores):
            c = ws.cell(row=fila, column=columna + j, value=v)
            if isinstance(v, str) and v.startswith("="):
                c.data_type = "s"   # «= Valledupar» o un nombre así en los datos: texto, no fórmula
            c.border = _BORDE
            if i % 2:
                c.fill = PatternFill("solid", fgColor=ZEBRA)
            if j in formatos and isinstance(v, (int, float)):
                c.number_format = formatos[j]
            if j in envolver:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                textos.append((v, (anchos or {}).get(j, 12)))
            else:
                c.alignment = Alignment(vertical="top")
        if textos:
            ws.row_dimensions[fila].height = _alto_fila(textos)
    if total:
        fila += 1
        for j, v in enumerate(total):
            c = ws.cell(row=fila, column=columna + j, value=v)
            c.font = Font(bold=True, color=TINTA)
            c.fill = PatternFill("solid", fgColor=PANEL)
            c.border = Border(top=Side(style="thin", color=TINTA))
            if j in formatos and isinstance(v, (int, float)):
                c.number_format = formatos[j]
    return cabecera, fila


def _pintar_estado(celda, tono: str) -> None:
    color, fondo = ESTADO.get(tono, ESTADO["info"])
    celda.font = Font(bold=True, color=color, size=10)
    celda.fill = PatternFill("solid", fgColor=fondo)
    celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _colorear_variacion(ws, rango: str, menos_es_mejor: bool = False) -> None:
    """La referencia es su propio periodo anterior. Las celdas vacías quedan neutras."""
    from openpyxl.formatting.rule import FormulaRule
    celda = rango.split(":")[0]
    factor = "-" if menos_es_mejor else ""
    for op, tono in ((">=0", "bueno"), (">=-0.1", "medio"), ("<-0.1", "malo")):
        regla = FormulaRule(formula=[f"AND(ISNUMBER({celda}),{factor}{celda}{op})"], stopIfTrue=True,
                            font=Font(color=ESTADO[tono][0], bold=True))
        ws.conditional_formatting.add(rango, regla)


def _nota(ws, fila: int, texto: str, ancho: int = 10, color: str = MUTED, italica: bool = True) -> int:
    c = ws.cell(row=fila, column=2, value=_texto(texto))
    c.font = Font(size=9, italic=italica, color=color)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=1 + ancho)
    ws.row_dimensions[fila].height = _alto_fila([(texto, ancho * 11)], 15)
    return fila + 1


# ── Gráficos ──────────────────────────────────────────────────────────────

def _estilo_ejes(chart, formato_valor: str | None = None) -> None:
    # openpyxl 3.1 marca los ejes como borrados por defecto: sin esto, Excel
    # dibuja el gráfico sin etiquetas en los ejes.
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    if formato_valor:
        chart.y_axis.number_format = formato_valor
    chart.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E8EBF1"))
    chart.x_axis.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINEA))
    chart.y_axis.spPr = GraphicalProperties(ln=LineProperties(noFill=True))


def _escala(chart, maximo: float) -> None:
    """Eje con 4 a 6 líneas y rótulos sin decimales de más («500 M», no «500,0M» once veces)."""
    if not maximo or maximo <= 0:
        return
    import math
    bruto = maximo / 5
    potencia = 10 ** math.floor(math.log10(bruto))
    paso = next(m * potencia for m in (1, 2, 2.5, 5, 10) if m * potencia >= bruto)
    chart.y_axis.majorUnit = paso
    chart.y_axis.scaling.max = math.ceil(maximo * 1.08 / paso) * paso
    for base, sufijo in ((1e9, ',,," mil M"'), (1e6, ',," M"'), (1e3, '," mil"')):
        if maximo >= base:
            chart.y_axis.number_format = ("#,##0.0" if paso < base else "#,##0") + sufijo
            return
    chart.y_axis.number_format = "#,##0"


def _color_serie(serie, color: str, linea: bool = False) -> None:
    serie.graphicalProperties.line.solidFill = color
    if linea:
        serie.graphicalProperties.line.width = 28575  # 2.25 pt
        serie.marker.symbol = "circle"
        serie.marker.size = 7
        serie.marker.graphicalProperties = GraphicalProperties(solidFill=color)
        serie.marker.graphicalProperties.line.solidFill = "FFFFFF"
        serie.smooth = False
    else:
        serie.graphicalProperties.solidFill = color


def _grafico_linea(ws, titulo: str, cats: Reference, series: list[tuple[Reference, str]], formato: str,
                   ancho: float = 17, alto: float = 8.5):
    ch = LineChart()
    ch.title = titulo
    ch.title.overlay = False
    ch.title.tx.rich.p[0].r[0].rPr = CharacterProperties(sz=1200, b=True)
    ch.height, ch.width = alto, ancho
    for ref, color in series:
        ch.add_data(ref, titles_from_data=True)
        _color_serie(ch.series[-1], color, linea=True)
    ch.set_categories(cats)
    _estilo_ejes(ch, formato)
    if len(series) == 1:
        ch.legend = None
    else:
        ch.legend.position = "r"  # abajo se encima con los meses y arriba con el título
    return ch


def _grafico_barras(ws, titulo: str, cats: Reference, series: list[tuple[Reference, str]], formato: str,
                    horizontal: bool = False, ancho: float = 17, alto: float = 8.5, etiquetas: bool = False,
                    min_cero: bool = False):
    ch = BarChart()
    ch.type = "bar" if horizontal else "col"
    ch.title = titulo
    ch.title.overlay = False
    ch.title.tx.rich.p[0].r[0].rPr = CharacterProperties(sz=1200, b=True)
    ch.height, ch.width = alto, ancho
    ch.gapWidth = 60
    for ref, color in series:
        ch.add_data(ref, titles_from_data=True)
        _color_serie(ch.series[-1], color)
    ch.set_categories(cats)
    _estilo_ejes(ch, formato)
    if horizontal:
        # El primero del ranking arriba, como en la tabla.
        ch.x_axis.scaling.orientation = "maxMin"
        ch.y_axis.crosses = "max"
    for serie in ch.series:
        serie.invertIfNegative = False  # si no, Excel dibuja huecas las barras negativas
    # Las etiquetas de categoría al borde del gráfico, no sobre el cero: con
    # valores negativos quedaban encima de las barras.
    ch.x_axis.tickLblPos = "low"
    if min_cero:
        ch.y_axis.scaling.min = 0
    if etiquetas and min_cero:
        # Aire a la derecha (o arriba) de la barra más larga: sin él, su etiqueta se corta contra el borde.
        try:
            tope = max(abs(float(v)) for ref, _ in series
                       for fila in ref.worksheet.iter_rows(min_row=ref.min_row, max_row=ref.max_row,
                                                           min_col=ref.min_col, max_col=ref.max_col, values_only=True)
                       for v in fila if isinstance(v, (int, float)) and not isinstance(v, bool))
            if tope > 0:
                ch.y_axis.scaling.max = tope * 1.22
        except (ValueError, TypeError):
            pass
    if etiquetas:
        ch.dataLabels = DataLabelList()
        ch.dataLabels.showVal = True
        ch.dataLabels.showCatName = False
        ch.dataLabels.showSerName = False
        ch.dataLabels.showLegendKey = False
        ch.dataLabels.showPercent = False
        ch.dataLabels.numFmt = formato
    if len(series) == 1:
        ch.legend = None
    else:
        ch.legend.position = "b"
        ch.overlap = -10
    return ch


def _grafico_dona(titulo: str, cats: Reference, datos: Reference, n: int, ancho: float = 12, alto: float = 8.5):
    ch = DoughnutChart()
    ch.title = titulo
    ch.title.overlay = False
    ch.title.tx.rich.p[0].r[0].rPr = CharacterProperties(sz=1200, b=True)
    ch.height, ch.width = alto, ancho
    ch.holeSize = 55
    ch.add_data(datos, titles_from_data=True)
    ch.set_categories(cats)
    serie = ch.series[0]
    for i in range(n):
        punto = DataPoint(idx=i)
        # "Otros" siempre gris; el resto en el orden fijo de la paleta.
        color = _en_color(CATEGORICA[i % len(CATEGORICA)])
        punto.graphicalProperties.solidFill = color
        punto.graphicalProperties.line.solidFill = "FFFFFF"
        serie.dPt.append(punto)
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showPercent = True
    ch.dataLabels.showVal = False
    ch.dataLabels.showCatName = False
    ch.dataLabels.showSerName = False
    ch.dataLabels.showLeaderLines = False
    ch.legend.position = "r"
    return ch


# ── Contexto del análisis ─────────────────────────────────────────────────

def _contexto(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str, alcance: str) -> dict:
    metrics = metric_candidates(df, schema)
    primary = dashboard.get("primary_metric") or (metrics[0] if metrics else None)
    if primary not in df.columns:
        primary = None
    calculo = calculo_automatico(df, schema, primary) if primary else "Conteo"
    ctx = {
        "archivo": str(filename), "hoja": str(sheet), "alcance": alcance or "Hoja completa",
        "registros": len(df), "primary": primary, "calculo": calculo,
        "metrica": _label(schema, primary) if primary else "Cantidad de registros",
        "fecha_col": columna_fecha(df, schema), "desde": None, "hasta": None,
        "generado": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
    if ctx["fecha_col"]:
        fechas = a_datetime(df[ctx["fecha_col"]], errors="coerce").dropna()
        if not fechas.empty:
            ctx["desde"], ctx["hasta"] = fechas.min(), fechas.max()
    ctx["periodo"] = (f"del {fecha_larga(ctx['desde'])} al {fecha_larga(ctx['hasta'])}"
                      if ctx["desde"] is not None else "Sin fechas en el archivo")
    valores = numeric_valid(df[primary]).dropna() if primary else pd.Series(dtype=float)
    ctx["formato"] = _formato_valores(valores) if primary else FMT_ENTERO
    ctx["personas"] = personas_del_archivo(df, schema)
    return ctx


def _valor_serie(df: pd.DataFrame, primary) -> pd.Series:
    return numeric_valid(df[primary]) if primary else pd.Series(1.0, index=df.index)


def _agregar(serie_agrupada, calculo: str):
    if calculo == "Promedio":
        return serie_agrupada.mean()
    if calculo == "Conteo":
        return serie_agrupada.size()
    return serie_agrupada.sum(min_count=1)


# ── Hojas ─────────────────────────────────────────────────────────────────

def _hoja_tendencia(wb, df, schema, ctx, dashboard) -> dict | None:
    """Mes a mes: la métrica principal, su variación, el acumulado, la meta y
    las demás métricas. Devuelve dónde quedó la tabla para el gráfico de la
    portada."""
    col = ctx["fecha_col"]
    if not col:
        return None
    periodos = a_datetime(df[col], errors="coerce").dt.to_period("M")
    primary, calculo = ctx["primary"], ctx["calculo"]
    base = pd.DataFrame({"_p": periodos, "_v": _valor_serie(df, primary)}).dropna(subset=["_p"])
    if calculo != "Conteo":
        # Un mes sin dato no es un mes en cero (ver dashboard_engine.growth).
        serie = _agregar(base.dropna(subset=["_v"]).groupby("_p")["_v"], calculo)
    else:
        serie = base.groupby("_p")["_v"].size()
    serie = serie.sort_index().dropna()
    if len(serie) < 2:
        return None
    registros = base.groupby("_p").size().reindex(serie.index).fillna(0)
    meta_col = ctx.get("meta_col")
    tabla_meta = ctx["metas"]
    metas = None
    if tabla_meta is not None:
        metas = tabla_meta.groupby("_mes")["Meta"].sum(min_count=1).reindex(serie.index)
    otras = [c for c in metric_candidates(df, schema) if c != primary and c not in ctx["objetivos"]][:3]
    sumable = calculo in {"Suma", "Conteo"}

    ws = _hoja(wb, "Tendencia", f"Evolución mes a mes · {ctx['metrica']}",
               f"{'Suma' if sumable else 'Promedio'} de «{ctx['metrica']}» por mes, {ctx['periodo']}. "
               f"Fuente: columna «{col}».", color=_en_color(SERIE), ancho=10)
    fila = 5
    parcial = (ctx["dia"].get("corte") or {}).get("parcial")
    if parcial is None:
        parcial = ultimo_incompleto(df, schema, primary, calculo, "Mes")
    nota = "La variación compara cierres consecutivos. El acumulado parte del primer mes."
    if parcial:
        nota += " La última barra clara muestra solo lo registrado hasta el corte."
    fila = _seccion(ws, fila, "Tabla mensual", nota)


    encabezados = ["Mes", ctx["metrica"], "Variación", "Variación %"]
    formatos = {1: ctx["formato"], 2: FMT_SIGNO, 3: FMT_PCT_SIGNO}
    if sumable:
        encabezados.append("Acumulado")
        formatos[len(encabezados) - 1] = ctx["formato"]
    idx_meta = None
    if metas is not None and metas.notna().any():
        idx_meta = len(encabezados)
        encabezados += [_nombre_meta(_label(schema, meta_col)) if meta_col else "Meta", "Cumplimiento"]
        formatos[idx_meta], formatos[idx_meta + 1] = ctx["formato"], FMT_PCT
    encabezados.append("Registros")
    formatos[len(encabezados) - 1] = FMT_ENTERO
    inicio_otras = len(encabezados)
    for c in otras:
        encabezados.append(_label(schema, c))
        formatos[len(encabezados) - 1] = _formato_valores(numeric_valid(df[c]).dropna())
    otras_series = {}
    for c in otras:
        o = pd.DataFrame({"_p": periodos, "_v": numeric_valid(df[c])}).dropna()
        otras_series[c] = _agregar(o.groupby("_p")["_v"], calculo_automatico(df, schema, c)).reindex(serie.index)

    filas, acumulado, previo = [], 0.0, None
    for p, v in serie.items():
        v = float(v)
        acumulado += v
        var = v - previo if previo is not None else None
        var_pct = (var / abs(previo)) if (previo not in (None, 0) and var is not None) else None
        fila_v = [mes(p.to_timestamp(), True), v, var, var_pct]
        if sumable:
            fila_v.append(acumulado)
        if idx_meta is not None:
            mt = _num(metas.get(p))
            fila_v += [mt, (v / mt) if mt else None]
        fila_v.append(int(registros.get(p, 0)))
        for c in otras:
            fila_v.append(_num(otras_series[c].get(p)))
        filas.append(fila_v)
        previo = v
    anchos = {0: 12, 1: 16, 2: 14, 3: 12, 4: 16}
    anchos.update({j: 15 for j in range(5, len(encabezados))})
    total = None
    if sumable:
        total = ["Total", float(serie.sum()), None, None, None]
        if idx_meta is not None:
            mt = float(metas.sum())
            total += [mt, float(serie.reindex(metas.dropna().index).sum()) / mt if mt else None]
        total.append(int(registros.sum()))
        total += [None] * len(otras)
    cab, ultima = _tabla(ws, fila, encabezados, filas, formatos, anchos, total=total)
    primera_dato, ultima_dato = cab + 1, cab + len(filas)
    cerrados = ultima_dato - int(parcial)
    if parcial:
        celda = ws.cell(ultima_dato, 2)
        celda.value += "*"     # rótulo corto: es también la etiqueta del gráfico
        _nota(ws, ultima + 1, f"* {str(celda.value)[:-1]} va a medias: solo trae hasta el día {ctx['hasta'].day}. "
                              "No se compara ni se juzga contra un mes completo.", ancho=10)
        for j in range(2, 2 + len(encabezados)):
            ws.cell(ultima_dato, j).fill = PatternFill("solid", fgColor=PANEL)
        ws.cell(ultima_dato, 4).value = ws.cell(ultima_dato, 5).value = None
        if idx_meta is not None:
            ws.cell(ultima_dato, 3 + idx_meta).value = None
        ws.column_dimensions["B"].width = 37
    _como_tabla(ws, cab, ultima_dato, len(encabezados), "SerieMensual")
    _colorear_variacion(ws, f"E{primera_dato}:E{cerrados}")
    if idx_meta is not None:
        letra = get_column_letter(3 + idx_meta)
        _cumplimiento_condicional(ws, f"{letra}{primera_dato}:{letra}{cerrados}")
    if sumable:
        ctx["anual"] = serie[serie.index.year == serie.index[-1].year].sum()
    ctx["cambio"] = v = ws.cell(cerrados, 5).value
    titulo = f"{ws.cell(cerrados, 2).value} cerró en {_compacto(ws.cell(cerrados, 3).value)}"
    if v is not None:
        titulo += espanol(f" ({v:+.1%})")
    info = dict(hoja=ws.title, cab=cab, ultima=ultima_dato, formato_eje=_formato_compacto(serie.abs().max()),
                titulo=titulo, col_meta=2 + idx_meta if idx_meta is not None else None, parcial=bool(parcial))
    ws.add_chart(_evolucion(ws, info), f"B{ultima + 3}")
    if cerrados > primera_dato:
        cats = Reference(ws, min_col=2, min_row=primera_dato, max_row=cerrados)
        var_ref = Reference(ws, min_col=5, min_row=cab, max_row=cerrados)
        ws.add_chart(_grafico_barras(ws, "Cambio entre cierres", cats, [(var_ref, _en_color(SERIE))], "0%",
                                     ancho=13), f"G{ultima + 3}")
    if inicio_otras < len(encabezados):
        _nota(ws, ultima + 22, "Las demás métricas se suman o promedian según su tipo.")
    return info


def _evolucion(ws, info):
    cab, fin = info["cab"], info["ultima"]
    cats = Reference(ws, min_col=2, min_row=cab + 1, max_row=fin)
    ref = Reference(ws, min_col=3, min_row=cab, max_row=fin)
    ch = _grafico_barras(ws, info["titulo"], cats, [(ref, _en_color(MARCA))], info["formato_eje"],
                         ancho=13, alto=7, min_cero=all(ws.cell(i, 3).value >= 0 for i in range(cab + 1, fin + 1)))
    columnas = [3] + ([info["col_meta"]] if info["col_meta"] else [])
    tope = max((abs(float(v)) for j in columnas for i in range(cab + 1, fin + 1)
                for v in [ws.cell(i, j).value] if isinstance(v, (int, float))), default=0)
    _escala(ch, tope)
    if info["parcial"]:
        punto = DataPoint(idx=fin - cab - 1)
        punto.graphicalProperties.solidFill = _en_color("818CF8")
        punto.graphicalProperties.line.solidFill = _en_color("818CF8")
        ch.series[0].dPt.append(punto)
    if info["col_meta"]:
        linea = LineChart()
        linea.add_data(Reference(ws, min_col=info["col_meta"], min_row=cab, max_row=fin), titles_from_data=True)
        linea.set_categories(cats)
        _color_serie(linea.series[0], TINTA, linea=True)
        ch += linea
        from openpyxl.chart.legend import Legend
        # Arriba: abajo se encimaba con los meses, que van inclinados.
        ch.legend = Legend(legendPos="t")
    return ch



def _cumplimiento_condicional(ws, rango: str) -> None:
    from openpyxl.formatting.rule import FormulaRule
    c = rango.split(":")[0]
    corte = CERCA_DE_META / 100
    for op, tono in ((">=1", "bueno"), (f">={corte}", "medio"), (f"<{corte}", "malo")):
        color, fondo = ESTADO[tono]
        regla = FormulaRule(formula=[f"AND(ISNUMBER({c}),{c}{op})"], stopIfTrue=True,
                            font=Font(color=color, bold=True), fill=PatternFill("solid", fgColor=fondo))
        ws.conditional_formatting.add(rango, regla)


_TONO_LECTURA = {"malo": ESTADO["malo"][0], "bueno": ESTADO["bueno"][0], "medio": ESTADO["medio"][0]}


def _columnas_grupos(g: dict) -> list:
    """Las columnas de un bloque de «Por grupos»: (clave, título, formato, ancho)."""
    m = g["meses"]
    filas = g["filas"] + [g["total"]]
    hay = lambda k: any(f.get(k) is not None for f in filas)
    cols = [("nombre", " › ".join(map(str, g["niveles"])), None, 34)]
    cols.append(("mes", str(m["mes"]).capitalize(), "valor", 14))
    cols.append(("anterior", str(m["anterior"]).capitalize(), "valor", 14))
    cols.append(("var", "Var. vs mes anterior", FMT_PCT_SIGNO, 11))
    if hay("anio_pasado"):
        cols += [("anio_pasado", str(m["anio_pasado"]).capitalize(), "valor", 14),
                 ("var_aa", "Var. vs año pasado", FMT_PCT_SIGNO, 11)]
    if hay("acumulado"):
        cols += [("acumulado", f"Año {m['anio']} a la fecha", "valor", 14),
                 ("var_acum", "Var. año corrido", FMT_PCT_SIGNO, 11)]
    if g["con_meta"] and hay("meta"):
        cols += [("meta", f"Meta {m['mes']}", "valor", 14), ("cumplimiento", f"Cumplimiento {m['mes']}", FMT_PCT, 12)]
    if g["con_meta"] and hay("cumpl_anio") and m.get("anio_meta"):
        cols += [("cumpl_anio", f"Cumplimiento {m['anio_meta']}", FMT_PCT, 12)]
    if g["suma"]:
        cols += [("part_grupo", "Parte de su grupo", FMT_PCT, 11), ("part_total", "Parte del total", FMT_PCT, 11)]
    cols.append(("posicion", "Puesto en su grupo", None, 11))
    cols.append(("lectura", "Lectura", None, 46))
    if hay("en_curso") and m.get("en_curso"):
        cols.append(("en_curso", f"{str(m['en_curso']).capitalize()} a la fecha (va a medias)", "valor", 15))
        if g["con_meta"] and hay("cumpl_en_curso"):
            normal = f" · lo normal hoy: {g['normal_hoy']:.0%}" if g.get("normal_hoy") else ""
            cols += [("meta_en_curso", f"Meta {m['en_curso']}", "valor", 14),
                     ("cumpl_en_curso", f"Cumplimiento a la fecha{normal}", FMT_PCT, 15)]
    return cols


def _bloque_grupos(ws, fila: int, g: dict, ctx: dict, cols: list) -> int:
    """Un bloque de la hoja «Por grupos»: encabezado, el total y cada grupo con sus miembros
    debajo, en esquema de Excel (filas agrupadas que se pliegan con los botones 1·2·3). `cols`:
    las mismas para todos los bloques de la hoja, así las columnas quedan alineadas."""
    filas = g["filas"]
    formato_valor = _formato_compacto(max([abs(f["mes"] or 0) for f in filas] + [abs(g["total"]["mes"] or 0)]))
    if formato_valor == FMT_ENTERO:
        formato_valor = ctx.get("formato") or FMT_ENTERO

    ws.__dict__.setdefault("_primera_cabecera", fila)
    cabecera = fila
    for j, (_, titulo, _, ancho) in enumerate(cols):
        c = ws.cell(row=fila, column=2 + j, value=titulo)
        c.font = Font(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=TINTA)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        letra = get_column_letter(2 + j)
        ws.column_dimensions[letra].width = max(ws.column_dimensions[letra].width or 0, ancho)
    ws.row_dimensions[fila].height = 44

    def _escribir(f, fila_, estilo):
        for j, (clave, _, fmt, _) in enumerate(cols):
            v = f.get(clave)
            if clave == "posicion":
                v = f"{f['posicion']}.º de {f['hermanos']}" if f.get("posicion") and (f.get("hermanos") or 0) > 1 else ""
            elif clave == "nombre":
                v = _texto(v)
            c = ws.cell(row=fila_, column=2 + j, value=v)
            if isinstance(v, str) and v.startswith("="):
                c.data_type = "s"
            if isinstance(v, (int, float)) and fmt:
                c.number_format = formato_valor if fmt == "valor" else fmt
            c.border = _BORDE
            c.alignment = Alignment(vertical="center", indent=(f["nivel"] * 2 if clave == "nombre" and f["nivel"] > 0 else 0),
                                    wrap_text=clave == "lectura")
            if estilo == "total":
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor=_en_color(MARCA))
            elif estilo == "grupo":
                c.font = Font(bold=True, color=TINTA)
                c.fill = PatternFill("solid", fgColor=PANEL)
            elif estilo == "sub":
                c.font = Font(bold=True, color=TINTA, size=10)
            if clave == "lectura" and f.get("tono") and estilo != "total":
                c.font = Font(bold=True, color=_TONO_LECTURA.get(f["tono"], TINTA), size=10)
            if clave == "cumpl_en_curso" and f.get("tono_en_curso") and estilo != "total" and v is not None:
                # Contra lo normal a esta altura del mes, no contra el 100 %: el mes no ha terminado.
                c.font = Font(bold=True, color=ESTADO[f["tono_en_curso"]][0])
                c.fill = PatternFill("solid", fgColor=ESTADO[f["tono_en_curso"]][1])
        # La lectura puede traer dos frases (el mes cerrado y el mes en curso atrasado): la fila crece.
        ancho_lectura = next((a for k, _t, _f, a in cols if k == "lectura"), 46)
        ws.row_dimensions[fila_].height = _alto_fila([(f.get("lectura") or "", ancho_lectura)],
                                                     20 if estilo == "grupo" else 15)

    fila += 1
    _escribir(dict(g["total"], nombre="Total", lectura=""), fila, "total")
    primera = fila + 1
    ultimo_nivel = len(g["niveles"]) - 1
    for f in filas:
        fila += 1
        estilo = "grupo" if f["nivel"] == 0 else ("sub" if f["nivel"] < ultimo_nivel else "")
        _escribir(f, fila, estilo)
        if f["nivel"] > 0:
            ws.row_dimensions[fila].outlineLevel = f["nivel"]
    ultima = fila
    if ultima >= primera:
        letras = {clave: get_column_letter(2 + j) for j, (clave, *_rest) in enumerate(cols)}
        for clave in ("var", "var_aa", "var_acum"):
            if clave in letras:
                _colorear_variacion(ws, f"{letras[clave]}{primera}:{letras[clave]}{ultima}")
        for clave in ("cumplimiento", "cumpl_anio"):
            if clave in letras:
                _cumplimiento_condicional(ws, f"{letras[clave]}{primera}:{letras[clave]}{ultima}")
        for clave in ("part_grupo", "part_total"):
            if clave in letras:
                ws.conditional_formatting.add(f"{letras[clave]}{primera}:{letras[clave]}{ultima}",
                                              DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                          color=_en_color(MARCA)))
    return fila + 2, cabecera


def _hoja_grupos(wb, df, schema, ctx, metas=None) -> str | None:
    """«Por grupos»: la información ordenada como la lee un gerente (core/grupos.py).

    Cada agrupación del archivo (Región › Asesor; aparte, Categoría › Producto) en un
    bloque: el total, cada grupo con su subtotal y sus miembros debajo, del mayor al menor,
    con el mes, el anterior, el año pasado, el año corrido, la meta, la parte de su grupo
    y del total, su puesto entre sus hermanos y una lectura. Las filas quedan agrupadas en
    el esquema de Excel: con los botones 1·2·3 de la izquierda se ven solo los grupos o
    todo el detalle."""
    from ui import cache_datos as CD
    metrica = ctx.get("primary")
    bloques = []
    clave = CD.firma(df, schema)
    for c in CD.agrupaciones(clave, df, schema, metrica):
        g = CD.grupos_informe((clave, CD.firma_tabla(metas)), df, schema, metrica, metas, c)
        if g and g["filas"]:
            bloques.append(g)
    if not bloques:
        return None
    g0 = bloques[0]
    ws = _hoja(wb, "Por grupos", "La información por grupos",
               f"{ctx['metrica']} de {g0['meses']['mes']} · cada grupo con su subtotal y sus miembros debajo, "
               "del mayor al menor", color=_en_color(MARCA), ancho=14)
    ws.sheet_properties.outlinePr.summaryBelow = False
    fila = 5
    fila = _nota(ws, fila, "Cómo leerla: usa los botones 1 · 2 · 3 de la izquierda (o los signos + y −) para ver solo los "
                           "grupos o abrir el detalle. «Parte de su grupo» dice qué parte de su grupo hace cada uno; la "
                           "lectura compara a cada uno con SU grupo completo («cae más que su grupo» = su variación "
                           f"está 10 puntos o más por debajo de la de su grupo). Mes analizado: {g0['meses']['mes']}"
                           + (f"; {g0['meses']['en_curso']} va a medias y se muestra aparte, en la última columna."
                              if g0["meses"].get("en_curso") else "."), ancho=14) + 1
    # Todos los bloques con las mismas columnas (las de todos, en el mismo orden): alineadas y
    # con el mismo ancho. Un bloque sin meta deja esas celdas vacías.
    cols, vistas = [], set()
    for g in bloques:
        for col in _columnas_grupos(g):
            if col[0] not in vistas:
                vistas.add(col[0])
                cols.append(col)
    orden = [c[0] for c in _columnas_grupos(bloques[0])]
    cols.sort(key=lambda c: orden.index(c[0]) if c[0] in orden else len(orden))
    cols[0] = ("nombre", "Grupo", None, 34)
    # Sin inmovilizar paneles: en las hojas de informe partía los gráficos y escondía filas
    # (tests/excel_informe_test.py).
    for g in bloques:
        titulo = " › ".join(map(str, g["niveles"]))
        if g["alias"]:
            titulo += "  (" + ", ".join(f"{a} = {b}" for a, b in g["alias"].items()) + ")"
        nota = ("Cada uno pertenece a un solo grupo de arriba." if g["anidada"] else
                "Estas columnas no están una dentro de la otra: se agrupa por la primera y, dentro, por la segunda.")
        if g["con_meta"]:
            con = g["niveles"][:g["niveles_con_meta"]]
            nota += (" La meta de cada grupo es la suma de las de sus miembros." if len(con) == len(g["niveles"]) else
                     (f" La meta está fijada por {' y '.join(map(str, con))}: más abajo no se reparte a ojo." if con else
                      " La meta no está fijada por estas columnas: solo el total la trae."))
        fila = _seccion(ws, fila, titulo, nota, ancho=14)
        propias = [("nombre", " › ".join(map(str, g["niveles"])), None, 34)] + cols[1:]
        fila, _cab = _bloque_grupos(ws, fila, g, ctx, propias)
        if not ws.print_title_rows:
            ws.print_title_rows = f"{_cab}:{_cab}"
    return ws.title


def _estado_segmento(reg):
    c = _num(reg.get("cumplimiento_mes"))
    v = _num(reg.get("vs_mes_anterior"))
    if c is None and v is None:
        return "Sin base", "info", "Sin cierre comparable"
    tono = tono_cumplimiento(c if c is not None else 1 + v)
    nombre, color = {"bien": ("● Bien", "bueno"), "alerta": ("● En riesgo", "medio"),
                     "mal": ("● Mal", "malo")}[tono]
    motivo = f"{c:.1%} de su meta" if c is not None else f"{v:+.1%} vs. mes anterior"
    return nombre, color, espanol(motivo)


def _hoja_por_dimension(wb, df, schema, ctx, dimension):
    """Usa los mismos cierres y denominadores que las fichas, antes de recortar el gráfico."""
    info = ctx["dimensiones"].get(dimension)
    etiqueta = _label(schema, dimension)
    if info:
        tabla = ordenar(info["tabla"])
        periodo = ctx["cierre"]
        suma = info["suma"]
    else:
        cuadro = cuadro_comparativo(df, schema, dimension, ctx["primary"], limite=None)
        if not cuadro or not cuadro["filas"]:
            return None
        tabla = pd.DataFrame([dict(segmento=f["nombre"], mes=f["valor"]) for f in cuadro["filas"]])
        periodo, suma = ctx["periodo"], cuadro["aditiva"]
        if suma and tabla.mes.sum():
            tabla["participacion"] = tabla.mes / tabla.mes.sum()
        tabla = ordenar(tabla)
    n = len(tabla)
    meta = "cumplimiento_mes" in tabla and tabla.cumplimiento_mes.notna().any()
    ws = _hoja(wb, f"Por {etiqueta}", f"Cómo va cada {singular(etiqueta)}",
               f"{ctx['metrica']}   /   {periodo}   ·   Grupo completo de {n} elementos", ancho=9)
    fila = _seccion(ws, 5, "Desempeño y peso",
                    "Cada uno frente a su meta o, si no la tiene, frente a su mes anterior completo. "
                    "Sin referencia solo se muestra el peso. El puesto se calcula antes de limitar la lista.", ancho=9)
    columnas = ["Posición", etiqueta, ctx["metrica"]]
    formatos = {0: FMT_ENTERO, 2: ctx["formato"]}
    if meta:
        columnas += ["Meta", "Cumplimiento"]
        formatos.update({3: ctx["formato"], 4: FMT_PCT})
    indice = len(columnas)
    columnas += ["Vs. mes anterior", f"Participación (de {n})", f"vs promedio de los {n}", "Estado", "Por qué"]
    formatos.update({indice: FMT_PCT_SIGNO, indice + 1: FMT_PCT, indice + 2: FMT_PCT_SIGNO})
    promedio = tabla.mes.mean()
    filas, tonos = [], []
    for r in tabla.head(MAX_POR_DIMENSION).to_dict("records"):
        estado, tono, motivo = _estado_segmento(r)
        tonos.append(tono)
        valor = _num(r["mes"])
        fila_dato = [_num(r["posicion"]), _texto(r["segmento"]), valor]
        if meta:
            fila_dato += [_num(r.get("meta_mes")), _num(r.get("cumplimiento_mes"))]
        vs = _num((valor - promedio) / abs(promedio)) if promedio and valor is not None else None
        filas.append(fila_dato + [_num(r.get("vs_mes_anterior")), _num(r.get("participacion")), vs, estado, motivo])
    anchos = {j: 16 for j in range(len(columnas))}
    anchos.update({0: 12, 1: 26, indice + 3: 19, indice + 4: 33})
    total = [None, f"Total de los {n}", _num(tabla.mes.sum())] if suma else None
    cab, fin = _tabla(ws, fila, columnas, filas, formatos, anchos, total=total)
    ultima = cab + len(filas)
    _como_tabla(ws, cab, ultima, len(columnas), f"Por_{etiqueta}")
    for i, tono in enumerate(tonos, cab + 1):
        _pintar_estado(ws.cell(i, indice + 5), tono)
        ws.row_dimensions[i].height = 22
    letra = get_column_letter(indice + 3)
    if suma:
        ws.conditional_formatting.add(f"{letra}{cab + 1}:{letra}{ultima}",
                                      DataBarRule(start_type="num", start_value=0, end_type="max",
                                                  color=_en_color(MARCA)))
    if meta:
        _cumplimiento_condicional(ws, f"F{cab + 1}:F{ultima}")
    clave = "cumplimiento_mes" if meta else "vs_mes_anterior"
    comparables = tabla.dropna(subset=[clave]) if clave in tabla else tabla.iloc[:0]
    if comparables.empty:
        titulo = f"Peso por {singular(etiqueta)} · {n} elementos"
    else:
        primero = comparables.iloc[0]
        titulo = espanol(f"{primero.segmento} · {primero[clave]:.1%} " +
                         ("de su meta" if meta else "vs. mes anterior"))
    # Los extremos se leen juntos incluso cuando hay centenares de filas.
    muestra = comparables if len(comparables) <= 8 else pd.concat([comparables.head(4), comparables.tail(4)])
    if muestra.empty:
        muestra = tabla.head(8)
        clave = "mes"
    fmt = FMT_PCT if meta else FMT_PCT_SIGNO if clave != "mes" else ctx["formato"]
    fila_g = _seccion(ws, fin + 3, f"{periodo}   ·   {len(muestra)} de {n}", ancho=8)
    valores = [[_texto(r["segmento"]), _num(r[clave])] for r in muestra.to_dict("records")]
    cab_g, _ = _tabla(ws, fila_g, [etiqueta, "Cumplimiento" if meta else columnas[indice] if clave != "mes"
                                     else ctx["metrica"]], valores, {1: fmt})
    datos = dict(hoja=ws.title, cab=cab_g, top=len(valores), titulo=titulo, formato=fmt, dimension=etiqueta,
                 min_cero=all((v or 0) >= 0 for _, v in valores), usa_meta=meta)
    ws.add_chart(_comparacion(ws, datos), f"E{cab_g}")
    if suma and n >= 3 and tabla.mes.min() >= 0 and tabla.mes.sum() > 0:
        orden = tabla.sort_values("mes", ascending=False)
        pesos = [[str(r.segmento), r.mes] for r in orden.head(6).itertuples()]
        if n > 6:
            pesos.append(["Otros", orden.mes.iloc[6:].sum()])
        cab_p, fin_p = _tabla(ws, cab_g + 17, [etiqueta, ctx["metrica"]], pesos, {1: ctx["formato"]})
        ws.add_chart(_grafico_dona(f"Participación por {singular(etiqueta)}",
                                   Reference(ws, min_col=2, min_row=cab_p + 1, max_row=fin_p),
                                   Reference(ws, min_col=3, min_row=cab_p, max_row=fin_p), len(pesos)), f"E{cab_p}")
    return datos


def _comparacion(ws, datos):
    cab, fin = datos["cab"], datos["cab"] + datos["top"]
    cats = Reference(ws, min_col=2, min_row=cab + 1, max_row=fin)
    ref = Reference(ws, min_col=3, min_row=cab, max_row=fin)
    return _grafico_barras(ws, datos["titulo"], cats, [(ref, _en_color(MARCA))], datos["formato"],
                           horizontal=True, ancho=13, alto=7, etiquetas=True, min_cero=datos["min_cero"])


def _graficos_portada(ws, fila, tendencia, ranking):
    if tendencia:
        ws.add_chart(_evolucion(ws.parent[tendencia["hoja"]], tendencia), f"B{fila}")
    if ranking:
        ws.add_chart(_comparacion(ws.parent[ranking["hoja"]], ranking), f"{'H' if tendencia else 'B'}{fila}")


def _hoja_matriz(wb, df, schema, ctx, dims) -> None:
    """Cruces tipo tabla dinámica ya calculados, con mapa de calor: dimensión
    × mes y, si hay dos dimensiones, una contra la otra."""
    cruces = []
    if ctx["fecha_col"] and dims:
        cruces.append((dims[0], PERIODO, f"{_label(schema, dims[0])} × mes"))
    if len(dims) >= 2:
        cruces.append((dims[0], dims[1], f"{_label(schema, dims[0])} × {_label(schema, dims[1])}"))
    if ctx["fecha_col"] and len(dims) >= 2:
        cruces.append((dims[1], PERIODO, f"{_label(schema, dims[1])} × mes"))
    resultados = []
    for filas, columnas, titulo in cruces:
        try:
            r = tabla_cruzada(df, schema, filas, columnas, ctx["primary"], max_filas=40, max_columnas=24)
        except Exception:
            r = None
        if r is not None:
            resultados.append((filas, titulo, r))
    if not resultados:
        return
    ws = _hoja(wb, "Matriz", "Matrices cruzadas",
               f"{ctx['metrica']} ({resultados[0][2]['calculo'].lower()}) cruzada por dimensiones y por mes. "
               "Color más intenso = valor más alto.", color=CATEGORICA[2], ancho=14)
    fila = 5
    for dim_filas, titulo, r in resultados:
        matriz = r["matriz"]
        sumable = r["sumable"]
        fila = _seccion(ws, fila, titulo, " · ".join(_texto(h) for h in r.get("hallazgos", [])[:3]), ancho=14)
        encabezados = [_label(schema, dim_filas)] + [str(c) for c in matriz.columns] + (["Total"] if sumable else [])
        # Una combinación sin actividad se muestra como «–»: una matriz llena
        # de ceros esconde las cifras que importan.
        sin_cero = ctx["formato"] + ';-' + ctx["formato"] + ';"–"'
        formatos = {j: sin_cero for j in range(1, len(encabezados))}
        filas = []
        for nombre, valores in matriz.iterrows():
            v = [str(nombre)] + [_num(x) for x in valores.tolist()]
            if sumable:
                v.append(_num(valores.sum()))
            filas.append(v)
        total = None
        if sumable:
            total = ["Total"] + [_num(matriz[c].sum()) for c in matriz.columns] + [_num(matriz.values.sum())]
        anchos = {0: 24}
        anchos.update({j: 12 for j in range(1, len(encabezados))})
        cab, ultima = _tabla(ws, fila, encabezados, filas, formatos, anchos, total=total)
        fin_col = get_column_letter(1 + len(matriz.columns) + 1)
        ws.conditional_formatting.add(
            f"C{cab + 1}:{fin_col}{cab + len(filas)}",
            ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="8DB9EC"))
        if sumable:
            letra_t = get_column_letter(2 + len(encabezados) - 1)
            ws.conditional_formatting.add(f"{letra_t}{cab + 1}:{letra_t}{cab + len(filas)}",
                                          DataBarRule(start_type="num", start_value=0, end_type="max", color=_en_color(MARCA)))
        fila = ultima + 3


def _hoja_plan(wb, plan: dict, ctx) -> dict | None:
    planes = (plan or {}).get("planes") or []
    if not planes:
        return None
    from openpyxl.comments import Comment
    ws = _hoja(wb, "Plan de acción", "Plan de acción", "Responsables propuestos · Importes en la métrica principal",
               ancho=7)
    fila = _seccion(ws, 5, "Prioridades de la semana",
                    "El importe es la brecha mensual estimada. Las notas de cada acción contienen el plan completo.",
                    ancho=7)
    encabezados = ["Prioridad", "Qué hacer", "Quién", "Valor al mes", "Meta semanal", "Cómo se mide"]
    filas = []
    for p in planes:
        casos = p.get("casos") or []
        semanal = sum(c["semanal"] for c in casos) if casos else "Por definir"
        filas.append([_ESTADO_PLAN.get(p.get("estado"), ("Revisar",))[0], p["titulo"], responsable(p, ctx.get("personas")),
                      _num(p.get("impacto")) or "Sin estimar", semanal, espanol(p.get("medir"))])
    cab, ultima = _tabla(ws, fila, encabezados, filas, {3: ctx["formato"], 4: ctx["formato"]},
                         {0: 15, 1: 32, 2: 25, 3: 18, 4: 18, 5: 45}, envolver={1, 2, 5})
    _como_tabla(ws, cab, ultima, 6, "Acciones")
    for i, p in enumerate(planes, cab + 1):
        _pintar_estado(ws.cell(i, 2), _ESTADO_PLAN.get(p.get("estado"), ("", "info"))[1])
        detalle = [p.get("situacion"), p.get("por_que"), *(p.get("pasos") or []), p.get("control"), p.get("alarma")]
        ws.cell(i, 3).comment = Comment("\n".join(espanol(x) for x in detalle if x), "Informe", 300, 460)


    casos = [(p, c) for p in planes for c in (p.get("casos") or [])]
    if casos:
        fila = _seccion(ws, ultima + 3, "Metas por caso",
                        "Objetivo del próximo mes para cada caso, con su brecha, el ritmo semanal para lograrlo y si "
                        "es factible según su propia historia.", ancho=10)
        enc = ["Frente", "Caso", "Actual", "Objetivo", "Brecha", "Por semana", "Referencia", "Factibilidad", "Lectura"]
        filas = [[_texto(p.get("titulo")), _texto(c.get("nombre")), _num(c.get("actual")), _num(c.get("objetivo")),
                  _num(c.get("brecha")), _num(c.get("semanal")), _texto(c.get("referencia")),
                  _texto(c.get("factibilidad_txt") or c.get("factibilidad")), _texto(c.get("lectura"))]
                 for p, c in casos]
        f = ctx["formato"]
        cab, fin = _tabla(ws, fila, enc, filas, {2: f, 3: f, 4: f, 5: f}, envolver={0, 6, 7, 8},
               anchos={0: 24, 1: 22, 2: 14, 3: 14, 4: 14, 5: 14, 6: 26, 7: 34, 8: 58})
        _como_tabla(ws, cab, fin, len(enc), "MetasCasos")
    return {"hoja": ws.title}


def _hoja_hallazgos(wb, dashboard, ctx) -> None:
    alertas = [a for a in (dashboard.get("alerts") or []) if isinstance(a, dict)]
    hallazgos = [h for h in (dashboard.get("insights") or []) if isinstance(h, dict)]
    # Las alertas de meta agregadas por fila y las comparaciones incompletas no son comparables.
    def comparable(f):
        texto = str(f.get("finding") or f.get("text") or f.get("message") or "")
        return not (("meta" in str(f.get("title")).lower() and ctx["metas"] is not None)
                    or "periodo parece incompleto" in texto)

    alertas = [a for a in alertas if comparable(a)]
    hallazgos = [h for h in hallazgos if comparable(h)]
    if not alertas and not hallazgos:
        return
    ws = _hoja(wb, "Hallazgos", "Alertas y hallazgos",
               "Lo que detectó el análisis automático, con la evidencia y qué revisar.", color=CATEGORICA[3], ancho=8)
    fila = 5
    if alertas:
        fila = _seccion(ws, fila, "Alertas", "Ordenadas por urgencia. «Impacto» es el monto en juego cuando el "
                                             "análisis lo pudo calcular.", ancho=8)
        filas = [[_texto(a.get("severity") or "Media"), _texto(a.get("title")), _texto(a.get("text") or a.get("message")),
                  _texto(a.get("action")), _texto(a.get("implication")), _num(a.get("impacto"))] for a in alertas]
        cab, fila = _tabla(ws, fila, ["Severidad", "Alerta", "Detalle", "Qué hacer", "Implicación", "Impacto"], filas,
                           {5: ctx["formato"]}, {0: 12, 1: 26, 2: 50, 3: 42, 4: 42, 5: 14}, envolver={1, 2, 3, 4})
        for i, a in enumerate(alertas):
            _pintar_estado(ws.cell(row=cab + 1 + i, column=2),
                           _SEVERIDAD.get(str(a.get("severity") or "").lower(), "medio"))
        fila += 3
    if hallazgos:
        fila = _seccion(ws, fila, "Hallazgos", "Favorable, atención o informativo, con los nombres y cifras que "
                                               "los sustentan.", ancho=8)
        filas = []
        for h in hallazgos:
            evidencia = "\n".join(
                f"{_texto(e.get('nombre'))}: {_texto(e.get('valor'))}" + (f" ({_texto(e.get('detalle'))})" if e.get("detalle") else "")
                for e in (h.get("evidence") or []) if isinstance(e, dict))
            filas.append([_TIPO_HALLAZGO.get(h.get("kind"), ("Informativo", "info"))[0], _texto(h.get("title")),
                          _texto(h.get("finding") or h.get("text")), evidencia, _texto(h.get("implication")),
                          _texto(h.get("action")), _texto(h.get("confidence") or "Media")])
        cab, _ = _tabla(ws, fila, ["Tipo", "Hallazgo", "Detalle", "Evidencia", "Implicación", "Qué hacer", "Confianza"],
                        filas, anchos={0: 12, 1: 26, 2: 50, 3: 34, 4: 42, 5: 42, 6: 11}, envolver={1, 2, 3, 4, 5})
        for i, h in enumerate(hallazgos):
            _pintar_estado(ws.cell(row=cab + 1 + i, column=2), _TIPO_HALLAZGO.get(h.get("kind"), ("", "info"))[1])


def _vacios(serie):
    from core.etiquetas import recortar
    nulos = int(serie.isna().sum())
    if pd.api.types.is_string_dtype(serie.dtype) or isinstance(serie.dtype, pd.CategoricalDtype):
        nulos += int(recortar(serie).eq("").sum())
    return nulos


def _hoja_estadistica(wb, df, schema, dashboard, objetivos, faltantes) -> None:
    ws = _hoja(wb, "Estadística", "Estadística y calidad del dato",
               "Para verificar las cifras: valores típicos, dispersión y qué tan completas vienen las columnas.",
               color=GRIS, ancho=10)
    fila = 5
    stats = dashboard.get("statistics")
    if isinstance(stats, pd.DataFrame) and not stats.empty:
        fila = _seccion(ws, fila, "Columnas numéricas",
                        "La mediana es el caso típico (la mitad está por encima y la mitad por debajo); si se aleja "
                        "mucho del promedio, hay valores extremos que lo arrastran.")
        filas = []
        for _, r in stats.iterrows():
            col = r.get("Columna")
            suma = _num(numeric_valid(df[col]).sum()) if col in df.columns and col not in objetivos else None
            filas.append([_label(schema, col), _num(r.get("N")), suma, _num(r.get("Media")), _num(r.get("Mediana")),
                          _num(r.get("Std")), _num(r.get("Min")), _num(r.get("Q1")), _num(r.get("Q3")), _num(r.get("Max"))])
        fmt = {j: FMT_DECIMAL for j in range(2, 10)}
        fmt[1] = FMT_ENTERO
        _, fila = _tabla(ws, fila, ["Columna", "Con dato", "Suma", "Promedio", "Mediana", "Desviación", "Mínimo",
                                    "Percentil 25", "Percentil 75", "Máximo"], filas, fmt,
                         {0: 26, **{j: 14 for j in range(1, 10)}})
        fila += 3
    tipos = {}
    for clave, nombre in (("dates", "Fecha"), ("metrics", "Numérica"), ("categorical", "Categoría"),
                          ("ids", "Identificador"), ("geography", "Geografía"), ("text", "Texto"),
                          ("emails", "Correo")):
        for c in schema.get(clave, []) or []:
            tipos.setdefault(c, nombre)
    fila = _seccion(ws, fila, "Calidad por columna", "Vacíos = celdas sin dato. Un identificador (cédula, NIT, código) "
                                                     "no se suma aunque sea un número.")
    filas = []
    n = max(len(df), 1)
    for c in df.columns:
        vacios = faltantes[c]
        vacios = min(vacios, len(df))
        ejemplo = df[c].dropna()
        ejemplo = _texto(ejemplo.iloc[0]) if not ejemplo.empty else ""
        filas.append([_texto(c), tipos.get(c, "Otro"), vacios, vacios / n, int(df[c].nunique(dropna=True)), ejemplo[:60]])
    cab, fin = _tabla(ws, fila, ["Columna", "Tipo detectado", "Vacíos", "% vacío", "Valores distintos", "Ejemplo"],
                      filas, {2: FMT_ENTERO, 3: FMT_PCT, 4: FMT_ENTERO}, {0: 26, 1: 16, 2: 11, 3: 11, 4: 14, 5: 30})
    ws.conditional_formatting.add(f"E{cab + 1}:E{fin}",
                                  DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color=_en_color("818CF8")))


# ── Datos y tablas dinámicas ──────────────────────────────────────────────

def _encabezados_unicos(columnas) -> list[str]:
    usados, salida = set(), []
    for i, c in enumerate(columnas, 1):
        base = re.sub(r"\s+", " ", ILLEGAL_CHARACTERS_RE.sub("", str(c))).strip()[:250] or f"Columna {i}"
        nombre, k = base, 2
        while nombre.lower() in usados:
            nombre, k = f"{base} ({k})", k + 1
        usados.add(nombre.lower())
        salida.append(nombre)
    return salida


def _columna_para_celdas(serie: pd.Series) -> tuple[list, str | None]:
    """Valores listos para openpyxl y el formato numérico de la columna."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        s = serie
        if getattr(s.dt, "tz", None) is not None:
            s = s.dt.tz_localize(None)
        codigos, fechas = pd.factorize(s)
        valores = np.append(fechas.to_pydatetime(), None)[codigos].tolist()
        solo_fecha = all(v is None or (v.hour == 0 and v.minute == 0 and v.second == 0) for v in valores[:2000])
        return valores, FMT_FECHA if solo_fecha else "dd/mm/yyyy hh:mm"
    if pd.api.types.is_bool_dtype(serie):
        return [None if pd.isna(v) else ("Sí" if v else "No") for v in serie], None
    if pd.api.types.is_numeric_dtype(serie):
        numeros = serie.to_numpy(dtype="float64", na_value=np.nan)
        valores = np.where(np.isfinite(numeros), numeros, None).tolist()
        return valores, _formato_valores(v for v in valores if v is not None)
    if len(serie) > 2000 and pd.api.types.infer_dtype(serie, skipna=True) == "string":
        codigos, unicos = pd.factorize(serie)
        textos = [ILLEGAL_CHARACTERS_RE.sub("", v)[:LARGO_CELDA] for v in unicos]
        return np.asarray(textos + [None], dtype=object)[codigos].tolist(), None
    salida = []
    for v in serie:
        if _es_nulo(v):
            salida.append(None)
        elif isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
            salida.append(_num(v))
        elif isinstance(v, (datetime, date, pd.Timestamp)):
            try:
                t = pd.Timestamp(v)
                salida.append((t.tz_localize(None) if t.tzinfo else t).to_pydatetime())
            except Exception:
                salida.append(_texto(v))
        else:
            salida.append(ILLEGAL_CHARACTERS_RE.sub("", str(v))[:LARGO_CELDA])
    return salida, None


def _hoja_datos(wb, df: pd.DataFrame, ctx, nombre: str = "Datos", titulo_tabla: str = "TablaDatos",
                periodo_col: str | None = None) -> dict:
    """Los datos como tabla de Excel (filtros, bandas y encabezado fijo). Si
    hay fecha se agrega «Periodo (mes)» al final: es el eje por mes de las
    tablas dinámicas y sirve para filtrar por mes sin fórmulas."""
    ws = wb.create_sheet(_nombre_hoja(wb, nombre))
    ws.sheet_properties.tabColor = TINTA
    datos = df.iloc[:MAX_FILAS_EXCEL - 1]
    encabezados = _encabezados_unicos(datos.columns)
    columnas = []
    formatos = []
    for c in datos.columns:
        valores, fmt = _columna_para_celdas(datos[c])
        columnas.append(valores)
        formatos.append(fmt)
    extra = None
    if periodo_col and periodo_col in datos.columns:
        per = a_datetime(datos[periodo_col], errors="coerce").dt.to_period("M")
        extra = _encabezados_unicos(encabezados + ["Periodo (mes)"])[-1]
        encabezados.append(extra)
        codigos, meses = pd.factorize(per)
        columnas.append(np.asarray([str(m) for m in meses] + [None], dtype=object)[codigos].tolist())
        formatos.append(None)
    ws.append(encabezados)
    for celda in ws[1]:
        celda.font = Font(bold=True, color="FFFFFF", size=11)
        celda.fill = PatternFill("solid", fgColor=_en_color(MARCA))
    ws.row_dimensions[1].height = 26
    n = len(datos)
    if n * len(columnas) >= UMBRAL_DATOS_XML:
        # openpyxl conserva encabezado, anchos, tabla, relaciones y dinámicas. Los registros
        # se escriben directamente al comprimir el libro, sin materializar millones de Cell.
        ctx.setdefault("_datos_xml", []).append((ws, columnas, formatos))
        ws.cell(n + 1, len(columnas))  # dimensión completa de la hoja en el XML
    else:
        for valores in zip(*columnas):
            ws.append(list(valores))
        for j, fmt in enumerate(formatos, 1):
            if fmt:
                for (celda,) in ws.iter_rows(min_row=2, max_row=n + 1, min_col=j, max_col=j):
                    celda.number_format = fmt
            else:
                # Un texto que empieza con "=" no es una fórmula: sin esto Excel
                # lo ejecutaría (o marcaría el archivo como dañado).
                for k, v in enumerate(columnas[j - 1]):
                    if isinstance(v, str) and v.startswith("="):
                        ws.cell(row=k + 2, column=j).data_type = "s"
        if not n:
            ws.append([None] * len(encabezados))
    for j in range(1, len(formatos) + 1):
        muestra = [len(str(v)) for v in columnas[j - 1][:300] if v is not None]
        ancho = max(len(encabezados[j - 1]), min(max(muestra, default=0), 50)) + 2
        ws.column_dimensions[get_column_letter(j)].width = max(9, min(ancho, 52))
    ultima_col = get_column_letter(len(encabezados))
    ref = f"A1:{ultima_col}{max(n + 1, 2)}"
    # Evita que openpyxl recorra ws[ref] entero solo para inferir los nombres de la fila 1.
    tabla = Table(displayName=titulo_tabla, ref=ref, autoFilter=AutoFilter(ref=ref),
                  tableColumns=[TableColumn(id=j, name=nombre) for j, nombre in enumerate(encabezados, 1)])
    tabla.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
    ws.add_table(tabla)
    ws.freeze_panes = "A2"
    if len(df) > n:
        ws.cell(row=1, column=len(encabezados) + 2,
                value=f"Se incluyen las primeras {miles(n)} filas de {miles(len(df))} (límite de Excel).")
    return {"ws": ws, "encabezados": encabezados, "columnas": columnas, "n": n, "ref": ref, "periodo": extra}


def _items_eje(valores: list) -> tuple[list, list]:
    """Valores distintos de un campo de la dinámica, tipados como en la celda."""
    vistos, items = set(), []
    for v in valores:
        clave = ("n", float(v)) if isinstance(v, (int, float)) else ("m", None) if v is None else ("s", str(v))
        if clave not in vistos:
            vistos.add(clave)
            items.append(clave)
    items.sort(key=lambda x: (x[0] == "m", x[0], x[1] if x[1] is not None else 0))
    shared = [Number(v=x[1]) if x[0] == "n" else Missing() if x[0] == "m" else Text(v=x[1]) for x in items]
    return items, shared


def _cache_dinamica(datos: dict, ejes: set[int]) -> CacheDefinition:
    campos = []
    for j, nombre in enumerate(datos["encabezados"]):
        valores = datos["columnas"][j]
        if j in ejes:
            items, shared = _items_eje(valores)
            si = SharedItems(_fields=shared, count=len(shared))
            if any(x[0] == "m" for x in items):
                si.containsBlank = True
            if all(x[0] == "n" for x in items if x[0] != "m"):
                si.containsSemiMixedTypes, si.containsString, si.containsNumber = False, False, True
            campos.append(CacheField(name=nombre, sharedItems=si))
        else:
            campos.append(CacheField(name=nombre, sharedItems=SharedItems()))
    hoja = datos["ws"].title
    return CacheDefinition(
        cacheSource=CacheSource(type="worksheet", worksheetSource=WorksheetSource(ref=datos["ref"], sheet=hoja)),
        cacheFields=campos, refreshOnLoad=True, recordCount=0)


def _definicion_dinamica(nombre: str, cache: CacheDefinition, datos: dict, filas: list[int], columnas: list[int],
                         paginas: list[int], valores: list[tuple[int, str, str, int]], fila_inicio: int,
                         encabezado_filas: str) -> TableDefinition:
    ejes = {j: "axisRow" for j in filas}
    ejes.update({j: "axisCol" for j in columnas})
    ejes.update({j: "axisPage" for j in paginas})
    con_datos = {v[0] for v in valores}
    campos = []
    for j, _ in enumerate(datos["encabezados"]):
        if j in ejes:
            n_items = len(cache.cacheFields[j].sharedItems._fields)
            campos.append(PivotField(axis=ejes[j], showAll=False, dataField=j in con_datos or None,
                                     items=[FieldItem(x=i) for i in range(n_items)] + [FieldItem(t="default")]))
        else:
            campos.append(PivotField(dataField=j in con_datos or None, showAll=False))
    col_fields = [RowColField(x=j) for j in columnas]
    if len(valores) > 1:
        col_fields.append(RowColField(x=-2))  # «Valores» como columna cuando hay más de una medida
    td = TableDefinition(
        name=nombre, cacheId=1, dataCaption="Valores", updatedVersion=6, minRefreshableVersion=3, createdVersion=6,
        applyNumberFormats=False, applyBorderFormats=False, applyFontFormats=False, applyPatternFormats=False,
        applyAlignmentFormats=False, applyWidthHeightFormats=True, useAutoFormatting=True, itemPrintTitles=True,
        indent=0, outline=True, outlineData=True, multipleFieldFilters=False, rowHeaderCaption=encabezado_filas,
        location=Location(ref=f"B{fila_inicio}:D{fila_inicio + 3}", firstHeaderRow=1, firstDataRow=2, firstDataCol=1,
                          rowPageCount=len(paginas) or None, colPageCount=1 if paginas else None),
        pivotFields=campos, rowFields=[RowColField(x=j) for j in filas], colFields=col_fields,
        pageFields=[PageField(fld=j, hier=-1) for j in paginas],
        dataFields=[DataField(name=titulo, fld=j, subtotal=sub, baseField=0, baseItem=0, numFmtId=fmt)
                    for j, sub, titulo, fmt in valores],
        pivotTableStyleInfo=PivotTableStyle(name="PivotStyleLight16", showRowHeaders=True, showColHeaders=True,
                                            showRowStripes=False, showColStripes=False, showLastColumn=True))
    td.cache = cache
    return td


def _hojas_dinamicas(wb, datos: dict, dims: list, ctx, schema) -> list[str]:
    """Tablas dinámicas reales de Excel sobre la hoja Datos. Se recalculan al
    abrir el archivo (refreshOnLoad) y el usuario puede reorganizarlas."""
    if datos["n"] == 0:
        return []
    nombres = datos["encabezados"]
    originales = ctx["_columnas_datos"]
    pos = {c: j for j, c in enumerate(originales)}
    ejes_validos = []
    for d in dims:
        j = pos.get(d)
        if j is None:
            continue
        distintos = len({v for v in datos["columnas"][j] if v is not None})
        if 2 <= distintos <= MAX_ITEMS_DINAMICA:
            ejes_validos.append(j)
    if not ejes_validos:
        return []
    j_periodo = len(nombres) - 1 if datos.get("periodo") else None
    primary = ctx["primary"]
    j_valor = pos.get(primary) if primary else None
    if j_valor is not None:
        sub = "average" if ctx["calculo"] == "Promedio" else "sum"
        medida = (j_valor, sub, f"{'Promedio' if sub == 'average' else 'Suma'} de {nombres[j_valor]}",
                  4 if sub == "average" else 3)
    else:
        medida = (ejes_validos[0], "count", "Cantidad de registros", 3)

    ejes = set(ejes_validos[:4]) | ({j_periodo} if j_periodo is not None else set())
    cache = _cache_dinamica(datos, ejes)
    hojas = []

    # 1) Dimensión principal × mes, con las demás dimensiones como filtros.
    # La definición se arma antes que la hoja: si falla, no queda una hoja vacía.
    paginas = ejes_validos[1:4]
    fila = 6 + len(paginas)
    td = _definicion_dinamica("DinamicaPorMes", cache, datos, [ejes_validos[0]],
                              [j_periodo] if j_periodo is not None else [], paginas, [medida], fila,
                              nombres[ejes_validos[0]])
    por_mes = j_periodo is not None
    ws = _hoja(wb, "Dinámica por mes" if por_mes else "Tabla dinámica",
               f"Tabla dinámica · {nombres[ejes_validos[0]]}" + (" por mes" if por_mes else ""),
               "Tabla dinámica real de Excel: se actualiza al abrir. Usa los filtros de arriba o arrastra campos en "
               "«Campos de tabla dinámica» para reorganizarla. Fuente: hoja «" + datos["ws"].title + "».",
               color=CATEGORICA[6], ancho=8)
    ws._pivots.append(td)
    ws.column_dimensions["B"].width = 28
    for k in range(3, 30):
        ws.column_dimensions[get_column_letter(k)].width = 13
    hojas.append(ws.title)

    # 2) Detalle: principal > segunda dimensión, con la medida y el conteo.
    if len(ejes_validos) >= 2:
        medidas = [medida]
        if medida[1] != "count":
            medidas.append((ejes_validos[0], "count", "N.º de registros", 3))
        paginas2 = [j for j in ([j_periodo] if j_periodo is not None else []) + ejes_validos[2:4]][:3]
        td2 = _definicion_dinamica("DinamicaDetalle", cache, datos, ejes_validos[:2], [], paginas2, medidas,
                                   6 + len(paginas2), f"{nombres[ejes_validos[0]]} / {nombres[ejes_validos[1]]}")
        ws2 = _hoja(wb, "Dinámica detalle", f"Tabla dinámica · {nombres[ejes_validos[0]]} y {nombres[ejes_validos[1]]}",
                    "Cada grupo abierto por la segunda dimensión, con su total y cuántos registros tiene. "
                    "Clic en los signos +/− para abrir o cerrar un grupo.", color=CATEGORICA[6], ancho=6)
        ws2._pivots.append(td2)
        ws2.column_dimensions["B"].width = 32
        for k in range(3, 8):
            ws2.column_dimensions[get_column_letter(k)].width = 18
        hojas.append(ws2.title)
    return hojas


# ── Portada ───────────────────────────────────────────────────────────────

def _kpi(ws, col: int, titulo: str, valor, formato: str | None, detalle: str, color_valor: str = TINTA) -> None:
    fin = col + 2
    for f in range(7, 11):
        for c in range(col, fin + 1):
            celda = ws.cell(row=f, column=c)
            celda.fill = PatternFill("solid", fgColor=PANEL)
    ws.merge_cells(start_row=7, start_column=col, end_row=7, end_column=fin)
    ws.merge_cells(start_row=8, start_column=col, end_row=9, end_column=fin)
    ws.merge_cells(start_row=10, start_column=col, end_row=10, end_column=fin)
    t = ws.cell(row=7, column=col, value=_texto(titulo).upper())
    t.font = Font(size=9, bold=True, color=MUTED)
    t.alignment = Alignment(horizontal="left", vertical="bottom", indent=1)
    v = ws.cell(row=8, column=col, value=valor)
    v.font = Font(size=22, bold=True, color=color_valor)
    v.alignment = Alignment(horizontal="left", vertical="center", indent=1, shrink_to_fit=True)
    if formato and isinstance(valor, (int, float)):
        v.number_format = formato
    d = ws.cell(row=10, column=col, value=_texto(detalle))
    d.font = Font(size=9, color=MUTED)
    d.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    for c in range(col, fin + 1):
        ws.cell(row=7, column=c).border = Border(top=Side(style="medium", color=_en_color(SERIE)))


def _resumen_mes_en_curso(ws, fila: int, df, schema, dashboard, ctx, metas=None) -> int:
    """«Lo que hay que saber del mes»: los puntos del Inicio de la app (core/inicio), con la
    comparación al mismo día y la proyección. Sin fecha, no escribe nada."""
    from core.inicio import lo_que_tienes_que_saber
    from core.resumen_dia import metas_disponibles, metrica_principal
    from ui.cache_datos import resumen_informe
    fecha = ctx.get("fecha_col")
    if not fecha:
        return fila
    metrica = metrica_principal(df, schema, dashboard)
    if metas is None or metrica != ctx.get("primary"):
        metas, _o, _a = metas_disponibles(df, schema, metrica, fecha)
    d = ctx["dia"] or resumen_informe(df, schema, dashboard, metas, metrica, fecha)
    puntos = lo_que_tienes_que_saber(d, dashboard)
    if not puntos:
        return fila
    c = d["corte"]
    titulo = (f"El mes en curso · corte {c['texto']}, quedan {c['restantes']} días" if c["parcial"]
              else f"{str(c['mes']).capitalize()}, mes cerrado")
    fila = _seccion(ws, fila, titulo, "Lo que hay que saber, en orden: cómo vamos, quién, por qué, cómo cerramos y qué "
                                      "hacer. El mes a medias se compara con el anterior AL MISMO DÍA.", ancho=12)
    for i, p in enumerate(puntos, start=1):
        n = ws.cell(row=fila, column=2, value=i)
        n.font = Font(bold=True, color="FFFFFF", size=12)
        n.fill = PatternFill("solid", fgColor=_en_color(MARCA))
        n.alignment = Alignment(horizontal="center", vertical="center")
        titulo_p = str(p["titulo"]).replace("**", "")
        texto_p = str(p["texto"]).replace("**", "")
        t = ws.cell(row=fila, column=3, value=_texto(titulo_p))
        t.font = Font(bold=True, size=11, color=TINTA)
        t.alignment = Alignment(wrap_text=True, vertical="center")
        ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=13)
        ws.row_dimensions[fila].height = _alto_fila([(titulo_p, 130)], 20)
        fila += 1
        if texto_p:
            x = ws.cell(row=fila, column=3, value=_texto(texto_p))
            x.font = Font(size=10, color=MUTED)
            x.alignment = Alignment(wrap_text=True, vertical="top")
            ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=13)
            ws.row_dimensions[fila].height = _alto_fila([(texto_p, 140)], 16)
            fila += 1
    return fila + 1


def _resumen_grupos(ws, fila: int, df, schema, ctx, metas=None) -> int:
    """Los grupos de arriba de la agrupación principal (Región, con su supervisor): mes, cambio,
    parte del total y la lectura. El detalle, plegable, en la hoja «Por grupos»."""
    from ui.cache_datos import grupos_principales
    g = grupos_principales(df, schema, ctx.get("primary"), metas)
    if not g:
        return fila
    arriba = [f for f in g["filas"] if f["nivel"] == 0]
    con_meta = any(f.get("cumplimiento") is not None for f in arriba)
    if len(arriba) < 2:
        return fila
    fila = _seccion(ws, fila, f"Por {singular(g['niveles'][0]).capitalize()}",
                    f"{str(g['meses']['mes']).capitalize()} frente a {g['meses']['anterior']}. El detalle de cada uno, "
                    f"por {' › '.join(map(str, g['niveles'][1:]))}, está en la hoja «Por grupos».", ancho=12)
    formato = _formato_compacto(max(abs(f["mes"] or 0) for f in arriba))
    encabezados = ([(2, str(g["niveles"][0]), 3), (5, str(g["meses"]["mes"]).capitalize(), 2), (7, "Cambio", 1),
                    (8, "Cumplimiento", 1), (9, "Parte del total", 1), (10, "Lectura", 4)] if con_meta else
                   [(2, str(g["niveles"][0]), 3), (5, str(g["meses"]["mes"]).capitalize(), 2), (7, "Cambio", 1),
                    (8, "Parte del total", 2), (10, "Lectura", 4)])
    for col, texto, ancho in encabezados:
        for c in range(col, col + ancho):
            celda = ws.cell(row=fila, column=c)
            celda.fill = PatternFill("solid", fgColor=TINTA)
            celda.font = Font(bold=True, color="FFFFFF", size=10)
        ws.cell(row=fila, column=col, value=texto)
        if ancho > 1:
            ws.merge_cells(start_row=fila, start_column=col, end_row=fila, end_column=col + ancho - 1)
    fila += 1
    primera = fila
    for f in arriba[:8]:
        valores = ([(2, _texto(f["nombre"]), 3, None), (5, f["mes"], 2, formato), (7, f["var"], 1, FMT_PCT_SIGNO),
                    (8, f["cumplimiento"], 1, FMT_PCT), (9, f["part_total"], 1, FMT_PCT), (10, _texto(f["lectura"]), 4, None)]
                   if con_meta else
                   [(2, _texto(f["nombre"]), 3, None), (5, f["mes"], 2, formato), (7, f["var"], 1, FMT_PCT_SIGNO),
                    (8, f["part_total"], 2, FMT_PCT), (10, _texto(f["lectura"]), 4, None)])
        for col, v, ancho, fmt in valores:
            celda = ws.cell(row=fila, column=col, value=v)
            if fmt and isinstance(v, (int, float)):
                celda.number_format = fmt
            celda.alignment = Alignment(vertical="center", wrap_text=col == 10)
            if col == 2:
                celda.font = Font(bold=True, color=TINTA)
            if col == 10 and f.get("tono"):
                celda.font = Font(bold=True, color=_TONO_LECTURA.get(f["tono"], TINTA), size=10)
            for c in range(col, col + ancho):
                ws.cell(row=fila, column=c).border = _BORDE
            if ancho > 1:
                ws.merge_cells(start_row=fila, start_column=col, end_row=fila, end_column=col + ancho - 1)
        ws.row_dimensions[fila].height = 20
        fila += 1
    _colorear_variacion(ws, f"G{primera}:G{fila - 1}")
    if con_meta:
        _cumplimiento_condicional(ws, f"H{primera}:H{fila - 1}")
    parte = "I" if con_meta else "H"
    ws.conditional_formatting.add(f"{parte}{primera}:{parte}{fila - 1}", DataBarRule(start_type="num", start_value=0,
                                                                                    end_type="num", end_value=1,
                                                                                    color=_en_color(MARCA)))
    return fila + 1


def _hoja_resumen(ws, df, schema, dashboard, ctx, plan, tendencia, ranking, indice, metas=None) -> None:
    ws.title = "Resumen"
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = _en_color(MARCA)
    ws.column_dimensions["A"].width = 2
    for c in range(2, 14):
        ws.column_dimensions[get_column_letter(c)].width = 13.5
    ws.column_dimensions["N"].width = 2
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # Banda de título.
    for f in (2, 3, 4):
        for c in range(2, 14):
            ws.cell(row=f, column=c).fill = PatternFill("solid", fgColor=TINTA)
    for c in range(2, 14):
        ws.cell(row=5, column=c).fill = PatternFill("solid", fgColor=_en_color(MARCA))
    ws.row_dimensions[1].height = 10
    ws.row_dimensions[2].height = 16
    ws.row_dimensions[3].height = 30
    ws.row_dimensions[4].height = 20
    ws.row_dimensions[5].height = 4
    k = ws.cell(row=2, column=2, value="INFORME EJECUTIVO · PANEL ANALÍTICO UNIVERSAL")
    k.font = Font(size=9, bold=True, color=_en_color("818CF8"))
    k.alignment = Alignment(indent=1, vertical="bottom")
    t = ws.cell(row=3, column=2, value=_texto(ctx["hoja"]))
    t.font = Font(size=22, bold=True, color="FFFFFF")
    t.alignment = Alignment(indent=1, vertical="center")
    s = ws.cell(row=4, column=2, value=f"{ctx['archivo']}  ·  {ctx['periodo']}  ·  {miles(ctx['registros'])} registros")
    s.font = Font(size=10, color="D8DCE6")
    s.alignment = Alignment(indent=1, vertical="top")
    ws.row_dimensions[6].height = 10

    # Indicadores.
    kpis = [k for k in (dashboard.get("kpis") or []) if isinstance(k, dict)]
    principal = next((k for k in kpis if k.get("kind") == "primary"), None)
    ex = {} if ctx["dia"].get("corte", {}).get("parcial") else dashboard.get("executive") or {}
    ger = dashboard.get("gerencia") or {}
    if principal is not None:
        valor = _num(principal.get("raw", principal.get("value")))
        etiqueta = f"{principal.get('label', 'Total')} · {ctx['metrica']}"
        detalle = (f"{'Suma' if principal.get('label') == 'Total' else 'Promedio'} de los {miles(ctx['registros'])} registros")
        _kpi(ws, 2, etiqueta, valor, _formato_compacto(valor or 0), detalle)
    else:
        _kpi(ws, 2, "Registros analizados", ctx["registros"], FMT_ENTERO, ctx["alcance"])
    cambio = ex.get("change")
    if ger.get("total_a"):
        # Meses completos, los mismos del texto de abajo: si el último va a medias no se compara
        # contra uno completo (eso daba «−43 %» con medio mes de datos).
        var = float(ger["total_b"]) / float(ger["total_a"]) - 1
        tono = (ESTADO["malo"][0] if ger.get("empeoro") else ESTADO["bueno"][0]) if ger.get("se_movio") else TINTA
        _kpi(ws, 5, "Cambio del último mes completo", var, FMT_PCT_SIGNO,
             f"{ger.get('mes_b')} vs {ger.get('mes_a')} · {_compacto(ger['total_b'])} frente a {_compacto(ger['total_a'])}"
             + (" · el mes en curso va a medias" if ger.get("parcial") else ""), tono)
    elif ctx.get("cambio") is not None:
        _kpi(ws, 5, "Cambio del último mes completo", ctx["cambio"], FMT_PCT_SIGNO, ctx["cierre"])
    elif cambio is not None:
        meses = (f"{ger.get('mes_b')} vs {ger.get('mes_a')}" if ger.get("mes_a") else "Último periodo vs el anterior")
        tono = {"positive": ESTADO["bueno"][0], "negative": ESTADO["malo"][0]}.get(ex.get("status"), TINTA)
        _kpi(ws, 5, "Cambio del último mes", float(cambio) / 100, FMT_PCT_SIGNO,
             f"{meses} · {_compacto(ex.get('current_period'))} frente a {_compacto(ex.get('previous'))}", tono)
    else:
        _kpi(ws, 5, "Periodo analizado", ctx["periodo"] if ctx["desde"] is None else mes(ctx["hasta"]), None,
             "Sin dos meses comparables en el archivo")
    _kpi(ws, 8, "Registros analizados", ctx["registros"], FMT_ENTERO,
         "Con los filtros aplicados" if "sin filtros" not in ctx["alcance"].lower() else "Vista completa, sin filtros")
    lider = next((k for k in kpis if k.get("kind") == "leader"), None)
    planes = (plan or {}).get("planes") or []
    if lider is not None and not ctx["fecha_col"]:
        _kpi(ws, 11, str(lider.get("label") or "Líder"), _texto(lider.get("value")), None,
             " · ".join(_texto(x) for x in (lider.get("texto"), lider.get("detalle")) if x))
    else:
        criticos = sum(1 for p in planes if p.get("estado") == "critico")
        _kpi(ws, 11, "Frentes críticos", criticos, FMT_ENTERO, f"de {len(planes)} frentes en el plan",
             ESTADO["malo"][0] if criticos else ESTADO["bueno"][0])
    ws.row_dimensions[8].height = 22
    ws.row_dimensions[9].height = 22
    ws.row_dimensions[10].height = 30

    fila = 12
    # Veredicto y por qué.
    titular = ger.get("titular") or ex.get("headline")
    if titular:
        fila = _seccion(ws, fila, "Cómo va", ancho=12)
        c = ws.cell(row=fila, column=2, value=_texto(titular))
        # El color sale de la misma comparación del titular (meses completos), no de la del mes a medias.
        if ger.get("titular") and ger.get("se_movio"):
            tono = "malo" if ger.get("empeoro") else "bueno"
        elif ger.get("titular"):
            tono = "info"
        else:
            tono = {"positive": "bueno", "negative": "malo"}.get(ex.get("status"), "info")
        c.font = Font(size=13, bold=True, color=ESTADO[tono][0])
        c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        c.fill = PatternFill("solid", fgColor=ESTADO[tono][1])
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=13)
        ws.row_dimensions[fila].height = _alto_fila([(titular, 150)], 26)
        fila += 1
        frases = list(ger.get("frases") or [])
        if not frases and ex.get("detail"):
            frases = [ex["detail"]]
        signif = (ger.get("significancia") or {}).get("texto")
        if signif:
            frases.append(signif)
        for frase in frases[:6]:
            fila = _nota(ws, fila, f"•  {frase}", ancho=12, color=TINTA, italica=False)
        fila += 1

    # El mes en curso, en cinco puntos (los mismos del Inicio de la app).
    try:
        fila = _resumen_mes_en_curso(ws, fila, df, schema, dashboard, ctx, metas)
    except Exception:
        pass
    # Los grupos principales (la hoja «Por grupos» trae el detalle plegable).
    try:
        fila = _resumen_grupos(ws, fila, df, schema, ctx, metas)
    except Exception:
        pass

    # Prioridades.
    if planes:
        fila = _seccion(ws, fila, "Prioridades", "Los frentes más urgentes y su primer paso. El detalle completo, con "
                                                 "metas y control semanal, está en la hoja «Plan de acción».", ancho=12)
        for c in range(2, 14):
            celda = ws.cell(row=fila, column=c)
            celda.fill = PatternFill("solid", fgColor=TINTA)
            celda.font = Font(bold=True, color="FFFFFF", size=10)
        for col, texto in ((2, "Estado"), (3, "Frente"), (6, "Primer paso"), (12, "Valor estimado")):
            ws.cell(row=fila, column=col, value=texto)
        ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=5)
        ws.merge_cells(start_row=fila, start_column=6, end_row=fila, end_column=11)
        ws.merge_cells(start_row=fila, start_column=12, end_row=fila, end_column=13)
        fila += 1
        for p in planes[:3]:
            estado, tono = _ESTADO_PLAN.get(p.get("estado"), (str(p.get("estado") or ""), "info"))
            _pintar_estado(ws.cell(row=fila, column=2, value=estado), tono)
            frente = ws.cell(row=fila, column=3, value=_texto(p.get("titulo")))
            frente.font = Font(bold=True, color=TINTA)
            frente.alignment = Alignment(wrap_text=True, vertical="top")
            paso = _texto((p.get("pasos") or [p.get("situacion") or ""])[0])
            pc = ws.cell(row=fila, column=6, value=paso)
            pc.alignment = Alignment(wrap_text=True, vertical="top")
            vc = ws.cell(row=fila, column=12, value=_num(p.get("impacto")))
            vc.number_format = _formato_compacto(_num(p.get("impacto")) or 0)
            vc.alignment = Alignment(horizontal="right", vertical="top")
            vc.font = Font(bold=True, color=TINTA)
            ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=5)
            ws.merge_cells(start_row=fila, start_column=6, end_row=fila, end_column=11)
            ws.merge_cells(start_row=fila, start_column=12, end_row=fila, end_column=13)
            for c in range(2, 14):
                ws.cell(row=fila, column=c).border = _BORDE
            ws.row_dimensions[fila].height = _alto_fila([(p.get("titulo"), 40), (paso, 80)], 20)
            fila += 1
        fila += 1

    # Gráficos principales.
    if tendencia or ranking:
        fila = _seccion(ws, fila, "Gráficos principales", "Los datos de cada gráfico están en su hoja; ahí también "
                                                          "están las tablas completas.", ancho=12)
        _graficos_portada(ws, fila, tendencia, ranking)
        fila += 17

    # Sobre este informe.
    fila = _seccion(ws, fila, "Sobre este informe", ancho=12)
    comparacion = (f"{ger.get('mes_b')} frente a {ger.get('mes_a')}" if ger.get("mes_a") else "—")
    ficha = [("Archivo", ctx["archivo"]), ("Hoja", ctx["hoja"]), ("Alcance / filtros", ctx["alcance"]),
             ("Periodo", ctx["periodo"]), ("Registros", miles(ctx['registros'])),
             ("Métrica principal", f"{ctx['metrica']} ({ctx['calculo'].lower()})"),
             ("Comparación", comparacion), ("Generado", ctx["generado"])]
    for etiqueta, valor in ficha:
        e = ws.cell(row=fila, column=2, value=etiqueta)
        e.font = Font(bold=True, color=MUTED, size=9.5)
        v = ws.cell(row=fila, column=4, value=_texto(valor))
        v.font = Font(color=TINTA, size=10)
        v.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=3)
        ws.merge_cells(start_row=fila, start_column=4, end_row=fila, end_column=13)
        ws.row_dimensions[fila].height = _alto_fila([(valor, 110)], 16)
        for c in range(2, 14):
            ws.cell(row=fila, column=c).border = _BORDE
        fila += 1
    fila += 1

    # Contenido del libro.
    fila = _seccion(ws, fila, "Contenido del libro", "Clic en el nombre de una hoja para ir a ella.", ancho=12)
    for nombre, descripcion in indice:
        e = ws.cell(row=fila, column=2, value=nombre)
        e.hyperlink = f"#'{nombre}'!A1"
        e.font = Font(color=_en_color(SERIE), underline="single", bold=True)
        d = ws.cell(row=fila, column=5, value=descripcion)
        d.font = Font(color=MUTED, size=9.5)
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=4)
        ws.merge_cells(start_row=fila, start_column=5, end_row=fila, end_column=13)
        fila += 1


# ── Hojas del análisis a fondo (core/profundo) ────────────────────────────
# El libro de analista: lo que «🔍 A fondo» encuentra en la app, con las cifras a la vista para
# poder revisarlas, filtrarlas y reenviarlas. Todas leen el MISMO resultado de analisis_profundo
# (se calcula una vez en build_excel_report), así la hoja A fondo, Movimientos y Fichas nunca
# se contradicen.

COLOR_FONDO = "BE185D"
_PRIORIDAD = {"alta": ("Alta", "malo"), "media": ("Media", "medio"), "positiva": ("Va bien", "bueno"),
              "baja": ("Informativo", "info")}
_TIPO_FONDO = {"calidad": "Calidad del dato", "dejo": "Dejó de registrar", "depende": "Depende de uno",
               "cae": "Cae más que el grupo", "meta": "Bajo la meta", "negativa": "Indicador malo alto",
               "palanca": "Volumen vs. precio", "sube": "Crece más que el grupo", "concentracion": "Concentración"}
_PERSONA = re.compile(r"asesor|vendedor|agente|supervisor|jefe|gerente|ejecutiv|promotor|responsable|coordinador|"
                      r"persona|empleado|colaborador|t[eé]cnico|representante|director|nombre", re.I)
_PUNTO = re.compile(r"punto|pdv|tienda|local|cliente|establec|comercio|sucursal|sede", re.I)
MAX_FICHAS = 500
# Hallazgos cuyo «impacto» es plata (o unidades) por mes; en calidad y concentración el motor guarda
# el total del mes solo para ordenarlos, y mostrarlo como «impacto» sería falso.
_CON_IMPACTO = {"dejo", "depende", "cae", "meta", "palanca", "sube", "negativa"}


def _reajustar_notas(ws) -> None:
    """Alto de cada nota combinada según el ancho REAL de las columnas que ocupa. `_seccion` y `_nota`
    lo estiman con columnas de 11 de ancho; en estas hojas hay columnas de 30 a 56 y quedaban huecos."""
    for rango in list(ws.merged_cells.ranges):
        if rango.min_row != rango.max_row:
            continue
        c = ws.cell(row=rango.min_row, column=rango.min_col)
        if not isinstance(c.value, str) or not (c.alignment and c.alignment.wrap_text):
            continue
        ancho = sum((ws.column_dimensions[get_column_letter(k)].width or 13)
                    for k in range(rango.min_col, rango.max_col + 1))
        ws.row_dimensions[rango.min_row].height = _alto_fila([(c.value, ancho * 1.1)], 15)


def _txt_periodo(p) -> str:
    """Period('2026-10') → «oct 2026»."""
    return mes(p, corto=True)


def _como_tabla(ws, cab: int, ultima: int, columnas: int, base: str, columna: int = 2) -> None:
    """Registra el rango como Tabla de Excel: filtro y orden en cada encabezado aunque la hoja tenga
    varias tablas (el autofiltro de hoja admite una sola). El formato propio de las celdas se queda."""
    if ultima <= cab or columnas < 1:
        return
    usados = ws.parent.__dict__.setdefault("_nombres_tabla", set())
    nombre = "Tabla_" + (re.sub(r"[^A-Za-z0-9_]", "", _sin_tildes(base)) or "T")
    final, k = nombre, 2
    while final.lower() in usados:
        final, k = f"{nombre}{k}", k + 1
    usados.add(final.lower())
    vistos = set()
    for j in range(columnas):
        c = ws.cell(row=cab, column=columna + j)
        t = str(c.value).strip() if c.value not in (None, "") else f"Columna {j + 1}"
        base_t, n = t, 2
        while t.lower() in vistos:
            t, n = f"{base_t} ({n})", n + 1
        vistos.add(t.lower())
        c.value = t
    ref = f"{get_column_letter(columna)}{cab}:{get_column_letter(columna + columnas - 1)}{ultima}"
    tabla = Table(displayName=final, ref=ref)
    tabla.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(tabla)


def _sin_tildes(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto)) if not unicodedata.combining(c))


def _fmt_de(valores, derivada: bool = False) -> str:
    vals = [v for v in valores if _num(v) is not None]
    if not vals:
        return FMT_ENTERO
    if derivada and max(abs(v) for v in vals) < 1000:
        return FMT_DECIMAL
    return _formato_valores(vals)


def _ctx_fondo(r: dict) -> dict:
    c = r.get("contexto") or {}
    mb, ma, ly = c.get("mes_b"), c.get("mes_a"), c.get("mes_ly")
    anio = mb.year if mb is not None else None
    return {"mes_b": _txt_periodo(mb) if mb is not None else "", "mes_a": _txt_periodo(ma) if ma is not None else "",
            "mes_ly": _txt_periodo(ly) if ly is not None else "", "anio": anio, "anual": bool(c.get("anual")),
            "acumulado": bool(c.get("acumulado")), "texto": c.get("texto") or "", "p_b": mb, "p_a": ma, "p_ly": ly,
            "columna": c.get("columna")}


def _etiquetas_fondo(r: dict) -> dict:
    return {i["dimension"]: i["etiqueta"] for i in r.get("dimensiones") or []}


def _hoja_a_fondo(wb, r: dict, ctx: dict) -> str | None:
    hall = r.get("hallazgos") or []
    if not hall and not r.get("aviso"):
        return None
    cf, etq = _ctx_fondo(r), _etiquetas_fondo(r)
    ws = _hoja(wb, "A fondo", "Análisis a fondo: lo que no se ve a simple vista", cf["texto"] or ctx["periodo"],
               color=COLOR_FONDO, ancho=8)
    fila = 5
    dims = ", ".join(i["etiqueta"] for i in (r.get("dimensiones") or [])[:10])
    nota = ("Se revisó cada dimensión" + (f" ({dims})" if dims else "") + f" y {len(r.get('tablero') or [])} "
            "indicadores: mes contra el anterior, contra el mismo mes del año pasado, acumulado del año y últimos "
            "3 meses. Solo se reporta lo que se sale de lo normal PARA ESE segmento (prueba estadística sobre su "
            "propia historia), no cualquier variación. Lo mal escrito se avisa primero y no cuenta hasta corregirlo. "
            "«Impacto por mes» está en la unidad de la métrica principal.")
    fila = _seccion(ws, fila, "Cómo se buscó", nota, ancho=8)
    if r.get("aviso"):
        fila = _nota(ws, fila, f"⚠ {r['aviso']}", ancho=8, color=ESTADO["medio"][0], italica=False)
    if hall:
        conteo = {}
        for h in hall:
            conteo[h["severidad"]] = conteo.get(h["severidad"], 0) + 1
        partes = [f"{conteo[k]} {etq_}" for k, etq_ in (("alta", "de prioridad alta"), ("media", "de prioridad media"),
                                                       ("positiva", "que van bien"), ("baja", "informativos"))
                  if conteo.get(k)]
        fila = _nota(ws, fila, "Encontrado: " + " · ".join(partes) + ".", ancho=8, color=TINTA, italica=False)
    fila += 1
    if not hall:
        return ws.title
    metrica = ctx["metrica"]
    enc = ["N.º", "Prioridad", "Qué es", "Dónde", "Qué pasa", "Por qué lo decimos", "Qué hacer",
           f"Impacto por mes ({metrica})"]
    filas = []
    for k, h in enumerate(hall, 1):
        filas.append([k, _PRIORIDAD.get(h["severidad"], ("—", "info"))[0], _TIPO_FONDO.get(h["tipo"], h["tipo"]),
                      _texto(etq.get(h.get("dimension"), h.get("dimension") or "General")), _texto(h["titulo"]),
                      _texto(h["texto"]), _texto(h.get("accion") or ""),
                      (_num(h.get("impacto")) or None) if h["tipo"] in _CON_IMPACTO else None])
    anchos = {0: 6, 1: 12, 2: 18, 3: 14, 4: 34, 5: 56, 6: 40, 7: 15}
    cab, ultima = _tabla(ws, fila, enc, filas, {0: FMT_ENTERO, 7: ctx["formato"]}, anchos, envolver={4, 5, 6})
    for i, h in enumerate(hall):
        _pintar_estado(ws.cell(row=cab + 1 + i, column=3), _PRIORIDAD.get(h["severidad"], ("", "info"))[1])
    _como_tabla(ws, cab, ultima, len(enc), "AFondo")
    return ws.title


def _hoja_indicadores(wb, r: dict, ctx: dict) -> str | None:
    tablero = r.get("tablero") or []
    if not tablero:
        return None
    cf = _ctx_fondo(r)
    ws = _hoja(wb, "Indicadores", "Todos los indicadores, en todas sus comparaciones",
               cf["texto"], color=COLOR_FONDO, ancho=11)
    fila = _seccion(ws, 5, f"Cómo van · {cf['mes_b']}",
                    "Verde = mejora y rojo = empeora; en los indicadores donde subir es malo (quejas, devoluciones) "
                    "los colores se invierten. «Calculado» = un indicador que sale de dividir otros dos (por ejemplo "
                    "ventas ÷ unidades = valor por unidad).", ancho=11)
    enc = ["Indicador", "Cómo se lee", cf["mes_b"] or "Mes", f"Acumulado {cf['anio']}" if cf["acumulado"] else "Acumulado",
           f"vs {cf['mes_a']}" if cf["mes_a"] else "vs mes anterior",
           f"vs {cf['mes_ly']}" if cf["anual"] else "vs año pasado", "Acumulado vs año pasado",
           "Últimos 3 meses vs 3 anteriores", "Cumplimiento del mes", "Cumplimiento acumulado"]
    filas = []
    for t in tablero:
        lee = ("Calculado · " if t.get("derivada") else "") + ("menos es mejor" if t.get("peor_si_sube") else "más es mejor")
        filas.append([_texto(t["metrica"]), lee.capitalize(), _num(t.get("mes")), _num(t.get("acumulado")),
                      _num(t.get("vs_mes_anterior")), _num(t.get("vs_anio_pasado")), _num(t.get("acumulado_vs")),
                      _num(t.get("ultimos3_vs")), _num(t.get("cumplimiento_mes")), _num(t.get("cumplimiento_acumulado"))])
    formatos = {4: FMT_PCT_SIGNO, 5: FMT_PCT_SIGNO, 6: FMT_PCT_SIGNO, 7: FMT_PCT_SIGNO, 8: FMT_PCT, 9: FMT_PCT}
    anchos = {0: 30, 1: 22, 2: 15, 3: 16, 4: 12, 5: 12, 6: 13, 7: 14, 8: 13, 9: 13}
    cab, ultima = _tabla(ws, fila, enc, filas, formatos, anchos)
    for i, t in enumerate(tablero):
        f = cab + 1 + i
        fmt = _fmt_de([t.get("mes"), t.get("acumulado")], bool(t.get("derivada")))
        for col in (4, 5):
            ws.cell(row=f, column=col).number_format = fmt
        _colorear_variacion(ws, f"F{f}:I{f}", bool(t.get("peor_si_sube")))
    _cumplimiento_condicional(ws, f"J{cab + 1}:K{ultima}")
    _como_tabla(ws, cab, ultima, len(enc), "Indicadores")

    # Mes a mes: los últimos 13 meses de cada indicador, con escala de color por fila.
    meses = []
    for t in tablero:
        meses = list((t.get("serie") or {}).keys())
        if meses:
            break
    if meses:
        fila = _seccion(ws, ultima + 3, "Mes a mes · últimos 13 meses",
                        "Cada fila tiene su propia escala de color: color más intenso = mes más alto de ese indicador "
                        "(en los que menos es mejor, el más intenso es el peor). Sirve para ver la temporada y los "
                        "quiebres de un vistazo.", ancho=14)
        enc2 = ["Indicador"] + [_txt_periodo(p) for p in meses]
        filas2 = [[_texto(t["metrica"])] + [_num((t.get("serie") or {}).get(p)) for p in meses] for t in tablero]
        anchos2 = {0: 30} | {j: 11 for j in range(1, len(enc2))}
        cab2, ult2 = _tabla(ws, fila, enc2, filas2, None, anchos2)
        for i, t in enumerate(tablero):
            f = cab2 + 1 + i
            vals = [v for v in (t.get("serie") or {}).values() if v is not None]
            fmt = _fmt_de(vals, bool(t.get("derivada")))
            if fmt == FMT_ENTERO and vals:
                fmt = _formato_compacto(max(abs(v) for v in vals))
            for j in range(len(meses)):
                c = ws.cell(row=f, column=3 + j)
                if isinstance(c.value, (int, float)):
                    c.number_format = fmt
            rango = f"C{f}:{get_column_letter(2 + len(meses))}{f}"
            ws.conditional_formatting.add(rango, ColorScaleRule(start_type="min", start_color="FFFFFF",
                                                                end_type="max", end_color=_en_color("818CF8")))
        _como_tabla(ws, cab2, ult2, len(enc2), "MesAMes")
    return ws.title


def _marcas_movimientos(r: dict, dim: str) -> dict:
    mov = r.get("movimientos") or {}
    marcas = {}
    for clave, texto, tono in (("recuperados", "Volvió a registrar", "bueno"), ("nuevos", "Nuevo", "bueno"),
                               ("suben", "Crece más que el grupo", "bueno"), ("bajo_meta", "Bajo la meta (3 meses)", "malo"),
                               ("caen", "Cae más que el grupo", "malo"), ("dejaron", "Dejó de registrar", "malo")):
        for item in (mov.get(clave) or {}).get(dim, []):
            marcas[str(item["segmento"])] = (texto, tono)
            for otro in item.get("equivale") or []:
                marcas.setdefault(str(otro), (texto, tono))
    for item in (mov.get("gracias_a_uno") or {}).get(dim, []):
        marcas[str(item["segmento"])] = (f"Cumple gracias a {item['estrella']}", "medio")
    # Lo mal escrito no es otro segmento: se dice qué es y a qué se corrige (calidad del dato).
    for e in (r.get("calidad") or {}).get("errores") or []:
        if e.get("columna") == dim:
            marcas[str(e["valor"])] = (f"Mal escrito → {e.get('corregir_a') or '?'}", "medio")
    return marcas


def _hoja_por_dimension_fondo(wb, r: dict, ctx: dict, schema: dict) -> str | None:
    dims = [i for i in (r.get("dimensiones") or []) if i.get("tabla") is not None and len(i["tabla"])]
    if not dims:
        return None
    cf = _ctx_fondo(r)
    alias = (r.get("jerarquia") or {}).get("alias") or {}
    etq = _etiquetas_fondo(r)
    ws = _hoja(wb, "Por dimensión", "Cada dimensión, segmento por segmento",
               f"{ctx['metrica']} · {cf['texto']}", color=COLOR_FONDO, ancho=14)
    fila = _seccion(ws, 5, "Cómo leerla",
                    "Una tabla por dimensión, con TODOS sus valores: mes, mes anterior, mismo mes del año pasado, "
                    "acumulado del año y meta. Participación y posición son sobre el total de la dimensión. "
                    "El estado compara con la meta propia y, si falta, con el mes anterior completo.", ancho=14)
    # Índice con enlaces a cada tabla.
    indice_fila = fila
    fila += len(dims) + 2
    destinos = []
    for info in dims:
        tabla = info["tabla"]
        cols = set(tabla.columns)
        n = int(info["n"])
        destinos.append((info["etiqueta"], fila))
        extra = ""
        if info["dimension"] in alias:
            extra = f" Es la misma división que «{etq.get(alias[info['dimension']], alias[info['dimension']])}»."
        fila = _seccion(ws, fila, f"{info['etiqueta']} · {miles(n)} valores",
                        ("Ordenado por cumplimiento o variación propia." + extra) if info["suma"]
                        else "Promedio por segmento (la métrica no se suma)." + extra, ancho=14)
        enc = ["Posición", info["etiqueta"], cf["mes_b"], cf["mes_a"], f"vs {cf['mes_a']}"]
        claves = ["posicion", "segmento", "mes", "mes_anterior", "vs_mes_anterior"]
        formatos = {0: FMT_ENTERO, 2: ctx["formato"], 3: ctx["formato"], 4: FMT_PCT_SIGNO}
        if "mes_anio_pasado" in cols:
            formatos.update({len(enc): ctx["formato"], len(enc) + 1: FMT_PCT_SIGNO})
            enc += [cf["mes_ly"], f"vs {cf['mes_ly']}"]
            claves += ["mes_anio_pasado", "vs_anio_pasado"]
        if "acumulado" in cols:
            formatos.update({len(enc): ctx["formato"], len(enc) + 1: FMT_PCT_SIGNO})
            enc += [f"Acumulado {cf['anio']}", "Acumulado vs año pasado"]
            claves += ["acumulado", "acumulado_vs"]
        if "meta_mes" in cols:
            formatos.update({len(enc): ctx["formato"], len(enc) + 1: FMT_PCT})
            enc += [f"Meta {cf['mes_b']}", "Cumplimiento del mes"]
            claves += ["meta_mes", "cumplimiento_mes"]
            if "cumplimiento_acumulado" in cols:
                formatos[len(enc)] = FMT_PCT
                enc.append("Cumplimiento acumulado")
                claves.append("cumplimiento_acumulado")
        if "participacion" in cols:
            formatos[len(enc)] = FMT_PCT
            enc.append(f"Participación (de {miles(n)})")
            claves.append("participacion")
        enc.extend(["Estado", "Por qué"])
        registros = ordenar(tabla).head(MAX_POR_DIMENSION).to_dict("records")
        filas, estados = [], []
        for reg in registros:
            v = [(_texto(reg.get(k)) if k == "segmento" else _num(reg.get(k))) for k in claves]
            est = _estado_segmento(reg)
            estados.append(est[1])
            filas.append(v + [est[0], est[2]])
        anchos = {j: 15 for j in range(len(enc))}
        anchos.update({1: 26, len(enc) - 2: 18, len(enc) - 1: 34})
        total = None
        if info["suma"]:
            total = [None, f"Total de los {miles(n)}"]
            for k in claves[2:]:
                if k in ("mes", "mes_anterior", "mes_anio_pasado", "acumulado", "meta_mes"):
                    total.append(_num(tabla[k].sum()))
                elif k == "participacion":
                    total.append(1.0)
                else:
                    total.append(None)
            total.append(None)
        cab, ultima = _tabla(ws, fila, enc, filas, formatos, anchos, total=total)
        primera, ult_dato = cab + 1, cab + len(filas)
        for i, tono in enumerate(estados):
            _pintar_estado(ws.cell(row=primera + i, column=len(enc)), tono)
        for j, k in enumerate(claves):
            letra = get_column_letter(2 + j)
            if k in ("vs_mes_anterior", "vs_anio_pasado", "acumulado_vs"):
                _colorear_variacion(ws, f"{letra}{primera}:{letra}{ult_dato}")
            elif k in ("cumplimiento_mes", "cumplimiento_acumulado"):
                _cumplimiento_condicional(ws, f"{letra}{primera}:{letra}{ult_dato}")
            elif k == "participacion":
                # La barra va en la participación y en un tono claro: sobre la cifra principal la tachaba.
                ws.conditional_formatting.add(f"{letra}{primera}:{letra}{ult_dato}",
                                              DataBarRule(start_type="num", start_value=0, end_type="max",
                                                          color=_en_color("A5B4FC")))
        _como_tabla(ws, cab, ult_dato, len(enc), f"Dim_{info['etiqueta']}")
        fila = ultima + 1
        if n > len(filas):
            fila = _nota(ws, fila, f"Se listan los {miles(len(filas))} primeros de {miles(n)}; el total y la participación "
                                   "sí incluyen a todos.", ancho=14)
        fila += 2
    # Índice arriba, ya con las filas de destino.
    c = ws.cell(row=indice_fila, column=2, value="Ir a:")
    c.font = Font(bold=True, color=MUTED, size=9.5)
    for k, (nombre, destino) in enumerate(destinos):
        e = ws.cell(row=indice_fila + 1 + k, column=2, value=f"→ {nombre}")
        e.hyperlink = f"#'{ws.title}'!B{destino}"
        e.font = Font(color=_en_color(SERIE), underline="single")
    return ws.title


def _hoja_movimientos(wb, r: dict, ctx: dict) -> str | None:
    from core.profundo import _plural
    mov = r.get("movimientos") or {}
    if not any(mov.get(k) for k in mov):
        return None
    cf, etq = _ctx_fondo(r), _etiquetas_fondo(r)
    fmt = ctx["formato"]
    ws = _hoja(wb, "Movimientos", "Quién se movió y cuánto", cf["texto"], color=COLOR_FONDO, ancho=10)
    fila = _seccion(ws, 5, "Cómo leerla",
                    "Cada bloque es un tipo de movimiento, en todas las dimensiones. Si un grupo ya aparece (un "
                    "supervisor), sus miembros no se repiten uno por uno salvo que destaquen dentro de él; la columna "
                    "«Incluye» dice cuántos hay adentro. Las cifras de 3 meses son la suma de los últimos 3 meses.",
                    ancho=10)

    def _incluye(item) -> str:
        partes = [_plural(len(v), etq.get(d, d)) for d, v in (item.get("incluye") or {}).items()]
        eq = item.get("equivale") or []
        return "; ".join(partes + ([f"igual a {', '.join(map(str, eq))}"] if eq else []))

    def _bloque(fila, titulo, nota, enc, filas, formatos, anchos, base, variacion=(), cumplimiento=()):
        if not filas:
            return fila
        fila = _seccion(ws, fila, f"{titulo} · {len(filas)}", nota, ancho=10)
        cab, ultima = _tabla(ws, fila, enc, filas, formatos, anchos, envolver={len(enc) - 1})
        for j in variacion:
            letra = get_column_letter(2 + j)
            _colorear_variacion(ws, f"{letra}{cab + 1}:{letra}{ultima}")
        for j in cumplimiento:
            letra = get_column_letter(2 + j)
            _cumplimiento_condicional(ws, f"{letra}{cab + 1}:{letra}{ultima}")
        _como_tabla(ws, cab, ultima, len(enc), base)
        return ultima + 3

    def _todos(clave):
        return [(d, item) for d, items in (mov.get(clave) or {}).items() for item in items]

    fila += 1
    filas = [[etq.get(d, d), _texto(i["segmento"]), _txt_periodo(i["ultimo_mes"]), int(i["meses_sin"]),
              _num(i["aporte_mes"]), _incluye(i)] for d, i in _todos("dejaron")]
    fila = _bloque(fila, "Dejaron de registrar",
                   "Registraban con regularidad y llevan uno o más meses sin hacerlo (descartado el azar). "
                   "«Aporte por mes» = promedio de sus últimos 3 meses activos: lo que se deja de ver cada mes.",
                   ["Dimensión", "Quién", "Último mes con registro", "Meses sin registrar", "Aporte por mes (antes)",
                    "Incluye"], filas, {3: FMT_ENTERO, 4: fmt}, {0: 16, 1: 34, 2: 14, 3: 12, 4: 16, 5: 28}, "Dejaron")

    def _filas_sostenido(clave):
        salida = []
        for d, i in _todos(clave):
            anual = i.get("base") == "año pasado"
            propio = i.get("vs_anio_pasado") if anual else i.get("ultimos3_vs")
            grupo = i.get("grupo_vs_anio_pasado") if anual else i.get("grupo_ultimos3_vs")
            salida.append([etq.get(d, d), _texto(i["segmento"]), _num(propio), _num(grupo), _num(i.get("exceso")),
                           _num(i.get("brecha_3m")), "vs mismo mes del año pasado" if anual else "vs 3 meses anteriores",
                           _incluye(i)])
        return salida

    enc_s = ["Dimensión", "Quién", "Su variación (último mes)", "Del grupo (último mes)",
             "Diferencia promedio 3 meses", "Brecha 3 meses (valor)", "Contra qué", "Incluye"]
    form_s = {2: FMT_PCT_SIGNO, 3: FMT_PCT_SIGNO, 4: FMT_PCT_SIGNO, 5: FMT_SIGNO}
    anch_s = {0: 16, 1: 34, 2: 12, 3: 12, 4: 12, 5: 16, 6: 27, 7: 28}
    nota_s = ("Tres meses seguidos {} del grupo y fuera de lo que ese segmento suele variar (2 desviaciones de su "
              "propia historia). «Diferencia promedio» = su variación menos la del grupo, promediada en los 3 meses "
              "(en puntos porcentuales). «Brecha 3 meses» = cuánto {} frente a lo que habría tenido moviéndose como "
              "el grupo.")
    fila = _bloque(fila, "Caen más que el grupo", nota_s.format("por debajo", "le faltó"),
                   enc_s, _filas_sostenido("caen"), form_s, anch_s, "Caen", variacion=(2, 3, 4, 5))
    fila = _bloque(fila, "Crecen más que el grupo", nota_s.format("por encima", "ganó"),
                   enc_s, _filas_sostenido("suben"), form_s, anch_s, "Crecen", variacion=(2, 3, 4, 5))

    filas = [[etq.get(d, d), _texto(i["segmento"]), _num(i["cumplimiento_3m"]), _num(i["grupo_3m"]),
              _num(i["faltante_3m"]), _incluye(i)] for d, i in _todos("bajo_meta")]
    fila = _bloque(fila, "Bajo la meta de forma sostenida",
                   "Cumplimiento de los últimos 3 meses por debajo del 95% y al menos 8 puntos por debajo del grupo.",
                   ["Dimensión", "Quién", "Cumplimiento 3 meses", "Cumplimiento del grupo", "Faltante 3 meses",
                    "Incluye"], filas, {2: FMT_PCT, 3: FMT_PCT, 4: fmt}, {0: 16, 1: 34, 2: 14, 3: 14, 4: 16, 5: 28},
                   "BajoMeta", cumplimiento=(2,))

    filas = [[etq.get(d, d), _texto(i["segmento"]), _texto(i["estrella"]), _num(i["cumplimiento_3m"]),
              _num(i["sin_estrella"]), _num(i["peso_estrella"]), f"{i['debajo']} de {i['miembros']}",
              _num(i["riesgo_3m"])] for d, i in _todos("gracias_a_uno")]
    fila = _bloque(fila, "Cumplen la meta gracias a una persona",
                   "El equipo se ve bien en total, pero sin su mejor integrante quedaría claramente por debajo y la "
                   "mayoría no llega. «Riesgo 3 meses» = lo que faltaría para la meta sin esa persona.",
                   ["Dimensión", "Equipo", "Quién lo sostiene", "Cumplimiento 3 meses", "Sin esa persona",
                    "Peso de esa persona", "Bajo meta en el equipo", "Riesgo 3 meses"], filas,
                   {3: FMT_PCT, 4: FMT_PCT, 5: FMT_PCT, 7: fmt}, {0: 16, 1: 24, 2: 24, 3: 13, 4: 13, 5: 13, 6: 14, 7: 16},
                   "GraciasAUno", cumplimiento=(3, 4))

    filas = [[etq.get(d, d), _texto(i["segmento"]), _texto(i["metrica"]), _num(i["tasa"]), _num(i["tasa_grupo"]),
              _num(i["veces"]), _num(i["exceso"])] for d, i in _todos("negativas")]
    fila = _bloque(fila, "Indicadores malos por encima de lo normal",
                   "Tasas por cada 100 de la base (últimos 3 meses). Se exige al menos 1,8 veces la del grupo y una "
                   "diferencia que no pueda ser azar (prueba de Poisson, 3 desviaciones).",
                   ["Dimensión", "Quién", "Indicador", "Tasa (por 100)", "Tasa del grupo", "Veces el grupo",
                    "Casos de más"], filas, {3: FMT_DECIMAL, 4: FMT_DECIMAL, 5: '0.0"x"', 6: FMT_ENTERO},
                   {0: 16, 1: 34, 2: 18, 3: 12, 4: 12, 5: 12, 6: 12}, "Negativas")

    filas = [[etq.get(d, d), _texto(i["segmento"]), _num(i.get("unidades_vs")), _num(i.get("precio_unidad_vs")),
              _num(i.get("volumen")), _num(i.get("precio", 0) + i.get("mezcla", 0)), _num(i.get("cambio"))]
             for d, i in _todos("palanca")]
    fila = _bloque(fila, "Venden más pero más barato (o al revés)",
                   "El volumen y el valor por unidad van en sentidos opuestos. Detalle completo en «Volumen, precio y "
                   "mezcla».", ["Dimensión", "Quién", "Unidades", "Valor por unidad", "Efecto volumen",
                                "Efecto precio y mezcla", "Cambio total"], filas,
                   {2: FMT_PCT_SIGNO, 3: FMT_PCT_SIGNO, 4: FMT_SIGNO, 5: FMT_SIGNO, 6: FMT_SIGNO},
                   {0: 16, 1: 34, 2: 12, 3: 13, 4: 15, 5: 15, 6: 15}, "Palanca", variacion=(2, 3, 4, 5, 6))

    filas = [[etq.get(d, d), _texto(i["segmento"]), "Nuevo", _txt_periodo(i["desde"]), _num(i["mes"])]
             for d, i in _todos("nuevos")]
    filas += [[etq.get(d, d), _texto(i["segmento"]), "Volvió a registrar", "", _num(i["mes"])]
              for d, i in _todos("recuperados")]
    fila = _bloque(fila, "Nuevos y recuperados",
                   "Nuevos: empezaron a registrar en los últimos 3 meses. Recuperados: tenían historia, pasaron 2 meses "
                   "sin registrar y en el último volvieron.",
                   ["Dimensión", "Quién", "Qué pasó", "Desde", cf["mes_b"]], filas, {4: fmt},
                   {0: 16, 1: 34, 2: 18, 3: 12, 4: 15}, "Nuevos")
    return ws.title


def _dims_fichas(r: dict, schema: dict) -> list[dict]:
    sem = {x.get("column"): x.get("semantic_type") for x in schema.get("semantic", {}).get("columns", [])}
    salida = []
    for info in r.get("dimensiones") or []:
        d = info["dimension"]
        nombre = f"{d} {info['etiqueta']}"
        persona = sem.get(d) in {"employee", "name"} or bool(_PERSONA.search(nombre))
        punto = sem.get(d) == "customer" or bool(_PUNTO.search(nombre))
        if (persona or punto) and info.get("mensual") is not None and info["n"] >= 2:
            salida.append(dict(info, _rol="persona" if persona else "punto"))
    # De lo más grueso a lo más fino: jefe, supervisor, asesor, punto.
    return sorted(salida, key=lambda i: (i["_rol"] != "persona", i["n"]))


def _hoja_fichas(wb, r: dict, ctx: dict, schema: dict) -> str | None:
    dims = _dims_fichas(r, schema)
    if not dims:
        return None
    cf = _ctx_fondo(r)
    mb = cf["p_b"]
    meses = list(pd.period_range(mb - 11, mb, freq="M")) if mb is not None else []
    ws = _hoja(wb, "Fichas", "Ficha de cada persona y punto",
               f"{ctx['metrica']} · los últimos 12 meses de cada uno, con su posición y su señal", color=COLOR_FONDO,
               ancho=20)
    fila = _seccion(ws, 5, "Cómo leerla",
                    "Una fila por persona (o punto): sus últimos 12 meses con escala de color propia (más intenso = su "
                    "mejor mes), cómo va frente al año pasado y a su meta, su puesto en el grupo COMPLETO y la señal "
                    "que le encontró el análisis a fondo. Filtra por «Señal» para ver solo a quien necesita atención.",
                    ancho=20)
    alias = (r.get("jerarquia") or {}).get("alias") or {}
    for info in dims:
        if info["dimension"] in alias:
            continue
        t = info["mensual"].reindex(meses)
        t.columns = [str(c) for c in t.columns]
        tabla = ordenar(info["tabla"]).set_index("segmento")
        n = int(info["n"])
        marcas = _marcas_movimientos(r, info["dimension"])
        estrellas = {str(i["estrella"]): i["segmento"] for items in (r.get("movimientos") or {}).get("gracias_a_uno", {}).values()
                     for i in items}
        orden = list(tabla.index[:MAX_FICHAS])
        fila = _seccion(ws, fila, f"{info['etiqueta']} · {miles(n)}", "", ancho=20)
        enc = [info["etiqueta"]] + [_txt_periodo(p) for p in meses] + [
            f"vs {cf['mes_ly']}" if cf["anual"] else f"vs {cf['mes_a']}", "Cumplimiento del mes",
            "Cumplimiento acumulado", "Posición", "Señal"]
        con_meta = "cumplimiento_mes" in tabla and tabla.cumplimiento_mes.notna().any()
        if not con_meta:
            del enc[-4:-2]
        filas, tonos = [], []
        for seg in orden:
            reg = tabla.loc[seg]
            valores = [(_num(t.at[p, seg]) if seg in t.columns and p in t.index else None) for p in meses]
            var = _num(reg.get("vs_anio_pasado")) if cf["anual"] else _num(reg.get("vs_mes_anterior"))
            senal, tono = marcas.get(str(seg), ("", "info"))
            if str(seg) in estrellas:
                senal = (senal + " · " if senal else "") + f"Sostiene a {estrellas[str(seg)]}"
                tono = tono if tono != "info" else "medio"
            puesto = f"{int(reg.posicion)}.º de {miles(n)}" if pd.notna(reg.posicion) else "—"
            cumpl = [_num(reg.get(k)) for k in ("cumplimiento_mes", "cumplimiento_acumulado")] if con_meta else []
            filas.append([_texto(seg)] + valores + [var] + cumpl + [puesto, senal])
            tonos.append(tono)
        k = len(meses)
        formatos = {j: _formato_compacto(float(np.nanmax(np.abs(t.to_numpy(dtype=float)))) if t.size else 0)
                    for j in range(1, k + 1)}
        formatos.update({k + 1: FMT_PCT_SIGNO, k + 2: FMT_PCT, k + 3: FMT_PCT})
        anchos = {0: 26} | {j: 9 for j in range(1, k + 1)} | {k + 1: 11, k + 2: 12, k + 3: 12, k + 4: 12, k + 5: 30}
        anchos[len(enc) - 1] = 33
        cab, ultima = _tabla(ws, fila, enc, filas, formatos, anchos)
        primera = cab + 1
        if len(filas) <= 300:
            for i in range(len(filas)):
                f = primera + i
                ws.conditional_formatting.add(f"C{f}:{get_column_letter(2 + k)}{f}",
                                              ColorScaleRule(start_type="min", start_color="FFFFFF",
                                                             end_type="max", end_color=_en_color("818CF8")))
        letra = get_column_letter(3 + k)
        _colorear_variacion(ws, f"{letra}{primera}:{letra}{ultima}")
        if con_meta:
            _cumplimiento_condicional(ws, f"{get_column_letter(4 + k)}{primera}:{get_column_letter(5 + k)}{ultima}")
        for i, tono in enumerate(tonos):
            if filas[i][-1]:
                _pintar_estado(ws.cell(row=primera + i, column=1 + len(enc)), tono)
        _como_tabla(ws, cab, ultima, len(enc), f"Ficha_{info['etiqueta']}")
        fila = ultima + 1
        if n > len(filas):
            fila = _nota(ws, fila, f"Se listan los {miles(len(filas))} primeros de {miles(n)} (por desempeño); la "
                                   "posición es sobre todos.", ancho=20)
        fila += 2
    return ws.title


def _hoja_mezcla(wb, r: dict, ctx: dict) -> str | None:
    mx = r.get("mezcla")
    if not mx:
        return None
    t = mx["total"]
    fmt = ctx["formato"]
    ws = _hoja(wb, "Volumen, precio y mezcla", "Por qué cambió: más unidades, mejor precio u otra mezcla",
               f"{ctx['metrica']} · {mx['base']}", color=COLOR_FONDO, ancho=10)
    nota = (f"El cambio de {ctx['metrica'].lower()} se reparte EXACTO en tres efectos (suman el cambio total): "
            f"volumen = más o menos {str(mx['unidades']).lower()}; mezcla = vender más de lo caro o de lo barato"
            + (f" (por {singular(mx['mezcla_por'])})" if mx.get("mezcla_por") else "")
            + "; precio = el valor por unidad de cada tipo. Así se distingue «vendimos más» de «vendimos más barato».")
    fila = _seccion(ws, 5, "Cómo leerla", nota, ancho=10)
    enc = ["Efecto", "Valor", "En % de lo de antes"]
    cambio, antes = t["cambio"] or 0, t["antes"] or 0
    partes = [("Antes", t["antes"]), ("Volumen", t["volumen"]), ("Mezcla", t["mezcla"]), ("Precio", t["precio"]),
              ("Ahora", t["ahora"])]
    filas = [[nombre, _num(v), (_num(v) / antes if antes and nombre not in ("Antes", "Ahora") else None)]
             for nombre, v in partes]
    cab, ultima = _tabla(ws, fila, enc, filas, {1: fmt, 2: FMT_PCT_SIGNO}, {0: 18, 1: 18, 2: 16},
                         total=["Cambio total", _num(cambio), cambio / antes if antes else None])
    for f in range(cab + 2, cab + 5):
        ws.cell(row=f, column=3).number_format = FMT_SIGNO
    _colorear_variacion(ws, f"C{cab + 2}:D{cab + 4}")
    fila = _nota(ws, ultima + 2, f"{mx['unidades']}: {_txt_pct(t.get('unidades_vs'))} · valor por unidad: "
                                 f"{_txt_pct(t.get('precio_unidad_vs'))}.", ancho=10, color=TINTA, italica=False)
    # Los tres efectos en barras (las filas Volumen, Mezcla y Precio de la tabla).
    ch = _grafico_barras(ws, "Cómo se formó el cambio", Reference(ws, min_col=2, min_row=cab + 2, max_row=cab + 4),
                         [(Reference(ws, min_col=3, min_row=cab + 1, max_row=cab + 4), _en_color(SERIE))], FMT_SIGNO,
                         ancho=13, alto=6.5, etiquetas=True)
    ch.title = None                 # el título se encimaba con la etiqueta de la barra más alta
    ws.add_chart(ch, f"G{cab}")
    fila = max(fila, cab + 15)      # «Por segmento» empieza debajo del gráfico
    segs = mx.get("segmentos") or []
    if segs:
        fila = _seccion(ws, fila + 1, "Por segmento",
                        "El mismo reparto para cada valor de las dimensiones con pocos valores (hasta 12).", ancho=10)
        enc = ["Dimensión", "Segmento", "Antes", "Ahora", "Cambio", "Volumen", "Mezcla", "Precio",
               str(mx["unidades"]), "Valor por unidad"]
        filas = [[s["etiqueta"], _texto(s["segmento"]), _num(s["antes"]), _num(s["ahora"]), _num(s["cambio"]),
                  _num(s["volumen"]), _num(s["mezcla"]), _num(s["precio"]), _num(s.get("unidades_vs")),
                  _num(s.get("precio_unidad_vs"))] for s in segs]
        cab, ultima = _tabla(ws, fila, enc, filas,
                             {2: fmt, 3: fmt, 4: FMT_SIGNO, 5: FMT_SIGNO, 6: FMT_SIGNO, 7: FMT_SIGNO,
                              8: FMT_PCT_SIGNO, 9: FMT_PCT_SIGNO},
                             {0: 16, 1: 24, 2: 14, 3: 14, 4: 14, 5: 13, 6: 13, 7: 13, 8: 12, 9: 13})
        _colorear_variacion(ws, f"F{cab + 1}:K{ultima}")
        _como_tabla(ws, cab, ultima, len(enc), "Mezcla")
    return ws.title


def _txt_pct(p) -> str:
    v = _num(p)
    return "—" if v is None else f"{v * 100:+.1f}%".replace(".", ",")


def _hoja_proyeccion(wb, df, schema, r: dict, ctx: dict) -> str | None:
    from core.forecast import proyeccion_cierre
    metrica = r.get("metrica")
    cf = _ctx_fondo(r)
    if not metrica or metrica not in df.columns or cf["p_b"] is None or not cf["columna"]:
        return None
    mb = cf["p_b"]
    suma = calculo_automatico(df, schema, metrica) == "Suma"
    # Se proyecta desde el último mes COMPLETO (core/forecast.proyeccion_cierre, igual que el PowerPoint).
    proy = proyeccion_cierre(df, schema, metrica, cf["columna"], mb, bool((r.get("contexto") or {}).get("parcial")), suma)
    res = proy["res"]
    ws = _hoja(wb, "Proyección", "Hacia dónde va: cierre del mes y del año",
               f"{ctx['metrica']} · proyectado desde {cf['mes_b']} con su propio histórico", color=COLOR_FONDO, ancho=8)
    if not res.get("viable"):
        fila = _seccion(ws, 5, "No se puede proyectar", ancho=8)
        _nota(ws, fila, res.get("motivo") or "El histórico no alcanza para una proyección honesta.", ancho=8,
              color=TINTA, italica=False)
        return ws.title
    pred = res["prediccion"].copy()
    pred["p"] = pd.to_datetime(pred["periodo"]).dt.to_period("M")
    error = res.get("error_tipico")
    fmt = ctx["formato"]
    conf = {"alta": "alta", "media": "media", "baja": "baja"}.get(res.get("confianza"), "baja")
    nota = (f"Método: {res.get('metodo')}. Se probó a sí mismo: escondió los últimos meses, los predijo y se "
            f"equivocó en promedio un {error * 100:.0f}%" if error is not None else f"Método: {res.get('metodo')}")
    nota += (f" (confianza {conf}). «Lo más probable» = estimado ± ese error; «peor caso» usa el peor error medido. "
             "No sabe de campañas, cierres ni cambios que el archivo no tenga.")
    fila = _seccion(ws, 5, "Cómo se calculó", nota, ancho=8)
    filas = []
    for f in proy["filas"]:
        if f["tipo"] == "en_curso":
            etiqueta = f"Cierre de {_txt_periodo(f['periodo'])} (en curso)"
            nota_f = f"Lleva {_compacto(f['lleva'])} a la fecha" if f["lleva"] is not None else ""
        elif f["tipo"] == "anio":
            etiqueta = f"Cierre del año {f['periodo'].year}"
            nota_f = f"Real hasta {cf['mes_b']}: {_compacto(proy['real_anio'])} + {proy['meses_faltan']} meses proyectados"
        else:
            etiqueta, nota_f = _txt_periodo(f["periodo"]), ""
        filas.append([etiqueta, f["estimado"], f["probable_min"], f["probable_max"], f["minimo"], f["maximo"], nota_f])
    enc = ["Periodo", "Estimado", "Lo más probable (desde)", "Lo más probable (hasta)", "Peor caso (desde)",
           "Peor caso (hasta)", "Nota"]
    cab, ultima = _tabla(ws, fila, enc, filas, {1: fmt, 2: fmt, 3: fmt, 4: fmt, 5: fmt},
                         {0: 26, 1: 15, 2: 15, 3: 15, 4: 14, 5: 14, 6: 34}, envolver={6})
    if filas and str(filas[-1][0]).startswith("Cierre del año"):
        for j in range(len(enc)):
            ws.cell(row=ultima, column=2 + j).font = Font(bold=True, color=TINTA)
    # Histórico + estimado para el gráfico.
    hist = res["historico"].tail(18)
    fila = _seccion(ws, ultima + 3, "Histórico y proyección", ancho=8)
    filas_g = [[_txt_periodo(pd.Period(i, "M")), float(v), None] for i, v in hist.items()]
    filas_g += [[_txt_periodo(p["p"]), None, float(p["estimado"])] for _, p in pred.iterrows()]
    cab_g, ult_g = _tabla(ws, fila, ["Mes", "Real", "Proyectado"], filas_g, {1: fmt, 2: fmt}, {0: 26, 1: 15, 2: 15})
    cats = Reference(ws, min_col=2, min_row=cab_g + 1, max_row=ult_g)
    series = [(Reference(ws, min_col=3, min_row=cab_g, max_row=ult_g), _en_color(SERIE)),
              (Reference(ws, min_col=4, min_row=cab_g, max_row=ult_g), _en_color(MARCA))]
    ws.add_chart(_grafico_linea(ws, f"{ctx['metrica']}: real y proyectado", cats, series,
                                _formato_compacto(float(hist.max()) if len(hist) else 0), ancho=20, alto=8),
                 f"F{cab_g}")
    return ws.title


def _hoja_calidad(wb, df, schema, r: dict, controles, faltantes) -> str | None:
    try:
        from ui import cache_datos as CD
        rev = CD.revision(CD.firma(df, schema), df, schema)
    except Exception:
        rev = {"nombres": [], "fechas": [], "errores": (r.get("calidad") or {}).get("errores") or [],
               "repetidas": (r.get("calidad") or {}).get("repetidas") or 0}
    errores = rev.get("errores") or []
    nombres = [n for n in rev.get("nombres") or [] if n.get("sugerido")]
    fechas = rev.get("fechas") or []
    repetidas = int((r.get("calidad") or {}).get("repetidas") or 0)
    vacias = []
    for c in df.columns:
        if str(c).startswith("_"):
            continue
        nulos = faltantes[c]
        if nulos:
            vacias.append([_texto(_label(schema, c)), nulos, nulos / max(len(df), 1)])
    total = len(controles) + len(vacias) + len(errores) + len(nombres) + len(fechas) + (1 if repetidas else 0)
    ws = _hoja(wb, "Calidad del dato", "Calidad del dato: qué corregir antes de concluir",
               "Lo que puede torcer una cifra, con el arreglo exacto", color="A16207", ancho=8)
    veredicto = ("No se encontró nada que corregir: las cifras del libro salen de datos limpios." if not total else
                 f"{total} cosa{'s' if total != 1 else ''} por corregir. Mientras tanto, lo mal escrito NO se cuenta "
                 "como otro segmento en el análisis a fondo. En la app, «🧹 Ordenar y corregir» lo arregla con un clic.")
    fila = _seccion(ws, 5, "Veredicto", ancho=8)
    fila = _nota(ws, fila, veredicto, ancho=8, color=ESTADO["bueno" if not total else "medio"][0], italica=False) + 1
    if controles:
        filas = [[p["titulo"], espanol(p.get("situacion")), espanol((p.get("pasos") or [""])[0])] for p in controles]
        cab, ultima = _tabla(ws, fila, ["Validación", "Evidencia", "Qué revisar"], filas,
                             anchos={0: 32, 1: 54, 2: 48}, envolver={0, 1, 2})
        _como_tabla(ws, cab, ultima, 3, "Validaciones")
        fila = ultima + 3
    if errores:
        fila = _seccion(ws, fila, f"Valores mal escritos · {len(errores)}",
                        "Un valor casi igual a otro mucho más frecuente (una letra de más, sin tilde, espacios).", ancho=8)
        filas = [[_texto(_label(schema, e["columna"])), _texto(e["valor"]), int(e.get("filas") or 0),
                  _texto(e.get("corregir_a") or ""), _texto(e.get("motivo") or "")] for e in errores]
        cab, ultima = _tabla(ws, fila, ["Columna", "Como está", "Filas", "Corregir a", "Por qué"], filas,
                             {2: FMT_ENTERO}, {0: 18, 1: 22, 2: 9, 3: 22, 4: 50}, envolver={4})
        _como_tabla(ws, cab, ultima, 5, "Errores")
        fila = ultima + 3
    if nombres:
        fila = _seccion(ws, fila, f"Encabezados por mejorar · {len(nombres)}", ancho=8)
        filas = [[_texto(n["columna"]), _texto(n.get("nuevo") or ""), _texto(n.get("motivo") or "")] for n in nombres]
        cab, ultima = _tabla(ws, fila, ["Columna", "Nombre sugerido", "Por qué"], filas, None, {0: 22, 1: 22, 2: 60},
                             envolver={2})
        _como_tabla(ws, cab, ultima, 3, "Encabezados")
        fila = ultima + 3
    if fechas:
        fila = _seccion(ws, fila, f"Fechas que no se leyeron · {len(fechas)}", ancho=8)
        filas = [[_texto(f["columna"]), _texto(f.get("motivo") or ""), _texto(", ".join(map(str, f.get("ejemplos") or [])))]
                 for f in fechas]
        cab, ultima = _tabla(ws, fila, ["Columna", "Por qué", "Ejemplos"], filas, None, {0: 22, 1: 50, 2: 30},
                             envolver={1, 2})
        fila = ultima + 3
    if repetidas:
        fila = _seccion(ws, fila, "Filas repetidas", ancho=8)
        fila = _nota(ws, fila, f"{miles(repetidas)} filas son copia exacta de otra. Si es un pegado doble, inflan las sumas.",
                     ancho=8, color=TINTA, italica=False) + 2
    if vacias:
        fila = _seccion(ws, fila, "Celdas vacías por columna",
                        "En las métricas de una hoja normal, vacío cuenta como 0; en un informe por meses, vacío = «aún "
                        "no reportado» y no se compara.", ancho=8)
        cab, ultima = _tabla(ws, fila, ["Columna", "Celdas vacías", "% de las filas"], vacias,
                             {1: FMT_ENTERO, 2: FMT_PCT}, {0: 22, 1: 14, 2: 14})
        ws.conditional_formatting.add(f"D{cab + 1}:D{ultima}", DataBarRule(start_type="num", start_value=0,
                                                                           end_type="num", end_value=1,
                                                                           color=_en_color(MARCA)))
        _como_tabla(ws, cab, ultima, 3, "Vacias")
    return ws.title


def _hoja_diccionario(wb, df, schema, r: dict, ctx: dict) -> str | None:
    from core.performance import columna_meta
    cf = _ctx_fondo(r)
    ws = _hoja(wb, "Diccionario", "Diccionario: qué es cada columna y cómo se calcula cada cifra",
               "Para que cualquiera pueda rehacer los números del libro", color=MUTED, ancho=8)
    papeles = []
    roles = [("dates", "Fecha"), ("ids", "Identificador (no se suma)"), ("metrics", "Métrica (número)"),
             ("geography", "Lugar"), ("categorical", "Dimensión (para agrupar)"), ("text", "Texto"),
             ("emails", "Correo")]
    for c in df.columns:
        if str(c).startswith("_"):
            continue
        papel = next((nombre for clave, nombre in roles if c in (schema.get(clave) or [])), "Otra")
        agrega = meta = ""
        if c in (schema.get("metrics") or []):
            try:
                agrega = calculo_automatico(df, schema, c)
            except Exception:
                agrega = ""
            try:
                m = columna_meta(df, schema, c)
                meta = _label(schema, m) if m else ""
            except Exception:
                meta = ""
        ejemplo = next((v for v in df[c].dropna().head(50) if str(v).strip()), "")
        if isinstance(ejemplo, (pd.Timestamp, datetime, date)):
            ejemplo = pd.Timestamp(ejemplo).strftime("%d/%m/%Y")
        papeles.append([_texto(c), _texto(_label(schema, c)), papel, agrega, meta, _texto(ejemplo)[:60]])
    fila = _seccion(ws, 5, "Columnas del archivo",
                    "Cómo se leyó cada columna. Si algo está mal (una fecha leída como texto, un código sumado como "
                    "número), corrígelo en la app en «🔎 Columnas» y vuelve a exportar.", ancho=8)
    cab, ultima = _tabla(ws, fila, ["Columna", "Nombre en el informe", "Papel", "Cómo se agrega", "Meta asociada",
                                    "Ejemplo"], papeles, None, {0: 22, 1: 22, 2: 22, 3: 13, 4: 16, 5: 26})
    _como_tabla(ws, cab, ultima, 6, "Columnas")
    m = ctx["metrica"].lower()
    mb, ma, ly = cf["mes_b"] or "el último mes completo", cf["mes_a"] or "el mes anterior", cf["mes_ly"] or "el mismo mes del año pasado"
    conceptos = [
        ("Mes analizado", f"{mb}. Si el último mes del archivo está a medias, se toma el anterior completo para no "
                          "comparar un mes recortado."),
        ("vs mes anterior", f"({mb} ÷ {ma}) − 1."),
        ("vs año pasado", f"({mb} ÷ {ly}) − 1. Quita el efecto de la temporada."),
        ("Acumulado del año", f"Suma de enero a {mb}; «acumulado vs año pasado» lo compara con los mismos "
                              "meses del año anterior."),
        ("Últimos 3 meses vs 3 anteriores", "Suma de los 3 últimos meses ÷ suma de los 3 anteriores − 1."),
        ("Cumplimiento", f"{ctx['metrica']} ÷ meta del mismo periodo. 100% o más = cumple; "
                         f"{CERCA_DE_META:.0f}% o más = cerca."),
        ("Participación", "Lo de cada uno ÷ el total de TODOS los valores de la dimensión (no de una selección)."),
        ("Posición", "Puesto en el mes sobre el grupo completo («3.º de 30»): con meta, por cumplimiento de su meta; sin meta, por la variación propia."),
        ("Dejó de registrar", "Tenía registros con regularidad y lleva 1+ meses en cero. Se exige que no pueda ser "
                              "azar: reporte estable 12 meses y 2+ meses sin registrar, o un silencio con probabilidad "
                              "menor al 1% repartido entre todos los que se revisan (Bonferroni)."),
        ("Cae / crece más que el grupo", "Cada uno de los últimos 3 meses contra el mismo mes del año pasado (o los 3 "
                                         "meses contra los 3 anteriores) está por debajo/encima de la variación del "
                                         "grupo, y la diferencia está a 2+ desviaciones de lo que ese segmento suele "
                                         "variar en su historia."),
        ("Bajo la meta sostenido", "Cumplimiento de los 3 últimos meses < 95% y al menos 8 puntos por debajo del grupo."),
        ("Cumple gracias a uno", "Equipo con 95%+ de cumplimiento que sin su mejor integrante quedaría < 85%, donde esa "
                                 "persona aporta 25%+ y la mitad o más del equipo no llega a la meta."),
        ("Indicador malo alto", "Quejas, devoluciones… por cada 100 de la base: 1,8+ veces la tasa del grupo y una "
                                "diferencia de 3+ desviaciones (Poisson)."),
        ("Volumen / mezcla / precio", "Cambio = (unidades nuevas − viejas) × valor medio anterior [volumen] + cambio en "
                                      "la proporción de cada tipo × su valor anterior [mezcla] + cambio del valor por "
                                      "unidad de cada tipo [precio]. Suman exactamente el cambio total."),
        ("Nuevos / recuperados", "Nuevo: su primer registro es de los últimos 3 meses. Recuperado: tenía historia, "
                                 "2 meses en cero y volvió en el último."),
        ("Impacto por mes", f"Cuánto de {m} está en juego cada mes por ese hallazgo, en la unidad de la métrica."),
        ("Proyección", "Método elegido según la historia disponible; el rango sale del error que el método tuvo al "
                       "predecir los meses que ya se conocen."),
    ]
    fila = _seccion(ws, ultima + 3, "Cómo se calcula cada cifra", ancho=8)
    cab, ultima = _tabla(ws, fila, ["Concepto", "Cómo se calcula"], [[a, _texto(b)] for a, b in conceptos], None,
                         {0: 26, 1: 100}, envolver={1})
    for f in range(cab + 1, ultima + 1):
        ws.cell(row=f, column=2).font = Font(bold=True, color=TINTA)
    return ws.title


# ── Punto de entrada ──────────────────────────────────────────────────────

def _ordenar_por_grupos(df: pd.DataFrame, schema: dict, ctx: dict) -> pd.DataFrame:
    """La hoja «Datos» en orden de lectura: por la agrupación principal (core/grupos) y la fecha."""
    from ui import cache_datos as CD
    c = CD.agrupaciones(CD.firma(df, schema), df, schema, ctx.get("primary"))
    claves = [x for x in (c[0]["niveles"] if c else []) if x in df.columns]
    if ctx.get("fecha_col") in df.columns:
        claves.append(ctx["fecha_col"])
    if not claves:
        return df
    return df.sort_values(claves, kind="stable", na_position="last")


def _hoja_anio_vs_anio(wb, d, ctx):
    from core.anio_vs_anio import detalle_mensual
    from openpyxl.drawing.fill import PatternFillProperties
    from openpyxl.drawing.colors import ColorChoice

    if not d:
        return None
    a, b = d["anio"], d["anio_ant"]
    ws = _hoja(wb, "Año contra año", d["titular"], f"{a} contra {b} · {ctx['metrica']}", ancho=9)
    fila = _seccion(ws, 5, "Detalle mes a mes",
                    "El mes a medias no se juzga. Acumulado de los mismos meses completos.", ancho=9)
    tabla = detalle_mensual(d)
    filas = tabla.astype(object).where(tabla.notna(), None).values.tolist()
    for f in filas:
        if f[7] is not None:
            f[7] *= 100
    formatos = {1: FMT_ENTERO, 2: FMT_ENTERO, 3: "0.0%", 4: FMT_ENTERO, 5: FMT_ENTERO,
                6: "0.0%", 7: '+0.0" pp";-0.0" pp";0.0" pp"', 8: '+0.0%;-0.0%;0.0%'}
    cab, fin = _tabla(ws, fila, list(tabla.columns), filas, formatos, {j: 16 for j in range(9)})
    _como_tabla(ws, cab, fin, 9, "AnioVsAnio")
    for i, m in enumerate(d["meses"], cab + 1):
        if m["fuera_corte"]:
            for celda in ws[i][1:10]:
                celda.font = Font(color=GRIS)
        if m["parcial"] or m["parcial_ant"]:
            for celda in ws[i][1:10]:
                celda.fill = PatternFill(patternType="lightDown", fgColor="DDE0F0", bgColor="FFFFFF")
    cats = Reference(ws, min_col=2, min_row=cab+1, max_row=cab+12)
    def ref(col):
        return Reference(ws, min_col=col, min_row=cab, max_row=cab+12)
    valores = [m.get(k) or 0 for m in d["meses"] for k in ("real", "real_ant")]
    graf = _grafico_barras(ws, "Ejecución mensual", cats, [(ref(4), _en_color(MARCA)), (ref(7), GRIS)],
                           FMT_ENTERO, min_cero=min(valores) >= 0)
    for i, m in enumerate(d["meses"]):
        for j, clave, color in ((0, "parcial", _en_color(MARCA)), (1, "parcial_ant", GRIS)):
            if m[clave]:
                punto = DataPoint(idx=i)
                punto.graphicalProperties.pattFill = PatternFillProperties(
                    prst="ltDnDiag", fgClr=ColorChoice(srgbClr=color), bgClr=ColorChoice(srgbClr="FFFFFF"))
                graf.series[j].dPt.append(punto)
    _escala(graf, max(abs(v) for v in valores))
    ws.add_chart(graf, f"B{fin+2}")
    if d["hay_meta"]:
        graf = _grafico_linea(ws, "Cumplimiento mensual", cats, [(ref(5), _en_color(MARCA)), (ref(8), GRIS)], "0%")
        graf.series[1].graphicalProperties.line.prstDash = "dash"
        ws.add_chart(graf, f"H{fin+2}")
    fila = fin + 21
    if d["hay_meta"]:
        encabezados = ["Mes", f"Acumulado {a}", f"Acumulado {b}", "Meta de referencia"]
        datos = [[m["mes"], m["acum"], m["acum_ant"], 1] for m in d["meses"]]
        ca, fa = _tabla(ws, fila, encabezados, datos, {1: "0.0%", 2: "0.0%", 3: "0%"})
        cat = Reference(ws, min_col=2, min_row=ca+1, max_row=fa)
        series = [(Reference(ws, min_col=j, min_row=ca, max_row=fa), color)
                  for j, color in ((3, _en_color(MARCA)), (4, GRIS), (5, TINTA))]
        graf = _grafico_linea(ws, "Cumplimiento acumulado", cat, series, "0%")
        graf.series[1].graphicalProperties.line.prstDash = "dash"
        ws.add_chart(graf, f"F{ca}")
        fila = fa + 8
    p = d["por_dim"]
    if p:
        fila = _seccion(ws, fila, f"Por {p['dim']}", "El que más retrocede frente a su propia meta primero.", ancho=9)
        encabezados = [p["dim"], f"Meta {a}", f"Ejecución {a}", f"% {a}", f"Meta {b}", f"Ejecución {b}",
                       f"% {b}", "Δ pp", "Variación"]
        datos = [[x["nombre"], x["meta"], x["real"], x["cumpl"], x["meta_ant"], x["real_ant"], x["cumpl_ant"],
                  x["dif"] * 100 if x["dif"] is not None else None, x["var"]] for x in p["filas"]]
        ca, fa = _tabla(ws, fila, encabezados, datos, formatos)
        _como_tabla(ws, ca, fa, len(encabezados), "AnioPorElemento")
        fila = fa + 3
    proy = d.get("proyeccion")
    if proy:
        fila = _seccion(ws, fila, "¿Cómo cerraría el año?",
                        " ".join(x for x in (proy["lectura"], proy.get("nota_meta")) if x), ancho=9)
        if proy.get("estimado") is not None:
            _, fin = _tabla(ws, fila, ["Proyección anual", "Desde", "Hasta", "Meta anual", "Cumplimiento", f"Real {b}"],
                           [[proy[k] for k in ("estimado", "minimo", "maximo", "meta", "cumpl", "real_ant")]],
                           {0: FMT_ENTERO, 1: FMT_ENTERO, 2: FMT_ENTERO, 3: FMT_ENTERO, 4: "0.0%", 5: FMT_ENTERO})
            datos = [[m["mes"], m["proyeccion"]] for m in d["meses"] if m.get("proyeccion") is not None]
            if datos:
                ca, fa = _tabla(ws, fin + 2, ["Mes", "Proyección mensual"], datos, {1: FMT_ENTERO})
                for i in range(ca+1, fa+1):
                    ws.cell(i, 3).fill = PatternFill(patternType="lightDown", fgColor="DDE0F0", bgColor="FFFFFF")
    return ws.title


def build_excel_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
                       scope_label: str = "", workbook: dict | None = None, filtros: dict | None = None,
                       analisis_fondo=None, anio_vs=None) -> bytes:
    """El libro .xlsx completo, listo para enviar. Nunca falla por una
    sección: si una no se puede armar, se omite y las demás siguen.

    `workbook` y `filtros` (los de la app) dejan cruzar las metas que vienen en un archivo aparte
    (varios archivos unidos, core/consolidar) con «Por grupos» y la portada, recortadas por los
    mismos filtros que la vista (core/resumen_dia.metas_disponibles)."""
    schema = schema or {}
    dashboard = dashboard or {}
    wb = Workbook()
    portada = wb.active
    portada.title = "Resumen"

    analisis_df, analisis_schema = df, schema
    largo = None
    try:
        # Tabla ancha de meses: se analiza en formato largo para tener tendencia y dinámicas.
        from ui.cache_datos import firma, meses_largo
        largo = meses_largo(firma(df, schema, None, None, None, "meses_largo", filename, sheet),
                            df, schema, filename, sheet)
    except Exception:
        largo = None
    if largo is not None:
        analisis_df, analisis_schema = largo
    # Las hojas de análisis leen lo claramente mal escrito con su nombre correcto, igual que la app
    # (core/organizar.lectura_corregida); «Datos» y sus tablas dinámicas quedan como el archivo.
    analisis_original = analisis_df    # el análisis a fondo corrige por dentro y avisa la calidad sobre este
    try:
        from core.organizar import lectura_corregida
        analisis_df = lectura_corregida(analisis_df, analisis_schema)[0]
    except Exception:
        pass

    ctx = _contexto(analisis_df, analisis_schema, dashboard if largo is None else {}, filename, sheet, scope_label)
    ctx["registros"] = len(df)

    def _seguro(fn, defecto=None):
        try:
            return fn()
        except Exception:
            return defecto

    # Las metas: de otro archivo si la base viene de varios unidos, o de una columna de meta.
    metas_libro = None
    if largo is None and ctx.get("fecha_col") and ctx.get("primary"):
        try:
            from core.resumen_dia import metas_disponibles
            metas_libro = metas_disponibles(analisis_df, analisis_schema, ctx["primary"], ctx["fecha_col"], workbook,
                                            sheet, filtros)[0]
        except Exception:
            metas_libro = None
    from core.contexto import metas_externas
    externas = metas_externas(workbook, sheet, filtros) if workbook else schema.get("metas_externas", {})
    if externas:
        analisis_schema = dict(analisis_schema, metas_externas=externas)
        if ctx["primary"] in externas:
            metas_libro = externas[ctx["primary"]]


    plan = {}
    try:
        from ui.report_secciones import calcular_planes
        plan = calcular_planes(df, schema, dashboard) or {}
    except Exception:
        plan = {}

    # El análisis a fondo (core/profundo), una sola vez para todas sus hojas.
    if analisis_fondo is None:
        from ui.cache_datos import fondo as leer_fondo
        fondo = _seguro(lambda: leer_fondo(analisis_original, analisis_schema, ctx["primary"])) or {}
    else:
        fondo = analisis_fondo or {}

    from core.performance import columna_meta
    from ui.cache_datos import resumen_informe
    ctx["meta_col"] = columna_meta(analisis_df, analisis_schema, ctx["primary"]) if ctx["primary"] else None
    ctx["objetivos"] = {columna_meta(analisis_df, analisis_schema, m) for m in analisis_schema.get("metrics", [])}
    ctx["objetivos"].discard(None)
    ctx["metas"] = metas_libro
    ctx["dia"] = {}
    if ctx["fecha_col"] and ctx["primary"]:
        ctx["dia"] = _seguro(lambda: resumen_informe(analisis_df, analisis_schema, dashboard, metas_libro,
                                                      ctx["primary"], ctx["fecha_col"])) or {}
    ctx["dimensiones"] = {i["dimension"]: i for i in fondo.get("dimensiones") or []}
    ctx["cierre"] = _ctx_fondo(fondo)["mes_b"]
    plan = separar_plan(plan, fondo, metas_libro)

    def _agregar_hoja(fn, descripcion):
        nombre = _seguro(fn)
        if nombre:
            _seguro(lambda: _reajustar_notas(wb[nombre]))
            indice.append((nombre, descripcion))

    indice: list[tuple[str, str]] = []
    _agregar_hoja(lambda: _hoja_grupos(wb, analisis_df, analisis_schema, ctx, metas_libro),
                  "La información por grupos (p. ej. Región › Asesor), con subtotales que se pliegan, la parte de "
                  "su grupo y una lectura de cada uno.")
    info_plan = _seguro(lambda: _hoja_plan(wb, plan, ctx))
    if info_plan:
        indice.append((info_plan["hoja"], "Frentes en orden de urgencia, con pasos, cómo se mide y su valor."))
    _agregar_hoja(lambda: _hoja_a_fondo(wb, fondo, ctx),
                  "Lo que no se ve a simple vista: quién dejó de registrar, quién cae o crece más que el grupo, "
                  "quién sostiene a su equipo… con qué hacer y cuánto vale.")
    _agregar_hoja(lambda: _hoja_indicadores(wb, fondo, ctx),
                  "Todos los indicadores: mes, año pasado, acumulado, últimos 3 meses, meta y 13 meses de historia.")
    tendencia = _seguro(lambda: _hoja_tendencia(wb, analisis_df, analisis_schema, ctx, dashboard))
    if tendencia:
        indice.append((tendencia["hoja"], "Mes a mes, con variación, acumulado y meta si existe."))
    from core.anio_vs_anio import comparar_tabla
    aa = _seguro(lambda: comparar_tabla(analisis_df, analisis_schema, ctx["primary"], metas_libro,
                                        **(anio_vs or {}))) if ctx["primary"] else None
    _agregar_hoja(lambda: _hoja_anio_vs_anio(wb, aa, ctx),
                  "Ejecución y cumplimiento de los años elegidos, por mes y por elemento.")
    dims_cmp = _seguro(lambda: opciones_de_comparacion(analisis_df, analisis_schema), []) or []
    ranking = None
    for dim in dims_cmp[:2]:
        info = _seguro(lambda d=dim: _hoja_por_dimension(wb, analisis_df, analisis_schema, ctx, d))
        if info:
            ranking = ranking or info
            indice.append((info["hoja"], f"Cómo va cada {info['dimension'].lower()}: posición, participación, "
                                         "meta, variación y estado."))
    _agregar_hoja(lambda: _hoja_por_dimension_fondo(wb, fondo, ctx, analisis_schema),
                  "Cada dimensión con todos sus valores: mes, año pasado, acumulado, meta y semáforo.")
    _agregar_hoja(lambda: _hoja_movimientos(wb, fondo, ctx),
                  "Dejaron de registrar, caen, crecen, bajo meta, cumplen gracias a uno, nuevos y recuperados.")
    _agregar_hoja(lambda: _hoja_fichas(wb, fondo, ctx, analisis_schema),
                  "Una fila por persona y punto: 12 meses, año pasado, meta, posición y señal.")
    _agregar_hoja(lambda: _hoja_mezcla(wb, fondo, ctx),
                  "El cambio repartido en volumen, mezcla y precio (suman exacto), total y por segmento.")
    _agregar_hoja(lambda: _hoja_proyeccion(wb, analisis_df, analisis_schema, fondo, ctx),
                  "Cierre estimado del mes y del año, con lo más probable y el peor caso.")
    dims = [d for d in (_seguro(lambda: dimension_candidates(analisis_df, analisis_schema), []) or [])
            if d in analisis_df.columns]
    antes = len(wb.worksheets)
    _seguro(lambda: _hoja_matriz(wb, analisis_df, analisis_schema, ctx, dims))
    if len(wb.worksheets) > antes:
        indice.append((wb.worksheets[-1].title, "Cruces tipo tabla dinámica con mapa de calor."))

    hojas_pivote_pos = len(wb.worksheets)
    antes = len(wb.worksheets)
    _seguro(lambda: _hoja_hallazgos(wb, dashboard, ctx))
    if len(wb.worksheets) > antes:
        indice.append((wb.worksheets[-1].title, "Alertas y hallazgos del análisis, con evidencia."))
    antes = len(wb.worksheets)
    faltantes = {c: _vacios(df[c]) for c in df.columns}
    _seguro(lambda: _hoja_estadistica(wb, df, schema, dashboard, ctx["objetivos"], faltantes))
    if len(wb.worksheets) > antes:
        indice.append((wb.worksheets[-1].title, "Estadística descriptiva y calidad de cada columna."))
    _agregar_hoja(lambda: _hoja_calidad(wb, df, schema, fondo, plan["calidad"], faltantes),
                  "Qué corregir antes de concluir: valores mal escritos, encabezados, fechas, repetidas y vacíos.")
    _agregar_hoja(lambda: _hoja_diccionario(wb, df, schema, fondo, ctx),
                  "Qué es cada columna y cómo se calcula cada cifra del libro.")

    # Datos al final; las dinámicas se leen de aquí.
    # Los datos, ordenados por grupos (Región › Asesor › fecha) en vez del orden en que llegaron.
    datos_df = _seguro(lambda: _ordenar_por_grupos(df, schema, ctx), df)
    datos = _hoja_datos(wb, datos_df, ctx, periodo_col=ctx["fecha_col"] if largo is None else None)
    indice.append((datos["ws"].title, f"Los {miles(min(len(df), MAX_FILAS_EXCEL - 1))} registros como tabla de Excel "
                                      "con filtros."))
    fuente_pivote = datos
    ctx["_columnas_datos"] = list(df.columns)
    if largo is not None:
        fuente_pivote = _hoja_datos(wb, analisis_df, ctx, nombre="Datos por mes", titulo_tabla="TablaDatosMes",
                                    periodo_col="Fecha")
        ctx["_columnas_datos"] = list(analisis_df.columns)
        indice.append((fuente_pivote["ws"].title, "Los mismos datos, una fila por elemento y mes."))
    hojas_pivote = _seguro(lambda: _hojas_dinamicas(wb, fuente_pivote, dims, ctx, analisis_schema), []) or []
    # Las dinámicas van después de la matriz, antes del soporte.
    for k, nombre in enumerate(hojas_pivote):
        hoja = wb[nombre]
        wb.move_sheet(hoja, offset=(hojas_pivote_pos + k) - wb.worksheets.index(hoja))
    indice += [(nombre, "Tabla dinámica real de Excel: filtra y reorganiza arrastrando campos.")
               for nombre in hojas_pivote]
    indice.sort(key=lambda x: wb.worksheets.index(wb[x[0]]))

    try:
        _hoja_resumen(portada, df, schema, dashboard, ctx, plan, tendencia, ranking, indice, metas_libro)
    except Exception:
        portada.cell(row=2, column=2, value=f"Informe · {ctx['hoja']}").font = Font(size=16, bold=True)
    puntos = _seguro(lambda: lo_que_tienes_que_saber(ctx["dia"], dashboard)) or []
    if len(puntos) == 4 and plan["planes"]:
        puntos = [*puntos, {"titulo": plan["planes"][0]["titulo"]}]
    if aa:
        puntos = [*puntos, {"titulo": aa["titular"]}]
    inicio(wb, ctx, tendencia, ranking, puntos, _graficos_portada)
    preparar_hojas(wb)
    wb.active = 0

    # Registrar los estilos antes de que openpyxl escriba styles.xml.
    for ws, columnas, formatos in ctx.get("_datos_xml", []):
        for col, formato in zip(columnas, formatos):
            if formato:
                celda = Cell(ws)
                celda.number_format = formato
                _ = celda.style_id
            elif any(isinstance(v, datetime) for v in col):
                _ = Cell(ws, value=datetime(2000, 1, 1)).style_id
    salida = io.BytesIO()
    wb.save(salida)
    pendientes = {ws.path.lstrip("/"): (ws, columnas, formatos)
                  for ws, columnas, formatos in ctx.get("_datos_xml", [])}
    return _etiquetas_con_su_formato(salida.getvalue(), pendientes)


def _valores_xml(ws, valores, formato):
    """Serializa cada valor con las reglas de openpyxl, incluido el texto que empieza por «=»."""
    estilo = ""
    if formato:
        celda = Cell(ws)
        celda.number_format = formato
        estilo = f' s="{celda.style_id}"'
    nulo = f'{estilo} t="n"></c>'
    fechas, textos = {}, {}
    for v in valores:
        if v is None:
            yield nulo
        elif isinstance(v, str):
            if v not in textos:
                if len(textos) >= 8192:
                    textos.clear()
                if v in ERROR_CODES:
                    textos[v] = f' t="e"><v>{v}</v></c>'
                elif not v:
                    textos[v] = ' t="inlineStr"></c>'
                else:
                    espacio = ' xml:space="preserve"' if v != v.strip() else ""
                    texto = escape(v).replace("\r", "&#13;")
                    textos[v] = f' t="inlineStr"><is><t{espacio}>{texto}</t></is></c>'
            yield textos[v]
        elif isinstance(v, datetime):
            if v not in fechas:
                if len(fechas) >= 8192:
                    fechas.clear()
                marca = estilo or f' s="{Cell(ws, value=v).style_id}"'
                fechas[v] = f'{marca} t="n"><v>{to_excel(v, ws.parent.epoch):.16g}</v></c>'
            yield fechas[v]
        else:
            yield f'{estilo} t="n"><v>{v:.16g}</v></c>'


def _escribir_datos_xml(destino, plantilla, ws, columnas, formatos):
    """Inserta el cuerpo en bloques acotados dentro de la hoja creada por openpyxl."""
    inicio, fin = plantilla.split(b"</sheetData>", 1)
    # El encabezado ya está escrito. La última fila vacía solo fijaba la dimensión.
    destino.write(inicio[:inicio.index(b"</row>") + len(b"</row>")])
    letras = [get_column_letter(j) for j in range(1, len(columnas) + 1)]
    series = [_valores_xml(ws, col, fmt) for col, fmt in zip(columnas, formatos)]
    bloque = []
    for i, fila in enumerate(zip(*series), 2):
        bloque.append(f'<row r="{i}">')
        bloque.extend(f'<c r="{letra}{i}"{valor}' for letra, valor in zip(letras, fila))
        bloque.append("</row>")
        if len(bloque) >= 8192:
            destino.write("".join(bloque).encode("utf-8"))
            bloque.clear()
    destino.write("".join(bloque).encode("utf-8"))
    destino.write(b"</sheetData>" + fin)


def _etiquetas_con_su_formato(contenido: bytes, pendientes=None) -> bytes:
    """Las etiquetas de los gráficos con SU formato («110.9M»), no el de la celda.

    openpyxl escribe `<c:numFmt formatCode="…"/>` dentro de las etiquetas sin `sourceLinked`, que
    el formato del archivo exige; sin él Excel mezcla («110.9» en una barra, «92.530.000» en la
    otra). Se agrega `sourceLinked="0"` donde falta. Si algo falla, el libro sale como estaba."""
    con_datos = bool(pendientes)
    try:
        import zipfile
        entrada = zipfile.ZipFile(io.BytesIO(contenido))
        salida = io.BytesIO()
        with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for info in entrada.infolist():
                datos = entrada.read(info.filename)
                if pendientes and info.filename in pendientes:
                    with z.open(info.filename, "w", force_zip64=True) as destino:
                        _escribir_datos_xml(destino, datos, *pendientes.pop(info.filename))
                    continue
                if info.filename.startswith("xl/worksheets/sheet"):
                    datos = barras_solidas(datos)
                if info.filename.startswith("xl/charts/chart") and info.filename.endswith(".xml"):
                    texto = datos.decode("utf-8")
                    texto = re.sub(r'<((?:c:)?numFmt) formatCode="([^"]*)"\s*/>',
                                   lambda m: f'<{m.group(1)} formatCode="{m.group(2)}" sourceLinked="0"/>', texto)
                    datos = texto.encode("utf-8")
                z.writestr(info, datos)
        if pendientes:
            raise ValueError("No se encontró la hoja de datos en el libro.")
        return salida.getvalue()
    except Exception:
        if con_datos:
            raise  # nunca entregar un libro sin los registros
        return contenido


def nombre_archivo(sheet: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or "datos"
    return f"informe_{base}_{datetime.now():%Y-%m-%d}.xlsx"
