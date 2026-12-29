"""Los mismos movimientos se leen igual con encabezados en español o en inglés."""
import re
import warnings

import pandas as pd

from core import clientes, depurar, estructura, organizar
from core.abreviaturas import nombre_legible
from core.consolidar import HECHOS, MAESTRO, METAS, consolidar, metas_para, periodo_de_nombre
from core.contexto import real_y_meta
from core.dashboard_engine import build_dashboard
from core.dates import detect_date
from core.encabezados import RE_PERSONA_INGLES
from core.finanzas import lectura_financiera
from core.idioma import en_idioma
from core.loader import load_workbook
from core.performance import columna_meta
from core.profile import profile_sheet
from varios_archivos_datos import Subida, _excel, ventas

NOMBRES = {
    "Fecha": "Order Date", "Factura": "Invoice No", "Asesor": "Sales Rep",
    "Región": "Territory", "Cliente": "Customer", "Producto": "Product",
    "Ciudad": "City", "Canal": "Channel", "Cantidad": "Qty", "Valor neto": "Net Amount",
    "Costo unitario": "Unit Cost", "Descuento %": "Discount %", "Situación": "Status", "Meta": "Target",
}


def revisar(etiqueta, condicion):
    if not condicion:
        raise AssertionError(etiqueta)
    print("OK", etiqueta)


def movimientos():
    filas = []
    for mes in ("2026-01", "2026-02", "2026-03"):
        for grupo, (rep, region, ciudad, importe, meta) in enumerate([
            ("Rep 01", "North", "Bogota", 80, 2600),
            ("Rep 02", "South", "Cali", 100, 3300),
            ("Rep 03", "East", "Medellin", 150, 8700),
        ]):
            for i in range(72):
                filas.append({
                    "Fecha": f"{mes}-{1 + i % 28:02d}", "Factura": 100000 + len(filas),
                    "Asesor": rep, "Región": region, "Cliente": f"Shop {grupo}-{i % 7}",
                    "Producto": ["Laptop", "Phone"][i % 2], "Ciudad": ciudad,
                    "Canal": ["Retail", "Online"][i % 2], "Cantidad": 1 + i % 5,
                    "Valor neto": importe, "Costo unitario": 12 + i % 3, "Descuento %": .15,
                    "Situación": "Anulada" if i % 12 == 0 else "Pagada", "Meta": meta,
                })
    return pd.DataFrame(filas)


def calcular(crudo, nombres, idioma):
    def col(c):
        return nombres.get(c, c)

    f = crudo.rename(columns=nombres).copy()
    if nombres:
        f["Status"] = f["Status"].map({"Anulada": "Cancelled", "Pagada": "Paid"})
    with en_idioma(idioma):
        item = profile_sheet(f)
        df, perfil = item["processed"], item["profile"]
        schema = perfil["schema"]
        db = build_dashboard(df, perfil)
        metrica = col("Valor neto")
        revisar(f"{idioma} {col('Fecha')}: principal", db["primary_metric"] == metrica)
        revisar("la meta repetida se reconoce", columna_meta(df, schema, metrica) == col("Meta"))
        revisar("el cliente y su responsable se reconocen",
                clientes.columna_cliente(df, schema) == col("Cliente")
                and clientes.columna_responsable(df, schema, col("Cliente")) == col("Asesor"))
        revisar("no hay sugerencias de reescribir encabezados",
                not any(p["sugerido"] for p in organizar.revisar(df, schema)["nombres"]))
        reglas = depurar.sugerencias_filas(df, schema, metrica)
        revisar("se sugiere excluir el estado anulado", len(reglas) == 1 and reglas[0]["columna"] == col("Situación"))
        limpio, esquema = depurar.aplicar(df, schema, {"filas": reglas, "columnas": []})
        rm = real_y_meta(limpio, esquema, metrica, col("Asesor"))
        revisar("una meta por asesor y mes", rm["meta"].to_dict() == {
            "Rep 01": 7800, "Rep 02": 9900, "Rep 03": 26100,
        })
        finanzas = lectura_financiera(limpio, esquema)
        revisar("se leen ingreso y costo", finanzas["columnas"]["ingreso"] == metrica
                and finanzas["columnas"]["costo"] == col("Costo unitario"))
        clientes_con_historia = clientes.columna_cliente(limpio, esquema)
        roles = {rol: {k for k, v in ((k, col(k)) for k in NOMBRES) if v in esquema[rol]}
                 for rol in ("metrics", "dates", "ids", "categorical", "geography")}
        return (roles, rm["real"].tolist(), rm["cumpl"].sort_values(ascending=False).to_dict(),
                finanzas["ingresos"], finanzas["margen_meses"], limpio[clientes_con_historia].value_counts())


def dos_idiomas():
    filas = movimientos()
    base = calcular(filas, {}, "es")
    for idioma in ("en", "es"):
        variante = calcular(filas, NOMBRES, idioma)
        revisar("mismos papeles, cifras y ranking", base[:3] == variante[:3])
        revisar("mismos clientes", base[-1].equals(variante[-1]))
        for i in (3, 4):
            a, b = base[i], variante[i]
            if isinstance(a, list):
                a = [{k: v for k, v in x.items() if isinstance(v, (float, int, bool))} for x in a]
                b = [{k: v for k, v in x.items() if isinstance(v, (float, int, bool))} for x in b]
            revisar("mismas cifras financieras", a == b)

    ingles = filas.rename(columns=NOMBRES).rename(columns={"Target": "Quota"})
    ingles["Net Amount"] *= .5
    item = profile_sheet(ingles)
    df, schema = item["processed"], item["profile"]["schema"]
    revisar("se reconoce la cuota aunque su suma por fila supere 50 veces el total",
            columna_meta(df, schema, "Net Amount") == "Quota")
    meta = real_y_meta(df, schema, "Net Amount", "Sales Rep")["meta"]
    revisar("la cuota conserva el grano por persona y mes", meta.to_dict() == {
        "Rep 01": 7800, "Rep 02": 9900, "Rep 03": 26100,
    })


def varios_archivos():
    ago = ventas("2026-08-01", "2026-08-31", 1)
    sep = ventas("2026-09-01", "2026-09-30", 2)
    cambios = {"Cod Asesor": "Sales Rep ID", "Producto": "Product", "Unidades": "Qty",
               "Valor venta": "Net Amount"}
    ventas_ingles = lambda df: df.drop(columns="Fecha").rename(columns=cambios)
    clientes = sorted(set(ago["Cod Asesor"]) | set(sep["Cod Asesor"]))
    maestro = pd.DataFrame({"Sales Rep ID": [f"{c:07d}" for c in clientes],
                            "Sales Rep": [f"Rep {c}" for c in clientes]})
    metas = pd.DataFrame({
        "Sales Rep ID": clientes, "August": [9_000_000] * len(clientes),
        "September": [9_000_000] * len(clientes),
    })
    tablas = [
        ("Sales Aug-26.xlsx", "Data", ventas_ingles(ago)),
        ("Sales September 2026.xlsx", "Data", ventas_ingles(sep)),
        ("Sales Master.xlsx", "Directory", maestro),
        ("Sales Quotas 2026.xlsx", "Quotas", metas),
    ]
    libros = [load_workbook(Subida(archivo, _excel({hoja: df}))) for archivo, hoja, df in tablas]
    unido = consolidar(libros)
    revisar("archivos en inglés: movimientos, maestro y metas",
            [t["rol"] for t in unido["tablas"]] == [HECHOS, HECHOS, MAESTRO, METAS])
    base = unido["base"]
    mes = base[unido["fecha"]].dt.month
    revisar("identifica los meses por nombre y cruza el maestro",
            base.groupby(mes)["Net Amount"].sum().to_dict() == {
                8: ago["Valor venta"].sum(), 9: sep["Valor venta"].sum(),
            } and set(base["Sales Rep"]) == set(maestro["Sales Rep"]))
    tabla, serie = metas_para(unido, "Net Amount")
    revisar("la cuota cruza por asesor y mes con el importe",
            serie["claves"] == ["Sales Rep ID"] and tabla["Meta"].sum() == 18_000_000 * len(clientes))


def falsos_amigos():
    df = pd.DataFrame({
        "Date": pd.date_range("2026-01-01", periods=60),
        "Net Amount": [250] * 60, "Explanation": [100] * 60, "Subtotal": [400] * 60,
        "Itemized": ["First", "Second"] * 30, "County": ["Oak", "Fir"] * 30,
        "State": ["Drafting", "Review"] * 30, "Department": ["Support", "Sales"] * 30,
        "Account": ["Ledger 1", "Ledger 2"] * 30,
        "Status": ["Paid", "Cancelled", "Void", "Refunded", "Returned", "Test",
                   "Avoid", "Latest", "Grand Total", "Subtotal"] * 6,
    })
    item = profile_sheet(df)
    esquema = item["profile"]["schema"]
    sem = {x["column"]: x["semantic_type"] for x in esquema["semantic"]["columns"]}
    revisar("no se inventa región, producto, cliente ni estado",
            all(sem[c] == "unknown" for c in ("State", "Department", "Itemized", "Account"))
            and sem["County"] != "country")
    revisar("explanation y subtotal no se leen como meta", columna_meta(df, esquema, "Net Amount") is None)
    revisar("subtotal no se lee como un importe distinto", esquema["types"]["Subtotal"] == "Número")
    revisar("report no se lee como rep", not re.search(RE_PERSONA_INGLES, "Report", re.I))
    reglas = depurar.sugerencias_filas(df, esquema, "Net Amount")
    revisar("las palabras completas se excluyen y se conservan Avoid y Latest",
            {v.lower() for r in reglas for v in r["valores"]}
            == {"cancelled", "void", "refunded", "returned", "test", "grand total", "subtotal"})
    periodo, tasa, _ = detect_date(pd.Series(["Jan-26", "February 2026"]), "Month")
    revisar("Jan-26 es enero de 2026", tasa == 1 and periodo.tolist() == [
        pd.Timestamp("2026-01-01"), pd.Timestamp("2026-02-01"),
    ])
    revisar("el nombre del archivo entiende January y Jan",
            periodo_de_nombre("Sales January 2026.xlsx") == periodo_de_nombre("Sales Jan-26.xlsx"))
    datos = pd.DataFrame({"Month": ["January", "February"], "Year": [2025, 2026], "Net Amount": [150, 200]})
    procesado = profile_sheet(datos)["processed"]
    revisar("Month y Year se combinan sin modificar el dato",
            procesado["Month"].tolist() == datos["Month"].tolist()
            and procesado["__periodo_analisis__"].tolist() == [
                pd.Timestamp("2025-01-01"), pd.Timestamp("2026-02-01"),
            ])


def nombres_pegados_y_estados():
    """Otros sistemas exportan «NetAmount» o «netamount»; State puede traer estados de EE. UU."""
    n = 120
    df = pd.DataFrame({
        "OrderDate": pd.date_range("2026-01-01", periods=n), "InvoiceNo": range(9000, 9000 + n),
        "SalesRep": [f"Rep {i % 4}" for i in range(n)], "CustomerName": [f"Shop {i % 20}" for i in range(n)],
        "State": [("GA", "TX", "Michigan", "New York")[i % 4] for i in range(n)],
        "NetAmount": [100 + i % 7 for i in range(n)], "UnitCost": [30 + i % 5 for i in range(n)],
        "SalesTarget": [900] * n,
    })
    esquema = profile_sheet(df)["profile"]["schema"]
    sem = {x["column"]: x["semantic_type"] for x in esquema["semantic"]["columns"]}
    revisar("los nombres pegados se leen igual que con espacios",
            {c: sem[c] for c in ("OrderDate", "InvoiceNo", "SalesRep", "CustomerName", "NetAmount", "UnitCost")}
            == {"OrderDate": "date", "InvoiceNo": "id", "SalesRep": "employee", "CustomerName": "customer",
                "NetAmount": "revenue", "UnitCost": "cost"}
            and nombre_legible("netamount") == "net amount" and nombre_legible("DiasMora") == "DiasMora")
    revisar("CustomerName es la columna de clientes", clientes.columna_cliente(df, esquema) == "CustomerName")
    revisar("State con estados de EE. UU. es una región", sem["State"] == "region")
    revisar("Sales Target es la meta de Net Amount, no la de Unit Cost",
            columna_meta(df, esquema, "NetAmount") == "SalesTarget" and columna_meta(df, esquema, "UnitCost") is None)
    con_ventas = df.assign(Sales=[90] * n)
    revisar("si hay otra columna de ventas, la meta es de esa",
            columna_meta(con_ventas, profile_sheet(con_ventas)["profile"]["schema"], "NetAmount") is None)

    plan = pd.DataFrame({"Fecha": pd.date_range("2026-01-01", periods=n), "Asesor": [f"A {i % 4}" for i in range(n)],
                         "Plan": [(40, 80, 120)[i % 3] for i in range(n)], "Valor": [100] * n})
    revisar("«Plan» con el tipo de plan no es una meta",
            columna_meta(plan, profile_sheet(plan)["profile"]["schema"], "Valor") is None)


def estructura_sin_columnas():
    """El mensaje se veía como un error técnico: `t` era también una variable del cruce."""
    for lengua, inicio in (("es", "No se reconoció ninguna columna"), ("en", "No structure columns were recognized")):
        libro = {"filename": "x.xlsx", "sheets": {"H": profile_sheet(pd.DataFrame({"Color": ["a", "b"], "Peso": [1, 2]}))}}
        with en_idioma(lengua):
            try:
                estructura.cruzar([libro])
                mensaje = ""
            except ValueError as error:
                mensaje = str(error)
        revisar(f"estructura sin columnas reconocibles lo explica ({lengua})", mensaje.startswith(inicio))


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    dos_idiomas()
    varios_archivos()
    falsos_amigos()
    nombres_pegados_y_estados()
    estructura_sin_columnas()
