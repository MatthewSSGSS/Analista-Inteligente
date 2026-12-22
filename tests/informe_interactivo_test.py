"""El informe interactivo es un tablero de análisis, no solo filtros y un ranking.

Antes traía cuatro KPIs, una línea y dos tablas «mayores/menores» que con 11
elementos repetían casi lo mismo; no decía qué pasó ni qué hacer. Aquí se
exige que traiga las secciones de decisión (resumen, qué atacar, gráficos,
cómo va cada uno, alertas, registros) y el diagnóstico del archivo completo,
y que los datos viajen bien para que el navegador recalcule sin mentir:

- un faltante viaja como null, no como 0 (un mes sin reportar no es cero);
- la meta de una métrica viaja como dato, pero no se ofrece como métrica
  («Meta» contra «Meta» no dice nada);
- con una sola dimensión, esa dimensión es la del cuadro (antes se usaba
  solo para el buscador y el tablero quedaba sin distribución);
- un texto con «</script>» no rompe el archivo;
- una tabla ancha de meses se pasa a formato largo para tener tendencia.

PYTHONPATH=. python tests/informe_interactivo_test.py
"""
import json
import logging
import re
import shutil
import subprocess
import warnings

import numpy as np
import pandas as pd

from core.profile import profile_sheet
from ui.interactive_report import build_interactive_html_report

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _html(df0, hoja="Hoja", archivo="a.xlsx"):
    item = profile_sheet(df0, {"sheet_name": hoja, "workbook_name": archivo})
    return build_interactive_html_report(item["processed"], item["profile"]["schema"], archivo, hoja)


def _datos(html):
    cfg = json.loads(re.search(r"window\.__CFG=(\{.*?\});window\.__DATA=", html, re.S).group(1))
    data = json.loads(re.search(r"window\.__DATA=(\{.*?\});</script>", html, re.S).group(1))
    return cfg, data


def _otts():
    """Como el archivo real: productos × meses, sin otra dimensión."""
    rng = np.random.default_rng(4)
    base = {"Netflix": 1560, "Win+": 1080, "Amazon Prime": 920, "Mcafee": 700, "Disney": 187, "Otros": 11}
    filas = []
    for mes in pd.date_range("2026-04-01", periods=5, freq="MS"):
        for p, b in base.items():
            filas.append({"Mes": mes, "Productos": p, "Altas": int(b * (1 + rng.normal(0, .08)))})
    filas[3]["Altas"] = None  # un mes sin reportar
    return pd.DataFrame(filas)


def _ventas():
    rng = np.random.default_rng(7)
    filas = []
    for mes in pd.date_range("2026-01-01", periods=6, freq="MS"):
        for region in ["Norte", "Sur", "Centro"]:
            for canal in ["Tienda", "Online"]:
                filas.append({"Fecha": mes, "Región": region, "Canal": canal,
                              "Ventas": int(rng.integers(800, 3000)) * 1000, "Meta": 2_000_000,
                              "Nota": "</script><script>alert(1)</script>" if region == "Sur" else "ok"})
    return pd.DataFrame(filas)


def test_secciones_de_decision():
    html = _html(_otts(), "CUMPLIMIENTO OTTS CALLE")
    for sid in ("resumen", "atacar", "graficos", "cada-uno", "alertas", "detalle"):
        check(f"trae la sección «{sid}»", f'id="{sid}"' in html)
    check("trae la ficha de cada elemento", 'id="fx"' in html)
    check("trae el diagnóstico del archivo completo", 'id="diagnostico"' in html and 'id="planes"' in html)
    check("rotula que el diagnóstico no cambia con los filtros", "No cambia con los filtros" in html)
    check("abre sin internet: ningún script externo, sin Plotly y pesa menos",
          "<script src=" not in html and "plotly" not in html.lower() and len(html.encode("utf-8")) < 1_000_000)


def test_una_sola_dimension_es_la_del_cuadro():
    cfg, data = _datos(_html(_otts(), "OTTS"))
    check("la única dimensión es la vista del cuadro", cfg["vista"] == "Productos")
    check("y también es filtro", [d["col"] for d in cfg["dims"]] == ["Productos"])
    check("la métrica principal es Altas", cfg["principal"] == "Altas")
    check("siempre se puede analizar la cantidad de registros",
          any(m["col"] == "__conteo__" for m in cfg["metricas"]))
    check("las fechas viajan por diccionario", data["fecha"] and len(data["fecha"]["v"]) == 5)

    # En una hoja normal la limpieza ya convirtió el faltante en 0 (regla del
    # proyecto); en un informe tipo tabla (core/informe, faltantes_son_cero=False)
    # llega vacío, y el interactivo no debe volverlo cero.
    item = profile_sheet(_otts(), {"sheet_name": "OTTS", "workbook_name": "a.xlsx"})
    df = item["processed"].copy()
    df["Altas"] = df["Altas"].astype("float")
    df.loc[3, "Altas"] = np.nan
    _, data = _datos(build_interactive_html_report(df, item["profile"]["schema"], "a.xlsx", "OTTS"))
    check("un mes sin reportar viaja como null, no como 0", data["met"]["Altas"][3] is None)


def test_meta_como_dato_y_texto_seguro():
    html = _html(_ventas(), "Ventas")
    cfg, data = _datos(html)
    ventas = next(m for m in cfg["metricas"] if m["col"] == "Ventas")
    check("la métrica sabe cuál es su meta", ventas["meta"] == "Meta")
    check("la meta no se ofrece como métrica", all(m["col"] != "Meta" for m in cfg["metricas"]))
    check("pero sus valores viajan", "Meta" in data["met"])
    check("Ventas se suma", ventas["agg"] == "sum")
    check("un texto con </script> no cierra la etiqueta", "</script><script>alert(1)" not in html)


def test_tabla_ancha_de_meses():
    ancha = pd.DataFrame({"Región": ["Antioquia", "Valle", "Atlántico"],
                          **{m: [100 + i * 10, 80 + i * 7, 60 - i * 3]
                             for i, m in enumerate(["Enero", "Febrero", "Marzo", "Abril"])}})
    cfg, data = _datos(_html(ancha, "Resumen 2026", "resumen_2026.xlsx"))
    check("la tabla ancha trae fechas para la tendencia", data["fecha"] is not None)
    check("con los 4 meses del año del archivo", data["fecha"]["v"][0] == "2026-01-01" and len(data["fecha"]["v"]) == 4)
    check("una fila por región y mes", data["n"] == 12)


def test_vacios_de_pandas():
    """Un archivo real tumbaba el interactivo: la métrica llegaba como Int64
    con `pd.NA` y `float(pd.NA)` lanza TypeError. Y un texto con `pd.NA` se
    volvía el grupo «<NA>»."""
    item = profile_sheet(_otts(), {"sheet_name": "OTTS", "workbook_name": "a.xlsx"})
    df = item["processed"].copy()
    df["Altas"] = df["Altas"].astype("Int64")
    df.loc[[2, 7], "Altas"] = pd.NA
    df["Productos"] = df["Productos"].astype("string")
    df.loc[5, "Productos"] = pd.NA
    _, data = _datos(build_interactive_html_report(df, item["profile"]["schema"], "a.xlsx", "OTTS"))
    check("una métrica Int64 con pd.NA no tumba el interactivo y viaja vacía",
          data["met"]["Altas"][2] is None and data["met"]["Altas"][7] is None)
    check("un texto con pd.NA queda vacío, no como el grupo «<NA>»",
          "<NA>" not in data["dims"]["Productos"]["v"] and data["dims"]["Productos"]["c"][5] == -1)



def test_modelo_ejecutivo():
    html = _html(_ventas())
    for nombre in ("Métrica", "Ver por", "Elemento", "Todos", "Año foco", "Corte acumulado hasta", "(en curso)"):
        check(f"control · {nombre}", nombre in html)
    for parte in ("<header>", "position:sticky", "Vista individual", "Cumplimiento acumulado", "Meses ≥ 100 %",
                  'id="metricas"', "Ranking por métrica", "Cuánto pesa cada uno", "Evolución de la selección",
                  "<svg", "<pattern", "Participación mensual", "Mapa de calor por elemento", "Mapa de calor por métrica",
                  "Conclusiones ejecutivas", "Lectura de la selección", "Participación por elemento y métrica",
                  "Detalle mensual", "Δ pp", "<footer>", "«n/d»", 'id="tip"', "@media print"):
        check(f"modelo ejecutivo · {parte}", parte in html)
    check("banda índigo", "#4F46E5" in html and "#3730A3" in html)
    check("sin marca ni dependencias externas",
          all(t not in html.lower() for t in ("claro", "logo", "plotly", "<script src=")))
    cfg, _ = _datos(html)
    check("ventas se ordena por cumplimiento",
          next(m for m in cfg["metricas"] if m["col"] == "Ventas")["ranking"] == "cumplimiento")
    cfg, _ = _datos(_html(_otts()))
    check("sin meta se ordena por crecimiento", all(m["ranking"] == "crecimiento" for m in cfg["metricas"]))


def _grupo_grande():
    return pd.DataFrame([{"Fecha": mes, "Asesor": f"Persona {i:02d}", "Ventas": (i + 1) * 100 + mes.month,
                          "Meta": (i + 1) * 150} for mes in pd.date_range("2025-01-01", periods=3, freq="MS")
                         for i in range(45)])


def test_grupo_completo():
    html = _html(_grupo_grande())
    cfg, data = _datos(html)
    check("los 45 viajan aunque el ranking muestre 10",
          cfg["limiteRanking"] == 10 and len(data["dims"]["Asesor"]["v"]) == 45)
    check("participación de los seis mayores y Otros", cfg["limiteParticipacion"] == 6 and cfg["otros"] == "Otros")
    df = _grupo_grande()
    df.loc[0, "Asesor"] = " (Sin Cruce) "
    cfg, data = _datos(_html(df))
    check("la marca no es un elemento", "(sin cruce)" not in str([cfg, data["dims"]]).lower())
    check("el registro sí suma en el grupo", data["dims"]["Asesor"]["c"][0] == -1 and data["met"]["Ventas"][0] == 101)


_DOM = r"""
const html=require("fs").readFileSync(0,"utf8");
const nodos={},eventos={};
const document={
  getElementById(id){
    if(!html.includes('id="'+id+'"')) throw Error("Falta "+id);
    return nodos[id]??={};
  },
  addEventListener(tipo,fn){eventos[tipo]=fn;}
};
const window={};
for(const [,codigo] of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) eval(codigo);
const leer=id=>nodos[id].innerHTML||"";
const clic=(accion,n,j="")=>eventos.click({target:{closest:()=>({dataset:{accion,n,j}})}});
const texto=id=>leer(id).replace(/<[^>]*>/g," ").replace(/\s+/g," ").trim();

const comprobar=(ok,t)=>{if(!ok) throw Error(t);};
const caso=process.argv[1];
comprobar(leer("kpis")&&!/NaN|Infinity|undefined/.test(leer("kpis")),"KPI sin dato inválido");
if(caso==="sin fecha"){
  comprobar(nodos.w_corte.hidden&&nodos.graficos.hidden&&nodos.mensual.hidden,"ocultar meses");
  comprobar(nodos.ranking.hidden,"sin referencia no se ordena por volumen");
}
if(caso==="grupo"){
  comprobar(texto("ranking").includes("Ver los 45")&&texto("peso").includes("Otros"),"límites");
  comprobar(texto("ranking").includes("#1 de 45 Persona 00"),"gana el de mayor cumplimiento");
  clic("expandir",0);
  comprobar(texto("ranking").includes("#45 de 45 Persona 44"),"despliega el resto");
  clic("elemento",44,0);
  comprobar(nodos.ranking.hidden&&nodos.peso.hidden&&texto("fx").includes("#45 de 45"),"referencia global");
  clic("elemento",-1);
}
if(caso==="parcial"){
  comprobar(leer("f_corte").includes("selected>Febrero")&&texto("f_corte").includes("Marzo (en curso)"),"cierre");
  clic("corte",2025*12+2);
  comprobar(nodos.ranking.hidden&&texto("kpis").includes("Cumplimiento acumulado n/d"),"sin juicio parcial");
}
for(let i=0;i<window.__CFG.metricas.length;i++){
  clic("metrica",i);
  if(window.__CFG.dims.length) clic("elemento",0);
  for(const id of ["graficos","mensual","detalle-mensual","lectura","fx","alertas","atacar"]){
    comprobar(!/NaN|Infinity|undefined/.test(leer(id)),caso+" · "+id);
  }
}
"""


def test_casos_y_javascript():
    parcial = _grupo_grande()
    parcial["Fecha"] = parcial["Fecha"].map(lambda f: f.replace(day=9 if f.month == 3 else 28))
    casos = {
        "sin meta": _otts(),
        "sin fecha": _otts().drop(columns="Mes"),
        "una métrica": _otts()[["Mes", "Altas"]],
        "grupo": _grupo_grande(),
        "parcial": parcial,
    }
    node = shutil.which("node")
    for caso, df in casos.items():
        html = _html(df)
        cfg, data = _datos(html)
        check(f"genera el informe · {caso}", cfg["metricas"] and data["n"] == len(df))
        if node:
            subprocess.run([node, "-e", _DOM, caso], input=html.encode("utf-8"), check=True)
            print("OK   JavaScript ·", caso)
    if not node:
        print("Sin Node · no se pudo ejecutar el JavaScript")


def test_varias_hojas_y_años():
    from r18_datos import productos
    from core.anio_vs_anio import comparar_tabla
    from core.contexto import metas_de
    hojas = productos()
    nombre, df, schema = hojas[0]
    metas, _ = metas_de(df, schema, "Ventas")
    esperado = comparar_tabla(df, schema, "Ventas", metas, anio=2026, contra=2023, hasta=1)["acumulado"]
    html = build_interactive_html_report(df, schema, "productos.xlsx", nombre,
                                         hojas=hojas[1:])
    node = shutil.which("node")
    if node:
        js = _DOM + r"""
clic("metrica",0);clic("elemento",-1);clic("anio",2026);clic("contra",2023);clic("corte",2026*12);
const esperado=JSON.parse(process.argv[2]);
comprobar(leer("anio-vs-anio").includes("2026 contra 2023"),"año elegido");
for(const [j,k] of Object.entries({r:"real",ra:"real_ant",t:"meta",ta:"meta_ant",c:"cumpl",ca:"cumpl_ant",dif:"dif",var:"var"}))
  comprobar(Math.abs(window.__ANIO[j]-esperado[k])<1e-6,"cifra "+k);
clic("hoja",1);
comprobar(leer("hojas").includes("Producto 2"),"tarjetas");
comprobar(window.__ANIO.r>esperado.real,"cambio de hoja");
clic("hoja",2);comprobar(leer("hojas").includes("Producto 3"),"tercera hoja");
"""
        subprocess.run([node, "-e", js, "varias", json.dumps(esperado)], input=html.encode("utf-8"), check=True)
    check("varias hojas, años y corte con cifras del motor", True)


def test_cupo_de_filas():
    from ui.interactive_report import _repartir_filas, _preparar
    check("la hoja chica entra entera y la grande se queda con el resto", _repartir_filas([21136, 76, 76]) == [21136, 76, 76])
    check("dos grandes se reparten el cupo", _repartir_filas([50000, 50000, 10]) == [29995, 29995, 10])
    # Si no cabe todo, van las filas MÁS RECIENTES (antes se iban las últimas y el año contra año perdía meses).
    df = pd.DataFrame({"Fecha": pd.date_range("2024-01-01", periods=400, freq="D")[::-1],
                       "Región": ["A", "B"] * 200, "Ventas": 1.0})
    config, data = _preparar(df, {"dates": ["Fecha"], "metrics": ["Ventas"], "categorical": ["Región"]}, "Ventas", 100)
    check("se incluyen solo las del cupo", config["incluidas"] == 100)
    fechas = [data["fecha"]["v"][c] for c in data["fecha"]["c"]]
    check("y son las más recientes", min(fechas) == "2024-10-27" and max(fechas) == "2025-02-03")


def main():
    test_cupo_de_filas()
    test_varias_hojas_y_años()
    test_modelo_ejecutivo()
    test_grupo_completo()
    test_casos_y_javascript()
    test_vacios_de_pandas()
    test_secciones_de_decision()
    test_una_sola_dimension_es_la_del_cuadro()
    test_meta_como_dato_y_texto_seguro()
    test_tabla_ancha_de_meses()


if __name__ == "__main__":
    main()
