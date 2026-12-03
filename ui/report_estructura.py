"""Informe Excel de la Estructura comercial (Fase 4): la estructura nivel por nivel, lista para enviar.

- **Resumen**: el total contra la meta y contra lo que debería llevar hoy, y por cada nivel cuántos van al día,
  algo atrasados y atrasados.
- **Una hoja por nivel** (Región, Jefe, Supervisor, Agente, PDV): real, meta (declarada o suma de los de abajo),
  cumplimiento, lo que debería llevar hoy, proyección al cierre, faltante y por día, presupuesto, lo compartido
  y el puesto entre TODOS los del nivel, con el semáforo. Del que va peor al que va mejor.
- **Metas sugeridas**: el reparto de la meta de cada nivel según el potencial (core/estructura.metas_sugeridas).
- **Lo que no cruzó**: los avisos del cruce.

Las cifras salen del mismo motor que la vista «🏢 Estructura» (core/estructura.py). Usa las piezas de estilo
del Excel principal (ui/report_excel.py) para verse igual.
"""
from __future__ import annotations

import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from core import estructura as E
from ui.report_excel import (ESTADO, FMT_ENTERO, FMT_PCT, MARCA, TINTA, _cumplimiento_condicional, _hoja, _nota,
                             _seccion, _tabla, _texto, _etiquetas_con_su_formato)

_TONO = {"🟢": "bueno", "🟡": "medio", "🔴": "malo"}


def _columnas_nivel(resumen: pd.DataFrame, nivel: str, c) -> tuple[list, list, dict]:
    col = E.columna(nivel)
    enc = [E.ETIQUETAS[nivel], "Estado", "Real"]
    claves = [col, "Estado", "Real"]
    fmt = {2: FMT_ENTERO}
    if resumen["Meta"].notna().any():
        enc += ["Meta", "Origen de la meta", "Cumplimiento"]
        claves += ["Meta", "Origen meta", "Cumplimiento"]
        fmt.update({3: FMT_ENTERO, 5: FMT_PCT})
        if c:
            for titulo, clave, f in (("Debería llevar hoy", "Esperado hoy", FMT_ENTERO),
                                     ("Proyección al cierre", "Proyección cierre", FMT_ENTERO),
                                     ("Cumplimiento proyectado", "Cumplimiento proyectado", FMT_PCT)):
                fmt[len(enc)] = f
                enc.append(titulo)
                claves.append(clave)
        fmt[len(enc)] = FMT_ENTERO
        enc.append("Faltante")
        claves.append("Faltante")
        if c and "Faltante por día" in resumen:
            fmt[len(enc)] = FMT_ENTERO
            enc.append("Falta por día")
            claves.append("Faltante por día")
    if resumen["Presupuesto"].notna().any():
        fmt[len(enc)] = FMT_ENTERO
        enc.append("Presupuesto")
        claves.append("Presupuesto")
    if (resumen["Compartido"] > 0).any():
        fmt[len(enc)] = FMT_ENTERO
        enc.append("Compartido con otro superior")
        claves.append("Compartido")
    enc.append(f"Puesto (de {int(resumen['De'].max())})")
    claves.append("Puesto")
    return enc, claves, fmt


def build_estructura_excel(tabla: pd.DataFrame, res: dict, medida) -> bytes:
    wb = Workbook()
    portada = wb.active
    portada.title = "Resumen"
    portada.sheet_view.showGridLines = False
    portada.column_dimensions["A"].width = 2
    for col, w in zip("BCDEFGH", (26, 14, 14, 14, 16, 14, 14)):
        portada.column_dimensions[col].width = w
    niveles = [n for n in res["niveles"] if E.columna(n) in tabla.columns]
    c = E.corte(tabla, res, medida)
    real, meta = E.total_real(tabla, res, medida, c), E.meta_total(tabla, res)
    t = portada.cell(row=2, column=2, value="Estructura comercial · " + " › ".join(E.ETIQUETAS[n] for n in niveles))
    t.font = Font(size=16, bold=True, color=TINTA)
    sub = f"{len(res.get('archivos') or [])} archivos cruzados"
    if c:
        sub += f" · datos al {c['fecha']:%d/%m/%Y} (día {c['dia']} de {c['dias_mes']})"
    portada.cell(row=3, column=2, value=sub).font = Font(size=10, italic=True, color="5B6473")
    fila = 5
    datos = [("Real" + (f" ({medida})" if medida else ""), real, FMT_ENTERO), ("Meta", meta, FMT_ENTERO)]
    if real is not None and meta:
        datos.append(("Cumplimiento", real / meta, FMT_PCT))
        if c:
            datos.append(("Lo normal a hoy (días del mes)", c["esperado"], FMT_PCT))
    for titulo, valor, fmt in datos:
        portada.cell(row=fila, column=2, value=titulo).font = Font(bold=True, color=TINTA)
        celda = portada.cell(row=fila, column=3, value=valor)
        celda.number_format = fmt
        celda.font = Font(size=13, bold=True, color=TINTA)
        fila += 1
    fila += 1
    fila = _seccion(portada, fila, "Cómo va cada nivel", "Del total de cada nivel, cuántos van al día, algo atrasados y "
                    "atrasados frente a lo que deberían llevar hoy. El detalle de cada uno, en su hoja.", ancho=6)
    filas = []
    resumenes = {}
    for n in niveles:
        r = E.resumen_por_nivel(tabla, res, n, medida, c)
        resumenes[n] = r
        if r.empty:
            continue
        e = r["Estado"].astype(str)
        filas.append([E.PLURALES[n].capitalize(), len(r), int(e.str.startswith("🟢").sum()), int(e.str.startswith("🟡").sum()),
                      int(e.str.startswith("🔴").sum()), int(e.str.startswith("⚪").sum())])
    _tabla(portada, fila, ["Nivel", "Cuántos", "Al día", "Algo atrasados", "Atrasados", "Sin meta"], filas,
           anchos={0: 26, 1: 14, 2: 14, 3: 16, 4: 14, 5: 14})

    for n in niveles:
        r = resumenes.get(n)
        if r is None or r.empty:
            continue
        orden = r.sort_values(["Cumplimiento", "Real"], ascending=[True, True], na_position="last")
        ws = _hoja(wb, E.PLURALES[n].capitalize(), f"{E.PLURALES[n].capitalize()} · del que va peor al que va mejor",
                   f"{len(r)} {E.PLURALES[n]} · el puesto es entre todos los del nivel", color=MARCA, ancho=12)
        enc, claves, fmt = _columnas_nivel(orden, n, c)
        valores = []
        for _, x in orden.iterrows():
            fila_v = []
            for k in claves:
                v = x.get(k)
                fila_v.append(None if v is None or (isinstance(v, float) and pd.isna(v)) else
                              (_texto(v) if isinstance(v, str) else (int(v) if k == "Puesto" else float(v) if
                                                                     isinstance(v, (int, float)) else _texto(v))))
            valores.append(fila_v)
        anchos = {i: 14 for i in range(len(enc))}
        anchos[0], anchos[1] = 30, 16
        cab, ultima = _tabla(ws, 5, enc, valores, fmt, anchos)
        for i in range(cab + 1, ultima + 1):
            celda = ws.cell(row=i, column=3)
            tono = _TONO.get(str(celda.value or "")[:1])
            if tono:
                color, fondo = ESTADO[tono]
                celda.font = Font(bold=True, color=color)
                celda.fill = PatternFill("solid", fgColor=fondo)
        for j, k in enumerate(claves):
            if k in ("Cumplimiento", "Cumplimiento proyectado") and ultima > cab:
                letra = ws.cell(row=cab, column=2 + j).column_letter
                _cumplimiento_condicional(ws, f"{letra}{cab + 1}:{letra}{ultima}")

    ws = _hoja(wb, "Metas sugeridas", "Metas sugeridas según el potencial de cada uno",
               "Cada nivel reparte su meta actual entre sus miembros, por lo que han vendido, sus puntos de venta y la "
               "población de sus municipios", color=MARCA, ancho=10)
    fila = 5
    hubo = False
    for n in niveles[1:]:
        r = E.metas_sugeridas(tabla, res, n, medida)
        if not r:
            continue
        hubo = True
        fila = _seccion(ws, fila, E.PLURALES[n].capitalize(), " ".join(x.replace("**", "") for x in r["texto"]), ancho=9)
        t = r["tabla"]
        fmts = {i: (FMT_PCT if col == "Parte del potencial" else FMT_ENTERO) for i, col in enumerate(t.columns)
                if col not in (E.ETIQUETAS[n], "Lectura")}
        filas_t = [[(None if isinstance(v, float) and pd.isna(v) else (float(v) if isinstance(v, (int, float)) else
                                                                     _texto(v))) for v in x] for x in t.itertuples(index=False)]
        _cab, ultima = _tabla(ws, fila, list(t.columns), filas_t, fmts, {0: 28, len(t.columns) - 1: 36},
                              envolver={len(t.columns) - 1})
        fila = ultima + 3
    if not hubo:
        _nota(ws, 5, "No hay con qué repartir: hacen falta al menos dos por nivel y un factor que los distinga.", 9)

    avisos = res.get("avisos") or []
    ws = _hoja(wb, "Lo que no cruzó", "Lo que no cruzó o no cuadra", f"{len(avisos)} aviso(s) del cruce", ancho=8)
    if avisos:
        _tabla(ws, 5, ["Tipo", "Qué pasa", "Ejemplos"],
               [[{"error": "🔴 Error", "aviso": "🟡 Aviso"}.get(a["tipo"], "ℹ️ Nota"), _texto(a["texto"]),
                 _texto(", ".join(str(e) for e in (a.get("ejemplos") or [])[:6]))] for a in avisos],
               anchos={0: 12, 1: 80, 2: 40}, envolver={1, 2})
    else:
        ws.cell(row=5, column=2, value="Todo cruzó: cada punto y cada persona quedó con su cadena de mando.").alignment = \
            Alignment(wrap_text=True)
    wb.active = 0
    salida = io.BytesIO()
    wb.save(salida)
    return _etiquetas_con_su_formato(salida.getvalue())
