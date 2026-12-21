"""La información por grupos (core/grupos.py) y lo que el Excel hace con ella.

Lo que se rompe sin hacer ruido:

1. **Los niveles se encuentran solos y en el orden útil.** En los archivos unidos de prueba,
   cada asesor pertenece a una región y Supervisor es la misma región con otro nombre:
   la agrupación principal es Región › Asesor (con el supervisor al lado de su región, no
   como un nivel repetido) y, aparte, Categoría › Producto. Zonas y personas antes que
   productos.
2. **Las cifras cuadran.** Cada grupo = la suma de sus miembros; el total = la suma de los
   grupos; la parte de su grupo suma 100 % dentro de cada grupo; el puesto sigue el orden del
   mes; y la cifra de un grupo es la suma a mano de sus filas en ese mes.
3. **Sin jerarquía no se inventa una**: se agrupa por dos dimensiones y se dice que no están
   una dentro de la otra.
4. **El Excel**: la hoja «Por grupos» va segunda, con el esquema plegable (los miembros en
   nivel 1); la portada compara meses COMPLETOS (antes decía «−43 %» con medio mes contra uno
   entero) y trae los grupos; «Datos» va ordenada por grupo.
5. **Un mes a medias no se vuelve un frente crítico** (core/planes): la «caída» de 18 días
   contra un mes completo no entra al plan.
6. **Las metas de un archivo aparte se cruzan**: la meta de una región es la suma de las de sus
   asesores y el total la de todos; un nivel por el que la meta no está fijada (producto) queda
   sin meta en vez de repartirla a ojo; el año contra la meta solo cuenta meses con meta; el mes
   en curso se mide contra «lo normal hoy», el mismo número de «📆 Avance del mes»; con un
   filtro, la meta total es la de lo visible. Y el Excel las muestra.
"""
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _base():
    from consola_test import _unidos
    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    return item["processed"], item["profile"]["schema"], item["profile"], crudo


def test_niveles_y_cifras(df, schema):
    from core.grupos import cadenas, por_grupos
    cs = cadenas(df, schema, "Valor venta")
    check("la agrupación principal es Región › Asesor", cs[0]["niveles"] == ["Región", "Nombre asesor"] and cs[0]["anidada"])
    check("Supervisor es la región con otro nombre: va al lado, no como nivel", cs[0]["alias"] == {"Región": "Supervisor"})
    check("aparte, Categoría › Producto", len(cs) > 1 and cs[1]["niveles"] == ["Categoría", "Producto"])
    g = por_grupos(df, schema, "Valor venta", cs[0]["niveles"], cs[0]["alias"], True)
    arriba = [f for f in g["filas"] if f["nivel"] == 0]
    check("el total es la suma de los grupos", abs(sum(f["mes"] for f in arriba) - g["total"]["mes"]) < 1e-6)
    ok_sumas, ok_partes, ok_orden = True, True, True
    for p in arriba:
        hijos = [f for f in g["filas"] if f["nivel"] == 1 and f["ruta"][:1] == p["ruta"]]
        ok_sumas &= not hijos or abs(sum(h["mes"] for h in hijos) - p["mes"]) < 1e-6
        ok_partes &= not hijos or abs(sum(h["part_grupo"] for h in hijos) - 1) < 1e-9
        ok_orden &= [h["posicion"] for h in sorted(hijos, key=lambda h: -h["mes"])] == list(range(1, len(hijos) + 1))
    check("cada grupo es la suma de sus miembros", ok_sumas)
    check("la parte de su grupo suma 100 % en cada grupo", ok_partes)
    check("el puesto sigue el orden del mes", ok_orden)
    norte = next(f for f in arriba if f["ruta"] == ("Norte",))
    f = pd.to_datetime(df["Fecha"])
    a_mano = float(df.loc[(df["Región"].astype(str) == "Norte") & (f.dt.to_period("M") == pd.Period("2026-10", "M")),
                          "Valor venta"].sum())
    check("la cifra de un grupo = la suma a mano de sus filas en el mes", abs(norte["mes"] - a_mano) < 1e-6)
    check("el supervisor va al lado de su región", norte["nombre"].startswith("Norte · "))
    caen = [x for x in g["filas"] if x["lectura"].startswith("Cae más que su grupo")]
    check("«cae más que su grupo» = 10 puntos o más por debajo de su grupo", all(
        x["var"] - next((p["var"] for p in arriba if p["ruta"] == x["ruta"][:1]), g["total"]["var"])
        <= -0.10 + 1e-9 if x["nivel"] == 1 else x["var"] - g["total"]["var"] <= -0.10 + 1e-9 for x in caen))
    check("el mes a medias va aparte, no mezclado", g["meses"]["en_curso"] == "noviembre de 2026"
          and g["meses"]["mes"] == "octubre de 2026")


def test_sin_jerarquia():
    from core.grupos import cadenas, por_grupos
    rng = np.random.default_rng(3)
    n = 600
    df = pd.DataFrame({"Fecha": pd.to_datetime("2026-01-01") + pd.to_timedelta(rng.integers(0, 120, n), unit="D"),
                       "Canal": rng.choice(["Tiendas", "Online", "Mayoristas"], n),
                       "Ciudad": rng.choice(["Bogotá", "Cali", "Medellín", "Barranquilla", "Pereira"], n),
                       "Ventas": rng.uniform(10, 100, n)})
    schema = {"dates": ["Fecha"], "categorical": ["Canal", "Ciudad"], "metrics": ["Ventas"], "numeric": ["Ventas"],
              "ids": [], "geography": []}
    cs = cadenas(df, schema, "Ventas")
    check("sin jerarquía: dos dimensiones, dicho que no están una dentro de otra",
          len(cs) == 1 and not cs[0]["anidada"] and cs[0]["niveles"] == ["Canal", "Ciudad"])
    g = por_grupos(df, schema, "Ventas", cs[0]["niveles"], {}, False)
    check("y cada canal trae sus ciudades", sum(1 for f in g["filas"] if f["nivel"] == 0) == 3
          and sum(1 for f in g["filas"] if f["nivel"] == 1) == 15)
    check("sin fecha no hay tabla por grupos", por_grupos(df.drop(columns=["Fecha"]), {**schema, "dates": []}, "Ventas") is None)


def test_excel(df, schema, perfil):
    from openpyxl import load_workbook
    from core.dashboard_engine import build_dashboard
    from ui.report_excel import build_excel_report
    db = build_dashboard(df, perfil)
    contenido = build_excel_report(df, schema, db, "prueba.xlsx", "Consolidado")
    import re
    import zipfile
    graficos = [zipfile.ZipFile(io.BytesIO(contenido)).read(n).decode("utf-8")
                for n in zipfile.ZipFile(io.BytesIO(contenido)).namelist() if n.startswith("xl/charts/chart")]
    formatos = [f for g in graficos for f in re.findall(r"<(?:c:)?numFmt [^>]*>", g)]
    check("las etiquetas de los gráficos usan su formato, no el de la celda (sourceLinked=0)",
          formatos and all('sourceLinked="0"' in f for f in formatos))
    x = load_workbook(io.BytesIO(contenido))
    check("«Por grupos» va justo después de la portada y el resumen",
          x.sheetnames[:3] == ["Inicio", "Resumen", "Por grupos"])
    ws = x["Por grupos"]
    nombres = {r: ws.cell(row=r, column=2).value for r in range(1, ws.max_row + 1)}
    fila_ana = next(r for r, v in nombres.items() if v == "Ana Gómez")
    fila_norte = next(r for r, v in nombres.items() if str(v).startswith("Norte · "))
    check("los miembros quedan en el esquema plegable, bajo su grupo",
          ws.row_dimensions[fila_ana].outlineLevel == 1 and not ws.row_dimensions[fila_norte].outlineLevel
          and ws.sheet_properties.outlinePr.summaryBelow is False)
    res = x["Resumen"]
    textos = [str(c.value) for fila in res.iter_rows() for c in fila if c.value is not None]
    ger = db["gerencia"]
    esperado = ger["total_b"] / ger["total_a"] - 1
    valor = next(res.cell(row=r, column=5).value for r in range(2, 20)
                 if str(res.cell(row=r - 1, column=5).value or "").upper().startswith("CAMBIO DEL ÚLTIMO MES COMPLETO"))
    check("la portada compara meses completos (no medio mes contra uno entero)", abs(valor - esperado) < 1e-9 and valor > 0)
    check("la portada trae el mes en curso y los grupos",
          any(t.startswith("El mes en curso") for t in textos) and "Por Región" in textos)
    datos = x["Datos"]
    cab = next(r for r in range(1, 10) if datos.cell(row=r, column=2).value == "Fecha"
               or any(datos.cell(row=r, column=c).value == "Región" for c in range(2, 14)))
    col = next(c for c in range(2, 20) if datos.cell(row=cab, column=c).value == "Región")
    regiones = [datos.cell(row=r, column=col).value for r in range(cab + 1, datos.max_row + 1)]
    cambios = sum(1 for a, b in zip(regiones, regiones[1:]) if a != b)
    check("«Datos» va ordenada por grupo (cada región junta)", cambios == len(set(regiones)) - 1)


def test_plan_sin_mes_a_medias(df, schema, perfil):
    from core.dashboard_engine import build_dashboard
    from core.planes import _compara_mes_a_medias, generar
    db = build_dashboard(df, perfil)
    planes = generar(df, schema, db)["planes"]
    check("la «caída» de un mes a medias no es un frente del plan",
          not any("incompleto" in str(p.get("situacion", "")).lower() for p in planes))
    check("una caída de meses completos sí lo es", not _compara_mes_a_medias(
        {"title": "Dónde se concentra la caída", "finding": "Sur explica el 80% de la caída (el total bajó 12%)."}))


def test_metas_de_otro_archivo(df, schema, perfil):
    from consola_test import _unidos
    from openpyxl import load_workbook
    from core import como_vamos as CV
    from core.dashboard_engine import build_dashboard
    from core.grupos import cadenas, por_grupos
    from core.resumen_dia import metas_disponibles
    from ui.report_excel import build_excel_report
    wb, _ = _unidos()
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    cs = cadenas(df, schema, "Valor venta")
    g = por_grupos(df, schema, "Valor venta", cs[0]["niveles"], cs[0]["alias"], True, metas=metas)
    octubre = metas[metas["_mes"].astype(str) == "2026-10"]
    norte = next(f for f in g["filas"] if f["ruta"] == ("Norte",))
    check("metas: la de una región = la suma de las de sus asesores",
          abs(norte["meta"] - float(octubre.loc[octubre["Región"] == "Norte", "Meta"].sum())) < 1e-6)
    check("metas: la del total = la de todos", abs(g["total"]["meta"] - float(octubre["Meta"].sum())) < 1e-6)
    ana = next(f for f in g["filas"] if f["ruta"] == ("Norte", "Ana Gómez"))
    check("metas: cumplimiento = lo real / su meta", abs(ana["cumplimiento"] - ana["mes"] / ana["meta"]) < 1e-12)
    con_meta = set(metas["_mes"].astype(str))
    meses_anio = [p for p in ["2026-%02d" % k for k in range(1, 11)] if p in con_meta]
    real_anio = float(df.loc[pd.to_datetime(df["Fecha"]).dt.to_period("M").astype(str).isin(meses_anio), "Valor venta"].sum())
    check("metas: el año contra la meta solo cuenta meses con meta",
          abs(g["total"]["anio_real"] - real_anio) < 1e-6 and g["meses"]["anio_meta"].startswith("ago"))
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas[metas["_mes"].astype(str) == "2026-11"], None)
    check("metas: el mes en curso contra lo normal hoy, el mismo de «Avance del mes»",
          abs(g["normal_hoy"] - cv["ritmo"]["parte"]) < 1e-9 and g["total"]["tono_en_curso"] in ("bueno", "medio", "malo"))
    atrasados = [f for f in g["filas"] if f["tono_en_curso"] == "malo"]
    check("lectura: avisa el mes en curso atrasado, con su cifra y lo normal hoy",
          atrasados and all("Noviembre va atrasado" in f["lectura"] and f"{f['cumpl_en_curso']:.0%}" in f["lectura"]
                            and f"{g['normal_hoy']:.0%}" in f["lectura"] and f["tono"] == "malo" for f in atrasados))
    check("lectura: y no lo dice de quien va al día",
          not any("va atrasado" in f["lectura"] for f in g["filas"] if f["tono_en_curso"] != "malo"))
    doble = [f for f in atrasados if f["lectura"].startswith("En octubre")]
    check("lectura: si el mes cerrado también tiene algo, dice los dos meses por su nombre",
          all(". Noviembre va atrasado" in f["lectura"] for f in doble))
    gp = por_grupos(df, schema, "Valor venta", cs[1]["niveles"], cs[1]["alias"], True, metas=metas)
    check("metas: por producto (no fijada así) no se reparte a ojo, solo el total la trae",
          gp["niveles_con_meta"] == 0 and all(f["meta"] is None for f in gp["filas"]) and gp["total"]["meta"])
    solo = df[df["Región"].astype(str) == "Norte"]
    m_norte, _o, _a = metas_disponibles(solo, schema, "Valor venta", "Fecha", wb, "Consolidado",
                                        {"Región": {"op": "in", "value": ["Norte"]}})
    gn = por_grupos(solo, schema, "Valor venta", cs[0]["niveles"], cs[0]["alias"], True, metas=m_norte)
    check("metas: con un filtro, la meta total es la de lo visible", abs(gn["total"]["meta"] - norte["meta"]) < 1e-6)
    db = build_dashboard(df, perfil)
    x = load_workbook(io.BytesIO(build_excel_report(df, schema, db, "prueba.xlsx", "Consolidado", workbook=wb,
                                                    filtros={})))
    ws = x["Por grupos"]
    cab = [ws.cell(row=r, column=c).value for r in range(1, 20) for c in range(2, 30)]
    check("Excel: «Por grupos» trae la meta, el cumplimiento, el año y el mes en curso contra lo normal",
          "Meta octubre de 2026" in cab and "Cumplimiento octubre de 2026" in cab
          and any(str(v).startswith("Cumplimiento ago") for v in cab)
          and any(str(v).startswith("Cumplimiento a la fecha · lo normal hoy") for v in cab))
    res = x["Resumen"]
    textos = [res.cell(row=r, column=c).value for r in range(1, 80) for c in range(2, 14)]
    check("Excel: la portada trae el cumplimiento de cada grupo", "Cumplimiento" in textos)


def test_presentacion(df, schema, perfil):
    """El PowerPoint de comité: las lecturas de la app, con títulos que dicen la conclusión."""
    from pptx import Presentation
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from ui.report_pptx import build_pptx_report
    wb, _ = _unidos()
    prs = Presentation(io.BytesIO(build_pptx_report(df, schema, build_dashboard(df, perfil), "prueba.xlsx",
                                                    "Consolidado", "Hoja completa", workbook=wb, filtros={})))
    textos = [" ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame) for s in prs.slides]
    def lamina(ceja):
        return next((t for t in textos if ceja in t), "")
    check("pptx: resumen ejecutivo con los puntos del Inicio", "RESUMEN EJECUTIVO" in textos[1])
    check("pptx: el mes en curso, con lo normal a esta altura", "lo normal hoy" in lamina("EL MES EN CURSO"))
    grupos = next((sh for s in prs.slides for sh in s.shapes if sh.has_table
                   and "Grupo" in sh.table.cell(0, 0).text), None)
    encabezados = [grupos.table.cell(0, j).text for j in range(len(grupos.table.columns))] if grupos else []
    check("pptx: «Por grupos» con la meta del archivo aparte y el mes en curso",
          "Meta" in encabezados and any("a la fecha" in e for e in encabezados))
    check("pptx: Canales compara meses completos (Norte crece, no «cae −46 %»)",
          "El que más crece: Norte" in lamina("CANALES") and "(sin cruce)" not in lamina("CANALES") and "noviembre de 2026 va a medias" in lamina("CANALES").lower())
    check("pptx: la proyección cierra el mes en curso como «Avance del mes»", "100,6 M" in lamina("HACIA DÓNDE VA"))
    genericos = {"Lo más importante", "Qué hacer", "Por qué cambió", "Hacia dónde va"}
    titulos = [s.shapes[2].text_frame.text if len(s.shapes) > 2 and s.shapes[2].has_text_frame else ""
               for s in list(prs.slides)[1:]]
    check("pptx: los títulos dicen la conclusión, no el tema", not any(t.strip() in genericos for t in titulos))


def main():
    df, schema, perfil, _ = _base()
    test_niveles_y_cifras(df, schema)
    test_sin_jerarquia()
    test_excel(df, schema, perfil)
    test_plan_sin_mes_a_medias(df, schema, perfil)
    test_metas_de_otro_archivo(df, schema, perfil)
    test_presentacion(df, schema, perfil)
    print("\nGrupos y Excel: test completado sin errores.")


if __name__ == "__main__":
    main()
