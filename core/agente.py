"""Orquesta las preguntas del gerente con reglas locales o un modelo compatible."""
from __future__ import annotations

from dataclasses import dataclass
import json
import re

import pandas as pd

from .agente_entidades import entender, normalizar
from . import agente_herramientas as herramientas


@dataclass
class Respuesta:
    """Respuesta lista para mostrar en el panel."""

    texto: str
    vistas: list[str]
    consultas: list[str]
    modo: str
    aviso: str | None = None


@dataclass
class Cerebro:
    """Configuración de un servicio compatible con la API de OpenAI."""

    proveedor: str
    modelo: str
    api_key: str | None = None
    base_url: str | None = None
    api_version: str | None = None


_INTENCIONES = {
    "simular": ("que pasa si", "que tal si", "y si", "simula", "escenario"),
    "comparar": ("compara", " vs ", "versus", "frente a", "contra", " o "),
    "por_que": ("por que", "porque", "causa", "razon", "explica", "que paso"),
    "que_hacer": ("que hago", "que hacemos", "que hacer", "recomienda", "accion", "prioridad",
                  "plan", "atacar", "mejorar"),
    "proyeccion": ("proyeccion", "cierre", "cerramos", "cerrar", "vamos a llegar", "llegamos",
                   "alcanza", "pronostico", "proximo mes"),
    "tendencia": ("tendencia", "evolucion", "mes a mes", "historico", "ultimos meses", "como ha ido",
                  "crecimiento"),
    "hallazgos": ("raro", "anomal", "fuera de lo normal", "hallazgo", "alerta", "algo que deba saber",
                  "importante"),
    "ficha": ("como va", "como esta", "que tal", "como le va"),
    "quien_va": ("quien", "quienes", "mejor", "peor", "ranking", "top", "atrasado", "rezagado",
                 "lider", "al dia"),
    "total": ("cuanto", "total", "suma", "vendio", "vendimos", "ventas", "venta", "vendido"),
    "datos_usados": ("columnas", "que datos", "filtros", "excluido", "que registros"),
    "como_vamos": ("como vamos", "como va el mes", "resumen", "estado", "situacion", "como estamos"),
}


def _contiene(texto, frase):
    if frase.startswith(" ") or frase.endswith(" "):
        return frase in f" {texto} "
    return re.search(r"\b" + re.escape(frase) + r"\b", texto) is not None


def _valor_ultimo_usuario(historial, ctx):
    for mensaje in reversed(historial or []):
        if mensaje.get("role") != "user":
            continue
        entidades = entender(mensaje.get("content", ""), ctx.df, ctx.schema)
        if entidades.valores:
            return entidades.valores[0]
    return None


def planear(pregunta: str, ctx, historial: list | None = None) -> list[tuple[str, dict]]:
    """Selecciona hasta tres herramientas y resuelve entidades con reglas locales."""
    texto = normalizar(pregunta)
    entidades = entender(pregunta, ctx.df, ctx.schema)
    valores = list(entidades.valores)
    # Seguimiento («¿y por qué?»): solo si la pregunta no nombra a nadie, ni un mes, ni una dimensión
    # y es corta o arranca con «y». «¿Cuánto vendimos en octubre?» NO hereda a la persona anterior.
    es_seguimiento = (not entidades.meses and not entidades.dimensiones
                      and (texto.startswith("y ") or len(texto.split()) <= 3))
    if not valores and es_seguimiento:
        anterior = _valor_ultimo_usuario(historial, ctx)
        if anterior:
            valores = [anterior]
    segmento = valores[0] if valores else None
    intenciones = {nombre: any(_contiene(texto, frase) for frase in frases)
                   for nombre, frases in _INTENCIONES.items()}
    if entidades.porcentaje is not None and any(
            palabra in texto.split() for palabra in ("sube", "subir", "baja", "bajar", "vende")
    ):
        intenciones["simular"] = True
    plan = []

    def agregar(nombre, args=None):
        if len(plan) < 3 and not any(item[0] == nombre for item in plan):
            plan.append((nombre, args or {}))

    if intenciones["simular"]:
        mediana = "mediana" in texto or "rezagados" in texto
        agregar("simular", {"segmento": segmento, "ajuste_fraccion": entidades.porcentaje,
                            "a_la_mediana": mediana})
    if intenciones["comparar"] and len(valores) >= 2 and len({c for c, _ in valores}) == 1:
        agregar("comparar", {"segmentos": (valores[0][0], [v for _, v in valores])})
    if intenciones["por_que"]:
        agregar("por_que", {"segmento": segmento})
        if len(plan) < 3:
            agregar("hallazgos", {"segmento": segmento})
    if intenciones["que_hacer"]:
        agregar("que_hacer")
    if intenciones["proyeccion"]:
        agregar("proyeccion")
        if len(plan) < 3:
            agregar("como_vamos")
    if intenciones["tendencia"]:
        agregar("tendencia", {"segmento": segmento})
    if intenciones["hallazgos"]:
        agregar("hallazgos", {"segmento": segmento})
    if intenciones["ficha"] or (segmento and texto.strip() == normalizar(segmento[1])):
        if segmento:
            agregar("ficha", {"segmento": segmento})
    if intenciones["quien_va"]:
        orden = "mejor" if any(_contiene(texto, palabra) for palabra in ("mejor", "lider", "top")) \
            and not any(_contiene(texto, palabra) for palabra in ("peor", "atrasado", "rezagado")) else "peor"
        dimension = entidades.dimensiones[0] if entidades.dimensiones else None
        agregar("quien_va", {"dimension": dimension, "orden": orden, "n": 5})
    if intenciones["total"] and (valores or entidades.meses):
        agregar("total", {"segmentos": valores, "meses": entidades.meses})
    if intenciones["datos_usados"]:
        agregar("datos_usados")
    if intenciones["como_vamos"]:
        agregar("como_vamos")
    if not plan and segmento:
        agregar("ficha", {"segmento": segmento})
    if not plan:
        agregar("como_vamos")
        agregar("quien_va", {"dimension": entidades.dimensiones[0] if entidades.dimensiones else None,
                             "orden": "peor", "n": 5})
    return plan[:3]


def _ejecutar_plan(ctx, plan):
    resultados = []
    for nombre, args in plan:
        if nombre == "simular":
            r = herramientas.simular(ctx, args.get("segmento"), args.get("ajuste_fraccion"),
                                     args.get("a_la_mediana", False))
        elif nombre == "comparar":
            r = herramientas.comparar(ctx, args["segmentos"])
        elif nombre in ("por_que", "hallazgos", "tendencia"):
            r = getattr(herramientas, nombre)(ctx, args.get("segmento"))
        elif nombre == "ficha":
            r = herramientas.ficha(ctx, args["segmento"])
        elif nombre == "quien_va":
            r = herramientas.quien_va(ctx, args.get("dimension"), args.get("orden", "peor"), args.get("n", 5))
        elif nombre == "total":
            r = herramientas.total(ctx, args.get("segmentos", []), args.get("meses", []))
        else:
            r = getattr(herramientas, nombre)(ctx)
        resultados.append(r)
    return resultados


def _respuesta_herramientas(resultados, modo, aviso=None):
    vistas, consultas = [], []
    primera = next((r["lineas"][0] for r in resultados if r.get("ok") and r.get("lineas")),
                   "No pude obtener una conclusión con los datos disponibles.")
    bloques = [primera]
    for r in resultados:
        if r.get("vista") and r["vista"] not in vistas:
            vistas.append(r["vista"])
        if r.get("titulo") and r["titulo"] not in consultas:
            consultas.append(r["titulo"])
        lineas = [x for x in (r.get("lineas") or []) if x != primera]  # la conclusión no se repite
        bloques.append("**" + str(r.get("titulo", "Consulta")) + "**")
        bloques.extend("- " + str(linea) for linea in lineas[:8])
    return Respuesta("\n\n".join(bloques), vistas, consultas, modo, aviso)


def responder_sin_ia(pregunta: str, ctx, historial: list | None = None) -> Respuesta:
    """Responde usando únicamente las reglas y motores locales del panel."""
    return _respuesta_herramientas(_ejecutar_plan(ctx, planear(pregunta, ctx, historial)), "sin_ia")


def _contexto_resumido(ctx):
    df, schema = ctx.df, ctx.schema
    metricas = schema.get("metrics", []) or []
    metrica = ctx.metrica
    periodo = "sin fechas utilizables"
    fecha = ctx.fecha
    if fecha and fecha in df.columns:
        fechas = pd.to_datetime(df[fecha], errors="coerce").dropna()
        if not fechas.empty:
            periodo = f"{fechas.min().to_period('M')} a {fechas.max().to_period('M')}"
    return (f"Cifra principal: {metrica or (metricas[0] if metricas else 'registros')}. "
            f"Periodo: {periodo}. Registros: {len(df)}. Dimensiones disponibles: "
            f"{', '.join(str(c) for c in df.columns)}.")


def _herramientas_api():
    return [{"type": "function", "function": {"name": item["nombre"],
             "description": item["descripcion"], "parameters": item["parametros"]}}
            for item in herramientas.HERRAMIENTAS]


def responder_con_ia(pregunta, ctx, historial, cerebro, cliente=None) -> Respuesta:
    """Delega la selección de herramientas; el modelo nunca recibe filas ni calcula cifras."""
    if cliente is None:
        from openai import AzureOpenAI, OpenAI
        if cerebro.proveedor == "azure":
            cliente = AzureOpenAI(azure_endpoint=cerebro.base_url, api_key=cerebro.api_key,
                                  api_version=cerebro.api_version)
        else:
            cliente = OpenAI(api_key=cerebro.api_key or ("ollama" if cerebro.proveedor == "ollama" else None),
                             base_url=cerebro.base_url or (
                                 "http://localhost:11434/v1" if cerebro.proveedor == "ollama" else None))
    sistema = ("Eres el analista del panel de una empresa. Para cualquier cifra usa SIEMPRE una herramienta y "
               "nunca inventes números. Mide a cada uno contra su meta o su propia historia, nunca por tamaño; "
               "no compares un mes a medias contra uno completo; posiciones y promedios sobre el grupo completo. "
               "Responde corto, para un gerente, con la conclusión primero, las cifras que la sostienen y qué hacer; "
               "si los datos no alcanzan, dilo. No calcules cifras: usa las herramientas. Resumen del contexto: "
               + _contexto_resumido(ctx))
    mensajes = [{"role": "system", "content": sistema}]
    for item in (historial or [])[-12:]:
        if item.get("role") in ("user", "assistant"):
            mensajes.append({"role": item["role"], "content": str(item.get("content", ""))})
    mensajes.append({"role": "user", "content": pregunta})
    vistas, consultas = [], []
    for _ in range(6):
        respuesta = cliente.chat.completions.create(model=cerebro.modelo, messages=mensajes,
                                                    tools=_herramientas_api(), tool_choice="auto", temperature=0.2)
        mensaje = respuesta.choices[0].message
        llamadas = getattr(mensaje, "tool_calls", None)
        if not llamadas:
            texto = str(getattr(mensaje, "content", "") or "").strip()
            if not texto:
                raise ValueError("respuesta vacía")
            # Nunca HTML en el panel: se quitan las etiquetas (un «>» suelto, como «ventas > meta», queda).
            texto = re.sub(r"</?[A-Za-z][^<>]*>", "", texto).strip()
            if not texto:
                raise ValueError("respuesta vacía")
            return Respuesta(texto, vistas, consultas, "ia")
        # El turno del asistente con sus pedidos de herramientas, como diccionario (lo acepta cualquier
        # servicio compatible, no solo el SDK que lo devolvió).
        mensajes.append({"role": "assistant", "content": getattr(mensaje, "content", None) or "",
                         "tool_calls": [{"id": ll.id, "type": "function",
                                         "function": {"name": ll.function.name,
                                                      "arguments": ll.function.arguments or "{}"}}
                                        for ll in llamadas]})
        for llamada in llamadas:
            nombre = llamada.function.name
            args = json.loads(llamada.function.arguments or "{}")
            resultado = herramientas.ejecutar(ctx, nombre, args)
            if resultado.get("vista") and resultado["vista"] not in vistas:
                vistas.append(resultado["vista"])
            if resultado.get("titulo") and resultado["titulo"] not in consultas:
                consultas.append(resultado["titulo"])
            seguro = {"titulo": resultado.get("titulo", "Consulta"), "ok": resultado.get("ok", False),
                      "lineas": (resultado.get("lineas") or [])[:12], "cifras": resultado.get("cifras") or []}
            mensajes.append({"role": "tool", "tool_call_id": llamada.id,
                             "content": json.dumps(seguro, ensure_ascii=False, default=str)})
    raise ValueError("se agotaron las vueltas de herramientas")


def responder(pregunta: str, ctx, historial: list | None = None, cerebro=None, cliente=None) -> Respuesta:
    """Usa IA cuando está configurada y vuelve al modo local ante cualquier fallo."""
    if cerebro is None and cliente is None:
        return responder_sin_ia(pregunta, ctx, historial)
    if cerebro is None:
        cerebro = Cerebro("compatible", "")
    try:
        return responder_con_ia(pregunta, ctx, historial, cerebro, cliente)
    except Exception as exc:
        base = responder_sin_ia(pregunta, ctx, historial)
        razon = type(exc).__name__
        base.aviso = f"La IA no respondió ({razon}); te respondo con el modo básico."
        return base


def cerebro_desde_config(config: dict) -> Cerebro | None:
    """Lee configuración explícita o los atajos habituales de Azure/OpenAI."""
    config = config or {}
    proveedor = str(config.get("AGENTE_PROVEEDOR", "") or "").strip().lower()
    modelo = config.get("AGENTE_MODELO")
    api_key = config.get("AGENTE_API_KEY")
    base_url = config.get("AGENTE_BASE_URL")
    api_version = config.get("AGENTE_API_VERSION")
    if not proveedor:
        if (config.get("AZURE_OPENAI_ENDPOINT") and config.get("AZURE_OPENAI_API_KEY")
                and config.get("AZURE_OPENAI_DEPLOYMENT")):
            return Cerebro("azure", str(config["AZURE_OPENAI_DEPLOYMENT"]),
                           str(config["AZURE_OPENAI_API_KEY"]), str(config["AZURE_OPENAI_ENDPOINT"]),
                           str(config.get("AZURE_OPENAI_API_VERSION") or "2024-10-21"))
        if config.get("OPENAI_API_KEY"):
            return Cerebro("openai", str(modelo or "gpt-4o-mini"), str(config["OPENAI_API_KEY"]),
                           str(base_url) if base_url else None, str(api_version) if api_version else None)
        return None
    if proveedor not in ("azure", "openai", "ollama", "compatible"):
        return None
    if proveedor == "azure":
        api_key = api_key or config.get("AZURE_OPENAI_API_KEY")
        base_url = base_url or config.get("AZURE_OPENAI_ENDPOINT")
        modelo = modelo or config.get("AZURE_OPENAI_DEPLOYMENT")
        api_version = api_version or config.get("AZURE_OPENAI_API_VERSION") or "2024-10-21"
    elif proveedor == "openai":
        api_key = api_key or config.get("OPENAI_API_KEY")
        modelo = modelo or "gpt-4o-mini"
    elif proveedor == "ollama":
        api_key = api_key or "ollama"
        base_url = base_url or "http://localhost:11434/v1"
    if not modelo:
        return None
    return Cerebro(proveedor, str(modelo), str(api_key) if api_key else None,
                   str(base_url) if base_url else None, str(api_version) if api_version else None)


def sugerencias(ctx, n=6) -> list[str]:
    """Propone preguntas que este archivo puede responder con sus herramientas."""
    preguntas = []
    fecha = ctx.fecha
    if fecha and fecha in ctx.df.columns:
        preguntas.extend(("¿Cómo vamos?", "¿Quién va peor?", "¿Qué hago esta semana?"))
        resumen = ctx.resumen
        if resumen and (resumen.get("corte") or {}).get("parcial"):
            preguntas.append("¿Cómo cerramos el mes?")
        peor = herramientas.quien_va(ctx, None, "peor", 1)
        if peor.get("ok"):
            for linea in peor.get("lineas", []):
                coincidencia = re.search(r"\*\*([^*]+)\*\*", linea)
                if coincidencia:
                    nombre = coincidencia.group(1).strip()
                    if nombre and "(sin cruce)" not in nombre.casefold():
                        preguntas.extend((f"¿Cómo va {nombre}?", f"¿Qué pasa si {nombre} sube 10 %?"))
                        break
    else:
        preguntas.extend(("¿Quién va mejor?", "¿Qué es lo más importante?", "¿Qué datos estoy usando?"))

    salida = []
    limite = max(0, int(n))
    if limite == 0:
        return salida
    for pregunta in preguntas:
        if pregunta in salida or not planear(pregunta, ctx):
            continue
        salida.append(pregunta)
        if len(salida) >= limite:
            break
    return salida
