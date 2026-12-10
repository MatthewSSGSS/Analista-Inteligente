"""Lectura de clientes: quién se movió, quién cayó y cuánto vale recuperarlo."""
from __future__ import annotations

import calendar

import numpy as np
import pandas as pd

from . import explorador as X
from . import lectura_comun as LC
from . import sin_cruce
from .territorio_plan import CUENTA_RE, PERSONA_RE
from .numeric import numeric_valid


def _candidatas(df, schema):
    return list(dict.fromkeys(c for grupo in ("categorical", "text", "ids")
                              for c in schema.get(grupo, []) if c in df.columns))


def columna_cliente(df, schema) -> str | None:
    """Columna de cliente/punto de venta con fecha e historia suficiente."""
    if X.columna_fecha(df, schema) is None:
        return None
    for col in _candidatas(df, schema):
        if CUENTA_RE.search(str(col)):
            n = df[col].nunique(dropna=True)
            if n >= 12:
                return col
    return None


def columna_responsable(df, schema, cliente) -> str | None:
    n_clientes = df[cliente].nunique(dropna=True) if cliente in df.columns else 0
    candidatas = list(dict.fromkeys(_candidatas(df, schema) + list(schema.get("geography", []))))
    candidatas += [c for c in schema.get("ids", []) if c in df.columns]
    for col in candidatas:
        if col == cliente or col not in df.columns or not PERSONA_RE.search(str(col)):
            continue
        n = df[col].nunique(dropna=True)
        if 2 <= n < n_clientes:
            return col
    col = LC.dimension_entidad(df, schema, excluir=(cliente,))
    if col and df[col].nunique(dropna=True) < n_clientes:
        return col
    return None


def _valor(df, metrica, schema):
    if metrica is None or metrica not in df.columns:
        return pd.Series(1.0, index=df.index)
    calculo = X.calculo_automatico(df, schema, metrica)
    if calculo == "Conteo":
        return pd.Series(1.0, index=df.index)
    return numeric_valid(df[metrica]).fillna(0.0).astype(float)


def _meses_ordenados(meses):
    return sorted(meses)


def _etiqueta_mes(mes):
    return LC.mes_largo(mes) if mes else "el mes pasado"


def analisis_clientes(df, schema, metrica=None, cliente=None, responsable=None) -> dict | None:
    """Clasifica clientes usando meses completos y valora oportunidades al mes."""
    df = sin_cruce.sin_actor(df)
    cliente = cliente or columna_cliente(df, schema)
    if not cliente or cliente not in df.columns:
        return None
    fecha = X.columna_fecha(df, schema)
    if not fecha:
        return None
    if responsable is None:
        responsable = columna_responsable(df, schema, cliente)
    x = df[[cliente, fecha] + ([responsable] if responsable in df.columns else [])].copy()
    fechas = pd.to_datetime(x[fecha], errors="coerce")
    x = x.loc[fechas.notna()].copy()
    if x.empty:
        return None
    x["_fecha"] = fechas.loc[x.index]
    x["_cliente"] = x[cliente].astype("string").str.strip()
    x["_cliente"] = x["_cliente"].mask(x["_cliente"].isin(["", "nan", "<NA>"]))
    x = x[x["_cliente"].notna()]
    if x.empty or x["_cliente"].nunique() < 12:
        return None
    x["_mes"] = x["_fecha"].dt.to_period("M").astype(str)
    x["_valor"] = _valor(df.loc[x.index], metrica, schema).to_numpy()
    x["_responsable"] = ""
    if responsable and responsable in x.columns:
        resp = x[responsable].astype("string").str.strip()
        x["_responsable"] = resp.mask(resp.isin(["", "nan", "<NA>"])).fillna("")

    ultimo = x["_fecha"].max()
    mes_dato = str(ultimo.to_period("M"))
    dias_mes = calendar.monthrange(ultimo.year, ultimo.month)[1]
    parcial = ultimo.day < dias_mes
    meses = _meses_ordenados(x["_mes"].unique())
    mes_curso = mes_dato if parcial else None
    inicio = pd.Period(meses[0], freq="M")
    fin_completo = pd.Period(mes_dato, freq="M") - (1 if parcial else 0)
    completos = [str(m) for m in pd.period_range(inicio, fin_completo, freq="M")]
    if not completos:
        return None
    m0 = completos[-1]
    seis = completos[-6:]
    previos = [m for m in completos if m < m0][-3:]

    por_mes = x.groupby(["_cliente", "_mes"], sort=False)["_valor"].sum().unstack(fill_value=0.0)
    for m in completos + ([mes_curso] if mes_curso else []):
        if m not in por_mes:
            por_mes[m] = 0.0
    periodo_primer_mov = completos + ([mes_curso] if mes_curso else [])
    actividad_toda = por_mes.reindex(columns=periodo_primer_mov, fill_value=0.0).gt(0)
    ultimos6 = por_mes.reindex(columns=seis, fill_value=0.0)
    activos6 = ultimos6.gt(0).sum(axis=1)
    promedio = ultimos6.where(ultimos6.gt(0)).mean(axis=1).fillna(0.0)
    primero = actividad_toda.idxmax(axis=1)
    primero = primero.where(actividad_toda.any(axis=1))
    ult_activo = pd.Series(index=por_mes.index, dtype=object)
    for m in reversed(periodo_primer_mov):
        ult_activo = ult_activo.fillna(pd.Series(m, index=por_mes.index).where(por_mes[m].gt(0)))
    v0 = por_mes[m0]
    vcurso = por_mes[mes_curso] if mes_curso else pd.Series(0.0, index=por_mes.index)
    previo_activos = por_mes.reindex(columns=previos, fill_value=0).gt(0).sum(axis=1)
    cero3 = por_mes.reindex(columns=completos[-3:], fill_value=0).sum(axis=1).eq(0)

    tabla = pd.DataFrame({"cliente": por_mes.index.astype(str), "primer_mes": primero.values,
                          "ultimo_mes": ult_activo.values, "meses_activos_6": activos6.values,
                          "promedio_mensual": promedio.values, "valor_m0": v0.values,
                          "valor_mes_curso": vcurso.values})
    tabla = tabla.set_index("cliente", drop=False)
    es_nuevo = tabla["primer_mes"].isin([m0, mes_curso])
    es_recuperado = (tabla["valor_m0"] > 0) & (previo_activos.reindex(tabla.index).eq(0))
    # Recuperado requiere dos meses completos sin compra; historia anterior a la ventana también cuenta.
    previo_dos = completos[:-1][-2:]
    sin_dos = por_mes.reindex(columns=previo_dos, fill_value=0).sum(axis=1).eq(0)
    es_recuperado = ((tabla["valor_m0"] > 0) & sin_dos.reindex(tabla.index).fillna(True)
                     if len(previo_dos) == 2 else pd.Series(False, index=tabla.index))
    es_dormido = (previo_activos.reindex(tabla.index).ge(2) & tabla["valor_m0"].eq(0)
                  & tabla["valor_mes_curso"].eq(0) if len(previos) == 3 else
                  pd.Series(False, index=tabla.index))
    es_riesgo = (tabla["valor_m0"].gt(0) & tabla["valor_m0"].lt(0.5 * tabla["promedio_mensual"]))
    es_perdido = (cero3.reindex(tabla.index).fillna(True) & tabla["valor_mes_curso"].eq(0)
                  & tabla["ultimo_mes"].notna() if len(completos[-3:]) == 3 else
                  pd.Series(False, index=tabla.index))
    es_fiel = activos6.reindex(tabla.index).ge(5)
    condiciones = [es_nuevo, es_recuperado, es_dormido, es_riesgo, es_perdido, es_fiel]
    nombres = ["nuevo", "recuperado", "dormido", "en_riesgo", "perdido", "fiel"]
    tabla["segmento"] = np.select(condiciones, nombres, default="activo")
    tabla["valor_mensual"] = np.select(
        [tabla["segmento"].eq("dormido"), tabla["segmento"].eq("en_riesgo"),
         tabla["segmento"].eq("perdido")],
        [tabla["promedio_mensual"], (tabla["promedio_mensual"] - tabla["valor_m0"]).clip(lower=0),
         tabla["promedio_mensual"]], default=0.0)

    if responsable and responsable in x.columns:
        suma_resp = x[x["_responsable"].ne("")].groupby(["_cliente", "_responsable"])["_valor"].sum()
        top_idx = suma_resp.groupby(level=0).idxmax()
        top_resp = pd.Series(pd.MultiIndex.from_tuples(top_idx.to_list()).get_level_values(1),
                             index=top_idx.index)
        tabla["responsable"] = top_resp.reindex(tabla.index).fillna("")
    else:
        tabla["responsable"] = ""
    tabla["ultimo_mes"] = tabla["ultimo_mes"].fillna("")
    tabla["que_decirle"] = ""
    d = tabla["segmento"].eq("dormido")
    tabla.loc[d, "que_decirle"] = tabla.loc[d].apply(
        lambda r: "compraba " + _fmt(r["promedio_mensual"]) + " al mes y desde "
        + _etiqueta_mes(r["ultimo_mes"]) + " no compra", axis=1)
    r = tabla["segmento"].eq("en_riesgo")
    tabla.loc[r, "que_decirle"] = tabla.loc[r].apply(
        lambda z: (f"en {_etiqueta_mes(m0)} compró {_fmt(z['valor_m0'])}, menos de la mitad de lo suyo "
                   f"({_fmt(z['promedio_mensual'])} al mes)"), axis=1)

    pe = tabla["segmento"].eq("perdido")
    tabla.loc[pe, "que_decirle"] = tabla.loc[pe].apply(
        lambda r: "compraba " + _fmt(r["promedio_mensual"]) + " al mes y no compra desde "
        + _etiqueta_mes(r["ultimo_mes"]), axis=1)

    cuenta_mes = por_mes.reindex(columns=completos[-13:], fill_value=0).gt(0).sum(axis=0)
    meses_grafico = completos[-12:] if mes_curso else completos[-13:]
    activos_por_mes = [{"mes": LC.mes_corto(m), "valor": int(cuenta_mes[m]), "parcial": False}
                       for m in meses_grafico]
    if mes_curso:
        activos_por_mes.append({"mes": LC.mes_corto(mes_curso),
                                "valor": int(por_mes[mes_curso].gt(0).sum()), "parcial": True})
    resumen = tabla.groupby("segmento").agg(clientes=("cliente", "count"), valor_mensual=("valor_mensual", "sum"),
                                              valor_m0=("valor_m0", "sum")).to_dict("index")
    top = tabla.loc[tabla["valor_m0"].gt(0), "valor_m0"].sort_values(ascending=False)
    concentracion = LC.concentracion(top)
    total_m0 = float(por_mes[m0].sum())
    if concentracion is None and len(top):
        k = max(1, round(len(top) * 0.2))
        concentracion = {"parte": float(top.iloc[:k].sum() / total_m0) if total_m0 else 0.0,
                         "lider": str(top.index[0]),
                         "lider_parte": float(top.iloc[0] / total_m0) if total_m0 else 0.0,
                         "top_n": k, "n": len(top)}
    llamar = tabla[tabla["segmento"].isin(["dormido", "en_riesgo", "perdido"])].copy()
    llamar["_orden"] = llamar["segmento"].map({"dormido": 0, "en_riesgo": 0, "perdido": 1})
    llamar = llamar.sort_values(["_orden", "valor_mensual", "ultimo_mes"], ascending=[True, False, False])
    llamadas = llamar.reset_index(drop=True)[["cliente", "segmento", "responsable", "ultimo_mes",
                                               "promedio_mensual", "valor_mensual", "que_decirle"]].to_dict("records")
    criticos = tabla[tabla["segmento"].isin(["dormido", "en_riesgo"])]
    por_resp = (criticos.groupby("responsable").agg(clientes=("cliente", "count"),
                valor_mensual=("valor_mensual", "sum")).reset_index().sort_values("valor_mensual", ascending=False))
    por_responsable = por_resp.to_dict("records")
    activos_anterior = int(por_mes[previos[-1]].gt(0).sum()) if previos else 0
    return {"cliente": cliente, "responsable": responsable, "metrica": metrica, "m0": m0,
            "m0_txt": _etiqueta_mes(m0),
            "mes_curso": mes_curso, "total_m0": total_m0, "tabla": tabla.reset_index(drop=True),
            "segmentos": resumen, "concentracion": concentracion, "llamar": llamadas,
            "por_responsable": por_responsable, "activos_por_mes": activos_por_mes,
            "clientes_activos_m0": int(v0.gt(0).sum()), "activos_mes_anterior": activos_anterior}


def lectura_clientes(a) -> dict:
    """Lectura gerencial en texto plano para la plantilla compartida."""
    if not a:
        return {"estado": "neutro", "titular": "No hay una columna de clientes para analizar", "texto": "",
                "cifras": [], "que_hacer": []}
    seg = a["segmentos"]
    dormidos = seg.get("dormido", {}).get("clientes", 0)
    riesgo = seg.get("en_riesgo", {}).get("clientes", 0)
    valor = seg.get("dormido", {}).get("valor_mensual", 0) + seg.get("en_riesgo", {}).get("valor_mensual", 0)
    pct = valor / a["total_m0"] if a["total_m0"] else 0
    estado = "mal" if pct >= .05 else "alerta" if pct >= .02 else "bien"
    mes = a.get("m0_txt") or a["m0"]
    partes = []
    if dormidos:
        partes.append(f"{dormidos} cliente{'s' if dormidos != 1 else ''} que compraba{'n' if dormidos != 1 else ''} "
                      f"se dej{'aron' if dormidos != 1 else 'ó'} de mover")
    if riesgo:
        partes.append(f"{riesgo} compra{'n' if riesgo != 1 else ''} menos de la mitad de lo suyo")
    if partes:
        titular = " y ".join(partes) + f": valen {_fmt(valor)} al mes."
        titular = titular[0].upper() + titular[1:]
    else:
        titular = f"Ningún cliente habitual se dejó de mover en {mes}."
    cifras = [
        {"etiqueta": "Activos en " + mes, "valor": str(a["clientes_activos_m0"]),
         "nota": f"vs {a['activos_mes_anterior']} el mes anterior"},
        {"etiqueta": "Nuevos", "valor": str(seg.get("nuevo", {}).get("clientes", 0))},
        {"etiqueta": "Dormidos", "valor": str(dormidos),
         "nota": f"{_fmt(seg.get('dormido', {}).get('valor_mensual', 0))} al mes", "tono": "mal" if dormidos else "bien"},
        {"etiqueta": "En riesgo", "valor": str(riesgo),
         "nota": f"{_fmt(seg.get('en_riesgo', {}).get('valor_mensual', 0))} al mes en juego",
         "tono": "alerta" if riesgo else "bien"},
        {"etiqueta": "Top 20 %", "valor": f"{(a['concentracion'] or {}).get('parte', 0):.0%} de la venta"},
    ]
    acciones = []
    # Una sola acción con los primeros a llamar: así caben también repartir, cuidar al grande y los nuevos.
    primeros = [c for c in a["llamar"] if c["segmento"] in ("dormido", "en_riesgo")][:3]
    if primeros:
        quien = ", ".join(c["cliente"] for c in primeros)
        acciones.append({"titulo": f"Llamar primero a {quien}",
                         "texto": f"{primeros[0]['cliente']}: {primeros[0]['que_decirle']}.",
                         "tono": "mal", "monto": _fmt(sum(c["valor_mensual"] for c in primeros))})
    if a["por_responsable"]:
        quien = a["por_responsable"][0]
        acciones.append({"titulo": f"Repartir llamadas con {quien['responsable'] or 'el equipo'}",
                         "texto": f"{quien['clientes']} clientes · {_fmt(quien['valor_mensual'])} al mes",
                         "tono": "alerta", "monto": _fmt(quien["valor_mensual"])})
    conc = a["concentracion"] or {}
    if conc.get("lider_parte", 0) >= .15:
        acciones.append({"titulo": f"Cuidar a {conc['lider']}",
                         "texto": f"Hace el {conc['lider_parte']:.0%} de la venta de {mes}: si se va, se nota.",
                         "tono": "alerta", "monto": f"{conc['lider_parte']:.0%}"})
    nuevos = a["tabla"].loc[a["tabla"]["segmento"].eq("nuevo"), "cliente"].head(3).tolist()
    if nuevos:
        acciones.append({"titulo": "Dar seguimiento a los nuevos", "texto": ", ".join(nuevos),
                         "tono": "bien", "monto": str(seg.get("nuevo", {}).get("clientes", 0))})
    texto = (f"Lo que dejan de comprar equivale al {pct:.1%} de la venta de {mes}. Cada cliente se mide contra su "
             "propia historia (últimos 6 meses completos); el mes en curso solo evita marcar como dormido a quien "
             "ya volvió a comprar." if partes else
             f"Cada cliente se mide contra su propia historia (los 6 meses completos hasta {mes}).")
    return {"estado": estado, "titular": titular, "texto": texto, "cifras": cifras, "que_hacer": acciones[:4]}


def _fmt(valor):
    from .diagnostics import _fmt as fmt
    return fmt(float(valor or 0))
