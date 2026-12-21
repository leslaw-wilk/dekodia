"""Safari on macOS, driven through safaridriver. Writes results/macos.txt and results/mac-*.png.

Needs serve.py on port 8000 and `sudo safaridriver --enable`. Set BROWSER=firefox or chrome to
try the script elsewhere. Each check logs FAIL lines instead of stopping the run.

Screenshots are element screenshots. On GitHub's macOS runners Safari paints only background
colours into its window, even for a plain page without this site's CSS, so full-window WebDriver
screenshots and screen captures come out blank; WebKit's element snapshot renders normally.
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

def shot(d, name, sel="html"):
    try: d.find_element(By.CSS_SELECTOR, sel).screenshot(str(OUT / name))
    except Exception as e: log(f"  screenshot {name} failed: {e!r:.160}")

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
        shot(d, f"mac-{key}-{st[0]}.png")
        d.find_element(By.CSS_SELECTOR, ".theme-toggle").click(); time.sleep(0.4)
        t1 = d.execute_script("return [document.documentElement.dataset.theme || 'dark', localStorage.getItem('dk-theme')]")
        d.refresh(); time.sleep(1.2)
        t2 = d.execute_script("return document.documentElement.dataset.theme || 'dark'")
        log(f"  toggle -> {t1}, after reload {t2}")
        bad(t1[0] != st[0] and t1[1] == t1[0] and t2 == t1[0], f"{key} toggle/persist")
        shot(d, f"mac-{key}-{t2}.png")
        d.execute_script("localStorage.removeItem('dk-theme')")
        d.execute_script("const a = document.querySelectorAll('.primary-nav a[href^=\"#\"]')[2]; document.querySelector(a.getAttribute('href')).scrollIntoView({behavior: 'instant'})")
        time.sleep(0.9)
        rail = d.execute_script("return [...document.querySelectorAll('.section-rail a')].map(a => a.className || '-')")
        log(f"  rail={rail}"); bad(any("is-current" in c for c in rail), f"{key} rail")
        if key == "root":
            d.execute_script("scrollTo(0, 0)"); time.sleep(0.8)
            cv = d.execute_script("""const c = document.querySelector('#signal-canvas'), p = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
              let n = 0; for (let i = 3; i < p.length; i += 4) if (p[i] > 8) n++;
              return [c.width, c.height, n, document.querySelector('#rotation-readout').textContent, matchMedia('(prefers-reduced-motion: reduce)').matches]""")
            time.sleep(1); r2 = d.execute_script("return document.querySelector('#rotation-readout').textContent")
            log(f"  hero canvas {cv[0]}x{cv[1]} painted={cv[2]} readout {cv[3]} -> {r2} reducedMotion={cv[4]}")
            bad(cv[2] > 500, "hero canvas has nothing drawn")
            hit = d.execute_script("""const h = document.querySelector('h1'); h.scrollIntoView({block: 'center', behavior: 'instant'});
              const b = h.getBoundingClientRect(), s = getComputedStyle(h), e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
              return [s.opacity, s.visibility, !!(e && e.closest('h1'))]""")
            bad(hit == ["1", "visible", True], f"h1 not visible to hit-testing {hit}")
            d.execute_script("document.querySelector('.hx').scrollIntoView({block: 'center', behavior: 'instant'})"); time.sleep(0.8)
            ActionChains(d).move_to_element(d.find_element(By.CSS_SELECTOR, '.hx-b[data-f="ts"]')).perform(); time.sleep(0.4)
            hx = d.execute_script("return [document.querySelector('.hx-read').textContent.trim().slice(0, 40), document.querySelectorAll('.hx-b.is-on').length]")
            shot(d, "mac-root-inspector.png", ".hx")
            d.execute_script("document.querySelector('.hx-tree button[data-f=\"crc\"]').focus()"); time.sleep(0.3)
            hx2 = d.execute_script("return document.querySelector('.hx-read').textContent.trim().slice(0, 40)")
            log(f"  inspector hover={hx} focus={hx2!r}")
            bad(hx[0].startswith("timestamp") and hx[1] == 4 and hx2.startswith("crc"), "inspector")
        if key == "bge":
            d.execute_script("document.querySelector('.ratio-fig').scrollIntoView({block: 'start', behavior: 'instant'})"); time.sleep(0.9)
            shot(d, "mac-bge-ratio.png", ".ratio-fig")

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
            shot(d, "mac-root-fallback.png")
    bad(abs(res["real"]["doc"] - res["fallback"]["doc"]) <= 8, "page height moves when the web fonts load")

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
        shot(d2, "mac-root-system-dark.png")
    finally:
        d2.quit()
        subprocess.run(cmd[:-1] + ['tell application "System Events" to tell appearance preferences to set dark mode to false'], capture_output=True)

def main(_):
    d = driver()
    try:
        log("browser", d.capabilities.get("browserName"), d.capabilities.get("browserVersion"), "window", size(d, 1280, 900))
        for name, fn in (("pages", pages), ("wide", wide), ("fallback", fallback)):
            section(name, fn, d)
    finally:
        d.quit()
    section("system dark", system_dark, None)

if __name__ == "__main__":
    try: section("setup", main, None)
    finally: (OUT / "macos.txt").write_text("\n".join(lines) + "\n")
