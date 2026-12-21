// FIG. 01 on bitmap-ga-engine/: a compact GA on 32-bit OneMax with convergence restarts.
// Per generation it samples two genomes from the per-bit probabilities p, moves each bit where
// they differ by 1/K toward the winner, and clips p to [1/n, 1 - 1/n]. When every p sits at a
// margin and the best result has not improved since the last such check, K doubles and p
// resets to 1/2, keeping the champion. A schematic of the rule, not the engine's code.
(() => {
  const plot = document.querySelector("#cga-plot");
  if (!plot) return;
  const champRow = document.querySelector("#cga-champion");
  const kOut = document.querySelector("#cga-k");
  const restartsOut = document.querySelector("#cga-restarts");
  const bestOut = document.querySelector("#cga-best");
  const evalsOut = document.querySelector("#cga-evals");
  const eventOut = document.querySelector("#cga-event");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const n = 32;
  const kStart = 4;
  const seedStart = 20261226; // this seed restarts twice (K 4 → 8 → 16) before it solves
  const gensPerTick = 2;
  const tickMs = 60;
  const restartHoldMs = 1300;
  const solvedHoldMs = 3600;
  const lo = 1 / n;
  const hi = 1 - 1 / n;

  const bars = [];
  const champCells = [];
  const barFragment = document.createDocumentFragment();
  const champFragment = document.createDocumentFragment();
  for (let i = 0; i < n; i += 1) {
    const column = document.createElement("i");
    const bar = document.createElement("b");
    column.appendChild(bar);
    barFragment.appendChild(column);
    bars.push(column);
    const cell = document.createElement("i");
    champFragment.appendChild(cell);
    champCells.push(cell);
  }
  plot.appendChild(barFragment);
  champRow?.appendChild(champFragment);

  let seed = seedStart;
  const rand = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const p = new Float64Array(n);
  const a = new Uint8Array(n);
  const b = new Uint8Array(n);
  const champion = new Uint8Array(n);
  let k = kStart;
  let best = -1;
  let checkpoint = -1;
  let restarts = 0;
  let evals = 0;
  let phase = "search"; // search | restart | solved
  let holdUntil = 0;

  function reset() {
    seed = seedStart;
    p.fill(0.5);
    champion.fill(0);
    k = kStart;
    best = -1;
    checkpoint = -1;
    restarts = 0;
    evals = 0;
    phase = "search";
  }

  // One generation. Returns the phase it leaves the run in.
  function generation() {
    let fa = 0;
    let fb = 0;
    for (let i = 0; i < n; i += 1) {
      a[i] = rand() < p[i] ? 1 : 0;
      b[i] = rand() < p[i] ? 1 : 0;
      fa += a[i];
      fb += b[i];
    }
    evals += 2;
    const winner = fa >= fb ? a : b;
    const loser = fa >= fb ? b : a;
    const top = Math.max(fa, fb);
    if (top > best) {
      best = top;
      champion.set(winner);
    }
    if (best === n) return "solved";
    for (let i = 0; i < n; i += 1) {
      if (winner[i] !== loser[i]) p[i] = Math.min(hi, Math.max(lo, p[i] + (winner[i] ? 1 : -1) / k));
    }
    for (let i = 0; i < n; i += 1) {
      if (p[i] > lo + 1e-12 && p[i] < hi - 1e-12) return "search";
    }
    if (best > checkpoint) {
      checkpoint = best;
      return "search";
    }
    return "restart";
  }

  function applyRestart() {
    k *= 2;
    restarts += 1;
    p.fill(0.5);
    phase = "search";
  }

  const events = {
    search: "SEARCHING",
    restart: "CONVERGED, NO GAIN → K × 2, RESTART FROM 1/2",
    solved: "OPTIMUM FOUND",
  };

  function render() {
    for (let i = 0; i < n; i += 1) {
      bars[i].firstChild.style.transform = `scaleY(${p[i].toFixed(3)})`;
      bars[i].classList.toggle("is-low", p[i] < 0.5);
      champCells[i].classList.toggle("is-on", champion[i] === 1);
    }
    plot.classList.toggle("is-restart", phase === "restart");
    plot.classList.toggle("is-solved", phase === "solved");
    if (kOut) kOut.textContent = String(k);
    if (restartsOut) restartsOut.textContent = String(restarts);
    if (bestOut) bestOut.textContent = `${String(Math.max(best, 0)).padStart(2, "0")}/${n}`;
    if (evalsOut) evalsOut.textContent = String(evals).padStart(4, "0");
    if (eventOut) eventOut.textContent = events[phase];
  }

  // Reduced motion: run to the end at once and show the solved state.
  function finish() {
    reset();
    for (let guard = 0; guard < 100000 && phase !== "solved"; guard += 1) {
      const next = generation();
      if (next === "restart") applyRestart();
      else phase = next;
    }
  }

  let frame = 0;
  let last = 0;
  let visible = false;

  function tick(now) {
    frame = 0;
    if (!visible || reducedMotion.matches) return;
    if (now - last >= tickMs) {
      last = now;
      if (phase === "search") {
        for (let g = 0; g < gensPerTick && phase === "search"; g += 1) phase = generation();
        if (phase === "restart") holdUntil = now + restartHoldMs;
        if (phase === "solved") holdUntil = now + solvedHoldMs;
        render();
      } else if (now >= holdUntil) {
        if (phase === "restart") applyRestart();
        else reset();
        render();
      }
    }
    frame = window.requestAnimationFrame(tick);
  }

  function start() {
    if (frame || !visible || reducedMotion.matches) return;
    last = 0;
    frame = window.requestAnimationFrame(tick);
  }

  reset();
  if (reducedMotion.matches) finish();
  render();

  const stage = plot.closest(".hero-visual") || plot;
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      start();
    }, { threshold: 0.05 }).observe(stage);
  } else {
    visible = true;
    start();
  }
  reducedMotion.addEventListener?.("change", () => {
    if (reducedMotion.matches) {
      finish();
      render();
    } else {
      reset();
      render();
      start();
    }
  });
})();
