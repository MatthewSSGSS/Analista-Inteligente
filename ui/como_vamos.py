"""«📆 Avance del mes»: el informe del día, sobre la base que esté abierta.

Sigue la plantilla de lectura (ui/components/plantilla.py): conclusión, cifras, gráficos con su
«qué dice», qué hacer con cada atrasado y, plegado, el detalle (tablas y el Excel).

Todo el cálculo vive en core/como_vamos.py; aquí se elige qué mirar y se
muestra. Funciona con un archivo (si trae su meta en una columna) y con
varios unidos (`core/consolidar.py`: la meta viene de su propio archivo, al
grano en que se fijó). Recibe la tabla YA filtrada por la barra lateral; a
las metas se les aplican los mismos filtros, y si un filtro no se puede
aplicar a la meta (producto, cuando la meta es por asesor) se dice en vez de
comparar contra la meta completa.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core import como_vamos as CV
from core.diagnostics import _fmt
from core.consolidar import HOJA_BASE
from core.explorador import columna_fecha
from core.resumen_dia import lectura_del_avance, metas_disponibles
from core.performance import META_RE
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui.components.descarga import preparar_y_descargar
from ui import cache_datos as CD
from visualization.charts import metric_candidates
from core.idioma import pct as porcentaje, t as traducir

_CSS = """<style>
.cv-nota{font-size:12.5px;color:var(--muted);margin:0 0 10px}
.st-key-cv_acciones{margin:-4px 0 6px}
</style>"""


def _pct(v):
    return None if v is None or pd.isna(v) else float(v) * 100


def _metricas(df: pd.DataFrame, schema: dict) -> list:
    salida = []
    for m in metric_candidates(df, schema):
        nombre = str(m)
        if META_RE.search(nombre.lower()) or "%" in nombre or "cumpl" in nombre.lower():
            continue
        salida.append(m)
    return salida


def _dims(df: pd.DataFrame, schema: dict, metas: pd.DataFrame | None) -> list:
    """Las columnas por las que tiene sentido ver el avance: primero las de la meta, de lo general a lo detallado."""
    fechas = set(schema.get("dates", []))
    candidatas = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                  | set(schema.get("geography", [])) and c not in fechas]
    candidatas = [c for c in candidatas if 2 <= df[c].nunique(dropna=True) <= 400]
    con_meta = [c for c in candidatas if metas is not None and c in metas.columns]
    otras = [c for c in candidatas if c not in con_meta]
    return sorted(con_meta, key=lambda c: df[c].nunique()) + sorted(otras, key=lambda c: df[c].nunique())


def _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros, dim=None):
    """(metas ya recortadas, de dónde vienen, aviso): lo resuelve
    `core/resumen_dia.metas_disponibles`, el mismo que usa el Tablero del mes."""
    return metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros, dim)


def _tabla_avance(cv: dict) -> pd.DataFrame:
    pdim = cv["por_dim"]
    t = pd.DataFrame({
        str(cv["dim"]): pdim["nombre"].astype(str),
        "Estado": pdim["estado"].map(traducir),
        "Llevamos": pdim["real"],
        "Meta del mes": pdim["meta"],
        "Cumplimiento": pdim["cumplimiento"].map(_pct),
        "Debería llevar": pdim["deberia"],
        "Cierre proyectado": pdim["proyeccion"],
        "Cumpl. proyectado": pdim["cumplimiento_proyectado"].map(_pct),
        "Falta": pdim["falta"],
        "Falta por día": pdim["por_dia"],
        "vs mes anterior": pdim["var_anterior"].map(_pct),
    })
    if not cv["meta_por_dim"]:
        t = t.drop(columns=["Estado", "Meta del mes", "Cumplimiento", "Debería llevar",
                            "Cumpl. proyectado", "Falta", "Falta por día"])
    # Cifras enteras y vacío (no «None») donde no aplica.
    for c in t.columns[2:] if "Estado" in t.columns else t.columns[1:]:
        t[c] = pd.to_numeric(t[c], errors="coerce").round(0 if c not in ("Cumplimiento",) else 1)
    return t


def _config_avance() -> dict:
    import streamlit as st

    return {
        "Estado": st.column_config.Column(traducir("Estado")),
        "Cumplimiento": st.column_config.ProgressColumn(traducir("Cumplimiento"), format="%.0f%%",
                                                        min_value=0, max_value=120),
        "Cumpl. proyectado": st.column_config.NumberColumn(traducir("Cumpl. proyectado"), format="%.0f%%"),
        "vs mes anterior": st.column_config.NumberColumn(traducir("vs mes anterior"), format="%+.0f%%"),
        **{c: st.column_config.NumberColumn(traducir(c), format="localized") for c in (
            "Llevamos", "Meta del mes", "Debería llevar", "Cierre proyectado", "Falta", "Falta por día",
        )},
    }


def _tabla_metas(tm: dict) -> pd.DataFrame:
    t = tm["tabla"]
    c = tm["corte"]
    mes = c["mes"].strftime("%m/%Y")
    out = pd.DataFrame({str(tm["dim"] or "Total"): t["nombre"].astype(str),
                        f"Cumpl. {mes}": t["cumplimiento_mes"].map(_pct)})
    uc = tm.get("ultimo_cerrado")
    if uc is not None and uc != c["mes"]:
        out[f"Cumpl. {uc.strftime('%m/%Y')}"] = t["cumplimiento_cerrado"].map(_pct)
    out[f"Cumpl. {c['mes'].year} a la fecha"] = t["cumplimiento_anio"].map(_pct)
    out["Meses cumplidos"] = [
        traducir("{cumplen} de {total}", cumplen=a, total=b)
        for a, b in zip(t["meses_cumplidos"], t["meses_con_meta"])
    ]
    out["Racha"] = [
        (
            ""
            if s is None
            else (traducir("✅ {n} cumpliendo", n=n) if s else traducir("🔴 {n} sin cumplir", n=n))
        )
        for n, s in zip(t["racha"], t["racha_cumple"])
    ]
    # Mes a mes, cada mes una columna.
    for m in tm["meses"]:
        out[m.strftime("%m/%Y")] = [(_pct(h.get(str(m))) if h.get(str(m)) is not None else None) for h in t["historia"]]
    for c in out.columns:
        if c.startswith("Cumpl.") or c[:2].isdigit():
            out[c] = pd.to_numeric(out[c], errors="coerce").round(0)
    return out


def _leyenda(curva: dict) -> str:
    return (
        f'<div class="rd-leg"><span><i></i>{traducir("este mes")}</span>'
        + (
            f'<span><i class="esp"></i>{traducir("lo esperado para la meta")}</span>'
            if curva["meta_curva"]
            else ""
        )
        + (
            f'<span><i class="ant"></i>{html.escape(curva["nombre_anterior"])}</span>'
            if curva["anterior"]
            else ""
        )
        + (f'<span><i class="pro"></i>{traducir("proyección")}</span>' if curva["proyeccion"] else "")
        + "</div>"
    )


def _barras_metas(tm: dict) -> str:
    """El año a la fecha de cada uno contra su meta (la raya es el 100 %)."""
    t = tm["tabla"]
    t = t[t["cumplimiento_anio"].notna()].sort_values("cumplimiento_anio", ascending=False)
    if t.empty:
        return ""
    escala = max(1.2, float(t["cumplimiento_anio"].max()))
    filas = []
    for _, x in t.head(15).iterrows():
        v = float(x["cumplimiento_anio"])
        filas.append(
            {
                "nombre": str(x["nombre"]),
                "valor": porcentaje(v * 100, 0),
                "w": max(0.0, min(100.0, v / escala * 100)),
                "tono": "bien" if v >= 1 else ("alerta" if v >= 0.95 else "mal"),
                "nota": traducir(
                    "cumplió {cumplen} de {total} meses",
                    cumplen=x["meses_cumplidos"],
                    total=x["meses_con_meta"],
                ),
            }
        )
    return G.barras_h(filas, 100 / escala, traducir("La meta (100 %)"))


def render_como_vamos(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None,
                      sheet: str | None = None, filtros: dict | None = None) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    fecha = columna_fecha(df, schema)
    metricas = _metricas(df, schema)
    if not fecha or df.empty:
        st.markdown(
            P.conclusion(
                traducir("Avance del mes"),
                traducir("Para medir el avance del mes hace falta una columna de fecha."),
                traducir(
                    (
                        "Esta tabla no tiene fechas, así que no hay «mes en curso». Si vienen con otro nombre, "
                        "corrígelo en «🔎 Columnas»; si el periodo está en el nombre de cada archivo, súbelos "
                        "juntos."
                    )
                ),
                "alerta",
            ),
            unsafe_allow_html=True,
        )
        return
    preferida = schema.get("metrica_preferida") or (dashboard or {}).get("primary_metric")
    opciones = metricas + [CV.CONTEO]
    # La conclusión y las cifras van arriba aunque dependan de los ajustes, que viven en «⚙️ Ajustar».
    hueco_conclusion, hueco_cifras = st.empty(), st.empty()
    with st.container(key="cv_acciones", horizontal=True, gap="small", vertical_alignment="center"):
        ajustes = st.popover(traducir("⚙️ Ajustar la lectura"))
    metrica = ajustes.selectbox(
        traducir("Cifra"),
        opciones,
        index=opciones.index(preferida) if preferida in opciones else 0,
        key="cv_metrica",
        format_func=lambda m: traducir(m) if m == CV.CONTEO else m,
        help=traducir("«Registros» cuenta filas (altas, visitas, pedidos…)."),
    )
    metas, origen, aviso = _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros)
    dims = _dims(df, schema, metas)
    sugerida = CV.dimension_sugerida(df, schema, metas)
    dim = ajustes.selectbox(traducir("Ver por"), dims, index=dims.index(sugerida) if sugerida in dims else 0,
                            key="cv_dim") if dims else None
    if dim is not None:
        # Si hay una meta fijada justo a ese nivel (por supervisor), manda esa.
        metas, origen, aviso = _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros, dim)
    modo = ajustes.selectbox(
        traducir("Ritmo esperado"),
        list(CV.MODOS),
        format_func=lambda m: traducir(CV.MODOS[m]),
        key="cv_modo",
        help=traducir(
            (
                "Cuánto se debería llevar a la fecha del corte. «Según cómo se vende normalmente» usa lo"
                " que pasó en los meses anteriores al mismo día: si el cierre de mes pesa más, lo tiene "
                "en cuenta."
            )
        ),
    )
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas), modo)
    cv = CD.como_vamos(clave, df, fecha, metrica, metas, dim, modo)
    if cv is None:
        hueco_conclusion.markdown(
            P.conclusion(
                traducir("Avance del mes"),
                traducir("No hay datos con fecha para medir el avance."),
                tono="alerta",
            ),
            unsafe_allow_html=True,
        )
        return
    c, t, r = cv["corte"], cv["total"], cv["ritmo"]
    etiqueta = traducir("registros") if metrica == CV.CONTEO else str(metrica)
    L = lectura_del_avance(cv, etiqueta)

    # 1. Conclusión
    ceja = (traducir("Avance del mes · corte {fecha} · quedan {dias} días",
                fecha=c['texto'],
                dias=L['corte']['restantes']) if c["parcial"]
            else traducir("Avance del mes · {mes} cerrado", mes=L['corte']['mes']))
    lado = (
        P.medidor(L["anillo"]["valor"], L["anillo"]["esperado"], L["anillo"]["texto"], L["anillo"]["sub"])
        if L["anillo"]
        else (
            P.numero(
                porcentaje(t["var_anterior"] * 100, 0, signo=True),
                traducir("vs {corte}", corte=cv["como_anterior"]),
            )
            if t["var_anterior"] is not None
            else ""
        )
    )
    hueco_conclusion.markdown(P.conclusion(ceja, L["titular"], (cv["frases"] or [""])[0], L["estado"], lado_html=lado),
                              unsafe_allow_html=True)
    # 2. Cifras
    hueco_cifras.markdown(P.cifras(L["kpis"]), unsafe_allow_html=True)
    if aviso:
        st.warning(aviso)

    # 3. Gráficos con su «qué dice» y 4. qué hacer
    tarjetas = []
    if L["curva"]:
        tarjetas.append(P.tarjeta(traducir("Cómo se llenó el mes · {metrica} acumulado", metrica=etiqueta),
                                  G.linea_acumulada(L["curva"], _fmt) + _leyenda(L["curva"]), ancha=True,
                                  lectura=L["curva"]["lectura"]))
    pdim = L["por_dim"]
    if pdim:
        sub = (
            traducir("cumplimiento de cada uno · la raya es lo normal hoy · los {total}", total=pdim["n"])
            if pdim["con_meta"]
            else traducir("lo de cada uno este mes · los {total}", total=pdim["n"])
        )
        tarjetas.append(
            P.tarjeta(
                traducir("Por {dimension}", dimension=pdim["dim"]),
                G.barras_h(pdim["filas"], pdim.get("marca"), traducir("Lo normal hoy")),
                sub=sub,
                lectura=pdim["lectura"],
            )
        )
    if L["acciones"]:
        tarjetas.append(P.tarjeta(traducir("Qué hacer"), P.acciones(L["acciones"]),
                                  sub=traducir("lo que necesita cada atrasado para llegar a su meta")))
    mov = L["movimientos"]
    if mov:
        def _lista(filas):
            return "".join(f'<div class="f"><span>{html.escape(x["nombre"])}</span><b class="{x["tono"]}">'
                           f'{html.escape(x["delta"])}</b></div>' for x in filas) or '<div class="f"><span>—</span></div>'
        tarjetas.append(
            P.tarjeta(
                traducir("Quién empuja y quién frena · por {dimension}", dimension=mov["dim"]),
                f'<div class="rd-mov"><div><div class="rd-h4">{traducir("Empujan")}</div>{_lista(mov["suben"])}</div>'
                f'<div><div class="rd-h4">{traducir("Frenan")}</div>{_lista(mov["bajan"])}</div></div>',
                sub=traducir("frente a {mes} {corte}", mes=mov["contra"], corte=mov["como"]),
                lectura=mov["lectura"],
            )
        )
    if len(cv["frases"]) > 1:
        tarjetas.append(P.tarjeta(traducir("Qué dice el avance"), G.que_dice(cv["frases"][1:5])))
    P.grilla(tarjetas)

    tm = CV.tablero_metas(df, fecha, metrica, metas, dim, modo) if metas is not None else None
    if tm is not None:
        st.markdown(
            P.titulo(
                traducir("🎯 Cómo van las metas"),
                traducir("mes a mes: quién cumple, quién no y desde cuándo"),
            ),
            unsafe_allow_html=True,
        )
        barras = _barras_metas(tm)
        P.grilla(
            [
                (
                    P.tarjeta(
                        traducir(
                            "El año a la fecha contra la meta · por {dimension}",
                            dimension=tm["dim"] or traducir("total"),
                        ),
                        barras,
                        sub=traducir(
                            (
                                "la raya es el 100 % · pasa el cursor o toca una barra para ver cuántos meses cumplió "
                                "cada uno"
                            )
                        ),
                        ancha=True,
                    )
                    if barras
                    else ""
                ),
                P.tarjeta(traducir("Lo que dicen las metas"), G.que_dice(tm["frases"])),
            ]
        )

    # 5. Detalle
    with P.detalle():
        notas = []
        if origen:
            notas.append(traducir("🎯 Meta: {origen}", origen=origen))
        notas.append(traducir("Ritmo esperado: {ritmo}", ritmo=r['como']))
        st.markdown(f'<div class="cv-nota">{html.escape(" · ".join(notas))}</div>', unsafe_allow_html=True)
        if cv["por_dim"] is not None and len(cv["por_dim"]):
            st.markdown(traducir("**Por {dimension}** · los {total} del grupo visible",
                            dimension=dim,
                            total=len(cv['por_dim'])))
            tabla = _tabla_avance(cv)
            st.dataframe(tabla, hide_index=True, width="stretch", column_config=_config_avance(),
                         height=min(520, 40 + 35 * len(tabla)))
        if tm is None:
            st.caption(
                traducir(
                    (
                        "No hay metas para esta cifra. Súbelas junto con los archivos (un archivo de metas por "
                        "persona, región o total, con los meses en filas o en columnas) o agrega una columna "
                        "«Meta» a la tabla."
                    )
                )
            )
        else:
            st.markdown(traducir("**Cómo van las metas, mes a mes**"))
            tabla_m = _tabla_metas(tm)
            config = {}
            for k in tabla_m:
                if k.startswith("Cumpl. "):
                    periodo = k.removeprefix("Cumpl. ")
                    etiqueta_col = traducir("Cumpl. {periodo}", periodo=periodo)
                    if periodo.endswith(" a la fecha"):
                        etiqueta_col = traducir("Cumpl. {anio} a la fecha", anio=periodo.split()[0])
                    config[k] = st.column_config.NumberColumn(etiqueta_col, format="%.0f%%")
                elif k[:2].isdigit():
                    config[k] = st.column_config.NumberColumn(k, format="%.0f%%")
                elif k != tm["dim"]:
                    config[k] = st.column_config.Column(traducir(k))
            st.dataframe(tabla_m, hide_index=True, width="stretch", column_config=config,
                         height=min(520, 40 + 35 * len(tabla_m)))
        res = (workbook or {}).get("consolidado") if sheet == HOJA_BASE else None
        nombre_archivo = (workbook or {}).get("filename") or "datos"  # idioma: no
        firma = (str(nombre_archivo), sheet, metrica, dim, modo, len(df), float(t["real"]), str(filtros))
        preparar_y_descargar(
            "cv_excel",
            firma,
            lambda: _excel(cv, tm, metrica, nombre_archivo, res),
            traducir("Como_vamos_{fecha}.xlsx", fecha=c["fecha"].strftime("%Y-%m-%d")),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            preparar=traducir("Preparar el Excel del avance"),
            descargar=traducir("⬇️ Descargar el avance (Excel)"),
            ayuda=traducir("El avance, cómo van las metas")
            + (traducir(", cómo se armó la base y la base consolidada") if res else "")
            + ".",
            primario=True,
        )


def _excel(cv, tm, metrica, origen, res):
    from ui.report_como_vamos import build_como_vamos_excel
    return build_como_vamos_excel(cv, tm, str(metrica), str(origen), res)
