/* player.js — reproductor de carrera. window.Reproductor.montar(el, datos) */
(function () {
  "use strict";

  // color de carretera según pendiente (estilo road-book)
  function colorPend(p) {
    if (p < -0.02) return "#4a90d9";      // bajada
    if (p < 0.03) return "#57b85a";       // llano / suave
    if (p < 0.07) return "#9acb3c";       // tendido
    if (p < 0.10) return "#f1a93b";       // duro
    if (p < 0.14) return "#e2533f";       // muy duro
    return "#b5283b";                      // brutal
  }

  function fmt(s) {
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = Math.floor(s % 60);
    const mm = String(m).padStart(h ? 2 : 1, "0"), xx = String(x).padStart(2, "0");
    return h ? h + ":" + mm + ":" + xx : mm + ":" + xx;
  }

  function interp(t, v, T) {
    if (T <= t[0]) return v[0];
    const n = t.length;
    if (T >= t[n - 1]) return v[n - 1];
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (t[m] <= T) lo = m; else hi = m; }
    return v[lo] + (T - t[lo]) / Math.max(1e-9, t[hi] - t[lo]) * (v[hi] - v[lo]);
  }

  function montar(host, datos) {
    host.innerHTML = "";
    host.classList.add("rep");

    const R = datos.ruta, CORR = datos.corredores, DUR = datos.duracion_s;
    const perfil = R.perfil, segs = R.segmentos || [], distKm = R.distancia_km;
    let ymin = 1e9, ymax = -1e9;
    for (const p of perfil) { if (p[1] < ymin) ymin = p[1]; if (p[1] > ymax) ymax = p[1]; }
    if (ymax - ymin < 1) ymax = ymin + 1;

    // --- estructura DOM ---
    const lienzoWrap = el("div", "rep-canvas");
    const cv = document.createElement("canvas");
    lienzoWrap.appendChild(cv);
    const ctx = cv.getContext("2d");

    const barra = el("div", "rep-bar");
    const btnPlay = boton("⏸", "Reproducir o pausar");
    const btnReset = boton("⟲", "Reiniciar");
    const clock = el("div", "rep-clock"); clock.textContent = "0:00";
    const dist = el("div", "rep-dist");
    const scrub = document.createElement("input");
    scrub.type = "range"; scrub.min = 0; scrub.max = 1000; scrub.value = 0; scrub.step = 1;
    scrub.className = "rep-scrub";
    const vels = el("div", "rep-speeds");
    barra.append(btnPlay, btnReset, clock, dist, scrub, vels);

    const board = el("div", "rep-board");
    host.append(lienzoWrap, barra, board);

    // --- geometría ---
    const PAD = { l: 44, r: 16, t: 16, b: 26 };
    function dims() {
      const w = lienzoWrap.clientWidth || 640, d = window.devicePixelRatio || 1;
      const h = Math.max(220, Math.min(330, w * 0.34));
      cv.width = w * d; cv.height = h * d; cv.style.width = w + "px"; cv.style.height = h + "px";
      ctx.setTransform(d, 0, 0, d, 0, 0);
      return { W: w, H: h };
    }
    const X = (k, W) => PAD.l + (k / distKm) * (W - PAD.l - PAD.r);
    const Y = (m, H) => PAD.t + (1 - (m - ymin) / (ymax - ymin)) * (H - PAD.t - PAD.b);
    function elev(k) {
      if (k <= perfil[0][0]) return perfil[0][1];
      for (let i = 1; i < perfil.length; i++) {
        if (k <= perfil[i][0]) {
          const a = perfil[i - 1], b = perfil[i];
          return a[1] + (k - a[0]) / Math.max(1e-9, b[0] - a[0]) * (b[1] - a[1]);
        }
      }
      return perfil[perfil.length - 1][1];
    }

    function estado(c, T) {
      if (T >= c.t_final) return { pos: distKm, pot: 0, wbal: c.wbal[c.wbal.length - 1] || 0, fin: true };
      return { pos: interp(c.t, c.pos_km, T), pot: interp(c.t, c.pot, T), wbal: interp(c.t, c.wbal, T), fin: false };
    }
    let pMax = 1; for (const c of CORR) for (const p of c.pot) if (p > pMax) pMax = p;

    function dibujar(T) {
      const { W, H } = dims();
      ctx.clearRect(0, 0, W, H);
      ctx.font = "11px Barlow, system-ui, sans-serif";
      // rejilla altitud
      ctx.strokeStyle = "rgba(255,255,255,.07)"; ctx.fillStyle = "#7d8aa0"; ctx.lineWidth = 1;
      for (let k = 0; k <= 4; k++) {
        const ym = ymin + (ymax - ymin) * k / 4, yy = Y(ym, H);
        ctx.beginPath(); ctx.moveTo(PAD.l, yy); ctx.lineTo(W - PAD.r, yy); ctx.stroke();
        ctx.fillText(Math.round(ym) + " m", 4, yy - 2);
      }
      const paso = distKm > 60 ? 10 : (distKm > 18 ? 5 : 2);
      for (let km = 0; km <= distKm + 0.001; km += paso) ctx.fillText(km + "", X(km, W) - 4, H - 8);

      // área del perfil (relleno tenue)
      ctx.beginPath();
      ctx.moveTo(X(perfil[0][0], W), Y(perfil[0][1], H));
      for (const p of perfil) ctx.lineTo(X(p[0], W), Y(p[1], H));
      ctx.lineTo(X(distKm, W), H - PAD.b); ctx.lineTo(X(0, W), H - PAD.b); ctx.closePath();
      ctx.fillStyle = "rgba(120,140,170,.12)"; ctx.fill();

      // línea del perfil coloreada por pendiente (road-book)
      ctx.lineWidth = 3; ctx.lineJoin = "round"; ctx.lineCap = "round";
      for (let i = 1; i < perfil.length; i++) {
        const seg = segs[i - 1];
        ctx.strokeStyle = colorPend(seg ? seg.pend : 0);
        ctx.beginPath();
        ctx.moveTo(X(perfil[i - 1][0], W), Y(perfil[i - 1][1], H));
        ctx.lineTo(X(perfil[i][0], W), Y(perfil[i][1], H));
        ctx.stroke();
        if (seg && seg.pave) {
          ctx.save(); ctx.strokeStyle = "rgba(230,210,160,.85)"; ctx.setLineDash([2, 3]); ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(X(perfil[i - 1][0], W), Y(perfil[i - 1][1], H) + 4);
          ctx.lineTo(X(perfil[i][0], W), Y(perfil[i][1], H) + 4);
          ctx.stroke(); ctx.restore();
        }
      }

      // meta
      const xf = X(distKm, W);
      ctx.setLineDash([4, 3]); ctx.strokeStyle = "rgba(255,255,255,.45)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(xf, PAD.t); ctx.lineTo(xf, H - PAD.b); ctx.stroke(); ctx.setLineDash([]);

      // corredores (el líder al final = encima, con aro dorado)
      const arr = CORR.map(c => ({ c, s: estado(c, T) })).sort((a, b) => a.s.pos - b.s.pos);
      arr.forEach((o, idx) => {
        const { c, s } = o, px = X(s.pos, W), py = Y(elev(s.pos), H) - 9;
        const lider = idx === arr.length - 1;
        ctx.beginPath(); ctx.arc(px, py, 8, 0, 7);
        ctx.globalAlpha = s.fin ? 0.55 : 1; ctx.fillStyle = c.color; ctx.fill(); ctx.globalAlpha = 1;
        ctx.lineWidth = lider ? 2.5 : 1.5;
        ctx.strokeStyle = lider ? "#ffb02e" : "rgba(0,0,0,.4)"; ctx.stroke();
        ctx.fillStyle = "#fff"; ctx.font = "700 8px Barlow, system-ui"; ctx.textAlign = "center";
        ctx.fillText(c.ini, px, py + 3); ctx.textAlign = "left";
      });
    }

    function tabla(T) {
      const arr = CORR.map(c => ({ c, s: estado(c, T) }));
      arr.sort((a, b) => {
        if (a.s.fin && b.s.fin) return a.c.t_final - b.c.t_final;
        if (a.s.fin) return -1; if (b.s.fin) return 1;
        return b.s.pos - a.s.pos;
      });
      const lead = arr[0];
      let h = "";
      arr.forEach((o, i) => {
        const { c, s } = o, pos = i + 1;
        let gap;
        if (s.fin) gap = pos === 1 ? fmt(c.t_final) : "+" + c.gap_s.toFixed(1) + "s";
        else if (i === 0) gap = '<span class="lider">líder</span>';
        else {
          const dm = Math.max(0, (lead.s.pos - s.pos)) * 1000;
          gap = dm < 1000 ? "+" + Math.round(dm) + " m" : "+" + (dm / 1000).toFixed(2) + " km";
        }
        const pw = Math.round(100 * s.pot / pMax), wb = Math.round(100 * Math.max(0, Math.min(1, s.wbal)));
        const meta = s.fin ? '<span class="tag">meta ' + fmt(c.t_final) + "</span>" : "";
        h += '<div class="row' + (s.fin ? " fin" : "") + '">' +
          '<div class="pos' + (pos <= 3 ? " podium" : "") + '">' + pos + "</div>" +
          '<div class="jersey" style="background:' + c.color + '">' + c.ini + "</div>" +
          '<div class="who"><div class="nm">' + c.nombre + meta + "</div>" +
          '<div class="bars"><div class="bar"><i class="pw" style="width:' + pw + '%"></i></div>' +
          '<div class="bar"><i class="wb" style="width:' + wb + '%"></i></div></div></div>' +
          '<div class="gap">' + gap + "</div></div>";
      });
      board.innerHTML = h;
    }

    // --- reloj / animación ---
    let T = 0, playing = false, speed = 30, last = 0, raf = 0;
    function refrescar() {
      dibujar(T); tabla(T); clock.textContent = fmt(T);
      const lider = Math.max.apply(null, CORR.map(c => estado(c, T).pos));
      dist.textContent = "km " + lider.toFixed(1) + " / " + distKm.toFixed(1);
      scrub.value = Math.round(1000 * T / DUR);
    }
    function loop(ts) {
      if (!playing) return;
      if (!last) last = ts;
      const r = (ts - last) / 1000; last = ts;
      T = Math.min(DUR, T + r * speed); refrescar();
      if (T >= DUR) { playing = false; btnPlay.textContent = "▶"; last = 0; return; }
      raf = requestAnimationFrame(loop);
    }
    function play() { if (playing) return; if (T >= DUR) T = 0; playing = true; btnPlay.textContent = "⏸"; last = 0; raf = requestAnimationFrame(loop); }
    function pause() { playing = false; btnPlay.textContent = "▶"; last = 0; cancelAnimationFrame(raf); }
    btnPlay.onclick = () => playing ? pause() : play();
    btnReset.onclick = () => { pause(); T = 0; refrescar(); };
    scrub.oninput = () => { pause(); T = DUR * scrub.value / 1000; refrescar(); };
    [10, 30, 80, 150].forEach(v => {
      const b = boton("×" + v, "Velocidad " + v);
      if (v === speed) b.classList.add("on");
      b.onclick = () => { speed = v; [...vels.children].forEach(x => x.classList.remove("on")); b.classList.add("on"); };
      vels.appendChild(b);
    });
    window.addEventListener("resize", refrescar);

    refrescar();
    play();  // autoarranque
    return { play, pause, destruir: () => { pause(); window.removeEventListener("resize", refrescar); } };
  }

  function el(tag, cls) { const e = document.createElement(tag); if (cls) e.className = cls; return e; }
  function boton(txt, label) { const b = el("button", "rep-btn"); b.type = "button"; b.textContent = txt; if (label) b.setAttribute("aria-label", label); return b; }

  window.Reproductor = { montar };
})();
