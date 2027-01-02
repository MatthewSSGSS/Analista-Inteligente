"""El buscador de arriba («¿Qué quieres ver?») y la pestaña «🆚 Año contra año».

El caso que lo motivó: la comparación con el año pasado existía, pero al final del Tablero, y quien la necesitaba preguntó
si la app la tenía. El buscador de entonces solo conocía nombres de pantallas («mapa»), y la caja grande de arriba decía
«Pregúntale a tus datos» pero solo filtraba registros. Lo que se exige:

- se encuentra por lo que uno quiere, sin tildes, en plural, con una letra mal o en el otro idioma;
- toda pantalla se puede encontrar, también las del nivel Analista estando en Ejecutivo (abrirla cambia el nivel);
- lo que no es una pantalla se puede filtrar o preguntar, y una búsqueda sin resultados no deja el panel vacío;
- sin componentes de JavaScript hay una lista normal que hace lo mismo;
- la comparación entre años tiene su pestaña, con lo elegido guardado al cambiar de vista.

PYTHONPATH=. python tests/buscador_test.py
"""
import json
import shutil
import subprocess
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parent.parent


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _todas():
    from ui.guia import _SECCIONES
    return {v: titulo for _, _, titulo, _, vistas in _SECCIONES for v in vistas} | {"📘 Guía": ""}


def contenido():
    from core.buscador import opciones
    from core.idioma import fijar_idioma
    from core.textos.buscador import ASUNTOS, POPULARES
    todas = _todas()
    check(f"toda pantalla tiene su frase en el buscador {sorted(set(todas) - set(ASUNTOS)) or ''}", set(todas) <= set(ASUNTOS))
    check("lo más buscado existe", set(POPULARES) <= set(ASUNTOS))
    frases = [es for x in ASUNTOS.values() for es, _, _ in x]
    check("ninguna frase se repite", len(set(frases)) == len(frases))
    sin_frase = opciones({"✨ Nueva": "¿Cómo vamos?"}, {"✨ Nueva": "¿Para qué sirve?"})
    check("una pantalla sin frase propia se ofrece con su pregunta", sin_frase[0]["texto"] == "¿Para qué sirve?")
    fijar_idioma("en")
    check("en inglés sale en inglés", opciones({"🆚 Año contra año": "¿Cómo vamos?"})[0]["texto"] == "Compare this year with last year")
    fijar_idioma("es")


# Lo que la gente escribe → la pantalla que espera de primera.
PREGUNTAS = {
    "año pasado": "🆚 Año contra año", "ano pasado": "🆚 Año contra año", "años anteriores": "🆚 Año contra año",
    "comparar 2025": "🆚 Año contra año", "2026 vs 2025": "🆚 Año contra año", "last year": "🆚 Año contra año",
    "comparaciones con los años anteriores": "🆚 Año contra año",
    "mapa": "🗺️ Georreferenciación", "mpaa": "🗺️ Georreferenciación", "ciudades": "🗺️ Georreferenciación",
    "georeferenciacion": "🗺️ Georreferenciación", "quien va mal": "📊 Cómo va cada uno", "ranking": "📊 Cómo va cada uno",
    "por qué bajó": "🔍 A fondo", "margen": "💵 Finanzas", "clientes perdidos": "🧲 Clientes",
    "descargar excel": "⬇️ Exportar", "power point": "⬇️ Exportar", "powerpoint": "⬇️ Exportar", "informe semanal": "⬇️ Exportar",
    "modo oscuro": "📘 Guía", "idioma": "📘 Guía", "ayuda": "📘 Guía", "duplicados": "🧹 Ordenar y corregir",
    "proyeccion": "🔮 Proyección", "metas del proximo mes": "📐 Metas del próximo mes", "semana pasada": "🗓️ Comparar periodos",
    "how is the month going": "🧭 Tablero del mes", "como vamos": "🧭 Tablero del mes", "que hacer": "🎯 Qué atacar",
    "whatsapp": "📨 Mensajes del día", "onedrive": "⏰ Automático", "teams": "⏰ Automático", "asistente": "🤖 Asistente IA", "alertas": "🔔 Mis alertas",
}


def encuentra():
    if not shutil.which("node"):
        print("SALTADO  el orden de los resultados (no hay node)")
        return
    from core.buscador import opciones
    from core.idioma import fijar_idioma
    js = (RAIZ / "ui" / "web" / "buscador.js").read_text(encoding="utf-8").split("export default")[0]
    for lengua in ("es", "en"):
        fijar_idioma(lengua)
        lista = opciones(_todas())
        consultas = list(PREGUNTAS) + ["Bogotá", "zzqqx", "Andrés Peña"] + [o["texto"] for o in lista]
        codigo = (js + f"\nconst o={json.dumps(lista)},q={json.dumps(consultas)};"
                  "console.log(JSON.stringify(q.map((x)=>buscar(o,x).map((r)=>r.vista))));")
        r = subprocess.run(["node", "-"], input=codigo, capture_output=True, text=True, encoding="utf-8")
        check(f"{lengua}: el JavaScript corre {r.stderr[:200]}", r.returncode == 0)
        salida = dict(zip(consultas, json.loads(r.stdout)))
        mal = {q: salida[q][:2] for q, v in PREGUNTAS.items() if not salida[q] or salida[q][0] != v}
        check(f"{lengua}: cada búsqueda lleva a su pantalla {mal or ''}", not mal)
        check(f"{lengua}: un dato o algo sin sentido no se confunde con una pantalla",
              not salida["Bogotá"] and not salida["zzqqx"] and not salida["Andrés Peña"])
        mal = [o["texto"] for o in lista if o["vista"] != (salida[o["texto"]] or [""])[0]]
        check(f"{lengua}: cada frase encuentra su propia pantalla {mal or ''}", not mal)
    fijar_idioma("es")


def anios_escritos():
    """«2024 vs 2023» abre la comparación con esos años, si el archivo los trae."""
    if not shutil.which("node"):
        print("SALTADO  los años escritos (no hay node)")
        return
    js = (RAIZ / "ui" / "web" / "buscador.js").read_text(encoding="utf-8").split("export default")[0]
    casos = {"2025 vs 2026": [2026, 2025], "2026 vs 2025": [2026, 2025], "2024 contra 2023": [2024, 2023], "comparar 2025": [2025, 2024],
             "2026 con 2023": [2026, 2023], "año pasado": None, "2023": None, "120256": None}
    codigo = js + (f"\nconst q={json.dumps(list(casos))},a=[2023,2024,2025,2026];"
                   "console.log(JSON.stringify([q.map((x)=>aniosPedidos(x,a).par||null),aniosPedidos('2019 vs 2026',a),aniosPedidos('2026',[2026])]))")
    r = subprocess.run(["node", "-"], input=codigo, capture_output=True, text=True, encoding="utf-8")
    pares, falta, uno = json.loads(r.stdout)
    check(f"los años escritos se entienden, el más reciente primero {pares}", pares == list(casos.values()))
    check("un año que el archivo no trae se avisa", falta == {"falta": True} and uno == {})


def filtro_por_palabras():
    import pandas as pd
    from core.filter_engine import natural_filter
    df = pd.DataFrame({"Ciudad": ["Bogotá", "Cali", None], "Valor": [50_000.0, 200_000.0, 90_000.0]})
    s = {"metrics": ["Valor"]}
    check("«bogota» encuentra «Bogotá»", natural_filter(df, "bogota", s)[0]["Ciudad"].tolist() == ["Bogotá"])
    check("«mayores a 100000», como dice la guía", natural_filter(df, "mayores a 100000", s)[0]["Valor"].tolist() == [200_000.0])
    check("un vacío no se encuentra como «none»", natural_filter(df, "none", s)[0].empty)


_APP = '''
import sys
sys.path[:0] = [{raiz!r}, {tests!r}]
import core.version as _v
sys._analista_commit = _v.commit_actual() or ""
{extra}
import streamlit as st
if "workbook" not in st.session_state:
    from core import ejemplo
    from core.loader import load_workbook
    st.session_state.workbook = load_workbook(ejemplo.archivos("ventas")[0])
    st.session_state.app_started = True
    st.session_state.analysis_mode = "completo"
exec(compile(open({app!r}, encoding="utf-8").read(), {app!r}, "exec"))
'''


def _abrir(extra=""):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(_APP.format(raiz=str(RAIZ), tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"), extra=extra),
                             default_timeout=240).run()
    check("el panel abre", not at.exception)
    return at


def en_la_app():
    at = _abrir()
    check("abre en Ejecutivo", at.session_state["view_mode"] == "Ejecutivo")
    at.button(key="bus_ano_contra_ano").click().run()
    check("el buscador abre «Año contra año»", not at.exception and at.session_state["nav_vista"] == "🆚 Año contra año"
          and next(b for b in at.button if b.key == "nav_sec_hoy").proto.type == "primary")
    textos = " ".join(m.value for m in at.markdown)
    check("la conclusión lo dice en palabras: se hizo lo mismo y la meta subió",
          "prácticamente lo mismo" in textos and "subió un 8" in textos)
    at.selectbox(key="rd_aa_hasta").set_value(6).run()
    at.button(key="bus_finanzas").click().run()
    check("una pantalla de Analista se abre desde Ejecutivo y cambia el nivel", not at.exception
          and at.session_state["nav_vista"] == "💵 Finanzas" and at.session_state["view_mode"] == "Analista")
    at.button(key="nav_sec_hoy").click().run()
    check("al volver sigue el mes elegido", not at.exception and at.selectbox(key="rd_aa_hasta").value == 6)

    at.text_input(key="natural_query_search").set_value("bogota").run()
    chips = " ".join(m.value for m in at.markdown if "ctx-linea" in m.value)
    check("filtrar por una palabra recorta el panel y lo dice", not at.exception and "990 de 8.649" in chips and "bogota" in chips)
    at.text_input(key="natural_query_search").set_value("zzqqx").run()
    chips = " ".join(m.value for m in at.markdown if "ctx-linea" in m.value)
    check("sin resultados avisa, borra la búsqueda y deja todo a la vista", not at.exception and "8.649 registros" in chips
          and any("zzqqx" in w.value for w in at.warning) and not at.text_input(key="natural_query_search").value)
    at.run()
    check("y el aviso no se queda", not any("zzqqx" in w.value for w in at.warning))


def sin_javascript():
    at = _abrir("import ui.components.escena as _e\n_e.disponible = lambda: False")
    lista = at.selectbox(key="nav_buscar")
    check("sin JavaScript hay una lista con las mismas frases", any("Comparar este año con el anterior" in o for o in lista.options))
    lista.select(next(o for o in lista.options if "El mapa" in o)).run()
    check("elegir una la abre", not at.exception and at.session_state["nav_vista"] == "🗺️ Georreferenciación")
    check("y queda listo para otra", at.session_state["nav_buscar"] is None)


def acciones_del_texto():
    """Lo que manda el JavaScript cuando no es una pantalla: filtrar o preguntar; nada raro pasa con otra cosa."""
    from types import SimpleNamespace
    import streamlit as st
    from ui.components import buscador as B
    hechas = []
    for valor in ({"tipo": "ir", "texto": "🏠 Inicio"}, {"tipo": "preguntar", "texto": " ¿cómo va Ana? "}, {"tipo": "borrar", "texto": "x"},
                  {"tipo": "ir", "texto": " "}, "texto suelto", None):
        st.session_state[B.CLAVE] = SimpleNamespace(accion=valor)
        B._al_elegir(lambda v: hechas.append(("ir", v)), lambda v: hechas.append(("preguntar", v)))
    check("abre y pregunta; lo demás se ignora", hechas == [("ir", "🏠 Inicio"), ("preguntar", "¿cómo va Ana?")])
    st.session_state[B.CLAVE] = SimpleNamespace(accion={"tipo": "filtrar", "texto": "Bogotá"})
    B._al_elegir(None, None)
    B._comparar_anios(lambda v: hechas.append(("ir", v)), "2024 2023")
    B._comparar_anios(lambda v: hechas.append(("ir", v)), "2024 x")
    check("dos años abren su comparación", hechas[-1] == ("ir", "🆚 Año contra año") and len(hechas) == 3
          and st.session_state["rd_aa_preferencias"] == {"anio": 2024, "contra": 2023})
    from ui.layouts.tabs import VISTA_ANIOS
    check("la pantalla se llama igual en los dos sitios", B.VISTA_ANIOS == VISTA_ANIOS)
    check("filtrar deja la búsqueda puesta", st.session_state[B.CLAVE_TEXTO] == "Bogotá")


def main():
    contenido()
    encuentra()
    anios_escritos()
    filtro_por_palabras()
    acciones_del_texto()
    en_la_app()
    sin_javascript()
    print("\nBuscador: se encuentra por lo que uno quiere, y los años tienen su pestaña.")


if __name__ == "__main__":
    main()
