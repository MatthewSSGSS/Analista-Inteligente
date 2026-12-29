"""Geographic intelligence layer.

Turns city names into coordinates when latitude/longitude are not present,
then builds executive geographic indicators without changing source data.
Names are resolved with the bundled directory (core/lugares.py): nothing is ever
sent to an external service. Unresolved places are surfaced instead of being
silently guessed.
"""
from __future__ import annotations

from .gazetteer import buscar_lugar, columna_con_lugares
from .lugares import pais_dominante, ubicar_lugar, ubicar_pais
from .encabezados import AMBIGUOS_INGLES
from .idioma import aviso, idioma, t
from .semantic_engine import normalize_text

import re
from typing import Optional

import pandas as pd
import streamlit as st


def _norm(v) -> str:
    if pd.isna(v):
        return ""
    return re.sub(r"\s+", " ", str(v).strip())


def _pick_col(schema: dict, concept: str, df: pd.DataFrame) -> Optional[str]:
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("semantic_type") == concept and item.get("column") in df.columns:
            return item["column"]
    return None


def _header_pick(df: pd.DataFrame, aliases: set[str]) -> Optional[str]:
    normalized = {re.sub(r"[^a-z0-9]+", "", str(c).strip().lower()): c for c in df.columns}
    for alias in aliases:
        key = re.sub(r"[^a-z0-9]+", "", alias.lower())
        if key in normalized:
            return normalized[key]
    return None


def geo_columns(df: pd.DataFrame, schema: dict) -> dict:
    # Semantic detection has priority, but geography must also work with
    # ordinary Excel headers such as Ciudad, Región, País, Latitud and Longitud.
    # A semantic false-positive on a person field must never win over an exact
    # geographic header (e.g. "Apellido 1" must not become a city).
    name_field_re = re.compile(r"(^|\s)(nombre|nombres|apellido|apellidos|first name|last name|surname)(\s|$)", re.I)
    def safe_semantic(concept):
        candidate = _pick_col(schema, concept, df)
        return candidate if candidate and not name_field_re.search(str(candidate)) else None
    return {
        "city": safe_semantic("city") or _header_pick(df, {"ciudad", "city", "municipio", "localidad"}),
        "country": safe_semantic("country") or _header_pick(df, {"pais", "país", "country", "nacion", "nación"}),
        "region": safe_semantic("region") or _header_pick(df, {"region", "región", "departamento", "estado", "zona"}),
        "lat": safe_semantic("latitude") or _header_pick(df, {"lat", "latitud", "latitude"}),
        "lon": safe_semantic("longitude") or _header_pick(df, {"lon", "lng", "long", "longitud", "longitude"}),
    }



def _usable(df: pd.DataFrame, col) -> bool:
    if not col or col not in df.columns:
        return False
    s = df[col]
    return bool(s.notna().sum() and s.astype(str).str.strip().replace({"nan": "", "None": ""}).ne("").sum())


_PERSONA_RE = re.compile(r"(^|\s)(apellido|apellidos|nombre completo|full name|first name|last name|surname)(\s|$)", re.I)


def _columnas_de_persona(df: pd.DataFrame, schema: dict) -> set:
    """Columnas que describen personas, no lugares.

    Se excluyen de la búsqueda de lugares dentro del texto porque muchos
    apellidos colombianos son también municipios —Córdoba, Pereira— y ubicar
    a un cliente por su apellido sería peor que no ubicarlo.
    """
    persona = {c for c in df.columns if _PERSONA_RE.search(str(c))}
    geograficas = set(schema.get("geography") or ())
    persona.update(c for c in df.columns if c not in geograficas and normalize_text(c) in AMBIGUOS_INGLES)
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("semantic_type") in {"employee", "customer", "person", "name"} and item.get("column") in df.columns:
            persona.add(item["column"])
    full = schema.get("full_name") if isinstance(schema.get("full_name"), dict) else {}
    if full.get("column") in df.columns:
        persona.add(full["column"])
    return persona


@st.cache_data(show_spinner=False, max_entries=8, ttl=1800)
def _columna_con_lugares_cacheada(df: pd.DataFrame, excluir: tuple) -> tuple:
    # La búsqueda recorre todas las columnas de texto del archivo, así que se
    # cachea: `supports_georeferencing` se llama en cada rerun de Streamlit.
    return columna_con_lugares(df, excluir=set(excluir))


def modo_geografico(df: pd.DataFrame, schema: dict) -> tuple[str, dict]:
    """Cómo se puede ubicar este archivo, en orden de confianza.

    Coordenadas primero, luego columnas geográficas propias y, como último
    recurso, el lugar escrito dentro de un texto —el nombre del punto de
    venta, la sede, la dirección—. Ese último caso es el que antes se perdía.
    """
    cols = geo_columns(df, schema)

    # Direct coordinates: require at least one valid pair, not merely the
    # presence of columns named Lat/Long.
    if cols["lat"] and cols["lon"]:
        lat = pd.to_numeric(df[cols["lat"]], errors="coerce")
        lon = pd.to_numeric(df[cols["lon"]], errors="coerce")
        if bool((lat.between(-90, 90) & lon.between(-180, 180)).any()):
            return "coordinates", cols

    # A city is a strong geographic signal. Region/country are accepted too,
    # but only when the column actually has content.
    if _usable(df, cols["city"]):
        return "city", cols
    if _usable(df, cols["region"]):
        return "region", cols
    if _usable(df, cols["country"]):
        return "country", cols

    excluir = _columnas_de_persona(df, schema) | {c for c in cols.values() if c}
    columna, info = _columna_con_lugares_cacheada(df, tuple(sorted(str(c) for c in excluir)))
    if columna:
        cols = dict(cols, embedded=columna, embedded_info=info)
        return "embedded", cols

    return "none", cols


def supports_georeferencing(df: pd.DataFrame, schema: dict) -> tuple[bool, dict]:
    """Decide whether the workbook deserves a georeferencing section.

    Geography is an optional capability: ordinary catalogs, plans, shopping
    lists and reference tables must not receive an empty/useless map. The
    decision is based on actual geographic columns *and* usable values.
    """
    modo, cols = modo_geografico(df, schema)
    return modo != "none", {"mode": modo, "columns": cols}


# Tope de lugares distintos por archivo: más que eso no es una columna de ciudades.
MAX_LUGARES = 3000


@st.cache_data(show_spinner=False, max_entries=16, ttl=1800)
def enrich_geography(df: pd.DataFrame, schema: dict, max_places: int = MAX_LUGARES) -> tuple[pd.DataFrame, dict]:
    """Ubica cada fila y, si la vía habitual falla, lo intenta leyendo el texto.

    El rescate importa: una columna llamada "Zona" o "Región" que en realidad
    contiene nombres de puntos de venta se llevaba el camino de buscar el nombre
    —que no resuelve nada con esos textos— y el archivo terminaba sin mapa
    aunque cada fila dijera dónde está.
    """
    out, meta = _enriquecer(df, schema, max_places)
    if meta.get("mode") not in {"city_geocoding", "region_geocoding", "country_geocoding"}:
        return out, meta

    ubicadas = float((out["_geo_status"] == "ok").mean()) if len(out) else 0.0
    if ubicadas >= 0.25:
        return out, meta

    columna, info = columna_con_lugares(df, excluir=_columnas_de_persona(df, schema))
    if not columna:
        return out, meta
    rescate = df.copy()
    rescate["_geo_lat"] = pd.NA
    rescate["_geo_lon"] = pd.NA
    rescate["_geo_status"] = ""
    rescate["_geo_label"] = ""
    rescate, meta_rescate = _ubicar_desde_texto(rescate, columna, info)
    if float((rescate["_geo_status"] == "ok").mean()) <= ubicadas:
        return out, meta
    meta_rescate["rescued_from"] = meta.get("mode")
    return rescate, meta_rescate


def _asignar_ubicaciones(out: pd.DataFrame, columnas: list, resultados: dict) -> None:
    """Lleva a cada fila la ubicación ya resuelta de su lugar.

    `columnas`: la geográfica principal primero y luego su contexto (país, región), o None si
    el archivo no lo trae. `resultados` usa esas mismas claves limpias: el texto solo, o la
    tupla si hay contexto. Una fila sin lugar queda vacía y un lugar fuera del tope
    (`MAX_LUGARES`), en «limit». Antes se recorría con `iterrows` y `.at`: con 200 mil filas eran
    más de 15 segundos para repartir unas pocas ubicaciones."""
    claves = [out[c].map(_norm).tolist() if c else [""] * len(out) for c in columnas]
    nombres = claves[0]
    llaves = nombres if len(claves) == 1 else list(zip(*claves))
    vacio = {"status": ""}
    # Se resuelve por llave distinta: (estado, latitud, longitud, etiqueta).
    distintas = {}
    for nombre, llave in zip(nombres, llaves):
        if llave in distintas:
            continue
        r = (resultados.get(llave) or {"status": "limit"}) if nombre else vacio
        estado = r.get("status", "unresolved")
        # Cuando el lugar se leyó dentro de un texto compuesto, la etiqueta del mapa es el
        # municipio, no la frase entera: si no, cada punto sería su propio grupo y el mapa
        # dejaría de agrupar nada.
        distintas[llave] = ((estado, r.get("lat"), r.get("lon"), r.get("lugar") or nombre) if estado == "ok"
                            else (estado, pd.NA, pd.NA, ""))
    for i, columna in enumerate(("_geo_status", "_geo_lat", "_geo_lon", "_geo_label")):
        valores = [distintas[llave][i] for llave in llaves]
        out[columna] = pd.Series(valores, index=out.index, dtype="object")


def _enriquecer(df: pd.DataFrame, schema: dict, max_places: int = MAX_LUGARES) -> tuple[pd.DataFrame, dict]:
    """Return a copy with _geo_lat/_geo_lon/_geo_status.

    If coordinates already exist, they are used directly. If only city exists,
    its name is looked up in the bundled directory. Source columns are never modified.

    El resultado se cachea en `enrich_geography`, que es quien la llama. Cada
    lugar distinto se resuelve una vez y `_asignar_ubicaciones` lo reparte a
    las filas.
    """
    modo, cols = modo_geografico(df, schema)
    out = df.copy()
    out["_geo_lat"] = pd.NA
    out["_geo_lon"] = pd.NA
    out["_geo_status"] = ""
    out["_geo_label"] = ""

    if modo == "embedded":
        return _ubicar_desde_texto(out, cols["embedded"], cols.get("embedded_info", {}))

    # Direct coordinates: fastest and most reliable path.
    if cols["lat"] and cols["lon"]:
        out["_geo_lat"] = pd.to_numeric(out[cols["lat"]], errors="coerce")
        out["_geo_lon"] = pd.to_numeric(out[cols["lon"]], errors="coerce")
        valid = out["_geo_lat"].between(-90, 90) & out["_geo_lon"].between(-180, 180)
        out.loc[valid, "_geo_status"] = "ok"
        # Cuando el Excel ya trae coordenadas, no debemos colapsar todos los
        # puntos bajo la etiqueta genérica "Ubicación". Usamos el mejor nombre
        # disponible para que cada punto sea identificable al hacer clic.
        label_col = cols["city"] or cols["region"] or cols["country"]
        if label_col:
            out.loc[valid, "_geo_label"] = out.loc[valid, label_col].map(_norm)
        else:
            out.loc[valid, "_geo_label"] = "Ubicación"
        meta = {
            "mode": "coordinates",
            "city_column": cols["city"],
            "country_column": cols["country"],
            "region_column": cols["region"],
            "dimension": label_col,
            "level": "Ciudad" if cols["city"] else "Región" if cols["region"] else "País" if cols["country"] else "Ubicación",
            "resolved_places": int(valid.sum()),
            "unresolved_places": int((~valid).sum()),
            "resolved": int(valid.sum()),
            "unresolved": int((~valid).sum()),
        }
        return out, meta

    if not cols["city"] and cols["region"]:
        region_col, country_col = cols["region"], cols["country"]
        resultados = _buscar_lugares(out, region_col, country_col, None, max_places)
        _asignar_ubicaciones(out, [region_col, country_col], {(n, p): r for (n, p, _), r in resultados.items()})
        return out, {"mode": "region_geocoding", "city_column": None, "country_column": country_col,
                     "region_column": region_col, "dimension": region_col, "level": "Región",
                     **_cuentas(out, resultados)}

    if not cols["city"] and cols["country"]:
        country_col = cols["country"]
        paises = [p for p in out[country_col].map(_norm).unique() if p][:max_places]
        resultados = {p: ubicar_pais(p) or ubicar_lugar(p) for p in paises}
        _asignar_ubicaciones(out, [country_col], resultados)
        return out, {"mode": "country_geocoding", "city_column": None, "country_column": country_col,
                     "region_column": None, "dimension": country_col, "level": "País", **_cuentas(out, resultados)}

    if not cols["city"]:
        return out, {"mode": "none", "reason": aviso("No se detectó una ciudad, región, país ni coordenadas utilizables.")}

    city_col, country_col, region_col = cols["city"], cols["country"], cols["region"]
    resultados = _buscar_lugares(out, city_col, country_col, region_col, max_places)
    _asignar_ubicaciones(out, [city_col, country_col, region_col], resultados)
    return out, {"mode": "city_geocoding", "city_column": city_col, "country_column": country_col,
                 "region_column": region_col, "dimension": city_col, "level": "Ciudad",
                 **_cuentas(out, resultados)}


def _buscar_lugares(out: pd.DataFrame, columna: str, pais_col: Optional[str], region_col: Optional[str],
                    tope: int) -> dict:
    """{(lugar, país, región): su ubicación}, una vez por combinación distinta.

    Si el archivo no dice el país, se deduce de todos sus lugares juntos (`pais_dominante`)."""
    claves = [out[c].map(_norm) if c else pd.Series("", index=out.index) for c in (columna, pais_col, region_col)]
    distintas = [k for k in dict.fromkeys(zip(*(c.tolist() for c in claves))) if k[0]][:tope]
    sin_pais = [k for k in distintas if not k[1]]
    contexto = pais_dominante([k[0] for k in sin_pais], [k[2] for k in sin_pais]) if sin_pais else None
    return {(nombre, pais, region): ubicar_lugar(nombre, region, pais, contexto)
            for nombre, pais, region in distintas}


def _cuentas(out: pd.DataFrame, resultados: dict) -> dict:
    """Cuántos nombres se ubicaron y cuántos no. Se cuentan nombres distintos: una ciudad desconocida que aparece en
    cinco regiones es una ubicación sin resolver, no cinco."""
    nombres = {True: set(), False: set()}
    for clave, r in resultados.items():
        nombres[r.get("status") == "ok"].add(clave[0] if isinstance(clave, tuple) else clave)
    return {"resolved_places": len(nombres[True]), "ambiguous_places": 0, "unresolved_places": len(nombres[False]),
            "rows": out["_geo_status"].value_counts().to_dict()}


def _ubicar_desde_texto(out: pd.DataFrame, columna: str, info: dict) -> tuple[pd.DataFrame, dict]:
    """Ubica cada fila leyendo el lugar escrito dentro de una columna de texto.

    Es el caso del nombre del punto de venta: "MC MULTICELL SAS CIENEGA
    MAGDALENA". No hay consultas de por medio —el directorio de
    municipios es local—, así que esto funciona igual sin conexión y sin
    límite de lugares.
    """
    valores = out[columna].map(_norm)
    lugares = {v: buscar_lugar(v) for v in valores.unique() if v}

    encontrados = {v: r for v, r in lugares.items() if r}
    out["_geo_lat"] = valores.map(lambda v: encontrados[v]["lat"] if v in encontrados else pd.NA)
    out["_geo_lon"] = valores.map(lambda v: encontrados[v]["lon"] if v in encontrados else pd.NA)
    out["_geo_label"] = valores.map(lambda v: encontrados[v]["lugar"] if v in encontrados else "")
    out["_geo_departamento"] = valores.map(lambda v: encontrados[v]["departamento"] if v in encontrados else "")
    out["_geo_status"] = valores.map(lambda v: "ok" if v in encontrados else ("unresolved" if v else ""))

    sin_lugar = [v for v in lugares if v not in encontrados]
    solo_departamento = sum(1 for r in encontrados.values() if r["nivel"] == "departamento")
    return out, {
        "mode": "embedded_text",
        "city_column": None,
        "country_column": None,
        "region_column": None,
        "dimension": columna,
        "level": "Ciudad",
        "source_column": columna,
        "resolved_places": len({r["lugar"] for r in encontrados.values()}),
        "ambiguous_places": 0,
        "unresolved_places": len(sin_lugar),
        "approximate_places": sum(1 for r in encontrados.values() if not r["exacto"]),
        "department_only_places": solo_departamento,
        "coverage": float(info.get("cobertura", 0)),
        "unresolved_examples": sin_lugar[:8],
        "rows": out["_geo_status"].value_counts().to_dict(),
    }


def geographic_summary(df: pd.DataFrame, schema: dict, metric: Optional[str] = None) -> dict:
    """Agrupa las ubicaciones y presenta su rótulo genérico en el idioma activo."""
    return _resumen_geografico(df, schema, metric, idioma())


@st.cache_data(show_spinner=False, max_entries=16, ttl=1800)
def _resumen_geografico(df: pd.DataFrame, schema: dict, metric: Optional[str], lengua: str) -> dict:
    from visualization.charts import metric_candidates

    enriched, meta = enrich_geography(df, schema)
    if lengua != "es" and meta.get("mode") == "coordinates" and not meta.get("dimension"):
        enriched = enriched.copy()
        enriched.loc[enriched["_geo_status"].eq("ok"), "_geo_label"] = t("Ubicación")
    if meta.get("mode") == "none":
        return {"data": enriched, "meta": meta, "table": pd.DataFrame(), "kpis": {}}
    metrics = metric_candidates(df, schema)
    m = metric if metric in df.columns else (metrics[0] if metrics else None)
    valid = enriched[enriched["_geo_status"] == "ok"].copy()
    if valid.empty:
        return {"data": enriched, "meta": meta, "table": pd.DataFrame(), "kpis": {"metric": m}}

    if m:
        valid["_geo_metric"] = pd.to_numeric(valid[m], errors="coerce").fillna(0)
        grouped = valid.groupby(["_geo_label", "_geo_lat", "_geo_lon"], as_index=False)["_geo_metric"].sum()
        grouped = grouped.sort_values("_geo_metric", ascending=False)
        total = grouped["_geo_metric"].sum()
        grouped["share_pct"] = grouped["_geo_metric"] / total * 100 if total else 0
    else:
        grouped = valid.groupby(["_geo_label", "_geo_lat", "_geo_lon"], as_index=False).size().rename(columns={"size": "_geo_metric"})
        grouped["share_pct"] = grouped["_geo_metric"] / grouped["_geo_metric"].sum() * 100
        total = grouped["_geo_metric"].sum()

    top = grouped.iloc[0] if len(grouped) else None
    return {
        "data": enriched,
        "meta": meta,
        "table": grouped,
        "kpis": {
            "metric": m,
            "cities": int(grouped["_geo_label"].nunique()),
            "total": float(total),
            "leader": str(top["_geo_label"]) if top is not None else "—",
            "leader_value": float(top["_geo_metric"]) if top is not None else 0,
            "leader_share": float(top["share_pct"]) if top is not None else 0,
        },
    }


geographic_summary.clear = _resumen_geografico.clear
