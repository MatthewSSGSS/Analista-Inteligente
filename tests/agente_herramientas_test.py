"""Las herramientas del agente devuelven las lecturas de los motores del panel."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _contexto():
    from core.agente_herramientas import Contexto
    from consola_test import _unidos
    from core.contexto import metas_externas
    from core.dashboard_engine import build_dashboard
    wb, _crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, profile = item["processed"], item["profile"]
    schema = dict(profile["schema"])
    schema["metas_externas"] = metas_externas(wb, "Consolidado", {})
    dashboard = build_dashboard(df, profile)
    return Contexto(df, schema, dashboard, wb, "Consolidado")


def test_herramientas():
    from core import agente_herramientas as H
    ctx = _contexto()
    muestra = ctx.df["Supervisor"].dropna().astype(str).unique().tolist()
    valores = [x for x in muestra if x][:2]
    casos = [
        (H.como_vamos(ctx), "tablero"),
        (H.quien_va(ctx, orden="peor"), "equipo"),
        (H.por_que(ctx), "a_fondo"),
        (H.hallazgos(ctx), "a_fondo"),
        (H.que_hacer(ctx), "atacar"),
        (H.proyeccion(ctx), "proyeccion"),
        (H.simular(ctx), "simulador"),
        (H.ficha(ctx, ("Supervisor", valores[0])), "seguimiento"),
        (H.tendencia(ctx), "proyeccion"),
        (H.comparar(ctx, ("Supervisor", valores)), "equipo"),
        (H.total(ctx), None),
        (H.datos_usados(ctx), "datos_uso"),
    ]
    for (r, vista), nombre in zip(casos, ("como_vamos", "quien_va", "por_que", "hallazgos", "que_hacer",
                                          "proyeccion", "simular", "ficha", "tendencia", "comparar", "total",
                                          "datos_usados")):
        check(f"{nombre} devuelve líneas y vista", r["ok"] and r["lineas"] and r["vista"] == vista)
        check(f"{nombre} no produce HTML", all("<" not in x for x in r["lineas"]))
    check("como_vamos conserva el titular del panel", casos[0][0]["lineas"][0] == ctx.resumen["titular"])
    from ui.assistant import _dibujar_grafico
    con_grafico = [r for r, _ in casos if r.get("grafico")]
    check("cada gráfica del agente se dibuja como HTML seguro",
          all(("<svg" in _dibujar_grafico(r["grafico"]) or "rd-hbarras" in _dibujar_grafico(r["grafico"]))
              and "<script" not in _dibujar_grafico(r["grafico"]).casefold() for r in con_grafico))
    from core.agente_herramientas import Contexto
    sin_dashboard = Contexto(ctx.df, ctx.schema, dashboard=None, workbook=ctx.workbook, sheet=ctx.sheet)
    check("Contexto sin dashboard funciona en como_vamos", H.como_vamos(sin_dashboard)["ok"])
    r = casos[1][0]
    from core.como_vamos import como_vamos, dimension_sugerida
    dim = dimension_sugerida(ctx.df, ctx.schema, ctx.metas)
    cv = como_vamos(ctx.df, ctx.fecha, ctx.metrica, ctx.metas_por(dim), dim)
    peor = cv["por_dim"].sort_values("cumplimiento", ascending=True).iloc[0]["nombre"]
    check("quien_va ordena por menor cumplimiento y declara tamaño", str(peor) in r["lineas"][1]
          and "de " in r["lineas"][0])
    if ctx.resumen.get("hay_meta"):
        check("como_vamos grafica el mismo cumplimiento del Tablero",
              abs(casos[0][0]["grafico"]["valor"] - ctx.resumen["anillo"]["valor"]) < 1e-9)
    nombres_lineas = {r["lineas"][i].split("**")[1] for i in range(1, len(r["grafico"]["filas"]) + 1)}
    nombres_barras = {fila["nombre"] for fila in r["grafico"]["filas"]}
    check("quien_va dibuja las mismas personas que sus líneas", nombres_barras == nombres_lineas)
    sin_anio = H.vs_anio_pasado(ctx)
    check("vs_anio_pasado explica que el consolidado no trae historia anual",
          not sin_anio["ok"] and "No hay datos del año pasado para comparar." in sin_anio["lineas"])
    mezcla = H.mezcla(ctx)
    check("mezcla del demo suma todas sus partes", mezcla.get("ok") and
          abs(sum(f["part"] for f in mezcla["grafico"]["filas"]) - 1) < .01)
    from clientes_datos import ventas
    from core.profile import profile_sheet
    from core.dashboard_engine import build_dashboard
    clientes_df, sembrados = ventas()
    perfil = profile_sheet(clientes_df)
    ctx_clientes = H.Contexto(perfil["processed"], perfil["profile"]["schema"],
                              build_dashboard(perfil["processed"], perfil["profile"]))
    r_clientes = H.clientes(ctx_clientes)
    dormidos = [f"Cliente {i:03d}" for i in range(3, 9)]
    check("clientes menciona a los dormidos sembrados", r_clientes["ok"] and
          any(nombre in " ".join(r_clientes["lineas"]) for nombre in dormidos))
    r_responsable = H.clientes(ctx_clientes, ("Asesor", "Asesor 1"))
    llamadas_resp = [linea for linea in r_responsable.get("lineas", []) if linea.startswith("**")]
    check("clientes filtra las llamadas al responsable elegido", r_responsable["ok"] and
          bool(llamadas_resp) and all("Asesor 1" in linea for linea in llamadas_resp))
    check("clientes sin columna adecuada explica el motivo", not H.clientes(ctx)["ok"] and
          "Este archivo no trae una columna de clientes" in H.clientes(ctx)["lineas"][0])
    r_anio = H.vs_anio_pasado(ctx_clientes)
    check("vs_anio_pasado explica mes y año corrido con datos históricos",
          r_anio["ok"] and len(r_anio["lineas"]) == 2 and
          r_anio["grafico"]["tipo"] == "meses" and
          any(m.get("anio_pasado") is not None for m in r_anio["grafico"]["meses"]))
    nuevos_graficos = [r_clientes.get("grafico"), r_anio.get("grafico"), mezcla.get("grafico")]
    check("las gráficas nuevas también se dibujan sin etiquetas de script",
          all(g and ("<svg" in _dibujar_grafico(g) or "rd-hbarras" in _dibujar_grafico(g) or
                     "rd-dona" in _dibujar_grafico(g)) and "<script" not in _dibujar_grafico(g).casefold()
              for g in nuevos_graficos))
    sin_ajuste = H.simular(ctx)
    con_ajuste = H.simular(ctx, ajuste=0.1)
    def numero(valor):
        texto = str(valor).replace(",", "")
        factor = 1
        for sufijo, mult in (("mil M", 1_000_000_000), ("M", 1_000_000), ("K", 1_000)):
            if sufijo in texto:
                texto, factor = texto.replace(sufijo, "").strip(), mult
                break
        return float(texto) * factor
    base = next(c["valor"] for c in sin_ajuste["cifras"] if c["etiqueta"] == "Si todo sigue igual")
    cierre = next(c["valor"] for c in con_ajuste["cifras"] if c["etiqueta"] == "Con el escenario")
    check("ajuste positivo sube el cierre simulado", numero(cierre) > numero(base))
    solo_mediana = H.simular(ctx, a_la_mediana=True)
    mediana_y_ajuste = H.simular(ctx, a_la_mediana=True, ajuste=0.1)
    cierre_mediana = next(c["valor"] for c in solo_mediana["cifras"] if c["etiqueta"] == "Con el escenario")
    cierre_combinado = next(c["valor"] for c in mediana_y_ajuste["cifras"] if c["etiqueta"] == "Con el escenario")
    check("mediana y ajuste aplican ambas palancas", numero(cierre_combinado) > numero(cierre_mediana))
    hall = ctx.profundo.get("hallazgos", [])
    texto_hallazgos = " ".join((h.get("titulo", "") + " " + h.get("texto", "")) for h in hall).casefold()
    segmento_hallazgo = next(((c, str(v)) for c in ctx.df.columns
                              if c in set(ctx.schema.get("categorical", []) + ctx.schema.get("geography", [])
                                          + ctx.schema.get("ids", []))
                              for v in ctx.df[c].dropna().astype(str).unique()
                              if len(str(v)) >= 3 and str(v).casefold() in texto_hallazgos), None)
    check("hay segmento de datos mencionado por un hallazgo", segmento_hallazgo is not None)
    if segmento_hallazgo:
        h_segmentado = H.hallazgos(ctx, segmento_hallazgo)
        valor_segmento = segmento_hallazgo[1].casefold()
        check("hallazgos acepta tupla y devuelve el segmento", h_segmentado["ok"] and
              any(valor_segmento in linea.casefold() for linea in h_segmentado["lineas"]))
    error = H.ficha(ctx, ("ColumnaQueNoExiste", "x"))
    check("error de ficha es amable y no expone excepción", not error["ok"] and
          all(not any(tecnico in linea for tecnico in ("Traceback", "ValueError", "KeyError", "TypeError"))
              for linea in error["lineas"]))
    check("datos_usados expresa el periodo en palabras", all("00:00:00" not in linea for linea in casos[-1][0]["lineas"]))
    check("ejecutar encuentra a Marta León", H.ejecutar(ctx, "ficha", {"quien": "Marta León"})["ok"])
    no = H.ejecutar(ctx, "ficha", {"quien": "Nadie Existe"})
    check("ejecutar informa nombre inexistente sin excepción", not no["ok"] and "Nadie Existe" in no["lineas"][0])


def main():
    test_herramientas()
    print("\nHerramientas del agente: todo en orden.")


if __name__ == "__main__":
    main()
