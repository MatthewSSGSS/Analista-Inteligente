"""«📅 Mes a mes» y «🔔 Mis alertas»: que comparen bien y que no mientan.

Lo que se protege:
- Un problema que sale de la lista NO siempre está resuelto: quien pasó de 62 % a 71 % de la meta
  ya no se sale tanto de lo normal, pero sigue lejos. Se dice «vigilar», no «resuelto».
- «Sigue igual desde hace N meses» cuenta meses SEGUIDOS: si un mes no estuvo, la racha se corta.
- Si un mes está guardado en la memoria y también sale de los datos, manda el guardado (es lo que
  se le dijo al comité); el mes actual siempre sale de los datos.
- La memoria va y vuelve (descargar → subir) sin perder fotos ni alertas, y un archivo cualquiera
  no se acepta como memoria.
- Con la base de historias de tests/profundo_test.py, rehacer el mes anterior con los datos
  cortados da exactamente lo que daría un archivo que llegara solo hasta ese mes.
- Las alertas dan las mismas cifras que el cálculo a mano, no cuentan lo mal escrito («Tunjaa»),
  encuentran a quien va DENTRO de un grupo ya marcado (los puntos de un asesor que dejó de
  registrar) y dicen cuándo una regla no aplica al archivo en vez de callar.

PYTHONPATH=. python tests/historial_alertas_test.py
"""
import importlib.util
import logging
import warnings
from pathlib import Path

import pandas as pd

from core import historial as H
from core import mis_alertas as A
from core.profile import profile_sheet
from core.profundo import analisis_profundo

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _foto(mes, hallazgos, segmentos=None, metrica="Ventas", origen="datos"):
    return {"mes": mes, "metrica": metrica, "hoja": "H", "origen": origen, "indicadores": [{"metrica": "Ventas", "mes": 100.0}],
            "hallazgos": [{"clave": H.clave_hallazgo(h), "titulo": h.get("titulo", h["tipo"]), "severidad": "alta",
                           "impacto": 1.0, "accion": "", **h} for h in hallazgos],
            "segmentos": segmentos or {}}


def comparacion_a_mano():
    ana = {"tipo": "meta", "dimension": "Asesor", "segmento": "Ana"}
    beto = {"tipo": "meta", "dimension": "Asesor", "segmento": "Beto"}
    caro = {"tipo": "dejo", "dimension": "Asesor", "segmento": "Caro"}
    dani = {"tipo": "cae", "dimension": "Canal", "segmento": "Calle"}
    segs = lambda a, b, c: {"Asesor": {"etiqueta": "Asesor", "n": 3, "valores": {
        "Ana": {"mes": 10.0, "cumplimiento": a, "posicion": 3}, "Beto": {"mes": 20.0, "cumplimiento": b, "posicion": 2},
        "Caro": {"mes": c, "cumplimiento": None, "posicion": 1}}}}
    fotos = [_foto("2026-10", [dani], segs(0.71, 1.04, 5.0)),          # Ana sale con 71 %, Beto cumple, Caro volvió
             _foto("2026-09", [ana, beto, caro, dani], segs(0.62, 0.80, 0.0)),
             _foto("2026-08", [dani]),
             _foto("2026-06", [dani])]                                  # julio no está: la racha se corta en agosto
    c = H.comparar(fotos)
    est = {h["segmento"]: (h["estado"], h["nota"]) for h in c["resueltos"]}
    check("Ana (62 % → 71 %) no está «resuelta»: hay que vigilarla", est["Ana"][0] == "vigilar" and "71%" in est["Ana"][1])
    check("Beto (80 % → 104 %) sí: ya cumple", est["Beto"] == ("resuelto", "ya cumple la meta (104%)"))
    check("Caro volvió a registrar", est["Caro"] == ("resuelto", "volvió a registrar"))
    calle = next(h for h in c["siguen"] if h["segmento"] == "Calle")
    check("«Calle» sigue desde hace 3 meses seguidos (junio no cuenta: falta julio)", calle["meses"] == 3)
    check("el resumen lo dice", "1 sigue igual" in c["resumen"] and "2 resueltos" in c["resumen"]
          and "salió de la lista" in c["resumen"])

    mem = H.guardar_foto(H.memoria_vacia(), _foto("2026-09", [ana], metrica="Ventas"))
    mem["alertas"] = [A.nueva_regla("Asesor", "cumplimiento_mes", "<", 0.9)]
    vuelta = H.leer_memoria(H.exportar_memoria(mem))
    check("la memoria va y vuelve con sus fotos y alertas", len(vuelta["fotos"]) == 1 and len(vuelta["alertas"]) == 1)
    juntas = H.juntar([_foto("2026-10", []), _foto("2026-09", [dani])], vuelta)
    check("un mes guardado manda sobre el mismo mes rehecho con los datos",
          [f["origen"] for f in juntas] == ["datos", "guardada"] and juntas[1]["hallazgos"][0]["segmento"] == "Ana")
    check("y no se mezclan métricas distintas",
          len(H.juntar([_foto("2026-10", [], metrica="Unidades")], vuelta)) == 1)
    try:
        H.leer_memoria(b'{"cualquier": "cosa"}')
        check("un JSON cualquiera no es una memoria", False)
    except ValueError:
        check("un JSON cualquiera no es una memoria", True)


def _historias():
    ruta = Path(__file__).with_name("profundo_test.py")
    spec = importlib.util.spec_from_file_location("profundo_test", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    item = profile_sheet(modulo._base_con_historias(), {"sheet_name": "H", "workbook_name": "historias.xlsx"})
    return item["processed"], item["profile"]["schema"]


def con_datos():
    df, sc = _historias()
    r = analisis_profundo(df, sc)
    fotos = H.fotos_desde_datos(df, sc, r, 2, "historias.xlsx", "H")
    check("del archivo salen octubre, septiembre y agosto", [f["mes"] for f in fotos] == ["2026-10", "2026-09", "2026-08"])
    m = df["Fecha"].dt.to_period("M")
    solo_hasta_sep = analisis_profundo(df[m <= pd.Period("2026-09", "M")], sc, metrica=r["metrica"])
    check("septiembre rehecho = el análisis de un archivo que llega hasta septiembre",
          sorted(h["clave"] for h in fotos[1]["hallazgos"]) == sorted(H.clave_hallazgo(h) for h in solo_hasta_sep["hallazgos"]))
    c = H.comparar(fotos)
    pedro = [h for h in c["siguen"] + c["nuevos"] if h["segmento"] == "Pedro Pérez" and h["tipo"] == "dejo"]
    check("Pedro Pérez (sin registros desde septiembre) aparece en la comparación", bool(pedro))
    sep_ventas = float(df.loc[m == pd.Period("2026-09", "M"), "Ventas"].sum())
    ind = next(i for i in c["indicadores"] if i["metrica"] == "Ventas")
    check("el indicador del informe anterior = ventas de septiembre a mano", abs(ind["antes"] - sep_ventas) < 1e-6)

    # Alertas
    oct26 = m == pd.Period("2026-10", "M")
    reglas = [A.nueva_regla("Supervisor", "cumplimiento_mes", "<", 0.9), A.nueva_regla("Asesor", "dejo"),
              A.nueva_regla("Punto", "dejo"), A.nueva_regla("Ciudad", "mes", ">", 0),
              A.nueva_regla("Bodega", "mes", ">", 0), A.nueva_regla(A.TOTAL, "vs_mes_anterior", ">", -1, metrica="Ventas")]
    res = A.evaluar(reglas, r)
    real = df[oct26].groupby("Supervisor")["Ventas"].sum() / df[oct26].groupby("Supervisor")["Meta"].sum()
    esperados = sorted(real[real < 0.9].index)
    check(f"supervisores bajo el 90 % = cálculo a mano ({esperados})",
          sorted(d["segmento"] for d in res[0]["disparos"]) == esperados and all(
              abs(d["valor"] - real[d["segmento"]]) < 1e-9 for d in res[0]["disparos"]))
    check("«deja de registrar» encuentra a Pedro Pérez", [d["segmento"] for d in res[1]["disparos"]] == ["Pedro Pérez"])
    check("y a sus puntos, que van dentro de él", len(res[2]["disparos"]) == 3
          and all("Pedro" in d["segmento"] and "dentro de Pedro Pérez" in d["cifra"] for d in res[2]["disparos"]))
    check("«Tunjaa» (mal escrita) no dispara alertas", "Tunjaa" not in [d["segmento"] for d in res[3]["disparos"]])
    check("una columna que no existe se dice, no se calla", not res[4]["aplica"] and "Bodega" in res[4]["motivo"])
    check("una regla sobre el total funciona", res[5]["aplica"] and len(res[5]["disparos"]) == 1)
    check("las sugerencias empiezan por el supervisor bajo el 90 %",
          A.sugerencias(r)[0]["dimension"] == "Supervisor" and A.sugerencias(r)[0]["umbral"] == 0.9)
    check("y se leen en español", A.describir(reglas[0], {"Supervisor": "Supervisor"})
          == "Cada supervisor con cumplimiento de la meta del mes por debajo de 90,0%")


def main():
    comparacion_a_mano()
    con_datos()
    print("\nMes a mes y alertas: todo OK.")


if __name__ == "__main__":
    main()
