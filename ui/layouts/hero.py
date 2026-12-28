"""Encabezado principal de página (`.hero`).

Cubre el caso simple (título + subtítulo, usado por app.py para el
encabezado de toda la app) y la variante con el isotipo de marca a la
izquierda (usada por la pantalla de Inicio). `ui/tracking.py` tiene una
tercera variante (identidad de una persona + badge de confianza a la
derecha) lo bastante distinta — contenido específico de esa pantalla, no
solo título/subtítulo — que no se fuerza aquí; ver notas de la tarea 06.
"""
from __future__ import annotations

import streamlit as st

from core.idioma import t


def hero_app(title: str, subtitle: str, pasos: list[str] | None = None, compacto: bool = False) -> None:
    """Encabezado de marca de la app (`.app-hero`): isotipo, título y lo que
    hace la herramienta en pasos. Reemplaza al `hero(band=True)` de app.py,
    que era una franja gris plana con un emoji por logo.

    `compacto=True` (con un archivo ya abierto): una franja delgada, sin
    subtítulo ni pasos. Esa presentación sirve la primera vez; después ocupaba
    ~170 px de lo alto de CADA vista y el gerente, en un portátil, veía la
    cabecera y la barra de vistas pero no el contenido sin bajar.

    El título va en un <div> y no en un <h1>: Streamlit envuelve los h1-h6
    en un <span> con ancla propia que pisaba el color (ver `.hero-band`)."""
    import html as _html
    if compacto:
        pasos, subtitle = None, ""
    chips = "".join(f'<span><i>{i}</i>{_html.escape(p)}</span>' for i, p in enumerate(pasos or [], 1))
    st.markdown(
        f'<div class="app-hero{" compacto" if compacto else ""}"><div class="app-hero-orb"></div>'
        f'<div class="app-hero-txt"><div class="app-hero-kicker">{t("Centro de control comercial")}</div>'
        f'<div class="app-hero-title">{_html.escape(title)}</div>'
        + (f'<p>{_html.escape(subtitle)}</p>' if subtitle else "") + '</div>'
        + (f'<div class="app-hero-pasos">{chips}</div>' if chips else "")
        + '</div>',
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str | None = None, icon: bool = False, tight: bool = False, band: bool = False) -> None:
    """Renderiza el bloque `.hero`. `icon=True` antepone el isotipo de
    marca (círculo `var(--brand-orb)`); `tight=True` reduce el aire debajo
    del título, como ya hacía la variante con icono.

    `band=True` añade la clase `hero-band` (texto blanco fijo, con sombra) —
    es para cualquier hero que termine sentado sobre una foto de fondo, sea
    la franja compartida de nivel superior (app.py, `.block-container:before`
    en ui/styles/theme.py) o un fondo propio de una sola pestaña (ui/home.py,
    dentro de `.st-key-home_hero_band`). El de ui/tracking.py vive sobre
    fondo normal y no lo usa — por eso sigue siendo opt-in, no el
    comportamiento por defecto de `.hero`."""
    classes = "hero hero-band" if band else "hero"
    style = ' style="border-bottom:none;padding-bottom:4px;"' if tight else ""
    subtitle_html = f"<p>{subtitle}</p>" if subtitle else ""
    if icon:
        st.markdown(
            f'<div class="{classes}"{style}>'
            f'<div style="display:flex;align-items:center;gap:14px;">'
            f'<div style="width:46px;height:46px;border-radius:50%;flex:0 0 46px;'
            f'background:var(--brand-orb);'
            f'box-shadow:inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35);"></div>'
            f'<div><h1>{title}</h1>{subtitle_html}</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(f'<div class="{classes}"{style}><h1>{title}</h1>{subtitle_html}</div>', unsafe_allow_html=True)
