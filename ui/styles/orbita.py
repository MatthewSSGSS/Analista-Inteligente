"""La última capa del tema: el menú en árbol, los íconos de línea, el botón de expandir y la guía sobre la pantalla.

Usa los tokens de `theme.py` (nunca los redefine) y el color de la sección (`--vista`). El cian #22d3ee es solo luz; las
luces del menú (`--luz`) las pone `ui/layouts/tabs._css_menu` y son el semáforo de siempre: verde, ámbar, rojo.
"""


def orbita_css() -> str:
    return """<style>
/* ── Íconos de línea ─────────────────────────────────────────────────── */
.ic-m{font-family:"Material Symbols Rounded"!important;font-weight:400;font-style:normal;font-size:18px;line-height:1;letter-spacing:normal;
  text-transform:none;display:inline-block;white-space:nowrap;direction:ltr;font-feature-settings:"liga";-webkit-font-smoothing:antialiased;
  vertical-align:-4px;color:inherit;user-select:none}
.ruta .ruta-vista .ic-m{font-size:17px;margin-right:5px;color:var(--vista-txt,var(--vista))!important}

/* ── Menú lateral ────────────────────────────────────────────────────── */
section[data-testid="stSidebar"]{border-right:0!important;
  background:linear-gradient(rgba(148,163,255,.045) 1px,transparent 1px) 0 0/100% 28px,
    linear-gradient(90deg,rgba(148,163,255,.045) 1px,transparent 1px) 0 0/28px 100%,
    radial-gradient(420px 320px at 0% 0%,color-mix(in srgb,var(--vista,#4f46e5) 34%,transparent),transparent 70%),
    radial-gradient(360px 360px at 100% 100%,rgba(34,211,238,.12),transparent 70%),
    linear-gradient(180deg,#0a1022 0%,#070b18 100%)!important}
/* El filo del menú: una línea de luz que baja */
section[data-testid="stSidebar"]::after{content:"";position:absolute;right:0;top:0;bottom:0;width:1px;z-index:2;pointer-events:none;
  background:linear-gradient(180deg,transparent,color-mix(in srgb,var(--vista,#4f46e5) 70%,#22d3ee) 30%,rgba(34,211,238,.35) 70%,transparent)}
.sidebar-logo-mark{width:38px!important;height:38px!important;flex:0 0 38px!important;border-radius:12px!important}
.sidebar-logo-mark svg{width:32px;height:32px}.sidebar-logo{gap:11px!important}
.rail-base{position:relative;border-radius:12px!important;border:1px solid rgba(148,163,255,.16)!important;
  background:linear-gradient(135deg,rgba(99,102,241,.14),rgba(255,255,255,.03))!important}
.rail-base::before,.rail-base::after{content:"";position:absolute;width:12px;height:12px;pointer-events:none;border:1.5px solid #22d3ee;opacity:.8}
.rail-base::before{top:-1px;left:-1px;border-right:0;border-bottom:0;border-top-left-radius:12px}
.rail-base::after{bottom:-1px;right:-1px;border-left:0;border-top:0;border-bottom-right-radius:12px}
.st-key-nav_secciones{gap:3px!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button{border-radius:12px!important;padding:6px 10px 6px 8px!important;min-height:52px!important;
  transition:background .18s ease,border-color .18s ease}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button>div{display:flex!important;align-items:center!important;gap:11px!important;min-width:0}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button>div>span{display:flex!important;align-items:center;gap:11px;min-width:0;width:100%;text-align:left}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button>div>span>span:has([data-testid="stIconMaterial"]){flex:none;width:auto!important;margin:0!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button [data-testid="stMarkdownContainer"]{min-width:0;width:100%}
/* El ícono, en su placa */
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button [data-testid="stIconMaterial"]{flex:none;width:36px;height:36px;margin:0!important;
  display:grid!important;place-items:center;font-size:20px!important;border-radius:10px;color:#aab6ff!important;
  background:linear-gradient(145deg,rgba(148,163,255,.16),rgba(148,163,255,.04));
  box-shadow:inset 0 0 0 1px rgba(148,163,255,.2);transition:box-shadow .2s ease,background .2s ease,color .2s ease}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button:hover [data-testid="stIconMaterial"]{color:#fff!important;
  box-shadow:inset 0 0 0 1px rgba(34,211,238,.55),0 0 16px rgba(34,211,238,.22)}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button[kind="primary"] [data-testid="stIconMaterial"]{color:#fff!important;
  background:linear-gradient(145deg,color-mix(in srgb,var(--vista,#4f46e5) 82%,#22d3ee),color-mix(in srgb,var(--vista,#4f46e5) 86%,#000));
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.28),0 0 20px color-mix(in srgb,var(--vista,#4f46e5) 60%,transparent)}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button[kind="primary"]{
  background:linear-gradient(100deg,color-mix(in srgb,var(--vista,#4f46e5) 46%,#0b1222),color-mix(in srgb,var(--vista,#4f46e5) 10%,transparent))!important;
  border-color:color-mix(in srgb,var(--vista,#4f46e5) 42%,transparent)!important;box-shadow:none!important}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button p{white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis;font-size:14px!important;
  line-height:1.3!important;padding-right:14px}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button p::after{white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis;font-size:11.5px!important;
  margin-top:1px!important;color:#93a0c0!important;letter-spacing:0}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button[kind="primary"] p::after{color:#dbe3ff!important}
section[data-testid="stSidebar"] .st-key-nav_secciones [class*="st-key-nav_sec_"] .stButton button{min-height:52px!important;padding:6px 10px 6px 8px!important}
/* La luz de cada sección: su estado de hoy */
.st-key-nav_secciones [class*="st-key-nav_sec_"]{position:relative}
.st-key-nav_secciones [class*="st-key-nav_sec_"]::after{content:"";position:absolute;right:13px;top:13px;width:8px;height:8px;border-radius:50%;
  pointer-events:none;background:var(--luz,transparent);box-shadow:0 0 0 3px color-mix(in srgb,var(--luz,transparent) 22%,transparent),0 0 12px var(--luz,transparent)}
section[data-testid="stSidebar"] .st-key-nav_inicio{border-bottom:0!important;padding-bottom:0!important;margin-bottom:2px!important}
section[data-testid="stSidebar"] .st-key-nav_inicio .stButton button{min-height:48px!important}
/* Las pantallas de la sección abierta: un árbol, a un clic */
section[data-testid="stSidebar"] .st-key-nav_sub{gap:1px!important;position:relative;margin:2px 0 8px 25px;padding-left:15px;width:calc(100% - 25px)!important;min-width:0}
.st-key-nav_sub::before{content:"";position:absolute;left:0;top:2px;bottom:12px;width:2px;border-radius:2px;
  background:linear-gradient(180deg,var(--vista,#4f46e5),#22d3ee 55%,rgba(34,211,238,.12))}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button{min-height:34px!important;padding:0 8px!important;border-radius:9px!important;
  border:1px solid transparent!important;background:transparent!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button:hover{background:rgba(255,255,255,.06)!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button>div>span{gap:8px!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button [data-testid="stIconMaterial"]{width:20px;height:20px;font-size:17px!important;
  background:none!important;box-shadow:none!important;color:#8fa0d8!important}
.st-key-nav_secciones .st-key-nav_sub .stButton button p{font-size:13px!important;font-weight:600!important;color:#c3ccdf!important;white-space:nowrap!important;
  overflow:hidden;text-overflow:ellipsis}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"]{background:rgba(34,211,238,.11)!important;
  border-color:rgba(34,211,238,.28)!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"]::after{display:none}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"]::before{left:-16px;top:50%;bottom:auto;width:8px;height:8px;
  margin-top:-4px;border-radius:50%;background:#22d3ee;box-shadow:0 0 12px #22d3ee}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"]{overflow:visible!important}
.st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"] p{color:#fff!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .st-key-nav_sub .stButton button[kind="primary"] [data-testid="stIconMaterial"]{color:#7ee7f7!important}
/* La guía, siempre a la vista: la puerta del que no sabe a dónde ir */
section[data-testid="stSidebar"] .st-key-nav_guia{margin-top:8px}
section[data-testid="stSidebar"] .st-key-nav_guia .stButton button{min-height:46px!important;border:1px dashed rgba(34,211,238,.45)!important;
  background:rgba(34,211,238,.07)!important}
section[data-testid="stSidebar"] .st-key-nav_guia .stButton button:hover{background:rgba(34,211,238,.14)!important}
section[data-testid="stSidebar"] .st-key-nav_guia .stButton button [data-testid="stIconMaterial"]{color:#22d3ee!important}

/* ── Pestañas, secciones del celular y barra de arriba, con ícono ────── */
.st-key-nav_barra .stButton button>div>span,.st-key-nav_secciones_movil .stButton button>div>span,.st-key-nav_ruta .stButton button>div>span,
.st-key-app_mando .stButton button>div>span{display:inline-flex;align-items:center;gap:6px}
.st-key-nav_barra .stButton button>div>span>span,.st-key-nav_ruta .stButton button>div>span>span,.st-key-app_mando .stButton button>div>span>span{margin:0!important}
.st-key-nav_barra .stButton button [data-testid="stIconMaterial"]{font-size:18px!important;margin:0!important;color:var(--c,var(--vista))!important;
  filter:brightness(var(--brillo,1))}
.st-key-nav_barra .stButton button[kind="primary"] [data-testid="stIconMaterial"]{color:#fff!important;filter:none}
.st-key-nav_ruta .stButton button [data-testid="stIconMaterial"]{font-size:16px!important;margin:0!important;color:var(--vista-txt,var(--vista))!important}
.st-key-nav_secciones_movil .stButton button [data-testid="stIconMaterial"]{font-size:18px!important;margin:0!important}
.st-key-app_mando .stButton button [data-testid="stIconMaterial"],.st-key-app_mando [data-testid="stPopover"] button [data-testid="stIconMaterial"]{font-size:19px!important}
.st-key-nav_secm_inicio button [data-testid="stMarkdownContainer"]{display:none}
.ctx-chip .ic-m{font-size:15px;vertical-align:-3px;color:var(--vista-txt,var(--vista))!important}

/* ── Ampliar una gráfica ─────────────────────────────────────────────── */
.rd-ampliar{display:none;position:absolute;top:12px;right:12px;width:32px;height:32px;place-items:center;border-radius:9px;cursor:pointer;z-index:3;
  color:var(--muted);background:color-mix(in srgb,var(--panel) 80%,transparent);border:1px solid var(--line);transition:color .15s ease,border-color .15s ease,background .15s ease}
.con-ampliar .rd-ampliar{display:grid}
.rd-ampliar .ic-m{font-size:17px;vertical-align:0;color:inherit!important}
.rd-ampliar:hover,.rd-ampliar:focus-visible{color:#fff;background:var(--vista,#4f46e5);border-color:var(--vista,#4f46e5);outline:0}
.rd-card:has(>.rd-ampliar)>.rd-h,.rd-card:has(>.rd-ampliar)>.rd-sub{padding-right:40px}
.ini-graf,.ini-pulso,.rd-anillo-wrap{position:relative}
/* Plotly: su único botón (ui/components/charts.CONFIG_PLOTLY), vestido igual. */
/* Streamlit la dibuja del ancho de la columna: con relleno a los lados se le cortaba la última barra. */
.stPlotlyChart{padding-left:0!important;padding-right:0!important}
[data-testid="stFullScreenFrame"]:has(.stPlotlyChart){background:var(--panel)}
.stPlotlyChart .modebar-container{display:block!important}
.stPlotlyChart .modebar{right:10px!important;opacity:1!important;background:transparent!important}
.stPlotlyChart .modebar-group{padding:0!important;background:transparent!important}
.stPlotlyChart .modebar-btn{display:grid!important;place-items:center;width:32px;height:32px;padding:0!important;border-radius:9px;border:1px solid var(--line);background:var(--panel)!important}
.stPlotlyChart .modebar-btn svg{height:14px!important;width:14px!important;top:0!important}
.stPlotlyChart .modebar-btn path{fill:var(--muted)!important}
.stPlotlyChart .modebar-btn:hover{background:var(--vista,#4f46e5)!important;border-color:var(--vista,#4f46e5)}
.stPlotlyChart .modebar-btn:hover path{fill:#fff!important}
.stPlotlyChart .modebar-btn::before,.stPlotlyChart .modebar-btn::after{display:none!important}
.ini-graf .rd-ampliar{top:-6px;right:-6px}.ini-pulso .rd-ampliar,.rd-anillo-wrap .rd-ampliar{top:-8px;right:-4px;color:#c7d2fe;background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.16)}
.amp{position:fixed;inset:0;z-index:1000100;display:grid;place-items:center;padding:2.2vh 2vw;background:rgba(4,7,18,.72);backdrop-filter:blur(7px);animation:amp-entra .18s ease both}
.amp-caja{width:min(1500px,96vw);height:94vh;display:flex;flex-direction:column;border-radius:20px;overflow:hidden;color:var(--text);
  background:linear-gradient(color-mix(in srgb,var(--vista,#4f46e5) 5%,transparent) 1px,transparent 1px) 0 0/100% 32px,
    linear-gradient(90deg,color-mix(in srgb,var(--vista,#4f46e5) 5%,transparent) 1px,transparent 1px) 0 0/32px 100%,var(--panel);
  border:1px solid color-mix(in srgb,var(--vista,#4f46e5) 45%,var(--line));box-shadow:0 40px 120px rgba(0,0,0,.5),0 0 60px color-mix(in srgb,var(--vista,#4f46e5) 22%,transparent)}
.amp-cab{display:flex;align-items:center;gap:8px;padding:14px 16px 12px 24px;border-bottom:1px solid var(--line);background:var(--panel)}
.amp-tx{flex:1;min-width:0}.amp-tit{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:20px;font-weight:800;line-height:1.3;color:var(--text)!important}
.amp-sub{display:block;font-size:13.5px;color:var(--muted)!important}
.amp-n{font-family:var(--font-mono);font-size:12.5px;font-weight:700;color:var(--muted)!important;margin-right:6px;white-space:nowrap}
.amp button{width:40px;height:40px;display:grid;place-items:center;border-radius:11px;border:1px solid var(--line);background:var(--panel-2);color:var(--text);cursor:pointer}
.amp button[hidden]{display:none}.amp button:hover,.amp button:focus-visible{background:var(--vista,#4f46e5);border-color:var(--vista,#4f46e5);color:#fff;outline:0}
.amp button .ic-m{font-size:22px;vertical-align:0;color:inherit!important}
.amp-cuerpo{flex:1;min-height:0;overflow:auto;padding:22px 30px;display:flex;flex-direction:column;animation:none!important}
.amp-cuerpo.oscura{margin:0!important;border-radius:0!important;box-shadow:none!important;grid-template-columns:1fr!important}
.amp-cuerpo>*{margin:auto 0!important;width:100%;max-width:none!important;flex:none!important;background:none!important;border:0!important;box-shadow:none!important;
  padding:0!important;display:flex;flex-direction:column;align-items:stretch;gap:18px;animation:none!important}
.amp-cuerpo>*::before,.amp-cuerpo>*::after{display:none!important}
.amp-cuerpo>.ini-graf>div{padding:0!important}
.amp .rd-desliza{overflow:visible;direction:ltr;mask-image:none!important}.amp .rd-desliza>.rd-svg{min-width:0!important}
.amp .rd-svg,.amp .rd-pulso-svg{max-height:calc(94vh - 260px)!important;width:100%!important;height:auto}
.amp .rd-med-svg,.amp .rd-anillo-wrap .rd-med-svg{width:min(760px,100%)!important;max-width:100%!important;max-height:calc(94vh - 230px);flex:none!important;align-self:center;margin:0 auto}
.amp .rd-medidores .rd-med-svg{width:min(380px,100%)!important}.amp .rd-medidores{grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:34px}
.amp .rd-dona svg{width:min(460px,52vh);height:min(460px,52vh)}.amp .rd-dona{gap:60px;flex:none}.amp .rd-leyenda{flex:0 1 480px;gap:18px}
.amp .rd-ley,.amp .rd-hfila{font-size:18px}.amp .rd-hbarras{row-gap:20px}.amp .rd-pista{height:var(--amp-barra,30px);border-radius:12px}.amp .rd-pista>i,.amp .rd-pista>span{border-radius:12px}.amp .rd-marca{height:calc(var(--amp-barra,30px) + 12px);top:-6px}
.amp .rd-svg *,.amp .rd-hbarras *,.amp .rd-dona *{animation-delay:0s!important;animation-duration:.45s!important}
.amp-dicho{font-size:17px!important;line-height:1.6!important;max-width:900px;margin:14px auto 0!important;text-align:center}
.amp .rd-var,.amp .rd-ley em{font-size:16px}.amp .rd-dice li{font-size:16px!important}.amp .rd-ley-meses,.amp .rd-leg{font-size:14px}
.amp .ini-par{grid-template-columns:minmax(0,1fr)}.amp .rd-cierre .rd-med-svg{flex:none!important}
.amp-pie{padding:8px 24px 10px;font-family:var(--font-mono);font-size:11.5px;color:var(--muted)!important;border-top:1px solid var(--line);background:var(--panel)}
@keyframes amp-entra{from{opacity:0}}
@media (max-width:640px){.amp{padding:0}.amp-caja{width:100vw;height:100dvh;border-radius:0;border:0}.amp-cab{padding:10px 10px 10px 14px;gap:6px}.amp-tit{font-size:16px}
  .amp-pie{display:none}.amp-cuerpo{padding:16px 14px}.amp .rd-desliza{overflow-x:auto}.amp .rd-desliza>.rd-svg{min-width:860px!important;max-height:none!important}
  .amp .rd-ley,.amp .rd-hfila{font-size:14.5px}.amp-dicho{font-size:15px!important}.amp .rd-dona{gap:24px}.amp .rd-dona svg{width:min(300px,78vw)!important;height:auto!important}
  .st-key-top_guia button [data-testid="stMarkdownContainer"]{display:none}}
.st-key-amp_oyente,.st-key-sen_oyente{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important}
/* Las gráficas de Plotly traen su propio botón de pantalla completa: escondido hasta pasar el cursor, nadie lo encontraba */

/* ── La guía señala sobre la pantalla ────────────────────────────────── */
.sen{position:fixed;inset:0;z-index:1000200}
.sen-luz{position:fixed;border-radius:16px;pointer-events:none;box-shadow:0 0 0 9999px rgba(4,7,18,.74),0 0 0 2px #22d3ee,0 0 34px rgba(34,211,238,.55);
  transition:top .28s cubic-bezier(.2,.8,.2,1),left .28s cubic-bezier(.2,.8,.2,1),width .28s cubic-bezier(.2,.8,.2,1),height .28s cubic-bezier(.2,.8,.2,1)}
.sen-caja{position:fixed;width:min(370px,calc(100vw - 24px));padding:16px 18px;border-radius:18px;color:#eef1f7;
  background:radial-gradient(380px 200px at 100% 0,rgba(79,70,229,.55),transparent 70%),linear-gradient(160deg,#0d1430,#080c1a);
  border:1px solid rgba(34,211,238,.45);box-shadow:0 26px 70px rgba(0,0,0,.55)}
.sen-cab{display:flex;align-items:center;justify-content:space-between;margin-bottom:4px}
.sen-n{font-family:var(--font-mono);font-size:12px;font-weight:700;color:#7ee7f7!important;letter-spacing:.06em}
.sen-t{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:18px;font-weight:800;color:#fff!important;line-height:1.3;margin-bottom:5px}
.sen-x{font-size:14.5px;line-height:1.55;color:#cdd6ee!important;margin:0 0 12px}
.sen-b{height:3px;border-radius:3px;background:rgba(255,255,255,.12);margin-bottom:13px}.sen-b i{display:block;height:100%;border-radius:3px;background:linear-gradient(90deg,#4f46e5,#22d3ee);transition:width .25s ease}
.sen-bot{display:flex;gap:8px;justify-content:flex-end}
.sen button{cursor:pointer;border-radius:11px;font:700 14px/1 var(--font-body,Inter,system-ui,sans-serif);padding:12px 16px;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.07);color:#fff}
.sen button[hidden]{display:none}.sen .sen-sig{background:linear-gradient(115deg,#4338ca,#6366f1);border-color:transparent}
.sen button:hover{filter:brightness(1.18)}.sen button:focus-visible{outline:2px solid #22d3ee;outline-offset:2px}
.sen .sen-cerrar{padding:5px;display:grid;place-items:center;border-color:transparent;background:transparent}.sen .sen-cerrar .ic-m{vertical-align:0;color:#aeb7c8!important}
@media (prefers-reduced-motion:reduce){section[data-testid="stSidebar"] .stButton button *{transition:none!important}.sen-luz,.sen-b i{transition:none!important}.amp{animation:none!important}}
</style>"""
