"""Inventario heurístico de textos españoles pendientes de localizar."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from html import unescape
from pathlib import Path
import re
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from core.textos import CATALOGO

_MARCO = {
    "app.py", "ui/idioma.py", "ui/login.py", "ui/landing.py", "ui/mode_choice.py",
    "ui/guardados.py", "ui/filtros.py", "visualization/charts.py",
}
_FASE_2 = {
    "core/anio_vs_anio.py", "core/como_vamos.py", "core/contexto.py",
    "core/cuadro_comparativo.py", "core/forecast.py", "core/gramatica.py",
    "core/inicio.py", "core/lectura_comun.py", "core/mis_alertas.py",
    "core/resumen_dia.py", "core/sin_cruce.py",
    "ui/como_vamos.py", "ui/cuadro_comparativo.py", "ui/forecast.py", "ui/home.py",
    "ui/inicio.py", "ui/memoria.py", "ui/mis_alertas.py", "ui/resumen_dia.py",
    "ui/components/graficos_svg.py", "ui/components/lectura.py", "ui/components/plantilla.py",
}
_FASE_3 = {
    "core/anomalies.py", "core/brechas.py", "core/chart_explainer.py", "core/cleaner.py",
    "core/clientes.py", "core/columnas.py", "core/comercial.py", "core/comparison_engine.py",
    "core/compromisos.py", "core/dataset_classifier.py", "core/dataset_mode.py",
    "core/consolidar.py", "core/cross_sheet.py", "core/depurar.py", "core/descripcion.py",
    "core/diagnostics.py", "core/entity_engine.py", "core/executive.py", "core/explorador.py",
    "core/filas_basura.py", "core/finanzas.py", "core/gerencia.py", "core/historial.py",
    "core/imagen_ocr.py", "core/informe.py", "core/informe_bloques.py", "core/insights.py", "core/loader.py",
    "core/mensajes.py", "core/metas.py", "core/metas_sugeridas.py", "core/organizar.py",
    "core/periodos.py", "core/performance.py", "core/pivot_flatten.py", "core/planes.py", "core/por_valores.py",
    "core/profile.py", "core/registro_largo.py",
    "core/profundo.py", "core/seguimiento.py", "core/simulador.py", "core/territorio.py",
    "core/universal_analysis.py", "ui/a_fondo.py", "ui/anomalies.py", "ui/archivos.py",
    "ui/brechas.py", "ui/catalog.py", "ui/clientes.py", "ui/columnas.py", "ui/comercial.py",
    "ui/comparison.py", "ui/compromisos.py", "ui/dashboard.py", "ui/data_table.py", "ui/depurar.py",
    "ui/executive.py", "ui/explorer.py", "ui/georeferencing.py", "ui/guardados.py", "ui/imagenes.py",
    "ui/mensajes.py", "ui/mes_a_mes.py", "ui/metas_sugeridas.py", "ui/multi_sheet.py", "ui/organizar.py",
    "ui/periodos.py", "ui/person_compare.py", "ui/person_profile.py", "ui/planes.py", "ui/quality.py",
    "ui/simulador.py", "ui/tracking.py", "visualization/mapa_territorial.py",
}
_EXPORTACIONES = {"core/ficha_persona.py", "core/informe_semanal.py", "herramientas/informe_programado.py"}
_FASE_5 = {
    "core/agente.py", "core/agente_entidades.py", "core/agente_herramientas.py", "core/assistant_engine.py",
    "core/estructura.py", "core/territorio_plan.py", "ui/assistant.py", "ui/estructura.py", "ui/logistica.py",
    "ui/report_estructura.py", "ui/report_territorial.py", "ui/territorial.py",
}
_FASES = ("marco", "lecturas fase 2", "lecturas fase 3", "exportaciones", "fase 5", "lecturas", "vistas")
_PALABRAS = re.compile(
    r"[áéíóúñü¿¡]|\b(de|del|los|las|que|para|mes|según|hoy|promedio|meta|registros|"
    r"datos|guardar|archivo|filas|columnas|ver|ajustes|detalle|total|periodo)\b", re.I,
)
_ATRIBUTO = re.compile(r"""(?:aria-label|title|alt)=["']([^"'<>]+)["']""")
_ETIQUETAS = re.compile(r"<[^<>]+>")
_CSS_JS = re.compile(r"<(?:style|script)\b[^>]*>.*?</(?:style|script)>", re.S | re.I)
_CLAVES = {"key", "codigo", "id", "op", "slug", "mime", "file_name", "clave", "className",
           "color", "color_discrete_sequence", "testid", "selector"}
_LOGICA = {"get", "pop", "setdefault", "set_index", "groupby", "startswith", "endswith", "isidentifier",
           "compile", "search", "findall", "fullmatch", "match", "sub", "strftime", "strptime",
           "lower", "replace", "removeprefix", "joinpath", "isin", "assign", "rename"}


def fase(ruta: str) -> str:
    if ruta in _FASE_2:
        return "lecturas fase 2"
    if ruta in _FASE_3:
        return "lecturas fase 3"
    if ruta in _FASE_5:
        return "fase 5"
    if ruta in _MARCO or ruta.startswith(("ui/layouts/", "ui/components/", "ui/styles/")):
        return "marco"
    nombre = Path(ruta).stem
    if ruta in _EXPORTACIONES or nombre.startswith(("report_", "export", "interactive_report")):
        return "exportaciones"
    return "lecturas" if ruta.startswith("core/") else "vistas"


def limpio(texto: str) -> str:
    if texto.lstrip().startswith(":root{"):
        return ""  # Una hoja de estilos entera.
    texto = _CSS_JS.sub(" ", texto)
    atributos = _ATRIBUTO.findall(texto)
    plano = _ETIQUETAS.sub(" ", texto)
    return " ".join(unescape(" ".join([plano, *atributos])).split())


def parece_espanol(texto: str) -> bool:
    texto = limpio(texto)
    if not texto or len(texto) < 3 or not any(c.isalpha() for c in texto):
        return False
    if re.search(r"\\[bsdSwW]|\[\?[:=!]|\^\w|[|][^ ]+[|]", texto):
        return False
    if re.fullmatch(r"[\w.-]+\.(?:json|py|js|csv|xlsx?|html|svg|png|pdf|zip|txt)", texto, re.I):
        return False
    return bool(_PALABRAS.search(texto))


def _nombre(nodo) -> str:
    return getattr(nodo, "attr", getattr(nodo, "id", ""))


def _valor(nodo: ast.AST) -> str | None:
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return nodo.value
    if isinstance(nodo, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{…}" for v in nodo.values)
    return None


def _ignorar(nodo, padres) -> bool:
    hijo, padre = nodo, padres.get(nodo)
    while padre is not None:
        if isinstance(padre, ast.Expr) and isinstance(hijo, ast.Constant):
            return True
        if isinstance(padre, (ast.Compare, ast.Subscript, ast.FormattedValue, ast.MatchValue)):
            return True
        if isinstance(padre, ast.Dict) and hijo in padre.keys:
            return True
        if isinstance(padre, ast.keyword) and padre.arg in _CLAVES:
            return True
        if isinstance(padre, ast.Call):
            nombre = _nombre(padre.func)
            if nombre in _LOGICA | {"t", "tn", "traducir"} or (nombre == "_seccion" and hijo is padre.args[0]):
                return True
        if isinstance(padre, ast.Tuple) and padre.elts and hijo is padre.elts[0]:
            tabla = padres.get(padres.get(padre))
            if isinstance(tabla, ast.Assign) and any(_nombre(d) in {"_COLORES", "_PREGUNTAS"}
                                                     for d in tabla.targets):
                return True
        if isinstance(padre, (ast.Assign, ast.AnnAssign)):
            destinos = padre.targets if isinstance(padre, ast.Assign) else [padre.target]
            nombres = tuple(_nombre(d) for d in destinos)
            if any("MESES" in x or x.endswith(("_RE", "_ES", "_EN")) or x == "_DATOS_DE_FIGURA"
                   for x in nombres):
                return True
        if isinstance(padre, (ast.FunctionDef, ast.ClassDef, ast.Return, ast.Module)):
            return False
        hijo, padre = padre, padres.get(padre)
    return False


def inventario(raiz: Path = RAIZ) -> dict[str, list[tuple[int, str]]]:
    hallados = {}
    archivos = [raiz / "app.py", raiz / "herramientas" / "informe_programado.py"]
    for carpeta in ("core", "ui", "visualization"):
        archivos.extend(sorted((raiz / carpeta).rglob("*.py")))
    for archivo in archivos:
        ruta = archivo.relative_to(raiz).as_posix()
        if ruta.startswith("core/textos/"):
            continue
        fuente = archivo.read_text(encoding="utf-8-sig")
        lineas = fuente.splitlines()
        arbol = ast.parse(fuente, filename=ruta)
        padres = {hijo: padre for padre in ast.walk(arbol) for hijo in ast.iter_child_nodes(padre)}
        pendientes = set()
        for nodo in ast.walk(arbol):
            texto = _valor(nodo)
            if texto is None or isinstance(padres.get(nodo), ast.JoinedStr):
                continue
            if ruta in {"core/gramatica.py", "core/territorio.py"}:
                funcion = padres.get(nodo)
                while funcion is not None and not isinstance(funcion, ast.FunctionDef):
                    funcion = padres.get(funcion)
                if funcion and ruta == "core/gramatica.py" and funcion.name.endswith("_es"):
                    continue  # Concordancia que solo se ejecuta en español.
                if funcion and ruta == "core/territorio.py" and funcion.name in {
                    "_uno", "frase_motivo", "informe", "lectura",
                }:
                    continue  # Territorial es una vista de la fase 5.
            if "# idioma: no" in lineas[nodo.lineno - 1] or _ignorar(nodo, padres):
                continue
            if texto not in CATALOGO and parece_espanol(texto):
                pendientes.add((nodo.lineno, limpio(texto)))
        if pendientes:
            hallados[ruta] = sorted(pendientes)
    return hallados


_VISIBLES = {"tarjeta", "conclusion", "cabecera", "kpi_card", "_chart_card", "items", "markdown", "caption", "info",
             "warning", "error", "success", "button", "title", "subheader", "header", "write", "expander", "selectbox",
             "radio", "text_input", "toggle", "checkbox", "metric", "download_button", "popover", "multiselect",
             "slider", "spinner"}


def sin_envolver() -> list[str]:
    """Textos que SÍ están en el catálogo pero llegan a la pantalla sin pasar por `t()` (saldrían en español)."""
    hallados = []
    for archivo in [RAIZ / "app.py", RAIZ / "herramientas" / "informe_programado.py", *(RAIZ / "core").glob("*.py"), *(RAIZ / "ui").rglob("*.py")]:
        ruta = archivo.relative_to(RAIZ).as_posix()
        if fase(ruta) not in {"marco", "lecturas fase 2", "lecturas fase 3", "exportaciones"}:
            continue
        fuente = archivo.read_text(encoding="utf-8-sig")
        lineas = fuente.splitlines()
        for nodo in ast.walk(ast.parse(fuente, filename=ruta)):
            if not isinstance(nodo, ast.Call):
                continue
            nombre = getattr(nodo.func, "id", getattr(nodo.func, "attr", ""))
            visibles = list(nodo.args) if nombre in _VISIBLES else []
            visibles += [k.value for k in nodo.keywords if k.arg in {"help", "label", "sub", "titulo", "nota"}]
            for valor in visibles:
                for x in ([valor.body, valor.orelse] if isinstance(valor, ast.IfExp) else [valor]):
                    texto = x.value if isinstance(x, ast.Constant) and isinstance(x.value, str) else None
                    if CATALOGO.get(texto, texto) != texto and "# idioma: no" not in lineas[x.lineno - 1]:
                        hallados.append(f"{ruta}:{x.lineno}: {texto}")
    return sorted(hallados)


def imprimir(hallados, solo_totales=False) -> None:
    totales = Counter()
    for grupo in _FASES:
        if not solo_totales:
            print(f"\n[{grupo}]")
        for archivo, pendientes in hallados.items():
            if fase(archivo) != grupo:
                continue
            totales[grupo] += len(pendientes)
            if not solo_totales:
                print(archivo)
                for linea, texto in pendientes:
                    B = 140
                    print(f"  {linea}: {texto[:B]}{'…' if len(texto) > B else ''}")
    print("\nTotales")
    for grupo in _FASES:
        print(f"  {grupo}: {totales[grupo]}")
    print(f"  total: {sum(totales.values())}")


def en_vivo() -> None:
    sys.path.insert(0, str(RAIZ / "tests"))
    from idioma_test import recorrer
    from core.idioma import faltantes

    print("\nEn vivo (inglés, candidatos en español)")
    conocidos = {limpio(x) for x in CATALOGO.values()}
    for vista, textos in recorrer("en", comprobar=False):
        pendientes = sorted({limpio(texto) for texto in textos if parece_espanol(texto)} - conocidos)
        if pendientes:
            print(vista)
            for texto in pendientes:
                print(f"  {texto[:180]}")
    print("\nClaves sin traducción solicitadas durante el recorrido")
    for texto in sorted(faltantes()):
        if parece_espanol(texto):
            print(f"  {limpio(texto)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--en-vivo", action="store_true", help="Ejecuta el recorrido en inglés con AppTest")
    parser.add_argument("--solo-totales", action="store_true", help="Muestra solo los conteos por fase")
    args = parser.parse_args()
    imprimir(inventario(), args.solo_totales)
    if args.en_vivo:
        try:
            en_vivo()
        except ModuleNotFoundError as exc:
            parser.exit(1, f"No se pudo iniciar AppTest. Falta la dependencia {exc.name}.\n")


if __name__ == "__main__":
    main()
