// Captures an HTML animation frame by frame through the Chrome DevTools Protocol.
// The page must define window.render(t) (t in seconds) that draws the frame for time t.
// Usage: node capture.mjs <page.html> <out_dir> <fps> <seconds> [width] [height]
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [page, outDir, fps, secs, W = "1920", H = "1080"] = process.argv.slice(2);
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const prof = mkdtempSync(join(tmpdir(), "promo-chrome-"));
const port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`,
  `--user-data-dir=${prof}`, `--window-size=${W},${H}`, "about:blank"], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let target;
for (let i = 0; i < 100 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === "page"); }
  catch { await sleep(100); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const waiting = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; waiting.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });

await send("Emulation.setDeviceMetricsOverride", { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
await send("Page.enable");
await send("Page.navigate", { url: "file://" + page });
for (let i = 0; i < 100; i++) {
  const r = await send("Runtime.evaluate", { expression: "document.readyState==='complete' && typeof render==='function' && document.fonts.status==='loaded'", returnByValue: true });
  if (r.result?.result?.value) break; await sleep(100);
}
const n = Math.round(+fps * +secs);
for (let f = 0; f < n; f++) {
  const r = await send("Runtime.evaluate", { expression: `render(${f / +fps})`, returnByValue: true });
  if (r.result?.exceptionDetails) { console.error(JSON.stringify(r.result.exceptionDetails)); process.exit(1); }
  const shot = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(outDir, String(f).padStart(5, "0") + ".png"), Buffer.from(shot.result.data, "base64"));
  if (f % 150 === 0) console.log(`frame ${f}/${n}`);
}
ws.close(); chrome.kill(); await sleep(300);
rmSync(prof, { recursive: true, force: true });
console.log(`captured ${n} frames`);
