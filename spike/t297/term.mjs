// قياسُ T297: موضعُ شاشة الطرفيّة من شريط التمرير، قبل القاعدة وبعدها (تُحقن ورقةً) — node term.mjs <الاسم> <المنفذ>
import { writeFileSync, mkdirSync } from "node:fs";
import { CDP, sleep, insertText } from "../../tests/runtime/harness.mjs";
const [name, port] = process.argv.slice(2); mkdirSync("out", { recursive: true });
const FIX = `.monaco-workbench[dir="rtl"] .xterm .xterm-scrollable-element,.monaco-workbench[dir="rtl"] .xterm .xterm-decoration-container{direction:ltr}.monaco-workbench[dir="rtl"] .xterm .xterm-decoration-container>.xterm-decoration{direction:rtl}`;
const out = { name }; const save = () => writeFileSync(`out/${name}.json`, JSON.stringify(out, null, 1));
let c; for (let i = 0; i < 90 && !c; i++) { try { const k = await CDP.attach(+port); if (await k.evaluate("!!document.querySelector('.monaco-workbench .part.titlebar')")) c = k; else k.close(); } catch { /* */ } await sleep(1000); }
if (!c) { console.log("BAD no workbench"); process.exit(1); }
await sleep(4000);
const K = { t: [84, "KeyT", "T"], s: [83, "KeyS", "S"], e: [69, "KeyE", "E"], f: [70, "KeyF", "f"], enter: [13, "Enter", "Enter"], esc: [27, "Escape", "Escape"] };
const press = async (k, m = 0) => { for (const type of ["rawKeyDown", ...(k === "enter" ? ["char"] : []), "keyUp"]) await c.cmd("Input.dispatchKeyEvent", { type, modifiers: m, windowsVirtualKeyCode: K[k][0], code: K[k][1], key: K[k][2], ...(k === "enter" ? { text: "\r" } : {}) }); await sleep(250); };
const typeKeys = async (t) => { for (const ch of t) { await c.cmd("Input.dispatchKeyEvent", { type: "char", text: ch, key: ch }); await sleep(8); } await press("enter"); };
const M = 1 | 2 | 8;
const TERMS = `(()=>{const R=e=>{if(!e)return null;const b=e.getBoundingClientRect();return [b.left,b.right,b.top,b.bottom].map(v=>+v.toFixed(1))};
 return [...document.querySelectorAll('.terminal-wrapper .xterm')].filter(x=>x.getBoundingClientRect().width>40&&!x.closest('.terminal-sticky-scroll')).map(x=>{const sc=x.querySelector('.xterm-screen'),se=x.querySelector('.xterm-scrollable-element');
 const bars=[...x.querySelectorAll('.xterm-scrollbar')].map(b=>({cls:b.className,r:R(b)}));const v=bars.find(b=>/vertical/.test(b.cls));const ov=x.querySelector('.xterm-decoration-overview-ruler');
 const rows=[...x.querySelectorAll('.xterm-rows > div')].filter(r=>r.textContent.trim()).map(r=>{const g=document.createRange();g.selectNodeContents(r);const b=g.getBoundingClientRect();return {t:r.textContent.trimEnd().slice(0,14),n:r.textContent.trimEnd().length,x:[+b.left.toFixed(1),+b.right.toFixed(1)],y:+(b.top+b.height/2).toFixed(1)}});
 const full=rows.filter(r=>r.t.startsWith('####')).at(-1);
 const sr=R(sc);const sb=v&&v.r;const last=sb?document.elementFromPoint(sr[1]-4,full?full.y:sr[2]+8):null;
 const st=x.closest('.terminal-wrapper').querySelector('.terminal-sticky-scroll.visible .xterm-screen');
 return {xterm:R(x),scrollable:R(se),screen:sr,bars,ruler:R(ov),overlap:sb?+(sr[1]-sb[0]).toFixed(1):null,gapLeft:+(sr[0]-R(x)[0]).toFixed(1),lastCellHit:last&&last.className,sticky:R(st),deco:[...x.querySelectorAll('.terminal-command-decoration')].map(R).slice(-2),hint:R(x.querySelector('.terminal-initial-hint')),found:[...x.querySelectorAll('.xterm-find-result-decoration,.xterm-find-active-result-decoration,[class*=find]')].map(e=>({c:e.className,r:R(e),y:R(e)[2]})).slice(0,6),sel:[...x.querySelectorAll('.xterm-selection div')].map(R),rows:rows.slice(-9)}})})()`;
const shot = async (tag) => { const d = await c.cmd("Page.captureScreenshot", { format: "png" }); writeFileSync(`out/${name}-${tag}.png`, Buffer.from(d.data, "base64")); };
const drag = async (x1, x2, y) => { const e = (type, x, b = 1) => c.cmd("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: b, clickCount: 1 }); await e("mousePressed", x1); for (let i = 1; i <= 6; i++) { await e("mouseMoved", x1 + (x2 - x1) * i / 6); await sleep(30); } await e("mouseReleased", x2, 0); await sleep(300); };
const inject = on => c.evaluate(`(()=>{let s=document.getElementById('t297');if(!s){s=document.createElement('style');s.id='t297';document.head.appendChild(s)}s.textContent=${JSON.stringify(FIX)}.repeat(${on ? 1 : 0});return s.textContent.length})()`);
const measure = async (tag) => { const t = await c.evaluate(TERMS); out[tag] = { terms: t, drags: [] };
  const x = t[0]; if (x) for (const kind of ["#", "س"]) { const r = x.rows.filter(r => r.t.startsWith(kind)).at(-1); if (!r) continue; const a = r.x[0] + 45, b = r.x[0] + 135; await drag(a, b, r.y); const s = (await c.evaluate(TERMS))[0].sel; out[tag].drags.push({ kind, from: a, to: b, sel: s, off: s[0] ? [+(s[0][0] - a).toFixed(1), +(s[0][1] - b).toFixed(1)] : null }); }
  await shot(tag); await c.cmd("Input.dispatchMouseEvent", { type: "mousePressed", x: 640, y: 300, button: "left", clickCount: 1 }).catch(() => {}); await c.cmd("Input.dispatchMouseEvent", { type: "mouseReleased", x: 640, y: 300, button: "left", clickCount: 1 }); save(); };
await press("t", M); for (let i = 0; i < 40 && !(await c.evaluate("!!document.querySelector('.xterm-rows > div')")); i++) await sleep(500); await sleep(6000);
await typeKeys("node -e \"for(let i=0;i<60;i++)console.log(i);console.log('#'.repeat(process.stdout.columns));console.log('\\u0633\\u0637\\u0631'.repeat(Math.floor(process.stdout.columns/3)))\""); await sleep(3500);
await c.evaluate("document.querySelectorAll('.notifications-toasts').forEach(e=>e.style.display='none')");
await inject(false); await sleep(400); await measure("before");
await inject(true); await sleep(600); await measure("after");
await press("t", M); await press("f", M); await sleep(800); await c.evaluate("(()=>{const i=document.activeElement;i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))})()"); await insertText(c, "runner@", { delay: 5 }).catch(e => { out.findErr = String(e); }); await sleep(1500);
out.findFocus = await c.evaluate("document.activeElement?.className+' | '+document.activeElement?.value"); await measure("find-after"); await inject(false); await sleep(400); await measure("find-before"); await inject(true); await press("esc");
await press("t", M); await sleep(500); await press("s", M); await sleep(5000); await measure("after-split"); await inject(false); await sleep(400); await measure("before-split");
await press("e", M); await sleep(6000); await measure("before-editor"); await inject(true); await sleep(400); await measure("after-editor");
out.modern = await c.evaluate("document.querySelector('.monaco-workbench').className"); save();
for (const k of Object.keys(out)) if (out[k]?.terms) console.log(name, k, JSON.stringify(out[k].terms.map(t => ({ overlap: t.overlap, gapLeft: t.gapLeft, hit: t.lastCellHit, screen: t.screen, bar: t.bars.map(b => b.r) }))), JSON.stringify(out[k].drags.map(d => [d.kind, d.off])), 'found', JSON.stringify(out[k].terms[0]?.found.map(f => f.r)), 'sticky', JSON.stringify(out[k].terms[0]?.sticky), 'deco', JSON.stringify(out[k].terms[0]?.deco), 'hint', JSON.stringify(out[k].terms[0]?.hint), 'rows', JSON.stringify(out[k].terms[0]?.rows.slice(-3).map(r => [r.t.slice(0, 6), ...r.x])));
process.exit(0);
