# Renders an animated explainer of Privoice's foreground services (for the Play Console FGS declaration).
# Not a screen recording: keyframes are drawn with the store renderer's UI, then cross-faded into frames.
# Run: python3 store/video/video.py  ->  store/video/privoice-fgs-demo.mp4 (720x1280, 30 fps)
import os, re, sys, subprocess, tempfile, shutil, json
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from render import CSS, LOGO, ic, statusbar, wave, fmt, strings, E, CHROME

W, H, FPS = 720, 1280, 30
S = strings("")
SAMPLE = json.load(open(os.path.join(HERE, "..", "locales", "en-US.json")))["samples"][0]
LANG = "English"

VCSS = CSS + f"""
html,body{{width:{W}px;height:{H}px;background:#121118}}
.scr{{width:{W}px;height:{H}px;border-radius:0;--d:2px}}
.cap{{position:absolute;left:0;right:0;bottom:0;padding:34px 40px 52px;background:linear-gradient(transparent,rgba(8,6,20,.92) 30%);font-size:30px;line-height:1.35;font-weight:600;color:#fff;z-index:9}}
.cap small{{display:block;font-size:22px;font-weight:600;color:#C5BDFF;letter-spacing:1px;text-transform:uppercase;margin-bottom:8px}}
.dim{{position:absolute;inset:0;background:rgba(0,0,0,.45);z-index:3}}
.notif .pg{{margin-top:12px;height:8px;border-radius:4px;background:#45424F;overflow:hidden}}
.notif .pg i{{display:block;height:100%;background:#C5BDFF;border-radius:4px}}
.card2{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;text-align:center;padding:60px;
 background:radial-gradient(700px 600px at 20% 0%,rgba(255,255,255,.18),transparent 60%),linear-gradient(160deg,#4B3CCB,#6A47D8 45%,#A24FDC)}}
.card2 .lg{{width:200px;height:200px;border-radius:52px;overflow:hidden;box-shadow:0 24px 60px rgba(20,8,60,.5)}}
.card2 .lg svg{{width:100%;height:100%;display:block}}
.card2 h1{{font-size:76px;font-weight:800;color:#fff}} .card2 p{{font-size:34px;line-height:1.4;color:rgba(255,255,255,.9);font-weight:500}}
.card2 code{{font-family:ui-monospace,Menlo,monospace;font-size:26px;background:rgba(255,255,255,.16);padding:8px 18px;border-radius:12px;color:#fff}}
"""

def html(body):
    return f'<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8"><style>{VCSS}</style></head><body>{body}</body></html>'

def cap(step, text):
    return f'<div class="cap"><small>{E(step)}</small>{E(text)}</div>'

def chat(sel=False, sheet=False):
    name = SAMPLE and "Dana"
    c = (f'<div class="chat"><div class="hdr">{ic("back")}<div class="av">D</div>{name}</div>'
         f'<div class="bub" style="margin-top:calc(var(--d)*20)"><div class="pl">{ic("play")}</div><div class="wf">{wave(28, 3)}</div><span class="du">0:21</span></div>'
         f'<div class="bub tgt{" sel" if sel else ""}"><div class="pl">{ic("play")}</div><div class="wf">{wave(28, 11)}</div><span class="du">{SAMPLE["dur"]}</span></div></div>')
    if sheet:
        c += (f'<div class="sheet" style="z-index:5"><div class="grab"></div><div class="tt">{E(S["share"])}</div><div class="apps">'
              + "".join('<div class="app"><div class="ico"></div><div class="lb"></div></div>' for _ in range(3))
              + f'<div class="app me"><div class="ico">{LOGO}</div><div>{E(S["share_label"])}</div></div></div></div>')
    return c

def notif(title, body, pct=None, actions=False):
    pg = f'<div class="pg"><i style="width:{pct}%"></i></div>' if pct is not None else ""
    ac = f'<div class="ac"><span>{E(S["copy"])}</span><span>{E(S["share"])}</span></div>' if actions else ""
    return (f'<div class="notif" style="z-index:6"><div class="ico">{LOGO}</div><div style="flex:1;min-width:0">'
            f'<div class="h"><span>{title}</span><span class="an">Privoice</span></div><div class="b">{body}</div>{pg}{ac}</div></div>')

def screen(inner):
    return html(f'<div class="scr">{statusbar()}{inner}</div>')

def detail():
    return (f'<div class="tb2">{ic("back")}<span class="t">Dana</span>{ic("subs")}{ic("delete")}</div>'
            f'<div class="chips" style="padding:0 calc(var(--d)*16)"><span class="chip l">{ic("translate")}{LANG}</span>'
            f'<span class="chip v">{ic("wave")}{SAMPLE["dur"]}</span><span class="chip">{ic("clock")}{E(fmt(S["today_at"], "9:41"))}</span></div>'
            f'<div class="big">{E(SAMPLE["text"])}</div>'
            f'<div class="btns" style="bottom:200px;background:none"><div class="btn a">{ic("copy")}{E(S["copy"])}</div><div class="btn b">{ic("share")}{E(S["share"])}</div></div>')

DL = fmt(S["downloading_model"], LANG)
TR = fmt(S["transcribing"], LANG, SAMPLE["dur"])
RES = fmt(S["result_title"], f"{LANG} · {SAMPLE['dur']}")
C_DL = "dataSync: the speech model for this language (about 35 MB) is downloaded once. Started by the user's share; stops when done."
C_TR = "mediaProcessing: the recording is decoded and transcribed on the device, with an ongoing progress notification."

KEYS = {
 "title": html('<div class="card2"><div class="lg">' + LOGO + '</div><h1>Privoice</h1><p>How the app uses foreground services</p>'
               '<code>mediaProcessing · dataSync</code></div>'),
 "chat": screen(chat() + cap("Step 1", "The user opens a voice message and taps Share.")),
 "sheet": screen(chat(sel=True, sheet=True) + cap("Step 2", "The user chooses Privoice (“Transcribe”) in the share sheet.")),
 **{f"dl{p}": screen(chat(sel=True) + '<div class="dim"></div>' + notif(E(DL), E(fmt(S["downloading_pct"], str(p)).replace("%%", "%")), p) + cap("Step 3 · Foreground service", C_DL))
    for p in (0, 20, 45, 70, 90, 100)},
 **{f"tr{p}": screen(chat(sel=True) + '<div class="dim"></div>' + notif(E(TR), E(S["transcribing_one"]), p) + cap("Step 4 · Foreground service", C_TR))
    for p in (0, 30, 60, 85, 100)},
 "done": screen(chat(sel=True) + '<div class="dim"></div>' + notif(E(RES), E(SAMPLE["text"]), None, True)
                + cap("Step 5", "Done: the service stops, and the transcript arrives as a notification.")),
 "detail": screen(detail() + cap("Step 6", "Tapping it opens the transcript. Copy, share or export subtitles.")),
 "end": html('<div class="card2"><div class="lg">' + LOGO + '</div><h1>Privoice</h1><p>Audio is processed on the device<br>and never uploaded.</p>'
             '<p style="font-size:28px">apps.elimeshi.top/privoice</p></div>'),
}
# (key, hold seconds, crossfade-in seconds, CSS selector of the element tapped at the end of the hold)
TIMELINE = [("title", 3, 0, None), ("chat", 2.5, .5, ".bub.tgt"), ("sheet", 3, .4, ".app.me .ico"),
            ("dl0", .8, .4, None), ("dl20", .6, .3, None), ("dl45", .6, .3, None), ("dl70", .6, .3, None), ("dl90", .6, .3, None), ("dl100", 1.2, .3, None),
            ("tr0", .8, .4, None), ("tr30", .7, .3, None), ("tr60", .7, .3, None), ("tr85", .7, .3, None), ("tr100", 1, .3, None),
            ("done", 3.5, .4, ".notif"), ("detail", 4, .5, None), ("end", 3.5, .5, None)]
# Captions stay on screen across the progress frames, so give the reader time to read them:
TIMELINE = [(k, h + (1.5 if k in ("dl0", "tr0") else 0), f, t) for k, h, f, t in TIMELINE]

def center(doc, sel):
    """Centre of the element matching sel, measured in the same headless Chrome layout used for the frames."""
    probe = doc.replace("</body>", "<script>const r=document.querySelector(%r).getBoundingClientRect();"
                        "document.title='C'+Math.round(r.x+r.width/2)+','+Math.round(r.y+r.height/2)</script></body>" % sel)
    with tempfile.TemporaryDirectory() as prof:
        h = os.path.join(prof, "p.html"); open(h, "w").write(probe)
        out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", f"--window-size={W},{H}",
                              "--dump-dom", "file://" + h], capture_output=True, text=True, check=True).stdout
    x, y = re.search(r"<title>C(-?\d+),(-?\d+)</title>", out).groups()
    return int(x), int(y)

def shoot(name, doc, tmp):
    h = os.path.join(tmp, name + ".html"); png = os.path.join(tmp, name + ".png")
    open(h, "w").write(doc)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--user-data-dir={prof}", f"--window-size={W},{H}", f"--screenshot={png}", "file://" + h],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return Image.open(png).convert("RGB")

def tap(img, xy, k):  # ripple: k in 0..1
    im = img.copy(); d = ImageDraw.Draw(im, "RGBA"); x, y = xy
    r = 26 + 34 * k
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(110 * (1 - k))), outline=(255, 255, 255, int(220 * (1 - k))), width=4)
    d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(255, 255, 255, 150))
    return im

def main():
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    frames = os.path.join(tmp, "frames"); os.makedirs(frames)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        imgs = dict(zip(KEYS, ex.map(lambda k: shoot(k, KEYS[k], tmp), KEYS)))
        taps = {k: center(KEYS[k], t) for k, _, _, t in TIMELINE if t}
    print("tap points:", taps)
    n, prev = 0, None
    def emit(im):
        nonlocal n; im.save(os.path.join(frames, f"{n:05d}.png"), compress_level=1); n += 1
    for key, hold, fade, tp in TIMELINE:
        cur = imgs[key]
        for i in range(int(fade * FPS)):
            emit(Image.blend(prev, cur, (i + 1) / (fade * FPS)))
        hf = int(hold * FPS)
        for i in range(hf):
            if tp and i >= hf - 18:
                emit(tap(cur, taps[key], (i - (hf - 18)) / 18))
            else:
                emit(cur)
        prev = cur
    out = os.path.join(HERE, "privoice-fgs-demo.mp4")
    subprocess.run(["swift", os.path.join(HERE, "encode.swift"), frames, str(FPS), out], check=True)
    shutil.rmtree(tmp)
    print(f"{n} frames, {n / FPS:.1f}s -> {out}")

if __name__ == "__main__":
    main()
