"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const A = require("./accent-color.js");

const ROOT = path.join(__dirname, "..", "..");
const themeColors = (file) => JSON.parse(fs.readFileSync(
  path.join(ROOT, "extensions", "mihrab-themes", "themes", file), "utf8")).colors;

test("[AC-01] كلُّ لونٍ في القائمة يجتاز القيودَ الأربعة في السمتين", () => {
  for (const a of A.ACCENTS) {
    for (const [name, theme] of Object.entries(A.THEMES)) {
      const v = A.violations(a[name], theme);
      assert.deepStrictEqual(v, [], `${a.label} (${name} ${a[name]}) يخرق: ${v.join("، ")}`);
    }
  }
});

test("[AC-01] جدولُ السمتين في الوحدة يطابق ملفّاتِ السمات — لا يقيس على ألوانٍ انجرفت", () => {
  const files = { dark: "mihrab-dark-color-theme.json", light: "mihrab-light-color-theme.json" };
  for (const [name, file] of Object.entries(files)) {
    const c = themeColors(file);
    const t = A.THEMES[name];
    assert.strictEqual(t.editor, c["editor.background"], `${name}: editor.background`);
    assert.deepStrictEqual(t.surfaces, [c["sideBar.background"], c["panel.background"]], `${name}: الأسطح`);
    assert.strictEqual(t.shell, c["modernUI.shellBackground"], `${name}: القشرة`);
    assert.deepStrictEqual(t.text, ["foreground", "sideBar.foreground", "sideBarTitle.foreground",
      "panelTitle.activeForeground", "activityBar.foreground"].map((k) => c[k]), `${name}: ألوانُ النصّ`);
    assert.ok(t.inks.includes(c["button.foreground"]), `${name}: حبرُ السمة نفسُه بين المرشَّحين`);
    assert.deepStrictEqual(t.selectionText, [c["list.activeSelectionForeground"], c["sideBar.foreground"]],
      `${name}: نصُّ التحديد`);
    // الفيروزيُّ هو السمةُ كما هي: قيمتُه في الوحدة = focusBorder في السمة.
    assert.strictEqual(A.ACCENTS.find((x) => x.id === "teal")[name], c.focusBorder);
    // ومفاتيحُنا كلُّها مفاتيحُ لونِ تمييزٍ فعلًا في السمة (فاستبدالُها لا يُسقط لونًا آخر).
    for (const k of Object.keys(A.customizationsFor(c.focusBorder, t))) {
      assert.ok(k in c, `${name}: ${k} ليس في السمة — مفتاحٌ لا نعرف ما يستبدل`);
    }
    assert.strictEqual(c["modernTab.activeBackground"], c.focusBorder + t.alpha.tab);
    assert.strictEqual(c["modernActivityBarItem.activeBackground"], c.focusBorder + t.alpha.activity);
    assert.strictEqual(c["modernSash.gripForeground"], c.focusBorder + t.alpha.sash);
  }
});

test("[AC-01] نسبُ الزجاج في الوحدة هي نسبُ ورقة الزجاج", () => {
  const css = fs.readFileSync(path.join(ROOT, "patches", "mihrab-glass.css"), "utf8");
  const pct = (v) => Number(new RegExp(v + "\\s*:\\s*(\\d+(?:\\.\\d+)?)%").exec(css)[1]) / 100;
  assert.strictEqual(A.GLASS.tint, pct("--mihrab-glass-tint"));
  assert.strictEqual(A.GLASS.glow, pct("--mihrab-glow-teal"));
});

test("[AC-01] اللونُ المخصَّص يُقرَّب دائمًا إلى ما يجتاز — حتّى الأبيضُ والأسودُ والأصفرُ الفاقع", () => {
  const samples = ["#FFFFFF", "#000000", "#FFFF00", "#FF0000", "#00FF00", "#0000FF", "#808080",
    "#123456", "#FEDCBA", "#31A796", "#E91E63", "#795548"];
  for (let i = 0; i < 40; i++) samples.push("#" + ((i * 2654435761) >>> 8 & 0xFFFFFF).toString(16).padStart(6, "0"));
  for (const hex of samples) {
    const r = A.resolveAccent(A.CUSTOM_ID, hex);
    assert.ok(r, `${hex}: تعذّر تقريبُه`);
    assert.deepStrictEqual(A.violations(r.dark, A.THEMES.dark), [], `${hex} ⇐ ${r.dark} (داكنة)`);
    assert.deepStrictEqual(A.violations(r.light, A.THEMES.light), [], `${hex} ⇐ ${r.light} (فاتحة)`);
  }
  assert.strictEqual(A.resolveAccent(A.CUSTOM_ID, "أزرق"), null);
  assert.strictEqual(A.resolveAccent(A.CUSTOM_ID, "#12345"), null);
});

test("[AC-01] الفيروزيُّ لا يكتب شيئًا، وغيرُه يكتب في نطاق سِمتَي محراب وحدهما", () => {
  assert.deepStrictEqual(A.desiredBlocks("teal", ""), {});
  assert.deepStrictEqual(A.desiredBlocks("لا-يوجد", ""), {});
  const d = A.desiredBlocks("lapis", "");
  assert.deepStrictEqual(Object.keys(d).sort(), ["[محراب الداكنة]", "[محراب الفاتحة]"].sort());
  assert.strictEqual(d["[محراب الداكنة]"].focusBorder, "#5B95E5");
});

test("[AC-01] الدمجُ لا يدهس ما كتبه المستخدم، ويحذف ما كتبناه نحن وحدَه", () => {
  const user = {
    "editor.background": "#000000",
    "[محراب الداكنة]": { "statusBar.background": "#FF00FF", "tab.activeBackground": "#111111" },
  };
  const first = A.mergeCustomizations(user, {}, A.desiredBlocks("amber", ""));
  const dark = first.result["[محراب الداكنة]"];
  assert.strictEqual(dark["statusBar.background"], "#FF00FF", "قيمةُ المستخدم بقيت");
  assert.strictEqual(dark["tab.activeBackground"], "#111111");
  assert.strictEqual(dark.focusBorder, "#E0A84A");
  assert.ok(!("statusBar.background" in first.owned["[محراب الداكنة]"]), "لا نملك ما لم نكتبه");
  assert.strictEqual(first.result["editor.background"], "#000000");

  // المستخدمُ عدّل مفتاحًا كتبناه ⇒ صار له، فالعودةُ إلى الفيروزيّ لا تحذفه.
  first.result["[محراب الداكنة]"]["badge.background"] = "#ABCDEF";
  const back = A.mergeCustomizations(first.result, first.owned, A.desiredBlocks("teal", ""));
  assert.deepStrictEqual(back.result["[محراب الداكنة]"],
    { "statusBar.background": "#FF00FF", "tab.activeBackground": "#111111", "badge.background": "#ABCDEF" });
  assert.ok(!("[محراب الفاتحة]" in back.result), "الكتلةُ الفارغة تُحذف");
  assert.deepStrictEqual(back.owned, {});
  assert.strictEqual(back.result["editor.background"], "#000000");
});

test("[AC-01] تبديلُ لونٍ بلون يستبدل مفاتيحَنا بلا بقايا", () => {
  const a = A.mergeCustomizations({}, {}, A.desiredBlocks("emerald", ""));
  const b = A.mergeCustomizations(a.result, a.owned, A.desiredBlocks("carnelian", ""));
  assert.deepStrictEqual(b.result, A.desiredBlocks("carnelian", ""));
  const c = A.mergeCustomizations(b.result, b.owned, A.desiredBlocks("teal", ""));
  assert.deepStrictEqual(c.result, {});
});
