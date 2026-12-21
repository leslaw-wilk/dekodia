"""Mobile Safari in the iOS Simulator. Writes results/ios.txt and results/ios-*.png.

Needs serve.py on port 8000 (the simulator reaches the host as localhost). Pages are opened with
?probe=<tag>, so serve.py adds probe.js and the measurements land in results/reports.jsonl.
"""
import json, re, subprocess, time
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results"; OUT.mkdir(exist_ok=True)
BASE = "http://localhost:8000/"
PAGES = {"root": "index.html", "bga": "bitmap-GA/index.html", "bge": "bitmap-ga-engine/index.html"}
lines = []

def log(*a):
    line = " ".join(str(x) for x in a); lines.append(line); print(line, flush=True)

def sh(*args, check=True):
    r = subprocess.run(args, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}: {r.stderr.strip()[:200]}")
    return r.stdout

def pick_iphone():
    devices = json.loads(sh("xcrun", "simctl", "list", "devices", "available", "-j"))["devices"]
    runtimes = sorted((k for k in devices if ".iOS-" in k), key=lambda k: [int(n) for n in re.findall(r"\d+", k.split("iOS-")[1])])
    for runtime in reversed(runtimes):
        phones = [d for d in devices[runtime] if d["name"].startswith("iPhone")]
        plain = sorted((d for d in phones if re.fullmatch(r"iPhone \d+", d["name"])), key=lambda d: int(d["name"].split()[1]))
        if plain or phones:
            return (plain or phones)[-1], runtime
    raise RuntimeError("no iPhone simulator available")

def visit(udid, url, shot, wait):
    # openurl sometimes times out inside the simulator (NSPOSIXErrorDomain 60) before the page is
    # requested; retry, restarting Safari, and skip the page rather than end the run.
    # A fresh Safari for every page: after several pages in one session the simulator's
    # Safari stalls or its screenshots come out black.
    sh("xcrun", "simctl", "terminate", udid, "com.apple.mobilesafari", check=False); time.sleep(2)
    for attempt in range(1, 4):
        try:
            r = subprocess.run(["xcrun", "simctl", "openurl", udid, url], capture_output=True, text=True, timeout=90)
            err = r.stderr.strip() if r.returncode else ""
        except subprocess.TimeoutExpired:
            err = "openurl did not return within 90 s"
        if not err: break
        log(f"  openurl attempt {attempt} for {url} failed: {err.splitlines()[0][:160]}")
        sh("xcrun", "simctl", "terminate", udid, "com.apple.mobilesafari", check=False); time.sleep(5)
    else:
        log(f"  FAIL could not open {url}"); return
    time.sleep(wait)
    sh("xcrun", "simctl", "io", udid, "screenshot", str(OUT / shot))

def reports():
    f = OUT / "reports.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []

def main():
    dev, runtime = pick_iphone(); udid = dev["udid"]
    log("device", dev["name"], runtime.split(".")[-1])
    sh("xcrun", "simctl", "boot", udid, check=False)
    sh("xcrun", "simctl", "bootstatus", udid, "-b")
    first = True
    for scheme in ("light", "dark"):
        sh("xcrun", "simctl", "ui", udid, "appearance", scheme); time.sleep(2)
        for key, path in PAGES.items():
            visit(udid, f"{BASE}{path}?probe=ios-{scheme}-{key}", f"ios-{key}-{scheme}.png", 25 if first else 12); first = False
    for key, path in PAGES.items():
        visit(udid, f"{BASE}nofonts/{path}?probe=ios-fallback-{key}", f"ios-{key}-fallback.png", 12)
    # Best effort: JavaScript off. The screenshots show whether it took (no theme switch in the top bar).
    sh("xcrun", "simctl", "spawn", udid, "defaults", "write", "com.apple.mobilesafari", "WebKitJavaScriptEnabled", "-bool", "NO", check=False)
    sh("xcrun", "simctl", "spawn", udid, "defaults", "write", "com.apple.mobilesafari", "JavaScriptEnabled", "-bool", "NO", check=False)
    sh("xcrun", "simctl", "terminate", udid, "com.apple.mobilesafari", check=False); time.sleep(2)
    for scheme in ("light", "dark"):
        sh("xcrun", "simctl", "ui", udid, "appearance", scheme); time.sleep(2)
        visit(udid, f"{BASE}index.html?probe=ios-nojs-{scheme}", f"ios-root-nojs-{scheme}.png", 10)
    time.sleep(2)
    got = {r.get("tag"): r for r in reports()}
    for tag in [f"ios-{m}-{k}" for m in ("light", "dark", "fallback") for k in PAGES]:
        if tag not in got: log(f"{tag}: FAIL no report from the page")
    for tag, r in sorted(got.items()):
        if "error" in r:
            log(f"{tag}: ERROR {r['error']}"); continue
        log(f"{tag}: theme={r['theme']} systemDark={r['systemDark']} meta={r['meta']} cells={r['cells']} "
            f"width={r['innerWidth']} overflow={r['scrollWidth'] > r['innerWidth']} doc={r['docHeight']} toggle={r['toggle']}")
        log(f"  fonts={r['fonts']}")
        if tag.startswith(("ios-light", "ios-dark")):
            if r["theme"] != tag.split("-")[1]: log("  FAIL theme does not follow the system")
            if r["meta"] != {"dark": "#0a0d0d", "light": "#f2f5f5"}[r["theme"]]: log(f"  FAIL theme-color {r['meta']}")
            if r["cells"] != 32: log(f"  FAIL {r['cells']} progress cells, expected 32 on a phone")
            if r["scrollWidth"] > r["innerWidth"]: log("  FAIL horizontal overflow")
            real = [f for f in r["fonts"] if "Fallback" not in f[0]]
            if not real or any(f[2] != "loaded" for f in real): log("  FAIL fonts")
        if tag.startswith("ios-fallback"):
            if any(f[2] == "error" for f in r["fonts"] if "Fallback" in f[0]): log("  FAIL a fallback face failed to load")
            # The hero must not move when the web fonts arrive. Further down, per-glyph width
            # differences rewrap a few lines on a phone; that is off screen at swap time, so it
            # is only a note unless it passes 1% of the page.
            ref = got.get("ios-dark-" + tag.split("-")[-1])
            if ref:
                if r["h1"] != ref["h1"]: log(f"  FAIL hero heading {r['h1']} without web fonts vs {ref['h1']} with them")
                d = r["docHeight"] - ref["docHeight"]; pct = 100 * abs(d) / ref["docHeight"]
                if pct > 1: log(f"  FAIL page height {r['docHeight']} without web fonts vs {ref['docHeight']} with them ({pct:.1f}%)")
                elif d: log(f"  note: page height {d:+d} px ({pct:.1f}%) without web fonts, below the hero")
    nojs = [t for t in got if t.startswith("ios-nojs")]
    log("no-JS: JavaScript was still on (probe reported), see ios-root-nojs-*.png" if nojs else "no-JS: probe silent, so JavaScript was off; see ios-root-nojs-*.png")

if __name__ == "__main__":
    try: main()
    except Exception as e: log("  FAIL ios run raised:", repr(e)[:300]); raise
    finally: (OUT / "ios.txt").write_text("\n".join(lines) + "\n")
