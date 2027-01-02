// El buscador de arriba (ui/components/buscador.py). Datos:
// { opciones: [{texto, donde, icono, claves, color, boton, popular}], rotulos }.
// Encuentra por lo que la persona quiere («año pasado», «quien va mal»), sin importar tildes, plurales ni una letra
// equivocada. Lo que no es una pantalla se ofrece como filtro de los datos o como pregunta al Asistente.

const _VACIAS = new Set(("de la el los las un una unos unas del al en y o a mi mis me se lo le su sus es son esta este estan "
  + "quiero ver necesito mostrar muestrame buscar encontrar ir como que por para con hay "
  + "the of an to in on i want see show me my is are for and or do does how what with it find go").split(" "));

function _norm(s) {
  return String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ").trim();
}
const _raiz = (p) => (p.length > 4 ? p.replace(/(es|s)$/, "") : p);

// ¿Se escribe casi igual? Una letra de más, de menos, cambiada o dos volteadas (dos letras si la palabra es larga).
function _parecida(a, b) {
  const tope = a.length >= 9 ? 2 : (a.length >= 5 ? 1 : 0);
  if (a.length === 4 && b.length === 4 && a[0] === b[0]) return [...a].sort().join("") === [...b].sort().join("");   // «mpaa»
  if (!tope || a[0] !== b[0] || Math.abs(a.length - b.length) > tope) return false;
  let ante = [], fila = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const nueva = [i];
    for (let j = 1; j <= b.length; j++) {
      nueva[j] = Math.min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) nueva[j] = Math.min(nueva[j], ante[j - 2] + 1);
    }
    ante = fila; fila = nueva;
  }
  return fila[b.length] <= tope;
}

const _ANIO = "20xx";

function _acierto(q, palabras) {
  if (q === _ANIO) return palabras.includes("ano") || palabras.includes("year") ? 1 : 0;
  let mejor = 0;
  for (const p of palabras) {
    if (p === q) return 1;
    if (_raiz(p) === _raiz(q)) mejor = Math.max(mejor, 0.95);
    else if (q.length >= 2 && p.startsWith(q)) mejor = Math.max(mejor, 0.8);
    else if (_parecida(q, p)) mejor = Math.max(mejor, 0.55);
  }
  return mejor;
}

function buscar(opciones, consulta, limite = 6) {
  // «2025» es una forma de pedir la comparación entre años.
  const todas = _norm(consulta).split(" ").filter(Boolean).map((p) => (/^20\d\d$/.test(p) ? _ANIO : p));
  if (!todas.length) return [];
  const utiles = todas.filter((p) => !_VACIAS.has(p));
  const palabras = utiles.length ? utiles : todas;
  const frase = palabras.join(" ");
  const lista = opciones.map((o, orden) => {
    const campos = [[_norm(o.texto).split(" "), 5], [_norm(`${o.donde} ${o.vista}`).split(" "), 3.5], [_norm(o.claves).split(" "), 3]];
    let puntos = 0, halladas = 0;
    for (const q of palabras) {
      const mejor = Math.max(...campos.map(([ps, peso]) => _acierto(q, ps) * peso));
      if (mejor > 0) { halladas += 1; puntos += mejor; }
    }
    if (campos.some(([ps]) => ` ${ps.join(" ")} `.includes(` ${frase} `))) puntos += 3;
    // Las palabras de relleno solo desempatan («por qué bajó» frente a «qué producto»).
    puntos += todas.filter((q) => _VACIAS.has(q) && campos[0][0].includes(q)).length * 0.3;
    return { o, orden, puntos, parte: halladas / palabras.length };
  }).filter((x) => x.parte > 0.5 || (x.parte === 1));
  const completas = lista.filter((x) => x.parte === 1);
  return (completas.length ? completas : lista)
    .sort((a, b) => b.parte - a.parte || b.puntos - a.puntos || a.orden - b.orden).slice(0, limite).map((x) => x.o);
}

// «2024 vs 2023» → { par: [2024, 2023] }: el más reciente contra el otro. Un solo año se compara con el anterior.
// `falta`: nombró un año que el archivo no trae.
function aniosPedidos(consulta, disponibles) {
  const nombrados = [...new Set((String(consulta).match(/(?<!\d)20\d\d(?!\d)/g) || []).map(Number))];
  if (!nombrados.length || (disponibles || []).length < 2) return {};
  if (nombrados.some((a) => !disponibles.includes(a))) return { falta: true };
  const par = nombrados.length > 1 ? nombrados.sort((a, b) => b - a).slice(0, 2)
    : [nombrados[0], nombrados[0] - 1].filter((a) => disponibles.includes(a));
  return par.length === 2 ? { par } : {};
}

export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const d = data || {}, r = d.rotulos || {};
  acento(d.acento);
  // Streamlit vuelve a llamar esta función en cada ejecución: si alguien está escribiendo, no se le borra.
  const previo = parentElement.querySelector(".bus input");
  const escrito = previo ? previo.value : "", conFoco = previo && previo.getRootNode().activeElement === previo;
  const raiz = montar(parentElement, "bus", `
    <div class="bus-caja">
      <span class="bus-lupa" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor"
        stroke-width="2.4" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg></span>
      <input type="text" role="combobox" aria-expanded="false" aria-controls="bus-lista" aria-autocomplete="list" autocomplete="off"
        spellcheck="false" enterkeyhint="go" aria-label="${texto(r.etiqueta)}" placeholder="${texto(window.innerWidth < 640 ? r.pista_corta : r.pista)}">
      <kbd>Ctrl K</kbd>
    </div>
    <div class="bus-panel" hidden><div class="bus-tit"></div><div id="bus-lista" role="listbox"></div></div>`);
  const campo = raiz.querySelector("input"), panel = raiz.querySelector(".bus-panel");
  const lista = raiz.querySelector("#bus-lista"), titulo = raiz.querySelector(".bus-tit");
  let filas = [], marcada = 0;

  function calcular() {
    const consulta = campo.value.trim();
    if (!consulta) {
      titulo.textContent = r.populares;
      return (d.opciones || []).filter((o) => o.popular).sort((a, b) => a.popular - b.popular);
    }
    let halladas = buscar(d.opciones || [], consulta);
    const { par, falta } = aniosPedidos(consulta, d.anios);
    const deAnios = (d.opciones || []).find((o) => o.vista === d.vista_anios);
    if (deAnios && (par || falta)) {
      const propia = par
        ? { ...deAnios, tipo: "anios", valor: par.join(" "), pantalla: true, texto: r.anios.replace("[a]", par[0]).replace("[b]", par[1]) }
        : { ...deAnios, donde: r.sin_anio.replace("[x]", d.anios.join(", ")) };
      halladas = [propia, ...halladas.filter((o) => o.vista !== d.vista_anios)].slice(0, 6);
    }
    titulo.textContent = halladas.length ? r.resultados : r.nada;
    const citada = consulta.length > 42 ? consulta.slice(0, 41) + "…" : consulta;
    const filtrar = { tipo: "filtrar", icono: "tune", texto: r.filtrar.replace("[x]", citada), donde: r.filtrar_sub };
    const preguntar = { tipo: "preguntar", icono: "smart_toy", texto: r.preguntar.replace("[x]", citada), donde: r.preguntar_sub };
    const esPregunta = /[?¿]/.test(consulta) || consulta.split(/\s+/).length > 3;
    return consulta.length < 2 ? halladas : [...halladas, ...(esPregunta ? [preguntar, filtrar] : [filtrar, preguntar])];
  }

  function pintar() {
    filas = calcular();
    marcada = 0;
    lista.innerHTML = filas.map((o, i) => `
      <div class="bus-op${o.tipo && !o.pantalla ? " extra" : ""}" role="option" id="bus-op-${i}" data-i="${i}" aria-selected="${i === 0}"
        ${/^#[0-9a-fA-F]{6}$/.test(o.color || "") ? `style="--c:${o.color}"` : ""}>
        <span class="ic ic-m" translate="no">${texto(o.icono)}</span><span class="tx"><b>${texto(o.texto)}</b><small>${texto(o.donde)}</small></span>
        <span class="ir" aria-hidden="true">↵</span></div>`).join("");
    marcar(0);
  }
  function marcar(i) {
    if (!filas.length) return;
    marcada = (i + filas.length) % filas.length;
    lista.querySelectorAll(".bus-op").forEach((n, k) => n.setAttribute("aria-selected", k === marcada));
    campo.setAttribute("aria-activedescendant", `bus-op-${marcada}`);
    const n = lista.children[marcada];
    if (n) panel.scrollTop = Math.max(Math.min(panel.scrollTop, n.offsetTop - 30), n.offsetTop + n.offsetHeight - panel.clientHeight + 8);
  }
  function abrir() { if (panel.hidden) { panel.hidden = false; campo.setAttribute("aria-expanded", "true"); pintar(); } }
  function cerrar() { panel.hidden = true; campo.setAttribute("aria-expanded", "false"); }
  function elegir(i) {
    const o = filas[i];
    if (!o) return;
    const consulta = campo.value.trim();
    campo.value = "";
    cerrar(); campo.blur();
    if (o.tipo) { setTriggerValue("accion", { tipo: o.tipo, texto: o.valor || consulta }); return; }
    const nativo = document.querySelector(`.st-key-${o.boton} button`);
    if (nativo) nativo.click(); else setTriggerValue("accion", { tipo: "ir", texto: o.vista });
  }

  campo.addEventListener("focus", abrir);
  campo.addEventListener("click", abrir);
  campo.addEventListener("blur", () => setTimeout(cerrar, 120));
  campo.addEventListener("input", () => { abrir(); pintar(); });
  campo.addEventListener("keydown", (ev) => {
    ev.stopPropagation();           // las letras no son atajos de Streamlit («r» volvía a ejecutar la app)
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); abrir(); marcar(marcada + (ev.key === "ArrowDown" ? 1 : -1)); }
    else if (ev.key === "Enter" && !ev.isComposing) { ev.preventDefault(); if (!panel.hidden) elegir(marcada); }
    else if (ev.key === "Escape") { campo.value = ""; cerrar(); campo.blur(); }
  });
  lista.addEventListener("mousedown", (ev) => ev.preventDefault());   // que el clic no cierre la lista antes de elegir
  lista.addEventListener("click", (ev) => { const n = ev.target.closest(".bus-op"); if (n) elegir(Number(n.dataset.i)); });
  lista.addEventListener("mousemove", (ev) => {
    const n = ev.target.closest(".bus-op");
    if (n && Number(n.dataset.i) !== marcada) marcar(Number(n.dataset.i));
  });
  const atajo = (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && !ev.shiftKey && !ev.altKey && String(ev.key).toLowerCase() === "k") {
      ev.preventDefault(); campo.focus(); campo.scrollIntoView({ block: "center" });
    }
  };
  document.addEventListener("keydown", atajo);
  if (escrito) campo.value = escrito;
  if (conFoco) campo.focus();
  return () => document.removeEventListener("keydown", atajo);
}
