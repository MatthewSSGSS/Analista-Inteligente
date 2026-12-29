from .diagnostics import miles
import pandas as pd
from .idioma import fecha_larga, idioma, pct, t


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
        return {"estado": "bien", "titular": t("Ningún valor se sale de lo normal con los filtros actuales."),
                "texto": t(
                    "Se revisan los valores muy lejos del resto de su columna, los negativos donde no caben"
                    " y las fechas imposibles.",
                ), "cifras": [], "por_columna": [], "donde": None,
                "tipos": [], "acciones": [], "n": 0}
    filas_unicas = a["fila"].nunique()
    conteo = a.groupby("columna").size().sort_values(ascending=False)
    tipos = a["tipo"].value_counts()
    principal = str(conteo.index[0])
    parte = filas_unicas / registros if registros else None
    estado = "mal" if parte is not None and parte > 0.05 else "alerta"
    titular = t(
        "**{n}** valores fuera de lo normal en {columnas}; la que más tiene es **{principal}** ({cantidad}).",
        n=miles(n), columnas=cantidad_de(len(conteo), "columna"), principal=etiqueta_columna(principal),
        cantidad=miles(int(conteo.iloc[0])),
    )
    texto = (t(
        "Están en {cantidad} de los {total} registros ({parte}). ",
        cantidad=miles(filas_unicas),
        total=miles(registros),
        parte=pct(parte * 100),
    )
             if parte is not None else "") + \
        t(
            "Una anomalía no es un error por sí sola: puede ser una venta grande de verdad o un dato mal "
            "digitado.",
        )
    cifras = [{"etiqueta": t("Valores fuera de lo normal"), "valor": miles(n), "nota": t(
        "en {columnas}",
        columnas=cantidad_de(len(conteo), 'columna'),
    ),
               "tono": "mal" if estado == "mal" else "alerta"},
              {"etiqueta": t("Registros afectados"), "valor": miles(filas_unicas),
               "nota": t(
                   "{parte} % de los {total}",
                   parte=f"{parte * 100:.1f}",
                   total=miles(registros),
               ) if parte is not None else "",
               "tono": "mal" if estado == "mal" else ""}]
    for tipo, k in tipos.head(3).items():
        cifras.append({"etiqueta": t(tipo), "valor": miles(int(k)), "nota": t("casos"), "tono": ""})

    por_columna = barras(conteo.astype(float), fmt=miles)
    for f in por_columna:
        f["nota"] = " · ".join(f"{t(tipo).lower()}: {miles(k)}" for tipo, k in a[a["columna"].astype(str) == f["nombre"]]["tipo"]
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
                f["nota"] = t("{anomalias} de las anomalías · {registros} de los registros",
                              anomalias=pct(en_anom.get(k, 0) / len(filas) * 100, 0),
                              registros=pct(en_total.get(k, 0) / registros * 100, 0))
                f["tono"] = "mal" if exceso.get(k, 0) >= 1.5 else ""
            altos = exceso[(exceso >= 1.5) & (en_anom >= 3)].sort_values(ascending=False)
            lectura = [t("**{nombre}** tiene más anomalías: {cantidad} ({parte} del total).",
                         nombre=en_anom.index[0], cantidad=miles(int(en_anom.iloc[0])),
                         parte=pct(en_anom.iloc[0] / len(filas) * 100, 0))]
            if len(altos):
                k = altos.index[0]
                lectura.append(t(
                    "Pero lo que pesa es la proporción: **{nombre}** tiene el {anomalias} de las "
                    "anomalías con solo el {registros} de los registros.",
                    nombre=k, anomalias=pct(en_anom[k] / len(filas) * 100, 0),
                    registros=pct(en_total[k] / registros * 100, 0),
                ))
                acciones.append({"titulo": t("Revisar los registros de {grupo}", grupo=k),
                                 "texto": t(
                                     "Concentra {veces} veces más anomalías de lo que le toca por su "
                                     "tamaño: puede ser un problema de captura en ese punto.",
                                     veces=f"{altos.iloc[0]:.1f}",
                                 ), "tono": "mal",
                                 "monto": t("{cantidad} casos", cantidad=int(en_anom[k]))})
            else:
                lectura.append(t(
                    "Las anomalías se reparten parecido a los registros: no apuntan a un lugar en "
                    "particular.",
                ))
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
                acciones.insert(0, {
                    "titulo": t("Revisar lo cargado el {fecha}",
                                fecha=fecha_larga(dia) if idioma() == "en" else f"{dia:%d/%m/%Y}"),
                    "texto": t(
                        "Ese día concentra **{cantidad}** de los {total} registros con anomalías ({parte}): "
                        "suele ser una carga acumulada o duplicada, no ventas de un solo día.",
                        cantidad=miles(cuantas), total=miles(len(dias)), parte=pct(cuantas / len(dias) * 100, 0),
                    ), "tono": "mal",
                                    "monto": t("{cantidad} registros", cantidad=cuantas)})
    if fecha_carga:
        dia, _, parte_carga = fecha_carga
        texto = t("**{parte}** de los registros con anomalías son del {fecha}. ",
                  parte=pct(parte_carga * 100, 0), fecha=fecha_larga(dia) if idioma() == "en" else f"{dia:%d/%m/%Y}") + texto
    if "Valor negativo" in tipos.index:
        acciones.append({"titulo": t("Confirmar los valores negativos"),
                         "texto": t(
                             "{cantidad} montos negativos donde se esperan positivos: si son devoluciones, "
                             "conviene separarlas; si no, son errores de digitación.",
                             cantidad=int(tipos['Valor negativo']),
                         ), "tono": "alerta"})
    if "Fecha sospechosa" in tipos.index:
        acciones.append({"titulo": t("Corregir las fechas imposibles"),
                         "texto": t(
                             "{cantidad} fechas fuera de lo posible o vacías: en «🧹 Ordenar y corregir» se "
                             "pueden arreglar.",
                             cantidad=int(tipos['Fecha sospechosa']),
                         ), "tono": "alerta"})
    if "Outlier IQR" in tipos.index:
        acciones.append({"titulo": t(
            "Mirar los montos más extremos de {columna}",
            columna=etiqueta_columna(principal),
        ),
                         "texto": t(
                             "Si son reales (una venta grande), están bien, pero inflan los promedios: "
                             "compara con la mediana. Si son errores, corrígelos antes de concluir.",
                         ), "tono": ""})
    return {"estado": estado, "titular": titular, "texto": texto, "cifras": cifras[:5], "por_columna": por_columna,
            "donde": donde, "tipos": [f"{t(tipo)}: {miles(int(k))}" for tipo, k in tipos.items()], "acciones": acciones[:4], "n": n}
