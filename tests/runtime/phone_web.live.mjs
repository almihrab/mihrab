// L3 حيّ ‏[T392]: وضعُ الهاتف في محراب المتصفّح كما يُبنى — خادمُه نفسُه، ومتصفّحٌ بلا واجهةٍ بمقاس هاتف.
//
// يفشل إن غاب الصنفُ أو مفتاحُ السياق أو حجمُ الخطّ على الهاتف، أو بلغ شيءٌ منها الحاسوبَ أو الجهازَ اللوحيّ.
// الحالاتُ والحُكمُ في phone_web_rules.mjs. ويفتح نافذةً لكلّ حالة، ثلاثًا معًا، في دقيقةٍ إلى دقيقتين.
//
// ويلزم كروم أو Edge، وبايثون (يحزم الإضافتين المعينتين).
//
// الاستعمال: node tests/runtime/phone_web.live.mjs [--server .upstream/vscode-reh-web-linux-x64] [--browser <مسار كروم>]
//            [--only phone,fold] [--shots <مجلّدُ صور ما فشل>] [--keep] [--port N]
// خرج 0 = نجح · 1 = تأكيدٌ فشل · 2 = خطأٌ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { CDP, sleep, portArgOrExit, assertPortFree, flagOrExit } from "./harness.mjs";
import { CASES, consoleError, mismatch, settle } from "./phone_web_rules.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const ARGV = process.argv.slice(2);
const WIN = process.platform === "win32";
const OS = { win32: "win32", darwin: "darwin" }[process.platform] ?? "linux";
const SERVER = flagOrExit(ARGV, "--server", join(ROOT, ".upstream", `vscode-reh-web-${OS}-${process.arch}`), "D:/…/vscode-reh-web-win32-x64");
const BROWSER = flagOrExit(ARGV, "--browser", ["/usr/bin/google-chrome", "/usr/bin/chromium", "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].find(p => existsSync(p)) ?? "", "/usr/bin/google-chrome");
const ONLY = flagOrExit(ARGV, "--only", "", "phone,fold").split(",").filter(Boolean);
const SHOTS = flagOrExit(ARGV, "--shots", "", "shots");
const PORT = portArgOrExit(ARGV, 9352);
const KEEP = ARGV.includes("--keep");
const PARALLEL = 3;
const MOBILE_UA = "Mozilla/5.0 (Linux; Android 16; SM-A065F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Mobile Safari/537.36";
const DESKTOP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36";
const MACHINE = {
  "workbench.startupEditor": "none", "workbench.secondarySideBar.defaultVisibility": "hidden",
  "terminal.integrated.gpuAcceleration": "off", // خطُّ الطرفيّة يُقرأ من عناصر الصفحة، لا من لوحة رسم
};

const stop = msg => { console.error(`❌ ${msg}`); process.exit(2); };
const node = join(SERVER, WIN ? "node.exe" : "node"), main = join(SERVER, "out", "server-main.js");
if (!existsSync(node) || !existsSync(main)) stop(`لا خادمَ ويبٍ مبنيًّا في ${SERVER} — مرِّر --server`);
if (!BROWSER || !existsSync(BROWSER)) stop("لا كروم على هذا الجهاز — مرِّر --browser");
const unknown = ONLY.filter(id => !CASES.some(c => c.id === id));
if (unknown.length) stop(`حالةٌ لا وجودَ لها: ${unknown.join(", ")} — والموجود: ${CASES.map(c => c.id).join(", ")}`);
const cases = CASES.filter(c => !ONLY.length || ONLY.includes(c.id));

const children = [];
const start = (cmd, args, opts) => {
  const p = spawn(cmd, args, { ...opts, detached: !WIN });
  p.once("error", e => { p.failed = e; }); // ملفٌّ موجودٌ لا يُنفَّذ
  children.push(p);
  return p;
};
/** يُنهي شجرةَ العمليّة كلَّها وينتظر خروجَها [TST-09]. */
async function killTree(proc) {
  if (proc.failed || proc.exitCode !== null || proc.signalCode !== null) return;
  const gone = new Promise(res => proc.once("exit", res));
  if (WIN) spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
  else try { process.kill(-proc.pid, "SIGKILL"); } catch { /* */ }
  await Promise.race([gone, sleep(10000)]);
}

async function until(what, read, timeout = 60000, detail = () => "") {
  for (const t0 = Date.now(); ;) {
    let v, why = "";
    try { v = await read(); } catch (e) { why = `: ${e.message}`; }
    if (v) return v;
    if (Date.now() - t0 > timeout) throw new Error(`${what} لم يحدث في ${timeout / 1000} ث${why}${detail()}`);
    await sleep(300);
  }
}

/** خادمٌ بمجلّد بياناتٍ جديدٍ ومعه المُعين مثبَّتًا ⇒ أصلُ عنوانه. */
async function startServer(tmp, name, helper) {
  const data = join(tmp, name);
  mkdirSync(join(data, "data", "Machine"), { recursive: true });
  writeFileSync(join(data, "data", "Machine", "settings.json"), JSON.stringify(MACHINE), "utf8");
  const common = ["--accept-server-license-terms", "--server-data-dir", data];
  /** يشغّل الخادمَ بهذه الوسائط، وينتظر ما يعطيه ‏read من سجلّه ورمزِ خروجه. وآخرُ السجلّ في رسالة الخطأ إن خرج أو عُلِّق. */
  const run = async (what, args, read) => {
    const proc = start(node, [main, ...common, ...args], { stdio: ["ignore", "pipe", "pipe"] });
    let log = "";
    for (const s of [proc.stdout, proc.stderr]) s.on("data", d => { log += d; });
    const last = () => `\n${log.slice(-1500)}`;
    const got = await until(what, () => read(log, proc.exitCode) || ((proc.failed || proc.exitCode !== null || proc.signalCode !== null) && { gone: true }), 120000, last);
    if (got.gone) throw new Error(`${what}: ${proc.failed?.message ?? `خرج بـ${proc.exitCode ?? proc.signalCode}`}${last()}`);
    return got;
  };
  await run("تثبيتُ المُعين", ["--install-extension", helper], (_log, code) => code === 0);
  const port = await run("إقلاعُ الخادم", ["--host", "127.0.0.1", "--port", "0", "--without-connection-token", "--disable-workspace-trust"],
    log => /Extension host agent listening on (\d+)/.exec(log)?.[1]);
  return `127.0.0.1:${port}`;
}

const STATE = `(() => {
  const px = s => { const e = document.querySelector(s); return e ? getComputedStyle(e).fontSize : null; };
  const line = document.querySelector('.part.editor .monaco-editor .view-line > span');
  const box = e => e?.getBoundingClientRect(), sheet = document.querySelector('.mihrab-hover-sheet'), body = sheet?.querySelector('.body');
  const s = box(sheet), b = box(body), menu = document.querySelector('.mihrab-menu-sheet .mihrab-menu-head') && document.querySelectorAll('.mihrab-menu-sheet .action-menu-item');
  return { phone: !!document.querySelector('.monaco-workbench.mihrab-phone'), font: px('.part.editor .monaco-editor .view-line'),
    term: px('.terminal-wrapper .xterm-rows'), dir: line && getComputedStyle(line).direction,
    sheet: sheet && (sheet.classList.contains('full') ? 'full' : 'half'), title: sheet?.querySelector('.title')?.textContent,
    body: !!b && b.height > 0 && b.top >= s.top && b.bottom <= s.bottom + 1 && !!body.innerText.trim() && !body.querySelector('.hover-row.empty'), menu: menu && menu.length };
})()`;

// ما بين بدء إعادة التحميل وذهاب الصفحة: تُسجَّل كلُّ لحظةٍ فيه والمنضدةُ ظاهرة، وكم منها غاب فيها الصنف. وتبقى في sessionStorage بعد الذهاب.
const WATCH_AND_RELOAD = `(() => {
  const seen = { all: 0, lost: 0 };
  globalThis.__phoneProbeOld = true; // تذهب مع الصفحة
  addEventListener('beforeunload', () => setInterval(() => {
    if (!document.querySelector('.monaco-workbench')) return;
    seen.all++; if (!document.querySelector('.monaco-workbench.mihrab-phone')) seen.lost++;
    sessionStorage.setItem('phone-probe', JSON.stringify(seen));
  }, 50));
  setTimeout(() => location.reload(), 0);
})()`;
const RELOAD_DELAY = 2000; // يُؤخَّر جوابُ الخادم: على شبكةٍ محلّيّةٍ تذهب الصفحةُ قبل أن تُقرأ

/** يملأ ‏results خطوةً خطوة: ما قيس قبل خطأٍ تشغيليٍّ يبقى حُكمًا. */
async function runCase(c, origin, tmp, late, results) {
  const folder = join(tmp, `ws-${c.id}`), portFile = join(folder, ".phone-probe-port");
  mkdirSync(folder, { recursive: true });
  writeFileSync(join(folder, "a.js"), "const a = 1;\nconsole.log(a);\n", "utf8");
  writeFileSync(join(folder, "a.alif"), "دالة مرحبا():\n    اطبع(\"سلام\")\n", "utf8");
  const browser = await fetch(`http://127.0.0.1:${PORT}/json/version`).then(r => r.json());
  const root = await connect(browser.webSocketDebuggerUrl);
  // نافذةٌ لكلّ حالةٍ بتخزينٍ وحدَها: تبويبٌ في الخلفيّة لا يُرسَم.
  const { browserContextId } = await root.cmd("Target.createBrowserContext");
  const { targetId } = await root.cmd("Target.createTarget", { url: "about:blank", newWindow: true, browserContextId });
  const cdp = await connect(`ws://127.0.0.1:${PORT}/devtools/page/${targetId}`);
  let at = "الفتح"; // أين وقع الخطأ
  const setSize = s => cdp.cmd("Emulation.setDeviceMetricsOverride", { width: s.w, height: s.h, screenWidth: s.sw, screenHeight: s.sh, deviceScaleFactor: 1, mobile: c.mobile });
  const ask = async (action, args = {}) => {
    const port = readFileSync(portFile, "utf8");
    const r = await fetch(`http://127.0.0.1:${port}`, { method: "POST", body: JSON.stringify({ action, ...args }), signal: AbortSignal.timeout(60000) }).then(x => x.json());
    if (r.error) throw new Error(`${action}: ${r.error}`);
    return r.value;
  };
  const errors = [];
  let onRequest;
  cdp.onEvent = m => {
    const text = consoleError(m);
    if (text) errors.push(text.slice(0, 300));
    if (m.method === "Fetch.requestPaused") onRequest(m.params);
  };
  const read = async () => ({ ...await cdp.evaluate(STATE), keys: await ask("keys"), answer: await ask("answer"), errors: errors.slice(0, 3).join(" | ") });
  /** لمسةٌ في وسط عنصرٍ تنزل ‏dy بكسلًا. */
  const touch = async (selector, dy = 0) => {
    const at = await until(`ظهورُ ${selector}`, () => cdp.evaluate(`(() => { const r = document.querySelector(${JSON.stringify(selector)})?.getBoundingClientRect(); return r?.height ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null; })()`), 20000);
    const send = (type, y) => cdp.cmd("Input.dispatchTouchEvent", { type, touchPoints: y === undefined ? [] : [{ x: at.x, y }] });
    await send("touchStart", at.y);
    for (let i = 1; dy && i <= 5; i++) await send("touchMove", at.y + dy * i / 5);
    await send("touchEnd");
  };
  const act = async (d = {}) => {
    if (d.size) await setSize(d.size);
    if (d.open) await ask("open", { file: d.open });
    if (d.terminal) await ask("terminal");
    if (d.set) await ask("set", d.set);
    if (d.install) {
      await ask("install", { vsix: late });
      await until("تسجيلُ افتراض الإضافة", () => ask("defaultOf", { key: "phoneProbeLate.registered" }));
    }
    if (d.hover) await ask("hover", { character: d.hover });
    if (d.tap) await touch(d.tap);
    if (d.drag) await touch(d.drag, 120);
    if (d.done) {
      await ask("input", { value: d.done });
      await until("حقلُ الإدخال", () => cdp.evaluate(`document.activeElement?.closest(".quick-input-widget") && document.activeElement.value === ${JSON.stringify(d.done)}`), 20000);
      // بلا ‏code، كما تصل «تم» من لوحة مفاتيح الشاشة في كروم أندرويد.
      const k = { key: "Enter", windowsVirtualKeyCode: 13 };
      await cdp.cmd("Input.dispatchKeyEvent", { type: "rawKeyDown", ...k });
      await cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", ...k });
    }
    if (d.key) {
      // من المحرّر: الطرفيّةُ على لينكس ترسل Ctrl+Alt إلى الصدفة ولا تبلّغه محراب، فيُقرأ 0 دائمًا.
      await ask("open", { file: "a.js" });
      const k = { modifiers: 1 | 2 | 8, key: "F9", code: "F9", windowsVirtualKeyCode: 120 };
      await cdp.cmd("Input.dispatchKeyEvent", { type: "rawKeyDown", ...k });
      await cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", ...k });
    }
  };
  try {
    await cdp.cmd("Runtime.enable"); await cdp.cmd("Page.enable"); await cdp.cmd("Log.enable");
    if (c.mobile) await cdp.cmd("Emulation.setTouchEmulationEnabled", { enabled: true });
    await cdp.cmd("Emulation.setUserAgentOverride", c.mobile ? { userAgent: MOBILE_UA, platform: "Linux armv8l" } : { userAgent: DESKTOP_UA, platform: "Win32" });
    await setSize(c.at);
    const path = folder.replaceAll("\\", "/").replace(/^(?=[A-Za-z]:)/, "/");
    await cdp.cmd("Page.navigate", { url: `http://${origin}/?folder=${encodeURIComponent(path)}` }, 30000);
    await until("عملُ المُعين", () => existsSync(portFile), 90000);
    await ask("open", { file: "a.js" });
    for (const s of c.steps) {
      at = s.name;
      if (s.do?.reload) {
        onRequest = p => setTimeout(() => cdp.cmd("Fetch.continueRequest", { requestId: p.requestId }).catch(() => {}), RELOAD_DELAY);
        await cdp.cmd("Fetch.enable", { patterns: [{ urlPattern: "*", resourceType: "Document" }] });
        rmSync(portFile); // المُعينُ يعود بمنفذٍ جديد
        await cdp.evaluate(WATCH_AND_RELOAD);
        // العدُّ بعد أن تذهب الصفحة: قبله يفوت ما يزول في آخرها.
        const { seen } = await until("ذهابُ الصفحة", () => cdp.evaluate("!globalThis.__phoneProbeOld && { seen: JSON.parse(sessionStorage.getItem('phone-probe')) ?? { all: 0, lost: 0 } }"));
        const bad = mismatch(s.see, seen);
        if (!bad && seen.all < 10) throw new Error(`قُرئت الصفحةُ ${seen.all} مرّةً وهي ذاهبة، ولا يكفي للحكم`);
        results.push([s.name, bad]);
        await until("عودةُ المُعين", () => existsSync(portFile), 90000);
        continue;
      }
      await act(s.do);
      results.push([s.name, await settle(read, s.see, { sleep })]);
    }
  } catch (e) {
    e.message = `${c.name} (${at}): ${e.message}`;
    throw e;
  } finally {
    if ((SHOTS || KEEP) && (results.length < c.steps.length || results.some(r => r[1]) || KEEP)) try {
      mkdirSync(SHOTS || tmp, { recursive: true });
      const shot = await cdp.cmd("Page.captureScreenshot", { format: "png" });
      writeFileSync(join(SHOTS || tmp, `${c.id}.png`), Buffer.from(shot.data, "base64"));
    } catch { /* */ }
    try { await root.cmd("Target.disposeBrowserContext", { browserContextId }); } catch { /* */ }
    cdp.close(); root.close();
  }
}

async function connect(url) {
  const cdp = new CDP(url);
  await new Promise((res, rej) => { cdp.ws.onopen = res; cdp.ws.onerror = () => rej(new Error("تعذّر الاتّصال بالمتصفّح")); });
  cdp.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && cdp._pend[m.id]) { cdp._pend[m.id](m); delete cdp._pend[m.id]; } else cdp.onEvent?.(m); };
  return cdp;
}

(async () => {
  console.log(`▶ الخادم: ${SERVER}`);
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-phone-"));
  const wipe = () => rmSync(tmp, { recursive: true, force: true, maxRetries: 10, retryDelay: 500 });
  await assertPortFree(PORT, wipe);
  let failed = 0, passed = 0;
  const broke = [];
  const t0 = Date.now();
  try {
    const pack = name => {
      const out = join(tmp, `${name}.vsix`);
      const r = spawnSync(WIN ? "python" : "python3", [join(HERE, "net", "helpers.py"), "vsix", join(HERE, "phone", name), out], { encoding: "utf8" });
      if (r.status !== 0) throw new Error(`تعذّر حزمُ ${name}: ${r.stderr || r.error?.message}`);
      return out;
    };
    const helper = pack("helper"), late = pack("late");
    start(BROWSER, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${join(tmp, "browser")}`, "--no-first-run", "--no-default-browser-check",
      "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
      ...(process.env.CI ? ["--no-sandbox"] : []), "about:blank"], { stdio: "ignore" });
    const wanted = [...(cases.some(c => !c.alone) ? ["shared"] : []), ...cases.filter(c => c.alone).map(c => c.id)];
    const origins = Object.fromEntries(await Promise.all(wanted.map(async n => [n, await startServer(tmp, `srv-${n}`, helper)])));
    await until("إقلاعُ المتصفّح", () => fetch(`http://127.0.0.1:${PORT}/json/version`).then(r => r.ok));
    const queue = [...cases], done = new Map(cases.map(c => [c.id, []]));
    await Promise.all(Array.from({ length: PARALLEL }, async () => {
      for (let c; (c = queue.shift());) await runCase(c, origins[c.alone ? c.id : "shared"], tmp, late, done.get(c.id)).catch(e => { broke.push(e); });
    }));
    for (const c of cases) for (const [name, bad] of done.get(c.id)) {
      if (bad) failed++; else passed++;
      console.log(`  ${bad ? "❌" : "✅"} ${c.name}: ${name}${bad ? ` — ${bad}` : ""}`);
    }
  } catch (e) { broke.push(e); }
  for (const p of children) await killTree(p);
  if (KEEP) console.log(`▶ أُبقي المجلّد: ${tmp}`);
  else try { wipe(); } catch (e) { console.log(`▶ تعذّر حذفُ ${tmp}: ${e.code || e.message}`); }
  for (const e of broke) console.error(`❌ خطأٌ تشغيليّ: ${e.message}`);
  console.log(`\n${passed} نجح · ${failed} فشل · ${Math.round((Date.now() - t0) / 1000)} ث`);
  process.exit(failed ? 1 : broke.length ? 2 : 0);
})().catch(e => { console.error(`❌ خطأٌ تشغيليّ: ${e.message}`); process.exit(2); });
