// L3 حيّ ‏[BR-15 · T55]: منتقي الأيقونات في الواجهة العربيّة، وعنوانُ «التقدّم الدائم»، وقوسُ محراب في تبويبه.
//
// ## لماذا هذا الملفّ موجود
// رُقَعٌ مدموجةٌ تحرسها L0 وL2 نصًّا، ولم يرها أحدٌ مرسومة:
//   • ‏[RTL-4] شبكةُ المنتقي تتدفّق من اليمين (‏mihrab-rtl.css القسم 49)، وسهما اليمين واليسار يتبعان الاتّجاهَ المحسوب
//     (‏build/patch_icon_select_rtl_keys.py).
//   • ‏[RTL-5] التباعدُ بالخصائص المنطقيّة (‏build/patch_icon_select_rtl_layout.py): الصفُّ على حافّته اليمنى بلا فراغٍ قبله.
//   • ‏[BR-11] القوسُ في المنتقي اسمُه «mihrab»، ويُبحث عنه بـ«محراب» و«vscode»، وصيغُه المكرّرة مُسقَطة.
//   • ‏[RTL-5] عنوانُ الإعداد مشتقٌّ من مفتاحه ومعرَّبٌ في معجم العناوين (‏patches/core/mihrabSettingsLexicon.ts).
//   • ‏[5a] قوسُ محراب مكانَ حرف VS Code في تبويب ملاحظات الإصدار: هل يقع على خطّ النصّ؟ (كان مؤجَّلًا: «إزاحةٌ ‎1.5–2px‎».)
// ولا يقيس منتقي الملفّ الشخصيّ ولا الاسمَ الظاهرَ تحت شبكته، ولا منتقي نافذة الوكلاء (من اليسار بقرار).
//
// ## كيف يُقاس
// بالصندوق المحسوب لا بالبكسل، إلّا القوس: هو قناعٌ على ‎::before‎ لا يُرى حبرُه في DOM، فيُلتقط شريطٌ بارتفاع التبويب في
// عرض الأيقونة ويُقرأ حبرُه على canvas داخل الصفحة، والنصُّ مخفيّ؛ ثمّ يُخفى القوسُ فيجب أن يزول الحبر.
// وقواعدُ الحكم صافيةٌ في ‏icon_picker_rules.mjs، ومختبَرةٌ في icon_picker_rules.test.mjs.
//
// ## الشاهدُ وعمرُ الحزمة
// كلُّ قياسٍ يسبقه شاهدُ الرقعة في حزمة المنضدة. وغيابُه لا يُقرأ «الحزمةُ أقدم» إلّا إن كانت كذلك فعلًا: ساعةُ إيداع
// الحزمة من رقم إصدارها [VER-01]، وساعةُ دخول الرقعة من git. حزمةٌ أحدثُ من الرقعة ولا تحملها **فشل** (سقطت خطوةٌ من
// الخطّة أو تعفّن الشاهد). وواجهةٌ لا تُبلغ والحزمةُ تحمل الرقعة فشلٌ كذلك. و`--strict` (للبناء من الإيداع نفسه في CI)
// يجعل كلَّ فجوةٍ فشلًا.
//
// الاستعمال: node tests/runtime/icon_picker.live.mjs [--strict] [--keep] [--port N] [--exe D:/…/Mihrab.exe]
// خرج 0 = نجح كلُّ ما قِيس (ولو بفجواتٍ **معلَنة**) · 1 = تأكيدٌ فشل · 2 = لا قياسَ أصلًا، أو خطأٌ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { CDP, sleep, MOD, bringToFront, portArgOrExit, assertPortFree, flagOrExit } from "./harness.mjs";
import { witnesses, INTRODUCED_BY, commitHourFromVersion, freshness, rowVerdict, inlineStylesVerdict, inkVerdict, stripBidi }
  from "./icon_picker_rules.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const ARGV = process.argv.slice(2);
const EXE = flagOrExit(ARGV, "--exe", join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe"), "D:/…/Mihrab.exe");
// ‏9349: بعد آخر مجسٍّ (9348)، ولا يتصادم مع غيره ولا مع 9345 مثالِ الرسالة ولا 9346 الذي رُصد مشغولًا.
const PORT = portArgOrExit(ARGV, 9349);
const KEEP = ARGV.includes("--keep");
const STRICT = ARGV.includes("--strict");

const log = m => console.log(`▶ ${m}`);
let failed = 0, passed = 0, gaps = 0;
const ok = (cond, name, detail = "") => {
  if (cond) { passed++; console.log(`  ✅ ${name}${detail ? " — " + detail : ""}`); }
  else { failed++; console.log(`  ❌ ${name}${detail ? "\n       " + detail : ""}`); }
};
/** فجوةٌ **معلَنة**: لم يُقَس، ويُقال إنّه لم يُقَس. وفي الوضع الصارم فشل. */
const gap = (name, why) => {
  if (STRICT) { ok(false, name, `فجوةٌ في الوضع الصارم: ${why}`); return; }
  gaps++; console.log(`  ⏭️  ${name} — غير مقيس (فجوة معلَنة): ${why}`);
};

if (!existsSync(EXE)) { console.error(`❌ لا حزمة مشحونة: ${EXE}`); process.exit(2); }

/** خطأٌ تشغيليٌّ لا حكمٌ على المنتج: يخرج المجسُّ بـ2. */
class Operational extends Error {}

// ═════════════════ الشاهدُ وعمرُ الحزمة ═════════════════

const APP = join(dirname(EXE), "resources", "app");
const readOr = (f) => { try { return readFileSync(f, "utf8"); } catch { return null; } };
const WIT = witnesses(readOr(join(APP, "out", "vs", "workbench", "workbench.desktop.main.js")),
                      readOr(join(APP, "out", "vs", "workbench", "workbench.desktop.main.css")));
const VERSION = (() => { try { return JSON.parse(readOr(join(APP, "product.json"))).version; } catch { return null; } })();
const BUILD_HOUR = commitHourFromVersion(VERSION);

/**
 * متى دخلت الرقعةُ المستودع (‏ms)، من git: أوّلُ إيداعٍ أضاف النصَّ إلى الملفّ. ‏null بلا git أو بلا الملفّ في التاريخ.
 * في نسخةٍ سطحيّة يبدو أوّلُ إيداعٍ فيها مضيفًا كلَّ شيء، فتأتي ساعتُه: أحدثُ من الحقيقة، أي نحو «missing» لا «stale».
 * وبلا ‎--follow‎: إن نُقل ملفٌّ هنا فليُحدَّث مسارُه معه، وإلّا صار الحكمُ «unknown».
 */
function introducedAt(kind) {
  const [path, needle] = INTRODUCED_BY[kind];
  const args = ["log", "--format=%ct", "--reverse", ...(needle ? ["-S", needle] : ["--diff-filter=A"]), "--", path];
  const r = spawnSync("git", args, { cwd: ROOT, encoding: "utf8" });
  const first = r.status === 0 ? (r.stdout || "").split("\n").find(Boolean) : null;
  return first ? Number(first) * 1000 : null;
}
const FRESH = Object.fromEntries(Object.keys(INTRODUCED_BY).map(k => [k, freshness(WIT[k], BUILD_HOUR, introducedAt(k))]));
const iso = (t) => t == null ? "؟" : new Date(t).toISOString().slice(0, 13) + "Z";

/** بوّابةُ القياس: ‏true يُقاس. وإلّا فجوةٌ (الحزمةُ أقدم، أو لا يُعرف) أو فشلٌ (أحدثُ ولا تحمل الرقعة). */
function gate(kind, name) {
  const f = FRESH[kind];
  if (f === "carries") return true;
  if (f === "stale") gap(name, `الحزمةُ (${VERSION}، إيداعُ ${iso(BUILD_HOUR)}) أقدمُ من الرقعة`);
  else if (f === "missing") ok(false, name, `الحزمةُ (${VERSION}، إيداعُ ${iso(BUILD_HOUR)}) أحدثُ من الرقعة ولا تحملها — سقطت خطوةٌ أو تعفّن الشاهد (‏icon_picker_rules.mjs)`);
  else gap(name, `لا يُعرف عمرُ الحزمة (${VERSION ?? "بلا رقم"}) أو الرقعة — ${WIT[kind] == null ? "لا حزمةَ منضدةٍ تُقرأ" : "الشاهدُ غائب"}`);
  return false;
}

// ═════════════════ الإطلاق ═════════════════

function cleanEnv() {
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  return env;
}

/** يُنهي شجرةَ العمليّة كلَّها وينتظر خروجَها [TST-09]. */
async function killTree(proc) {
  if (proc.exitCode !== null) return;
  const gone = new Promise((res) => proc.once("exit", res));
  if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
  else try { proc.kill(); } catch { /* */ }
  await Promise.race([gone, sleep(10000)]);
}

async function attach(timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    try { return await CDP.attach(PORT); } catch (e) {
      if (Date.now() - t0 > timeoutMs) throw new Operational(`تعذّر الاتّصال بـCDP: ${e.message}`);
      await sleep(1500);
    }
  }
}

async function press(cdp, keyName, code, vk, mods = 0) {
  for (const type of ["rawKeyDown", "keyUp"])
    await cdp.cmd("Input.dispatchKeyEvent", { type, key: keyName, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, modifiers: mods });
  await sleep(400);
}
const typeText = async (cdp, text) => { await cdp.cmd("Input.insertText", { text }); await sleep(800); };
const STRIP_JS = `.replace(/[\\u200e\\u200f\\u2066-\\u2069]/g, '').trim()`;

/**
 * يشغّل أمرًا من لوحة الأوامر: يكتب الاستعلام، وينزل بالسهم حتّى يحمل الصفُّ **المركَّز** العنوانَ كاملًا (العربيُّ المخبوز
 * أوّلًا ثمّ الإنجليزيّ)، ثمّ Enter. لا يُعتمد ترتيبُ الصفوف في DOM. ‏null إن لم يظهر: لا Enter على أمرٍ آخر.
 */
async function runCommand(cdp, tries) {
  const focused = `(() => { const r = document.querySelector('.quick-input-list .monaco-list-row.focused');
    return r ? (r.getAttribute('aria-label') || '')${STRIP_JS} : ''; })()`;
  for (const [query, title] of tries) {
    await press(cdp, "Escape", "Escape", 27);
    await press(cdp, "P", "KeyP", 80, MOD.CTRL | MOD.SHIFT);
    await typeText(cdp, query);
    await sleep(700);
    for (let i = 0; i < 15; i++) {
      const f = await cdp.evaluate(focused);
      if (f && f.includes(title)) { await press(cdp, "Enter", "Enter", 13); return f; }
      await press(cdp, "ArrowDown", "ArrowDown", 40);
    }
    await press(cdp, "Escape", "Escape", 27);
  }
  return null;
}

// ═════════════════ القياس ═════════════════

/** هندسةُ الشبكة: الحاوية، وصفُّها الأوّل، والعنصرُ المركَّز. */
const GRID = `(() => {
  const box = document.querySelector('.icon-select-box');
  if (!box) return null;
  const cont = box.querySelector('.icon-select-icons-container');
  if (!cont) return null;
  const cs = getComputedStyle(cont), cb = cont.getBoundingClientRect();
  const items = [...cont.querySelectorAll('.icon-container')];
  const rect = (i) => { const b = i.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top }; };
  const first = items.length ? rect(items[0]).t : null;
  const row = items.filter(i => Math.abs(rect(i).t - first) < 0.5).map(rect);
  const sel = items.findIndex(i => i.classList.contains('focused'));
  return {
    dir: cs.direction, n: items.length,
    edge: cb.right - parseFloat(cs.paddingInlineStart), contStyle: cont.getAttribute('style') || '',
    row, sel, selRect: sel >= 0 ? rect(items[sel]) : null,
    styles: items.slice(0, 40).map(i => i.getAttribute('style') || ''),
    inputFocused: !!(document.activeElement && box.contains(document.activeElement) && document.activeElement.tagName === 'INPUT'),
  };
})()`;
const focusPickerInput = (cdp) => cdp.evaluate(`(() => { const i = document.querySelector('.icon-select-box input'); if (i) i.focus(); return !!i; })()`);

/** يكتب في حقل المنتقي (بعد تفريغه) ويعيد أسماءَ الرموز الظاهرة. */
async function searchPicker(cdp, text) {
  await focusPickerInput(cdp);
  await press(cdp, "a", "KeyA", 65, MOD.CTRL);
  await press(cdp, "Backspace", "Backspace", 8);
  await typeText(cdp, text);
  await sleep(500);
  return cdp.evaluate(`[...document.querySelectorAll('.icon-select-box .icon-container')].map(i => i.title)`);
}

/** المنتقي: الاتّجاه، والحافّة، والتباعد، والخصائصُ المضمَّنة، والأسهم، والبحث. */
async function measurePicker(cdp) {
  const kinds = ["grid", "layout", "keys", "label"];
  // الطرفيّةُ أوّلًا: أمرُ تغيير الأيقونة يعمل على الطرفيّة النشطة.
  await press(cdp, "`", "Backquote", 192, MOD.CTRL);
  await sleep(3500);
  const ran = await runCommand(cdp, [["تغيير الأيقونة", "الطرفية: تغيير الأيقونة"], ["Change Icon", "Terminal: Change Icon"]]);
  let g = null;
  if (ran) for (let i = 0; i < 10 && !(g && g.n > 0); i++) { await sleep(500); g = await cdp.evaluate(GRID); }
  if (!g || !g.n) {
    const why = ran ? `شُغِّل «${ran}» ولم تُصيَّر شبكة` : "لم يظهر أمرُ «تغيير الأيقونة» في لوحة الأوامر";
    // الحزمةُ تحمل رقعةً على المنتقي ولم يُبلَغ ⇒ فشل؛ لا تحمل شيئًا منها ⇒ لكلٍّ بوّابتُه.
    if (kinds.some(k => FRESH[k] === "carries")) ok(false, "[RTL-4/5] منتقي أيقونات الطرفيّة يُفتح", why);
    else for (const k of kinds) gate(k, `[${k}] منتقي أيقونات الطرفيّة`);
    return;
  }
  log(`المنتقي: ${g.n} رمزًا، ${g.row.length} في الصفّ الأوّل`);

  // (أ) الاتّجاه: شرطٌ لـ(ب)–(د) — شبكةٌ من اليسار لا يُقاس فيها «حافّتُها اليمنى».
  let rtl = false;
  if (gate("grid", "[RTL-4/أ] الشبكةُ تتدفّق من اليمين")) {
    ok(g.dir === "rtl", "[RTL-4/أ] الشبكةُ تتدفّق من اليمين", `direction=${g.dir}`);
    rtl = g.dir === "rtl";
  }
  if (rtl) {
    // (ب) الحافّة والتباعد.
    if (gate("layout", "[RTL-5/ب] الصفُّ على حافّته اليمنى")) {
      const v = rowVerdict(g.row, g.edge);
      const detail = `قبل الأوّل ${v.before?.toFixed(1)}px · بين الرموز ${[...new Set((v.inner || []).map(x => x.toFixed(1)))].join("/")}px`;
      if (!v.discriminating && v.inner) gap("[RTL-5/ب] الصفُّ على حافّته اليمنى", `الفراغُ بين الرموز ${v.step?.toFixed(1)}px لا يفرّق الهامشَ الفيزيائيَّ من المنطقيّ (يحرسه ج) — ${detail}`);
      else ok(v.ok, "[RTL-5/ب] الصفُّ الأوّل على حافّته اليمنى بلا فراغٍ قبله، والفراغُ بين الرموز واحد", v.why || detail);
    }
    // (ج) الخصائصُ المضمَّنة: ما يكتبه layout() لا ما يرسمه المتصفّح (يتطابقان في LTR فلا يفرّقهما الصندوق).
    if (gate("layout", "[RTL-5/ج] الهامشُ والحشوةُ المضمَّنان منطقيّان")) {
      const v = inlineStylesVerdict(g.styles, g.contStyle);
      ok(v.ok, "[RTL-5/ج] الهامشُ والحشوةُ المضمَّنان منطقيّان",
        v.bad.length ? `فيزيائيّة: ${v.bad.slice(0, 2).join(" | ")}` : `${g.styles[0]} · الحاوية: ${g.contStyle}`);
    }
    // (د) الأسهم: من الرمز الأوّل، «يسار» إلى الرمز الذي على يساره، و«يمين» يعيده. التركيزُ في حقل البحث الفارغ (هكذا
    // يُفتح المنتقي؛ والسهمان لا يعملان في حقلٍ فيه نصّ). ضبطُ التركيز تهيئةٌ لا قياس.
    if (gate("keys", "[RTL-4/د] السهمان يتبعان الاتّجاه")) {
      await focusPickerInput(cdp);
      await sleep(300);
      const g0 = await cdp.evaluate(GRID);
      if (!g0.inputFocused || g0.sel !== 0) {
        ok(false, "[RTL-4/د] السهمان يتبعان الاتّجاه", `لا تركيزَ في حقل المنتقي أو المركَّزُ ${g0.sel} لا الأوّل`);
      } else {
        await press(cdp, "ArrowLeft", "ArrowLeft", 37);
        const g1 = await cdp.evaluate(GRID);
        await press(cdp, "ArrowRight", "ArrowRight", 39);
        const g2 = await cdp.evaluate(GRID);
        ok(g1.sel === 1 && !!g1.selRect && g1.selRect.l < g0.selRect.l && g2.sel === 0,
          "[RTL-4/د] السهمُ الأيسر إلى الرمز الذي على اليسار، والأيمنُ يعيده",
          `المركَّز: ${g0.sel} ⇐ يسار ${g1.sel} (x ${g0.selRect.l.toFixed(0)}⇐${g1.selRect?.l.toFixed(0)}) ⇐ يمين ${g2.sel}`);
      }
    }
  } else {
    // لا يُسكت عن (ب)–(د): لكلٍّ بوّابتُه، وما تحمله الحزمةُ منها فجوةٌ معلَنةٌ تتبع (أ).
    for (const [k, name] of [["layout", "[RTL-5/ب–ج] الحافّةُ والتباعد"], ["keys", "[RTL-4/د] السهمان يتبعان الاتّجاه"]])
      if (gate(k, name)) gap(name, "يتبع (أ): لا «حافّةَ يمنى» ولا «يسار» في شبكةٍ من اليسار");
  }

  // (هـ) القوسُ في المنتقي [BR-11]: اسمُه «mihrab»، ويُبحث عنه بالعربيّة وبـ«vscode». وبـ«vscode» يُثبت إسقاطَ الصيغ
  // المكرّرة أيضًا: لولاه لظهرت ‏vscode-insiders وأختاها معه.
  if (gate("label", "[BR-11/هـ] القوسُ في المنتقي")) {
    for (const q of ["محراب", "vscode"]) {
      const titles = await searchPicker(cdp, q);
      ok(Array.isArray(titles) && titles.length === 1 && titles[0] === "mihrab",
        `[BR-11/هـ] البحثُ بـ«${q}» يجد القوسَ وحده باسمه «mihrab»`, JSON.stringify(titles));
    }
  }
  await press(cdp, "Escape", "Escape", 27);
}

/** عنوانُ الإعداد في محرّر الإعدادات. */
async function measureSettingTitle(cdp) {
  const name = "[RTL-5/و] عنوانُ الإعداد «التقدّم الدائم» لا «Persistent Progress»";
  if (!gate("lexicon", name)) return;
  await press(cdp, ",", "Comma", 188, MOD.CTRL);
  await sleep(2500);
  await typeText(cdp, "chat.experimental.persistentProgress");
  // يُنتظر صفُّ الإعداد نفسُه (بعنوانه العربيّ أو الإنجليزيّ): قبل التصفية يعرض المحرّرُ كلَّ الإعدادات.
  const read = `[...document.querySelectorAll('.settings-editor .setting-item-label')].map(e => (e.textContent || '')${STRIP_JS})`;
  let labels = [];
  for (let i = 0; i < 20; i++) {
    labels = await cdp.evaluate(read) || [];
    if (labels.some(l => /التقدّم الدائم|persistent progress/i.test(l))) break;
    await sleep(500);
  }
  if (!labels.some(l => /التقدّم الدائم|persistent progress/i.test(l))) { ok(false, name, `لم يُصيَّر صفُّ الإعداد: ${JSON.stringify(labels.slice(0, 4))}`); return; }
  ok(labels.map(stripBidi).includes("التقدّم الدائم"), name, JSON.stringify(labels.slice(0, 4)));
  await press(cdp, "Escape", "Escape", 27);
}

/** حبرُ الشريط (‏{top,bottom} داخله أو null) من لقطة الشاشة، على canvas في الصفحة. */
async function inkIn(cdp, clip) {
  const r = await cdp.cmd("Page.captureScreenshot", { format: "png", clip: { ...clip, scale: 1 } });
  return cdp.evaluate(`new Promise(res => { const im = new Image(); im.onload = () => {
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
    const g = c.getContext('2d'); g.drawImage(im, 0, 0);
    const d = g.getImageData(0, 0, im.width, im.height).data;
    // الخلفيّةُ: أكثرُ لونٍ تكرارًا في المقطع (لا زاويتُه: قد يقع عليها الحبر).
    const freq = new Map(); for (let i = 0; i < d.length; i += 4) { const k = d[i] + ',' + d[i+1] + ',' + d[i+2]; freq.set(k, (freq.get(k) || 0) + 1); }
    const bg = [...freq.entries()].sort((a, b) => b[1] - a[1])[0][0].split(',').map(Number);
    let t = 1e9, b = -1;
    for (let y = 0; y < im.height; y++) for (let x = 0; x < im.width; x++) { const i = (y * im.width + x) * 4;
      if (Math.abs(d[i] - bg[0]) + Math.abs(d[i+1] - bg[1]) + Math.abs(d[i+2] - bg[2]) > 60) { t = Math.min(t, y); b = Math.max(b, y); } }
    res(b < 0 ? null : { top: t, bottom: b }); };
    im.onerror = () => res(null);
    im.src = 'data:image/png;base64,${r.data}'; })`);
}

/** قوسُ محراب في تبويب ملاحظات الإصدار: قناعٌ مرسومٌ على خطّ النصّ، وحبرُه القوسُ لا غيرُه. */
async function measureTabArch(cdp) {
  const name = "[5a/ز] القوسُ في تبويب ملاحظات الإصدار على خطّ النصّ (±1px)";
  if (!gate("arch", name)) return;
  const ran = await runCommand(cdp, [["ملاحظات الإصدار", "عرض ملاحظات الإصدار"], ["Release Notes", "Show Release Notes"]]);
  if (!ran) { ok(false, name, "لم يظهر أمرُ ملاحظات الإصدار في لوحة الأوامر"); return; }
  const BOX = `(() => {
    const t = [...document.querySelectorAll('.tabs-container .tab')].find(t => t.querySelector('.codicon-vscode'));
    if (!t) return null;
    const ic = t.querySelector('.monaco-icon-label'), b = ic.getBoundingClientRect(), cs = getComputedStyle(ic);
    const bb = getComputedStyle(ic, '::before'), w = parseFloat(bb.width);
    const lb = t.querySelector('.label-name'), tb = t.getBoundingClientRect();
    if (!lb || !(w > 0)) return null;
    const l = lb.getBoundingClientRect();
    // ‏::before في مبتدأ القراءة بعد حشوة التسمية وإطارها المنطقيَّين: يمينًا في RTL.
    const inset = parseFloat(cs.paddingInlineStart) + parseFloat(cs.borderInlineStartWidth);
    const x = cs.direction === 'rtl' ? b.right - inset - w : b.left + inset;
    return { x, w, top: tb.top, h: tb.height, labelCentre: (l.top + l.bottom) / 2 };
  })()`;
  let box = null;
  for (let i = 0; i < 20 && !box; i++) { await sleep(500); box = await cdp.evaluate(BOX); }
  if (!box) { ok(false, name, `شُغِّل «${ran}» ولا تبويبَ برمز ‏codicon-vscode`); return; }
  await sleep(1000);
  // النصُّ مخفيٌّ أثناء اللقط فلا يُقرأ حبرُه؛ ثمّ القوسُ مخفيٌّ فيجب أن يزول الحبر. ويُنزع الحقنُ بعدها.
  const add = (css) => cdp.evaluate(`(() => { const s = document.createElement('style'); s.setAttribute('data-mihrab-probe', '1');
    s.textContent = ${JSON.stringify(css)}; document.head.appendChild(s); })()`);
  const clip = { x: box.x, y: box.top, width: box.w, height: box.h };
  await add(".tabs-container .tab .label-name, .tabs-container .tab .label-description { color: transparent !important; }");
  await sleep(300);
  const ink = await inkIn(cdp, clip);
  await add(".tabs-container .tab .monaco-icon-label.codicon-vscode::before { visibility: hidden !important; }");
  await sleep(300);
  const hiddenInk = await inkIn(cdp, clip);
  await cdp.evaluate(`document.querySelectorAll('style[data-mihrab-probe]').forEach(s => s.remove())`);
  const v = inkVerdict({ ink, clipTop: box.top, clipH: box.h, hiddenInk, labelCentre: box.labelCentre });
  ok(v.ok, name, v.why || `مركزُ الحبر ${v.centre.toFixed(1)} · مركزُ النصّ ${box.labelCentre.toFixed(1)} · الفرق ${v.off.toFixed(1)}px · ارتفاعُ الحبر ${v.height}px`);
}

// ═════════════════ التشغيل ═════════════════

(async () => {
  log(`الحزمة: ${EXE} (${VERSION ?? "بلا رقم"}، إيداعُ ${iso(BUILD_HOUR)})${STRICT ? " — وضعٌ صارم" : ""}`);
  log(`الشواهد: ${Object.entries(FRESH).map(([k, v]) => `${k}=${v}`).join(" · ")}`);
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-t55-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مساحة");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  writeFileSync(join(ws, "اقرأني.md"), "# تجربة\n", "utf8");
  writeFileSync(join(userData, "User", "settings.json"), JSON.stringify({
    "workbench.startupEditor": "none",
    "workbench.welcomePage.walkthroughs.openOnInstall": false,
    "window.restoreWindows": "none",
    "update.mode": "none",
  }, null, 2), "utf8");
  await assertPortFree(PORT, () => { try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ } });
  // امتداداتٌ معزولة: اختصارٌ أو امتدادٌ عند المطوِّر كان سيخطف لوحةَ الأوامر أو السهمين.
  const proc = spawn(EXE, [`--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", `--user-data-dir=${userData}`,
    `--extensions-dir=${join(tmp, "extensions")}`,
    "--skip-release-notes", "--disable-updates", "--disable-workspace-trust", "--new-window", ws],
  { detached: false, stdio: "ignore", env: cleanEnv() });
  let cdp = null;
  try {
    cdp = await attach();
    await bringToFront(cdp);
    // مقاسٌ ثابت: عرضُ الحاوية يحدّد عددَ الرموز في الصفّ، فلا يتعلّق القياسُ بشاشة الجهاز.
    await cdp.cmd("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
    const t0 = Date.now();
    while (Date.now() - t0 < 90000 && await cdp.evaluate(`!!document.querySelector('.monaco-workbench .part.statusbar')`) !== true) await sleep(1000);
    await sleep(6000);
    const lang = await cdp.evaluate(`document.documentElement.lang`);
    if (lang !== "ar") {
      gap("المجسّ كلُّه", `لغةُ الواجهة «${lang}» لا العربيّة — يقيس المجسُّ الواجهةَ العربيّة وحدها`);
    } else {
      await measurePicker(cdp);
      await measureSettingTitle(cdp);
      await measureTabArch(cdp);
    }
  } finally {
    try { cdp?.close(); } catch { /* */ }
    await killTree(proc);
    if (!KEEP) { try { rmSync(tmp, { recursive: true, force: true, maxRetries: 10, retryDelay: 500 }); } catch (e) { log(`تعذّر حذفُ ${tmp}: ${e.code || e.message}`); } }
    else log(`أُبقيت المساحة: ${tmp}`);
  }
  console.log(`\n${passed} نجح · ${gaps} فجوة معلَنة · ${failed} فشل`);
  process.exit(failed ? 1 : passed === 0 ? 2 : 0);
})().catch(e => {
  console.error(`❌ خطأٌ تشغيليّ: ${e instanceof Operational ? e.message : e.stack || e.message}`);
  process.exit(2);
});
