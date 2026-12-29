"""Ubicar un lugar por su nombre, sin consultar a nadie por internet.

Antes los nombres de ciudad, región o país se mandaban a un servicio externo para pedir sus coordenadas. Como una
columna «Zona» puede traer en realidad nombres de puntos de venta, por ahí podían salir datos de la empresa. Ahora
todo se resuelve con los archivos de `assets/geo/`:

- `municipios_colombia.csv`: los 1.122 municipios del DANE (el mismo de Análisis Territorial).
- `ciudades_mundo.csv`: las ciudades de más de 15.000 habitantes fuera de Colombia (GeoNames, CC BY 4.0).
- `paises.csv`: todos los países, con su nombre en español y en inglés.

Los nombres se repiten entre países: Madrid y Sevilla también son municipios de Colombia. Por eso primero se mira de
qué país es el ARCHIVO (`pais_dominante`: el que reconoce más de sus lugares) y con eso se lee cada nombre. Lo que no
se reconoce queda «sin resolver» y se dice; nunca se dibuja en el centro del país como si fuera su sitio.

No depende de Streamlit. `herramientas/generar_ciudades.py` regenera los dos archivos del mundo.
"""
from __future__ import annotations

import csv
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional

from .gazetteer import _DEPARTAMENTOS_IDX, _MUNICIPIOS_IDX, buscar_lugar, normalizar
from .idioma import aviso

_RUTA = Path(__file__).resolve().parent.parent / "assets" / "geo"
COLOMBIA = "CO"
# Una ciudad de otro país dentro de un archivo que no es de allá («Miami» en uno de Colombia) solo se acepta si es
# grande: un pueblo del mismo nombre al otro lado del mundo sería casi siempre un error.
_POBLACION_CONOCIDA = 300_000

# Regiones naturales de Colombia: no son un departamento ni un municipio.
REGIONES_NATURALES = {
    "caribe": (10.3, -74.8), "andina": (5.7, -74.0), "pacifica": (4.2, -77.0), "pacifico": (4.2, -77.0),
    "orinoquia": (4.2, -71.5), "amazonia": (0.8, -72.2), "amazonica": (0.8, -72.2),
    "costa": (10.3, -74.8), "costa atlantica": (10.3, -74.8), "eje cafetero": (4.8, -75.7),
}
# Zonas comerciales: dicen cómo se reparte el equipo, no dónde queda algo. «Sur» también es una ciudad de Omán.
_ZONAS = set("norte sur este oeste centro central oriente occidente oriental occidental nororiente noroccidente "
             "suroriente suroccidente noreste noroeste sureste suroeste interior nacional general otros otro".split())


def _leer(nombre: str) -> list[dict]:
    with open(_RUTA / nombre, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def _paises() -> tuple[dict, dict]:
    """({nombre normalizado: iso}, {iso: fila})."""
    nombres, filas = {}, {}
    for fila in _leer("paises.csv"):
        filas[fila["iso"]] = fila
        for nombre in [fila["pais"], *filter(None, fila["otros_nombres"].split("|"))]:
            nombres.setdefault(normalizar(nombre), fila["iso"])
    return nombres, filas


@lru_cache(maxsize=1)
def _mundo() -> dict[str, dict[str, tuple]]:
    """{nombre normalizado: {iso: (ciudad, lat, lon, población)}}; con homónimos en un país gana la más poblada."""
    indice: dict[str, dict[str, tuple]] = {}
    otros = []
    for f in _leer("ciudades_mundo.csv"):      # viene de mayor a menor población
        dato = (f["ciudad"], float(f["lat"]), float(f["lon"]), int(f["poblacion"]))
        indice.setdefault(normalizar(f["ciudad"]), {}).setdefault(f["pais"], dato)
        if f["otros_nombres"]:
            otros.append((f["pais"], dato, f["otros_nombres"].split("|")))
    # Los otros nombres van al final: nunca le quitan el sitio a la ciudad que se llama así de verdad.
    for pais, dato, nombres in otros:
        for nombre in nombres:
            indice.setdefault(normalizar(nombre), {}).setdefault(pais, dato)
    return indice


def _en_colombia(nombre: str, region: str = "") -> Optional[dict]:
    """Departamento o municipio de Colombia que se llama exactamente así."""
    from .territorio import _indice, municipios
    clave = normalizar(nombre)
    if not clave:
        return None
    por_nombre, por_depto = _indice()
    tabla = municipios()
    del_region = por_depto.get(normalizar(region)) if region else None
    candidatos = por_nombre.get(clave, [])
    if not candidatos and clave in _MUNICIPIOS_IDX:
        # El nombre corriente («Cartagena», «Tumaco») de un municipio cuyo nombre oficial es más largo.
        municipio, departamento, lat, lon = _MUNICIPIOS_IDX[clave][0]
        oficial = next((n for n in por_nombre if n.startswith(clave + " ") or n.endswith(" " + clave)), None)
        gente = int(tabla.at[por_nombre[oficial][0], "poblacion"]) if oficial else 0
        return _ok(lat, lon, f"{municipio}, {departamento}, Colombia", gente)
    del_depto = [i for i in candidatos if del_region and tabla.at[i, "cod_dpto"] == del_region]
    if not del_depto and clave in _DEPARTAMENTOS_IDX:
        # «Córdoba» o «Sucre» sueltos son el departamento, no el pueblo del mismo nombre.
        departamento, lat, lon = _DEPARTAMENTOS_IDX[clave]
        return _ok(lat, lon, f"{departamento}, Colombia", 2_000_000)
    if candidatos:
        i = max(del_depto or candidatos, key=lambda k: tabla.at[k, "poblacion"])
        fila = tabla.loc[i]
        return _ok(fila["lat"], fila["lon"], f"{fila['municipio']}, {fila['departamento']}, Colombia",
                   int(fila["poblacion"]))
    return None


def _ok(lat, lon, direccion: str, poblacion: int = 0, **extra) -> dict:
    return {"status": "ok", "lat": float(lat), "lon": float(lon), "address": direccion, "poblacion": poblacion, **extra}


def _en_el_mundo(nombre: str, iso: str) -> Optional[dict]:
    dato = _mundo().get(normalizar(nombre), {}).get(iso)
    if not dato:
        return None
    return _ok(dato[1], dato[2], f"{dato[0]}, {_paises()[1].get(iso, {}).get('pais', iso)}", dato[3])


def codigo_pais(texto) -> Optional[str]:
    """El código de un país escrito en español, en inglés o por su sigla («México», «Mexico», «MEX», «MX»)."""
    clave = normalizar(texto)
    nombres, filas = _paises()
    if clave in nombres:
        return nombres[clave]
    sigla = str(texto or "").strip()
    return sigla if len(sigla) == 2 and sigla in filas else None


def ubicar_pais(texto) -> Optional[dict]:
    iso = codigo_pais(texto)
    if not iso:
        return None
    fila = _paises()[1][iso]
    return _ok(fila["lat"], fila["lon"], fila["pais"])


def pais_dominante(ciudades: Iterable, regiones: Iterable = ()) -> Optional[str]:
    """De qué país es el archivo cuando no lo dice: el que reconoce más de sus lugares.

    Si dos empatan gana el de las ciudades más grandes («Madrid» sola es la de España; «Madrid» junto a «Bogotá» y
    «Chía», la de Cundinamarca)."""
    votos, gente = Counter(), Counter()
    nombres = {normalizar(v) for v in [*ciudades, *regiones]} - _ZONAS - {""}
    for nombre in nombres:
        colombia = _en_colombia(nombre)
        if colombia:
            votos[COLOMBIA] += 1
            gente[COLOMBIA] += colombia["poblacion"]
        for iso, dato in _mundo().get(nombre, {}).items():
            votos[iso] += 1
            gente[iso] += dato[3]
    if not votos:
        return None
    mejor = max(votos, key=lambda iso: (votos[iso], gente[iso]))
    # Un país de fuera tiene que explicar la mitad de los nombres: una coincidencia suelta no basta.
    if mejor != COLOMBIA and (2 * votos[mejor] < len(nombres) or gente[mejor] < _POBLACION_CONOCIDA):
        return COLOMBIA if votos[COLOMBIA] else None
    return mejor


def ubicar_lugar(nombre, region="", pais="", contexto: Optional[str] = None) -> dict:
    """Coordenadas de una ciudad, un departamento o una región por su nombre.

    `pais` es lo que dice la fila; `contexto`, el país del archivo (`pais_dominante`), que solo se usa si la fila no
    dice ninguno. Devuelve {"status": "ok", "lat", "lon", "address"} o {"status": "unresolved", "reason"}. Trae
    "lugar" cuando el nombre se leyó dentro de un texto más largo."""
    nombre, region = str(nombre or "").strip(), str(region or "").strip()
    clave = normalizar(nombre)
    if not clave:
        return {"status": "unresolved", "reason": aviso("Sin nombre")}
    if clave in _ZONAS:
        return {"status": "unresolved", "reason": aviso("Es una zona comercial, no un lugar")}
    declarado = codigo_pais(pais) if normalizar(pais) else None
    if normalizar(pais) and declarado is None:
        # Un país que no se reconoce no autoriza a buscar el nombre en cualquier otro.
        return {"status": "unresolved", "reason": aviso("País no reconocido: {pais}", pais=pais)}
    iso = declarado or contexto

    if iso in (None, COLOMBIA):
        if clave in REGIONES_NATURALES:
            return _ok(*REGIONES_NATURALES[clave], aviso("Región {nombre}, Colombia", nombre=nombre))
        hallado = _en_colombia(nombre, region)
        if hallado:
            return hallado
    if iso and iso != COLOMBIA:
        hallado = _en_el_mundo(nombre, iso)
        if hallado:
            return hallado
    if declarado is None:
        # Una ciudad grande de otro país, en un archivo que no es de allá.
        otras = {p: d for p, d in _mundo().get(clave, {}).items() if d[3] >= _POBLACION_CONOCIDA}
        if otras:
            return _en_el_mundo(nombre, max(otras, key=lambda p: otras[p][3]))
    if iso in (None, COLOMBIA):
        # El municipio escrito dentro de un texto («MC MULTICELL CIENEGA MAGDALENA») o con un error de escritura.
        for texto in (nombre, region):
            leido = buscar_lugar(texto)
            if leido:
                return _ok(leido["lat"], leido["lon"], f"{leido['lugar']}, {leido['departamento']}, Colombia",
                           lugar=leido["lugar"])
    return {"status": "unresolved", "reason": aviso("No está en el directorio local")}
