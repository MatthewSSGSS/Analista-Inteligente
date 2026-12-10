"""Pruebas del agente del panel en modo local y con una API simulada."""
import sys
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _contexto():
    from agente_herramientas_test import _contexto as construir
    return construir()


def test_planear():
    from core.agente import planear
    ctx = _contexto()
    check("cómo vamos elige el tablero", planear("¿Cómo vamos?", ctx)[0][0] == "como_vamos")
    por_que = planear("¿Por qué cayó Centro?", ctx)
    check("por qué reconoce Región Centro", por_que[0][0] == "por_que"
          and por_que[0][1]["segmento"] == ("Región", "Centro"))
    simular = planear("¿Qué pasa si Carlos Paz sube 20 %?", ctx)
    check("simular reconoce persona y fracción", simular[0][0] == "simular"
          and simular[0][1]["segmento"][1] == "Carlos Paz"
          and simular[0][1]["ajuste_fraccion"] == 0.2)
    peor = planear("¿Quién va peor?", ctx)
    check("quién va peor pide orden descendente", peor[0][0] == "quien_va" and peor[0][1]["orden"] == "peor")
    comparar = planear("Compara Norte vs Sur", ctx)
    check("compara dos valores", comparar[0][0] == "comparar"
          and comparar[0][1]["segmentos"] == ("Región", ["Norte", "Sur"]))
    total = planear("¿Cuánto vendió Ana Gómez en octubre de 2026?", ctx)
    check("total detecta segmento y mes", total[0][0] == "total"
          and total[0][1]["segmentos"][0][1] == "Ana Gómez"
          and str(total[0][1]["meses"][0]) == "2026-10")
    cierre = planear("¿Cómo cerramos el mes?", ctx)
    check("cierre agrega proyección y tablero", [x[0] for x in cierre] == ["proyeccion", "como_vamos"])
    historial = [{"role": "user", "content": "¿Cómo va Marta León?"},
                 {"role": "assistant", "content": "Va al día."}]
    seguimiento = planear("¿y por qué?", ctx, historial)
    check("seguimiento conserva el segmento", seguimiento[0][0] == "por_que"
          and seguimiento[0][1]["segmento"][1] == "Marta León")
    check("pregunta por clientes elige la herramienta nueva",
          planear("¿Qué clientes dejaron de comprar?", ctx)[0][0] == "clientes")
    check("pregunta interanual elige la herramienta nueva",
          planear("¿Cómo vamos frente al año pasado?", ctx)[0][0] == "vs_anio_pasado")
    check("pregunta de composición elige mezcla",
          planear("¿Qué producto se vende más?", ctx)[0][0] == "mezcla")
    check("vs con año explícito reconoce cualquier año",
          planear("¿Cómo vamos vs 2025?", ctx)[0][0] == "vs_anio_pasado")


def test_seguimiento_y_frases_sueltas():
    """Lo que salió al probarlo con preguntas de verdad (2026-12-10)."""
    from core.agente import planear, responder_sin_ia
    from core.diagnostics import dimensiones_candidatas
    ctx = _contexto()
    historial = [{"role": "user", "content": "¿Cómo va Marta León?"},
                 {"role": "assistant", "content": "Va al día."}]
    octubre = planear("¿Cuánto vendimos en octubre?", ctx, historial)
    check("una pregunta con su propio mes NO hereda a la persona anterior",
          octubre[0][0] == "total" and octubre[0][1]["segmentos"] == [])
    norte = planear("dame las ventas de Norte", ctx)
    check("«dame las ventas de Norte» suma Norte", norte[0][0] == "total"
          and norte[0][1]["segmentos"] == [("Región", "Norte")])
    texto = responder_sin_ia("dame las ventas de Norte", ctx).texto
    check("el total dice de qué periodo es", "Norte:" in texto and " de agosto de 2026 a " in texto)
    solo = planear("Carlos Paz", ctx)
    check("solo un nombre abre su ficha", solo[0][0] == "ficha" and solo[0][1]["segmento"][1] == "Carlos Paz")
    r = responder_sin_ia("¿Cómo vamos?", ctx)
    primera = r.texto.split("\n\n")[0]
    check("la conclusión no se repite como viñeta", r.texto.count(primera) == 1)
    quien = responder_sin_ia("¿Quién va peor?", ctx)
    check("la respuesta local conserva la gráfica de barras", any(g["tipo"] == "barras" for g in quien.graficos))
    check("el archivo de origen no es una causa del cambio",
          "Archivo de origen" not in dimensiones_candidatas(ctx.df, ctx.schema, ctx.metrica))
    check("«por qué» no explica con nombres de archivo", ".xlsx" not in responder_sin_ia("¿Por qué cayó Centro?", ctx).texto)


def test_responder_sin_ia():
    from core.agente import responder_sin_ia
    respuesta = responder_sin_ia("¿Cómo vamos?", _contexto())
    check("modo básico compone texto plano y listas de vistas/consultas",
          respuesta.modo == "sin_ia" and "<" not in respuesta.texto and respuesta.vistas and respuesta.consultas)


def test_ia_y_fallback():
    from core.agente import Cerebro, responder

    class Falso:
        def __init__(self):
            self.llamadas = 0
            self.mensajes = []
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, **kwargs):
            self.llamadas += 1
            self.mensajes.extend(kwargs["messages"])
            if self.llamadas == 1:
                llamada = SimpleNamespace(id="llamada-1", function=SimpleNamespace(
                    name="quien_va", arguments='{"orden":"peor"}'))
                mensaje = SimpleNamespace(content=None, tool_calls=[llamada])
            else:
                mensaje = SimpleNamespace(content="El equipo muestra oportunidades de mejora.", tool_calls=None)
            return SimpleNamespace(choices=[SimpleNamespace(message=mensaje)])

    cliente = Falso()
    respuesta = responder("¿Quién va peor?", _contexto(), cerebro=Cerebro("compatible", "modelo"),
                          cliente=cliente)
    check("IA ejecuta herramienta y devuelve la vista", cliente.llamadas == 2 and respuesta.modo == "ia"
          and "equipo" in respuesta.vistas)
    check("IA recibe resúmenes sin las filas del DataFrame",
          all("2026-11-18" not in str(m.get("content", "")) for m in cliente.mensajes
              if isinstance(m, dict)))
    check("ningún mensaje de IA recibe datos gráficos ni SVG",
          all("grafico" not in str(m).casefold() and "<svg" not in str(m).casefold()
              for m in cliente.mensajes))

    class ConEtiquetas(Falso):
        def create(self, **kwargs):
            self.llamadas += 1
            mensaje = SimpleNamespace(content="<b>Norte</b> va > meta: 105 %.", tool_calls=None)
            return SimpleNamespace(choices=[SimpleNamespace(message=mensaje)])

    limpia = responder("¿Cómo va Norte?", _contexto(), cerebro=Cerebro("compatible", "modelo"),
                       cliente=ConEtiquetas())
    check("la IA no mete HTML, pero un «>» suelto no tumba la respuesta",
          limpia.modo == "ia" and limpia.texto == "Norte va > meta: 105 %.")
    check("los turnos con herramientas viajan como diccionarios",
          all(isinstance(m, dict) for m in cliente.mensajes))

    class Falla:
        chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **_kwargs: (_ for _ in ()).throw(
            RuntimeError("falló la conexión"))))

    fallback = responder("¿Cómo vamos?", _contexto(), cerebro=Cerebro("compatible", "modelo"), cliente=Falla())
    check("un error de IA vuelve al modo básico con aviso",
          fallback.modo == "sin_ia" and bool(fallback.aviso))


def test_sugerencias():
    from core.agente import planear, responder, sugerencias

    ctx = _contexto()
    preguntas = sugerencias(ctx)
    check("sugiere entre cuatro y ocho preguntas únicas", 4 <= len(preguntas) <= 8
          and len(preguntas) == len(set(preguntas)))
    check("ninguna sugerencia propone un cruce inexistente",
          all("(sin cruce)" not in pregunta.casefold() for pregunta in preguntas))
    for pregunta in preguntas:
        check(f"«{pregunta}» tiene herramienta", bool(planear(pregunta, ctx)))
        respuesta = responder(pregunta, ctx)
        check(f"«{pregunta}» responde en modo local con consultas", respuesta.modo == "sin_ia"
              and bool(respuesta.consultas))
    from clientes_datos import ventas
    from core.agente_herramientas import Contexto
    from core.dashboard_engine import build_dashboard
    from core.profile import profile_sheet
    df, _ = ventas()
    perfil = profile_sheet(df)
    schema, procesado = perfil["profile"]["schema"], perfil["processed"]
    con_clientes = Contexto(procesado, schema, build_dashboard(procesado, perfil["profile"]))
    nuevas = sugerencias(con_clientes, n=10)
    check("sugiere recuperar clientes cuando hay columna de cliente",
          "¿Qué clientes dejaron de comprar?" in nuevas)
    check("sugiere comparar el año cuando hay historia del año pasado",
          "¿Cómo vamos frente al año pasado?" in nuevas)


def test_preguntas_nuevas_con_datos_reales():
    """Lo que salió al probar las preguntas nuevas (2026-12-10)."""
    from core.agente import planear, responder_sin_ia
    from core.agente_herramientas import Contexto
    from core.profile import profile_sheet
    from clientes_datos import ventas
    ctx = _contexto()
    r = responder_sin_ia("¿Cómo vamos frente al año pasado?", ctx)
    check("si lo preguntado no se puede, su motivo va primero",
          r.texto.startswith("No hay datos del año pasado"))
    df, _ = ventas()
    p = profile_sheet(df)
    c2 = Contexto(p["processed"], p["profile"]["schema"], {"primary_metric": "Valor"})
    plan = [x[0] for x in planear("¿A quién llamar del Asesor 7?", c2)]
    check("«¿a quién llamar…?» es de clientes, no un ranking", plan[0] == "clientes" and "quien_va" not in plan)
    texto = responder_sin_ia("¿Qué clientes dejaron de comprar?", c2).texto
    check("cada cliente por llamar dice qué decirle (también los perdidos)",
          not any(linea.rstrip().endswith("·") for linea in texto.splitlines()))


def test_configuracion():
    from core.agente import cerebro_desde_config
    azure = cerebro_desde_config({"AZURE_OPENAI_ENDPOINT": "https://ejemplo.invalid",
                                  "AZURE_OPENAI_API_KEY": "secreto", "AZURE_OPENAI_DEPLOYMENT": "panel"})
    check("configuración vacía no activa IA", cerebro_desde_config({}) is None)
    check("atajo Azure conserva proveedor y versión predeterminada",
          azure.proveedor == "azure" and azure.api_version == "2024-10-21")


def main():
    test_planear()
    test_seguimiento_y_frases_sueltas()
    test_responder_sin_ia()
    test_ia_y_fallback()
    test_sugerencias()
    test_preguntas_nuevas_con_datos_reales()
    test_configuracion()
    print("\nAgente del panel: pruebas completadas.")


if __name__ == "__main__":
    main()
