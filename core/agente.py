"""Orquesta las preguntas del gerente con reglas locales o un modelo compatible."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re

import pandas as pd

from .agente_entidades import entender, normalizar
from .idioma import idioma, t
from . import agente_herramientas as herramientas


@dataclass
class Respuesta:
    """Respuesta lista para mostrar en el panel."""

    texto: str
    vistas: list[str]
    consultas: list[str]
    modo: str
    aviso: str | None = None
    graficos: list[dict] = field(default_factory=list)


@dataclass
class Cerebro:
    """Configuración de un servicio compatible con la API de OpenAI."""

    proveedor: str
    modelo: str
    api_key: str | None = None
    base_url: str | None = None
    api_version: str | None = None


_INTENCIONES_ES = {
    "metas_sugeridas": ("meta del proximo mes", "que meta le pongo", "cuanto le pido",
                        "repartir la meta", "metas sugeridas"),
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
    "clientes": ("cliente", "clientes", "dormido", "dejaron de comprar", "dejo de comprar", "recuperar",
                 "perdidos", "a quien llamar", "nuevos clientes", "cartera", "se quedan", "vuelven",
                 "retencion", "segunda compra", "recompra"),
    "mensaje": ("que le digo", "que le escribo", "mensaje para", "mensaje del dia", "escribile",
                "escribele", "mandale"),
    "compromisos": ("compromiso", "compromisos", "lo que se acordo", "dio resultado", "cumplio lo que",
                    "seguimiento de acciones"),
    "vs_anio_pasado": ("ano pasado", "ano anterior", "mismo mes", "interanual"),
    "mezcla": ("mezcla", "que se vende", "que producto", "productos", "por producto", "categoria", "canal"),
    "brechas": ("que empujar", "brecha", "brechas", "mezcla de", "que le falta vender", "falta vender",
                "vende poco de", "surtido"),
    "como_vamos": ("como vamos", "como va el mes", "resumen", "estado", "situacion", "como estamos"),
    "comparar_periodos": ("esta semana", "semana pasada", "ultimos 7 dias", "ultimos 30 dias",
                          "este trimestre", "trimestre pasado", "ano a la fecha"),
}


_INTENCIONES_INGLES = {
    "metas_sugeridas": ("goals for next month", "next month's goals", "suggested goals", "what goal"),
    "simular": ("what if", "simulate", "scenario"),
    "comparar": ("compare", "against"),
    "por_que": ("why", "cause", "causes", "explain", "what happened"),
    "que_hacer": ("what should i do", "what should we do", "what to do", "recommend",
                  "priority", "priorities", "actions", "action plan"),
    "proyeccion": ("forecast", "projection", "how will we close", "how will the month close",
                   "will we reach", "will we hit the goal"),
    "tendencia": ("trend", "trends", "month over month", "last few months", "history", "growth"),
    "hallazgos": ("unusual", "outliers", "anomalies", "findings", "alerts", "anything important"),
    "ficha": ("how is", "how are"),
    "quien_va": ("who is behind", "who's behind", "who is ahead", "best", "worst",
                 "who is doing well", "who is doing poorly"),
    "total": ("how much", "total", "sold", "sales", "sum"),
    "datos_usados": ("columns", "what data", "filters", "excluded", "which records", "data used"),
    "clientes": ("customers", "customer", "stopped buying", "dormant", "win back",
                 "lost customers", "retention", "second purchase", "repeat purchase", "who should i call"),
    "mensaje": ("message for", "message to", "what should i tell", "what should i write", "today's message"),
    "compromisos": ("commitment", "commitments", "what did we agree", "follow up on actions"),
    "vs_anio_pasado": ("last year", "previous year", "year over year", "same month last year"),
    "mezcla": ("mix", "by product", "products", "category", "by channel", "best selling products"),
    "brechas": ("mix gap", "mix gaps", "what should they sell more of", "what product is missing"),
    "como_vamos": ("how are we doing", "how is the month going", "monthly summary", "how are things"),
    "comparar_periodos": ("this week", "last week", "last 7 days", "last 30 days", "this quarter",
                           "last quarter", "year to date"),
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
                      and (texto.startswith(("y ", "and ")) or len(texto.split()) <= 3))
    if not valores and es_seguimiento:
        anterior = _valor_ultimo_usuario(historial, ctx)
        if anterior:
            valores = [anterior]
    segmento = valores[0] if valores else None
    intenciones = {
        nombre: any(_contiene(texto, frase) for frase in (*frases, *_INTENCIONES_INGLES[nombre]))
        for nombre, frases in _INTENCIONES_ES.items()
    }
    pregunta_cruda = pregunta.casefold()
    _METAS_ES = ("meta del próximo mes", "qué meta le pongo", "cuánto le pido")
    intenciones["metas_sugeridas"] = intenciones["metas_sugeridas"] or any(
        frase in pregunta_cruda for frase in _METAS_ES)
    mas_vendidos = any(frase in texto for frase in ("productos se venden mas", "producto se vende mas",
                                                     "productos mas vendidos", "producto mas vendido"))
    if "que producto" in texto and not mas_vendidos:
        intenciones["brechas"] = True
    intenciones["mezcla"] = intenciones["mezcla"] and not intenciones["brechas"]
    if re.search(r"\bvs\s+20\d{2}\b", texto):
        intenciones["vs_anio_pasado"] = True
    if intenciones["clientes"]:  # «¿a quién llamar…?» es de clientes, no un ranking
        intenciones["quien_va"] = False
    if entidades.porcentaje is not None and any(
            palabra in texto.split() for palabra in (
                "sube", "subir", "baja", "bajar", "vende", "sell", "sells", "drop", "drops", "increase"
            )
    ):
        intenciones["simular"] = True
    plan = []

    def agregar(nombre, args=None):
        if len(plan) < 3 and not any(item[0] == nombre for item in plan):
            plan.append((nombre, args or {}))

    if intenciones["comparar_periodos"]:
        preset = "semana"
        if any(frase in texto for frase in ("ultimos 30 dias", "last 30 days")):
            preset = "30_dias"
        elif any(frase in texto for frase in ("ultimos 7 dias", "last 7 days")):
            preset = "7_dias"
        elif "trimestre" in texto or _contiene(texto, "quarter"):
            preset = "trimestre"
        elif "ano a la fecha" in texto or "year to date" in texto:
            preset = "anio"
        elif "mes" in texto:
            preset = "mes"  # idioma: no
        agregar("comparar_periodos", {"preset": preset})
    if intenciones["metas_sugeridas"]:
        agregar("metas_sugeridas", {"segmento": segmento})
    if intenciones["mensaje"]:
        agregar("mensaje", {"segmento": segmento})
    if intenciones["compromisos"]:
        agregar("compromisos")
    if intenciones["simular"]:
        mediana = any(_contiene(texto, v) for v in ("mediana", "rezagados", "median"))
        agregar("simular", {"segmento": segmento, "ajuste_fraccion": entidades.porcentaje,
                            "a_la_mediana": mediana})
    if intenciones["comparar"] and len(valores) >= 2 and len({c for c, _ in valores}) == 1:
        agregar("comparar", {"segmentos": (valores[0][0], [v for _, v in valores])})
    if intenciones["clientes"]:
        responsable = None
        if valores:
            from .clientes import columna_cliente, columna_responsable
            cliente = columna_cliente(ctx.df, ctx.schema)
            col_resp = columna_responsable(ctx.df, ctx.schema, cliente) if cliente else None
            responsable = next((v for c, v in valores if c == col_resp), None)
        agregar("clientes", {"segmento": responsable})
    if intenciones["vs_anio_pasado"]:
        agregar("vs_anio_pasado", {"segmento": segmento})
    if intenciones["brechas"]:
        agregar("brechas", {"segmento": segmento})
    if intenciones["mezcla"]:
        agregar("mezcla", {"dimension": entidades.dimensiones[0] if entidades.dimensiones else None})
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
        orden = "mejor" if any(_contiene(texto, palabra) for palabra in ("mejor", "lider", "top", "best", "ahead", "doing well")) \
            and not any(_contiene(texto, palabra) for palabra in ("peor", "atrasado", "rezagado", "worst", "behind", "doing poorly")) else "peor"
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
        elif nombre == "comparar_periodos":
            r = herramientas.comparar_periodos(ctx, args.get("preset", "semana"))
        elif nombre == "comparar":
            r = herramientas.comparar(ctx, args["segmentos"])
        elif nombre in ("por_que", "hallazgos", "tendencia", "metas_sugeridas"):
            r = getattr(herramientas, nombre)(ctx, args.get("segmento"))
        elif nombre == "ficha":
            r = herramientas.ficha(ctx, args["segmento"])
        elif nombre == "quien_va":
            r = herramientas.quien_va(ctx, args.get("dimension"), args.get("orden", "peor"), args.get("n", 5))
        elif nombre == "total":
            r = herramientas.total(ctx, args.get("segmentos", []), args.get("meses", []))
        elif nombre == "clientes":
            r = herramientas.clientes(ctx, args.get("segmento"))
        elif nombre == "mensaje":
            r = herramientas.mensaje(ctx, args.get("segmento"))
        elif nombre == "vs_anio_pasado":
            r = herramientas.vs_anio_pasado(ctx, args.get("segmento"))
        elif nombre == "mezcla":
            r = herramientas.mezcla(ctx, args.get("dimension"))
        elif nombre == "brechas":
            r = herramientas.brechas(ctx, args.get("segmento"))
        else:
            r = getattr(herramientas, nombre)(ctx)
        resultados.append(r)
    return resultados


def _respuesta_herramientas(resultados, modo, aviso=None):
    vistas, consultas, graficos = [], [], []
    # La conclusión responde a lo que se preguntó: si la primera consulta no se pudo hacer, su motivo va
    # primero («No hay datos del año pasado…») y no la conclusión de otra consulta.
    primera = next((r["lineas"][0] for r in resultados[:1] if r.get("lineas")), None) or next(
        (r["lineas"][0] for r in resultados if r.get("ok") and r.get("lineas")),
        t("No pude obtener una conclusión con los datos disponibles."))
    bloques = [primera]
    for r in resultados:
        if r.get("vista") and r["vista"] not in vistas:
            vistas.append(r["vista"])
        if r.get("titulo") and r["titulo"] not in consultas:
            consultas.append(r["titulo"])
        grafico = r.get("grafico")
        if grafico and len(graficos) < 2:
            clave = (grafico.get("tipo"), r.get("titulo"))
            if not any((g.get("tipo"), g.get("titulo")) == clave for g in graficos):
                graficos.append({**grafico, "titulo": r.get("titulo", t("Consulta"))})
        lineas = [x for x in (r.get("lineas") or []) if x != primera]  # la conclusión no se repite
        bloques.append("**" + str(r.get("titulo", t("Consulta"))) + "**")
        bloques.extend("- " + str(linea) for linea in lineas[:8])
    return Respuesta("\n\n".join(bloques), vistas, consultas, modo, aviso, graficos)


def responder_sin_ia(pregunta: str, ctx, historial: list | None = None) -> Respuesta:
    """Responde usando únicamente las reglas y motores locales del panel."""
    return _respuesta_herramientas(_ejecutar_plan(ctx, planear(pregunta, ctx, historial)), "sin_ia")


def _contexto_resumido(ctx):
    df, schema = ctx.df, ctx.schema
    metricas = schema.get("metrics", []) or []
    metrica = ctx.metrica
    periodo = t('sin fechas utilizables')
    fecha = ctx.fecha
    if fecha and fecha in df.columns:
        fechas = pd.to_datetime(df[fecha], errors="coerce").dropna()
        if not fechas.empty:
            periodo = t('{valor1} a {valor2}',
                valor1=fechas.min().to_period('M'),
                valor2=fechas.max().to_period('M'))
    return (t('Cifra principal: {valor1}. Periodo: {periodo}. Registros: {valor3}. Dimensiones disponibles: {valor4}.',
        valor1=metrica or (metricas[0] if metricas else t("registros")),
        periodo=periodo,
        valor3=len(df),
        valor4=', '.join((str(c) for c in df.columns))))


def _herramientas_api():
    return [{"type": "function", "function": {"name": item["nombre"],
             "description": t(item["descripcion"]), "parameters": item["parametros"]}}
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
    sistema = t(
        "Eres el analista del panel de una empresa. Para cualquier cifra usa SIEMPRE una herramienta y "
        "nunca inventes números. Mide a cada uno contra su meta o su propia historia, nunca por tamaño; "
        "no compares un mes a medias contra uno completo; posiciones y promedios sobre el grupo completo. "
        "Responde corto, para un gerente, con la conclusión primero, las cifras que la sostienen y qué hacer; "
        "si los datos no alcanzan, dilo. No calcules cifras: usa las herramientas. "
        "Responde en español. Escribe los conteos enteros con puntos de miles (1.088 registros) y conserva "
        "el punto decimal en cifras cortas (6.4K, 243.8M). Resumen del contexto: {contexto}",
        contexto=_contexto_resumido(ctx),
    )
    mensajes = [{"role": "system", "content": sistema}]
    for item in (historial or [])[-12:]:
        if item.get("role") in ("user", "assistant"):
            mensajes.append({"role": item["role"], "content": str(item.get("content", ""))})
    mensajes.append({"role": "user", "content": pregunta})
    vistas, consultas, graficos = [], [], []
    for _ in range(6):
        respuesta = cliente.chat.completions.create(model=cerebro.modelo, messages=mensajes,
                                                    tools=_herramientas_api(), tool_choice="auto", temperature=0.2)
        mensaje = respuesta.choices[0].message
        llamadas = getattr(mensaje, "tool_calls", None)
        if not llamadas:
            texto = str(getattr(mensaje, "content", "") or "").strip()
            if not texto:
                raise ValueError("respuesta_vacia")
            # Nunca HTML en el panel: se quitan las etiquetas (un «>» suelto, como «ventas > meta», queda).
            texto = re.sub(r"</?[A-Za-z][^<>]*>", "", texto).strip()
            if not texto:
                raise ValueError("respuesta_vacia")
            return Respuesta(texto, vistas, consultas, "ia", graficos=graficos)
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
            grafico = resultado.get("grafico")
            if grafico and len(graficos) < 2:
                clave = (grafico.get("tipo"), resultado.get("titulo"))
                if not any((g.get("tipo"), g.get("titulo")) == clave for g in graficos):
                    graficos.append({**grafico, "titulo": resultado.get("titulo", t("Consulta"))})
            seguro = {"titulo": resultado.get("titulo", t("Consulta")), "ok": resultado.get("ok", False),
                      "lineas": (resultado.get("lineas") or [])[:12], "cifras": resultado.get("cifras") or []}
            mensajes.append({"role": "tool", "tool_call_id": llamada.id,
                             "content": json.dumps(seguro, ensure_ascii=False, default=str)})
    raise ValueError("limite_de_consultas")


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
        base.aviso = t("La IA no respondió ({razon}); te respondo con el modo básico.", razon=razon)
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


def sugerencias(ctx, n=8) -> list[str]:
    """Propone preguntas que este archivo puede responder con sus herramientas."""
    preguntas = []
    fecha = ctx.fecha
    if fecha and fecha in ctx.df.columns:
        preguntas.extend((t('¿Cómo vamos?'), t('¿Quién va peor?'), t('¿Qué hago esta semana?')))
        resumen = ctx.resumen
        if resumen and (resumen.get("corte") or {}).get("parcial"):
            preguntas.append(t('¿Cómo cerramos el mes?'))
        from .clientes import columna_cliente
        if columna_cliente(ctx.df, ctx.schema):
            preguntas.append(t('¿Qué clientes dejaron de comprar?'))
        tendencia = (resumen or {}).get("bloques", {}).get("tendencia") or {}
        meses = tendencia.get("meses") or []
        if ((resumen and (resumen.get("total") or {}).get("var_aa") is not None) or
                any(m.get("anio_pasado") is not None for m in meses)):
            preguntas.append(t('¿Cómo vamos frente al año pasado?'))
        peor = herramientas.quien_va(ctx, None, "peor", 1)
        # Solo se nombra al que va peor si hay con qué medirlo (su meta o su historia).
        sin_base = t("No hay meta ni historia comparable; las cifras no permiten ordenar el desempeño.") in peor.get("lineas", [])
        if peor.get("ok") and not sin_base:
            for linea in peor.get("lineas", []):
                coincidencia = re.search(r"\*\*([^*]+)\*\*", linea)
                if coincidencia:
                    nombre = coincidencia.group(1).strip()
                    if nombre and "(sin cruce)" not in nombre.casefold():
                        preguntas.extend((t('¿Cómo va {nombre}?', nombre=nombre), t('¿Qué pasa si {nombre} sube 10 %?',
                            nombre=nombre)))
                        break
    else:
        preguntas.extend((t('¿Quién va mejor?'), t('¿Qué es lo más importante?'), t('¿Qué datos estoy usando?')))

    salida = []
    limite = max(0, int(n))
    if limite == 0:
        return salida
    for pregunta in preguntas:
        # Todas las preguntas se construyen desde intenciones que el planificador reconoce.
        # Volver a extraer entidades aquí escaneaba cada dimensión para cada sugerencia.
        if pregunta in salida:
            continue
        salida.append(pregunta)
        if len(salida) >= limite:
            break
    return salida
