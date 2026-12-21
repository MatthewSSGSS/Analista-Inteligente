"""Concordancia y nombres de columnas para los textos del panel."""
from __future__ import annotations

import re

from .abreviaturas import nombre_legible

# Sustantivos conocidos y su plural. El género solo se afirma cuando se conoce.
_FEMENINOS = {
    "región": "regiones", "zona": "zonas", "categoría": "categorías",
    "línea": "líneas", "unidad": "unidades", "caja": "cajas",
    "operación": "operaciones", "persona": "personas", "cuenta": "cuentas",
    "ciudad": "ciudades", "sucursal": "sucursales", "tienda": "tiendas",
    "venta": "ventas", "factura": "facturas", "visita": "visitas",
    "tonelada": "toneladas", "hora": "horas", "columna": "columnas",
    "serie": "series",
    "referencia": "referencias", "asesora": "asesoras", "vendedora": "vendedoras",
}
_MASCULINOS = {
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
_PLURALES = {**_FEMENINOS, **_MASCULINOS}
_SINGULARES = {plural: singular for singular, plural in _PLURALES.items()}
_TILDES = {"region": "región", "categoria": "categoría", "linea": "línea",
           "operacion": "operación", "pais": "país", "dia": "día",
           "codigo": "código", "direccion": "dirección", "cedula": "cédula",
           "categorias": "categorías", "lineas": "líneas", "paises": "países", "dias": "días"}


def etiqueta_columna(columna) -> str:
    """Nombre legible en minúsculas, incluidos separadores de exportaciones."""
    texto = re.sub(r"[_]+", " ", str(columna))
    texto = re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", texto)
    texto = nombre_legible(texto).lower().strip()
    return " ".join(_TILDES.get(p, p) for p in texto.split())


def singular(columna) -> str:
    """Unidad de una razón o dimensión de un desglose."""
    texto = etiqueta_columna(columna)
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


def plural(columna, articulo: bool = False) -> str:
    """Plural de una entidad; para nombres desconocidos, usa una frase neutra."""
    texto = singular(columna)
    cabeza, espacio, resto = texto.partition(" ")
    if cabeza not in _PLURALES:
        return f"{'los ' if articulo else ''}registros de «{texto}»"
    prefijo = ("las " if cabeza in _FEMENINOS else "los ") if articulo else ""
    return prefijo + _PLURALES[cabeza] + espacio + resto


def cantidad_de(n: int, columna) -> str:
    texto = singular(columna)
    if n == 1:
        cabeza = texto.partition(" ")[0]
        return f"1 {texto}" if cabeza in _PLURALES else f"1 registro de «{texto}»"
    return f"{n} {plural(columna)}"
