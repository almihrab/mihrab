// قياسُ T176: نافذةُ الوكلاء على ماك — أين تحجز الصفحةُ مكانَ أزرار النافذة، وما الذي يقع في أوّل 80 نقطة من كلّ جهة.
// الاستعمال: node agents.mjs <الاسم> <منفذ CDP>
const [name, port] = process.argv.slice(2);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let t;
for (let i = 0; i < 60 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(x => x.type === 'page' && /sessions|workbench/.test(x.url)); } catch { } if (!t) { await sleep(1000); } }
if (!t) { console.log(JSON.stringify({ name, error: 'no page' })); process.exit(0); }
const ws = new WebSocket(t.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
const ev = expr => new Promise(r => { const i = ++id; pend.set(i, m => r(m.result?.result?.value ?? m.result?.exceptionDetails)); ws.send(JSON.stringify({ id: i, method: 'Runtime.evaluate', params: { expression: expr, returnByValue: true, awaitPromise: true } })); });
for (let i = 0; i < 40 && await ev("!!document.querySelector('.part.titlebar')") !== true; i++) { await sleep(1000); }
await sleep(5000);
console.log(JSON.stringify({ name, url: t.url.slice(-60), ...(await ev(`(() => {
	const R = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
	const wb = document.querySelector('.monaco-workbench'); const W = innerWidth;
	const acts = [...document.querySelectorAll('.action-item a, .action-item .action-label, button')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.top < 40 && (b.left < 80 || b.right > W - 80); });
	const loc = new Intl.Locale(navigator.language);
	return { W, H: innerHeight, dir: getComputedStyle(wb).direction, cls: wb.className.slice(0, 200), lang: navigator.language, textInfo: typeof loc.textInfo, getTextInfo: loc.getTextInfo?.(),
		reserved: [...document.querySelectorAll('.window-controls-container')].map(e => ({ in: e.parentElement.className.slice(0, 60), r: R(e) })),
		near: acts.map(e => ({ l: e.getAttribute('aria-label') || e.title || e.className.slice(0, 40), r: R(e) })) };
})()`)) }));
ws.close();
