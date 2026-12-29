"""Concordancia y nombres de columnas para los textos del panel."""
from __future__ import annotations

import re

from .abreviaturas import nombre_legible
from .idioma import idioma

# Sustantivos conocidos y su plural. El género solo se afirma cuando se conoce.
_FEMENINOS_ES = {
    "región": "regiones", "zona": "zonas", "categoría": "categorías",
    "línea": "líneas", "unidad": "unidades", "caja": "cajas",
    "operación": "operaciones", "persona": "personas", "cuenta": "cuentas",
    "ciudad": "ciudades", "sucursal": "sucursales", "tienda": "tiendas",
    "venta": "ventas", "factura": "facturas", "visita": "visitas",
    "tonelada": "toneladas", "hora": "horas", "columna": "columnas",
    "serie": "series",
    "referencia": "referencias", "asesora": "asesoras", "vendedora": "vendedoras",
}
_MASCULINOS_ES = {
    "cliente": "clientes", "asesor": "asesores", "supervisor": "supervisores",
    "producto": "productos", "canal": "canales", "punto": "puntos",
    "vendedor": "vendedores", "responsable": "responsables", "jefe": "jefes",
    "municipio": "municipios", "departamento": "departamentos",
    "país": "países", "segmento": "segmentos", "registro": "registros",
    "mes": "meses", "periodo": "periodos", "indicador": "indicadores",
    "hallazgo": "hallazgos", "día": "días", "tipo": "tipos",
    "kilo": "kilos", "kilogramo": "kilogramos", "litro": "litros",
    "paquete": "paquetes", "par": "pares", "metro": "metros",
    "bulto": "bultos", "saco": "sacos", "lote": "lotes", "peso": "pesos",
    "empleado": "empleados", "usuario": "usuarios", "artículo": "artículos",
}
_PLURALES = {**_FEMENINOS_ES, **_MASCULINOS_ES}
_SINGULARES = {plural: singular for singular, plural in _PLURALES.items()}
_TILDES_ES = {"region": "región", "categoria": "categoría", "linea": "línea",
           "operacion": "operación", "pais": "país", "dia": "día",
           "codigo": "código", "direccion": "dirección", "cedula": "cédula",
           "categorias": "categorías", "lineas": "líneas", "paises": "países", "dias": "días"}


# Sustantivos genéricos para las frases. El encabezado original sigue siendo un dato.
_ENTIDADES_EN = {
    "región": ("region", "regions"), "zona": ("zone", "zones"),
    "categoría": ("category", "categories"), "línea": ("line", "lines"),
    "unidad": ("unit", "units"), "caja": ("box", "boxes"),
    "operación": ("transaction", "transactions"), "persona": ("person", "people"),
    "cuenta": ("account", "accounts"), "ciudad": ("city", "cities"),
    "sucursal": ("branch", "branches"), "tienda": ("store", "stores"),
    "venta": ("sale", "sales"), "factura": ("invoice", "invoices"),
    "visita": ("visit", "visits"), "tonelada": ("tonne", "tonnes"),
    "hora": ("hour", "hours"), "columna": ("column", "columns"),
    "serie": ("series", "series"), "referencia": ("item", "items"),
    "cliente": ("client", "clients"), "asesor": ("sales rep", "sales reps"),
    "asesora": ("sales rep", "sales reps"), "vendedor": ("sales rep", "sales reps"),
    "vendedora": ("sales rep", "sales reps"), "supervisor": ("supervisor", "supervisors"),
    "producto": ("product", "products"), "canal": ("channel", "channels"),
    "punto": ("outlet", "outlets"), "responsable": ("owner", "owners"),
    "jefe": ("manager", "managers"), "municipio": ("municipality", "municipalities"),
    "departamento": ("department", "departments"), "país": ("country", "countries"),
    "segmento": ("segment", "segments"), "registro": ("record", "records"),
    "mes": ("month", "months"), "periodo": ("period", "periods"),
    "indicador": ("metric", "metrics"), "hallazgo": ("finding", "findings"),
    "día": ("day", "days"), "tipo": ("type", "types"), "kilo": ("kilo", "kilos"),
    "kilogramo": ("kilogram", "kilograms"), "litro": ("litre", "litres"),
    "paquete": ("package", "packages"), "par": ("pair", "pairs"),
    "metro": ("metre", "metres"), "bulto": ("bundle", "bundles"),
    "saco": ("bag", "bags"), "lote": ("batch", "batches"),
    "peso": ("peso", "pesos"), "empleado": ("employee", "employees"),
    "usuario": ("user", "users"), "artículo": ("item", "items"),
}
for _unidad, _unidades in tuple(_ENTIDADES_EN.values()):
    _ENTIDADES_EN.setdefault(_unidad, (_unidad, _unidades))
    _ENTIDADES_EN.setdefault(_unidades, (_unidad, _unidades))


def etiqueta_columna(columna) -> str:
    """Etiqueta de una columna en el texto de una lectura."""
    return str(columna) if idioma() == "en" else _etiqueta_es(columna)


def _etiqueta_es(columna) -> str:
    """Nombre legible en minúsculas, incluidos separadores de exportaciones."""
    texto = re.sub(r"[_]+", " ", str(columna))
    texto = re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", texto)
    texto = nombre_legible(texto).lower().strip()
    return " ".join(_TILDES_ES.get(p, p) for p in texto.split())


def singular(columna) -> str:
    """Unidad de una razón o dimensión, para usar después de «por» o «per»."""
    if idioma() == "en":
        return _entidad_en(columna)[0]
    return _singular_es(columna)


def _singular_es(columna) -> str:
    """Unidad de una razón o dimensión de un desglose."""
    texto = _etiqueta_es(columna)
    texto = re.sub(r"^(?:código|nombre)(?: de)? (?=\S)", "", texto)
    cabeza, espacio, resto = texto.partition(" ")
    if cabeza in _SINGULARES:
        cabeza = _SINGULARES[cabeza]
    elif cabeza not in _PLURALES and cabeza not in {
            "análisis", "crisis", "tesis", "dosis", "estatus", "status", "lunes",
            "martes", "miércoles", "jueves", "viernes", "series", "virus"}:
        # Conserva los nombres invariables. Para las formas regulares aplica
        # la misma regla que usaba Finanzas al formar el precio por unidad.
        if cabeza.endswith("ces") and len(cabeza) > 3:
            cabeza = cabeza[:-3] + "z"
        elif cabeza.endswith("es") and cabeza[-3:-2] in "dnlrz":
            cabeza = cabeza[:-2]
        elif len(cabeza) > 2 and cabeza[-2:] in ("as", "es", "os"):
            cabeza = cabeza[:-1]
    return cabeza + espacio + resto


def _entidad_en(columna) -> tuple[str, str]:
    nombre = _etiqueta_es(columna)
    entidad = _ENTIDADES_EN.get(nombre) or _ENTIDADES_EN.get(_singular_es(columna))
    return entidad or (f'record in “{columna}”', f'records in “{columna}”')


def plural(columna, articulo: bool = False) -> str:
    """Plural de una entidad; para nombres desconocidos, usa una frase neutra."""
    if idioma() == "en":
        return ("the " if articulo else "") + _entidad_en(columna)[1]
    return _plural_es(columna, articulo)


def _plural_es(columna, articulo: bool) -> str:
    texto = _singular_es(columna)
    cabeza, espacio, resto = texto.partition(" ")
    if cabeza not in _PLURALES:
        return f"{'los ' if articulo else ''}registros de «{texto}»"
    prefijo = ("las " if cabeza in _FEMENINOS_ES else "los ") if articulo else ""
    return prefijo + _PLURALES[cabeza] + espacio + resto


def cantidad_de(n: int, columna) -> str:
    if idioma() == "en":
        return f"{n} {_entidad_en(columna)[0 if n == 1 else 1]}"
    return _cantidad_es(n, columna)


def _cantidad_es(n: int, columna) -> str:
    texto = _singular_es(columna)
    if n == 1:
        cabeza = texto.partition(" ")[0]
        return f"1 {texto}" if cabeza in _PLURALES else f"1 registro de «{texto}»"
    return f"{n} {plural(columna)}"
