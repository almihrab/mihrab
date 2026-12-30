// قياسٌ مؤقّت [T934]. node num3.mjs <chrome> <tag> : حقل العدد بلغة النظام، ومع lang=en وميزة Blink
import { spawn } from "node:child_process"; import { mkdtempSync, writeFileSync, mkdirSync } from "node:fs"; import { tmpdir } from "node:os"; import { join } from "node:path";
const [exe, tag] = process.argv.slice(2), sleep = ms => new Promise(r => setTimeout(r, ms)); mkdirSync("out", { recursive: true });
let port = 9700 + (process.pid % 200);
for (const [feat, lang] of (process.argv[4]||"").split(";").map(x=>x.split(":")).map(([f,l])=>[+f,l])) { port++;
  const name = `${tag} feat=${feat} lang=${lang || "-"}`;
  const ch = spawn(exe, ["--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run", "--lang=ar", ...(feat ? ["--enable-blink-features=LangAttributeAwareFormControlUI"] : []), `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "n-"))}`, "about:blank"], { stdio: "ignore" });
  let t; for (let i = 0; i < 80 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(x => x.type === "page"); } catch { } await sleep(300); }
  if (!t) { console.log(name, "BAD no page"); ch.kill(); continue; }
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const P = {}; ws.onmessage = e => { const m = JSON.parse(e.data); P[m.id]?.(m); };
  const cmd = (method, params = {}) => new Promise(r => { P[++id] = r; ws.send(JSON.stringify({ id, method, params })); }), ev = async x => (await cmd("Runtime.evaluate", { expression: x, returnByValue: true })).result.result.value;
  await cmd("Emulation.setFocusEmulationEnabled", { enabled: true });
  const reset = v => ev(`document.body.innerHTML='<input type=number style="font-size:40px" step=any ${lang ? `lang=${lang}` : ""} value="${v}">';window.i=document.querySelector('input');i.focus();i.select();1`);
  const chars = async t => { for (const c of t) await cmd("Input.dispatchKeyEvent", { type: "char", text: c, key: c }); };
  const key = async (k, vk, code = k) => { for (const type of ["rawKeyDown", "keyUp"]) await cmd("Input.dispatchKeyEvent", { type, key: k, code, windowsVirtualKeyCode: vk }); };
  const out = []; const val = () => ev("i.value+(i.validity.badInput?' BAD':'')");
  await reset("1500.5"); { const d = await cmd("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: 420, height: 80, scale: 1 } }); writeFileSync(`out/${name.replace(/[ =]/g, "_")}.png`, Buffer.from(d.result.data, "base64")); }
  for (const s of ["2500", "٢٥٠٠", "۲۵۰۰", "1.5", "1,5", "١٫٥", "١.٥", "١,٥", "-3", "-", ".", "e"]) { await reset(1500); await chars(s); const v = await val(); await key("ArrowUp", 38); out.push([s, v, "up", await val()]); }
  for (const s of ["7", "٧"]) { await reset(1500); await key("End", 35); await key("ArrowLeft", 37); await chars(s); out.push(["mid " + s, await val()]); }
  console.log(name, JSON.stringify(out)); ch.kill(); ws.close();
}
process.exit(0);
