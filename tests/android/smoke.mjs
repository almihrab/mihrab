// تجربةُ تطبيق أندرويد على محاكٍ أو هاتفٍ موصول [T393]: يُثبَّت، ويفتح الواجهة، وتعمل طرفيّتُه.
//
//   node tests/android/smoke.mjs --apk <ملفّ> [--serial <جهاز>] [--shot <صورة>] [--again]
//
// يثبّت التطبيقَ فوق ما قبله ولا يحذفه، ولا يمسّ إلّا تطبيقَ محراب، إلّا حجمَ خطّ النظام واتّجاهَ الشاشة: يغيّرهما على المحاكي وحدَه ثمّ يعيدهما. ومع
// ‎--again‎ يفشل إن لم يكن التطبيقُ مثبَّتًا من قبل. ويقيس: بقاءَ المشاريع بعد التحديث، وإقلاعَ المنضدة من اليمين
// في وضع الهاتف [T391]، وأمرًا في الطرفيّة يشغّل Node وripgrep، ومراقبَ الملفّات، وما يُنشأ خارج المحرّر يظهر في المستكشف،
// والبحثَ فيه، ولوحةَ المفاتيح وزرَّ الرجوع وخطَّ النظام [T394]، وإيقافَ أمرٍ من صفّ الطرفيّة [T396]، وزرَّ التشغيل والإيقاف [T365]،
// والتكبيرَ بإصبعين [T407]، وبطاقةَ الخطأ [T403]، والهاتفَ بالعرض [T409]، والإيداعَ من شاشة التغييرات [T367]، وأنّ الخادمَ لا يفتح بلا رمز، وأنّ عمليّةً من عمليّاته لم تنهر، وأنّ المحرّرَ يعود حين يُقتل الخادم. خرج 0 = نجح · 1 = تأكيدٌ فشل · 2 = خطأٌ تشغيليّ.
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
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
const put = (path, text) => inApp(`echo ${Buffer.from(text).toString("base64")} | base64 -d > ${path}`); // بلا تنصيصٍ يفسده الأمرُ من حوله
const PROJECTS = "files/home/projects", KEPT = `${PROJECTS}/.smoke-kept`, KEEPER = "files/mihrab/extensions/smoke-keeper";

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
  let cdp, at, scale;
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
  const word = `smoke${pid}x`, loop = `0-${word}.js`, broken = `1-${word}.js`, fresh = `${PROJECTS}/0-${word}`; // مجلّدٌ لا ملفّ: المجلّداتُ أوّلًا، وما تحت الشاشة لا يُرسم
  try {
    // السجلُّ يبقى بين التشغيلات، ولكلٍّ سطرُ «──». فإن تغيّر سطرُه فقد سقط الخادمُ نفسُه.
    const log = () => inApp("cat files/server.log").split(/^── /m).pop(), born = log().split("\n")[0];
    await editor("إقلاعُ المنضدة", 180000);
    console.log(`▶ المنضدةُ بعد ${Math.round((Date.now() - t0) / 1000)} ث`);
    await sleep(3000);
    const s = await cdp.evaluate(STATE);
    ok(s.dir === "rtl", `الواجهةُ من اليمين (${s.dir})`);
    if (s.width < 640) ok(s.phone, `وضعُ الهاتف يعمل بعرض ${s.width}`); else skip(`وضعُ الهاتف: الشاشةُ بعرض ${s.width}`);
    if (kept) ok(inApp(`cat ${KEPT}`).trim() === "kept", "المشاريعُ باقيةٌ بعد التحديث"); else if (ARGV.includes("--again")) ok(false, "التطبيقُ مثبَّتٌ من قبل، فيُقاس بقاءُ المشاريع"); else skip("بقاءُ المشاريع: التطبيقُ لم يكن مثبَّتًا");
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
    // [T884] ما يسأله التطبيقُ عن السمة، بنصّه من مصدره: لو تغيّرت أسماءُ السمات في المنبع لانتظر كلُّ فتحٍ عشرَ ثوانٍ، والمحرّرُ يظهر بعدها فلا يُلحظ.
    const [, dressed] = /evaluateJavascript\("(\(w=>.+?)", state/.exec(readFileSync(join(ROOT, "android", "src", "dev", "mihrab", "android", "MainActivity.java"), "utf8"));
    const theme = await cdp.evaluate(dressed);
    ok(theme === "up", `شاشةُ الانتظار تعرف سمةَ المحرّر حين تصل (${theme})`);
    // ملفٌّ يُكتب من خارج المحرّر لا يظهر إلّا بمراقب الملفّات (‏watcher.node)، والبحثُ في المشروع يشغّل ripgrep من مسارٍ غير مسار الطرفيّة.
    const shows = (what, sel, timeout) => until(what, () => cdp.evaluate(`[...document.querySelectorAll('${sel}')].some(e => e.innerText.includes('${word}'))`), timeout).then(() => true, () => false);
    const chord = letter => press("rawKeyDown", { modifiers: 10, key: letter, code: `Key${letter}`, windowsVirtualKeyCode: letter.charCodeAt(0) });
    await chord("E");
    await until("المستكشف", () => cdp.evaluate("!!document.querySelector('.explorer-folders-view')"), 15000);
    await sleep(1000);
    await press("rawKeyDown", { key: "Home", code: "Home", windowsVirtualKeyCode: 36 }); // المستكشفُ ينزل إلى الملفّ المفتوح من قبل، والجديدُ في أعلاه
    await sleep(500);
    inApp(`mkdir ${fresh}; echo ${word} > ${fresh}/${word}.txt`);
    ok(await shows("الملفُّ في المستكشف", ".explorer-folders-view .monaco-list-row", 20000), "ما يُنشأ خارج المحرّر يظهر في المستكشف وحدَه");
    await chord("F");
    await until("حقلُ البحث", () => cdp.evaluate("!!document.activeElement?.closest('.search-view')"), 15000);
    await cdp.cmd("Input.insertText", { text: word });
    await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    ok(await shows("نتيجةُ البحث", ".search-view .monaco-list-row", 20000), "البحثُ في المشروع يجد ما فيه");

    // [T394] باللمس وزرِّ الرجوع من النظام نفسِه: ما يُرسَل إلى الصفحة وحدَها لا يفتح لوحةَ المفاتيح ولا يمرّ بالتطبيق.
    const back = () => adb(["shell", "input", "keyevent", "KEYCODE_BACK"]);
    const front = () => new RegExp(`topResumedActivity=.*${APP}/`).test(adb(["shell", "dumpsys", "activity", "activities"]));
    const shown = () => adb(["shell", "dumpsys", "input_method"]).includes("mInputShown=true");
    const known = () => cdp.evaluate("!!document.querySelector('.monaco-workbench.mihrab-keyboard')");
    const commands = () => cdp.evaluate("[...document.querySelectorAll('.quick-input-widget')].some(e => e.style.display !== 'none')");
    const happens = (what, read, timeout = 15000) => until(what, read, timeout).then(() => true, () => false);
    // وتُفتح ثانيةً إن لم تجد: قبل أن تُقرأ أسماءُ الملفّات تبحث اللوحةُ في قائمتها السابقة، وليس فيها ملفٌّ أُنشئ الآن.
    const openFile = async name => {
      const row = () => cdp.evaluate(`!!document.querySelector('.quick-input-list .monaco-list-row.focused')?.innerText.includes('${name}')`);
      for (let left = 4, found = false; !found;) {
        await chord("P");
        await happens("لوحةُ الأوامر", commands);
        await press("rawKeyDown", { key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 }); // بلا «<» تبحث في الملفّات
        await cdp.cmd("Input.insertText", { text: name });
        if (--left) found = await happens("الملفُّ في لوحة الأوامر", row, 6000); else found = await until("الملفُّ في لوحة الأوامر", row, 20000);
        if (!found) await press("rawKeyDown", { key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
      }
      await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
      await happens("إغلاقُ لوحة الأوامر", async () => !await commands(), 5000);
      await sleep(1500); // ولوحةُ المفاتيح تُغلق معها: من رآها وقتَها مفتوحةً وضغط «رجوع» خرج من التطبيق
      for (let was; was !== (was = shown());) await sleep(500); // وعلى جهازٍ مثقلٍ يتأخّر ذلك، فيتحرّك الزرُّ من تحت الإصبع
    };
    await openFile(word);
    await until("الملفُّ في المحرّر", () => cdp.evaluate(`[...document.querySelectorAll('.editor-instance .view-line')].some(e => e.innerText.includes('${word}'))`), 20000);
    if (shown()) { back(); await sleep(1500); }
    // المحادثةُ والمستكشفُ معًا يأخذان عرضَ الهاتف كلَّه، فلا يبقى للمحرّر والطرفيّة مكان. وعلى جهازٍ جُرّب من قبل قد تكون مفتوحة.
    const chat = () => cdp.evaluate("document.querySelector('.part.auxiliarybar')?.getBoundingClientRect().width > 0");
    if (s.phone && !kept) ok(!await chat(), "المحادثةُ مغلقةٌ أوّلَ فتحٍ على الهاتف");
    if (s.phone && await chat()) {
      await press("rawKeyDown", { modifiers: 3, key: "b", code: "KeyB", windowsVirtualKeyCode: 66 });
      await until("إغلاقُ المحادثة", async () => !await chat(), 10000);
    }
    // لمسةٌ على وسط العنصر. وما فوق الصفحة من شريط الحالة تقريبًا، ويُقاس واللوحةُ مغلقة: ما يُلمس أوسعُ من الخطأ فيه.
    const tall = Number(/(\d+)x(\d+)\s*$/.exec(adb(["shell", "wm", "size"]).trim())[2]);
    const above = (tall - await cdp.evaluate("innerHeight * devicePixelRatio")) / 2;
    // وما تصفه الصفحةُ من اللمسة يُقال إن لم تفعل شيئًا: على جهازٍ مثقلٍ قد تصل ضغطةً مطوّلة، فتُعاد. وما لم يصل لا يُعاد: ذلك عيب.
    let felt = "";
    const FEEL = `(() => { window.mihrabFelt = []; if (!window.mihrabFeels) { window.mihrabFeels = true; for (const type of ["pointerdown", "pointerup", "pointercancel"]) addEventListener(type, e => { const on = e.composedPath()[0]; window.mihrabFelt.push([type, e.timeStamp, on.ariaLabel || on.className || on.nodeName]); }, true); } })()`;
    const touch = async (selector, hold = 50, root = "document", up = 0, again = true) => {
      const where = () => cdp.evaluate(`(() => { const r = ${root}.querySelector('${selector}').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2].map(v => v * devicePixelRatio); })()`);
      let [x, y] = await where();
      for (let was; was !== y;) { was = y; await sleep(400); [x, y] = await where(); } // لوحةُ المفاتيح تصعد فترفع الصفَّ معها
      const at = up => [String(Math.round(x)), String(Math.round(y + above - up))];
      await cdp.evaluate(FEEL);
      adb(["shell", "input", "swipe", ...at(0), ...at(up), String(hold)]);
      await happens("رفعُ الإصبع", () => cdp.evaluate("window.mihrabFelt?.length > 1"), 5000);
      const [down, end] = await cdp.evaluate("window.mihrabFelt ?? []"), ms = end && Math.round(end[1] - down[1]);
      felt = down ? `اللمسةُ على «${down[2]}» ${end ? `${ms} م.ث (${end[0]})` : "ولم تنتهِ"}` : "لم تصل اللمسةُ إلى الصفحة";
      if (hold < 500 && ms >= 500) {
        again &&= await cdp.evaluate(`!!${root}?.querySelector('${selector}')`); // وقد تكون فعلت فعلَها فاختفى
        console.log(`  ↻ ${felt}: أطالها الجهازُ${again ? "، فتُعاد مرّة" : ""}`);
        if (again) await touch(selector, hold, root, up, false);
      }
    };
    await touch(".editor-instance .editor-scrollable");
    ok(await happens("لوحةُ المفاتيح", async () => shown() && await known()), "لمسةٌ على المحرّر تفتح لوحةَ المفاتيح، والصفحةُ تعرف");
    // [T398] الضغطُ المطوّل يحدّد الكلمةَ وفوق لوحة المفاتيح شريطٌ لها، والقائمةُ في «المزيد».
    const menu = "document.querySelector('.mihrab-menu-sheet')", copy = '.action-label[aria-label="نسخ"]', strip = n => `.mihrab-selection-strip button:nth-child(${n})`;
    const wrote = () => cdp.evaluate("[...document.querySelectorAll('.editor-instance .view-line')].map(e => e.innerText).join('')");
    await touch(".editor-instance .view-line > span", 900);
    ok(await happens("الشريط", () => cdp.evaluate(`!!document.querySelector('.editor-instance .selected-text') && document.querySelector('${strip(1)}')?.disabled === false`)) && shown(), "ضغطةٌ مطوّلةٌ تحدّد الكلمةَ وتُظهر الشريطَ، ولوحةُ المفاتيح باقية");
    // [T406] مقبضُ آخر الكلمة يُسحب إلى داخلها فيضيق المحدَّد، ثمّ إلى حيث كان.
    const breadth = () => cdp.evaluate("document.querySelector('.editor-instance .selected-text')?.getBoundingClientRect().width ?? 0");
    const pull = async by => {
      const [x, y, to] = await cdp.evaluate(`(() => { const r = document.querySelector('.mihrab-selection-handle:not(.left)').getBoundingClientRect(); return [r.x + r.width / 2, r.y + 12, r.x + r.width / 2 + ${by}].map(v => v * devicePixelRatio); })()`);
      adb(["shell", "input", "swipe", ...[x, y + above, to, y + above].map(v => String(Math.round(v))), "600"]);
    };
    const whole = await breadth();
    await pull(-whole / 2);
    const less = await happens("ضيقُ المحدَّد", async () => (await breadth()) > 0 && (await breadth()) < whole * 0.75, 5000);
    await pull(whole);
    ok(less && await happens("عودةُ المحدَّد", async () => Math.abs(await breadth() - whole) < 1, 5000) && shown(), `مقبضُ التحديد يُسحب فيضيق المحدَّدُ ويعود (${Math.round(whole)})`);
    await touch(strip(7));
    ok(await happens("القائمة", async () => await cdp.evaluate(`!!${menu}?.querySelector('${copy}')`) && !shown()), "«المزيد» يفتح القائمةَ ويغلق لوحةَ المفاتيح");
    // [T869] التطبيقُ يترك مكانَ أزرار النظام، فإن ذكرتها الصفحةُ أيضًا صار تحت كلّ لوحٍ فراغ. ويُقاس ولوحةُ المفاتيح مغلقة: قد لا تُذكر وهي مفتوحة. ومتصفّحٌ قديمٌ لا يذكرها أصلًا.
    const edge = await cdp.evaluate("(e => { e.style.height = 'env(safe-area-inset-bottom)'; e.style.position = 'fixed'; document.body.append(e); const h = getComputedStyle(e).height; e.remove(); return h; })(document.createElement('div'))");
    ok(edge === '0px', `ولا فراغَ تحت الألواح لأزرار النظام (${edge})`);
    await touch(copy, 50, menu);
    ok(await happens("لوحةُ المفاتيح", async () => shown() && await known()), "ومن كان يكتب واختار من القائمة تعود إليه لوحةُ المفاتيح");
    await until("الشريطُ بعد القائمة", () => cdp.evaluate(`!!document.querySelector('${strip(1)}')`), 15000);
    await touch(strip(1));
    await press("rawKeyDown", { key: "End", code: "End", windowsVirtualKeyCode: 35 }); // لا لمسة: والطرفيّةُ مفتوحةٌ يغطّي الشريطُ نصفَ المحرّر
    await happens("زوالُ التحديد", () => cdp.evaluate("!document.querySelector('.editor-instance .selected-text')"), 5000);
    await touch(strip(3));
    ok(await happens("اللصق", async () => (await wrote()).split(word).length === 3, 5000), "«نسخ» ثمّ يُنقل المؤشّر، والشريطُ باقٍ لـ«لصق»: الكلمةُ مرّتين");

    // [T700] التلميحُ من «المزيد»: الرجوعُ يغلق لوحَه فيعود الشريط، ثمّ يزيل التحديدَ ولا يخرج.
    const hint = '.action-label[aria-label^="إظهار التلميح"]', sheet = () => cdp.evaluate("!!document.querySelector('.mihrab-hover-sheet')");
    const picked = () => cdp.evaluate("!!document.querySelector('.editor-instance .selected-text')");
    await touch(".editor-instance .view-line > span", 900);
    await touch(strip(7));
    if (await happens("بندُ التلميح", () => cdp.evaluate(`!!${menu}?.querySelector('${hint}')`))) await touch(hint, 50, menu);
    const opened = await happens("لوحُ التلميح", async () => await sheet() && !shown());
    if (opened) back();
    const returned = opened && await happens("الشريطُ بعد التلميح", async () => !await sheet() && await picked() && await cdp.evaluate(`!!document.querySelector('${strip(1)}')`)) && !shown();
    await sleep(1000);
    if (returned) back();
    ok(returned && await happens("زوالُ التحديد", async () => !await picked()) && front(), "التلميحُ من «المزيد»، والرجوعُ يغلقه ثمّ يزيل التحديدَ ولا يخرج من التطبيق");
    await touch(".editor-instance .editor-scrollable");
    await happens("لوحةُ المفاتيح", async () => shown() && await known());
    await press("rawKeyDown", { key: "End", code: "End", windowsVirtualKeyCode: 35 });

    // [T363] من صفّ المفاتيح: القوسُ بزوجه، و‏Tab يخرج منه. والملفُّ نصٌّ عاديّ، فسطرُه من اليمين: السهمُ الأيمنُ فيه يرجع.
    const key = name => `.mihrab-key-row .key[aria-label="${name}"]`;
    const caret = () => cdp.evaluate("document.querySelector('.editor-instance .cursor')?.getBoundingClientRect().x");
    // [T1172] الصفحاتُ تُقلَّب بسحبةٍ لكلّ صفحة، من طرف الشاشة: هناك يأخذها النظامُ «رجوعًا» لولا التطبيق. وفي وسط الصفّ مفتاحُ الأسهم، وسحبُه يحرّك المؤشّر.
    const pageNow = () => cdp.evaluate("[...document.querySelectorAll('.mihrab-key-row .dots span')].findIndex(e => e.classList.contains('now'))");
    const turnTo = async page => {
      await happens("صفُّ المفاتيح", async () => await pageNow() >= 0); // يظهر بعد لوحة المفاتيح بلحظة
      for (let i = 0; i < 9 && await pageNow() !== page; i++) {
        const was = await pageNow(), next = page > was;
        const [y, from, to] = await cdp.evaluate(`(() => { const r = document.querySelector('.mihrab-key-row .pages').getBoundingClientRect(); return [r.y + r.height / 2, r.width * ${next ? 0.97 : 0.03}, r.width * ${next ? 0.3 : 0.7}].map(v => v * devicePixelRatio); })()`);
        adb(["shell", "input", "swipe", ...[from, y + above, to, y + above].map(v => String(Math.round(v))), "150"]);
        await happens("تقليبُ الصفحة", async () => await pageNow() !== was, 5000);
        await sleep(400); // حتّى تقف
      }
      return await pageNow() === page;
    };
    const gestures = adb(["shell", "settings", "get", "secure", "navigation_mode"]).trim() === "2"; // وبأزرار النظام لا يأخذ الطرفَ أحد
    ok(await turnTo(1), `سحبةٌ من طرف الشاشة على صفّ المفاتيح تقلب صفحتَه${gestures ? "" : " (ولم يُقَس أنّ النظامَ لا يأخذها: لا رجوعَ بالإيماءة على هذا الجهاز)"}`);
    await touch(key("قوسان"));
    await happens("القوس", async () => (await wrote()).includes("()"), 5000);
    await turnTo(0);
    const inside = await caret();
    await touch(key("إزاحة، Tab، أو قبول الاقتراح"));
    await happens("حركةُ المؤشّر", async () => await caret() !== inside, 5000); // قبلها يسبق الحرفُ الخروج
    await cdp.cmd("Input.insertText", { text: "x" });
    ok(await happens("القوس", async () => (await wrote()).includes("()x"), 5000), `صفُّ المفاتيح يكتب القوسَ بزوجه، و‏Tab يخرج منه في سطرٍ من اليمين (${await wrote()})`);
    // [T408] كلمةٌ من الملفّ نفسِه (أُلصقت فصارت مرّتين) تُقترح في الشريط من أوّل حرف، مختارةً كما في المنبع، ولمسةٌ عليها تكتبها. ونافذةُ المنبع لا تغطّي الشيفرة.
    const offer = ".mihrab-suggest-strip > button[aria-current=true]";
    await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    await cdp.cmd("Input.insertText", { text: word[0] });
    const proposed = await happens("الاقتراح", () => cdp.evaluate(`document.querySelector('${offer}')?.innerText.trim() === '${word}${word}'`), 20000);
    const covered = await cdp.evaluate("[...document.querySelectorAll('.suggest-widget.visible')].some(e => getComputedStyle(e).visibility !== 'hidden')");
    if (proposed) await touch(offer);
    ok(proposed && !covered && await happens("كتابةُ الاقتراح", async () => (await wrote()).split(word).length === 5) && shown(), `اقتراحٌ في الشريط يُكتب بلمسة، ونافذةُ المنبع لا تغطّي الشيفرة (${await wrote()})${proposed ? "" : ` — المعروض: ${await cdp.evaluate("[...document.querySelectorAll('.mihrab-suggest-strip > button')].map(b => b.ariaLabel).join('، ')") || "لا شريط"}`}`);

    // [T397] المفتاحُ يُسحب إلى أعلى، ثمّ ‏Ctrl وحرفٌ كما تكتبه لوحةُ الشاشة: يتراجع ولا يُكتب.
    // والسحبُ هنا أطولُ من مهلة الضغط المطوّل: رمزُه واحدٌ أسرع الإصبعُ أم أبطأ.
    await turnTo(1);
    await touch(key("يساوي"), 500, "document", 100);
    ok(await happens("السهم", async () => (await wrote()).includes("=>"), 5000), "وسحبُ = ببطءٍ إلى أعلى يكتب =>");
    const before = await wrote();
    await touch(key("قوسان"), 300, "document", 100);
    ok(await happens("القوس", async () => (await wrote()).length === before.length + 1 && (await wrote()).includes(")"), 5000), "سحبُ ( إلى أعلى يكتب )");
    await turnTo(0);
    await touch(key("تحكّم، Ctrl، مع المفتاح التالي وحدَه"));
    await happens("ضغطُ Ctrl", () => cdp.evaluate(`document.querySelector('${key("تحكّم، Ctrl، مع المفتاح التالي وحدَه")}').getAttribute('aria-pressed') === 'true'`), 5000);
    await cdp.cmd("Input.insertText", { text: "z" });
    ok(await happens("التراجع", async () => (await wrote()).length <= before.length, 5000), "‏Ctrl ثمّ z في المحرّر يتراجع، ولا يُكتب الحرف");
    // [T623] رأسُ الهاتف: اسمُ الملفّ المفتوح، و«تراجع» يعمل ولوحةُ المفاتيح باقية.
    const unedited = await wrote();
    await cdp.cmd("Input.insertText", { text: "q7" });
    const added = await happens("الكتابة", async () => (await wrote()).includes("q7") && await cdp.evaluate("document.querySelector('.mihrab-phone-head > .undo')?.getAttribute('aria-disabled') === null"), 5000);
    const named = await cdp.evaluate("(n => !!n && document.title.includes(n))(document.querySelector('.mihrab-phone-head > .name bdi')?.textContent)");
    if (added) await touch(".mihrab-phone-head > .undo");
    ok(added && named && await happens("التراجع", async () => await wrote() === unedited, 5000) && shown(), `رأسُ الهاتف فيه اسمُ الملفّ، و«تراجع» منه لا يغلق لوحةَ المفاتيح (${await wrote()})`);
    // [T368] سطرٌ من اليمين فيه كلمةٌ لاتينيّة: السهمُ إلى حيث يشير في الكلمتين. والمنبعُ يعكسه للسطر كلِّه، فيرجع في اللاتينيّة.
    await press("rawKeyDown", { modifiers: 2, key: "End", code: "End", windowsVirtualKeyCode: 35 }); // آخرَ الملفّ: السهمُ في طرف السطر يدخل ما بعده
    await press("rawKeyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 });
    await cdp.cmd("Input.insertText", { text: "قل hi" });
    const taps = async name => { const xs = [Math.round(await caret())]; for (let i = 0; i < 5; i++) { await touch(key(name)); await sleep(400); xs.push(Math.round(await caret())); } return xs; };
    const arrows = await turnTo(await cdp.evaluate("document.querySelectorAll('.mihrab-key-row .page').length") - 1);
    ok(arrows && await happens("شريطُ التحديد مع الأسهم", () => cdp.evaluate(`!!document.querySelector('${strip(3)}')`), 5000), "وآخرُ الصفحات الأسهمُ مفردةً، ومعها شريطُ التحديد");
    await taps("يسار");
    const rightward = await taps("يمين"), leftward = await taps("يسار");
    ok(new Set(rightward).size >= 5 && rightward.every((x, i) => !i || x >= rightward[i - 1]) && String(leftward) === String(rightward.toReversed()), `السهمان في سطرٍ مختلطٍ إلى حيث يشيران (${rightward} ثمّ ${leftward})`);
    await turnTo(0);
    // ‏Shift ثمّ سحبُ مفتاح الأسهم: يحدّد كلَّ ما سُحب لا حرفًا، ثمّ يُرفع.
    const shift = key("عالٍ، Shift، مع المفتاح التالي وحدَه"), held = () => cdp.evaluate(`document.querySelector('${shift}').getAttribute('aria-pressed') === 'true'`);
    await touch(shift);
    const armed = await happens("ضغطُ Shift", held, 5000);
    const drag = await cdp.evaluate("(() => { const r = document.querySelector('.mihrab-key-row .pad').getBoundingClientRect(), y = r.y + r.height / 2; return [r.x + r.width / 2, y, r.x + r.width / 2 - 45, y].map(v => v * devicePixelRatio); })()");
    adb(["shell", "input", "swipe", ...drag.map((v, i) => String(Math.round(i % 2 ? v + above : v))), "400"]);
    ok(armed && await happens("التحديد", async () => !await held() && await picked(), 5000) && await pageNow() === 0, "‏Shift ثمّ سحبُ مفتاح الأسهم يحدّد، ثمّ يُرفع، ولا تُقلَّب الصفحة");
    await press("rawKeyDown", { key: "End", code: "End", windowsVirtualKeyCode: 35 });
    await sleep(1000); // النظامُ يهمل رجوعًا يأتي مع رفع الإصبع
    back();
    ok(await happens("إغلاقُها", async () => !shown() && !await known()) && front(), "زرُّ الرجوع يغلق لوحةَ المفاتيح، والصفحةُ تعرف");
    const backCloses = async () => {
      await chord("P");
      await happens("لوحةُ الأوامر", commands);
      await sleep(1500);
      if (shown()) { back(); await sleep(1500); } // لوحةُ المفاتيح أوّلًا، يغلقها النظام
      const open = await commands();
      back();
      return open && await happens("إغلاقُ لوحة الأوامر", async () => !await commands()) && front();
    };
    ok(await backCloses(), "زرُّ الرجوع يغلق لوحةَ الأوامر ولا يخرج من التطبيق");
    // [T655] ونافذةُ السؤال: كان الرجوعُ يغلق ما تحتها، ثمّ يخرج من التطبيق وهي مفتوحة.
    const asks = () => cdp.evaluate("!!document.querySelector('.monaco-dialog-box')");
    await chord("P");
    await happens("لوحةُ الأوامر", commands);
    await cdp.cmd("Input.insertText", { text: "مساعدة: حول" });
    await happens("أمرُ «حول»", () => cdp.evaluate("document.querySelector('.quick-input-list .monaco-list-row.focused')?.innerText.trim().startsWith('مساعدة: حول')"));
    await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    const question = await happens("نافذةُ السؤال", asks);
    await sleep(1500); // ولوحةُ المفاتيح تُغلق معها وحدَها
    if (shown()) { back(); await sleep(1500); }
    back();
    const answered = question && await happens("إغلاقُ نافذة السؤال", async () => !await asks());
    ok(answered && front(), `زرُّ الرجوع يلغي نافذةَ السؤال ولا يخرج من التطبيق${question ? "" : " (لم تُفتح)"}`);
    await sleep(1500);
    ok(!shown(), "عودةُ المؤشّر إلى المحرّر لا تفتح لوحةَ المفاتيح");
    const left = at;
    back();
    ok(await happens("الخروج", () => !front()), "ولا شيءَ مفتوح: زرُّ الرجوع يخرج من التطبيق");
    adb(["shell", "am", "start", "-n", ACTIVITY]);
    await happens("العودةُ إلى التطبيق", front);
    await sleep(3000); // نافذةٌ أُغلقت تبقى صفحتُها لحظةً بعد أن تُفتح الجديدة
    const now = await pages(), same = now.length === 1 && now[0].id === left;
    ok(same && !shown(), "العودةُ إلى التطبيق تجد المحرّرَ كما تُرك، ولوحةَ المفاتيح مغلقة"); // والنظامُ يفتحها وحدَه لمن عاد إلى حقل كتابة
    if (!same) await editor("الصفحةُ بعد العودة", 90000); // فيُقاس الباقي
    // [T364] المحرّرُ والطرفيّةُ شاشتان على الهاتف، وفتحُ ملفٍّ يُغلق اللوحة: فتُفتح لما يقيسها، وتُغلق بعده.
    const panel = async open => {
      const seen = () => cdp.evaluate("document.querySelector('.part.panel').checkVisibility()");
      if (await seen() === open) return;
      await press("rawKeyDown", { modifiers: 2, key: "j", code: "KeyJ", windowsVirtualKeyCode: 74 });
      await until(open ? "فتحُ اللوحة" : "إغلاقُ اللوحة", async () => await seen() === open, 10000);
      await sleep(1000);
    };
    const isEmulator = adb(["shell", "getprop", "ro.boot.qemu"]).trim() === "1"; // هاتفُ صاحبه لا تُغيَّر إعداداتُه
    if (isEmulator) {
      // كلٌّ وهو ظاهر: ما خلف غيره لا يُرسم حتّى يظهر.
      const size = sel => cdp.evaluate(`parseFloat(getComputedStyle(document.querySelector('${sel}')).fontSize)`);
      const places = [[true, ".terminal-wrapper.active .xterm-rows"], [false, ".editor-instance .view-line"], [false, ".mihrab-phone-nav .label"], [false, ".mihrab-phone-head > .name"]];
      const read = async (wanted = () => true) => {
        const got = [];
        for (const [open, sel] of places) {
          await panel(open);
          await happens("تغيّرُ الخطّ", async () => wanted(await size(sel), got.length));
          got.push(await size(sel));
        }
        return got;
      };
      const was = adb(["shell", "settings", "get", "system", "font_scale"]).trim(), before = await read(), other = (v, i) => Math.abs(v - before[i]) > 1;
      let after = [];
      try {
        adb(["shell", "settings", "put", "system", "font_scale", Number(was) > 1.2 ? "1.0" : "1.3"]);
        after = await read(other);
        ok(after.every(other), `خطُّ الطرفيّة والمحرّر ونصُّ الواجهة [T410] يتبع خطَّ النظام (${before} ⇐ ${after})`);
      } finally { adb(["shell", "settings", ...(was === "null" ? ["delete", "system", "font_scale"] : ["put", "system", "font_scale", was])]); }
      const same = (v, i) => Math.abs(v - before[i]) < 0.5;
      ok((await read(same)).every(same), "ويعود معه"); // وما يُلمس بعده لا يتحرّك
      // [T407] إصبعان على نصٍّ في المحرّر كما يصلان إلى الصفحة: تباعدٌ ثمّ تقارب. والخطُّ يعود إلى ما كان فلا تتغيّر التجربةُ التالية.
      await panel(false);
      const spread = async (from, to) => {
        // على نصٍّ لا على فراغ: تغييرُ الخطّ يستبدل عناصرَ الأسطر، وما بدأ عليه اللمسُ منها.
        const [x, y] = await cdp.evaluate(`(() => { for (const line of document.querySelectorAll('.editor-instance .view-line > span')) { const r = line.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
          if ([-${from} / 2, ${from} / 2].every(d => document.elementFromPoint(x + d, y)?.closest('.view-line > span') === line)) return [x, y]; } throw new Error("لا سطرَ يسع الإصبعين"); })()`);
        const fingers = d => [{ x: x - d / 2, y, id: 0 }, { x: x + d / 2, y, id: 1 }], touches = (type, touchPoints) => cdp.cmd("Input.dispatchTouchEvent", { type, touchPoints });
        await touches("touchStart", fingers(from));
        for (let i = 1; i <= 8; i++) { await touches("touchMove", fingers(from + (to - from) * i / 8)); await sleep(60); }
        await touches("touchEnd", []);
        await sleep(1000);
        return [await size(places[1][1]), await caret(), shown()];
      };
      const [plain, place, open] = [await size(places[1][1]), await caret(), shown()], [big,, opened] = await spread(60, 140), [again, moved] = await spread(130, 66);
      ok(big > plain * 1.5 && opened === open && Math.abs(again - plain) < 1 && Math.abs(moved - place) < 3, `إصبعان يكبّران الشيفرةَ ويصغّرانها، ولا ينقلان المؤشّرَ ولا يفتحان لوحةَ المفاتيح (${plain} ⇐ ${big} ⇐ ${again})`);
    } else skip("خطُّ النظام: لا يُغيَّر على هاتفٍ حقيقيّ");
    await panel(true);
    // وسؤالُ أوّلِ تشغيلٍ عن الإصدارات يغطّي الطرفيّة.
    await cdp.evaluate("[...document.querySelectorAll('.notifications-toasts .monaco-button')].find(b => b.innerText.startsWith('لا، شكرًا'))?.click()");
    const closed = !shown(); // فتحُ لوحة الطرفيّة ليس لمسًا
    await touch(".terminal-wrapper.active .xterm-screen"); // على جهازٍ بطيءٍ قد تكون فُتحت طرفيّتان، والأولى مخفيّة
    ok(closed && await happens("لوحةُ المفاتيح", async () => shown() && await known()), "ولمسةٌ على الطرفيّة تفتح لوحةَ المفاتيح");

    // [T396] ‏Ctrl من صفّ الطرفيّة ثمّ حرفٌ كما تكتبه لوحةُ الشاشة، بلا مفتاح. والصدفةُ لا تكتب الملفَّ إلّا إن توقّف ما قبله.
    const line = async t => { await cdp.cmd("Input.insertText", { text: t }); await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" }); };
    await touch(".terminal-wrapper.active .xterm-screen");
    const row = await happens("صفُّ الطرفيّة", () => cdp.evaluate("document.querySelector('.mihrab-key-row')?.ariaLabel === 'مفاتيح الطرفيّة'"));
    ok(row, "صفُّ الطرفيّة يظهر فوق لوحة المفاتيح");
    if (row) {
      // [T1172] وحذفٌ كما ترسله لوحةُ الشاشة، بلا نصٍّ ولا مفتاح، يرفع ‏Ctrl.
      const armed = () => cdp.evaluate("!!document.querySelector('.mihrab-key-row .key[aria-pressed=true]')");
      await touch(key("تحكّم، Ctrl، مع المفتاح التالي وحدَه"));
      const held = await happens("ضغطُ Ctrl", armed, 5000);
      await cdp.evaluate("document.activeElement.dispatchEvent(new InputEvent('beforeinput', { inputType: 'deleteContentBackward', bubbles: true, cancelable: true }))");
      ok(held && await happens("رفعُ Ctrl", async () => !await armed(), 5000), "‏Ctrl ثمّ حذفٌ في الطرفيّة يرفع ‏Ctrl، فلا يأخذ الحرفَ بعده");
      await line("sleep 99");
      await sleep(1500);
      await touch(key("تحكّم، Ctrl، مع المفتاح التالي وحدَه"));
      await happens("ضغطُ Ctrl", armed, 5000);
      await cdp.cmd("Input.insertText", { text: "c" });
      await sleep(500);
      await line(`echo end > ~/${mark}`);
      ok(await happens("توقّفُ الأمر", () => /^end/.test(read())), "‏Ctrl ثمّ c يوقف أمرًا جاريًا في الطرفيّة");
      adb(["shell", "run-as", APP, "rm", "-f", `files/home/${mark}`], { allowFail: true });
    }

    // [T365] برنامجٌ يهمل ‏Ctrl+C ولا يسكت: لمسةٌ تشغّله ولمسةٌ توقفه، ولا يبقى منه شيء. والزرُّ للمحرّر، فتُغلق شاشةُ ما سواه.
    if (shown()) { back(); await sleep(1500); }
    for (const [part, letter] of [["panel", "J"], ["sidebar", "B"]]) { // هكذا: ‏Ctrl+B والمؤشّرُ في الطرفيّة للصدفة
      if (await cdp.evaluate(`document.querySelector('.part.${part}').checkVisibility()`)) await press("rawKeyDown", { modifiers: 2, key: letter.toLowerCase(), code: `Key${letter}`, windowsVirtualKeyCode: letter.charCodeAt(0) });
    }
    inApp(`echo "process.on(\\"SIGINT\\",()=>{});setInterval(()=>console.log(1),50)" > ${PROJECTS}/${loop}`);
    await openFile(loop);
    const doing = () => cdp.evaluate("document.querySelector('.mihrab-run-output .state')?.innerText"), alive = () => inApp("ps -A -o ARGS").includes(loop);
    const button = await happens("زرُّ التشغيل", () => cdp.evaluate(`document.querySelector('.mihrab-run-button')?.ariaLabel.includes('${loop}')`));
    if (button) await touch(".mihrab-run-button"); else felt = "لا زرّ";
    const runs = button && await happens("التشغيل", async () => await doing() === "يعمل" && alive());
    ok(runs && !shown(), `زرُّ التشغيل يشغّل الملفَّ، والناتجُ تحته بلا لوحة مفاتيح${runs ? "" : ` — ${felt}`}`);
    // ويُخرَج من التطبيق والبرنامجُ يعمل: أوّلُ رجوعٍ يخفي الناتج، والثاني يخرج، والعودةُ تجد الشريطَ وتحته ما زال يعمل.
    const below = () => cdp.evaluate("!!document.querySelector('.mihrab-run-strip')?.checkVisibility()");
    if (runs) {
      await sleep(1000);
      back();
      ok(await happens("إخفاءُ الناتج", async () => await below() && !await doing()) && front() && alive(), "والرجوعُ يخفي الناتجَ إلى شريطه، ولا يوقف البرنامج");
      await sleep(1000);
      back();
      const out = await happens("الخروج", () => !front());
      adb(["shell", "am", "start", "-n", ACTIVITY]);
      await happens("العودةُ إلى التطبيق", front);
      await sleep(3000);
      ok(out && await below() && !shown() && alive(), "ومن خرج وعاد يجد الشريطَ والبرنامجَ يعمل، ولوحةَ المفاتيح مغلقة");
      await touch(".mihrab-run-strip");
      const open = await happens("الناتج", async () => await doing() === "يعمل");
      if (open) await touch('.mihrab-run-output .action[aria-label="أوقف"]');
      const over = open && await happens("الإيقاف", async () => await doing() === "أوقفته" && !alive());
      ok(over, `و«أوقف» ينهي برنامجًا يهمل Ctrl+C ولا يسكت${over ? "" : ` — ${felt}`}`);
    }

    // [T347] وملفُّ بايثون كذلك: يُشغَّل، وبطاقتُه تقول السطر.
    const py = `loop-${pid}.py`;
    put(`${PROJECTS}/${py}`, 'a = 6\nprint("py", a * 7)\nmissing(a)\n');
    await openFile(py);
    const snake = await happens("زرُّ تشغيل ملفّ بايثون", () => cdp.evaluate(`document.querySelector('.mihrab-run-button')?.ariaLabel === 'شغّل ${py}'`));
    if (snake) await touch(".mihrab-run-button");
    const bitten = snake && await happens("بطاقةُ خطأ بايثون", () => cdp.evaluate(`document.querySelector('.mihrab-run-output button.error')?.ariaLabel === "اذهب إلى الخطأ: NameError: name 'missing' is not defined، ${py}، السطر 3"`));
    ok(bitten, "وملفُّ بايثون يُشغَّل، وتقول بطاقتُه الخطأَ وسطرَه");
    inApp(`rm -f ${PROJECTS}/${py}`);

    // [T403] خطأٌ في السطر الثالث: بطاقةٌ تقوله، ولمسةٌ عليها تفتح الملفَّ عنده بلا لوحة مفاتيح.
    put(`${PROJECTS}/${broken}`, 'let a = 1;\n\nmissing(a);\n');
    await openFile(broken);
    const other = await happens("زرُّ تشغيل الملفّ الآخر", () => cdp.evaluate(`document.querySelector('.mihrab-run-button')?.ariaLabel === 'شغّل ${broken}'`));
    if (other) await touch(".mihrab-run-button");
    const card = other && await happens("بطاقةُ الخطأ", () => cdp.evaluate(`document.querySelector('.mihrab-run-output button.error')?.ariaLabel === 'اذهب إلى الخطأ: missing is not defined، ${broken}، السطر 3'`));
    ok(card, `برنامجٌ يخطئ تقول بطاقتُه الخطأَ وسطرَه${card ? "" : ` — ${other ? `${felt}، والناتجُ: ${await doing() ?? "مغلق"}` : "زرُّ التشغيل لم يظهر لهذا الملفّ"}`}`);
    if (card) await touch(".mihrab-run-output button.error");
    const marked = card && await happens("السطرُ الملوَّن", () => cdp.evaluate(`(() => {
      const [line, number] = ['line', 'number'].map(part => document.querySelector('.editor-instance .mihrab-run-error-' + part));
      return !document.querySelector('.mihrab-run-output') && number?.innerText === '3' && !!line && getComputedStyle(line).backgroundColor !== 'rgba(0, 0, 0, 0)';
    })()`));
    ok(marked && !shown(), "ولمسةٌ عليها تفتح السطرَ ملوَّنًا بلا لوحة مفاتيح");

    // [T623] شريطُ الحالة مخفيّ، وما كان فيه صفحةٌ في لوح النقاط.
    const listed = "[...document.querySelectorAll('.mihrab-menu-sheet .action-label')].map(e => e.ariaLabel || e.innerText)", stateRow = '.action-label[aria-label="الحالة"]';
    await touch(".mihrab-phone-head > .more");
    if (await happens("«الحالة»", () => cdp.evaluate(`!!${menu}?.querySelector('${stateRow}')`))) await touch(stateRow, 50, menu);
    ok(await happens("صفحةُ الحالة", () => cdp.evaluate(`${listed}.some(t => t.startsWith('الترميز: '))`)) && await cdp.evaluate("!document.querySelector('.part.statusbar')?.offsetHeight"), `شريطُ الحالة مخفيّ، و«الحالة» في لوح النقاط فيها ما كان فيه (${await cdp.evaluate(listed)})`);
    await touch('.action-label[aria-label^="نهاية السطر"]', 50, menu);
    ok(await happens("نهايةُ السطر", () => cdp.evaluate("[...document.querySelectorAll('.quick-input-widget .monaco-list-row')].some(e => e.innerText.includes('CRLF'))")), "ولمسُ «نهاية السطر» فيها يفتح اختيارَها والشريطُ مخفيّ");
    back();
    await happens("إغلاقُ الاختيار", async () => !await commands());

    // [T409] الهاتفُ بالعرض: التنقّلُ عن اليمين والناتجُ عن اليسار والشيفرةُ بينهما، ولمسُ الخطأ لا يخفي الناتج. ثمّ يعود كما كان.
    if (isEmulator) {
      const click = selector => cdp.evaluate(`document.querySelector('${selector}')?.click()`);
      const set = (key, value) => adb(["shell", "settings", ...(value === "null" ? ["delete", "system", key] : ["put", "system", key, value])]);
      const [auto, side] = ["accelerometer_rotation", "user_rotation"].map(key => adb(["shell", "settings", "get", "system", key]).trim());
      const edges = () => cdp.evaluate(`['.mihrab-run-output', '.part.editor', '.mihrab-phone-nav'].map(s => document.querySelector(s)?.getBoundingClientRect()).map(r => r && [r.left, r.right, r.bottom].map(Math.round)).concat([[innerWidth, innerHeight]])`);
      let seen;
      try {
        set("accelerometer_rotation", "0");
        set("user_rotation", "1");
        await happens("الهاتفُ بالعرض", () => cdp.evaluate("innerWidth > innerHeight && !!document.querySelector('.mihrab-phone-nav.side')"));
        await click(".mihrab-run-strip");
        const beside = await happens("الناتجُ بجانب الشيفرة", async () => {
          const [output, editor, nav, [width, height]] = seen = await edges();
          return !!output && output[0] === 0 && output[1] <= editor[0] + 1 && editor[1] <= nav[0] + 1 && nav[1] === width && editor[2] > height - 60 && editor[1] - editor[0] > output[1];
        });
        ok(beside, `بالعرض: التنقّلُ عن اليمين، والناتجُ بجانب الشيفرة ولا يغطّيها${beside ? "" : ` — ${JSON.stringify(seen)}`}`);
        await click(".mihrab-run-output button.error");
        ok(await happens("السطرُ الملوَّن", () => cdp.evaluate("!!document.querySelector('.editor-instance .mihrab-run-error-line') && !!document.querySelector('.mihrab-run-output.beside')")), "ولمسُ الخطأ يفتح سطرَه والناتجُ باقٍ بجانبه");
        // ومن يكتب: الشيفرةُ من أعلى الشاشة إلى صفّ المفاتيح، ولا شريطَ فوقها ولا تحتها ولا زرَّ عليها. وبإغلاق اللوحة يعود رأسُ الهاتف [T623].
        const [top, bottom] = [".mihrab-phone-head", ".mihrab-key-row"].map(s => () => cdp.evaluate(`document.querySelector('${s}')?.getBoundingClientRect().top ?? null`));
        const lines = () => cdp.evaluate(`(() => { const [code, row, line] = ['.editor-group-container.active .editor-instance', '.mihrab-key-row', '.editor-instance .view-line'].map(s => document.querySelector(s)?.getBoundingClientRect()); return !row || document.querySelector('.mihrab-run-button') ? null : [code.top, code.bottom - row.top, (row.top - Math.max(code.top, 0)) / line.height, innerHeight].map(v => Math.round(v * 10) / 10); })()`);
        const full = await cdp.evaluate("innerHeight");
        await touch(".editor-instance .view-line > span");
        // واللوحةُ تصعد على مهل: تُؤخذ القراءةُ حين تتكرّر، وإلّا قالت 13 سطرًا في وسط الطريق.
        const roomy = await happens("الشيفرةُ وصفُّ المفاتيح وحدَهما", async () => { const was = String(seen); seen = await lines(); return !!seen && String(seen) === was && seen[3] < full * 0.6 && Math.abs(seen[0]) <= 1 && Math.abs(seen[1]) <= 2 && seen[2] >= 2.5; });
        ok(roomy && shown() && await top() === null, `ومن يكتب بالعرض لا يرى إلّا الشيفرةَ وصفَّ المفاتيح (${seen?.[2]} أسطر)${roomy ? "" : ` — ${JSON.stringify(seen)}`}`);
        // [T735] ما يُمرَّر إليه خارجَ الشاشة تنزاح إليه الواجهةُ كلُّها حين يُظهر المتصفّحُ موضعَ الكتابة، ولا تعود.
        const spill = await cdp.evaluate("(e => [e.scrollWidth - e.clientWidth, e.scrollLeft])(document.querySelector('.monaco-workbench'))");
        ok(spill.every(v => Math.abs(v) <= 1), `والواجهةُ لا تنزاح جانبًا (${spill})`);
        if (shown()) back();
        ok(await happens("رأسُ الهاتف", async () => !shown() && await bottom() === null && await top() === 0), "ومن أغلق اللوحةَ عاد له رأسُ الهاتف");
      } finally {
        set("user_rotation", side);
        set("accelerometer_rotation", auto);
      }
      const down = await happens("الهاتفُ بالطول", async () => { const [, editor, nav, [width, height]] = seen = await edges(); return width < height && nav?.[0] === 0 && nav[2] === height && editor[2] <= height - 60; });
      ok(down, `ومن أعاده بالطول عاد التنقّلُ إلى أسفله${down ? "" : ` — ${JSON.stringify(seen)}`}`);
      await click('.mihrab-run-output .action[aria-label="أخفِ الناتج"]');
    }

    // [T887] معاينةُ ماركداون في إطارٍ عنوانُه على خادمٍ لمايكروسوفت، ويجيب عنه التطبيقُ من ملفّاته بوسم X-Mihrab. وما يجيب عنه عاملُ الخدمة من خادم الهاتف لا يُعدّ.
    const notes = `notes-${pid}.md`, frames = [];
    const heard = e => {
      const { method, params } = JSON.parse(e.data), r = params?.response;
      if (method === "Network.responseReceived" && !r.fromServiceWorker && /^https:\/\/[^/]+\.vscode-cdn\.net\//.test(r.url)) frames.push(`${r.url.split("?")[0].split("/").pop()} ${r.status} ${r.headers["X-Mihrab"]}`);
    };
    put(`${PROJECTS}/${notes}`, `# ${word}\n`);
    await openFile(notes);
    await cdp.cmd("Network.enable");
    cdp.ws.addEventListener("message", heard);
    await press("rawKeyDown", { modifiers: 10, key: "V", code: "KeyV", windowsVirtualKeyCode: 86 });
    const all = f => [f.frame, ...(f.childFrames ?? []).flatMap(all)];
    const previewed = async () => {
      for (const { id } of all((await cdp.cmd("Page.getFrameTree")).frameTree).filter(f => f.url.includes(".vscode-cdn.net/"))) {
        const { executionContextId: contextId } = await cdp.cmd("Page.createIsolatedWorld", { frameId: id });
        if ((await cdp.cmd("Runtime.evaluate", { contextId, expression: "document.body?.innerText", returnByValue: true })).result?.value?.includes(word)) return true;
      }
      return false;
    };
    ok(await happens("المعاينة", previewed, 30000), "معاينةُ ماركداون تُعرَض");
    cdp.ws.removeEventListener("message", heard);
    await cdp.cmd("Network.disable");
    ok(frames.includes("index.html 200 app") && frames.every(f => f.endsWith(" 200 app")), `وصفحتُها من ملفّات التطبيق، لا من خادم مايكروسوفت (${frames.join("، ")})`);
    // [T982] «نقل المحرّر إلى نافذةٍ جديدة»: النافذةُ في التطبيق لا تظهر، فيختفي معها ما نُقل ونصُّه.
    const refused = await cdp.evaluate("(() => { try { window.open('about:blank', undefined, 'popup=yes,width=300,height=300'); return false; } catch (e) { return e.name === 'Canceled'; } })()");
    const refusal = refused && await happens("الرسالة", () => cdp.evaluate("document.querySelector('.monaco-dialog-box')?.innerText.includes('مستقلة')"), 5000);
    if (refusal) back();
    ok(refusal && await happens("إغلاقُها", () => cdp.evaluate("!document.querySelector('.monaco-dialog-box')"), 5000), "نافذةٌ مستقلّةٌ للمحرّر تُرفض برسالةٍ قبل أن يُنقل إليها شيء");
    // [T888] و«الملفّات» فوقها ثمّ العودةُ إليها: كان WebView 134 يسقط باختفاء منطقة المحرّر، فتُعاد الصفحةُ من أوّلها. و`stayed` لا يبقى بعد إعادتها.
    if (s.phone) {
      const layer = () => cdp.evaluate(`(() => { const layer = document.querySelector('.webview-overlay-content iframe.webview.ready')?.getBoundingClientRect(), at = document.querySelector('.part.editor .editor-container')?.getBoundingClientRect();
        return !!layer && !!at?.width && ['left', 'top', 'width', 'height'].every(k => Math.abs(layer[k] - at[k]) < 2); })()`);
      const files = () => cdp.evaluate("window.stayed && document.querySelector('.explorer-folders-view')?.offsetWidth > 0 && !document.querySelector('.part.editor .editor-container')?.offsetWidth");
      await cdp.evaluate("window.stayed = true");
      const placed = await happens("المعاينةُ في مكانها", layer, 5000);
      await touch(".mihrab-phone-nav .codicon-files");
      const over = await happens("الملفّات", files);
      const hidden = over && await cdp.evaluate("(all => all.length > 0 && all.every(e => e.closest('[inert]')))([...document.querySelectorAll('.webview-overlay-content')])");
      await touch(".mihrab-phone-nav .codicon-files");
      ok(placed && hidden && await happens("العودةُ إلى المعاينة", async () => await cdp.evaluate("window.stayed") && await layer()) && await happens("نصُّ المعاينة بعد العودة", previewed), `ومن المعاينة إلى «الملفّات» ثمّ العودة: الصفحةُ حيّةٌ والمعاينةُ في مكانها (${[placed, over, hidden]}، ${felt}، WebView ${await cdp.evaluate("/Chrome\\/(\\d+)/.exec(navigator.userAgent)[1]")})`);
    }
    inApp(`rm -f ${PROJECTS}/${notes}`);

    // [T347] بلا شبكة: يودع في Git بخطّافٍ مكتوبٍ ببايثون، ويسحب وفي الطرفين جديد، ويشغّل ما في مجلّد المشروع.
    const tools = `tools-${pid}`, said347 = () => inApp(`cat files/home/${tools}.txt 2>/dev/null || true`);
    inApp(`mkdir -p ${PROJECTS}/${tools}/hooks`);
    put(`${PROJECTS}/${tools}/hooks/pre-commit`, '#!/usr/bin/env python3\nprint("hook", 6 * 7)\n');
    put(`${PROJECTS}/${tools}/go.sh`, `cd ~/projects/${tools} && chmod +x hooks/pre-commit && git init -q . && git config core.hooksPath hooks && git config user.name m && git config user.email m@example.invalid \\
  && git add . && git commit -qm one && git log --oneline | wc -l && python -m venv v && v/bin/python -c 'import sys, pip; print(sys.prefix != sys.base_prefix)' && npm --version \\
  && git clone -q . other && git -C other -c user.name=m -c user.email=m@example.invalid commit -q --allow-empty -m two && git commit -q --no-verify --allow-empty -m three \\
  && git -C other -c user.name=m -c user.email=m@example.invalid pull -q --no-edit && git -C other log --oneline | wc -l
env -u LD_LIBRARY_PATH date +bare
echo end
`);
    // وخادمُ Git يطلب اسمًا وكلمةَ سرّ، وتسأل عنهما إضافةُ Git في المحرّر: هكذا يصل الدخولُ إلى GitHub.
    put(`${PROJECTS}/${tools}/ask.js`, `const http = require("http"), { spawn } = require("child_process");
const s = http.createServer((q, r) => { const a = q.headers.authorization; if (a) console.log(Buffer.from(a.slice(6), "base64") + ""); r.writeHead(a ? 403 : 401, { "WWW-Authenticate": "Basic realm=x" }); r.end(); });
s.listen(0, "127.0.0.1", () => spawn("git", ["ls-remote", "http://127.0.0.1:" + s.address().port + "/x.git"], { stdio: "inherit" }).on("exit", () => { console.log("end"); process.exit(); }));
`);
    await press("rawKeyDown", { modifiers: 10, key: "~", code: "Backquote", windowsVirtualKeyCode: 192 });
    await happens("الطرفيّة", () => cdp.evaluate("!!document.activeElement?.closest('.xterm')"));
    let ran = 0;
    await happens("الأدوات", async () => {
      if (Date.now() - ran > 20000 && !said347()) { ran = Date.now(); await cdp.cmd("Input.insertText", { text: `bash ~/projects/${tools}/go.sh > ~/${tools}.txt 2>&1` }); await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" }); }
      return /^end$/m.test(said347());
    }, 90000);
    const lines = said347().trim().split(/\r?\n/);
    ok(lines[0] === "hook 42" && lines[1] === "1", `‏Git يودع، وخطّافُه سكربتُ بايثون (${lines.slice(0, 2).join("، ")})`);
    ok(lines[2] === "True" && /^\d+\./.test(lines[3] ?? ""), `بيئةُ venv من مجلّد المشروع، وnpm (${lines.slice(2, 4).join("، ")})`);
    ok(lines[4] === "4", `والسحبُ يدمج ما في الطرفين (${lines[4]})`);
    ok(lines[5] === "bare", `وبرنامجٌ شُغّل ببيئةٍ بلا LD_LIBRARY_PATH يعمل (${lines[5]})`);
    inApp(`rm -f files/home/${tools}.txt`);
    await cdp.cmd("Input.insertText", { text: `node ~/projects/${tools}/ask.js > ~/${tools}.txt 2>&1` });
    await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    const wants = kind => happens(kind, () => cdp.evaluate(`!!document.activeElement?.matches('.quick-input-widget input[type="${kind}"]')`), 30000);
    for (const [kind, text] of [["text", "smoke-user"], ["password", "smoke-pass"]]) {
      if (!await wants(kind)) break;
      await cdp.cmd("Input.insertText", { text });
      await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    }
    ok(await happens("الدخول", () => /^smoke-user:smoke-pass$/m.test(said347()), 30000), `‏Git يسأل عن الاسم وكلمة السرّ في المحرّر، وتصلان الخادمَ (${said347().trim().split(/\r?\n/)[0]})`);
    inApp(`rm -rf ${PROJECTS}/${tools}`); // في بيئة venv روابطُ إلى خارج المشاريع لا تُصدَّر، فيقول التصديرُ بعدها إنّ النسخةَ ناقصة

    // [T367] من «التغييرات» باللمس وحدَه: وصفٌ في أسفل الشاشة، وزرٌّ يودع. ثمّ يصير زرَّ النشر، ولمستان لا تنشران.
    // وقبله مستودعٌ آخر: كان الإيداعُ في أوّلهما والملفُّ المفتوحُ من الثاني.
    const depot = `0-git-${pid}`, git = `${PROJECTS}/${depot}/.git`;
    for (const at of [`0-a-git-${pid}`, depot]) inApp(`mkdir -p ${PROJECTS}/${at}/.git/objects ${PROJECTS}/${at}/.git/refs/heads; echo "ref: refs/heads/main" > ${PROJECTS}/${at}/.git/HEAD; echo ${at} > ${PROJECTS}/${at}/${at}.txt`);
    put(`${git}/config`, `[core]\n\trepositoryformatversion = 0\n[user]\n\tname = smoke\n\temail = smoke@example.com\n[remote "origin"]\n\turl = ../../remote-${pid}.git\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n`); // وخادمُه مكتوبٌ من أوّل الأمر: زرُّ النشر قبل أن يُقرأ يفتح GitHub
    put(`${PROJECTS}/0-a-git-${pid}/.git/config`, "[core]\n\trepositoryformatversion = 0\n"); // وبلا هذا الملفّ لا تفتحه إضافةُ Git
    await openFile(`0-a-git-${pid}`); // والمستودعُ يُكتشف حين يُفتح ملفٌّ منه
    await openFile(depot); // والمستودعُ المختارُ مستودعُ الملفّ المفتوح
    await happens("الملفُّ في المحرّر", () => cdp.evaluate(`[...document.querySelectorAll('.editor-instance .view-line')].some(e => e.innerText.includes('${depot}'))`), 20000); // وفتحُه يغلق الشريط
    await chord("G");
    const bar = () => cdp.evaluate("document.querySelector('.mihrab-commit-bar')?.innerText ?? ''"), step = ".mihrab-commit-bar .step:not(.second)";
    const offered = await happens("شريطُ الإيداع", () => cdp.evaluate(`!!document.querySelector('.mihrab-commit-bar .message')?.placeholder.replaceAll('\u2060', '').includes('${depot}') && document.querySelector('${step}')?.innerText === 'إيداع'`), 40000);
    ok(offered && await happens("حقلُ المنبع", () => cdp.evaluate("!document.querySelector('.scm-view .scm-input')"), 5000), "ولا حقلَ آخرَ في القائمة، ولو كثرت المستودعات");
    const commit = async text => {
      await touch(".mihrab-commit-bar .message");
      await cdp.cmd("Input.insertText", { text });
      if (shown()) { back(); await sleep(1500); }
      await touch(step);
      return happens("الإيداع", async () => (await bar()).includes("أُودع على الهاتف"), 30000);
    };
    const saved = offered && await commit("أوّلُ إيداع");
    ok(saved && /^[0-9a-f]{40}$/m.test(inApp(`cat ${git}/refs/heads/main 2>/dev/null || true`)) && await happens("عرضُ النشر", async () => (await bar()).includes("انشر على GitHub")),
      `الإيداعُ من شاشة التغييرات باللمس، ثمّ يعرض الزرُّ النشر (${(await bar()).replace(/\s+/g, " ")})`);
    const least = await cdp.evaluate("Math.min(...[...document.querySelectorAll('.mihrab-commit-bar .step, .scm-view:not(.scm-history-view) .monaco-list-row')].filter(e => e.checkVisibility()).map(e => e.getBoundingClientRect().height))");
    ok(least >= 48, `وكلُّ ما يُلمس في قائمة التغييرات بارتفاع الإصبع (${least})`);
    // والزرُّ نفسُه يدفع إلى خادمٍ على الهاتف: أوّلَ مرّةٍ وهو «انشر»، ثمّ إيداعًا بعده وهو «دفع».
    const hub = `files/home/remote-${pid}.git`, tip = at => inApp(`cat ${at}/refs/heads/main 2>/dev/null || true`).trim();
    const arrived = async (label, before) => await happens(label, async () => (await bar()).includes(label), 30000) && (await sleep(1500), await touch(step), true)
      && happens("وصولُ الإيداع إلى الخادم", () => tip(hub) !== before && tip(hub) === tip(git), 30000);
    if (saved) {
      inApp(`mkdir -p ${hub}/objects ${hub}/refs/heads; echo "ref: refs/heads/main" > ${hub}/HEAD`);
      put(`${hub}/config`, "[core]\n\trepositoryformatversion = 0\n\tbare = true\n");
    }
    // وبلا شبكةٍ يقول إنّ الدفعَ ينتظر. وخادمُنا على الهاتف نفسِه، فتُجعل الصفحةُ متّصلةً لهذه الخطوة.
    const online = await cdp.evaluate("navigator.onLine"), cut = adb(["shell", "dumpsys", "connectivity"]).includes("Active default network: none");
    ok(online === !cut, `الصفحةُ تعرف حالَ الشبكة (${online ? "متّصلة" : "بلا شبكة"})`);
    const network = on => cdp.evaluate(`Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => ${on} }); dispatchEvent(new Event('${on ? "online" : "offline"}'))`);
    if (saved) { await network(false); await touch(step); }
    ok(saved && await happens("لا اتصال", async () => (await bar()).includes("والدفع ينتظر الشبكة"), 5000) && !tip(hub), "وبلا شبكةٍ يقول الزرُّ إنّ الدفعَ ينتظرها");
    await network(true);
    const first = saved && await arrived("انشر على GitHub", ""), sent = tip(hub);
    if (first) inApp(`echo more >> ${PROJECTS}/${depot}/${depot}.txt`);
    const second = first && await happens("تغييرٌ جديد", () => cdp.evaluate(`document.querySelector('${step}')?.innerText === 'إيداع'`), 30000) && await commit("ثانٍ");
    ok(second && await arrived("دفع إيداع واحد", sent), `والزرُّ نفسُه ينشر ثمّ يدفع، ويصل الإيداعان الخادمَ (${(await bar()).replace(/\s+/g, " ")})`);
    await cdp.evaluate("delete navigator.onLine");
    await press("rawKeyDown", { modifiers: 2, key: "b", code: "KeyB", windowsVirtualKeyCode: 66 });

    // [T402] التصديرُ من شاشة النظام نفسِها إلى ملفّات الهاتف. ويُقرأ ما كُتب هناك، ثمّ يُحذف وحدَه.
    const zips = () => adb(["shell", "find /sdcard/ -name '*.zip' 2>/dev/null"], { allowFail: true }).split(/\r?\n/).filter(Boolean);
    const had = zips();
    await chord("P");
    await happens("لوحةُ الأوامر", commands);
    await cdp.cmd("Input.insertText", { text: "تصدير المشروع" });
    const found = await happens("أمرُ التصدير", () => cdp.evaluate("!!document.querySelector('.quick-input-list .monaco-list-row.focused')?.innerText.includes('تصدير المشروع (ZIP)')"));
    if (found) await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    const save = found && await until("زرُّ الحفظ في شاشة النظام", () => {
      if (front()) return false;
      adb(["shell", "uiautomator", "dump", "/data/local/tmp/smoke.xml"], { allowFail: true });
      const node = adb(["shell", "cat", "/data/local/tmp/smoke.xml"], { allowFail: true }).match(/<node [^>]*resource-id="android:id\/button1"[^>]*>/)?.[0];
      return node && /enabled="true"/.test(node) && /bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/.exec(node)?.slice(1).map(Number);
    }, 40000).catch(() => null);
    adb(["shell", "rm", "-f", "/data/local/tmp/smoke.xml"], { allowFail: true });
    if (save) adb(["shell", "input", "tap", String((save[0] + save[2]) >> 1), String((save[1] + save[3]) >> 1)]);
    const told = save && await happens("خبرُ التصدير", () => cdp.evaluate("[...document.querySelectorAll('.notification-toast')].some(e => e.innerText.includes('صُدّر إلى'))"), 60000);
    const out = zips().filter(z => !had.includes(z));
    const packed = out.length === 1 ? adb(["shell", `unzip -p '${out[0]}' 'projects/${broken}'`], { allowFail: true }) : "";
    for (const z of out) adb(["shell", `rm -f '${z}'`], { allowFail: true });
    ok(told && packed.includes("missing(a);"), `«تصدير المشروع» يكتب ZIP في ملفّات الهاتف، وفيه المشروع (${out.map(z => z.split("/").pop()).join("، ") || "لا ملفّ"})`);

    // [T956] الرابطُ كما يفتحه المحرّر: نافذةٌ ثمّ عنوانُها. وكانت النافذةُ هي الصفحةَ نفسَها، فيتوقّف المحرّرُ وهو ظاهر، ولا يعمل فيه زرّ.
    await cdp.cmd("Runtime.evaluate", { expression: "(w => { w.opener = null; w.location.href = 'http://example.invalid/'; })(window.open())", userGesture: true });
    // وبين التطبيقين لحظةٌ لا تطبيقَ فيها، ومتصفّحٌ لم يُفتح من قبل يفتح شاشةً ثمّ أخرى: من عاد قبلهما ظهرتا فوق محراب.
    const outside = await happens("متصفّحُ الهاتف", () => new RegExp(`topResumedActivity=(?!.*${APP}/).*/`).test(adb(["shell", "dumpsys", "activity", "activities"])), 20000);
    await sleep(5000);
    adb(["shell", "am", "start", "-n", ACTIVITY]);
    await happens("العودةُ إلى المحرّر", front);
    await sleep(1500);
    ok(outside && await backCloses(), "رابطٌ خارجيٌّ يُفتح في متصفّح الهاتف، والمحرّرُ يعمل بعد العودة منه");

    const bare = (await fetch(`http://127.0.0.1:${door}/`, { redirect: "manual" })).status;
    ok(bare === 403, `الخادمُ لا يفتح بلا رمز (${bare})`);
    // الخادمُ يعيد تشغيلَ ما ينهار من عمليّاته، فلا يظهر الانهيارُ إلّا في سجلّه.
    const said = log(), crash = said.split("\n").find(l => / crashed with |signal: SIG(ABRT|SEGV|BUS|ILL)/.test(l)) ?? (born && said.startsWith(born) ? "" : "بدأ الخادمُ من جديد");
    ok(!crash, `لا عمليّةَ من عمليّات الخادم انهارت${crash ? ` — ${crash.trim()}` : ""}`);
    // [T651] عدّادُ الجلسات لا يكتبه من الامتداد إلّا مدخلُ الخادم، ويبقى محفوظًا: فالتجربةُ الأولى على الجهاز وحدَها تقيس أوّلَ جلسة. ومدخلُ المتصفّح مكانَه: لا استيرادَ إعداداتٍ فيه ولا تصدير، وجولةُ الترحيب تُفتح ثانيةً بعد إعادة الفتح.
    const state = `(async () => { const get = r => new Promise((yes, no) => { r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error); });
      const db = await get(indexedDB.open("vscode-web-state-db-global")); try { return String(await get(db.transaction("ItemTable").objectStore("ItemTable").get("mihrab.mihrab-welcome"))); } finally { db.close(); } })()`;
    ok(await happens("حالةُ الامتداد", async () => (await cdp.evaluate(state)).includes('"mihrab.sessions"')), "إضافةُ محراب تعمل بمدخل الخادم من أوّل جلسة");
    if (shown()) { back(); await sleep(1500); }
    await panel(false);
    // كما يقتله النظامُ حين تضيق الذاكرة. والصفحةُ الجديدةُ دليلُ العودة: القديمةُ تبقى ظاهرةً وهي مقطوعة.
    // [T633] وإضافةٌ تحفظ سرًّا وتكتب ما وجدته من قبل: يقرؤها الخادمُ حين يعود.
    inApp(`mkdir -p ${KEEPER} && rm -f files/home/secret-${pid}.txt`);
    put(`${KEEPER}/package.json`, JSON.stringify({ name: "smoke-keeper", publisher: "mihrab", version: "1.0.0", engines: { vscode: "*" }, main: "./k.js", activationEvents: ["*"] }));
    put(`${KEEPER}/k.js`, `exports.activate = async c => { const had = await c.secrets.get("k"); await c.secrets.store("k", "kept-${pid}"); require("fs").writeFileSync(require("os").homedir() + "/secret-${pid}.txt", had || "none"); };`);
    const killServer = () => { const n = inApp("ps -A -o PID,ARGS").split("\n").find(l => l.includes("/server-main.js"))?.trim().split(/\s+/)[0]; inApp(`kill -9 ${n}`); return n; };
    const server = killServer();
    const fell = Date.now();
    const again = await editor("المنضدةُ بعد سقوط الخادم", 90000, at).catch(() => false);
    ok(server && again && (await pages()).length === 1, `يُقتل الخادمُ فيعود المحرّرُ وحدَه (${Math.round((Date.now() - fell) / 1000)} ث)`);
    // [T394] الصفحةُ الجديدةُ لها قناةٌ جديدة، ويقيسها الرجوعُ وحدَه: لوحةُ المفاتيح تخمّنها الصفحةُ بلا قناةٍ من قِصَر النافذة.
    const written = again && await happens("الملفُّ في الصفحة الجديدة", () => cdp.evaluate("[...document.querySelectorAll('.editor-instance .view-line')].some(e => e.innerText.trim())"), 30000);
    if (written) await touch(".editor-instance .editor-scrollable");
    ok(written && await happens("لوحةُ المفاتيح", async () => shown() && await known()), "ولمسةٌ على المحرّر في الصفحة الجديدة تفتح لوحةَ المفاتيح");
    if (shown()) { back(); await sleep(1500); }
    ok(written && await backCloses(), "وزرُّ الرجوع يغلق فيها لوحةَ الأوامر ولا يخرج من التطبيق");

    // [T656] إعادةُ التسمية في أسفل المستكشف: لوحةُ المفاتيح تقصر القائمة، فكان الصفُّ يُحذف ومعه الحقل، وتُغلق اللوحةُ وتُفتح بلا نهاية.
    await openFile(`${word}.txt`); // فيُبسط مجلّدُه في المستكشف، وآخرُ ما فُتح قبله في غيره
    if (shown()) { back(); await sleep(1500); }
    inApp(`for i in $(seq 101 160); do echo > ${fresh}/${word}z$i.txt; done`);
    await chord("E");
    const low = () => cdp.evaluate(`(() => { const list = document.querySelector('.explorer-folders-view .monaco-list')?.getBoundingClientRect(); if (!list) return "";
      return [...document.querySelectorAll('.explorer-folders-view .monaco-list-row')].map(e => [e.getBoundingClientRect(), e.innerText.trim()]).filter(([r, name]) => name.startsWith('${word}z') && r.bottom <= list.bottom && r.bottom > list.top + list.height * 0.8).sort((a, b) => b[0].bottom - a[0].bottom)[0]?.[1] ?? ""; })()`);
    await happens("آخرُ ملفٍّ ظاهرٍ في المستكشف", low, 20000);
    await sleep(3000); // تصل الملفّاتُ الستّون دفعات، وكلُّ دفعةٍ تعيد رسمَ القائمة
    const name = await low(), rename = '.context-view .action-label[aria-label^="إعادة تسمية"]', field = () => cdp.evaluate("(e => !!e?.closest('.explorer-folders-view .monaco-inputbox') && e === (globalThis.smokeField ??= e))(document.activeElement)"); // والحقلُ نفسُه: العطلُ يصنع حقلًا كلَّ مرّة
    if (name) {
      await touch(`.explorer-folders-view .monaco-list-row[aria-label^="${name}"]`, 900);
      if (await happens("القائمة", () => cdp.evaluate(`!!document.querySelector('${rename}')`))) {
        await touch(rename);
      }
    }
    let seen; // وما رُئي آخرَ مرّةٍ يُقال إن فشلت
    const typing = await happens("حقلُ الاسم", async () => { seen = [shown(), await field()]; return seen[0] && seen[1]; });
    await sleep(3000); // وتبقى مفتوحةً والمؤشّرُ فيه
    const stays = typing && shown() && await field();
    if (!stays) seen.push(felt, `القائمة ${await cdp.evaluate(`!!document.querySelector('${rename}')`)}`, `التطبيقُ في الواجهة ${front()}`);
    if (stays) {
      await cdp.cmd("Input.insertText", { text: `${word}new` });
      await press("keyDown", { key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: "\r" });
    }
    // دقيقة: تُسأل الإضافاتُ قبل النقل، وجهازٌ مثقلٌ قِيس فيه «جارٍ إعادة تسمية» بعد 15 ثانية.
    const entered = Date.now();
    ok(stays && await happens("الاسمُ الجديد", () => inApp(`ls ${fresh}`).includes(`${word}new`), 60000), `ملفٌّ في أسفل المستكشف تُعاد تسميتُه بلوحة الشاشة (${name}${stays ? `، ${Math.round((Date.now() - entered) / 1000)} ث` : `، لوحةُ المفاتيح والحقل ${seen}`})`);
    const secret = () => inApp(`cat files/home/secret-${pid}.txt 2>/dev/null || true`).trim();
    const stored = again && await happens("السرُّ الأوّل", () => /^(none|kept-)/.test(secret()), 60000);
    let anew = false;
    if (stored) { inApp(`rm -f files/home/secret-${pid}.txt`); killServer(); anew = await editor("المنضدةُ مرّةً ثانية", 90000, at).catch(() => false); }
    ok(anew && await happens("السرُّ بعد إعادة الفتح", () => secret() === `kept-${pid}`, 60000), "ما تحفظه إضافةٌ من أسرارٍ (كالدخول إلى GitHub) يبقى بعد إعادة فتح الصفحة");
    ok(!/kept-/.test(await cdp.evaluate("localStorage.getItem('secrets.provider') ?? 'kept-'")), "ومحفوظٌ مُعمًّى");

    // [T409] السؤالُ قبل ترك الصفحة بالعربيّة، ومن تركها فُتح المجلّد. ثمّ يُنهى التطبيقُ كما ينهيه النظام، فيعود إليه لا إلى مجلّد المشاريع.
    const folder = `0-${word}`, inFolder = () => cdp.evaluate(`new URLSearchParams(location.search).get('folder')?.endsWith('/${folder}') && document.title.includes('${folder}')`);
    await happens("الملفُّ قبل المغادرة", () => cdp.evaluate("[...document.querySelectorAll('.editor-instance .view-line')].some(e => e.innerText.trim())"), 30000);
    await touch(".editor-instance .editor-scrollable"); // ولا يُسأل من لم يلمس الصفحة
    await happens("لوحةُ المفاتيح", shown);
    if (shown()) { back(); await sleep(1500); }
    await cdp.evaluate("addEventListener('beforeunload', e => e.preventDefault())");
    await cdp.evaluate(`(setTimeout(() => { const next = new URLSearchParams(location.search).get('folder') + '/${folder}'; location.href = '/?folder=' + encodeURIComponent(next).replaceAll('%2F', '/'); }, 300), 1)`); // من الصفحة نفسِها: ما ينقله CDP لا يُسأل عنه
    let leave;
    const warned = await happens("سؤالُ المغادرة", () => (leave = /text="اتركها"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/.exec(adb(["exec-out", "uiautomator", "dump", "/dev/tty"], { allowFail: true }))));
    if (warned) adb(["shell", "input", "tap", String((+leave[1] + +leave[3]) / 2), String((+leave[2] + +leave[4]) / 2)]);
    ok(warned && await happens("فتحُ المجلّد", inFolder, 90000), "السؤالُ قبل ترك الصفحة بالعربيّة، ومن تركها فُتح المجلّد");
    await sleep(3000);
    // [T410] ويُفتح والخطُّ مكبَّر: المنبعُ يعيد حجمَ النصّ في الإقلاع، وما يتغيّر والتطبيقُ مفتوحٌ لا يكشف ذلك.
    scale = isEmulator && adb(["shell", "settings", "get", "system", "font_scale"]).trim();
    if (scale) adb(["shell", "settings", "put", "system", "font_scale", "1.3"]);
    adb(["shell", "am", "force-stop", APP]);
    adb(["shell", "am", "start", "-n", ACTIVITY]);
    const next = await until("فتحُ التطبيق من جديد", () => {
      const p = adb(["shell", "pidof", APP], { allowFail: true }).trim();
      return p && p !== pid && adb(["shell", "cat", "/proc/net/unix"]).includes(`webview_devtools_remote_${p}`) && p;
    }, 120000);
    adb(["forward", `tcp:${port}`, `localabstract:webview_devtools_remote_${next}`]);
    await editor("المنضدةُ بعد الإنهاء", 120000);
    ok(await happens("المجلّدُ بعد الإنهاء", inFolder, 30000), "أُنهي التطبيقُ وفُتح: عاد إلى المجلّد الذي كان مفتوحًا");
    if (scale) {
      let sizes;
      const large = await happens("النصُّ المكبَّر", async () => (sizes = await cdp.evaluate("['.part.statusbar', '.mihrab-phone-head > .name', '.mihrab-phone-nav .label'].map(s => parseFloat(getComputedStyle(document.querySelector(s)).fontSize))")).every((v, i) => v > [15, 15, 13][i]));
      ok(large, `ومن خطُّ نظامه مكبَّرٌ فُتح له بنصٍّ مكبَّر (${sizes})`);
    }
  } finally {
    if (scale) adb(["shell", "settings", ...(scale === "null" ? ["delete", "system", "font_scale"] : ["put", "system", "font_scale", scale])]);
    inApp(`rm -f ${KEPT} ${PROJECTS}/${loop} ${PROJECTS}/${broken} ${PROJECTS}/loop-${pid}.py; rm -rf ${fresh} files/home/smoke-${pid}.js.d`);
    inApp(`rm -rf ${PROJECTS}/0-git-${pid} ${PROJECTS}/0-a-git-${pid} ${PROJECTS}/tools-${pid} files/home/tools-${pid}.txt ${KEEPER} files/home/secret-${pid}.txt files/home/remote-${pid}.git`);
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
