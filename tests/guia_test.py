"""La guía «📘 Guía», los datos de ejemplo y el recorrido guiado.

Lo que cuida:
- Toda pantalla del panel tiene su guía, en los dos idiomas, y los nombres entre comillas existen en la app.
- Lo que la guía dice que se ve con el ejemplo es verdad según los motores (la primera versión decía «el canal Digital
  crece mes a mes» y «la nota baja», y no era cierto).
- Los ejemplos existen en los dos idiomas con las mismas cifras, y se abren con un clic sin errores.
- El recorrido termina: «⚖️ Comparar archivos» estaba en dos secciones y «Siguiente →» volvía a la primera sin fin.
- La lectura de tablas en imagen se puede alcanzar con un archivo con fecha (solo la dibujaba la portada vieja), y un
  aviso con secciones en lista no tumba la pantalla.
- «Vamos 0 puntos atrás de lo normal» no se dice nunca.
"""
import os
import re
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import core.version as _version
sys._analista_commit = _version.commit_actual() or ""      # app.py no descarga los módulos de esta prueba

import pandas as pd

from core import brechas, clientes, depurar, ejemplo, organizar, profundo, resumen_dia
from core.dashboard_engine import build_dashboard
from core.guia import ejemplos, guia_de, temas
from core.idioma import fijar_idioma, t
from core.loader import load_workbook
from core.textos import guia as G


def check(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    print("OK  ", nombre)


def _textos(par_idx):
    """Todos los textos de la guía en un idioma (0 español, 1 inglés)."""
    for que, pasos, prueba, _ in G.VISTAS.values():
        yield from (p[par_idx] for p in (que, *pasos, prueba))
    for titulo, puntos in G.TEMAS:
        yield titulo[par_idx]
        for a, b in puntos:
            yield a[par_idx]
            yield b[par_idx]
    for titulo, texto in G.EJEMPLOS.values():
        yield titulo[par_idx]
        yield texto[par_idx]


def contenido():
    check("cada texto está en los dos idiomas", all(x.strip() for i in (0, 1) for x in _textos(i)))
    check("los ejemplos que nombra cada pantalla existen", all(v[3] in G.EJEMPLOS for v in G.VISTAS.values()))
    from ui.guia import _SECCIONES
    en_guia = {v for s in _SECCIONES for v in s[4]}
    check("la guía completa muestra todas las pantallas con guía, y ninguna sin ella", en_guia == set(G.VISTAS))
    # Lo que va entre comillas en español es un botón, una pantalla o algo que se escribe.
    codigo = "\n".join(p.read_text(encoding="utf-8") for c in ("core", "ui") for p in (RAIZ / c).rglob("*.py")
                       if p.name != "guia.py") + (RAIZ / "app.py").read_text(encoding="utf-8")
    datos = {"mapa", "año pasado", "quién va mal", "clientes", "mayores a 100000", "Equipo", "Informe", "Daniela", "Santa Martha", "Barranqulla", "Meta",
             "¿Cómo va Daniela Quintero?", "¿y por qué?"}
    faltan = sorted({n for x in _textos(0) for n in re.findall(r"«([^»]+)»", x)} - datos)
    faltan = [n for n in faltan if n not in codigo]
    check(f"los nombres entre comillas existen en la app {faltan or ''}", not faltan)
    fijar_idioma("en")
    guia = guia_de("🏠 Inicio")
    check("en inglés sale en inglés", guia["que"].startswith("The cover") and temas()[0]["titulo"] and
          ejemplos()[0]["titulo"] == G.EJEMPLOS["ventas"][0][1])
    fijar_idioma("es")
    check("una pantalla sin guía no la inventa", guia_de("no existe") is None)


def archivos():
    totales = {}
    for lengua in ("es", "en"):
        fijar_idioma(lengua)
        for clave in (*G.EJEMPLOS, "logistica"):
            lista = ejemplo.archivos(clave)
            check(f"{lengua}: hay archivos de «{clave}»", len(lista) >= 1)
            totales[lengua, clave] = [
                {h: (len(x["processed"]), round(float(x["processed"].select_dtypes("number").sum().sum()), 2))
                 for h, x in load_workbook(f)["sheets"].items()} for f in lista]
        import io
        import zipfile
        nombres = zipfile.ZipFile(io.BytesIO(ejemplo.zip_todo())).namelist()
        check(f"{lengua}: el .zip trae todos", len(nombres) == sum(len(ejemplo.archivos(c)) for c in (*G.EJEMPLOS, "logistica")))
    for clave in (*G.EJEMPLOS, "logistica"):
        a, b = ([sorted(d.values()) for d in totales[x, clave]] for x in ("es", "en"))
        check(f"«{clave}»: mismas filas y cifras en los dos idiomas", sorted(a) == sorted(b))
    fijar_idioma("es")


def historias():
    """Lo que la guía promete que se ve con «Ventas de una distribuidora»."""
    wb = load_workbook(ejemplo.archivos("ventas")[0])
    it = wb["sheets"]["Ventas"]
    df, s = it["processed"], it["profile"]["schema"]
    db = build_dashboard(df, it["profile"])
    metas = resumen_dia.metas_disponibles(df, s, "Valor neto", "Fecha", wb, "Ventas", {})[0]
    r = resumen_dia.resumen_del_dia(df, s, db, metas, "Valor neto", "Asesor")
    check("el titular no dice «0 puntos»", " 0 puntos" not in r["titular"] and r["titular"].startswith("Vamos"))
    lectura = " ".join(r["bloques"]["por_dim"]["lectura"])
    check("Daniela Quintero es la que mejor va; Andrés Peña vende más y va atrás",
          "Quien mejor va es **Daniela Quintero**" in lectura and "**Andrés Peña** vende más" in lectura
          and re.search(r"Más atrasados:.*Andrés Peña", lectura))
    ventas = df.groupby("Asesor")["Valor neto"].sum()
    check("y Daniela es de las que menos vende", ventas.idxmax() == "Andrés Peña" and ventas.rank()["Daniela Quintero"] <= 4)
    hallazgos = " | ".join(str(h.get("titulo")) for h in profundo.analisis_profundo(df, s)["hallazgos"])
    check("A fondo encuentra a Kevin Ospina y las quejas de Valledupar",
          "Kevin Ospina" in hallazgos and re.search(r"Valledupar[^|]*quejas", hallazgos))
    seg = set(clientes.analisis_clientes(df, s)["tabla"]["segmento"])
    check("hay clientes dormidos, nuevos, recuperados y perdidos", {"dormido", "nuevo", "recuperado", "perdido"} <= seg)
    primera = brechas.brechas(df, s, "Valor neto")
    check("la primera brecha es Laura Mejía en Snacks", re.search("Laura Mejía.{0,200}Snacks", str(primera), re.S))
    check("sugiere no contar anuladas y devoluciones",
          "Anulada" in str(depurar.sugerencias_filas(df, s)) and "Devolución" in str(depurar.sugerencias_filas(df, s)))
    errores = str(organizar.revisar(df, s))
    check("encuentra Santa Martha y Barranqulla", "Santa Martha" in errores and "Barranqulla" in errores)
    check("doce filas repetidas", int(df.duplicated().sum()) == 12)
    mes = df["Fecha"].dt.to_period("M")
    canal = df.pivot_table(index="Canal", columns=mes, values="Valor neto", aggfunc="sum")
    dif = canal[pd.Period("2026-11")] - canal[pd.Period("2026-10")]
    check("Tradicional es el canal que más cae de octubre a noviembre", dif.idxmin() == "Tradicional" and dif.min() < 0)
    nov = df[mes == "2026-11"].groupby("Región")[["Valor neto", "Costo"]].sum()
    check("el Pacífico deja el menor margen", (1 - nov["Costo"] / nov["Valor neto"]).idxmin() == "Pacífico")
    check("el mes va por el día 18", df["Fecha"].max() == pd.Timestamp("2026-12-18"))

    from core.anio_vs_anio import comparar_tabla, en_palabras
    anios = comparar_tabla(df, s, "Valor neto", metas, "Región")
    check("Año contra año: se vendió casi lo mismo, la meta subió y el cumplimiento bajó de 103 % a 96 %",
          "prácticamente lo mismo" in en_palabras(anios) and "subió" in en_palabras(anios)
          and round(anios["acumulado"]["cumpl"], 2) == .96 and round(anios["acumulado"]["cumpl_ant"], 2) == 1.03)
    check("sin diferencia visible, «justo en lo normal»",
          "justo en lo normal" in resumen_dia._titular(
              {"corte": {"parcial": True}, "total": {"meta": 100.0, "cumplimiento": .55, "proyeccion": None}}, "Valor", -.003))
    check("con diferencia, la dice", "3 puntos atrás" in resumen_dia._titular(
        {"corte": {"parcial": True}, "total": {"meta": 100.0, "cumplimiento": .55, "proyeccion": None}}, "Valor", -.03))

    from core import imagen_ocr
    check("la hoja «Informe» trae una tabla en imagen", len(wb.get("imagenes") or []) == 1)
    if imagen_ocr.disponible():
        for lengua in ("es", "en"):
            fijar_idioma(lengua)
            img = load_workbook(ejemplo.archivos("ventas")[0])["imagenes"][0]
            leida = imagen_ocr.interpretar_imagen(img["bytes"], {}, img.get("anio"))
            check(f"{lengua}: la imagen se lee completa (4 regiones × 5 meses)",
                  leida["tipo"] == "tabla" and leida["ancha"].shape == (4, 6) and not leida["ancha"].isna().any().any())
        fijar_idioma("es")
    else:
        print("SALTADO  lectura de la imagen (no está RapidOCR)")


def _app(lengua):
    from streamlit.testing.v1 import AppTest
    fijar_idioma(lengua)
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=150)
    at.session_state["app_started"] = True
    at.session_state["analysis_mode"] = "completo"
    if lengua == "en":
        at.query_params["lang"] = "en"
    return at.run()


def _sano(at, donde):
    check(f"{donde}: sin errores", not at.exception and not at.error)


def _hay(at, clave):
    return any(b.key == clave for b in at.button)


def pantalla(lengua, completa):
    at = _app(lengua)
    _sano(at, f"{lengua} · bienvenida con la guía")
    at.button(key="guia_empezar").click().run()                      # abre el ejemplo y empieza el recorrido
    vistas = [at.session_state["nav_vista"] if "nav_vista" in at.session_state else "🏠 Inicio"]
    while _hay(at, "guia_siguiente") and len(vistas) < (45 if completa else 4):
        at.button(key="guia_siguiente").click().run()
        vistas.append(at.session_state["nav_vista"])
        if at.exception:
            raise AssertionError(f"{vistas[-1]}: {at.exception[0].message}")
        if vistas[-1] == "✅ Calidad del dato":
            check(f"{lengua} · Calidad del dato ofrece leer la tabla en imagen",
                  any("Imágenes del archivo" in e.label for e in [*at.expander, *at.status]))
    check(f"{lengua} · ninguna pantalla se repite en el recorrido ({len(vistas)})", len(vistas) == len(set(vistas)))
    sin_guia = [v for v in vistas if guia_de(v) is None]
    check(f"{lengua} · todas tienen guía {sin_guia or ''}", not sin_guia)
    if completa:
        check("el recorrido termina en la última pantalla", not _hay(at, "guia_siguiente") and len(vistas) >= 25)
    at.button(key="guia_terminar").click().run()
    check(f"{lengua} · «Terminar el recorrido» lo quita", not _hay(at, "guia_terminar"))
    for clave in (list(G.EJEMPLOS)[1:] if completa else ["varios"]):
        at.button(key="top_guia").click().run()
        at.button(key=f"guia_abrir_{clave}").click().run()
        _sano(at, f"{lengua} · ejemplo «{clave}»")
        mapa = [v for x in at.session_state["nav_mapa"].values() for v in x]
        check(f"{lengua} · «{clave}»: ninguna vista en dos secciones", len(mapa) == len(set(mapa)))
        check(f"{lengua} · «{clave}»: todas sus vistas tienen guía", all(guia_de(v) for v in mapa))
    fijar_idioma("es")


def main():
    contenido()
    archivos()
    historias()
    pantalla("es", True)
    pantalla("en", False)
    print("\nTodo bien: guía, ejemplos y recorrido.")


if __name__ == "__main__":
    main()
