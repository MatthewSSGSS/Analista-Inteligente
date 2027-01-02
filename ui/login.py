"""Pantalla de login: usuario y contraseña, antes de cualquier otra cosa."""
from __future__ import annotations

from core.idioma import pct, t
import streamlit as st

import core.auth_engine as auth_engine
from core.marca import NOMBRE_APP
from ui import visita
from ui.components.escena import NO_DISPONIBLE, escena
from ui.components.iconos import LOGO, nombre
from ui.idioma import datos_selector, elegir, seleccionar

# ─────────────────────────────────────────────────────────────────────────
# INTERRUPTOR TEMPORAL: mientras la conexión a la base de datos esté rota
# (el error NoSuchModuleError), validar la contraseña de verdad haría
# tronar la app en cada intento de entrar. Con esto en True, el botón
# "Entrar" deja pasar sin comprobar nada contra la base de datos — el
# diseño y el flujo de "Crear cuenta" quedan intactos para cuando se
# arregle la conexión.
#
# Para volver a exigir usuario/contraseña reales: cambia esto a False.
# ─────────────────────────────────────────────────────────────────────────
BYPASS_AUTH_TEMPORARY = True


# Siempre oscura, también en modo claro: es la portada de la marca. Todo cuelga de `.st-key-acceso_tarjeta` para ganarle al
# tema (pestañas y etiquetas en píldoras blancas) sin repetir sus reglas.
_ESTILO = """<style>
[data-testid="stApp"]{background:radial-gradient(900px 620px at 30% 62%,rgba(79,70,229,.34),transparent 62%),
  radial-gradient(700px 520px at 4% 104%,rgba(34,211,238,.16),transparent 60%),linear-gradient(160deg,#070a16,#0b1022 55%,#070a14)!important;background-attachment:fixed!important}
html,body{background:#070a16!important}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stHeader"]{background:transparent!important}
[data-testid="stHeader"]{display:none!important}
[data-testid="stApp"] [data-testid="stMain"] [data-testid="stMainBlockContainer"]{max-width:none!important;padding:0!important}
/* El bloque de estilos también ocupa su renglón: sin separación, las dos mitades empiezan arriba del todo. */
[data-testid="stMainBlockContainer"]>[data-testid="stVerticalBlock"]{gap:0!important}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(.st-key-acceso_tarjeta){gap:0!important;flex-wrap:nowrap!important;align-items:stretch}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-acceso_tarjeta){
  display:flex;flex-direction:column;justify-content:flex-start;min-height:100vh;padding:clamp(84px,15vh,170px) clamp(26px,3.4vw,60px) 34px;
  background:linear-gradient(180deg,rgba(17,24,48,.84),rgba(10,15,32,.9));border-left:1px solid rgba(129,140,248,.24);
  box-shadow:-30px 0 80px rgba(0,0,0,.35)}
[data-testid="stColumn"]:has(.st-key-acceso_tarjeta)>div{width:100%;max-width:430px;margin:0 auto;height:auto!important;flex:none!important}

.st-key-acceso_tarjeta{gap:14px!important;animation:accEntra .6s cubic-bezier(.2,.7,.2,1) both}
@keyframes accEntra{from{opacity:0;transform:translateY(16px)}}
.acc-t{font-family:var(--font-display,"Sora",sans-serif);font-weight:800;font-size:30px;line-height:1.12;letter-spacing:-.03em;color:#fff!important;margin:0}
.acc-cab{margin-bottom:22px}
.acc-s{font-size:14.5px;line-height:1.5;color:#aab5cf!important;margin:8px 0 4px}

.st-key-acceso_tarjeta .stTabs [role="tablist"][role]{display:flex;gap:4px!important;padding:4px!important;border:1px solid rgba(255,255,255,.1)!important;
  border-radius:14px!important;background:rgba(5,8,20,.6)!important;box-shadow:none!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stTabs [data-testid="stTab"]{flex:1;justify-content:center;height:40px!important;margin:0!important;border:0!important;border-radius:10px!important;
  background:transparent!important;box-shadow:none!important;transform:none!important;transition:background .2s ease}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stTabs [data-testid="stTab"] *{color:#aab5cf!important;font-weight:650!important;font-size:14px!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stTabs [data-testid="stTab"]:hover *{color:#fff!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stTabs [data-testid="stTab"][aria-selected="true"]{background:rgba(129,140,248,.26)!important;box-shadow:inset 0 0 0 1px rgba(165,180,252,.5)!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stTabs [data-testid="stTab"][aria-selected="true"] *{color:#fff!important;font-weight:750!important}
.st-key-acceso_tarjeta .react-aria-SelectionIndicator,.st-key-acceso_tarjeta [data-baseweb="tab-highlight"],.st-key-acceso_tarjeta [data-baseweb="tab-border"]{display:none!important}
.st-key-acceso_tarjeta [role="tabpanel"]{padding-top:18px!important}

.st-key-acceso_tarjeta [data-testid="stWidgetLabel"],.st-key-acceso_tarjeta [data-testid="stCaptionContainer"]{background:transparent!important;border:0!important;box-shadow:none!important;padding:0 0 4px!important}
.st-key-acceso_tarjeta [data-testid="stWidgetLabel"] *{color:#d6dcef!important;font-weight:650!important;font-size:13px!important}
.st-key-acceso_tarjeta [data-testid="stCaptionContainer"],.st-key-acceso_tarjeta [data-testid="stCaptionContainer"] *{color:#b9c3da!important;opacity:1!important;font-size:14px!important}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"]{height:50px!important;border-radius:13px!important;background:rgba(5,8,20,.72)!important;
  border:1px solid rgba(148,163,214,.3)!important;transition:border-color .18s ease,box-shadow .18s ease}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"]:hover{border-color:rgba(165,180,252,.6)!important}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"]:focus-within{border-color:#22d3ee!important;box-shadow:0 0 0 4px rgba(34,211,238,.16)!important}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"] *{background-color:transparent!important;color:#aab5cf!important}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"] input{height:48px!important;border:0!important;outline:0!important;box-shadow:none!important;
  color:#fff!important;-webkit-text-fill-color:#fff!important;caret-color:#22d3ee;font-size:16px!important}
.st-key-acceso_tarjeta [data-testid="stTextInputRootElement"] input:-webkit-autofill{-webkit-box-shadow:0 0 0 60px #0b1126 inset!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"]{background:transparent!important;border:0!important;box-shadow:none!important}
/* «Press Enter to apply» de Streamlit: en inglés y encima de la contraseña. */
.st-key-acceso_tarjeta [data-testid="InputInstructions"]{display:none!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"]{padding:11px 14px!important;border-radius:13px!important;background:rgba(34,211,238,.08)!important;border:1px solid rgba(34,211,238,.28)!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"] *{color:#d9f6fc!important;font-size:13.5px!important;line-height:1.5!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){background:rgba(255,91,108,.12)!important;border-color:rgba(255,91,108,.45)!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) *{color:#ffd5da!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){background:rgba(240,166,62,.12)!important;border-color:rgba(240,166,62,.45)!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta [data-testid="stAlert"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) *{color:#ffe3bb!important}

.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stButton>button{min-height:50px!important;border-radius:13px!important;transition:transform .16s ease,box-shadow .16s ease,background .16s ease}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .stButton>button *{color:#fff!important;font-weight:750!important;font-size:15px!important}
.st-key-acceso_tarjeta :is(.st-key-login_submit,.st-key-signup_submit) button{border:0!important;background:linear-gradient(100deg,#4f46e5,#6366f1 55%,#3b82f6)!important;
  box-shadow:0 14px 34px rgba(79,70,229,.45),inset 0 1px 0 rgba(255,255,255,.28)!important}
.st-key-acceso_tarjeta :is(.st-key-login_submit,.st-key-signup_submit) button:hover{transform:translateY(-2px);box-shadow:0 18px 42px rgba(79,70,229,.6),inset 0 1px 0 rgba(255,255,255,.3)!important}
.st-key-acceso_tarjeta .st-key-acceso_probar button{background:rgba(255,255,255,.05)!important;border:1px solid rgba(165,180,252,.42)!important;box-shadow:none!important}
.st-key-acceso_tarjeta .st-key-acceso_probar button:hover{background:rgba(129,140,248,.18)!important;border-color:#a5b4fc!important}
.st-key-acceso_tarjeta .stButton>button:focus-visible{outline:3px solid rgba(34,211,238,.7)!important;outline-offset:2px}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .st-key-acceso_volver button{min-height:36px!important;border:0!important;background:transparent!important;box-shadow:none!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .st-key-acceso_volver button *{color:#aab5cf!important;font-weight:600!important;font-size:13.5px!important}
.st-key-acceso_tarjeta.st-key-acceso_tarjeta .st-key-acceso_volver button:hover *{color:#fff!important}
.acceso-o{display:flex;align-items:center;gap:12px;margin:4px 0 16px;font-size:13px}
.acceso-o span{color:#aab5cf!important}
.acceso-o::before,.acceso-o::after{content:"";flex:1;height:1px;background:rgba(255,255,255,.14)}

@media (max-width:1024px){
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(.st-key-acceso_tarjeta){flex-direction:column}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(.st-key-acceso_tarjeta)>[data-testid="stColumn"]{flex:none!important;width:100%!important;min-width:0!important}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-acceso_tarjeta){min-height:0;padding:6px 20px 34px;background:none;border:0;box-shadow:none}
  .acc-cab:not(.sin-escena){display:none}
}
@media (max-height:780px) and (min-width:1025px){
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-acceso_tarjeta){padding-top:52px;padding-bottom:14px}
  .st-key-acceso_tarjeta{gap:7px!important}.acc-t{font-size:25px}.acc-s{margin:4px 0 0}.acceso-o{margin:0 0 14px}
  .st-key-acceso_tarjeta [role="tabpanel"]{padding-top:10px!important}
}
@media (prefers-reduced-motion:reduce){.st-key-acceso_tarjeta{animation:none}}
</style>"""


def _datos_escena() -> dict:
    """Lo que dibuja ui/web/acceso.js. Son cifras inventadas, y la pantalla lo dice (`nota`)."""
    return {
        "nombre": NOMBRE_APP, "logo": LOGO, "idioma": datos_selector(),
        "titulo": t("De tu archivo a la decisión"), "subtitulo": t("Qué pasó, por qué y qué hacer ahora. En segundos y con tus propios datos."),
        "orbita": [{"icono": icono, "n": t(nombre)} for icono, nombre in (
            ("payments", "Ventas"), ("handshake", "Clientes"), ("flag", "Metas"), ("map", "Territorio"), ("groups", "Personas"), ("inventory_2", "Inventario"))],
        "medidor": {"titulo": t("Cumplimiento"), "real": .86, "toca": .79, "valor": pct(86, 0), "nota": t("lo normal hoy: {valor}", valor=pct(79, 0))},
        "rotulo_empuja": t("Quién empuja y quién frena"),
        "empuja": [{"n": t(zona), "v": v, "t": ("+" if v > 0 else "−") + pct(abs(v), 0)} for zona, v in (("Norte", 18), ("Centro", 9), ("Sur", -11))],
        "rotulo_hacer": t("Qué hacer ahora"), "hacer": t("Recuperar la región Sur: vale ≈ 47 M al mes."),
        "pasos": [t("Lee tu archivo y dice cómo vas"), t("Encuentra quién y por qué"), t("Propone qué hacer primero")],
        "nota": t("Las cifras de esta pantalla son un ejemplo."),
    }


def _crear_cuenta() -> None:
    st.caption(t("Crea tu cuenta para entrar a {app} con tu equipo.", app=NOMBRE_APP))
    new_name = st.text_input(t("Tu nombre (opcional)"), key="signup_name", icon=":material/badge:")
    new_username = st.text_input(t("Elige un usuario"), key="signup_username", icon=":material/person:",
                                 help=t("Solo letras, números, puntos y guiones. Sin espacios."))
    new_password = st.text_input(t("Elige una contraseña"), type="password", key="signup_password", icon=":material/lock:")
    new_password2 = st.text_input(t("Repite la contraseña"), type="password", key="signup_password2", icon=":material/lock:")
    if st.button(t("Crear cuenta →"), width="stretch", key="signup_submit"):
        if not new_username or not new_password:
            st.warning(t("Completa usuario y contraseña."))
        elif new_password != new_password2:
            st.error(t("Las contraseñas no coinciden."))
        else:
            ok, msg = auth_engine.create_user(new_username, new_password, new_name)
            if ok:
                st.success(t(msg) + t(" Ya puedes iniciar sesión en la otra pestaña."))
            else:
                st.error(t(msg))


def render_login():
    """A la izquierda, la órbita de la marca (ui/web/acceso.*); a la derecha, el acceso con campos de Streamlit."""
    st.markdown(_ESTILO, unsafe_allow_html=True)
    escenario, panel = st.columns([1.5, 1])
    with escenario:
        accion = escena("acceso", _datos_escena(), clave="acceso_js")
        if accion is NO_DISPONIBLE:
            seleccionar("idioma_acceso", compacto=True)
        else:
            elegir(accion)

    with panel, st.container(key="acceso_tarjeta"):
        sin_escena = " sin-escena" if accion is NO_DISPONIBLE else ""
        st.markdown(f'<div class="acc-cab{sin_escena}"><div class="acc-t" role="heading" aria-level="2">{t("Entra a {app}", app=NOMBRE_APP)}</div>'
                    f'<p class="acc-s">{t("Tus archivos, leídos como lo haría un analista.")}</p></div>', unsafe_allow_html=True)
        tab_login, tab_signup = st.tabs([t("Iniciar sesión"), t("Crear cuenta")])

        with tab_login:
            if BYPASS_AUTH_TEMPORARY:
                st.info(t("Por ahora no necesitas usuario ni contraseña. Deja los campos vacíos y pulsa «Seguir»."))
            username = st.text_input(t("Usuario"), key="login_username", icon=":material/person:")
            password = st.text_input(t("Contraseña"), type="password", key="login_password", icon=":material/lock:")
            if st.button(t("Seguir →") if BYPASS_AUTH_TEMPORARY else t("Entrar →"), type="primary", width="stretch", key="login_submit"):
                if BYPASS_AUTH_TEMPORARY:
                    # No toca la base de datos (que ahora mismo está rota) —
                    # solo deja pasar. El nombre que se muestra en la sidebar
                    # usa lo que hayas escrito, o "Invitado" si lo dejaste vacío.
                    st.session_state.auth_user = {"username": username or "invitado", "display_name": username or "Invitado"}
                    st.session_state.authenticated = True
                    st.rerun()
                elif not username or not password:
                    st.warning(t("Escribe tu usuario y tu contraseña."))
                else:
                    ok, msg = auth_engine.authenticate(username, password)
                    if ok:
                        st.rerun()
                    else:
                        st.error(t(msg))

        with tab_signup:
            # Mientras no se puedan crear cuentas, se dice; cuatro campos apagados solo confundían.
            if BYPASS_AUTH_TEMPORARY:
                st.info(t("Todavía no se pueden crear cuentas, y no la necesitas. Vuelve a «Iniciar sesión» y pulsa «Seguir»."))
            else:
                _crear_cuenta()

        # Quien solo quiere conocer la app no necesita cuenta (ui/visita.py).
        st.markdown(f'<div class="acceso-o"><span>{t("¿Solo quieres conocerla?")}</span></div>', unsafe_allow_html=True)
        st.button(nombre(t("▶️ Probar con datos de ejemplo")), key="acceso_probar", icon=":material/play_circle:", width="stretch", on_click=visita.probar)
        st.button(t("← Volver al inicio"), key="acceso_volver", width="stretch", on_click=visita.volver_al_inicio)
