from core.diagnostics import miles
import pandas as pd
import streamlit as st
from ui.components import plantilla as P


def _vista(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Copia para MOSTRAR (los datos no se tocan): fechas sin «00:00:00» y
    cifras grandes sin decimales sueltos («42001527.4657» → «42.001.528»)."""
    vista = df.head(10000).copy()
    config = {}
    for c in vista.columns:
        s = vista[c]
        if pd.api.types.is_datetime64_any_dtype(s):
            sin_hora = s.dropna().empty or (s.dropna().dt.normalize() == s.dropna()).all()
            config[c] = st.column_config.DatetimeColumn(str(c), format="DD/MM/YYYY" if sin_hora else "DD/MM/YYYY HH:mm")
        elif pd.api.types.is_float_dtype(s) and s.abs().max() >= 1000:
            vista[c] = s.round(0)
            config[c] = st.column_config.NumberColumn(str(c), format="localized")
        elif pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            config[c] = st.column_config.NumberColumn(str(c), format="localized")
    return vista, config


def render_data_table(df):
    visibles = [c for c in df.columns if not str(c).startswith("__") and not str(c).startswith("_geo_")]
    P.estilos()
    fechas = [c for c in visibles if pd.api.types.is_datetime64_any_dtype(df[c])]
    rango = ""
    if fechas:
        f = df[fechas[0]].dropna()
        if len(f):
            rango = f" de {f.min():%d/%m/%Y} a {f.max():%d/%m/%Y}"
    vacias = int(df[visibles].isna().all().sum())
    st.markdown(P.conclusion("Tus datos · la tabla", f"**{miles(len(df))}** registros y {len(visibles)} columnas{rango}.",
                             "Con los filtros activos. Se muestran hasta 10.000 filas; la descarga trae todas.", "neutro"),
                unsafe_allow_html=True)
    st.markdown(P.cifras([
        {"etiqueta": "Registros", "valor": miles(len(df)), "nota": "con los filtros activos"},
        {"etiqueta": "Columnas", "valor": str(len(visibles)), "nota": f"{vacias} vacías" if vacias else "todas con datos",
         "tono": "alerta" if vacias else ""},
        {"etiqueta": "Fechas", "valor": f"{df[fechas[0]].dt.to_period('M').nunique()} meses" if fechas else "—",
         "nota": rango.strip() or "sin columna de fecha"},
    ]), unsafe_allow_html=True)
    vista, config = _vista(df[visibles])
    st.dataframe(vista, width="stretch", height=620, hide_index=True, column_config=config)
    st.download_button("⬇️ Descargar estos datos (CSV)", df[visibles].to_csv(index=False).encode("utf-8-sig"),
                       file_name="datos_filtrados.csv", mime="text/csv", key="datos_descarga_csv")
