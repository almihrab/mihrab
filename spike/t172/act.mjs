// فعلٌ على النافذة من العمليّة الرئيسيّة [T174]: fs (الشاشة الكاملة) أو resize (تصغيرٌ على خطوات، كالسحب).
// الاستعمال: node act.mjs <منفذ المفتّش> fs|resize|reopen ← JSON بحال النافذة بعده.
const [port, what] = process.argv.slice(2);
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
const r = await send('Runtime.evaluate', { awaitPromise: true, returnByValue: true, replMode: true, expression: `
	const E = process.getBuiltinModule('module').createRequire(process.execPath)('electron');
	const sleep = ms => new Promise(r => setTimeout(r, ms));
	const w = E.BrowserWindow.getAllWindows().filter(w => !w.isDestroyed())[0];
	const before = w.getBounds();
	if (${JSON.stringify(what)} === 'fs') { w.setFullScreen(true); await sleep(4000); }
	else if (${JSON.stringify(what)} === 'reopen') {
		// يُجاب المربّعُ بـ«إعادة فتح» (الزرّ 0) بلا نقر، ثمّ تُسقَط الصفحة: نافذةٌ جديدة من destroyWindow(reopen=true).
		globalThis.__asked = [];
		E.dialog.showMessageBox = async (...a) => { const o = a[a.length - 1]; __asked.push({ message: o.message, buttons: o.buttons }); await sleep(1500); return { response: 0, checkboxChecked: false }; };
		const oldId = w.id; w.webContents.forcefullyCrashRenderer(); let n;
		for (let i = 0; i < 100 && !(n = E.BrowserWindow.getAllWindows().find(x => !x.isDestroyed() && x.id !== oldId)); i++) { await sleep(200); }
	}
	else if (${JSON.stringify(what)} === 'late') {
		// الإصلاحُ المقترح محاكًى: بلا مادّةٍ وبلون السمة، ثمّ المادّةُ واللونُ الشفّاف معًا كما بعد اكتمال الرسم.
		w.setVibrancy(null); w.setBackgroundColor('#F5F0E4'); await sleep(2000); w.setVibrancy('fullscreen-ui'); w.setBackgroundColor('#00000000'); await sleep(2000);
	}
	else { for (let i = 1; i <= 10; i++) { w.setBounds({ x: before.x, y: before.y, width: before.width - 30 * i, height: before.height - 20 * i }); await sleep(80); } await sleep(1500); }
	${JSON.stringify(what)} === 'reopen' ? { what: 'reopen', asked: __asked, windows: E.BrowserWindow.getAllWindows().map(x => ({ id: x.id, gone: x.isDestroyed(), b: x.getBounds() })) } : ({ what: ${JSON.stringify(what)}, before, after: w.getBounds(), fullScreen: w.isFullScreen(), simple: w.isSimpleFullScreen?.() })` });
console.log(JSON.stringify(r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description ?? r));
ws.close();
