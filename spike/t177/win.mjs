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
const FLAGS = part === "warp" ? ["--use-angle=d3d11-warp", "--ignore-gpu-blocklist", "--enable-gpu-rasterization"] : [];
async function launch(settings, args) {
	port++;
	const root = mkdtempSync(join(tmpdir(), "t177-")), ud = join(root, "ud"), ws = join(root, "ws");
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

if (part === "glass" || part === "warp") {
	say(os, "build", ps(["-Command", "[Environment]::OSVersion.Version.ToString()"]));
	const cases = { blur: {}, "blur-native": { "window.controlsStyle": "native" }, clear: { "mihrab.appearance.windowBackdrop": "clear" }, "clear-native": { "mihrab.appearance.windowBackdrop": "clear", "window.controlsStyle": "native" }, "light-native": { "workbench.colorTheme": "محراب الفاتحة", "window.controlsStyle": "native" } };
	for (const [name, s] of Object.entries(cases)) {
		const a = await launch(s);
		try {
			const c = await page(a.port); await sleep(6000);
			const st = await c.evaluate(STATE), info = probe(a.child.pid, "info");
			const [L, T, Rr, B] = info.rect ?? [0, 0, 0, 0];
			const ox = Math.max(0, Math.round((Rr - L - st.iw * st.dpr) / 2)), oy = Math.max(0, Math.round(B - T - st.ih * st.dpr - ox));
			// نقاط: وسطُ أزرار النظام (بين طرف المساحة الحرّة وطرف النافذة)، والقشرةُ بين البطاقات، والمحرّر.
			const gaps = await c.evaluate(`(() => { const q = s => document.querySelector(s)?.getBoundingClientRect(); const e = q('.part.editor'), t = q('.part.titlebar'), a = q('.part.activitybar'), sb = q('.part.sidebar'); return { under: [(e.left + e.right) / 2, (t.bottom + e.top) / 2], editor: [(e.left + e.right) / 2, (e.top + e.bottom) / 2], beside: a && sb ? [(Math.min(a.left, sb.left) === sb.left ? (sb.right + a.left) / 2 : (a.right + sb.left) / 2), (a.top + a.bottom) / 2] : null }; })()`);
			const btn = st.overlay && st.area ? (st.area[0] > 20 ? [st.area[0] / 2, 6] : [(st.area[2] + st.iw) / 2, 6]) : st.drawn[0] ? [st.drawn[0].r[0] + 4, st.drawn[0].r[1] + 4] : null;
			const pts = { ...gaps, buttons: btn }, names = Object.keys(pts).filter(k => pts[k]);
			const arg = names.map(k => `${Math.round(pts[k][0] * st.dpr) + ox},${Math.round(pts[k][1] * st.dpr) + oy}`).join(";");
			shot(`${part}-${name}`);
			const k = probe(a.child.pid, "behind", ["-Color", "#000000", "-Points", arg]), w = probe(a.child.pid, "behind", ["-Color", "#FFFFFF", "-Points", arg]);
			say(os, name, st, "info", info, "pass", names.map((n, i) => `${n} ${k.pixels && w.pixels ? ((w.pixels[i].reduce((x, y) => x + y, 0) - k.pixels[i].reduce((x, y) => x + y, 0)) / 7.65).toFixed(1) + "% " + k.pixels[i] : (k.error || w.error)}`).join(" · "));
		} catch (e) { say(os, name, "BAD", String(e)); shot(`${part}-${name}-bad`); }
		kill(a); await sleep(1500);
	}
}
if (part === "settings") {
	const a = await launch({});
	try {
		let c = await page(a.port); await sleep(6000);
		say(os, "before", await c.evaluate(STATE));
		await key(c, 188, "Comma", 2); await sleep(4000);
		await insertText(c, "window.controlsStyle"); await sleep(4000);
		shot("settings-1");
		const SEL = `(() => { const s = document.querySelector('.settings-editor .setting-item-contents select'); if (!s) return null; const b = s.getBoundingClientRect(); return { value: s.value, idx: s.selectedIndex, options: [...s.options].map(o => o.text), x: b.left + b.width / 2, y: b.top + b.height / 2 }; })()`;
		const sel = await c.evaluate(SEL); say(os, "select", sel);
		const click = async (x, y) => { for (const type of ["mousePressed", "mouseReleased"]) await c.cmd("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 }); };
		await click(sel.x, sel.y); await sleep(1200); shot("settings-2");
		const row = await c.evaluate(`(() => { const rows = [...document.querySelectorAll('.monaco-select-box-dropdown-container .monaco-list-row')]; const r = rows.find(r => /native/.test(r.textContent)); if (!r) return { rows: rows.map(r => r.textContent) }; const b = r.getBoundingClientRect(); return { rows: rows.map(r => r.textContent), x: b.left + b.width / 2, y: b.top + b.height / 2 }; })()`);
		say(os, "dropdown", row); if (row.x) { await click(row.x, row.y); } await sleep(3000); shot("settings-3");
		say(os, "settings.json", readFileSync(a.file, "utf8").match(/"window\.controlsStyle"\s*:\s*"[^"]*"/)?.[0] ?? "لم يُكتب");
		const DLG = `(() => { const d = document.querySelector('.monaco-dialog-box'); return d ? { text: d.innerText.slice(0, 300), buttons: [...d.querySelectorAll('.dialog-buttons a, .dialog-buttons button')].map(b => { const r = b.getBoundingClientRect(); return { t: b.textContent, x: r.left + r.width / 2, y: r.top + r.height / 2 }; }) } : null; })()`;
		const dlg = await c.evaluate(DLG); say(os, "dialog", dlg);
		const go = dlg?.buttons.find(b => /إعادة|Restart/.test(b.t));
		if (go) { await click(go.x, go.y); c.close(); await sleep(12000); c = await page(a.port); await sleep(5000); say(os, "after", await c.evaluate(STATE)); shot("settings-4"); }
	} catch (e) { say(os, "BAD", String(e)); shot("settings-bad"); }
	kill(a);
}
if (part === "agents") {
	for (const [name, s] of Object.entries({ custom: {}, native: { "window.controlsStyle": "native" } })) {
		const a = await launch(s, ["--agents", "--skip-sessions-welcome"]);
		try {
			const c = await page(a.port); await sleep(8000);
			say(os, name, "main", await c.evaluate(STATE), "cls", await c.evaluate("document.querySelector('.monaco-workbench').className")); shot(`agents-${name}-main`);
			// محرّرٌ ثمّ «نقل المحرّر إلى نافذة جديدة» من لوحة الأوامر.
			await key(c, 78, "KeyN", 2); await sleep(2500);
			for (const q of ["New Empty Editor Window", "Editor into New Window", "نافذة جديدة"]) {
				await key(c, 80, "KeyP", 10); await sleep(1500); await insertText(c, q); await sleep(1500);
				const rows = await c.evaluate("[...document.querySelectorAll('.quick-input-list .monaco-list-row')].slice(0, 6).map(r => r.getAttribute('aria-label'))");
				say(os, name, "commands", q, rows); if (/Editor|محرّ?ر/.test(rows[0] ?? "") && !/لا أوامر|No matching/.test(rows[0])) break;
				await key(c, 27, "Escape"); await sleep(500);
			}
			shot(`agents-${name}-palette`);
			await key(c, 13, "Enter"); await sleep(5000);
			say(os, name, "targets", (await listTargets(a.port)).filter(t => t.type === "page").map(t => t.url.slice(-60)));
			for (const t of (await listTargets(a.port)).filter(t => t.type === "page")) { const x = await attach(t); if (await x.evaluate("!!document.querySelector('.auxiliary-bar-hidden, .monaco-workbench')") && !(await x.evaluate("location.href")).includes("workbench")) { say(os, name, "aux", await x.evaluate(STATE).catch(e => String(e))); } x.close(); }
			shot(`agents-${name}-aux`);
		} catch (e) { say(os, name, "BAD", String(e)); shot(`agents-${name}-bad`); }
		kill(a); await sleep(1500);
	}
}
process.exit(0);
