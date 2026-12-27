"use strict";
/**
 * اختباراتُ الموجة الثالثة — الوحداتُ النقيّة: تسميةُ محارف الاتّجاه [BS-02]، وحارسُ
 * الأسماء [BS-03]، والترتيبُ العربيّ [DX-06]، والمساعدةُ داخل المحرّر [ON-03]،
 * وإخبارُ الإصدارات [ON-04].
 */
const test = require("node:test");
const assert = require("node:assert");

const D = require("./bidi-decorate.js");
const V = require("./validate-name.js");
const NG = require("./name-guard.js");
const S = require("./arabic-sort.js");
const H = require("./help-panel.js");
// [WEB-06] القارئُ صار مُحقَنًا — والقرصُ يسكن وحدةً خاصّةً بالمكتب.
const { nodeReader } = require("./help-data-node.js");
// [ON-03] البياناتُ تُولَّد في الحزمة من `site/data/` (‏build/lib/help_data.py) ولا تُحفَظ في
// الامتداد — فالاختبارُ يقرأ مصدرَها نفسَه: ‏`nodeReader` يضمّ `DATA_DIR` إلى ما يُعطاه. وهذا يعمل
// لأنّ `DATA_DIR` («data») هو اسمُ مجلّد الموقع أيضًا؛ وتطابقُهما مع ما يكتبه المولِّد يحرسه [ON-03].
const READ = nodeReader(require("node:path").join(__dirname, "..", "..", "site"));
const R = require("./release-notice.js");

const ch = (cp) => String.fromCharCode(cp);
const RLO = ch(0x202e), RLM = ch(0x200f), PDF = ch(0x202c);

// ───────────────────── [BS-02] تسميةُ محارف الاتّجاه ─────────────────────

test("يُسمّي كلَّ محرفٍ في المدى المرئيّ، الشرعيَّ والمشبوهَ معًا", () => {
  const items = D.decorationsFor("a" + RLM + "b\nc" + RLO + "d" + PDF, 0, 1);
  assert.deepStrictEqual(items.map((i) => i.code), ["RLM", "RLO", "PDF"]);
  // الرقاقةُ **معزولةٌ اتّجاهيًّا**: القوسان ⟪⟫ محايدان ومرآتيّان فينقلبان في سطرٍ عربيّ.
  assert.deepStrictEqual(items.map((i) => i.label),
    ["⁦⟪RLM⟫⁩", "⁦⟪RLO⟫⁩", "⁦⟪PDF⟫⁩"]);
});

test("الأسطرُ خارج المدى المرئيّ لا تُزخرَف (ملفٌّ بألوفِ العلامات لا يبني ألوفَ زخارف)", () => {
  const text = ["a" + RLM, "b" + RLM, "c" + RLM, "d" + RLM].join("\n");
  assert.strictEqual(D.decorationsFor(text, 1, 2).length, 2);
  assert.strictEqual(D.decorationsFor(text, 0, 3).length, 4);
});

test("التلميحُ يميّز العلامةَ الشرعيّةَ من القالب — والقرارُ بلا معلومةٍ قرارٌ عشوائيّ", () => {
  const [mark] = D.decorationsFor(RLM, 0, 0);
  const [ctrl] = D.decorationsFor(RLO, 0, 0);
  assert.ok(mark.hover.includes("مشروعة"), mark.hover);
  assert.ok(ctrl.hover.includes("يقلب"), ctrl.hover);
});

test("سقفُ الزخارف يُحترَم", () => {
  const many = RLM.repeat(D.MAX_DECORATIONS + 50);
  assert.strictEqual(D.decorationsFor(many, 0, 0).length, D.MAX_DECORATIONS);
});

// ───────────────────── [BS-03] حارسُ الأسماء ─────────────────────

test("اسمٌ عربيٌّ سليمٌ يمرّ", () => {
  assert.strictEqual(V.checkName("مرحبا.txt"), null);
  assert.strictEqual(V.checkName("مشروع-عربي_2"), null);
});

test("الانتحالُ يُكشَف **ويُسمّى** (كي يعرف المستخدمُ ما الذي يُزال)", () => {
  const bad = V.checkName("ملف" + RLO + "gpj.exe");
  assert.strictEqual(bad.reason, V.REASON.BIDI_SPOOF);
  assert.deepStrictEqual(bad.chars, ["U+202E"]);
});

test("الانتحالُ يُفحَص **قبل** المحارف الممنوعة (وإلّا ضاع السببُ الأدقّ)", () => {
  const bad = V.checkName("ملف" + RLO + "/x");
  assert.strictEqual(bad.reason, V.REASON.BIDI_SPOOF, "السببُ المُسمّى أنفعُ من «محارف غير صالحة»");
});

test("بقيّةُ الأسباب تبقى كما كانت (لا انحدارَ بالاستخراج)", () => {
  assert.strictEqual(V.checkName("  ").reason, V.REASON.EMPTY);
  assert.strictEqual(V.checkName("..").reason, V.REASON.DOT_NAMES);
  assert.strictEqual(V.checkName("a/b").reason, V.REASON.INVALID_CHARS);
  assert.strictEqual(V.checkName("اسم.").reason, V.REASON.TRAILING_DOT_SPACE);
  assert.strictEqual(V.checkName("CON.txt").reason, V.REASON.RESERVED);
  assert.strictEqual(V.checkName("x".repeat(256)).reason, V.REASON.TOO_LONG);
});

test("الإزالةُ تمسّ محارفَ الانتحال وحدَها", () => {
  assert.strictEqual(V.stripSpoofChars("ملف" + RLO + "x"), "ملفx");
  assert.strictEqual(V.stripSpoofChars("ملف-عاديّ.txt"), "ملف-عاديّ.txt");
  assert.strictEqual(V.stripSpoofChars(null), "");
});

test("‏basenameOf يستخرج الاسمَ من مسار URI، وspoofCharsIn يحكم عليه", () => {
  assert.strictEqual(NG.basenameOf({ path: "/a/b/مرحبا.txt" }), "مرحبا.txt");
  assert.strictEqual(NG.basenameOf({ path: "بلا-فاصل" }), "بلا-فاصل");
  assert.strictEqual(NG.basenameOf(null), "");
  assert.deepStrictEqual(NG.spoofCharsIn("x" + RLO + "y"), ["U+202E"]);
  assert.strictEqual(NG.spoofCharsIn("مرحبا.txt"), null);
  // اسمٌ ممنوعٌ لسببٍ آخرَ ليس شأنَ هذا الحارس: نظامُ الملفّات يرفضه ويعرض خطأه.
  assert.strictEqual(NG.spoofCharsIn("CON.txt"), null);
});

// ───────────────────── [DX-06] الترتيبُ العربيّ ─────────────────────

test("الهمزاتُ تتجاور بدل أن تتباعد بنقطة الكود", () => {
  const names = ["احمد", "بشير", "أحمد", "إبراهيم", "ابراهيم"];
  const sorted = S.sortArabic(names);
  // «أحمد» و«احمد» متجاورتان، و«إبراهيم» و«ابراهيم» كذلك — والبشير بعدهما.
  assert.strictEqual(Math.abs(sorted.indexOf("أحمد") - sorted.indexOf("احمد")), 1);
  assert.strictEqual(Math.abs(sorted.indexOf("إبراهيم") - sorted.indexOf("ابراهيم")), 1);
  assert.strictEqual(sorted[sorted.length - 1], "بشير");
});

test("الترتيبُ الطبيعيُّ للأرقام داخل الأسماء", () => {
  assert.deepStrictEqual(S.sortArabic(["ملف10", "ملف2", "ملف1"]), ["ملف1", "ملف2", "ملف10"]);
});

test("الفرزُ لا يعدّل الأصل (دالّةٌ نقيّة)", () => {
  const src = ["ب", "أ"];
  const out = S.sortArabic(src);
  assert.deepStrictEqual(src, ["ب", "أ"]);
  assert.notStrictEqual(out, src);
});

test("يفرز بمفتاحٍ مستخرَجٍ حين تكون العناصرُ كائنات", () => {
  const rows = [{ ar: "ب" }, { ar: "أ" }];
  assert.deepStrictEqual(S.sortArabic(rows, (r) => r.ar).map((r) => r.ar), ["أ", "ب"]);
});

// ───────────────────── [ON-03] المساعدةُ داخل المحرّر ─────────────────────

test("المسردُ يُقرأ ويُفرَز عربيًّا", () => {
  const rows = H.glossaryRows(H.readData(READ, H.GLOSSARY_FILE));
  assert.ok(rows.length >= 20, "قُرِئ المسردُ المحزوم: " + rows.length);
  assert.deepStrictEqual(rows.map((r) => r.ar), S.sortArabic(rows.map((r) => r.ar)));
});

test("الاختصاراتُ تُسطَّح بحفظ ترتيب المجموعات (ترتيبٌ تعليميٌّ مقصود)", () => {
  const rows = H.keybindingRows(H.readData(READ, H.KEYBINDINGS_FILE));
  assert.ok(rows.length >= 50, String(rows.length));
  // [DX-03] المجموعاتُ بترتيبها المكتوب (تعليميٌّ: الأساسيّاتُ أوّلًا) لا مفروزةً أبجديًّا.
  assert.strictEqual(rows[0].group, "أساسيّات", "المجموعةُ الأولى كما كُتِبت لا مفروزةً");
  assert.ok(rows.some((r) => r.win === "F5" && r.ar.includes("التنقيح")),
    "لوحةُ المساعدة تعرف F5 بمعناه في محراب");
  assert.ok(rows.every((r) => r.ar && r.win));
  // ‏`note` (الجولة 16/17): «فتح مجلّد» على ماك بلا اختصارٍ مستقلّ — الملاحظةُ تصل الصفَّ
  // وتُرى في HTML اللوحة تحت الاسم؛ بلاها كانت اللوحةُ تعرض «فتح مجلّد | Cmd+O» فتكذب على ماك.
  const folder = rows.find((r) => r.ar === "فتح مجلّد");
  assert.ok(folder && folder.note && folder.note.includes("Cmd+O"),
    "صفُّ «فتح مجلّد» يحمل note غيرَ فارغة تذكر Cmd+O: " + JSON.stringify(folder));
  // [T445] في المتصفّح على ماك للمجلّد اختصارُه (الرقعة 050)، وعمودُ ماك يعرض اختصارَ المكتب.
  assert.ok(folder.note.includes("Cmd+K Cmd+O"),
    "الملاحظةُ لا تذكر اختصارَ المجلّد في المتصفّح على ماك: " + folder.note);
  const panel = H.buildHtml([], [folder]);
  assert.ok(panel.includes(JSON.stringify(folder.note)), "الملاحظةُ تصل بياناتِ اللوحة");
  assert.ok(/el\('small', 'note', r\.note\)/.test(panel) && /\.note \{/.test(panel),
    "اللوحةُ ترسم `note` تحت الاسم وتنسّقه");
  assert.ok(rows.every((r) => typeof r.note === "string"), "كلُّ صفٍّ يحمل note نصًّا ولو فارغًا");
});

test("‏[DX-01 حيًّا] البحثُ يجد رغم اختلاف الهمزة والتاء المربوطة والتشكيل", () => {
  const rows = H.glossaryRows(H.readData(READ, H.GLOSSARY_FILE));
  const f = (q) => H.filterRows(rows, q, ["ar", "en"]).map((r) => r.ar);
  assert.deepStrictEqual(f("لوحه الاوامر"), ["لوحة الأوامر"], "بلا همزةٍ ولا تاءٍ مربوطة");
  assert.deepStrictEqual(f("لوحة الأوامر"), ["لوحة الأوامر"], "بالرسم الكامل");
  assert.ok(f("Command").includes("لوحة الأوامر"), "بالإنجليزيّة أيضًا");
  assert.strictEqual(f("").length, rows.length, "استعلامٌ فارغٌ يعرض الكلّ");
});

test("بياناتٌ مفقودةٌ تُقرأ `null` ولا ترمي (سقوطٌ لطيف)", () => {
  assert.strictEqual(H.readData(READ, "لا-وجود-له.json"), null);
  assert.deepStrictEqual(H.glossaryRows(null), []);
  assert.deepStrictEqual(H.keybindingRows(null), []);
});

test("‏HTML اللوحة: بلا مورد خارجيّ، وبـCSP صارم، ونصٌّ مهروب", () => {
  // عيّنةٌ فيها **المحارفُ الخمسةُ الخطِرةُ كلُّها** لا `<` وحدَه: بيانُ اللوحة يُحقَن
  // JSON لا HTML، وهذا هو ما يُختبَر — أن يبقى الحقنُ مُغلَقًا مهما كان النصّ [PF-02].
  const nasty = `<script>alert(1)</script>&"'>`;
  const html = H.buildHtml([{ ar: nasty, en: "x" }], []);
  assert.ok(html.includes("default-src 'none'"), "CSP صارم");
  assert.ok(!/https?:\/\//.test(html), "لا مورد خارجيّ إطلاقًا");
  assert.ok(html.includes('dir="rtl"') && html.includes('lang="ar"'));
  assert.ok(!/<script>alert/.test(html), "النصُّ مهروبٌ لا مُدرَجٌ HTML");
});

// ‏[WEB-14] الوحدةُ نفسُها تُحمَّل في عامل الويب، ولا `process` هناك. كان `buildHtml` يقرأ
// ‏`process.platform` بعد أن تُنشأ اللوحة، فكانت «مساعدة محراب» تُفتح فارغةً في المتصفّح.
function withoutProcess(nav, fn) {
  const saved = Object.getOwnPropertyDescriptor(globalThis, "process");
  const savedNav = Object.getOwnPropertyDescriptor(globalThis, "navigator");
  Object.defineProperty(globalThis, "process", { value: undefined, configurable: true, writable: true });
  Object.defineProperty(globalThis, "navigator", { value: nav, configurable: true, writable: true });
  try {
    return fn();
  } finally {
    Object.defineProperty(globalThis, "process", saved);
    if (savedNav) Object.defineProperty(globalThis, "navigator", savedNav);
    else delete globalThis.navigator;
  }
}

test("‏[WEB-14] HTML اللوحة يُبنى في عاملٍ بلا `process`، وماكُ المتصفّح يُعرَف من navigator", () => {
  const rows = H.keybindingRows(H.readData(READ, H.KEYBINDINGS_FILE));
  const mac = withoutProcess({ platform: "MacIntel", userAgent: "Mozilla/5.0 (Macintosh)" },
    () => H.buildHtml([], rows));
  assert.ok(mac.includes("const IS_MAC = true;"), "ماكٌ في المتصفّح ⇒ اختصاراتُ ماك");
  const win = withoutProcess({ platform: "Win32", userAgent: "Mozilla/5.0 (Windows NT 10.0)" },
    () => H.buildHtml([], rows));
  assert.ok(win.includes("const IS_MAC = false;"), "ويندوز في المتصفّح ⇒ لا اختصاراتِ ماك");
  // كلُّ قرينةٍ وحدها تكفي: متصفّحاتٌ تُفرغ `platform`، وأخرى توحّد وكيلَ المستخدم.
  assert.strictEqual(withoutProcess({ platform: "", userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X)" },
    () => H.isMacHost()), true, "وكيلُ مستخدمٍ ماكيٌّ و`platform` فارغ ⇒ ماك");
  assert.strictEqual(withoutProcess({ platform: "MacIntel", userAgent: "" }, () => H.isMacHost()), true,
    "`platform` ماكيٌّ ووكيلُ مستخدمٍ فارغ ⇒ ماك");
  assert.strictEqual(withoutProcess(undefined, () => H.isMacHost()), false, "بلا process ولا navigator ⇒ ليس ماكًا");
  assert.strictEqual(H.isMacHost(), process.platform === "darwin", "في العقدة: من process كما كان");
});

// ───────────────────── [ON-04] إخبارُ الإصدارات ─────────────────────

test("مقارنةُ الإصدارات **رقميّةٌ لا نصّيّة**", () => {
  assert.strictEqual(R.compareVersions("1.121.5141", "1.121.999"), 1, "٥١٤١ > ٩٩٩ رقميًّا");
  assert.strictEqual(R.compareVersions("1.2", "1.2.0"), 0);
  assert.strictEqual(R.compareVersions("1.2.0", "1.10.0"), -1);
});

test("‏evaluateManifest يميّز الأحدثَ ويحتمل مانيفستًا فاسدًا", () => {
  assert.deepStrictEqual(R.evaluateManifest({ version: "2.0.0" }, "1.0.0"),
    { newer: true, version: "2.0.0" });
  assert.deepStrictEqual(R.evaluateManifest({ version: "1.0.0" }, "1.0.0"),
    { newer: false, version: "1.0.0" });
  assert.deepStrictEqual(R.evaluateManifest(null, "1.0.0"), { newer: false, version: null });
  assert.deepStrictEqual(R.evaluateManifest({}, "1.0.0"), { newer: false, version: null });
});

test("الفاصلُ الزمنيُّ يمنع فحصًا في كلّ إقلاع", () => {
  assert.ok(R.isDue(undefined, 1000), "أوّلُ مرّةٍ مستحقّة");
  assert.ok(!R.isDue(1000, 1000 + R.MIN_INTERVAL_MS - 1));
  assert.ok(R.isDue(1000, 1000 + R.MIN_INTERVAL_MS));
});

function fakeVs(opts = {}) {
  const st = { info: [], warn: [], opened: [], ran: [] };
  let asked = 0;
  return {
    st,
    vscode: {
      commands: {
        executeCommand: async (id) => {
          if (opts.commandFails) throw new Error("command not found");
          st.ran.push(id);
        },
      },
      Uri: { parse: (u) => u },
      env: { openExternal: async (u) => { st.opened.push(u); } },
      window: {
        showInformationMessage: async (m, ...items) => {
          st.info.push(m);
          const a = asked++ === 0 ? opts.answer : opts.answer2;
          return a === undefined ? undefined : items[a];
        },
        showWarningMessage: (m) => { st.warn.push(m); },
      },
    },
  };
}
const mem = (init = {}) => {
  const s = { ...init };
  return { get: (k) => s[k], update: async (k, v) => { s[k] = v; }, _s: s };
};
const deps = (o) => ({
  fetchManifest: async () => ({ version: "2.0.0" }),
  currentVersion: "1.0.0",
  downloadUrl: "https://example.invalid/dl",
  now: 1_000_000,
  ...o,
});

test("**لا شبكةَ بلا إذنٍ صريح** — ورفضُ الإذن يُحترَم في كلّ إقلاع", async () => {
  let fetched = 0;
  const m = mem();
  const a = fakeVs({ answer: 1 }); // «لا، شكرًا»
  await R.checkForUpdate(a.vscode, m, deps({ fetchManifest: async () => { fetched++; return {}; } }));
  assert.strictEqual(fetched, 0, "لم تُمَسّ الشبكةُ إطلاقًا");
  assert.strictEqual(m.get(R.CONSENT_KEY), false);

  const b = fakeVs();
  await R.checkForUpdate(b.vscode, m, deps({ fetchManifest: async () => { fetched++; return {}; } }));
  assert.strictEqual(fetched, 0);
  assert.strictEqual(b.st.info.length, 0, "ولا يُسأل ثانيةً");
});

test("إغلاقُ سؤال الإذن يؤجّله ولا يُسجَّل رفضًا", async () => {
  const m = mem();
  const a = fakeVs(); // answer undefined ⇒ أُغلِق
  await R.checkForUpdate(a.vscode, m, deps());
  assert.strictEqual(m.get(R.CONSENT_KEY), undefined, "لم يُحسَم — يُسأل لاحقًا");
});

test("بالإذن: يُخبَر بالأحدث مرّةً، ويفتح صفحةَ التنزيل عند الطلب", async () => {
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs({ answer: 0 }); // «افتح صفحة التنزيل»
  const r = await R.checkForUpdate(a.vscode, m, deps());
  assert.deepStrictEqual(r, { checked: true, newer: true, version: "2.0.0" });
  assert.deepStrictEqual(a.st.opened, ["https://example.invalid/dl"]);

  // الفاصلُ الزمنيُّ يمنع التكرارَ في الإقلاع التالي.
  const b = fakeVs({ answer: 0 });
  const r2 = await R.checkForUpdate(b.vscode, m, deps({ now: 1_000_001 }));
  assert.strictEqual(r2.checked, false);
  assert.strictEqual(b.st.info.length, 0);
});

test("لا يُكرَّر الخبرُ عن الإصدار نفسِه ولو حان الفاصل", async () => {
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs({ answer: 1 });
  await R.checkForUpdate(a.vscode, m, deps());
  assert.strictEqual(a.st.info.length, 1);
  const b = fakeVs({ answer: 1 });
  await R.checkForUpdate(b.vscode, m, deps({ now: 1_000_000 + R.MIN_INTERVAL_MS * 2 }));
  assert.strictEqual(b.st.info.length, 0, "الإصدارُ نفسُه — لا خبرَ مكرّر");
});

test("الفشلُ صامتٌ في الفحص الدوريّ، مُعلَنٌ في الطلب اليدويّ", async () => {
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs();
  await R.checkForUpdate(a.vscode, m, deps({ fetchManifest: async () => { throw new Error("لا شبكة"); } }));
  assert.strictEqual(a.st.warn.length, 0, "صمتُ الفحص الدوريّ أدب");

  const b = fakeVs();
  await R.checkForUpdate(b.vscode, m, deps({
    force: true, now: 2_000_000,
    fetchManifest: async () => { throw new Error("لا شبكة"); },
  }));
  assert.strictEqual(b.st.warn[0], R.COPY.failed, "وصمتُ الطلب إهمال");
});

test("الطلبُ اليدويُّ يقول «محدَّث» حين لا جديد (لا يُترَك المستخدمُ بلا جواب)", async () => {
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs();
  await R.checkForUpdate(a.vscode, m, deps({ force: true, fetchManifest: async () => ({ version: "1.0.0" }) }));
  assert.strictEqual(a.st.info[0], R.COPY.upToDate("1.0.0"));
});

test("«نعم، افحص» يُجاب: محدَّثٌ أو تعذّر، ثمّ يعود الفحصُ الدوريُّ إلى صمته", async () => {
  const m = mem();
  const a = fakeVs({ answer: 0 });
  await R.checkForUpdate(a.vscode, m, deps({ fetchManifest: async () => ({ version: "1.0.0" }) }));
  assert.deepStrictEqual(a.st.info, [R.COPY.ask, R.COPY.upToDate("1.0.0")]);
  const b = fakeVs();
  await R.checkForUpdate(b.vscode, m, deps({ now: 1_000_000 + R.MIN_INTERVAL_MS * 2, fetchManifest: async () => ({ version: "1.0.0" }) }));
  assert.strictEqual(b.st.info.length, 0, "فحصٌ دوريٌّ بلا جديدٍ لا يتكلّم");
  const c = fakeVs({ answer: 0 });
  await R.checkForUpdate(c.vscode, mem(), deps({ fetchManifest: async () => null }));
  assert.deepStrictEqual(c.st.warn, [R.COPY.failed]);
  const d = fakeVs({ answer: 1 });
  await R.checkForUpdate(d.vscode, mem(), deps());
  assert.deepStrictEqual(d.st.info, [R.COPY.ask], "والرفضُ لا يُتبَع بكلام");
});

test("جوابُ «نعم، افحص» لا يُسكته فحصٌ سبقه بلحظة ولا خبرٌ سبق عن الإصدار نفسِه", async () => {
  const a = fakeVs({ answer: 0 });
  await R.checkForUpdate(a.vscode, mem({ [R.LAST_CHECK_KEY]: 1_000_000 - 1 }), deps({ fetchManifest: async () => ({ version: "1.0.0" }) }));
  assert.deepStrictEqual(a.st.info, [R.COPY.ask, R.COPY.upToDate("1.0.0")], "فُحص قبل لحظة");
  const b = fakeVs({ answer: 0 });
  await R.checkForUpdate(b.vscode, mem({ [R.LAST_NOTIFIED_KEY]: "2.0.0" }), deps());
  assert.deepStrictEqual(b.st.info, [R.COPY.ask, R.COPY.available("2.0.0", "1.0.0")], "أُخبِر به من قبل");
});

test("من رفض ثمّ طلب الفحصَ بنفسه يُسأل من جديد، ورفضُه يُحفَظ", async () => {
  const m = mem({ [R.CONSENT_KEY]: false });
  const shut = fakeVs();
  await R.checkForUpdate(shut.vscode, m, deps({ force: true }));
  assert.deepStrictEqual(shut.st.info, [R.COPY.ask], "لا يُقابَل الطلبُ بالصمت");
  assert.strictEqual(m.get(R.CONSENT_KEY), false, "وإغلاقُ السؤال لا يمحو الرفض");
  const yes = fakeVs({ answer: 0 });
  await R.checkForUpdate(yes.vscode, m, deps({ force: true, fetchManifest: async () => ({ version: "1.0.0" }) }));
  assert.deepStrictEqual(yes.st.info, [R.COPY.ask, R.COPY.upToDate("1.0.0")]);
  assert.strictEqual(m.get(R.CONSENT_KEY), true);
});

test("ملفُّ إصداراتٍ بلا رقمِ إصدار: تعذّر الفحص، لا «محدَّث»", async () => {
  const a = fakeVs();
  await R.checkForUpdate(a.vscode, mem({ [R.CONSENT_KEY]: true }), deps({ force: true, fetchManifest: async () => ({}) }));
  assert.deepStrictEqual([a.st.info, a.st.warn], [[], [R.COPY.failed]]);
});

test("نصوصُ الإشعار بلا علامات تنسيق: الإشعارُ يعرضها كما هي", () => {
  for (const [k, v] of Object.entries(R.COPY)) {
    const text = typeof v === "function" ? v("1.0.0", "0.9.0") : v;
    assert.ok(!/\*\*|`/.test(text), `${k}: ${text}`);
  }
});

// ───────────────────── [UPD-03] الإشعارُ يتنحّى حيث يعمل المحدِّث ─────────────────────

test("‏updaterHandles: ويندوزُ مكتبيٌّ محلّيٌّ بتغذيةٍ ووضعٍ غيرِ none وحدَه", () => {
  const win = { platform: "win32", desktop: true, remote: false, updateUrl: "https://example.invalid/u", updateMode: "default" };
  const cases = [
    [win, true, "ويندوز بتغذيةٍ ووضعٍ افتراضيّ"],
    [{ ...win, updateMode: undefined }, true, "الإعدادُ غيرُ مقروء ⇒ الافتراضيّ"],
    [{ ...win, updateMode: "manual" }, true, "اليدويُّ محدِّثٌ أيضًا"],
    [{ ...win, updateMode: "start" }, true, "عند الإقلاع محدِّثٌ أيضًا"],
    [{ ...win, updateMode: "none" }, false, "عطّله المستخدم ⇒ يعود الإشعار"],
    [{ ...win, updateUrl: null }, false, "بلا تغذية (نسخةٌ قديمةٌ أو بناءٌ محلّيّ)"],
    [{ ...win, updateUrl: "" }, false, "تغذيةٌ فارغة"],
    [{ ...win, platform: "darwin" }, false, "ماك بلا محدِّث"],
    [{ ...win, platform: "linux" }, false, "لينكس بلا محدِّث"],
    [{ ...win, desktop: false }, false, "الويب"],
    [{ ...win, remote: true }, false, "امتدادٌ على خادمٍ بعيد لا يرى محدِّثَ الجهاز"],
    [null, false, "بلا حقائق"],
  ];
  for (const [f, want, why] of cases) assert.strictEqual(R.updaterHandles(f), want, why);
});

test("حيث يعمل المحدِّث: **لا سؤالَ ولا شبكةَ** في الفحص الدوريّ", async () => {
  let fetched = 0;
  const m = mem();
  const a = fakeVs({ answer: 0 });
  const r = await R.checkForUpdate(a.vscode, m, deps({
    updater: true, fetchManifest: async () => { fetched++; return { version: "2.0.0" }; },
  }));
  assert.strictEqual(fetched, 0, "لا شبكةَ من الإشعار");
  assert.strictEqual(a.st.info.length, 0, "لا سؤالَ إذنٍ ولا خبرَ ثانٍ");
  assert.strictEqual(m.get(R.CONSENT_KEY), undefined, "ولا يُسجَّل جوابٌ لم يُسأل");
  assert.strictEqual(m.get(R.LAST_CHECK_KEY), undefined, "ولا يُحسب فحصًا");
  assert.deepStrictEqual(a.st.ran, [], "ولا يُشغَّل فحصُ المحدِّث بلا طلب");
  assert.deepStrictEqual(r, { checked: false, newer: false, version: null, delegated: true });
});

test("حيث يعمل المحدِّث: الطلبُ اليدويُّ يحيل إلى فحصه، ولو سبق رفضُ الإذن", async () => {
  let fetched = 0;
  const m = mem({ [R.CONSENT_KEY]: false });
  const a = fakeVs();
  const r = await R.checkForUpdate(a.vscode, m, deps({
    updater: true, force: true, fetchManifest: async () => { fetched++; return { version: "2.0.0" }; },
  }));
  assert.deepStrictEqual(a.st.ran, ["update.checkForUpdate"], "فحصُ المحدِّث نفسِه (أمرُ VS Code المدمج)");
  assert.deepStrictEqual(r, { checked: false, newer: false, version: null, delegated: true });
  assert.strictEqual(fetched, 0);
  assert.strictEqual(a.st.info.length + a.st.warn.length, 0, "النتيجةُ بلسان المحدِّث لا بخبرٍ ثانٍ");
});

test("أمرُ المحدِّث يتعذّر ⇒ يمضي الطلبُ اليدويُّ إلى الإشعار ولا يُترَك بلا جواب", async () => {
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs({ commandFails: true, answer: 1 });
  const r = await R.checkForUpdate(a.vscode, m, deps({ updater: true, force: true }));
  assert.strictEqual(r.checked, true, "مضى إلى الإشعار");
  assert.strictEqual(a.st.info[0], R.COPY.available("2.0.0", "1.0.0"));
});

test("سؤالُ الإذن لا يَعِد بمحدِّثٍ: يُرى حيث لا محدِّث وحدَه", () => {
  assert.ok(!/ويندوز|المحدِّث/.test(R.COPY.ask), "سؤالُ الإذن يَعِد بمحدِّث: " + R.COPY.ask);
});

test("حيث يعمل المحدِّث: الطلبُ اليدويُّ لا يسأل الإذنَ قبل الإحالة", async () => {
  const m = mem();
  const a = fakeVs({ answer: 0 });
  await R.checkForUpdate(a.vscode, m, deps({ updater: true, force: true }));
  assert.strictEqual(a.st.info.length, 0, "سُئل الإذنُ قبل الإحالة إلى المحدِّث");
  assert.strictEqual(m.get(R.CONSENT_KEY), undefined);
});

test("أمرُ المحدِّث يتعذّر ولم يُسأل الإذنُ بعد ⇒ يُسأل كما في ماك ولينكس", async () => {
  const a = fakeVs({ commandFails: true });
  await R.checkForUpdate(a.vscode, mem(), deps({ updater: true, force: true }));
  assert.strictEqual(a.st.info[0], R.COPY.ask);
});

test("النافذةُ البعيدة لا تفحص دوريًّا، ويُجاب فيها الطلبُ اليدويّ", async () => {
  let fetched = 0;
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs({ answer: 1 });
  const fm = async () => { fetched++; return { version: "2.0.0" }; };
  await R.checkForUpdate(a.vscode, m, deps({ remote: true, fetchManifest: fm }));
  assert.strictEqual(fetched, 0, "نافذةٌ بعيدةٌ فحصت دوريًّا");
  assert.strictEqual(a.st.info.length, 0);
  await R.checkForUpdate(a.vscode, m, deps({ remote: true, force: true, fetchManifest: fm }));
  assert.strictEqual(fetched, 1, "الطلبُ اليدويُّ في نافذةٍ بعيدةٍ بلا جواب");
  assert.strictEqual(a.st.info[0], R.COPY.available("2.0.0", "1.0.0"));
});

// الحقائقُ من بيئة التشغيل: ‏`vscode` مزيّف، وproduct.json يُقرأ من appRoot وحدَه.
function envVs({ uiKind = 1, remoteName, mode, appRoot = "/app" } = {}) {
  return {
    UIKind: { Desktop: 1, Web: 2 },
    env: { uiKind, remoteName, appRoot },
    workspace: {
      getConfiguration: (section) => ({
        get: (key) => (section === "update" && key === "mode" ? mode : undefined),
      }),
    },
  };
}
const productAt = (product) => (root) => {
  if (root !== "/app") throw new Error("ENOENT " + root);
  return product;
};

test("‏updaterActive يجمع الحقائقَ من بيئة التشغيل", () => {
  const feed = productAt({ updateUrl: "https://example.invalid/u" });
  const cases = [
    [envVs(), feed, "win32", true, "من البيئة: ويندوز مكتبيّ بتغذية"],
    [envVs({ mode: "none" }), feed, "win32", false, "من البيئة: `update.mode` ‏none يُقرأ من قسم update"],
    [envVs({ mode: "manual" }), feed, "win32", true, "من البيئة: manual"],
    [envVs({ uiKind: 2 }), feed, "win32", false, "من البيئة: واجهةُ الويب"],
    [envVs({ remoteName: "ssh-remote" }), feed, "win32", false, "من البيئة: نافذةٌ بعيدة"],
    [envVs({ appRoot: "/elsewhere" }), feed, "win32", false, "من البيئة: product.json يتعذّر ⇒ الإشعار"],
    [envVs(), productAt({ updateUrl: null }), "win32", false, "من البيئة: منتجٌ بلا تغذية"],
    [envVs(), feed, "darwin", false, "من البيئة: ماك"],
  ];
  for (const [vs, read, platform, want, why] of cases) {
    assert.strictEqual(R.updaterActive(vs, read, platform), want, why);
  }
});

test("[UPD-07] الإصدارُ المقارَن هو إصدارُ محرابٍ المثبَّت، وما لا يُعرف لا يُفحَص به", async () => {
  const at = (version) => R.installedVersion(envVs(), productAt({ version }));
  assert.strictEqual(at("1.143.18387"), "1.143.18387");
  for (const bad of [undefined, "", "1.143", "dev", 1, "1.143.18387-insider", "v1.143.18387"]) assert.strictEqual(at(bad), "", `إصدارٌ غيرُ صالح: ${bad}`);
  assert.strictEqual(R.installedVersion(envVs({ appRoot: "/elsewhere" }), productAt({ version: "1.143.18387" })), "", "تعذّرت القراءة");
  // ما وقع: صاحبُ 1.143.18387 دُعي إلى 1.143.18359 لأنّ المقارنةَ كانت بإصدار الامتداد.
  const a = fakeVs();
  await R.checkForUpdate(a.vscode, mem({ [R.CONSENT_KEY]: true }),
    deps({ currentVersion: at("1.143.18387"), fetchManifest: async () => ({ version: "1.143.18359" }) }));
  assert.deepStrictEqual(a.st.info, [], "لا خبرَ عن إصدارٍ أقدمَ من المثبَّت");
});

test("[UPD-07] إصدارٌ مجهول: من طلب الفحصَ يُقال له، والفحصُ الدوريّ يصمت، ولا شبكةَ ولا سؤالَ إذن", async () => {
  for (const [force, warn] of [[true, [R.COPY.unknownVersion]], [false, []]]) {
    let fetched = 0;
    const a = fakeVs();
    const r = await R.checkForUpdate(a.vscode, mem(), deps({ currentVersion: "", force, fetchManifest: async () => { fetched++; return {}; } }));
    assert.deepStrictEqual(a.st.warn, warn, "إصدارٌ مجهول: التحذيرُ لمن طلب وحدَه");
    assert.ok(R.COPY.unknownVersion, "نصُّ التحذير موجود");
    assert.deepStrictEqual([fetched, a.st.info.length, r.checked], [0, 0, false]);
  }
});

// ───────────────────── [UPD-08] المحدِّثُ المعطَّل لا يُخفي الإشعار ─────────────────────

test("‏updaterHandles: محدِّثٌ يقول إنّه معطَّل ⇒ الإشعار، وحالٌ غيرُ معروفة لا تغيّر الحكم", () => {
  const win = { platform: "win32", desktop: true, remote: false, updateUrl: "https://example.invalid/u", updateMode: "default" };
  const cases = [
    [{ ...win, updaterState: "disabled" }, false, "معطَّل (يعمل كمسؤول، ‎--disable-updates‎) ⇒ الإشعار"],
    [{ ...win, updaterState: "idle" }, true, "خامل ⇒ المحدِّث"],
    [{ ...win, updaterState: "downloading" }, true, "ينزّل ⇒ المحدِّث"],
    [{ ...win, updaterState: "uninitialized" }, true, "لم يقرّر ⇒ الحكمُ كما كان"],
    [{ ...win, updaterState: null }, true, "الأمرُ غيرُ موجود ⇒ الحكمُ كما كان"],
    [{ ...win, updaterState: undefined }, true, "بلا حال ⇒ الحكمُ كما كان"],
    [{ ...win, platform: "darwin", updaterState: "idle" }, false, "ماك يبقى بلا محدِّثٍ ولو قيل خامل"],
    [{ ...win, updateMode: "none", updaterState: "idle" }, false, "الإعدادُ none يغلب حالًا خاملة"],
    [{ ...win, remote: true, updaterState: "disabled" }, false, "نافذةٌ بعيدة تبقى بلا محدِّث"],
  ];
  for (const [f, want, why] of cases) assert.strictEqual(R.updaterHandles(f), want, why);
});

test("‏updaterActive يمرّر حالَ المحدِّث", () => {
  const feed = productAt({ updateUrl: "https://example.invalid/u" });
  assert.strictEqual(R.updaterActive(envVs(), feed, "win32", "disabled"), false, "معطَّلٌ لم يُمرَّر");
  assert.strictEqual(R.updaterActive(envVs(), feed, "win32", "idle"), true);
  assert.strictEqual(R.updaterActive(envVs(), feed, "win32"), true, "بلا حالٍ يبقى كما كان (مفتاحُ السياق)");
});

// أمرُ المنبع يجيب بتسلسلٍ من الأحوال؛ ‏`throws` يرمي كأمرٍ غيرِ مسجَّل.
function stateVs(seq, { throws = false } = {}) {
  const st = { ran: [], slept: [] };
  let i = 0;
  return {
    st,
    vscode: {
      commands: {
        executeCommand: async (id) => {
          st.ran.push(id);
          if (throws) throw new Error("command '_update.state' not found");
          return seq[Math.min(i++, seq.length - 1)];
        },
      },
    },
    sleep: async (ms) => { st.slept.push(ms); },
  };
}

test("‏readUpdaterState: يقرأ type، ويعيد القراءةَ ما دام uninitialized، ولا يرمي", async () => {
  const cases = [
    [[{ type: "disabled", reason: 3 }], {}, "disabled", 1, "معطَّلٌ من أوّل قراءة"],
    [[{ type: "idle" }], {}, "idle", 1, "خامل"],
    [[{ type: "uninitialized" }, { type: "uninitialized" }, { type: "disabled" }], {}, "disabled", 3, "يقرّر في الثالثة"],
    [[{ type: "uninitialized" }], {}, "uninitialized", R.UPDATER_STATE_TRIES, "لا يقرّر ⇒ يُعاد كما هو بعد المحاولات"],
    [[undefined], {}, null, 1, "جوابٌ فارغ"],
    [[{ type: 3 }], {}, null, 1, "type ليس نصًّا"],
    [[{}], { throws: true }, null, 1, "أمرٌ غيرُ مسجَّل لا يرمي"],
  ];
  for (const [seq, o, want, reads, why] of cases) {
    const v = stateVs(seq, o);
    let got;
    try {
      got = await R.readUpdaterState(v.vscode, { sleep: v.sleep });
    } catch (e) {
      assert.fail(`${why}: رمى ${e.message}`);
    }
    assert.strictEqual(got, want, why);
    assert.deepStrictEqual(v.st.ran, Array(reads).fill(R.UPDATER_STATE_CMD), why + ": عددُ القراءات");
    assert.deepStrictEqual(v.st.slept, Array(reads - 1).fill(R.UPDATER_STATE_DELAY_MS), why + ": المهلةُ بين القراءات وحدَها");
  }
  assert.strictEqual(R.UPDATER_STATE_CMD, "_update.state", "اسمُ أمر المنبع");
});

test("‏readUpdaterState: ‏tries ‏1 للطلب اليدويّ قراءةٌ واحدةٌ بلا مهلة، والمهلةُ كلُّها بين 5 و10 ثوانٍ", async () => {
  const v = stateVs([{ type: "uninitialized" }, { type: "disabled" }]);
  assert.strictEqual(await R.readUpdaterState(v.vscode, { sleep: v.sleep, tries: 1 }), "uninitialized", "الطلبُ اليدويّ انتظر");
  assert.deepStrictEqual([v.st.ran.length, v.st.slept.length], [1, 0], "الطلبُ اليدويّ: قراءةٌ واحدةٌ بلا مهلة");
  const total = (R.UPDATER_STATE_TRIES - 1) * R.UPDATER_STATE_DELAY_MS;
  assert.ok(total >= 5000, `مهلةُ القراءات ${total}ms: أقصرُ من فحص المدير في أوّل الإقلاع`);
  assert.ok(total <= 10000, `مهلةُ القراءات ${total}ms: الفحصُ ينتظر أطولَ من اللازم`);
});

test("محدِّثٌ معطَّل: الفحصُ الدوريّ يسأل الإذنَ ويُخبر كما على ماك [UPD-08]", async () => {
  const feed = productAt({ updateUrl: "https://example.invalid/u" });
  const updater = R.updaterActive(envVs(), feed, "win32", "disabled");
  let fetched = 0;
  const m = mem({ [R.CONSENT_KEY]: true });
  const a = fakeVs({ answer: 1 });
  await R.checkForUpdate(a.vscode, m, deps({ updater, fetchManifest: async () => { fetched++; return { version: "2.0.0" }; } }));
  assert.strictEqual(fetched, 1, "المحدِّثُ معطَّلٌ والإشعارُ تنحّى له");
  assert.strictEqual(a.st.info[0], R.COPY.available("2.0.0", "1.0.0"));
  assert.ok(!a.st.ran.includes(R.UPDATER_CHECK_CMD), "أحال إلى محدِّثٍ معطَّل");
});
