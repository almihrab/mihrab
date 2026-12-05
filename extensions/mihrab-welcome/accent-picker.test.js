"use strict";
const test = require("node:test");
const assert = require("node:assert");
const P = require("./accent-picker.js");
const A = require("./accent-color.js");

const ACCENT = "mihrab.appearance.accentColor";
const CUSTOM = "mihrab.appearance.customAccentColor";

/**
 * مضيفٌ مزيَّف: لوحةُ ويبٍ نرسل إليها رسائلَ كأنّها من الصفحة، وإعداداتٌ في الذاكرة تُكتب بعد مهلةٍ
 * (كالكتابة الحقيقيّة إلى settings.json) — فيظهر ما يفعله ترتيبُ الرسائل.
 */
function fakeHost(initial = {}, themeKind = 2) {
  const settings = { ...initial };
  const writes = [];
  let panel;
  const vscode = {
    ConfigurationTarget: { Global: 1 },
    ViewColumn: { Active: -1 },
    workspace: {
      getConfiguration: (section) => ({
        get: (k, d) => (settings[section + "." + k] ?? d),
        update: async (k, v) => {
          await new Promise((r) => setTimeout(r, 5));
          writes.push([k, v]);
          if (v === undefined) delete settings[section + "." + k]; else settings[section + "." + k] = v;
        },
      }),
    },
    window: {
      activeColorTheme: { kind: themeKind },
      createWebviewPanel: (type, title, show, options) => {
        const on = { msg: [], dispose: [] };
        panel = {
          type, title, options, posted: [], disposed: false,
          webview: {
            html: "",
            postMessage: async (m) => { panel.posted.push(m); return true; },
            onDidReceiveMessage: (f) => on.msg.push(f),
          },
          onDidDispose: (f) => on.dispose.push(f),
          dispose: () => { if (!panel.disposed) { panel.disposed = true; on.dispose.forEach((f) => f()); } },
          // يُرجع وعدَ طابور الامتداد: انتظارُه انتظارُ معالجة الرسالة.
          send: (m) => Promise.all(on.msg.map((f) => f(m))),
        };
        return panel;
      },
    },
  };
  return { vscode, settings, writes, panel: () => panel };
}
const tick = () => new Promise((r) => setTimeout(r, 40));
const startOf = (html) => JSON.parse(/const START = (\{[^\n]*\});/.exec(html)[1]);

test("[AC-02] صفحةُ الأداة: CSP صارمٌ بـnonce، ولا نصَّ برمجيٍّ بلا nonce، والتسمياتُ مهروبة", () => {
  const html = P.buildPickerHtml({ hex: "#31A796", preset: null }, [{ id: "x", label: "<b>x</b>", dark: "#123456", light: "#654321" }]);
  const csp = /content="(default-src 'none'[^"]+)"/.exec(html);
  assert.ok(csp, "لا سياسةَ أمان");
  assert.ok(!/unsafe-inline|unsafe-eval/.test(csp[1]), csp[1]);
  const nonce = /'nonce-([^']+)'/.exec(csp[1])[1];
  for (const tag of html.match(/<(script|style)\b[^>]*>/g)) assert.ok(tag.includes(`nonce="${nonce}"`), tag);
  assert.ok(!html.includes("<b>x</b>"), "تسميةٌ غيرُ مهروبة");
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

test("[AC-02] المعاينةُ حيّةٌ والإلغاءُ يعيد اللونَ السابقَ وقيمتَه المخصَّصة", async () => {
  const h = fakeHost({ [ACCENT]: "lapis" });
  const done = A.pickCustom(h.vscode);
  await tick();
  const panel = h.panel();
  assert.deepStrictEqual(startOf(panel.webview.html), { hex: "#5B95E5", preset: "lapis" }, "تبدأ من اللون الحاليّ");
  await panel.send({ type: "preview", hex: "#C04080" });
  assert.equal(h.settings[ACCENT], "custom");
  assert.equal(h.settings[CUSTOM], "#C04080");
  const fit = panel.posted.at(-1);
  assert.deepStrictEqual(fit, { type: "fit", hex: "#C04080", fit: A.resolveAccent("custom", "#C04080") });
  await panel.send({ type: "cancel" });
  assert.equal(await done, false);
  assert.equal(h.settings[ACCENT], "lapis");
  assert.ok(!(CUSTOM in h.settings), "بقيت القيمةُ المخصَّصةُ بعد الإلغاء");
  assert.ok(panel.disposed);
});

test("[AC-02] الاعتمادُ يكتب اللونَ، وإغلاقُ اللوحة بلا اعتمادٍ إلغاء", async () => {
  const h = fakeHost();
  const done = A.pickCustom(h.vscode);
  await tick();
  await h.panel().send({ type: "accept", hex: "#3a7bd5" });
  assert.equal(await done, true);
  assert.equal(h.settings[CUSTOM], "#3A7BD5");
  assert.equal(h.settings[ACCENT], "custom");
  assert.ok(h.panel().disposed);

  const h2 = fakeHost({ [ACCENT]: "custom", [CUSTOM]: "#AA5500" });
  const done2 = A.pickCustom(h2.vscode);
  await tick();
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
  await tick();
  const panel = h.panel();
  await panel.send({ type: "preset", id: "amber", apply: false });
  await panel.send({ type: "preview", hex: "#31A796", apply: false });
  assert.deepStrictEqual(h.writes, []);
  assert.ok(panel.posted.at(-1).fit, "لا قياسَ يُعاد للمعاينة");
  assert.match(panel.webview.html, /apply = false/);
  panel.dispose();
  await tick();
  assert.deepStrictEqual(h.writes, [], "الإغلاقُ بلا تغييرٍ لا يكتب شيئًا");
});

test("[AC-02] اللونُ الجاهزُ يختار اللونَ نفسَه بقيمتيه المقيستين — لا كودَه لونًا مخصَّصًا", async () => {
  const h = fakeHost({ [ACCENT]: "teal" });
  const done = A.pickCustom(h.vscode);
  await tick();
  const panel = h.panel();
  await panel.send({ type: "preset", id: "lapis" });
  assert.equal(h.settings[ACCENT], "lapis");
  assert.ok(!(CUSTOM in h.settings), "اللونُ الجاهزُ لا يكتب لونًا مخصَّصًا");
  assert.deepStrictEqual(panel.posted.at(-1), { type: "fit", id: "lapis", fit: { dark: "#5B95E5", light: "#3770B8" } });
  // كودُ اللازورديّ الداكن لونًا مخصَّصًا يُقرَّب في الفاتحة إلى غير قيمتها المقيسة — وهذا ما يتجنّبه المعرّف.
  assert.notStrictEqual(A.resolveAccent("custom", "#5B95E5").light, "#3770B8");
  await panel.send({ type: "accept", id: "lapis" });
  assert.equal(await done, true);
  assert.equal(h.settings[ACCENT], "lapis");
});

test("[AC-02] في السمة الفاتحة تبدأ الأداةُ بقيمة الفاتحة", async () => {
  const h = fakeHost({ [ACCENT]: "amethyst" }, 1);
  void A.pickCustom(h.vscode);
  await tick();
  assert.deepStrictEqual(startOf(h.panel().webview.html), { hex: "#795EBD", preset: "amethyst" });
  const presets = JSON.parse(/const PRESETS = (\[[^\n]*\]);/.exec(h.panel().webview.html)[1]);
  assert.deepStrictEqual(presets, A.ACCENTS.map((a) => ({ id: a.id, label: a.label, dark: a.dark, light: a.light })));
  h.panel().dispose();
});

test("[AC-02] رسائلُ الصفحة لا تُصدَّق: كودٌ تالفٌ أو لونٌ مجهولٌ لا يُكتب ولا يُعتمَد", async () => {
  const h = fakeHost();
  void A.pickCustom(h.vscode);
  await tick();
  const panel = h.panel();
  await panel.send({ type: "preview", hex: "red; x" });
  assert.deepStrictEqual(panel.posted.at(-1), { type: "fit", hex: "red; x", fit: null });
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
});

test("[AC-02] الرسائلُ في طابور: معاينةٌ وإلغاءٌ متلاحقان لا يتركان لونَ المعاينة", async () => {
  const h = fakeHost({ [ACCENT]: "emerald" });
  const done = A.pickCustom(h.vscode);
  await tick();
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
    workspace: { getConfiguration: () => ({ get: (k, d) => d, update: async () => {} }), onDidChangeConfiguration: () => ({ dispose() {} }) },
    ConfigurationTarget: { Global: 1 },
  };
  A.activateAccent(vs, { globalState: { get: () => ({}), update: async () => {} } });
  assert.ok(registered.includes(A.PICK_CMD), registered.join(","));
});
