"""«¿Por qué no cuadra?», segunda parte: dos archivos que deberían decir lo mismo y no lo dicen.

La diferencia entre los dos totales se reparte en causas, en el orden en que una persona las buscaría, y **las causas suman
exactamente la diferencia**:

1. la escala (uno va en miles, o con IVA) — si la hay, explica todo lo demás;
2. meses que solo trae uno;
3. días que solo trae uno (el corte: uno llega al 18 y el otro al 10);
4. filas que uno trae repetidas;
5. personas, zonas o productos que solo trae uno;
6. registros que solo trae uno y valores que cambiaron;
7. si los archivos no tienen el mismo detalle (uno por factura, otro por mes), la diferencia de cada elemento.

Los nombres se comparan sin importar tildes, mayúsculas ni ceros a la izquierda (`estructura.clave`), y los encabezados, por
significado (`consolidar.canon`) o por lo que traen adentro. Nada sale del computador. Sin Streamlit.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from .diagnostics import _fmt, miles
from .explorador import columna_fecha
from .idioma import fecha_larga, mes_y_anio, pct, t, unir_lista
from .procedencia import exacto

IGUAL = 1e-6            # diferencia relativa que es solo redondeo de máquina
ESCALAS = ((1000.0, "miles"), (1_000_000.0, "millones"), (1.19, "IVA"), (-1.0, "signo"))


# ── Emparejar ─────────────────────────────────────────────────────────────
def metricas(df: pd.DataFrame, schema: dict) -> list:
    from .performance import columna_meta
    from .universal_analysis import semantic_map
    tipos = semantic_map(schema)
    todas = [m for m in schema.get("metrics", []) if m in df.columns]
    metas = {columna_meta(df, schema, m) for m in todas}
    return [m for m in todas if m not in metas and tipos.get(m) != "percentage" and "%" not in str(m)]


def _dimensiones(df: pd.DataFrame, schema: dict) -> list:
    grupo = set(schema.get("categorical", [])) | set(schema.get("geography", [])) | set(schema.get("ids", []))
    from .cuadre import es_calendario
    fuera = set(schema.get("dates", [])) | set(schema.get("metrics", []))
    con_fecha = columna_fecha(df, schema) is not None
    return [c for c in df.columns if c in grupo and c not in fuera and not (con_fecha and es_calendario(c)) and 1 <= df[c].nunique(dropna=True) <= 20000]


def _claves_de(serie: pd.Series) -> pd.Series:
    """Cada valor en su forma comparable, calculada una vez por valor distinto."""
    from .estructura import clave
    codigos, unicos = pd.factorize(serie.astype(object), use_na_sentinel=True)
    formas = np.array([clave(u) or "" for u in unicos] + [""], dtype=object)
    return pd.Series(formas[codigos], index=serie.index)


def _numero_de(claves: pd.Series) -> np.ndarray:
    """Un entero por clave, para comparar filas de 200 mil en 200 mil sin armar textos."""
    codigos, unicos = pd.factorize(claves)
    return pd.util.hash_array(np.asarray(unicos, dtype=object))[codigos] if len(unicos) else np.zeros(len(claves), dtype="uint64")


def _v(df: pd.DataFrame, col) -> pd.Series:
    return pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype("float64")


def emparejar(a: dict, b: dict) -> dict:
    """{"metricas": [(a, b)], "dims": [(a, b)], "fecha": (a, b)|None}: qué columna de uno es cuál del otro."""
    from .consolidar import canon
    da, db, sa, sb = a["df"], b["df"], a["schema"], b["schema"]
    salida = {"metricas": [], "dims": [], "fecha": None}
    fa, fb = columna_fecha(da, sa), columna_fecha(db, sb)
    if fa and fb:
        salida["fecha"] = (fa, fb)
    ma, mb = metricas(da, sa), metricas(db, sb)
    libres = {canon(c): c for c in reversed(mb)}
    for m in ma:
        otro = libres.pop(canon(m), None)
        if otro is not None:
            salida["metricas"].append((m, otro))
    usadas_a, usadas_b = {x for x, _ in salida["metricas"]}, {y for _, y in salida["metricas"]}
    # Con otro nombre («Valor neto» / «Ventas»): la pareja cuyos totales por mes más se parecen.
    parejas = sorted(((_parecido(da, db, x, y, salida["fecha"]), x, y) for x in ma if x not in usadas_a for y in mb if y not in usadas_b),
                     key=lambda p: p[0])
    for d, x, y in parejas:
        if d <= 0.5 and x not in usadas_a and y not in usadas_b:
            salida["metricas"].append((x, y))
            usadas_a.add(x)
            usadas_b.add(y)
    if not salida["metricas"] and len(ma) == len(mb) == 1:
        salida["metricas"].append((ma[0], mb[0]))
    orden = {m: i for i, m in enumerate(ma)}
    primera = sa.get("metrica_preferida") or sa.get("metrica_sugerida")
    salida["metricas"].sort(key=lambda p: (p[0] != primera, orden.get(p[0], 99)))

    xa, xb = _dimensiones(da, sa), _dimensiones(db, sb)
    libres = {canon(c): c for c in reversed(xb)}
    for d in xa:
        otro = libres.pop(canon(d), None)
        if otro is not None:
            salida["dims"].append((d, otro))
    usadas_a, usadas_b = {x for x, _ in salida["dims"]}, {y for _, y in salida["dims"]}
    conj_a = {c: set(_claves_de(da[c]).unique()) - {""} for c in xa if c not in usadas_a}
    conj_b = {c: set(_claves_de(db[c]).unique()) - {""} for c in xb if c not in usadas_b}
    for x, cx in conj_a.items():
        mejor = max(((len(cx & cy) / max(1, min(len(cx), len(cy))), y) for y, cy in conj_b.items()
                     if y not in usadas_b and len(cx & cy) >= 2), default=(0, None), key=lambda p: p[0])
        if mejor[0] >= 0.6:
            salida["dims"].append((x, mejor[1]))
            usadas_b.add(mejor[1])
    # «A105» y «Andrés Peña» son el mismo: al decir dónde está la diferencia se prefiere el nombre.
    from .cuadre import es_codigo
    salida["dims"].sort(key=lambda p: es_codigo(da[p[0]]))
    return salida


def _parecido(da, db, x, y, fechas) -> float:
    """0 = las mismas cifras. Por mes si hay fecha; si no, por el total."""
    va, vb = _v(da, x), _v(db, y)
    if fechas:
        pa = va.groupby(pd.to_datetime(da[fechas[0]], errors="coerce").dt.to_period("M")).sum()
        pb = vb.groupby(pd.to_datetime(db[fechas[1]], errors="coerce").dt.to_period("M")).sum()
        comunes = pa.index.intersection(pb.index)
        if len(comunes):
            base = float(pa[comunes].abs().sum())
            return float((pa[comunes] - pb[comunes]).abs().sum()) / base if base else 1.0
    base = abs(float(va.sum()))
    return abs(float(va.sum()) - float(vb.sum())) / base if base else 1.0


def mejor_hoja(a: dict, libro: dict, preferida: Optional[str] = None) -> Optional[str]:
    """La hoja del otro archivo que más se parece a la que está abierta (mismas columnas; a igual parecido, mismo nombre)."""
    def puntaje(nombre, item):
        b = {"df": item["processed"], "schema": item["profile"]["schema"]}
        p = emparejar(a, b)
        return (len(p["metricas"]) * 3 + len(p["dims"]) * 2 + bool(p["fecha"]) * 2, str(nombre).strip().lower() == str(preferida or "").strip().lower(),
                len(item["processed"]))
    hojas = {n: i for n, i in (libro.get("sheets") or {}).items()
             if isinstance(i, dict) and isinstance(i.get("processed"), pd.DataFrame) and len(i["processed"])}
    return max(hojas, key=lambda n: puntaje(n, hojas[n])) if hojas else None


# ── Comparar ──────────────────────────────────────────────────────────────
def totales(a: dict, b: dict, pares: dict) -> list[dict]:
    """Cada cifra en los dos archivos, y la meta si los dos la traen: {nombre, otro, a, b, dif, igual, tipo}."""
    from .contexto import metas_de
    filas = []
    for x, y in pares["metricas"]:
        filas.append(_fila(x, y, float(_v(a["df"], x).sum()), float(_v(b["df"], y).sum()), "real"))
        ma, mb = metas_de(a["df"], a["schema"], x)[0], metas_de(b["df"], b["schema"], y)[0]
        if ma is not None and mb is not None:
            filas.append(_fila(x, y, float(ma["Meta"].sum()), float(mb["Meta"].sum()), "meta"))
    filas.append(_fila(None, None, float(len(a["df"])), float(len(b["df"])), "registros"))
    return filas


def _fila(x, y, va, vb, tipo) -> dict:
    nombre = {"real": str(x), "meta": t("Meta de {cifra}", cifra=x), "registros": t("Cantidad de registros")}[tipo]
    return {"nombre": nombre, "metrica": x, "otro": y, "a": va, "b": vb, "dif": va - vb, "igual": _iguales(va, vb), "tipo": tipo}


def _iguales(x: float, y: float) -> bool:
    return abs(x - y) <= max(abs(x), abs(y), 1.0) * IGUAL + 0.005


def _preparar(lado: dict, metrica, fecha, dims: list, meta: bool) -> pd.DataFrame:
    """La tabla en columnas comunes: v, fecha, mes, k0…kn (formas comparables), n0…nn (como está escrito) y la fila de origen."""
    if meta:
        from .contexto import metas_de
        tabla, _ = metas_de(lado["df"], lado["schema"], metrica)
        out = pd.DataFrame({"v": tabla["Meta"].astype("float64").to_numpy(), "mes": tabla["_mes"].to_numpy()})
        out["fecha"] = out["mes"].dt.to_timestamp()
        fuente = tabla.reset_index(drop=True)
    else:
        fuente = lado["df"].reset_index(drop=True)
        out = pd.DataFrame({"v": _v(fuente, metrica)})
        out["fecha"] = pd.to_datetime(fuente[fecha], errors="coerce").dt.normalize() if fecha else pd.NaT
        out["mes"] = out["fecha"].dt.to_period("M") if fecha else pd.NaT
    for i, d in enumerate(dims):
        if d in fuente.columns:
            out[f"k{i}"] = _claves_de(fuente[d])
            out[f"n{i}"] = fuente[d].astype(object).where(fuente[d].notna(), None)
        else:
            out[f"k{i}"], out[f"n{i}"] = "", None
        out[f"h{i}"] = _numero_de(out[f"k{i}"])
    out["fila"] = np.arange(len(out))
    return out


def _nombre_mes(p) -> str:
    return mes_y_anio(p, largo=True) if not pd.isna(p) else t("sin fecha")


def _tramos(meses: list) -> str:
    """«noviembre y diciembre de 2026» o «enero de 2025 a marzo de 2026» si van seguidos."""
    from .procedencia import periodo_txt
    meses = sorted(meses)
    if len(meses) > 2 and (meses[-1] - meses[0]).n == len(meses) - 1:
        return periodo_txt(meses[0], meses[-1])
    nombres = [_nombre_mes(m) for m in meses]
    return unir_lista(nombres) if len(nombres) <= 4 else unir_lista(nombres[:3] + [t("{n} más", n=len(nombres) - 3)])


def _escala(a: pd.DataFrame, b: pd.DataFrame, n_dims: int) -> Optional[float]:
    """La razón constante entre los dos (1.000, 1,19, −1…), si se cumple en todos los meses Y en todos los elementos
    comunes: por meses sola, una meta cambiada a una persona parecía un factor de toda la tabla."""
    razones = []
    for col in ["mes"] + [f"k{i}" for i in range(n_dims)]:      # idioma: no
        if a[col].isna().all() or b[col].isna().all():
            continue
        sa, sb = a.groupby(col)["v"].sum(), b.groupby(col)["v"].sum()
        comunes = [k for k in sa.index.intersection(sb.index) if k != "" and sa[k] and sb[k]]
        if len(comunes) < 2:
            continue
        r = np.array([sa[k] / sb[k] for k in comunes])
        centro = float(np.median(r))
        if abs(centro - 1) <= 0.01 or not np.all(np.abs(r / centro - 1) < 0.002):
            return None
        razones.append(centro)
    return razones[0] if razones else None


def _texto_escala(r: float) -> tuple[str, str]:
    for valor, nombre in ESCALAS:
        for k, mayor in ((valor, True), (1 / valor, False)):
            if abs(r / k - 1) < 0.003:
                if nombre == "signo":
                    return t("Los signos están al revés"), t("Lo que en un archivo es positivo, en el otro es negativo.")
                if nombre == "IVA":
                    return (t("Uno trae el IVA y el otro no"), t("Tu archivo es siempre 19 % más alto: parece que incluye el IVA.") if mayor
                            else t("El otro archivo es siempre 19 % más alto: parece que incluye el IVA."))
                unidad = t("miles") if nombre == "miles" else t("millones")
                return (t("Están en unidades distintas"), t("El otro archivo está en {unidad} y el tuyo en unidades.", unidad=unidad) if mayor
                        else t("Tu archivo está en {unidad} y el otro en unidades.", unidad=unidad))
    return (t("La proporción es siempre la misma"),
            t("Tu archivo es {veces} veces el otro en todos los meses: uno de los dos aplica un factor (impuesto, moneda o descuento).",
              veces=exacto(r, 4)))


def _mejor_dim(a: pd.DataFrame, b: pd.DataFrame, n_dims: int, cuantos_hay: list) -> Optional[int]:
    """La columna donde la diferencia queda en menos manos: por ahí se entiende más rápido. `cuantos_hay`: los valores
    de cada columna en todo el archivo (que todo sea de 1 de 15 asesores dice más que ser de 1 de 4 regiones)."""
    mejor = None
    for i in range(n_dims):
        sa, sb = a.groupby(f"k{i}")["v"].sum(), b.groupby(f"k{i}")["v"].sum()
        d = sa.sub(sb, fill_value=0.0).abs().sort_values(ascending=False)
        if cuantos_hay[i] < 2 or not len(d) or d.sum() <= 0:
            continue
        cuantos = int((d.cumsum() < 0.8 * d.sum()).sum()) + 1
        puntos = (cuantos > 1, round(cuantos / cuantos_hay[i], 3), cuantos)
        if mejor is None or puntos < mejor[0]:
            mejor = (puntos, i)
    return None if mejor is None else mejor[1]


def _por(a: pd.DataFrame, b: pd.DataFrame, i: int) -> pd.DataFrame:
    """Un elemento por fila: nombre, a, b, dif (el que más diferencia pone, primero)."""
    k, n = f"k{i}", f"n{i}"
    nombres = pd.concat([a[[k, n]], b[[k, n]]]).dropna(subset=[n]).drop_duplicates(k).set_index(k)[n].astype(str)
    out = pd.DataFrame({"a": a.groupby(k)["v"].sum(), "b": b.groupby(k)["v"].sum()})
    out["en_a"], out["en_b"] = out["a"].notna(), out["b"].notna()
    out = out.fillna({"a": 0.0, "b": 0.0})
    out["dif"] = out["a"] - out["b"]
    out.insert(0, "nombre", [nombres.get(x, t("(vacío)")) for x in out.index])
    return out.sort_values("dif", key=np.abs, ascending=False)


def _huella(x: pd.DataFrame, n_dims: int, con_valor: bool) -> pd.Series:
    dias = x["fecha"].to_numpy(dtype="datetime64[D]").astype("int64").astype("uint64")
    huella = pd.util.hash_array(dias)
    for i in range(n_dims):
        huella = huella * np.uint64(1_000_003) ^ x[f"h{i}"].to_numpy(dtype="uint64")
    if con_valor:
        huella = huella * np.uint64(1_000_003) ^ pd.util.hash_array((x["v"].round(2) + 0.0).to_numpy(dtype="float64"))
    return pd.Series(huella, index=x.index)


def _sobrantes(h: pd.Series, otra: pd.Series) -> np.ndarray:
    """Posiciones de las filas que están más veces aquí que en el otro lado."""
    veces = h.groupby(h).cumcount() + 1
    return (veces.to_numpy() > h.map(otra.value_counts()).fillna(0).to_numpy())


def comparar(a: dict, b: dict, pares: dict, metrica, tipo: str = "real") -> Optional[dict]:
    """La diferencia de UNA cifra repartida en causas que suman exactamente esa diferencia.

    {"a", "b", "dif", "igual", "causas": [{clave, lado, titulo, texto, hacer, monto, n, filas}], "por_mes", "por_dim", "dims", "resto"}"""
    otro = next((y for x, y in pares["metricas"] if x == metrica), None)
    if otro is None:
        return None
    fa, fb = pares["fecha"] or (None, None)
    dims = pares["dims"]
    meta = tipo == "meta"
    try:
        A = _preparar(a, metrica, fa, [x for x, _ in dims], meta)
        B = _preparar(b, otro, fb, [y for _, y in dims], meta)
    except Exception:
        return None
    nd = len(dims)
    ta, tb = float(A["v"].sum()), float(B["v"].sum())
    salida = {"metrica": metrica, "otro": otro, "tipo": tipo, "a": ta, "b": tb, "dif": ta - tb, "igual": _iguales(ta, tb),
              "na": len(A), "nb": len(B), "dims": [str(x) for x, _ in dims], "causas": [], "fuente_a": a, "fuente_b": b}
    causas = salida["causas"]
    todo_a, todo_b = A, B
    hay = [max(A[f"k{i}"].nunique(), B[f"k{i}"].nunique()) for i in range(nd)]

    def causa(clave, lado, titulo, texto, hacer, qa=None, qb=None, n=None, monto=None, detalle=None, frase=""):
        nonlocal A, B
        sa = float(A.loc[qa, "v"].sum()) if qa is not None else 0.0
        sb = float(B.loc[qb, "v"].sum()) if qb is not None else 0.0
        filas_a = A.loc[qa, "fila"].to_numpy() if qa is not None else np.array([], dtype=int)
        filas_b = B.loc[qb, "fila"].to_numpy() if qb is not None else np.array([], dtype=int)
        causas.append({"clave": clave, "lado": lado, "titulo": titulo, "texto": texto, "hacer": hacer, "frase": frase,
                       "monto": sa - sb if monto is None else monto, "n": int(len(filas_a) + len(filas_b)) if n is None else n,
                       "filas_a": filas_a, "filas_b": filas_b, "detalle": detalle or []})
        if qa is not None:
            A = A[~qa]
        if qb is not None:
            B = B[~qb]

    # 1. Escala
    r = _escala(A, B, nd)
    if r is not None:
        titulo, texto = _texto_escala(r)
        causa("escala", "", titulo, texto, t("Pónganse de acuerdo en la unidad y vuelve a comparar: con eso el resto debería cuadrar."),
              monto=float(B["v"].sum()) * (r - 1), n=0)
        B = B.assign(v=B["v"] * r)
        todo_b = B
    # 2. Meses que solo trae uno
    hay_mes = A["mes"].notna().any() and B["mes"].notna().any()
    if hay_mes:
        meses_a, meses_b = set(A["mes"].dropna()), set(B["mes"].dropna())
        for solo, lado in ((meses_a - meses_b, "a"), (meses_b - meses_a, "b")):
            if solo:
                texto_m = _tramos(list(solo))
                q = (A if lado == "a" else B)["mes"].isin(solo)
                causa("meses", lado, t("Solo en tu archivo: {meses}", meses=texto_m) if lado == "a" else t("Solo en el otro archivo: {meses}", meses=texto_m),
                      t("El otro archivo no trae ese periodo.") if lado == "a" else t("Tu archivo no trae ese periodo."),
                      (t("Compara los mismos meses: filtra {meses} aquí o pide el otro archivo completo.", meses=texto_m) if lado == "a"
                       else t("Pide tu archivo con {meses}, o quítalo del otro.", meses=texto_m)),
                      q if lado == "a" else None, q if lado == "b" else None)
        # 3. El corte: en el último mes común, uno llega más lejos
        comunes = sorted(set(A["mes"].dropna()) & set(B["mes"].dropna()))
        if comunes:
            m = comunes[-1]
            dias_a, dias_b = A.loc[A["mes"] == m, "fecha"], B.loc[B["mes"] == m, "fecha"]
            if dias_a.nunique() >= 3 and dias_b.nunique() >= 3 and dias_a.max() != dias_b.max():
                lado = "a" if dias_a.max() > dias_b.max() else "b"
                corto, largo = min(dias_a.max(), dias_b.max()), max(dias_a.max(), dias_b.max())
                q = ((A if lado == "a" else B)["mes"] == m) & ((A if lado == "a" else B)["fecha"] > corto)
                datos = dict(corto=fecha_larga(corto), largo=fecha_larga(largo))
                causa("corte", lado, t("Cortaron en días distintos"),
                      t("Tu archivo llega hasta el {largo} y el otro hasta el {corto}.", **datos) if lado == "a"
                      else t("Tu archivo llega hasta el {corto} y el otro hasta el {largo}.", **datos),
                      t("Compara hasta el mismo día: el {corto}.", corto=datos["corto"]),
                      q if lado == "a" else None, q if lado == "b" else None)
    # ¿Tienen el mismo detalle? Si sí, se baja hasta cada fila.
    ha, hb = _huella(A, nd, False), _huella(B, nd, False)
    en_b, en_a = ha.isin(set(hb)), hb.isin(set(ha))
    # Las mismas combinaciones y más o menos las mismas filas en cada una: si uno trae 500 facturas donde el otro trae un
    # total, no se comparan fila a fila.
    parejas = (int(en_b.sum()) + 1) / (int(en_a.sum()) + 1)
    mismo_detalle = (nd > 0 and not meta and ha[en_b].nunique() >= 0.5 * max(1, min(ha.nunique(), hb.nunique()))
                     and 0.6 <= parejas <= 1.7)
    if mismo_detalle:
        # 4. Repetidas: la misma fila más veces en un lado
        for lado in ("a", "b"):
            X, Y = (A, B) if lado == "a" else (B, A)
            hx, hy = _huella(X, nd, True), _huella(Y, nd, True)
            extra = pd.Series(_sobrantes(hx, hy) & hx.isin(set(hy)).to_numpy(), index=X.index)
            if extra.any():
                causa("repetidas", lado, t("Filas repetidas en tu archivo") if lado == "a" else t("Filas repetidas en el otro archivo"),
                      t("{n} filas están más veces que en el otro: misma fecha, mismos datos y mismo valor.", n=miles(int(extra.sum()))),
                      t("Confirma si son ventas distintas o la misma fila copiada. Si sobran, quítalas en «🧹 Ordenar y corregir».") if lado == "a"
                      else t("Pide que revisen esas filas: todo indica que se copiaron dos veces."),
                      extra if lado == "a" else None, extra if lado == "b" else None)
    # 5. Elementos que solo trae uno
    for lado in ("a", "b"):
        X, Y = (A, B) if lado == "a" else (B, A)
        mejor = None
        for i in range(nd):
            otros = set(Y[f"k{i}"]) - {""}
            solo = ~X[f"k{i}"].isin(otros) & (X[f"k{i}"] != "")
            # De una columna que no cruza (códigos contra nombres) no se concluye que falte todo el mundo.
            if solo.any() and X.loc[~solo, "v"].abs().sum() >= 0.3 * X["v"].abs().sum() and len(otros):
                peso = float(X.loc[solo, "v"].abs().sum())
                cuantos = X.loc[solo, f"k{i}"].nunique()
                if mejor is None or (peso, -cuantos) > (mejor[1], -mejor[2]):
                    mejor = (i, peso, cuantos, solo)
        if mejor and mejor[1] > 0:
            i, _peso, cuantos, solo = mejor
            nombres = X.loc[solo].groupby(f"n{i}")["v"].sum().abs().sort_values(ascending=False).index.astype(str).tolist()
            lista = unir_lista(nombres[:4] + ([t("{n} más", n=cuantos - 4)] if cuantos > 4 else []))
            columna = str(dims[i][0])
            causa("elementos", lado, t("{columna}: solo en tu archivo", columna=columna) if lado == "a" else t("{columna}: solo en el otro archivo", columna=columna),
                  t("El otro archivo no trae a {nombres}.", nombres=lista) if lado == "a" else t("Tu archivo no trae a {nombres}.", nombres=lista),
                  t("Pregunta si se quedó por fuera a propósito o si el otro informe está incompleto.") if lado == "a"
                  else t("Revisa si a tu archivo le falta esa parte o si no te corresponde."),
                  solo if lado == "a" else None, solo if lado == "b" else None,
                  detalle=_detalle(_por(*((X[solo], Y[:0]) if lado == "a" else (Y[:0], X[solo])), i)),
                  frase=(t("el otro archivo no trae a {nombres}", nombres=lista) if lado == "a" else t("tu archivo no trae a {nombres}", nombres=lista)))
    # 6–7. Lo que queda
    if mismo_detalle:
        _fila_a_fila(A, B, nd, causa, hay)
        queda = float(A["v"].sum() - B["v"].sum())
    else:
        queda = float(A["v"].sum() - B["v"].sum())
    if abs(queda) > max(abs(ta), abs(tb), 1.0) * IGUAL + 0.005:
        i = _mejor_dim(A, B, nd, hay)
        detalle = [] if i is None else _detalle(_por(A, B, i))
        columna = None if i is None else str(dims[i][0])
        causas.append({"clave": "resto", "lado": "", "titulo": t("El mismo periodo y la misma gente, con otro valor"),
                       "texto": (t("Los dos traen lo mismo, pero no suman igual. Por {columna}, la diferencia está en {nombres}.",
                                   columna=columna, nombres=unir_lista([f"{d['nombre']} ({_con_signo(d['dif'])})" for d in detalle[:3]]))
                                 if detalle else t("Los dos traen lo mismo, pero no suman igual.")),
                       "hacer": t("Pide el otro archivo con el detalle (factura por factura) y vuelve a comparar: ahí se ve la fila exacta."),
                       "monto": queda, "n": 0, "filas_a": np.array([], dtype=int), "filas_b": np.array([], dtype=int), "detalle": detalle})
    causas[:] = sorted((c for c in causas if c["n"] or abs(c["monto"]) > 0.005), key=lambda c: -abs(c["monto"]))
    salida["por_mes"] = _meses(todo_a, todo_b) if hay_mes else []
    salida["por_dim"] = {str(dims[i][0]): _por(todo_a, todo_b, i) for i in range(nd)}
    i = _mejor_dim(todo_a, todo_b, nd, hay)
    salida["dim"] = None if i is None else str(dims[i][0])
    salida["escala"] = r
    return salida


def _fila_a_fila(A, B, nd, causa, hay: list) -> None:
    """Registros que solo trae uno y valores que cambiaron (misma fecha y mismos datos, otro valor)."""
    hx, hy = _huella(A, nd, True), _huella(B, nd, True)
    solo_a = pd.Series(_sobrantes(hx, hy), index=A.index)
    solo_b = pd.Series(_sobrantes(hy, hx), index=B.index)
    if not solo_a.any() and not solo_b.any():
        return
    ka, kb = _huella(A[solo_a], nd, False), _huella(B[solo_b], nd, False)
    cambian = set(ka) & set(kb)
    qa, qb = solo_a.copy(), solo_b.copy()
    qa[solo_a] = ka.isin(cambian).to_numpy()
    qb[solo_b] = kb.isin(cambian).to_numpy()
    if qa.any() or qb.any():
        i = _mejor_dim(A[qa], B[qb], nd, hay)
        detalle = [] if i is None else _detalle(_por(A[qa], B[qb], i))
        causa("valores", "", t("Mismos registros, otro valor"),
              t("{n} registros tienen la misma fecha y los mismos datos, pero otro valor.", n=miles(int(max(qa.sum(), qb.sum()))))
              + (" " + t("Casi todo está en {nombres}.", nombres=unir_lista([f"{d['nombre']} ({_con_signo(d['dif'])})" for d in detalle[:3]])) if detalle else ""),
              t("Mira esas filas abajo y confirma cuál es el valor bueno: alguien las corrigió en un solo archivo."),
              qa, qb, n=int(max(qa.sum(), qb.sum())), detalle=detalle)
    for lado, q in (("a", solo_a & ~qa), ("b", solo_b & ~qb)):
        if q.any():
            causa("registros", lado, t("Registros que solo están en tu archivo") if lado == "a" else t("Registros que solo están en el otro archivo"),
                  t("{n} registros no aparecen en el otro.", n=miles(int(q.sum()))) if lado == "a" else t("{n} registros no aparecen en el tuyo.", n=miles(int(q.sum()))),
                  t("Revísalos abajo: pueden ser ventas cargadas después o anuladas en el otro.") if lado == "a"
                  else t("Revísalos abajo: pueden ser ventas que a tu archivo todavía no le llegan."),
                  q if lado == "a" else None, q if lado == "b" else None)


def _detalle(tabla: pd.DataFrame, n: int = 8) -> list[dict]:
    tabla = tabla[tabla["dif"].abs() > 0.005].head(n)
    return [{"nombre": str(f["nombre"]), "dif": float(f["dif"]), "a": float(f["a"]), "b": float(f["b"])} for _, f in tabla.iterrows()]


def _meses(A: pd.DataFrame, B: pd.DataFrame) -> list[dict]:
    sa, sb = A.groupby("mes")["v"].sum(), B.groupby("mes")["v"].sum()
    return [{"mes": str(m), "nombre": mes_y_anio(m), "a": float(sa[m]) if m in sa.index else None, "b": float(sb[m]) if m in sb.index else None,
             "dif": float(sa.get(m, 0.0) - sb.get(m, 0.0)), "igual": m in sa.index and m in sb.index and _iguales(float(sa[m]), float(sb[m]))}
            for m in sorted(set(sa.index) | set(sb.index))]


def _con_signo(v: float) -> str:
    return ("+" if v > 0 else "") + _fmt(v)


# ── Decirlo ───────────────────────────────────────────────────────────────
def lectura(r: dict, filas: list[dict]) -> dict:
    """La conclusión de la comparación: {tono, titular, texto, cifras}."""
    nombre = next((f["nombre"] for f in filas if f["metrica"] == r["metrica"] and f["tipo"] == r["tipo"]), str(r["metrica"]))
    cifras = [{"etiqueta": t("Tu archivo"), "valor": _fmt(r["a"]), "nota": exacto(r["a"])},
              {"etiqueta": t("El otro archivo"), "valor": _fmt(r["b"]), "nota": exacto(r["b"])},
              {"etiqueta": t("Diferencia"), "valor": _con_signo(r["dif"]) if not r["igual"] else "0", "tono": "bien" if r["igual"] else "",
               "nota": t("{parte} de tu total", parte=pct(abs(r["dif"] / r["a"]) * 100, 1)) if r["a"] and not r["igual"] else t("cuadran")},
              {"etiqueta": t("Registros"), "valor": miles(r["na"]), "nota": t("el otro trae {n}", n=miles(r["nb"]))}]
    if r["igual"]:
        if r["causas"]:
            return {"tono": "alerta", "cifras": cifras, "titular": t("{cifra} suma lo mismo, pero por dentro no es igual", cifra=nombre),
                    "texto": t("Las diferencias se compensan: una sube lo que la otra baja. Míralas antes de darlo por bueno.")}
        return {"tono": "bien", "cifras": cifras, "titular": t("{cifra} cuadra en los dos archivos", cifra=nombre),
                "texto": t("Mismo total, mes por mes y uno por uno. Si los informes dan distinto, la diferencia está en los filtros o en el "
                           "periodo de cada informe: escribe la cifra del otro en la primera pestaña.")}
    c = r["causas"][0]
    bruto = sum(abs(x["monto"]) for x in r["causas"]) or 1.0
    parte = abs(c["monto"]) / bruto
    return {"tono": "alerta", "cifras": cifras,
            "titular": t("No cuadran por {dif}: {causa}", dif=_fmt(abs(r["dif"])), causa=c.get("frase") or c["titulo"][:1].lower() + c["titulo"][1:]),
            "texto": (t("Esa sola causa explica toda la diferencia.") if len(r["causas"]) == 1
                      else t("Son {n} causas y suman exactamente la diferencia. La primera pesa el {parte}.", n=len(r["causas"]), parte=pct(parte * 100, 0)))
            + ("" if c.get("frase") else " " + c["texto"])}


def registros(r: dict, causa: dict, lado: str) -> pd.DataFrame:
    """Las filas de una causa, con las columnas de su archivo."""
    fuente = r["fuente_a"] if lado == "a" else r["fuente_b"]
    filas = causa["filas_a"] if lado == "a" else causa["filas_b"]
    if r["tipo"] == "meta":
        from .contexto import metas_de
        tabla, _ = metas_de(fuente["df"], fuente["schema"], r["metrica"] if lado == "a" else r["otro"])
        tabla = tabla.assign(_mes=tabla["_mes"].astype(str)).rename(columns={"_mes": t("Mes"), "Meta": t("Meta")})
        return tabla.iloc[filas]
    return fuente["df"].iloc[filas]
