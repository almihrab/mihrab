// L3 حيّ ‏[THM-01]: طبقاتُ التحديد والبحث في سمتَي محراب — هل يرسمها المحرّرُ كما قاسها حارسُ L0؟
//
// ## لماذا هذا الملفّ موجود
// حارسُ L0 (‏lint_checks/extensions/mihrab_themes/gen_themes.py) يقيس ألوانَ ملفّ السمة، ويبني حدودَه على حقائق من
// شيفرة المنبع تحرسها عقودُ L1 نصًّا. وهذا يمسك ما لا يمسكه نصّ: هل وصلت الألوانُ إلى المحرّر، وهل تُرسَم كما افترضنا:
//   • التحديدُ والنتيجةُ الحاليّة وبقيّةُ النتائج بألوان السمة (لونٌ محسوبٌ عبر CDP لا بكسل).
//   • إطارُ النتيجة الحاليّة ‎2px‎ بلونه، ونصُّها بلون الحبر وحده؛ والبقيّةُ تحتفظ بألوان الكود.
//   • السطرُ الحاليّ يغيب من المتن ما دام في المحرّر تحديد (وشاهدُه الموجب: يُرسَم قبل التحديد).
//   • ‏[THM-01d] ترتيبُ الرسم الذي يقيس عليه حارسُ L0 تراكبَ الطبقات (‏tests/static/editor_layer_stacks.json): في عناصر
//     السطر تأتي زخارفُ البحث وتكرارِ التحديد بعد التحديد، وبلا z-index في CSS (فترتيبُها بين العناصر وحده يرسمها فوقه)؛
//     وبقيّةُ النتائج بعد تظليل الكلمة؛ وتكرارُ التحديد لا يقع على التحديد، وتظليلُ الكلمة يقع على تحديدها. شاهدٌ من المحرّر
//     نفسِه لا من قراءتنا للمنبع (عقودُ L1 تحرس تلك القراءة).
//   • البحثُ عن «كتب» داخل «مكتبة» و«الكتب» يشقّ الكلمةَ العربيّة إلى مقاطع: عرضُ السطر لا يتغيّر (‎±0.5px‎)، وإلّا
//     انكسر وصلُ الحروف.
//   • ‏[THM-01c] شريطا السطر: نطاقُ البحث في التحديد (‏findScope) وشريطُ السطر (‏rangeHighlight، يضعه البحثُ على سطر النتيجة
//     الحاليّة) عنصران بعرض السطر بعد التحديد وقبل الزخارف العاديّة كلّها، بهذا الترتيب وبلا z-index، وبلونهما في سمتَينا
//     ‏[THM-01c-2] (ولونُ المنبع ‏`upstream` في ‏tests/static/editor_layer_stacks.json لو غابا منها) — تحت ألف نتيجةٍ وفوقها (حيث تفقد
//     بقيّةُ النتائج zIndex)، وهو ما رتّبه عليه حارسُ L0.
//   • ‏[THM-01b] ومع لون محرّرٍ مخصَّص (أسودُ في الداكنة وأبيضُ في الفاتحة): الطبقاتُ بالشفافيّة التي تكتبها أداةُ الألوان
//     له (‏accent-color.js ‏editorCustomizations) — وشاهدُها امتدادُ الترحيب في الحزمة لا ملفُّ السمة. ‏[THM-01c-3] والشريطان
//     كذلك: تكتبهما الأداةُ له، ومنطقةُ البحث على الأسود بيضاءُ خفيفة (لونٌ بديلٌ أفتح).
// لا حكمَ بالبكسل: اللقطاتُ للعين وحدها (تُحفَظ ويُقال مسارُها). ولا طرفيّةَ ولا مقارنةَ هنا — ألوانُهما يقيسها L0، وشفافيّاتُ
// المحرّر المخصَّص يقيسها اختبارُ الوحدة (‏accent-color.test.js).
//
// ## الشاهدُ الموجبُ أوّلًا
// إن لم يكن متغيّرُ ‏--vscode-editor-selectionBackground قيمةَ السمة في المصدر فالحزمةُ أقدمُ منه: فجوةٌ معلَنة لا فشل،
// ولا يُقرأ ما بعدها.
//
// الاستعمال: node tests/runtime/editor_layers.live.mjs [--keep] [--port N] [--exe D:/…/Mihrab.exe]
// خرج 0 = القياسُ تمّ (نجاحًا أو بفجوةٍ **معلَنة**) · 1 = تأكيدٌ فشل · 2 = خطأ تشغيليّ.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { CDP, sleep, MOD, bringToFront, portArgOrExit, assertPortFree, flagOrExit } from "./harness.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const ARGV = process.argv.slice(2);
const EXE = flagOrExit(ARGV, "--exe", join(ROOT, ".upstream", "VSCode-win32-x64", "Mihrab.exe"), "D:/…/Mihrab.exe");
// ‏9348: لا يتصادم مع مجسٍّ آخر (9333–9339، 9341–9342، 9344)، ولا مع 9345 مثالِ الرسالة ولا 9346 الذي رُصد مشغولًا.
const PORT = portArgOrExit(ARGV, 9348);
const KEEP = ARGV.includes("--keep");

const log = m => console.log(`▶ ${m}`);
let failed = 0, passed = 0, gaps = 0;
const ok = (cond, name, detail = "") => {
  if (cond) { passed++; console.log(`  ✅ ${name}${detail ? " — " + detail : ""}`); }
  else { failed++; console.log(`  ❌ ${name}${detail ? "\n       " + detail : ""}`); }
};
/** فجوةٌ **معلَنة**: لم يُقَس، ويُقال إنّه لم يُقَس. */
const gap = (name, why) => { gaps++; console.log(`  ⏭️  ${name} — غير مقيس (فجوة معلَنة): ${why}`); };

if (!existsSync(EXE)) { console.error(`❌ لا حزمة مشحونة: ${EXE}`); process.exit(2); }

// السمتان من المصدر: اللافتةُ من package.json والألوانُ من ملفّ السمة — يُقارَن بها ما يرسمه المحرّر.
const EXT = join(ROOT, "extensions", "mihrab-themes");
const PKG = JSON.parse(readFileSync(join(EXT, "package.json"), "utf8"));
const THEMES = ["mihrab-dark-color-theme.json", "mihrab-light-color-theme.json"].map(f => {
  const t = PKG.contributes.themes.find(x => x.path.endsWith(f));
  if (!t) { console.error(`❌ ‏${f} ليست سمةً تعلنها الحزمة`); process.exit(2); }
  return { file: f, label: t.label, colors: JSON.parse(readFileSync(join(EXT, "themes", f), "utf8")).colors };
});

// ثلاثُ نتائج: داخل «مكتبة» و«الكتب»، وكلمةٌ وحدَها. (و«الكتاب» لا تحوي «كتب» متّصلة — رُصد حيًّا.)
const LINE = "مكتبة الكتب كتب";
const NEEDLE = "كتب";
// ‏[THM-01c] وفوق ألف نتيجة: «ب» في سطرٍ بعيدٍ (خارجَ ما يُرسَم أوّلًا، ولا يحوي «كتب» فلا يمسّ قياسَ ما قبله).
const MANY_NEEDLE = "ب", MANY_LINE = 300, MANY_COUNT = 1100;
const FILE_TEXT = `${LINE}\nسطرٌ ثانٍ بلا تطابق\n${"\n".repeat(MANY_LINE - 3)}${Array(MANY_COUNT).fill(MANY_NEEDLE).join(" ")}\n`;
// لونا الشريطين: ممّا كتبته الأداةُ للمحرّر المخصَّص ‏[THM-01c-3]، أو من السمة إن كتبتهما، وإلّا لونُ المنبع (ويطابقه حارسُ L0 بالمنبع).
const BANDS_UPSTREAM = JSON.parse(readFileSync(join(ROOT, "tests", "static", "editor_layer_stacks.json"), "utf8")).upstream;
const BAND_SCOPE = "editor.findRangeHighlightBackground", BAND_RANGE = "editor.rangeHighlightBackground";
const SHOTS = join(tmpdir(), "mihrab-thm01-shots");
// ‏[THM-01b] ما يكتبه لونُ المحرّر المخصَّص يُحسب بالوحدة نفسِها (فيُثبت القياسُ أنّ ما تكتبه الأداةُ يصل المحرّرَ ويُرسَم، لا
// أنّ الشفافيّةَ صائبة — ذلك لاختبار الوحدة). محرّرٌ أسودُ في الداكنة: الطبقاتُ الثلاث المقيسةُ تبعد عن السمة أكثرَ من تسامح
// المقارنة (‎±0.01‎). وفي الفاتحة لا محرّرَ يُبعدها كلَّها (قِيس على الشبكة): الأبيضُ يُبعد بقيّةَ النتائج وحدها (‎9‎ بايتات)، ويُقال
// في السجلّ أيُّ الفحوص يميّز قيمتَنا عن السمة.
const ACCENT = createRequire(import.meta.url)(join(ROOT, "extensions", "mihrab-welcome", "accent-color.js"));
const CUSTOM = { dark: "#000000", light: "#FFFFFF" };
mkdirSync(SHOTS, { recursive: true });

/**
 * هل سمةُ الحزمة هي سمةُ المصدر؟ يفرّق «الحزمةُ أقدمُ من المصدر» (فجوة) عن «السمةُ لم تُطبَّق في حزمةٍ تحملها» (فشل).
 * المقارنةُ بالمحتوى لا بالنصّ: البناءُ يصغّر JSON الامتدادات. ‏null إن لم يوجد الملفّ في الحزمة.
 */
function bundleMatches(theme) {
  const f = join(dirname(EXE), "resources", "app", "extensions", "mihrab-themes", "themes", theme.file);
  if (!existsSync(f)) return null;
  // مرتَّبةً بالمفتاح وبحروفٍ كبيرة: لا يتعلّق الحكمُ بترتيب المصغِّر ولا بحالة حروف الهكس.
  const norm = (o) => JSON.stringify(Object.keys(o).sort().map((k) => [k, String(o[k]).toUpperCase()]));
  try { return norm(JSON.parse(readFileSync(f, "utf8")).colors) === norm(theme.colors); }
  catch { return null; }
}

/**
 * ‏[THM-01b] ومع محرّرٍ مخصَّص: هل امتدادُ الترحيب في الحزمة يكتب الطبقات؟ ‏true يحملها، ‏false أقدمُ منها، ‏null لا امتدادَ فيها.
 */
function welcomeMatches() {
  const f = join(dirname(EXE), "resources", "app", "extensions", "mihrab-welcome", "accent-color.js");
  if (!existsSync(f)) return null;
  // نصّان يبقيان بعد التصغير (اسما مفتاحين لا اسما دالّتين — مراجعةُ الشيفرة): لا يكتبهما امتدادُ الترحيب قبل الطبقات، ولا قبل
  // الشريطين ‏[THM-01c-3] (إطارُ منطقة البحث في ‏BAND_BORDERS) — فحزمةٌ أقدمُ فجوةٌ لا فشل (مراجعةُ الاختبارات).
  try {
    const src = readFileSync(f, "utf8");
    return ['"editor.wordHighlightStrongBackground"', '"editor.findRangeHighlightBorder"'].every((s) => src.includes(s));
  } catch { return null; }
}

/** يُنهي شجرةَ العمليّة كلَّها وينتظر خروجَها: بقيّةٌ منها كانت ستُمسك المنفذَ فيتّصل التشغيلُ التالي بنافذتها [TST-09]. */
async function killTree(proc) {
  if (proc.exitCode !== null) return;
  const gone = new Promise((res) => proc.once("exit", res));
  if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
  else try { proc.kill(); } catch { /* */ }
  await Promise.race([gone, sleep(10000)]);
}

/** خطأٌ تشغيليٌّ لا حكمٌ على المنتج: يخرج المجسُّ بـ2. */
class Operational extends Error {}

function cleanEnv() {
  const env = { ...process.env };
  delete env.ELECTRON_RUN_AS_NODE;
  for (const k of Object.keys(env)) if (k.startsWith("VSCODE_")) delete env[k];
  return env;
}

async function attach(timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    try { return await CDP.attach(PORT); } catch (e) {
      if (Date.now() - t0 > timeoutMs) throw new Error(`تعذّر الاتّصال بـCDP: ${e.message}`);
      await sleep(1500);
    }
  }
}

async function press(cdp, keyName, code, vk, mods = 0) {
  for (const type of ["rawKeyDown", "keyUp"]) {
    await cdp.cmd("Input.dispatchKeyEvent", { type, key: keyName, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, modifiers: mods });
  }
}
async function clickAt(cdp, p) {
  await cdp.cmd("Input.dispatchMouseEvent", { type: "mousePressed", x: p.x, y: p.y, button: "left", clickCount: 1 });
  await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseReleased", x: p.x, y: p.y, button: "left", clickCount: 1 });
}

/**
 * يُغلق كلَّ تبويبٍ سوى ملفّنا وينشّط تبويبَه ويركّز سطرَه — **ويتحقّق أنّ ذلك ثبت**. ترحيبُ محراب يُفتح مرّةً في أوّل
 * إقلاعٍ بعد فتح الملفّ (حالةٌ في globalState لا إعداد)، فيأخذ التبويبَ والتركيز: رُصد حيًّا فذهب ‏Ctrl+F إليه.
 */
async function focusOurEditor(cdp) {
  const ours = `(() => { const t = document.querySelector('.tabs-container .tab.active');
    return !!(t && (t.textContent || '').includes('طبقات'))
      && !!document.querySelector('.editor-group-container.active .monaco-editor.focused'); })()`;
  for (let i = 0; i < 12; i++) {
    const p = await cdp.evaluate(`(() => {
      const t = [...document.querySelectorAll('.tabs-container .tab')].find(e => !(e.textContent || '').includes('طبقات'));
      const x = t && t.querySelector('.tab-actions .action-label, .codicon-close');
      if (!x) return null; const b = x.getBoundingClientRect();
      return b.width > 3 ? { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + b.height / 2) } : null; })()`);
    if (p) { await clickAt(cdp, p); await sleep(700); continue; }
    if (await cdp.evaluate(ours) === true) {
      await sleep(1500); // ثباتٌ لا لحظة: الترحيبُ يأتي بعد مئات المللي
      if (await cdp.evaluate(ours) === true) return true;
      continue;
    }
    for (const sel of ["'.tabs-container .tab'", "'.editor-group-container.active .view-line'"]) {
      const q = await cdp.evaluate(`(() => {
        const e = [...document.querySelectorAll(${sel})].find(x => /طبقات|مكتبة/.test(x.textContent || ''));
        if (!e) return null; const b = e.getBoundingClientRect();
        return b.width > 3 ? { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + b.height / 2) } : null; })()`);
      if (q) { await clickAt(cdp, q); await sleep(600); }
    }
  }
  return false;
}

// يُحقن في الصفحة: قراءةُ ما يرسمه المحرّرُ في المجموعة النشطة.
const PAGE = `
  const ed = document.querySelector('.editor-group-container.active .monaco-editor');
  const cs = (e) => e ? getComputedStyle(e) : null;
  const line = ed && [...ed.querySelectorAll('.view-line')].find(e => (e.textContent || '').includes('مكتبة'));
  const lineW = line && line.firstElementChild ? line.firstElementChild.getBoundingClientRect().width : null;
  const all = (s) => ed ? [...ed.querySelectorAll(s)] : [];
`;
const read = (cdp) => cdp.evaluate(`(() => { ${PAGE}
  const wb = document.querySelector('.monaco-workbench');
  const v = (k) => wb ? getComputedStyle(wb).getPropertyValue('--vscode-' + k.replace(/\\./g, '-')).trim() : '';
  const cur = all('.currentFindMatch')[0], other = all('.findMatch')[0];
  const curIn = all('.currentFindMatchInline')[0], otherIn = all('.findMatchInline');
  return {
    vars: { bg: v('editor.background'), sel: v('editor.selectionBackground') },
    contentLine: all('.view-overlays .current-line').length,
    selected: all('.selected-text').map(e => cs(e).backgroundColor)[0] || null,
    cur: cur ? { n: all('.currentFindMatch').length, bg: cs(cur).backgroundColor, bw: cs(cur).borderTopWidth, bc: cs(cur).borderTopColor } : null,
    other: other ? { n: all('.findMatch').length, bg: cs(other).backgroundColor } : null,
    curInk: curIn ? cs(curIn).color : null,
    focused: !!ed && ed.classList.contains('focused'), dpr: devicePixelRatio,
    otherInk: otherIn.map(e => cs(e).color),
    lineW,
    // ‏[THM-01d] عناصرُ سطر التحديد في طبقة الرسم بترتيبها: التحديدُ من SelectionsOverlay والزخارفُ من DecorationsOverlay.
    layers: (() => {
      const row = all('.view-overlays > div').find(d => d.querySelector('.selected-text'));
      if (!row) return null;
      const kids = [...row.children], idx = (k) => kids.indexOf(k), box = (k) => k.getBoundingClientRect();
      const sel = kids.filter(k => k.classList.contains('selected-text'));
      const deco = kids.filter(k => /\\b(findMatch|currentFindMatch|selectionHighlight|wordHighlight\\w*)\\b/.test(k.className));
      const occ = deco.filter(k => k.classList.contains('selectionHighlight'));
      const on = (a) => a.some(o => sel.some(t => box(o).left < box(t).right - 0.5 && box(t).left < box(o).right - 0.5));
      return {
        selLast: Math.max(...sel.map(idx)), decoFirst: deco.length ? Math.min(...deco.map(idx)) : null,
        deco: deco.map(k => k.className.trim()),
        wordLast: Math.max(-1, ...deco.filter(k => /\\bwordHighlight/.test(k.className)).map(idx)),
        findFirst: ((f) => f.length ? Math.min(...f) : -1)(deco.filter(k => /\\b(findMatch|currentFindMatch)\\b/.test(k.className)).map(idx)), z: [...sel, ...deco].map(k => cs(k).zIndex), occ: occ.length,
        occOnSel: on(occ), wordOnSel: on(deco.filter(k => /\\bwordHighlight/.test(k.className))),
      };
    })(),
  }; })()`);

// ‏[THM-01c] صفُّ السطر الذي عليه شريطُ السطر (سطرُ النتيجة الحاليّة) في طبقة الرسم، بعناصره وترتيبها، وعددُ النتائج في أداة البحث.
const readBands = (cdp) => cdp.evaluate(`(() => { try { ${PAGE}
  const row = all('.view-overlays > div').find(d => d.querySelector('.rangeHighlight'));
  const count = (document.querySelector('.editor-group-container.active .find-widget .matchesCount') || {}).textContent || '';
  if (!row) return { row: false, count };
  const kids = [...row.children], idx = (k) => kids.indexOf(k);
  // ‏getAttribute لا className: في الصفّ عنصرٌ ‏className فيه ليس نصًّا (رُصد حيًّا: ‏trim ليست دالّة).
  const cls = (k) => k.getAttribute('class') || '';
  const scope = kids.find(k => /\\bfindScope\\b/.test(cls(k))), range = kids.find(k => /\\brangeHighlight\\b/.test(cls(k)));
  const deco = kids.filter(k => /\\b(findMatch|currentFindMatch|selectionHighlight|wordHighlight\\w*)\\b/.test(cls(k)));
  const sel = kids.filter(k => k.classList.contains('selected-text'));
  const rowW = row.getBoundingClientRect().width;
  return { row: true, count, classes: kids.map(k => cls(k).trim()),
    selLast: sel.length ? Math.max(...sel.map(idx)) : -1, scope: scope ? idx(scope) : -1, range: range ? idx(range) : -1,
    decoFirst: deco.length ? Math.min(...deco.map(idx)) : -1, deco: deco.length,
    z: [scope, range].filter(Boolean).map(k => cs(k).zIndex),
    full: [scope, range].filter(Boolean).every(k => Math.abs(k.getBoundingClientRect().width - rowW) <= 1),
    scopeBg: scope ? cs(scope).backgroundColor : null, rangeBg: range ? cs(range).backgroundColor : null };
  } catch (e) { return { error: String(e && e.stack || e) }; } })()`);
// عددُ النتائج في نصّ أداة البحث (‏«1 of 1103» أو بالأرقام العربيّة).
const matchTotal = (s) => {
  const n = (s || "").replace(/[٠-٩]/g, d => "٠١٢٣٤٥٦٧٨٩".indexOf(d)).match(/\d+/g);
  return n ? Math.max(...n.map(Number)) : 0;
};

/** ‏#RRGGBB[AA] أو rgb()/rgba() ⇒ [r,g,b,a]. */
function rgba(s) {
  if (!s) return null;
  const h = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(s.trim());
  if (h) return [0, 2, 4].map(i => parseInt(h[1].slice(i, i + 2), 16)).concat(h[2] ? parseInt(h[2], 16) / 255 : 1);
  const m = /rgba?\(([^)]+)\)/.exec(s);
  if (!m) return null;
  const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
  return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
}
const same = (got, want) => {
  const a = rgba(got), b = rgba(want);
  return !!a && !!b && a.slice(0, 3).every((x, i) => Math.abs(x - b[i]) <= 2) && Math.abs(a[3] - b[3]) <= 0.01;
};

async function shot(cdp, name) {
  try {
    const r = await cdp.cmd("Page.captureScreenshot", { format: "png" }, 15000);
    const f = join(SHOTS, name);
    writeFileSync(f, Buffer.from(r.data, "base64"));
    log(`لقطة: ${f}`);
  } catch (e) { log(`تعذّرت اللقطة: ${e.message}`); }
}

async function measure(theme, tag, custom = "") {
  const side = theme.file.includes("dark") ? "dark" : "light";
  const wrote = custom ? ACCENT.editorCustomizations(custom, ACCENT.THEMES[side]) : {};
  const name = custom ? `${theme.label} · محرّر ${custom}` : theme.label;
  // الطبقاتُ المقيسةُ هنا التي تبعد قيمتُنا فيها عن السمة: بلا واحدةٍ منها لا يميّز القياسُ ما كتبته الأداةُ عن السمة.
  const tells = ["editor.selectionBackground", "editor.inactiveSelectionBackground", "editor.findMatchHighlightBackground"]
    .filter((k) => wrote[k] && !same(wrote[k], theme.colors[k]));
  if (custom && !tells.length) throw new Operational(`[${name}] لا طبقةَ مقيسةً تبعد عن السمة — اختر محرّرًا آخر`);
  if (custom) log(`[${name}] يميّز قيمتَنا عن السمة: ${tells.join(" · ")}`);
  const c = { ...theme.colors, ...wrote };
  const tmp = mkdtempSync(join(tmpdir(), "mihrab-thm01-"));
  const userData = join(tmp, "user-data"), ws = join(tmp, "مساحة");
  mkdirSync(join(userData, "User"), { recursive: true });
  mkdirSync(ws, { recursive: true });
  const file = join(ws, "طبقات.txt");
  writeFileSync(file, FILE_TEXT, "utf8");
  writeFileSync(join(userData, "User", "settings.json"), JSON.stringify({
    "workbench.colorTheme": theme.label,
    "workbench.startupEditor": "none",
    "workbench.welcomePage.walkthroughs.openOnInstall": false,
    "window.restoreWindows": "none",
    "update.mode": "none",
    "editor.renderLineHighlight": "all",
    ...(custom ? { [`mihrab.appearance.editorColor${side === "dark" ? "Dark" : "Light"}`]: custom } : {}),
  }, null, 2), "utf8");
  // المنفذُ يُسأل عنه قبل كلّ إطلاق: التشغيلُ الثاني يأخذ منفذَ الأوّل بعد خروجه.
  await assertPortFree(PORT, () => { try { rmSync(tmp, { recursive: true, force: true }); } catch { /* */ } });
  // امتداداتٌ معزولة: سمةٌ أو اختصارٌ أو امتدادٌ يخطف التركيزَ عند المطوِّر كان سيقلب القياسَ فجوات.
  const proc = spawn(EXE, [`--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", `--user-data-dir=${userData}`,
    `--extensions-dir=${join(tmp, "extensions")}`,
    "--skip-release-notes", "--disable-updates", "--disable-workspace-trust", "--new-window", ws, file],
  { detached: false, stdio: "ignore", env: cleanEnv() });
  let cdp = null;
  try {
    cdp = await attach();
    await bringToFront(cdp);
    const t0 = Date.now();
    while (Date.now() - t0 < 90000 && await cdp.evaluate(
      `[...document.querySelectorAll('.editor-group-container.active .view-line')].some(l => (l.textContent||'').includes('مكتبة'))`) !== true) await sleep(1000);
    log(`[${name}] المحرّرُ مفتوح`);
    // السمةُ تُطبَّق بعد أوّل رسمٍ أحيانًا (رُصد: المحرّرُ بلون المنبع ‏#1e1e1e لحظةَ القراءة) — يُنتظر حتّى 30 ثانية.
    let r0 = await read(cdp);
    for (let i = 0; i < 30 && !same(r0.vars.bg, c["editor.background"]); i++) { await sleep(1000); r0 = await read(cdp); }
    // والترحيبُ يُنتظر حتّى يظهر (أو 10 ثوانٍ) ثمّ يُغلق: لو أُغلق قبل ظهوره لأخذ التركيزَ بعدها.
    for (let i = 0; i < 10; i++) {
      if (await cdp.evaluate(`[...document.querySelectorAll('.tabs-container .tab')].some(e => !(e.textContent || '').includes('طبقات'))`) === true) break;
      await sleep(1000);
    }
    if (!await focusOurEditor(cdp)) throw new Operational(`[${name}] تعذّر تركيزُ المحرّر`);

    if (!same(r0.vars.bg, c["editor.background"]) || !same(r0.vars.sel, c["editor.selectionBackground"])) {
      const seen = `المحرّر ${r0.vars.bg} والتحديد ${r0.vars.sel}، والمصدر ${c["editor.background"]} و${c["editor.selectionBackground"]}`;
      const m = custom ? welcomeMatches() : bundleMatches(theme);
      // ومع محرّرٍ مخصَّص: الشاهدُ امتدادُ الترحيب في الحزمة (يحمل الطبقات أو لا) لا ملفُّ السمة.
      const what = custom ? ["امتدادُ الترحيب في الحزمة يحمل الطبقات ولم تُطبَّق", "امتدادُ الترحيب في الحزمة أقدمُ من الطبقات", "لا امتدادَ ترحيبٍ في الحزمة"]
        : ["سمةُ الحزمة هي سمةُ المصدر ولم تُطبَّق", "سمةُ الحزمة غيرُ سمة المصدر: الحزمةُ أقدمُ منه", "لا سمةَ في الحزمة تُقارَن"];
      if (m === true) ok(false, `[${name}] شاهدُ السمة`, `${seen} — ${what[0]}`);
      else gap(`[${name}] شاهدُ السمة`, `${seen} — ${m === false ? what[1] : what[2]}؛ ولا يُقرأ ما بعده`);
      return;
    }
    ok(true, `[${name}] شاهدُ السمة: المحرّرُ والتحديدُ ${custom ? "بما كتبته الأداة" : "بقيم المصدر"}`);
    // الشاهدُ الموجبُ للسطر الحاليّ: يُرسَم في المتن ما دام لا تحديد.
    await press(cdp, "Home", "Home", 36, MOD.CTRL); await sleep(500);
    if (!await focusOurEditor(cdp)) throw new Operational(`[${name}] ضاع التركيزُ قبل القياس`);
    const r1 = await read(cdp);
    ok(r1.contentLine > 0, `[${name}] السطرُ الحاليّ يُرسَم بلا تحديد (شاهدٌ موجب)`, `${r1.contentLine} عنصر`);

    // البحث: Ctrl+F ثمّ «كتب» ثمّ Enter ⇒ النتيجةُ الحاليّةُ محدَّدةٌ في المحرّر، والبقيّةُ ملوَّنة.
    if (!await focusOurEditor(cdp)) throw new Operational(`[${name}] ضاع التركيزُ قبل البحث`);
    await press(cdp, "Home", "Home", 36, MOD.CTRL); await sleep(300);
    await press(cdp, "f", "KeyF", 70, MOD.CTRL); await sleep(900);
    await cdp.cmd("Input.insertText", { text: NEEDLE }); await sleep(700);
    await press(cdp, "Enter", "Enter", 13); await sleep(900);
    let r = await read(cdp);
    // ‏[THM-01d] وتظليلُ الكلمة غيرُ متزامن: يُنتظر مع النتائج قبل القراءة التي يُحكم بها.
    for (let i = 0; i < 8 && !(r.layers && r.layers.wordLast >= 0 && r.layers.findFirst >= 0); i++) { await sleep(500); r = await read(cdp); }
    await shot(cdp, `${tag}.png`);
    // السمةُ مطبَّقةٌ والتركيزُ في المحرّر: غيابُ النتيجة أو التحديد هو ما يُقاس، فهو فشلٌ لا فجوة.
    if (!r.cur || !r.selected) {
      ok(false, `[${name}] نتائجُ البحث`, `لا نتيجةَ حاليّةً أو لا تحديد: ${JSON.stringify({ cur: r.cur, selected: r.selected })}`);
      return;
    }
    // التركيزُ في حقل البحث، فالمحرّرُ يرسم تحديدَه بلون غير النشط (رُصد حيًّا). والنشطُ يُقاس بعد إغلاق البحث أدناه.
    ok(!r.focused && same(r.selected, c["editor.inactiveSelectionBackground"]), `[${name}] التحديدُ غيرُ النشط (التركيزُ في البحث)`,
      `${r.selected} ↔ ${c["editor.inactiveSelectionBackground"]}${r.focused ? " — لكنّ المحرّرَ مركَّز" : ""}`);
    ok(r.contentLine === 0, `[${name}] السطرُ الحاليّ يغيب من المتن تحت التحديد`, `${r.contentLine} عنصر`);
    ok(r.cur.n === 1 && same(r.cur.bg, c["editor.findMatchBackground"]), `[${name}] النتيجةُ الحاليّة`,
      `${r.cur.n} · ${r.cur.bg} ↔ ${c["editor.findMatchBackground"]}`);
    // ‏2px تُقرَّب إلى بكسلات الشاشة الكاملة: على تكبير 125٪ تصير 1.6px (رُصد حيًّا).
    const bw = Math.floor(2 * r.dpr) / r.dpr;
    ok(Math.abs(parseFloat(r.cur.bw) - bw) < 0.01 && same(r.cur.bc, c["editor.findMatchBorder"]), `[${name}] إطارُها ‎2px‎ بلونه`,
      `${r.cur.bw} (المتوقَّع ${bw.toFixed(2)}px على ‏dpr ${r.dpr}) ${r.cur.bc} ↔ ${c["editor.findMatchBorder"]}`);
    ok(r.other && r.other.n === 2 && same(r.other.bg, c["editor.findMatchHighlightBackground"]), `[${name}] بقيّةُ النتائج`,
      r.other ? `${r.other.n} · ${r.other.bg} ↔ ${c["editor.findMatchHighlightBackground"]}` : "لا نتائجَ أخرى");
    ok(same(r.curInk, c["editor.findMatchHighlightForeground"]), `[${name}] نصُّ النتيجة الحاليّة بالحبر`,
      `${r.curInk} ↔ ${c["editor.findMatchHighlightForeground"]}`);
    // الملفُّ نصٌّ عاديّ، فلونُ الكود في البقيّة هو ‏editor.foreground. والمنبعُ يلفّ كلَّ نتيجةٍ بـ‏.findMatchInline
    // (‏findDecorations.ts)، فغيابُها فشل: ولولاها لنجح فحصُ عرض السطر بلا شقّ.
    ok(r.otherInk.length === 2 && r.otherInk.every(x => same(x, c["editor.foreground"])), `[${name}] البقيّةُ بلون الكود لا بالحبر`,
      `${r.otherInk.join(" · ") || "لا عنصرَ ‏.findMatchInline"} ↔ ${c["editor.foreground"]}`);
    // ‏[THM-01d] النتائجُ (الحاليّةُ والبقيّة) بعد التحديد في عناصر سطره وبلا z-index: فتُرسَم فوقه.
    const L = r.layers;
    ok(!!L && L.decoFirst !== null && L.selLast < L.decoFirst && L.z.every(z => z === "auto"),
      `[${name}] ترتيبُ الرسم: نتائجُ البحث فوق التحديد`, L ? `${L.deco.join(" · ") || "لا زخارف"} — z: ${L.z.join(",")}` : "لا سطرَ فيه تحديد");
    // وبقيّةُ النتائج (‏zIndex 10) بعد تظليل الكلمة (0) في السطر نفسه — والاثنان مطلوبان («مكتبة» مظلَّلةٌ تحت تحديدها، رُصد
    // حيًّا): الفرقُ بين word+other ونظيرِه many:.
    // (‏Infinity لا يعبر CDP، فالغيابُ ‎-1‎.)
    ok(!!L && L.findFirst >= 0 && L.wordLast >= 0 && L.wordLast < L.findFirst,
      `[${name}] ترتيبُ الرسم: نتائجُ البحث فوق تظليل الكلمة`, L ? L.deco.join(" · ") : "لا سطرَ فيه تحديد");
    ok(r1.lineW !== null && r.lineW !== null && Math.abs(r.lineW - r1.lineW) <= 0.5,
      `[${name}] عرضُ السطر العربيّ لا يتغيّر بشقّ البحث`, `${r1.lineW} ← ${r.lineW}`);
    // التحديدُ النشط: ‏Escape يغلق البحثَ ويعيد التركيزَ إلى المحرّر والتحديدُ باقٍ.
    await press(cdp, "Escape", "Escape", 27); await sleep(900);
    // وتكرارُ التحديد يُرسَم في «الكتب» و«كتب» بعد لحظة (‏multicursor.ts يؤجّله) — ولا يقع على التحديد نفسِه.
    let r2 = await read(cdp);
    // ‏(وتظليلُ الكلمة غيرُ متزامنٍ كذلك: يُنتظر الاثنان معًا.)
    for (let i = 0; i < 8 && !(r2.layers && r2.layers.occ > 0 && r2.layers.wordOnSel); i++) { await sleep(500); r2 = await read(cdp); }
    const L2 = r2.layers;
    ok(!!L2 && L2.occ === 2 && !L2.occOnSel && L2.selLast < L2.decoFirst && L2.z.every(z => z === "auto"),
      `[${name}] ترتيبُ الرسم: تكرارُ التحديد بعد التحديد ولا يقع عليه`,
      L2 ? `${L2.occ} تكرار · ${L2.deco.join(" · ") || "لا زخارف"} — z: ${L2.z.join(",")}${L2.occOnSel ? " — تكرارٌ على التحديد" : ""}` : "لا سطرَ فيه تحديد");
    // وتظليلُ الكلمة («مكتبة» التي فيها التحديد) يقع على التحديد نفسِه بعده: تراكبُ ‏selection+word في البيانات.
    ok(!!L2 && L2.wordOnSel, `[${name}] ترتيبُ الرسم: تظليلُ الكلمة يقع على تحديدها`, L2 ? L2.deco.join(" · ") : "لا سطرَ فيه تحديد");
    ok(r2.focused && same(r2.selected, c["editor.selectionBackground"]), `[${name}] التحديدُ النشط`,
      `${r2.selected} ↔ ${c["editor.selectionBackground"]}${r2.focused ? "" : " — المحرّرُ غيرُ مركَّز"}`);
    ok(r2.contentLine === 0, `[${name}] السطرُ الحاليّ غائبٌ تحت التحديد النشط`, `${r2.contentLine} عنصر`);
    await shot(cdp, `${tag}-selection.png`);

    // ‏[THM-01c] شريطا السطر: «البحث في التحديد» (‏Alt+L) على تحديدٍ ثمّ نتيجة — تحت ألف نتيجةٍ (السطرُ الأوّل و«كتب»)
    // وفوقها (الملفُّ كلُّه و«ب»). ‏Alt+L يأخذ التحديدَ نطاقًا ما دامت أداةُ البحث ظاهرة.
    const want = { scope: c[BAND_SCOPE] || BANDS_UPSTREAM[BAND_SCOPE][side], range: c[BAND_RANGE] || BANDS_UPSTREAM[BAND_RANGE][side] };
    for (const [label, select, needle, many] of [
      ["تحت ألف نتيجة", async () => { await press(cdp, "Home", "Home", 36, MOD.CTRL); await press(cdp, "End", "End", 35, MOD.SHIFT); }, NEEDLE, false],
      ["فوق ألف نتيجة", async () => { await press(cdp, "Home", "Home", 36, MOD.CTRL); await press(cdp, "End", "End", 35, MOD.CTRL | MOD.SHIFT); }, MANY_NEEDLE, true],
    ]) {
      await press(cdp, "Escape", "Escape", 27); await sleep(500);
      if (!await focusOurEditor(cdp)) throw new Operational(`[${name}] ضاع التركيزُ قبل شريطَي السطر (${label})`);
      await select(); await sleep(300);
      await press(cdp, "f", "KeyF", 70, MOD.CTRL); await sleep(900);
      await press(cdp, "l", "KeyL", 76, MOD.ALT); await sleep(600);
      await press(cdp, "a", "KeyA", 65, MOD.CTRL); await cdp.cmd("Input.insertText", { text: needle }); await sleep(700);
      await press(cdp, "Enter", "Enter", 13); await sleep(900);
      let b = await readBands(cdp);
      if (b.error) throw new Operational(`[${name}] قراءةُ شريطَي السطر: ${b.error}`);
      for (let i = 0; i < 8 && !(b.row && b.scope >= 0 && b.deco > 0); i++) { await sleep(500); b = await readBands(cdp); }
      await shot(cdp, `${tag}-bands-${many ? "many" : "few"}.png`);
      const n = matchTotal(b.count);
      ok(many ? n > 1000 : n > 0 && n <= 1000, `[${name}] شريطا السطر (${label}): عددُ النتائج`, `«${b.count}» ⇒ ${n}`);
      if (!b.row) { ok(false, `[${name}] شريطا السطر (${label}): لا صفَّ فيه شريطُ السطر`, "البحثُ لم يضع rangeHighlight"); continue; }
      ok(b.scope >= 0 && b.selLast < b.scope && b.scope < b.range && b.range < b.decoFirst && b.z.every(z => z === "auto") && b.full,
        `[${name}] ترتيبُ الرسم (${label}): التحديدُ ثمّ نطاقُ البحث ثمّ شريطُ السطر ثمّ الزخارف، بعرض السطر`,
        `${b.classes.join(" · ")} — z: ${b.z.join(",")}${b.full ? "" : " — ليسا بعرض السطر"}`);
      ok(same(b.scopeBg, want.scope) && same(b.rangeBg, want.range), `[${name}] شريطا السطر (${label}) بلونهما`,
        `${b.scopeBg} ↔ ${want.scope} · ${b.rangeBg} ↔ ${want.range}`);
    }
  } finally {
    try { cdp?.close(); } catch { /* */ }
    await killTree(proc);
    if (!KEEP) { try { rmSync(tmp, { recursive: true, force: true }); } catch (e) { log(`تعذّر حذفُ ${tmp}: ${e.code || e.message}`); } }
    else log(`أُبقيت المساحة: ${tmp}`);
  }
}

(async () => {
  log(`الحزمة: ${EXE}`);
  await measure(THEMES[0], "dark");
  await measure(THEMES[1], "light");
  // ‏[THM-01b] لونُ محرّرٍ مخصَّص: الطبقاتُ بالشفافيّة التي كتبتها الأداةُ له.
  await measure(THEMES[0], "dark-custom", CUSTOM.dark);
  await measure(THEMES[1], "light-custom", CUSTOM.light);
  console.log(`\n${passed} نجح · ${gaps} فجوة معلَنة · ${failed} فشل`);
  // لا قياسَ أصلًا ليس نجاحًا: أربعةُ قياساتٍ (سمتان، ومحرّرٌ مخصَّصٌ في كلٍّ) كلُّها فجواتٌ تخرج بـ2.
  process.exit(failed ? 1 : passed === 0 ? 2 : 0);
})().catch(e => {
  console.error(`❌ خطأٌ تشغيليّ: ${e instanceof Operational ? e.message : e.stack || e.message}`);
  process.exit(2);
});
