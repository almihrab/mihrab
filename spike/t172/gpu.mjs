// قياسُ T172: هل التركيبُ بالمعالج الرسوميّ مفعَّل؟ صنفُ modern-ui-frosted-glass لا يُضاف إلّا به (frostedGlass.contribution.ts).
// يتّصل بمفتّش العمليّة الرئيسيّة (‎--inspect‎) فيقرأ app.getGPUFeatureStatus() وبعضَ getGPUInfo('basic').
// الاستعمال: node gpu.mjs <منفذ المفتّش>
const [port] = process.argv.slice(2);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let list;
for (let i = 0; i < 90 && !list; i++) { try { list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(1000); } }
if (!list) { console.log(JSON.stringify({ error: 'لا مفتّش' })); process.exit(0); }
const ws = new WebSocket(list[0].webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const pend = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
const send = (method, params) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Runtime.enable');
const ev = async expr => {
	const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true, replMode: true });
	if (r.result?.exceptionDetails) { return { error: r.result.exceptionDetails.exception?.description ?? r.result.exceptionDetails.text }; }
	return r.result?.result?.value;
};
const out = await ev(`const E = process.getBuiltinModule('module').createRequire(process.execPath)('electron');
	const info = await E.app.getGPUInfo('basic').catch(e => ({ error: String(e) }));
	({ feature: E.app.getGPUFeatureStatus(), devices: info.gpuDevice, switches: process.argv.filter(a => /gpu|swiftshader|angle|disable/i.test(a)) })`);
console.log(JSON.stringify(out));
ws.close();
