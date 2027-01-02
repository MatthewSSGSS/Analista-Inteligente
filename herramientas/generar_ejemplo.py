"""Genera los archivos de ejemplo de la app (assets/ejemplo/es y assets/ejemplo/en).

    python herramientas/generar_ejemplo.py            (todos)
    python herramientas/generar_ejemplo.py cuadre     (solo «¿Por qué no cuadra?»)

Todo es INVENTADO: la empresa, las personas, los clientes y las cifras. Solo los municipios son reales, para que el
mapa funcione. Los dos idiomas salen de la misma tabla: mismas cifras, otros encabezados y otras palabras.

El libro principal trae historias puestas a propósito, una por pantalla (la guía `core/guia.py` las cuenta y
`tests/guia_test.py` comprueba que la app las encuentra). Si se cambia una historia aquí, hay que cambiarla allá.

- Valledupar pierde ventas desde octubre y suben sus quejas.
- Kevin Ospina deja de registrar ventas desde noviembre.
- Daniela Quintero crece todo el año y supera su meta aunque vende poco; Andrés Peña es quien más vende y no llega.
- Laura Mejía casi no vende Snacks. El canal Digital crece y el Tradicional cae.
- Clientes dormidos, nuevos, recuperados y perdidos.
- Ventas anuladas y devueltas, ciudades mal escritas, filas repetidas y ventas con un cero de más.
- Diciembre va por el día 18: hay un mes en curso para el avance, la proyección y el simulador.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "assets" / "ejemplo"
CORTE = pd.Timestamp("2026-12-18")
MESES = pd.period_range("2025-01", "2026-12", freq="M")

# Región › supervisor › (asesor, peso, municipio). El peso es cuánto vende en un mes normal.
EQUIPO = {
    ("Caribe", "Ricardo Salazar"): [("Kevin Ospina", .9, "Barranquilla"), ("Daniela Quintero", .55, "Santa Marta"),
                                    ("Óscar Fuentes", 1.0, "Cartagena de Indias"), ("Karen Polo", 1.0, "Valledupar")],
    ("Andina", "Diana Forero"): [("Andrés Peña", 2.1, "Bogotá, D.C."), ("Natalia Murillo", 1.2, "Bogotá, D.C."),
                                 ("Julián Rojas", .9, "Tunja"), ("Paula Gil", 1.0, "Bucaramanga")],
    ("Noroccidente", "Camilo Rincón"): [("Laura Mejía", 1.3, "Medellín"), ("Santiago Vélez", 1.1, "Medellín"),
                                        ("Marcela Duque", .8, "Manizales"), ("Felipe Arango", .9, "Pereira")],
    ("Pacífico", "Mónica Arrieta"): [("Valentina Caicedo", 1.2, "Cali"), ("Esteban Lozano", 1.0, "Cali"),
                                     ("Yuliana Ramos", .7, "Popayán"), ("Iván Burbano", .8, "Pasto")],
}
DEPARTAMENTO = {"Barranquilla": "Atlántico", "Santa Marta": "Magdalena", "Cartagena de Indias": "Bolívar",
                "Valledupar": "Cesar", "Bogotá, D.C.": "Bogotá, D.C.", "Tunja": "Boyacá", "Bucaramanga": "Santander",
                "Medellín": "Antioquia", "Manizales": "Caldas", "Pereira": "Risaralda", "Cali": "Valle del Cauca",
                "Popayán": "Cauca", "Pasto": "Nariño"}
# producto: (precio, costo como parte del precio, peso)
PRODUCTOS = {"Bebidas": (4500, .66, 1.3), "Snacks": (3200, .58, 1.2), "Café": (18000, .62, .7), "Aseo": (9500, .7, .9),
             "Lácteos": (5200, .74, 1.0), "Congelados": (14000, .69, .6)}
CANALES = ["Tradicional", "Supermercados", "Restaurantes", "Digital"]
ESTACION = {1: .8, 2: .87, 3: .95, 4: .96, 5: 1.02, 6: 1.1, 7: 1.0, 8: 1.0, 9: .98, 10: 1.04, 11: 1.1, 12: 1.3}
TIPOS = ["Tienda", "Mercado", "Restaurante", "Cafetería", "Minimercado", "Panadería"]
NOMBRES = ["El Roble", "San Luis", "La Esquina", "Buenavista", "El Faro", "Las Palmas", "La Colina", "El Puente", "Santa Ana",
           "Los Pinos", "La Estación", "El Molino", "Villa Nueva", "El Jardín", "La Plaza", "Monteverde", "El Mirador",
           "La Fuente", "Los Andes", "El Trébol", "Río Claro", "La Merced", "El Portal", "San Jorge", "La Cosecha",
           "El Dorado", "Altamira", "La Gaviota"]

# Español → inglés: encabezados, hojas y valores (los nombres de personas y municipios no cambian).
EN = {
    "Fecha": "Date", "Región": "Region", "Departamento": "Department", "Municipio": "City", "Canal": "Channel",
    "Supervisor": "Supervisor", "Cod asesor": "Rep code", "Asesor": "Sales rep", "Cliente": "Customer",
    "Producto": "Product", "Unidades": "Units", "Valor neto": "Net amount", "Costo": "Cost", "Meta": "Goal",
    "Quejas": "Complaints", "Estado": "Status", "Situación": "Status", "Moneda": "Currency", "Nombre": "First name", "Apellidos": "Last name",
    "Cédula": "ID number", "Cédula asesor": "Rep ID number", "Cargo": "Job title", "Visitas": "Visits", "Efectividad (%)": "Effectiveness (%)",
    "Satisfacción": "Satisfaction", "Horas de capacitación": "Training hours", "Categoría": "Category",
    "Punto de venta": "Store", "Código PDV": "Store code", "Código M.": "Store code", "Tipo": "Type", "Ciudad": "City",
    "Ventas": "Sales", "Parámetro": "Parameter", "Valor": "Value", "Nombre completo": "Full name", "Guía": "Tracking number",
    "Fecha de despacho": "Ship date", "Transportadora": "Carrier", "Destino": "Destination", "Días de entrega": "Delivery days",
    "Peso (kg)": "Weight (kg)", "Costo de flete": "Freight cost", "Resultado": "Score", "Pedidos": "Orders", "Clientes": "Customers", "ago-26": "aug-26", "Ago": "Aug",
    "Caribe": "Caribbean", "Andina": "Andean", "Noroccidente": "Northwest", "Pacífico": "Pacific",
    "Tradicional": "Traditional", "Supermercados": "Supermarkets", "Restaurantes": "Restaurants", "Digital": "Online",
    "Bebidas": "Beverages", "Café": "Coffee", "Aseo": "Cleaning", "Lácteos": "Dairy", "Congelados": "Frozen",
    "Facturada": "Invoiced", "Anulada": "Cancelled", "Devolución": "Return", "Asesor comercial": "Sales representative",
    "Consumo diario": "Daily goods", "Despensa": "Pantry", "Hogar": "Household", "Frío": "Chilled",
    "Entregado": "Delivered", "En tránsito": "In transit", "Con novedad": "Exception",
    "Tienda": "Shop", "Mercado": "Market", "Restaurante": "Restaurant", "Cafetería": "Coffee shop",
    "Minimercado": "Mini market", "Panadería": "Bakery", "Oct": "Oct", "Nov": "Nov", "Dic": "Dec",
    "Fecha venta": "Sale date", "Vendedor": "Salesperson", "Línea": "Product line",
    "Días hábiles del mes": "Business days in the month", "Descuento máximo (%)": "Maximum discount (%)",
}
ARCHIVOS_EN = {
    "1 Ventas de ejemplo.xlsx": "1 Sample sales.xlsx", "Ventas octubre 2026.xlsx": "Sales October 2026.xlsx",
    "Ventas noviembre 2026.xlsx": "Sales November 2026.xlsx", "Ventas corte 18-12-2026.xlsx": "Sales cut 18-12-2026.xlsx",
    "Metas 2026.xlsx": "Goals 2026.xlsx", "Equipo comercial.xlsx": "Sales team.xlsx", "Productos.csv": "Products.csv",
    "Estructura del equipo.xlsx": "Team structure.xlsx", "Puntos de venta.xlsx": "Stores.xlsx",
    "Metas diciembre 2026.xlsx": "Goals December 2026.xlsx", "Ventas diarias diciembre.csv": "Daily sales December.csv",
    "Cierre octubre 2026.xlsx": "Close October 2026.xlsx", "Cierre noviembre 2026.xlsx": "Close November 2026.xlsx",
    "Informe de gerencia 2026.xlsx": "Management report 2026.xlsx",
    "Evaluación octubre 2026.xlsx": "Evaluation October 2026.xlsx",
    "Evaluación noviembre 2026.xlsx": "Evaluation November 2026.xlsx", "Despachos diciembre 2026.xlsx": "Shipments December 2026.xlsx",
}
TITULOS_EN = {"PEDIDOS POR REGIÓN 2026": "ORDERS BY REGION 2026"}
HOJAS_EN = {"Informe": "Report", "Ventas": "Sales", "Equipo": "Team", "Parámetros": "Parameters", "Metas": "Goals", "Puntos": "Stores",
            "Cierre": "Close", "Evaluación": "Evaluation", "Despachos": "Shipments", "Estructura": "Structure"}


def asesores() -> pd.DataFrame:
    filas = []
    for (region, sup), gente in EQUIPO.items():
        for nombre, peso, ciudad in gente:
            i = len(filas) + 1
            filas.append({"Región": region, "Supervisor": sup, "Asesor": nombre, "peso": peso, "Municipio": ciudad,
                          "Cod asesor": f"A{100 + i}", "Cédula": 1000200300 + i * 7919})
    return pd.DataFrame(filas)


def clientes(rng) -> pd.DataFrame:
    """Diez clientes por asesor, cada uno con su historia de compra."""
    filas, usados = [], set()
    for a in asesores().itertuples():
        for k in range(10):
            while True:
                nombre = (TIPOS[rng.integers(len(TIPOS))], NOMBRES[rng.integers(len(NOMBRES))])
                if nombre not in usados:
                    usados.add(nombre)
                    break
            filas.append({"Asesor": a.Asesor, "tipo": nombre[0], "propio": nombre[1], "peso_c": float(rng.uniform(.6, 1.5)),
                          "canal": str(rng.choice(CANALES, p=[.42, .27, .19, .12])), "historia": "fiel"})
    c = pd.DataFrame(filas)
    c["peso_c"] /= c.groupby("Asesor")["peso_c"].transform("mean")          # la cartera de cada uno pesa lo mismo: 10
    # Historias de cliente, repartidas fuera de los asesores que ya tienen la suya.
    libres = c.index[~c["Asesor"].isin(["Kevin Ospina", "Karen Polo", "Daniela Quintero"])].to_numpy()
    elegidos = rng.permutation(libres)
    for historia, cuantos in (("dormido", 9), ("nuevo", 6), ("nuevo_antes", 5), ("perdido", 6), ("recuperado", 4), ("riesgo", 5)):
        c.loc[elegidos[:cuantos], "historia"] = historia
        elegidos = elegidos[cuantos:]
    c.loc[c["Asesor"].eq("Karen Polo") & (c.groupby("Asesor").cumcount() < 4), "historia"] = "valledupar"
    return c


def compra(historia: str, mes: pd.Period, azar: int = 0) -> float:
    """Cuánto compra ese mes frente a lo suyo (0 = no compra)."""
    m = mes.ordinal - pd.Period("2026-12", "M").ordinal          # 0 = diciembre de 2026
    if historia == "dormido":
        return 0 if m >= -1 else 1
    if historia == "nuevo":
        return 1 if m >= -1 else 0
    if historia == "nuevo_antes":                              # la camada de septiembre: la mitad vuelve cada mes
        return 1 if m == -3 or (m > -3 and (m + azar) % 2 == 0) else 0
    if historia == "perdido":
        return 1 if m <= -5 else 0
    if historia == "recuperado":
        return 0 if -5 <= m <= -2 else 1
    if historia == "riesgo":
        return .3 if m >= -1 else 1
    if historia == "valledupar":
        return 0 if m >= -2 else 1
    return 1


def ventas(rng) -> pd.DataFrame:
    gente, cartera = asesores().set_index("Asesor"), clientes(rng)
    nombres, pesos = list(PRODUCTOS), np.array([p[2] for p in PRODUCTOS.values()])
    filas = []
    for i_mes, mes in enumerate(MESES):
        for c in cartera.itertuples():
            a = gente.loc[c.Asesor]
            if c.Asesor == "Kevin Ospina" and mes >= pd.Period("2026-11", "M"):
                continue
            factor = compra(c.historia, mes, c.Index)
            if not factor:
                continue
            crece = 1 + .004 * i_mes
            if c.Asesor == "Daniela Quintero" and mes.year == 2026:
                crece *= 1 + .055 * mes.month
            if c.Asesor == "Andrés Peña" and mes >= pd.Period("2026-08", "M"):
                crece *= .84
            if c.Asesor == "Karen Polo" and mes >= pd.Period("2026-10", "M"):
                crece *= .8
            crece *= {"Digital": 1 + .035 * i_mes, "Tradicional": 1 - .009 * i_mes}.get(c.canal, 1)
            p = pesos.copy()
            if c.Asesor == "Laura Mejía":
                p[nombres.index("Snacks")] = .12
            lineas = int(rng.integers(2, 4))
            for k in range(lineas):
                prod = nombres[rng.choice(len(nombres), p=p / p.sum())]
                precio, parte, _p = PRODUCTOS[prod]
                # El café sube de precio a mitad de 2026 y se vende menos.
                sube = prod == "Café" and mes >= pd.Period("2026-07", "M")
                precio = precio * (1.05 if mes.year == 2026 else 1) * (1.16 if sube else 1)
                base = 640_000 * a.peso * c.peso_c * ESTACION[mes.month] * crece * factor * (.82 if sube else 1) * 2.5 / lineas
                unidades = max(1, int(round(base * rng.uniform(.88, 1.12) / precio)))
                tramo = mes.days_in_month / lineas                    # las compras de un cliente se reparten en el mes
                dia = int(min(mes.days_in_month, k * tramo + rng.integers(1, int(tramo) + 2)))
                fecha = mes.to_timestamp() + pd.Timedelta(days=dia - 1)
                if fecha.weekday() == 6:                             # los domingos no se factura
                    fecha += pd.Timedelta(days=1 if dia < mes.days_in_month else -1)
                queja = rng.random() < (.3 if c.Asesor == "Karen Polo" and mes >= pd.Period("2026-09", "M") else .035)
                filas.append({
                    "Fecha": fecha, "Región": a["Región"], "Departamento": DEPARTAMENTO[a.Municipio], "Municipio": a.Municipio,
                    "Canal": c.canal, "Supervisor": a.Supervisor, "Cod asesor": a["Cod asesor"], "Asesor": c.Asesor,
                    "Cliente": (c.tipo, c.propio), "Producto": prod, "Unidades": unidades,
                    "Valor neto": int(round(unidades * precio, -2)),
                    "Costo": int(round(unidades * precio * parte * rng.uniform(.96, 1.04), -2)),
                    "Quejas": int(queja), "Situación": "Facturada", "Moneda": "COP"})
    v = pd.DataFrame(filas)
    v = v[v["Fecha"] <= CORTE].sort_values(["Fecha", "Asesor"], kind="stable").reset_index(drop=True)
    return v


def con_metas(v: pd.DataFrame, rng) -> pd.DataFrame:
    """La meta de cada asesor y mes, repetida en sus filas: lo que se le puede pedir según lo suyo, no lo que vendió."""
    peso = asesores().set_index("Asesor")["peso"]
    normal = 640_000 * 10 * 2.5
    # Cuánto se le pide a cada uno frente a lo que vende normalmente (algunos con meta holgada, otros exigente).
    exige = {"Andrés Peña": 1.06, "Valentina Caicedo": .9, "Santiago Vélez": .92, "Paula Gil": .9, "Natalia Murillo": .93,
             "Felipe Arango": .88, "Óscar Fuentes": .95, "Iván Burbano": .9, "Esteban Lozano": .96, "Julián Rojas": .92}
    llave = v[["Asesor"]].assign(mes=v["Fecha"].dt.to_period("M"))
    metas = {}
    for asesor, mes in llave.drop_duplicates().itertuples(index=False):
        base = normal * peso[asesor] * (1.2 if mes == MESES[-1] else ESTACION[mes.month]) * (1.06 if mes.year == 2026 else .98) * exige.get(asesor, 1.0)
        metas[(asesor, mes)] = int(round(base * float(rng.uniform(.97, 1.03)), -5))
    v = v.copy()
    v.insert(v.columns.get_loc("Quejas"), "Meta", [metas[k] for k in llave.itertuples(index=False, name=None)])
    return v


def ensuciar(v: pd.DataFrame, rng) -> pd.DataFrame:
    """Lo que trae un archivo de verdad: anuladas, devoluciones, ciudades mal escritas, ceros de más y filas repetidas."""
    v = v.copy()
    libre = v.index[v["Fecha"] < "2026-12-01"].to_numpy()
    orden = rng.permutation(libre)
    v.loc[orden[:70], "Situación"] = "Anulada"
    v.loc[orden[70:115], "Situación"] = "Devolución"
    marta = [i for i in orden[115:] if v.at[i, "Municipio"] == "Santa Marta"][:7]
    quilla = [i for i in orden[115:] if v.at[i, "Municipio"] == "Barranquilla"][:9]
    v.loc[marta, "Municipio"], v.loc[quilla, "Municipio"] = "Santa Martha", "Barranqulla"
    ceros = [i for i in orden[400:] if v.at[i, "Fecha"].year == 2025][:4]
    v.loc[ceros, ["Unidades", "Valor neto", "Costo"]] *= 10
    repetidas = v.loc[orden[800:812]]
    return pd.concat([v, repetidas]).sort_values("Fecha", kind="stable").reset_index(drop=True)


def equipo(rng) -> pd.DataFrame:
    filas = []
    for i_mes, mes in enumerate(MESES[12:-1]):
        for a in asesores().itertuples():
            nombre, apellido = a.Asesor.split(" ", 1)
            buena = {"Daniela Quintero": 1.25, "Karen Polo": .82, "Andrés Peña": .95}.get(a.Asesor, 1)
            filas.append({"Fecha": mes.to_timestamp(), "Nombre": nombre, "Apellidos": apellido, "Cédula": a.Cédula,
                          "Cargo": "Asesor comercial", "Región": a.Región, "Supervisor": a.Supervisor,
                          "Visitas": int(rng.integers(70, 96) * buena), "Efectividad (%)": round(float(rng.uniform(27, 38) * buena), 1),
                          "Satisfacción": round(float(min(5, rng.uniform(3.8, 4.4) * (.9 + .1 * buena))), 2),
                          "Horas de capacitación": int(rng.integers(2, 9))})
    return pd.DataFrame(filas)


def despachos(v: pd.DataFrame, rng) -> pd.DataFrame:
    d = v[v["Fecha"] >= "2026-12-01"].reset_index(drop=True)
    n = len(d)
    estado = np.where(d["Fecha"] > CORTE - pd.Timedelta(days=3), "En tránsito", rng.choice(["Entregado", "Con novedad"], n, p=[.93, .07]))
    return pd.DataFrame({"Guía": [f"G{70000 + i}" for i in range(n)], "Fecha de despacho": d["Fecha"], "Cliente": d["Cliente"],
                         "Destino": d["Municipio"], "Transportadora": rng.choice(["Ruta Uno", "Carga Ágil", "Envíos del Valle"], n),
                         "Peso (kg)": rng.integers(5, 90, n), "Costo de flete": rng.integers(12, 70, n) * 1000,
                         "Días de entrega": rng.integers(1, 7, n), "Estado": estado})


# ── Escribir ──────────────────────────────────────────────────────────────
def traducir(df: pd.DataFrame, idioma: str) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == object:
            def valor(x):
                if isinstance(x, tuple):                 # cliente: (tipo, nombre propio)
                    return f"{x[1]} {EN[x[0]]}" if idioma == "en" else f"{x[0]} {x[1]}"
                return EN.get(x, x) if idioma == "en" and isinstance(x, str) else x
            df[col] = df[col].map(valor)
    return df.rename(columns=EN) if idioma == "en" else df


def imagen_de_tabla(df: pd.DataFrame) -> bytes:
    """Una tabla «pegada como imagen», para mostrar la lectura de imágenes (OCR)."""
    from PIL import Image, ImageDraw, ImageFont
    letra, negra = (ImageFont.truetype(f"C:/Windows/Fonts/{f}", 24) for f in ("arial.ttf", "arialbd.ttf"))
    anchos, alto = [230] + [120] * (len(df.columns) - 1), 46
    im = Image.new("RGB", (sum(anchos) + 2, alto * (len(df) + 2) + 2), "white")
    d = ImageDraw.Draw(im)
    d.text((sum(anchos) // 2 + 60, 10), "2026", font=negra, fill="#111827")          # el año, encima de los meses
    for f, fila in enumerate([list(df.columns)] + df.astype(str).values.tolist(), start=1):
        x = 1
        for ancho, texto in zip(anchos, fila):
            d.rectangle([x, 1 + f * alto, x + ancho, 1 + (f + 1) * alto], outline="#C7CBD6", fill="#4F46E5" if f == 1 else "white")
            d.text((x + 12, 10 + f * alto), str(texto), font=negra if f == 1 else letra, fill="white" if f == 1 else "#111827")
            x += ancho
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def escribir(ruta: Path, hojas: dict[str, pd.DataFrame], idioma: str, ocultas=(), imagen: tuple | None = None) -> None:
    nombre = ARCHIVOS_EN[ruta.name] if idioma == "en" else ruta.name
    ruta = DESTINO / idioma / ruta.parent / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tablas = {(HOJAS_EN[h] if idioma == "en" else h): traducir(d, idioma) for h, d in hojas.items()}
    if ruta.suffix == ".csv":
        next(iter(tablas.values())).to_csv(ruta, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d", lineterminator="\n")
        return
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl", datetime_format="yyyy-mm-dd") as w:
        for h, d in tablas.items():
            d.to_excel(w, sheet_name=h, index=False)
            hoja = w.sheets[h]
            hoja.freeze_panes = "A2"
            hoja.auto_filter.ref = hoja.dimensions
            for n, col in enumerate(d.columns, 1):
                celda = hoja.cell(1, n)
                celda.font, celda.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="4F46E5")
                hoja.column_dimensions[get_column_letter(n)].width = min(32, max(11, len(str(col)) + 3, int(d[col].astype(str).str.len().quantile(.9)) + 2))
        if imagen:                                               # (hoja, título, tabla) → pegada debajo de la tabla
            from openpyxl.drawing.image import Image as ImagenXL
            h, titulo, tabla = imagen
            hoja = w.sheets[HOJAS_EN[h] if idioma == "en" else h]
            fila = hoja.max_row + 3
            hoja.cell(fila, 1, TITULOS_EN[titulo] if idioma == "en" else titulo).font = Font(bold=True, size=13)
            hoja.add_image(ImagenXL(io.BytesIO(imagen_de_tabla(traducir(tabla, idioma)))), f"A{fila + 1}")
        for h in ocultas:
            w.sheets[HOJAS_EN[h] if idioma == "en" else h].sheet_state = "hidden"
        # Fecha fija: volver a generar los mismos datos no cambia la autoría del archivo.
        w.book.properties.creator = "Ejemplo"
        w.book.properties.created = w.book.properties.modified = CORTE.to_pydatetime()
    ruta.write_bytes(buf.getvalue())


def otro_informe(sucias: pd.DataFrame) -> pd.DataFrame:
    """«Informe de gerencia»: las mismas ventas de 2026 con otros encabezados y cuatro diferencias puestas a propósito.

    - Cortó el 10 de diciembre (el libro principal llega al 18).
    - Trae dos veces quince ventas de Natalia Murillo de noviembre.
    - No trae a Iván Burbano.
    - Doce ventas de Santiago Vélez de septiembre tienen otro valor (un descuento que solo se aplicó en uno)."""
    d = sucias[(sucias["Fecha"] >= "2025-01-01") & (sucias["Fecha"] <= "2026-12-10") & (sucias["Asesor"] != "Iván Burbano")]
    d = d[["Fecha", "Asesor", "Cliente", "Producto", "Valor neto"]].copy()
    mes = d["Fecha"].dt.to_period("M")
    corregidas = d.index[(d["Asesor"] == "Santiago Vélez") & (mes == "2026-09")][:12]
    d.loc[corregidas, "Valor neto"] = (d.loc[corregidas, "Valor neto"] * .9).round(-2)
    dobles = d[(d["Asesor"] == "Natalia Murillo") & (mes == "2026-11")].head(15)
    d = pd.concat([d, dobles]).sort_values(["Fecha", "Asesor"], kind="stable")
    return d.rename(columns={"Fecha": "Fecha venta", "Asesor": "Vendedor", "Producto": "Línea", "Valor neto": "Ventas"}).reset_index(drop=True)


def generar(solo: str = "") -> None:
    rng = np.random.default_rng(20261218)
    limpias = con_metas(ventas(rng), rng)
    sucias = ensuciar(limpias, rng)
    for lang in ("es", "en"):
        escribir(Path("cuadre") / "Informe de gerencia 2026.xlsx", {"Informe": otro_informe(sucias)}, lang)
    if solo == "cuadre":
        return
    gente = asesores()
    ev = equipo(rng)
    parametros = pd.DataFrame({"Parámetro": ["Días hábiles del mes", "Descuento máximo (%)"], "Valor": [25, 12]})
    de = lambda mes: limpias[limpias["Fecha"].dt.to_period("M") == pd.Period(mes, "M")]
    cortas = ["Fecha", "Cod asesor", "Producto", "Unidades", "Valor neto"]
    meta = limpias[limpias["Fecha"] >= "2026-10-01"].assign(m=lambda d: d["Fecha"].dt.month).drop_duplicates(["Asesor", "m"])
    metas_anchas = (meta.pivot(index="Cod asesor", columns="m", values="Meta")
                    .rename(columns={10: "Oct", 11: "Nov", 12: "Dic"}).reset_index())
    metas_anchas.columns.name = None
    for a, b in (("Nov", "Oct"), ("Dic", "Nov")):           # quien dejó de registrar también tenía meta
        metas_anchas[a] = metas_anchas[a].fillna(metas_anchas[b])
    productos = pd.DataFrame({"Producto": list(PRODUCTOS), "Categoría": ["Consumo diario", "Consumo diario", "Despensa", "Hogar", "Frío", "Frío"]})
    corte = de("2026-12").groupby(["Cod asesor", "Producto"], as_index=False)[["Unidades", "Valor neto"]].sum()

    # Puntos de venta: uno por cliente activo, con código.
    puntos = limpias[limpias["Fecha"] >= "2026-06-01"].drop_duplicates("Cliente")[["Cliente", "Asesor", "Municipio"]].reset_index(drop=True)
    puntos["cod"] = 70001 + np.arange(len(puntos))
    puntos["Tipo"] = puntos["Cliente"].map(lambda x: x[0])
    diarias = de("2026-12").merge(puntos[["Cliente", "cod"]], on="Cliente").groupby(["Fecha", "cod"], as_index=False)["Valor neto"].sum()
    dic = metas_anchas.set_index("Cod asesor")["Dic"]
    por_punto = puntos.merge(gente[["Asesor", "Cod asesor"]], on="Asesor")
    cuantos = por_punto.groupby("Asesor")["cod"].transform("count")
    metas_pdv = pd.DataFrame({"Código PDV": por_punto["cod"].map(lambda c: f"{c:08d}"),
                              "Meta": (por_punto["Cod asesor"].map(dic) / cuantos).round(-4).astype(int)}).sort_values("Código PDV")

    def cierre(mes):
        g = de(mes).groupby(["Región", "Municipio", "Canal", "Supervisor", "Asesor"], as_index=False)[["Unidades", "Valor neto"]].sum()
        return g

    def evaluacion(mes):
        d = ev[ev["Fecha"].dt.to_period("M") == pd.Period(mes, "M")]
        return pd.DataFrame({"Cédula": d["Cédula"], "Nombre completo": d["Nombre"] + " " + d["Apellidos"], "Supervisor": d["Supervisor"],
                             "Fecha": d["Fecha"], "Visitas": d["Visitas"], "Resultado": d["Efectividad (%)"]})

    # Un informe como los que se arman a mano: los meses en columnas y, debajo, una tabla pegada como imagen.
    ancho = limpias[(limpias["Fecha"] >= "2026-07-01") & (limpias["Fecha"] < "2026-12-01")]
    informe = ancho.pivot_table(index="Región", columns=ancho["Fecha"].dt.month, values="Valor neto", aggfunc="sum").reset_index()
    informe.columns = ["Región"] + [f"{m}-26" for m in ("jul", "ago", "sep", "oct", "nov")]
    # El lector de imágenes reconoce tablas con los meses en una fila, que es como se pegan estos cuadros.
    foto = ancho.pivot_table(index="Región", columns=ancho["Fecha"].dt.month, values="Valor neto", aggfunc="count").reset_index()
    foto.columns = ["Región", "Jul", "Ago", "Sep", "Oct", "Nov"]

    for lang in ("es", "en"):
        escribir(Path("1 Ventas de ejemplo.xlsx"), {"Ventas": sucias, "Equipo": ev, "Informe": informe, "Parámetros": parametros}, lang,
                 ocultas=["Parámetros"], imagen=("Informe", "PEDIDOS POR REGIÓN 2026", foto))
        v = Path("varios")
        escribir(v / "Ventas octubre 2026.xlsx", {"Ventas": de("2026-10")[cortas]}, lang)
        escribir(v / "Ventas noviembre 2026.xlsx", {"Ventas": de("2026-11")[cortas]}, lang)
        escribir(v / "Ventas corte 18-12-2026.xlsx", {"Ventas": corte}, lang)
        escribir(v / "Metas 2026.xlsx", {"Metas": metas_anchas}, lang)
        escribir(v / "Equipo comercial.xlsx", {"Equipo": gente[["Cod asesor", "Asesor", "Supervisor", "Región"]]}, lang)
        escribir(v / "Productos.csv", {"Ventas": productos}, lang)
        e = Path("estructura")
        escribir(e / "Estructura del equipo.xlsx", {"Estructura": gente[["Región", "Supervisor", "Asesor", "Cédula"]].rename(columns={"Cédula": "Cédula asesor"})}, lang)
        escribir(e / "Puntos de venta.xlsx", {"Puntos": puntos.rename(columns={"cod": "Código PDV", "Cliente": "Punto de venta", "Municipio": "Ciudad"})[
            ["Código PDV", "Punto de venta", "Asesor", "Ciudad", "Tipo"]]}, lang)
        escribir(e / "Metas diciembre 2026.xlsx", {"Metas": metas_pdv}, lang)
        escribir(e / "Ventas diarias diciembre.csv", {"Ventas": diarias.rename(columns={"cod": "Código PDV", "Valor neto": "Ventas"})}, lang)
        c = Path("comparar")
        escribir(c / "Cierre octubre 2026.xlsx", {"Cierre": cierre("2026-10")}, lang)
        escribir(c / "Cierre noviembre 2026.xlsx", {"Cierre": cierre("2026-11")}, lang)
        s = Path("seguimiento")
        escribir(s / "Evaluación octubre 2026.xlsx", {"Evaluación": evaluacion("2026-10")}, lang)
        escribir(s / "Evaluación noviembre 2026.xlsx", {"Evaluación": evaluacion("2026-11")}, lang)
        rng2 = np.random.default_rng(7)
        escribir(Path("logistica") / "Despachos diciembre 2026.xlsx", {"Despachos": despachos(limpias, rng2)}, lang)


if __name__ == "__main__":
    generar(sys.argv[1] if len(sys.argv) > 1 else "")
    for f in sorted(DESTINO.rglob("*.*")):
        print(f"{f.stat().st_size / 1024:7.0f} KB  {f.relative_to(DESTINO)}")
    sys.exit(0)
