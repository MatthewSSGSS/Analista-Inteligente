"""Registro y evaluación de compromisos a partir de los mismos motores del panel."""
from __future__ import annotations

from datetime import date
import uuid

import pandas as pd

from . import como_vamos as CV
from . import clientes as CL
from .diagnostics import _fmt
from .explorador import columna_fecha


def _fecha_corte(df, schema):
    col = columna_fecha(df, schema)
    fechas = pd.to_datetime(df[col], errors="coerce").dropna() if col else pd.Series(dtype="datetime64[ns]")
    return fechas.max().date().isoformat() if len(fechas) else date.today().isoformat()


def _numero(v):
    try:
        n = float(v)
        return n if pd.notna(n) else 0.0
    except (TypeError, ValueError):
        return 0.0


def nuevo(tipo, objetivo, que, responsable, vence, df, schema, metrica, columna=None) -> dict:
    """Crea un compromiso y fija su referencia al corte actual del archivo."""
    if tipo not in ("cliente", "persona", "libre"):
        raise ValueError("El tipo debe ser cliente, persona o libre.")
    fecha = columna_fecha(df, schema)
    creado = _fecha_corte(df, schema)
    base = {}
    col = columna
    if tipo == "cliente":
        datos = CL.analisis_clientes(df, schema, metrica, cliente=columna)
        col = col or (datos or {}).get("cliente")
        tabla = (datos or {}).get("tabla")
        fila = tabla.loc[tabla["cliente"].astype(str) == str(objetivo)].tail(1) if tabla is not None else None
        if fila is not None and len(fila):
            r = fila.iloc[0]
            base = {"promedio_mensual": _numero(r.get("promedio_mensual")),
                    "ultimo_mes": str(r.get("ultimo_mes") or ""), "valor_desde": 0.0}
    elif tipo == "persona" and fecha and fecha in df.columns and metrica:
        from .resumen_dia import metas_disponibles
        metas = metas_disponibles(df, schema, metrica, fecha)[0]
        cv = CV.como_vamos(df, fecha, metrica, metas=metas, dim=columna)
        if cv:
            filas = cv.get("por_dim")
            r = filas.loc[filas["nombre"].astype(str) == str(objetivo)].tail(1) if filas is not None else None
            if r is not None and len(r):
                r = r.iloc[0]
                base = {"ritmo_dia": _numero(r.get("real")) / max(1, int(cv["corte"].get("dia", 1))),
                        "venta_hasta_corte": _numero(r.get("real")),
                        "dias_hasta_corte": int(cv["corte"].get("dia", 1)),
                        "cumplimiento": _numero(r.get("cumplimiento")),
                        "meta": _numero(r.get("meta"))}
    return {"id": uuid.uuid4().hex, "tipo": tipo, "columna": col, "objetivo": str(objetivo or ""),
            "responsable": str(responsable or ""), "que": str(que or ""), "creado": creado,
            "vence": str(vence), "base": base, "metrica": metrica, "cerrado_a_mano": False, "nota": ""}


def _posteriores(c, df, schema):
    fecha = columna_fecha(df, schema)
    if not fecha or fecha not in df.columns:
        return pd.DataFrame(), fecha
    f = pd.to_datetime(df[fecha], errors="coerce")
    corte = pd.to_datetime(c.get("creado"), errors="coerce")
    if pd.isna(corte):
        return pd.DataFrame(), fecha
    return df.loc[f.dt.normalize() > corte.normalize()], fecha


def evaluar(c, df, schema, metrica=None) -> dict:
    """Compara el archivo actual con la fecha y la base del compromiso."""
    hoy = _fecha_corte(df, schema)
    base = c.get("base") or {}
    despues, fecha = _posteriores(c, df, schema)
    tipo = c.get("tipo")
    if not despues.empty:
        f = pd.to_datetime(despues[fecha], errors="coerce").dt.normalize()
        if not f.gt(pd.to_datetime(c.get("creado"))).any():
            despues = despues.iloc[0:0]
    tono = "neutro"
    if c.get("cerrado_a_mano"):
        return {"estado": "cumplido", "tono": "bien", "resultado": c.get("nota") or "Cerrado a mano.", "valor": None}
    if tipo != "libre" and (not fecha or despues.empty):
        return {"estado": "sin_datos", "tono": tono,
                "resultado": "El archivo aún no trae días después del compromiso.", "valor": None}
    col_metrica = metrica or c.get("metrica")
    valor = None
    if tipo == "cliente":
        col = c.get("columna")
        if col in despues.columns and col_metrica in despues.columns:
            sub = despues[despues[col].astype(str).str.strip() == str(c.get("objetivo", "")).strip()]
            valor = float(CL._valor(sub, col_metrica, schema).sum()) if len(sub) else 0.0
        if valor and valor > 0:
            estado, tono = "cumplido", "bien"
            resultado = f"Volvió a comprar: {_fmt(valor)}."
        elif hoy > str(c.get("vence", "")):
            estado, tono, resultado = "vencido", "mal", "No volvió a comprar después del compromiso."
        else:
            estado, tono, resultado = "en_curso", "alerta", "Todavía no registra una compra posterior."
    elif tipo == "persona":
        col = c.get("columna")
        if col in despues.columns and col_metrica in despues.columns:
            sub = despues[despues[col].astype(str).str.strip() == str(c.get("objetivo", "")).strip()]
            venta = float(CL._valor(sub, col_metrica, schema).sum()) if len(sub) else 0.0
            corte = pd.to_datetime(c["creado"], errors="coerce")
            ultimo = pd.to_datetime(despues[fecha], errors="coerce").max().normalize()
            dias = max(1, int((ultimo - corte.normalize()).days))
            valor = venta
            ritmo = venta / dias
            ritmo_base = _numero(base.get("ritmo_dia"))
            meta = _numero(base.get("meta"))
            inicio = pd.to_datetime(c.get("creado"), errors="coerce")
            mismo_mes = not pd.isna(inicio) and inicio.to_period("M") == ultimo.to_period("M")
            debido = meta * min(dias, ultimo.days_in_month) / ultimo.days_in_month if mismo_mes else 0.0
            progreso = bool((ritmo_base > 0 and ritmo >= ritmo_base * 1.1) or
                            (debido > 0 and venta >= debido))
            if progreso:
                estado, tono, resultado = "cumplido", "bien", f"Subió el ritmo a {_fmt(ritmo)} por día."
            elif hoy > str(c.get("vence", "")):
                estado, tono, resultado = "vencido", "mal", "El ritmo no subió después del compromiso."
            else:
                estado, tono, resultado = "en_curso", "alerta", f"Ritmo posterior: {_fmt(ritmo)} por día."
        else:
            estado, tono, resultado = "sin_datos", "neutro", "No se encontró la persona o su métrica en el archivo."
    else:
        estado, tono, resultado = "en_curso", "alerta", "Pendiente de cierre manual."
        if hoy > str(c.get("vence", "")):
            estado, tono, resultado = "vencido", "mal", "Venció sin cierre manual."
    return {"estado": estado, "tono": tono, "resultado": resultado, "valor": valor}


def sugeridos(df, schema, metrica, dashboard=None, n=8) -> list[dict]:
    """Propone acciones de clientes, mensajes atrasados y jugadas del tablero."""
    salida = []
    try:
        a = CL.analisis_clientes(df, schema, metrica)
        if a:
            for fila in a.get("llamar", []):
                detalle = fila.get("que_decirle")
                salida.append({"tipo": "cliente", "columna": a["cliente"], "objetivo": fila["cliente"],
                               "responsable": fila.get("responsable", ""),
                               "que": f"Llamar a {fila['cliente']}" + (f": {detalle}" if detalle else "")})
    except Exception:
        pass
    try:
        from .mensajes import mensajes_del_dia
        fecha = columna_fecha(df, schema)
        from .resumen_dia import metas_disponibles
        metas = metas_disponibles(df, schema, metrica, fecha)[0] if fecha else None
        mensajes = mensajes_del_dia(df, schema, metas=metas, metrica=metrica, dashboard=dashboard or {})
        filas = mensajes.get("personas", []) if isinstance(mensajes, dict) else []
        for fila in filas:
            if fila.get("tono") == "mal":
                # La línea del mensaje que dice cuánto le falta por día es el compromiso concreto.
                lineas = [x for x in str(fila.get("texto", "")).splitlines() if x.strip()]
                falta = next((x for x in lineas if x.startswith("Te faltan")), "")
                salida.append({"tipo": "persona", "columna": mensajes.get("dim"),
                               "objetivo": fila.get("nombre", ""), "responsable": fila.get("nombre", ""),
                               "que": f"Ponerse al día: {fila.get('nombre', '')}"
                                      + (f" ({falta[0].lower()}{falta[1:].rstrip('.')})" if falta else "")})
    except Exception:
        pass
    try:
        from .resumen_dia import _jugadas
        for jugada in _jugadas(dashboard):
            persona = (jugada.get("quienes") or [""])[0]
            salida.append({"tipo": "libre", "columna": None, "objetivo": persona,
                           "responsable": "", "que": jugada.get("accion") or jugada.get("titulo") or "Revisar jugada"})
    except Exception:
        pass
    return salida[:max(0, int(n))]


def sin_repetir(sugerencias: list[dict], compromisos: list[dict]) -> list[dict]:
    """Quita de las sugerencias lo que ya está anotado (mismo tipo y mismo objetivo, o el mismo texto)."""
    ya = {(c.get("tipo"), str(c.get("objetivo") or "")) for c in compromisos if c.get("objetivo")}
    textos = {str(c.get("que") or "") for c in compromisos}
    return [x for x in sugerencias if (x.get("tipo"), str(x.get("objetivo") or "")) not in ya
            and str(x.get("que") or "") not in textos]


def lectura(evaluados) -> dict:
    total = len(evaluados)
    cuenta = {e.get("estado"): sum(x.get("estado") == e.get("estado") for x in evaluados)
              for e in evaluados}
    cumplidos = sum(e.get("estado") == "cumplido" for e in evaluados)
    vencidos = sum(e.get("estado") == "vencido" for e in evaluados)
    curso = sum(e.get("estado") in ("en_curso", "sin_datos") for e in evaluados)
    valor = sum(_numero(e.get("valor")) for e in evaluados if e.get("estado") == "cumplido")
    tono = "mal" if total and vencidos / total > 1 / 3 else "alerta" if vencidos else "bien"
    if not total:
        titular = "Todavía no hay compromisos anotados: elige abajo lo que se acordó hacer."
    else:
        partes = []
        if cumplidos:
            partes.append(f"{cumplidos} {'dieron' if cumplidos != 1 else 'dio'} resultado"
                          + (f" (+{_fmt(valor)})" if valor else ""))
        if curso:
            partes.append(f"{curso} en curso")
        if vencidos:
            partes.append(f"{vencidos} {'vencieron' if vencidos != 1 else 'venció'} sin resultado")
        titular = (f"{total} compromiso{'s' if total != 1 else ''}: " + ", ".join(partes[:-1])
                   + (" y " if len(partes) > 1 else "") + partes[-1] + ".")
    return {"estado": tono, "titular": titular, "cifras": {"total": total, "cumplidos": cumplidos,
            "en_curso": curso, "vencidos": vencidos, "valor": valor},
            "que_hacer": [e for e in evaluados if e.get("estado") == "vencido"]}
