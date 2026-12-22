"""Comprueba la lectura de los archivos serializados con datos exclusivamente sintéticos."""
import io
import zipfile

import openpyxl

from clientes_datos import libro as clientes
from consola_test import _unidos
from core.dashboard_engine import build_dashboard
from core.profile import profile_sheet
from rendimiento_datos import libro
from ui.components.colores import informe_en_color
from ui.report_excel import build_excel_report


def check(texto, condicion):
    if not condicion:
        raise AssertionError(texto)
    print("OK", texto)


def argumentos(item, nombre="Ventas", valor=False):
    df, perfil = item["processed"], item["profile"]
    if valor:
        perfil = dict(perfil, schema=dict(perfil["schema"], metrica_preferida="Valor"))
    return df, perfil["schema"], build_dashboard(df, perfil), "Ventas.xlsx", nombre


def escenarios():
    item = libro(800)["sheets"]["Ventas"]
    df = item["processed"]
    yield "automático", argumentos(item), None
    yield "sin meta", argumentos(profile_sheet(df.drop(columns="Meta")), valor=True), None
    yield "catálogo", argumentos(profile_sheet(df[["Producto", "Categoría", "Unidades"]])), None
    yield "un mes", argumentos(profile_sheet(df[df.Fecha.dt.to_period("M") == "2026-01"]), valor=True), None
    yield "clientes", argumentos(clientes()["sheets"]["Ventas"]), None
    wb, _ = _unidos()
    yield "externas", argumentos(wb["sheets"]["Consolidado"], "Consolidado"), wb


def abrir(datos):
    return openpyxl.load_workbook(io.BytesIO(datos))


def main():
    args = argumentos(libro(8000)["sheets"]["Ventas"], valor=True)
    with informe_en_color("#dc2626"):
        datos = build_excel_report(*args)
    wb = abrir(datos)
    inicio = wb.active
    enlaces = {c.hyperlink.target for fila in inicio for c in fila if c.hyperlink}
    check("Inicio con índice completo", inicio.title == "Inicio" and len(inicio._charts) == 2
          and enlaces == {f"#'{h}'!A1" for h in wb.sheetnames[1:]})
    check("tarjetas en español", inicio["B6"].value == "173,2 M" and inicio["B6"].font.color.rgb.endswith("DC2626"))
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        check("color del gráfico", b"DC2626" in z.read("xl/charts/chart1.xml"))
        check("barras sólidas", any(b'gradient="0"' in z.read(n) for n in z.namelist() if "worksheets/sheet" in n))
    from core.anio_vs_anio import comparar_tabla
    from core.contexto import metas_de
    df, schema = args[:2]
    metas, _ = metas_de(df, schema, "Valor")
    aa = comparar_tabla(df, schema, "Valor", metas)
    h = wb["Año contra año"]
    fila = next(f for f in h.values if any(isinstance(c, str) and c.startswith("Acum. a ") for c in f))
    check("acumulado del año igual al motor",
          abs(fila[3] - aa["acumulado"]["real"]) < 1e-6 and
          abs(fila[4] - aa["acumulado"]["cumpl"]) < 1e-9)
    check("tres gráficos nativos independientes", len(h._charts) == 3 and
          all(len(c._charts) == 1 for c in h._charts))
    h = wb["Tendencia"]
    check("meta una vez por asesor", h["G21"].value == 419500000)
    nota = " ".join(str(c.value) for fila in h.iter_rows(min_row=23, max_row=26) for c in fila if c.value)
    check("corte sin variación ni semáforo", h["B22"].value == "feb 2026*" and "va a medias" in nota
          and "día 17" in nota and h["E22"].value is None
          and all("E22" not in regla.sqref and "H22" not in regla.sqref for regla in h.conditional_formatting))
    check("meta en línea y corte diferenciado", len(h._charts[0]._charts) == 2 and h._charts[0].series[0].dPt)
    h = wb["Por Asesor"]
    check("puesto por meta propia", h["C9"].value == "Asesor 20"
          and abs(h["F9"].value - 12693078 / 10550000) < 1e-10
          and h["J9"].value == "● Bien" and h["J9"].font.color.rgb.endswith("0F7A4E"))
    check("alto uniforme", len({h.row_dimensions[i].height for i in range(9, 49)}) == 1)
    check("fichas con meta", wb["Fichas"]["P11"].value and wb["Fichas"]["Q11"].value)
    plan = str(list(wb["Plan de acción"].values))
    check("calidad separada", "atípicos" not in plan and "Identificador repetido" not in plan
          and "Responsable de Región 4" in plan)
    for nombre, args, libro_fuente in escenarios():
        wb = abrir(build_excel_report(*args, workbook=libro_fuente))
        check(nombre, wb.active.title == "Inicio" and wb["Datos"].max_row == len(args[0]) + 1)
        if nombre == "externas":
            check("meta del otro archivo en tendencia", "Cumplimiento" in list(wb["Tendencia"].values)[7])
        if nombre == "sin meta":
            check("sin columnas vacías de meta", "Cumplimiento del mes" not in str(list(wb["Fichas"].values)))
            h = wb["Por Asesor"]
            check("historia propia", h["E9"].value >= h["E10"].value and "mes anterior" in h["I9"].value)


if __name__ == "__main__":
    main()
