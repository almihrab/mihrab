// قياسُ T177 وT178 وT179 على ويندوز، على بناء main. لا يُدمج.
// الاستعمال: node spike/t177/win.mjs <اسم المشغّل> <glass|settings|agents> <Mihrab.exe>
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync, appendFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { CDP, sleep, key, insertText, listTargets, waitFor } from "../../tests/runtime/harness.mjs";
const [os, part, exe] = process.argv.slice(2);
mkdirSync("out", { recursive: true });
const say = (...a) => { const l = a.map(x => typeof x === "string" ? x : JSON.stringify(x)).join(" "); console.log(l); appendFileSync(`out/${os}-${part}.txt`, l + "\n"); };
const ps = (args) => { const r = spawnSync("pwsh", ["-NoProfile", "-ExecutionPolicy", "Bypass", ...args], { encoding: "utf8", timeout: 60000 }); return r.stdout.trim() || r.stderr.trim(); };
const probe = (pid, op, extra = []) => { const t = ps(["-File", "tests/runtime/window_probe.ps1", "-ProcessId", String(pid), "-Op", op, ...extra]); try { return JSON.parse(t.split(/\r?\n/).pop()); } catch { return { error: t.slice(0, 300) }; } };
const shot = (name) => ps(["-Command", `Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $s=[Windows.Forms.Screen]::PrimaryScreen.Bounds; $b=New-Object Drawing.Bitmap $s.Width,$s.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save('${resolve("out").replace(/\\/g, "/")}/${os}-${name}.png')`]);
let port = 9500;
// ‏WARP: تركيبٌ «بالمعالج الرسوميّ» برمجيًّا، وإلّا أطفأ المنبعُ صنفَ الزجاج على العدّاء (disabled_software).
const FLAGS = part !== "agents" ? ["--use-angle=d3d11-warp", "--ignore-gpu-blocklist", "--enable-gpu-rasterization"] : [];
async function launch(settings, args) {
	port++;
	const root = mkdtempSync(join(tmpdir(), "t183-")), ud = join(root, "ud"), ws = join(root, "ws");
	mkdirSync(join(ud, "User"), { recursive: true }); mkdirSync(ws); writeFileSync(join(ws, "a.txt"), "x\n");
	const file = join(ud, "User", "settings.json");
	writeFileSync(file, JSON.stringify({ "workbench.startupEditor": "none", "update.mode": "none", "telemetry.telemetryLevel": "off", "security.workspace.trust.enabled": false, ...settings }));
	const env = { ...process.env }; delete env.ELECTRON_RUN_AS_NODE;
	const child = spawn(exe, [`--remote-debugging-port=${port}`, `--user-data-dir=${ud}`, `--extensions-dir=${join(root, "ext")}`, "--skip-release-notes", ...FLAGS, ...(args ?? [ws])], { env, stdio: "ignore" });
	return { child, port, file, ws };
}
const attach = async (t) => { const c = new CDP(t.webSocketDebuggerUrl); await new Promise((r, j) => { c.ws.onopen = r; c.ws.onerror = () => j(new Error("ws")); }); c.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && c._pend[m.id]) { c._pend[m.id](m); delete c._pend[m.id]; } }; await c.cmd("Runtime.enable"); return c; };
const page = async (p) => { for (let i = 0; i < 90; i++) { try { for (const t of (await listTargets(p)).filter(t => t.type === "page")) { const c = await attach(t); if (await c.evaluate("!!document.querySelector('.monaco-workbench .part.titlebar')")) { return c; } c.close(); } } catch { } await sleep(1000); } throw new Error("no page"); };
const STATE = `(() => { const wb = document.querySelector('.monaco-workbench'), st = getComputedStyle(wb), o = navigator.windowControlsOverlay, r = o?.getTitlebarAreaRect?.();
	const R = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
	return { backdrop: st.getPropertyValue('--mihrab-window-backdrop').trim() || '-', shell: st.backgroundColor, glass: wb.classList.contains('modern-ui-frosted-glass'), rt: matchMedia('(prefers-reduced-transparency: reduce)').matches, title: getComputedStyle(document.querySelector('.part.titlebar')).backgroundColor, dir: st.direction, iw: innerWidth, ih: innerHeight, dpr: devicePixelRatio,
		overlay: !!o?.visible, area: r ? [r.left, r.top, r.right, r.bottom].map(Math.round) : null, drawn: [...document.querySelectorAll('.window-controls-container .window-icon')].map(e => ({ l: e.getAttribute('aria-label'), r: R(e) })) }; })()`;
const kill = (a) => spawnSync("taskkill", ["/PID", String(a.child.pid), "/T", "/F"]);

const win = (op, o = {}) => ps(["-File", "spike/t183/win.ps1", "-Op", op, ...Object.entries(o).flatMap(([k, v]) => ["-" + k, String(v)])]);
const form = (o) => { const c = spawn("pwsh", ["-NoProfile", "-File", "spike/t183/win.ps1", "-Op", "form", ...Object.entries(o).flatMap(([k, v]) => ["-" + k, String(v)])], { stdio: "ignore" }); return c; };
const stop = c => spawnSync("taskkill", ["/PID", String(c.pid), "/T", "/F"]);
// نقطةٌ في الصفحة (بنقاط CSS) إلى بكسلات الشاشة.
const origin = async (a, c) => { const st = await c.evaluate(STATE), i = probe(a.child.pid, "info"), [L, T, R, B] = i.rect; const ox = Math.max(0, Math.round((R - L - st.iw * st.dpr) / 2)), oy = Math.max(0, Math.round(B - T - st.ih * st.dpr - ox)); return { st, i, at: (x, y) => ({ X: Math.round(L + ox + x * st.dpr), Y: Math.round(T + oy + y * st.dpr) }) }; };
// شاشةُ إعداد الخصوصيّة تغطّي سطحَ المكتب على عدّاء windows-11-arm (عمليّاتُ العدّاء وحدَه).
say(os, "oobe", ps(["-Command", "Get-Process | Where-Object { $_.ProcessName -match 'WWAHost|CloudExperience|UserOOBE|WebExperience|FirstLogon' } | ForEach-Object { $_.ProcessName; Stop-Process -Id $_.Id -Force }"])); await sleep(3000);
say(os, "build", ps(["-Command", "[Environment]::OSVersion.Version.ToString()"]), "screen", win("shot", { Path: resolve(`out/${os}-${part}-0.png`) }));

if (part === "dropper") {
	for (const [name, theme, colour] of [["dark", "محراب الداكنة", "#1F3A5F"], ["light", "محراب الفاتحة", "#D8E8C8"], ["dark-vivid", "محراب الداكنة", "#C83232"]]) {
		const a = await launch({ "workbench.colorTheme": theme });
		let f;
		try {
			const c = await page(a.port); await sleep(5000);
			await key(c, 80, "KeyP", 2); await sleep(1200); await insertText(c, "a.txt"); await sleep(1200); await key(c, 13, "Enter"); await sleep(1500);
			const BG = "(() => { const e = document.querySelector('.monaco-editor .monaco-editor-background'); return e ? getComputedStyle(e).backgroundColor : null; })()";
			const before = await c.evaluate(BG);
						const inFrame = async body => { for (const t of (await listTargets(a.port)).filter(t => /vscode-webview:/.test(t.url || ""))) { const w = await attach(t); const r = await w.evaluate(`(() => { const f = document.querySelector('iframe'); const d = f && f.contentDocument; if (!d || !d.getElementById('drop')) return null; const $ = i => d.getElementById(i), o = f.getBoundingClientRect(); return (${body})(d, $, o); })()`).catch(() => null); w.close(); if (r) { return r; } } return null; };
			for (let i = 0; i < 4 && !(await inFrame("() => 1")); i++) { await key(c, 27, "Escape"); await key(c, 80, "KeyP", 10); await sleep(1500); await insertText(c, "لونٌ مخصَّصٌ للتطبيق"); await sleep(2500); say(os, name, "try", i, await c.evaluate("[...document.querySelectorAll('.quick-input-list .monaco-list-row')].slice(0, 3).map(r => r.getAttribute('aria-label'))")); await key(c, 13, "Enter"); await sleep(5000); }
			await inFrame("(d, $) => { $('tgtEditor').click(); return 1; }"); await sleep(1500);
			const q = await inFrame("(d, $, o) => { $('drop').scrollIntoView({ block: 'center' }); const b = $('drop').getBoundingClientRect(); return { x: o.left + b.left + b.width / 2, y: o.top + b.top + b.height / 2, hidden: $('drop').hidden, hex: $('hex').value }; }");
			const fr = await c.evaluate("(() => { const b = [...document.querySelectorAll('iframe.webview')].map(e => e.getBoundingClientRect()).find(b => b.width > 100); return b ? [b.left, b.top] : null; })()");
			const { at } = await origin(a, c);
			f = form({ X: 20, Y: 560, W: 130, H: 130, Color: colour, Percent: 1 }); await sleep(4000);
			const p = at(fr[0] + q.x, fr[1] + q.y);
			win("click", p); await sleep(2500); win("shot", { Path: resolve(`out/${os}-dropper-${name}-open.png`) });
			win("click", { X: 85, Y: 625 }); await sleep(3000);
			const after = await inFrame("(d, $) => ({ hex: $('hex').value, info: $('edInfo').textContent, light: $('edLight').getAttribute('aria-checked') })");
			await inFrame("(d, $) => { const b = d.querySelector('#accept') ?? [...d.querySelectorAll('button')].find(b => /اعتماد/.test(b.textContent)); b?.click(); return 1; }"); await sleep(3000);
			await key(c, 80, "KeyP", 2); await sleep(1200); await insertText(c, "a.txt"); await sleep(1500); await key(c, 13, "Enter"); await sleep(2500);
			say(os, name, "screen", colour, "button", q, p, "picked", after, "editor", before, "→", await c.evaluate(BG), "settings", readFileSync(a.file, "utf8").match(/"mihrab[^\n]*/g));
			win("shot", { Path: resolve(`out/${os}-dropper-${name}-done.png`) });
		} catch (e) { say(os, name, "BAD", String(e)); win("shot", { Path: resolve(`out/${os}-dropper-${name}-bad.png`) }); }
		if (f) { stop(f); } kill(a); await sleep(1000);
	}
}
if (part === "scale") {
	say(os, win("res", { W: 1920, H: 1080 })); await sleep(1500); say(os, "scale", win("scale", { Percent: 150 })); await sleep(3000);
	for (const [name, colour, s] of [["on-light", "#F4F4F4", {}], ["on-dark", "#101010", {}], ["clear-on-light", "#F4F4F4", { "mihrab.appearance.windowBackdrop": "clear" }]]) {
		const f = form({ X: 0, Y: 0, W: 1920, H: 1080, Color: colour }); await sleep(3000);
		const a = await launch(s);
		try {
			const c = await page(a.port); await sleep(6000);
			const run = async when => { const { st, i, at } = await origin(a, c); say(os, name, when, st, i);
				for (const [n, b] of st.drawn.entries()) { const p = at((b.r[0] + b.r[2]) / 2, (b.r[1] + b.r[3]) / 2); win("move", p); await sleep(700); const o = at(0, 0), w = Math.round(460 * st.dpr), h = Math.round(64 * st.dpr); win("shot", { X: Math.max(0, st.drawn[0].r[0] < st.iw / 2 ? o.X : o.X + Math.round(st.iw * st.dpr) - w), Y: Math.max(0, o.Y), W: w, H: h, Path: resolve(`out/${os}-scale-${name}-${when}-${n}.png`) }); }
				return { st, at }; };
			const { st, at } = await run("normal"); win("shot", { Path: resolve(`out/${os}-scale-${name}-full.png`) });
			const mx = st.drawn[1];
			await c.evaluate("window.__ev = []; for (const t of ['mousedown', 'mouseup', 'click', 'dblclick']) window.addEventListener(t, e => __ev.push([t, Math.round(e.clientX), Math.round(e.clientY), e.target.className?.slice?.(0, 40)]), true)");
			for (let i = 1; i <= 3; i++) { win("click", at((mx.r[0] + mx.r[2]) / 2, (mx.r[1] + mx.r[3]) / 2)); await sleep(2500); const z = probe(a.child.pid, "info"); say(os, name, "click", i, "zoomed", z.zoomed, z.rect, await c.evaluate("__ev")); if (z.zoomed || z.rect?.[2] >= 1920) { break; } }
			await run("max");
		} catch (e) { say(os, name, "BAD", String(e)); win("shot", { Path: resolve(`out/${os}-scale-${name}-bad.png`) }); }
		kill(a); stop(f); await sleep(1000);
	}
}
if (part === "agents") {
	const a = await launch({ "window.controlsStyle": "native" }, ["--agents", "--skip-sessions-welcome"]);
	try {
		const c = await page(a.port); await sleep(8000);
		const GEO = `(() => { const R = e => { const b = e.getBoundingClientRect(); return [b.left, b.right].map(Math.round); }; const o = navigator.windowControlsOverlay.getTitlebarAreaRect(); return { iw: innerWidth, area: [o.left, o.right].map(Math.round), containers: [...document.querySelectorAll('.part.titlebar .window-controls-container')].map(e => [e.parentElement.className, e.className, ...R(e)]), acts: [...document.querySelectorAll('.part.titlebar .action-label')].filter(e => e.getBoundingClientRect().width).map(e => [e.getAttribute('aria-label'), ...R(e)]) }; })()`;
		say(os, "before", await c.evaluate(GEO)); shot("agents-before");
		// محاكاةُ الإصلاح T289: ما تكتبه الشيفرةُ المرقَّعة حرفًا.
		await c.evaluate(`(() => { const t = document.querySelector('.part.titlebar'), r = t.querySelector('.titlebar-right > .window-controls-container'), L = t.querySelector('.titlebar-left'); r.classList.add('wco-enabled'); r.style.width = 'calc(100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px))'; const n = document.createElement('div'); n.className = 'window-controls-container wco-enabled'; L.insertBefore(n, L.firstChild); n.style.width = 'env(titlebar-area-x, 0px)'; return [r.style.width, n.style.width]; })()`);
		await sleep(1000); say(os, "after", await c.evaluate(GEO)); shot("agents-after");
		await key(c, 187, "Equal", 2); await sleep(2500); say(os, "zoomed", await c.evaluate(GEO)); shot("agents-zoom");
	} catch (e) { say(os, "BAD", String(e)); shot("agents-bad"); }
	kill(a);
}
process.exit(0);
