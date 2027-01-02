"""«🧩 Archivos unidos»: qué se entendió de cada archivo y cómo se armó la base.

Cuando se suben varios archivos a la vez (barra lateral), `core/consolidar.py`
los une en una base. Esta vista muestra, para que se pueda confiar en el
resultado —o corregirlo—:

- qué es cada archivo (movimientos, metas, maestro, no usar) y por qué; el
  papel se puede cambiar y la base se vuelve a armar;
- cómo se cruzó cada maestro (por qué columnas y cuántas filas encontraron
  su dato), con la lista de lo que NO cruzó;
- qué mide cada meta (se puede cambiar) y a qué grano se fijó;
- todo lo que se hizo (meses repetidos, resúmenes no sumados, columnas
  unificadas) y la limpieza de cada archivo;
- la base unida para descargar.

Los libros leídos y los ajustes viven fuera de los widgets
(`varios_libros`, `varios_ajustes`), porque la barra de vistas solo dibuja la
vista activa y Streamlit borra el estado de los widgets que no se dibujaron.
"""
from __future__ import annotations

from core.idioma import aviso, fecha_corta, idioma, pct, t, tn

from core.diagnostics import miles
import html
import io
import traceback

import pandas as pd
import streamlit as st

from core import consolidar as K
from core.loader import load_workbook
from ui.components.descarga import preparar_y_descargar
from ui.components.section import section_header

CLAVE_LIBROS = "varios_libros"
CLAVE_AJUSTES = "varios_ajustes"
CLAVE_ERRORES = "varios_errores"

_CSS = """<style>
.ar-cruce{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:0 0 8px}
.ar-cruce b{color:var(--text)}
.ar-barra{height:7px;border-radius:99px;background:var(--panel-2,rgba(148,163,184,.2));overflow:hidden;margin:6px 0 4px}
.ar-barra i{display:block;height:100%;border-radius:99px}
.ar-sub{font-size:12.5px;color:var(--muted)}
.ar-lista li{font-size:13px;line-height:1.5 !important;margin-bottom:4px}
</style>"""


# ── Barra lateral: unir ───────────────────────────────────────────────────
def unir_archivos(subidas: list) -> dict:
    """Lee cada archivo, los une y devuelve el libro listo para el panel.
    Un archivo que no se puede leer no detiene a los demás: se avisa."""
    libros, errores = [], []
    for f in subidas:
        try:
            libros.append(load_workbook(f))
        except Exception as exc:  # cada archivo por su cuenta
            errores.append((getattr(f, "name", "archivo"), str(exc)))  # idioma: no
    if not libros:
        raise ValueError(t("No se pudo leer ninguno de los archivos: {errores}",
                           errores="; ".join(f"«{n}»: {e}" for n, e in errores)))
    st.session_state[CLAVE_LIBROS] = libros
    st.session_state[CLAVE_AJUSTES] = {}
    st.session_state[CLAVE_ERRORES] = errores
    return _armar(libros, {})


def _armar(libros: list, ajustes: dict) -> dict:
    res = K.consolidar(libros, ajustes)
    for nombre, error in st.session_state.get(CLAVE_ERRORES) or []:
        res["avisos"].insert(0, aviso('«{archivo}» no se pudo leer y quedó fuera: {error}',
                                    archivo=nombre,
                                    error=error))
    return K.libro_consolidado(res)


def olvidar() -> None:
    """Al cargar un solo archivo, lo de varios archivos deja de aplicar."""
    for k in (CLAVE_LIBROS, CLAVE_AJUSTES, CLAVE_ERRORES):
        st.session_state.pop(k, None)


def _rehacer(ajustes: dict) -> None:
    libros = st.session_state.get(CLAVE_LIBROS)
    if not libros:
        return
    try:
        antes = st.session_state.get("workbook") or {}
        libro = _armar(libros, ajustes)
        if antes.get("automatico"):          # sigue siendo la carpeta automática, con otros ajustes
            libro["automatico"] = antes["automatico"]
        st.session_state.workbook = libro
        st.session_state[CLAVE_AJUSTES] = ajustes
        st.session_state.filters = {}
        st.session_state.pop("varios_error_rehacer", None)
        for k in [k for k in st.session_state.keys() if str(k) == "ar_roles" or str(k).startswith("ar_meta_")]:
            st.session_state.pop(k, None)
    except Exception as exc:
        st.session_state["varios_error_rehacer"] = (str(exc), traceback.format_exc())


# ── La vista ──────────────────────────────────────────────────────────────
def _barra(cobertura: float) -> str:
    color = "var(--green,#22A06B)" if cobertura >= 0.95 else ("#F59E0B" if cobertura >= 0.8 else "var(--red,#E4002B)")
    return f'<div class="ar-barra"><i style="width:{cobertura * 100:.0f}%;background:{color}"></i></div>'


def _excel_base(res: dict, wb: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        hoja_inventario = t("Cómo se armó")
        reservadas = {hoja_inventario.casefold()}
        for hoja, item in wb["sheets"].items():
            datos = item["processed"]
            if len(datos) > 1_000_000:
                datos = datos.head(1_000_000)
            nombre = hoja[:31]
            if idioma() == "en":
                if hoja == K.HOJA_BASE:
                    nombre = t("Consolidado")
                    datos = datos.rename(columns={K.COLUMNA_ARCHIVO: t("Archivo de origen")})
                elif hoja in res.get("hojas_metas", {}):
                    nombre = t("Metas vs real") if hoja == K.HOJA_METAS else t("Metas")
                n = 2
                inicial = nombre
                while nombre.casefold() in reservadas:
                    sufijo = f" ({n})"
                    nombre = inicial[:31 - len(sufijo)] + sufijo
                    n += 1
                reservadas.add(nombre.casefold())
            datos.to_excel(w, sheet_name=nombre, index=False)
        inventario = pd.DataFrame([
            {t("Archivo / hoja"): x["id"], t("Qué es"): t(K.ETIQUETA_ROL.get(x["rol"], x["rol"])),
             t("Por qué"): str(x["motivo"]), t("Filas"): x["filas"]} for x in res["tablas"]
        ])
        inventario.to_excel(w, sheet_name=hoja_inventario, index=False)
        cambios = pd.DataFrame({t("Lo que se hizo"): list(map(str, res["avisos"]))})
        cambios.to_excel(w, sheet_name=hoja_inventario, index=False, startrow=len(inventario) + 3)
    return buf.getvalue()


def render_archivos(wb: dict) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    res = (wb or {}).get("consolidado")
    if not res:
        st.info(t("Esta vista aparece cuando se suben varios archivos a la vez en «📤 Cargar Excel / CSV»."))
        return
    base = res["base"]
    usadas = [x for x in res["tablas"] if x["rol"] != K.IGNORAR]
    from ui.components import plantilla as P
    P.estilos()
    avisos = [str(a) for a in (res.get("avisos") or [])]
    campos = {"archivos": len(res["archivos"]), "filas": miles(len(base))}
    titular = (tn(len(res["metas"]), "**{archivos}** archivos unidos en una base de **{filas}** filas, con {n} meta cruzada.",
                  "**{archivos}** archivos unidos en una base de **{filas}** filas, con {n} metas cruzadas.", **campos)
               if res["metas"] else t("**{archivos}** archivos unidos en una base de **{filas}** filas.", **campos))
    st.markdown(P.conclusion(t("Tus datos · de dónde salen"), titular,
                             t("Leídos, ordenados, limpiados y cruzados en una sola base. Revisa abajo lo que se entendió "
                             "y corrígelo si hace falta.") + (t(' {n} aviso(s) para revisar.', n=len(avisos)) if avisos else ""),
                             "alerta" if avisos else "bien"), unsafe_allow_html=True)
    st.markdown(P.cifras([
        {"etiqueta": t("Archivos"), "valor": str(len(res["archivos"])), "nota": t('{n} hojas usadas', n=len(usadas))},
        {"etiqueta": t("Filas en la base"), "valor": miles(len(base)), "nota": t("la tabla que analiza el panel")},
        {"etiqueta": t("Cruces"), "valor": str(len(res["cruces"])), "nota": t("maestros unidos por sus valores")},
        {"etiqueta": t("Metas"), "valor": str(len(res["metas"])), "nota": t("cruzadas a su grano"),
         "tono": "bien" if res["metas"] else ""},
    ]), unsafe_allow_html=True)
    error = st.session_state.get("varios_error_rehacer")
    if error:
        st.error(t('No se pudo volver a armar la base: {error}', error=error[0]))
        with st.expander(t("Detalle técnico")):
            st.code(error[1], language=None)

    # 1. Qué es cada archivo
    st.markdown(section_header(t("Qué es cada archivo"), subtitle=t("Cambia «Qué es» si algo se entendió mal y vuelve a "
                               "armar la base.")), unsafe_allow_html=True)
    etiquetas = {t(v): k for k, v in K.ETIQUETA_ROL.items()}
    tabla = pd.DataFrame([{
        "Archivo / hoja": x["id"], "Qué es": t(K.ETIQUETA_ROL.get(x["rol"], x["rol"])), "Por qué": str(x["motivo"]),
        "Filas": x["filas"], "Periodo (del nombre)": fecha_corta(x["periodo"][0]) if x.get("periodo") else "",
        "Columnas": ", ".join(str(c) for c in x["columnas"][:8]) + ("…" if len(x["columnas"]) > 8 else ""),
    } for x in res["tablas"]])
    editada = st.data_editor(
        tabla, hide_index=True, width="stretch", key="ar_roles",
        disabled=[c for c in tabla.columns if c != "Qué es"],
        column_config={**{c: t(c) for c in tabla.columns},
                       "Qué es": st.column_config.SelectboxColumn(t("Qué es"), options=list(etiquetas),
                                                                  required=True, width="medium"),
                       "Por qué": st.column_config.TextColumn(t("Por qué"), width="large")},
    )
    roles = {x["id"]: etiquetas.get(v, x["rol"]) for x, v in zip(res["tablas"], editada["Qué es"])}
    cambiados = {k: v for k, v in roles.items() if v != next(x["rol"] for x in res["tablas"] if x["id"] == k)}

    # 2. Qué mide cada meta
    meta_metrica = dict((res.get("ajustes") or {}).get("meta_metrica") or {})
    if res["metas"]:
        st.markdown(section_header(t("Las metas"), subtitle=t("Qué cifra mide cada meta y por quién se fijó.")),
                    unsafe_allow_html=True)
        opciones = list(res["reales"]) + [K.CONTEO]
        for s in res["metas"]:
            c1, c2 = st.columns([2, 1.2])
            quien = ", ".join(f"«{c}»" for c in s["claves"]) or t("el total")
            descripcion = t("**{serie}** de «{tabla}» · por {quien} y mes", serie=html.escape(s["serie"]),
                            tabla=html.escape(s["tabla"]), quien=html.escape(quien))
            c1.markdown(f"{descripcion}<div class='ar-sub'>{html.escape(str(s['como']))}</div>",
                        unsafe_allow_html=True)
            actual = s["metrica"] if s["metrica"] in opciones else opciones[0]
            elegida = c2.selectbox(t("Mide"), opciones, index=opciones.index(actual), key=f"ar_meta_{s['id']}",
                                   label_visibility="collapsed", format_func=lambda c: t("Registros") if c == K.CONTEO else c)
            if elegida != s["metrica"]:
                meta_metrica[s["id"]] = elegida
    if cambiados or meta_metrica != dict((res.get("ajustes") or {}).get("meta_metrica") or {}):
        ajustes = {"roles": {**((res.get("ajustes") or {}).get("roles") or {}), **cambiados},
                   "meta_metrica": meta_metrica}
        st.button(t("🔄 Volver a armar la base con estos cambios"), type="primary", key="ar_rehacer",
                  on_click=_rehacer, args=(ajustes,))

    # 3. Cruces
    if res["cruces"]:
        st.markdown(section_header(t("Cómo se cruzó"), subtitle=t("Por los valores, no por el nombre de la columna: un "
                                   "código como número y como texto con ceros es el mismo.")), unsafe_allow_html=True)
        for x in res["cruces"]:
            cruce = t("<b>{maestro}</b> · por «{columna}» = «{llave}»", maestro=html.escape(x["maestro"]),
                      columna=html.escape(str(x["columna_base"])), llave=html.escape(str(x["llave"])))
            parte = pct(x["cobertura"] * 100)
            if idioma() == "es":
                parte = parte.replace(",", ".")
            detalle = [t("{parte} de las filas encontró su dato", parte=parte)]
            if x["agregadas"]:
                detalle.append(t("trae {columnas}", columnas=html.escape(", ".join(map(str, x["agregadas"])))))
            if x["filas_sin"]:
                detalle.append(t("{n} filas sin cruce", n=miles(x["filas_sin"])))
            st.markdown(f'<div class="ar-cruce">{cruce}{_barra(x["cobertura"])}'
                        f'<div class="ar-sub">{" · ".join(detalle)}</div></div>', unsafe_allow_html=True)
            if x["sin_cruce"]:
                with st.expander(t('Ver los {n} valores de «{columna}» que no están en el maestro',
                                     n=len(x['sin_cruce']),
                                     columna=x['columna_base'])):
                    st.dataframe(pd.DataFrame(x["sin_cruce"], columns=[str(x["columna_base"]), t("Filas")]),
                                 hide_index=True, width="stretch")

    # 4. Lo que se hizo
    st.markdown(section_header(t("Lo que se hizo y lo que hay que revisar")), unsafe_allow_html=True)
    st.markdown('<ul class="ar-lista">' + "".join(f"<li>{html.escape(str(a))}</li>" for a in res["avisos"]) + "</ul>",
                unsafe_allow_html=True)
    if res.get("limpieza"):
        with st.expander(t('Limpieza de cada archivo ({n} arreglos)', n=len(res['limpieza']))):
            st.markdown('<ul class="ar-lista">' + "".join(f"<li>{html.escape(str(a))}</li>" for a in res["limpieza"])
                        + "</ul>", unsafe_allow_html=True)

    st.markdown(section_header(t("⬇️ La base unida"), compact=True), unsafe_allow_html=True)
    preparar_y_descargar(
        "ar_excel", (wb.get("filename"), len(base), wb.get("processed_at")),
        lambda: _excel_base(res, wb), t("Base_unida.xlsx"),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        preparar="Preparar la base unida (Excel)", descargar="⬇️ Descargar la base unida",
        ayuda=t("La base consolidada, las metas contra lo real, los maestros y cómo se armó."),
    )
    st.caption(t('Se usaron {n} de {total} tablas. La base unida es la hoja «{base}» del selector de la barra lateral;'
                   ' «Metas vs real» trae cada meta con lo real al lado.',
                   n=len(usadas),
                   total=len(res['tablas']),
                   base=K.HOJA_BASE))
