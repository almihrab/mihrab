// نقاطُ القياس على الشاشة [T172]: الفجوةُ تحت شريط العنوان، والفجوةُ بين شريط النشاط وما يليه، ونقطةٌ داخل المحرّر.
// الاستعمال: node pts.mjs <منفذ> ← JSON بإحداثيّات الشاشة بالنقاط، ومعها devicePixelRatio وأبعادُ الشاشة.
const [port, top] = process.argv.slice(2);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let t;
for (let i = 0; i < 120 && !t; i++) {
	try { t = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(x => x.type === 'page' && /workbench/.test(x.url)); } catch { }
	if (!t) { await sleep(1000); }
}
if (!t) { console.log(JSON.stringify({ error: 'no page' })); process.exit(0); }
const ws = new WebSocket(t.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
const ev = expr => new Promise(r => { const i = ++id; pend.set(i, m => r(m.result?.result?.value)); ws.send(JSON.stringify({ id: i, method: 'Runtime.evaluate', params: { expression: expr, returnByValue: true, awaitPromise: true } })); });
for (let i = 0; i < 60 && !(await ev("!!document.querySelector('.part.editor') && !!document.querySelector('.part.activitybar')")); i++) { await sleep(1000); }
await sleep(6000);
const r = await ev(`(() => {
	const R = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom }; };
	const tb = R('.part.titlebar'), ed = R('.part.editor'), ab = R('.part.activitybar'), sb = R('.part.sidebar');
	const ox = window.screenX, oy = window.screenY + (window.outerHeight - window.innerHeight);
	const P = (name, x, y) => ({ name, x: Math.round(ox + x), y: Math.round(oy + y) });
	const pts = [];
	if (tb && ed && ed.t - tb.b >= 2) pts.push(P('gap-under-titlebar', (ed.l + ed.r) / 2, (tb.b + ed.t) / 2));
	const nb = [ed, sb].filter(Boolean).filter(x => x.r <= ab.l - 2).sort((a, b) => b.r - a.r)[0];
	if (ab && nb) pts.push(P('gap-beside-activitybar', (nb.r + ab.l) / 2, (ab.t + ab.b) / 2));
	if (${JSON.stringify(top === 'top')}) { pts.push({ name: 'screen-top-2', x: Math.round(screen.width / 2), y: 2 }, { name: 'screen-top-12', x: Math.round(screen.width / 2), y: 12 }, { name: 'screen-top-30', x: Math.round(screen.width / 2), y: 30 }); }
	if (ed) pts.push(P('inside-editor', (ed.l + ed.r) / 2, (ed.t + ed.b) / 2));
	const st = getComputedStyle(document.querySelector('.monaco-workbench'));
	return { reducedTransparency: matchMedia('(prefers-reduced-transparency: reduce)').matches, shellBg: getComputedStyle(document.querySelector('.monaco-workbench')).backgroundColor, dpr: devicePixelRatio, sw: screen.width, sh: screen.height, backdrop: st.getPropertyValue('--mihrab-window-backdrop').trim(),
		cls: [...document.querySelector('.monaco-workbench').classList].filter(c => /^(vs|vs-dark|hc-black|hc-light|floating-panels|modern-ui-frosted-glass)$/.test(c)).join(' '),
		rects: { tb, ed, ab, sb }, pts };
})()`);
console.log(JSON.stringify(r));
ws.close();
