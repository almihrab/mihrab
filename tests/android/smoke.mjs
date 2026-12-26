// تجربةُ تطبيق أندرويد على محاكٍ أو هاتفٍ موصول [T393]: يُثبَّت، ويفتح الواجهة، وتعمل طرفيّتُه.
//
//   node tests/android/smoke.mjs --apk <ملفّ> [--serial <جهاز>] [--shot <صورة>]
//
// يثبّت التطبيقَ فوق ما قبله ولا يحذفه، ولا يمسّ إلّا تطبيقَ محراب. ويقيس: بقاءَ المشاريع بعد التحديث، وإقلاعَ المنضدة من اليمين
// في وضع الهاتف [T391]، وأمرًا في الطرفيّة يشغّل Node وripgrep، ومراقبَ الملفّات، وما يُنشأ خارج المحرّر يظهر في المستكشف،
// والبحثَ فيه، وأنّ الخادمَ لا يفتح بلا رمز، وأنّ عمليّةً من عمليّاته لم تنهر، وأنّ المحرّرَ يعود حين يُقتل الخادم. خرج 0 = نجح · 1 = تأكيدٌ فشل · 2 = خطأٌ تشغيليّ.
import { spawnSync } from "node:child_process";
import { existsSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { CDP, flagOrExit, sleep } = await import(pathToFileURL(join(ROOT, "tests", "runtime", "harness.mjs")).href);

const ARGV = process.argv.slice(2);
const APK = flagOrExit(ARGV, "--apk", "", "dist/Mihrab-1.143.1-android-x86_64.apk");
const SERIAL = flagOrExit(ARGV, "--serial", process.env.ANDROID_SERIAL ?? "", "emulator-5554");
const SHOT = flagOrExit(ARGV, "--shot", "", "phone.png");
const APP = "dev.mihrab.android.preview", ACTIVITY = `${APP}/dev.mihrab.android.MainActivity`, PORT = 48627;
const SDK = process.env.ANDROID_HOME ?? process.env.ANDROID_SDK_ROOT ?? "";
const ADB = [join(SDK, "platform-tools", process.platform === "win32" ? "adb.exe" : "adb")].find(p => existsSync(p)) ?? "adb";

const stop = msg => { console.error(`❌ ${msg}`); process.exit(2); };
if (!existsSync(APK)) stop(`لا تطبيقَ في «${APK}» — مرِّر --apk`);

/** أمرُ adb ⇒ خرجُه. وما كان ثنائيًّا يُطلب بـbinary. */
function adb(args, { binary = false, allowFail = false, timeout = 60000 } = {}) {
  const r = spawnSync(ADB, [...(SERIAL ? ["-s", SERIAL] : []), ...args], { encoding: binary ? "buffer" : "utf8", timeout, maxBuffer: 1 << 28 });
  if (r.status !== 0 && !allowFail) throw new Error(`adb ${args.slice(0, 3).join(" ")}: ${String(r.stderr || r.stdout || r.error?.message).trim().slice(-300)}`);
  return r.stdout;
}

async function until(what, read, timeout) {
  let why = "";
  for (const t0 = Date.now(); Date.now() - t0 < timeout; await sleep(500)) {
    try { const v = await read(); if (v) return v; why = ""; } catch (e) { why = `: ${e.message}`; }
  }
  throw new Error(`${what} لم يحدث في ${timeout / 1000} ث${why}`);
}

const freePort = () => new Promise(res => { const s = createServer(); s.listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => res(port)); }); });

const STATE = `(() => { return { bench: !!document.querySelector('.monaco-workbench .part.editor'), phone: !!document.querySelector('.monaco-workbench.mihrab-phone'),
    dir: document.documentElement.dir, width: innerWidth }; })()`;

let failed = 0;
const skip = name => console.log(`  ⏭️ لم يُقَس: ${name}`);
const ok = (cond, name) => { if (!cond) failed++; console.log(`  ${cond ? "✅" : "❌"} ${name}`); };

const inApp = (...sh) => adb(["shell", `run-as ${APP} sh -c '${sh.join("; ")}'`], { allowFail: true });
// يشترك ويلغي بأنماطِ تجاهلٍ كما يفعل المحرّر: بها ينهار مراقبٌ اختلطت فيه مكتبةُ C++ بما في Node (‏build_apk.py).
const WATCH = String.raw`const w = require(process.env.HOME.replace(/home$/, "mihrab") + "/node_modules/@parcel/watcher/build/Release/watcher.node"), fs = require("fs"), dir = __filename + ".d";
fs.mkdirSync(dir, { recursive: true });
const o = { backend: "inotify", ignoreGlobs: ["^(?:(?:^|.*\/)\.git\/objects(?:\/.*|$))$", "^(?:.*\/node_modules\/[^/]*\/(?:a|b|c)+)$", "^(?!\.)(?=.)[^/]*?\.tmp$"] }, f = () => {};
(async () => { for (let i = 0; i < 400; i++) { await w.subscribe(dir, f, o); await w.unsubscribe(dir, f, o); } fs.rmdirSync(dir); console.log("watched 400"); process.exit(); })();`;
const PROJECTS = "files/home/projects", KEPT = `${PROJECTS}/.smoke-kept`;

(async () => {
  const kept = inApp(`echo kept > ${KEPT}`, `cat ${KEPT}`).trim() === "kept";
  try {
    adb(["install", "-r", APK], { timeout: 300000 });
  } catch (e) {
    throw /UPDATE_INCOMPATIBLE/.test(e.message) ? new Error("على الجهاز نسخةٌ موقَّعةٌ بمفتاحٍ آخر. لا تحذفها قبل أن تحفظ مشاريعَها: «مفتاح التوقيع» في android/README.md") : e;
  }
  adb(["shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS"], { allowFail: true }); // وإلّا غطّى سؤالُ الإذن الشاشة
  adb(["shell", "am", "force-stop", APP]);
  const t0 = Date.now();
  adb(["shell", "am", "start", "-n", ACTIVITY]);
  const pid = await until("فتحُ صفحة الويب في التطبيق", () => {
    const p = adb(["shell", "pidof", APP], { allowFail: true }).trim();
    return p && adb(["shell", "cat", "/proc/net/unix"]).includes(`webview_devtools_remote_${p}`) && p;
  }, 240000);
  const port = await freePort(), door = await freePort();
  adb(["forward", `tcp:${port}`, `localabstract:webview_devtools_remote_${pid}`]);
  adb(["forward", `tcp:${door}`, `tcp:${PORT}`]);
  const pages = async () => (await fetch(`http://127.0.0.1:${port}/json/list`).then(r => r.json())).filter(t => t.type === "page" && t.url.startsWith(`http://127.0.0.1:${PORT}/`));
  let cdp, at;
  const attach = async page => {
    cdp?.close();
    cdp = new CDP(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => { cdp.ws.onopen = res; cdp.ws.onerror = () => rej(new Error("تعذّر الاتّصال بالصفحة")); });
    cdp.ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && cdp._pend[m.id]) { cdp._pend[m.id](m); delete cdp._pend[m.id]; } };
    at = page.id;
  };
  // المحرّرُ في الصفحة المفتوحة الآن: قد يعيد التطبيقُ فتحَها ونحن ننتظر.
  const editor = (what, timeout, not) => until(what, async () => {
    const page = (await pages()).find(t => t.id !== not);
    if (page && page.id !== at) await attach(page);
    return page && (await cdp.evaluate(STATE)).bench;
  }, timeout);
  const word = `smoke${pid}x`, fresh = `${PROJECTS}/0-${word}`; // مجلّدٌ لا ملفّ: المجلّداتُ أوّلًا، وما تحت الشاشة لا يُرسم
  try {
    // السجلُّ يبقى بين التشغيلات، ولكلٍّ سطرُ «──». فإن تغيّر سطرُه فقد سقط الخادمُ نفسُه.
    const log = () => inApp("cat files/server.log").split(/^── /m).pop(), born = log().split("\n")[0];
    await editor("إقلاعُ المنضدة", 180000);
    console.log(`▶ المنضدةُ بعد ${Math.round((Date.now() - t0) / 1000)} ث`);
    await sleep(3000);
    const s = await cdp.evaluate(STATE);
    ok(s.dir === "rtl", `الواجهةُ من اليمين (${s.dir})`);
    if (s.width < 640) ok(s.phone, `وضعُ الهاتف يعمل بعرض ${s.width}`); else skip(`وضعُ الهاتف: الشاشةُ بعرض ${s.width}`);
    if (kept) ok(inApp(`cat ${KEPT}`).trim() === "kept", "المشاريعُ باقيةٌ بعد التحديث"); else skip("بقاءُ المشاريع: التطبيقُ لم يكن مثبَّتًا");
    // «طرفيّةٌ جديدة» (‏Ctrl+Shift+`) كما تصل من لوحة مفاتيح: ‏Ctrl+` وحدَها تُخفي لوحةً استُعيدت مفتوحة. وتُعاد حتّى تظهر: المنضدةُ
    // تُرسم قبل أن تعمل اختصاراتُها.
    const press = async (type, k) => { await cdp.cmd("Input.dispatchKeyEvent", { type, ...k }); await cdp.cmd("Input.dispatchKeyEvent", { ...k, type: "keyUp", text: undefined }); };
    // أثرُ الأمر ملفٌّ يُقرأ من التطبيق نفسِه، والكتابةُ تُعاد: لا علامةَ في الصفحة على أنّ الصدفةَ صارت تقرأ.
    const mark = `smoke-${pid}.txt`, watch = `smoke-${pid}.js`;
    inApp(`echo ${Buffer.from(WATCH).toString("base64")} | base64 -d > files/home/${watch}`);
    const read = () => adb(["shell", "run-as", APP, "cat", `files/home/${mark}`], { allowFail: true });
    let typed = 0, asked = 0;
    const text = await until("أمرُ الطرفيّة", async () => {
      const now = read();
      if (/end\s*$/.test(now)) return now;
      const st = await cdp.evaluate(`(() => {
        // سؤالُ الثقة بالمجلّد يسبق أوّلَ طرفيّةٍ في تطبيقٍ جديد.
        [...document.querySelectorAll('.monaco-dialog-box .monaco-button')].find(b => b.innerText.startsWith('الموافقة'))?.click();
        if (document.querySelector('.monaco-dialog-box')) return 'dialog';
        return !document.querySelector('.xterm') ? 'none' : document.activeElement?.closest('.xterm') ? 'ready' : 'unfocused';
      })()`);
      if ((st === "none" || st === "unfocused") && Date.now() - asked > 10000) { // لوحةٌ استُعيدت مفتوحةً قد لا يكون المؤشّرُ فيها
        asked = Date.now();
        await press("rawKeyDown", { modifiers: 10, key: "~", code: "Backquote", windowsVirtualKeyCode: 192 });
      }
      if (st === "ready" && !now && Date.now() - typed > 5000) { // قد تتأخّر الطرفيّةُ فتجتمع النسخ: الأولى وحدَها تعمل
        typed = Date.now();
        await cdp.cmd("Input.insertText", { text: `test -e ~/${mark} || { echo start; node -p "6*7"; rg --version; node ~/${watch}; echo end; } > ~/${mark} 2>&1` });
        await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
      }
      return false;
    }, 180000).catch(e => e.message);
    adb(["shell", "run-as", APP, "rm", "-f", `files/home/${mark}`, `files/home/${watch}`], { allowFail: true });
    ok(/^42\r?$/m.test(text), `‏Node يعمل في الطرفيّة (${text.trim().split("\n")[1]?.trim() ?? text})`);
    ok(/ripgrep \d/.test(text), "‏ripgrep يعمل في الطرفيّة");
    ok(/^watched 400\r?$/m.test(text), "مراقبُ الملفّات يحتمل 400 اشتراكٍ وإلغاءٍ ولا ينهار");
    // ملفٌّ يُكتب من خارج المحرّر لا يظهر إلّا بمراقب الملفّات (‏watcher.node)، والبحثُ في المشروع يشغّل ripgrep من مسارٍ غير مسار الطرفيّة.
    const shows = (what, sel, timeout) => until(what, () => cdp.evaluate(`[...document.querySelectorAll('${sel}')].some(e => e.innerText.includes('${word}'))`), timeout).then(() => true, () => false);
    const chord = letter => press("rawKeyDown", { modifiers: 10, key: letter, code: `Key${letter}`, windowsVirtualKeyCode: letter.charCodeAt(0) });
    await chord("E");
    await until("المستكشف", () => cdp.evaluate("!!document.querySelector('.explorer-folders-view')"), 15000);
    await sleep(1000);
    inApp(`mkdir ${fresh}; echo ${word} > ${fresh}/${word}.txt`);
    ok(await shows("الملفُّ في المستكشف", ".explorer-folders-view .monaco-list-row", 20000), "ما يُنشأ خارج المحرّر يظهر في المستكشف وحدَه");
    await chord("F");
    await until("حقلُ البحث", () => cdp.evaluate("!!document.activeElement?.closest('.search-view')"), 15000);
    await cdp.cmd("Input.insertText", { text: word });
    await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    ok(await shows("نتيجةُ البحث", ".search-view .monaco-list-row", 20000), "البحثُ في المشروع يجد ما فيه");

    const bare = (await fetch(`http://127.0.0.1:${door}/`, { redirect: "manual" })).status;
    ok(bare === 403, `الخادمُ لا يفتح بلا رمز (${bare})`);
    // الخادمُ يعيد تشغيلَ ما ينهار من عمليّاته، فلا يظهر الانهيارُ إلّا في سجلّه.
    const said = log(), crash = said.split("\n").find(l => / crashed with |signal: SIG(ABRT|SEGV|BUS|ILL)/.test(l)) ?? (born && said.startsWith(born) ? "" : "بدأ الخادمُ من جديد");
    ok(!crash, `لا عمليّةَ من عمليّات الخادم انهارت${crash ? ` — ${crash.trim()}` : ""}`);
    // كما يقتله النظامُ حين تضيق الذاكرة. والصفحةُ الجديدةُ دليلُ العودة: القديمةُ تبقى ظاهرةً وهي مقطوعة.
    const server = inApp("ps -A -o PID,ARGS").split("\n").find(l => l.includes("/server-main.js"))?.trim().split(/\s+/)[0];
    inApp(`kill -9 ${server}`);
    const fell = Date.now();
    const back = await editor("المنضدةُ بعد سقوط الخادم", 90000, at).catch(() => false);
    ok(server && back && (await pages()).length === 1, `يُقتل الخادمُ فيعود المحرّرُ وحدَه (${Math.round((Date.now() - fell) / 1000)} ث)`);
  } finally {
    inApp(`rm -f ${KEPT}; rm -rf ${fresh} files/home/smoke-${pid}.js.d`);
    if (SHOT) writeFileSync(SHOT, adb(["exec-out", "screencap", "-p"], { binary: true, allowFail: true }) ?? "");
    cdp?.close();
    for (const p of [port, door]) adb(["forward", "--remove", `tcp:${p}`], { allowFail: true });
  }
  process.exit(failed ? 1 : 0);
})().catch(e => {
  console.error(`❌ خطأٌ تشغيليّ: ${e.message}`);
  try { console.error(adb(["shell", "run-as", APP, "tail", "-n", "20", "files/server.log"], { allowFail: true })); } catch { /* */ }
  process.exit(2);
});
