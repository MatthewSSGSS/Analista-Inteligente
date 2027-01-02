// Ampliar una gráfica (ui/components/ampliar.py). Cada tarjeta con gráfica trae un botón marcado `data-ampliar`; aquí se
// copia la tarjeta a una ventana que ocupa la pantalla, con las demás gráficas de la vista a una flecha. Es la misma
// gráfica (SVG), así que crece sin perder nitidez y conserva sus cifras al pasar el cursor.

const _CAJA = ".rd-card,.ini-graf,.ini-pulso,.rd-anillo-wrap";

export default function (component) {
  const r = (component.data || {}).rotulos || {};
  const raiz = document.documentElement;
  raiz.classList.add("con-ampliar");
  let capa = null, lista = [], actual = 0, foco = null;

  const visibles = () => [...document.querySelectorAll("[data-testid=stApp] [data-ampliar]")]
    .filter((b) => b.offsetParent !== null).map((b) => b.closest(_CAJA)).filter(Boolean);

  function titulo(caja) {
    const propio = caja.querySelector(".rd-h");
    if (propio) return [propio.textContent, (caja.querySelector(".rd-sub") || {}).textContent || ""];
    const punto = caja.closest('[class*="st-key-ini_p_"]');
    const cerca = (punto && punto.querySelector(".ini-tit")) || (caja.closest(".ini-cab,.rd-hero") || document).querySelector(".titulo,.rd-titular");
    return [cerca ? cerca.textContent : "", ""];
  }

  function pintar() {
    const caja = lista[actual];
    if (!caja) return cerrar();
    const [tit, sub] = titulo(caja), oscura = caja.closest(".ini-cab,.rd-hero");
    const copia = caja.cloneNode(true);
    copia.querySelectorAll("[data-ampliar]").forEach((n) => n.remove());
    copia.querySelectorAll(":scope > .rd-h, :scope > .rd-sub").forEach((n) => n.remove());
    const cuerpo = capa.querySelector(".amp-cuerpo");
    cuerpo.className = "amp-cuerpo" + (oscura ? " oscura " + (oscura.classList.contains("rd-hero") ? "rd-hero" : "ini-cab") : "");
    // Un punto de Inicio lleva su explicación al lado, no adentro: la gráfica grande también la trae.
    const dicho = caja.classList.contains("ini-graf") && (caja.closest('[class*="st-key-ini_p_"]') || caja).querySelector(".ini-txt");
    cuerpo.replaceChildren(copia);
    if (dicho) { const p = dicho.cloneNode(true); p.classList.add("amp-dicho"); copia.appendChild(p); }
    // Pocas barras: gruesas, para que llenen la pantalla en vez de quedar en una franja en la mitad.
    const filas = copia.querySelectorAll(".rd-hfila").length;
    if (filas) copia.style.setProperty("--amp-barra", `${Math.round(Math.max(22, Math.min(76, (cuerpo.clientHeight * 0.66) / filas - 22)))}px`);
    cuerpo.scrollTop = 0;
    capa.querySelector(".amp-tit").textContent = tit;
    capa.querySelector(".amp-sub").textContent = sub;
    capa.querySelector(".amp-n").textContent = `${actual + 1} / ${lista.length}`;
    capa.style.setProperty("--vista", getComputedStyle(caja).getPropertyValue("--vista"));
    capa.style.setProperty("--vista-txt", getComputedStyle(caja).getPropertyValue("--vista-txt"));
    capa.querySelectorAll(".amp-nav").forEach((b) => { b.hidden = lista.length < 2; });
  }
  function mover(paso) { actual = (actual + paso + lista.length) % lista.length; pintar(); }

  function abrir(caja) {
    lista = visibles();
    actual = Math.max(0, lista.indexOf(caja));
    foco = document.activeElement;
    capa = document.createElement("div");
    capa.className = "amp";
    capa.setAttribute("role", "dialog");
    capa.setAttribute("aria-modal", "true");
    capa.innerHTML = `<div class="amp-caja"><div class="amp-cab"><div class="amp-tx"><b class="amp-tit"></b><span class="amp-sub"></span></div>
      <span class="amp-n"></span>
      <button type="button" class="amp-nav" data-p="-1" aria-label="${texto(r.anterior)}" title="${texto(r.anterior)}"><span class="ic-m">chevron_left</span></button>
      <button type="button" class="amp-nav" data-p="1" aria-label="${texto(r.siguiente)}" title="${texto(r.siguiente)}"><span class="ic-m">chevron_right</span></button>
      <button type="button" class="amp-x" aria-label="${texto(r.cerrar)}" title="${texto(r.cerrar)}"><span class="ic-m">close</span></button></div>
      <div class="amp-cuerpo"></div><div class="amp-pie">${texto(r.pista)}</div></div>`;
    (document.querySelector("[data-testid=stApp]") || document.body).appendChild(capa);
    capa.setAttribute("aria-label", titulo(caja)[0]);
    capa.addEventListener("click", (ev) => {
      const nav = ev.target.closest(".amp-nav");
      if (nav) return mover(Number(nav.dataset.p));
      // Tocar una cifra abre su cuenta (ui/procedencia.py): la ventana grande se quita para que se vea.
      if (ev.target === capa || ev.target.closest(".amp-x") || ev.target.closest("[data-origen]")) setTimeout(cerrar, 0);
    });
    pintar();
    capa.querySelector(".amp-x").focus();
  }
  function cerrar() {
    if (!capa) return;
    capa.remove(); capa = null;
    if (foco && foco.focus) foco.focus({ preventScroll: true });
  }

  const boton = (ev) => (ev.target && ev.target.closest ? ev.target.closest("[data-ampliar]") : null);
  function clic(ev) {
    const b = boton(ev);
    if (!b || (capa && capa.contains(b))) return;
    ev.preventDefault(); ev.stopPropagation();
    abrir(b.closest(_CAJA));
  }
  function tecla(ev) {
    if (capa) {
      if (ev.key === "Escape") { ev.stopPropagation(); cerrar(); }
      else if (ev.key === "ArrowRight") mover(1);
      else if (ev.key === "ArrowLeft") mover(-1);
      else if (ev.key === "Tab") {                       // el foco no se va a lo de atrás
        const b = [...capa.querySelectorAll("button:not([hidden])")];
        const i = b.indexOf(document.activeElement);
        ev.preventDefault(); b[(i + (ev.shiftKey ? -1 : 1) + b.length) % b.length].focus();
      }
      return;
    }
    if ((ev.key === "Enter" || ev.key === " ") && boton(ev)) { ev.preventDefault(); abrir(boton(ev).closest(_CAJA)); }
  }
  // En captura: el botón va dentro de cosas que también responden al toque.
  document.addEventListener("click", clic, true);
  document.addEventListener("keydown", tecla, true);
  return () => {
    document.removeEventListener("click", clic, true);
    document.removeEventListener("keydown", tecla, true);
    raiz.classList.remove("con-ampliar");
    cerrar();
  };
}
