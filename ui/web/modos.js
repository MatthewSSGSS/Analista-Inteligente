// Elegir el tipo de análisis. Datos desde ui/mode_choice.py:
// { nombre, imagenes: {completo, territorial, logistica} }.
// Cada tarjeta es un botón: el clic avisa a Python "completo",
// "territorial" o "logistica".

const _MODOS = [
  {
    clave: "completo", icono: "dashboard", acento: "var(--purple)",
    figura: `<svg viewBox="0 0 120 60" class="fig-barras">${[22, 34, 28, 42, 38, 52].map((h, i) =>
      `<rect x="${8 + i * 18}" y="${58 - h}" width="11" height="${h}" rx="2" style="--i:${i}"/>`).join("")}
      <polyline points="13,40 31,30 49,34 67,22 85,26 103,10" class="linea"/></svg>`,
  },
  {
    clave: "territorial", icono: "map", acento: "var(--teal)",
    figura: `<svg viewBox="0 0 120 60" class="fig-mapa">${[[24, 18], [46, 34], [70, 20], [92, 40], [58, 48], [36, 44], [84, 14]].map(([x, y], i) =>
      `<circle cx="${x}" cy="${y}" r="3" style="--i:${i}"/><circle cx="${x}" cy="${y}" r="3" class="onda" style="--i:${i}"/>`).join("")}</svg>`,
  },
  {
    clave: "logistica", icono: "local_shipping", acento: "var(--amber)",
    figura: `<svg viewBox="0 0 120 60" class="fig-ruta"><path d="M8 48 C 30 48, 30 14, 58 18 S 92 46, 112 12" class="camino"/>
      <path d="M8 48 C 30 48, 30 14, 58 18 S 92 46, 112 12" class="avance"/>
      <circle cx="8" cy="48" r="3.5"/><circle cx="112" cy="12" r="3.5"/></svg>`,
  },
];

export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const d = data || {};
  const img = d.imagenes || {}, r = d.rotulos || {};

  const tarjetas = _MODOS.map((figura, i) => {
    const m = { ...figura, ...(d.modos || {})[figura.clave] };
    return `
    <button class="ai-modo" data-accion="${m.clave}" data-revelar="${120 + i * 110}" style="--acento:${m.acento}">
      <div class="ai-modo-portada" style="background-image:url('${img[m.clave] || ""}')">
        <div class="ai-modo-figura">${m.figura}</div>
      </div>
      <div class="ai-modo-cuerpo">
        <span class="ai-modo-ico" aria-hidden="true" translate="no">${m.icono}</span>
        <h3>${texto(m.titulo)}</h3>
        <p>${texto(m.texto)}</p>
        <ul>${(m.puntos || []).map((p) => `<li>${texto(p)}</li>`).join("")}</ul>
        <span class="ai-modo-ir">${texto(r.entrar)}<span class="flecha">→</span></span>
      </div>
    </button>`;
  }).join("");

  const raiz = montar(parentElement, "ai-modos", `
    <header class="ai-modos-cabeza">
      <div class="ai-marca-chica" data-revelar="0"><span class="ai-logo">${d.logo || ""}</span>${texto(d.nombre)}</div>
      <h1 data-revelar="60">${texto(r.pregunta)}</h1>
      <p data-revelar="100">${texto(r.instruccion)}</p>
    </header>
    <div class="ai-modos-grid">${tarjetas}</div>
  `);

  acciones(raiz, setTriggerValue, d.botones || {});
  const limpiar = [revelar(raiz), ...[...raiz.querySelectorAll(".ai-modo")].map((t) => foco(t))];
  return () => limpiar.forEach((f) => { try { f(); } catch (e) { /* ya desmontado */ } });
}
