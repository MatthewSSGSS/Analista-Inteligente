"""«1 agentes están», «1 records are»: con la cantidad en 1, el texto concuerda en los dos idiomas.

Las plantillas se escriben en plural y `idioma.t` las pasa a singular solo cuando la cantidad es exactamente 1
(core/singulares.py). Lo que se cuida:

- con cualquier otra cantidad el texto no cambia ni una letra;
- un 1 que no cuenta nada («día 1», «1 de 60») no singulariza lo que no le toca;
- las frases escritas enteras siguen existiendo en el catálogo y no pierden campos;
- los avisos guardados y el informe interactivo (JavaScript) siguen la misma regla.

PYTHONPATH=. python tests/singulares_test.py
"""
import re

import numpy as np

from core import estructura as E
from core.idioma import aviso, en_idioma, t
from core.textos import CATALOGO
from core.singulares import _CAMPO, FRASES, en_singular


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


CASOS = [
    # plantilla, valores, español, inglés
    ("{n} registros", dict(n=1), "1 registro", "1 record"),
    ("{n} registros", dict(n="1"), "1 registro", "1 record"),
    ("{n} registros", dict(n=np.int64(1)), "1 registro", "1 record"),
    ("{n} registros", dict(n=0), "0 registros", "0 records"),
    ("{n} registros", dict(n="1.250"), "1.250 registros", "1.250 records"),
    ("Corte {fecha} · quedan {n} días", dict(fecha="24", n=1), "Corte 24 · queda 1 día", "As of 24 · 1 day left"),
    ("{valor1} {valor2} no tienen meta asignada.", dict(valor1=1, valor2="PDV"), "1 PDV no tiene meta asignada.", None),
    ("{valor1} atípicos", dict(valor1=2), "2 atípicos", None),
    ("**{mejoraron} de {total}** problemas de {mes} mejoraron este mes.", dict(mejoraron=1, total=5, mes="mayo"),
     "**1 de 5** problemas de mayo mejoró este mes.", "**1 of 5** issues from mayo improved this month."),
    ("Los {total} están dentro de su meta.", dict(total=1), "El único que hay está dentro de su meta.",
     "The only one is within its goal."),
    ("Los {total} están dentro de su meta.", dict(total=8), "Los 8 están dentro de su meta.", "All 8 are within their goal."),
]


def test_casos():
    for plantilla, valores, es, en in CASOS:
        check(f"es · {es}", t(plantilla, **valores) == es)
        if en:
            with en_idioma("en"):
                check(f"en · {en}", t(plantilla, **valores) == en)


def test_un_uno_que_no_cuenta():
    dia = "Al día {dia} van **{cambio}** frente a {mes} a la misma altura."
    check("«Al día 1 van» no es una cantidad", t(dia, dia=1, cambio="5 %", mes="mayo").startswith("Al día 1 van"))
    total = "{cumplen} de {total} están dentro de su meta: {nombres}"
    check("«1 de 6»: el verbo es del 1", t(total, cumplen=1, total=6, nombres="Ana").startswith("1 de 6 está dentro"))
    check("«5 de 6» no cambia", t(total, cumplen=5, total=6, nombres="x").startswith("5 de 6 están dentro"))


def test_avisos_de_estructura():
    plantilla = ("{valor1} {valor2} están con más de un superior a la vez. Sus resultados cuentan completos para cada "
                 "uno, así que la suma de los equipos puede superar el total.")
    ceros = "{valor1} {valor2} están en la estructura pero no tienen ningún resultado en los archivos: quedan en cero."
    uno = aviso(plantilla, valor1=1, valor2=E.plural("agente", aviso))
    check("«1 agente está con más de un superior»", str(uno).startswith("1 agente está con más"))
    cero = aviso(ceros, valor1=1, valor2=E.plural("pdv", aviso))
    check("el segundo verbo también concuerda", str(cero) == "1 PDV está en la estructura pero no tiene ningún resultado "
          "en los archivos: queda en cero.")
    varios = aviso(plantilla, valor1=3, valor2=E.plural("agente", aviso))
    check("con 3 sigue en plural", str(varios).startswith("3 agentes están con más"))
    with en_idioma("en"):
        check("en inglés, el mismo aviso guardado", str(uno).startswith("1 sales rep reports to more than one manager"))
        check("en inglés, el del PDV", str(cero).startswith("1 store appears in the structure and has no results"))


def test_catalogo_entero():
    campos = lambda s: {m.group(1) for m in _CAMPO.finditer(s)}
    malas = [k for k, (c, es, en) in FRASES.items() if k not in CATALOGO or c not in campos(k)
             or any(not campos(x) <= campos(k) or campos(k) - campos(x) - {c} for x in (es, en))]
    check(f"las {len(FRASES)} frases enteras existen en el catálogo y conservan sus campos ({malas[:2]})", not malas)
    revisadas, rotas = 0, []
    for es, en in CATALOGO.items():
        for texto, ingles in ((es, False), (en, True)):
            for c in campos(texto):
                nuevo = en_singular(texto, frozenset([c]), ingles)
                revisadas += 1
                if not campos(nuevo) <= campos(texto) or campos(texto) - campos(nuevo) - {c} or "  " in nuevo.replace(
                        texto, "") and "  " not in texto:
                    rotas.append(nuevo)
    check(f"{revisadas} plantillas en singular sin perder campos ni dejar huecos ({rotas[:2]})", not rotas)
    plural = re.compile(r"(?<![\d.,/])\b1 (registros|filas|columnas|días|agentes|archivos|puntos|clientes|records|rows|days|files)\b")
    quedan = [x for es, en in CATALOGO.items() for x in (es, en) for c in campos(x)
              if plural.search(en_singular(x, frozenset([c]), x is en).replace("{" + c + "}", "1"))]
    check(f"ninguna plantilla dice «1 registros» ni «1 records» ({quedan[:2]})", not quedan)


def test_informe_interactivo():
    from ui.interactive_report import _singulares_js
    clave = "Fuente · {fuente} · {n} registros incluidos."
    check("el JavaScript recibe el singular", _singulares_js()[clave].endswith("{n} registro incluido."))
    with en_idioma("en"):
        check("y en inglés", _singulares_js()[clave].endswith("{n} record included."))


if __name__ == "__main__":
    test_casos()
    test_un_uno_que_no_cuenta()
    test_avisos_de_estructura()
    test_catalogo_entero()
    test_informe_interactivo()
    print("\nSingulares test completado sin errores.")
