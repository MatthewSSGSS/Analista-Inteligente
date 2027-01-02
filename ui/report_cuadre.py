"""Los Excel de «¿De dónde sale?» y «¿Por qué no cuadra?»: la cuenta con fórmulas vivas y los registros que la forman.

Quien reciba el archivo no tiene que creerle a la app: cada total es una fórmula de Excel sobre los registros de la hoja
de al lado. Cada tabla es una Tabla de Excel (con filtros).
"""
from __future__ import annotations

import io
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core import cuadre_archivos as CA
from core import procedencia as O
from core.diagnostics import miles
from core.idioma import idioma, t
from ui.components.colores import tono
from ui.report_excel import _como_tabla

MAX_FILAS = 50_000
_TINTA, _GRIS = "0F172A", "64748B"
_NUM = "#,##0.##"


def _libro() -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def _hoja(wb: Workbook, nombre: str, titulo: str, sub: str = ""):
    ws = wb.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", nombre)[:31])
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2
    ws["B1"] = titulo
    ws["B1"].font = Font(size=16, bold=True, color=_TINTA)
    ws["B2"] = re.sub(r"\*\*", "", sub)
    ws["B2"].font = Font(size=10.5, color=_GRIS)
    ws.sheet_properties.tabColor = tono("4F46E5")
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def _tabla(ws, df: pd.DataFrame, fila: int, base: str) -> dict:
    """Escribe `df` desde B{fila} como Tabla. Devuelve {columna: «C5:C20»} para las fórmulas."""
    cab = PatternFill("solid", fgColor=tono("4F46E5"))
    for j, col in enumerate(df.columns, start=2):
        c = ws.cell(row=fila, column=j, value=str(col))
        c.font, c.fill = Font(bold=True, color="FFFFFF"), cab
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        fechas = pd.api.types.is_datetime64_any_dtype(df[col])
        numeros = pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col])
        largo = len(str(col))
        for i, v in enumerate(df[col].tolist(), start=fila + 1):
            if v is None or (not isinstance(v, str) and pd.isna(v)):
                continue
            x = v.to_pydatetime() if fechas else float(v) if numeros else str(v)
            celda = ws.cell(row=i, column=j, value=x)
            if isinstance(x, str):
                celda.data_type = "s"            # un texto que empieza por «=» no es una fórmula
            elif numeros:
                celda.number_format = _NUM
            elif fechas:
                celda.number_format = "mm/dd/yyyy" if idioma() == "en" else "dd/mm/yyyy"
            if i < fila + 200:
                largo = max(largo, 10 if fechas else len(f"{x:,.0f}") if numeros else len(x))
        ws.column_dimensions[get_column_letter(j)].width = min(46, max(11, largo + 3))
    ultima = fila + len(df)
    _como_tabla(ws, fila, ultima, len(df.columns), base)
    return {str(col): f"{get_column_letter(j)}{fila + 1}:{get_column_letter(j)}{ultima}" for j, col in enumerate(df.columns, start=2)}


def _bytes(wb: Workbook) -> bytes:
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def excel_cuenta(e: dict, pasos: list[dict]) -> bytes:
    """La cuenta de una cifra: «La cuenta» con fórmulas y una hoja por cada parte con sus registros o sus metas."""
    wb = _libro()
    ws = _hoja(wb, t("La cuenta"), e["titulo"], e["frase"])
    celdas, fila = [], 7
    encabezado = (t("Parte de la cuenta"), t("Cifra (fórmula)"), t("Registros"), t("De dónde"))
    for j, texto in enumerate(encabezado, start=2):
        c = ws.cell(row=6, column=j, value=texto)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=tono("4F46E5"))
    for i, p in enumerate(e["partes"]):
        ws.cell(row=fila, column=2, value=p["nombre"])
        valor, donde = p["valor"], p.get("nota") or ""
        if p["tipo"] != "numero":
            hoja_nombre = f"{t('Registros') if p['tipo'] == 'registros' else t('Metas')} {i + 1}"
            tabla = O.registros(e, i)
            conteo = p["tipo"] == "registros" and e["metrica"] not in tabla.columns
            if len(tabla) <= MAX_FILAS:
                h = _hoja(wb, hoja_nombre, p["nombre"], t("{n} filas. La hoja «La cuenta» las suma con una fórmula.", n=miles(len(tabla))))
                rangos = _tabla(h, tabla, 4, hoja_nombre)
                h.freeze_panes = "B5"
                col = t("Meta") if p["tipo"] == "meta" else str(e["metrica"])
                valor = (f"=ROWS('{hoja_nombre}'!{next(iter(rangos.values()))})" if conteo else f"=SUM('{hoja_nombre}'!{rangos[col]})")
                donde = t("Hoja «{hoja}»", hoja=hoja_nombre)
            else:
                donde = t("Son demasiadas filas para Excel: pon un filtro y vuelve a descargar.")
        c = ws.cell(row=fila, column=3, value=valor)
        c.number_format = "0.00%" if p.get("formato") == "pct" else _NUM
        ws.cell(row=fila, column=4, value=p["n"] or None).number_format = "#,##0"
        ws.cell(row=fila, column=5, value=donde)
        celdas.append(f"C{fila}")
        fila += 1
    formula = e["plantilla"].replace("÷", "/").replace("×", "*").replace("−", "-")
    for i, c in enumerate(celdas):
        formula = formula.replace("{" + str(i) + "}", c)
    ws.cell(row=fila, column=2, value=e["titulo"]).font = Font(bold=True, size=12)
    c = ws.cell(row=fila, column=3, value="=" + formula)
    c.font = Font(bold=True, size=12, color=tono("4F46E5"))
    c.number_format = {"pct": "0.00%", "pct_signo": "+0.00%;-0.00%", "puntos": "+0.00%;-0.00%"}.get(e["formato"], _NUM)
    ws.cell(row=fila, column=5, value=t("En el panel se ve {cifra}", cifra=e["cifra"]))
    ws["B4"] = t("Las cifras son fórmulas: al cambiar un registro, la cuenta cambia.")
    ws["B4"].font = Font(size=10, italic=True, color=_GRIS)
    fila += 2
    for texto in e["notas"]:
        ws.cell(row=fila, column=2, value="•  " + re.sub(r"\*\*", "", texto))
        fila += 1
    for ancho, letra in ((58, "B"), (22, "C"), (12, "D"), (52, "E")):
        ws.column_dimensions[letra].width = ancho
    for titulo, filas in ((t("Quiénes la forman"), (e.get("por_dim") or {}).get("filas")), (t("Mes por mes"), e.get("por_mes"))):
        if filas:
            h = _hoja(wb, titulo, titulo, e["titulo"])
            tabla = pd.DataFrame({t("Nombre"): [f["nombre"] for f in filas], str(e["etiqueta"]): [f["valor"] for f in filas],
                                  t("Cantidad de registros"): [f["n"] for f in filas]})
            if any(f.get("meta") for f in filas):
                tabla[t("Meta")] = [f.get("meta") for f in filas]
            _tabla(h, tabla, 4, titulo)
    if pasos:
        h = _hoja(wb, t("Recorrido"), t("Del archivo a esta cifra"), t("Cuántos registros quedan en cada paso"))
        _tabla(h, pd.DataFrame({t("Paso"): [p["texto"] for p in pasos], t("Registros"): [p["n"] for p in pasos],
                                t("Detalle"): [p["nota"] for p in pasos]}), 4, t("Recorrido"))
    return _bytes(wb)


def excel_cuadre(r: dict, lectura: dict, filas: list[dict], nombre_a: str, nombre_b: str) -> bytes:
    """La comparación de dos archivos: el resumen, las causas con sus registros, mes por mes y uno por uno."""
    wb = _libro()
    a, b, dif = t("Tu archivo"), t("El otro archivo"), t("Diferencia")
    ws = _hoja(wb, t("Resumen"), re.sub(r"\*\*", "", lectura["titular"]), lectura["texto"])
    ws["B3"] = f"{a}: {nombre_a}   ·   {b}: {nombre_b}"
    ws["B3"].font = Font(size=10, color=_GRIS)
    _tabla(ws, pd.DataFrame({t("Cifra"): [f["nombre"] for f in filas], a: [f["a"] for f in filas], b: [f["b"] for f in filas],
                             dif: [f["dif"] for f in filas], t("¿Cuadra?"): [t("Sí") if f["igual"] else t("No") for f in filas]}), 5, "Resumen")
    inicio = 5 + len(filas) + 3
    ws.cell(row=inicio - 1, column=2, value=t("Por qué no cuadran")).font = Font(bold=True, size=12)
    if r["causas"]:
        rangos = _tabla(ws, pd.DataFrame({t("Qué lo explica"): [c["titulo"] for c in r["causas"]], t("Cuánto pesa"): [c["monto"] for c in r["causas"]],
                                          t("Registros"): [c["n"] for c in r["causas"]], t("Explicación"): [c["texto"] for c in r["causas"]],
                                          t("Qué hacer"): [c["hacer"] for c in r["causas"]]}), inicio, "Causas")
        fin = inicio + len(r["causas"]) + 1
        ws.cell(row=fin, column=2, value=t("Suman")).font = Font(bold=True)
        c = ws.cell(row=fin, column=3, value=f"=SUM({rangos[t('Cuánto pesa')]})")
        c.font, c.number_format = Font(bold=True), _NUM
    for ancho, letra in ((46, "B"), (20, "C"), (20, "D"), (60, "E"), (60, "F")):
        ws.column_dimensions[letra].width = ancho
    if r["por_mes"]:
        h = _hoja(wb, t("Mes por mes"), t("Mes por mes"), str(r["metrica"]))
        _tabla(h, pd.DataFrame({t("Mes"): [m["nombre"] for m in r["por_mes"]], a: [m["a"] for m in r["por_mes"]],
                                b: [m["b"] for m in r["por_mes"]], dif: [m["dif"] for m in r["por_mes"]]}), 4, "Meses")
    for dim, x in list(r["por_dim"].items())[:8]:
        h = _hoja(wb, t("Por {dimension}", dimension=dim), t("Por {dimension}", dimension=dim), str(r["metrica"]))
        x = x.head(5000)
        _tabla(h, pd.DataFrame({dim: x["nombre"].tolist(), a: x["a"].tolist(), b: x["b"].tolist(), dif: x["dif"].tolist()}), 4, f"Por{dim}")
    for i, c in enumerate(r["causas"], start=1):
        for lado, cual in (("a", a), ("b", b)):
            filas_c = CA.registros(r, c, lado)
            if len(filas_c):
                h = _hoja(wb, t("Causa {n} · {archivo}", n=i, archivo=cual), c["titulo"], c["texto"])
                _tabla(h, filas_c.head(MAX_FILAS), 4, f"Causa{i}{lado}")
    return _bytes(wb)
