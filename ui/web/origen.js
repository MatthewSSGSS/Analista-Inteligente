// Oyente de «¿De dónde sale este número?» (ui/procedencia.py). No dibuja nada: cuando se toca algo marcado con
// `data-origen` (una tarjeta, una barra, un mes) avisa a Python qué cifra fue. La marca la pone el HTML de cada vista.

export default function (component) {
  const { setTriggerValue } = component;

  function avisar(el) {
    const pedido = el && el.getAttribute("data-origen");
    // `n` cambia siempre: tocar dos veces la misma cifra tiene que volver a abrirla.
    if (pedido) setTriggerValue("accion", { pedido, n: Date.now() });
  }
  const buscar = (ev) => (ev.target && ev.target.closest ? ev.target.closest("[data-origen]") : null);

  function clic(ev) {
    const el = buscar(ev);
    if (!el) return;
    const elegido = window.getSelection && String(window.getSelection());
    if (elegido && elegido.trim().length > 1) return;          // está copiando texto, no tocando
    avisar(el);
  }
  function tecla(ev) {
    if (ev.key !== "Enter" && ev.key !== " ") return;
    const el = buscar(ev);
    if (!el || ev.target !== el) return;
    ev.preventDefault();
    avisar(el);
  }
  document.addEventListener("click", clic);
  document.addEventListener("keydown", tecla);
  return () => {
    document.removeEventListener("click", clic);
    document.removeEventListener("keydown", tecla);
  };
}
