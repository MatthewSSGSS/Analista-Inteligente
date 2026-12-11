"""Cachés de los motores puros con firmas de datos de costo bajo."""
from __future__ import annotations

import hashlib
import json

import pandas as pd
import streamlit as st


def _firma_tabla(tabla):
    if not isinstance(tabla, pd.DataFrame):
        return str(tabla)
    if tabla.empty:
        return (tabla.shape, tuple(tabla.columns))
    huella = pd.util.hash_pandas_object(tabla, index=True).values.tobytes()
    return (tabla.shape, tuple(tabla.columns), hashlib.sha1(huella).hexdigest())


def firma_tabla(tabla):
    return _firma_tabla(tabla)


def firma(df, schema, metrica=None, fecha=None, dimension=None, *contexto):
    """Firma forma, columnas, suma, extremos de fecha, huella de todas las filas y contexto semántico."""
    if df is None:
        return "sin datos"
    columnas = tuple((str(c), str(df[c].dtype)) for c in df.columns)
    suma = None
    if metrica in df.columns:
        suma = float(pd.to_numeric(df[metrica], errors="coerce").sum())
    extremos = None
    if fecha in df.columns:
        fechas = pd.to_datetime(df[fecha], errors="coerce")
        validas = fechas.dropna()
        if len(validas):
            extremos = (validas.min().isoformat(), validas.max().isoformat())
    # Todas las filas, no una muestra: «Ordenar y corregir» cambia un valor sin cambiar forma ni suma,
    # y una muestra devolvía el resultado viejo. Con 200 mil filas cuesta unos 0,06 s.
    huella = hashlib.sha1(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()
    metas = schema.get("metas_externas", {}) if isinstance(schema, dict) else {}
    contexto_metas = tuple(sorted((str(k), _firma_tabla(v)) for k, v in metas.items()))
    semantica = {k: schema.get(k) for k in
                 ("dates", "metrics", "categorical", "ids", "meta_declarada", "semantic")}
    detalle = json.dumps((semantica, contexto_metas, contexto), default=str, sort_keys=True, ensure_ascii=False)
    return (df.shape, columnas, suma, extremos, huella, hashlib.sha1(detalle.encode("utf-8")).hexdigest(),
            dimension)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def analisis_clientes(clave, _df, _schema, metrica, cliente, responsable):
    from core.clientes import analisis_clientes as motor
    return motor(_df, _schema, metrica, cliente, responsable)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def retencion(clave, _df, _schema, metrica, cliente, responsable):
    from core.clientes import retencion as motor
    return motor(_df, _schema, metrica, cliente, responsable)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def mensajes(clave, _df, _schema, _metas, metrica, dimension, _dashboard):
    from core.mensajes import mensajes_del_dia
    return mensajes_del_dia(_df, _schema, _metas, metrica, dimension, _dashboard)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def brechas(clave, _df, _schema, metrica, persona, producto, meses):
    from core.brechas import brechas as motor
    return motor(_df, _schema, metrica, persona, producto, meses)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def presets_periodos(clave, _df, _schema):
    from core.periodos import presets
    return presets(_df, _schema)


@st.cache_data(show_spinner=False, max_entries=12, ttl=1800)
def comparar_periodos(clave, _df, _schema, metrica, a, b, dimension):
    from core.periodos import comparar
    return comparar(_df, _schema, metrica, a, b, dimension)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def metas_sugeridas(clave, _df, _schema, metrica, dimension, _metas, total, crecimiento, pesos):
    from core.metas_sugeridas import sugerir
    return sugerir(_df, _schema, metrica, dimension, _metas, total, crecimiento, pesos)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def como_vamos(clave, _df, fecha, metrica, _metas, dimension, modo):
    from core.como_vamos import como_vamos as motor
    return motor(_df, fecha, metrica, _metas, dimension, modo)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def resumen_del_dia(clave, _df, _schema, _dashboard, _metas, metrica, dimension):
    from core.resumen_dia import resumen_del_dia as motor
    return motor(_df, _schema, _dashboard, _metas, metrica, dimension)


@st.cache_data(show_spinner=False, max_entries=12, ttl=1800)
def analisis_profundo(clave, _df, _schema, metrica, _dashboard):
    from core.profundo import analisis_profundo as motor
    return motor(_df, _schema, metrica, _dashboard)
