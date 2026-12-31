"""Datos planos para la hoja ejecutiva semanal. Sin Streamlit ni formato PDF."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .idioma import fecha_larga, idioma, t
from .mes_sin_cerrar import nota


def _texto(valor) -> str:
    if valor is None or pd.isna(valor):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "<na>", "none") else texto


def _frase(texto: str) -> str:
    """Toma la primera oración sin perder puntuación ni énfasis markdown."""
    texto = _texto(texto)
    for i, caracter in enumerate(texto):
        if caracter in ".!?" and (i + 1 == len(texto) or texto[i + 1].isspace()):
            return texto[:i + 1]
    return texto


def _alcance(filtros) -> str:
    if not filtros:
        return t("Vista completa")
    partes = []
    for columna, valor in filtros.items():
        if valor is None:
            continue
        if isinstance(valor, (list, tuple, set)):
            if not valor:
                continue
            valor = ", ".join(map(str, valor))
        elif isinstance(valor, str) and not valor:
            continue
        partes.append(f"{columna}: {valor}")
    return " · ".join(partes) if partes else t("Vista completa")


def _equipo(df, schema, resumen, metas, metrica):
    bloque = (resumen.get("bloques") or {}).get("por_dim") or {}
    if not bloque:
        return {"marca": None, "n": 0, "filas": [], "nota": ""}
    from . import como_vamos as CV
    from .explorador import columna_fecha
    fecha = columna_fecha(df, schema)
    cv = CV.como_vamos(df, fecha, metrica, metas, resumen.get("dim"))
    if cv is None:
        return {"marca": bloque.get("marca"), "n": bloque.get("n", 0), "filas": [], "nota": ""}
    # Usa la misma lectura del Tablero, solo sin su límite visual de diez filas.
    from .resumen_dia import _por_dim
    completo = _por_dim(cv, limite=len(cv["por_dim"]) or 1)
    if not completo:
        return {"marca": bloque.get("marca"), "n": bloque.get("n", 0), "filas": [], "nota": ""}
    filas = [f for f in completo["filas"] if _texto(f.get("nombre")) != "(sin cruce)"]
    filas = [f for f in filas if _texto(f.get("nombre")).lower() not in ("nan", "<na>", "none", "")]
    con_meta = bool(completo.get("con_meta"))
    if not con_meta:
        def variacion(fila):
            texto = str(fila.get("var", "")).replace("%", "").replace(",", "" if idioma() == "en" else ".").strip()
            try:
                return float(texto.replace(" ", ""))
            except (TypeError, ValueError):
                return 0.0

        escala = max((abs(variacion(f)) for f in filas), default=0.0) or 1.0
        for fila in filas:
            fila["barra"] = min(100.0, abs(variacion(fila)) / escala * 100)
    if len(filas) > 12:
        if con_meta:
            ordenadas = sorted(filas, key=lambda f: float(f.get("w") or 0), reverse=True)
            elegidas = ordenadas[:6] + ordenadas[-6:]
        else:
            ordenadas = sorted(filas, key=variacion, reverse=True)
            elegidas = ordenadas[:6] + ordenadas[-6:]
        filas = elegidas
        nota = t("y {n} más", n=max(0, int(completo.get("n", len(ordenadas))) - 12))
    else:
        nota = ""
    return {"marca": completo.get("marca"), "n": int(completo.get("n", len(filas))), "filas": filas,
            "nota": nota, "con_meta": con_meta, "dim": completo.get("dim")}


def datos_informe(df, schema, dashboard, metas=None, metrica=None, workbook=None,
                  sheet=None, filtros=None) -> dict | None:
    """Construye los datos para el informe de una página con las cifras del panel."""
    if df is None or df.empty:
        return None
    from .explorador import columna_fecha
    from .resumen_dia import _jugadas, metrica_principal, metas_disponibles, resumen_del_dia

    fecha = columna_fecha(df, schema or {})
    if not fecha:
        return None
    metrica = metrica or metrica_principal(df, schema or {}, dashboard)
    if metas is None:
        metas, _origen, _aviso = metas_disponibles(df, schema or {}, metrica, fecha, workbook, sheet, filtros)
    resumen = resumen_del_dia(df, schema or {}, dashboard, metas, metrica)
    if not resumen:
        return None
    corte = resumen["corte"]
    corte_texto = corte["texto"]
    anio = str(corte.get("mes", "")).rsplit(" ", 1)[-1]
    if anio.isdigit() and anio not in corte_texto:
        corte_texto += f", {anio}" if idioma() == "en" else f" de {anio}"  # idioma: no
    equipo = _equipo(df, schema or {}, resumen, metas, metrica)
    conclusion = {"titular": _texto(resumen.get("titular")),
                  "texto": _frase((resumen.get("frases") or [""])[0]),
                  "estado": resumen.get("estado", "neutro")}
    from . import clientes as CL
    from .diagnostics import _fmt
    clientes = None
    analisis = None
    cliente = CL.columna_cliente(df, schema or {})
    if cliente:
        responsable = CL.columna_responsable(df, schema or {}, cliente)
        analisis = CL.analisis_clientes(df, schema or {}, metrica, cliente, responsable)
        if analisis:
            lectura = CL.lectura_clientes(analisis)
            clientes = {"titular": lectura["titular"], "estado": lectura["estado"],
                        "llamar": [{"cliente": _texto(x.get("cliente")),
                                    "responsable": _texto(x.get("responsable")),
                                    "valor": _fmt(x.get("valor_mensual")),
                                    "que_decirle": _texto(x.get("que_decirle"))}
                                   for x in analisis.get("llamar", [])[:5]]}
    from .mensajes import lectura_mensajes, mensajes_del_dia
    mensajes_raw = mensajes_del_dia(df, schema or {}, metas, metrica, resumen.get("dim"), dashboard,
                                    _resumen=resumen, _analisis_clientes=analisis,
                                    _cliente_compartido=True)
    lectura_m = lectura_mensajes(mensajes_raw) if mensajes_raw else None
    mensajes = ({"titular": lectura_m["titular"], "texto": lectura_m["texto"],
                 "al_dia": mensajes_raw["resumen"]["al_dia"], "cerca": mensajes_raw["resumen"]["cerca"],
                 "atras": mensajes_raw["resumen"]["atras"], "n": mensajes_raw["resumen"]["n"]}
                if mensajes_raw and lectura_m else None)
    anillo = resumen.get("anillo") if resumen.get("hay_meta") else None
    return {"titulo": t("Informe de la semana · {corte}", corte=corte_texto),
            "generado": (fecha_larga(date.today()) if idioma() == "en" else date.today().strftime("%d/%m/%Y")),
            "corte": corte_texto, "alcance": " · ".join(x for x in (_alcance(filtros), nota(schema)) if x), "conclusion": conclusion,
            "medidor": anillo, "kpis": resumen.get("kpis", [])[:4], "equipo": equipo,
            "jugadas": _jugadas(dashboard)[:3], "clientes": clientes, "mensajes": mensajes,
            "alertas": (resumen.get("alertas") or [])[:3]}
