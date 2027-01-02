// «Enséñame dónde está cada cosa» (ui/components/guia.py): oscurece la página, ilumina una parte y dice para qué sirve.
// Datos: { pasos: [{ sel, titulo, texto }], rotulos }. Lo que no esté en la pantalla se salta.

export default function (component) {
  const { data, setTriggerValue } = component;
  const r = (data || {}).rotulos || {};
  const buscar = (p) => p.sel.split("|").map((s) => [...document.querySelectorAll(s)].find((n) => {
    const c = n.getBoundingClientRect();
    return c.width > 8 && c.height > 8 && c.right > 0 && c.left < innerWidth && getComputedStyle(n).visibility !== "hidden";
  })).find(Boolean);
  let capa = null, pasos = [], i = 0, raf = 0, muerto = false;

  function colocar() {
    if (!capa) return;
    const n = buscar(pasos[i]);
    if (!n) return;
    const c = n.getBoundingClientRect(), luz = capa.querySelector(".sen-luz"), caja = capa.querySelector(".sen-caja");
    const top = Math.max(6, c.top - 7), izq = Math.max(6, c.left - 7);
    const alto = Math.min(innerHeight - 6, c.bottom + 7) - top, ancho = Math.min(innerWidth - 6, c.right + 7) - izq;
    luz.style.cssText = `top:${top}px;left:${izq}px;width:${ancho}px;height:${alto}px`;
    const b = caja.getBoundingClientRect(), m = 16;
    let x, y;
    if (innerWidth < 700) { x = (innerWidth - b.width) / 2; y = top + alto / 2 > innerHeight / 2 ? 14 : innerHeight - b.height - 14; }
    else if (izq + ancho + m + b.width < innerWidth && ancho < innerWidth * 0.45) { x = izq + ancho + m; y = top; }
    else if (top + alto + m + b.height < innerHeight) { x = izq; y = top + alto + m; }
    else if (top - m - b.height > 0) { x = izq; y = top - m - b.height; }
    else if (izq - m - b.width > 0) { x = izq - m - b.width; y = top; }
    else { x = innerWidth - b.width - 24; y = innerHeight - b.height - 24; }
    caja.style.left = `${Math.max(12, Math.min(x, innerWidth - b.width - 12))}px`;
    caja.style.top = `${Math.max(12, Math.min(y, innerHeight - b.height - 12))}px`;
  }
  function seguir() { colocar(); raf = requestAnimationFrame(seguir); }

  function mostrar(k) {
    i = k;
    const p = pasos[i], n = buscar(p);
    capa.querySelector(".sen-n").textContent = `${i + 1} / ${pasos.length}`;
    capa.querySelector(".sen-t").textContent = p.titulo;
    capa.querySelector(".sen-x").textContent = p.texto;
    capa.querySelector(".sen-b i").style.width = `${((i + 1) / pasos.length) * 100}%`;
    capa.querySelector(".sen-ant").hidden = i === 0;
    capa.querySelector(".sen-sig").textContent = i + 1 === pasos.length ? r.listo : r.siguiente;
    if (n) n.scrollIntoView({ block: n.getBoundingClientRect().height > innerHeight * 0.7 ? "start" : "center", behavior: "instant" });
    colocar();
    capa.querySelector(".sen-sig").focus({ preventScroll: true });
  }
  function terminar() {
    quitar();
    setTriggerValue("accion", { fin: Date.now() });
  }
  function quitar() {
    cancelAnimationFrame(raf);
    document.removeEventListener("keydown", tecla, true);
    if (capa) capa.remove();
    capa = null;
  }
  function tecla(ev) {
    if (ev.key === "Escape") terminar();
    else if (ev.key === "ArrowRight") i + 1 < pasos.length ? mostrar(i + 1) : terminar();
    else if (ev.key === "ArrowLeft" && i) mostrar(i - 1);
    else return;
    ev.preventDefault(); ev.stopPropagation();
  }
  function empezar(intento) {
    if (muerto) return;
    pasos = ((data || {}).pasos || []).filter(buscar);
    // La pantalla todavía se está dibujando: se espera a que estén sus partes.
    if (pasos.length < ((data || {}).pasos || []).length && intento < 12) return setTimeout(() => empezar(intento + 1), 350);
    if (!pasos.length) return terminar();
    document.querySelectorAll(".sen").forEach((n) => n.remove());
    capa = document.createElement("div");
    capa.className = "sen";
    capa.setAttribute("role", "dialog");
    capa.setAttribute("aria-modal", "true");
    capa.innerHTML = `<div class="sen-luz"></div><div class="sen-caja" aria-live="polite"><div class="sen-cab"><span class="sen-n"></span>
      <button type="button" class="sen-cerrar" aria-label="${texto(r.cerrar)}" title="${texto(r.cerrar)}"><span class="ic-m">close</span></button></div>
      <b class="sen-t"></b><p class="sen-x"></p><div class="sen-b"><i></i></div>
      <div class="sen-bot"><button type="button" class="sen-ant">${texto(r.anterior)}</button><button type="button" class="sen-sig"></button></div></div>`;
    (document.querySelector("[data-testid=stApp]") || document.body).appendChild(capa);
    capa.addEventListener("click", (ev) => {
      if (ev.target.closest(".sen-cerrar")) terminar();
      else if (ev.target.closest(".sen-ant")) mostrar(i - 1);
      else if (ev.target.closest(".sen-sig")) i + 1 < pasos.length ? mostrar(i + 1) : terminar();
    });
    document.addEventListener("keydown", tecla, true);
    mostrar(0);
    seguir();
  }
  empezar(0);
  return () => { muerto = true; quitar(); };
}
