"""Catálogos de textos visibles, escritos con el español como clave."""
from string import Formatter

from . import alertas, anio, avance, comunes, cuadro, diagnosticos, graficos, inicio, marco, proyeccion, tablero

from . import equipo

from . import causas

from . import automatico, buscador, cuadre, guia

from . import asistente, estructura, logistica, territorial

from . import acciones, datos, exportar, informe_correo, informe_excel, informe_html, informe_interactivo, informe_pdf, informe_pptx, seguimiento


def unir_catalogos(*catalogos: dict[str, str]) -> dict[str, str]:
    salida = {}
    formato = Formatter()
    for catalogo in catalogos:
        for clave, traduccion in catalogo.items():
            if clave in salida and salida[clave] != traduccion:
                raise ValueError(f"Traducciones distintas para {clave!r}")
            campos = {campo for _, campo, _, _ in formato.parse(clave) if campo is not None}
            otros = {campo for _, campo, _, _ in formato.parse(traduccion) if campo is not None}
            if campos != otros or not all(campo.isidentifier() for campo in campos):
                raise ValueError(f"Campos de traducción incompatibles para {clave!r}")
            salida[clave] = traduccion
    return salida


CATALOGO = unir_catalogos(
    marco.TEXTOS, graficos.TEXTOS, inicio.TEXTOS, tablero.TEXTOS,
    avance.TEXTOS, anio.TEXTOS, proyeccion.TEXTOS, cuadro.TEXTOS,
    alertas.TEXTOS, comunes.TEXTOS, diagnosticos.TEXTOS,
    equipo.TEXTOS, guia.TEXTOS, buscador.TEXTOS, cuadre.TEXTOS, automatico.TEXTOS,
    causas.TEXTOS, asistente.TEXTOS, estructura.TEXTOS, logistica.TEXTOS, territorial.TEXTOS,
    acciones.TEXTOS, seguimiento.TEXTOS, datos.TEXTOS,
    exportar.TEXTOS, informe_correo.TEXTOS, informe_excel.TEXTOS, informe_pptx.TEXTOS, informe_html.TEXTOS, informe_interactivo.TEXTOS, informe_pdf.TEXTOS,
)
