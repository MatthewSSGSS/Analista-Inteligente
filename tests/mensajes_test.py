"""Regresiones de los mensajes individuales y del grupo."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _unidos_con_motor():
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, perfil = item["processed"], item["profile"]
    schema = dict(perfil["schema"])
    from core.contexto import metas_externas
    schema["metas_externas"] = metas_externas(wb, "Consolidado", {})
    dashboard = build_dashboard(df, perfil)
    metas, _, _ = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    return wb, df, schema, dashboard, metas


def test_grupo_y_calculos():
    from core import como_vamos as CV
    from core.mensajes import mensajes_del_dia
    _, df, schema, dashboard, metas = _unidos_con_motor()
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas, "Supervisor")
    m = mensajes_del_dia(df, schema, metas, "Valor venta", "Supervisor", dashboard)
    nombres = set(cv["por_dim"]["nombre"].astype(str)) - {"(sin cruce)"}
    check("un mensaje por cada actor del desglose completo", {p["nombre"] for p in m["personas"]} == nombres)
    texto = "\n".join([m["grupo"]["texto"]] + [p["texto"] for p in m["personas"]])
    check("no incluye sin cruce ni valores NA", "(sin cruce)" not in texto.lower()
          and all(x not in texto for x in ("<", "<NA>", "nan")))
    persona = next(p for p in m["personas"] if p["nombre"] == str(cv["por_dim"].iloc[0]["nombre"]))
    fila = cv["por_dim"].loc[cv["por_dim"]["nombre"].eq(persona["nombre"])].iloc[0]
    check("avance y normal a hoy salen de como_vamos",
          f"{fila['cumplimiento'] * 100:.0f} % de tu meta" in persona["texto"]
          and f"lo normal a hoy es {cv['ritmo']['parte'] * 100:.0f} %" in persona["texto"])
    if cv["corte"]["parcial"] and fila["meta"] > 0 and fila["estado"] != CV.AL_DIA:
        dias = cv["ritmo"]["dias_restantes"]
        esperado = (fila["meta"] - fila["real"]) / dias
        check("falta diaria usa meta menos real sobre días restantes",
              f"{esperado / 1000:.0f}K por día" in persona["texto"] or "por día en los" in persona["texto"])
    ranking = cv["por_dim"].dropna(subset=["cumplimiento"]).sort_values("cumplimiento", ascending=False)
    esperado_puesto = ranking.index.get_loc(cv["por_dim"].index[cv["por_dim"]["nombre"].eq(persona["nombre"])][0]) + 1
    check("posición usa el grupo completo", f"Vas {esperado_puesto}.º de {len(ranking)}" in persona["texto"])
    tonos = {"bien": 0, "alerta": 0, "mal": 0}
    for p in m["personas"]:
        fila = cv["por_dim"].loc[cv["por_dim"]["nombre"].astype(str).eq(p["nombre"])].iloc[0]
        if fila["meta"] > 0:
            relacion = fila["cumplimiento"] / (cv["ritmo"]["parte"] if cv["corte"]["parcial"] else 1)
            esperado_tono = "bien" if relacion >= 1 else "alerta" if relacion >= .9 else "mal"
            tonos[p["tono"]] += 1
            check(f"{p['nombre']}: tono según cumplimiento de lo esperado",
                  p["tono"] == esperado_tono)
    dias_restantes = cv["ritmo"].get("dias_restantes",
                                    cv["corte"]["dias_mes"] - cv["corte"]["dia"])
    if any(tonos.values()) and dias_restantes:
        caso = next(p for p in m["personas"] if p["tono"] in ("alerta", "mal")
                    and p["cumplimiento"] is not None)
        fila = cv["por_dim"].loc[cv["por_dim"]["nombre"].astype(str).eq(caso["nombre"])].iloc[0]
        falta_dia = (fila["meta"] - fila["real"]) / dias_restantes
        from core.diagnostics import _fmt
        check("falta por día usa meta menos real dividido por días restantes",
              f"{_fmt(falta_dia)} por día en los" in caso["texto"])
    orden = [p["tono"] for p in m["personas"]]
    check("los más atrasados reciben mensaje primero", orden == sorted(
        orden, key=lambda t: {"mal": 0, "alerta": 1, "bien": 2, "neutro": 3}[t]))


def test_historia_clientes_y_cierre():
    from clientes_datos import ventas
    from core.clientes import analisis_clientes
    from core.mensajes import mensajes_del_dia
    df, _ = ventas()
    schema = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor", "Región", "Producto"],
              "text": [], "ids": [], "metrics": ["Valor"], "numeric": ["Valor"], "geography": []}
    m = mensajes_del_dia(df, schema, metrica="Valor", dim="Asesor")
    asesor = next((p for p in m["personas"] if "Tus clientes por llamar:" in p["texto"]), None)
    a = analisis_clientes(df, schema, "Valor", cliente="Cliente", responsable="Asesor")
    top = next(c for c in a["llamar"] if c["responsable"] == asesor["nombre"])
    check("sin meta habla de su historia, sin puesto", "historia" in asesor["texto"].lower()
          and "Vas " not in asesor["texto"])
    check("nombra al cliente de mayor valor asignado", top["cliente"] in asesor["texto"])
    fecha = pd.to_datetime(df["Fecha"])
    octubre = df[fecha.dt.to_period("M") <= pd.Period("2025-10")].copy()
    fechas_oct = pd.to_datetime(octubre["Fecha"])
    octubre.loc[fechas_oct.dt.to_period("M").eq(pd.Period("2025-10")), "Fecha"] = pd.Timestamp("2025-10-31")
    metas = pd.DataFrame({"_mes": [pd.Period("2025-10")] * 8,
                          "Asesor": [f"Asesor {i}" for i in range(1, 9)], "Meta": [1000.0] * 8})
    m_cerrado = mensajes_del_dia(octubre, schema, metas, "Valor", "Asesor")
    check("el corte de octubre completo dice cerraste", "Cerraste octubre" in m_cerrado["personas"][0]["texto"])


def test_agente():
    from core.agente import planear
    from core.agente_herramientas import Contexto, ejecutar
    _, df, schema, dashboard, _ = _unidos_con_motor()
    from core.contexto import metas_externas
    wb, *_ = _unidos_con_motor()
    schema["metas_externas"] = metas_externas(wb, "Consolidado", {})
    ctx = Contexto(df, schema, dashboard, wb, "Consolidado")
    plan = planear("¿Qué le digo a Pedro Gil?", ctx)
    check("agente planea mensaje para la persona", plan[0][0] == "mensaje" and
          plan[0][1]["segmento"][1] == "Pedro Gil")
    r = ejecutar(ctx, "mensaje", {"segmento": "Pedro Gil"})
    check("respuesta del agente contiene su cumplimiento", r["ok"] and "% de tu meta" in r["lineas"][0])
    grupo = ejecutar(ctx, "mensaje", {})
    check("el agente también devuelve el mensaje grupal y su vista", grupo["ok"]
          and grupo["vista"] == "mensajes" and grupo["titulo"] == "Mensaje para el grupo")


def test_app_test():
    from streamlit.testing.v1 import AppTest
    from consola_test import _unidos
    codigo = "\n".join([
        "import sys", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})", "import streamlit as st",
        "if 'workbook' not in st.session_state:", "    from consola_test import _unidos",
        "    st.session_state.workbook = _unidos()[0]", "    st.session_state.app_started = True",
        "    st.session_state.analysis_mode = 'completo'",
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())", ""])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    at.button(key="nav_sec_seguir").click().run()
    check("la vista aparece en ¿Se está haciendo?", any(b.label == "📨 Mensajes del día" for b in at.button))
    next(b for b in at.button if b.label == "📨 Mensajes del día").click().run()
    check("la vista muestra conclusión y mensajes en bloques de código",
          not at.exception and any("mensajes listos" in str(x.value).lower() for x in at.markdown)
          and len(at.code) >= 1)


def test_tono():
    """Al grupo no se le expone a los atrasados; al atrasado se le da su ritmo, no su puesto."""
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.mensajes import mensajes_del_dia
    from core.resumen_dia import metas_disponibles
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    metas = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})[0]
    m = mensajes_del_dia(df, schema, metas, "Valor venta", None, build_dashboard(df, item["profile"]))
    atrasados = [p for p in m["personas"] if p["tono"] == "mal"]
    check("el mensaje del grupo no nombra a los atrasados",
          atrasados and not any(p["nombre"].split()[0] in m["grupo"]["texto"] for p in atrasados))
    check("al atrasado no se le dice su puesto", not any(".º de" in p["texto"] for p in atrasados))
    check("al atrasado con ventas se le dice su ritmo frente a lo que necesita",
          any("por día: necesitas" in p["texto"] for p in atrasados))


def main():
    test_grupo_y_calculos()
    test_historia_clientes_y_cierre()
    test_agente()
    test_tono()
    test_app_test()
    print("\nMensajes del día: pruebas completadas.")


if __name__ == "__main__":
    main()
