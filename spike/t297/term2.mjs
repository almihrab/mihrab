// قياسُ T297: موضعُ شاشة الطرفيّة من شريط التمرير، قبل القاعدة وبعدها (تُحقن ورقةً) — node term.mjs <الاسم> <المنفذ>
import { writeFileSync, mkdirSync } from "node:fs";
import { CDP, sleep, listTargets, click } from "../../tests/runtime/harness.mjs";
const [name, port, inj] = process.argv.slice(2); const mac = process.platform === "darwin", CTRL = mac ? 4 : 2; mkdirSync("out", { recursive: true });
const FIX = `.monaco-workbench[dir="rtl"] .xterm .xterm-scrollable-element,.monaco-workbench[dir="rtl"] .xterm .xterm-decoration-container{direction:ltr}.monaco-workbench[dir="rtl"] .xterm .xterm-decoration-container>.xterm-decoration{direction:rtl}`;
const out = { name }; const save = () => writeFileSync(`out/${name}.json`, JSON.stringify(out, null, 1));
let c; for (let i = 0; i < 90 && !c; i++) { try { const k = await CDP.attach(+port); if (await k.evaluate("!!document.querySelector('.monaco-workbench .part.titlebar')")) c = k; else k.close(); } catch { /* */ } await sleep(1000); }
if (!c) { console.log("BAD no workbench"); process.exit(1); }
await sleep(4000);
const K = { t: [84, "KeyT", "T"], s: [83, "KeyS", "S"], e: [69, "KeyE", "E"], f: [70, "KeyF", "f"], k: [75, "KeyK", "K"], y: [89, "KeyY", "Y"], enter: [13, "Enter", "Enter"], esc: [27, "Escape", "Escape"] };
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
const measure = async (tag, o = {}) => { const t = await c.evaluate(TERMS); out[tag] = { terms: t, drags: [] }; const x = t[0];
  if (x && o.drag) for (const kind of ["#", "س"]) { const r = x.rows.filter(r => r.t.startsWith(kind)).at(-1); if (!r) continue; const a = r.x[0] + 45, b = r.x[0] + 135; await drag(a, b, r.y); const s = (await c.evaluate(TERMS))[0].sel; out[tag].drags.push({ kind, off: s[0] ? [+(s[0][0] - a).toFixed(1), +(s[0][1] - b).toFixed(1)] : null }); }
  await shot(tag); save();
  console.log(name, tag, JSON.stringify(t.map(t => ({ over: t.overlap, left: t.gapLeft, scr: t.screen, bar: t.bars.filter(b => /vertical/.test(b.cls)).map(b => b.r)[0], deco: t.deco.at(-1), hint: t.hint, sticky: t.sticky, last: t.rows.slice(-3).map(r => [r.t.slice(0, 5), ...r.x]) }))), JSON.stringify(out[tag].drags)); };
const blur = () => c.evaluate('document.activeElement?.blur()'); const act = async (k) => { await blur(); await sleep(150); await press(k, M); };
const setup = async () => { await c.evaluate("(()=>{const s=document.createElement('style');s.textContent='.notifications-toasts{display:none!important}'+(" + (inj === "1") + "?" + JSON.stringify(FIX) + ":'');document.head.appendChild(s)})()"); };
const term = async () => { for (let i = 0; i < 30 && !(await c.evaluate("!!document.querySelector('.xterm-rows > div')")); i++) await sleep(500); };
const setFind = async (q) => { await press("f", M); await sleep(700); await c.evaluate("(()=>{const i=document.activeElement;i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))})()"); await c.cmd("Input.insertText", { text: q }); await sleep(1200);
  const w = await c.evaluate(`(()=>{const R=e=>{const b=e.getBoundingClientRect();return [b.left,b.right,b.top].map(v=>+v.toFixed(1))};const q=${JSON.stringify(q)};const words=[...document.querySelectorAll('.xterm-rows > div')].filter(r=>r.textContent.includes(q)).map(r=>{const w=document.createTreeWalker(r,4);let n,acc=0,at=r.textContent.indexOf(q),g=document.createRange(),st=0;while(n=w.nextNode()){const L=n.length;if(!st&&at<acc+L){g.setStart(n,at-acc);st=1}if(st&&at+q.length<=acc+L){g.setEnd(n,at+q.length-acc);break}acc+=L}return R(g)});
   const bg=[...document.querySelectorAll('.xterm-rows span')].filter(e=>/find/.test(e.className)||e.style.backgroundColor).map(e=>[e.textContent.slice(0,10),...R(e)]).slice(0,4);
   return {value:document.activeElement?.value,words:words.slice(-2),els:[...document.querySelectorAll('.xterm-find-result-decoration')].map(e=>[...R(e),e.style.outline]).slice(-3),bg}})()`);
  out["find:" + q] = w; console.log(name, "find", JSON.stringify(w)); await shot("find-" + (/[a-z]/.test(q) ? "lat" : "ar")); await press("esc"); save(); };
await setup(); await press("t", M); await term(); await sleep(5000);
await typeKeys("node -e \"for(let i=0;i<40;i++)console.log(i);console.log('\\u0623\\u0648\\u0644 \\u0643\\u0644\\u0645\\u0629 \\u0647\\u0646\\u0627');console.log('zulu here');console.log('#'.repeat(process.stdout.columns));console.log('\\u0633\\u0637\\u0631'.repeat(Math.floor(process.stdout.columns/3)))\""); await sleep(3000);
await measure("main", { drag: true });
await typeKeys('node -v'); await sleep(2500);
// علامةُ الأمر: تلميحُها وقائمتُها بجوارها.
const D = await c.evaluate(`(()=>{const e=[...document.querySelectorAll('.terminal-command-decoration:not(.default)')].filter(e=>e.getBoundingClientRect().width&&e.getBoundingClientRect().top>0).at(-1);if(!e)return null;const b=e.getBoundingClientRect();return [b.left+b.width/2,b.top+Math.min(8,b.height/2),e.className]})()`);
out.decoAt = D; if (D) { await c.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: D[0] + 60, y: D[1] - 40 }); await c.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: D[0], y: D[1] }); await sleep(1500);
  out.hover = await c.evaluate(`(()=>{const e=document.querySelector('.monaco-hover:not(.hidden)');if(!e)return null;const b=e.getBoundingClientRect();return [b.left,b.right,b.top,b.bottom,e.textContent.slice(0,80)]})()`); await shot("deco-hover");
  await click(c, D[0], D[1]); await sleep(1000); out.menu = await c.evaluate(`(()=>{const v=document.querySelector('.context-view .monaco-menu')||[...document.querySelectorAll('.shadow-root-host')].map(h=>h.shadowRoot?.querySelector('.monaco-menu')).find(Boolean);if(!v)return null;const b=v.getBoundingClientRect();return [b.left,b.right,b.top,b.bottom,v.textContent.slice(0,120)]})()`); await shot("deco-menu"); await press("esc"); }
console.log(name, "deco", JSON.stringify({ at: D, hover: out.hover, menu: out.menu }));
// الرابط: الخطُّ تحته في موضعه.
await press('esc'); await blur(); await act('t'); await sleep(400); await typeKeys('echo http://localhost:8123/abc'); await sleep(1500);
const L = await c.evaluate(`(()=>{const r=[...document.querySelectorAll('.xterm-rows > div')].filter(r=>r.textContent.startsWith('http')).at(-1);if(!r)return null;const g=document.createRange();g.selectNodeContents(r);const b=g.getBoundingClientRect();return [b.left,b.right,b.top+b.height/2]})()`);
if (L) for (let n = 0; n < 4 && !out.link?.length; n++) { for (const d of [70, 40, 44, 48]) { await c.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: L[0] + d, y: L[2], modifiers: CTRL }); await sleep(250); } await sleep(1200);
  out.link = await c.evaluate(`[...document.querySelectorAll('.xterm-rows span')].filter(e=>/underline/.test(getComputedStyle(e).textDecorationLine)).map(e=>{const b=e.getBoundingClientRect();return [e.textContent.slice(0,40),b.left,b.right]})`); } if (L) { await shot("link"); await c.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: L[0] + 40, y: L[2] - 200 }); }
console.log(name, "link", JSON.stringify([L, out.link]));
await act("t"); await setFind("zulu"); await blur(); await press("t", M); await setFind("كلمة");
await act("t"); await sleep(400); await act("s"); await sleep(3500); await measure("split");
// تغييرُ الحجم: طيُّ الشريط الجانبيّ يغيّر عرضَ اللوحة.
await act("k"); await sleep(1800); await measure("resized");
await act("e"); await sleep(5000); await measure("editor");
const ids = (await listTargets(+port)).map(t => t.id); await act("t"); await sleep(600); await act("y"); let aux = null;
for (let i = 0; i < 24 && !aux; i++) { await sleep(500); aux = (await listTargets(+port)).find(t => t.type === "page" && !ids.includes(t.id)); }
if (aux) { const k = new CDP(aux.webSocketDebuggerUrl); await new Promise((r, j) => { k.ws.onopen = r; k.ws.onerror = j; }); k.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && k._pend[m.id]) { k._pend[m.id](m); delete k._pend[m.id]; } }; await k.cmd("Runtime.enable"); await k.cmd("Page.enable"); c = k; await sleep(3000); await term(); await sleep(3000); console.log(name, 'aux dir', await c.evaluate("document.querySelector('.monaco-workbench')?.dir+' styles '+[...document.querySelectorAll('style')].filter(s=>s.textContent.includes('notifications-toasts{display')).length")); const X = await c.evaluate(`(()=>{const b=document.querySelector('.xterm-screen')?.getBoundingClientRect();return b&&[b.left+60,b.top+60]})()`); if (X) await click(c, ...X); await sleep(400); await typeKeys("node -e \"for(let i=0;i<60;i++)console.log(i);console.log('#'.repeat(process.stdout.columns))\""); await sleep(3000); await measure("aux"); } else console.log(name, "aux none", JSON.stringify((await listTargets(+port)).map(t => [t.type, t.url.slice(0, 60)])));
save(); process.exit(0);
