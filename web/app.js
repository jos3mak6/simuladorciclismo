/* app.js — interfaz del simulador */
(function () {
  "use strict";

  const PALETA = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4",
    "#f032e6", "#bfef45", "#fabed4", "#469990", "#dcbeff", "#9a6324",
    "#800000", "#aaffc3", "#808000", "#000075", "#a9a9a9", "#ffd8b1",
    "#00a86b", "#e6beff"];

  const $ = sel => document.querySelector(sel);
  const api = async (url, body) => {
    const opt = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    const r = await fetch(url, opt);
    const j = await r.json();
    if (!r.ok || j.error) throw new Error(j.error || ("Error " + r.status));
    return j;
  };

  let RUTAS = [], CORR = [];
  let rutaSel = null;            // clave
  const corrSel = [];            // nombres en orden de selección
  let reproductor = null;
  let ultimaCarrera = null;      // {ruta, corredores}

  function colorDe(nombre) {
    const i = corrSel.indexOf(nombre);
    return i >= 0 ? PALETA[i % PALETA.length] : null;
  }

  // ---------- perfil mini (SVG) para las tarjetas de etapa ----------
  function miniPerfil(perfil, w, h) {
    let ymin = 1e9, ymax = -1e9, xmax = 0;
    for (const p of perfil) { if (p[1] < ymin) ymin = p[1]; if (p[1] > ymax) ymax = p[1]; if (p[0] > xmax) xmax = p[0]; }
    if (ymax - ymin < 1) ymax = ymin + 1;
    const X = k => (k / xmax) * w, Y = m => h - 3 - ((m - ymin) / (ymax - ymin)) * (h - 6);
    let d = "M0," + h + " ";
    for (const p of perfil) d += "L" + X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1) + " ";
    d += "L" + w + "," + h + " Z";
    let line = "M";
    perfil.forEach((p, i) => { line += (i ? "L" : "") + X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1) + " "; });
    return '<svg viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" preserveAspectRatio="none">' +
      '<path d="' + d + '" fill="rgba(255,176,46,.16)"/>' +
      '<path d="' + line + '" fill="none" stroke="#ffb02e" stroke-width="1.6"/></svg>';
  }

  // ---------- render: etapas ----------
  function renderRutas() {
    const cont = $("#rutas");
    cont.innerHTML = "";
    for (const r of RUTAS) {
      const c = document.createElement("button");
      c.className = "ruta-card" + (rutaSel === r.clave ? " sel" : "");
      c.type = "button";
      c.innerHTML =
        '<div class="rc-perfil">' + miniPerfil(r.perfil, 220, 56) + "</div>" +
        '<div class="rc-nombre">' + r.nombre + "</div>" +
        '<div class="rc-meta">' + r.distancia_km.toFixed(1) + " km · +" + r.desnivel_m + " m</div>" +
        '<div class="rc-tag">' + tipoLabel(r.tipo) + "</div>";
      c.onclick = () => { rutaSel = r.clave; renderRutas(); actualizarCTA(); };
      cont.appendChild(c);
    }
  }
  function tipoLabel(t) {
    return ({ ALTA_MONTANA: "Alta montaña", MEDIA_MONTANA: "Media montaña", LLANA: "Llana",
      CRONO: "Contrarreloj", CLASICA_PAVE: "Pavé", CLASICA_ARDENAS: "Ardenas", MONUMENTO: "Monumento" })[t] || t;
  }

  // ---------- render: corredores ----------
  function renderCorredores() {
    const cont = $("#corredores");
    cont.innerHTML = "";
    for (const c of CORR) {
      const sel = corrSel.includes(c.nombre);
      const col = colorDe(c.nombre);
      const card = document.createElement("button");
      card.className = "corr-card" + (sel ? " sel" : "");
      card.type = "button";
      card.style.setProperty("--col", col || "transparent");
      card.innerHTML =
        '<span class="cc-dot"' + (col ? ' style="background:' + col + '"' : "") + ">" + (sel ? "✓" : "") + "</span>" +
        '<span class="cc-info"><b>' + c.nombre + "</b>" +
        '<span class="cc-sub">' + c.rol + " · " + c.anio + " · " + c.cp_kg + " W/kg</span></span>";
      card.onclick = () => toggleCorr(c.nombre);
      cont.appendChild(card);
    }
    $("#cuenta").textContent = corrSel.length + " seleccionados";
    actualizarCTA();
  }
  function toggleCorr(nombre) {
    const i = corrSel.indexOf(nombre);
    if (i >= 0) corrSel.splice(i, 1); else corrSel.push(nombre);
    renderCorredores();
  }

  function preset(tipo) {
    corrSel.length = 0;
    if (tipo === "todos") CORR.forEach(c => corrSel.push(c.nombre));
    else {
      const roles = { escaladores: ["ESCALADOR_PURO", "ATACANTE"], sprinters: ["SPRINTER", "CLASICOMANO"],
        cronos: ["CONTRARRELOJISTA", "CONSERVADOR"] };
      const set = roles[tipo] || [];
      CORR.filter(c => set.includes(c.personalidad)).slice(0, 12).forEach(c => corrSel.push(c.nombre));
    }
    renderCorredores();
  }

  function actualizarCTA() {
    $("#simular").disabled = !(rutaSel && corrSel.length >= 2);
  }

  // ---------- simular ----------
  async function simular(semilla) {
    if (!(rutaSel && corrSel.length >= 2)) return;
    mostrarCargando(true);
    try {
      const datos = await api("/api/simular", { corredores: corrSel.slice(), ruta: rutaSel, semilla: semilla ?? null });
      ultimaCarrera = { ruta: rutaSel, corredores: corrSel.slice() };
      mostrarCarrera(datos);
    } catch (e) {
      alert("No se pudo simular: " + e.message);
    } finally {
      mostrarCargando(false);
    }
  }

  function mostrarCarrera(datos) {
    $("#setup").hidden = true;
    $("#carrera").hidden = false;
    $("#prob").hidden = true;
    $("#carrera-titulo").textContent = datos.ruta.nombre;
    $("#carrera-meta").textContent =
      datos.ruta.distancia_km.toFixed(1) + " km · +" + datos.ruta.desnivel_m + " m · " + tipoLabel(datos.ruta.tipo);
    if (reproductor) reproductor.destruir();
    reproductor = window.Reproductor.montar($("#reproductor"), datos);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function probabilidades() {
    if (!ultimaCarrera) return;
    const panel = $("#prob"); panel.hidden = false;
    $("#prob-cont").innerHTML = '<div class="cargando">Calculando 60 simulaciones…</div>';
    try {
      const j = await api("/api/montecarlo", { corredores: ultimaCarrera.corredores, ruta: ultimaCarrera.ruta, n: 60 });
      const max = Math.max(1, ...j.stats.map(s => s.prob_victoria));
      let h = '<div class="prob-head">' + j.n + " simulaciones · probabilidad de victoria</div>";
      for (const s of j.stats) {
        const col = colorDe(s.nombre) || "#888";
        h += '<div class="prob-row"><span class="pr-nm">' + s.nombre + "</span>" +
          '<span class="pr-bar"><i style="width:' + (100 * s.prob_victoria / max) + "%;background:" + col + '"></i></span>' +
          '<span class="pr-val">' + s.prob_victoria.toFixed(0) + "%</span></div>";
      }
      $("#prob-cont").innerHTML = h;
    } catch (e) {
      $("#prob-cont").innerHTML = '<div class="cargando">Error: ' + e.message + "</div>";
    }
  }

  function volver() {
    if (reproductor) { reproductor.destruir(); reproductor = null; }
    $("#carrera").hidden = true;
    $("#prob").hidden = true;
    $("#setup").hidden = false;
  }

  function mostrarCargando(v) {
    $("#simular").disabled = v || !(rutaSel && corrSel.length >= 2);
    $("#simular").textContent = v ? "Simulando…" : "Simular carrera";
  }

  // ---------- init ----------
  async function init() {
    try {
      const [jr, jc] = await Promise.all([api("/api/rutas"), api("/api/corredores")]);
      RUTAS = jr.rutas; CORR = jc.corredores;
      renderRutas(); renderCorredores();
    } catch (e) {
      document.body.innerHTML = '<p style="padding:2rem;color:#e2533f">No se pudo cargar la API: ' +
        e.message + ". ¿Está arrancado el servidor (python server.py)?</p>";
      return;
    }
    $("#simular").onclick = () => simular(null);
    $("#repetir").onclick = () => simular(Math.floor(Math.random() * 1e6));
    $("#nueva").onclick = volver;
    $("#btn-prob").onclick = probabilidades;
    document.querySelectorAll("[data-preset]").forEach(b => b.onclick = () => preset(b.dataset.preset));
  }

  document.addEventListener("DOMContentLoaded", init);
})();
