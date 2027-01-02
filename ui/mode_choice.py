"""Pantalla intermedia entre la bienvenida y el resto de la app: elegir entre
Análisis Completo (el panel principal), Análisis Territorial (el mismo panel,
entrando directo por el mapa) o Seguimiento de Logística.

Se dibuja en JavaScript (`ui/web/modos.*` vía `ui/components/escena.py`):
cada tarjeta entera es el botón, con una figurita animada del modo y luz que
sigue al cursor. Si JavaScript no está disponible, queda la versión en
Streamlit puro (`_render_clasico`)."""
from __future__ import annotations

from core.idioma import t
import streamlit as st
from core.marca import NOMBRE_APP
from ui.components.iconos import LOGO
from ui.assets import image_data_uri
from ui.styles.theme import fondo_vivo
from ui.components.escena import NO_DISPONIBLE, botones_ocultos, escena

_MODOS = ("completo", "territorial", "logistica")


def _textos_modos() -> dict:
    rotulos = {
        'entrar': t('Entrar '),
        'pregunta': t('¿Cómo quieres analizar tu información hoy?'),
        'instruccion': t(
            'Elige según lo que necesites — puedes cambiar de modo cuando quieras desde la '
            'barra lateral.'
        ),
    }
    modos = {
        'completo': {
            'titulo': t('Análisis Completo'),
            'texto': t(
                'Todo el panel: qué pasó, por qué y qué atacar, cómo va cada uno, proyección, '
                'comparaciones y seguimiento, con informes listos para enviar.'
            ),
            'puntos': [
                t('Parte del día y plan de acción desde el primer momento'),
                t('Pregúntale al archivo y asistente IA'),
                t('Excel ejecutivo, informes HTML e interactivo'),
            ],
        },
        'territorial': {
            'titulo': t('Análisis Territorial'),
            'texto': t(
                'Tu red sobre el mapa: dónde se concentra, dónde falta cobertura y dónde crecer, '
                'con semáforo por zona y plan de acción.'
            ),
            'puntos': [
                t('Cada zona en el mapa, con su detalle'),
                t('Dónde crecer con datos de población DANE'),
                t('El panel completo, entrando por el territorio'),
            ],
        },
        'logistica': {
            'titulo': t('Seguimiento de Logística'),
            'texto': t(
                'Haz seguimiento a tu operación logística: carga el archivo de seguimiento y '
                'revisa cómo va, en una sección propia.'
            ),
            'puntos': [
                t('Tu propio archivo, sin mezclarlo con el panel'),
                t('Seguimiento de la operación'),
                t('En construcción: se irá ampliando'),
            ],
        },
    }
    return {"rotulos": rotulos, "modos": modos}


def render_mode_choice() -> str | None:
    """Muestra las 3 tarjetas. Devuelve 'completo', 'territorial' o
    'logistica' si el usuario eligió una, o None si sigue sin elegir."""
    fondo_vivo()
    imagenes = {"completo": image_data_uri("mapa.jpg"), "territorial": image_data_uri("ciudad_red.jpg"),
                "logistica": image_data_uri("datos1.jpg")}
    botones = {modo: f"choose_{modo}" for modo in _MODOS}
    datos = {"nombre": NOMBRE_APP, "logo": LOGO, "imagenes": imagenes, "botones": botones, **_textos_modos()}
    accion = escena("modos", datos, clave="modos_js")
    if accion is not NO_DISPONIBLE:
        # El clic llega por el botón oculto (camino principal) o por el aviso del componente.
        accion = botones_ocultos(botones) or accion
        return accion if accion in _MODOS else None
    return _render_clasico()


def _render_clasico() -> str | None:
    # Foto de portada de cada tarjeta (assets/images/*.jpg, provistas por el
    # usuario). "Completo" = mapa mundial.
    completo_cover = image_data_uri("mapa.jpg")
    # "Territorial" = la ciudad como red: es la misma foto que ya encabeza la
    # pestaña de Georeferenciación, así que la tarjeta y su destino se
    # reconocen como el mismo sitio.
    territorial_cover = image_data_uri("ciudad_red.jpg")
    # "Logística" = la red de flujos: rutas y movimientos.
    logistica_cover = image_data_uri("datos1.jpg")

    st.markdown(
        """
        <style>
        @keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
        .mode-hero{text-align:center;max-width:640px;margin:5vh auto 34px;padding:0 12px;animation:fadeUp .5s ease both}
        .mode-hero h1{font-size:26px;font-weight:850;letter-spacing:-.02em;margin:0 0 8px;color:var(--text)}
        .mode-hero p{font-size:13.5px;color:var(--muted)}
        .mode-card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius-lg);
          overflow:hidden;box-shadow:var(--shadow-md),var(--glow-ring);animation:fadeUp .55s ease both;
          transition:transform .18s ease,box-shadow .18s ease}
        .mode-card:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg),var(--glow-ring)}
        .mode-card:nth-child(2){animation-delay:.08s}
        .mode-card:nth-child(3){animation-delay:.16s}
        /* Foto de portada: bg-image a todo el ancho, con un degradado que se
           funde con var(--panel) hacia abajo para que el texto de la tarjeta
           (que sigue viviendo en .mode-card-body, sobre fondo sólido) nunca
           pierda contraste — la foto es decorativa, no el fondo del texto. */
        .mode-card-cover{height:132px;background-size:cover;background-position:center;position:relative}
        .mode-card-cover:after{content:"";position:absolute;inset:0;
          background:linear-gradient(to top,var(--panel) 0%,rgba(0,0,0,0) 75%)}
        .mode-card-body{padding:18px 24px 26px}
        .mode-card-icon{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:21px;margin:-38px 0 14px;position:relative;box-shadow:var(--shadow-md)}
        .mode-card.completo .mode-card-icon{background:var(--purple-soft);color:var(--purple)}
        .mode-card.logistica .mode-card-icon{background:var(--amber-soft);color:var(--amber-strong)}
        .mode-card.territorial .mode-card-icon{background:var(--teal-soft);color:var(--teal)}
        .mode-card h3{margin:0 0 6px;font-size:17px;font-weight:800;font-family:'Sora','Inter',sans-serif}
        .mode-card p{margin:0 0 4px;font-size:13px;color:var(--muted);line-height:1.55;min-height:64px}
        .mode-card ul{margin:10px 0 0;padding-left:18px;font-size:12px;color:var(--muted)}
        .mode-card li{margin-bottom:3px}
        @media(max-width:760px){.mode-card-cover{height:104px}}
        /* Los tres botones, del mismo color. Son caminos equivalentes: uno
           rojo y los otros blancos hacía leer los de la derecha como opciones
           menores, cuando no lo son.
           Se fuerza aquí además de pasar type="primary" a los tres: esta
           pantalla es lo primero que se ve y no debe depender de que el tema
           global gane la pelea de estilos. La regla es segura porque en este
           punto de app.py todavía no se dibujó nada más —ni el sidebar—, así
           que los únicos botones en pantalla son estos. */
        .stButton>button{
          background:linear-gradient(180deg,#6366f1,#4f46e5)!important;
          border:1px solid #4338ca!important;color:#fff!important;font-weight:750!important;
          box-shadow:0 4px 12px rgba(79,70,229,.25)!important}
        .stButton>button:hover{
          background:linear-gradient(180deg,#7c74f6,#4f46e5)!important;
          transform:translateY(-1px);box-shadow:0 6px 16px rgba(79,70,229,.3)!important}
        .stButton>button p{color:#fff!important;font-weight:750!important}
        </style>
        """
        f"""<div class="mode-hero">
          <h1>{t('¿Cómo quieres analizar tu Excel hoy?')}</h1>
          <p>{t('Elige según lo que necesites — puedes cambiar de modo cuando quieras.')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Tres caminos. «Análisis Práctico» (subir, resumen y preguntas) se quitó
    # por redundante: el panel completo ya abre con su resumen y trae
    # el buscador y el Asistente IA.
    col1, col2, col3 = st.columns(3, gap="large")
    choice = None

    with col1:
        cuerpo = t(
            'Todo el panel: qué pasó, por qué y qué atacar, cómo va cada uno,\n'
            '                proyección, comparaciones y seguimiento, con informes listos para enviar.'
        )
        st.markdown(
            f"""
            <div class="mode-card completo">
              <div class="mode-card-cover" style="background-image:url({completo_cover})"></div>
              <div class="mode-card-body">
                <div class="mode-card-icon">🧭</div>
                <h3>{t('Análisis Completo')}</h3>
                <p>{cuerpo}</p>
                <ul>
                  <li>{t('Resumen y plan de acción desde el primer momento')}</li>
                  <li>{t('Buscador y Asistente IA incluidos')}</li>
                  <li>{t('Excel ejecutivo, informes HTML e interactivo')}</li>
                </ul>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        # Mismo `type="primary"` que el botón de al lado: son dos caminos
        # equivalentes, no uno principal y uno secundario.
        if st.button(t("🧭 Ir a Análisis Completo"), type="primary", width="stretch", key="choose_completo"):
            choice = "completo"

    with col2:
        cuerpo = t(
            'Mapea tu red, encuentra dónde expandir: georreferenciación, estratos, densidad\n'
            '                poblacional y rentabilidad de despliegue en un solo panel.'
        )
        st.markdown(
            f"""
            <div class="mode-card territorial">
              <div class="mode-card-cover" style="background-image:url({territorial_cover})"></div>
              <div class="mode-card-body">
                <div class="mode-card-icon">🗺️</div>
                <h3>{t('Análisis Territorial')}</h3>
                <p>{cuerpo}</p>
                <ul>
                  <li>{t('Tu red sobre el mapa, punto por punto')}</li>
                  <li>{t('Dónde se concentra y dónde falta cobertura')}</li>
                  <li>{t('El panel completo, entrando por el territorio')}</li>
                </ul>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        # Lleva al mismo panel principal, pero entrando por el mapa:
        # el análisis territorial no es un motor aparte, es el mismo archivo
        # leído desde la geografía, así que duplicar la app habría sido
        # mantener dos veces lo mismo.
        if st.button(t("🗺️ Ir a Análisis Territorial"), type="primary", width="stretch", key="choose_territorial"):
            choice = "territorial"

    with col3:
        cuerpo = t(
            'Haz seguimiento a tu operación logística: carga el archivo de seguimiento y revisa\n'
            '                cómo va, en una sección propia.'
        )
        st.markdown(
            f"""
            <div class="mode-card logistica">
              <div class="mode-card-cover" style="background-image:url({logistica_cover})"></div>
              <div class="mode-card-body">
                <div class="mode-card-icon">🚚</div>
                <h3>{t('Seguimiento de Logística')}</h3>
                <p>{cuerpo}</p>
                <ul>
                  <li>{t('Tu propio archivo, sin mezclarlo con el panel')}</li>
                  <li>{t('Seguimiento de la operación')}</li>
                  <li>{t('En construcción: se irá ampliando')}</li>
                </ul>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(t("🚚 Ir a Seguimiento de Logística"), type="primary", width="stretch",
                     key="choose_logistica"):
            choice = "logistica"

    return choice
