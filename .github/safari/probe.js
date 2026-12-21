// Added by serve.py to pages loaded with ?probe=<tag>. Measures the page once the fonts settle
// and POSTs the result to /__report.
(async () => {
  const tag = new URLSearchParams(location.search).get("probe");
  try {
    await document.fonts.ready;
    await new Promise((r) => setTimeout(r, 2000));
    const fonts = [];
    document.fonts.forEach((f) => { if (f.status !== "unloaded") fonts.push([f.family, f.weight, f.status]); });
    const de = document.documentElement;
    const size = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; };
    const toggle = document.querySelector(".theme-toggle");
    const report = {
      tag, path: location.pathname, ua: navigator.userAgent,
      systemDark: matchMedia("(prefers-color-scheme: dark)").matches,
      theme: de.dataset.theme || "dark",
      meta: (document.querySelector('meta[name="theme-color"]') || {}).content,
      cells: document.querySelectorAll(".read-progress i").length,
      innerWidth: innerWidth, scrollWidth: de.scrollWidth, docHeight: de.scrollHeight,
      h1: size("h1"), toggle: toggle ? getComputedStyle(toggle).display : null, fonts,
    };
    await fetch("/__report", { method: "POST", body: JSON.stringify(report) });
  } catch (e) {
    fetch("/__report", { method: "POST", body: JSON.stringify({ tag, error: String(e) }) });
  }
})();
