"""Motor de comparación entre múltiples archivos/periodos.
No presupone nombres de columnas: utiliza el esquema semántico detectado por el proyecto.
"""
from __future__ import annotations

from core.idioma import fecha_larga, idioma, t
from .numeric import numeric_series, safe_sum, safe_mean
from .dates import format_month_year, a_datetime

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

import numpy as np
import pandas as pd


def _norm(v: Any) -> str:
    s = "" if v is None else str(v)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-zA-Z0-9]+", " ", s).strip().lower()
    return s


def _semantic_map(schema: dict) -> dict[str, list[str]]:
    out = {}
    sem = schema.get("semantic", {}) or {}
    for item in sem.get("columns", []) or []:
        out.setdefault(item.get("semantic_type", "unknown"), []).append(item.get("column"))
    return out


def _concept(col: str, schema: dict) -> str:
    for item in (schema.get("semantic", {}) or {}).get("columns", []) or []:
        if item.get("column") == col:
            return item.get("semantic_type", "unknown")
    t = schema.get("types", {}).get(col, "")
    if t == "Moneda": return "revenue"
    if t == "Cantidad": return "quantity"
    if t == "Porcentaje": return "percentage"
    if t == "Puntuación": return "rating"
    if t == "Edad": return "age"
    if col in schema.get("dates", []): return "date"
    if col in schema.get("geography", []): return "city"
    if col in schema.get("categorical", []): return "category"
    return "unknown"


def _is_dimension(col: str, schema: dict) -> bool:
    return (col in schema.get("categorical", []) or col in schema.get("geography", [])) and col not in schema.get("metrics", []) and col not in schema.get("ids", [])


def _is_metric(col: str, schema: dict) -> bool:
    return col in schema.get("metrics", []) and col not in schema.get("ids", [])


def _metric_operation(col: str, schema: dict) -> str:
    concept = _concept(col, schema)
    if concept in {"price", "rating", "age", "percentage", "discount", "margin"}:
        return "mean"
    if concept in {"revenue", "profit", "cost", "quantity", "count"}:
        return "sum"
    typ = str(schema.get("types", {}).get(col, "")).lower()
    if "porcentaje" in typ or "puntuacion" in typ or "edad" in typ or "precio" in typ:
        return "mean"
    return "sum"


def _metric_label(op: str) -> str:
    return {"sum": "Total", "mean": "Promedio"}.get(op, "Valor")


def _match_columns(schema_a: dict, schema_b: dict, df_a: pd.DataFrame, df_b: pd.DataFrame) -> list[dict]:
    a_cols = list(df_a.columns)
    b_cols = list(df_b.columns)
    used = set()
    matches = []
    for a in a_cols:
        ca = _concept(a, schema_a)
        best = None
        for b in b_cols:
            if b in used:
                continue
            cb = _concept(b, schema_b)
            name_score = SequenceMatcher(None, _norm(a), _norm(b)).ratio()
            semantic_score = 1.0 if ca != "unknown" and ca == cb else 0.0
            # Same role + vaguely similar name is enough. Also allow explicit same names.
            score = 0.78 * semantic_score + 0.22 * name_score
            if _norm(a) == _norm(b):
                score = max(score, 0.98)
            if ca == cb and ca not in {"unknown", "category"}:
                score = max(score, 0.88)
            if score >= 0.72:
                if best is None or score > best[0]:
                    best = (score, b, cb)
        if best:
            used.add(best[1])
            matches.append({"a": a, "b": best[1], "score": round(best[0], 3), "concept": ca if ca != "unknown" else best[2]})
    return matches


def _rango_periodo(df: pd.DataFrame, schema: dict):
    fechas = next((c for c in schema.get("dates", []) if c in df.columns), None)
    if fechas is not None:
        valores = a_datetime(df[fechas]).dropna()
        if not valores.empty:
            return valores.min(), valores.max()
    return None


def _period_label(filename: str, rango) -> str:
    if rango is not None:
        inicio, fin = rango
        if inicio.to_period("M") == fin.to_period("M"):
            return format_month_year(inicio, full=True)
        if idioma() == "en":
            return t("{desde} – {hasta}", desde=fecha_larga(inicio), hasta=fecha_larga(fin))
        return f"{inicio:%d/%m/%Y} – {fin:%d/%m/%Y}"
    stem = re.sub(r"\.(xlsx|xls|csv)$", "", filename, flags=re.I)
    # 2024-enero / enero 2024 / 2024 enero
    return stem.replace("_", " ").replace("-", " ").strip()


def etiqueta_periodo(archivo: dict) -> str:
    if "rango_periodo" in archivo:
        return _period_label(archivo["filename"], archivo["rango_periodo"])
    return archivo["label"]


def _profile_for_comparison(workbook: dict) -> tuple[str, pd.DataFrame, dict]:
    candidates = []
    for name, item in workbook["sheets"].items():
        df = item["processed"]
        schema = item["profile"]["schema"]
        score = len(df) + 500 * len(schema.get("metrics", [])) + 300 * len(schema.get("dates", [])) + 100 * len(schema.get("categorical", []))
        candidates.append((score, name, df, schema))
    _, name, df, schema = max(candidates, key=lambda x: x[0])
    return name, df.copy(), schema


def _common_column_map(files: list[dict], predicate) -> dict[str, dict[str, str]]:
    """Encuentra columnas (que cumplan `predicate`) presentes conceptualmente
    en TODOS los archivos a la vez, aunque el nombre varíe entre ellos.
    Base compartida por common_dimension_map y common_metric_map.
    """
    if not files:
        return {}
    reference = files[0]
    ref_cols = [c for c in reference["df"].columns if predicate(c, reference["schema"])]
    result: dict[str, dict[str, str]] = {}
    for ref_col in ref_cols:
        ref_concept = _concept(ref_col, reference["schema"])
        mapping = {reference["filename"]: ref_col}
        ok = True
        for f in files[1:]:
            best, best_score = None, -1.0
            for c in f["df"].columns:
                if not predicate(c, f["schema"]):
                    continue
                c_concept = _concept(c, f["schema"])
                name_score = SequenceMatcher(None, _norm(ref_col), _norm(c)).ratio()
                semantic_score = 1.0 if ref_concept != "unknown" and ref_concept == c_concept else 0.0
                score = 0.78 * semantic_score + 0.22 * name_score
                if _norm(ref_col) == _norm(c):
                    score = max(score, 0.98)
                if ref_concept == c_concept and ref_concept != "unknown":
                    score = max(score, 0.85)
                if score > best_score:
                    best_score, best = score, c
            if best is not None and best_score >= 0.72:
                mapping[f["filename"]] = best
            else:
                ok = False
                break
        if ok and len(mapping) == len(files) and ref_col not in result:
            result[ref_col] = mapping
    return result


def common_dimension_map(files: list[dict]) -> dict[str, dict[str, str]]:
    """Encuentra dimensiones (categorías) presentes conceptualmente en TODOS
    los archivos a la vez, aunque el nombre de columna varíe entre ellos.
    Devuelve algo como {"Región": {"archivo1.xlsx": "Region", "archivo2.xlsx": "REGION_"}}
    para poder filtrar cada archivo por su propia columna equivalente.
    Solo se ofrece como filtro una dimensión que de verdad exista en TODOS
    los archivos cargados, no solo en algunos.
    """
    return _common_column_map(files, _is_dimension)


def common_metric_map(files: list[dict]) -> dict[str, dict[str, str]]:
    """Igual que common_dimension_map, pero para métricas numéricas. Sirve
    para mostrar los valores de cada archivo bajo un mismo nombre de columna
    en la tabla de registros combinados, en vez de columnas duplicadas como
    'Ventas' y 'VENTAS' y 'Ventas_Totales'."""
    return _common_column_map(files, _is_metric)


def common_date_map(files: list[dict]) -> dict[str, dict[str, str]]:
    """Igual que las anteriores, pero para columnas de fecha, así 'Fecha'
    también queda unificada en la tabla combinada en vez de una columna
    de fecha distinta por cada archivo."""
    def _is_date_col(col, schema):
        return col in (schema.get("dates") or [])
    return _common_column_map(files, _is_date_col)


def combined_records_table(files: list[dict], max_rows: int = 5000) -> pd.DataFrame:
    """Junta las filas de los archivos (ya filtrados) en una sola tabla, para
    ver el detalle real, no solo agregados. Las dimensiones, fechas y
    métricas que se lograron emparejar entre archivos quedan bajo un mismo
    nombre de columna; el resto de columnas propias de cada archivo se
    conservan con su nombre original. No inventa datos: lo que un archivo no
    tiene, queda vacío para ese archivo en vez de romper la tabla.
    """
    if not files:
        return pd.DataFrame()
    dim_map = common_dimension_map(files)
    metric_map = common_metric_map(files)
    date_map = common_date_map(files)
    rows = []
    for f in files:
        sub = f["df"]
        if sub is None or sub.empty:
            continue
        out = pd.DataFrame(index=sub.index)
        out[t("Archivo")] = f["filename"]
        out[t("Periodo")] = etiqueta_periodo(f)
        used_cols = set()
        for label, mapping in date_map.items():
            col = mapping.get(f["filename"])
            out[label] = sub[col] if col and col in sub.columns else None
            if col:
                used_cols.add(col)
        for label, mapping in dim_map.items():
            col = mapping.get(f["filename"])
            out[label] = sub[col] if col and col in sub.columns else None
            if col:
                used_cols.add(col)
        for label, mapping in metric_map.items():
            col = mapping.get(f["filename"])
            out[label] = sub[col] if col and col in sub.columns else None
            if col:
                used_cols.add(col)
        # Columnas propias de este archivo que no se lograron emparejar con
        # ningún otro (p. ej. algo que solo existe en uno de los 6 excel).
        for c in sub.columns:
            if c not in used_cols:
                out[f"{c} ({f['filename']})"] = sub[c]
        rows.append(out)
    if not rows:
        return pd.DataFrame()
    combined = pd.concat(rows, ignore_index=True, sort=False)
    if len(combined) > max_rows:
        combined = combined.head(max_rows)
    return combined


def dimension_filter_options(files: list[dict], dim_map: dict[str, str]) -> list[str]:
    """Unión de valores disponibles para una dimensión ya mapeada por archivo."""
    values: set[str] = set()
    for f in files:
        col = dim_map.get(f["filename"])
        if col and col in f["df"].columns:
            values.update(v for v in f["df"][col].dropna().astype(str).str.strip().unique().tolist() if v)
    return sorted(values, key=str.casefold)


def apply_dimension_filters(files: list[dict], selections: dict[str, list[str]], dimension_maps: dict[str, dict[str, str]]) -> list[dict]:
    """selections: {"Región": ["Norte","Centro"]}. Filtra cada archivo por su
    propia columna equivalente a esa dimensión (pueden llamarse distinto en
    cada uno). Si un archivo no tiene esa dimensión mapeada, se deja tal cual
    en vez de vaciarlo por error.
    """
    if not selections:
        return files
    out = []
    for f in files:
        df = f["df"]
        for dim_label, values in selections.items():
            if not values:
                continue
            col = (dimension_maps.get(dim_label) or {}).get(f["filename"])
            if col and col in df.columns:
                df = df[df[col].astype(str).str.strip().isin(values)]
        out.append({**f, "df": df})
    return out


def prepare_comparison(workbooks: list[dict]) -> dict:
    prepared = []
    for wb in workbooks:
        sheet, df, schema = _profile_for_comparison(wb)
        rango = _rango_periodo(df, schema)
        prepared.append({
            "filename": wb["filename"],
            "sheet": sheet,
            "df": df,
            "schema": schema,
            "rango_periodo": rango,
            "label": _period_label(wb["filename"], rango),
        })
    prepared = _chronological_or_original_order(prepared)
    return {"files": prepared}


def _chronological_or_original_order(prepared: list[dict]) -> list[dict]:
    # If every selected item has a usable date, compare chronologically
    # regardless of upload/selection order. Otherwise preserve that order.
    # Factored out of prepare_comparison() so prepare_sheet_comparison()
    # (misma idea, pero para hojas de UN Excel en vez de archivos distintos)
    # pueda aplicar exactamente el mismo criterio de orden sin copiarlo.
    date_keys = []
    all_dated = True
    for item in prepared:
        dates = [c for c in item["schema"].get("dates", []) if c in item["df"].columns]
        if not dates:
            all_dated = False
            break
        vals = a_datetime(item["df"][dates[0]]).dropna()
        if vals.empty:
            all_dated = False
            break
        date_keys.append((vals.min(), item))
    if all_dated:
        return [item for _, item in sorted(date_keys, key=lambda z: z[0])]
    return prepared


def prepare_sheet_comparison(workbook: dict, sheet_names: list[str]) -> dict:
    """Igual que `prepare_comparison()`, pero comparando HOJAS de un mismo
    Excel en vez de archivos distintos — misma forma de datos exacta que
    espera `build_comparison()` (y por lo tanto la misma UI de
    `ui/comparison.py::render_comparison`), solo cambia de dónde salen los
    "archivos" a comparar: de `workbook["sheets"]` en vez de una lista de
    workbooks subidos por separado.
    """
    prepared = []
    for name in sheet_names:
        item = workbook["sheets"].get(name)
        if not item:
            continue
        df = item["processed"]
        schema = item["profile"]["schema"]
        rango = _rango_periodo(df, schema)
        prepared.append({
            "filename": name,
            "sheet": name,
            "df": df.copy(),
            "schema": schema,
            "rango_periodo": rango,
            "label": _period_label(name, rango),
        })
    prepared = _chronological_or_original_order(prepared)
    return {"files": prepared}


def recommend_multi_sheet_tool(workbook: dict) -> dict:
    """Decide qué herramienta de "varias hojas" tiene más sentido para este
    Excel en concreto — sin adivinar: cuenta cuántas dimensiones, métricas y
    fechas conceptualmente iguales comparten TODAS las hojas con datos,
    reutilizando el mismo emparejamiento que ya usa `combined_records_table`.

    No todas las hojas de un Excel son comparables entre sí (algunas pueden
    traer información extra sin relación con las demás) — por eso esto es
    una recomendación explicada ("comparten N campos"), no una regla
    obligatoria: la persona sigue eligiendo qué herramienta usar.
    """
    sheets = {
        name: item for name, item in (workbook.get("sheets") or {}).items()
        if isinstance(item, dict) and isinstance(item.get("processed"), pd.DataFrame) and not item["processed"].empty
    }
    names = list(sheets.keys())
    if len(names) < 2:
        return {"tool": "buscar", "reason": t("Solo hay una hoja con datos utilizables; todavía no hay nada que combinar o comparar."), "shared": 0, "sheet_names": names}

    files = [{"filename": n, "df": sheets[n]["processed"], "schema": sheets[n]["profile"]["schema"]} for n in names]
    shared = len(common_dimension_map(files)) + len(common_metric_map(files)) + len(common_date_map(files))
    if shared >= 2:
        tool = "combinar"
        reason = (
            t('Tus {n} hojas comparten al menos {compartidos} campo(s) con el mismo significado (misma fecha, '
                'categoría o métrica, aunque el nombre de columna varíe) — se pueden combinar en una sola vista con '
                'todas las herramientas del panel.',
                n=len(names),
                compartidos=shared)
        )
    else:
        tool = "buscar"
        reason = (
            t('Tus {n} hojas no comparten suficientes columnas parecidas como para combinarlas con confianza — '
                'puede que traigan información distinta entre sí. Mejor empieza por el buscador para encontrar algo '
                'específico en cualquiera de ellas.',
                n=len(names))
        )
    return {"tool": tool, "reason": reason, "shared": shared, "sheet_names": names}


def _aggregate(df: pd.DataFrame, col: str, schema: dict) -> float:
    s = pd.to_numeric(df[col], errors="coerce")
    if _metric_operation(col, schema) == "mean":
        return safe_mean(s) if s.notna().any() else 0.0
    return safe_sum(s) if s.notna().any() else 0.0


def _pct_change(old: float, new: float) -> float | None:
    if old is None or new is None or pd.isna(old) or pd.isna(new):
        return None
    if old == 0:
        return None
    return (new - old) / abs(old) * 100.0


def _compare_metric_pair(old: dict, new: dict, match: dict) -> dict:
    a, b = match["a"], match["b"]
    ov = _aggregate(old["df"], a, old["schema"])
    nv = _aggregate(new["df"], b, new["schema"])
    return {
        "nombre": a,
        "columna_nueva": b,
        "operacion": _metric_operation(a, old["schema"]),
        "etiqueta_operacion": _metric_label(_metric_operation(a, old["schema"])),
        "anterior": ov,
        "actual": nv,
        "cambio": (nv - ov) if not pd.isna(ov) and not pd.isna(nv) else np.nan,
        "cambio_pct": _pct_change(ov, nv),
    }


def _dimension_changes(old: dict, new: dict, metric_match: dict, dimension_match: dict) -> pd.DataFrame:
    old_dim, new_dim = dimension_match["a"], dimension_match["b"]
    old_metric, new_metric = metric_match["a"], metric_match["b"]
    op = _metric_operation(old_metric, old["schema"])
    def agg(d, dim, met, schema):
        tmp = d[[dim, met]].copy()
        tmp[met] = pd.to_numeric(tmp[met], errors="coerce")
        tmp[dim] = tmp[dim].fillna("Sin dato").astype(str).str.strip()
        tmp = tmp[tmp[met].notna()]
        if op == "mean":
            return tmp.groupby(dim, dropna=False)[met].mean()
        return tmp.groupby(dim, dropna=False)[met].sum()
    a = agg(old["df"], old_dim, old_metric, old["schema"])
    b = agg(new["df"], new_dim, new_metric, new["schema"])
    joined = pd.concat([a.rename("anterior"), b.rename("actual")], axis=1).fillna(0)
    joined["cambio"] = joined["actual"] - joined["anterior"]
    joined["cambio_pct"] = np.where(joined["anterior"] != 0, joined["cambio"] / joined["anterior"].abs() * 100, np.nan)
    joined.index.name = "categoria"
    return joined.reset_index().sort_values("cambio", ascending=False)


def texto_senal(senal: dict) -> str:
    codigo = senal.get("codigo")
    if codigo == "dimension":
        return t(
            "{dimension}: {sube} presenta la mayor mejora y {baja} la mayor caída en términos absolutos.",
            dimension=senal["dimension"], sube=senal["sube"], baja=senal["baja"],
        )
    metrica = senal.get("metrica")
    if codigo == "estable":
        return t("{metrica} se mantuvo estable frente al periodo anterior.", metrica=metrica)
    if codigo in {"subio", "bajo"}:
        texto = ("{metrica} aumentó {cambio}% frente al periodo anterior." if codigo == "subio"
                 else "{metrica} disminuyó {cambio}% frente al periodo anterior.")
        return t(texto, metrica=metrica, cambio=f"{abs(senal['cambio']):.1f}")
    return senal.get("texto", "")


def build_comparison(prepared: dict) -> dict:
    files = prepared["files"]
    if len(files) < 2:
        raise ValueError(t("Se necesitan al menos dos archivos para comparar."))
    first, last = files[0], files[-1]
    matches = _match_columns(first["schema"], last["schema"], first["df"], last["df"])
    metric_matches = [m for m in matches if _is_metric(m["a"], first["schema"]) and _is_metric(m["b"], last["schema"])]
    dim_matches = [m for m in matches if _is_dimension(m["a"], first["schema"]) and _is_dimension(m["b"], last["schema"])]
    metrics = [_compare_metric_pair(first, last, m) for m in metric_matches]

    # A previous-vs-latest view is the most actionable when there are >2 files.
    previous = files[-2]
    prev_matches = _match_columns(previous["schema"], last["schema"], previous["df"], last["df"])
    prev_metric_matches = [m for m in prev_matches if _is_metric(m["a"], previous["schema"]) and _is_metric(m["b"], last["schema"])]
    recent_metrics = [_compare_metric_pair(previous, last, m) for m in prev_metric_matches]

    dimension_results = []
    # Compare dimensions against the first/last and select the best metric available.
    chosen_metric = metric_matches[0] if metric_matches else None
    if chosen_metric:
        for dm in dim_matches[:8]:
            try:
                table = _dimension_changes(first, last, chosen_metric, dm)
                dimension_results.append({"dimension": dm["a"], "dimension_nueva": dm["b"], "metric": chosen_metric["a"], "table": table})
            except Exception:
                pass

    history_rows = []
    # Build a compact series for every metric shared across all files.
    if files:
        for m in metric_matches:
            rows = []
            for f in files:
                best_col = None
                best_score = -1
                for c in f["df"].columns:
                    if not _is_metric(c, f["schema"]):
                        continue
                    concept_match = _concept(m["a"], first["schema"]) == _concept(c, f["schema"])
                    score = (1.0 if concept_match else 0.0) + SequenceMatcher(None, _norm(m["a"]), _norm(c)).ratio() * 0.2
                    if score > best_score:
                        best_score, best_col = score, c
                if best_col:
                    rows.append({"periodo": f["label"], "archivo": f["filename"], "valor": _aggregate(f["df"], best_col, f["schema"])})
            if rows:
                history_rows.append({"metrica": m["a"], "operacion": _metric_label(_metric_operation(m["a"], first["schema"])), "serie": pd.DataFrame(rows)})

    # Los códigos y los datos permiten renderizar las señales al cambiar de idioma.
    signals = []
    for m in recent_metrics:
        cambio = m["cambio_pct"]
        if cambio is None:
            continue
        codigo, tono = ("subio", "positive") if cambio > 0 else (
            ("bajo", "warning") if cambio < 0 else ("estable", "info")
        )
        signals.append({"tipo": tono, "codigo": codigo, "metrica": m["nombre"], "cambio": cambio})
    for dr in dimension_results:
        tabla = dr["table"]
        if not tabla.empty:
            sube, baja = tabla.iloc[0], tabla.sort_values("cambio").iloc[0]
            signals.append({
                "tipo": "positive" if sube["cambio"] >= 0 else "warning",
                "codigo": "dimension", "dimension": dr["dimension"],
                "sube": sube["categoria"], "baja": baja["categoria"],
            })
            break
    for senal in signals:
        senal["texto"] = texto_senal(senal)

    return {
        "files": files,
        "first": first,
        "last": last,
        "previous": previous,
        "matches": matches,
        "metric_matches": metric_matches,
        "dimension_matches": dim_matches,
        "metrics": metrics,
        "recent_metrics": recent_metrics,
        "dimension_results": dimension_results,
        "history": history_rows,
        "signals": signals[:8],
    }
