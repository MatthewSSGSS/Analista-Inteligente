"""Pruebas del ciclo de compromisos y su memoria persistente."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _datos():
    from clientes_datos import ventas
    from core.profile import profile_sheet
    df, _ = ventas()
    resultado = profile_sheet(df)
    return resultado["processed"], resultado["profile"]["schema"]


def test_clientes_y_memoria():
    from core.compromisos import evaluar, nuevo, sugeridos
    from core.historial import exportar_memoria, leer_memoria, memoria_vacia
    df, schema = _datos()
    corte = df[pd.to_datetime(df["Fecha"]) <= pd.Timestamp("2026-01-10")].copy()
    marca_corte = df.loc[df["Cliente"] == "Cliente 000"].iloc[0].copy()
    marca_corte["Fecha"] = pd.Timestamp("2026-02-10")
    corte = pd.concat([corte, marca_corte.to_frame().T], ignore_index=True)
    esperado = float(df.loc[(df["Cliente"] == "Cliente 001") &
                            (pd.to_datetime(df["Fecha"]) > pd.Timestamp("2026-02-10")), "Valor"].sum())
    c = nuevo("cliente", "Cliente 001", "Llamar", "Pedro", "2026-02-20", corte,
              schema, "Valor", "Cliente")
    resultado = evaluar(c, df, schema)
    check("cliente 001 cumple al comprar después del corte", resultado["estado"] == "cumplido")
    check("el valor cumplido suma las compras posteriores", resultado["valor"] == esperado)
    atrasado = nuevo("cliente", "Cliente 003", "Recuperar", "Pedro", "2026-01-01", corte,
                     schema, "Valor", "Cliente")
    check("cliente dormido vence sin compra posterior",
          evaluar(atrasado, df, schema)["estado"] == "vencido")
    check("archivo cortado no inventa resultado", evaluar(c, corte, schema)["estado"] == "sin_datos")
    mem = memoria_vacia()
    mem["compromisos"] = [c, atrasado]
    importada = leer_memoria(exportar_memoria(mem))
    check("exportar e importar conserva compromisos", importada["compromisos"] == [c, atrasado])
    vieja = {"tipo": "memoria", "fotos": [], "alertas": []}
    check("una memoria vieja sin compromisos sigue abriendo", leer_memoria(vieja)["compromisos"] == [])
    from core.agente import planear
    from core.agente_herramientas import Contexto, ejecutar
    contexto = Contexto(df, schema, compromisos=[atrasado])
    check("el agente reconoce preguntas por compromisos",
          any(nombre == "compromisos" for nombre, _ in planear("¿Lo que se acordó dio resultado?", contexto)))
    lectura_agente = ejecutar(contexto, "compromisos", {})
    check("la herramienta lee la memoria y muestra vencidos",
          lectura_agente["ok"] and any("Venció" in x for x in lectura_agente["lineas"]))
    propuestos = sugeridos(df, schema, "Valor", n=8)
    check("sugerencias incluyen al dormido de mayor valor",
          propuestos and propuestos[0]["objetivo"] == "Cliente 006")
    sin_clientes = df.drop(columns="Cliente")
    schema_sin = {**schema, "categorical": [x for x in schema.get("categorical", []) if x != "Cliente"]}
    check("sin columna cliente, sugerencias no fallan", isinstance(sugeridos(sin_clientes, schema_sin, "Valor"), list))
    textos = json.dumps([resultado, propuestos], ensure_ascii=False, default=str).lower()
    check("lecturas sin marcas de datos faltantes", all(x not in textos for x in ("<na>", "nan", "(sin cruce)")))


def test_persona_con_metas():
    from consola_test import _unidos
    from core.compromisos import nuevo, evaluar
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    fechas = pd.to_datetime(df["Fecha"], errors="coerce")
    corte = df.loc[fechas <= pd.Timestamp("2026-11-10")].copy()
    if corte.empty or fechas.max() < pd.Timestamp("2026-11-18"):
        check("el fixture de personas incluye el corte solicitado", False)
        return
    persona = str(corte["Supervisor"].dropna().iloc[0])
    marca_corte = df.iloc[0].copy()
    marca_corte["Fecha"] = pd.Timestamp("2026-11-10")
    marca_corte["Supervisor"] = "Marcador de corte"
    marca_corte["Valor venta"] = 0
    corte = pd.concat([corte, marca_corte.to_frame().T], ignore_index=True)
    evaluacion = pd.concat([df, marca_corte.to_frame().T], ignore_index=True)
    c = nuevo("persona", persona, "Acelerar", "Gerente", "2026-11-30", corte, schema,
              "Valor venta", "Supervisor")
    base = c["base"]["ritmo_dia"]
    posterior = df.loc[(pd.to_datetime(df["Fecha"], errors="coerce") > pd.Timestamp("2026-11-10")) &
                       (df["Supervisor"].astype(str) == persona)]
    dias = max(1, (pd.to_datetime(posterior["Fecha"]).max().normalize() - pd.Timestamp("2026-11-10")).days)
    venta_dia = pd.to_numeric(posterior["Valor venta"], errors="coerce").fillna(0).sum() / dias
    esperado = "cumplido" if venta_dia >= base * 1.1 else "en_curso"
    check("el ritmo posterior coincide con el cálculo manual",
          evaluar(c, evaluacion, schema)["estado"] == esperado)


def test_libres_y_lectura():
    from core.compromisos import evaluar, lectura
    df, schema = _datos()
    libre = {"id": "libre-1", "tipo": "libre", "creado": "2026-02-10", "vence": "2026-02-20",
             "cerrado_a_mano": False, "nota": "", "que": "Revisar"}
    check("el compromiso libre pendiente sigue en curso",
          evaluar(libre, df, schema)["estado"] == "en_curso")
    check("el compromiso libre vencido vence sin mirar compras",
          evaluar({**libre, "vence": "2026-01-01"}, df, schema)["estado"] == "vencido")
    cerrado = evaluar({**libre, "cerrado_a_mano": True}, df, schema)
    check("el cierre manual marca cumplido", cerrado["estado"] == "cumplido")
    r = lectura([{"estado": "cumplido", "valor": 1_000_000}, {"estado": "cumplido", "valor": 2_100_000},
                 {"estado": "en_curso"}, {"estado": "en_curso"}, {"estado": "vencido"}])
    check("la lectura resume conteos y valor", "5 compromisos: 2 dieron resultado (+3.1M), 2 en curso y "
          "1 venció sin resultado." == r["titular"] and r["estado"] == "alerta")


def test_app_apila_compromiso():
    """La prueba se ejecuta dentro de Streamlit AppTest mediante el main de la app."""
    from streamlit.testing.v1 import AppTest
    codigo = ("import sys\n"
              f"sys.path.insert(0, {str(RAIZ / 'tests')!r})\n"
              "import streamlit as st\n"
              "from clientes_datos import libro\n"
              "if 'workbook' not in st.session_state:\n"
              "    st.session_state.workbook = libro()\n"
              "    st.session_state.app_started = True\n"
              "    st.session_state.analysis_mode = 'completo'\n"
              f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())\n")
    at = AppTest.from_string(codigo, default_timeout=240).run()
    check("la app carga sin errores", not at.exception)
    at.button(key="nav_sec_seguir").click().run()
    at.button(key="nav_btn_compromisos").click().run()
    botones = [b for b in at.button if str(b.key).startswith("comp_sug_")]
    check("la sección abre compromisos", bool(botones))
    botones[0].click().run()
    check("el sugerido se guarda en memoria", bool(at.session_state["analista_memoria"]["compromisos"]))
    at.button(key="nav_btn_mensajes_del_dia").click().run()
    at.button(key="nav_btn_compromisos").click().run()
    check("el compromiso sobrevive al cambio de vista",
          bool(at.session_state["analista_memoria"]["compromisos"]) and not at.exception)


def main():
    test_clientes_y_memoria()
    test_persona_con_metas()
    test_libres_y_lectura()
    test_app_apila_compromiso()


if __name__ == "__main__":
    main()
