"""Idioma de la corrida, traducción y formatos de presentación."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from numbers import Integral
from threading import Lock

from .textos import CATALOGO
from .singulares import FRASES, en_singular, incrustar_nombres

IDIOMAS = {"es": "Español", "en": "English"}
_idioma = ContextVar("idioma", default="es")
_faltantes: set[str] = set()
_cerrojo = Lock()

MESES_CORTOS_ES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MESES_ES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)
_MESES_CORTOS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MESES_EN = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def idioma() -> str:
    return _idioma.get()


def fijar_idioma(cod: str) -> None:
    _idioma.set(cod if cod in IDIOMAS else "es")


@contextmanager
def en_idioma(cod: str):
    anterior = _idioma.set(cod if cod in IDIOMAS else "es")
    try:
        yield
    finally:
        _idioma.reset(anterior)


def faltantes() -> set[str]:
    """Copia de las claves sin traducción vistas en las corridas en inglés."""
    with _cerrojo:
        return _faltantes.copy()


def t(texto: str, **valores) -> str:
    unos = frozenset(k for k, v in valores.items() if _es_uno(v))
    if unos and texto:
        return plantilla_en_singular(texto, unos, valores).format(**valores)
    texto = _traducida(texto)
    return texto.format(**valores) if valores else texto


def _traducida(texto: str) -> str:
    if idioma() == "en" and texto:
        traduccion = CATALOGO.get(texto)
        if traduccion is None:
            with _cerrojo:
                _faltantes.add(texto)
        else:
            texto = traduccion
    return texto


def plantilla_en_singular(texto: str, unos: frozenset, valores: dict | None = None) -> str:
    """La plantilla en el idioma activo y con la concordancia de los campos que valen 1."""
    ingles = idioma() == "en"
    entera = FRASES.get(texto)
    texto = entera[2 if ingles else 1] if entera and entera[0] in unos else _traducida(texto)
    return en_singular(incrustar_nombres(texto, valores or {}, ingles), unos, ingles)


def _es_uno(v) -> bool:
    """La cantidad 1, sea número o ya escrita: «1 registros» pasa a «1 registro»."""
    if isinstance(v, str):
        return v == "1"
    return isinstance(v, Integral) and not isinstance(v, bool) and v == 1


class Aviso(str):
    """Aviso guardable. Conserva la cadena española para los lectores antiguos."""

    def __new__(cls, plantilla, campos, codigo=""):
        with en_idioma("es"):
            base = cls._redactar(plantilla, campos, codigo)
        obj = super().__new__(cls, base)
        obj.plantilla, obj.campos, obj.codigo = plantilla, campos, codigo
        return obj

    @staticmethod
    def _redactar(plantilla, campos, codigo):
        if codigo == "mes_largo":
            return mes_y_anio(campos["mes"], largo=True)
        if codigo == "miles":
            from .diagnostics import miles
            return miles(campos["n"])
        if codigo == "dimension_singular":
            from .gramatica import singular
            return singular(campos["dimension"])
        def mostrar(k, v):
            if isinstance(v, (list, tuple)):
                if k == "nombres":
                    return unir_lista(str(x) for x in v)
                return ("; " if k == "lista" else " ").join(str(x) for x in v)
            return str(v) if isinstance(v, str) else v
        return t(plantilla, **{k: mostrar(k, v) for k, v in campos.items()})

    def __str__(self):
        from .idioma import Aviso as vigente
        return vigente._redactar(self.plantilla, self.campos, self.codigo)

    def __reduce__(self):
        # Los avisos de un libro cargado sobreviven a la recarga de módulos de Streamlit.
        from .idioma import Aviso as vigente
        return vigente, (self.plantilla, self.campos, self.codigo)


def aviso(plantilla, *, codigo="", **campos):
    return Aviso(plantilla, campos, codigo)


def tn(n, singular: str, plural: str, **valores) -> str:
    return t(singular if n == 1 else plural, n=n, **valores)


def pct(v, decimales: int = 1, signo: bool = False) -> str:
    """Porcentaje en puntos porcentuales de entrada: 5.7 se muestra como 5,7 %."""
    numero = format(v, ("+" if signo else "") + f".{decimales}f")
    return numero + "%" if idioma() == "en" else numero.replace(".", ",") + " %"


def puntos(v, decimales: int = 1, signo: bool = False, unidad: str = "pp") -> str:
    numero = format(v, ("+" if signo else "") + f".{decimales}f")
    return numero + " pts" if idioma() == "en" else numero.replace(".", ",") + " " + unidad


def mes_corto(n: int) -> str:
    return (_MESES_CORTOS_EN if idioma() == "en" else MESES_CORTOS_ES)[n - 1]


def mes_largo(n: int) -> str:
    return (_MESES_EN if idioma() == "en" else MESES_ES)[n - 1]


def fecha_larga(ts, *, con_anio: bool = True) -> str:
    mes = mes_largo(ts.month)
    if idioma() == "en":
        return f"{mes} {ts.day}, {ts.year}" if con_anio else f"{mes} {ts.day}"
    return f"{ts.day} de {mes} de {ts.year}" if con_anio else f"{ts.day} de {mes}"


def fecha_corta(ts, *, hora: bool = False) -> str:
    """28/07/2026 en español, 07/28/2026 en inglés."""
    return format(ts, ("%m/%d/%Y" if idioma() == "en" else "%d/%m/%Y") + (" %H:%M" if hora else ""))


def unir_lista(elementos) -> str:
    """Enumera textos con la conjunción del idioma activo."""
    textos = list(elementos)
    if len(textos) < 2:
        return "".join(textos)
    conjuncion = " and " if idioma() == "en" else " y "
    return ", ".join(textos[:-1]) + conjuncion + textos[-1]


def mes_y_anio(ts, *, largo: bool = False, abreviar_anio: bool = False) -> str:
    mes = mes_largo(ts.month) if largo else mes_corto(ts.month)
    anio = str(ts.year)[-2:] if abreviar_anio else ts.year
    separador = " de " if largo and idioma() == "es" else " "
    return f"{mes}{separador}{anio}"
