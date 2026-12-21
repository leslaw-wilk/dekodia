"""Safari on macOS, driven through safaridriver. Writes results/macos.txt and results/mac-*.png.

Needs serve.py on port 8000 and `sudo safaridriver --enable`. Set BROWSER=firefox or chrome to
try the script elsewhere. Each check logs FAIL lines instead of stopping the run.
"""
import os, subprocess, time, traceback
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains

OUT = Path(__file__).resolve().parents[2] / "results"; OUT.mkdir(exist_ok=True)
BASE = "http://localhost:8000/"
PAGES = {"root": "index.html", "bga": "bitmap-GA/index.html", "bge": "bitmap-ga-engine/index.html"}
FONTS = """const cb = arguments[arguments.length - 1]; document.fonts.ready.then(() => { const o = [];
  document.fonts.forEach(f => { if (f.status !== 'unloaded') o.push([f.family, f.weight, f.status]); }); cb(o); });"""
STATE = """return [document.documentElement.dataset.theme || 'dark', document.querySelector('meta[name="theme-color"]').content,
  document.querySelectorAll('.read-progress i').length, document.documentElement.scrollWidth, innerWidth,
  matchMedia('(prefers-color-scheme: dark)').matches]"""
RECTS = """const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; };
  return { h1: r('h1'), lede: r('.hero-lede, .bga-lede, .hero-copy p'), kicker: r('.eyebrow'), doc: document.documentElement.scrollHeight };"""
lines = []

def log(*a):
    line = " ".join(str(x) for x in a); lines.append(line); print(line, flush=True)

def bad(ok, msg):
    if not ok: log("  FAIL", msg)

def driver():
    name = os.environ.get("BROWSER", "safari")
    return {"safari": webdriver.Safari, "firefox": webdriver.Firefox, "chrome": webdriver.Chrome}[name]()

def size(d, w, h):
    d.set_window_size(w, h)
    iw, ih = d.execute_script("return [innerWidth, innerHeight]")
    if (iw, ih) != (w, h):
        d.set_window_size(w + (w - iw), h + (h - ih))
    return d.execute_script("return [innerWidth, innerHeight]")

def section(name, fn, d):
    try: fn(d)
    except Exception:
        log("  FAIL", name, "raised:", traceback.format_exc().strip().splitlines()[-1])

def pages(d):
    for key, path in PAGES.items():
        d.get(BASE + path); time.sleep(1.5)
        fonts = d.execute_async_script(FONTS); st = d.execute_script(STATE)
        log(f"{key}: theme={st[0]} meta={st[1]} cells={st[2]} overflow={st[3] > st[4]} systemDark={st[5]}")
        log(f"  fonts={fonts}")
        real = [f for f in fonts if "Fallback" not in f[0]]
        bad(len(real) >= 2 and all(f[2] == "loaded" for f in real), f"{key} fonts")
        bad(st[0] == ("dark" if st[5] else "light"), f"{key} theme does not follow the system")
        bad(st[1] == ("#0a0d0d" if st[0] == "dark" else "#f2f5f5"), f"{key} theme-color {st[1]}")
        bad(st[3] <= st[4], f"{key} horizontal overflow")
        d.save_screenshot(str(OUT / f"mac-{key}-{st[0]}.png"))
        d.find_element(By.CSS_SELECTOR, ".theme-toggle").click(); time.sleep(0.4)
        t1 = d.execute_script("return [document.documentElement.dataset.theme || 'dark', localStorage.getItem('dk-theme')]")
        d.refresh(); time.sleep(1.2)
        t2 = d.execute_script("return document.documentElement.dataset.theme || 'dark'")
        log(f"  toggle -> {t1}, after reload {t2}")
        bad(t1[0] != st[0] and t1[1] == t1[0] and t2 == t1[0], f"{key} toggle/persist")
        d.save_screenshot(str(OUT / f"mac-{key}-{t2}.png"))
        d.execute_script("localStorage.removeItem('dk-theme')")
        d.execute_script("const a = document.querySelectorAll('.primary-nav a[href^=\"#\"]')[2]; document.querySelector(a.getAttribute('href')).scrollIntoView({behavior: 'instant'})")
        time.sleep(0.9)
        rail = d.execute_script("return [...document.querySelectorAll('.section-rail a')].map(a => a.className || '-')")
        log(f"  rail={rail}"); bad(any("is-current" in c for c in rail), f"{key} rail")
        if key == "root":
            d.execute_script("document.querySelector('.hx').scrollIntoView({block: 'center', behavior: 'instant'})"); time.sleep(0.8)
            ActionChains(d).move_to_element(d.find_element(By.CSS_SELECTOR, '.hx-b[data-f="ts"]')).perform(); time.sleep(0.4)
            hx = d.execute_script("return [document.querySelector('.hx-read').textContent.trim().slice(0, 40), document.querySelectorAll('.hx-b.is-on').length]")
            d.save_screenshot(str(OUT / "mac-root-inspector.png"))
            d.execute_script("document.querySelector('.hx-tree button[data-f=\"crc\"]').focus()"); time.sleep(0.3)
            hx2 = d.execute_script("return document.querySelector('.hx-read').textContent.trim().slice(0, 40)")
            log(f"  inspector hover={hx} focus={hx2!r}")
            bad(hx[0].startswith("timestamp") and hx[1] == 4 and hx2.startswith("crc"), "inspector")
        if key == "bge":
            d.execute_script("document.querySelector('.ratio-fig').scrollIntoView({block: 'start', behavior: 'instant'})"); time.sleep(0.9)
            d.save_screenshot(str(OUT / "mac-bge-ratio.png"))

def wide(d):
    got = size(d, 1720, 900)
    if got[0] != 1720:
        log(f"wide: window only reached {got}, check skipped"); return
    d.get(BASE + PAGES["bge"]); time.sleep(1.5)
    d.execute_script("document.querySelector('#studies').scrollIntoView({behavior: 'instant'})"); time.sleep(1.2)
    cur = d.execute_script("const a = document.querySelector('.section-rail a.is-current'); return a && [a.textContent, a.className, getComputedStyle(a.firstChild).opacity]")
    log(f"wide 1720: current={cur}")
    bad(cur and cur[0] == "Studies" and "is-tight" not in cur[1] and cur[2] == "1", "wide rail label")

def fallback(d):
    size(d, 1280, 900); res = {}
    for mode, prefix in (("real", ""), ("fallback", "nofonts/")):
        d.get(BASE + prefix + PAGES["root"]); time.sleep(2)
        fonts = d.execute_async_script(FONTS); res[mode] = d.execute_script(RECTS)
        log(f"metrics {mode}={res[mode]}")
        if mode == "fallback":
            log(f"  fallback faces={[f for f in fonts if 'Fallback' in f[0]]}")
            bad(not any(f[2] == "loaded" for f in fonts if "Fallback" not in f[0]), "web fonts were not blocked under nofonts/")
            bad(all(f[2] == "loaded" for f in fonts if "Fallback" in f[0]), "a fallback face failed to load")
            d.save_screenshot(str(OUT / "mac-root-fallback.png"))
    bad(abs(res["real"]["doc"] - res["fallback"]["doc"]) <= 8, "page height moves when the web fonts load")

RAF = """const cb = arguments[arguments.length - 1]; let n = 0; const tick = () => { n++; requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  setTimeout(() => cb({vis: document.visibilityState, focus: document.hasFocus(), raf1s: n, screen: [screen.width, screen.height], outer: [outerWidth, outerHeight], dpr: devicePixelRatio}), 1000);"""
PLAIN = "document.body.innerHTML = '<p style=\"margin:0;font:bold 140px/1 Arial,sans-serif;color:#000;background:#ff0\">CAPTURE TEST</p>'; document.body.style.background = '#ff0'"

def screen(name):
    r = subprocess.run(["perl", "-e", "alarm 20; exec @ARGV or die qq(exec: $!)", "screencapture", "-x", str(OUT / f"mac-cap-screen-{name}.png")], capture_output=True, text=True)
    if r.returncode: log(f"  screencapture {name} rc={r.returncode} {r.stderr.strip()[:160]}")

def capture(d):
    # Tells a blank WebDriver screenshot apart from a page that really does not paint. Variants:
    # site at 1280, site without the grain overlay, a page with no site CSS, and a window that
    # fits the runner's screen. Each saves a WebDriver shot (mac-cap-*.png) and a screen capture.
    size(d, 1280, 900); d.get(BASE + PAGES["root"]); time.sleep(2)
    vis = d.execute_script("""const h = document.querySelector('h1'), b = h.getBoundingClientRect(), s = getComputedStyle(h);
      const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
      return [s.opacity, s.visibility, s.color, !!(e && e.closest('h1')), Math.round(b.top), Math.round(b.height)]""")
    log(f"capture: h1 opacity, visibility, color, hit-test, top, height = {vis}")
    bad(vis[0] == "1" and vis[1] == "visible" and vis[3], "h1 not visible to hit-testing")
    log(f"  site 1280: {d.execute_async_script(RAF)}")
    d.save_screenshot(str(OUT / "mac-cap-site.png")); screen("site")
    try: d.find_element(By.CSS_SELECTOR, "h1").screenshot(str(OUT / "mac-cap-h1.png"))
    except Exception as e: log(f"  element screenshot failed: {e!r:.160}")
    d.execute_script("document.head.insertAdjacentHTML('beforeend', '<style>body::before{display:none!important}</style>')"); time.sleep(0.8)
    d.save_screenshot(str(OUT / "mac-cap-nooverlay.png")); screen("nooverlay")
    d.get("about:blank"); time.sleep(0.5); d.execute_script(PLAIN); time.sleep(0.8)
    log(f"  plain page, no site CSS: {d.execute_async_script(RAF)}")
    d.save_screenshot(str(OUT / "mac-cap-nocss.png")); screen("nocss")
    got = size(d, 1000, 640); d.get(BASE + PAGES["root"]); time.sleep(2)
    log(f"  site at {got}: {d.execute_async_script(RAF)}")
    d.save_screenshot(str(OUT / "mac-cap-small.png")); screen("small")

def system_dark(d):
    # Best effort: switch macOS to dark mode, open a fresh session, check the page follows.
    cmd = ["perl", "-e", "alarm 20; exec @ARGV or die qq(exec: $!)", "osascript", "-e",
           'tell application "System Events" to tell appearance preferences to set dark mode to true']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        log(f"system dark: could not switch macOS appearance ({r.stderr.strip()[:120]}), skipped"); return
    d2 = driver()
    try:
        size(d2, 1280, 900); d2.get(BASE + PAGES["root"]); time.sleep(1.5)
        st = d2.execute_script(STATE)
        log(f"system dark: theme={st[0]} meta={st[1]} systemDark={st[5]}")
        if not st[5]:
            log("  the browser still reports a light system, so the switch did not take; skipped"); return
        bad(st[0] == "dark" and st[1] == "#0a0d0d", "page does not follow a dark system setting")
        d2.save_screenshot(str(OUT / "mac-root-system-dark.png"))
    finally:
        d2.quit()
        subprocess.run(cmd[:-1] + ['tell application "System Events" to tell appearance preferences to set dark mode to false'], capture_output=True)

def main(_):
    d = driver()
    try:
        log("browser", d.capabilities.get("browserName"), d.capabilities.get("browserVersion"), "window", size(d, 1280, 900))
        for name, fn in (("pages", pages), ("wide", wide), ("fallback", fallback), ("capture", capture)):
            section(name, fn, d)
    finally:
        d.quit()
    section("system dark", system_dark, None)

if __name__ == "__main__":
    try: section("setup", main, None)
    finally: (OUT / "macos.txt").write_text("\n".join(lines) + "\n")
