"""Adaptadores en palabras para las herramientas del agente del panel.

Cada llamada devuelve un diccionario con ``herramienta``, ``titulo``,
``lineas``, ``cifras`` (si aplica), ``vista`` y ``ok``. Las vistas válidas
son tablero, avance, equipo, seguimiento, a_fondo, atacar, proyeccion,
simulador y datos_uso. Las cifras salen SIEMPRE de los motores del panel:
así el agente dice exactamente lo mismo que el panel.
"""
from __future__ import annotations

from functools import cached_property

import pandas as pd

from .diagnostics import _fmt


VISTAS = {"tablero", "avance", "equipo", "seguimiento", "a_fondo", "atacar",
          "proyeccion", "simulador", "datos_uso"}


class Contexto:
    """Datos compartidos y resultados perezosos de los motores del panel."""

    def __init__(self, df, schema, dashboard=None, workbook=None, sheet=None, filtros=None,
                 depuracion=None, df_completo=None, profundo=None):
        from .sin_cruce import sin_actor
        self.df_crudo = df  # tal cual: para la nota de «(sin cruce)» y los motores que la limpian solos
        self.df = sin_actor(df)
        self.schema = schema
        self.dashboard = dashboard or {}
        self.workbook = workbook or {}
        self.sheet = sheet
        self.filtros = filtros or {}
        self.depuracion = depuracion
        self.df_completo = df if df_completo is None else df_completo
        self._profundo = profundo

    @cached_property
    def metrica(self):
        from .resumen_dia import metrica_principal
        return metrica_principal(self.df, self.schema, self.dashboard)

    @cached_property
    def fecha(self):
        from .explorador import columna_fecha
        return columna_fecha(self.df, self.schema)

    @cached_property
    def metas(self):
        from .resumen_dia import metas_disponibles
        from .sin_cruce import sin_actor
        metas = metas_disponibles(self.df, self.schema, self.metrica, self.fecha, self.workbook,
                                  self.sheet, self.filtros)[0]
        return sin_actor(metas) if metas is not None else None

    def metas_por(self, dim):
        from .resumen_dia import metas_disponibles
        from .sin_cruce import sin_actor
        metas = metas_disponibles(self.df, self.schema, self.metrica, self.fecha, self.workbook,
                                  self.sheet, self.filtros, dim)[0]
        return sin_actor(metas) if metas is not None else None

    @cached_property
    def resumen(self):
        from .resumen_dia import resumen_del_dia
        return resumen_del_dia(self.df_crudo, self.schema, self.dashboard, self.metas, self.metrica, None)

    @cached_property
    def gerencia(self):
        if self.dashboard.get("gerencia") is not None:
            return self.dashboard["gerencia"]
        from .gerencia import analisis_gerencial
        return analisis_gerencial(self.df, self.schema, self.dashboard, self.metrica)

    @cached_property
    def profundo(self):
        if callable(self._profundo):
            return self._profundo()
        from .profundo import analisis_profundo
        return analisis_profundo(self.df_crudo, self.schema, metrica=self.metrica, dashboard=self.dashboard)


def _respuesta(nombre, titulo, lineas=(), vista=None, cifras=None, ok=True):
    return {"herramienta": nombre, "titulo": titulo, "lineas": [str(x) for x in lineas if x is not None],
            "cifras": cifras or [], "vista": vista, "ok": bool(ok)}


def _error(nombre, motivo, detalle=None):
    r = _respuesta(nombre, "No pude completar la consulta", [motivo], ok=False)
    if detalle is not None:
        r["detalle"] = str(detalle)
    return r


def _proteger(nombre, titulo, vista, fn):
    try:
        r = fn()
        return r if isinstance(r, dict) else _error(nombre, "El panel no devolvió información para esta consulta.")
    except Exception as exc:
        return _error(nombre, "No pude calcular esto con los datos actuales.", detalle=exc)


def _partes(ctx):
    return ctx.df, ctx.schema, ctx.fecha, ctx.metrica


def como_vamos(ctx) -> dict:
    def run():
        d = ctx.resumen
        if d is None:
            df, schema, fecha, metrica = _partes(ctx)
            from .como_vamos import _real
            if metrica in df.columns:
                valor = _fmt(float(_real(df, metrica).sum()))
            else:
                valor = _fmt(len(df))
            return _respuesta("como_vamos", "Tablero del mes", [f"Llevamos {valor} en el periodo.",
                              "No hay mes en curso porque los datos no tienen una fecha utilizable."], "tablero")
        lineas = [d.get("titular", "")]
        kpis = d.get("kpis", []) or []
        cifras = []
        for k in kpis[:4]:
            nota = f" ({k['nota']})" if k.get("nota") else ""
            lineas.append(f"{k.get('etiqueta', 'Cifra')}: {k.get('valor', '—')}{nota}")
            cifras.append({"etiqueta": k.get("etiqueta", "Cifra"), "valor": k.get("valor", "—"),
                           "tono": k.get("tono", "")})
        return _respuesta("como_vamos", "Tablero del mes", lineas, "tablero", cifras)
    return _proteger("como_vamos", "Tablero del mes", "tablero", run)


def quien_va(ctx, dimension=None, orden="peor", n=5) -> dict:
    def run():
        from .como_vamos import dimension_sugerida, como_vamos as motor, AL_DIA
        from .contexto import contraste_meta, contraste_historia
        df, schema, fecha, metrica = _partes(ctx)
        dim = dimension or dimension_sugerida(df, schema, ctx.metas)
        if not dim or dim not in df.columns:
            return _error("quien_va", "No encontré una dimensión con la que desglosar el grupo.")
        cv = motor(df, fecha, metrica, ctx.metas_por(dim), dim)
        p = cv.get("por_dim") if cv else None
        if p is None or p.empty:
            return _error("quien_va", f"No hay datos para comparar por {dim}.")
        parte = cv["ritmo"]["parte"]
        pm = p[p["meta"].notna() & (p["meta"] > 0)]
        tiene_meta = len(pm) >= 2
        if tiene_meta:
            pm = pm.sort_values("cumplimiento", ascending=(orden != "mejor"), na_position="last")
            completa = pm
        else:
            completa = p[p["var_anterior"].notna()].sort_values("var_anterior", ascending=(orden != "mejor"))
            if completa.empty:
                completa = p
        total = len(p)
        elegidos = completa.head(max(1, int(n)))
        etiqueta = "mejor" if orden == "mejor" else "peor"
        lineas = [f"Los {len(elegidos)} que van {etiqueta}, de {total} por {dim}."]
        al_dia = int((pm["estado"] == AL_DIA).sum()) if tiene_meta else 0
        cifras = [{"etiqueta": "Al día", "valor": f"{al_dia} de {len(pm)}",
                   "tono": "bien" if al_dia == len(pm) else "alerta"}] if tiene_meta else []
        if not tiene_meta and p["var_anterior"].notna().sum() == 0:
            lineas.append("No hay meta ni historia comparable; las cifras no permiten ordenar el desempeño.")
        for _, fila in elegidos.iterrows():
            nombre = str(fila["nombre"])
            if tiene_meta:
                lineas.append(f"**{nombre}**: {_pct(fila['cumplimiento'])} de su meta (lo normal hoy: {_pct(parte)}) · "
                              f"{_fmt(fila['real'])} de {_fmt(fila['meta'])}")
            elif pd.notna(fila.get("var_anterior")):
                v = float(fila["var_anterior"])
                lineas.append(f"**{nombre}**: {v:+.0%} vs el mes pasado al mismo día · {_fmt(fila['real'])}")
            else:
                lineas.append(f"**{nombre}**: sin meta ni comparación histórica · {_fmt(fila['real'])}")
        if tiene_meta:
            contraste = contraste_meta(pm.set_index("nombre")["real"], pm.set_index("nombre")["meta"], parte)
        else:
            contraste = contraste_historia(completa.set_index("nombre")["real"],
                                           completa.set_index("nombre")["anterior"] if "anterior" in completa else
                                           pd.Series(dtype=float))
        if contraste:
            lineas.append(contraste["texto"])
        return _respuesta("quien_va", f"Quiénes van {etiqueta} · por {dim}", lineas, "equipo", cifras)
    return _proteger("quien_va", "Quién va mejor y peor", "equipo", run)


def _pct(v):
    return "—" if v is None or pd.isna(v) else f"{float(v)*100:.0f} %"


def por_que(ctx, segmento=None) -> dict:
    def run():
        from .gerencia import analisis_gerencial
        df, schema, _fecha, metrica = _partes(ctx)
        g = ctx.gerencia if segmento is None else analisis_gerencial(
            df[df[segmento[0]].astype(str).str.strip() == str(segmento[1])], schema, None, metrica)
        if g is None:
            return _respuesta("por_que", "Por qué pasó", ["No hay dos meses completos para comparar."], "a_fondo")
        lineas = [g.get("titular", "")]
        causas = g.get("causas") or {}
        for nodo in (causas.get("nodos") or [])[:3]:
            delta = nodo.get("delta")
            peso = nodo.get("peso")
            lineas.append(f"**{nodo.get('nombre', nodo.get('titulo', 'Causa'))}**: {_fmt(delta)} "
                          f"({peso:.0f} % del cambio)" if peso is not None else f"**{nodo.get('nombre', 'Causa')}**: {_fmt(delta)}")
            detalle = nodo.get("detalle") or {}
            for seg in (detalle.get("segmentos") or [])[:3]:
                lineas.append(f"Dentro, sobre todo {seg.get('nombre', seg.get('segmento', ''))} ({_fmt(seg.get('delta'))}).")
        if g.get("texto_palanca"):
            lineas.append(g["texto_palanca"])
        compensaron = causas.get("compensaron")
        if compensaron:
            if isinstance(compensaron, list):
                compensaron = ", ".join(str(x.get("nombre", x)) if isinstance(x, dict) else str(x) for x in compensaron)
            lineas.append(f"Lo compensó en parte: {compensaron}")
        return _respuesta("por_que", "Por qué pasó", lineas, "a_fondo")
    return _proteger("por_que", "Por qué pasó", "a_fondo", run)


def hallazgos(ctx, segmento=None, n=5) -> dict:
    def run():
        from .profundo import lectura_a_fondo, item_hallazgo
        r = ctx.profundo
        if not r:
            return _error("hallazgos", "No hay información suficiente para revisar los hallazgos.")
        lineas = [lectura_a_fondo(r)["titular"]]
        if isinstance(segmento, tuple) and len(segmento) == 2:
            busca = str(segmento[1]).casefold()
        else:
            busca = str(segmento).casefold() if segmento else None
        hs = r.get("hallazgos") or []
        for h in hs:
            item = item_hallazgo(h)
            if busca and busca not in (str(item.get("titulo", "")) + " " + str(item.get("texto", ""))).casefold():
                continue
            lineas.append(f"**{item.get('titulo', 'Hallazgo')}** — {item.get('texto', '')}")
            if len(lineas) > max(0, int(n)):
                break
        return _respuesta("hallazgos", "Hallazgos a fondo", lineas, "a_fondo")
    return _proteger("hallazgos", "Hallazgos a fondo", "a_fondo", run)


def que_hacer(ctx, n=4) -> dict:
    def run():
        g = ctx.gerencia
        if not g:
            return _error("que_hacer", "No hay oportunidades disponibles para recomendar.")
        lineas = []
        for o in (g.get("oportunidades") or [])[:max(0, int(n))]:
            texto = f"**{o.get('titulo', 'Oportunidad')}**"
            if o.get("monto") is not None:
                texto += f" (vale {_fmt(o['monto'])} al mes)"
            if o.get("accion"):
                texto += f": {o['accion']}"
            quienes = o.get("quienes") or []
            if quienes:
                nombres = [str(x.get("nombre", x)) if isinstance(x, dict) else str(x) for x in quienes[:3]]
                texto += f" · {', '.join(nombres)}"
            lineas.append(texto)
        return _respuesta("que_hacer", "Qué hacer", lineas or ["No hay oportunidades priorizadas."], "atacar")
    return _proteger("que_hacer", "Qué hacer", "atacar", run)


def proyeccion(ctx) -> dict:
    def run():
        from .forecast import lectura_proyeccion
        df, schema, _fecha, metrica = _partes(ctx)
        L = lectura_proyeccion(df, schema, metrica, ctx.metas)
        if not L:
            return _error("proyeccion", "No hay una serie con fecha suficiente para proyectar.")
        lineas = [L.get("titular", "")]
        if L.get("texto"):
            lineas.append(L["texto"])
        for m in (L.get("meses") or [])[:3]:
            lineas.append(f"{m.get('titulo', 'Mes')}: {m.get('texto', '')}")
        return _respuesta("proyeccion", "Proyección", lineas, "proyeccion")
    return _proteger("proyeccion", "Proyección", "proyeccion", run)


def simular(ctx, segmento=None, ajuste=None, a_la_mediana=False) -> dict:
    def run():
        from .como_vamos import dimension_sugerida
        from .simulador import base_simulacion, simular as sim_motor, lectura
        from .territorio_plan import columna_cuenta
        df, schema, fecha, metrica = _partes(ctx)
        dim = segmento[0] if segmento else dimension_sugerida(df, schema, ctx.metas)
        no_num = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c].dtype)]
        cuenta = columna_cuenta(df, no_num, excluir=(dim,) if dim else ())
        base = base_simulacion(df, fecha, metrica, ctx.metas_por(dim) if dim else ctx.metas, dim, cuenta)
        if not base:
            return _error("simular", "No hay un mes en curso para simular.")
        if base.get("cerrado"):
            return _respuesta("simular", "Simulación", ["El mes ya cerró; no hay días restantes que simular."], "simulador")
        esc = {}
        if a_la_mediana:
            esc["a_la_mediana"] = True
        if ajuste is not None:
            fraccion = float(ajuste)
            esc["por_elemento" if segmento else "global"] = {str(segmento[1]): fraccion} if segmento else fraccion
        sim = sim_motor(base, esc)
        L = lectura(base, sim)
        lineas = [L.get("titular", ""), L.get("texto", "")]
        for grupo in (L.get("realismo") or [], L.get("confianza") or []):
            if isinstance(grupo, str):
                lineas.append(grupo)
            elif isinstance(grupo, dict):
                lineas.append(grupo.get("texto") or grupo.get("titulo") or str(grupo))
            elif isinstance(grupo, list):
                lineas.extend(x.get("texto", str(x)) if isinstance(x, dict) else str(x) for x in grupo[:2])
        return _respuesta("simular", "Simulación", lineas, "simulador", L.get("cifras", []))
    return _proteger("simular", "Simulación", "simulador", run)


def ficha(ctx, segmento) -> dict:
    def run():
        from .como_vamos import como_vamos as motor
        from .lectura_comun import Meses
        from .profundo import item_hallazgo
        df, schema, fecha, metrica = _partes(ctx)
        col, valor = segmento
        if col not in df.columns:
            return _error("ficha", f"No encontré la dimensión «{col}» en los datos.")
        sub = df[df[col].astype(str).str.strip() == str(valor).strip()]
        if sub.empty:
            return _error("ficha", f"No encontré a «{valor}» en los datos.")
        cv = motor(df, fecha, metrica, ctx.metas_por(col), col)
        tabla = cv.get("por_dim") if cv else None
        fila = tabla[tabla["nombre"].astype(str) == str(valor)] if tabla is not None else pd.DataFrame()
        lineas = [f"**{valor}** · por {col}."]
        if len(fila):
            f = fila.iloc[0]
            if pd.notna(f.get("meta")) and f.get("meta", 0) > 0:
                lineas.append(f"{_pct(f['cumplimiento'])} de su meta (lo normal hoy: {_pct(cv['ritmo']['parte'])}) · "
                              f"{_fmt(f['real'])} de {_fmt(f['meta'])}")
                orden = tabla[tabla["meta"].notna()].sort_values("cumplimiento", ascending=False)
            else:
                lineas.append(f"{_fmt(f['real'])} · variación vs mes anterior: "
                              f"{f['var_anterior']:+.0%}" if pd.notna(f.get("var_anterior")) else f"{_fmt(f['real'])} en el periodo")
                orden = tabla.sort_values("var_anterior", ascending=False, na_position="last")
            idx = next((i for i, x in enumerate(orden["nombre"].astype(str), 1) if x == str(valor)), None)
            if idx:
                lineas.append(f"Puesto: {idx}.º de {len(orden)} del grupo.")
        M = Meses(sub, schema)
        serie = M.serie(pd.to_numeric(sub[metrica], errors="coerce"), True).dropna()
        completos = serie[serie.index != M.en_curso].tail(6)
        if len(completos):
            lineas.append("Últimos meses completos: " + ", ".join(f"{p}: {_fmt(v)}" for p, v in completos.items()))
        hall = (ctx.profundo or {}).get("hallazgos", [])
        encontrados = 0
        for h in hall:
            item = item_hallazgo(h)
            if str(valor).casefold() in (str(item.get("titulo", ""))+" "+str(item.get("texto", ""))).casefold():
                lineas.append(f"**{item['titulo']}** — {item['texto']}")
                encontrados += 1
                if encontrados == 2:
                    break
        return _respuesta("ficha", f"Ficha · {valor}", lineas, "seguimiento")
    return _proteger("ficha", "Ficha", "seguimiento", run)


def tendencia(ctx, segmento=None) -> dict:
    def run():
        from .lectura_comun import Meses, mes_largo
        df, schema, _fecha, metrica = _partes(ctx)
        sub = df
        desc = ""
        if segmento:
            col, valor = segmento
            if col not in df.columns:
                return _error("tendencia", f"No encontré la dimensión «{col}».")
            sub = df[df[col].astype(str).str.strip() == str(valor).strip()]
            if sub.empty:
                return _error("tendencia", f"No encontré a «{valor}» en los datos.")
            desc = f" · {valor}"
        M = Meses(sub, schema)
        v = pd.to_numeric(sub[metrica], errors="coerce") if metrica in sub.columns else pd.Series(1., index=sub.index)
        s = M.serie(v, True).dropna()
        completos = s[s.index != M.en_curso]
        ult = completos.tail(6)
        if ult.empty:
            return _error("tendencia", "No hay meses completos con cifra para mostrar.")
        lineas = [f"Últimos {len(ult)} meses completos{desc}: " + ", ".join(f"{mes_largo(p)}: {_fmt(x)}" for p, x in ult.items())]
        mejor, peor = ult.idxmax(), ult.idxmin()
        lineas.append(f"Mejor mes: {mes_largo(mejor)}, {_fmt(ult[mejor])}; peor: {mes_largo(peor)}, {_fmt(ult[peor])}.")
        if len(completos) >= 6:
            a, b = completos.tail(6).iloc[-3:].mean(), completos.tail(6).iloc[:3].mean()
            lineas.append(f"Promedio de los últimos 3: {_fmt(a)}; los 3 anteriores: {_fmt(b)}" +
                          (f" ({(a/b-1):+.0%})." if b else "."))
        if M.ultimo is not None:
            aa = M.ultimo - 12
            if aa in completos.index:
                lineas.append(f"Mismo mes del año pasado ({mes_largo(aa)}): {_fmt(completos[aa])}.")
        if M.en_curso is not None and M.en_curso in s.index:
            lineas.append(f"{mes_largo(M.en_curso)} va a medias: {_fmt(s[M.en_curso])}; no se compara con meses completos.")
        return _respuesta("tendencia", "Tendencia" + desc, lineas, "proyeccion")
    return _proteger("tendencia", "Tendencia", "proyeccion", run)


def comparar(ctx, segmentos) -> dict:
    """Compara valores; ``segmentos`` tiene la forma ``(columna, [valores])``."""
    def run():
        from .cuadro_comparativo import cuadro_comparativo, lectura
        col, valores = segmentos[0], segmentos[1]
        df, schema, _fecha, metrica = _partes(ctx)
        cuadro = cuadro_comparativo(df, schema, col, metrica, seleccion=valores)
        if not cuadro:
            return _error("comparar", "No hay al menos dos elementos comparables en esa dimensión.")
        return _respuesta("comparar", f"Comparación · por {col}", lectura(cuadro), "equipo")
    return _proteger("comparar", "Comparación", "equipo", run)


def total(ctx, segmentos=(), meses=()) -> dict:
    def run():
        from .lectura_comun import Meses, mes_largo
        df, schema, fecha, metrica = _partes(ctx)
        sub = df
        for col, val in segmentos:
            sub = sub[sub[col].astype(str).str.strip() == str(val).strip()]
        if meses and fecha:
            ps = pd.to_datetime(sub[fecha], errors="coerce").dt.to_period("M")
            sub = sub[ps.isin(meses)]
        v = pd.to_numeric(sub[metrica], errors="coerce") if metrica in sub.columns else pd.Series(1., index=sub.index)
        quien = " · ".join(str(val) for _, val in segmentos)
        cuando = ""
        if fecha:
            ps = pd.to_datetime(sub[fecha], errors="coerce").dt.to_period("M").dropna()
            if len(ps):  # sin mes pedido, se dice qué periodo suma (si no, «111M» no dice de cuándo)
                desde, hasta = ps.min(), ps.max()
                cuando = (f" en {mes_largo(desde)}" if desde == hasta else
                          f" de {mes_largo(desde)} a {mes_largo(hasta)}")
        lineas = [f"{quien + ': ' if quien else ''}{_fmt(float(v.sum()))} de {metrica or 'registros'}{cuando} "
                  f"({len(sub):,} registros)."]
        if len(meses) == 1 and fecha:
            M = Meses(df, schema)
            p = meses[0]
            if p != M.en_curso:
                ant = p - 1
                prev = df
                for col, val in segmentos:
                    prev = prev[prev[col].astype(str).str.strip() == str(val).strip()]
                fechas = pd.to_datetime(prev[fecha], errors="coerce").dt.to_period("M")
                vp = pd.to_numeric(prev.loc[fechas == ant, metrica], errors="coerce")
                if not vp.empty:
                    lineas.append(f"{mes_largo(p)} vs {mes_largo(ant)} con los mismos filtros: "
                                  f"{_fmt(float(v.sum()))} vs {_fmt(float(vp.sum()))}.")
        return _respuesta("total", "Total", lineas, None)
    return _proteger("total", "Total", None, run)


def datos_usados(ctx) -> dict:
    def run():
        df, schema, fecha, metrica = _partes(ctx)
        from .diagnostics import _fmt
        from .lectura_comun import mes_largo
        periodo = "El archivo no tiene una fecha utilizable."
        if fecha:
            fechas = pd.to_datetime(df[fecha], errors="coerce").dropna()
            if not fechas.empty:
                desde = fechas.min().to_period("M")
                hasta = fechas.max().to_period("M")
                periodo = f"Periodo: de {mes_largo(desde)} a {mes_largo(hasta)}."
        lineas = [f"Se usan {len(df):,} registros y {len(df.columns)} columnas.",
                  periodo,
                  f"Cifra principal: {metrica or 'registros'} · {_fmt(float(pd.to_numeric(df[metrica], errors='coerce').sum())) if metrica in df.columns else _fmt(len(df))}."]
        from .sin_cruce import nota as nota_sin_cruce
        nota_cruce = nota_sin_cruce(ctx.df_crudo, metrica, fecha=fecha)
        if nota_cruce:
            lineas.append(nota_cruce)
        filtros = [c for c in (ctx.filtros or {}) if not str(c).startswith("__")]
        lineas.append("Filtros activos: " + (", ".join(map(str, filtros)) if filtros else "ninguno") + ".")
        if ctx.depuracion:
            from .depurar import frase_ficha
            frase = frase_ficha(ctx.depuracion, ctx.df_completo)
            if frase:
                lineas.append(frase)
        return _respuesta("datos_usados", "Datos usados", lineas, "datos_uso")
    return _proteger("datos_usados", "Datos usados", "datos_uso", run)


HERRAMIENTAS = [
    {"nombre": "como_vamos", "descripcion": "Resumen del mes en curso.", "parametros": {"type": "object", "properties": {}}},
    {"nombre": "quien_va", "descripcion": "Ordena el grupo por cumplimiento de su meta o, sin meta, por su historia. Nunca por volumen.", "parametros": {"type": "object", "properties": {"dimension": {"type": "string"}, "orden": {"type": "string", "enum": ["mejor", "peor"]}, "n": {"type": "integer"}}}},
    {"nombre": "por_que", "descripcion": "Explica las causas del cambio, opcionalmente para una persona o segmento.", "parametros": {"type": "object", "properties": {"quien": {"type": "string"}}}},
    {"nombre": "hallazgos", "descripcion": "Devuelve hallazgos a fondo; puedes filtrar por una persona o segmento.", "parametros": {"type": "object", "properties": {"quien": {"type": "string"}, "n": {"type": "integer"}}}},
    {"nombre": "que_hacer", "descripcion": "Muestra oportunidades y acciones priorizadas.", "parametros": {"type": "object", "properties": {"n": {"type": "integer"}}}},
    {"nombre": "proyeccion", "descripcion": "Consulta la proyección de la cifra principal.", "parametros": {"type": "object", "properties": {}}},
    {"nombre": "simular", "descripcion": "Simula un ajuste porcentual global o por persona, o llevar al grupo a su mediana de cumplimiento.", "parametros": {"type": "object", "properties": {"quien": {"type": "string"}, "ajuste": {"type": "number", "description": "Porcentaje, por ejemplo 15 para subir 15 % o -10 para bajar 10 %."}, "a_la_mediana": {"type": "boolean"}}}},
    {"nombre": "ficha", "descripcion": "Consulta una persona, zona, producto u otro elemento.", "parametros": {"type": "object", "properties": {"quien": {"type": "string"}}, "required": ["quien"]}},
    {"nombre": "tendencia", "descripcion": "Serie mensual, opcionalmente de un segmento.", "parametros": {"type": "object", "properties": {"quien": {"type": "string"}}}},
    {"nombre": "comparar", "descripcion": "Compara dos o más valores de la misma dimensión.", "parametros": {"type": "object", "properties": {"quienes": {"type": "array", "items": {"type": "string"}}, "dimension": {"type": "string"}}}},
    {"nombre": "total", "descripcion": "Suma la cifra principal y cuenta registros con filtros de segmento y meses.", "parametros": {"type": "object", "properties": {"quienes": {"type": "array", "items": {"type": "string"}}, "dimension": {"type": "string"}, "meses": {"type": "array", "items": {"type": "string"}}}}},
    {"nombre": "datos_usados", "descripcion": "Explica qué datos, columnas, periodo y filtros usa el panel.", "parametros": {"type": "object", "properties": {}}},
]


def ejecutar(ctx, nombre, args: dict) -> dict:
    """Resuelve argumentos de texto a entidades y despacha sin propagar errores."""
    try:
        from .agente_entidades import entender
        args = args or {}
        if nombre not in {h["nombre"] for h in HERRAMIENTAS}:
            return _error(str(nombre), f"No conozco la herramienta «{nombre}».")
        texto = " ".join(str(v) for v in args.values() if isinstance(v, str)) + " " + " ".join(
            str(x) for v in args.values() if isinstance(v, (list, tuple)) for x in v)
        entidades = entender(texto, ctx.df, ctx.schema)
        valores = entidades.valores
        dimensiones = entidades.dimensiones
        seg = valores[0] if valores else None
        if nombre == "ficha":
            if not seg:
                quien = args.get("quien", "")
                return _error("ficha", f"No encontré a «{quien}» en los datos.")
            return ficha(ctx, seg)
        if nombre in ("por_que", "hallazgos", "tendencia"):
            if args.get("quien") and not seg:
                return _error(nombre, f"No encontré a «{args['quien']}» en los datos.")
            return {"por_que": por_que, "hallazgos": hallazgos, "tendencia": tendencia}[nombre](ctx, seg)
        if nombre == "quien_va":
            dim = next((d for d in dimensiones if d in ctx.df.columns), None)
            if args.get("dimension") and not dim:
                return _error(nombre, f"No reconocí la dimensión «{args['dimension']}».")
            return quien_va(ctx, dim, args.get("orden", "peor"), args.get("n", 5))
        if nombre == "comparar":
            if len(valores) < 2:
                return _error(nombre, "Indica al menos dos valores de la misma dimensión para comparar.")
            columnas = {c for c, _ in valores}
            if len(columnas) != 1:
                return _error(nombre, "Los valores indicados no pertenecen a una misma dimensión.")
            return comparar(ctx, (next(iter(columnas)), [v for _, v in valores]))
        if nombre == "total":
            if args.get("quienes") and not valores:
                return _error(nombre, f"No encontré «{args['quienes'][0]}» en los datos.")
            return total(ctx, valores, entidades.meses)
        if nombre == "simular":
            if args.get("quien") and not seg:
                return _error(nombre, f"No encontré a «{args['quien']}» en los datos.")
            ajuste = args.get("ajuste")
            if ajuste is not None:
                ajuste = float(ajuste) / 100
            return simular(ctx, seg, ajuste, bool(args.get("a_la_mediana", False)))
        if nombre == "hallazgos":
            return hallazgos(ctx, None, args.get("n", 5))
        if nombre == "que_hacer": return que_hacer(ctx, args.get("n", 4))
        if nombre == "proyeccion": return proyeccion(ctx)
        if nombre == "como_vamos": return como_vamos(ctx)
        if nombre == "datos_usados": return datos_usados(ctx)
        return _error(nombre, "No pude interpretar los argumentos de esta consulta.")
    except Exception as exc:
        return _error(str(nombre), "No pude calcular esto con los datos actuales.", detalle=exc)
