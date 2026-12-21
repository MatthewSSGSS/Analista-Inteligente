from core.diagnostics import miles
import pandas as pd
import streamlit as st


def _datos_calidad(profile) -> dict:
    """Lo que dibuja «Calidad del dato» en JavaScript (ui/web/calidad.*), en texto plano."""
    q = profile["quality"]
    score = float(q.get("score", 0))
    tono, estado = (("positive", "Base sólida") if score >= 90 else
                    ("neutral", "Utilizable con cuidado") if score >= 75 else ("negative", "Calidad baja"))
    veredicto = ("Los datos presentan una base sólida para el análisis automático." if score >= 90 else
                 "Los datos son utilizables, pero conviene revisar las columnas con faltantes o duplicados." if score >= 75
                 else "La calidad es baja: revisa los datos antes de tomar decisiones con estos resultados.")
    columnas = []
    tabla = q.get("columns")
    if isinstance(tabla, pd.DataFrame) and not tabla.empty:
        for _, f in tabla.iterrows():
            faltan_pct = float(f.get("Faltantes %", 0) or 0)
            columnas.append({"n": str(f.get("Columna", "")), "tipo": str(f.get("Tipo", "")),
                             "completo": max(0.0, 100 - faltan_pct),
                             "faltan": miles(int(f.get('Faltantes', 0) or 0)) if f.get("Faltantes") else "",
                             "unicos": miles(int(f.get('Únicos', 0) or 0))})
        columnas.sort(key=lambda c: c["completo"])
    return {
        "puntaje": score, "tono": tono, "estado": estado, "veredicto": veredicto,
        "nota": ("La calidad mide estructura, valores faltantes y duplicados. Los faltantes numéricos cuentan como 0 en "
                 "los cálculos; los de texto se conservan como faltantes."),
        "medidas": [{"n": "Completitud", "v": float(q.get("completeness", 0))},
                    {"n": "Consistencia", "v": float(q.get("consistency", 0))},
                    {"n": "Validez", "v": float(q.get("validity", 0))}],
        "duplicados": miles(int(q.get('duplicate_rows', 0))),
        "columnas": columnas,
        "cambios": [str(x) for x in profile.get("cleaning_log") or []],
    }


def render_quality(profile):
    """«✅ Calidad del dato» con la plantilla de lectura: qué tan listo está el archivo, columna por columna
    lo que falta y lo que se limpió solo. Antes era una pantalla en JavaScript (ui/web/calidad.*)."""
    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    from ui.layouts.tabs import VISTA_ORGANIZAR, ir_a
    P.estilos()
    d = _datos_calidad(profile)
    q = profile["quality"]
    score = d["puntaje"]
    tono = {"positive": "bien", "neutral": "alerta", "negative": "mal"}[d["tono"]]
    incompletas = [c for c in d["columnas"] if c["completo"] < 100]
    titular = (f"El archivo está **{score:.0f} %** listo para analizar: {d['estado'].lower()}."
               + (f" {len(incompletas)} columna{'s' if len(incompletas) != 1 else ''} con vacíos." if incompletas else ""))
    st.markdown(P.conclusion("Tus datos · calidad del dato", titular, d["veredicto"] + " " + d["nota"], tono,
                             lado_html=P.anillo(score / 100, None, f"{score:.0f} %", "calidad")), unsafe_allow_html=True)
    cifras = [{"etiqueta": m["n"], "valor": f"{m['v']:.0f} %", "nota": "",
               "tono": "bien" if m["v"] >= 95 else ("alerta" if m["v"] >= 80 else "mal")} for m in d["medidas"]]
    cifras.append({"etiqueta": "Filas repetidas", "valor": d["duplicados"], "nota": "idénticas a otra",
                   "tono": "alerta" if d["duplicados"] not in ("0", "") else "bien"})
    cifras.append({"etiqueta": "Columnas con vacíos", "valor": str(len(incompletas)), "nota": f"de {len(d['columnas'])}",
                   "tono": "alerta" if incompletas else "bien"})
    st.markdown(P.cifras(cifras), unsafe_allow_html=True)
    st.button("🧹 Corregir el archivo", key="calidad_ir_organizar", on_click=ir_a, args=(VISTA_ORGANIZAR,))
    filas = [{"nombre": c["n"], "valor": f"{c['completo']:.0f} %", "w": c["completo"],
              "tono": "bien" if c["completo"] >= 99.5 else ("alerta" if c["completo"] >= 90 else "mal"),
              "nota": f"{c['tipo']} · {c['unicos']} valores distintos" + (f" · faltan {c['faltan']}" if c["faltan"] else "")}
             for c in d["columnas"][:14]]
    lectura = ([f"La más incompleta: **{incompletas[0]['n']}** ({incompletas[0]['completo']:.0f} % completa)."]
               if incompletas else ["Todas las columnas están completas."])
    tarjetas = [P.tarjeta("Columna por columna", G.barras_h(filas, 100, "Completa"),
                          sub="qué parte de cada columna tiene dato · las más incompletas primero", ancha=True,
                          lectura=lectura)]
    if d["cambios"]:
        tarjetas.append(P.tarjeta("Lo que se limpió solo", G.que_dice(d["cambios"][:8]),
                                  sub="al leer el archivo, sin tocar el original"))
    P.grilla(tarjetas)
    with P.detalle("📋 La tabla de calidad por columna y las relaciones detectadas"):
        st.dataframe(q["columns"], width="stretch", hide_index=True)
        if profile.get("relationships"):
            st.markdown("**Relaciones detectadas**")
            st.dataframe(profile["relationships"], width="stretch", hide_index=True)
