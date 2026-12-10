# Renders store/graphics/icon-512.png and feature-graphic.png. Run: python3 store/graphics.py
import os, subprocess, tempfile, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import LOGO, CHROME
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graphics")
ICON = f'<!DOCTYPE html><html><body style="margin:0;width:512px;height:512px;overflow:hidden">{LOGO.replace("<svg ", "<svg width=512 height=512 ")}</body></html>'
FEAT = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{margin:0;box-sizing:border-box}body{width:1024px;height:500px;overflow:hidden;font-family:-apple-system,"SF Pro Display",system-ui,sans-serif;
background:radial-gradient(700px 500px at 10% 0%,rgba(255,255,255,.2),transparent 60%),linear-gradient(135deg,#4B3CCB,#6A47D8 50%,#A24FDC);color:#fff;display:flex;align-items:center;padding:0 90px;gap:56px}
.l{width:200px;height:200px;border-radius:52px;overflow:hidden;box-shadow:0 24px 60px rgba(20,8,60,.45);flex:none}.l svg{width:100%;height:100%;display:block}
h1{font-size:112px;font-weight:800;letter-spacing:-2px}
.v{display:flex;align-items:center;gap:18px;margin-top:22px}.v i{display:block;width:12px;border-radius:6px;background:rgba(255,255,255,.85)}
.v b{display:block;height:12px;border-radius:6px;background:rgba(255,255,255,.85)}
</style></head><body><div class="l">LOGO</div><div><h1>Privoice</h1><div class="v">
<i style="height:30px"></i><i style="height:64px"></i><i style="height:44px"></i><i style="height:80px"></i><i style="height:36px"></i>
<span style="width:18px"></span><div style="display:grid;gap:12px"><b style="width:300px"></b><b style="width:240px"></b><b style="width:160px;opacity:.6"></b></div>
</div></div></body></html>""".replace("LOGO", LOGO)
for name, html, size in [("icon-512.png", ICON, "512,512"), ("feature-graphic.png", FEAT, "1024,500")]:
    h = os.path.join(tempfile.gettempdir(), "pv_" + name + ".html"); open(h, "w").write(html)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={size}", f"--screenshot={os.path.join(D, name)}", "file://" + h],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(name)
