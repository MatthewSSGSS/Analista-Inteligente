"""Excel del informe «📍 Cómo vamos» (core/como_vamos.py), listo para enviar.

Hojas:
- **Cómo vamos**: corte, cifras del mes contra la meta y lo esperado a hoy,
  lo que dice en palabras y la tabla por la dimensión elegida con semáforo.
- **Cómo van las metas**: cumplimiento por mes (el en curso, el último
  cerrado, el acumulado del año), meses cumplidos y racha, con un gráfico.
- **Cómo se armó** (si vino de varios archivos): qué se entendió de cada
  archivo, cómo se cruzó y lo que no cruzó.
- **Base consolidada** (si vino de varios archivos y no es enorme).

Cada tabla es una Tabla de Excel (con filtros) con nombre y encabezados
únicos: si no, Excel «repara» el libro y las borra.
"""
from __future__ import annotations

import io
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

from core.como_vamos import AL_DIA, ATRASADO, CERCA, MODOS
from core.consolidar import COLUMNA_ARCHIVO, ETIQUETA_ROL
from core.idioma import fecha_corta, idioma, t as traducir
from ui.report_excel import _encabezados_unicos, _formato_fecha

_TINTA = "0F172A"
_GRIS = "64748B"
_CAB = PatternFill("solid", fgColor="1E293B")
_SUAVE = PatternFill("solid", fgColor="F1F5F9")
_VERDE = PatternFill("solid", fgColor="DCFCE7")
_AMBAR = PatternFill("solid", fgColor="FEF3C7")
_ROJO = PatternFill("solid", fgColor="FEE2E2")
_MAX_FILAS_BASE = 200_000


def _limpio(texto) -> str:
    return re.sub(r"\*\*", "", str(texto))


def _titulo(ws, fila: int, texto: str, sub: str = "") -> int:
    ws.cell(row=fila, column=2, value=texto).font = Font(size=18, bold=True, color=_TINTA)
    if sub:
        ws.cell(row=fila + 1, column=2, value=sub).font = Font(size=10.5, color=_GRIS)
        return fila + 3
    return fila + 2


def _frases(ws, fila: int, frases: list[str], ancho: int = 9) -> int:
    ws.cell(row=fila, column=2, value=traducir("QUÉ DICE")).font = Font(size=9, bold=True, color=_GRIS)
    fila += 1
    for f in frases:
        c = ws.cell(row=fila, column=2, value="•  " + _limpio(f))
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=1 + ancho)
        ws.row_dimensions[fila].height = 15 * max(1, min(4, len(c.value) // 120 + 1))
        fila += 1
    return fila + 1


def _tabla(ws, fila: int, df: pd.DataFrame, nombre: str, formatos: dict, usados: set,
           rotulos=None) -> tuple[int, int]:
    """Escribe `df` desde la columna B como Tabla de Excel. Devuelve (fila del encabezado, última fila)."""
    cab = fila
    encabezados = _encabezados_unicos(rotulos if rotulos is not None else df.columns)
    for j, col in enumerate(encabezados, start=2):
        c = ws.cell(row=cab, column=j, value=col)
        c.data_type = "s"
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = _CAB
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, (_, r) in enumerate(df.iterrows(), start=cab + 1):
        for j, col in enumerate(df.columns, start=2):
            v = r[col]
            if v is None or (isinstance(v, float) and pd.isna(v)):
                v = None
            elif hasattr(v, "item"):
                v = v.item()
            c = ws.cell(row=i, column=j, value=v)
            if isinstance(v, str) and v.startswith("="):
                c.data_type = "s"
            if col in formatos:
                c.number_format = formatos[col]
    ultima = cab + max(len(df), 1)
    if len(df):
        base = re.sub(r"[^A-Za-z0-9]", "", traducir(nombre)) or traducir("Tabla")
        n, i = base, 2
        while n.lower() in usados:
            n, i = f"{base}{i}", i + 1
        usados.add(n.lower())
        ref = f"B{cab}:{get_column_letter(1 + len(df.columns))}{ultima}"
        t = Table(displayName=n, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
        ws.add_table(t)
    ws.row_dimensions[cab].height = 30
    return cab, ultima


def _semaforo(ws, columna: int, desde: int, hasta: int) -> None:
    letra = get_column_letter(columna)
    rango = f"{letra}{desde}:{letra}{hasta}"
    for estado, relleno in ((AL_DIA, _VERDE), (CERCA, _AMBAR), (ATRASADO, _ROJO)):
        texto = traducir(estado)
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=[f'"{texto}"'], fill=relleno))


def _barras(ws, columna: int, desde: int, hasta: int, color: str = "60A5FA") -> None:
    letra = get_column_letter(columna)
    ws.conditional_formatting.add(f"{letra}{desde}:{letra}{hasta}",
                                  DataBarRule(start_type="num", start_value=0, end_type="max", color=color))


def _anchos(ws, anchos: dict) -> None:
    ws.column_dimensions["A"].width = 2
    for letra, w in anchos.items():
        ws.column_dimensions[letra].width = w


def _tabla_como_vamos(cv: dict) -> pd.DataFrame:
    pdim = cv.get("por_dim")
    if pdim is None or not len(pdim):
        return pd.DataFrame()
    t = cv["total"]
    filas = pd.concat([pdim, pd.DataFrame([{**t, "nombre": "Total"}])], ignore_index=True)
    salida = pd.DataFrame({
        cv["dim"]: filas["nombre"].astype(str),
        "Llevamos": filas["real"],
        "Meta del mes": filas["meta"],
        "Cumplimiento": filas["cumplimiento"],
        "Debería llevar": filas["deberia"],
        "Diferencia": filas["diferencia"],
        "Cierre proyectado": filas["proyeccion"],
        "Cumplimiento proyectado": filas["cumplimiento_proyectado"],
        "Falta": filas["falta"],
        "Falta por día": filas["por_dia"],
        "Mes anterior (mismo corte)": filas["anterior"],
        "Variación": filas["var_anterior"],
        "Estado": filas["estado"],
    })
    if not cv["hay_meta"] or not cv["meta_por_dim"]:
        salida = salida.drop(columns=["Meta del mes", "Cumplimiento", "Debería llevar", "Diferencia",
                                      "Cumplimiento proyectado", "Falta", "Falta por día", "Estado"])
    return salida


def _tabla_metas(tm: dict) -> pd.DataFrame:
    t = tm["tabla"]
    c = tm["corte"]
    uc = tm.get("ultimo_cerrado")
    mes = c["mes"].strftime("%m/%Y")
    columnas = [
        (tm["dim"] or traducir("Total"), t["nombre"].astype(str), None),
        (traducir("Meta {periodo}", periodo=mes), t["meta_mes"], "#,##0"),
        (traducir("Real {periodo}", periodo=mes), t["real_mes"], "#,##0"),
        (traducir("Cumplimiento {periodo}", periodo=mes), t["cumplimiento_mes"], "0%"),
    ]
    if uc is not None and uc != c["mes"]:
        columnas.append((traducir("Cumplimiento {periodo}", periodo=uc.strftime("%m/%Y")),
                         t["cumplimiento_cerrado"], "0%"))
    anio = c["mes"].year
    columnas.extend([
        (traducir("Real {periodo}", periodo=anio), t["real_anio"], "#,##0"),
        (traducir("Meta a la fecha"), t["meta_anio_a_la_fecha"], "#,##0"),
        (traducir("Cumplimiento {periodo}", periodo=anio), t["cumplimiento_anio"], "0%"),
        (traducir("Meses cumplidos"), [
            traducir("{cantidad} de {total}", cantidad=a, total=b)
            for a, b in zip(t["meses_cumplidos"], t["meses_con_meta"])
        ], None),
        (traducir("Racha"), [
            "" if s is None else traducir("{n} cumpliendo" if s else "{n} sin cumplir", n=n)
            for n, s in zip(t["racha"], t["racha_cumple"])
        ], None),
    ])
    cabeceras = _encabezados_unicos(nombre for nombre, _, _ in columnas)
    salida = pd.DataFrame({nombre: columna for nombre, (_, columna, _) in zip(cabeceras, columnas)})
    formatos = {nombre: formato for nombre, (_, _, formato) in zip(cabeceras, columnas) if formato}
    return salida, formatos


def build_como_vamos_excel(cv: dict, tm: dict | None, metrica: str, origen: str, res: dict | None = None) -> bytes:
    wb = Workbook()
    usados: set = set()
    ws = wb.active
    ws.title = traducir("Cómo vamos")
    ws.sheet_view.showGridLines = False
    c, r, t = cv["corte"], cv["ritmo"], cv["total"]
    fila = _titulo(ws, 2, traducir("¿Cómo vamos? · {metrica}", metrica=metrica),
                   traducir("Corte: {corte} · {origen} · ritmo esperado: {ritmo}",
                            corte=c["texto"], origen=origen, ritmo=traducir(MODOS.get(r["modo"], r["como"]))))
    tarjetas = [("Llevamos", t["real"], "#,##0"), ("Meta del mes", t["meta"], "#,##0"),
                ("Cumplimiento", t["cumplimiento"], "0%"), ("Debería llevar hoy", r["parte"] if t["meta"] else None, "0%"),
                ("Cierre proyectado", t["proyeccion"], "#,##0"), ("Falta", t["falta"], "#,##0"),
                ("Falta por día", t["por_dia"], "#,##0"), ("vs mes anterior", t["var_anterior"], "+0%;-0%;0%")]
    tarjetas = [x for x in tarjetas if x[1] is not None]
    for j, (et, v, fmt) in enumerate(tarjetas):
        col = 2 + j
        a = ws.cell(row=fila, column=col, value=traducir(et))
        a.font = Font(size=9, bold=True, color=_GRIS)
        a.fill = _SUAVE
        b = ws.cell(row=fila + 1, column=col, value=float(v))
        b.font = Font(size=14, bold=True, color=_TINTA)
        b.number_format = fmt
        b.fill = _SUAVE
    fila += 3
    fila = _frases(ws, fila, cv["frases"], ancho=max(8, len(tarjetas)))
    tabla = _tabla_como_vamos(cv)
    if len(tabla):
        titulo = traducir("POR {dimension}", dimension=str(cv["dim"]).upper())
        ws.cell(row=fila, column=2, value=titulo).font = Font(size=9, bold=True, color=_GRIS)
        fila += 1
        fmts = {k: "#,##0" for k in tabla.columns if k not in ("Cumplimiento", "Cumplimiento proyectado", "Variación",
                                                                  "Estado", cv["dim"])}
        fmts.update({"Cumplimiento": "0%", "Cumplimiento proyectado": "0%", "Variación": "+0%;-0%;0%"})
        if "Estado" in tabla:
            tabla["Estado"] = tabla["Estado"].map(lambda v: traducir(v) if isinstance(v, str) else v)
        rotulos = [x if x == cv["dim"] else traducir(x) for x in tabla.columns]
        cab, ultima = _tabla(ws, fila, tabla, "ComoVamos", fmts, usados, rotulos)
        cols = list(tabla.columns)
        if "Estado" in cols:
            _semaforo(ws, 2 + cols.index("Estado"), cab + 1, ultima)
        if "Cumplimiento" in cols:
            _barras(ws, 2 + cols.index("Cumplimiento"), cab + 1, ultima - 1)
        for j in range(2, 2 + len(cols)):
            ws.cell(row=ultima, column=j).font = Font(bold=True)
    _anchos(ws, {get_column_letter(j): 16 for j in range(2, 16)})
    ws.column_dimensions["B"].width = 26

    if tm:
        ws2 = wb.create_sheet(traducir("Cómo van las metas"))
        ws2.sheet_view.showGridLines = False
        f2 = _titulo(ws2, 2, traducir("¿Cómo van las metas? · {metrica}", metrica=metrica),
                     traducir("Corte: {corte} · {origen}", corte=c["texto"], origen=origen))
        f2 = _frases(ws2, f2, tm["frases"], ancho=9)
        tabla, fmts = _tabla_metas(tm)
        cab, ultima = _tabla(ws2, f2, tabla, "Metas", fmts, usados)
        for k, formato in fmts.items():
            if formato != "0%":
                continue
            letra = get_column_letter(2 + list(tabla.columns).index(k))
            rango = f"{letra}{cab + 1}:{letra}{ultima}"
            ws2.conditional_formatting.add(rango, CellIsRule(operator="greaterThanOrEqual", formula=["1"], fill=_VERDE))
            ws2.conditional_formatting.add(rango, CellIsRule(operator="lessThan", formula=["0.9"], fill=_ROJO))
        f2 = ultima + 3
        mens = tm["mensual"].copy()
        mensual = pd.DataFrame({
            "Mes": [p.strftime("%m/%Y") for p in mens["_mes"]],
            "Real": mens["real"], "Meta": mens["meta"], "Cumplimiento": mens["cumplimiento"],
            "Cumplieron": [traducir("{cantidad} de {total}", cantidad=int(a), total=int(b))
                           for a, b in zip(mens["cumplen"], mens["con_meta"])],
        })
        if not tm["dim"]:
            mensual = mensual.drop(columns=["Cumplieron"])
        ws2.cell(row=f2, column=2, value=traducir("MES A MES")).font = Font(size=9, bold=True, color=_GRIS)
        fmts_mes = {"Real": "#,##0", "Meta": "#,##0", "Cumplimiento": "0%"}
        cab, ultima = _tabla(ws2, f2 + 1, mensual, "MetasMensual", fmts_mes, usados, map(traducir, mensual.columns))
        if len(mensual) >= 2:
            # Barras de lo real contra la meta, mes a mes (el cumplimiento está en la tabla).
            g = BarChart()
            g.title = traducir("{metrica}: real contra meta", metrica=metrica)
            g.y_axis.number_format = "#,##0"
            g.y_axis.delete = False
            g.x_axis.delete = False
            g.add_data(Reference(ws2, min_col=3, max_col=4, min_row=cab, max_row=ultima), titles_from_data=True)
            g.set_categories(Reference(ws2, min_col=2, min_row=cab + 1, max_row=ultima))
            g.legend.position = "t"
            g.height, g.width = 7.5, 16
            ws2.add_chart(g, f"B{ultima + 2}")
        _anchos(ws2, {get_column_letter(j): 15 for j in range(2, 14)})
        ws2.column_dimensions["B"].width = 26

    if res:
        ws3 = wb.create_sheet(traducir("Cómo se armó"))
        ws3.sheet_view.showGridLines = False
        f3 = _titulo(ws3, 2, traducir("Cómo se armó la base"),
                     traducir("{cantidad} archivo(s) unidos", cantidad=len(res.get("archivos") or [])))
        inv = pd.DataFrame([{"Archivo / hoja": x["id"], "Qué es": x["rol"], "Por qué": x["motivo"], "Filas": x["filas"],
                             "Periodo del nombre": (fecha_corta(x["periodo"][0]) if x.get("periodo") else "")}
                            for x in res["tablas"]])
        if idioma() == "en" and not inv.empty:
            inv["Qué es"] = inv["Qué es"].map(lambda codigo: traducir(ETIQUETA_ROL.get(codigo, codigo)))
            inv["Por qué"] = inv["Por qué"].map(str)
        cab, ultima = _tabla(ws3, f3, inv, "Archivos", {"Filas": "#,##0"}, usados, map(traducir, inv.columns))
        f3 = ultima + 2
        if res.get("cruces"):
            cr = pd.DataFrame([{"Maestro": x["maestro"], "Columna de la base": x["columna_base"],
                                "Llave del maestro": x["llave"], "Cobertura": x["cobertura"],
                                "Filas sin cruce": x["filas_sin"],
                                "Valores sin cruce": ", ".join(str(k) for k, _ in x["sin_cruce"][:15]),
                                "Columnas agregadas": ", ".join(x["agregadas"])} for x in res["cruces"]])
            fmts_cruce = {"Cobertura": "0%", "Filas sin cruce": "#,##0"}
            cab, ultima = _tabla(ws3, f3, cr, "Cruces", fmts_cruce, usados, map(traducir, cr.columns))
            f3 = ultima + 2
        encabezado = traducir("LO QUE SE HIZO Y LO QUE HAY QUE REVISAR")
        ws3.cell(row=f3, column=2, value=encabezado).font = Font(size=9, bold=True, color=_GRIS)
        for i, a in enumerate(res.get("avisos") or [], start=f3 + 1):
            c_ = ws3.cell(row=i, column=2, value="•  " + _limpio(a))
            c_.alignment = Alignment(wrap_text=True, vertical="top")
            ws3.merge_cells(start_row=i, start_column=2, end_row=i, end_column=8)
            ws3.row_dimensions[i].height = 15 * max(1, min(4, len(c_.value) // 110 + 1))
        _anchos(ws3, {"B": 40, "C": 22, "D": 48, "E": 12, "F": 16, "G": 30, "H": 30})

        base = res.get("base")
        if isinstance(base, pd.DataFrame) and 0 < len(base) <= _MAX_FILAS_BASE:
            ws4 = wb.create_sheet(traducir("Base consolidada"))
            datos = base.copy()
            for col in datos.columns:
                if pd.api.types.is_datetime64_any_dtype(datos[col]):
                    datos[col] = datos[col].dt.tz_localize(None) if getattr(datos[col].dt, "tz", None) else datos[col]
            rotulos = [traducir(x) if x == COLUMNA_ARCHIVO else str(x) for x in datos.columns]
            ws4.append(_encabezados_unicos(rotulos))
            for celda in ws4[1]:
                celda.data_type = "s"
            for fila_ in datos.itertuples(index=False):
                valores = [None if (isinstance(v, float) and pd.isna(v)) or v is pd.NA or v is pd.NaT
                           else (v.item() if hasattr(v, "item") else v) for v in fila_]
                ws4.append(valores)
                if any(isinstance(v, str) and v.startswith("=") for v in valores):
                    # Un texto que empieza por «=» no es una fórmula (Excel mostraría #NOMBRE?).
                    for celda in ws4[ws4.max_row]:
                        if isinstance(celda.value, str) and celda.value.startswith("="):
                            celda.data_type = "s"
            ref = f"A1:{get_column_letter(len(datos.columns))}{len(datos) + 1}"
            tb = Table(displayName=traducir("BaseConsolidada"), ref=ref)
            tb.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
            ws4.add_table(tb)
            for j, col in enumerate(datos.columns, start=1):
                ws4.column_dimensions[get_column_letter(j)].width = max(10, min(32, len(str(col)) + 4))
                if pd.api.types.is_datetime64_any_dtype(datos[col]):
                    for celda in ws4.iter_rows(min_row=2, min_col=j, max_col=j):
                        celda[0].number_format = _formato_fecha()
            ws4.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
