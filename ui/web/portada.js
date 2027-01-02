// Portada (antes de elegir el modo). Datos desde ui/landing.py:
// { nombre, imagenes: {circuito, datos1, barras, mapa} } (data: URIs propias).

function _demoBarras() {
  const valores = [63, 58, 66, 71, 69, 75, 73, 70, 64, 68, 60, 70];
  return valores.map((v, i) => {
    const clase = i === valores.length - 1 ? "actual" : (i === valores.length - 2 ? "previo" : "");
    return `<span class="${clase}" style="--alto:${v}%;--i:${i}"></span>`;
  }).join("");
}

function _animarDemo(demo, r) {
  if (!demo) return () => {};
  let cancelado = false;
  const parar = escribir(demo.querySelector(".ai-demo-titular"),
    r.titular, () => {
      if (cancelado) return;
      demo.classList.add("fase-cifras");
      contar(demo.querySelector("[data-n=mes]"), 1.24, { decimales: 2, sufijo: r.miles_millones });
      contar(demo.querySelector("[data-n=anual]"), 0.6, { decimales: 1, sufijo: "%", signo: true });
      contar(demo.querySelector("[data-n=acum]"), -4.0, { decimales: 1, sufijo: "%" });
      setTimeout(() => { if (!cancelado) demo.classList.add("fase-barras"); }, 350);
      setTimeout(() => { if (!cancelado) demo.classList.add("fase-accion"); }, 1300);
    });
  return () => { cancelado = true; parar(); };
}

function _rotar(el, palabras) {
  if (!el || !MOVIMIENTO) return () => {};
  let i = 0;
  const id = setInterval(() => {
    el.classList.add("sale");
    setTimeout(() => {
      i = (i + 1) % palabras.length;
      el.textContent = palabras[i];
      el.classList.remove("sale");
    }, 280);
  }, 2400);
  return () => clearInterval(id);
}

export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  const d = data || {};
  const r = d.rotulos || {}, palabras = d.palabras || [];
  const img = d.imagenes || {};
  const nombre = texto(d.nombre);

  const tarjetas = (d.capacidades || []).map(([n, t, p, foto], i) => `
    <article class="ai-cap" data-revelar="${i * 90}">
      <div class="ai-cap-foto" style="background-image:url('${img[foto] || ""}')"></div>
      <div class="ai-cap-cuerpo">
        <span class="ai-cap-n">${n}</span>
        <h3>${texto(t)}</h3>
        <p>${texto(p)}</p>
      </div>
    </article>`).join("");

  const pasos = (d.pasos || []).map(([t, p], i) => `
    <li data-revelar="${i * 120}">
      <span class="ai-paso-n">${i + 1}</span>
      <b>${texto(t)}</b>
      <p>${texto(p)}</p>
    </li>`).join("");

  const raiz = montar(parentElement, "ai-portada", `
    <section class="ai-escenario">
      ${selectorIdioma(d.idioma)}
      <canvas class="ai-red"></canvas>
      <div class="ai-halo"></div>
      <div class="ai-escenario-grid">
        <div class="ai-copy">
          <div class="ai-marca" data-revelar="0"><span class="ai-logo">${d.logo || ""}</span>${nombre}</div>
          <h1 data-revelar="80">${texto(r.inicio)} <span class="ai-rota">${texto(palabras[0])}</span><br>${texto(r.decide)}</h1>
          <p class="ai-sub" data-revelar="160">${texto(r.subtitulo)}</p>
          <div class="ai-cta-fila" data-revelar="240">
            <button class="ai-cta" data-accion="comenzar">${texto(r.cta)}<span class="flecha">→</span></button>
            <button class="ai-cta ai-cta-probar" data-accion="ejemplo">▶ ${texto(r.probar)}</button>
            <span class="ai-nota">${texto(r.nota)}</span>
          </div>
          <ul class="ai-chips" data-revelar="320">
            <li>${texto(r.ventas)}</li><li>${texto(r.personas)}</li><li>${texto(r.inventario)}</li><li>${texto(r.metas)}</li><li>${texto(r.territorio)}</li><li>${texto(r.logistica)}</li>
          </ul>
        </div>
        <div class="ai-demo" data-revelar="200" aria-hidden="true">
          <div class="ai-demo-top"><span class="ai-vivo"></span>${texto(r.ejemplo)}</div>
          <div class="ai-demo-titular"></div>
          <div class="ai-demo-kpis">
            <div><small>${texto(r.julio)}</small><b data-n="mes">0</b><em class="sube">${texto(r.junio)}</em></div>
            <div><small>${texto(r.julio_anterior)}</small><b data-n="anual">0</b><em>${texto(r.igual)}</em></div>
            <div><small>${texto(r.acumulado)}</small><b data-n="acum">0</b><em class="baja">${texto(r.debajo)}</em></div>
          </div>
          <div class="ai-demo-barras">${_demoBarras()}</div>
          <div class="ai-demo-meses"><span>${texto(r.ago)}</span><span>${texto(r.jul)}</span></div>
          <div class="ai-demo-accion">
            <span class="ai-demo-ico">🎯</span>
            <div><b>${texto(r.hacer)}</b><p>${texto(r.recuperar)}</p></div>
            <span class="ai-demo-chip">${texto(r.plan)}</span>
          </div>
        </div>
      </div>
    </section>

    <section class="ai-seccion">
      <div class="ai-titulo" data-revelar="0"><span class="ai-ceja">${texto(r.que_hace)}</span>
        <h2>${texto(r.analista)}</h2></div>
      <div class="ai-caps">${tarjetas}</div>
    </section>

    <section class="ai-seccion ai-como">
      <div class="ai-titulo" data-revelar="0"><span class="ai-ceja">${texto(r.como_usarlo)}</span>
        <h2>${texto(r.cuatro_pasos)}</h2></div>
      <ol class="ai-pasos">${pasos}</ol>
    </section>

    <section class="ai-final" data-revelar="0">
      <div><h2>${texto(r.listo)}</h2>
        <p>${texto(r.empieza)}</p></div>
      <div class="ai-cta-fila">
        <button class="ai-cta" data-accion="comenzar">${texto(r.cta)}<span class="flecha">→</span></button>
        <button class="ai-cta ai-cta-probar" data-accion="ejemplo">▶ ${texto(r.probar)}</button>
      </div>
    </section>
  `);

  acciones(raiz, setTriggerValue, d.botones || {});
  const limpiar = [
    redDeDatos(raiz.querySelector(".ai-red")),
    revelar(raiz),
    _rotar(raiz.querySelector(".ai-rota"), palabras),
    _animarDemo(raiz.querySelector(".ai-demo"), r),
    ...[...raiz.querySelectorAll(".ai-cap")].map((t) => foco(t)),
    foco(raiz.querySelector(".ai-demo"), false),
  ];
  return () => limpiar.forEach((f) => { try { f(); } catch (e) { /* ya desmontado */ } });
}
