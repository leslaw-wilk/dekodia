(() => {
  const canvas = document.querySelector("#signal-canvas");
  const readout = document.querySelector("#rotation-readout");
  const year = document.querySelector("#year");
  if (year) year.textContent = new Date().getFullYear();

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const revealItems = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const revealObserver = new IntersectionObserver((entries, observer) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.14 });
    revealItems.forEach((item) => revealObserver.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  }

  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const points = [];
  const edges = [];
  const packets = [];
  const count = 236;
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < count; i += 1) {
    const y = 1 - (i / (count - 1)) * 2;
    const radius = Math.sqrt(1 - y * y);
    const theta = goldenAngle * i;
    points.push({ x: Math.cos(theta) * radius, y, z: Math.sin(theta) * radius, phase: (i * 0.618) % 1 });
  }

  for (let i = 0; i < points.length; i += 1) {
    const neighbors = [];
    for (let j = i + 1; j < points.length; j += 1) {
      const a = points[i];
      const b = points[j];
      const dot = a.x * b.x + a.y * b.y + a.z * b.z;
      if (dot > 0.946) {
        edges.push({ a: i, b: j, strength: (dot - 0.946) / 0.054 });
        neighbors.push({ index: j, dot });
      }
    }
    neighbors.sort((a, b) => b.dot - a.dot);
    neighbors.slice(0, 3).forEach(({ index }) => {
      if (!edges.some((edge) => edge.a === i && edge.b === index)) edges.push({ a: i, b: index, strength: 0.28 });
    });
  }
  for (let i = 0; i < 19; i += 1) {
    packets.push({ edge: (i * 37) % edges.length, offset: (i / 19 + (i % 3) * 0.11) % 1, speed: 0.14 + (i % 5) * 0.018, color: i % 4 === 0 ? "197,250,84" : "130,217,203" });
  }

  let width = 0;
  let height = 0;
  let dpr = 1;
  let frame = 0;
  let elapsed = 0;
  let rotation = 0;
  let pointerX = 0;
  let pointerY = 0;
  let pointerTargetX = 0;
  let pointerTargetY = 0;
  let visible = true;
  let lastTime = 0;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    width = Math.max(1, rect.width);
    height = Math.max(1, rect.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw(0);
  }

  function project(point, rx, ry, radius, cx, cy) {
    const cosY = Math.cos(ry);
    const sinY = Math.sin(ry);
    const cosX = Math.cos(rx);
    const sinX = Math.sin(rx);
    const x1 = point.x * cosY - point.z * sinY;
    const z1 = point.x * sinY + point.z * cosY;
    const y2 = point.y * cosX - z1 * sinX;
    const z2 = point.y * sinX + z1 * cosX;
    const perspective = 3.3 / (3.3 - z2 * 0.48);
    return { x: cx + x1 * radius * perspective, y: cy + y2 * radius * perspective, z: z2, perspective };
  }

  function draw(delta) {
    if (!width || !height) return;
    elapsed += delta;
    rotation += delta * (reducedMotion.matches ? 0 : 0.17);
    pointerX += (pointerTargetX - pointerX) * 0.035;
    pointerY += (pointerTargetY - pointerY) * 0.035;
    const cx = width * 0.5;
    const cy = height * 0.51;
    const radius = Math.min(width * 0.34, height * 0.38, 190);
    const ry = rotation + pointerX;
    const rx = -0.22 + Math.sin(rotation * 0.47) * 0.08 + pointerY;

    ctx.clearRect(0, 0, width, height);
    const halo = ctx.createRadialGradient(cx, cy, 5, cx, cy, radius * 1.7);
    halo.addColorStop(0, "rgba(76,137,111,.11)");
    halo.addColorStop(1, "rgba(76,137,111,0)");
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, width, height);

    const projected = points.map((point) => project(point, rx, ry, radius, cx, cy));
    const ringRotation = -0.29 + pointerY * 0.2;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(ringRotation);
    ctx.beginPath();
    ctx.ellipse(0, 0, radius * 1.44, radius * 0.48, 0, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(157,199,176,.12)";
    ctx.lineWidth = 0.65;
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(0, 0, radius * 1.27, radius * 0.3, 0, Math.PI * 0.12, Math.PI * 0.9);
    ctx.strokeStyle = "rgba(197,250,84,.22)";
    ctx.stroke();
    ctx.restore();

    for (let i = 0; i < edges.length; i += 1) {
      const edge = edges[i];
      const a = projected[edge.a];
      const b = projected[edge.b];
      const depth = (a.z + b.z) * 0.5;
      const alpha = (0.075 + edge.strength * 0.13) * (0.38 + (depth + 1) * 0.31);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.strokeStyle = `rgba(116,190,168,${alpha})`;
      ctx.lineWidth = 0.55 + edge.strength * 0.25;
      ctx.stroke();
    }

    packets.forEach((packet) => {
      packet.offset = (packet.offset + delta * packet.speed) % 1;
      const edge = edges[packet.edge];
      const a = projected[edge.a];
      const b = projected[edge.b];
      const t = packet.offset;
      const x = a.x + (b.x - a.x) * t;
      const y = a.y + (b.y - a.y) * t;
      const glow = ctx.createRadialGradient(x, y, 0, x, y, 9);
      glow.addColorStop(0, `rgba(${packet.color},.8)`);
      glow.addColorStop(1, `rgba(${packet.color},0)`);
      ctx.fillStyle = glow;
      ctx.fillRect(x - 9, y - 9, 18, 18);
      ctx.fillStyle = `rgba(${packet.color},.95)`;
      ctx.fillRect(x - 1.2, y - 1.2, 2.4, 2.4);
    });

    projected.map((point, index) => ({ ...point, index })).sort((a, b) => a.z - b.z).forEach((point) => {
      const front = Math.max(0, (point.z + 0.35) / 1.35);
      const pulse = 0.55 + Math.sin(elapsed * 1.3 + points[point.index].phase * Math.PI * 2) * 0.2;
      const size = (point.z > 0.72 ? 1.55 : 0.72) * point.perspective;
      ctx.beginPath();
      ctx.arc(point.x, point.y, size, 0, Math.PI * 2);
      if (point.z > 0.68 && point.index % 8 === 0) {
        ctx.fillStyle = `rgba(197,250,84,${0.62 + pulse * 0.25})`;
        ctx.shadowColor = "rgba(197,250,84,.75)";
        ctx.shadowBlur = 8;
      } else {
        ctx.fillStyle = `rgba(159,221,199,${0.12 + front * 0.56})`;
        ctx.shadowBlur = 0;
      }
      ctx.fill();
      ctx.shadowBlur = 0;
    });

    drawCore(rx, ry, radius, cx, cy);
    if (readout) readout.textContent = `${((rotation * 40) % 360).toFixed(1).padStart(4, "0")}°`;
  }

  function drawCore(rx, ry, radius, cx, cy) {
    const half = 0.22;
    const cube = [];
    for (let i = 0; i < 8; i += 1) {
      cube.push(project({ x: (i & 1 ? 1 : -1) * half, y: (i & 2 ? 1 : -1) * half, z: (i & 4 ? 1 : -1) * half }, rx + elapsed * 0.11, ry - elapsed * 0.16, radius, cx, cy));
    }
    const links = [[0,1],[0,2],[0,4],[1,3],[1,5],[2,3],[2,6],[3,7],[4,5],[4,6],[5,7],[6,7]];
    ctx.lineWidth = 0.8;
    links.forEach(([a, b], index) => {
      ctx.beginPath();
      ctx.moveTo(cube[a].x, cube[a].y);
      ctx.lineTo(cube[b].x, cube[b].y);
      ctx.strokeStyle = index % 3 === 0 ? "rgba(197,250,84,.55)" : "rgba(174,225,203,.34)";
      ctx.stroke();
    });
    cube.forEach((point, index) => {
      ctx.beginPath();
      ctx.arc(point.x, point.y, index % 3 === 0 ? 1.8 : 1.15, 0, Math.PI * 2);
      ctx.fillStyle = index % 3 === 0 ? "#c5fa54" : "#bce8d2";
      ctx.fill();
    });
    const centerGlow = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius * 0.32);
    centerGlow.addColorStop(0, "rgba(130,217,203,.055)");
    centerGlow.addColorStop(1, "rgba(130,217,203,0)");
    ctx.fillStyle = centerGlow;
    ctx.fillRect(cx - radius * 0.32, cy - radius * 0.32, radius * 0.64, radius * 0.64);
  }

  function animate(time) {
    if (!visible) return;
    if (!lastTime) lastTime = time;
    const delta = Math.min((time - lastTime) / 1000, 0.05);
    lastTime = time;
    if (!reducedMotion.matches) draw(delta);
    frame = window.requestAnimationFrame(animate);
  }

  const stage = canvas.parentElement;
  stage.addEventListener("pointermove", (event) => {
    const rect = stage.getBoundingClientRect();
    pointerTargetX = ((event.clientX - rect.left) / rect.width - 0.5) * 0.36;
    pointerTargetY = ((event.clientY - rect.top) / rect.height - 0.5) * 0.28;
  });
  stage.addEventListener("pointerleave", () => { pointerTargetX = 0; pointerTargetY = 0; });

  const visibilityObserver = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible && !frame) {
      lastTime = 0;
      frame = window.requestAnimationFrame(animate);
    } else if (!visible && frame) {
      window.cancelAnimationFrame(frame);
      frame = 0;
      lastTime = 0;
    }
  }, { threshold: 0.02 });
  visibilityObserver.observe(canvas);
  reducedMotion.addEventListener?.("change", () => draw(0));
  window.addEventListener("resize", resize, { passive: true });
  resize();
  frame = window.requestAnimationFrame(animate);
})();

// Bitmap search figure (FIG. 02 on the root page, FIG. 01 on bitmap-GA/): randomised local
// search on a bitmap genome against a planted pattern, next to random search given the same
// number of evaluations (the budget-matched null).
(() => {
  const grid = document.querySelector("#genome-grid");
  if (!grid) return;
  const evalsOut = document.querySelector("#genome-evals");
  const fitOut = document.querySelector("#genome-fit");
  const fitBar = document.querySelector("#genome-fit-bar");
  const nullOut = document.querySelector("#genome-null");
  const nullBar = document.querySelector("#genome-null-bar");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const cols = 16;
  const rows = 10;
  const size = cols * rows;
  const proposalsPerTick = 4;
  const tickMs = 90;
  const holdMs = 3200;

  // Planted pattern: a circle and a square.
  const target = new Uint8Array(size);
  for (let y = 0; y < rows; y += 1) {
    for (let x = 0; x < cols; x += 1) {
      const circle = (x - 3.5) ** 2 + (y - 4.5) ** 2 <= 10;
      const square = x >= 9 && x <= 14 && y >= 2 && y <= 7;
      target[y * cols + x] = circle || square ? 1 : 0;
    }
  }

  const cells = [];
  const fragment = document.createDocumentFragment();
  for (let i = 0; i < size; i += 1) {
    const cell = document.createElement("i");
    if (target[i]) cell.classList.add("is-target");
    fragment.appendChild(cell);
    cells.push(cell);
  }
  grid.appendChild(fragment);

  // Seeded generator (mulberry32), so every visit replays the same runs.
  let seed = 20261217;
  const rand = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const genome = new Uint8Array(size);
  let matches = 0;
  let evals = 0;
  let nullBest = 0;
  let probes = [];
  let holdUntil = 0;

  function randomGenomeMatches() {
    let count = 0;
    for (let i = 0; i < size; i += 1) if ((rand() < 0.5 ? 1 : 0) === target[i]) count += 1;
    return count;
  }

  function reset() {
    matches = 0;
    for (let i = 0; i < size; i += 1) {
      genome[i] = rand() < 0.5 ? 1 : 0;
      if (genome[i] === target[i]) matches += 1;
    }
    evals = 1;
    nullBest = randomGenomeMatches();
    holdUntil = 0;
  }

  // One evaluation per arm. The search flips one random bit and keeps the flip only if fitness
  // does not drop; the null scores one fresh random genome and keeps its best score so far.
  function step() {
    const i = Math.floor(rand() * size);
    evals += 1;
    if (genome[i] !== target[i]) {
      genome[i] ^= 1;
      matches += 1;
    }
    nullBest = Math.max(nullBest, randomGenomeMatches());
    return i;
  }

  function finish() {
    while (matches < size) step();
  }

  function render(touched) {
    for (let i = 0; i < size; i += 1) cells[i].classList.toggle("is-on", genome[i] === 1);
    probes.forEach((i) => cells[i].classList.remove("is-probe"));
    probes = touched;
    probes.forEach((i) => cells[i].classList.add("is-probe"));
    grid.classList.toggle("is-solved", matches === size);
    const fit = matches / size;
    const nullFit = nullBest / size;
    if (evalsOut) evalsOut.textContent = String(evals).padStart(4, "0");
    if (fitOut) fitOut.textContent = fit.toFixed(2);
    if (fitBar) fitBar.style.width = `${fit * 100}%`;
    if (nullOut) nullOut.textContent = nullFit.toFixed(2);
    if (nullBar) nullBar.style.width = `${nullFit * 100}%`;
  }

  let visible = false;
  let frame = 0;
  let last = 0;
  let pending = 0;

  function tick(now) {
    frame = 0;
    if (!visible || reducedMotion.matches) return;
    if (!last) last = now;
    pending += Math.min(now - last, 250);
    last = now;
    if (pending >= tickMs) {
      pending %= tickMs;
      if (matches < size) {
        const touched = [];
        for (let k = 0; k < proposalsPerTick && matches < size; k += 1) touched.push(step());
        render(touched);
      } else if (!holdUntil) {
        holdUntil = now + holdMs;
      } else if (now >= holdUntil) {
        reset();
        render([]);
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
  render([]);

  const stage = grid.closest(".research-visual, .hero-visual") || grid;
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
      render([]);
    } else {
      start();
    }
  });
})();
