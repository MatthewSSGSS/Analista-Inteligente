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
from openpyxl.worksheet.hyperlink import Hyperlink

from core import estructura as E
from core.idioma import fecha_corta, idioma, t as traducir
from core.consolidar import SIN_CRUCE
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
        claves += ["Meta", "Origen meta", "Cumplimiento"]  # idioma: no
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
    enc.append(traducir('Puesto (de {valor1})', valor1=int(resumen['De'].max())))
    claves.append("Puesto")
    return [traducir(x) for x in enc[:-1]] + enc[-1:], claves, fmt


def build_estructura_excel(tabla: pd.DataFrame, res: dict, medida) -> bytes:
    wb = Workbook()
    portada = wb.active
    portada.title = traducir('Resumen')
    portada.sheet_view.showGridLines = False
    portada.column_dimensions["A"].width = 2
    for col, w in zip("BCDEFGH", (26, 14, 14, 14, 16, 14, 14)):
        portada.column_dimensions[col].width = w
    niveles = [n for n in res["niveles"] if E.columna(n) in tabla.columns]
    c = E.corte(tabla, res, medida)
    real, meta = E.total_real(tabla, res, medida, c), E.meta_total(tabla, res)
    cadena = " › ".join(traducir(E.ETIQUETAS[n]) for n in niveles)
    titulo = portada.cell(row=2, column=2, value=traducir("Estructura comercial · {cadena}", cadena=cadena))
    titulo.font = Font(size=16, bold=True, color=TINTA)
    sub = traducir('{valor1} archivos cruzados', valor1=len(res.get('archivos') or []))
    if c:
        sub += traducir(' · datos al {fecha} (día {dia} de {dias_mes})',
            fecha=fecha_corta(c['fecha']),
            dia=c['dia'],
            dias_mes=c['dias_mes'])
    portada.cell(row=3, column=2, value=sub).font = Font(size=10, italic=True, color="5B6473")
    fila = 5
    titulo_real = traducir("Real ({medida})", medida=medida) if medida else traducir("Real")
    datos = [(titulo_real, real, FMT_ENTERO), (traducir("Meta"), meta, FMT_ENTERO)]
    if real is not None and meta:
        datos.append((traducir('Cumplimiento'), real / meta, FMT_PCT))
        if c:
            datos.append((traducir('Lo normal a hoy (días del mes)'), c["esperado"], FMT_PCT))
    for titulo, valor, fmt in datos:
        portada.cell(row=fila, column=2, value=titulo).font = Font(bold=True, color=TINTA)
        celda = portada.cell(row=fila, column=3, value=valor)
        celda.number_format = fmt
        celda.font = Font(size=13, bold=True, color=TINTA)
        fila += 1
    fila += 1
    fila = _seccion(portada, fila, traducir('Cómo va cada nivel'), traducir(
        'Del total de cada nivel, cuántos van al día, algo atrasados y atrasados frente a lo que deberían '
        'llevar hoy. El detalle de cada uno, en su hoja.'), ancho=6)
    filas = []
    resumenes, filas_por_nivel = {}, {}
    for n in niveles:
        r = E.resumen_por_nivel(tabla, res, n, medida, c)
        resumenes[n] = r
        if r.empty:
            continue
        e = r["Estado"].astype(str)
        filas_por_nivel[n] = len(filas)
        filas.append([E.plural(n).capitalize(), len(r), int(e.str.startswith("🟢").sum()), int(e.str.startswith("🟡").sum()),
                      int(e.str.startswith("🔴").sum()), int(e.str.startswith("⚪").sum())])
    encabezados = ("Nivel", "Cuántos", "Al día", "Algo atrasados", "Atrasados", "Sin meta")
    cab_portada, _ = _tabla(portada, fila, [traducir(h) for h in encabezados], filas,
           anchos={0: 26, 1: 14, 2: 14, 3: 16, 4: 14, 5: 14})

    for n in niveles:
        r = resumenes.get(n)
        if r is None or r.empty:
            continue
        orden = r.sort_values(["Cumplimiento", "Real"], ascending=[True, True], na_position="last")
        plural = E.plural(n)
        ws = _hoja(wb, plural.capitalize(), traducir('{valor1} · del que va peor al que va mejor',
            valor1=plural.capitalize()),
                   traducir('{valor1} {valor2} · el puesto es entre todos los del nivel',
                       valor1=len(r),
                       valor2=plural), color=MARCA, ancho=12)
        if idioma() == "en":
            enlace = portada.cell(row=cab_portada + 1 + filas_por_nivel[n], column=2)
            hoja = ws.title.replace("'", "''")
            enlace.hyperlink = Hyperlink(ref=enlace.coordinate, location=f"'{hoja}'!B2")
            enlace.style = "Hyperlink"
        enc, claves, fmt = _columnas_nivel(orden, n, c)
        valores = []
        for _, x in orden.iterrows():
            fila_v = []
            for k in claves:
                v = x.get(k)
                if isinstance(v, str) and (k == "Estado" or v in (SIN_CRUCE, "declarada")):
                    v = traducir(v)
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

    ws = _hoja(wb, traducir('Metas sugeridas'), traducir('Metas sugeridas según el potencial de cada uno'),
               traducir(
                   'Cada nivel reparte su meta actual entre sus miembros, por lo que han vendido, sus '
                   'puntos de venta y la población de sus municipios'), color=MARCA, ancho=10)
    fila = 5
    hubo = False
    for n in niveles[1:]:
        r = E.metas_sugeridas(tabla, res, n, medida)
        if not r:
            continue
        hubo = True
        fila = _seccion(ws, fila, E.plural(n).capitalize(), " ".join(x.replace("**", "") for x in r["texto"]), ancho=9)
        t = r["tabla"]
        fmts = {i: (FMT_PCT if col == "Parte del potencial" else FMT_ENTERO) for i, col in enumerate(t.columns)
                if col not in (E.ETIQUETAS[n], "Lectura")}
        filas_t = [[(None if isinstance(v, float) and pd.isna(v) else (float(v) if isinstance(v, (int, float)) else
                                                                     _texto(v))) for v in x] for x in t.itertuples(index=False)]
        _cab, ultima = _tabla(ws, fila, [traducir(col) for col in t.columns], filas_t, fmts, {0: 28, len(t.columns) - 1: 36},
                              envolver={len(t.columns) - 1})
        fila = ultima + 3
    if not hubo:
        _nota(ws, 5, traducir('No hay con qué repartir: hacen falta al menos dos por nivel y un factor que los distinga.'), 9)

    avisos = res.get("avisos") or []
    ws = _hoja(wb, traducir('Lo que no cruzó'), traducir('Lo que no cruzó o no cuadra'), traducir('{valor1} aviso(s) del cruce',
        valor1=len(avisos)), ancho=8)
    if avisos:
        _tabla(ws, 5, [traducir('Tipo'), traducir('Qué pasa'), traducir('Ejemplos')],
               [[{"error": traducir('🔴 Error'), "aviso": traducir('🟡 Aviso')}.get(a["tipo"], traducir('ℹ️ Nota')), _texto(a["texto"]),
                 _texto(", ".join(str(e) for e in (a.get("ejemplos") or [])[:6]))] for a in avisos],
               anchos={0: 12, 1: 80, 2: 40}, envolver={1, 2})
    else:
        ws.cell(row=5, column=2, value=traducir('Todo cruzó: cada punto y cada persona quedó con su cadena de mando.')).alignment = \
            Alignment(wrap_text=True)
    wb.active = 0
    salida = io.BytesIO()
    wb.save(salida)
    return _etiquetas_con_su_formato(salida.getvalue())
