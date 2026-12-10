# Animated promo video of how Privoice works (landscape 1920x1080, for the Play store listing / YouTube).
# Every element is placed by window.render(t); capture.mjs steps t frame by frame in headless Chrome,
# store/video/encode.swift encodes the frames to MP4.
# Run: python3 store/promo/promo.py [play_locale ...]   (default: en-US iw-IL) -> store/promo/privoice-promo-<locale>.mp4
import json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.dirname(HERE)
sys.path.insert(0, STORE)
from render import CSS, LOGO, ic, statusbar, wave, strings, bcp47, E

FPS, SECS = 30, 33

PCSS = CSS + """
html,body{width:1920px;height:1080px;overflow:hidden;background:#3B2DB0}
#bg{position:absolute;inset:0;background:linear-gradient(135deg,#3F31C2 0%,#5E43D3 45%,#9A4BDB 100%)}
.blob{position:absolute;border-radius:50%;filter:blur(90px);opacity:.55}
.ph{position:absolute;top:70px;inset-inline-end:300px;width:470px;height:960px;border-radius:64px;background:#0B0A10;padding:12px;
 box-shadow:0 50px 120px rgba(16,6,50,.6),0 0 0 3px rgba(255,255,255,.14)}
.ph .scr{border-radius:54px;--d:1.25px}
.layer{position:absolute;inset:0}
.cap{position:absolute;inset-inline-start:170px;top:0;bottom:0;width:760px;display:flex;flex-direction:column;justify-content:center;gap:26px}
.ci{position:absolute;inset-inline-start:0;width:760px;top:50%}
.ci .n{width:76px;height:76px;border-radius:24px;background:rgba(255,255,255,.18);display:flex;align-items:center;justify-content:center;font-size:40px;font-weight:800;margin-bottom:34px}
.ci h2{font-size:76px;line-height:1.1;font-weight:800;letter-spacing:-1px}
.ci p{margin-top:24px;font-size:38px;line-height:1.35;color:rgba(255,255,255,.85);font-weight:500}
.center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.lgo{width:220px;height:220px;border-radius:58px;overflow:hidden;box-shadow:0 30px 80px rgba(16,6,50,.5)}
.lgo svg{width:100%;height:100%;display:block}
.center h1{font-size:120px;font-weight:800;letter-spacing:-2px;margin-top:44px}
.center p{font-size:46px;color:rgba(255,255,255,.88);margin-top:18px;font-weight:500}
.ripple{position:absolute;width:90px;height:90px;margin:-45px 0 0 -45px;border-radius:50%;background:rgba(255,255,255,.35);border:4px solid rgba(255,255,255,.85);z-index:20;pointer-events:none}
.notif{transition:none}
.pg{margin-top:calc(var(--d)*12);height:calc(var(--d)*6);border-radius:4px;background:#45424F;overflow:hidden}
.pg i{display:block;height:100%;background:#C5BDFF;border-radius:4px}
.tx,.big,.notif .b{unicode-bidi:plaintext}
.composer{position:absolute;left:calc(var(--d)*12);right:calc(var(--d)*12);bottom:calc(var(--d)*26);display:flex;gap:calc(var(--d)*10);align-items:center}
.composer i{flex:1;height:calc(var(--d)*46);border-radius:calc(var(--d)*23);background:#24222D}
.composer b{width:calc(var(--d)*46);height:calc(var(--d)*46);border-radius:50%;background:#5546D6}
mark{background:#7C6BFF;color:#fff;border-radius:4px;padding:0 2px}
.chipc{position:absolute;left:260px;right:260px;top:800px;display:flex;flex-wrap:wrap;justify-content:center;gap:18px}
.chipc span{padding:12px 28px;border-radius:40px;background:rgba(255,255,255,.15);font-size:34px;font-weight:600}
.shieldx{width:300px;height:300px;border-radius:50%;background:rgba(255,255,255,.12);display:flex;align-items:center;justify-content:center;
 box-shadow:0 0 0 34px rgba(255,255,255,.06),0 0 0 68px rgba(255,255,255,.03);color:#fff;font-size:150px}
"""

# Earlier messages in the chat, drawn as text-free bubbles so the scene works in every language.
# Vertical 1080x1920 (Shorts / Reels): captions on top, phone below.
VCSS = """
html.vert,html.vert body{width:1080px;height:1920px}
.vert .ph{inset-inline-end:auto;left:220px;top:640px;width:640px;height:1240px;border-radius:78px;padding:14px}
.vert .ph .scr{border-radius:66px;--d:1.7px}
.vert .cap{inset-inline-start:70px;width:940px;top:110px;bottom:auto;height:500px}
.vert .ci{width:940px;text-align:center}
.vert .ci .n{margin:0 auto 26px;width:68px;height:68px;font-size:36px}
.vert .ci h2{font-size:72px}
.vert .ci p{font-size:38px;margin-top:18px}
.vert .center h1{font-size:120px}
.vert .center p{font-size:44px;max-width:900px}
.vert #priv{padding-top:330px !important}
.vert #ptitle{font-size:100px !important}
.vert .shieldx{width:340px;height:340px;font-size:170px}
.vert .chipc{left:70px;right:70px;top:1200px}
"""
def _sk(out, widths, top=10):
    lines = "".join(f'<i style="display:block;height:calc(var(--d)*8);width:{w}%;border-radius:4px;background:{"rgba(255,255,255,.55)" if out else "#4A4756"};margin-top:calc(var(--d)*7)"></i>' for w in widths)
    side = "margin-inline-start:auto;background:#5546D6;border-start-end-radius:calc(var(--d)*4)" if out else "background:#2A2833;border-start-start-radius:calc(var(--d)*4)"
    return (f'<div style="margin:calc(var(--d)*{top}) calc(var(--d)*16) 0;width:calc(var(--d)*{200 if out else 230});border-radius:calc(var(--d)*18);'
            f'padding:calc(var(--d)*6) calc(var(--d)*14) calc(var(--d)*13);{side}">{lines}</div>')
SKEL = _sk(False, [90, 60], 20) + _sk(True, [85, 95, 40]) + _sk(False, [70]) + _sk(True, [55])

def build(lc, S, vertical=False):
    x0, x1 = lc["samples"][0], lc["samples"][1]
    query = re.sub(r"[^\w֐-׿؀-ۿ]+$", "", x1["text"].split()[0])
    chat = (f'<div class="chat"><div class="hdr">{ic("back", "flip")}<div class="av">{E(lc["chat_name"][:1])}</div>{E(lc["chat_name"])}</div>'
            + SKEL +
            f'<div class="bub" style="margin-top:calc(var(--d)*14)"><div class="pl">{ic("play")}</div><div class="wf">{wave(28, 3)}</div><span class="du">0:21</span></div>'
            f'<div class="bub" id="target"><div class="pl">{ic("play")}</div><div class="wf" id="wf">{wave(28, 11)}</div><span class="du">{E(x0["dur"])}</span></div><div class="composer"><i></i><b></b></div></div>')
    sheet = (f'<div class="sheet" id="sheet" style="z-index:5"><div class="grab"></div><div class="tt">{E(S["share"])}</div><div class="apps">'
             + "".join('<div class="app"><div class="ico"></div><div class="lb"></div></div>' for _ in range(3))
             + f'<div class="app me" id="pv"><div class="ico">{LOGO}</div><div>{E(S["share_label"])}</div></div></div></div>')
    nprog = (f'<div class="notif" id="np" style="z-index:7"><div class="ico">{LOGO}</div><div style="flex:1;min-width:0">'
             f'<div class="h"><span id="nptitle"></span><span class="an">Privoice</span></div><div class="b">{E(S["transcribing_one"])}</div>'
             f'<div class="pg"><i id="pgi"></i></div></div></div>')
    nres = (f'<div class="notif" id="nr" style="z-index:8"><div class="ico">{LOGO}</div><div style="flex:1;min-width:0">'
            f'<div class="h"><span id="nrtitle"></span><span class="an">Privoice</span></div><div class="b" id="nrtext"></div>'
            f'<div class="ac"><span>{E(S["copy"])}</span><span>{E(S["share"])}</span></div></div></div>')
    detail = (f'<div class="layer" id="detail" style="background:#121118;z-index:10">{statusbar()}<div class="tb2">{ic("back", "flip")}<span class="t">{E(lc["chat_name"])}</span>{ic("subs")}{ic("delete")}</div>'
              f'<div class="chips" style="padding:0 calc(var(--d)*16)"><span class="chip l">{ic("translate")}<span data-lang="{x0["lang"]}"></span></span>'
              f'<span class="chip v">{ic("wave")}{E(x0["dur"])}</span><span class="chip">{ic("clock")}{E(S["today_at"].replace("%1$s", "9:41"))}</span></div>'
              f'<div class="big">{E(x0["text"])}</div>'
              f'<div class="menu" id="menu"><div>{E(S["share_as_text"])}</div><div id="srt">{E(S["share_as_srt"])}</div><div>{E(S["share_as_vtt"])}</div></div>'
              f'<div class="btns"><div class="btn a">{ic("copy")}{E(S["copy"])}</div><div class="btn b" id="sharebtn">{ic("share")}{E(S["share"])}</div></div></div>')
    times = ["9:41", "8:12", "Yesterday"]
    cards = "".join(
        f'<div class="card" id="card{i}"><div class="chips"><span class="chip l" data-lang="{x["lang"]}"></span>'
        f'<span class="chip">{ic("wave")}<b style="font-weight:600">{E(x["dur"])}</b></span>'
        f'<span class="dt">{E(S["today_at"].replace("%1$s", ["9:41", "8:12", "7:30"][i]))}</span></div><div class="tx">'
        + (f'<span class="q">{E(query)}</span>{E(x["text"][len(query):])}' if i == 1 else E(x["text"])) + '</div></div>'
        for i, x in enumerate(lc["samples"]))
    lst = (f'<div class="layer" id="list" style="background:#121118;z-index:11">{statusbar()}<div class="tb">{ic("translate")}</div>'
           f'<div class="ht">{E(S["home_title"])}</div><div class="search">{ic("search")}<span id="sq" style="color:#E6E3EE"></span>'
           f'<span id="sh">{E(S["search_hint"])}</span></div>{cards}</div>')
    phone = (f'<div class="ph" id="phone"><div class="scr" id="scr">{statusbar()}{chat}<div class="dim" id="dim" style="z-index:4"></div>'
             f'{sheet}{nprog}{nres}{detail}{lst}<div class="ripple" id="rip"></div></div></div>')
    sh = lc["shots"]
    caps = [("A", "1", S["step1_title"], ""), ("B", "2", S["step2_title"], S["step2_sub"]), ("C", "3", S["step3_title"], sh["s1sub"]),
            ("D", "", sh["s3"], ""), ("E", "", sh["s3sub"], "")]
    caps_html = "".join(f'<div class="ci" id="cap{k}">' + (f'<div class="n">{n}</div>' if n else "") + f'<h2>{E(t)}</h2>'
                        + (f'<p>{E(p)}</p>' if p else "") + '</div>' for k, n, t, p in caps)
    own = lc["_bcp"].split("-")[0]
    codes = ["en", "es", "ar", "he", "ru", "fr", "de", "pt", "hi", "zh", "ja", "ko", "tr", "it", "uk", "pl", "nl", "fa", "id", "vi"]
    if own in codes: codes = [own] + [c for c in codes if c != own]
    chips = "".join(f'<span data-lang="{c}"></span>' for c in codes[:16]) + "<span>+25</span>"
    data = {"rtl": lc["dir"] == "rtl", "dur": x0["dur"], "lang": x0["lang"], "text": x0["text"], "query": query,
            "transcribing": S["transcribing"], "result": S["result_title"]}
    body = (f'<div id="bg"><div class="blob" id="b1" style="width:900px;height:900px;background:#8C7BFF"></div>'
            f'<div class="blob" id="b2" style="width:800px;height:800px;background:#D65BE0"></div></div>'
            f'<div class="center" id="intro"><div class="lgo" id="ilogo">{LOGO}</div><h1 id="ititle">Privoice</h1><p id="isub">{E(sh["s1"])} · {E(sh["s1sub"])}</p></div>'
            f'<div class="cap">{caps_html}</div>{phone}'
            f'<div class="center" id="priv" style="justify-content:flex-start;padding-top:110px"><div class="shieldx" id="shield">{ic("lock")}</div>'
            f'<h1 id="ptitle" style="font-size:96px;margin-top:60px">{E(sh["s4"])}</h1><p id="psub" style="max-width:1300px">{E(sh["s4sub"])}</p></div>'
            f'<div class="chipc" id="chips">{chips}</div>'
            f'<div class="center" id="end"><div class="lgo" id="elogo">{LOGO}</div><h1>Privoice</h1><p>{E(sh["s1"])} · {E(sh["s1sub"])}</p></div>')
    data["vertical"] = vertical
    css = PCSS + (VCSS if vertical else "")
    return (f'<!DOCTYPE html><html lang="{lc["_bcp"]}" dir="{lc["dir"]}" class="{"vert" if vertical else ""}"><head><meta charset="utf-8"><style>{css}</style></head>'
            f'<body>{body}<script>const D={json.dumps(data, ensure_ascii=False)};{JS}</script></body></html>')

JS = r"""
const L=document.documentElement.lang, dn=new Intl.DisplayNames([L],{type:'language'});
const lname=c=>{const n=dn.of(c)||c;return n.charAt(0).toLocaleUpperCase(L)+n.slice(1)};
document.querySelectorAll('[data-lang]').forEach(e=>e.textContent=lname(e.dataset.lang));
const $=id=>document.getElementById(id);
const fill=(s,a,b)=>s.replace('%1$s',a).replace('%2$s',b??'');
$('nptitle').textContent=fill(D.transcribing,lname(D.lang),D.dur);
$('nrtitle').textContent=fill(D.result,lname(D.lang)+' · '+D.dur);
const S=D.rtl?-1:1;
const cl=x=>Math.max(0,Math.min(1,x)), p=(t,a,b)=>cl((t-a)/(b-a));
const eo=x=>1-Math.pow(1-x,3), eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const bk=x=>{const c=1.70158;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const win=(t,a,b,c,d)=>Math.min(eo(p(t,a,b)),1-eo(p(t,c,d)));   // fade in a..b, out c..d
const st=(e,o,tf)=>{e.style.opacity=o;e.style.transform=tf||'none'};
const bars=[...$('wf').children], base=bars.map(b=>parseFloat(b.style.height));
const cards=[0,1,2].map(i=>$('card'+i)), q=document.querySelector('.q');
const taps=[[6.3,'target'],[8.4,'pv'],[14.0,'nr'],[16.2,'sharebtn']];
function center(id){const s=$('scr').getBoundingClientRect(),r=$(id).getBoundingClientRect();return[r.left-s.left+r.width/2,r.top-s.top+r.height/2]}
window.render=function(t){
  // background drift
  const V=D.vertical;
  $('b1').style.transform=`translate(${(V?-300:-200)+180*Math.sin(t*.35)}px,${(V?-200:-250)+120*Math.cos(t*.3)}px)`;
  $('b2').style.transform=`translate(${(V?450:1250)+160*Math.cos(t*.28)}px,${(V?1200:450)+140*Math.sin(t*.33)}px)`;
  // intro
  const io=1-eo(p(t,3.0,3.6));
  st($('ilogo'),cl(p(t,.15,.6))*io,`scale(${bk(p(t,.15,.95))*(1-.15*(1-io))})`);
  st($('ititle'),eo(p(t,.6,1.3))*io,`translateY(${40*(1-eo(p(t,.6,1.3)))}px)`);
  st($('isub'),eo(p(t,1.0,1.7))*io,`translateY(${30*(1-eo(p(t,1.0,1.7)))}px)`);
  // phone in / out
  const pin=eo(p(t,3.5,4.4)), pout=eio(p(t,23.6,24.4));
  st($('phone'),Math.min(pin,1-pout),`translateY(${(1-pin)*700}px) scale(${1-.12*pout})`);
  // captions
  const capw={A:[4.0,6.9],B:[7.1,9.3],C:[9.5,14.3],D:[14.6,18.8],E:[19.0,23.5]};
  for(const k in capw){const[a,b]=capw[k],o=win(t,a,a+.6,b,b+.4);st($('cap'+k),o,`translateY(calc(-50% + ${40*(1-eo(p(t,a,a+.6)))-30*eo(p(t,b,b+.4))}px))`)}
  // voice message plays
  const playing=t>4.8&&t<6.2;
  bars.forEach((b,i)=>b.style.height=(playing?Math.max(12,base[i]*(.55+.45*Math.abs(Math.sin(t*7+i*.7)))):base[i])+'%');
  $('target').classList.toggle('sel',t>=6.45);
  // share sheet
  const sh=eo(p(t,6.9,7.5))*(1-eio(p(t,8.9,9.4)));
  $('sheet').style.transform=`translateY(${(1-sh)*110}%)`;
  // dim behind notifications
  $('dim').style.opacity=.5*eo(p(t,9.3,9.8))*(1-p(t,14.6,15.0));
  // progress notification, then the result
  const nd=eo(p(t,9.4,9.95));
  st($('np'),nd*(1-p(t,11.7,12.0)),`translateY(${-(1-nd)*160}%)`);
  $('pgi').style.width=(100*eio(p(t,9.9,11.6)))+'%';
  const nr=p(t,11.7,12.0), nup=eio(p(t,14.5,15.0));
  st($('nr'),nr*(1-nup),`translateY(${-nup*160}%)`);
  $('nrtext').textContent=D.text.slice(0,Math.round(D.text.length*p(t,12.0,13.5)));
  // detail screen
  const dx=eo(p(t,14.6,15.3)), dout=p(t,18.9,19.5);
  st($('detail'),dx>0?1:0,`translateX(${S*(1-dx)*100}%)`);
  const m=eo(p(t,16.5,16.8))*(1-p(t,18.2,18.5));
  st($('menu'),m,`scale(${.9+.1*m})`);
  $('srt').classList.toggle('on',t>17.2&&t<18.3);
  // list screen with search
  const lx=eo(dout);
  st($('list'),lx>0?1:0,`translateX(${-S*(1-lx)*100}%)`);
  const typed=D.query.slice(0,Math.round(D.query.length*p(t,20.3,21.3)));
  $('sq').textContent=typed; $('sh').style.display=typed?'none':'';
  const f=eo(p(t,21.5,22.1));
  cards[0].style.opacity=cards[2].style.opacity=1-.75*f;
  cards[1].style.boxShadow=f?`0 0 0 ${3*f}px #8E80FF`:'none';
  q.innerHTML=f>.5?`<mark>${D.query}</mark>`:D.query;
  // tap ripples
  let r=null;for(const[a,id]of taps)if(t>=a&&t<a+.55)r=[a,id];
  if(r){const k=(t-r[0])/.55,[x,y]=center(r[1]);st($('rip'),1-k,`translate(${x}px,${y}px) scale(${.5+.9*k})`);$('rip').style.left=0;$('rip').style.top=0}
  else $('rip').style.opacity=0;
  // privacy
  const pv=eo(p(t,24.2,25.0)), pvo=1-eo(p(t,29.2,29.8));
  st($('shield'),Math.min(cl(pv*2),pvo),`scale(${bk(p(t,24.2,25.1))})`);
  st($('ptitle'),eo(p(t,24.6,25.3))*pvo,`translateY(${40*(1-eo(p(t,24.6,25.3)))}px)`);
  st($('psub'),eo(p(t,25.0,25.7))*pvo,`translateY(${30*(1-eo(p(t,25.0,25.7)))}px)`);
  [...$('chips').children].forEach((c,i)=>{const a=25.6+i*.12,o=eo(p(t,a,a+.4));st(c,o*pvo,`translateY(${30*(1-o)}px) scale(${.8+.2*bk(p(t,a,a+.5))})`)});
  // end card
  const e=eo(p(t,29.8,30.6)), eout=p(t,32.3,33);
  st($('end'),e*(1-eout),`scale(${.94+.06*e})`);
  st($('elogo'),1,`scale(${bk(p(t,29.8,30.7))})`);
};
render(0);
"""

def main(locales, vertical=False):
    import tempfile
    for code in locales:
        lc = json.load(open(os.path.join(STORE, "locales", code + ".json")))
        lc["_bcp"] = bcp47(lc["app_locale"])
        S = strings(lc["app_locale"])
        tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        page = os.path.join(tmp, "promo.html"); open(page, "w").write(build(lc, S, vertical))
        frames = os.path.join(tmp, "frames"); os.makedirs(frames)
        subprocess.run(["node", os.path.join(HERE, "capture.mjs"), page, frames, str(FPS), str(SECS)]
                       + (["1080", "1920"] if vertical else []), check=True)
        # Players without a poster (GitHub, YouTube previews) show frame 0, which is still an empty background:
        # use the finished title card (t = 2 s) as the first frame.
        shutil.copy(os.path.join(frames, f"{2 * FPS:05d}.png"), os.path.join(frames, "00000.png"))
        out = os.path.join(HERE, f"privoice-promo-{code}{'-vertical' if vertical else ''}.mp4")
        subprocess.run(["swift", os.path.join(STORE, "video", "encode.swift"), frames, str(FPS), out], check=True,
                       stderr=subprocess.DEVNULL)
        shutil.rmtree(tmp)
        print("->", out)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--vertical"]
    main(args or ["en-US", "iw-IL"], vertical="--vertical" in sys.argv)
