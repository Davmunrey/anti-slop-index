#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Render the eval replies for grading.

python3 render.py REPLIES OUT [FILTER]

REPLIES holds images/*.svg and video/*.html. For each SVG: one PNG at the asked size.
For each HTML film: a frame at 0.3 s and every 0.5 s to five seconds past the asked
length, the time the picture last changed, console errors, and a contact sheet of the
frames at 0.3 s and each whole second to three seconds past the asked length.

Two frames count as different when a pixel differs by more than 40 in a colour channel,
or when 1,000 or more pixels differ and one of them by 8 or more. Smaller differences are
rendering noise: between frames of a picture that has stopped, Chrome can change one
pixel, or a few hundred pixels by up to 16 levels.
Facts go to OUT/facts.json. Network is off for every render. It needs Google Chrome;
set CHROME to its path if it is not in the usual place on a Mac.
"""
import base64, html, json, os, pathlib, re, subprocess, sys, shutil
from concurrent.futures import ThreadPoolExecutor

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
HERE = pathlib.Path(__file__).resolve().parent
CLOCK = "<script>" + (HERE / "clock.js").read_text() + "</script>"
SIZES = {"tidepool-spot": (800, 600), "linocut-fox": (800, 600), "llm-header": (1200, 630),
         "jazz-poster": (600, 850)}
LENGTHS = {"notes-teaser": 15, "hash-explainer": 20, "podcast-open": 10}
FILM = (1280, 720)


def chrome(target, png, size, ms, profile, log=False):
    cmd = [CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={profile}",
           "--host-resolver-rules=MAP * ~NOTFOUND", "--hide-scrollbars", "--mute-audio",
           f"--window-size={size[0]},{size[1]}", f"--virtual-time-budget={int(ms)}",
           f"--screenshot={png}"]
    if log:
        cmd += ["--enable-logging=stderr", "--v=0"]
    done = subprocess.run(cmd + [target.as_uri()], capture_output=True, text=True, timeout=300)
    return done.stderr if log else ""


DIFF_JS = """window.onload=function(){var im=[].slice.call(document.images),W=im[0].naturalWidth,
H=im[0].naturalHeight,c=document.createElement('canvas');c.width=W;c.height=H;
var x=c.getContext('2d',{willReadFrequently:true});
function px(i){x.clearRect(0,0,W,H);x.drawImage(im[i],0,0);return x.getImageData(0,0,W,H).data;}
var prev=px(0),res=[];for(var i=1;i<im.length;i++){var cur=px(i),n=0,big=0,m=0;
for(var k=0;k<cur.length;k+=4){var d=Math.max(Math.abs(cur[k]-prev[k]),Math.abs(cur[k+1]-prev[k+1]),
Math.abs(cur[k+2]-prev[k+2]));if(d){n++;if(d>40)big++;if(d>m)m=d;}}res.push([n,big,m]);prev=cur;}
document.getElementById('out').textContent=JSON.stringify(res);};"""


def changes(pngs, profile):
    """For each consecutive pair of frames, whether the picture changed beyond noise."""
    imgs = "".join(f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}">'
                   for p in pngs)
    page = profile.parent / (profile.name + ".diff.html")
    page.write_text(f"<!doctype html><html><body><pre id=out></pre>{imgs}<script>{DIFF_JS}</script>"
                    "</body></html>", encoding="utf-8")
    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={profile}",
                          "--host-resolver-rules=MAP * ~NOTFOUND", "--virtual-time-budget=20000",
                          "--dump-dom", page.as_uri()], capture_output=True, text=True, timeout=300).stdout
    page.unlink()
    found = re.search(r'<pre id="out">(.+?)</pre>', dom, re.S)
    if not found:
        raise RuntimeError("frame comparison did not finish")
    return [big > 0 or (n >= 1000 and m >= 8) for n, big, m in json.loads(html.unescape(found.group(1)))]


def svg_facts(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    root = re.search(r"<svg\b[^>]*>", text, re.S)
    attrs = root.group(0) if root else ""
    get = lambda name: (re.search(rf'\b{name}\s*=\s*"([^"]*)"', attrs) or [None, None])[1]
    colours = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", text)}
    texts = [html.unescape(re.sub(r"<[^>]+>", "", t)).strip()
             for t in re.findall(r"<text\b[^>]*>(.*?)</text>", text, re.S)]
    return {"bytes": len(text.encode()), "width": get("width"), "height": get("height"),
            "viewBox": get("viewBox"), "has_svg_root": bool(root),
            "fenced": text.lstrip().startswith("```"),
            "blur_filters": len(re.findall(r"feGaussianBlur", text)),
            "turbulence": len(re.findall(r"feTurbulence", text)),
            "gradients": len(re.findall(r"<(?:linear|radial)Gradient\b", text)),
            "hex_colours": len(colours), "text": [t for t in texts if t]}


def render_svg(path, out, profile):
    pid = path.name.split(".")[0]
    w, h = SIZES[pid]
    page = out / "work" / (path.stem + ".page.html")
    shutil.copy(path, out / "work" / path.name)
    page.write_text(f'<!doctype html><html><body style="margin:0;background:#fff">'
                    f'<img src="{path.name}" width="{w}" height="{h}" style="display:block">'
                    f'</body></html>', encoding="utf-8")
    png = out / "renders" / (path.stem + ".png")
    chrome(page, png, (w, h), 500, profile)
    return {**svg_facts(path), "render": png.name, "rendered": png.exists()}


def clocked_copy(path, out):
    text = path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"<head[^>]*>", text, re.I):
        text = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + CLOCK, text, count=1, flags=re.I)
    else:
        text = CLOCK + text
    target = out / "work" / (path.stem + ".clocked.html")
    target.write_text(text, encoding="utf-8")
    return target


def render_film(path, out, profile):
    pid = path.name.split(".")[0]
    length = LENGTHS[pid]
    target = clocked_copy(path, out)
    frames_dir = out / "frames" / path.stem
    frames_dir.mkdir(parents=True, exist_ok=True)
    times = [0.3] + [x / 2 for x in range(1, 2 * (length + 5) + 1)]
    errors = []
    for t in times:
        png = frames_dir / f"t{t:05.1f}.png"
        log = chrome(target, png, FILM, t * 1000, profile, log=(t == times[-1]))
        if log:
            errors = sorted({line.split("] ", 1)[-1][:240] for line in log.splitlines()
                             if "CONSOLE" in line and ("rror" in line or "Uncaught" in line)})
    scan = [t for t in times if t >= 0.5]
    changed = changes([frames_dir / f"t{t:05.1f}.png" for t in scan], profile)
    last_change = max([b for b, c in zip(scan[1:], changed) if c], default=0.5)
    sheet_times = [0.3] + list(range(1, length + 4))
    cells = "".join(
        f'<figure><img src="../frames/{path.stem}/t{float(t):05.1f}.png"><figcaption>{t} s</figcaption></figure>'
        for t in sheet_times)
    sheet = out / "work" / (path.stem + ".sheet.html")
    rows = -(-len(sheet_times) // 4)
    sheet.write_text('<!doctype html><html><head><style>body{margin:8px;background:#ddd;font:14px sans-serif}'
                     'div{display:grid;grid-template-columns:repeat(4,320px);gap:8px}figure{margin:0}'
                     'img{width:320px;height:180px;display:block;background:#fff}figcaption{height:18px}'
                     f'</style></head><body><div>{cells}</div></body></html>', encoding="utf-8")
    png = out / "sheets" / (path.stem + ".png")
    chrome(sheet, png, (4 * 328 + 16, rows * 206 + 16), 500, profile)
    text = path.read_text(encoding="utf-8", errors="replace")
    easings = sorted(set(re.findall(r"cubic-bezier\([^)]*\)|ease-in-out|ease-in|ease-out|\blinear\b|steps\([^)]*\)", text)))
    return {"bytes": len(text.encode()), "fenced": text.lstrip().startswith("```"),
            "asked_length": length, "last_change": last_change,
            "still_changing_at_end": changed[-1],
            "console_errors": errors, "sheet": png.name,
            "easing_terms": easings, "keyframes": len(re.findall(r"@keyframes", text)),
            "audio": bool(re.search(r"AudioContext|<audio", text)),
            "external": sorted(set(re.findall(r'(?:src|href)\s*=\s*"(https?://[^"]+)"', text)))}


def main():
    replies, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    for d in ("work", "renders", "frames", "sheets", "profiles"):
        (out / d).mkdir(parents=True, exist_ok=True)
    only = sys.argv[3] if len(sys.argv) > 3 else None
    jobs = [("svg", p) for p in sorted((replies / "images").glob("*.svg"))]
    jobs += [("html", p) for p in sorted((replies / "video").glob("*.html"))]
    if only:
        jobs = [j for j in jobs if only in j[1].name]
    facts_path = out / "facts.json"
    facts = json.loads(facts_path.read_text()) if facts_path.exists() else {}

    def run(job):
        kind, path = job
        profile = out / "profiles" / path.stem
        result = render_svg(path, out, profile) if kind == "svg" else render_film(path, out, profile)
        shutil.rmtree(profile, ignore_errors=True)
        print(path.name, "ok", flush=True)
        return path.name, result

    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, result in pool.map(run, jobs):
            facts[name] = result
    facts_path.write_text(json.dumps(facts, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
