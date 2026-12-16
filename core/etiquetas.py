"""Normalización de etiquetas de dimensiones sin repetir operaciones por fila."""
import pandas as pd


def recortar(serie, vacios=()):
    """Equivale a astype(str).str.strip() y al filtro de vacíos de cada lectura."""
    texto = serie.astype(str)
    # Factorizar después de convertir preserva la distinción entre 1, 1.0, True y los nulos.
    if len(texto) >= 2000:
        codigos, unicos = pd.factorize(texto)
        if len(unicos) < len(texto) // 2 and (codigos >= 0).all():
            etiquetas = unicos.str.strip()
            if vacios:
                etiquetas = etiquetas.where(~etiquetas.str.lower().isin(vacios))
            return pd.Series(etiquetas.take(codigos), index=serie.index, name=serie.name)
    texto = texto.str.strip()
    return texto.where(~texto.str.lower().isin(vacios)) if vacios else texto
