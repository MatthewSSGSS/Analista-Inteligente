// Inicio de sesión, la mitad que se mira (ui/login.py): la órbita de la marca. Lo que trae el archivo gira alrededor del
// núcleo, entra, y salen las tres cosas que entrega la app: cómo va, por qué y qué hacer. Solo dibuja: usuario y
// contraseña son campos de Streamlit, así la contraseña va directo a Python y no pasa por aquí.

const _PASO_MS = 4200;
const _GIRO = -0.2;                                   // inclinación de las órbitas (radianes)

function _medidor(m) {
  const ang = (v) => Math.PI * (1 - Math.max(0, Math.min(1.2, v)) / 1.2);
  const p = (v, r) => [90 + r * Math.cos(ang(v)), 88 - r * Math.sin(ang(v))].map((n) => n.toFixed(1)).join(",");
  const arco = (a, b, r) => `M${p(a, r)} A${r},${r} 0 0 1 ${p(b, r)}`;
  return `<svg viewBox="0 0 180 124" class="ac-med" role="img" aria-label="${texto(m.titulo)} ${texto(m.valor)}">
    <path d="${arco(0, m.toca * 0.9, 80)}" class="banda mal"/><path d="${arco(m.toca * 0.9, m.toca, 80)}" class="banda alerta"/>
    <path d="${arco(m.toca, 1.2, 80)}" class="banda bien"/>
    <path d="${arco(0, 1.2, 66)}" class="pista"/><path d="${arco(0, m.real, 66)}" class="lleno" pathLength="1"/>
    <path d="M${p(m.toca, 56)} L${p(m.toca, 84)}" class="marca"/>
    <g class="aguja" style="--a:${((m.real / 1.2) * 180).toFixed(1)}deg"><path d="M90,88 L36,88"/></g><circle cx="90" cy="88" r="6" class="eje"/>
    <text x="90" y="117" text-anchor="middle">${texto(m.valor)}</text></svg>`;
}

function _escenaAcceso(d) {
  const filas = d.empuja.map((f, i) => `<div class="ac-fila ${f.v < 0 ? "mal" : "bien"}" style="--w:${Math.abs(f.v) * 5}%;--i:${i}">
      <span>${texto(f.n)}</span><i></i><b>${texto(f.t)}</b></div>`).join("");
  return `
    <header class="ac-cab"><span class="ai-logo">${d.logo}</span><b>${texto(d.nombre)}</b></header>
    <div class="ac-idi">${selectorIdioma(d.idioma)}</div>
    <div class="ac-tit"><h1>${texto(d.titulo)}</h1><p>${texto(d.subtitulo)}</p></div>
    <div class="ac-esc" aria-hidden="true">
      <canvas></canvas>
      <div class="ac-nucleo"><span class="ai-logo">${d.logo}</span></div>
      ${d.orbita.map((o) => `<span class="ac-sat"><i class="ac-ic" translate="no">${texto(o.icono)}</i><em>${texto(o.n)}</em></span>`).join("")}
      <article class="ac-tar ac-t0"><small>${texto(d.medidor.titulo)}</small>${_medidor(d.medidor)}<p>${texto(d.medidor.nota)}</p></article>
      <article class="ac-tar ac-t1"><small>${texto(d.rotulo_empuja)}</small>${filas}</article>
      <article class="ac-tar ac-t2"><small>${texto(d.rotulo_hacer)}</small><p>${texto(d.hacer)}</p></article>
    </div>
    <div class="ac-pie"><ol class="ac-pasos">${d.pasos.map((p, i) => `<li><i></i><span>${i + 1}</span>${texto(p)}</li>`).join("")}</ol>
      <small class="ac-nota">${texto(d.nota)}</small></div>`;
}

function _animarAcceso(raiz) {
  const esc = raiz.querySelector(".ac-esc"), lienzo = esc.querySelector("canvas"), ctx = lienzo.getContext("2d");
  const sats = [...esc.querySelectorAll(".ac-sat")], pasos = [...raiz.querySelectorAll(".ac-pasos li")];
  const tarjetas = [...esc.querySelectorAll(".ac-tar")], dpr = Math.min(window.devicePixelRatio || 1, 2);
  let w = 0, h = 0, raf = null, visible = true, paso = -1, t0 = performance.now(), mx = 0, my = 0, px = 0, py = 0;
  const astro = sats.map((el, i) => ({ el, orb: i % 3, fase: (i / sats.length) * Math.PI * 2 + (i % 3) * 0.5, vel: [0.16, -0.12, 0.09][i % 3] }));
  const granos = Array.from({ length: 54 }, () => ({ s: Math.floor(Math.random() * sats.length), p: Math.random(), v: 0.0028 + Math.random() * 0.004 }));

  function medir() {
    w = esc.clientWidth; h = esc.clientHeight;
    lienzo.width = Math.max(1, w * dpr); lienzo.height = Math.max(1, h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!MOVIMIENTO) cuadro(t0);
  }
  const radio = (o) => {
    const R = Math.min(w * 0.43, h * 1.02) * [0.52, 0.76, 1][o];
    return [R, R * 0.4];
  };
  function punto(o, a) {
    const [rx, ry] = radio(o), x = Math.cos(a) * rx, y = Math.sin(a) * ry, c = Math.cos(_GIRO), s = Math.sin(_GIRO);
    return [w / 2 + px * (o + 1) * 3 + x * c - y * s, h / 2 + py * (o + 1) * 3 + x * s + y * c];
  }

  function cuadro(t) {
    const seg = (t - t0) / 1000;
    px += (mx - px) * 0.05; py += (my - py) * 0.05;
    ctx.clearRect(0, 0, w, h);
    for (let o = 0; o < 3; o++) {
      const [rx, ry] = radio(o);
      ctx.beginPath(); ctx.ellipse(w / 2 + px * (o + 1) * 3, h / 2 + py * (o + 1) * 3, rx, ry, _GIRO, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(129,140,248,${0.42 - o * 0.1})`; ctx.lineWidth = 1.1; ctx.stroke();
      // Una estela de luz corre por cada órbita.
      const a = seg * [0.7, -0.5, 0.38][o] + o * 2, dir = o === 1 ? 1 : -1;
      for (let k = 0; k < 22; k++) {
        const [x1, y1] = punto(o, a + dir * k * 0.035), [x2, y2] = punto(o, a + dir * (k + 1) * 0.035);
        ctx.strokeStyle = `rgba(34,211,238,${0.85 * (1 - k / 22)})`; ctx.lineWidth = 2.2 * (1 - k / 26);
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      }
    }
    const pos = astro.map((s) => {
      const a = s.fase + seg * s.vel, [x, y] = punto(s.orb, a), z = Math.sin(a);
      s.el.style.transform = `translate(-50%,-50%) translate(${x.toFixed(1)}px,${y.toFixed(1)}px) scale(${(0.88 + z * 0.13).toFixed(3)})`;
      s.el.style.opacity = (0.74 + z * 0.26).toFixed(2);
      s.el.style.zIndex = z < 0 ? 1 : 4;
      return [x, y];
    });
    // Lo que trae cada uno entra al núcleo.
    const entra = paso <= 0 ? 1 : 0.35;
    for (const g of granos) {
      if (MOVIMIENTO) g.p += g.v;
      if (g.p > 1) { g.p = 0; g.s = Math.floor(Math.random() * sats.length); }
      const [x, y] = pos[g.s], q = g.p * g.p, gx = x + (w / 2 - x) * q, gy = y + (h / 2 - y) * q - Math.sin(g.p * Math.PI) * 16;
      ctx.fillStyle = `rgba(${g.s % 2 ? "34,211,238" : "165,180,252"},${(Math.sin(g.p * Math.PI) * 0.9 * entra).toFixed(3)})`;
      ctx.beginPath(); ctx.arc(gx, gy, 1.7, 0, Math.PI * 2); ctx.fill();
    }
    // Y de ahí sale la respuesta hacia su tarjeta.
    const tar = tarjetas[paso];
    if (tar && tar.offsetParent) {
      const tx = tar.offsetLeft + tar.offsetWidth / 2, ty = tar.offsetTop + tar.offsetHeight / 2, cx = (w / 2 + tx) / 2, cy = Math.min(h / 2, ty) - 20;
      ctx.beginPath(); ctx.moveTo(w / 2, h / 2); ctx.quadraticCurveTo(cx, cy, tx, ty);
      ctx.strokeStyle = "rgba(34,211,238,.38)"; ctx.lineWidth = 1.5; ctx.setLineDash([3, 7]); ctx.lineDashOffset = -seg * 34; ctx.stroke(); ctx.setLineDash([]);
    }
    if (MOVIMIENTO) {
      const cual = Math.floor((t - t0) / _PASO_MS) % pasos.length;
      if (cual !== paso) ver(cual);
      raf = visible ? requestAnimationFrame(cuadro) : null;
    }
  }
  function ver(i) {
    paso = i;
    [pasos, tarjetas].forEach((g) => g.forEach((n, k) => n.classList.toggle("activo", k === i)));
  }
  const raton = (ev) => { mx = ev.clientX / window.innerWidth - 0.5; my = ev.clientY / window.innerHeight - 0.5; };
  if (MOVIMIENTO) window.addEventListener("pointermove", raton, { passive: true });
  raiz.style.setProperty("--paso", `${_PASO_MS}ms`);
  const ro = new ResizeObserver(medir), io = new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    if (visible && !raf && MOVIMIENTO) raf = requestAnimationFrame(cuadro);
  });
  ro.observe(esc); io.observe(esc);
  medir();
  if (MOVIMIENTO) raf = requestAnimationFrame(cuadro);
  return () => { visible = false; if (raf) cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); window.removeEventListener("pointermove", raton); };
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const d = data || {};
  // Al salir de un campo Streamlit vuelve a correr la página: si nada cambió, la escena sigue donde iba.
  const firma = JSON.stringify(d), previa = parentElement._acceso;
  if (previa && previa.viva && previa.firma === firma && previa.raiz.isConnected) {
    clearTimeout(previa.adios);
    return previa.salir;
  }
  if (previa) previa.soltar();
  const raiz = montar(parentElement, "ac", _escenaAcceso(d));
  acciones(raiz, setTriggerValue);
  const limpiar = [_animarAcceso(raiz)];
  const esta = { firma, raiz, viva: true, adios: null };
  esta.soltar = () => { esta.viva = false; limpiar.splice(0).forEach((f) => { try { f(); } catch (e) { /* ya desmontado */ } }); };
  esta.salir = () => { esta.adios = setTimeout(esta.soltar, 400); };
  parentElement._acceso = esta;
  return esta.salir;
}
