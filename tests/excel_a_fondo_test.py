"""El Excel trae el análisis a fondo completo, con las mismas cifras que la app.

Antes el libro traía la portada, el plan, la tendencia y dos rankings: lo que un analista tenía que
rehacer a mano (quién dejó de registrar, quién cae más que el grupo, qué equipo cumple gracias a una
persona, cuánto del cambio es volumen y cuánto precio, cierre del año) no estaba. Aquí se arma un
libro con la base de historias conocidas de tests/profundo_test.py y se exige:

- que estén las hojas nuevas (A fondo, Indicadores, Por dimensión, Movimientos, Fichas, Volumen,
  precio y mezcla, Proyección, Calidad del dato, Diccionario) y en el índice de la portada;
- que cada historia aparezca donde debe (Pedro Pérez «Dejó de registrar» también en su ficha, Sofía
  Ruiz «cumple gracias a» Estrella Díaz, Ocaña cae, Luz Arias crece, «Tunjaa» avisada primero y
  sumada a Tunja en vez de contarse como otra ciudad: core/organizar.lectura_corregida);
- que las cifras del Excel sean las del cálculo a mano (mes, vs año pasado, celdas de la ficha,
  volumen + mezcla + precio = cambio, cierre del año = real + meses proyectados);
- que ningún texto quede como fórmula: «= Valledupar» en «Incluye» salía #NOMBRE? en Excel;
- que las Tablas de Excel (filtros) tengan nombre único y encabezados de texto únicos, o Excel
  «repara» el libro y las borra;
- que «Impacto por mes» no muestre el total del mes en un hallazgo de calidad (no es un impacto).

PYTHONPATH=. python tests/excel_a_fondo_test.py
"""
import importlib.util
import io
import logging
import warnings
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from core.dashboard_engine import build_dashboard
from core.profile import profile_sheet
from ui.report_excel import build_excel_report

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

HOJAS = ["A fondo", "Indicadores", "Por dimensión", "Movimientos", "Fichas", "Volumen, precio y mezcla",
         "Proyección", "Calidad del dato", "Diccionario"]


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _historias() -> pd.DataFrame:
    ruta = Path(__file__).with_name("profundo_test.py")
    spec = importlib.util.spec_from_file_location("profundo_test", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo._base_con_historias()


def _filas(ws, columna: int, valor) -> list[int]:
    return [r for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=columna).value == valor]


def _celda(ws, fila: int, encabezado: str, columna_ancla: int = 2):
    """Valor de `encabezado` en la fila `fila`: busca hacia arriba el encabezado de su tabla."""
    for r in range(fila - 1, 0, -1):
        for c in ws[r]:
            if c.value == encabezado:
                return ws.cell(row=fila, column=c.column).value
    raise KeyError(encabezado)


def _texto_hoja(ws) -> str:
    return " | ".join(str(c.value) for fila in ws.iter_rows() for c in fila if c.value is not None)


def main():
    item = profile_sheet(_historias(), {"sheet_name": "Ventas", "workbook_name": "historias.xlsx"})
    df, profile = item["processed"], item["profile"]
    dashboard = build_dashboard(df, profile)
    wb = load_workbook(io.BytesIO(build_excel_report(df, profile["schema"], dashboard, "historias.xlsx", "Ventas")))
    nombres = wb.sheetnames
    print("    ", nombres)

    for h in HOJAS:
        check(f"está la hoja «{h}»", h in nombres)
    portada = _texto_hoja(wb["Resumen"])
    check("y todas están en el índice de la portada", all(h in portada for h in HOJAS))
    check("las hojas de informe siguen sin inmovilizar paneles", all(wb[h].freeze_panes is None for h in HOJAS))

    # Historias, donde deben estar.
    af = wb["A fondo"]
    primera = _filas(af, 2, 1)[0]
    check("A fondo: primero la calidad del dato, con «Tunjaa»",
          _celda(af, primera, "Qué es") == "Calidad del dato" and "Tunjaa" in _celda(af, primera, "Por qué lo decimos"))
    check("y sin «impacto por mes» (no es plata en juego)",
          _celda(af, primera, "Impacto por mes (Ventas)") is None)
    texto_af = _texto_hoja(af)
    for frase in ("Pedro Pérez dejó de registrar", "Sofía Ruiz cumple la meta gracias a Estrella Díaz", "Ocaña",
                  "Luz Arias crece"):
        check(f"A fondo: «{frase}»", frase in texto_af)

    fichas = wb["Fichas"]
    pedro = _filas(fichas, 2, "Pedro Pérez")
    check("Fichas: Pedro Pérez marcado «Dejó de registrar»", pedro and _celda(fichas, pedro[0], "Señal") == "Dejó de registrar")
    estrella = _filas(fichas, 2, "Estrella Díaz")
    check("Fichas: Estrella Díaz «Sostiene a Sofía Ruiz»",
          estrella and "Sostiene a Sofía Ruiz" in str(_celda(fichas, estrella[0], "Señal")))

    pd_ = wb["Por dimensión"]
    check("Por dimensión: «Tunjaa» no es otra ciudad", not _filas(pd_, 3, "Tunjaa"))
    m_ = df["Fecha"].dt.to_period("M") == pd.Period("2026-10", "M")
    tunja = _filas(pd_, 3, "Tunja")[0]
    a_mano = float(df.loc[m_ & df["Ciudad"].isin(["Tunja", "Tunjaa"]), "Ventas"].sum())
    check("y sus ventas suman a Tunja (lectura corregida = cálculo a mano con las filas mal escritas)",
          abs(_celda(pd_, tunja, "oct 2026") - a_mano) < 1e-6)

    mov = _texto_hoja(wb["Movimientos"])
    check("Movimientos: Pedro Pérez en «Dejaron de registrar»", "Dejaron de registrar" in mov and "Pedro Pérez" in mov)
    check("Movimientos: Sofía Ruiz y quien la sostiene", "Sofía Ruiz" in mov and "Estrella Díaz" in mov)
    check("Movimientos: plurales en «Incluye»", "punto de venta;" not in mov and " 1 puntos" not in mov)

    # Cifras contra el cálculo a mano.
    m = df["Fecha"].dt.to_period("M")
    v = lambda mascara, col="Ventas": float(df.loc[mascara, col].sum())
    oct26, oct25 = pd.Period("2026-10", "M"), pd.Period("2025-10", "M")
    ind = wb["Indicadores"]
    f = _filas(ind, 2, "Ventas")[0]
    check("Indicadores: ventas de oct 2026 = suma a mano", abs(_celda(ind, f, "oct 2026") - v(m == oct26)) < 1e-6)
    check("Indicadores: vs oct 2025 = a mano",
          abs(_celda(ind, f, "vs oct 2025") - (v(m == oct26) / v(m == oct25) - 1)) < 1e-9)
    luz = _filas(fichas, 2, "Luz Arias")[0]
    a_mano = v((df["Asesor"] == "Luz Arias") & (m == pd.Period("2026-07", "M")))
    check("Fichas: el mes de una persona = suma a mano", abs(_celda(fichas, luz, "jul 2026") - a_mano) < 1e-6)

    mx = wb["Volumen, precio y mezcla"]
    partes = [_celda(mx, _filas(mx, 2, k)[0], "Valor") for k in ("Volumen", "Mezcla", "Precio")]
    cambio = _celda(mx, _filas(mx, 2, "Cambio total")[0], "Valor")
    check("Mezcla: volumen + mezcla + precio = cambio", abs(sum(partes) - cambio) < 1e-6)
    check("Mezcla: el cambio es oct-25 → oct-26", abs(cambio - (v(m == oct26) - v(m == oct25))) < 1e-6)

    pr = wb["Proyección"]
    cierre = [r for r in range(1, pr.max_row + 1) if str(pr.cell(row=r, column=2).value).startswith("Cierre del año 2026")]
    check("Proyección: hay cierre del año", bool(cierre))
    estimados = sum(pr.cell(row=r, column=3).value for r in range(1, cierre[0])
                    if str(pr.cell(row=r, column=2).value) in ("nov 2026", "dic 2026"))
    real = v((m.dt.year == 2026) & (m <= oct26))
    check("Proyección: cierre del año = real ene-oct + nov y dic proyectados",
          abs(_celda(pr, cierre[0], "Estimado") - (real + estimados)) < 1e-3)

    cal = _texto_hoja(wb["Calidad del dato"])
    check("Calidad del dato: «Tunjaa» con su arreglo", "Tunjaa" in cal and "Tunja" in cal)

    # Excel: nada de fórmulas por accidente, Tablas válidas.
    formulas = [(h, c.coordinate) for h in HOJAS for fila in wb[h].iter_rows() for c in fila if c.data_type == "f"]
    check("ningún texto de las hojas nuevas quedó como fórmula", not formulas)
    nombres_tabla = [t for ws in wb.worksheets for t in ws.tables]
    check("las Tablas de Excel tienen nombre único", len(nombres_tabla) == len({t.lower() for t in nombres_tabla}))
    for h in HOJAS:
        ws = wb[h]
        for nombre in ws.tables:
            cab = ws[ws.tables[nombre].ref][0]
            textos = [c.value for c in cab]
            if not (all(isinstance(t, str) and t for t in textos) and len(set(textos)) == len(textos)):
                raise AssertionError(f"{h} · {nombre}: encabezados de texto únicos ({textos})")
    check("y encabezados de texto únicos", True)
    check("la hoja Datos sigue teniendo su única tabla", len(wb["Datos"].tables) == 1)

    # Sin fechas: no hay comparaciones, pero el libro se arma con su diccionario y su calidad.
    sin_fecha = profile_sheet(pd.DataFrame({"Ciudad": ["Cali", "Pasto"] * 50, "Ventas": range(100)}),
                              {"sheet_name": "S", "workbook_name": "s.xlsx"})
    d2 = build_dashboard(sin_fecha["processed"], sin_fecha["profile"])
    wb2 = load_workbook(io.BytesIO(build_excel_report(sin_fecha["processed"], sin_fecha["profile"]["schema"], d2,
                                                      "s.xlsx", "S")))
    check("sin fechas: no inventa Movimientos ni Proyección",
          "Movimientos" not in wb2.sheetnames and "Proyección" not in wb2.sheetnames)
    check("sin fechas: sí trae el Diccionario", "Diccionario" in wb2.sheetnames)
    print("\nExcel con el análisis a fondo: todo OK.")


if __name__ == "__main__":
    main()
