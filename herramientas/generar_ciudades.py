"""Arma el directorio local de ciudades y países (`assets/geo/ciudades_mundo.csv` y `paises.csv`).

La app ubica los lugares SIN consultar a nadie por internet (core/lugares.py). Este guion solo se usa para
regenerar esos dos archivos; la app no lo necesita. Parte de datos públicos, nunca de archivos de una empresa:

- Ciudades de más de 15.000 habitantes: GeoNames (https://www.geonames.org, licencia CC BY 4.0), tal como las
  trae el paquete `geonamescache`.
- Nombres de países y de ciudades en español: CLDR, por medio de `babel`.

    pip download geonamescache --no-deps -d carpeta      (y descomprimir el .whl)
    python herramientas/generar_ciudades.py carpeta/geonamescache/data

Colombia no va aquí: sus 1.122 municipios están en `municipios_colombia.csv` (DANE).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core.gazetteer import normalizar  # noqa: E402

# Nombres en español que no salen de CLDR: {nombre en español: (nombre en GeoNames, país)}.
EN_ESPANOL = {
    "CDMX": ("Mexico City", "MX"), "México D.F.": ("Mexico City", "MX"), "Nueva York": ("New York City", "US"),
    "New York": ("New York City", "US"), "Nueva Orleans": ("New Orleans", "US"), "Filadelfia": ("Philadelphia", "US"),
    "Washington": ("Washington", "US"), "Ciudad de Panamá": ("Panamá", "PA"), "Panama City": ("Panamá", "PA"),
    "Múnich": ("Munich", "DE"), "Colonia": ("Köln", "DE"), "Fráncfort": ("Frankfurt am Main", "DE"),
    "Hamburgo": ("Hamburg", "DE"), "Milán": ("Milano", "IT"), "Turín": ("Turin", "IT"), "Nápoles": ("Napoli", "IT"),
    "Florencia": ("Florence", "IT"), "Venecia": ("Venice", "IT"), "Génova": ("Genoa", "IT"),
    "Marsella": ("Marseille", "FR"), "Burdeos": ("Bordeaux", "FR"), "Niza": ("Nice", "FR"), "Tolosa": ("Toulouse", "FR"),
    "Ginebra": ("Genève", "CH"), "Berna": ("Bern", "CH"), "Basilea": ("Basel", "CH"), "Oporto": ("Porto", "PT"),
    "Edimburgo": ("Edinburgh", "GB"), "Amberes": ("Antwerpen", "BE"), "La Haya": ("The Hague", "NL"),
    "Róterdam": ("Rotterdam", "NL"), "Cracovia": ("Kraków", "PL"), "Gotemburgo": ("Göteborg", "SE"),
    "San Petersburgo": ("Saint Petersburg", "RU"), "Pekín": ("Beijing", "CN"), "Cantón": ("Guangzhou", "CN"),
    "Nueva Delhi": ("New Delhi", "IN"), "Bombay": ("Mumbai", "IN"), "Ciudad del Cabo": ("Cape Town", "ZA"),
    "Estambul": ("Istanbul", "TR"), "Tel Aviv": ("Tel Aviv", "IL"), "La Habana": ("Havana", "CU"),
    "Ciudad de Guatemala": ("Guatemala City", "GT"), "Guatemala": ("Guatemala City", "GT"),
    "San José": ("San José", "CR"), "Santiago de Chile": ("Santiago", "CL"), "Asunción": ("Asunción", "PY"),
    "Ciudad del Este": ("Ciudad del Este", "PY"), "Bruselas": ("Brussels", "BE"), "Los Ángeles": ("Los Angeles", "US"),
}
# Países cuyo nombre corriente no es el oficial.
PAISES_CORRIENTES = {"US": ["EEUU", "EE.UU.", "USA", "Estados Unidos de América", "U.S.A."], "GB": ["UK", "Inglaterra", "England"],
                     "NL": ["Holanda", "Holland"], "KR": ["Corea del Sur", "South Korea"], "DO": ["Rep. Dominicana"],
                     "AE": ["EAU"], "CZ": ["República Checa"], "RU": ["Rusia"], "CN": ["China"]}
# Centro de los países que más aparecen; los demás se dibujan en su capital.
CENTROS = {
    "AR": (-38.4161, -63.6167), "AT": (47.5162, 14.5501), "AU": (-25.2744, 133.7751), "BE": (50.5039, 4.4699),
    "BO": (-16.2902, -63.5887), "BR": (-14.235, -51.9253), "CA": (56.1304, -106.3468), "CH": (46.8182, 8.2275),
    "CL": (-35.6751, -71.543), "CN": (35.8617, 104.1954), "CO": (4.5709, -74.2973), "CR": (9.7489, -83.7534),
    "CU": (21.5218, -77.7812), "DE": (51.1657, 10.4515), "DK": (56.2639, 9.5018), "DO": (18.7357, -70.1627),
    "EC": (-1.8312, -78.1834), "ES": (40.4637, -3.7492), "FR": (46.2276, 2.2137), "GB": (55.3781, -3.436),
    "GT": (15.7835, -90.2308), "HN": (15.2, -86.2419), "IE": (53.4129, -8.2439), "IN": (20.5937, 78.9629),
    "IT": (41.8719, 12.5674), "JP": (36.2048, 138.2529), "KR": (35.9078, 127.7669), "MX": (23.6345, -102.5528),
    "NI": (12.8654, -85.2072), "NL": (52.1326, 5.2913), "NO": (60.472, 8.4689), "PA": (8.538, -80.7821),
    "PE": (-9.19, -75.0152), "PT": (39.3999, -8.2245), "PY": (-23.4425, -58.4438), "SE": (60.1282, 18.6435),
    "SV": (13.7942, -88.8965), "US": (37.0902, -95.7129), "UY": (-32.5228, -55.7658), "VE": (6.4238, -66.5897),
    "ZA": (-30.5595, 22.9375),
}
HISPANOS = {"MX", "AR", "PE", "CL", "EC", "VE", "BO", "PY", "UY", "PA", "CR", "GT", "HN", "SV", "NI", "CU", "DO", "ES", "PR"}


_INICIOS = ("ciudad ", "santiago de ", "san ", "santa ", "santo ", "villa ", "puerto ", "heroica ", "mexico d")


def _util(texto: str, clave: str, propio: str) -> bool:
    """¿Es un nombre que alguien escribiría en español? GeoNames mezcla transcripciones de todos los idiomas: se
    aceptan los que empiezan como un nombre de ciudad, o un trozo del propio («Querétaro», «Oaxaca»)."""
    if len(clave) < 5 or not texto[0].isupper() or any(ord(c) >= 0x250 or c in "'`/-" for c in texto):
        return False
    return (clave.startswith(_INICIOS) or (propio.startswith(("san ", "santiago ")) and propio.endswith(f" de {clave}"))
            or propio.startswith(f"{clave} de "))


def main(origen: str) -> None:
    from babel import Locale
    datos = Path(origen)
    ciudades = [c for c in json.loads((datos / "cities15000.json").read_text(encoding="utf-8")).values()
                if c["countrycode"] != "CO"]
    paises = json.loads((datos / "countries.json").read_text(encoding="utf-8"))
    es, en = Locale("es"), Locale("en")
    ciudades.sort(key=lambda c: -c["population"])

    por_nombre: dict[tuple[str, str], dict] = {}
    for c in ciudades:
        for nombre in [c["name"], *c["alternatenames"]]:
            clave = (normalizar(nombre), c["countrycode"])
            if clave[0] and (clave not in por_nombre or nombre == c["name"] and c["population"] > por_nombre[clave]["population"]):
                por_nombre.setdefault(clave, c)
    alias: dict[int, set[str]] = {}
    for nombre, (geonames, pais) in EN_ESPANOL.items():
        c = por_nombre.get((normalizar(geonames), pais))
        if c is None:
            print("sin ciudad para el alias:", nombre, geonames, pais)
            continue
        alias.setdefault(c["geonameid"], set()).add(nombre)
    zonas = {z.split("/")[-1].replace("_", " "): v.get("city") for z, v in es.time_zones.items()}
    for c in ciudades:
        propio = normalizar(c["name"])
        nombre_es = next((zonas[n] for n in [c["name"], *c["alternatenames"]] if n in zonas and zonas[n]), None)
        if nombre_es and c["population"] > 300_000 and c["timezone"].split("/")[-1].replace("_", " ") in (
                [c["name"], *c["alternatenames"]]):
            alias.setdefault(c["geonameid"], set()).add(nombre_es)
        # En los países de habla hispana, los otros nombres de las ciudades grandes («Santiago de Guayaquil»).
        if c["countrycode"] in HISPANOS and c["population"] >= 50_000:
            for otro in c["alternatenames"]:
                clave = normalizar(otro)
                if (_util(otro, clave, propio) and por_nombre.get((clave, c["countrycode"])) is c):
                    alias.setdefault(c["geonameid"], set()).add(otro)
        vistos, limpios = {propio}, []
        for a in sorted(alias.get(c["geonameid"], ())):
            if normalizar(a) and normalizar(a) not in vistos:
                vistos.add(normalizar(a))
                limpios.append(a)
        c["alias"] = limpios

    destino = RAIZ / "assets" / "geo"
    with open(destino / "ciudades_mundo.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ciudad", "pais", "lat", "lon", "poblacion", "otros_nombres"])
        for c in ciudades:
            w.writerow([c["name"], c["countrycode"], f"{c['latitude']:.4f}", f"{c['longitude']:.4f}", c["population"],
                        "|".join(c["alias"])])

    with open(destino / "paises.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["iso", "pais", "otros_nombres", "lat", "lon"])
        for iso, p in sorted(paises.items()):
            nombre = es.territories.get(iso, p["name"])
            otros = [p["name"], en.territories.get(iso, ""), p["iso3"], *PAISES_CORRIENTES.get(iso, [])]
            vistos, limpios = {normalizar(nombre)}, []
            for o in otros:
                if normalizar(o) and normalizar(o) not in vistos:
                    vistos.add(normalizar(o))
                    limpios.append(o)
            if iso in CENTROS:
                lat, lon = CENTROS[iso]
            else:
                c = por_nombre.get((normalizar(p["capital"]), iso)) or next((c for c in ciudades if c["countrycode"] == iso), None)
                if c is None:
                    print("sin punto para el país:", iso, nombre)
                    continue
                lat, lon = c["latitude"], c["longitude"]
            w.writerow([iso, nombre, "|".join(limpios), f"{lat:.4f}", f"{lon:.4f}"])
    print(f"{len(ciudades):,} ciudades")


if __name__ == "__main__":
    main(sys.argv[1])
