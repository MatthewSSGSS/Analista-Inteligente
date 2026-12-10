# Recorrido del chat del gerente y persistencia al cambiar de vista.
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

for _clave_ia in ("AGENTE_PROVEEDOR", "AGENTE_MODELO", "AGENTE_API_KEY", "AGENTE_BASE_URL",
                  "AGENTE_API_VERSION", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY",
                  "AZURE_OPENAI_DEPLOYMENT", "AZURE_OPENAI_API_VERSION", "OPENAI_API_KEY"):
    os.environ.pop(_clave_ia, None)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


_APP = ("import sys\n"
        "sys.path.insert(0, {tests!r})\n"
        "import streamlit as st\n"
        "if \"workbook\" not in st.session_state:\n"
        "    from consola_test import _unidos\n"
        "    st.session_state.workbook = _unidos()[0]\n"
        "    st.session_state.app_started = True\n"
        "    st.session_state.analysis_mode = \"completo\"\n"
        "exec(open({app!r}, encoding=\"utf-8\").read())\n")


def test_chat_navega_y_conserva_conversacion():
    from streamlit.testing.v1 import AppTest
    from ui.layouts.tabs import (VISTA_A_FONDO, VISTA_ATACAR, VISTA_CUADRO, VISTA_PROYECCION,
                                 VISTA_RESUMEN_DIA, VISTA_SEGUIMIENTO, VISTA_SIMULADOR)

    codigo = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    at = AppTest.from_string(codigo, default_timeout=240).run()
    check("el panel abre sin errores", not at.exception)
    at.button(key="top_asistente").click().run()
    check("abre el asistente", at.session_state["nav_vista"] == "🤖 Asistente IA" and not at.exception)
    sugerencias = [b for b in at.button if str(b.key).startswith("ag_sug_")]
    check("hay preguntas sugeridas", bool(sugerencias))
    sugerencias[0].click().run()
    check("la respuesta del asistente queda en la conversación",
          any(m.get("role") == "assistant" and m.get("content") for m in at.session_state["agente_chat"])
          and not at.exception)
    check("la primera sugerencia dibuja un SVG dentro de la respuesta",
          any("<svg" in str(m.value).casefold() for m in at.markdown) and
          any(g.get("tipo") for t in at.session_state["agente_chat"] if t.get("role") == "assistant"
              for g in t.get("graficos", [])))
    botones = [b for b in at.button if str(b.key).startswith("ag_ver_")]
    check("la respuesta ofrece al menos una vista", bool(botones))
    destinos = {"tablero": VISTA_RESUMEN_DIA, "equipo": VISTA_CUADRO, "a_fondo": VISTA_A_FONDO,
                "atacar": VISTA_ATACAR, "seguimiento": VISTA_SEGUIMIENTO,
                "proyeccion": VISTA_PROYECCION, "simulador": VISTA_SIMULADOR}
    boton = botones[0]
    esperado = next(vista for clave, vista in destinos.items() if str(boton.key).endswith("_" + clave))
    boton.click().run()
    check("el botón abre la vista de su consulta", at.session_state["nav_vista"] == esperado and not at.exception)
    at.button(key="top_asistente").click().run()
    check("al volver sigue la conversación", at.session_state["nav_vista"] == "🤖 Asistente IA"
          and len(at.session_state["agente_chat"]) >= 2 and not at.exception)
    at.chat_input(key="ag_input").set_value("¿y por qué?").run()
    ultimo = at.session_state["agente_chat"][-1]
    check("una pregunta escrita se responde en la misma conversación (con su historial)",
          ultimo["role"] == "assistant" and ultimo["content"] and len(at.session_state["agente_chat"]) >= 4
          and not at.exception)
    check("la configuración de la IA ya no está en la barra lateral",
          not any(str(t.key) == "sidebar_assistant_key" for t in at.text_input))
    check("sin IA configurada, el asistente dice que está en modo privado",
          any("modo privado" in str(m.value) for m in at.markdown))


if __name__ == "__main__":
    test_chat_navega_y_conserva_conversacion()
