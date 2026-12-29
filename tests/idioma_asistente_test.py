"""El Asistente entiende los dos idiomas y responde en el idioma elegido."""
import sys
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from agente_herramientas_test import _contexto
from asistente_ui_test import _APP, RAIZ
from core.agente import Cerebro, _ejecutar_plan, planear, responder
from core.agente_entidades import entender
from core.idioma import en_idioma, fijar_idioma
from idioma_lecturas_test import _cifras, _datos, _espanol
from idioma_test import _textos

CASOS = [
    ("como_vamos", "¿Cómo vamos?", "How are we doing?"),
    ("quien_va", "¿Quién va peor?", "Who is behind?"),
    ("por_que", "¿Por qué cayó Centro?", "Why did Centro drop?"),
    ("hallazgos", "¿Algo que deba saber?", "Anything important?"),
    ("que_hacer", "¿Qué hago?", "What should I do?"),
    ("proyeccion", "¿Cómo cerramos el mes?", "How will we close?"),
    ("simular", "¿Qué pasa si Carlos Paz sube 10 %?", "What if Carlos Paz sells 10% more?"),
    ("ficha", "¿Cómo va Carlos Paz?", "How is Carlos Paz doing?"),
    ("tendencia", "Tendencia de Carlos Paz", "Trend for Carlos Paz"),
    ("comparar", "Compara Norte vs Sur", "Compare Norte vs Sur"),
    ("total", "¿Cuánto vendimos en octubre de 2026?", "How much did we sell in October 2026?"),
    ("datos_usados", "¿Qué datos uso?", "What data am I using?"),
    ("clientes", "¿Qué clientes dejaron de comprar?", "Which customers stopped buying?"),
    ("vs_anio_pasado", "¿Cómo vamos frente al año pasado?", "How are we doing vs last year?"),
    ("mezcla", "¿Qué producto se vende más?", "Which products are best selling?"),
    ("metas_sugeridas", "¿Qué meta le pongo a Carlos Paz?", "What goal should Carlos Paz get?"),
    ("mensaje", "Mensaje para Carlos Paz", "Message for Carlos Paz"),
    ("compromisos", "¿Qué compromisos tenemos?", "What commitments do we have?"),
    ("brechas", "¿Qué le falta vender a Carlos Paz?", "What should they sell more of for Carlos Paz?"),
    ("comparar_periodos", "Compara los últimos 30 días", "Compare the last 30 days"),
]


def probar_herramientas():
    previos = {}
    for idioma in ("es", "en"):
        with en_idioma(idioma):
            ctx = _contexto()
            datos = _datos(ctx.df) + (_datos(ctx.metas) if ctx.metas is not None else [])
            for nombre, es, en in CASOS:
                a, b = planear(es, ctx)[0], planear(en, ctx)[0]
                assert a == b and a[0] == nombre, (nombre, a, b)
                r = _ejecutar_plan(ctx, [a])[0]
                assert not r.get("detalle"), (nombre, r)
                huella = (r["ok"], r["vista"], _cifras([r["cifras"], r.get("grafico")]))
                if idioma == "es":
                    previos[nombre] = huella
                else:
                    assert huella == previos[nombre], (nombre, huella, previos[nombre])
                    pendientes = _espanol([r["titulo"], *r["lineas"]], datos)
                    assert not pendientes, (nombre, pendientes)
                print("OK", idioma, nombre)
    historial = [{"role": "user", "content": "How is Carlos Paz doing?"}]
    assert planear("And why?", ctx, historial)[0] == planear("¿Y por qué?", ctx, historial)[0]
    assert planear("What if Carlos Paz sells less by 10%?", ctx)[0][1]["ajuste_fraccion"] == -.1
    assert planear("What if Carlos Paz sells 10% less?", ctx)[0][1]["ajuste_fraccion"] == -.1
    for pregunta in ("May I compare?", "How did Carlos Paz march ahead?", "Did errors mar the results?"):
        assert not entender(pregunta, ctx.df, ctx.schema).meses
    for pregunta, fecha in (("in March", "2026-03"), ("Jan 2026", "2026-01"), ("last month", "2026-10")):
        e = entender(pregunta, ctx.df, ctx.schema)
        assert list(map(str, e.meses)) == [fecha], (pregunta, e)


def probar_ia_simulada():
    mensajes = []
    def crear(**argumentos):
        mensajes.extend(argumentos["messages"])
        mensaje = SimpleNamespace(content="The board is on track.", tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=mensaje)])

    cliente = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=crear)))
    with en_idioma("en"):
        ctx = _contexto()
        r = responder("How are we doing?", ctx, cerebro=Cerebro("compatible", "prueba"), cliente=cliente)
    assert r.modo == "ia" and "Respond in English" in mensajes[0]["content"]
    assert str(ctx.df.iloc[0].to_dict()) not in mensajes[0]["content"]


def probar_app():
    from core.version import commit_actual

    sys._analista_commit = commit_actual() or ""
    fuente = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    app = AppTest.from_string(fuente, default_timeout=240).run()
    assert not app.exception
    app.button(key="top_asistente").click().run()
    app.button(key="ag_sug_0").click().run()
    assert app.session_state["agente_chat"][-1]["role"] == "assistant"
    fijar_idioma("es")
    app.radio(key="idioma_ajustes").set_value("en").run()
    fijar_idioma("en")
    assert not app.exception and app.session_state["agente_context_key"][-1] == "en", (
        app.exception, app.session_state["idioma"], app.session_state["nav_vista"],
    )
    assert not app.session_state["agente_chat"]
    app.chat_input(key="ag_input").set_value("How are we doing?").run()
    assert not app.exception
    assert any(b.label.startswith("View on the board:") for b in app.button
               if str(b.key).startswith("ag_ver_"))
    contexto = app.session_state["agente_ctx"]
    datos = _datos(contexto.df_crudo) + (_datos(contexto.metas) if contexto.metas is not None else [])
    pendientes = _espanol(_textos(app), datos)
    assert not pendientes, pendientes
    print("OK chat y AppTest en inglés")


if __name__ == "__main__":
    probar_herramientas()
    probar_ia_simulada()
    probar_app()
