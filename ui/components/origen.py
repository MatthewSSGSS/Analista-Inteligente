"""Marcar cifras para que se puedan tocar: `data-origen` dice qué cuenta hay detrás (core/procedencia.texto_pedido).

Solo agrega la marca a los datos que dibujan `lectura.kpis`, `graficos_svg.barras_h` y las gráficas por mes; quien
escucha el toque es `ui/procedencia.activar`. Sin esa llamada la marca no hace nada.
"""
from __future__ import annotations

import html

from core.procedencia import DE_ANIOS, DEL_MES, texto_pedido


def atributo(pedido: str | None) -> str:
    """El trozo de HTML que vuelve tocable un elemento. Vacío si no hay cuenta que mostrar."""
    if not pedido:
        return ""
    return f' data-origen="{html.escape(pedido, quote=True)}" role="button" tabindex="0"'


def en_kpis(lista: list[dict], **fijos) -> list[dict]:
    """Las tarjetas cuya `clave` tiene una cuenta detrás."""
    return [dict(k, origen=texto_pedido(que=k["clave"], visto=k.get("valor"), **fijos))
            if k.get("clave") in DEL_MES + DE_ANIOS else k for k in lista]


def en_filas(bloque: dict | None) -> dict | None:
    """Las barras de «Por región»: cada una abre la cuenta de ese elemento en el mes."""
    if not bloque or not bloque.get("filas"):
        return bloque
    que = "cumpl" if bloque.get("con_meta") else "lleva"
    return {**bloque, "filas": [dict(f, origen=texto_pedido(que=que, dim=bloque["dim"], valor=f["nombre"], visto=f.get("valor")))
                                for f in bloque["filas"]]}


def en_meses(bloque: dict | None) -> dict | None:
    """Los puntos de la evolución: cada mes abre su suma."""
    if not bloque or not bloque.get("meses"):
        return bloque
    return {**bloque, "meses": [dict(m, origen=texto_pedido(que="mes", periodo=m.get("periodo"), visto=m.get("valor_txt")))  # idioma: no
                                if m.get("periodo") else m for m in bloque["meses"]]}


def en_resumen(d: dict) -> dict:
    """Todo lo tocable del resumen del día (Inicio y el Tablero lo dibujan igual)."""
    b = d["bloques"]
    anillo = d.get("anillo")
    if anillo and d.get("hay_meta"):
        anillo = {**anillo, "origen": texto_pedido(que="cumpl", visto=anillo["texto"])}
    return {**d, "kpis": en_kpis(d["kpis"]), "anillo": anillo,
            "bloques": {**b, "por_dim": en_filas(b.get("por_dim")), "tendencia": en_meses(b.get("tendencia"))}}
