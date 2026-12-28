// L3 حيّ ‏[GLS-01]: شريطُ العنوان وأزرارُ النظام والقوائمُ كما تُرسم في الحزمة، على ويندوز وماك ولينكس.
//
// حرّاسُ L0 تقرأ نصَّ الأوراق والمرقِّعات، وL2 يقرأ الحزمة. وما هنا لا يُعرف إلّا والتطبيقُ يعمل: ما يحجزه النظامُ فعلًا، وأيُّ
// صنفٍ يضعه المنبعُ على إصدار ماك هذا، وأيُّ قاعدةٍ غلبت. كلُّه بـCDP: أنماطٌ محسوبةٌ ومستطيلات، بلا بكسلٍ ولا أداةِ نظام.
//
// ## ما يقيسه
//   ‏١. مركزُ الأوامر ومساحةُ عملٍ باسمٍ لاتينيٍّ طويل [T229 · T236]: التسميةُ داخل الحبّة، وبينها وبين أوّلها حشوتُها.
//   ‏٢. ماك: حاويةُ الإشارات في جهتها بعرضها، ‎78‎ على macOS 26 (دارون 25 فأعلى، صنفُ ‏macos-tahoe) و‎70‎ قبله، في النافذة وفي
//      النافذة الثانويّة [T231 · T244].
//   ‏٣. القائمةُ يرسمها محراب افتراضًا [T242]. وعلى ماك جولةٌ ثانيةٌ بـ‏`window.menuStyle: native`: لا قائمةَ في الصفحة.
//   ‏٤. زجاجُ النافذة [T193]: على ويندوز 11 وماك متغيّرُ النافذة في الصفحة، والقشرةُ شفّافةٌ بقدره. وإن خُفِّضت الشفافيّةُ في النظام
//      فلا زجاج، ويُقال ذلك فجوةً معلَنة.
//   ‏٥. ويندوز ولينكس، جولةٌ ثانيةٌ بـ‏`window.controlsStyle: native` بلا زجاج [T192]: لا زرَّ من الصفحة تحت أزرار النظام، والنافذةُ
//      بتكبير الواجهة الافتراضيّ ومصغَّرةً ومكبَّرة.
//
// ملفُّ تعريفٍ ومجلّدٌ مؤقّتان لكلّ جولة. ولا يُغلق إلّا ما أطلقه.
//
// الاستعمال: node tests/runtime/window_chrome.live.mjs [--exe <مسار التطبيق>] [--strict] [--keep] [--port N] [--shots <مجلّد>]
//   ‏`--strict`: الفجوةُ فشل، للقياس على بناءٍ من الإيداع نفسه في بيئةٍ معلومة. و«تقليلُ الشفافية»
//   مفعَّلةٌ على أجهزة ماك في CI: تُطفأ هناك قبل أوّل تشغيل، وإلّا بقي زجاجُ النافذة فجوة.
//   ‏`--exe` على ماك: الملفُّ داخل ‎Mihrab.app/Contents/MacOS‎.
// خرج 0 = تمّ (ولو بفجواتٍ معلَنة، بلا ‎--strict‎) · 1 = تأكيدٌ فشل · 2 = خطأ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync, statSync } from "node:fs";
import { release, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { CDP, sleep, key, listTargets, flagOrExit, portArgOrExit, assertPortFree } from "./harness.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع
const argv = process.argv.slice(2);
const EXE = flagOrExit(argv, "--exe", join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe"), "D:/…/Mihrab.exe");
const SHOTS = flagOrExit(argv, "--shots", "", "D:/…/shots");
const PORT = portArgOrExit(argv, 9355);
const KEEP = argv.includes("--keep"), STRICT = argv.includes("--strict");
const MAC = process.platform === "darwin", WIN = process.platform === "win32";
const WORKSPACE = "very-long-latin-workspace-name-for-the-command-center";
if (!existsSync(EXE)) { console.error(`❌ لا حزمةَ في ${EXE} — مرِّر ‎--exe‎`); process.exit(2); }

let failed = 0, passed = 0, gaps = 0;
const ok = (cond, name, detail) => { cond ? passed++ : failed++; console.log(`  ${cond ? "✅" : "❌"} ${name} — ${detail}`); return cond; };
const gap = (name, why) => { gaps++; console.log(`  ⏭️  ${name} — غير مقيس (فجوة معلَنة): ${why}`); };

/** يتّصل بصفحة هدفٍ بعينه: النافذةُ الثانويّةُ صفحةٌ أخرى لا يراها ‏CDP.attach. */
async function attachTo(url, page = true) {
  const c = new CDP(url);
  await new Promise((res, rej) => { c.ws.onopen = res; c.ws.onerror = () => rej(new Error("WS فشل")); });
  c.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && c._pend[m.id]) { c._pend[m.id](m); delete c._pend[m.id]; } };
  if (page) await c.cmd("Runtime.enable");
  return c;
}

/** يطلق التطبيقَ على ملفّ تعريفٍ جديد، وينفّذ الجولة، ثمّ يغلق ما أطلقه وحده. */
async function round(name, settings, body) {
  console.log(`\n▶ ${name}`);
  const root = mkdtempSync(join(tmpdir(), "mihrab-chrome-")), ud = join(root, "ud"), ws = join(root, WORKSPACE);
  mkdirSync(join(ud, "User"), { recursive: true }); mkdirSync(ws);
  writeFileSync(join(ws, "a.txt"), "نصّ\n");
  writeFileSync(join(ud, "User", "settings.json"), JSON.stringify({ "workbench.startupEditor": "none", "update.mode": "none", "telemetry.telemetryLevel": "off", ...settings }));
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  await assertPortFree(PORT);
  // المجلّدُ بخيارٍ لا وسيطًا آخرَ: خيارٌ لا يعرفه المنبعُ (‏--use-mock-keychain) يبتلع ما بعده قيمةً له، ففُتحت النافذةُ على ماك بلا مجلّد.
  const proc = spawn(EXE, [`--user-data-dir=${ud}`, `--extensions-dir=${join(root, "ext")}`, `--remote-debugging-port=${PORT}`, "--skip-release-notes",
    "--disable-updates", "--disable-workspace-trust", ...(MAC ? ["--use-mock-keychain"] : []),
    ...(process.platform === "linux" ? ["--no-sandbox", ...(existsSync("/dev/dri") ? [] : ["--disable-gpu"])] : []), "--folder-uri", pathToFileURL(ws).href], { env, stdio: "ignore", detached: !WIN });
  try {
    let cdp;
    for (const t0 = Date.now(); !cdp;) {
      try { const c = await CDP.attach(PORT); if (await c.evaluate("!!document.querySelector('.part.titlebar .command-center')")) cdp = c; else c.close(); } catch { /* لم يفتح بعد */ }
      if (!cdp) { if (Date.now() - t0 > 120000) throw new Error("لم تُفتح النافذة في دقيقتين"); await sleep(1000); }
    }
    await sleep(4000); // السمةُ امتدادٌ يصل بعد الواجهة
    await body(cdp, async tag => {
      if (!SHOTS) return;
      mkdirSync(SHOTS, { recursive: true });
      const s = await cdp.cmd("Page.captureScreenshot", { format: "png" }, 20000);
      writeFileSync(join(SHOTS, `${process.platform}-${tag}.png`), Buffer.from(s.data, "base64"));
    });
    cdp.close();
  } finally {
    if (WIN) spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
    else { try { process.kill(-proc.pid, "SIGKILL"); } catch { /* أُغلق */ } }
    await sleep(2500);
    if (KEEP) console.log(`  المجلّد: ${root}`); else { try { rmSync(root, { recursive: true, force: true, maxRetries: 5 }); } catch { /* ملفٌّ ما زال مفتوحًا */ } }
  }
}

const RECT = "(e => { const b = e.getBoundingClientRect(); return { l: b.left, r: b.right, w: b.width }; })";
const near = (a, b, tol = 0.75) => Math.abs(a - b) <= tol;
const n1 = v => Math.round(v * 10) / 10;

async function commandCentre(cdp) {
  const g = await cdp.evaluate(`(() => {
    const pick = document.querySelector('.part.titlebar .command-center .command-center-quick-pick'), label = pick?.querySelector('.search-label');
    if (!label) return null;
    const range = document.createRange(); range.selectNodeContents(label); const s = getComputedStyle(pick);
    return { text: label.textContent, dir: s.direction, compact: pick.classList.contains('compact-mode'), pad: [s.paddingLeft, s.paddingRight].map(parseFloat),
      glass: document.querySelector('.monaco-workbench').matches('.modern-ui-frosted-glass:not(.modern-ui-compact)') && !!document.querySelector('.part.titlebar.mihrab-titlebar-card'),
      box: ${RECT}(pick), label: ${RECT}(label), ink: ${RECT}(range) };
  })()`);
  if (!g?.compact) return ok(false, "مركزُ الأوامر مختصرٌ وله تسمية", g ? "ليس في الوضع المختصر" : "لا تسميةَ فيه: تغيّر المنبعُ أو أُخفي");
  const want = g.glass ? 11 : 8, rtl = g.dir === "rtl", pad = rtl ? g.pad[1] : g.pad[0], start = rtl ? g.box.r - g.label.r : g.label.l - g.box.l;
  ok(g.text.includes(WORKSPACE.slice(0, 12)), "مركزُ الأوامر يذكر مساحةَ العمل [T236]", `«${g.text}»`);
  ok(pad === want && start >= want - 0.75, `حشوةُ تسميته ‎${want}px‎ من أوّل الحبّة [T229]`, `الحشوة ${pad}، والتسميةُ على ${n1(start)}`);
  ok(g.label.l >= g.box.l - 0.75 && g.label.r <= g.box.r + 0.75, "التسميةُ لا تخرج من الحبّة", `${n1(g.label.l)}…${n1(g.label.r)} في ${n1(g.box.l)}…${n1(g.box.r)}`);
}

async function lights(cdp, where) {
  const g = await cdp.evaluate(`(() => {
    const t = document.querySelector('.part.titlebar'), wb = document.querySelector('.monaco-workbench');
    const c = [...t.querySelectorAll('.window-controls-container')].filter(e => e.getBoundingClientRect().width > 0);
    return { tahoe: wb.classList.contains('macos-tahoe'), n: c.length, side: c[0]?.parentElement.className.split(' ')[0], box: c[0] && ${RECT}(c[0]), iw: innerWidth,
      sys: (l => (l.getTextInfo?.() ?? l.textInfo)?.direction)(new Intl.Locale(navigator.language)) };
  })()`);
  const tahoe = Number(release().split(".")[0]) >= 25, want = tahoe ? 78 : 70;
  ok(g.tahoe === tahoe, `${where}: صنفُ macOS 26 على إصداره [T231]`, `دارون ${release()}، والصنفُ ${g.tahoe ? "حاضر" : "غائب"}`);
  if (!g.n) return ok(false, `${where}: حاويةُ الإشارات`, "لا حاوية: الأزرارُ تحت الإشارات");
  ok(g.n === 1 && near(g.box.w, want), `${where}: حاويةُ الإشارات ‎${want}px‎ [T231 · T244]`, `${g.n} حاوية، بعرض ${n1(g.box.w)}، في ${g.side} (${n1(g.box.l)}…${n1(g.box.r)} من ${g.iw})`);
  const left = g.box.l < 20, right = g.iw - g.box.r < 20;
  ok(left !== right, `${where}: الحاويةُ عند حافّة النافذة`, left ? "يسارًا" : right ? "يمينًا" : "في الوسط");
}

const DOM_MENU = "[...document.querySelectorAll('.monaco-menu-container, .shadow-root-host')].some(e => (e.shadowRoot ?? e).querySelector('.monaco-menu'))";
async function gear(cdp) {
  const at = await cdp.evaluate("(e => { if (!e) return null; const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })([...document.querySelectorAll('.part.activitybar .codicon-settings-view-bar-icon, .part.activitybar .codicon-settings-gear')].pop())");
  if (!at) return null;
  for (const type of ["mousePressed", "mouseReleased"]) { cdp.cmd("Input.dispatchMouseEvent", { type, x: at[0], y: at[1], button: "left", clickCount: 1 }).catch(() => { /* قائمةُ النظام توقف الصفحة */ }); await sleep(80); }
  for (let i = 0; i < 12; i++) { await sleep(250); try { if (await cdp.evaluate(DOM_MENU, 1500)) return true; } catch { return false; } }
  return false;
}

/** ما يقرؤه المنبعُ نفسُه قبل أن يشغّل الزجاج (‏gpuCompositingState.ts)، من هدف المتصفّح: الصفحةُ لا تعرفه. */
async function gpuCompositing() {
  const { webSocketDebuggerUrl } = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json();
  const c = await attachTo(webSocketDebuggerUrl, false);
  try { return (await c.cmd("SystemInfo.getInfo", {}, 20000)).gpu.featureStatus?.gpu_compositing; } finally { c.close(); }
}

async function glass(cdp) {
  const g = await cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench'), s = getComputedStyle(wb);
    return { on: wb.classList.contains('modern-ui-frosted-glass'), reduced: matchMedia('(prefers-reduced-transparency: reduce)').matches, forced: matchMedia('(forced-colors: active)').matches,
      kind: getComputedStyle(document.documentElement).getPropertyValue('--mihrab-window-backdrop').trim(), shell: s.getPropertyValue('--mihrab-window-shell').trim(), bg: s.backgroundColor };
  })()`);
  // الفجوةُ لما في البيئة وحدها، وتُعرف من غير المقيس. وغيابُ الزجاج في ما عداها عطب.
  if (g.reduced || g.forced) return gap("زجاجُ النافذة", g.reduced ? "الشفافيّةُ مخفَّضةٌ في النظام" : "تباينٌ عالٍ");
  // المنبعُ يطفئ الزجاجَ حين لا يركّب المعالجُ الرسوميُّ الصفحة (‏frostedGlass.contribution.ts)، كأكثر أجهزة CI.
  const gpu = await gpuCompositing();
  if (!gpu) return ok(false, "زجاجُ النافذة", "لا gpu_compositing في SystemInfo.getInfo: لا يُعرف أغيابُ الزجاج من البيئة أم من محراب");
  if (!g.on && gpu !== "enabled") return gap("زجاجُ النافذة", `المعالجُ الرسوميُّ لا يركّب الصفحة (gpu_compositing: ${gpu})`);
  if (!ok(g.on, "زجاجُ محراب مفعَّلٌ افتراضًا", g.on ? "صنفُه على الواجهة" : `صنفُه غائب، وgpu_compositing: ${gpu}`)) return;
  if (!MAC && !(WIN && Number(release().split(".")[2]) >= 22621)) return gap("زجاجُ النافذة", "لا زجاجَ للنافذة على هذا النظام");
  if (!ok(!!g.kind, "النافذةُ تُعلم الصفحةَ بزجاجها [T193]", g.kind || "المتغيّرُ غائب")) return;
  const alpha = Number(/[/,]\s*([\d.]+)\)$/.exec(g.bg)?.[1] ?? 1), want = parseFloat(g.shell) / 100;
  ok(near(alpha, want, 0.02), "القشرةُ شفّافةٌ بقدر المتغيّر، فيُرى زجاجُ النظام [T193]", `${g.kind}، الكثافةُ ${g.shell}، واللونُ ${g.bg}`);
}

async function nativeControls(cdp, shot) {
  // مستطيلُ ما في الحاوية المضادّة للتكبير بوحداتها، والمتاحُ بوحدات الصفحة. والحاويةُ بعرض الشريط، فالنسبةُ بين عرضيهما هي المعامل؛
  // و‏currentCSSZoom لا يصلح: أعطى والواجهةُ مصغَّرةٌ قيمةً غيرَ معامل الحاوية.
  const read = () => cdp.evaluate(`(() => {
    const o = navigator.windowControlsOverlay, a = o?.visible ? o.getTitlebarAreaRect() : null;
    if (!a) return null;
    const bar = document.querySelector('.part.titlebar'), k = ${RECT}(bar).w / ${RECT}(bar.querySelector(':scope > .titlebar-container')).w;
    const all = [...bar.querySelectorAll(':is(.action-item, .window-icon, .menubar-menu-button)')].filter(e => !e.querySelector('.action-item'))
      .map(e => ({ l: (e.getAttribute('aria-label') || e.querySelector('[aria-label]')?.getAttribute('aria-label') || e.textContent || e.className).trim().slice(0, 30), b: ${RECT}(e) }))
      .filter(x => x.b.w > 0).map(x => ({ l: x.l, from: x.b.l * k, to: x.b.r * k }));
    const under = all.filter(x => x.from < a.left - 1 || x.to > a.right + 1);
    return { iw: innerWidth, n: all.length, area: [a.left, a.right].map(Math.round), ink: [Math.min(...all.map(x => x.from)), Math.max(...all.map(x => x.to))].map(Math.round), under: under.map(x => x.l) };
  })()`);
  const said = g => !g.n ? "لا زرَّ في الشريط: تغيّر المنبع" : `المتاحُ ${g.area.join("…")} من ${g.iw}، والأزرارُ ${g.ink.join("…")}${g.under.length ? `، وتحتها: ${g.under.join(" · ")}` : ""}`;
  const g = await read();
  const clear = g => g.n > 0 && g.under.length === 0; // شريطٌ لا يُرى فيه زرٌّ لا يشهد
  if (!g) return WIN ? ok(false, "أزرارُ النظام", "لا طبقةَ أزرارٍ من النظام") : gap("أزرارُ النظام", "لا طبقةَ أزرارٍ من النظام في هذه البيئة");
  ok(clear(g), "لا زرَّ من الصفحة تحت أزرار النظام [T192]", said(g));
  await shot("native");
  for (const [what, tag, code, name, times, grew] of [["مصغَّرةٌ خطوتين", "small", 189, "Minus", 2, false], ["مكبَّرةٌ خطوة", "large", 187, "Equal", 3, true]]) {
    for (let i = 0; i < times; i++) { await key(cdp, code, name, 2); await sleep(300); }
    await sleep(2500);
    const z = await read();
    if (!z || (grew ? z.iw >= g.iw : z.iw <= g.iw)) { ok(false, `وكذلك والواجهةُ ${what}`, z ? `لم يتغيّر التكبير: العرضُ ${z.iw} وكان ${g.iw}` : "غابت الطبقة"); continue; }
    ok(clear(z), `وكذلك والواجهةُ ${what}`, said(z));
    await shot(`native-${tag}`);
  }
}

/** يفتح ملفًّا وينقله إلى نافذةٍ ثانويّة من لوحة الأوامر ⇒ صفحتُها، أو سببُ الإخفاق نصًّا. */
async function auxiliary(cdp) {
  const before = new Set((await listTargets(PORT)).map(t => t.id));
  await key(cdp, 80, "KeyP", MAC ? 4 : 2); await sleep(1200); // ملفٌّ يُنقل
  await cdp.cmd("Input.insertText", { text: "a.txt" }); await sleep(2000); await key(cdp, 13, "Enter");
  for (let i = 0; !(await cdp.evaluate("!!document.querySelector('.part.editor .editor-instance .monaco-editor[data-uri$=\"/a.txt\"]')")); i++) { if (i === 20) return "لم يُفتح a.txt"; await sleep(500); }
  await key(cdp, 112, "F1"); await sleep(1200);
  await cdp.cmd("Input.insertText", { text: "Move Editor into New Window" }); await sleep(2000);
  await key(cdp, 13, "Enter");
  for (let i = 0; i < 20; i++) {
    await sleep(500);
    for (const t of (await listTargets(PORT)).filter(t => t.type === "page" && !before.has(t.id))) {
      const c = await attachTo(t.webSocketDebuggerUrl);
      if (await c.evaluate("!!document.querySelector('.part.titlebar')")) { await sleep(1500); return c; }
      c.close();
    }
  }
  return "لم تُفتح";
}

try {
  await round("الافتراضات", {}, async (cdp, shot) => {
    await shot("default");
    await commandCentre(cdp);
    await glass(cdp);
    if (MAC) {
      await lights(cdp, "النافذة");
      const aux = await auxiliary(cdp);
      if (typeof aux === "string") ok(false, "النافذةُ الثانويّة [T244]", aux); else { await lights(aux, "النافذة الثانويّة"); aux.close(); }
    }
    const menu = await gear(cdp);
    if (menu === null) ok(false, "القائمة", "لا زرَّ إعداداتٍ في شريط الأنشطة");
    else ok(menu, "القائمةُ يرسمها محراب افتراضًا [T242]", menu ? "قائمةُ الترس في الصفحة" : "لا قائمةَ في الصفحة: رسمها النظام");
    await shot("menu");
  });
  if (MAC) await round("قوائمُ النظام", { "window.menuStyle": "native" }, async cdp => {
    const menu = await gear(cdp);
    if (menu === null) ok(false, "قوائمُ النظام", "لا زرَّ إعداداتٍ في شريط الأنشطة");
    else ok(!menu, "من طلب قوائمَ النظام أخذها [T242]", menu ? "القائمةُ في الصفحة" : "لا قائمةَ في الصفحة");
  });
  else await round("أزرارُ النظام بلا زجاج", { "window.controlsStyle": "native", "workbench.modernUIFrostedGlass": false }, nativeControls);
} catch (e) {
  console.error(`❌ خطأ تشغيليّ: ${e.stack ?? e}`);
  process.exit(2);
}
console.log(`\n${passed} نجح · ${gaps} فجوة معلَنة · ${failed} فشل`);
process.exit(failed || (STRICT && gaps) ? 1 : 0);
