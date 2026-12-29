"""La información ordenada por grupos: Región › Supervisor › Asesor, con subtotales.

Un gerente no lee una lista plana de 300 asesores: lee su región, después los
supervisores de esa región y, si hace falta, los asesores de cada uno. Este
módulo arma esa lectura para cualquier archivo:

1. **Los niveles** (`niveles`): se buscan solos en los VALORES. Una columna está
   dentro de otra cuando cada uno de sus valores pertenece a un solo valor de
   la otra (cada asesor a un supervisor, cada supervisor a una región; se tolera
   un 5 % de excepciones, como en `core/profundo._padres`). Dos columnas que son
   la misma con otro nombre (Región ↔ Jefe de zona) cuentan una vez. Si el
   archivo no trae una jerarquía, se agrupa por las dos dimensiones más útiles
   (Canal › Región): también se lee mejor agrupado que plano.
2. **La tabla** (`por_grupos`): una fila por grupo y subgrupo, en orden (cada
   grupo seguido de sus miembros, del mayor al menor), con el mes, el mes
   anterior, el año pasado, el año corrido, la meta si existe, la participación
   dentro de su grupo y en el total, la posición entre sus hermanos y una
   lectura («cae más que su grupo», «sostiene a su grupo», «sin registros este
   mes», «bajo la meta»).

Mismos meses que el análisis a fondo (`core/profundo._contexto`: si el último
mes está a medias se analiza el anterior completo y el que va a medias se
muestra aparte). La referencia de cada miembro es SU grupo completo, no una
selección. Sin Streamlit.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from .como_vamos import UMBRAL_CERCA
from .diagnostics import METRICA_CONTEO
from .performance import columna_meta
from .idioma import mes_corto, mes_largo, t
from .profundo import _contexto, _dimensiones, _es_suma, _jerarquia, _limpio, _metrica_principal, _txt_mes

MAX_MIEMBROS = 500          # un nivel con más valores no se lee agrupado (son registros, no grupos)
UMBRAL_GRUPO = 0.10         # 10 puntos de diferencia con su grupo = se aparta


def cadenas(df: pd.DataFrame, schema: dict, metrica=None, max_niveles: int = 3, max_cadenas: int = 2) -> list[dict]:
    """Las agrupaciones del archivo, la más útil primero: [{"niveles", "anidada", "alias"}].

    Cada cadena va de lo general a lo detallado y no comparte columnas con las otras
    (Región › Asesor y, aparte, Categoría › Producto). Entre dos cadenas igual de largas
    gana la que empieza por la dimensión más útil del análisis (zonas y personas antes que
    productos: el orden de `core/profundo._dimensiones`). `alias`: {columna: la columna que
    es la misma con otro nombre} (Región ↔ Supervisor), para nombrar «Norte · Ana Toro»."""
    metrica = _metrica_principal(df, schema, metrica, None) or METRICA_CONTEO
    grupos = {d: _limpio(df[d]) for d in _dimensiones(df, schema, metrica)}
    tam = {d: grupo.nunique() for d, grupo in grupos.items()}
    dims = [d for d, n in tam.items() if 2 <= n <= MAX_MIEMBROS]
    if not dims:
        return []
    jer = _jerarquia(df, dims, grupos)
    alias = {queda: repetida for repetida, queda in jer["alias"].items()}
    dims = [d for d in dims if d not in jer["alias"]]
    orden = {d: i for i, d in enumerate(dims)}
    candidatas = []
    for inicio in dims:
        cadena = [inicio]
        while len(cadena) < max_niveles:
            ultimo = cadena[-1]
            hijos = [d for d in dims if d not in cadena and tam[d] > tam[ultimo] and (d, ultimo) in jer["padres"]]
            if not hijos:
                break
            # El hijo más cercano (el que menos miembros tiene): Región › Supervisor, no Región › PDV.
            cadena.append(min(hijos, key=lambda d: (tam[d], orden[d])))
        if len(cadena) >= 2:
            candidatas.append(cadena)
    candidatas.sort(key=lambda c: (-len(c), orden[c[0]]))
    salida, usadas = [], set()
    for c in candidatas:
        if usadas & set(c):
            continue
        salida.append({"niveles": c, "anidada": True, "alias": {d: alias[d] for d in c if d in alias}})
        usadas |= set(c)
        if len(salida) >= max_cadenas:
            break
    if not salida:
        # Sin jerarquía: las dos más útiles, la de menos valores arriba (Canal › Región).
        dos = sorted(dims[:4], key=lambda d: tam[d])[:2]
        if len(dos) == 2:
            salida.append({"niveles": dos, "anidada": False, "alias": {d: alias[d] for d in dos if d in alias}})
    return salida


def niveles(df: pd.DataFrame, schema: dict, metrica=None, max_niveles: int = 3) -> tuple[list, bool]:
    """(columnas de la agrupación más útil, de lo general a lo detallado; True si están una dentro de otra)."""
    c = cadenas(df, schema, metrica, max_niveles, 1)
    return (c[0]["niveles"], c[0]["anidada"]) if c else ([], False)


def _var(a, b) -> Optional[float]:
    if a is None or b is None or pd.isna(a) or pd.isna(b) or not b:
        return None
    return float(a) / float(b) - 1


def _tabla_de_metas(df, schema, metrica, columnas, metas) -> Optional[pd.DataFrame]:
    """Las metas como una tabla (elemento, mes) → Meta. Las de otro archivo (`metas`, la forma de
    `core/resumen_dia.metas_disponibles`: columnas de dimensión + «_mes» + «Meta») o, si no
    hay, las de una columna de meta de la misma tabla, tomadas UNA vez por elemento y mes
    aunque se repitan en cada fila (`core/como_vamos.metas_de_tabla`)."""
    if metas is None and metrica != METRICA_CONTEO:
        from .como_vamos import metas_de_tabla
        from .explorador import columna_fecha
        meta_col = columna_meta(df, schema, metrica)
        fecha = columna_fecha(df, schema)
        if meta_col and fecha:
            dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                    | set(columnas)]
            metas, _como = metas_de_tabla(df, fecha, meta_col, dims)
    if metas is None or not len(metas) or "_mes" not in metas.columns or "Meta" not in metas.columns:
        return None
    mt = metas.copy()
    mt["_mes"] = pd.PeriodIndex(mt["_mes"].astype(str), freq="M")
    mt["Meta"] = pd.to_numeric(mt["Meta"], errors="coerce").astype("float64")
    mt = mt.dropna(subset=["Meta"])
    return mt if len(mt) else None


def por_grupos(df: pd.DataFrame, schema: dict, metrica=None, columnas: Optional[list] = None,
               alias: Optional[dict] = None, anidada: Optional[bool] = None,
               metas: Optional[pd.DataFrame] = None) -> Optional[dict]:
    """La tabla por grupos. None si no hay fecha con dos meses o no hay por qué agrupar.

    `metas`: las de otro archivo (`core/resumen_dia.metas_disponibles`); sin ellas se usa la
    columna de meta de la tabla, si la hay. Cada fila toma la meta de SUS elementos (la región,
    la suma de sus asesores); un nivel por el que la meta no está fijada (producto, si la meta es
    por asesor) queda sin meta en vez de repartirla a ojo.

    {"metrica", "niveles", "anidada", "suma", "meses": {"mes", "anterior", "anio_pasado", "en_curso", "anio"},
     "con_meta", "niveles_con_meta", "normal_hoy", "total": fila, "filas": [fila]} — cada fila: {"nivel",
     "nombre", "ruta", "mes", "anterior", "var", "anio_pasado", "var_aa", "acumulado", "acumulado_aa",
     "var_acum", "en_curso", "meta", "cumplimiento", "anio_real", "meta_anio", "cumpl_anio",
     "meta_en_curso", "cumpl_en_curso", "tono_en_curso", "part_grupo", "part_total", "posicion",
     "hermanos", "lectura", "tono"}."""
    if df is None or df.empty:
        return None
    from .sin_cruce import sin_actor
    df = sin_actor(df)
    metrica = _metrica_principal(df, schema, metrica, None) or METRICA_CONTEO
    if columnas is None:
        c = cadenas(df, schema, metrica, max_cadenas=1)
        if not c:
            return None
        columnas, anidada, alias = c[0]["niveles"], c[0]["anidada"], c[0]["alias"]
    alias = alias or {}
    anidada = bool(anidada)
    columnas = [c for c in columnas if c in df.columns]
    if not columnas:
        return None
    ctx = _contexto(df, schema, metrica)
    if ctx is None:
        return None
    if metrica == METRICA_CONTEO or metrica not in df.columns:
        valores, suma = pd.Series(1.0, index=df.index), True
    else:
        valores, suma = pd.to_numeric(df[metrica], errors="coerce"), _es_suma(df, schema, metrica)
    mt = _tabla_de_metas(df, schema, metrica, columnas, metas) if suma else None
    claves_meta = {c: _limpio(mt[c]) for c in columnas if mt is not None and c in mt.columns}
    niveles_con_meta = 0
    for c in columnas:
        if c not in claves_meta:
            break
        niveles_con_meta += 1
    periodo_curso = ctx["disponibles"][-1] if ctx["parcial"] else None
    meses_anio = [p for p in ctx["meses_anio"] if p <= ctx["mes_b"]]
    if mt is not None:
        # El año contra la meta, solo con los meses que tienen meta: ventas de enero sin meta de
        # enero inflarían el cumplimiento.
        con_meta_mes = set(mt["_mes"].unique())
        meses_anio = [p for p in meses_anio if p in con_meta_mes]

    meses = ctx["meses"]
    mascaras = {"mes": meses == ctx["mes_b"], "anterior": meses == ctx["mes_a"],
                "anio_pasado": (meses == ctx["mes_ly"]) if ctx["mes_ly"] is not None else None,
                "acumulado": meses.isin(ctx["meses_anio"]) if ctx["acumulado"] else None,
                "acumulado_aa": meses.isin(ctx["meses_anio_ant"]) if ctx["acumulado"] else None,
                "en_curso": (meses == ctx["disponibles"][-1]) if ctx["parcial"] else None,
                "anio_real": meses.isin(meses_anio)}
    grupos = {c: _limpio(df[c]) for c in columnas}
    # La columna que es la misma con otro nombre se dice al lado: «Norte · Ana Toro».
    otro_nombre = {}
    for c, otra in alias.items():
        if otra in df.columns:
            par = pd.DataFrame({"a": grupos[c], "b": _limpio(df[otra])}).dropna()
            otro_nombre[c] = par.groupby("a")["b"].agg(lambda x: x.value_counts().index[0]).to_dict()

    def _cifra(idx, clave):
        m = mascaras[clave]
        if m is None:
            return None
        s = valores[idx & m]
        if not s.notna().any():
            return 0.0 if clave in ("mes", "anterior", "en_curso") and suma else None
        return float(s.sum()) if suma else float(s.mean())

    # Hasta dónde llega el grupo de arriba en los datos (con filtros, la meta total es la de lo visible).
    arriba_visibles = set(grupos[columnas[0]].dropna().unique())

    def _meta(ruta, periodos) -> Optional[float]:
        if mt is None or len(ruta) > niveles_con_meta:
            return None
        sel = mt["_mes"].isin(periodos)
        if ruta:
            for c, k in zip(columnas, ruta):
                sel &= claves_meta[c] == k
        elif columnas[0] in claves_meta:
            sel &= claves_meta[columnas[0]].isin(arriba_visibles)
        v = float(mt.loc[sel, "Meta"].sum())
        return v if v > 0 else None

    def _fila(idx, nivel, nombre, ruta, padre=None, total=None, posicion=None, hermanos=None):
        f = {k: _cifra(idx, k) for k in ("mes", "anterior", "anio_pasado", "acumulado", "acumulado_aa", "en_curso",
                                         "anio_real")}
        f.update(nivel=nivel, nombre=nombre, ruta=ruta, posicion=posicion, hermanos=hermanos,
                 var=_var(f["mes"], f["anterior"]), var_aa=_var(f["mes"], f["anio_pasado"]),
                 var_acum=_var(f["acumulado"], f["acumulado_aa"]))
        f["meta"] = _meta(ruta, [ctx["mes_b"]])
        f["cumplimiento"] = (f["mes"] / f["meta"]) if f["meta"] and f["mes"] is not None else None
        f["meta_anio"] = _meta(ruta, meses_anio) if len(meses_anio) > 1 else None
        f["cumpl_anio"] = (f["anio_real"] / f["meta_anio"]) if f["meta_anio"] and f["anio_real"] is not None else None
        f["meta_en_curso"] = _meta(ruta, [periodo_curso]) if periodo_curso is not None else None
        f["cumpl_en_curso"] = ((f["en_curso"] or 0.0) / f["meta_en_curso"]) if f["meta_en_curso"] else None
        f["tono_en_curso"] = ""
        if f["cumpl_en_curso"] is not None and normal_hoy:
            f["tono_en_curso"] = ("bueno" if f["cumpl_en_curso"] >= normal_hoy else
                                  "medio" if f["cumpl_en_curso"] >= normal_hoy * UMBRAL_CERCA else "malo")
        # Arriba, «su grupo» es el total: esa parte ya está en `part_total`.
        f["part_grupo"] = (f["mes"] / padre["mes"]) if suma and padre and padre["mes"] and nivel > 0 else None
        f["part_total"] = (f["mes"] / total["mes"]) if suma and total and total["mes"] else None
        f["lectura"], f["tono"] = "", ""
        return f

    def _lectura_mes(f, padre):
        """La lectura del mes cerrado (el que se analiza)."""
        if f["anterior"] and not f["mes"]:
            return t("Sin registros este mes"), "malo"
        if f["cumplimiento"] is not None and f["cumplimiento"] < 0.95:
            return t("Bajo la meta ({parte})", parte=f"{f['cumplimiento']:.0%}"), "malo"
        if padre is not None and f["var"] is not None and padre["var"] is not None:
            dif = f["var"] - padre["var"]
            puntos = f"{dif * 100:+.0f}"
            if dif <= -UMBRAL_GRUPO:
                plantilla = ("Cae más que el total ({puntos} pts)" if f["nivel"] == 0
                             else "Cae más que su grupo ({puntos} pts)")
                return t(plantilla, puntos=puntos), "malo"
            if dif >= UMBRAL_GRUPO:
                plantilla = ("Crece más que el total ({puntos} pts)" if f["nivel"] == 0
                             else "Crece más que su grupo ({puntos} pts)")
                return t(plantilla, puntos=puntos), "bueno"
        if f["nivel"] == 0 and f["part_total"] is not None and f["part_total"] >= 0.5 and (f["hermanos"] or 0) >= 3:
            return t("Hace el {parte} del total", parte=f"{f['part_total']:.0%}"), "medio"
        if f["part_grupo"] is not None and f["part_grupo"] >= 0.5 and (f["hermanos"] or 0) >= 3:
            return t("Sostiene a su grupo ({parte})", parte=f"{f['part_grupo']:.0%}"), "medio"
        if f["cumplimiento"] is not None and f["cumplimiento"] >= 1:
            return t("Cumple la meta ({parte})", parte=f"{f['cumplimiento']:.0%}"), "bueno"
        return "", ""

    nombre_curso = mes_largo(periodo_curso.month) if periodo_curso is not None else ""
    nombre_mes = mes_largo(ctx["mes_b"].month)

    def _lectura(f, padre):
        """La del mes cerrado y, si el mes en curso va atrasado contra lo normal a esta altura,
        también eso: un mes cerrado que cumplió no debe tapar que el que va corriendo se quedó."""
        texto, tono = _lectura_mes(f, padre)
        if f.get("tono_en_curso") != "malo" or not normal_hoy:
            return texto, tono
        aviso = t("{mes} va atrasado: {parte} (lo normal hoy, {normal})",
                  mes=nombre_curso.capitalize(), parte=f"{f['cumpl_en_curso']:.0%}", normal=f"{normal_hoy:.0%}")
        if not texto:
            return aviso, "malo"
        return t("En {mes}, {lectura}. {aviso}", mes=nombre_mes,
                 lectura=texto[0].lower() + texto[1:], aviso=aviso), "malo"

    # Cuánto se debería llevar a esta altura del mes en curso: lo mismo que usa «📆 Avance del mes»
    # (cómo se llenaron los meses anteriores al mismo día), para que las dos cifras cuadren.
    normal_hoy = None
    if periodo_curso is not None and mt is not None:
        try:
            from .como_vamos import como_vamos
            cv = como_vamos(df, ctx["columna"], metrica, mt[mt["_mes"] == periodo_curso], None)
            normal_hoy = float(cv["ritmo"]["parte"]) if cv and cv["corte"]["parcial"] else None
        except Exception:
            normal_hoy = None

    todo = pd.Series(True, index=df.index)
    total = _fila(todo, -1, "Total", ())
    filas: list[dict] = []

    def _bajar(idx, nivel, ruta, padre):
        col = columnas[nivel]
        claves = grupos[col][idx].dropna().unique()
        hijos = []
        for k in claves:
            hijos.append((k, idx & (grupos[col] == k)))
        tamanos = [(k, i, _cifra(i, "mes") or 0.0) for k, i in hijos]
        tamanos.sort(key=lambda x: -x[2])
        for pos, (k, i, _) in enumerate(tamanos, start=1):
            if len(tamanos) == 1 and padre is not None and ruta and str(k) == ruta[-1]:
                # Hijo único con el mismo nombre que su grupo («(sin cruce)» dentro de «(sin cruce)»): no se repite.
                if nivel + 1 < len(columnas):
                    _bajar(i, nivel + 1, ruta, padre)
                continue
            otro = otro_nombre.get(col, {}).get(k)
            nombre = str(k) + (f" · {otro}" if otro and str(otro) != str(k) else "")
            f = _fila(i, nivel, nombre, ruta + (str(k),), padre, total, pos, len(tamanos))
            f["lectura"], f["tono"] = _lectura(f, padre if nivel > 0 else total)
            filas.append(f)
            if nivel + 1 < len(columnas):
                _bajar(i, nivel + 1, ruta + (str(k),), f)

    _bajar(todo, 0, (), total)
    # Lo que no tiene a quién atribuirse («(sin cruce)» con el maestro, o vacío) no es un grupo más: no tiene
    # puesto ni lectura, pero va en una fila aparte para que los subtotales sigan sumando el total.
    sin_asignar = todo & grupos[columnas[0]].isna()
    if sin_asignar.any() and (_cifra(sin_asignar, "mes") or _cifra(sin_asignar, "acumulado")):
        f = _fila(sin_asignar, 0, t("Sin asignar"), ("Sin asignar",), total, total)
        f["sin_asignar"] = True
        filas.append(f)

    def _txt(p):
        return _txt_mes(p) if p is not None else None
    return {"metrica": metrica, "niveles": columnas, "anidada": anidada, "alias": alias, "suma": suma,
            "con_meta": total["meta"] is not None,
            "niveles_con_meta": niveles_con_meta, "normal_hoy": normal_hoy,
            "meses": {"mes": _txt(ctx["mes_b"]), "anterior": _txt(ctx["mes_a"]), "anio_pasado": _txt(ctx["mes_ly"]),
                      "en_curso": _txt(ctx["disponibles"][-1]) if ctx["parcial"] else None,
                      "anio": str(ctx["mes_b"].year) if ctx["acumulado"] else None,
                      "anio_meta": (f"{mes_corto(meses_anio[0].month)}–{mes_corto(ctx['mes_b'].month)} "
                                    f"{ctx['mes_b'].year}") if len(meses_anio) > 1 else None},
            "total": total, "filas": filas}
