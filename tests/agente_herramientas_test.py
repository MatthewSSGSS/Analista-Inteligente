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
