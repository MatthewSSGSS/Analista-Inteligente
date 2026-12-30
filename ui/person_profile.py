from __future__ import annotations

from core.diagnostics import miles
import html
import re
import pandas as pd
import streamlit as st

from core.numeric import numeric_series
from core.cross_sheet import encontrar_hojas_relacionadas, datos_de_entidad, resumir_filas
from core.entity_engine import analyze_entity_candidates, describe_entity
from core.universal_analysis import semantic_map, ADDITIVE
from visualization.charts import metric_candidates, dimension_candidates, _label
from ui.components.section import section_header
from core.idioma import fecha_larga, idioma, pct, t


def _fmt(v):
    if v is None or pd.isna(v):
        return "—"
    try:
        x = float(v)
    except Exception:
        return str(v)
    ax = abs(x)
    if ax >= 1e9:
        unidad = "B" if idioma() == "en" else " mil M"  # idioma: no
        return f"{x / 1e9:.2f}{unidad}"
    if ax >= 1e6: return f"{x/1e6:.2f}M"
    if ax >= 1e3: return f"{x/1e3:.1f}K"
    return miles(x)


def _person_col(schema, df):
    full = schema.get("full_name", {}) if isinstance(schema.get("full_name"), dict) else {}
    c = full.get("column")
    if c in df.columns:
        return c
    sem = semantic_map(schema)
    for c, t in sem.items():
        if c in df.columns and t in {"employee", "customer", "person", "name"}:
            return c
    norm = {re.sub(r"[^a-z0-9]+", "", str(c).casefold()): c for c in df.columns}
    for alias in ("nombrecompleto", "nombre", "name", "agente", "asesor", "vendedor", "empleado", "cliente"):
        if alias in norm:
            return norm[alias]
    return None


def _entity_candidates(df, schema):
    """Candidatas a entidad, calculadas UNA vez por hoja y guardadas en la
    sesión. El análisis recorre todas las columnas comparándolas entre sí
    (~1s en 60.000 filas): barato una vez, caro si se repitiera en cada
    rerun de Streamlit — y Streamlit vuelve a ejecutar el script entero
    ante cualquier clic o cambio de filtro. La clave incluye las columnas
    para que al cambiar de hoja se recalcule, pero no al filtrar: qué
    columna identifica a la entidad es una propiedad de la TABLA, no de la
    selección visible."""
    key = (st.session_state.get("active_sheet"), tuple(str(c) for c in df.columns))
    cache = st.session_state.setdefault("_entity_candidates_cache", {})
    if key not in cache:
        cache[key] = analyze_entity_candidates(df, schema)
    return cache[key]


def resolve_entity(df, schema):
    """Sobre qué "sujeto" se puede armar un perfil en este archivo.

    Primero busca una persona (comportamiento de siempre, intacto). Si no
    hay, cae al detector universal de códigos (core/entity_engine.py), que
    reconoce identificadores por la FORMA de sus valores y por las columnas
    que determinan, sin depender de cómo se llame la columna.

    Devuelve None si el archivo no tiene ningún sujeto perfilable — mejor
    no ofrecer el perfil que armarlo sobre la columna equivocada.
    """
    person = _person_col(schema, df)
    if person:
        return {"column": person, "noun": "persona", "icon": "👤", "candidates": [], "detected": None}
    candidates = [c for c in _entity_candidates(df, schema) if c["column"] in df.columns]
    chosen = candidates[0] if candidates else None
    if chosen and chosen["score"] >= 0.50:
        return {"column": chosen["column"], "noun": "código", "icon": "🔖",
                "candidates": candidates, "detected": chosen}

    # Sin una entidad estricta todavía hay algo a lo que hacer seguimiento: la
    # unidad de negocio del archivo. Un punto de venta que se repite en 200
    # filas no es un "identificador" —no identifica a la fila— pero sí es
    # exactamente lo que alguien quiere seguir. Con el criterio anterior, el
    # archivo del que más se pregunta "¿cómo va este punto?" era justo el que
    # se quedaba sin la herramienta.
    from core.diagnostics import dimension_operativa

    try:
        unidad = dimension_operativa(df, schema)
    except Exception:
        unidad = None
    if unidad and unidad in df.columns:
        return {"column": unidad, "noun": "grupo", "icon": "🔎",
                "candidates": candidates, "detected": None}
    return None


def has_entity(df, schema) -> bool:
    """Si conviene ofrecer el botón de perfil. Lo usan el dashboard y el
    resumen ejecutivo para decidir si mostrarlo — antes preguntaban solo
    por una columna de nombre, así que con un archivo de códigos el botón
    nunca aparecía."""
    try:
        return resolve_entity(df, schema) is not None
    except Exception:
        return False


def _relaciones_entre_hojas(columna_clave: str):
    """Hojas del libro que hablan de la misma entidad, calculadas UNA vez
    por hoja+columna y guardadas en la sesión.

    Se cachea por el mismo motivo que las candidatas a entidad: comparar los
    valores de todas las columnas de todas las hojas es caro, y Streamlit
    reejecuta el script entero ante cualquier clic o cambio de filtro."""
    workbook = st.session_state.get("workbook")
    hoja = st.session_state.get("active_sheet")
    if not workbook or not hoja:
        return []
    clave = (hoja, columna_clave, tuple(sorted((workbook.get("sheets") or {}).keys())))
    cache = st.session_state.setdefault("_cross_sheet_cache", {})
    if clave not in cache:
        try:
            cache[clave] = encontrar_hojas_relacionadas(workbook, hoja, columna_clave)
        except Exception:
            cache[clave] = []
    return cache[clave]


def _render_otras_hojas(columna_clave: str, valor, noun: str) -> None:
    """Qué dicen las OTRAS hojas del libro sobre este mismo código.

    Es la pregunta que quedaba sin responder: el perfil mostraba todo lo que
    sabía la hoja actual, pero si el mismo código aparecía en otra hoja
    —el maestro de locales, el de responsables, un histórico— esa
    información no se veía por ningún lado, aunque estuviera en el mismo
    archivo. El emparejamiento es por valores (ver core/cross_sheet.py), así
    que funciona aunque cada hoja llame distinto a su columna de código.
    """
    relaciones = _relaciones_entre_hojas(columna_clave)
    if not relaciones:
        return
    workbook = st.session_state.get("workbook")
    st.markdown(
        section_header(
            t("En otras hojas del archivo"),
            eyebrow=t("INFORMACIÓN RELACIONADA"),
            subtitle=t(
                "Lo que el resto del libro sabe sobre este {entidad}, cruzado por su valor.",
                entidad=t(noun),
            ),
            compact=True,
        ),
        unsafe_allow_html=True,
    )
    for rel in relaciones:
        filas = datos_de_entidad(workbook, rel, valor)
        cabecera = t("**{hoja}** · vinculada por `{columna}` ({parte} de coincidencia)",
                     hoja=rel["hoja"], columna=rel["columna"], parte=f"{rel['coincidencia'] * 100:.0f}%")
        if filas.empty:
            st.markdown(t("{hoja} — sin registros para este {entidad}.", hoja=cabecera, entidad=t(noun)))
            continue
        st.markdown(t("{hoja} · {cantidad} registro(s)", hoja=cabecera, cantidad=miles(len(filas))))
        ficha = resumir_filas(filas, rel["columna"])
        if ficha:
            st.dataframe(pd.DataFrame(ficha), width="stretch", hide_index=True,
                         column_config={"Campo": t(
                             "Campo",
                         ), "Información encontrada": t(
                             "Información encontrada",
                         )})
        if len(filas) > 1:
            with st.expander(t(
                "Ver los {cantidad} registros de {hoja}",
                cantidad=miles(len(filas)),
                hoja=rel['hoja'],
            ), expanded=False):
                st.dataframe(filas.head(300), width="stretch", hide_index=True)


def _apply_current_filters(df):
    from core.filter_engine import recortar_periodo

    out = df.copy()
    filters = st.session_state.get("filters", {}) or {}
    date_rule = filters.get("__date__")
    if isinstance(date_rule, dict) and date_rule.get("column") in out.columns:
        d = date_rule["column"]
        out[d] = pd.to_datetime(out[d], errors="coerce")
        out = recortar_periodo(out, date_rule)
    # Mismo motor que el panel. Antes aquí solo se entendían "in" y "equals":
    # un filtro por rango o por texto se ignoraba en silencio, y el
    # seguimiento mostraba filas que el resto del panel ya había dejado fuera.
    from core.filter_engine import apply_filters

    reglas = {c: r for c, r in filters.items() if not str(c).startswith("__") and isinstance(r, dict)}
    return apply_filters(out, reglas) if reglas else out


def _caso_que_pide_atencion(data, schema, columna, metrica):
    """(nombre, frase) del que más cayó entre los dos últimos meses, o (None, "").

    La vista abría en el primero por orden alfabético («Cliente 1001», con 2
    registros): el gerente tenía que buscar a ciegas. Abrir en el que más
    cayó pone delante, sin buscar, el caso que pide una conversación."""
    from core.dates import format_month_year
    fechas = [d for d in schema.get("dates", []) if d in data.columns]
    if not fechas or not metrica or metrica not in data.columns:
        return None, ""
    x = pd.DataFrame({"q": data[columna].astype(str).str.strip(),
                      "f": pd.to_datetime(data[fechas[0]], errors="coerce").dt.to_period("M"),
                      "v": pd.to_numeric(data[metrica], errors="coerce")}).dropna()
    meses = sorted(x["f"].unique())
    # Un último mes a medias no se compara contra uno completo: con 18 días de noviembre, todos «caían».
    from core.diagnostics import _periodo_parcial
    if len(meses) >= 3 and _periodo_parcial(data, fechas[0]):
        meses = meses[:-1]
    if len(meses) < 2:
        return None, ""
    a, b = meses[-2], meses[-1]
    # Solo quienes tienen datos en LOS DOS meses: no aparecer un mes no es
    # «caer 100%» (con clientes de un solo registro, la sugerencia era ruido).
    tabla = x[x["f"].isin([a, b])].pivot_table(index="q", columns="f", values="v", aggfunc="sum").dropna()
    if a not in tabla.columns or b not in tabla.columns or tabla.empty:
        return None, ""
    # «(sin cruce)» no es un caso: son los registros que no se pudieron cruzar con el maestro.
    from core.consolidar import SIN_CRUCE
    tabla = tabla[tabla.index != SIN_CRUCE]
    delta = (tabla[b] - tabla[a]).sort_values()
    if delta.empty or delta.iloc[0] >= 0:
        return None, ""
    nombre = str(delta.index[0])
    antes = float(tabla.at[nombre, a])
    cambio = f" ({delta.iloc[0] / antes * 100:+.0f}%)" if antes else ""
    mes = format_month_year(b.to_timestamp(), full=True)
    return nombre, t(
        "Abre en <b>{nombre}</b>: el que más cayó en {mes}, {diferencia}{cambio}. "
        "Puedes elegir cualquier otro en la lista.",
        nombre=html.escape(nombre), mes=mes.lower() if idioma() == "es" else mes, diferencia=_fmt(delta.iloc[0]), cambio=cambio,
    )


def _mes_corto(periodo) -> str:
    from core.idioma import mes_y_anio
    p = pd.Period(periodo, freq="M")
    return mes_y_anio(p)


def _datos_caso(data, schema, person_col, selected, rows, primary, noun, por_que, metrics, sem) -> dict:
    """Todo lo que dibuja «Seguimiento de un caso» en JavaScript (ui/web/caso.*),
    en texto plano. Las referencias (promedio, puesto, participación) se
    calculan sobre TODO el grupo visible, no sobre una selección."""
    from core.seguimiento import observaciones
    from core.diagnostics import _fmt  # el formato de Qué atacar y Canales (1 decimal), no el local de 2
    clave = data[person_col].astype(str).str.strip()
    otros = sorted(clave.replace("", pd.NA).dropna().unique())
    n_grupo = len(otros)
    from core.gramatica import plural
    sustantivo = t(noun).capitalize()
    entidades = plural(noun) if idioma() == "en" and noun != "código" else t(
        "códigos",
    ) if noun == "código" else f"{noun}s"
    articulo = "las" if noun == "persona" else "los"  # idioma: no
    grupo = t("promedio de {grupo}", grupo=f"{articulo} {n_grupo}" if idioma() == "es" else f"all {n_grupo}")
    additive = bool(primary) and sem.get(primary) in ADDITIVE
    etiqueta_m = _label(schema, primary) if primary else ""
    fechas = [d for d in schema.get("dates", []) if d in data.columns]

    # Lo que lo describe: columnas con un solo valor para él (su región, su canal…).
    etiquetas = []
    for c in dimension_candidates(data, schema):
        if c == person_col or c not in rows.columns:
            continue
        vals = rows[c].dropna().astype(str).str.strip().replace("", pd.NA).dropna()
        if vals.empty:
            continue
        if vals.nunique() == 1:
            # Sin repetir el nombre («Nombre: Carolina» de Carolina Cardona Molina).
            if vals.iloc[0].lower() not in str(selected).lower():
                etiquetas.append({"k": _label(schema, c), "v": vals.iloc[0]})
        elif vals.nunique() <= 6:
            top = vals.value_counts()
            etiquetas.append({"k": _label(schema, c), "v": f"{top.index[0]} ({top.iloc[0] / len(vals) * 100:.0f}%)"})
        if len(etiquetas) >= 4:
            break

    datos = {"nombre": str(selected), "sustantivo": sustantivo, "registros": miles(len(rows)),
             "por_que": re.sub(r"<[^>]+>", "", por_que or ""), "etiquetas": etiquetas,
             "grupo_lbl": grupo, "estado": t("Caso seleccionado"), "tono": "neutral"}
    if primary and person_col in data.columns:
        from core.contexto import metas_de, real_y_meta
        from core.explorador import columna_fecha
        from core.diagnostics import _periodo_parcial
        fecha = columna_fecha(data, schema)
        metas, _ = metas_de(data, schema, primary)
        if metas is not None and fecha and person_col in metas.columns and len(metas):
            periodos = pd.to_datetime(data[fecha], errors="coerce").dt.to_period("M")
            disponibles = sorted(set(periodos.dropna()) & set(metas["_mes"].dropna()))
            if disponibles:
                ultimo_mes = disponibles[-1]
                info = real_y_meta(data, schema, primary, person_col, meses=[ultimo_mes])
                clave_caso = str(selected).strip().casefold()
                if info is not None:
                    clave_meta = info["meta"].index.to_series().astype(str).str.strip().str.casefold()
                    coincidencias = info["meta"][clave_meta == clave_caso]
                    if len(coincidencias):
                        meta_caso = float(coincidencias.iloc[0])
                        real_caso = float(info["real"].reindex(coincidencias.index).iloc[0])
                    else:
                        meta_caso = real_caso = None
                else:
                    mes_meta = metas[(metas["_mes"] == ultimo_mes)
                                     & metas[person_col].astype(str).str.strip().str.casefold().eq(clave_caso)]
                    meta_caso = float(pd.to_numeric(mes_meta["Meta"], errors="coerce").sum()) if len(mes_meta) else None
                    filas_mes = periodos == ultimo_mes
                    filas_caso = filas_mes & clave.eq(str(selected).strip())
                    real_caso = float(numeric_series(data.loc[filas_caso, primary]).sum()) if meta_caso else None
                if meta_caso and real_caso is not None:
                    cumplimiento = real_caso / meta_caso
                    parcial = _periodo_parcial(data, fecha) and ultimo_mes == periodos.max()
                    ref = 1.0
                    if parcial:
                        from core.como_vamos import como_vamos
                        cv = como_vamos(data, fecha, primary, metas, person_col)
                        if cv:
                            ref = float(cv["ritmo"]["parte"])
                    datos["cumplimiento"] = {
                        "valor": cumplimiento, "ref": ref,
                        "texto": pct(cumplimiento * 100, 0),
                        "sub": (t("de su meta · lo normal hoy {parte}", parte=pct(ref * 100, 0))
                                if parcial else t("de su meta")),
                    }
    kpis = []
    cambio = None
    if primary:
        valores = numeric_series(data[primary])
        por_entidad = (valores.groupby(clave).sum(min_count=1) if additive else valores.groupby(clave).mean()).dropna()
        s = numeric_series(rows[primary]).dropna()
        propio = float(s.sum()) if additive else (float(s.mean()) if len(s) else None)
        promedio = float(por_entidad.mean()) if len(por_entidad) else None

        # Mes a mes: él contra el promedio del grupo.
        serie = []
        if fechas:
            periodos = pd.to_datetime(data[fechas[0]], errors="coerce").dt.to_period("M")
            tabla = pd.DataFrame({"q": clave, "p": periodos, "v": valores}).dropna(subset=["p"])
            mensual = (tabla.groupby(["p", "q"])["v"].sum(min_count=1) if additive
                       else tabla.groupby(["p", "q"])["v"].mean()).dropna()
            grupo = mensual.groupby(level=0).mean()
            suyo = mensual.xs(str(selected).strip(), level=1) if str(selected).strip() in mensual.index.get_level_values(1) else pd.Series(dtype=float)
            # El mes a medias se muestra (rayado no: aquí va aparte en la lectura) pero no cuenta para «mejor/peor mes»
            # ni para el cambio del último mes: 18 días de noviembre no son una caída.
            from core.diagnostics import _periodo_parcial
            a_medias = (sorted(periodos.dropna().unique())[-1]
                        if periodos.dropna().nunique() >= 3 and _periodo_parcial(data, fechas[0]) else None)
            completos = suyo.drop(a_medias) if a_medias is not None and a_medias in suyo.index else suyo
            for p in sorted(suyo.index)[-12:]:
                g = grupo.get(p)
                serie.append({"m": _mes_corto(p), "v": float(suyo[p]), "t": _fmt(float(suyo[p])),
                              "g": float(g) if g is not None and pd.notna(g) else None,
                              "gt": _fmt(float(g)) if g is not None and pd.notna(g) else ""})
            if len(completos) >= 2:
                a, b = completos.sort_index().iloc[-2], completos.sort_index().iloc[-1]
                cambio = (b - a) / abs(a) * 100 if a else None
                mejor_p, peor_p = completos.idxmax(), completos.idxmin()
                kpis.append({"clave": "mejor", "etiqueta": t(
                    "Su mejor mes",
                ), "valor": _fmt(float(completos.max())),
                             "detalle": _mes_corto(mejor_p), "tono": "positive"})
                kpis.append({"clave": "peor", "etiqueta": t(
                    "Su peor mes",
                ), "valor": _fmt(float(completos.min())),
                             "detalle": _mes_corto(peor_p), "tono": "negative"})
                datos["mes_cambio"] = _mes_corto(completos.sort_index().index[-1])
            if a_medias is not None:
                datos["a_medias"] = _mes_corto(a_medias)
        datos["serie"] = serie
        ultimo = datos.get("mes_cambio") or (serie[-1]["m"] if serie else "")
        operacion = t("total") if additive else t("promedio")
        datos["cifra"] = {"etiqueta": f"{etiqueta_m} · {operacion}", "valor": _fmt(propio),
                          "detalle": (t(
                              "{cambio} en {mes}",
                              cambio=f"{cambio:+.1f}%",
                              mes=ultimo,
                          ) if cambio is not None else None),
                          "tono": "neutral" if cambio is None else ("positive" if cambio >= 0 else "negative")}
        vs = (propio - promedio) / abs(promedio) * 100 if (propio is not None and promedio) else None
        kpis.insert(0, {"clave": "total", "etiqueta": t(
            "{metrica} total",
            metrica=etiqueta_m,
        ) if additive else t(
            "{metrica} promedio",
            metrica=etiqueta_m,
        ),
                        "valor": _fmt(propio), "detalle": t(
                            "{cantidad} registros",
                            cantidad=miles(len(rows)),
                        ), "tono": "neutral"})
        if vs is not None:
            kpis.insert(1, {"clave": "vs", "etiqueta": t(
                "Frente al {grupo}",
                grupo=datos['grupo_lbl'],
            ), "valor": f"{vs:+.0f}%",
                            "detalle": t(
                                "promedio: {valor}",
                                valor=_fmt(promedio),
                            ), "tono": "positive" if vs >= 0 else "negative"})
        if additive and por_entidad.sum():
            peso = propio / por_entidad.sum() * 100
            kpis.append({"clave": "peso", "etiqueta": t("Participación en el total"),
                         "valor": f"{peso:.1f}%" if peso >= 0.1 or peso == 0 else "< 0.1%",
                         "detalle": t(
                             "del total de {grupo}",
                             grupo=f"{articulo} {n_grupo}" if idioma() == "es" else f"all {n_grupo}",
                         ), "tono": "neutral"})

        # Su puesto entre todos, sobre el grupo completo.
        if propio is not None and len(por_entidad) >= 2:
            orden = por_entidad.sort_values(ascending=False)
            posicion = int((orden > propio).sum()) + 1
            lo, hi = float(orden.min()), float(orden.max())
            ancho = (hi - lo) or 1
            pos = lambda v: round((v - lo) / ancho * 100, 1)  # noqa: E731
            arriba = posicion / len(orden) * 100
            datos["puesto"] = {
                "posicion": posicion, "total": len(orden), "nombre": str(selected), "x": pos(propio),
                "medida": t("en {metrica}", metrica=etiqueta_m),
                "prom_x": pos(promedio) if promedio is not None else None,
                # Una muestra pareja de TODO el grupo (no los primeros 300: con
                # 2.878 personas los puntos se amontonaban en un extremo).
                "puntos": [pos(float(v)) for v in orden.values[::max(1, -(-len(orden) // 300))]],
                "min_lbl": _fmt(lo), "max_lbl": _fmt(hi),
                "percentil": f"Top {max(1, round(arriba))}%" if arriba <= 50 else t("Mitad baja"),
                "percentil_lbl": t(
                    "del grupo",
                ) if arriba <= 50 else t(
                    "{cantidad} {entidades} debajo",
                    cantidad=len(orden) - posicion,
                    entidades=entidades,
                ),
                "texto": t(
                    "Medido por {metrica} ({operacion}) entre {grupo} visibles. Cada punto es uno; "
                    "el resaltado es {nombre}.",
                    metrica=etiqueta_m, operacion=operacion, nombre=selected,
                    grupo=(f"{articulo} {len(orden)} {entidades}" if idioma() == "es"
                           else f"{len(orden)} {entidades}"),
                ),
            }
        if cambio is not None:
            datos["estado"], datos["tono"] = ((t("Va mejor"), "positive") if cambio > 1 else
                                              (t("Requiere atención"), "negative") if cambio < -1 else (t("Estable"), "neutral"))
        elif vs is not None:
            datos["estado"], datos["tono"] = (t("Sobre el promedio"), "positive") if vs >= 0 else (t("Bajo el promedio"), "negative")
    else:
        datos["cifra"] = {"etiqueta": t(
            "Registros",
        ), "valor": miles(len(rows)), "detalle": None, "tono": "neutral"}
    kpis.append({"clave": "registros", "etiqueta": t("Registros relacionados"), "valor": miles(len(rows)),
                 "detalle": t("de {cantidad} visibles", cantidad=miles(len(data))), "tono": "neutral"})
    datos["kpis"] = kpis[:6]

    try:
        hallazgos = observaciones(data, schema, person_col, selected, primary)
    except Exception:
        hallazgos = []
    datos["alertas"] = [{
        "titulo": str(h.get("title", "")), "texto": str(h.get("finding", "")), "tipo": h.get("kind", "info"),
        "accion": str(h.get("action") or ""),
        "evidencia": [{"n": str(e.get("nombre", "")), "v": str(e.get("valor", "")), "d": str(e.get("detalle") or "")}
                      for e in (h.get("evidence") or [])[:3] if isinstance(e, dict)],
    } for h in hallazgos[:6]]

    # Desglose por la dimensión que más dice (producto, categoría, canal…).
    prioridades = {"product": 0, "category": 1, "channel": 2, "brand": 3, "segment": 4, "city": 5, "region": 6, "status": 7}
    candidatas = []
    for c, tipo in sem.items():
        if c in rows.columns and c != person_col and tipo in prioridades:
            n = rows[c].dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique()
            if 1 < n <= 30:
                candidatas.append((prioridades[tipo], c))
    if candidatas and primary:
        dim = sorted(candidatas)[0][1]
        z = pd.DataFrame({"d": rows[dim].fillna("Sin dato").astype(str).str.strip().replace("", "Sin dato"),
                          "v": numeric_series(rows[primary])}).dropna()
        agg = (z.groupby("d")["v"].sum() if additive else z.groupby("d")["v"].mean()).sort_values(ascending=False).head(10)
        if len(agg):
            tope = float(agg.abs().max()) or 1
            total = float(agg.sum()) if additive else None
            datos["desglose"] = {
                "dimension": _label(schema, dim),
                "texto": t(
                    "{nombre} es lo que más pesa en su resultado: {valor}.",
                    nombre=agg.index[0],
                    valor=_fmt(float(agg.iloc[0])),
                ),
                "filas": [{"n": str(k), "t": _fmt(float(v)), "ancho": round(abs(float(v)) / tope * 100, 1),
                           "p": f"{float(v) / total * 100:.0f}%" if total else ""} for k, v in agg.items()],
            }

    ficha = []
    for c in rows.columns:
        if str(c).startswith("__") or str(c).startswith("_geo_") or c == person_col:
            continue
        s = rows[c]
        if c in schema.get("dates", []):
            dt = pd.to_datetime(s, errors="coerce").dropna()
            if dt.empty:
                valor = t("Sin fecha válida")
            elif idioma() == "en":
                valor = f"{fecha_larga(dt.min())} → {fecha_larga(dt.max())}"
            else:
                valor = f"{dt.min():%d/%m/%Y} → {dt.max():%d/%m/%Y}"
        elif c in metrics:
            ns = numeric_series(s).dropna()
            valor = t(
                "mín {minimo} · prom {promedio} · máx {maximo}",
                minimo=_fmt(ns.min()),
                promedio=_fmt(ns.mean()),
                maximo=_fmt(ns.max()),
            ) if len(ns) else t("Sin valor numérico")
        else:
            vals = s.dropna().astype(str).str.strip().replace("", pd.NA).dropna().drop_duplicates().tolist()
            valor = ", ".join(vals[:6]) if vals else t("Sin dato")
            if len(vals) > 6:
                valor += t(" · +{cantidad} más", cantidad=len(vals) - 6)
        ficha.append({"campo": _label(schema, c), "valor": valor})
    datos["ficha"] = ficha
    return datos


def _render_caso(datos: dict, hueco) -> None:
    """Un caso con la plantilla de lectura: conclusión (su estado, contra el promedio del grupo COMPLETO y su
    puesto), cifras, mes a mes contra el grupo, alertas y qué pesa en su resultado."""
    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    tono = {"positive": "bien", "negative": "mal", "neutral": "neutro", "warning": "alerta"}
    vs = next((k for k in datos.get("kpis") or [] if k["clave"] == "vs"), None)
    puesto = datos.get("puesto")
    cumplimiento = datos.get("cumplimiento")
    if cumplimiento:
        # Con meta, el estado se juzga contra SU meta (contexto, no tamaño): bajar frente al mes anterior
        # o estar bajo el promedio no es «ir mal» si va al día con lo que le toca.
        relacion = cumplimiento["valor"] / cumplimiento["ref"] if cumplimiento["ref"] else 1.0
        datos = dict(datos)
        datos["estado"], datos["tono"] = ((t("Va al día con su meta"), "positive") if relacion >= 1 else
                                          (t("Cerca de su meta"), "warning") if relacion >= 0.9 else
                                          (t("Atrasado frente a su meta"), "negative"))
    partes = [f"**{datos['nombre']}**: {datos['estado'].lower()}"]
    if cumplimiento:
        partes[0] += f" ({cumplimiento['texto']} {cumplimiento['sub']})"
    if vs:
        partes.append(t("{valor} frente al {grupo}", valor=vs['valor'], grupo=datos['grupo_lbl']))
    if puesto:
        posicion = t("{puesto}.º de {total}", puesto=puesto["posicion"], total=puesto["total"])
        partes.append(f"{posicion} {puesto['medida']}")
    titular = "; ".join(partes) + "."
    etiquetas = " · ".join(f"{e['k']}: {e['v']}" for e in datos.get("etiquetas") or [])
    texto = " ".join(x for x in (datos.get("por_que") or "", etiquetas, t(
        "{cantidad} registros.",
        cantidad=datos['registros'],
    )) if x)
    lado = (P.medidor(cumplimiento["valor"], cumplimiento["ref"] if cumplimiento["ref"] != 1.0 else None, cumplimiento["texto"], cumplimiento["sub"])
            if cumplimiento else P.numero(t(
                "{puesto}.º",
                puesto=puesto["posicion"],
            ), t(
                "de {total}",
                total=puesto["total"],
            )) if puesto else "")
    hueco.markdown(P.conclusion(t("Seguimiento · {entidad}", entidad=datos['sustantivo']), titular, texto,
                                tono.get(datos.get("tono"), "neutro"), lado_html=lado), unsafe_allow_html=True)
    st.markdown(P.cifras([{"etiqueta": k["etiqueta"], "valor": k["valor"], "nota": k.get("detalle") or "",
                           "tono": tono.get(k.get("tono"), "")} for k in datos.get("kpis") or []]),
                unsafe_allow_html=True)
    tarjetas = []
    serie = datos.get("serie") or []
    if len(serie) >= 2:
        meses = [{"mes": x["m"], "valor": x["v"], "valor_txt": x["t"], "parcial": x["m"] == datos.get("a_medias"),
                  "meta": x.get("g")} for x in serie]
        ultimo = serie[-1]
        lectura = [t(
            "En {mes}: **{valor}** contra {grupo} del {referencia}.",
            mes=ultimo['m'],
            valor=ultimo['t'],
            grupo=ultimo['gt'],
            referencia=datos['grupo_lbl'],
        )
                   if ultimo.get("gt") else t("En {mes}: **{valor}**.", mes=ultimo['m'], valor=ultimo['t'])]
        if datos.get("a_medias"):
            lectura.append(t(
                "{mes} va a medias (punto hueco): no cuenta para el cambio ni para su mejor o peor mes.",
                mes=datos['a_medias'].capitalize(),
            ))
        tarjetas.append(P.tarjeta(t("Mes a mes, contra el grupo"), G.columnas_meses(meses, _fmt_corto),
                                  sub=t(
                                      "la raya de cada mes es el {grupo}",
                                      grupo=datos['grupo_lbl'],
                                  ), ancha=True, lectura=lectura))
    if datos.get("alertas"):
        rotulos = {"negative": t("Atención"), "warning": t("Ojo"), "positive": t("Va bien")}
        items = [{"chip": rotulos.get(a["tipo"], "Info"),
                  "titulo": a["titulo"], "texto": a["texto"] + (t(
                      " **Qué hacer:** {accion}",
                      accion=a['accion'],
                  ) if a.get("accion") else ""),
                  "tono": {"negative": "mal", "warning": "alerta", "positive": "bien"}.get(a["tipo"], "info")}
                 for a in datos["alertas"]]
        tarjetas.append(P.tarjeta(t("Lo que hay que mirar"), P.items(items), sub=t("comparado con el resto del grupo")))
    if puesto:
        tarjetas.append(P.tarjeta(t("Su puesto entre todos"), G.que_dice([
            t("**{posicion}** {medida} · {percentil} {grupo}.", posicion=posicion, medida=puesto["medida"],
              percentil=puesto["percentil"], grupo=puesto["percentil_lbl"]),
            t(
                "Del más bajo ({minimo}) al más alto ({maximo}).",
                minimo=puesto['min_lbl'],
                maximo=puesto['max_lbl'],
            ), puesto["texto"]])))
    d = datos.get("desglose")
    if d:
        filas = [{"nombre": f["n"], "valor": f["t"], "w": f["ancho"], "tono": "", "nota": f.get("p") or ""}
                 for f in d["filas"]]
        tarjetas.append(P.tarjeta(t(
            "Qué pesa en su resultado · por {dimension}",
            dimension=d['dimension'],
        ), G.barras_h(filas),
                                  lectura=[d["texto"]]))
    P.grilla(tarjetas)


def _fmt_corto(v) -> str:
    from core.diagnostics import _fmt as fmt
    return fmt(v)


def _pdf_ficha_caso(data, schema, dashboard, person_col, selected, primary, compromisos):
    from core import ficha_persona
    from core.explorador import columna_fecha
    from core.resumen_dia import metas_disponibles
    from ui.report_pdf import build_pdf_ficha
    fecha = columna_fecha(data, schema)
    metas = metas_disponibles(data, schema, primary, fecha)[0] if fecha else None
    ficha = ficha_persona.datos_ficha(
        data, schema, dashboard or {}, metas, person_col, selected, primary, compromisos=compromisos,
    )
    return build_pdf_ficha(ficha) if ficha else None


def render_person_profile(df, schema, dashboard=None):
    """Perfil universal de UNA entidad: todo lo que el archivo puede decir
    legítimamente sobre ella. La entidad es una persona cuando el archivo
    tiene nombres, o un código (de local, de punto, de funcionario...)
    cuando no — ver resolve_entity()."""
    entity = resolve_entity(df, schema)
    if not entity:
        st.info(t(
            "Este Excel no contiene una persona ni un código identificable para construir un perfil "
            "individual.",
        ))
        return
    person_col, noun = entity["column"], entity["noun"]

    # Si hay varias columnas que podrían ser la entidad (p. ej. código de
    # local y cédula), se deja cambiar: la detección acierta sola en la
    # mayoría de los casos, pero cuando no, el usuario corrige en un clic
    # en vez de quedarse sin la herramienta.
    candidates = entity.get("candidates") or []
    if len(candidates) > 1:
        options = [c["column"] for c in candidates]
        picked = st.selectbox(
            t("Analizar por"), options, index=0, key="profile_entity_column_v54",
            help=t(
                "Columna que identifica al sujeto del análisis. Se eligió automáticamente por el formato "
                "de sus valores y por las columnas que describe.",
            ),
        )
        if picked != person_col:
            person_col = picked
        entity["detected"] = next((c for c in candidates if c["column"] == person_col), entity.get("detected"))

    data = _apply_current_filters(df)
    if person_col not in data.columns:
        st.info(t("La columna seleccionada no está disponible con los filtros actuales."))
        return
    names = sorted(data[person_col].dropna().astype(str).str.strip().replace("", pd.NA).dropna().unique(), key=str.casefold)
    if not names:
        st.info(t("No hay valores de {entidad} disponibles con los filtros actuales.", entidad=t(noun)))
        return

    subtitle = (t("Selecciona una persona y revisa todo lo que el Excel permite conocer sobre ella.")
                if noun == "persona" else
                t("Selecciona un {entidad} y revisa todo lo que el Excel permite conocer sobre él, "
                  "con sus alertas y su comparación contra el resto.", entidad=t(noun)))
    from ui.components import plantilla as P
    P.estilos()
    # La conclusión va arriba, aunque dependa del caso que se elige abajo.
    hueco_conclusion = st.empty()
    titular = (t("Elige una persona para ver todo lo que el archivo dice de ella.") if noun == "persona" else
               t("Elige un {entidad} para ver todo lo que el archivo dice de él.", entidad=t(noun)))
    hueco_conclusion.markdown(P.conclusion(t("Seguimiento de un caso"), titular, subtitle, "neutro"),
                              unsafe_allow_html=True)

    # Cuando la entidad se dedujo de los datos (no es un nombre evidente),
    # se explica en qué se basó: nadie debería preguntarse de dónde salió
    # que "Ref" es el código del archivo.
    detected = entity.get("detected")
    if detected:
        st.caption(t(
            "Entidad detectada automáticamente · {detalle}",
            detalle=describe_entity(detected).replace("**", ""),
        ))

    metrica_principal = (dashboard or {}).get("primary_metric") if isinstance(dashboard, dict) else None
    sugerido, por_que = _caso_que_pide_atencion(data, schema, person_col, metrica_principal)
    selected = st.selectbox(
        t("Buscar y seleccionar {entidad}", entidad=t("nombre completo") if noun == "persona" else t(noun)),
        names, key="profile_person_selector_inline", placeholder=t("Escribe para buscar…"),
        index=names.index(sugerido) if sugerido in names else 0,
    )
    rows = data[data[person_col].astype(str).str.strip().eq(str(selected).strip())].copy()
    if rows.empty:
        return

    sem = semantic_map(schema)
    # Qué métricas existen se decide con el archivo completo (respetando los
    # filtros globales), no con el subconjunto de esta persona: si alguien
    # tiene pocos registros, sus valores podrían parecer un código/ID por
    # casualidad y ocultar una métrica que sí es válida para todos los demás.
    metrics = [m for m in metric_candidates(data, schema) if m in rows.columns]
    primary = metrics[0] if metrics else None
    preferred = [m for m in metrics if sem.get(m) in {"revenue", "profit", "quantity", "sales", "price", "rating"}]
    if preferred:
        primary = preferred[0]

    # El caso con la plantilla de lectura (los mismos datos que dibujaba la pantalla en JavaScript).
    por_que_caso = por_que if selected == sugerido else ""
    fecha_firma = next(iter(schema.get("dates", []) or []), None)
    from ui import cache_datos as CD
    clave_caso = CD.firma(data, schema, primary, fecha_firma, person_col, selected, noun, por_que_caso,
                          tuple(metrics))
    argumentos = (data, schema, person_col, selected, rows, primary, noun, por_que_caso, metrics, sem)
    datos = CD.calculo(clave_caso, _datos_caso, argumentos)
    _render_caso(datos, hueco_conclusion)
    if noun == "persona" and primary:
        from ui import memoria
        compromisos = memoria.memoria().get("compromisos") or []
        firma_memoria = CD.firma_registros(compromisos)
        from ui.components.colores import color_elegido, informe_en_color
        color_pdf = color_elegido()  # el «Color del panel»: en la clave, para no servir la ficha en otro color
        with informe_en_color(color_pdf):
            clave_pdf = CD.firma(data, schema, primary, fecha_firma, person_col, selected,
                                 "ficha", firma_memoria, color_pdf)
            pdf = CD.calculo(clave_pdf, _pdf_ficha_caso,
                             (data, schema, dashboard or {}, person_col, selected, primary, compromisos))
        if pdf:
            nombre_ficha = re.sub(r"[^A-Za-z0-9_-]+", "_", str(selected)).strip("_")
            st.download_button(
                t("📇 Descargar ficha para la reunión (PDF)"), pdf,
                file_name=t("ficha_{persona}.pdf", persona=nombre_ficha),
                mime="application/pdf", key="caso_ficha_pdf",
            )
    _render_otras_hojas(person_col, selected, noun)
    with P.detalle(t("📋 Su ficha y los {cantidad} registros originales", cantidad=miles(len(rows)))):
        if datos.get("ficha"):
            st.dataframe(pd.DataFrame(datos["ficha"]), width="stretch", hide_index=True,
                         column_config={"campo": t("Campo"), "valor": t("Valor")})
        visible = [c for c in rows.columns if not str(c).startswith("__") and not str(c).startswith("_geo_")]
        st.dataframe(rows[visible].head(500), width="stretch", hide_index=True)
        if len(rows) > 500:
            st.caption(t("Mostrando 500 de {cantidad} registros relacionados.", cantidad=miles(len(rows))))
