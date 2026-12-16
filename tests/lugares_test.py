"""Los lugares se ubican con los archivos de la app: ningún nombre sale a internet.

Nace de dos problemas: (1) los nombres de ciudad, región o país —y los de los puntos de venta, cuando venían en una
columna «Zona»— se mandaban a un servicio externo para pedir sus coordenadas; (2) sin ese servicio, un archivo de
España con Madrid y Sevilla terminaba en Cundinamarca y en el Valle, y una ciudad desconocida se dibujaba en el
centro del país como si fuera su sitio.
"""
import os
import socket
import sys
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pandas as pd  # noqa: E402

from core import lugares as L  # noqa: E402
from core.geo_engine import enrich_geography, geographic_summary  # noqa: E402
from core.profile import profile_sheet  # noqa: E402


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK {label}")


def _cerca(r, lat, lon, margen=0.3):
    return r["status"] == "ok" and abs(r["lat"] - lat) < margen and abs(r["lon"] - lon) < margen


def _hoja(**columnas):
    n = len(next(iter(columnas.values())))
    item = profile_sheet(pd.DataFrame({**columnas, "Ventas": range(100, 100 + n)}),
                         {"sheet_name": "H", "workbook_name": "h.xlsx"})
    return item["processed"], item["profile"]["schema"]


def test_nada_sale_a_internet():
    intentos = []

    def prohibido(*a, **k):
        intentos.append(a)
        raise OSError("sin red")

    with patch.object(socket, "create_connection", prohibido), patch.object(socket.socket, "connect", prohibido), \
            patch.object(socket, "getaddrinfo", prohibido):
        for columnas in ({"Ciudad": ["Bogotá", "Medellín", "Villa Inventada"]},
                         {"Zona": ["COMERCIAL PEREZ SAS", "TIENDA LOS ALPES", "PUNTO 14"]},
                         {"Ciudad": ["Monterrey", "Puebla"], "País": ["México", "México"]},
                         {"País": ["Colombia", "Perú", "Atlántida"]}):
            df, schema = _hoja(**columnas)
            enrich_geography.clear()
            geographic_summary.clear()
            geographic_summary(df, schema, "Ventas")
    check("ubicar ciudades, zonas, puntos y países no abre ninguna conexión", not intentos)
    fuentes = [RAIZ / "app.py", *(p for c in ("core", "ui", "visualization") for p in (RAIZ / c).rglob("*.py"))]
    con_servicio = [p.name for p in fuentes if "geopy" in p.read_text(encoding="utf-8")]
    check("ningún módulo usa un geocodificador externo", not con_servicio)
    check("geopy ya no se instala", "geopy" not in (RAIZ / "requirements.txt").read_text(encoding="utf-8"))


def test_nombres_de_colombia():
    for nombre, lat, lon in (("Bogotá", 4.65, -74.1), ("BOGOTA, D.C.", 4.65, -74.1), ("Cúcuta", 7.9, -72.5),
                             ("Cartagena", 10.4, -75.5), ("Tumaco", 1.8, -78.8), ("Baranquilla", 10.97, -74.8),
                             ("Antioquia", 6.24, -75.6), ("Guajira", 11.5, -72.9)):
        check(f"«{nombre}» se ubica", _cerca(L.ubicar_lugar(nombre, contexto="CO"), lat, lon))
    check("el departamento desempata los nombres repetidos",
          _cerca(L.ubicar_lugar("Villanueva", region="La Guajira", contexto="CO"), 10.6, -72.98)
          and _cerca(L.ubicar_lugar("Villanueva", region="Casanare", contexto="CO"), 4.6, -72.9))
    check("«Córdoba» suelta es el departamento, no un pueblo",
          _cerca(L.ubicar_lugar("Córdoba", contexto="CO"), 8.75, -75.88))
    for zona in ("Norte", "Sur", "Centro", "Zona 1", "Equipo A"):
        check(f"«{zona}» no es un lugar", L.ubicar_lugar(zona, contexto="CO")["status"] != "ok")


def test_el_pais_del_archivo_decide():
    check("Madrid, Sevilla y Barcelona son un archivo de España",
          L.pais_dominante(["Madrid", "Sevilla", "Barcelona"]) == "ES")
    check("Madrid con Bogotá y Chía es Cundinamarca", L.pais_dominante(["Madrid", "Bogotá", "Chía"]) == "CO")
    check("«Norte» y «Sur» no dicen ningún país", L.pais_dominante(["Norte", "Sur"]) is None)
    check("si la fila dice el país, manda la fila",
          _cerca(L.ubicar_lugar("Guadalajara", pais="México", contexto="ES"), 20.67, -103.35))
    check("una ciudad grande de fuera se reconoce en un archivo de Colombia",
          _cerca(L.ubicar_lugar("Miami", contexto="CO"), 25.77, -80.19))
    check("los nombres en español valen", _cerca(L.ubicar_lugar("Londres"), 51.5, -0.13)
          and _cerca(L.ubicar_lugar("Nueva York"), 40.71, -74.0) and _cerca(L.ubicar_lugar("Ciudad de México"), 19.43, -99.13))
    check("los países se leen en español, inglés o sigla",
          L.codigo_pais("Estados Unidos") == L.codigo_pais("USA") == L.codigo_pais("United States") == "US")
    check("una ciudad desconocida queda sin resolver, no en el centro del país",
          L.ubicar_lugar("Pueblito Inventado", pais="México")["status"] == "unresolved")
    check("un país desconocido no autoriza a adivinar", L.ubicar_lugar("Madrid", pais="Marte")["status"] == "unresolved")


def test_en_un_archivo():
    df, schema = _hoja(Ciudad=["Madrid", "Sevilla", "Barcelona", "Madrid"])
    r = geographic_summary(df, schema, "Ventas")
    check("el archivo de España se dibuja en España", (r["table"]["_geo_lon"].astype(float) > -10).all() and len(r["table"]) == 3)
    df, schema = _hoja(Ciudad=["Bogotá", "Villa Inventada", "Cali", "Villa Inventada"], Región=["A1", "B2", "C3", "D4"])
    meta = geographic_summary(df, schema, "Ventas")["meta"]
    check("una ciudad desconocida en dos regiones cuenta una vez", (meta["resolved_places"], meta["unresolved_places"]) == (2, 1))
    muchas = [str(m) for m in pd.read_csv(RAIZ / "assets/geo/municipios_colombia.csv")["municipio"].drop_duplicates()[:300]]
    df, schema = _hoja(Ciudad=muchas)
    meta = geographic_summary(df, schema, "Ventas")["meta"]
    check(f"300 municipios se ubican todos ({meta['resolved_places']})",
          meta["resolved_places"] == 300 and "limit" not in meta["rows"])


if __name__ == "__main__":
    os.chdir(RAIZ)
    test_nada_sale_a_internet()
    test_nombres_de_colombia()
    test_el_pais_del_archivo_decide()
    test_en_un_archivo()
    print("\nLugares test completado sin errores.")
