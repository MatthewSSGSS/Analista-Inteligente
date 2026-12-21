from .diagnostics import miles
import pandas as pd


def detect(df,schema):
    """Valores que no encajan con el resto de su columna.

    La columna de meta se salta a propósito: un objetivo mucho más alto que
    el de los demás no es un dato sospechoso, es una decisión de negocio.
    Reportarlo como anomalía mandaba a "corregir" una meta bien puesta, y
    encima desplazaba del panel a un hallazgo que sí importaba.
    """
    from .performance import columna_meta

    meta=columna_meta(df,schema)
    rows=[]
    for c in schema["metrics"]:
        if c==meta: continue
        s=pd.to_numeric(df[c],errors="coerce")
        v=s.dropna()
        if len(v)<8: continue
        q1,q3=v.quantile([.25,.75]); iqr=q3-q1
        if iqr:
            lo,hi=q1-1.5*iqr,q3+1.5*iqr
            for idx in df.index[(s<lo)|(s>hi)][:1000]:
                rows.append({"fila":int(idx),"columna":c,"valor":df.loc[idx,c],"tipo":"Outlier IQR"})
        if (v<0).any():
            for idx in df.index[s<0][:100]:
                rows.append({"fila":int(idx),"columna":c,"valor":df.loc[idx,c],"tipo":"Valor negativo"})
    for c in schema["dates"]:
        s=df[c]
        for idx in df.index[s.isna()][:100]:
            rows.append({"fila":int(idx),"columna":c,"valor":df.loc[idx,c],"tipo":"Fecha sospechosa"})
    return pd.DataFrame(rows)


# ── La lectura para la vista «🚨 Anomalías» (plantilla: conclusión, cifras, dónde, qué hacer) ──
def lectura_anomalias(anomalias, datos, schema: dict) -> dict:
    """Qué dicen las anomalías DETECTADAS (no los registros): cuántas, en qué columnas, de quién
    son (por la dimensión principal, contra su parte de los registros: tener más anomalías que
    registros es la señal) y qué hacer. Textos planos con **negrita**.

    {"estado", "titular", "texto", "cifras", "por_columna", "donde", "tipos", "acciones", "n"}"""
    from .lectura_comun import barras, dimension_principal
    from .gramatica import cantidad_de, etiqueta_columna
    from .sin_cruce import sin_actor
    datos = sin_actor(datos)
    a = anomalias if isinstance(anomalias, pd.DataFrame) else pd.DataFrame()
    n = len(a)
    registros = len(datos) if datos is not None else 0
    if not n:
        return {"estado": "bien", "titular": "Ningún valor se sale de lo normal con los filtros actuales.",
                "texto": "Se revisan los valores muy lejos del resto de su columna, los negativos donde no "
                         "caben y las fechas imposibles.", "cifras": [], "por_columna": [], "donde": None,
                "tipos": [], "acciones": [], "n": 0}
    filas_unicas = a["fila"].nunique()
    conteo = a.groupby("columna").size().sort_values(ascending=False)
    tipos = a["tipo"].value_counts()
    principal = str(conteo.index[0])
    parte = filas_unicas / registros if registros else None
    estado = "mal" if parte is not None and parte > 0.05 else "alerta"
    titular = (f"**{miles(n)}** valores fuera de lo normal en {len(conteo)} columna{'s' if len(conteo) != 1 else ''}; "
               f"la que más tiene es **{etiqueta_columna(principal)}** ({miles(int(conteo.iloc[0]))}).")
    texto = (f"Están en {miles(filas_unicas)} de los {miles(registros)} registros ({parte * 100:.1f} %). "
             if parte is not None else "") + \
        "Una anomalía no es un error por sí sola: puede ser una venta grande de verdad o un dato mal digitado."
    cifras = [{"etiqueta": "Valores fuera de lo normal", "valor": miles(n), "nota": f"en {cantidad_de(len(conteo), 'columna')}",
               "tono": "mal" if estado == "mal" else "alerta"},
              {"etiqueta": "Registros afectados", "valor": miles(filas_unicas),
               "nota": f"{parte * 100:.1f} % de los {miles(registros)}" if parte is not None else "",
               "tono": "mal" if estado == "mal" else ""}]
    for t, k in tipos.head(3).items():
        cifras.append({"etiqueta": str(t), "valor": miles(int(k)), "nota": "casos", "tono": ""})

    por_columna = barras(conteo.astype(float), fmt=miles)
    for f in por_columna:
        f["nota"] = " · ".join(f"{str(t).lower()}: {miles(k)}" for t, k in a[a["columna"].astype(str) == f["nombre"]]["tipo"]
                               .value_counts().items())
        f["nombre"] = etiqueta_columna(f["nombre"]).capitalize()

    donde = None
    acciones = []
    dim = dimension_principal(datos, schema) if datos is not None else None
    if dim and dim in datos.columns:
        grupo = datos[dim].astype("string")
        filas = a["fila"].drop_duplicates()
        filas = filas[filas.isin(datos.index)]
        en_anom = grupo.loc[filas].value_counts()
        en_total = grupo.value_counts()
        if len(en_anom):
            exceso = (en_anom / len(filas)) / (en_total / registros)
            filas_b = barras(en_anom.astype(float), fmt=miles)
            for f in filas_b:
                k = f["nombre"]
                f["nota"] = (f"{en_anom.get(k, 0) / len(filas) * 100:.0f} % de las anomalías · "
                             f"{en_total.get(k, 0) / registros * 100:.0f} % de los registros")
                f["tono"] = "mal" if exceso.get(k, 0) >= 1.5 else ""
            altos = exceso[(exceso >= 1.5) & (en_anom >= 3)].sort_values(ascending=False)
            lectura = [f"**{en_anom.index[0]}** tiene más anomalías: {miles(int(en_anom.iloc[0]))} "
                       f"({en_anom.iloc[0] / len(filas) * 100:.0f} % del total)."]
            if len(altos):
                k = altos.index[0]
                lectura.append(f"Pero lo que pesa es la proporción: **{k}** tiene el "
                               f"{en_anom[k] / len(filas) * 100:.0f} % de las anomalías con solo el "
                               f"{en_total[k] / registros * 100:.0f} % de los registros.")
                acciones.append({"titulo": f"Revisar los registros de {k}",
                                 "texto": f"Concentra {altos.iloc[0]:.1f} veces más anomalías de lo que le toca por su "
                                          "tamaño: puede ser un problema de captura en ese punto.", "tono": "mal",
                                 "monto": f"{int(en_anom[k])} casos"})
            else:
                lectura.append("Las anomalías se reparten parecido a los registros: no apuntan a un lugar en particular.")
            donde = {"dim": dim, "filas": filas_b, "lectura": lectura}
    # ¿Caen muchas en una misma fecha? Suele ser una carga de datos de ese día, no ventas reales.
    fecha_carga = None
    fechas_cols = [c for c in (schema or {}).get("dates", []) if datos is not None and c in datos.columns]
    if fechas_cols and n >= 5:
        filas = a["fila"].drop_duplicates()
        filas = filas[filas.isin(datos.index)]
        dias = pd.to_datetime(datos.loc[filas, fechas_cols[0]], errors="coerce").dt.normalize().dropna()
        if len(dias):
            dia, cuantas = dias.value_counts().index[0], int(dias.value_counts().iloc[0])
            dias_archivo = pd.to_datetime(datos[fechas_cols[0]], errors="coerce").dt.normalize().nunique()
            if cuantas >= 5 and cuantas / len(dias) >= 0.3 and dias_archivo >= 5:
                fecha_carga = (dia, cuantas, cuantas / len(dias))
                acciones.insert(0, {"titulo": f"Revisar lo cargado el {dia:%d/%m/%Y}",
                                    "texto": f"Ese día concentra **{miles(cuantas)}** de los {miles(len(dias))} registros con "
                                             f"anomalías ({cuantas / len(dias) * 100:.0f} %): suele ser una carga "
                                             "acumulada o duplicada, no ventas de un solo día.", "tono": "mal",
                                    "monto": f"{cuantas} registros"})
    if fecha_carga:
        texto = (f"**{fecha_carga[2] * 100:.0f} %** de los registros con anomalías son del {fecha_carga[0]:%d/%m/%Y}. "
                 + texto)
    if "Valor negativo" in tipos.index:
        acciones.append({"titulo": "Confirmar los valores negativos",
                         "texto": f"{int(tipos['Valor negativo'])} montos negativos donde se esperan positivos: si son "
                                  "devoluciones, conviene separarlas; si no, son errores de digitación.", "tono": "alerta"})
    if "Fecha sospechosa" in tipos.index:
        acciones.append({"titulo": "Corregir las fechas imposibles",
                         "texto": f"{int(tipos['Fecha sospechosa'])} fechas fuera de lo posible o vacías: en «🧹 Ordenar "
                                  "y corregir» se pueden arreglar.", "tono": "alerta"})
    if "Outlier IQR" in tipos.index:
        acciones.append({"titulo": f"Mirar los montos más extremos de {etiqueta_columna(principal)}",
                         "texto": "Si son reales (una venta grande), están bien, pero inflan los promedios: compara con "
                                  "la mediana. Si son errores, corrígelos antes de concluir.", "tono": ""})
    return {"estado": estado, "titular": titular, "texto": texto, "cifras": cifras[:5], "por_columna": por_columna,
            "donde": donde, "tipos": [f"{t}: {miles(int(k))}" for t, k in tipos.items()], "acciones": acciones[:4], "n": n}
