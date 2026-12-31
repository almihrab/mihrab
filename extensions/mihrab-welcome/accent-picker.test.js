"use strict";
const test = require("node:test");
const assert = require("node:assert");
const P = require("./accent-picker.js");
const A = require("./accent-color.js");

const ACCENT = "mihrab.appearance.accentColor";
const CUSTOM = "mihrab.appearance.customAccentColor";

// كلُّ لوحةٍ فُتحت ولم تُغلق — تُغلق بعد كلّ اختبار: الأداةُ مفردةٌ في الوحدة، فلوحةٌ يتركها اختبارٌ فشل قبل إغلاقها كانت تُسقط
// ما بعده بـ«لم تُفتح الأداة»، فيحمرّ المُصابُ «لسببٍ آخر» (مراجعةُ الاختبارات).
const LIVE_PANELS = new Set();
test.afterEach(async () => {
  for (const p of [...LIVE_PANELS]) p.dispose();
  LIVE_PANELS.clear();
  await closed();
});

/**
 * مضيفٌ مزيَّف: لوحةُ ويبٍ نرسل إليها رسائلَ كأنّها من الصفحة، وإعداداتٌ في الذاكرة تُكتب بعد مهلةٍ
 * (كالكتابة الحقيقيّة إلى settings.json) — فيظهر ما يفعله ترتيبُ الرسائل.
 */
// ‏`opts`: ‏`{ workspace, defaults }` — قيمُ مساحة العمل (تغلب العامّة في ‏get) وافتراضاتُ الإعداد كما يعطيها ‏inspect.
const FROSTED = "workbench.modernUIFrostedGlass";
const OPACITY = "workbench.modernUIFrostedGlassOpacity";
const GLOW = "mihrab.appearance.glowStrength";
function fakeHost(initial = {}, themeKind = 2, opts = {}) {
  const settings = { ...initial };
  // ‏[T1173] المنبعُ يسجّل إعدادَي الزجاج في سطح المكتب وحدَه: ‏noGlass بناءٌ بلاهما، وكتابتُهما فيه ترمي كما يرمي المحرّر (والمحوُ لا يرمي).
  const ws = opts.workspace || {}, defs = { ...(opts.noGlass ? {} : { [FROSTED]: true, [OPACITY]: 80 }), [GLOW]: 100, ...opts.defaults };
  const writes = [];
  const errors = [];
  const commands = [];
  const ctl = { fail: false, created: 0 }; // ‏fail: الكتابةُ ترمي كما يرمي ‏update مع settings.json تالف
  let panel;
  const vscode = {
    ConfigurationTarget: { Global: 1 },
    ViewColumn: { Active: -1 },
    commands: { executeCommand: async (...a) => { commands.push(a); } },
    workspace: {
      getConfiguration: (section) => ({
        get: (k, d) => (ws[section + "." + k] ?? settings[section + "." + k] ?? defs[section + "." + k] ?? d),
        inspect: (k) => ({ globalValue: settings[section + "." + k], workspaceValue: ws[section + "." + k], defaultValue: defs[section + "." + k] }),
        update: async (k, v) => {
          await new Promise((r) => setTimeout(r, 5));
          if (ctl.fail) throw new Error("Unable to write into user settings: the file has errors");
          if (v !== undefined && [FROSTED, OPACITY].includes(section + "." + k) && !(section + "." + k in defs)) {
            throw new Error(`Unable to write to User Settings because ${section}.${k} is not a registered configuration.`);
          }
          writes.push([k, v]);
          if (v === undefined) delete settings[section + "." + k]; else settings[section + "." + k] = v;
        },
      }),
    },
    Uri: { joinPath: (base, ...parts) => [base, ...parts].join("/") },
    window: {
      activeColorTheme: { kind: themeKind },
      showErrorMessage: (m) => { errors.push(m); },
      createWebviewPanel: (type, title, show, options) => {
        ctl.created++;
        const on = { msg: [], dispose: [] };
        panel = {
          type, title, options, posted: [], disposed: false,
          webview: {
            html: "",
            postMessage: async (m) => { panel.posted.push(m); return true; },
            onDidReceiveMessage: (f) => on.msg.push(f),
          },
          onDidDispose: (f) => on.dispose.push(f),
          dispose: () => { if (!panel.disposed) { panel.disposed = true; LIVE_PANELS.delete(panel); on.dispose.forEach((f) => f()); } },
          reveal: () => { panel.revealed = (panel.revealed || 0) + 1; },
          // يُرجع وعدَ طابور الامتداد: انتظارُه انتظارُ معالجة الرسالة.
          // رسالةُ الصفحة تحمل المظهرَ دائمًا (‏[AC-03/04]): ما لم يذكره الاختبارُ فالمظهرُ الافتراضيّ.
          send: (m) => Promise.all(on.msg.map((f) => f(withLook(m)))),
          listening: () => on.msg.length > 0,
        };
        LIVE_PANELS.add(panel);
        return panel;
      },
    },
  };
  // تنتظر لوحةً مفتوحةً تسمع رسائلَها، لا مهلةً ثابتة: تحت حِمل الجهاز يطول ما قبل فتحها.
  const opened = async () => {
    for (let i = 0; i < 500 && !(panel && !panel.disposed && panel.listening()); i++) await new Promise((r) => setTimeout(r, 10));
    assert.ok(panel && !panel.disposed && panel.listening(), "لم تُفتح الأداة");
  };
  return { vscode, settings, writes, errors, commands, ctl, opened, panel: () => panel };
}
const LOOK = { frosted: true, opacity: 80, glow: 100 };
// المظهرُ غيرُ مكتوبٍ في إعدادات المستخدم — ما يُعاد إليه عند الإلغاء.
const UNSET = { frosted: null, opacity: null, glow: null };
// ‏[9b] ولونُ المحرّر في الحالة نفسِها يختبره اختبارُه.
const noEditor = (p) => { const { editor, ...rest } = p || {}; return rest; };
// ‏[THM-01i] ومثالُ الكود في كلّ ردّ: اختبارُه في آخر الملفّ.
const noSample = ({ sample, ...rest }) => rest;
const withLook = (m) => (m && ["preview", "preset", "accept"].includes(m.type) && !("look" in m) ? { ...m, look: LOOK } : m);
const tick = () => new Promise((r) => setTimeout(r, 40));
// ‏[T414] إغلاقُ اللوحة يبدأ الإلغاءَ ولا يُتمّه: كتاباتُه في الطابور، والأداةُ «مفتوحةٌ» حتّى تنتهي. فيُنتظَر وعدُها لا مهلةٌ
// ثابتة — تحت الحِمل كان الاختبارُ التالي يُعطى الأداةَ القديمة فيسقط بـ«لم تُفتح الأداة». والحدُّ لأداةٍ لا تُغلق أبدًا.
// وتُنادى بعد ‏dispose(): هي تنتظر الإغلاقَ ولا تبدؤه.
const CLOSE_LIMIT_MS = 5000;
async function closed() {
  const pending = P.revealOpenPicker();
  if (!pending) return;
  const error = new Error(`لم تُغلق الأداة خلال ${CLOSE_LIMIT_MS / 1000} ثوانٍ`); // هنا لا في المؤقِّت: الأثرُ يدلّ على المنادي
  let timer;
  const late = new Promise((_, no) => { timer = setTimeout(() => no(error), CLOSE_LIMIT_MS); });
  try { await Promise.race([pending, late]); } finally { clearTimeout(timer); }
}
const fakeState = () => { const store = {}; return { store, get: (k) => store[k], update: async (k, v) => { if (v === undefined) delete store[k]; else store[k] = v; } }; };
const startFull = (html) => JSON.parse(/const START = (\{[^\n]*\});/.exec(html)[1]);
// اللونُ الذي تبدأ منه — والمظهرُ تختبره اختباراتُه ‏[AC-03/04]، ولونُ المحرّر وهدفُ البدء اختباراتُهما ‏[9b].
const startOf = (html) => { const { look, locked, glassOff, windowLink, editor, target, accBlocked, accLeft, ...s } = startFull(html); return s; };

test("[AC-02] صفحةُ الأداة: CSP صارمٌ بـnonce، ولا نصَّ برمجيٍّ بلا nonce، والتسمياتُ مهروبة", () => {
  const html = P.buildPickerHtml({ hex: "#31A796", preset: null }, [{ id: "x", label: "<b>\"x\" & 'y'</b>", dark: "#123456", light: "#654321" }]);
  const csp = /content="(default-src 'none'[^"]+)"/.exec(html);
  assert.ok(csp, "لا سياسةَ أمان");
  assert.ok(!/unsafe-inline|unsafe-eval/.test(csp[1]), csp[1]);
  const nonce = /'nonce-([^']+)'/.exec(csp[1])[1];
  for (const tag of html.match(/<(script|style)\b[^>]*>/g)) assert.ok(tag.includes(`nonce="${nonce}"`), tag);
  assert.ok(!html.includes("<b>"), "تسميةٌ غيرُ مهروبة");
  // والمحارفُ الخمسةُ كلُّها مهروبةٌ حرفًا — عيّنةُ ثراءٍ لكلّ نمطٍ في ‏esc (‏PF-02).
  assert.ok(html.includes("&lt;b&gt;&quot;x&quot; &amp; &#39;y&#39;&lt;/b&gt;"), "محرفٌ لم يُهرَب");
  assert.ok(!/<\/b>/.test(html.slice(html.indexOf("<script"))), "تسميةٌ تكسر النصَّ البرمجيّ");
  assert.match(html, /<html lang="ar" dir="rtl">/);
  // القطّارةُ مخفيّةٌ حتّى يثبت دعمُ المضيف لها — لا زرَّ لا يفعل شيئًا.
  assert.match(html, /<button id="drop" hidden>/);
  assert.match(html, /if \('EyeDropper' in window\)/);
  // ‏Enter على زرٍّ يضغطه هو: «إلغاء» بالمفاتيح لا يعتمد.
  assert.match(html, /e\.key === 'Enter' && !\(e\.target instanceof HTMLButtonElement\)/);
  // كلُّ معرّفٍ يطلبه النصُّ البرمجيّ موجودٌ في الصفحة.
  const ids = new Set([...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]));
  for (const [, id] of html.matchAll(/\$\('([^']+)'\)/g)) assert.ok(ids.has(id), `#${id} مفقود`);
});

// قيمٌ حرفيّة لا ‏resolveAccent: الحَكَمُ مستقلٌّ عن الشيفرة المختبَرة (مراجعةُ الاختبارات).
const FIT_C04080 = { dark: "#CD6699", light: "#AE4A7C" };
// ‏[9b] ولونُ المحرّر في كلّ ردّ: لا لونَ له في الإعدادات ⇐ لونُ السمة في الاثنتين.
const NO_ED = { dark: "", light: "" };

test("[AC-02] المعاينةُ حيّةٌ والإلغاءُ يعيد اللونَ السابقَ وقيمتَه المخصَّصة", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  assert.deepStrictEqual(startOf(panel.webview.html), { hex: "#5B95E5", preset: "lapis" }, "تبدأ من اللون الحاليّ");
  await panel.send({ type: "preview", hex: "#C04080" });
  assert.equal(h.settings[ACCENT], "custom");
  assert.equal(h.settings[CUSTOM], "#C04080");
  const fit = panel.posted.at(-1);
  assert.deepStrictEqual(noSample(fit), { type: "fit", hex: "#C04080", look: LOOK, fit: FIT_C04080, glow: { dark: 100, light: 100 }, edFit: NO_ED });
  await panel.send({ type: "cancel" });
  assert.equal(await done, false);
  assert.equal(h.settings[ACCENT], "lapis");
  assert.ok(!(CUSTOM in h.settings), "بقيت القيمةُ المخصَّصةُ بعد الإلغاء");
  assert.ok(panel.disposed);
});

test("[AC-02] الاعتمادُ يكتب اللونَ، وإغلاقُ اللوحة بلا اعتمادٍ إلغاء", async () => {
  const h = fakeHost();
  const done = A.pickCustom(h.vscode);
  await h.opened();
  await h.panel().send({ type: "accept", hex: "#3a7bd5" });
  assert.equal(await done, true);
  assert.equal(h.settings[CUSTOM], "#3A7BD5");
  assert.equal(h.settings[ACCENT], "custom");
  assert.ok(h.panel().disposed);

  const h2 = fakeHost({ [ACCENT]: "custom", [CUSTOM]: "#AA5500" });
  const done2 = A.pickCustom(h2.vscode);
  await h2.opened();
  assert.deepStrictEqual(startOf(h2.panel().webview.html), { hex: "#AA5500", preset: null }, "تبدأ من اللون المخصَّص كما كُتب");
  await h2.panel().send({ type: "preview", hex: "#00FF00" });
  h2.panel().dispose();
  assert.equal(await done2, false);
  assert.equal(h2.settings[CUSTOM], "#AA5500");
  assert.equal(h2.settings[ACCENT], "custom");
});

test("[AC-02] فتحُ الأداة وحده لا يكتب إعدادًا — القياسُ الأوّلُ بلا تطبيق", async () => {
  const h = fakeHost({ [ACCENT]: "amber" });
  void A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  await panel.send({ type: "preset", id: "amber", apply: false });
  await panel.send({ type: "preview", hex: "#31A796", apply: false });
  assert.deepStrictEqual(h.writes, []);
  assert.ok(panel.posted.at(-1).fit, "لا قياسَ يُعاد للمعاينة");
  assert.match(panel.webview.html, /apply = false/);
  panel.dispose();
  await closed();
  await tick(); // كتابةٌ أطلقها الإغلاقُ بلا انتظارٍ لا تُسجَّل إلّا بعد لحظة
  assert.deepStrictEqual(h.writes, [], "الإغلاقُ بلا تغييرٍ لا يكتب شيئًا");
});

test("[AC-02] اللونُ الجاهزُ يختار اللونَ نفسَه بقيمتيه المقيستين — لا كودَه لونًا مخصَّصًا", async () => {
  const h = fakeHost({ [ACCENT]: "teal" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  await panel.send({ type: "preset", id: "lapis" });
  assert.equal(h.settings[ACCENT], "lapis");
  assert.ok(!(CUSTOM in h.settings), "اللونُ الجاهزُ لا يكتب لونًا مخصَّصًا");
  assert.deepStrictEqual(noSample(panel.posted.at(-1)), { type: "fit", id: "lapis", look: LOOK, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 100, light: 100 }, edFit: NO_ED });
  // كودُ اللازورديّ الداكن لونًا مخصَّصًا يُقرَّب في الفاتحة إلى غير قيمتها المقيسة — وهذا ما يتجنّبه المعرّف.
  assert.notStrictEqual(A.resolveAccent("custom", "#5B95E5").light, "#3770B8");
  await panel.send({ type: "accept", id: "lapis" });
  assert.equal(await done, true);
  assert.equal(h.settings[ACCENT], "lapis");
});

test("[AC-02] في السمة الفاتحة تبدأ الأداةُ بقيمة الفاتحة", async () => {
  const h = fakeHost({ [ACCENT]: "amethyst" }, 1);
  void A.pickCustom(h.vscode);
  await h.opened();
  assert.deepStrictEqual(startOf(h.panel().webview.html), { hex: "#795EBD", preset: "amethyst" });
  const presets = JSON.parse(/const PRESETS = (\[[^\n]*\]);/.exec(h.panel().webview.html)[1]);
  assert.deepStrictEqual(presets, A.ACCENTS.map((a) => ({ id: a.id, label: a.label, dark: a.dark, light: a.light })));
  h.panel().dispose();
  await closed(); // الإلغاءُ يُكمل قبل الاختبار التالي: الأداةُ واحدةٌ مفتوحة
});

test("[AC-02] رسائلُ الصفحة لا تُصدَّق: كودٌ تالفٌ أو لونٌ مجهولٌ لا يُكتب ولا يُعتمَد", async () => {
  const h = fakeHost();
  void A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  await panel.send({ type: "preview", hex: "red; x" });
  assert.deepStrictEqual(noSample(panel.posted.at(-1)), { type: "fit", hex: "red; x", look: LOOK, fit: null, glow: null, edFit: NO_ED });
  await panel.send({ type: "preset", id: "__proto__" });
  await panel.send({ type: "preset", id: 7 });
  await panel.send({ type: "accept", hex: 42 });
  await panel.send({ type: "accept", hex: "#123456", id: "lapis" });
  await panel.send({ type: "accept", id: "constructor" });
  await panel.send({ type: "accept", hex: "#12345" });
  await panel.send(null);
  await panel.send("cancel");
  assert.deepStrictEqual(h.writes, []);
  assert.ok(!panel.disposed);
  // والأداةُ ما زالت تعمل بعدها: اعتمادٌ مرفوضٌ لا يُغلقها نصفَ إغلاقٍ فتُهمَل رسائلُها.
  await panel.send({ type: "preview", hex: "#C04080" });
  assert.equal(h.settings[ACCENT], "custom", "الأداةُ لا تستجيب بعد رسائلَ تالفة");
  panel.dispose();
  await closed();
});

test("[AC-02] الرسائلُ في طابور: معاينةٌ وإلغاءٌ متلاحقان لا يتركان لونَ المعاينة", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  // لا انتظارَ بينهما: الإلغاءُ يصل والمعاينةُ ما زالت تكتب (كتابتان بمهلة).
  const a = panel.send({ type: "preview", hex: "#C04080" });
  const b = panel.send({ type: "cancel" });
  await Promise.all([a, b]);
  assert.equal(await done, false);
  await tick();
  assert.equal(h.settings[ACCENT], "emerald");
  assert.ok(!(CUSTOM in h.settings));
  // وبعد الإغلاق لا تُكتب معاينةٌ متأخّرة.
  const n = h.writes.length;
  await panel.send({ type: "preview", hex: "#00AA00" });
  await tick();
  assert.equal(h.writes.length, n);
});

test("[AC-02] الأمرُ مُعلَنٌ في package.json ومسجَّل", () => {
  const pkg = require("./package.json");
  assert.ok(pkg.contributes.commands.some((c) => c.command === A.PICK_CMD && c.title.startsWith("محراب: ")));
  const registered = [];
  const vs = {
    commands: { registerCommand: (id) => { registered.push(id); return { dispose() {} }; } },
    workspace: { getConfiguration: () => ({ get: (k, d) => d, inspect: () => undefined, update: async () => {} }), onDidChangeConfiguration: () => ({ dispose() {} }) },
    ConfigurationTarget: { Global: 1 },
  };
  A.activateAccent(vs, { globalState: { get: () => ({}), update: async () => {} } });
  assert.ok(registered.includes(A.PICK_CMD), registered.join(","));
});

test("[AC-02] أداةٌ واحدة: طلبُها وهي مفتوحةٌ يُبرزها ويُرجع وعدَها، والقائمةُ كذلك", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  const state = fakeState();
  const a = A.pickCustom(h.vscode, undefined, { state });
  await h.opened();
  await h.panel().send({ type: "preview", hex: "#C04080" });
  const b = A.pickCustom(h.vscode, undefined, { state });
  await tick();
  assert.strictEqual(h.ctl.created, 1, "فُتحت أداةٌ ثانية");
  assert.strictEqual(h.panel().revealed, 1);
  assert.strictEqual(h.settings[ACCENT], "custom", "الثانيةُ لا تعيد «السابق» فوق معاينة الأولى");
  assert.deepStrictEqual(noEditor(state.store[A.PICKER_PENDING_KEY]), { id: "emerald", hex: "", look: UNSET }, "الثانيةُ حفظت معاينةَ الأولى «سابقًا»");
  await h.panel().send({ type: "cancel" });
  assert.strictEqual(await a, false);
  assert.strictEqual(await b, false);
  assert.strictEqual(h.settings[ACCENT], "emerald");
  // وبعد إغلاقها تُفتح من جديد.
  void A.pickCustom(h.vscode);
  await h.opened();
  assert.strictEqual(h.ctl.created, 2);
  h.panel().dispose();
  await closed();
});

test("[AC-02] الكتابةُ الفاشلة تُقال ولا تُجمّد الأداة: الاعتمادُ يُعاد، والإلغاءُ يعمل", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  h.ctl.fail = true;
  await h.panel().send({ type: "accept", hex: "#3A7BD5" });
  assert.strictEqual(h.errors.length, 1, h.errors.join(" | "));
  assert.match(h.errors[0], /تعذّرت كتابةُ لون التطبيق/);
  assert.ok(!h.panel().disposed, "اعتمادٌ فشل أغلق الأداة");
  h.ctl.fail = false;
  await h.panel().send({ type: "accept", hex: "#3A7BD5" });
  assert.strictEqual(await done, true);
  assert.strictEqual(h.settings[CUSTOM], "#3A7BD5");
  // وإلغاءٌ يفشل يُغلقها ويُحلّ وعدُها.
  const h2 = fakeHost({ [ACCENT]: "emerald" });
  const done2 = A.pickCustom(h2.vscode);
  await h2.opened();
  await h2.panel().send({ type: "preset", id: "lapis" });
  h2.ctl.fail = true;
  await h2.panel().send({ type: "cancel" });
  assert.strictEqual(await done2, false);
  assert.ok(h2.panel().disposed);
  assert.strictEqual(h2.errors.length, 1);
  // ومعاينةٌ تفشل تُقال مرّةً واحدة — لا رسالةَ لكلّ خطوة سحب — والأداةُ باقية.
  const h3 = fakeHost({ [ACCENT]: "emerald" });
  void A.pickCustom(h3.vscode);
  await h3.opened();
  h3.ctl.fail = true;
  await h3.panel().send({ type: "preview", hex: "#C04080" });
  await h3.panel().send({ type: "preview", hex: "#3A7BD5" });
  assert.strictEqual(h3.errors.length, 1, h3.errors.join(" | "));
  assert.ok(!h3.panel().disposed);
  h3.ctl.fail = false;
  h3.panel().dispose();
  await closed();
});

test("[AC-02] المعاينةُ المتقادمة تُهمَل: سحبٌ سريعٌ يُقاس ويُكتب آخرُه وحدَه", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  void A.pickCustom(h.vscode);
  await h.opened();
  const p = h.panel();
  await Promise.all([p.send({ type: "preview", hex: "#C04080" }), p.send({ type: "preview", hex: "#C04081" }),
    p.send({ type: "preset", id: "lapis" }), p.send({ type: "preview", hex: "#3A7BD5" })]);
  assert.deepStrictEqual(p.posted.filter((m) => m.type === "fit").map((m) => m.hex || m.id), ["#3A7BD5"]);
  assert.deepStrictEqual(h.writes.map(([k]) => k), ["customAccentColor", "accentColor"]);
  assert.strictEqual(h.settings[CUSTOM], "#3A7BD5");
  p.dispose();
  await closed();
});

test("[AC-02] إغلاقُ التبويب أثناء كتابة معاينةٍ يُعيد ما كان — الإغلاقُ في الطابور بعدها", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  const sent = h.panel().send({ type: "preview", hex: "#C04080" });
  await new Promise((r) => setTimeout(r, 1));
  h.panel().dispose();
  await sent;
  assert.strictEqual(await done, false);
  // الإعادةُ كتاباتٌ في الطابور بعد الإغلاق: تُنتظَر هي لا مهلةٌ ثابتة.
  for (let i = 0; i < 500 && (h.settings[ACCENT] !== "emerald" || CUSTOM in h.settings); i++) await new Promise((r) => setTimeout(r, 10));
  assert.strictEqual(h.settings[ACCENT], "emerald");
  assert.ok(!(CUSTOM in h.settings));
});

test("[AC-02] الإلغاءُ يعيد المعرّفَ أوّلًا ثمّ القيمةَ المخصَّصة — لا وميضَ فيروزيٌّ بينهما", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  await h.panel().send({ type: "preview", hex: "#C04080" });
  h.writes.length = 0;
  await h.panel().send({ type: "cancel" });
  await done;
  assert.deepStrictEqual(h.writes, [["accentColor", "lapis"], ["customAccentColor", undefined]]);
});

test("[AC-02] ما قبل الأداة يُحفَظ ما دامت مفتوحة ويُمحى بعد الاعتماد أو الإلغاء", async () => {
  for (const end of ["accept", "cancel"]) {
    const h = fakeHost({ [ACCENT]: "custom", [CUSTOM]: "#AA5500" });
    const state = fakeState();
    const done = A.pickCustom(h.vscode, undefined, { state });
    await h.opened();
    assert.deepStrictEqual(noEditor(state.store[A.PICKER_PENDING_KEY]), { id: "custom", hex: "#AA5500", look: UNSET });
    await h.panel().send({ type: "preview", hex: "#3A7BD5" });
    await h.panel().send(end === "accept" ? { type: "accept", hex: "#3A7BD5" } : { type: "cancel" });
    await done;
    assert.ok(!(A.PICKER_PENDING_KEY in state.store), `${end}: بقيت حالةُ ما قبل الأداة`);
  }
});

test("[AC-02] البداية: الفاتحةُ عاليةُ التباين فاتحة، والكودُ المخصَّص موحَّدًا، والتالفُ يبدأ من الفيروزيّ", async () => {
  const cases = [
    [{ [ACCENT]: "emerald" }, 4, { hex: "#1E7A46", preset: "emerald" }],
    [{ [ACCENT]: "emerald" }, 3, { hex: "#48A669", preset: "emerald" }],
    [{ [ACCENT]: "custom", [CUSTOM]: "#aa5500" }, 2, { hex: "#AA5500", preset: null }],
    [{ [ACCENT]: "custom", [CUSTOM]: "zz" }, 2, { hex: "#31A796", preset: "teal" }],
  ];
  for (const [init, kind, want] of cases) {
    const h = fakeHost(init, kind);
    void A.pickCustom(h.vscode);
    await h.opened();
    assert.deepStrictEqual(startOf(h.panel().webview.html), want, JSON.stringify(init) + " kind=" + kind);
    h.panel().dispose();
    await closed();
  }
});

test("[AC-02] اللوحة: تحفظ حالَها حين تُخفى، وبلا موارد محلّيّة، وأيقونتُها للسمتين", async () => {
  const h = fakeHost();
  void A.pickCustom(h.vscode, undefined, { extensionUri: "EXT" });
  await h.opened();
  assert.deepStrictEqual(h.panel().options, { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [] });
  assert.deepStrictEqual(h.panel().iconPath, { light: "EXT/media/accent-picker-light.svg", dark: "EXT/media/accent-picker-dark.svg" });
  const fs = require("fs"), path = require("path");
  for (const f of ["accent-picker-light.svg", "accent-picker-dark.svg"]) assert.ok(fs.existsSync(path.join(__dirname, "media", f)), f);
  h.panel().dispose();
  await closed();
});

test("[AC-02] ذاكرةُ التقريب محدودة: سحبٌ طويلٌ لا ينمّيها بلا حدّ", () => {
  for (let i = 0; i < A.FIT_MEMO_MAX + 10; i++) A.fitAccent("#31A7" + (0x10 + i).toString(16).toUpperCase().padStart(2, "0"), A.THEMES.dark);
  assert.ok(A.fitMemoSize() <= A.FIT_MEMO_MAX, String(A.fitMemoSize()));
  assert.strictEqual(A.FIT_MEMO_MAX, 64);
});

test("[AC-02] ‏openPicker نفسُه لا يفتح ثانيةً: طلبٌ والأداةُ مفتوحةٌ يُبرزها ويُرجع وعدَها", async () => {
  const h = fakeHost();
  const opts = { start: { hex: "#31A796", preset: null }, presets: [], fit: () => ({ dark: "#000000", light: "#000000" }),
    fitPreset: () => null, onPreview: async () => {}, onAccept: async () => {}, onCancel: async () => {} };
  const a = P.openPicker(h.vscode, opts);
  const b = P.openPicker(h.vscode, opts);
  assert.strictEqual(h.ctl.created, 1);
  assert.strictEqual(a, b);
  assert.strictEqual(h.panel().revealed, 1);
  // ‏[9b] وطلبٌ بهدفٍ ينقلها إليه: أمرُ المحرّر يصل والأداةُ المطلوبةُ قبله لم تُفتح بعد (مراجعةُ الشيفرة).
  P.openPicker(h.vscode, { ...opts, target: "editor" });
  assert.deepStrictEqual(h.panel().posted.at(-1), { type: "target", target: "editor" }, "أمرُ المحرّر لم ينقلها إليه");
  h.panel().dispose();
  assert.strictEqual(await a, false);
});

// ── ‏[AC-03/04] المظهرُ في الأداة ──
// ‏glowOf لـ‏lapis بكثافة ‏50: الداكنةُ ‎74‎ والفاتحةُ ‎64‎ — مقيسةٌ مرّةً وتُثبَّت هنا حرفيًّا (الحَكَمُ مستقلٌّ عن الشيفرة).
const LAPIS_FIT = { dark: "#5B95E5", light: "#3770B8" };

test("[AC-03/04] الأداةُ تبدأ بالمظهر المكتوب، ومداه من النموذج نفسِه", async () => {
  assert.deepStrictEqual(P.LOOK_MODEL, A.LOOK_MODEL, "مدى الصفحة الافتراضيّ غيرُ مدى النموذج");
  assert.deepStrictEqual(A.LOOK_MODEL, { min: 50, max: 100, offset: 135 });
  const h = fakeHost({ [ACCENT]: "lapis", [FROSTED]: true, [OPACITY]: 60, [GLOW]: 40 });
  void A.pickCustom(h.vscode);
  await h.opened();
  const html = h.panel().webview.html;
  assert.deepStrictEqual(startFull(html).look, { frosted: true, opacity: 60, glow: 40 });
  // الشفافيّةُ المعروضة ‏35–85 (‏135 − الكثافة).
  assert.match(html, /<input id="clarity" type="range" min="35" max="85" step="1"/);
  assert.match(html, /const MODEL = \{"min":50,"max":100,"offset":135\};/);
  h.panel().dispose();
  await closed();
});

test("[AC-03/04] المظهرُ يُعايَن مع اللون ويُلغى معه: يعود المكتوبُ كما كان، وغيرُ المكتوب يُمحى", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 90 });
  const state = fakeState();
  const done = A.pickCustom(h.vscode, undefined, { state });
  await h.opened();
  const panel = h.panel();
  assert.deepStrictEqual(noEditor(state.store[A.PICKER_PENDING_KEY]), { id: "lapis", hex: "", look: { frosted: null, opacity: 90, glow: null } });
  await panel.send({ type: "preset", id: "lapis", look: { frosted: true, opacity: 50, glow: 70 } });
  // ما تغيّر وحدَه يُكتب، والمظهرُ قبل اللون (واللونُ الجاهزُ يُكتب معرّفُه كما كان).
  assert.deepStrictEqual(h.writes, [["modernUIFrostedGlassOpacity", 50], ["glowStrength", 70], ["accentColor", "lapis"]], "ما لم يتغيّر كُتب");
  // التوهّجُ المرسومُ في كلّ سمةٍ يعود مع القياس: ‏70 في الداكنة (دون حدّها ‏74)، و‏64 في الفاتحة.
  assert.deepStrictEqual(noSample(panel.posted.at(-1)), { type: "fit", id: "lapis", look: { frosted: true, opacity: 50, glow: 70 },
    fit: LAPIS_FIT, glow: { dark: 70, light: 64 }, edFit: NO_ED });
  await panel.send({ type: "preset", id: "lapis", look: { frosted: false, opacity: 50, glow: 70 } });
  assert.strictEqual(h.settings[FROSTED], false);
  // المعاينةُ الثانيةُ تكتب الزجاجَ وحدَه: الكثافةُ والقوّةُ مكتوبتان بقيمتهما.
  assert.deepStrictEqual(h.writes.slice(3), [["modernUIFrostedGlass", false], ["accentColor", "lapis"]], "ما لم يتغيّر كُتب ثانية");
  assert.strictEqual(panel.posted.at(-1).glow, null, "بلا زجاجٍ لا توهّج");
  await panel.send({ type: "cancel" });
  assert.strictEqual(await done, false);
  assert.strictEqual(h.settings[OPACITY], 90, "الكثافةُ المكتوبةُ لم تُعَد");
  assert.ok(!(GLOW in h.settings) && !(FROSTED in h.settings), "ما لم يكن مكتوبًا بقي بعد الإلغاء");
  assert.ok(!(A.PICKER_PENDING_KEY in state.store));
});

test("[T1173] بناءٌ بلا زجاج: اللونُ يُعايَن ويُعتمَد ويُلغى، وإعداداه لا يُكتبان ولو أرسلتهما الصفحة", async () => {
  // قيمةٌ زامنها المستخدمُ من المكتب: في ملفّه، والبناءُ لا يعرفها — تبقى كما هي.
  for (const synced of [{}, { [OPACITY]: 60, [FROSTED]: false }]) {
    const h = fakeHost({ [ACCENT]: "lapis", ...synced }, 2, { noGlass: true });
    const state = fakeState();
    let done = A.pickCustom(h.vscode, undefined, { state });
    await h.opened();
    assert.strictEqual(startFull(h.panel().webview.html).noGlass, true, "الأداةُ لا تعرف أنّ البناءَ بلا زجاج");
    await h.panel().send({ type: "preview", hex: "#7A1F5C", look: { frosted: true, opacity: 100, glow: 20 } });
    assert.deepStrictEqual(h.errors, [], "كُتب إعدادُ زجاجٍ لا يعرفه البناء");
    assert.strictEqual(h.panel().posted.at(-1).glow, null, "بلا زجاجٍ لا توهّج");
    await h.panel().send({ type: "cancel" });
    assert.strictEqual(await done, false);
    assert.strictEqual(h.settings[ACCENT], "lapis", "الإلغاءُ لم يُعِد اللون");
    assert.ok(!(GLOW in h.settings) && !(A.PICKER_PENDING_KEY in state.store), "الإلغاءُ لم يكتمل");
    done = A.pickCustom(h.vscode, undefined, { state });
    await h.opened();
    await h.panel().send({ type: "accept", hex: "#7A1F5C", look: { frosted: false, opacity: 50, glow: 100 } });
    assert.strictEqual(await done, true, "لم يُعتمَد");
    assert.deepStrictEqual([h.settings[ACCENT], h.settings[CUSTOM]], ["custom", "#7A1F5C"]);
    assert.ok(!(A.PICKER_PENDING_KEY in state.store), "بقيت حالةُ «ما قبل الأداة»: يعود اللونُ القديم بعد إعادة التحميل");
    for (const k of [FROSTED, OPACITY]) assert.strictEqual(h.settings[k], synced[k], `${k}: تغيّرت قيمةُ المستخدم`);
    assert.deepStrictEqual(h.errors, []);
    await closed();
  }
});

test("[T1173] بناءٌ بلا زجاج: قيمةٌ زامنها المستخدمُ وتغيّرت والأداةُ مفتوحة لا تُفشل الإلغاء", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 60 }, 2, { noGlass: true });
  const state = fakeState();
  const done = A.pickCustom(h.vscode, undefined, { state });
  await h.opened();
  await h.panel().send({ type: "preview", hex: "#7A1F5C", look: { frosted: true, opacity: 60, glow: 100 } });
  delete h.settings[OPACITY];
  await h.panel().send({ type: "cancel" });
  assert.strictEqual(await done, false);
  assert.deepStrictEqual([h.settings[ACCENT], A.PICKER_PENDING_KEY in state.store, h.errors], ["lapis", false, []]);
  await closed();
});

test("[T1173] إعدادٌ واحدٌ من إعدادَي الزجاج غيرُ مسجَّل: لا قسمَ «المظهر»، والمسجَّلُ منهما يُكتب", async () => {
  for (const [known, value] of [[FROSTED, true], [OPACITY, 80]]) {
    const h = fakeHost({ [ACCENT]: "lapis" }, 2, { noGlass: true, defaults: { [known]: value } });
    const done = A.pickCustom(h.vscode);
    await h.opened();
    assert.strictEqual(startFull(h.panel().webview.html).noGlass, true, `${known}: ظهر قسمُ «المظهر»`);
    await h.panel().send({ type: "accept", id: "lapis", look: { frosted: false, opacity: 50, glow: 100 } });
    assert.strictEqual(await done, true, known);
    assert.deepStrictEqual(h.errors, [], known);
    assert.deepStrictEqual([h.settings[FROSTED], h.settings[OPACITY]], known === FROSTED ? [false, undefined] : [undefined, 50],
      `${known}: المسجَّلُ منهما لم يُكتب`);
    await closed();
  }
  // وافتراضُ المنبع ‏false تسجيلٌ أيضًا: القسمُ يبقى في المكتب.
  for (const defaults of [{}, { [FROSTED]: false }]) {
    const h = fakeHost({ [ACCENT]: "lapis" }, 2, { defaults });
    void A.pickCustom(h.vscode);
    await h.opened();
    assert.ok(!("noGlass" in startFull(h.panel().webview.html)), "بناءٌ بزجاجٍ أُخفي فيه قسمُ «المظهر»");
    h.panel().dispose();
    await closed();
  }
});

test("[AC-03/04] الاعتمادُ يكتب اللونَ والمظهرَ معًا، والقيمةُ الافتراضيّةُ تُمحى لا تُكتب", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 60, [GLOW]: 30 });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  // اعتمادٌ بلا معاينةٍ قبله (دُمجت): يكتب ما يحمله هو.
  await h.panel().send({ type: "accept", hex: "#C04080", look: { frosted: true, opacity: 80, glow: 55 } });
  assert.strictEqual(await done, true);
  assert.strictEqual(h.settings[CUSTOM], "#C04080");
  assert.strictEqual(h.settings[GLOW], 55);
  assert.ok(!(OPACITY in h.settings), "‏80 هي الافتراض: تُمحى ولا تُكتب");
});

test("[AC-03/04] مظهرٌ تالفٌ أو غائبٌ يُسقط الرسالة: لا يُقاس ولا يُكتب ولا يُعتمَد ولا يُقصَر على المدى", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  const panel = h.panel();
  const bad = [{ frosted: true, opacity: 40, glow: 50 }, { frosted: true, opacity: 101, glow: 50 }, { frosted: true, opacity: 80, glow: 50.5 },
    { frosted: true, opacity: 80, glow: -1 }, { frosted: "yes", opacity: 80, glow: 50 }, { frosted: true, opacity: "80", glow: 50 }, null,
    { frosted: true, opacity: NaN, glow: 50 }, { frosted: true, opacity: 80, glow: 101 }];
  for (const look of bad) {
    await panel.send({ type: "preview", hex: "#C04080", look });
    await panel.send({ type: "accept", hex: "#C04080", look });
  }
  assert.deepStrictEqual(h.writes, [], "مظهرٌ تالفٌ كُتب");
  assert.deepStrictEqual(panel.posted, [], "مظهرٌ تالفٌ قِيس");
  await panel.send({ type: "cancel" });
  assert.strictEqual(await done, false);
});

test("[AC-03/04] حدودُ المدى صالحة: الكثافةُ ‏50 و‏100 والتوهّجُ ‏0 و‏100", () => {
  for (const look of [{ frosted: true, opacity: 50, glow: 0 }, { frosted: false, opacity: 100, glow: 100 }, { frosted: true, opacity: 72.5, glow: 55 }]) {
    assert.deepStrictEqual(A.checkLook(look), look, `${JSON.stringify(look)}: الحدُّ رُفض`);
  }
});

test("[AC-03/04] الاعتمادُ لا يمسّ ما لم يغيّره المستخدم: ‏72.5 لا تصير 72، وما خرج عن المدى يبقى كما كُتب", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 72.5, [GLOW]: 55.5, [FROSTED]: "abc" });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  // تبدأ الصفحةُ بما تعرضه (المقرَّب): الشفافيّةُ ‏63 ⇐ ‏72، والقوّةُ ‏56.
  assert.deepStrictEqual(startFull(h.panel().webview.html).look, { frosted: true, opacity: 72, glow: 56 });
  await h.panel().send({ type: "preview", hex: "#C04080", look: { frosted: true, opacity: 72, glow: 56 } });
  await h.panel().send({ type: "accept", hex: "#C04080", look: { frosted: true, opacity: 72, glow: 56 } });
  assert.strictEqual(await done, true);
  assert.deepStrictEqual(h.writes.filter(([k]) => k !== "customAccentColor" && k !== "accentColor"), [], "ما لم يتغيّر كُتب");
  assert.strictEqual(h.settings[OPACITY], 72.5);
  assert.strictEqual(h.settings[FROSTED], "abc");
});

test("[AC-03/04] حقلٌ غُيِّر ثمّ أُعيد إلى ما بدأ به: يعود المكتوبُ قبل الأداة لا قيمتُه المقرَّبة", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 72.5 });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  await h.panel().send({ type: "preset", id: "lapis", look: { frosted: true, opacity: 50, glow: 100 } });
  assert.strictEqual(h.settings[OPACITY], 50);
  await h.panel().send({ type: "accept", id: "lapis", look: { frosted: true, opacity: 72, glow: 100 } });
  assert.strictEqual(await done, true);
  assert.strictEqual(h.settings[OPACITY], 72.5);
});

test("[AC-03/04] الافتراضُ من inspect: قيمةٌ تساوي افتراضَ الإعداد الحقيقيّ تُمحى", async () => {
  // افتراضُ المنتج قد يخالف ‏80 (‏configurationDefaults): ‏90 هو الافتراضُ فتُمحى، و‏80 تُكتب.
  const h = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 60 }, 2, { defaults: { [OPACITY]: 90 } });
  const done = A.pickCustom(h.vscode);
  await h.opened();
  await h.panel().send({ type: "accept", id: "lapis", look: { frosted: true, opacity: 90, glow: 100 } });
  assert.strictEqual(await done, true);
  assert.ok(!(OPACITY in h.settings), "الافتراضُ من inspect لم يُقرأ");
  const k = fakeHost({ [ACCENT]: "lapis", [OPACITY]: 60 }, 2, { defaults: { [OPACITY]: 90 } });
  const done2 = A.pickCustom(k.vscode);
  await k.opened();
  await k.panel().send({ type: "accept", id: "lapis", look: { frosted: true, opacity: 80, glow: 100 } });
  assert.strictEqual(await done2, true);
  assert.strictEqual(k.settings[OPACITY], 80);
});

test("[AC-03/04] ما يضبطه إعدادُ مساحة العمل يُقفَل في الأداة، والتوهّجُ يُقاس بقيمته الفعليّة", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" }, 2, { workspace: { [OPACITY]: 50 } });
  void A.pickCustom(h.vscode);
  await h.opened();
  const st = startFull(h.panel().webview.html);
  assert.deepStrictEqual(st.locked, ["opacity"]);
  assert.strictEqual(st.look.opacity, 50, "تعرض القيمةَ الفعليّة");
  // الصفحةُ لو أرسلت ‏80 للمقفَل: يُقاس بـ‏50 الفعليّة (‏74/64 لـ‏lapis) لا بما أرسلت.
  await h.panel().send({ type: "preset", id: "lapis", look: { frosted: true, opacity: 80, glow: 100 } });
  assert.deepStrictEqual(h.panel().posted.at(-1).glow, { dark: 74, light: 64 });
  h.panel().dispose();
  await closed();
});

test("[AC-03/04] الزجاجُ لا يُرسَم إلّا مع سِمتَي محراب والواجهةِ الحديثة، ورابطُ النافذة على ويندوز وماك يفتح إعدادَها", async () => {
  const on = fakeHost({ [ACCENT]: "lapis", "workbench.colorTheme": "محراب الفاتحة" });
  void A.pickCustom(on.vscode);
  await on.opened();
  const st = startFull(on.panel().webview.html);
  assert.ok(!("glassOff" in st), "سمةُ محراب والواجهةُ الحديثة: يُقال إنّ الزجاج لا يُرسَم");
  await on.panel().send({ type: "windowSetting" });
  assert.deepStrictEqual(on.commands, [["workbench.action.openSettings", "mihrab.appearance.windowBackdrop"]]);
  assert.strictEqual(on.panel().disposed, false, "الرابطُ أغلق الأداة");
  on.panel().dispose();
  await closed();
  for (const extra of [{ "workbench.colorTheme": "Default Dark Modern" }, { "workbench.colorTheme": "محراب الداكنة", "workbench.experimental.modernUI": false }]) {
    const off = fakeHost({ [ACCENT]: "lapis", ...extra });
    void A.pickCustom(off.vscode);
    await off.opened();
    assert.strictEqual(startFull(off.panel().webview.html).glassOff, true, JSON.stringify(extra));
    off.panel().dispose();
    await closed();
  }
});

test("[MAC-02] رابطُ شفافيّة النافذة على ويندوز وماك، لا على لينكس", async () => {
  const real = Object.getOwnPropertyDescriptor(process, "platform");
  for (const [platform, shown] of [["win32", true], ["darwin", true], ["linux", false]]) {
    const h = fakeHost({ [ACCENT]: "lapis" });
    try {
      Object.defineProperty(process, "platform", { ...real, value: platform });
      void A.pickCustom(h.vscode);
      await h.opened();
      assert.strictEqual(startFull(h.panel().webview.html).windowLink === true, shown, platform);
    } finally {
      Object.defineProperty(process, "platform", real);
      h.panel()?.dispose();
      await closed();
    }
  }
});

// ── [9b] لونُ المحرّر في الأداة ──
const ED = "mihrab.appearance.editorColor", ED_D = "mihrab.appearance.editorColorDark", ED_L = "mihrab.appearance.editorColorLight";
const edWrites = (h) => h.writes.filter(([k]) => k.startsWith("editorColor"));

test("[9b] لونُ المحرّر يُعايَن: الداكنةُ فالفاتحةُ صريحتين ثمّ يُمحى القديم، والإلغاءُ يعيد القديمَ أوّلًا", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED]: "#101A2C" });
  const done = A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  const panel = h.panel();
  // السمةُ التي لم يمسّها تحمل ما كان يُرسَم فيها: القديم.
  await panel.send({ type: "preset", id: "lapis", editor: { dark: "#202838", light: "#101a2c" } });
  assert.deepStrictEqual(edWrites(h), [["editorColorDark", "#202838"], ["editorColorLight", "#101A2C"], ["editorColor", undefined]], "ترتيبُ الكتابة");
  const fit = panel.posted.at(-1);
  assert.deepStrictEqual(fit.editor, { dark: "#202838", light: "#101A2C" }, "الردُّ لا يحمل لونَ المحرّر الذي قاسه موحَّدًا");
  assert.deepStrictEqual(fit.edFit, { dark: A.fitEditor("#202838", A.THEMES.dark), light: A.fitEditor("#101A2C", A.THEMES.light) });
  h.writes.length = 0;
  await panel.send({ type: "cancel" });
  assert.strictEqual(await done, false);
  assert.deepStrictEqual(edWrites(h), [["editorColor", "#101A2C"], ["editorColorDark", undefined], ["editorColorLight", undefined]], "ترتيبُ الإعادة");
  assert.ok(!(ED_D in h.settings) && !(ED_L in h.settings) && h.settings[ED] === "#101A2C");
});

test("[9b] بلا تغييرٍ في المحرّر لا تُمسّ مفاتيحُه: اللونُ القديمُ يبقى بعد اعتماد لون التطبيق", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED]: "#101A2C" });
  const done = A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  await h.panel().send({ type: "preview", hex: "#C04080" });
  await h.panel().send({ type: "accept", hex: "#C04080" });
  assert.strictEqual(await done, true);
  assert.deepStrictEqual(edWrites(h), [], "كُتب لونُ المحرّر ولم يُغيَّر");
  assert.strictEqual(h.settings[ED], "#101A2C");
});

test("[9b] الاعتمادُ يكتب لونَ المحرّر، و«لونُ السمة» (‏\"\") يمحو مفتاحَ سمته", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED_D]: "#202838", [ED_L]: "#F4F0E0" });
  const state = fakeState();
  const done = A.pickCustom(h.vscode, undefined, { state });
  await h.opened();
  await h.panel().send({ type: "accept", id: "lapis", editor: { dark: "", light: "#F4F0E0" } });
  assert.strictEqual(await done, true);
  assert.ok(!(ED_D in h.settings), "«لونُ السمة» لم يمحُ مفتاحَ الداكنة");
  assert.strictEqual(h.settings[ED_L], "#F4F0E0");
  assert.deepStrictEqual(edWrites(h), [["editorColorDark", undefined]], "كُتب ما لم يتغيّر");
  assert.strictEqual(state.store[A.PICKER_PENDING_KEY], undefined);
});

test("[9b] لونُ محرّرٍ تالفٌ من الصفحة يُسقط الرسالة: لا يُقاس ولا يُكتب ولا يُعتمَد", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" });
  const done = A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  const panel = h.panel();
  for (const editor of [{ dark: "red", light: "" }, { dark: "#202838" }, "#202838", null, [], { dark: "#20283", light: "" }]) {
    await panel.send({ type: "preset", id: "lapis", editor });
    await panel.send({ type: "accept", id: "lapis", editor });
  }
  assert.deepStrictEqual(panel.posted, [], "لونُ محرّرٍ تالفٌ قِيس");
  assert.deepStrictEqual(h.writes, [], "لونُ محرّرٍ تالفٌ كُتب");
  assert.ok(!panel.disposed, "اعتُمد لونُ محرّرٍ تالف");
  await panel.send({ type: "cancel" });
  assert.strictEqual(await done, false);
});

test("[THM-01b] البداية: ما كتبه المستخدمُ من توابع المحرّر قبل فتح الأداة يُقال من أوّلها", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED_D]: "#202838", "workbench.colorTheme": "محراب الداكنة",
    "workbench.colorCustomizations": { "[محراب الداكنة]": { "editor.selectionBackground": "#FF000040" } } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() }, "editor");
  await h.opened();
  assert.deepStrictEqual(startFull(h.panel().webview.html).editor.left.dark, { sel: ["editor.selectionBackground"], find: [], bands: [], borders: [], keys: [] },
    "ما كتبه المستخدمُ لم يُقَل حتّى يتغيّر الملفّ");
  assert.deepStrictEqual(startFull(h.panel().webview.html).editor.left.light, { sel: [], find: [], bands: [], borders: [], keys: [] },
    "قيل عن الفاتحة ما كتبه في الداكنة");
  h.panel().dispose(); await closed();
});

test("[9b] البداية: لونُ كلّ سمةٍ موحَّدًا ومن أين جاء، وما يمنعه، والسمةُ التي لا يظهر فيها", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED]: " 101a2c ", [ED_D]: "#202838", "workbench.colorTheme": "محراب الداكنة",
    "workbench.colorCustomizations": { "[محراب الفاتحة]": { "editor.foreground": "#000000" } } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  const e = startFull(h.panel().webview.html).editor;
  assert.deepStrictEqual([e.dark, e.light], ["#202838", "#101A2C"], "القديمُ احتياطُ الفاتحة، موحَّدًا");
  assert.deepStrictEqual(e.from, { dark: "own", light: "legacy" });
  assert.deepStrictEqual(e.themeEditor, { dark: A.THEMES.dark.editor, light: A.THEMES.light.editor });
  assert.deepStrictEqual(e.fit, { dark: A.fitEditor("#202838", A.THEMES.dark), light: A.fitEditor("#101A2C", A.THEMES.light) });
  assert.deepStrictEqual(e.blocked, { dark: "", light: "editor.foreground" }, "الأداةُ تقول غيرَ ما يفعله الدمج");
  assert.deepStrictEqual(e.left, { dark: { sel: [], find: [], bands: [], borders: [], keys: [] }, light: { sel: [], find: [], bands: [], borders: [], keys: [] } }, "[THM-01b] قيلت توابعُ لم يكتبها المستخدم");
  assert.strictEqual(e.themeOff, false);
  assert.ok(!("target" in startFull(h.panel().webview.html)), "تبدأ على المحرّر ولم يُطلب");
  h.panel().dispose(); await closed();
  // خلفيّةٌ أعلى الملفّ تمنع السمتين، وسمةٌ ليست لمحراب (أو عاليةُ التباين) يُقال إنّه لا يظهر فيها.
  const g = fakeHost({ [ACCENT]: "lapis", "workbench.colorTheme": "محراب الداكنة عالية التباين",
    "workbench.colorCustomizations": { "editor.background": "#000000" } });
  void A.pickCustom(g.vscode, undefined, { state: fakeState() }, "editor");
  await g.opened();
  const s = startFull(g.panel().webview.html);
  assert.deepStrictEqual(s.editor.blocked, { dark: "editor.background", light: "editor.background" });
  assert.deepStrictEqual(s.editor.left, { dark: { sel: [], find: [], bands: [], borders: [], keys: [] }, light: { sel: [], find: [], bands: [], borders: [], keys: [] } }, "[THM-01b] قيلت توابعُ محرّرٍ ممنوع");
  assert.strictEqual(s.editor.themeOff, true);
  assert.strictEqual(s.target, "editor", "أمرُ المحرّر لا يبدأ عليه");
  g.panel().dispose(); await closed();
});

test("[9b] ما يمنعه هو ما يفعله الدمج: مفتاحٌ كتبناه نحن لا يُعَدّ للمستخدم", () => {
  const want = A.desiredBlocks("teal", "", undefined, "#202838");
  const ours = A.mergeCustomizations({}, {}, want);
  assert.deepStrictEqual(["dark", "light"].map((t) => A.editorBlocker(ours.result, ours.owned, t)), ["", ""], "لونُنا عُدّ للمستخدم");
  for (const [cc, t, key] of [[{ "[محراب الداكنة]": { "editor.background": "#111111" } }, "dark", "editor.background"],
    [{ "editor.foreground": "#EEEEEE" }, "light", "editor.foreground"], [{ "[محراب الفاتحة]": { "tab.activeBackground": "#111111" } }, "light", ""]]) {
    assert.strictEqual(A.editorBlocker(cc, {}, t), key, "الأداةُ تقول غيرَ ما يفعله الدمج: " + JSON.stringify(cc));
    // والدمجُ نفسُه: لا يكتب خلفيّةَ المحرّر حيث يقول الممنوعُ ذلك.
    const r = A.mergeCustomizations(cc, {}, want).owned[`[${A.THEMES[t].label}]`] || {};
    assert.strictEqual(!("editor.background" in r), !!key, "الأداةُ تقول غيرَ ما يفعله الدمج: " + JSON.stringify(cc));
  }
});

test("[9b] أمرُ «اختر لونَ المحرّر» مُعلَنٌ ومسجَّل، ومفتوحةً يُبرزها وينقلها إليه", async () => {
  const pkg = require("./package.json");
  assert.ok(pkg.contributes.commands.some((c) => c.command === A.EDITOR_PICK_CMD && c.title.startsWith("محراب: ")));
  const registered = [];
  const vs = {
    commands: { registerCommand: (id) => { registered.push(id); return { dispose() {} }; } },
    workspace: { getConfiguration: () => ({ get: (k, d) => d, inspect: () => undefined, update: async () => {} }), onDidChangeConfiguration: () => ({ dispose() {} }) },
    ConfigurationTarget: { Global: 1 },
  };
  A.activateAccent(vs, { globalState: { get: () => ({}), update: async () => {} } });
  assert.ok(registered.includes(A.EDITOR_PICK_CMD), "أمرُ المحرّر غيرُ مسجَّل: " + registered.join(","));
  const h = fakeHost({ [ACCENT]: "lapis" });
  const a = A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  const b = A.pickCustom(h.vscode, undefined, { state: fakeState() }, "editor");
  await tick();
  assert.strictEqual(h.ctl.created, 1, "فُتحت أداةٌ ثانية");
  assert.deepStrictEqual(h.panel().posted.at(-1), { type: "target", target: "editor" }, "أمرُ المحرّر لم ينقلها إليه");
  void A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await tick();
  assert.deepStrictEqual(h.panel().posted.at(-1), { type: "target", target: "accent" }, "أمرُ لون التطبيق لا يعيدها إليه");
  await h.panel().send({ type: "cancel" });
  assert.strictEqual(await a, false); assert.strictEqual(await b, false);
});

test("[9b] ما قبل الأداة يُحفَظ بلون المحرّر: المكتوبُ كما هو، وغيرُ المكتوب ‏null", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED]: "3a7bd5", [ED_L]: "#F4F0E0" });
  const state = fakeState();
  void A.pickCustom(h.vscode, undefined, { state });
  await h.opened();
  assert.deepStrictEqual(state.store[A.PICKER_PENDING_KEY].editor, { legacy: "3a7bd5", dark: null, light: "#F4F0E0" }, "لونُ المحرّر لم يُحفَظ قبل الأداة");
  h.panel().dispose(); await closed();
});

test("[9b] «لونُ السمة» غيرُ المتاح يبدو كذلك: ‏aria-disabled له نمطٌ في الصفحة", () => {
  const html = P.buildPickerHtml({ hex: "#31A796", preset: null }, []);
  assert.match(html, /button\[aria-disabled="true"\] \{[^}]*opacity: \.5/, "«لونُ السمة» غيرُ المتاح يبدو متاحًا");
});

test("[AC-09] الأداة: ما يمنع لونَ التطبيق في البداية وفي ردّ المعاينة، ويُعاد للّونين حين يتغيّر الملفّ", async () => {
  const CC = "workbench.colorCustomizations";
  const h = fakeHost({ [ACCENT]: "lapis", [CC]: { "statusBar.background": "#FFFFFF" } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  assert.deepStrictEqual(startFull(h.panel().webview.html).accBlocked, ["statusBar.background"], "البدايةُ لا تقول ما يمنعه");
  const lastFit = () => h.panel().posted.filter((m) => m.type === "fit").at(-1);
  await h.panel().send({ type: "preset", id: "teal" });
  assert.ok(lastFit() && !("accBlocked" in lastFit()), "الفيروزيُّ لا يكتب شيئًا فلا يمنعه شيء");
  // ما يمنعه يُعاد للّون المعروض (المعاينةِ الأخيرة) لا لما بدأت به الأداة.
  P.refreshOpenPicker();
  const t = h.panel().posted.filter((m) => m.type === "blocked").at(-1);
  assert.deepStrictEqual(t && t.accent, [], "ما يمنعه حُسب للّون الذي بدأت به الأداة لا المعروض");
  await h.panel().send({ type: "preset", id: "amber" });
  assert.deepStrictEqual(lastFit().accBlocked, ["statusBar.background"], "ردُّ المعاينة لا يقول ما يمنعه");
  // يحذف المستخدمُ مفتاحَه ويكتب نصَّ المحرّر: يُعاد ما يمنع اللونين للّون المعروض.
  h.settings[CC] = { "editor.foreground": "#000000" };
  P.refreshOpenPicker();
  const b = h.panel().posted.filter((m) => m.type === "blocked").at(-1);
  assert.deepStrictEqual(b && [b.accent, b.editor], [[], { dark: "editor.foreground", light: "editor.foreground" }], "تغيّرُ الملفّ لم يصل الأداة");
  h.panel().dispose(); await closed();
  const n = h.panel().posted.length;
  P.refreshOpenPicker();
  assert.strictEqual(h.panel().posted.length, n, "أُرسل إلى أداةٍ مغلقة");
});

test("[AC-09] الأداةُ على لونٍ مخصَّص: ما يمنعه في البداية والمعاينة والملفّ، وكودٌ تالفٌ لا يغيّر ما يُحسب له، والسمتان كلٌّ بما يمنعها", async () => {
  const CC = "workbench.colorCustomizations";
  const h = fakeHost({ [ACCENT]: "custom", [CUSTOM]: "#9E84DB", [CC]: { "statusBar.background": "#FFFFFF" } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  assert.deepStrictEqual(startFull(h.panel().webview.html).accBlocked, ["statusBar.background"], "البدايةُ على لونٍ مخصَّص لا تقول ما يمنعه");
  const lastFit = () => h.panel().posted.filter((m) => m.type === "fit").at(-1);
  const lastBlocked = () => h.panel().posted.filter((m) => m.type === "blocked").at(-1);
  await h.panel().send({ type: "preview", hex: "#9E84DB" });
  assert.deepStrictEqual(lastFit().accBlocked, ["statusBar.background"], "ردُّ معاينة اللون المخصَّص لا يقول ما يمنعه");
  P.refreshOpenPicker();
  assert.deepStrictEqual(lastBlocked().accent, ["statusBar.background"], "تغيّرُ الملفّ حُسب للون المخصَّص فيروزيًّا");
  // كودٌ لا يُقاس لا يُكتب: ما يُطبَّق ما زال اللونَ السابق، فما يمنعه كذلك.
  await h.panel().send({ type: "preview", hex: "red; x" });
  P.refreshOpenPicker();
  assert.deepStrictEqual(lastBlocked().accent, ["statusBar.background"], "كودٌ تالفٌ غيّر اللونَ الذي يُحسب له ما يمنعه");
  // ما يمنع المحرّرَ في سمةٍ واحدة.
  h.settings[CC] = { "[محراب الداكنة]": { "editor.foreground": "#000000" } };
  P.refreshOpenPicker();
  assert.deepStrictEqual(lastBlocked().editor, { dark: "editor.foreground", light: "" }, "ما يمنع المحرّرَ في الداكنة قيل للفاتحة");
  // المظهرُ المعايَن نفسُه: التوهّجُ المخفَّفُ يُكتب، وحافّةُ التركيز أعلى الملفّ تمنعه — مع الفيروزيّ أيضًا.
  h.settings[CC] = { focusBorder: "#FF0000" };
  await h.panel().send({ type: "preset", id: "teal", look: { frosted: true, opacity: 80, glow: 50 } });
  assert.deepStrictEqual(lastFit().accBlocked, ["focusBorder"], "ما يمنعه حُسب بالمظهر المكتوب لا المعايَن");
  h.panel().dispose(); await closed();
});

test("[AC-10] الأداة: ما تُرك للسمة يُرسَل في البداية والمعاينة وتغيّرِ الملفّ، وما يمنعه يُحسب بالمظهر الفعليّ لا المقفَل في الصفحة", async () => {
  const CC = "workbench.colorCustomizations";
  const h = fakeHost({ [ACCENT]: "lapis", [CC]: { "statusBar.background": "#FFFFFF" } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() });
  await h.opened();
  const st = startFull(h.panel().webview.html);
  assert.ok(Array.isArray(st.accLeft) && st.accLeft.includes("statusBar.foreground"), "البدايةُ لا تقول المتروك: " + JSON.stringify(st.accLeft));
  const lastFit = () => h.panel().posted.filter((m) => m.type === "fit").at(-1);
  await h.panel().send({ type: "preset", id: "amber" });
  assert.ok(lastFit().accLeft && lastFit().accLeft.includes("statusBar.foreground"), "ردُّ المعاينة لا يقول المتروك");
  await h.panel().send({ type: "preset", id: "teal" });
  assert.ok(!("accLeft" in lastFit()), "الفيروزيُّ لا يترك شيئًا");
  await h.panel().send({ type: "preset", id: "amber" });
  h.settings[CC] = { "badge.foreground": "#000000" };
  P.refreshOpenPicker();
  const b = h.panel().posted.filter((m) => m.type === "blocked").at(-1);
  assert.deepStrictEqual([b.accent, b.accentLeft], [["badge.foreground"], ["badge.background"]], "تغيّرُ الملفّ لم يحمل المتروك");
  h.panel().dispose(); await closed();
  // التوهّجُ يُكتب بقوّته الفعليّة (‏50 من مساحة العمل) والصفحةُ ترسل ‏100: ما كتبه المستخدمُ منه يُقال.
  const GLOWK = "mihrab.appearance.glowStrength";
  const k = fakeHost({ [ACCENT]: "lapis", [CC]: { "mihrab.glassGlow": "#FF0000" } }, 2, { workspace: { [GLOWK]: 50 } });
  void A.pickCustom(k.vscode, undefined, { state: fakeState() });
  await k.opened();
  await k.panel().send({ type: "preset", id: "lapis", look: { frosted: true, opacity: 80, glow: 100 } });
  const kf = k.panel().posted.filter((m) => m.type === "fit").at(-1);
  assert.deepStrictEqual(kf.accBlocked, ["mihrab.glassGlow"], "ما يمنعه حُسب بمظهر الصفحة لا الفعليّ");
  k.panel().dispose(); await closed();
});

test("[THM-01i] مثالُ الكود: من أوّل الأداة، ومع كلّ ردّ، وحين يتغيّر الملفّ — بما سيُرسَم لكلّ سمة", async () => {
  const h = fakeHost({ [ACCENT]: "lapis", [ED_D]: "#101A2C", "workbench.colorTheme": "محراب الداكنة",
    "workbench.colorCustomizations": { "[محراب الفاتحة]": { "editor.selectionBackground": "#FF000040" } } });
  void A.pickCustom(h.vscode, undefined, { state: fakeState() }, "editor");
  await h.opened();
  const s0 = startFull(h.panel().webview.html).editor.sample;
  assert.ok(s0, "فُتحت الأداةُ بلا مثال");
  assert.strictEqual(s0.dark.editor, A.fitEditor("#101A2C", A.THEMES.dark), "البدايةُ بلا محرّر المستخدم");
  assert.deepStrictEqual([s0.light.editor, s0.light.selection], [A.THEMES.light.editor, "#FF000040"], "البدايةُ بلا ما كتبه المستخدم");
  // المعاينةُ لم تُكتب بعدُ حين يُحسَب الردّ: المثالُ من الرسالة لا من الإعدادات.
  await h.panel().send({ type: "preset", id: "lapis", editor: { dark: "#202838", light: "#EAF0FF" } });
  const fit = h.panel().posted.filter((m) => m.type === "fit").at(-1);
  assert.deepStrictEqual([fit.sample.dark.editor, fit.sample.light.editor], [fit.edFit.dark, fit.edFit.light], "المثالُ لا يتبع المعاينة");
  assert.notStrictEqual(fit.sample.dark.editor, s0.dark.editor);
  // حذفُ المستخدم مفتاحَه والأداةُ مفتوحة.
  const cc = JSON.parse(JSON.stringify(h.settings["workbench.colorCustomizations"] || {}));
  if (cc["[محراب الفاتحة]"]) delete cc["[محراب الفاتحة]"]["editor.selectionBackground"];
  h.settings["workbench.colorCustomizations"] = cc;
  P.refreshOpenPicker();
  const b = h.panel().posted.at(-1);
  assert.strictEqual(b.type, "blocked");
  assert.ok(b.sample, "تغيّرُ الملفّ بلا مثال");
  assert.strictEqual(b.sample.light.selection, A.layersFor(fit.edFit.light, A.THEMES.light)["editor.selectionBackground"], "تغيّرُ الملفّ لم يصل المثال");
  assert.strictEqual(b.sample.dark.editor, fit.edFit.dark, "تغيّرُ الملفّ أرجع محرّرَ البداية");
  h.panel().dispose(); await closed();
});
