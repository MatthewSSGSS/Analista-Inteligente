"""Lecturas compartidas por las dos exportaciones y componentes del tablero de Excel."""
import re
from uuid import uuid4

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core.diagnostics import _fmt, miles
from core.inicio import tono_cumplimiento
from core.metas import caso
from ui.components.colores import tono as _en_color


def espanol(texto):
    """Normaliza las cifras cortas que vienen dentro de las frases de los motores."""
    s = str(texto or "").replace("**", "")
    s = re.sub(r"(?<=\d)\.(?=\d)", ",", s)
    s = re.sub(r"(?<=\d)K\b", " mil", s)
    return re.sub(r"(?<=\d)(M\b|%)", r" \1", s)


def ordenar(tabla):
    """Primero los comparables, con el puesto calculado antes de limitar la vista."""
    t = tabla.copy()
    t["referencia"] = t.get("cumplimiento_mes", float("nan"))
    historia = t.get("vs_mes_anterior")
    if historia is not None:
        t["referencia"] = t["referencia"].fillna(1 + historia)
    t = t.sort_values(["referencia", "segmento"], ascending=[False, True], na_position="last")
    t["posicion"] = t["referencia"].rank(method="first", ascending=False)
    return t


def separar_plan(plan, fondo, metas):
    """Presenta los casos cuantificados del motor y conserva aparte las comprobaciones del dato."""
    calidad, acciones = [], []
    for p in plan.get("planes", []):
        if re.search("identificador|atípico|duplicad|vacío|calidad del dato|repetid", p["titulo"], re.I):
            calidad.append(p)
        else:
            acciones.append(p)
    # Cuando el plan solo trae una pauta cualitativa de recuperación, mostrar los casos con
    # su objetivo del mes siguiente registrado, sin presentar la brecha como ingreso garantizado.
    cierre = (fondo.get("contexto") or {}).get("mes_b")
    if metas is not None and cierre is not None and not any(p.get("casos") for p in acciones):
        for info in fondo.get("dimensiones") or []:
            dim = info["dimension"]
            if dim not in metas or not info["suma"] or "cumplimiento_mes" not in info["tabla"]:
                continue
            objetivos = metas.loc[metas["_mes"] == cierre + 1].groupby(dim, observed=True)["Meta"].sum()
            tabla = info["tabla"].dropna(subset=["cumplimiento_mes"]).sort_values("cumplimiento_mes")
            casos = []
            for nombre in tabla["segmento"]:
                if nombre not in objetivos or nombre not in info["mensual"]:
                    continue
                c = caso(nombre, info["mensual"][nombre], objetivos[nombre], referencia="Meta del mes siguiente")
                if c["brecha"] > 0:
                    casos.append(c)
                if len(casos) == 3:
                    break
            if casos:
                acciones = [p for p in acciones if not re.search("meta|mediana|líder", p["titulo"], re.I)]
                acciones[:0] = [
                    dict(titulo=f"Recuperar la brecha de {c['nombre']}", estado="atencion", casos=[c],
                         pasos=["Acordar el aumento semanal y revisar el avance cada viernes."],
                         situacion=c["lectura"], medir="Avance frente a la meta mensual", impacto=c["brecha"])
                    for c in casos
                ]
                break
    return dict(plan, planes=acciones, calidad=calidad)


PERSONA_RE = re.compile(r"asesor|vendedor|agente|supervisor|jefe|gerente|ejecutiv|promotor|responsable|"
                        r"coordinador|lider|líder|director|encargad", re.I)


def personas_del_archivo(df, schema) -> set:
    """Los nombres de las columnas de personas (asesor, supervisor, jefe…): solo ellos pueden ser «quién»."""
    if df is None:
        return set()
    columnas = [c for c in df.columns if PERSONA_RE.search(str(c))]
    tipos = {x.get("column"): x.get("semantic_type") for x in (schema or {}).get("semantic", {}).get("columns", [])}
    columnas += [c for c, t in tipos.items() if t == "employee" and c in df.columns and c not in columnas]
    return {str(v).strip() for c in columnas for v in df[c].dropna().unique()}


def responsable(p, personas=None):
    """Quién responde por una acción. Una región o un producto no son una persona: «Responsable de Región 4».
    Nunca se inventa un nombre."""
    if p.get("responsable"):
        return p["responsable"]
    nombres = [str(c["nombre"]) for c in p.get("casos") or []][:3]
    if not nombres:
        return "Gerencia"
    if personas is not None and not all(n.strip() in personas for n in nombres):
        return "Responsable de " + ", ".join(nombres)
    return ", ".join(nombres)


def barras_solidas(datos):
    """Excel necesita la extensión x14 para gradient=0. Se conserva la regla base para otros lectores."""
    if b"<dataBar" not in datos:
        return datos
    ruta = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
    extensiones = []

    def vincular(m):
        clave = "{" + str(uuid4()).upper() + "}"
        regla, rango, color = m.group(0), m.group(1), m.group(2)
        extensiones.append(
            f'<x14:conditionalFormatting xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main">'
            f'<x14:cfRule type="dataBar" id="{clave}"><x14:dataBar gradient="0" minLength="0" maxLength="100">'
            '<x14:cfvo type="num"><xm:f>0</xm:f></x14:cfvo><x14:cfvo type="max"/>'
            f'<x14:fillColor rgb="FF{color}"/></x14:dataBar></x14:cfRule>'
            f'<xm:sqref>{rango}</xm:sqref></x14:conditionalFormatting>')
        enlace = ('<extLst><ext uri="{B025F937-C7B1-47D3-B67F-A62EFF666E3E}" '
                  f'xmlns:x14="{ruta}"><x14:id>{clave}</x14:id></ext></extLst>')
        return regla.replace("</dataBar>", "</dataBar>" + enlace)

    xml = re.sub(r'<conditionalFormatting sqref="([^"]+)"><cfRule type="dataBar"[^>]*><dataBar[^>]*>'
                 r'(?:<cfvo [^>]+/>){2}<color rgb="..(.{6})"/></dataBar>', vincular, datos.decode())
    if extensiones:
        extra = ('<extLst><ext uri="{78C0D931-6437-407D-A8EE-F0AAD7539E65}" '
                 f'xmlns:x14="{ruta}"><x14:conditionalFormattings>{"".join(extensiones)}'
                 '</x14:conditionalFormattings></ext></extLst>')
        xml = xml.replace("</worksheet>", extra + "</worksheet>")
    return xml.encode()


def preparar_hojas(libro):
    for h in libro:
        h.sheet_view.showGridLines = False
        h.sheet_view.zoomScale = 95
        h.sheet_format.defaultRowHeight = 19
        lectura = h.title in ("Inicio", "Resumen", "Plan de acción", "Por grupos")
        datos = h.title.startswith(("Datos", "Dinámica", "Calidad", "Diccionario", "Estadística"))
        h.sheet_properties.tabColor = _en_color("4F46E5" if lectura else "818CF8") if not datos else "64748B"
        h.page_setup.orientation = "landscape"
        h.page_setup.fitToWidth, h.page_setup.fitToHeight = 1, 0
        h.sheet_properties.pageSetUpPr.fitToPage = True
        h.page_margins.left = h.page_margins.right = 0.3
        h.oddFooter.left.text = "Informe ejecutivo   /   &A"
        h.oddFooter.right.text = "Página &P de &N"
        cab = getattr(h, "_primera_cabecera", None)
        if cab and h.title not in ("Resumen", "Por grupos"):
            h.print_title_rows = f"{cab}:{cab}"
            if h.max_row > 24 and cab <= 12:
                h.freeze_panes = f"A{cab + 1}"
        if h.title.startswith("Datos"):
            h.print_title_rows = "1:1"
        if h.title == "Resumen":
            h["B1"].hyperlink = "#'Inicio'!A1"
            h["B1"].value = "← Inicio"
            h["B1"].font = Font(size=10, color=_en_color("4F46E5"))
            h.row_dimensions[1].height = 18


PREGUNTAS = {
    "Año contra año": "¿Cómo vamos frente al año elegido y cómo cerraría el año?",
    "Resumen": "¿Qué explica el resultado y cuáles son las prioridades?",
    "Por grupos": "¿Qué equipos necesitan apoyo?",
    "Plan de acción": "¿Qué hacemos esta semana y quién responde?",
    "A fondo": "¿Qué hallazgos merecen atención?",
    "Indicadores": "¿Qué cambió en cada indicador?",
    "Tendencia": "¿Cómo evoluciona el resultado mes a mes?",
    "Por dimensión": "¿Qué segmentos cumplen y por qué?",
    "Movimientos": "¿Quién dejó de registrar o cambió de ritmo?",
    "Fichas": "¿Cómo ha sido el último año de cada persona?",
    "Volumen, precio y mezcla": "¿Qué parte del cambio explica cada factor?",
    "Proyección": "¿En cuánto podríamos cerrar?",
    "Matriz": "¿Dónde se concentra la actividad?",
    "Hallazgos": "¿Qué señales conviene revisar?",
    "Dinámica por mes": "¿Cómo se reparte cada mes? (tabla dinámica para filtrar y mover campos)",
    "Dinámica detalle": "¿Qué hay detrás de cada cifra? (tabla dinámica con todo el detalle)",
    "Estadística": "¿Cómo se distribuyen las cifras?",
    "Calidad del dato": "¿Qué datos hay que validar?",
    "Diccionario": "¿Qué significa cada campo?",
}


def inicio(libro, ctx, tendencia, ranking, puntos, graficos):
    h = libro.create_sheet("Inicio", 0)
    h.column_dimensions["A"].width = 2
    for j in range(2, 14):
        h.column_dimensions[get_column_letter(j)].width = 12
    marca, tinta, nieve = _en_color("4F46E5"), "172039", "FFFFFF"

    def banda(i, j, ancho, texto, alto=22, tam=11, color=tinta, fondo="F3F5FA", negrita=False):
        h.merge_cells(start_row=i, end_row=i, start_column=j, end_column=j + ancho - 1)
        c = h.cell(i, j, espanol(texto))
        c.data_type = "s"
        c.fill = PatternFill("solid", fgColor=fondo)
        c.font = Font(name="Calibri", size=tam, bold=negrita, color=color)
        c.alignment = Alignment(indent=1, vertical="center", horizontal="left", wrap_text=True)
        h.row_dimensions[i].height = alto
        return c

    d = ctx["dia"]
    total, corte = d.get("total", {}), d.get("corte", {})
    banda(2, 2, 12, f"INFORME EJECUTIVO     /     {ctx['metrica']}     ·     {corte.get('texto', ctx['hoja'])}",
          23, 10, nieve, marca, True)
    titulo = d.get("titular") or f"{miles(ctx['registros'])} registros en {ctx['hoja']}"
    banda(3, 2, 12, titulo, 54 if len(titulo) > 74 else 39, 18, nieve, tinta, True)
    tarjetas = []
    if total:
        tarjetas.append((corte["mes"].capitalize(), _fmt(total["real"]), "Al corte", None))
        for k, nombre in (("var_anterior", "Vs. mes anterior"), ("var_aa", "Vs. año pasado")):
            v = total.get(k)
            if pd.notna(v):
                tarjetas.append((nombre, f"{v:+.1%}", "Al mismo día", None))
        if ctx.get("anual") is not None:
            tarjetas.append(("Acumulado del año", _fmt(ctx["anual"]), "Hasta el corte", None))
        if total.get("meta"):
            esp = d["anillo"]["esperado"] or 1
            tarjetas.append(("Avance de meta", f"{total['cumplimiento']:.1%}", f"Previsto {esp:.0%}",
                             tono_cumplimiento(total["cumplimiento"] / esp)))
        if corte["parcial"] and total.get("proyeccion") is not None:
            tarjetas.append(("Cierre proyectado", _fmt(total["proyeccion"]), "Al ritmo actual",
                             tono_cumplimiento(total.get("cumplimiento_proyectado"))))
    if len(tarjetas) < 3:
        tarjetas.extend([("Registros", _fmt(ctx["registros"]), "Selección actual", None),
                         ("Columnas", str(len(ctx["_columnas_datos"])), "Ver Diccionario", None)])
    tonos = {"bien": ("0F7A4E", "● Bien"), "alerta": ("A15C04", "● En riesgo"), "mal": ("C8001F", "● Mal")}
    for i, (nombre, valor, nota, tono) in enumerate(tarjetas):
        j = i * 12 // len(tarjetas)
        ancho = (i + 1) * 12 // len(tarjetas) - j
        color, texto = tonos.get(tono, (marca, nota))
        fondo = "F1F3F9" if i % 2 == 0 else "FAFBFE"
        banda(5, j + 2, ancho, nombre, 23, 10, tinta, fondo, True)
        banda(6, j + 2, ancho, valor, 32, 17, color, fondo, True)
        banda(7, j + 2, ancho, texto, 20, 10, color, fondo, True)
    fila = 9
    if tendencia or ranking:
        graficos(h, fila, tendencia, ranking)
        fila += 15            # 7 cm de gráfico ≈ 14 filas: con 12 la franja de abajo asomaba detrás
    if puntos:
        banda(fila, 2, 12, "Lo que hay que saber", 25, 12, nieve, marca, True)
        for i, p in enumerate(puntos, 1):
            fila += 1
            texto = f"{i:02}     {p['titulo']}"
            banda(fila, 2, 12, texto, 36 if len(texto) > 110 else 24, 11, tinta, "F4F6FB" if i % 2 else nieve, True)
    fila += 2
    banda(fila, 2, 12, "Índice    /    Elige una hoja para abrirla", 26, 12, nieve, tinta, True)
    for i, nombre in enumerate(libro.sheetnames[1:], 1):
        base = "F4F6FB" if i % 2 else nieve
        pregunta = PREGUNTAS.get(nombre, "¿Cómo reorganizo los datos?" if nombre.startswith("Dinámica")
                                 else f"¿Cómo va cada {nombre[4:].lower()}?" if nombre.startswith("Por ")
                                 else "¿Qué registros sustentan las cifras?")
        c = banda(fila + i, 2, 4, nombre, 22, 11, marca, base, True)
        c.hyperlink = f"#'{nombre}'!A1"
        banda(fila + i, 6, 8, pregunta, 22, 11, tinta, base)
