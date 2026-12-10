# Renders Google Play screenshots (4 per locale) from store/locales/*.json + the app's strings.xml.
# Run: python3 store/render.py [play_locale ...]     Output: store/screenshots/<play_locale>/1..4.png (1080x1920)
import json, glob, html, os, re, subprocess, sys, tempfile, concurrent.futures as cf
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "..", "app", "src", "main", "res")
OUT = os.path.join(ROOT, "screenshots")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SPEECH = "ar bg sr hr bs sl mk en es it pt fa km ru uk fr de he hi mr ur id ms ja kk ky ko nl sv no da is af pl cs sk tr az uz vi zh".split()

def strings(app_locale):
    p = os.path.join(RES, "values" + ("-" + app_locale if app_locale else ""), "strings.xml")
    s = {e.get("name"): (e.text or "").replace("\\'", "'").replace('\\"', '"') for e in ET.parse(p).getroot()}
    return s

def bcp47(app_locale):
    return {"": "en", "iw": "he", "in": "id", "nb": "nb", "zh-rCN": "zh-Hans", "zh-rTW": "zh-Hant"}.get(app_locale, app_locale)

E = html.escape
LOGO = ('<svg viewBox="0 0 108 108"><defs><linearGradient id="g" x1="0.1" y1="0" x2="0.9" y2="1">'
        '<stop offset="0" stop-color="#5B4BDB"/><stop offset="1" stop-color="#A24FDC"/></linearGradient></defs>'
        '<rect width="108" height="108" fill="url(#g)"/><g stroke="#fff" stroke-width="5.5" stroke-linecap="round" fill="none">'
        '<path d="M33,49.5L33,58.5M41,41L41,67M49,46L49,62M59,44L78,44M59,54L74,54"/><path d="M59,64L69,64" stroke-opacity=".7"/></g></svg>')
ICON = {  # Material symbols, 24x24
 "translate": "M12.87 15.07l-2.54-2.51.03-.03A17.52 17.52 0 0014.07 6H17V4h-7V2H8v2H1v2h11.17C11.5 7.92 10.44 9.75 9 11.35 8.07 10.32 7.3 9.19 6.69 8h-2c.73 1.63 1.73 3.17 2.98 4.56l-5.09 5.02L4 19l5-5 3.11 3.11.76-2.04zM18.5 10h-2L12 22h2l1.12-3h4.75L21 22h2l-4.5-12zm-2.62 7l1.62-4.33L19.12 17h-3.24z",
 "search": "M15.5 14h-.79l-.28-.27A6.47 6.47 0 0016 9.5 6.5 6.5 0 109.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z",
 "wave": "M7 18h2V6H7v12zm4 4h2V2h-2v20zm-8-8h2v-4H3v4zm12 4h2V6h-2v12zm4-8v4h2v-4h-2z",
 "back": "M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z",
 "subs": "M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zM4 12h4v2H4v-2zm10 6H4v-2h10v2zm6 0h-4v-2h4v2zm0-4H10v-2h10v2z",
 "delete": "M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z",
 "clock": "M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z",
 "copy": "M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z",
 "share": "M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92-2.92-2.92z",
 "play": "M8 5v14l11-7z",
 "lock": "M18 8h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm-6 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2zM9 8V6c0-1.66 1.34-3 3-3s3 1.34 3 3v2H9z",
 "check": "M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z",
}
def ic(name, cls=""):
    return f'<svg class="ic {cls}" viewBox="0 0 24 24"><path d="{ICON[name]}"/></svg>'

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden}
body{font-family:-apple-system,"SF Pro Text","Helvetica Neue",system-ui,sans-serif;color:#fff;
 background:radial-gradient(1200px 900px at 15% 0%,rgba(255,255,255,.18),transparent 60%),linear-gradient(160deg,#4B3CCB 0%,#6A47D8 45%,#A24FDC 100%)}
.head{position:absolute;left:80px;right:80px;top:120px;text-align:center}
.head h1{font-size:92px;line-height:1.08;font-weight:800;letter-spacing:-1.5px}
.head p{margin-top:28px;font-size:42px;line-height:1.3;color:rgba(255,255,255,.86);font-weight:500}
.phone{position:absolute;left:110px;width:860px;top:560px;height:1500px;border-radius:96px;background:#0B0A10;padding:16px;
 box-shadow:0 40px 120px rgba(20,8,60,.55),0 0 0 3px rgba(255,255,255,.12)}
.scr{position:relative;width:100%;height:100%;border-radius:82px;overflow:hidden;background:#121118;color:#E6E3EE;--d:2.39px}
.sb{position:relative;z-index:3;height:calc(var(--d)*34);display:flex;align-items:center;justify-content:space-between;padding:0 calc(var(--d)*26);font-size:calc(var(--d)*14);font-weight:600;color:#E6E3EE;direction:ltr}
.sb .r{display:flex;gap:calc(var(--d)*6);align-items:center}
.sb .r i{display:block;width:calc(var(--d)*16);height:calc(var(--d)*11);border-radius:2px;background:#E6E3EE}
.sb .r i.w{clip-path:polygon(50% 100%,0 15%,100% 15%);border-radius:0}
.sb .r i.b{width:calc(var(--d)*22);border-radius:3px}
.ic{width:1em;height:1em;fill:currentColor;flex:none}
[dir=rtl] .flip{transform:scaleX(-1)}
.tb{display:flex;align-items:center;justify-content:flex-end;height:calc(var(--d)*56);padding:0 calc(var(--d)*16);font-size:calc(var(--d)*24)}
.ht{font-size:calc(var(--d)*30);font-weight:700;padding:calc(var(--d)*28) calc(var(--d)*16) calc(var(--d)*18)}
.search{margin:0 calc(var(--d)*16);height:calc(var(--d)*56);border-radius:calc(var(--d)*28);background:#201E28;display:flex;align-items:center;gap:calc(var(--d)*16);padding:0 calc(var(--d)*18);font-size:calc(var(--d)*16);color:#B2AEC2}
.search .ic{font-size:calc(var(--d)*24)}
.card{margin:calc(var(--d)*12) calc(var(--d)*16) 0;background:#201E28;border-radius:calc(var(--d)*22);padding:calc(var(--d)*16) calc(var(--d)*18)}
.chips{display:flex;align-items:center;gap:calc(var(--d)*8);font-size:calc(var(--d)*13);font-weight:600}
.chip{display:flex;align-items:center;gap:calc(var(--d)*5);height:calc(var(--d)*25);padding:0 calc(var(--d)*11);border-radius:calc(var(--d)*13);background:#2A2833;color:#B2AEC2}
.chip.l{background:#4A3BD0;color:#E6E1FF}
.chip.v{background:#3F2D73;color:#E9DDFF}
.chip .ic{font-size:calc(var(--d)*14)}
.chips .dt{margin-inline-start:auto;color:#B2AEC2;font-weight:500}
.card .tx{margin-top:calc(var(--d)*12);font-size:calc(var(--d)*15.5);line-height:1.45;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.tb2{display:flex;align-items:center;gap:calc(var(--d)*22);height:calc(var(--d)*60);padding:0 calc(var(--d)*18);font-size:calc(var(--d)*24)}
.tb2 .t{flex:1;font-size:calc(var(--d)*20);font-weight:500}
.big{margin:calc(var(--d)*16);background:#201E28;border-radius:calc(var(--d)*24);padding:calc(var(--d)*22);font-size:calc(var(--d)*19);line-height:1.6}
.btns{position:absolute;left:0;right:0;bottom:0;padding:calc(var(--d)*16) calc(var(--d)*16) calc(var(--d)*34);background:#1B1A22;display:flex;gap:calc(var(--d)*12)}
.btn{flex:1;height:calc(var(--d)*56);border-radius:calc(var(--d)*28);display:flex;align-items:center;justify-content:center;gap:calc(var(--d)*10);font-size:calc(var(--d)*17);font-weight:600}
.btn .ic{font-size:calc(var(--d)*22)}
.btn.a{background:#4A2E7A;color:#F0E6FF}.btn.b{background:#C5BDFF;color:#2A1A9E}
.menu{position:absolute;bottom:calc(var(--d)*112);inset-inline-end:calc(var(--d)*16);width:calc(var(--d)*230);background:#2A2833;border-radius:calc(var(--d)*16);padding:calc(var(--d)*8) 0;box-shadow:0 20px 50px rgba(0,0,0,.5)}
.menu div{height:calc(var(--d)*48);display:flex;align-items:center;padding:0 calc(var(--d)*18);font-size:calc(var(--d)*16)}
.menu div.on{background:#3A3746}
/* chat */
.chat{position:absolute;inset:0;background:#15141B}
.chat .hdr{display:flex;align-items:center;gap:calc(var(--d)*14);padding:calc(var(--d)*8) calc(var(--d)*16);background:#1D1C24;margin-top:calc(var(--d)*34);font-size:calc(var(--d)*18);font-weight:600}
.av{width:calc(var(--d)*40);height:calc(var(--d)*40);border-radius:50%;background:linear-gradient(135deg,#F0A35E,#E2577A);display:flex;align-items:center;justify-content:center;font-size:calc(var(--d)*18);font-weight:700;color:#fff}
.bub{margin:calc(var(--d)*18) calc(var(--d)*16) 0;width:calc(var(--d)*270);background:#2A2833;border-radius:calc(var(--d)*18);border-start-start-radius:calc(var(--d)*4);padding:calc(var(--d)*12) calc(var(--d)*14);display:flex;align-items:center;gap:calc(var(--d)*12)}
.bub.sel{outline:calc(var(--d)*2) solid #8E80FF;background:#33304A}
.pl{width:calc(var(--d)*38);height:calc(var(--d)*38);border-radius:50%;background:#8E80FF;display:flex;align-items:center;justify-content:center;font-size:calc(var(--d)*22);color:#fff}
.wf{flex:1;display:flex;align-items:center;gap:calc(var(--d)*2.6);height:calc(var(--d)*30)}
.wf i{display:block;width:calc(var(--d)*3);border-radius:2px;background:#B2AEC2}
.bub .du{font-size:calc(var(--d)*12);color:#B2AEC2}
.sheet{position:absolute;left:0;right:0;bottom:0;background:#24222D;border-radius:calc(var(--d)*28) calc(var(--d)*28) 0 0;padding:calc(var(--d)*14) calc(var(--d)*18) calc(var(--d)*110)}
.grab{width:calc(var(--d)*36);height:calc(var(--d)*4);border-radius:2px;background:#5F5C6E;margin:0 auto calc(var(--d)*18)}
.sheet .tt{font-size:calc(var(--d)*18);font-weight:600;margin-bottom:calc(var(--d)*22);text-align:center}
.apps{display:flex;justify-content:space-around}
.app{width:calc(var(--d)*72);display:flex;flex-direction:column;align-items:center;gap:calc(var(--d)*8);font-size:calc(var(--d)*13);text-align:center}
.app .ico{width:calc(var(--d)*56);height:calc(var(--d)*56);border-radius:calc(var(--d)*16);overflow:hidden;background:#3A3746}
.app .ico svg{width:100%;height:100%;display:block}
.app .lb{width:calc(var(--d)*44);height:calc(var(--d)*8);border-radius:4px;background:#3A3746;margin-top:calc(var(--d)*6)}
.app.me .ico{box-shadow:0 0 0 calc(var(--d)*3) #C5BDFF}
.notif{z-index:4;position:absolute;left:calc(var(--d)*10);right:calc(var(--d)*10);top:calc(var(--d)*42);background:#2C2A36;border-radius:calc(var(--d)*26);padding:calc(var(--d)*16);display:flex;gap:calc(var(--d)*14);box-shadow:0 24px 60px rgba(0,0,0,.6)}
.notif .ico{width:calc(var(--d)*40);height:calc(var(--d)*40);border-radius:50%;overflow:hidden;flex:none}
.notif .ico svg{width:100%;height:100%}
.notif .h{font-size:calc(var(--d)*14);font-weight:700;display:flex;gap:calc(var(--d)*8);align-items:baseline}
.notif .h .an{font-weight:400;color:#B2AEC2;font-size:calc(var(--d)*12)}
.notif .b{margin-top:calc(var(--d)*4);font-size:calc(var(--d)*14.5);line-height:1.4;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;color:#DAD6E6}
.notif .ac{display:flex;gap:calc(var(--d)*22);margin-top:calc(var(--d)*12);font-size:calc(var(--d)*14);font-weight:600;color:#C5BDFF}
/* privacy */
.hero{position:absolute;left:0;right:0;top:640px;display:flex;justify-content:center}
.shield{width:420px;height:420px;border-radius:50%;background:rgba(255,255,255,.12);display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 40px rgba(255,255,255,.06),0 0 0 80px rgba(255,255,255,.035)}
.shield .in{width:250px;height:250px;border-radius:64px;overflow:hidden;box-shadow:0 30px 80px rgba(20,8,60,.5);position:relative}
.shield .in svg{width:100%;height:100%;display:block}
.shield .lk{position:absolute;right:-6px;bottom:-6px;width:96px;height:96px;border-radius:50%;background:#fff;color:#5546D6;display:flex;align-items:center;justify-content:center;font-size:58px}
.cloud{position:absolute;left:70px;right:70px;top:1270px;display:flex;flex-wrap:wrap;justify-content:center;gap:18px}
.cloud span{padding:12px 26px;border-radius:40px;background:rgba(255,255,255,.14);font-size:34px;font-weight:600;color:#fff}
.cloud span.me{background:#fff;color:#4B3CCB}
"""

def page(lc, body, extra_css=""):
    return (f'<!DOCTYPE html><html lang="{lc["_bcp"]}" dir="{lc["dir"]}"><head><meta charset="utf-8"><style>{CSS}{extra_css}</style></head>'
            f'<body>{body}<script>{JS}</script></body></html>')

JS = r"""
const L=document.documentElement.lang;const dn=new Intl.DisplayNames([L],{type:'language'});
document.querySelectorAll('[data-lang]').forEach(e=>{let n=dn.of(e.dataset.lang)||e.dataset.lang;e.textContent=n.charAt(0).toLocaleUpperCase(L)+n.slice(1)});
"""

def statusbar():
    return '<div class="sb"><span>9:41</span><span class="r"><i class="w"></i><i></i><i class="b"></i></span></div>'

def fmt(s, *a):
    for i, v in enumerate(a, 1):
        s = s.replace(f"%{i}$s", v).replace(f"%{i}$d", v)
    return s

def head(lc, n):
    return f'<div class="head"><h1>{E(lc["shots"]["s%d" % n])}</h1><p>{E(lc["shots"]["s%dsub" % n])}</p></div>'

def shot1(lc, S):
    times = ["16:35", "12:08", "09:14"]
    cards = "".join(
        f'<div class="card"><div class="chips"><span class="chip l" data-lang="{x["lang"]}"></span>'
        f'<span class="chip">{ic("wave")}<b style="font-weight:600">{E(x["dur"])}</b></span>'
        f'<span class="dt">{E(fmt(S["today_at"], times[i]))}</span></div><div class="tx">{E(x["text"])}</div></div>'
        for i, x in enumerate(lc["samples"]))
    scr = (f'{statusbar()}<div class="tb">{ic("translate")}</div><div class="ht">{E(S["home_title"])}</div>'
           f'<div class="search">{ic("search")}<span>{E(S["search_hint"])}</span></div>{cards}')
    return page(lc, head(lc, 1) + f'<div class="phone"><div class="scr">{scr}</div></div>')

def wave(n=34, seed=7):
    import random
    r = random.Random(seed)
    return "".join(f'<i style="height:{int(18 + 82 * abs(r.gauss(0.45, 0.25))) % 100 + 8}%"></i>' for _ in range(n))

def shot2(lc, S):
    x = lc["samples"][0]
    name = lc["chat_name"]
    lang_title = fmt(S["result_title"], '<span data-lang="%s"></span> · %s' % (x["lang"], E(x["dur"])))
    chat = (f'<div class="chat"><div class="hdr">{ic("back", "flip")}<div class="av">{E(name[:1])}</div>{E(name)}</div>'
            f'<div class="bub" style="margin-top:calc(var(--d)*92)"><div class="pl">{ic("play")}</div><div class="wf">{wave(28, 3)}</div><span class="du">0:21</span></div>'
            f'<div class="bub sel"><div class="pl">{ic("play")}</div><div class="wf">{wave(28, 11)}</div><span class="du">{E(x["dur"])}</span></div></div>'
            f'<div class="sheet"><div class="grab"></div><div class="tt">{E(S["share"])}</div><div class="apps">'
            + "".join('<div class="app"><div class="ico"></div><div class="lb"></div></div>' for _ in range(3))
            + f'<div class="app me"><div class="ico">{LOGO}</div><div>{E(S["share_label"])}</div></div></div></div>')
    notif = (f'<div class="notif"><div class="ico">{LOGO}</div><div style="flex:1;min-width:0">'
             f'<div class="h"><span>{lang_title}</span><span class="an">Privoice</span></div><div class="b">{E(x["text"])}</div>'
             f'<div class="ac"><span>{E(S["copy"])}</span><span>{E(S["share"])}</span></div></div></div>')
    return page(lc, head(lc, 2) + f'<div class="phone"><div class="scr">{chat}{statusbar()}{notif}</div></div>')

def shot3(lc, S):
    x = lc["samples"][0]
    scr = (f'{statusbar()}<div class="tb2">{ic("back", "flip")}<span class="t">{E(lc["chat_name"])}</span>{ic("subs")}{ic("delete")}</div>'
           f'<div class="chips" style="padding:0 calc(var(--d)*16)"><span class="chip l">{ic("translate")}<span data-lang="{x["lang"]}"></span></span>'
           f'<span class="chip v">{ic("wave")}{E(x["dur"])}</span><span class="chip">{ic("clock")}{E(fmt(S["today_at"], "16:35"))}</span></div>'
           f'<div class="big">{E(x["text"])}</div>'
           f'<div class="menu"><div>{E(S["share_as_text"])}</div><div class="on">{E(S["share_as_srt"])}</div><div>{E(S["share_as_vtt"])}</div></div>'
           f'<div class="btns"><div class="btn a">{ic("copy")}{E(S["copy"])}</div><div class="btn b">{ic("share")}{E(S["share"])}</div></div>')
    return page(lc, head(lc, 3) + f'<div class="phone"><div class="scr">{scr}</div></div>')

def shot4(lc, S):
    own = lc["_bcp"].split("-")[0]
    codes = ["en", "es", "ar", "he", "ru", "fr", "de", "pt", "hi", "zh", "ja", "ko", "tr", "it", "uk", "pl", "nl", "fa", "id", "vi"]
    if own in SPEECH and own not in codes[:6]:
        codes = [own] + [c for c in codes if c != own]
    codes = codes[:18]
    chips = "".join(f'<span class="{"me" if c == own else ""}" data-lang="{c}"></span>' for c in codes)
    body = (head(lc, 4) + f'<div class="hero"><div class="shield"><div class="in">{LOGO}<div class="lk">{ic("lock")}</div></div></div></div>'
            f'<div class="cloud">{chips}<span>+20</span></div>')
    return page(lc, body)

def render(path):
    lc = json.load(open(path))
    lc["_bcp"] = bcp47(lc["app_locale"])
    S = strings(lc["app_locale"])
    d = os.path.join(OUT, lc["play_locale"]); os.makedirs(d, exist_ok=True)
    jobs = []
    for i, f in enumerate([shot1, shot2, shot3, shot4], 1):
        h = os.path.join(tempfile.gettempdir(), f"pv_{lc['play_locale']}_{i}.html")
        open(h, "w").write(f(lc, S))
        jobs.append((h, os.path.join(d, f"{i}.png")))
    for h, png in jobs:
        for attempt in range(3):  # parallel headless Chromes need their own profile; retry if one gets killed
            with tempfile.TemporaryDirectory() as prof:
                r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                    f"--user-data-dir={prof}", "--window-size=1080,1920", f"--screenshot={png}",
                                    "--virtual-time-budget=1500", "file://" + h],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if r.returncode == 0 and os.path.exists(png):
                break
        else:
            raise RuntimeError("render failed: " + png)
    return lc["play_locale"]

if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(ROOT, "locales", "*.json")))
    if sys.argv[1:]:
        files = [f for f in files if os.path.basename(f)[:-5] in sys.argv[1:]]
    with cf.ThreadPoolExecutor(4) as ex:
        for r in ex.map(render, files):
            print("rendered", r)
