"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const A = require("./accent-color.js");

const ROOT = path.join(__dirname, "..", "..");
const themeColors = (file) => JSON.parse(fs.readFileSync(
  path.join(ROOT, "extensions", "mihrab-themes", "themes", file), "utf8")).colors;

test("[AC-01] كلُّ لونٍ في القائمة يجتاز القيودَ السبع في السمتين", () => {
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
    // حبّةُ التبويب النشط بالاشتقاق نفسِه (‏gen_themes.py)، ونصُّها نصُّ السمة.
    assert.strictEqual(c["modernEditorTab.activeBackground"], A.tabPillOf(c.focusBorder, t));
    assert.strictEqual(c["modernEditorTab.activeForeground"], t.tabText);
    // و«بلا مجلّد» في السمة كما في الامتداد — فالفيروزيُّ وغيرُه على اشتقاقٍ واحد، وحبرُه مقيسٌ بقيد ink.
    assert.strictEqual(c["statusBar.noFolderBackground"], A.noFolderOf(c.focusBorder, t), `${name}: بلا مجلّد`);
    // ولونُ التطبيق يكتبها مشتقّةً منه — وإلّا بقيت الحبّةُ فيروزيّةً تحت حافّةٍ بلونٍ آخر.
    for (const a of A.ACCENTS) {
      assert.strictEqual(A.customizationsFor(a[name], t)["modernEditorTab.activeBackground"], A.tabPillOf(a[name], t),
        `${name}: ${a.id} لا يكتب حبّةَ التبويب`);
    }
  }
});

test("[THM-01k] إطارُ الخيار المفعَّل يتبع لونَ التطبيق ويُرى به على الحقل والمربّع والشريط الجانبيّ", () => {
  const lum = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((n, v, i) => n + v * [0.2126, 0.7152, 0.0722][i], 0);
  const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  assert.strictEqual(A.ACCENTS.length, 7);
  for (const [name, file] of [["dark", "mihrab-dark-color-theme.json"], ["light", "mihrab-light-color-theme.json"]]) {
    const c = themeColors(file);
    for (const a of A.ACCENTS) {
      const got = A.customizationsFor(a[name], A.THEMES[name])["inputOption.activeBorder"];
      assert.strictEqual(got, a[name], `${name}: ${a.id} لا يكتب إطارَ الخيار المفعَّل — يبقى فيروزيًّا وتعبئتُه بلون التطبيق`);
      for (const k of ["input.background", "editorWidget.background", "sideBar.background"]) {
        const r = contrast(got, c[k]);
        assert.ok(r >= 3, `${name}: ${a.id} على ${k} ‎${r.toFixed(2)}‎ < 3`);
      }
    }
  }
});

test("[THM-01k] من كتب إطارَ الخيار المفعَّل بيده يبقى له، ويُقال إنّه يمنع لونَ التطبيق عنه وحدَه", () => {
  const D = "[محراب الداكنة]", K = "inputOption.activeBorder";
  const want = A.desiredBlocks("lapis", "");
  const inBlock = A.mergeCustomizations({ [D]: { [K]: "#FF8800" } }, {}, want).result[D];
  assert.strictEqual(inBlock[K], "#FF8800");
  assert.strictEqual(inBlock.focusBorder, "#5B95E5", "وما سواه يُكتب");
  const top = A.mergeCustomizations({ [K]: "#FF8800" }, {}, want).result;
  assert.strictEqual(top[K], "#FF8800");
  assert.ok(!(K in top[D]), "كُتب لونُنا في كتلة السمة فوق ما كتبه المستخدمُ أعلى الملفّ");
  assert.deepStrictEqual(A.accentReport({ [K]: "#FF8800" }, {}, want), { keys: [K], left: [] });
});

test("[AC-01] نسبُ الزجاج في الوحدة هي نسبُ ورقة الزجاج", () => {
  const css = fs.readFileSync(path.join(ROOT, "patches", "mihrab-glass.css"), "utf8");
  const pct = (v) => Number(new RegExp(v + "\\s*:\\s*(\\d+(?:\\.\\d+)?)%").exec(css)[1]) / 100;
  assert.strictEqual(A.MODEL.glass.tint, pct("--mihrab-glass-tint-base"));
  assert.strictEqual(A.MODEL.glass.teal, pct("--mihrab-glow-teal"));
  assert.strictEqual(A.MODEL.glass.bottom, pct("--mihrab-glow-bottom"));
  // والتطابقُ كلُّه — ألوانُ السمتين في النموذج، ونسبُ الورقة، وأدنى التباين بنموذج L0 نفسِه — في L0 (‏_accent_model).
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

test("[AC-01] قيدُ حبّة التبويب يرفض وحدَه ما يجتاز سواه — فاللونُ المخصَّص لا يُطبَّق بحبّةٍ تذوب", () => {
  // ‏#FF3333 في الداكنة: يجتاز التمييزَ والحبرَ والزجاجَ، وحبّتُه ‎1.23:1‎ عن الشريط (دون ‎1.3‎). وكان ‏#CC1122 —
  // وصار يخرق الحبرَ أيضًا حين صار لونُ «بلا مجلّد» أفتح (الاختبارُ التالي).
  assert.deepStrictEqual(A.violations("#FF3333", A.THEMES.dark), ["tab"]);
  const r = A.resolveAccent(A.CUSTOM_ID, "#FF3333");
  assert.notStrictEqual(r.dark, "#FF3333", "قُرِّب إلى ما تجتاز حبّتُه");
  assert.deepStrictEqual(A.violations(r.dark, A.THEMES.dark), []);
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
  assert.strictEqual(dark.focusBorder, A.ACCENTS.find((x) => x.id === "amber").dark);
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

// ── القيود: كلُّ قيدٍ يرفض وحدَه، والتقريبُ بأصغر خطوة ──
// ‏violations حَكَمٌ على ‏fitAccent في اختبار اللون المخصَّص — فلا يُكتفى به: هنا لكلّ قيدٍ لونٌ يخرقه **وحدَه**
// (إرخاءُ قيدٍ أو إسقاطُه يُخضِر غيرُه)، وقيمٌ مرجعيّةٌ للتقريب. وحَكَمٌ مستقلّ في L0 (‏_accent_model) يقيس
// عيّناتٍ مخصَّصةً بعد تقريبها بحرّاس Python.
// و‏focus و‏selection و‏popup ليست في الجدول عمدًا: على شبكة ‎9³‎ لونًا في السمتين لا لونَ يخرق أيًّا منها **وحدَه**
// (ما يخرقها يخرق غيرَها) — فإرخاؤها مكافئٌ اليومَ، ويُبقيها القيدُ لأنّ سمةً تتغيّر قد تفصلها.
test("[AC-01] كلُّ قيدٍ يرفض وحدَه لونًا يجتاز سواه", () => {
  const D = A.THEMES.dark, L = A.THEMES.light;
  const cases = [["#0088AA", D, "ink"], ["#00AA00", D, "glass"], ["#44AA88", D, "menu"], ["#FF3333", D, "tab"],
    ["#008800", L, "ink"], ["#4466AA", L, "menu"], ["#AA44AA", L, "glass"]];
  for (const [hex, theme, only] of cases) assert.deepStrictEqual(A.violations(hex, theme), [only], `${hex} (${theme.label})`);
});

test("[AC-01] التقريب: اللونُ السليمُ لا يُمَسّ، والفاقعُ يُقرَّب بأصغر خطوةٍ إلى قيمٍ مرجعيّة", () => {
  for (const a of A.ACCENTS) for (const t of ["dark", "light"]) assert.strictEqual(A.fitAccent(a[t], A.THEMES[t]), a[t]);
  assert.strictEqual(A.fitAccent("#FF0000", A.THEMES.dark), "#FC5454");
  assert.strictEqual(A.fitAccent("#FF0000", A.THEMES.light), "#B0534F");
  assert.strictEqual(A.fitAccent("#FFFF00", A.THEMES.dark), "#999900");
  // ولونٌ لا يُقرَّب في سمةٍ واحدة لا يُقبَل: ‏resolveAccent يشترط السمتين.
  const fit = A.fitAccent;
  assert.ok(A.resolveAccent(A.CUSTOM_ID, "#FF0000"));
  assert.strictEqual(A.resolveAccent(A.CUSTOM_ID, "#GGGGGG"), null);
  assert.strictEqual(fit("#GGGGGG", A.THEMES.dark), null);
});

test("[AC-01] ذاكرةُ التقريب لا تُبذَر بلونٍ يرسب (نموذجٌ تغيّر بتحديث)", () => {
  A.seedFit("#123457", A.THEMES.dark, "#000000");
  assert.notStrictEqual(A.fitAccent("#123457", A.THEMES.dark), "#000000");
  assert.deepStrictEqual(A.violations(A.fitAccent("#123457", A.THEMES.dark), A.THEMES.dark), []);
});

test("[AC-01] لونٌ مخصَّصٌ يساوي الفيروزيَّ لا يكتب شيئًا — هو السمةُ كما هي", () => {
  const teal = A.ACCENTS.find((a) => a.id === "teal");
  assert.deepStrictEqual(A.desiredBlocks(A.CUSTOM_ID, teal.dark), { "[محراب الفاتحة]": A.customizationsFor(A.fitAccent(teal.dark, A.THEMES.light), A.THEMES.light) });
  assert.ok(!("[محراب الداكنة]" in A.desiredBlocks(A.CUSTOM_ID, teal.dark)));
});

// ── مراجعةُ التجربة: «بلا مجلّد» يُرى، والأسماءُ صادقة ──
const lab = (h) => {
  const c = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const f = (t) => (t > 216 / 24389 ? Math.cbrt(t) : (24389 / 27 * t + 16) / 116);
  const [X, Y, Z] = [(0.4124 * c[0] + 0.3576 * c[1] + 0.1805 * c[2]) / 0.95047, 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2],
    (0.0193 * c[0] + 0.1192 * c[1] + 0.9505 * c[2]) / 1.08883].map(f);
  return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)];
};
const deltaE = (a, b) => Math.hypot(...lab(a).map((v, i) => v - lab(b)[i]));

test("[AC-01] «بلا مجلّد» يتميّز عن الشريط في لمحة (‏ΔE ≥ 10) بكلّ لون، وحبرُه مقيسٌ عليه", () => {
  // كان لونَ التحويم (مزجُ ‎10%‎): ‏ΔE ‎4.1‎ في الفيروزيّ الداكن — حالةٌ لا تُرى.
  for (const a of A.ACCENTS) for (const t of ["dark", "light"]) {
    const nf = A.customizationsFor(a[t], A.THEMES[t])["statusBar.noFolderBackground"];
    assert.ok(deltaE(a[t], nf) >= 10, `${a.id} ${t}: ΔE ${deltaE(a[t], nf).toFixed(1)}`);
  }
  // ‏#CC1122 في الداكنة: الحبرُ يجتاز على اللون وعلى التحويم، ويرسب على «بلا مجلّد» وحدَه — فقيدُ ink يقيسه.
  const D = A.THEMES.dark, h = "#CC1122", ink = A.inkFor(h, D);
  assert.ok(A.contrast(ink, h) >= 4.5 && A.contrast(ink, A.hoverOf(h, D)) >= 4.5);
  assert.ok(A.contrast(ink, A.noFolderOf(h, D)) < 4.5);
  assert.deepStrictEqual(A.violations(h, D), ["tab", "ink"]);
});

test("[AC-01] العقيقيُّ أحمرُ برتقاليّ لا ورديّ، والكهرمانيُّ ذهبيٌّ لا بنّيّ — في السمتين", () => {
  const by = Object.fromEntries(A.ACCENTS.map((a) => [a.id, a]));
  for (const t of ["dark", "light"]) {
    const [hc] = hue(by.carnelian[t]);
    assert.ok(hc >= 0 && hc <= 20, `carnelian ${t}: ${hc.toFixed(0)}° (كان ‎350°‎ فقُرئ ورديًّا)`);
    // والبنّيُّ برتقاليٌّ معتم: إضاءةُ ‏HSL للكهرمانيّ ‎≥0.33‎ (كان الفاتحُ ‏#8F5E12 بإضاءة ‎0.316‎ فقُرئ برونزيًّا).
    const [ha] = hue(by.amber[t]);
    const rgb = [1, 3, 5].map((i) => parseInt(by.amber[t].slice(i, i + 2), 16) / 255);
    const l = (Math.max(...rgb) + Math.min(...rgb)) / 2;
    assert.ok(ha >= 30 && ha <= 45 && l >= 0.33, `amber ${t}: ${ha.toFixed(0)}° L${l.toFixed(3)}`);
  }
});

// ── الاكتمال: كلُّ مفتاحٍ بصبغة التمييز في السمتين نكتبه، أو استثناءٌ بعلّته ──
const hue = (h) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn, l = (mx + mn) / 2;
  if (!d) return [0, 0];
  const hh = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(hh * 60 + 360) % 360, d / (1 - Math.abs(2 * l - 1))];
};
const NOT_ACCENT = {
  "editor.selectionBackground": "ألوانُ المحرّر نفسِه — موزونةٌ على ألوان الصياغة؛ القسم 9 [AC-06]",
  "editor.selectionHighlightBackground": "ألوانُ المحرّر نفسِه — القسم 9 [AC-06]",
  // ‏[THM-01] طبقاتُ التحديد فوق المحرّر: حدودُها على ألوان الكود (حارسُ L0 ‏lint_checks/extensions/mihrab_themes/gen_themes.py) لا على لون التطبيق.
  "editor.inactiveSelectionBackground": "طبقةُ تحديدٍ فوق المحرّر — موزونةٌ على ألوان الكود [THM-01]",
  "editor.wordHighlightBackground": "طبقةُ تكرارات الكلمة فوق المحرّر — موزونةٌ على ألوان الكود [THM-01]",
  "editor.wordHighlightTextBackground": "طبقةُ تكرارات النصّ فوق المحرّر — موزونةٌ على ألوان الكود [THM-01]",
  "editor.wordHighlightStrongBackground": "طبقةُ تكرارات الكتابة فوق المحرّر — موزونةٌ على ألوان الكود [THM-01]",
  "editor.wordHighlightStrongBorder": "إطارُ تكرارات الكتابة: ‎≥3:1‎ مع المحرّر [THM-01]",
  "minimap.selectionOccurrenceHighlight": "علامةُ تكرارات التحديد في الخريطة المصغّرة، بلون طبقتها [THM-01]",
  "editorOverviewRuler.selectionHighlightForeground": "علامةُ تكرارات التحديد في المسطرة، بلون طبقتها [THM-01]",
  "editorOverviewRuler.wordHighlightForeground": "علامةُ تكرارات الكلمة في المسطرة، بلون طبقتها [THM-01]",
  "editorOverviewRuler.wordHighlightStrongForeground": "علامةُ تكرارات الكتابة في المسطرة، بلون طبقتها [THM-01]",
  "terminal.selectionBackground": "تحديدُ الطرفيّة هو تحديدُ المحرّر نفسُه [THM-01]",
  "list.activeSelectionForeground": "حبرُ نصٍّ أخضرُ داكن يوافق الصبغةَ مصادفةً (‎#243B36‎) — نصٌّ لا تمييز",
  "modernTab.activeForeground": "حبرُ النصّ نفسُه",
  "modernActivityBarItem.activeForeground": "حبرُ النصّ نفسُه",
  "modernTab.hoverBackground": "ظلٌّ داكنٌ بشفافيّة ‎6%‎ (‏#0F2A2C0F) لا يُرى لونُه",
};
test("[AC-01] اكتمال: كلُّ مفتاحٍ بصبغة لون التمييز في السمتين يكتبه لونُ التطبيق أو يُستثنى بعلّته", () => {
  const files = { dark: "mihrab-dark-color-theme.json", light: "mihrab-light-color-theme.json" };
  const used = new Set();
  for (const [name, file] of Object.entries(files)) {
    const c = themeColors(file);
    const [fh] = hue(c.focusBorder);
    const ours = A.customizationsFor(c.focusBorder, A.THEMES[name]);
    for (const [k, v] of Object.entries(c)) {
      if (!/^#[0-9A-Fa-f]{6}/.test(v)) continue;
      const [h, s] = hue(v.slice(0, 7));
      if (Math.abs(((h - fh + 540) % 360) - 180) >= 15 || s <= 0.2 || k in ours) continue;
      assert.ok(k in NOT_ACCENT, `${name}: ${k} = ${v} بصبغة لون التمييز ولا يكتبه لونُ التطبيق — يبقى فيروزيًّا مع كلّ لون`);
      used.add(k);
    }
  }
  assert.deepStrictEqual([...Object.keys(NOT_ACCENT)].filter((k) => !used.has(k)), [], "استثناءٌ لا يحتاجه شيء");
});

// ‏[THM-01f] إطارُ تطابق القوس هو لونُ التمييز، والتعبئةُ شفّافة: فالإطارُ وحده يُري القوسين. وحارسُ L0 يقيسه بلون السمة
// (‏lint_checks/extensions/mihrab_themes/gen_themes.py)؛ وهنا بكلّ لونٍ جاهز. والألوانُ المخصّصة في اختبارَي ‏[THM-01p] بعده.
test("[THM-01f] إطارُ تطابق القوس بكلّ لونٍ جاهز يُرى فوق المحرّر والسطر الحاليّ والتحديد (‎≥3:1‎)", () => {
  const files = { dark: "mihrab-dark-color-theme.json", light: "mihrab-light-color-theme.json" };
  const over = (top, below) => {
    const a = top.length > 7 ? parseInt(top.slice(7, 9), 16) / 255 : 1;
    return "#" + [1, 3, 5].map((i) => Math.round(parseInt(top.slice(i, i + 2), 16) * a + parseInt(below.slice(i, i + 2), 16) * (1 - a))
      .toString(16).padStart(2, "0")).join("").toUpperCase();
  };
  for (const [name, file] of Object.entries(files)) {
    const c = themeColors(file), ed = c["editor.background"];
    const grounds = { "المحرّر": ed, "السطر الحاليّ": c["editor.lineHighlightBackground"], "التحديد": over(c["editor.selectionBackground"], ed) };
    for (const a of A.ACCENTS) {
      const border = A.customizationsFor(a[name], A.THEMES[name])["editorBracketMatch.border"];
      for (const [where, g] of Object.entries(grounds)) {
        const r = A.contrast(border, g);
        assert.ok(r >= 3, `${name} ${a.id}: إطارُ تطابق القوس ${border} فوق ${where} ${g}: ${r.toFixed(2)}:1 < 3`);
      }
    }
  }
});

// ‏[THM-01p] وباللون المخصَّص: ‏fitAccent لا يقيس التحديد، فـ‎78‎ من ‎217‎ لونًا مقيسًا كانت دون ‎3:1‎ عليه في الداكنة (أدناها ‎2.86‎).
const bracketGrounds = (t, keys) => {
  const c = { ...themeColors(`mihrab-${t}-color-theme.json`), ...keys };
  const sel = c["editor.selectionBackground"], ed = c["editor.background"];
  return [ed, c["editor.lineHighlightBackground"], A.mix(sel.slice(0, 7), ed, parseInt(sel.slice(7), 16) / 255)];
};

test("[THM-01p] إطارُ القوس بأيّ لونٍ وفوق أيّ محرّر: ‎≥3:1‎ بأصغر خطوة، وما يُرى يبقى بحرفه", () => {
  const steps = ["00", "33", "66", "99", "CC", "FF"];
  const grid = steps.flatMap((r) => steps.flatMap((g) => steps.map((b) => `#${r}${g}${b}`)));
  const editors = { dark: ["", "#000000", "#1E1E1E", "#3A1020"], light: ["", "#FFFFFF", "#E0F0FF", "#FFF8B0"] };
  for (const t of ["dark", "light"]) {
    const theme = A.THEMES[t];
    for (const editor of editors[t]) {
      const keys = editor ? A.desiredBlocks(A.DEFAULT_ID, "", A.DEFAULT_LOOK, editor)[`[${theme.label}]`] : {};
      const grounds = bracketGrounds(t, keys);
      const low = (c) => Math.min(...grounds.map((g) => A.contrast(c, g)));
      let moved = 0;
      for (const accent of grid) {
        const border = A.bracketBorderOf(accent, theme, keys), at = `${t} ${editor || "محرّر السمة"} ${accent}`;
        assert.ok(low(border) >= 3, `${at}: إطارُ القوس ${border} ‏${low(border).toFixed(2)}:1 < 3`);
        if (low(accent) >= 3) { assert.strictEqual(border, accent, `${at}: يُرى فلا يُغيَّر`); continue; }
        moved++;
        const step = Array.from({ length: 101 }, (_, i) => A.mix(theme.hoverToward, accent, i / 100)).find((c) => low(c) >= 3);
        assert.strictEqual(border, step, `${at}: ليست أصغرَ خطوة`);
      }
      assert.ok(moved > 0 && moved < grid.length, `${t} ${editor}: لا يقيس الاختبارُ الحالين`);
    }
  }
});

test("[THM-01p] إطارُ القوس في الملفّ: وحدَه يفتح، والترقيةُ تكتبه، وحالةٌ ضاعت لا تُعلِقه", () => {
  const B = "[محراب الداكنة]", K = "editorBracketMatch.border", hex = "#0066FF";
  const accent = A.fitAccent(hex, A.THEMES.dark);
  const on = (editor) => A.desiredBlocks(A.CUSTOM_ID, hex, A.DEFAULT_LOOK, editor);
  const plain = on("")[B], black = on("#1E1E1E")[B];
  assert.notStrictEqual(plain[K], accent, "المثالُ لا يحتاج تفتيحًا: اختر لونًا آخر");
  assert.deepStrictEqual({ ...plain, [K]: accent }, A.customizationsFor(accent, A.THEMES.dark), "تغيّر مع الإطار مفتاحٌ آخر");
  for (const [name, keys] of [["محرّر السمة", plain], ["محرّرٌ مخصَّص", black]]) {
    for (const g of bracketGrounds("dark", keys)) {
      assert.ok(A.contrast(keys[K], g) >= 3, `${name}: إطارُ القوس المكتوبُ ${keys[K]} فوق ${g} دون ‎3:1‎`);
    }
  }
  assert.notStrictEqual(black[K], plain[K], "المثالُ لا يفرّق بين المحرّرين: اختر لونًا آخر");
  // الترقية: ملفٌّ كتبه إصدارٌ سابقٌ بلون التمييز نفسِه.
  const old = { [B]: { ...plain, [K]: accent } };
  assert.strictEqual(A.mergeCustomizations(old, old, on("")).result[B][K], plain[K], "الترقيةُ لم تكتب الإطار");
  // وحالةٌ ضاعت: القديمُ، والمقيسُ على محرّرٍ مخصَّص، يُعرَفان لنا فيمحوهما الفيروزيّ. وما كتبه المستخدمُ يبقى.
  for (const [name, file] of [["القديم", old], ["المقيسُ على محرّرٍ مخصَّص", { [B]: black }]]) {
    const back = A.mergeCustomizations(file, A.recoverOwned(file, hex), {}).result;
    assert.ok(!(K in (back[B] || {})), `حالةٌ ضاعت: إطارُ القوس ${name} عَلِق`);
  }
  const his = { [B]: { ...plain, [K]: "#ABCDEF" } };
  assert.deepStrictEqual(A.mergeCustomizations(his, A.recoverOwned(his, hex), {}).result, { [B]: { [K]: "#ABCDEF" } },
    "حالةٌ ضاعت: مُحي إطارُ قوسٍ كتبه المستخدم");
  // وكتلتُه تُمرَّر كما كتبها: صيغةٌ لا نكتبها نحن (مختصرةٌ، أو تحديدٌ مُصمَت) لا تُسقط الاستعادة.
  for (const [k, v] of [["editor.background", "#123"], ["editor.background", "red"], ["editor.selectionBackground", "#0F7C6E"]]) {
    let owned = null;
    try { owned = A.recoverOwned({ [B]: { [K]: "#ABCDEF", [k]: v } }, hex); } catch { /* يُقال أدناه */ }
    assert.deepStrictEqual(owned, {}, `حالةٌ ضاعت: ${k} بصيغةٍ أخرى (${v}) أسقط الاستعادةَ أو أخذ إطارَ المستخدم`);
  }
  // وتحديدٌ كتبه المستخدمُ فوق محرّرٍ مخصَّص: إطارُنا قيس على تحديدنا، فيُعرَف به ويُمحى، ويبقى تحديدُه.
  const mine = { [B]: { ...black, "editor.selectionBackground": "#FFFFFF40" } };
  const left = A.mergeCustomizations(mine, A.recoverOwned(mine, hex), {}).result[B];
  assert.ok(!(K in left), "حالةٌ ضاعت: إطارُ القوس عَلِق مع تحديدٍ كتبه المستخدم");
  assert.strictEqual(left["editor.selectionBackground"], "#FFFFFF40", "مُحي تحديدٌ كتبه المستخدم");
  // والسطرُ الحاليُّ يُقاس: التحديدُ أشدُّ منه في كلّ ما نكتبه، فلا تكشفه الشبكة.
  const line = "#3A4A52", raised = A.bracketBorderOf(plain[K], A.THEMES.dark, { "editor.lineHighlightBackground": line });
  assert.ok(A.contrast(plain[K], line) < 3 && A.contrast(raised, line) >= 3, `إطارُ القوس ${raised} لا يُقاس على السطر الحاليّ`);
});

test("[AC-01] قائمةُ الإعداد في package.json هي قائمةُ الألوان، ولافتتا السمتين لافتتا الامتداد", () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, "package.json"), "utf8"));
  const prop = pkg.contributes.configuration.properties[A.SECTION + "." + A.ACCENT_KEY];
  assert.deepStrictEqual(prop.enum, A.ACCENTS.map((a) => a.id).concat(A.CUSTOM_ID));
  assert.deepStrictEqual(prop.enumItemLabels.slice(0, -1), A.ACCENTS.map((a) => a.label));
  assert.strictEqual(prop.default, A.DEFAULT_ID);
  // إعدادُ المستخدم وحدَه: قيمةٌ في مساحة العمل كانت تُخفي المعاينةَ ويرى الإلغاءُ أنْ لا شيءَ تغيّر [AC-02].
  for (const k of [A.ACCENT_KEY, A.CUSTOM_KEY, A.GLOW_KEY, A.EDITOR_KEY]) {
    assert.strictEqual(pkg.contributes.configuration.properties[A.SECTION + "." + k].scope, "application", k);
  }
  // [AC-06] لونُ المحرّر: نصٌّ فارغٌ افتراضًا (لونُ السمة) بصيغة ‎#RRGGBB‎ وحدها، ووصفٌ بلا وسمٍ داخليّ يقول متى لا يُطبَّق.
  const ed = pkg.contributes.configuration.properties[A.SECTION + "." + A.EDITOR_KEY];
  assert.deepStrictEqual([ed.type, ed.default], ["string", ""], "editorColor: النوعُ والافتراض");
  const re = new RegExp(ed.pattern);
  assert.ok(re.test("") && re.test("#3a7BD5") && !re.test("#FFF") && !re.test("3A7BD5") && !re.test("#3A7BD5FF"), "editorColor: الصيغة");
  assert.doesNotMatch(ed.markdownDescription, /\[AC-/, "editorColor: وسمٌ داخليٌّ في الوصف");
  assert.match(ed.markdownDescription, /`editor\.foreground`/, "editorColor: الوصفُ لا يقول متى لا يُطبَّق");
  // [AC-03] قوّةُ التوهّج: عددٌ صحيحٌ ‎0–100‎ افتراضُه كاملٌ — كما يقرؤها ‏lookOf.
  const glow = pkg.contributes.configuration.properties[A.SECTION + "." + A.GLOW_KEY];
  assert.deepStrictEqual([glow.type, glow.default, glow.minimum, glow.maximum], ["integer", 100, 0, 100]);
  assert.match(glow.markdownDescription, /#workbench\.modernUIFrostedGlassOpacity#/);
  // ما يراه المستخدم: لكلّ لونٍ وصفٌ عند التحويم، ولا وسمَ داخليًّا (‏[AC-01]) في النصّ — الوسمُ في ‏_comment.
  assert.strictEqual(prop.enumDescriptions.length, prop.enum.length);
  for (const d of prop.enumDescriptions) assert.ok(d.trim(), "وصفُ لونٍ فارغ");
  const custom = pkg.contributes.configuration.properties[A.SECTION + "." + A.CUSTOM_KEY];
  for (const p of [prop, custom]) assert.ok(!/\[[A-Z]{2}-\d{2}\]/.test(JSON.stringify(p)), "وسمٌ داخليٌّ يراه المستخدم");
  const themes = JSON.parse(fs.readFileSync(path.join(ROOT, "extensions", "mihrab-themes", "package.json"), "utf8")).contributes.themes;
  for (const [name, file] of [["dark", "mihrab-dark-color-theme.json"], ["light", "mihrab-light-color-theme.json"]]) {
    assert.strictEqual(themes.find((t) => t.path.endsWith(file)).label, A.THEMES[name].label, `${name}: لافتةُ السمة`);
  }
});

// ── الدمج: الأزواج، والكتلةُ التالفة، والملكيّةُ حين تضيع الحالة ──
test("[AC-01] من كتب خلفيّةً لا نكتب نصَّها ولا شريكَها — حبرٌ حُسب للونٍ آخر", () => {
  const user = { "[محراب الفاتحة]": { "statusBar.background": "#FFFFFF" } };
  const r = A.mergeCustomizations(user, {}, A.desiredBlocks("lapis", "")).result["[محراب الفاتحة]"];
  assert.strictEqual(r["statusBar.background"], "#FFFFFF");
  assert.ok(!("statusBar.foreground" in r) && !("statusBar.noFolderBackground" in r), JSON.stringify(r));
  assert.strictEqual(r["button.background"], A.ACCENTS.find((a) => a.id === "lapis").light, "وما سواه يُكتب");
  // قائمةٌ حرفيّة لا ‏A.PAIRS: زوجٌ يسقط من الوحدة كان يسقط من الاختبار معه (مُصابٌ نجا).
  const PAIRS = [
    ["button.background", "button.hoverBackground", "button.foreground"],
    ["statusBar.background", "statusBar.noFolderBackground", "statusBar.foreground"],
    ["activityBarBadge.background", "activityBarBadge.foreground"],
    ["badge.background", "badge.foreground"],
    ["list.activeSelectionBackground", "list.activeSelectionForeground"],
    ["list.inactiveSelectionBackground", "list.inactiveSelectionForeground"],
    ["editorSuggestWidget.selectedBackground", "editorSuggestWidget.selectedForeground"],
  ];
  assert.deepStrictEqual(A.PAIRS, PAIRS);
  for (const g of PAIRS) {
    assert.ok(g[0] in A.customizationsFor("#5B95E5", A.THEMES.dark), `${g[0]}: زوجٌ لا نكتب خلفيّتَه`);
    // المستخدمُ كتب الخلفيّة: لا نكتب أيًّا من شركائها، وما سواهم يُكتب.
    const out = A.mergeCustomizations({ "[محراب الداكنة]": { [g[0]]: "#FFFFFF" } }, {}, A.desiredBlocks("lapis", "")).result["[محراب الداكنة]"];
    for (const x of g.slice(1)) assert.ok(!(x in out), `${g[0]} للمستخدم فـ${x} لا يُكتب`);
    assert.strictEqual(out.focusBorder, "#5B95E5");
  }
  // ونصٌّ اختاره المستخدمُ ولا نكتبه نحن: لا نكتب خلفيّتَه.
  const sel = A.mergeCustomizations({ "[محراب الداكنة]": { "list.activeSelectionForeground": "#FFFFFF" } }, {},
    A.desiredBlocks("lapis", "")).result["[محراب الداكنة]"];
  assert.ok(!("list.activeSelectionBackground" in sel) && "list.inactiveSelectionBackground" in sel, JSON.stringify(sel));
});

test("[AC-01] كتلةُ سمةٍ تالفةٌ (ليست كائنًا) تُترك كما هي", () => {
  const r = A.mergeCustomizations({ "[محراب الداكنة]": "oops" }, {}, A.desiredBlocks("amber", "")).result;
  assert.strictEqual(r["[محراب الداكنة]"], "oops");
  assert.deepStrictEqual(A.mergeCustomizations({ "[محراب الداكنة]": [] }, {}, A.desiredBlocks("amber", "")).result["[محراب الداكنة]"], []);
  assert.strictEqual(r["[محراب الفاتحة]"].focusBorder, A.ACCENTS.find((a) => a.id === "amber").light);
});

// ما يُحفظ بعد الدمج: ما كتبناه، ومعه علامةُ حالةٍ تعرف الطبقات في كلّ كتلة سمة (‏LAYERS_KNOWN).
const known = (d) => Object.fromEntries(Object.entries(d).map(([blk, ks]) => [blk, { ...ks, [A.LAYERS_KNOWN]: true }]));

test("[AC-01] الملكيّة: قيمةٌ تساوي ما نكتبه لنا (حالةٌ ضاعت بالمزامنة) — والفيروزيُّ ينظّفها", () => {
  const d = A.desiredBlocks("amber", "");
  const again = A.mergeCustomizations(JSON.parse(JSON.stringify(d)), {}, d);
  assert.deepStrictEqual(again.owned, known(d));
  assert.deepStrictEqual(A.mergeCustomizations(again.result, again.owned, {}).result, {});
});

test("[AC-01] حالةٌ غائبةٌ كلُّها تُستعاد من الملفّ: لونٌ قديمٌ لا يعلَق عند تبديله", () => {
  const file = A.desiredBlocks("emerald", "");
  file["[محراب الداكنة]"]["editor.background"] = "#000000"; // للمستخدم
  const owned = A.recoverOwned(file, "");
  assert.ok(!("editor.background" in owned["[محراب الداكنة]"]));
  const r = A.mergeCustomizations(file, owned, A.desiredBlocks("carnelian", "")).result["[محراب الداكنة]"];
  assert.strictEqual(r.focusBorder, A.ACCENTS.find((a) => a.id === "carnelian").dark);
  assert.strictEqual(r["editor.background"], "#000000");
  const back = A.mergeCustomizations(file, A.recoverOwned(file, ""), {}).result;
  assert.deepStrictEqual(back, { "[محراب الداكنة]": { "editor.background": "#000000" } });
  // مفتاحٌ من مفاتيحنا عدّله المستخدمُ بعدنا: له، لا يُستعاد ولا يُحذف.
  const edited = A.desiredBlocks("emerald", "");
  edited["[محراب الداكنة]"]["badge.background"] = "#ABCDEF";
  assert.ok(!("badge.background" in A.recoverOwned(edited, "")["[محراب الداكنة]"]));
  assert.deepStrictEqual(A.mergeCustomizations(edited, A.recoverOwned(edited, ""), {}).result,
    { "[محراب الداكنة]": { "badge.background": "#ABCDEF" } });
  // ولونٌ مخصَّصٌ مطبَّقٌ ثمّ ضاعت الحالة: يُستعاد باللون المخصَّص الحاليّ فينظّفه الفيروزيّ.
  const custom = A.desiredBlocks(A.CUSTOM_ID, "#123456");
  assert.deepStrictEqual(A.mergeCustomizations(custom, A.recoverOwned(custom, "#123456"), {}).result, {});
});

// ── الربطُ بالمحرّر: كائنُ vscode مزيّف ──
// كتاباتٌ معلَّقةٌ في كلّ مضيفٍ مزيَّف — ‏settle ينتظر خلوَّها.
let inflight = 0;
function fakeVscode(initial, opts = {}) {
  const cfg = { "mihrab.appearance.accentColor": "teal", "mihrab.appearance.customAccentColor": "", ...initial };
  const listeners = [], infos = [], commands = {}, panels = [];
  const fire = (key) => listeners.forEach((l) => l({ affectsConfiguration: (s) => [].concat(key).some((x) => x === s || x.startsWith(s + ".")) }));
  let writes = 0;
  const vs = {
    ConfigurationTarget: { Global: 1 },
    ViewColumn: { Active: -1 },
    workspace: {
      getConfiguration: (sec) => ({
        get: (k, d) => {
          const ws = (opts.workspace || {})[sec + "." + k];
          const g = (sec + "." + k) in cfg ? cfg[sec + "." + k] : d;
          return ws && typeof ws === "object" ? { ...(g || {}), ...ws } : g;
        },
        // ‏[T1173] للمسجَّل افتراضٌ في inspect، وبه تعرفه الأداة.
        inspect: (k) => ({ globalValue: cfg[sec + "." + k], workspaceValue: (opts.workspace || {})[sec + "." + k],
          defaultValue: { ...(opts.noGlass ? {} : { modernUIFrostedGlass: true, modernUIFrostedGlassOpacity: 80 }), glowStrength: 100 }[k] }),
        update: async (k, v) => {
          if (opts.noGlass && v !== undefined && k.startsWith("modernUIFrostedGlass")) throw new Error(`${sec}.${k} is not a registered configuration.`);
          inflight++;
          try { await new Promise((r) => setTimeout(r, opts.writeDelay || 5)); } finally { inflight--; }
          if (sec === "workbench" && opts.beforeWrite) opts.beforeWrite();
          if (v === undefined) delete cfg[sec + "." + k]; else cfg[sec + "." + k] = v;
          if (sec === "workbench" && opts.onWrite) opts.onWrite(++writes, cfg);
          fire(sec + "." + k);
        },
      }),
      onDidChangeConfiguration: (l) => { listeners.push(l); return { dispose() {} }; },
    },
    commands: { registerCommand: (id, fn) => { commands[id] = fn; return { dispose() {} }; } },
    window: {
      showInformationMessage: async (m, ...buttons) => {
        infos.push(m);
        return buttons.length && opts.answer ? opts.answer(m, buttons) : undefined;
      },
      showErrorMessage: (m) => { infos.push("خطأ: " + m); },
      showInputBox: async () => opts.input,
      createQuickPick: () => opts.quickPick,
      activeColorTheme: { kind: opts.themeKind || 2 },
      // لوحةُ ويبٍ مزيَّفة: ‏send يرسل رسالةً كأنّها من الصفحة وينتظر طابورَ الامتداد.
      createWebviewPanel: () => {
        const on = { msg: [], dispose: [] };
        const panel = {
          posted: [], disposed: false,
          webview: { html: "", postMessage: async (m) => { panel.posted.push(m); return true; },
            onDidReceiveMessage: (fn) => { on.msg.push(fn); return { dispose() {} }; } },
          onDidDispose: (fn) => { on.dispose.push(fn); return { dispose() {} }; },
          dispose: () => { if (!panel.disposed) { panel.disposed = true; on.dispose.forEach((fn) => fn()); } },
          reveal: () => { panel.revealed = (panel.revealed || 0) + 1; },
          // رسالةُ الصفحة تحمل المظهرَ دائمًا (‏[AC-03/04]): ما لم يذكره الاختبارُ فالمظهرُ الافتراضيّ.
          send: async (m) => { await Promise.all(on.msg.map((fn) => fn(m && ["preview", "preset", "accept"].includes(m.type) && !("look" in m)
            ? { ...m, look: { frosted: true, opacity: 80, glow: 100 } } : m))); },
        };
        panels.push(panel);
        return panel;
      },
    },
  };
  const store = {};
  const synced = [];
  const context = { globalState: { get: (k) => store[k], update: async (k, v) => { store[k] = v; },
    setKeysForSync: (keys) => synced.push(...keys) } };
  return { vs, cfg, fire, context, infos, commands, store, synced, panels };
}
// تنتظر ألّا تبقى كتابةٌ معلَّقة، لا مهلةً ثابتةً وحدها: تحت حِمل الجهاز تطول سلسلةُ الكتابات (كلٌّ منها مؤقِّت)،
// وما بينها متزامنٌ أو وعود — فلا يخلو العدّادُ إلّا وقد فرغ الطابور.
const settle = async () => {
  await new Promise((r) => setTimeout(r, 300));
  for (let quiet = 0, i = 0; quiet < 3 && i < 500; i++) {
    await new Promise((r) => setTimeout(r, 20));
    quiet = inflight ? 0 : quiet + 1;
  }
};
const dark = (f) => (f.cfg["workbench.colorCustomizations"] || {})["[محراب الداكنة]"];

test("[AC-01] التفعيل: الإقلاعُ يطبّق، وتغييرُ اللون المخصَّص يُعاد تطبيقُه، والفيروزيُّ ينظّف", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" });
  A.activateAccent(f.vs, f.context);
  await settle();
  assert.strictEqual(dark(f).focusBorder, "#BE8F3F");
  assert.deepStrictEqual(f.synced, ["mihrab.accent.owned"], "الملكيّةُ تُزامَن مع الإعدادات");
  f.cfg["mihrab.appearance.accentColor"] = "custom"; f.cfg["mihrab.appearance.customAccentColor"] = "#3770B8";
  f.fire("mihrab.appearance.accentColor"); await settle();
  assert.strictEqual(dark(f).focusBorder, "#5B89C4");
  f.cfg["mihrab.appearance.customAccentColor"] = "#9E84DB"; f.fire("mihrab.appearance.customAccentColor"); await settle();
  // قيمٌ حرفيّة لا ‏fitAccent: ذاكرةٌ بُذرت بناتج اللون السابق كانت ستُخضِر الطرفين معًا.
  assert.strictEqual(dark(f).focusBorder, "#9E84DB");
  assert.strictEqual(f.cfg["workbench.colorCustomizations"]["[محراب الفاتحة]"].focusBorder, "#7663A4");
  assert.deepStrictEqual(f.store["mihrab.accent.fit"], { hex: "#9E84DB", dark: "#9E84DB", light: "#7663A4" });
  f.cfg["mihrab.appearance.accentColor"] = "teal"; f.fire("mihrab.appearance.accentColor"); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined);
});

// ── [THM-01q] إشعارُ محو لون محرّرٍ لم نكتبه ──
const stampFile = (dark, light = "") => A.desiredBlocks("teal", "", undefined, { dark, light });
const INK = "#131A2B", PLUM = "#28151D", ICE = "#E5F3FF"; // ألوانٌ مقرَّبةٌ أصلًا كما نكتبها: ما يُمحى يعود حرفًا

test("[THM-01q] لونُ محرّرٍ منسوخٌ بلا إعداده: يُمحى ويُقال مرّة، وزرُّه يعيده في إعداده", async () => {
  for (const [name, state] of [["بلا حالة", undefined], ["بحالةٍ لا تملكه", {}]]) {
    const file = stampFile(INK);
    const f = fakeVscode({ "workbench.colorCustomizations": file }, { answer: (m, b) => b[0] });
    if (state) f.store["mihrab.accent.owned"] = state;
    A.activateAccent(f.vs, f.context); await settle();
    assert.deepStrictEqual(f.infos, [A.ERASED_COPY.one(INK, "محراب الداكنة")], `${name}: الإشعار`);
    assert.strictEqual(f.cfg["mihrab.appearance.editorColorDark"], INK, `${name}: الزرُّ لم يحفظ اللون`);
    assert.ok(!f.cfg["mihrab.appearance.editorColorLight"], `${name}: كُتب إعدادُ السمة الأخرى`);
    assert.deepStrictEqual(f.cfg["workbench.colorCustomizations"], file, `${name}: لم يعد اللون`);
  }
  // والإغلاقُ بلا زرّ: يبقى محذوفًا، ولا يُقال للّون نفسِه ثانيةً، ويُقال للونٍ آخر.
  const g = fakeVscode({ "workbench.colorCustomizations": stampFile(INK) });
  A.activateAccent(g.vs, g.context); await settle();
  assert.ok(!g.cfg["mihrab.appearance.editorColorDark"], "أُغلق الإشعارُ فكُتب الإعداد");
  assert.strictEqual(g.cfg["workbench.colorCustomizations"], undefined);
  for (const [hex, n] of [[INK, 1], [PLUM, 2], [INK, 2]]) {
    g.cfg["workbench.colorCustomizations"] = stampFile(hex);
    A.activateAccent(g.vs, g.context); await settle();
    assert.strictEqual(g.infos.length, n, `${hex}: مرّةً لكلّ لون`);
  }
});

test("[THM-01q] اللونان معًا في إشعارٍ واحد، وما اختاره المستخدمُ وهو ظاهرٌ لا يُكتب فوقه", async () => {
  const [d, l] = [INK, ICE];
  const f = fakeVscode({ "workbench.colorCustomizations": stampFile(d, l) }, { answer: (m, b) => b[0] });
  A.activateAccent(f.vs, f.context); await settle();
  assert.deepStrictEqual(f.infos, [A.ERASED_COPY.both(d, l)]);
  assert.deepStrictEqual([f.cfg["mihrab.appearance.editorColorDark"], f.cfg["mihrab.appearance.editorColorLight"]], [d, l], "الزرُّ لم يحفظ اللونين");
  const g = fakeVscode({ "workbench.colorCustomizations": stampFile(d, l) },
    { answer: (m, b) => { g.cfg["mihrab.appearance.editorColorDark"] = "#102030"; return b[0]; } });
  A.activateAccent(g.vs, g.context); await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.editorColorDark"], "#102030", "كُتب فوق لونٍ اختاره والإشعارُ ظاهر");
  assert.strictEqual(g.cfg["mihrab.appearance.editorColorLight"], l);
  // وكتابةٌ فشلت أوّلَ مرّة (‏settings.json فيه تعديلٌ لم يُحفظ): لا إشعارَ ما لم يُمحَ شيء، ثمّ يُقال حين يُمحى، مرّة.
  let locked = true;
  const y = fakeVscode({ "workbench.colorCustomizations": stampFile(d) }, { beforeWrite: () => { if (locked) throw new Error("الملفُّ غيرُ محفوظ"); } });
  const err = console.error; console.error = () => {};
  try { A.activateAccent(y.vs, y.context); await settle(); } finally { console.error = err; }
  assert.deepStrictEqual([y.infos, y.cfg["workbench.colorCustomizations"]], [[], stampFile(d)], "قيل أُزيل ولم يُزَل");
  locked = false;
  A.activateAccent(y.vs, y.context); await settle();
  assert.deepStrictEqual(y.infos, [A.ERASED_COPY.one(d, "محراب الداكنة")], "فشلت الكتابةُ ثمّ نجحت: أُزيل اللونُ بصمت");
  assert.strictEqual(y.cfg["workbench.colorCustomizations"], undefined);
  assert.strictEqual(y.store["mihrab.editor.erasedPending"], undefined, "بقي المعلَّقُ بعد أن قيل");
  // وفشلُ الحفظ يُقال.
  const x = fakeVscode({ "workbench.colorCustomizations": stampFile(d) }, { answer: (m, b) => b[0] });
  const real = x.vs.workspace.getConfiguration;
  x.vs.workspace.getConfiguration = (sec) => ({ ...real(sec), ...(sec === A.SECTION ? { update: async () => { throw new Error("ملفٌّ تالف"); } } : {}) });
  A.activateAccent(x.vs, x.context); await settle();
  assert.deepStrictEqual(x.infos, [A.ERASED_COPY.one(d, "محراب الداكنة"), "خطأ: " + A.ERASED_COPY.failed("ملفٌّ تالف")], "فشل الحفظُ بصمت");
});

test("[THM-01q] والإشعارُ ظاهر: لونُ التطبيق يُطبَّق ولا يعود الإشعار، والفاتحةُ وحدها تُسمّى باسمها", async () => {
  const f = fakeVscode({ "workbench.colorCustomizations": stampFile(INK) }, { answer: () => new Promise(() => {}) });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.infos.length, 1);
  f.cfg["workbench.colorCustomizations"] = stampFile(INK);
  f.cfg["mihrab.appearance.accentColor"] = "amber"; f.fire("mihrab.appearance.accentColor"); await settle();
  assert.ok((dark(f) || {}).focusBorder, "وقف الطابورُ على الإشعار");
  assert.strictEqual(f.infos.length, 1, "أُعيد الإشعارُ وهو ظاهر");
  // وقيلت الداكنةُ من قبل: الجديدةُ الفاتحةُ وحدها.
  const g = fakeVscode({ "workbench.colorCustomizations": stampFile(INK) });
  A.activateAccent(g.vs, g.context); await settle();
  g.cfg["workbench.colorCustomizations"] = stampFile(INK, ICE);
  A.activateAccent(g.vs, g.context); await settle();
  assert.deepStrictEqual(g.infos.slice(1), [A.ERASED_COPY.one(ICE, "محراب الفاتحة")], "الفاتحةُ وحدها");
});

test("[THM-01q] لا إشعارَ لمن اختار لونه في محراب: أرجعه للسمة، أو غيّره هنا أو على جهازٍ آخر", async () => {
  const D = "mihrab.appearance.editorColorDark", old = INK, now = PLUM;
  const owned = Object.fromEntries(Object.entries(stampFile(old)).map(([b, ks]) => [b, { ...ks, [A.LAYERS_KNOWN]: true }]));
  for (const [name, cfg, state] of [
    ["أرجعه للسمة", {}, owned],
    ["أرجعه للسمة وحالتُه من 1.143 بلا علامة الطبقات", {}, stampFile(old)],
    ["أرجعه للسمة وحالتُه من كتابةٍ لم تكتمل", {}, { "[محراب الداكنة]": { ...stampFile(old)["[محراب الداكنة]"], "editor.background": [now, old] } }],
    ["غيّره هنا", { [D]: now }, owned],
    ["غيّره على جهازٍ آخر والحالةُ لا تعرفه", { [D]: now }, {}],
    ["غيّره بالإعداد القديم", { "mihrab.appearance.editorColor": now }, {}],
    ["لم يغيّره", { [D]: old }, undefined],
  ]) {
    const f = fakeVscode({ ...cfg, "workbench.colorCustomizations": stampFile(old) });
    if (state) f.store["mihrab.accent.owned"] = state;
    A.activateAccent(f.vs, f.context); await settle();
    assert.deepStrictEqual(f.infos, [], `${name}: ظهر إشعار`);
  }
  // ومن يمنع لونَنا بمفتاحٍ كتبه أعلى الملفّ: الزرُّ لا يعيده، فلا يُعرض.
  const b = fakeVscode({ "workbench.colorCustomizations": { ...stampFile(old), "editor.background": "#000000" } });
  A.activateAccent(b.vs, b.context); await settle();
  assert.deepStrictEqual(b.infos, [], "لونٌ يمنعه ما كتبه المستخدم: عُرض زرٌّ لا يعيده");
  // ومزامنةٌ أتت بالإعداد بين المحو والإشعار: لا إشعار.
  const late = fakeVscode({ "workbench.colorCustomizations": stampFile(old) }, { onWrite: (n, cfg) => { cfg[D] = now; } });
  A.activateAccent(late.vs, late.context); await settle();
  assert.deepStrictEqual(late.infos, [], "وصل الإعدادُ قبل الإشعار: ظهر إشعار");
  // ومحرّرٌ كتبه المستخدمُ بصيغته هو لا يُمحى أصلًا.
  const his = { "[محراب الداكنة]": { "editor.background": old } };
  const g = fakeVscode({ "workbench.colorCustomizations": his });
  A.activateAccent(g.vs, g.context); await settle();
  assert.deepStrictEqual([g.infos, g.cfg["workbench.colorCustomizations"]], [[], his]);
});

// ── [AC-06] لونُ المحرّر ──

test("[AC-06] ألوانُ الكود وأرقامُ الأسطر والسطرُ الحاليّ في الوحدة تطابق ملفّاتِ السمات", () => {
  for (const [name, file] of [["dark", "mihrab-dark-color-theme.json"], ["light", "mihrab-light-color-theme.json"]]) {
    const j = JSON.parse(fs.readFileSync(path.join(ROOT, "extensions", "mihrab-themes", "themes", file), "utf8"));
    const t = A.THEMES[name];
    const tokens = j.tokenColors.map((x) => x.settings && x.settings.foreground).filter(Boolean).map((v) => v.slice(0, 7).toUpperCase());
    const semantic = Object.values(j.semanticTokenColors || {}).map((v) => (typeof v === "string" ? v : v.foreground)).filter(Boolean)
      .map((v) => v.slice(0, 7).toUpperCase());
    const want = [...new Set([j.colors["editor.foreground"], ...tokens, ...semantic])].sort();
    assert.deepStrictEqual([...t.code].sort(), want, `${name}: ألوانُ الكود`);
    assert.deepStrictEqual(t.lineNumbers, [j.colors["editorLineNumber.foreground"], j.colors["editorLineNumber.activeForeground"]]);
    assert.strictEqual(t.lineHighlight, j.colors["editor.lineHighlightBackground"]);
    // ‏[THM-01c-4] والنتيجةُ الحاليّةُ وإطارُها: يُقاس عليهما شريطا السطر.
    assert.deepStrictEqual(t.findMatch, [j.colors["editor.findMatchBackground"], j.colors["editor.findMatchBorder"]], `${name}: النتيجةُ الحاليّة`);
    // ونصُّ التبويب النشط وألوانُ الأقواس من السمة ‏[THM-01n].
    assert.deepStrictEqual(t.onEditor, ["tab.activeForeground", ...[1, 2, 3].map((i) => `editorBracketHighlight.foreground${i}`),
      "editorBracketHighlight.unexpectedBracket.foreground"].map((k) => j.colors[k]), `${name}: نصُّ التبويب وألوانُ الأقواس`);
    // وطرفُ التقريب بنوع السمة: يغمق في الداكنة ويفتح في الفاتحة.
    assert.strictEqual(t.editorToward, { dark: "#000000", light: "#FFFFFF" }[j.type], `${name}: طرفُ التقريب`);
    // والطرفيّةُ بلون المحرّر حرفًا في السمة — فتتبعه.
    assert.strictEqual(j.colors["terminal.background"], t.editor, `${name}: الطرفيّة`);
    // والسمةُ نفسُها تجتاز ما نفرضه على لون المستخدم — وإلّا لم يكن لونٌ يُقرَّب إليه.
    assert.ok(A.editorReadable(t.editor, t), `${name}: محرّرُ السمة لا يجتاز`);
    assert.strictEqual(A.lineHighlightOf(t.editor, t), t.lineHighlight);
    // ‏[THM-01b] وطبقاتُ التحديد والبحث كما في السمة، وتحديدُ الطرفيّة تحديدُ المحرّر حرفًا (فيُكتب معه).
    assert.deepStrictEqual(t.layers, A.LAYER_KEYS.map((k) => j.colors[k]), `${name}: طبقاتُ التحديد والبحث`);
    assert.strictEqual(j.colors[A.TERMINAL_SELECTION], j.colors["editor.selectionBackground"], `${name}: تحديدُ الطرفيّة`);
    // ‏[THM-01c] وشريطا السطر لونُ السمة إن كتبتهما، وإلّا لونُ المنبع من ملفّ البيانات (يطابقه حارسُ L0 بالمنبع).
    // (‏[THM-01c-2] والسمتان تكتبانهما وجوبًا — ‏REQUIRED في حارس L0 — فالرجوعُ احتياطٌ لا يُبلَغ.)
    assert.deepStrictEqual(t.bands, BANDS(name), `${name}: شريطا السطر`);
  }
});

test("[AC-06] لونُ المحرّر يُقرَّب بأصغر خطوةٍ إلى ما تُقرأ عليه ألوانُ الكود كلُّها، ولونُ السمة لا يُكتب", () => {
  for (const [name, t] of Object.entries(A.THEMES)) {
    assert.strictEqual(A.fitEditor("زرقاء", t), null);
    assert.strictEqual(A.fitEditor(t.editor.toLowerCase(), t), t.editor, `${name}: لونُ السمة لم يبقَ كما هو`);
    assert.deepStrictEqual(A.editorCustomizations("", t), {}, "فارغٌ = لونُ السمة");
    assert.deepStrictEqual(A.editorCustomizations(t.editor, t), {}, "لونُ السمة نفسُه لا يُكتب");
    for (const hex of ["#FFFFFF", "#000000", "#3A7BD5", "#C04080", "#14202A", "#FBF6EA", "#7F7F7F"]) {
      const c = A.fitEditor(hex, t);
      assert.ok(A.editorReadable(c, t), `${name} ${hex} → ${c}: لا يُقرأ`);
      // ويُقاس هنا بمعزلٍ عن ‏editorReadable: الكودُ وأرقامُ الأسطر فوق المحرّر وفوق سطره الحاليّ، لا أسوأ من السمة ولا دون الحدّ.
      for (const [g, g0] of [[c, t.editor], [A.lineHighlightOf(c, t), t.lineHighlight]]) {
        for (const x of t.code) assert.ok(A.contrast(x, g) >= Math.min(4.5, A.contrast(x, g0)), `${name} ${hex}: الكودُ ${x} على ${g}`);
        for (const x of t.lineNumbers) assert.ok(A.contrast(x, g) >= Math.min(3, A.contrast(x, g0)), `${name} ${hex}: رقمُ السطر ${x} على ${g}`);
      }
      // أصغرُ خطوة: ‏c على أحد الطريقين (نحو طرف السمة أو نحو محرّرها) بخطوة ‏k، ولا مقروءَ قبلها على أيٍّ منهما.
      const lines = [t.editorToward, t.editor];
      const k = [...Array(101).keys()].find((i) => lines.some((to) => A.mix(to, hex, i / 100) === c));
      assert.ok(k !== undefined, `${name} ${hex} → ${c}: ليس على أيّ طريق`);
      for (let j = 0; j < k; j++) {
        for (const to of lines) assert.ok(!A.editorReadable(A.mix(to, hex, j / 100), t), `${name} ${hex}: قُرِّب أكثرَ ممّا يلزم (${k}% وفي ${j}% مقروء)`);
      }
    }
  }
  // السطرُ الحاليُّ بقيمٍ حرفيّة لا بالدالّة نفسِها (مراجعةُ الاختبارات): فرقُ السمة قناةً قناة — الداكنة ‏+7/+10/+10،
  // والفاتحة ‏−9/−11/−18 — ومقصورًا على ‎0–255‎.
  assert.strictEqual(A.lineHighlightOf("#101A2C", A.THEMES.dark), "#172436", "السطرُ الحاليُّ في الداكنة");
  assert.strictEqual(A.lineHighlightOf("#FBF6EA", A.THEMES.light), "#F2EBD8", "السطرُ الحاليُّ في الفاتحة");
  assert.strictEqual(A.lineHighlightOf("#FFFF00", A.THEMES.light), "#F6F400", "السطرُ الحاليُّ لا يُقصَر");
  assert.strictEqual(A.lineHighlightOf("#000000", A.THEMES.dark), "#070A0A");
  // والتعادل: الطريقان مقروءان في الخطوة نفسِها فيغلب طرفُ السمة (يبقى اللون) — ‎#2D0055‎ في الداكنة و‎#AAFFFF‎ في الفاتحة،
  // كلاهما لا يُقرأ كما هو ويُقرأ بعد خطوتين على الطريقين.
  assert.strictEqual(A.fitEditor("#2D0055", A.THEMES.dark), "#2C0053", "التعادلُ لم يذهب لطرف السمة");
  assert.strictEqual(A.fitEditor("#AAFFFF", A.THEMES.light), "#ACFFFF", "التعادلُ لم يذهب لطرف السمة");
  // لونٌ مقروءٌ كما هو يبقى كما هو.
  assert.strictEqual(A.fitEditor("#101A2C", A.THEMES.dark), "#101A2C");
  assert.strictEqual(A.fitEditor("#FBF6EA", A.THEMES.light), "#FBF6EA");
  // ويبقى اللون: الأزرقُ كحليٌّ في الداكنة وأزرقُ شاحبٌ في الفاتحة — لا يعود إلى محرّر السمة الفيروزيّ (مراجعتي:
  // بالطريق الواحد نحو محرّر السمة عاد ‎#14202A‎ إليه كلَّه، فبدا الإعدادُ لا يفعل شيئًا).
  const blue = { dark: A.fitEditor("#3A7BD5", A.THEMES.dark), light: A.fitEditor("#3A7BD5", A.THEMES.light) };
  for (const [n, c] of Object.entries(blue)) {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
    assert.ok(b > r && b > g, `${n}: الأزرقُ صار ${c}`);
  }
  assert.notStrictEqual(A.fitEditor("#14202A", A.THEMES.dark), A.THEMES.dark.editor);
  // والأبيضُ في الداكنة يُسحب إلى محرّرٍ داكن، والأسودُ في الفاتحة إلى فاتح — كلٌّ بسمته.
  assert.ok(A.contrast(A.fitEditor("#FFFFFF", A.THEMES.dark), "#000000") < 3, "الأبيضُ في الداكنة بقي فاتحًا");
  assert.ok(A.contrast(A.fitEditor("#000000", A.THEMES.light), "#FFFFFF") < 3, "الأسودُ في الفاتحة بقي داكنًا");
});

test("[AC-06] حدودُ المقروء كلٌّ بمفرده: الكودُ ‎4.5:1‎ وأرقامُ الأسطر ‎3:1‎، ولا أسوأَ من السمة", () => {
  // في سمتَينا يغطّي كلُّ قيدٍ الآخرَ (لا لونَ يرسب في أحدهما وحده) — فيُقاس كلٌّ بسمةٍ مصطنعةٍ فيها هو وحده.
  const base = { editor: "#FFFFFF", lineHighlight: "#FFFFFF", code: [], lineNumbers: [], onEditor: [] };
  const grey = (v) => "#" + v.toString(16).padStart(2, "0").repeat(3).toUpperCase();
  // أفتحُ رماديٍّ يبلغ النصُّ الأسودُ عليه التباينَ المطلوب.
  const at = (ratio) => grey([...Array(256).keys()].reverse().find((v) => A.contrast("#000000", grey(v)) < ratio) + 1);
  const code = { ...base, code: ["#000000"] }, nums = { ...base, lineNumbers: ["#000000"] };
  assert.ok(A.editorReadable(at(4.5), code) && !A.editorReadable(at(4.4), code), "الكودُ ليس بحدّ ‎4.5:1‎");
  assert.ok(A.editorReadable(at(3), nums) && !A.editorReadable(at(2.9), nums), "أرقامُ الأسطر ليست بحدّ ‎3:1‎");
  // و«لا أسوأَ من السمة»: سمةٌ نصُّها ‎4:1‎ على محرّرها يُقبل فيها ما يبلغ ‎4:1‎ ولا يُقبل ما دونه.
  const weak = { ...code, editor: at(4), lineHighlight: at(4) };
  assert.ok(A.editorReadable(at(4), weak) && !A.editorReadable(at(3.9), weak), "الحدُّ في سمةٍ دونه ليس حدَّها");
  // وكلُّ لونٍ في القائمة لا أوّلُها: الراسبُ آخرُها (‏#999999 لا يُقرأ على الرماديّ، والأسودُ يُقرأ).
  const ground = at(4.5);
  assert.ok(!A.editorReadable(ground, { ...base, code: ["#000000", "#000000", "#000000", "#999999"] }), "الكودُ: لونٌ في آخر القائمة لم يُقَس");
  assert.ok(!A.editorReadable(ground, { ...base, lineNumbers: ["#000000", "#999999"] }), "أرقامُ الأسطر: لونٌ في آخر القائمة لم يُقَس");
  assert.ok(!A.editorReadable(ground, { ...base, onEditor: ["#000000", "#999999"] }), "ما فوق المحرّر (التبويبُ والأقواس) لم يُقَس");
});

test("[AC-06] لونُ المحرّر يُكتب في كتلتَي السمتين مع الفيروزيّ أيضًا، ويُمحى بلونِ السمة", () => {
  const blocks = A.desiredBlocks("teal", "", undefined, "#101A2C");
  const dark = blocks["[محراب الداكنة]"] || {};
  assert.deepStrictEqual(Object.keys(dark).sort(), ["editor.background", "editor.lineHighlightBackground", "tab.activeBackground", "terminal.background",
    ...A.LAYER_KEYS, ...A.BAND_KEYS, A.TERMINAL_SELECTION].sort(), "مفاتيحُ المحرّر مع الفيروزيّ");
  // ‏[THM-01b] لا كتلةَ غيرُ كتلتَي سِمتَي محراب: سِمتا التباين العالي لهما ألوانُهما.
  assert.deepStrictEqual(Object.keys(blocks).sort(), ["[محراب الداكنة]", "[محراب الفاتحة]"]);
  assert.strictEqual(dark["editor.background"], "#101A2C");
  assert.strictEqual(dark["tab.activeBackground"], "#101A2C", "التبويبُ النشطُ يلتحم بالمحرّر");
  assert.strictEqual(dark["editor.lineHighlightBackground"], "#172436");
  assert.strictEqual(dark["terminal.background"], "#101A2C", "الطرفيّةُ لا تتبع المحرّر");
  // والفاتحةُ بما يُقرأ فيها هي: الكحليُّ يفتح فيها إلى أزرقَ شاحب — لكلّ سمةٍ لونُها المقرَّب.
  const light = blocks["[محراب الفاتحة]"];
  assert.strictEqual(light["editor.background"], A.fitEditor("#101A2C", A.THEMES.light));
  assert.notStrictEqual(light["editor.background"], A.THEMES.light.editor);
  assert.ok(A.editorReadable(light["editor.background"], A.THEMES.light));
  // ومع لون تطبيقٍ آخر: المفاتيحُ معًا في الكتلة نفسِها.
  assert.strictEqual(A.desiredBlocks("amber", "", undefined, "#101A2C")["[محراب الداكنة]"]["editor.background"], "#101A2C");
  // والإزالة: ما كتبناه يُمحى ولا يبقى شيء.
  const first = A.mergeCustomizations({}, {}, blocks);
  const back = A.mergeCustomizations(first.result, first.owned, A.desiredBlocks("teal", ""));
  assert.deepStrictEqual(back.result, {});
});

test("[AC-06] الحمايةُ في اتّجاهٍ واحد: نصُّ المحرّر يمنع الكلَّ، وخلفيّتُه توابعَها، وتابعٌ كتبه المستخدمُ يبقى له وحدَه", () => {
  const want = A.desiredBlocks("teal", "", undefined, "#101A2C");
  const darkOf = (user) => A.mergeCustomizations(user, {}, want).result["[محراب الداكنة]"] || {};
  // نصُّ المحرّر: لا شيءَ تحته — في كتلة السمة، وأعلى الملفّ (يسري في كلّ السمات).
  assert.deepStrictEqual(darkOf({ "[محراب الداكنة]": { "editor.foreground": "#777777" } }), { "editor.foreground": "#777777" }, "كُتبت خلفيّةٌ تحت نصّ المستخدم");
  const top = A.mergeCustomizations({ "editor.foreground": "#1A1A1A" }, {}, want).result;
  assert.ok(!("[محراب الداكنة]" in top) && !("[محراب الفاتحة]" in top), "كُتبت خلفيّةٌ تحت نصٍّ كتبه المستخدمُ أعلى الملفّ");
  // خلفيّةُ المحرّر: تبقى له، ولا تُكتب توابعُها.
  assert.deepStrictEqual(darkOf({ "[محراب الداكنة]": { "editor.background": "#000000" } }), { "editor.background": "#000000" }, "كُتبت توابعُ خلفيّةٍ كتبها المستخدم");
  // تابعٌ كتبه المستخدم (التبويب): يبقى له، والمحرّرُ يُكتب — لا يُبطَل الإعدادُ بصمت (مراجعةُ الشيفرة).
  const tab = darkOf({ "[محراب الداكنة]": { "tab.activeBackground": "#000000" } });
  assert.strictEqual(tab["editor.background"], "#101A2C", "تبويبُ المستخدم أبطل لونَ المحرّر");
  assert.strictEqual(tab["tab.activeBackground"], "#000000");
  // والطرفيّةُ لا تُكتب تحت نصٍّ كتبه لها.
  const term = darkOf({ "[محراب الداكنة]": { "terminal.foreground": "#777777" } });
  assert.ok(!("terminal.background" in term) && term["editor.background"] === "#101A2C", "كُتبت طرفيّةٌ تحت نصّ المستخدم");
  // وبلا شيءٍ من المستخدم يُكتب كلُّه.
  assert.strictEqual(darkOf({})["editor.background"], "#101A2C");
});

// ── [THM-01b] طبقاتُ التحديد والبحث فوق لون المحرّر ──

// المحرّراتُ التي يُقاس عليها: الألوانُ الجاهزة، والأسودُ والأبيض، وشبكةٌ من الدرجات والفتحات — كلٌّ مُقرَّبًا (‏fitEditor).
const EDITOR_SAMPLES = (() => {
  const grid = [];
  const toH = (c) => "#" + c.map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("").toUpperCase();
  for (let h = 0; h < 360; h += 20) {
    for (const l of [0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95]) {
      for (const sat of [0.3, 1]) {
        const c = (1 - Math.abs(2 * l - 1)) * sat, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = l - c / 2;
        const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
        grid.push(toH([r + m, g + m, b + m]));
      }
    }
  }
  // و‏#440011 و‏#BB1111 (يُغمَّق بالتقريب): أحمران تُخفَّف فيهما الطبقات. والسطرُ الحاليّ لا يقيّد طبقةً اليوم
  // (‏layersFor بلا تراكبات السطر يعطي الناتجَ نفسَه على نحو ‎5500‎ محرّر — مراجعةُ الاختبارات).
  return [...A.ACCENTS.flatMap((a) => [a.dark, a.light]), "#000000", "#FFFFFF", "#3A7BD5", "#101A2C", "#440011", "#BB1111", ...grid];
})();
const overlay = (v, g) => A.mix(v.slice(0, 7), g, parseInt(v.slice(7), 16) / 255);
const OTH = "editor.findMatchHighlightBackground";
// ‏[THM-01d] التراكباتُ من ملفّ البيانات الذي يقرؤه حارسُ السمتين — لا نسخةٌ من الوحدة: كلُّ موضعٍ قائمةُ بدائل، و"line"
// السطرُ الحاليّ (مُصمَت). وكلُّ طبقةٍ وحدَها فوق المحرّر، وفوق السطر ما يُرسَم عليه (تظليلُ الكلمة وبقيّةُ النتائج).
const STACKS_DATA = JSON.parse(fs.readFileSync(path.join(ROOT, "tests", "static", "editor_layer_stacks.json"), "utf8"));
const STACKS = STACKS_DATA.stacks;
// ‏[THM-01c] شريطا السطر بترتيب ‏A.BAND_KEYS: من السمة إن كتبتهما، وإلّا لونُ المنبع في ملفّ البيانات — ويطابقهما ‏THEMES.bands.
// (‏[THM-01c-2] والسمتان تكتبانهما وجوبًا، فالرجوعُ احتياطٌ لا يُبلَغ.)
function BANDS(name) {
  const c = themeColors(`mihrab-${name}-color-theme.json`);
  return A.BAND_KEYS.map((k) => (k in c ? c[k] : STACKS_DATA.upstream[k][name]).toUpperCase());
}
// وهامشُ كلّ تراكبٍ لكلّ سمةٍ من الملفّ نفسِه (‏measured − floor: ‎0.1‎، و‎0.05‎ لأضيقها)؛ وللطبقة وحدَها وفوق السطر الحاليّ ‎0.1‎.
const PAINTS = (name) => [...A.LAYER_KEYS.map((k) => [k]),
  ...A.LAYER_KEYS.filter((k) => k.startsWith("editor.wordHighlight") || k === OTH).map((k) => ["line", k])]
  .map((keys) => ({ keys, margin: 0.1 }))
  .concat(STACKS.flatMap((s) => s.layers.reduce((acc, alts) => acc.flatMap((x) => alts.map((k) => [...x, k])), [[]])
    .map((keys) => ({ keys, margin: +(s.measured[name] - s.floor[name]).toFixed(2) }))));
// ‏`L` طبقاتُ الأداة وشريطاها ‏[THM-01c-3]. و‏hasBand: تراكبٌ فيه أحدُ الشريطين.
const ground = (L, s, ed, line) => s.reduce((g, k) => (k === "line" ? line : overlay(L[k], g)), ed);
const hasBand = (p) => p.keys.some((k) => A.BAND_KEYS.includes(k));
// أضعفُ ما يُكتب به كودٌ فوق ‏`g`: ألوانُ الكود والأقواس ‏[THM-01n] — لا نصُّ التبويب (أوّلُ ‏onEditor)، فلا طبقةَ تحته.
const weakestOn = (g, t) => Math.min(...t.code.concat(t.onEditor.slice(1)).map((c) => A.contrast(c, g)));

test("[THM-01d] تراكباتُ الوحدة هي تراكباتُ ملفّ البيانات: المعرِّفاتُ بترتيبها، وكلُّ موضعٍ ببدائله", () => {
  assert.deepStrictEqual(A.LAYER_STACKS, STACKS.map((s) => s.id), "المعرِّفات");
  for (const s of STACKS) {
    const want = s.id.replace(/^many:/, "").split("+").map((tok) => A.STACK_KEYS[tok]);
    assert.deepStrictEqual(want, s.layers, `${s.id}: المواضع`);
    for (const name of Object.keys(A.THEMES)) {
      const margin = +(s.measured[name] - s.floor[name]).toFixed(2);
      // ‏[THM-01c-2] كلُّ تراكبٍ فيه شريطُ سطرٍ بالهامش الضيّق — بالمواضع لا بتعبير الوحدة.
      const band = s.id.replace(/^many:/, "").split("+").some((tok) => tok === "range" || tok === "scope");
      const want = A.TIGHT_STACKS.includes(s.id) || band ? A.TIGHT_MARGIN : A.LAYER_MARGIN;
      assert.strictEqual(want, margin, `${s.id} ${name}: الهامش`);
      assert.strictEqual(A.stackMargin(s.id), want, `${s.id}: هامشُ الوحدة`);
    }
  }
});

// ‏[THM-01e] الهامشُ الضيّقُ خارج الشريطين قرارٌ لكلّ تراكبٍ وحدَه، فيُسمّيه وصفُه استثناءً: من أضاف تراكبًا إلى القائمة سمّاه، ومن أخرجه رفع الاسم.
// والصيغةُ واحدة: وصفٌ يبدأ بـ«استثناء» بغيرها (نقطتان بدل الشرطة، أو تشكيلٌ آخر) لا يراه التطابقُ فيُمنع.
test("[THM-01e] الاستثناءاتُ المسمّاة في ملفّ البيانات هي ‏TIGHT_STACKS، لا أقلَّ ولا أكثر", () => {
  const isNamed = (s) => s.what.startsWith("استثناءٌ مسمًّى — ");
  const near = STACKS.filter((s) => !isNamed(s) && s.what.replace(/\p{M}/gu, "").startsWith("استثناء")).map((s) => s.id);
  assert.deepStrictEqual(near, [], `يبدأ وصفُه بـ«استثناء» لا بـ«استثناءٌ مسمًّى — » حرفًا: ${near.join("، ")}`);
  const named = STACKS.filter(isNamed).map((s) => s.id);
  const only = (a, b) => a.filter((id) => !b.includes(id)).join("، ") || "لا شيء";
  assert.deepStrictEqual([...named].sort(), [...A.TIGHT_STACKS].sort(),
    `في TIGHT_STACKS ولا يبدأ وصفُه بـ«استثناءٌ مسمًّى — »: ${only(A.TIGHT_STACKS, named)}؛ ويبدأ بها وليس فيها: ${only(named, A.TIGHT_STACKS)}`);
});

// ‏[THM-01b] قيمٌ ثابتة: ‏recoverOwned يعرف طبقاتِنا بقيمتها حرفًا وبالمجموعة كاملة (والدمجُ كذلك مع حالةٍ لا تعرفها)، فتغييرُ الناتج (ترتيبُ الرفع مثلًا) يجعل طبقاتِ نسخةٍ سابقةٍ
// تُحسَب للمستخدم إن ضاعت الحالةُ المحفوظة — فليكن قرارًا مكتوبًا هنا لا انزلاقًا (مراجعةُ الاختبارات). بايتاتُ الشفافيّة
// بترتيب ‏A.WRITTEN_LAYERS (السبعُ ثمّ الشريطان)، وما تغيّر لونُه من الشريطين بلونه. للطبقات: محرّرٌ بلا تخفيف (‏#101A2C)، ومحرّرٌ
// يُخفَّف ثمّ يُرفع (‏#000044 — يكشف ترتيبَ الرفع)، ومحرّرٌ يُخفَّف ولا يُرفع منه شيء (‏#000073)، ومحرّرٌ يكشف كسرَ التعادل بين
// طبقتين متساويتين ظهورًا (‏#080866)، ومحرّرٌ آخرُ طبقةٍ فيه تُرفع (‏#1B143D) — كلاهما لا يقع في عيّنة الاختبار التالي فلا يلحظه
// (مراجعةُ الاختبارات)؛ وفاتحتان. وحين يتغيّر الناتجُ عن قصدٍ تقول رسالةُ الفشل البايتاتِ الجديدة.
// ‏[THM-01c-3] الطبقاتُ عادت إلى قيم THM-01b حرفًا (تُقاس بتراكباتٍ بلا شريط)، ولم يصدر بينهما إصدار. وللشريطين: منطقةُ البحث
// بلونها أخفَّ من السمة، بأخفّ كثافةٍ تُبلغها فرقَها (‏#101A2C)، وتصير بيضاءَ لأنّ الكحليَّ المقبولَ يُخفي التحديد (‏#161A1F) أو لا يتميّز
// (‏#000000)، وتُخفَّف لأنّها سببٌ في تراكبٍ دون حدّه (‏#E4F4F1)؛ وشريطُ السطر أبيضُ على الأصفر الصارخ (‏#FFFF00) ‏[THM-01c-4]، ويُخفَّف لأجل التحديد
// تحته (‏#FFFF66)، ويصير أسودَ لأنّ لونَ السمة لا يتميّز عن السطر الحاليّ إلّا بعد أن يتجاوزه، وأخفُّ ذلك يُخفي التحديد (‏#FFFF44، ومنطقةُ
// البحث عليه أكثفُ ببايتٍ ليتميّز عنها شريطُ السطر ‏[THM-01c-4])؛ ويُرفع شريطٌ خُفّف قبل الآخر (‏#000044)، ويُخفَّف
// أظهرُهما نسبةً ولا يُرفع أحدُهما فيُسيء الآخر (‏#F5EFFF). أكثرُها لا يقع في عيّنة الاختبار التالي.
test("[THM-01b] طبقاتُ محرّراتٍ معروفةٍ ثابتةٌ حرفًا", () => {
  const GOLD = [
    ["dark", "#101A2C", "27 27 27 27 5B 38 27 72 28"],
    ["dark", "#000044", "35 34 34 34 64 46 30 20 2B"],
    ["dark", "#000073", "32 32 32 32 63 44 2F 19 27"],
    ["dark", "#080866", "2F 30 30 30 61 40 2C 1D 2A"],
    ["dark", "#1B143D", "29 29 29 29 5E 3B 28 36 34"],
    ["dark", "#161A1F", "27 27 27 27 59 38 26 0C 21", { "editor.findRangeHighlightBackground": "#FFFFFF" }],
    ["dark", "#000000", "33 33 33 33 62 45 30 11 22", { "editor.findRangeHighlightBackground": "#FFFFFF" }],
    ["light", "#FBF6EA", "1F 1F 1F 1F 3F 25 55 2F 22"],
    ["light", "#FFFF00", "1F 1F 1F 1F 3E 25 55 20 4B", { "editor.rangeHighlightBackground": "#FFFFFF" }],
    ["light", "#FFFF66", "1F 1F 1F 1F 3E 25 55 16 4B"],
    ["light", "#FFFF44", "1F 1F 1F 1F 3E 25 55 11 0D", { "editor.rangeHighlightBackground": "#000000" }],
    ["light", "#E4F4F1", "1F 1F 1F 1F 41 26 57 35 20"],
    ["light", "#F5EFFF", "1F 1F 1F 1F 40 26 57 37 1C"],
  ];
  for (const [name, ed, bytes, other = {}] of GOLD) {
    const t = A.THEMES[name], L = A.layersFor(ed, t), base = [...t.layers, ...t.bands];
    const want = Object.fromEntries(A.WRITTEN_LAYERS.map((k, i) => [k, (other[k] || base[i].slice(0, 7)) + bytes.split(" ")[i]]));
    assert.deepStrictEqual(L, want, `${name} ${ed}: تغيّرت الطبقات — الجديدة: "${A.WRITTEN_LAYERS.map((k) => L[k].slice(7)).join(" ")}"`);
  }
});

// ‏[THM-01c-2] حدُّ ظهور الطبقة المخفَّفة. ‎0.65‎ هو حدُّ ‏BAND_SELECTION_KEEP في حارس L0
// (‏tests/static/lint_checks/extensions/mihrab_themes/gen_themes.py) وفي الوحدة (‏A.BAND_SELECTION_KEEP). ‏[THM-01c-3] وسُدّد دَينُ
// الداكنة (‎0.57‎ في THM-01c-2): الطبقاتُ لا تُقاس بالشريطين، فأسوأُ ظهورٍ في الداكنة ‎0.729‎ (‏#000073)، والفاتحةُ لا تُخفَّف.
const VISIBLE_KEEP = 0.65;
test("[THM-01b] الطبقاتُ فوق كلّ محرّر: تظهر كما في السمة، والكودُ في كلّ تراكبٍ بلا شريطٍ لا يسوء عنه في السمة بأكثرَ من هامشه (0.1، و0.05 لأضيقها)، والنتيجةُ الحاليّةُ تبين عن الأخرى", () => {
  assert.strictEqual(A.BAND_SELECTION_KEEP, VISIBLE_KEEP, "حدُّ الظهور في الوحدة غيرُه هنا");
  for (const [name, t] of Object.entries(A.THEMES)) {
    const themeFind = themeColors(`mihrab-${name}-color-theme.json`);
    const L0 = Object.fromEntries(A.LAYER_KEYS.map((k, i) => [k, t.layers[i]]));
    assert.deepStrictEqual(A.layersFor(t.editor, t), L0, `${name}: محرّرُ السمة ليس بطبقاتها`);
    // ‏[THM-01c-3] وبلا شريط: تراكباتُ الشريطين يقيسها الاختبارُ التالي.
    const paints = PAINTS(name).filter((p) => !hasBand(p));
    const floors = paints.map((p) => weakestOn(ground(L0, p.keys, t.editor, t.lineHighlight), t) - p.margin);
    const eds = [...new Set(EDITOR_SAMPLES.map((h) => A.fitEditor(h, t)))];
    assert.ok(eds.length > 150, `${name}: محرّراتٌ قليلة (${eds.length})`);
    let lowered = 0;
    for (const ed of eds) {
      const L = A.layersFor(ed, t), line = A.lineHighlightOf(ed, t);
      assert.deepStrictEqual(Object.keys(L), [...A.LAYER_KEYS, ...A.BAND_KEYS], `${name} ${ed}: المفاتيح`);
      paints.forEach((p, i) => {
        const code = weakestOn(ground(L, p.keys, ed, line), t);
        assert.ok(code >= floors[i], `${name} ${ed} ${p.keys.join(" ← ")}: تحتَ حدِّ تراكبه، الكودُ ${code.toFixed(3)} < ${floors[i].toFixed(3)}`);
      });
      for (const k of A.LAYER_KEYS) {
        const v = L[k], v0 = L0[k];
        assert.match(v, /^#[0-9A-F]{8}$/, `${name} ${ed} ${k}`);
        assert.strictEqual(v.slice(0, 7), v0.slice(0, 7), `${name} ${ed} ${k}: تغيّر لونُ الطبقة لا شفافيّتُها`);
        const vis = A.contrast(overlay(v, ed), ed), target = A.contrast(overlay(v0, t.editor), t.editor);
        const a = parseInt(v.slice(7), 16), byte = (n) => v.slice(0, 7) + n.toString(16).padStart(2, "0").toUpperCase();
        // وطبقةٌ بلغت ‎FF‎ دون هدفها (لا تقع في الشبكة) لا تُعَدّ مخفَّفة: لا بايتَ بعدها (مراجعةُ الاختبارات).
        if (vis >= target || a === 255) {
          // أصغرُ شفافيّةٍ تُبلغها: بايتٌ أقلُّ لا يبلغ — فلا تكون أثقلَ ممّا تحتاج.
          assert.ok(A.contrast(overlay(byte(a - 1), ed), ed) < target, `${name} ${ed} ${k}=${v}: أثقلُ ممّا تحتاج`);
        } else {
          // خُفّفت لأجل الكود: بايتٌ أكثرُ يُنزل تراكبًا هي فيه تحت حدّه — فلا تُخفَّف بلا سبب.
          lowered++;
          const more = { ...L, [k]: byte(a + 1) };
          assert.ok(paints.some((p, i) => p.keys.includes(k) && weakestOn(ground(more, p.keys, ed, line), t) < floors[i]),
            `${name} ${ed} ${k}=${v}: خُفّفت ولا حاجة`);
          // وتبقى ظاهرةً: ما فوق ‎1:1‎ من ظهورها لا ينزل عن ‏VISIBLE_KEEP ممّا هو في السمة. حارسُ تراجعٍ مقيسٌ لا مواصفة، والحدُّ
          // نسبيّ لأنّ ظهورَ الطبقات في السمتين بين ‎1.169‎ و‎1.663‎: فحدٌّ مطلقٌ ‎1.2‎ يُسقط الفاتحةَ نفسَها.
          const r = (vis - 1) / (target - 1);
          assert.ok(r >= VISIBLE_KEEP, `${name} ${ed} ${k}=${v}: اختفت (${vis.toFixed(3)} من ${target.toFixed(3)}، الحدّ ${VISIBLE_KEEP})`);
        }
      }
      // النتيجةُ الحاليّة (مُصمَتةٌ من السمة) تبين عن الأخرى فوق هذا المحرّر — كما في ‏APART من حارس L0.
      const cur = themeFind["editor.findMatchBackground"];
      assert.ok(A.contrast(cur, overlay(L[OTH], ed)) >= 1.15, `${name} ${ed}: الحاليّةُ لا تبين عن الأخرى`);
      // وحبرُها (‏findMatchHighlightForeground — المنبعُ يقلبهما) مقروءٌ عليها.
      assert.ok(A.contrast(themeFind["editor.findMatchHighlightForeground"], cur) >= 4.5, `${name}: حبرُ النتيجة الحاليّة`);
    }
    // الداكنةُ تُخفَّف في بعض المحرّرات — فرعا الاختبار كلاهما يُمرّ بهما فيها. والفاتحةُ لا تُخفَّف في هذه العيّنة: فإن صارت،
    // فلتدخل القيمَ الثابتة أعلاه بمحرّرٍ مخفَّف. ‏[THM-01c-3] (كانت تُخفَّف في THM-01c-2 لأنّ الشريطين في قياس الطبقات.)
    if (name === "dark") assert.ok(lowered > 0, "لم تُخفَّف طبقةٌ قطّ — فرعُ التخفيف لم يُختبَر");
    else assert.strictEqual(lowered, 0, "الفاتحةُ صارت تُخفَّف: أضف لها محرّرًا في القيم الثابتة");
  }
});

// ‏[THM-01b] ما يُرسَم على السطر الحاليّ لا يقيّد طبقةً بسمتَي محراب (حذفُه من القياس لا يغيّر ناتجًا على شبكةٍ من نحو ‎5500‎ محرّر)،
// فلا يُرى سقوطُه. وبسمةٍ اصطناعيّةٍ سطرُها الحاليّ أغمقُ من محرّرها يقيّد: الكودُ على السطر فيها أوضحُ منه على سطر محرّر المستخدم.
test("[THM-01b] ما يُرسَم على السطر الحاليّ يقيّد الطبقاتِ حين يضيق: سمةٌ سطرُها أغمقُ من محرّرها", () => {
  const t = { ...A.THEMES.dark, lineHighlight: "#0A161C" };
  const L0 = Object.fromEntries(A.LAYER_KEYS.map((k, i) => [k, t.layers[i]]));
  const paints = PAINTS("dark").filter((p) => p.keys[0] === "line" && !hasBand(p));
  const floors = paints.map((p) => weakestOn(ground(L0, p.keys, t.editor, t.lineHighlight), t) - p.margin);
  const bound = { "طبقةٌ وحدَها على السطر": 0, "تراكبٌ على السطر": 0 };
  for (const ed of new Set(EDITOR_SAMPLES.map((h) => A.fitEditor(h, A.THEMES.dark)))) {
    if (ed === t.editor) continue;
    const L = A.layersFor(ed, t), line = A.lineHighlightOf(ed, t);
    const code = (M, p) => weakestOn(ground(M, p.keys, ed, line), t);
    paints.forEach((p, i) => {
      assert.ok(code(L, p) >= floors[i], `${ed} على السطر ${line}، ${p.keys.join(" ← ")}: الكودُ ${code(L, p).toFixed(3)} < ${floors[i].toFixed(3)}`);
      // ويقيّد: بايتٌ أكثرُ في طبقةٍ منه يُنزله تحت حدّه.
      const tight = p.keys.slice(1).some((k) => {
        const a = parseInt(L[k].slice(7), 16) + 1;
        return a < 256 && code({ ...L, [k]: L[k].slice(0, 7) + a.toString(16).padStart(2, "0") }, p) < floors[i];
      });
      if (tight) bound[p.keys.length === 2 ? "طبقةٌ وحدَها على السطر" : "تراكبٌ على السطر"]++;
    });
  }
  for (const [what, n] of Object.entries(bound)) assert.ok(n > 0, `${what}: لا يقيّد شيئًا — السمةُ الاصطناعيّة لا تختبره`);
});

// ‏[THM-01c-3] ‏ΔE76 مستقلٌّ عن الوحدة: ‏CIELAB بثوابت حارس L0 (‏_lab)، والوحدةُ تطابقه.
function labT(h) {
  const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(h.slice(i, i + 2), 16)));
  const f = (x) => (x > 0.008856 ? x ** (1 / 3) : 7.787 * x + 16 / 116);
  const [x, y, z] = [(0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883].map(f);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}
const dE = (a, b) => { const p = labT(a), q = labT(b); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
// ‏`5` هو ‏BAND_DE_EDITOR في حارس L0، و‏A.BAND_DE_MIN في الوحدة.
const BAND_DE = 5;
// ‏[THM-01c-4] محرّراتٌ صفراءُ صارخةٌ تحسم عليها الشروطُ 1 و4 و6 (‏bandsFor) — و‏#FFFA12 وحدَه يغيّره حذفُ الشرط 6: بلاه شريطُ السطر أسودُ يقارب لونَ نتيجة.
const YELLOWS = ["#FFFF44", "#FFFF11", "#EEFF00", "#E0FF14", "#E3FE28", "#F2FE28", "#F7F900", "#FCFE08", "#FFFA12"];
// ‏[THM-01c-4] حدودُ الشروط 1 و4 و6 في الحارس: ‏BAND_OTHER_MIN و‏NON_TEXT، و‏BAND_DE_SCOPE، و‏BAND_DE_ACCENT.
const OTHER_MIN = 1.25, BORDER_MIN = 3, DE_SCOPE = 3, DE_ACCENT = 10;
// أضعفُ الكود في أيّ تراكبٍ فيه شريطٌ فوق محرّرات العيّنة (لا كلِّ محرّر: على شبكةٍ بخطوة ‎0x11‎ أدناه ‎1.514‎ داكنة على ‏#171A23 و‎2.269‎ فاتحة على ‏#E0FF24): حارسُ تراجعٍ مقيس (‎1.517‎ داكنة على ‏#000000، و‎2.302‎ فاتحة على
// ‏#F2FE28) ناقصَ تسامح ‎0.01‎ مقرَّبًا إلى الأدنى. دون أضعف تراكبٍ في السمة نفسِها (‎1.69‎ و‎2.43‎ — ‏BAND_WEAKEST_ANCHOR في حارس L0)،
// في تراكبٍ يجتمع فيه الشريطان فوق التحديد وتظليلِ الكلمة وبقيّةِ النتائج. وما دون حدّه النسبيّ أكثرُ: شريطُ السطر عند أخفّ ما يميّزه عن
// السطر الحاليّ في أكثر المحرّرات الداكنة — قرارُ المالك أن يُقدَّم تميّزُه (2026-12-22).
const BAND_CODE_FLOOR = { dark: 1.5, light: 2.29 };
test("[THM-01c-3] شريطا السطر فوق كلّ محرّر: شروطُ الحارس (يتميّزان عن المحرّر، وشريطُ السطر عن السطر الحاليّ، والتحديدُ تحتهما يبقى، ولا يختلطان بألوان النتائج، وتُرى النتائجُ فوق شريط السطر)، وبلون السمة ما أمكن، ولا يُنزلان الكودَ أكثرَ ممّا في السمة", () => {
  assert.strictEqual(A.BAND_DE_MIN, BAND_DE, "حدُّ التمييز في الوحدة غيرُه هنا");
  assert.strictEqual(A.BAND_SELECTION_KEEP, VISIBLE_KEEP, "حدُّ ظهور التحديد في الوحدة غيرُه هنا");
  assert.deepStrictEqual([A.BAND_OTHER_MIN, A.NON_TEXT, A.BAND_DE_SCOPE, A.BAND_DE_ACCENT], [OTHER_MIN, BORDER_MIN, DE_SCOPE, DE_ACCENT], "حدودُ الشروط 1 و4 و6 في الوحدة غيرُها هنا");
  for (const [p, q] of [["#000000", "#FFFFFF"], ["#0F1C24", "#0A0B10"], ["#F4F0E0", "#98B2CD"]]) {
    assert.ok(Math.abs(A.deltaE(p, q) - dE(p, q)) < 1e-9, `‏deltaE(${p}, ${q}) في الوحدة غيرُه هنا`);
  }
  const SEL = ["editor.selectionBackground", "editor.inactiveSelectionBackground"], [SCOPE, RANGE] = A.BAND_KEYS;
  const hx = (n) => n.toString(16).padStart(2, "0").toUpperCase();
  // ظهورُ التحديدين تحت الشريط ‏`band` فوق ‏`g` نسبةً إليه بلا شريط — معادلةُ الحارس (‏_line_bands، الشرط 5).
  const kept = (M, band, g) => Math.min(...SEL.map((s) => {
    const sel = overlay(M[s], g);
    return (A.contrast(overlay(band, sel), overlay(band, g)) - 1) / (A.contrast(sel, g) - 1);
  }));
  for (const [name, t] of Object.entries(A.THEMES)) {
    const T = Object.fromEntries([...A.LAYER_KEYS.map((k, i) => [k, t.layers[i]]), ...A.BAND_KEYS.map((k, i) => [k, t.bands[i]])]);
    const paints = PAINTS(name).filter(hasBand).map((p) => ({ ...p, rest: p.keys.filter((k) => !A.BAND_KEYS.includes(k)) }));
    const on = (L, keys) => weakestOn(ground(L, keys, t.editor, t.lineHighlight), t);
    // مواصفةُ التخفيف منسوخةٌ عمدًا من ‏bandsFor (حدُّ التراكب، وسببيّةُ الشريط): تُثبت أنّ ما خُفّف خُفّف لسببٍ وما بقي ثقيلًا
    // بقي لسبب. أمّا جودةُ الناتج فمراسيها مستقلّة: شروطُ الحارس بحسابٍ مستقلّ (‏dE، ‏kept)، و‏BAND_CODE_FLOOR.
    const F = paints.map((p) => ({ floor: on(T, p.keys) - p.margin, drop: Math.max(0, on(T, p.rest) - on(T, p.keys)) }));
    // منطقةُ البحث تُبقي من التحديد تحتها ما تُبقيه في السمة إن كان أدنى من ‏VISIBLE_KEEP (ربعُه في الداكنة).
    const scopeKeep = Math.min(VISIBLE_KEEP, kept(T, t.bands[0], t.editor));
    if (name === "dark") assert.ok(scopeKeep < 0.3, `حدُّ منطقة البحث في الداكنة ${scopeKeep.toFixed(3)}: تغيّرت السمة`);
    // ‏[THM-01c-4] والأصفرُ الصارخُ في الفاتحة: عليه وحدَه تحسم الشروطُ 1 و4 و6، والعيّنةُ لا يقع فيها منه إلّا ‏#FFFF00.
    const eds = [...new Set([...EDITOR_SAMPLES, ...(name === "light" ? YELLOWS : [])].map((h) => A.fitEditor(h, t)))];
    let weakest = Infinity, alt = 0, thinned = 0, hid = 0, rangeAlt = 0, white = 0, raised = 0;
    for (const ed of eds) {
      const L = A.layersFor(ed, t), line = A.lineHighlightOf(ed, t);
      const code = (M, keys) => weakestOn(ground(M, keys, ed, line), t);
      const lim = paints.map((p, i) => Math.min(F[i].floor, code(L, p.rest) - F[i].drop - p.margin));
      const hides = (M, k) => kept(M, M[k], ed) < (k === RANGE ? VISIBLE_KEEP : scopeKeep);
      const bad = (M, k) => hides(M, k)
        || paints.some((p, j) => p.keys.includes(k) && code(M, p.keys) < lim[j] && code(M, p.keys.filter((x) => x !== k)) > code(M, p.keys));
      // ‏[THM-01c-4] ما يُقاس عليه الشرطان 1 و6: بقيّةُ النتائج والحاليّةُ والتحديدُ فوق المحرّر.
      const accents = { "بقيّة النتائج": overlay(L[OTH], ed), "النتيجة الحاليّة": t.findMatch[0], "التحديد": overlay(L[SEL[0]], ed) };
      const others = (o) => A.contrast(overlay(L[OTH], o), o), border = (o) => A.contrast(t.findMatch[1], o);
      // الكثافاتُ المقبولة للشريط ‏`k` بلون ‏`c`: يتميّز عن المحرّر (الشرطان 2 و7)، وشريطُ السطر عن السطر الحاليّ وفوقه عنه (3)،
      // ولا يقارب لونَ نتيجةٍ أو تحديد (6)، وتُرى النتائجُ فوق شريط السطر (1).
      const accepted = (k, c) => {
        const r = [];
        for (let n = 1; n < 256; n++) {
          const v = c + hx(n), o = overlay(v, ed);
          if (dE(o, ed) >= BAND_DE && Object.values(accents).every((x) => dE(o, x) >= DE_ACCENT) && (k !== RANGE || (dE(o, line) >= BAND_DE
            && dE(overlay(v, line), line) >= BAND_DE && others(o) >= OTHER_MIN && border(o) >= BORDER_MIN))) r.push(n);
        }
        return r;
      };
      const atLow = {}, ups = {};
      A.BAND_KEYS.forEach((k, i) => {
        const v = L[k], a = parseInt(v.slice(7), 16), col = v.slice(0, 7);
        assert.match(v, /^#[0-9A-F]{8}$/, `${name} ${ed} ${k}`);
        // شروطُ الحارس كلُّها، بلا استثناء: هي ما يراه المستخدم.
        const o = overlay(v, ed);
        assert.ok(dE(o, ed) >= BAND_DE, `${name} ${ed} ${k}=${v}: لا يتميّز عن المحرّر (ΔE ${dE(o, ed).toFixed(2)})`);
        if (k === RANGE) {
          assert.ok(dE(o, line) >= BAND_DE, `${name} ${ed} ${v}: شريطُ السطر لا يتميّز عن السطر الحاليّ (ΔE ${dE(o, line).toFixed(2)})`);
          assert.ok(dE(overlay(v, line), line) >= BAND_DE, `${name} ${ed} ${v}: شريطُ السطر فوق السطر الحاليّ لا يتميّز عنه`);
          assert.ok(others(o) >= OTHER_MIN, `${name} ${ed} ${v}: بقيّةُ النتائج لا تكاد تُرى فوق شريط السطر (${others(o).toFixed(3)})`);
          assert.ok(border(o) >= BORDER_MIN, `${name} ${ed} ${v}: إطارُ النتيجة الحاليّة لا يُرى فوق شريط السطر (${border(o).toFixed(2)})`);
          const g = overlay(L[SCOPE], ed), apart = Math.min(dE(o, g), dE(overlay(v, g), g));
          assert.ok(apart >= DE_SCOPE, `${name} ${ed} ${v}: شريطُ السطر لا يتميّز عن منطقة البحث ${L[SCOPE]} (ΔE ${apart.toFixed(2)})`);
        }
        for (const [what, x] of Object.entries(accents)) {
          assert.ok(dE(o, x) >= DE_ACCENT, `${name} ${ed} ${k}=${v}: يقارب لونَ ${what} فيختلط به (ΔE ${dE(o, x).toFixed(2)})`);
        }
        const keep = kept(L, v, ed);
        assert.ok(keep >= (k === RANGE ? VISIBLE_KEEP : scopeKeep), `${name} ${ed} ${k}=${v}: يُخفي التحديدَ تحته (${keep.toFixed(3)})`);
        // لونُ السمة، إلّا إن لم يُقبَل منه شيءٌ أو كان أخفُّ مقبولِه يُخفي التحديد والبديلُ يُبقي منه أكثر — فـ‏hoverToward (أفتحُ في
        // الداكنة وأغمقُ في الفاتحة)، ثمّ ‏editorToward بالقاعدة نفسِها ‏[THM-01c-4].
        const own = t.bands[i].slice(0, 7);
        let pick = own, mine = accepted(k, own);
        for (const c of [t.hoverToward, t.editorToward]) {
          const alts = accepted(k, c), low = pick + hx(mine[0] || 0);
          if (alts.length && (!mine.length || (hides({ ...L, [k]: low }, k) && kept(L, c + hx(alts[0]), ed) > kept(L, low, ed)))) { pick = c; mine = alts; }
        }
        const ownFails = pick !== own;
        assert.strictEqual(col, pick, `${name} ${ed} ${k}=${v}: اللون`);
        if (ownFails) { alt++; if (k === RANGE) rangeAlt++; if (pick === t.editorToward) white++; }
        // ولا أثقلَ ممّا يحتاج: لونُ السمة بأخفّ مقبولٍ يُبلغه فرقَه في السمة (أو أكثفِ المقبول)، والبديلُ بأخفّ مقبول، إلّا
        // الأبيضَ على الأصفر فبفرق السمة كلونها (قرارُ المالك 2026-12-24).
        const ok = accepted(k, col);
        const want = ownFails && pick !== t.editorToward ? BAND_DE : Math.max(BAND_DE, dE(overlay(t.bands[i], t.editor), t.editor));
        const start = ok.find((n) => dE(overlay(col + hx(n), ed), ed) >= want) ?? ok.at(-1);
        // ‏[THM-01c-4] ومنطقةُ البحث رُفعت ليتميّز عنها شريطُ السطر (4) إن كان بايتٌ أقلُّ لا يكفي: يُقدَّم التميّزُ على حدّ التراكب
        // (لا على ظهور التحديد، يُقاس أعلاه)، وهي بأوّل كثافةٍ تكفيه صعودًا ممّا كانت ستقف عنده: لا يكفيه مقبولٌ بينهما.
        const near = (n) => {
          const g = overlay(col + hx(n), ed);
          return Math.min(dE(overlay(L[RANGE], ed), g), dE(overlay(L[RANGE], g), g)) < DE_SCOPE;
        };
        if (k === SCOPE && near(a - 1)) {
          raised++;
          assert.ok(ok.includes(a), `${name} ${ed} ${k}=${v}: كثافةٌ غيرُ مقبولة`);
          assert.ok(ok.filter((n) => n >= start && n < a).every(near), `${name} ${ed} ${k}=${v}: رُفعت فوق ما يكفي`);
          return;
        }
        assert.ok(ok.includes(a) && a <= start, `${name} ${ed} ${k}=${v}: أثقلُ ممّا يحتاج أو غيرُ مقبول (${hx(start)})`);
        atLow[k] = a === ok[0];
        ups[k] = ok.find((n) => n > a && n <= start);
        // وما فوق أخفّ مقبوله ليس سببًا في تراكبٍ دون حدّه ولا يُخفي التحديد: ما عَلِق دون حدّه عَلِق والشريطُ عند أخفّ مقبوله.
        assert.ok(atLow[k] || !bad(L, k), `${name} ${ed} ${k}=${v}: يُنزل الكودَ أكثرَ ممّا في السمة أو يُخفي التحديد، وفوق أخفّ مقبوله`);
      });
      A.BAND_KEYS.forEach((k) => {
        if (ups[k] === undefined) return;
        // خُفّف: الكثافةُ المقبولةُ التالية تجعل شريطًا فوق أخفّ مقبوله ‏bad — فلا يُخفَّف بلا سبب.
        thinned++;
        const more = { ...L, [k]: L[k].slice(0, 7) + hx(ups[k]) };
        if (hides(more, k)) hid++;
        assert.ok(A.BAND_KEYS.some((x) => (x === k || !atLow[x]) && bad(more, x)), `${name} ${ed} ${k}=${L[k]}: خُفّف ولا حاجة`);
      });
      for (const p of paints) weakest = Math.min(weakest, code(L, p.keys));
    }
    assert.ok(weakest >= BAND_CODE_FLOOR[name], `${name}: أضعفُ الكود فوق الشريطين ${weakest.toFixed(3)} < ${BAND_CODE_FLOOR[name]}`);
    // فروعُ الاختبار يُمرّ بها: لونٌ بديلٌ وتخفيفٌ في السمتين، وبديلُ شريط السطر في الفاتحة (الأصفر)، وتخفيفٌ لأجل التحديد فيها.
    assert.ok(alt > 0 && thinned > 0, `${name}: فرعٌ لم يُختبَر — بديل ${alt}، تخفيف ${thinned}`);
    if (name === "light") assert.ok(rangeAlt > 0 && hid > 0, `الفاتحة: فرعٌ لم يُختبَر — بديلُ شريط السطر ${rangeAlt}، تخفيفٌ للتحديد ${hid}`);
    // ‏[THM-01c-4] والبديلُ الأخير (الأبيض) في الفاتحة وحدها، وعلى الأصفر الصارخ معه الأسودُ (‏#FFFF44): كلاهما يُمرّ به.
    if (name === "light") assert.ok(white > 0 && rangeAlt > white && raised > 0, `الفاتحة: أبيض ${white} من ${rangeAlt}، ومرفوع ${raised}`);
    else assert.strictEqual(white + raised, 0, "الداكنةُ صارت تأخذ البديلَ الأخير أو ترفع منطقةَ البحث: أضف لها محرّرًا في القيم الثابتة");
  }
});

// ‏[THM-01b] ذاكرةُ ‏layersFor: محدودةٌ لكلّ سمة (‏FIT_MEMO_MAX)، وبكائن السمة لا باسمها (نسخةٌ معدَّلةٌ منها في الاختبار لا تأخذ
// ناتجَ الأصل ولا تلوّثه)، وتُرجع نسخةً لا يعدّلها المستدعي فيها (مراجعةُ الاختبارات).
test("[THM-01b] ذاكرةُ الطبقات: محدودة، وبكائن السمة، وتُرجع نسخة", () => {
  // ‏want نسخة: لو كان كائنَ الذاكرة نفسَه لتعدّل مع ما يعدّله المستدعي فلم يُرَ التعديل.
  const t = A.THEMES.dark, ed = "#000044", want = { ...A.layersFor(ed, t) };
  const copy = { ...t, code: [] };
  assert.notDeepStrictEqual(A.layersFor(ed, copy), want, "نسخةٌ معدَّلةٌ من السمة أخذت ناتجَ الأصل");
  assert.deepStrictEqual(A.layersFor(ed, t), want, "نسخةٌ معدَّلةٌ من السمة غيّرت ناتجَ الأصل");
  A.layersFor(ed, t)["editor.selectionBackground"] = "#00000000";
  assert.deepStrictEqual(A.layersFor(ed, t), want, "عدّل المستدعي ما في الذاكرة");
  // والسقفُ آخرًا: ملؤها يطرد ناتجَ ‎ed‎، فلو سبق لحسبت النسخةُ ناتجَها من جديدٍ ولم يُرَ أنّها أخذت ناتجَ الأصل.
  // ‏0x10 + i بايتٌ واحد: سقفٌ فوق ‏0xE5 يولّد ألوانًا من سبعة أرقام لا تُقاس (مراجعةُ الاختبارات).
  assert.ok(0x10 + A.FIT_MEMO_MAX + 10 <= 0xFF, "السقفُ أكبرُ من عيّنة الاختبار: وسّعها");
  for (let i = 0; i < A.FIT_MEMO_MAX + 10; i++) A.layersFor("#10" + (0x10 + i).toString(16).toUpperCase() + "2C", t);
  assert.ok(A.layersMemoSize(t) <= A.FIT_MEMO_MAX, `ذاكرةٌ بلا سقف: ${A.layersMemoSize(t)}`);
});

test("[THM-01b] حدّا الشفافيّة: لا تتجاوز ‎FF‎ ولا تنزل عن ‎01‎ — قيمٌ من ثمانيةِ أرقامٍ دائمًا", () => {
  const t = A.THEMES.dark;
  // محرّرٌ بلون الطبقة نفسِه: لا شفافيّةَ تُظهرها، ولا كودَ يُقاس (‏code فارغة) — فتبلغ الحدَّ الأعلى ولا تتجاوزه.
  const top = A.layersFor(t.layers[4].slice(0, 7), { ...t, code: [] });
  assert.strictEqual(top["editor.selectionBackground"], t.layers[4].slice(0, 7) + "FF", "تجاوزت ‎FF‎ أو لم تبلغه");
  // ومحرّرٌ بلون كودٍ: الكودُ عليه لا يُقرأ بأيّ شفافيّة — فتنزل إلى الحدّ الأدنى ولا تنزل عنه.
  const low = A.layersFor(t.code[0], t);
  for (const k of A.LAYER_KEYS) assert.match(low[k], /^#[0-9A-F]{6}01$/, `${k}=${low[k]}: نزلت عن ‎01‎ أو لم تبلغه`);
});

test("[THM-01b] مجموعتا التحديد والبحث: ما كتبه المستخدمُ من إحداهما يتركها كلَّها للسمة، والأخرى تتبع المحرّر", () => {
  const want = A.desiredBlocks("teal", "", undefined, "#101A2C");
  const ours = want["[محراب الداكنة]"];
  const darkOf = (cc) => A.mergeCustomizations(cc, {}, want).result["[محراب الداكنة]"] || {};
  // المجموعتان لا تُؤخذان من ‏LAYER_GROUPS: مجموعةُ التحديد من ‏LAYER_KEYS ومجموعةُ البحث مكتوبةٌ هنا — فمفتاحٌ سقط من
  // ‏LAYER_GROUPS لا يُسقط اختبارَه معه.
  const selGroup = A.LAYER_KEYS.slice(0, 6);
  const findGroup = ["editor.findMatchBackground", "editor.findMatchHighlightBackground", "editor.findMatchBorder"];
  const written = (b, g) => g.filter((k) => k in ours && b[k] === ours[k]);
  // وما تُرك لا يُكتب بأيّ قيمة (لا بقيمتنا ولا بغيرها — مراجعةُ الاختبارات).
  const anyWritten = (b, g, k) => g.filter((x) => x !== k && x in b);
  assert.strictEqual(ours[A.TERMINAL_SELECTION], ours["editor.selectionBackground"], "تحديدُ الطرفيّة ليس تحديدَ المحرّر");
  for (const [g, other] of [[selGroup, findGroup], [findGroup, selGroup]]) {
    for (const k of g) {
      for (const where of ["block", "top"]) {
        const cc = where === "top" ? { [k]: "#12345678" } : { "[محراب الداكنة]": { [k]: "#12345678" } };
        const b = darkOf(cc);
        assert.deepStrictEqual(written(b, g), [], `${k} (${where}): كُتب من مجموعته شيء`);
        assert.deepStrictEqual(anyWritten(b, g, k), [], `${k} (${where}): كُتب من مجموعته شيءٌ بقيمةٍ أخرى`);
        assert.strictEqual(b["editor.background"], "#101A2C", `${k} (${where}): أبطل لونَ المحرّر`);
        assert.deepStrictEqual(written(b, other), other.filter((x) => x in ours), `${k} (${where}): المجموعةُ الأخرى لم تُكتب`);
        if (where === "block") assert.strictEqual(b[k], "#12345678", `${k}: لم يبقَ للمستخدم`);
      }
    }
  }
  // تحديدُ الطرفيّة مع طرفيّتنا وحدها: خلفيّتُها أو نصُّها للمستخدم (في الكتلة أو أعلى الملفّ) يمنعانه، والتحديدُ في المحرّر يُكتب.
  for (const k of ["terminal.background", "terminal.foreground"]) {
    for (const cc of [{ "[محراب الداكنة]": { [k]: "#777777" } }, { [k]: "#777777" }]) {
      const b = darkOf(cc);
      assert.ok(!(A.TERMINAL_SELECTION in b), `${k} للمستخدم: كُتب تحديدُ الطرفيّة`);
      assert.strictEqual(b["editor.selectionBackground"], ours["editor.selectionBackground"], `${k} للمستخدم: مُنع تحديدُ المحرّر`);
    }
  }
  // ومجموعةُ التحديد للسمة: لا يُكتب تحديدُ الطرفيّة بلوننا وحدَه.
  assert.ok(!(A.TERMINAL_SELECTION in darkOf({ "[محراب الداكنة]": { "editor.wordHighlightBackground": "#FF000040" } })), "تحديدُ الطرفيّة كُتب ومجموعتُه للسمة");
  assert.ok(!(A.TERMINAL_SELECTION in darkOf({ "editor.wordHighlightBackground": "#FF000040" })), "تحديدُ الطرفيّة كُتب ومجموعتُه للسمة أعلى الملفّ");
  // ومن كتب تحديدَ الطرفيّة وحدَه: يبقى له، وتحديدُ المحرّر يتبع (مراجعةُ الشيفرة).
  const ts = darkOf({ "[محراب الداكنة]": { [A.TERMINAL_SELECTION]: "#FF000040" } });
  assert.deepStrictEqual(written(ts, selGroup), selGroup, "تحديدُ الطرفيّة وحدَه ترك تحديدَ المحرّر للسمة");
  assert.strictEqual(ts[A.TERMINAL_SELECTION], "#FF000040");
  // وأعلى الملفّ: لا يُكتب فوقه في كتلة السمة، والمجموعةُ تتبع (مراجعةُ الاختبارات).
  const tt = darkOf({ [A.TERMINAL_SELECTION]: "#FF000040" });
  assert.ok(!(A.TERMINAL_SELECTION in tt), "كُتب تحديدُ الطرفيّة فوق ما كتبه المستخدمُ أعلى الملفّ");
  assert.deepStrictEqual(written(tt, selGroup), selGroup, "تحديدُ الطرفيّة أعلى الملفّ ترك تحديدَ المحرّر للسمة");
  // ونصُّ المحرّر أو خلفيّتُه للمستخدم: لا طبقة.
  for (const k of ["editor.foreground", "editor.background"]) {
    const b = darkOf({ "[محراب الداكنة]": { [k]: "#777777" } });
    assert.deepStrictEqual(A.LAYER_KEYS.concat(A.TERMINAL_SELECTION).filter((x) => x in b), [], `${k} للمستخدم: كُتبت طبقة`);
  }
});

test("[THM-01b] الإزالةُ والملكيّة: الطبقاتُ تُمحى مع المحرّر، وتُعرَف لنا ببصمتها ولو كُتبت لمحرّرٍ آخر وضاعت الحالة", () => {
  const first = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#101A2C"));
  // تغييرُ اللون بالملكيّة: الطبقاتُ بشفافيّة المحرّر الجديد، ولا يبقى من القديم شيء.
  const next = A.mergeCustomizations(first.result, first.owned, A.desiredBlocks("teal", "", undefined, "#3A2010"));
  assert.deepStrictEqual(next.result, A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#3A2010")).result);
  // مزامنةُ الإعدادات: الملفُّ من جهازٍ كتب لمحرّرٍ آخر، والحالةُ هنا فارغة — يُعرَف كلُّه لنا فيُمحى بلون السمة.
  for (const ed of ["#101A2C", "#3A2010", "#000000"]) {
    const cur = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, ed)).result;
    const owned = A.recoverOwned(cur, "");
    assert.deepStrictEqual(A.mergeCustomizations(cur, owned, A.desiredBlocks("teal", "")).result, {}, `${ed}: بقي شيءٌ بعد الإرجاع`);
  }
  // وما ليس لنا لا يُعرَف لنا: طبقةٌ بلونٍ آخر، وطبقةٌ بلا محرّرٍ ببصمتنا، وتحديدُ طرفيّةٍ وخلفيّتُها للمستخدم.
  const cur = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#101A2C")).result;
  const b = { ...cur["[محراب الداكنة]"], "editor.wordHighlightBackground": "#FF000040" };
  assert.ok(!("editor.wordHighlightBackground" in A.recoverOwned({ "[محراب الداكنة]": b }, "")["[محراب الداكنة]"]), "طبقةٌ بلونٍ آخر عُرفت لنا");
  // وطبقةٌ بلون السمة غيّر المستخدمُ شفافيّتَها بيده (أو كتبها قبل الأداة) بجانب محرّرٍ لنا: له، لا تُمحى (مراجعةُ الشيفرة).
  const raised = { ...cur["[محراب الداكنة]"], "editor.selectionBackground": "#45947190" };
  assert.ok(!("editor.selectionBackground" in A.recoverOwned({ "[محراب الداكنة]": raised }, "")["[محراب الداكنة]"]), "طبقةٌ عدّلها المستخدمُ عُرفت لنا");
  const lone = { "editor.selectionBackground": "#45947180" };
  assert.deepStrictEqual(A.recoverOwned({ "[محراب الداكنة]": lone }, ""), {}, "طبقةٌ بلا محرّرٍ لنا عُرفت لنا");
  const t2 = { ...cur["[محراب الداكنة]"], "terminal.background": "#000000" };
  assert.ok(!(A.TERMINAL_SELECTION in A.recoverOwned({ "[محراب الداكنة]": t2 }, "")["[محراب الداكنة]"]), "تحديدُ طرفيّةٍ ليست لنا عُرف لنا");
});

// وطبقةٌ كتبها بيده بقيمة السمة، ومحرّرٌ طبقتُه بقيمة السمة نفسِها (‎#3A5A40‎ ← ‎#121C14‎: ستٌّ من سبعٍ بقيمها في السمة): له
// بوجودها لا بقيمتها — تُترك مجموعتُها، ولا تُمحى بإعادة اللون، ولا تُعرَف لنا إن ضاعت الحالة (مراجعةُ الشيفرة).
test("[THM-01b] طبقةٌ كتبها المستخدمُ بقيمة السمة: له بوجودها، فتُترك مجموعتُها ولا تُمحى", () => {
  const D = "[محراب الداكنة]", sel = "editor.selectionBackground", v = A.THEMES.dark.layers[A.LAYER_KEYS.indexOf(sel)];
  assert.strictEqual(A.layersFor(A.fitEditor("#3A5A40", A.THEMES.dark), A.THEMES.dark)[sel], v, "المحرّرُ لم يعد يكتب قيمةَ السمة: اختر غيرَه");
  const cur = { [D]: { [sel]: v } };
  const on = A.mergeCustomizations(cur, {}, A.desiredBlocks("teal", "", undefined, "#3A5A40"));
  assert.ok(!(on.owned[D] && sel in on.owned[D]), "عُدّت طبقتُه لنا");
  assert.deepStrictEqual(A.LAYER_GROUPS[0].filter((k) => k !== sel && k in on.result[D]), [], "كُتبت مجموعتُه فوقه");
  assert.ok(!(A.TERMINAL_SELECTION in on.result[D]), "كُتب تحديدُ الطرفيّة ومجموعتُه له");
  const off = A.mergeCustomizations(on.result, on.owned, A.desiredBlocks("teal", ""));
  assert.deepStrictEqual(off.result, cur, "مُحيت طبقتُه بإعادة اللون");
  assert.ok(!(sel in (A.recoverOwned(on.result, "")[D] || {})), "حالةٌ ضاعت: عُرفت طبقتُه لنا");
  // وطُبّق المحرّرُ ومجموعةُ البحث: التأكيداتُ السابقة لا تمرّ لأنّ المحرّرَ مُنع كلُّه (مراجعةُ الاختبارات).
  const want = A.desiredBlocks("teal", "", undefined, "#3A5A40")[D];
  assert.strictEqual(on.result[D]["editor.background"], A.fitEditor("#3A5A40", A.THEMES.dark), "المحرّرُ لم يُطبَّق");
  for (const k of A.LAYER_GROUPS[1].filter((x) => x in want)) assert.strictEqual(on.result[D][k], want[k], `${k}: مجموعةُ البحث لم تُكتب`);
  // وتحديدُ الطرفيّة كذلك: كتبه بيده بقيمتنا، فهو له بوجوده (مراجعةُ الاختبارات).
  const ts = A.TERMINAL_SELECTION, tcur = { [D]: { [ts]: want[ts] } };
  const ton = A.mergeCustomizations(tcur, {}, A.desiredBlocks("teal", "", undefined, "#3A5A40"));
  assert.ok(!(ts in (ton.owned[D] || {})), "عُدّ تحديدُ الطرفيّة الذي كتبه لنا");
  assert.deepStrictEqual(A.mergeCustomizations(ton.result, ton.owned, A.desiredBlocks("teal", "")).result, tcur, "مُحي تحديدُ الطرفيّة الذي كتبه");
});

test("[THM-01b] حالةٌ ضاعت: مجموعةٌ فيها مفتاحٌ لا نكتبه ليست لنا، وتحديدُ الطرفيّة لنا مع مجموعة التحديد كاملةً وحدها", () => {
  const D = "[محراب الداكنة]", file = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#101A2C")).result;
  const [selG, findG] = A.LAYER_GROUPS, ts = A.TERMINAL_SELECTION, ours = (cc) => A.recoverOwned(cc, "")[D] || {};
  assert.ok([...selG, ...findG.filter((k) => k in file[D]), ts].every((k) => k in ours(file)), "ما كتبناه كلُّه لم يُعرف");
  // أضاف إطارَ نتيجة البحث بيده: مجموعةُ البحث ليست لنا، والتحديدُ لنا.
  const border = { ...file, [D]: { ...file[D], "editor.findMatchBorder": "#FF0000" } };
  assert.deepStrictEqual(findG.filter((k) => k in ours(border)), [], "مجموعةٌ فيها مفتاحٌ كتبه عُدّت لنا");
  assert.ok(selG.every((k) => k in ours(border)), "مفتاحُ البحث أخرج مجموعةَ التحديد");
  // وغيّر شفافيّةَ تظليل الكلمة: مجموعةُ التحديد ليست لنا، ولا تحديدُ الطرفيّة وإن كان بقيمتنا.
  const word = { ...file, [D]: { ...file[D], "editor.wordHighlightBackground": "#FF000040" } };
  assert.deepStrictEqual(selG.filter((k) => k in ours(word)), [], "مجموعةٌ عدّل منها مفتاحًا عُدّت لنا");
  assert.ok(!(ts in ours(word)), "تحديدُ الطرفيّة عُدّ لنا ومجموعةُ التحديد ليست لنا");
});

test("[THM-01b] حالةٌ محفوظةٌ لا تعرف طبقاتِنا (مزامنة): المجموعةُ كلُّها بقيمتنا لنا، فلا تعلق على المحرّر القديم", () => {
  const D = "[محراب الداكنة]", sel = "editor.selectionBackground";
  const old = A.desiredBlocks("teal", "", undefined, "#1E2A44"), next = A.desiredBlocks("teal", "", undefined, "#3A1E2A");
  assert.notStrictEqual(old[D][sel], next[D][sel], "المحرّران يكتبان الطبقةَ نفسَها: اختر غيرَهما");
  const file = A.mergeCustomizations({}, {}, old).result;
  // الملفُّ بما كتبناه، والحالةُ ‏{}: وصل الملفُّ وحالتُه قديمة. فالإقلاعُ يدمجه باللون نفسِه، ثمّ يتغيّر اللون.
  const boot = A.mergeCustomizations(file, {}, old);
  for (const k of [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION]) assert.ok(k in (boot.owned[D] || {}), `${k}: لم يُعَدّ لنا`);
  const on = A.mergeCustomizations(boot.result, boot.owned, next);
  for (const k of [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION]) {
    assert.strictEqual(on.result[D][k], next[D][k], `${k}: بقي على المحرّر القديم`);
  }
  // وحالةٌ قديمةٌ تملك مفاتيحَ المحرّر وألوانَ التمييز ولا تعرف الطبقات (نسخةٌ قبلها): البصمةُ تُقرأ قبل حذف ما نملكه، فتُتبنّى
  // الطبقاتُ وتحديدُ الطرفيّة كلُّها، ولا تقول الأداةُ إنّه كتبها (مراجعةُ الشيفرة).
  const LT = [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION];
  const staleOwned = Object.fromEntries(Object.entries(old).map(([blk, ks]) => [blk, Object.fromEntries(Object.entries(ks).filter(([k]) => !LT.includes(k)))]));
  const st = A.mergeCustomizations(file, staleOwned, old);
  assert.deepStrictEqual(LT.filter((k) => !(k in (st.owned[D] || {}))), [], "حالةٌ تملك المحرّرَ دون الطبقات: لم تُتبنَّ");
  assert.deepStrictEqual(A.editorLeft(st.result, st.owned, "dark"), { sel: [], find: [], bands: [], borders: [], keys: [] }, "حالةٌ تملك المحرّرَ دون الطبقات: قيلت طبقاتُنا له");
  // وحالةٌ تملك مجموعةَ التحديد كلَّها ولا تعرف تحديدَ الطرفيّة: يُتبنّى بقيمتنا (مجموعتُه لنا مملوكةً لا متبنّاة).
  const selOwned = { [D]: { ...staleOwned[D], ...Object.fromEntries(A.LAYER_GROUPS[0].map((k) => [k, old[D][k]])) } };
  const so = A.mergeCustomizations(file, selOwned, old);
  assert.ok(A.TERMINAL_SELECTION in (so.owned[D] || {}), "مجموعةُ التحديد مملوكةٌ وتحديدُ الطرفيّة بقيمتنا: لم يُتبنَّ");
  // وتحديدُ طرفيّةٍ بلونٍ آخر كتبه هو، والمجموعةُ بقيمتنا: يبقى له بلونه (مراجعةُ الاختبارات).
  const tsFile = { ...file, [D]: { ...file[D], [A.TERMINAL_SELECTION]: "#FF000040" } };
  const tsOn = A.mergeCustomizations(tsFile, {}, old);
  assert.strictEqual(tsOn.result[D][A.TERMINAL_SELECTION], "#FF000040", "كُتب فوق تحديد الطرفيّة الذي كتبه");
  assert.ok(!(A.TERMINAL_SELECTION in tsOn.owned[D]), "تحديدُ الطرفيّة بلونه عُدّ لنا");
  assert.ok(!(A.TERMINAL_SELECTION in (A.recoverOwned(tsFile, "")[D] || {})), "حالةٌ ضاعت: تحديدُ الطرفيّة بلونه عُرف لنا");
  // وطبقةٌ واحدةٌ بقيمتنا لا تُكمل المجموعة: تبقى له — ومعها بصمةُ محرّرنا، فلا يحرسها شرطُ البصمة وحده.
  const stamp = Object.fromEntries(["editor.background", "tab.activeBackground", "editor.lineHighlightBackground"].map((k) => [k, next[D][k]]));
  const one = A.mergeCustomizations({ [D]: { ...stamp, [sel]: next[D][sel] } }, {}, next);
  assert.ok(!(sel in (one.owned[D] || {})), "طبقةٌ وحدها بقيمتنا عُدّت لنا");
});

test("[THM-01b] حالةٌ قديمةٌ لا تعرف الطبقات: تُقرأ من محرّر الملفّ لا ممّا نريده — الأداةُ قبل التطبيق، وتغييرُ اللون، وإرجاعُه، ومنعُه", () => {
  const D = "[محراب الداكنة]", LT = [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION];
  const old = A.desiredBlocks("teal", "", undefined, "#1E2A44"), next = A.desiredBlocks("teal", "", undefined, "#3A1E2A");
  const file = A.mergeCustomizations({}, {}, old).result;
  // حالةُ نسخةٍ قبل الطبقات: تملك ما كتبناه إلّا الطبقاتِ وتحديدَ الطرفيّة، وبلا العلامة.
  const stale = Object.fromEntries(Object.entries(old).map(([blk, ks]) => [blk, Object.fromEntries(Object.entries(ks).filter(([k]) => !LT.includes(k)))]));
  // (أ) قبل أيّ تطبيق: الأداةُ لا تقول طبقاتِنا له.
  assert.deepStrictEqual(A.editorLeft(file, stale, "dark"), { sel: [], find: [], bands: [], borders: [], keys: [] }, "حالةٌ قديمة: قيلت طبقاتُنا له قبل التطبيق");
  // (ب) تغييرُ اللون يكتب طبقاتِ الجديد، وإرجاعُه للسمة لا يُبقي منها شيئًا.
  const on = A.mergeCustomizations(file, stale, next);
  for (const k of LT) assert.strictEqual(on.result[D][k], next[D][k], `${k}: حالةٌ قديمة وتغيّر اللون: بقي على المحرّر القديم`);
  const back = A.mergeCustomizations(file, stale, A.desiredBlocks("teal", "")).result;
  assert.deepStrictEqual(LT.filter((k) => k in (back[D] || {})), [], "حالةٌ قديمة وأُرجع المحرّر للسمة: علقت طبقاتُنا");
  // (ج) ونصُّ المحرّر كتبه المستخدم فمُنع المحرّرُ كلُّه: ما تبنّيناه يُحذف ولا يبقى يتيمًا غيرَ مملوك.
  const fg = { ...file, [D]: { ...file[D], "editor.foreground": "#DDDDDD" } };
  const blocked = A.mergeCustomizations(fg, stale, old);
  assert.deepStrictEqual(LT.filter((k) => k in blocked.result[D] && !(k in (blocked.owned[D] || {}))), [], "حالةٌ قديمة ومحرّرٌ ممنوع: بقيت طبقاتُنا يتيمة");
  // والعلامةُ تُحفظ: الحالةُ بعد الدمج تعرف الطبقات.
  assert.strictEqual(on.owned[D][A.LAYERS_KNOWN], true, "الحالةُ بعد الدمج لا تعرف الطبقات");
});

test("[THM-01b] مزامنةٌ تأتي بالملفّ قبل حالته، وكتلةٌ لا ذكرَ لها في الحالة، ومحرّرٌ قديمٌ لا تملكه حالةٌ بلا علامة", () => {
  const D = "[محراب الداكنة]", LT = [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION], none = { sel: [], find: [], bands: [], borders: [], keys: [] };
  const X = A.desiredBlocks("teal", "", undefined, "#1E2A44"), Y = A.desiredBlocks("teal", "", undefined, "#3A1E2A");
  // هنا طُبّق ‏X والحالةُ تعرف الطبقات؛ وغيّره إلى ‏Y على جهازٍ آخر فوصل ملفُّه قبل حالته: محرّرٌ لم نكتبه هنا، فطبقاتُه من الملفّ.
  const here = A.mergeCustomizations({}, {}, X), fileY = A.mergeCustomizations({}, {}, Y).result;
  // والمنعُ أوّلًا: محرّرٌ ممنوعٌ تسكت الأداةُ عن طبقاته، فلا يكفي أنّها لا تقولها (مراجعةُ الاختبارات).
  assert.strictEqual(A.editorBlocker(fileY, here.owned, "dark"), "", "الملفُّ قبل حالته: قالت الأداةُ محرّرَ الجهاز الآخر للمستخدم");
  assert.deepStrictEqual(A.editorLeft(fileY, here.owned, "dark"), none, "الملفُّ قبل حالته: قيلت طبقاتُ الجهاز الآخر للمستخدم");
  const on = A.mergeCustomizations(fileY, here.owned, Y);
  assert.deepStrictEqual(LT.filter((k) => !(k in (on.owned[D] || {}))), [], "الملفُّ قبل حالته: طبقاتُ الجهاز الآخر لم تُعَدّ لنا");
  const back = A.mergeCustomizations(fileY, here.owned, A.desiredBlocks("teal", "")).result;
  assert.deepStrictEqual(LT.filter((k) => k in (back[D] || {})), [], "الملفُّ قبل حالته وأُرجع المحرّر للسمة: علقت طبقاتُ الجهاز الآخر");
  // وحالةٌ محفوظةٌ لا كتلةَ فيها للداكنة (الفيروزيُّ بلا محرّر): الأداةُ تقرأ الكتلةَ كما يقرؤها التطبيق.
  const light = { "[محراب الفاتحة]": { [A.LAYERS_KNOWN]: true } };
  assert.strictEqual(A.editorBlocker(fileY, light, "dark"), "", "كتلةٌ لا ذكرَ لها في الحالة: قالت الأداةُ لونَ محرّرنا للمستخدم");
  assert.deepStrictEqual(A.editorLeft(fileY, light, "dark"), none, "كتلةٌ لا ذكرَ لها في الحالة: قيلت طبقاتُنا للمستخدم");
  // وحالةٌ تعرف الكتلةَ ولا تملك المحرّرَ وبلا علامة، والملفُّ ببصمة محرّرٍ آخر: يُمحى القديمُ ولا يمنع الجديد.
  const accentOnly = { [D]: { focusBorder: "#000000" } };
  const nw = A.mergeCustomizations(A.mergeCustomizations({}, {}, X).result, accentOnly, Y);
  assert.strictEqual(nw.result[D]["editor.background"], Y[D]["editor.background"], "محرّرٌ قديمٌ لا تملكه الحالة منع الجديد");
  for (const k of LT) assert.strictEqual(nw.result[D][k], Y[D][k], `${k}: محرّرٌ قديمٌ لا تملكه الحالة: بقي على القديم`);
});

test("[THM-01b] لا تبنّيَ بلا بصمة محرّرنا: مفتاحُ البحث الوحيد ثبّته المستخدمُ بقيمة السمة يبقى له", () => {
  const D = "[محراب الداكنة]", fm = "editor.findMatchHighlightBackground", t = A.THEMES.dark;
  const v = t.layers[A.LAYER_KEYS.indexOf(fm)];
  assert.strictEqual(A.layersFor(A.fitEditor("#283040", t), t)[fm], v, "المحرّرُ لم يعد يكتب قيمةَ السمة: اختر غيرَه");
  // مجموعةُ البحث فيها طبقةٌ واحدةٌ نكتبها: مفتاحُه وحده يُكملها، فبلا البصمة كان يُعَدّ لنا ويُمحى (مراجعةُ الشيفرة).
  const cur = { [D]: { [fm]: v } };
  const on = A.mergeCustomizations(cur, {}, A.desiredBlocks("teal", "", undefined, "#283040"));
  assert.ok(!(fm in (on.owned[D] || {})), "مفتاحُ البحث الذي ثبّته عُدّ لنا");
  assert.deepStrictEqual(A.mergeCustomizations(on.result, on.owned, A.desiredBlocks("teal", "")).result, cur, "مُحي مفتاحُ البحث الذي ثبّته");
  // والبصمةُ بمفاتيحها الثلاثة معًا (كـ‏recoverOwned): خلفيّةُ المحرّر بقيمتنا والتبويبُ بيده لا تكفي (مراجعةُ الاختبارات).
  const want = A.desiredBlocks("teal", "", undefined, "#283040");
  const part = { [D]: { "editor.background": want[D]["editor.background"], "tab.activeBackground": "#123456", [fm]: v } };
  const po = A.mergeCustomizations(part, {}, want);
  assert.ok(!(fm in (po.owned[D] || {})), "بصمةٌ ناقصة: عُدّ مفتاحُ البحث الذي ثبّته لنا");
});

test("[THM-01b] ما تقوله الأداة: المجموعةُ التي تُركت وسببُها، والتوابعُ التي كتبها المستخدم، ولا شيءَ والمحرّرُ ممنوع", () => {
  const none = { sel: [], find: [], bands: [], borders: [], keys: [] };
  assert.deepStrictEqual(A.editorLeft({}, {}, "dark"), none);
  const cc = { "editor.findMatchBorder": "#FF0000", "terminal.foreground": "#FFFFFF",
    "[محراب الداكنة]": { "editor.wordHighlightBackground": "#FF000040", "editor.selectionBackground": "#FF000040", "tab.activeBackground": "#000000",
      "terminal.selectionBackground": "#FF000040" } };
  assert.deepStrictEqual(A.editorLeft(cc, {}, "dark"), { sel: ["editor.wordHighlightBackground", "editor.selectionBackground"], find: ["editor.findMatchBorder"], bands: [], borders: [], keys: ["tab.activeBackground", "terminal.selectionBackground", "terminal.foreground"] },
    "ما كتبه المستخدمُ من التوابع، ومن المجموعة كلُّه لا أوّلُه");
  assert.deepStrictEqual(A.editorLeft(cc, {}, "light"), { sel: [], find: ["editor.findMatchBorder"], bands: [], borders: [], keys: ["terminal.foreground"] }, "أعلى الملفّ يسري في السمتين");
  // وما كتبه في كتلة الفاتحة يُقال عنها وحدها، وخلفيّةُ الطرفيّة وحدَها تصل الأداةَ مفتاحًا (مراجعةُ الاختبارات).
  const lc = { "[محراب الفاتحة]": { "editor.findMatchBackground": "#FF000040", "terminal.background": "#FFFFFF" } };
  assert.deepStrictEqual(A.editorLeft(lc, {}, "light"), { sel: [], find: ["editor.findMatchBackground"], bands: [], borders: [], keys: ["terminal.background"] }, "كتلةُ الفاتحة لم تُقَل");
  assert.deepStrictEqual(A.editorLeft(lc, {}, "dark"), none, "قيل عن الداكنة ما كتبه في الفاتحة");
  // ما نملكه ليس منه.
  const first = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#101A2C"));
  assert.deepStrictEqual(A.editorLeft(first.result, first.owned, "dark"), none, "ما كتبناه قيل للمستخدم");
  // والمحرّرُ ممنوعٌ بنصّه: لذلك جملتُه، فلا تُقال التوابع.
  assert.deepStrictEqual(A.editorLeft({ "[محراب الداكنة]": { "editor.foreground": "#777777", "editor.selectionBackground": "#FF000040" } }, {}, "dark"), none, "توابعُ محرّرٍ ممنوعٍ قيلت");
  // وسطرُ لون التطبيق لا يقول طبقاتِ المحرّر: لها سطرُها.
  const desired = A.desiredBlocks("teal", "", undefined, "#101A2C");
  assert.deepStrictEqual(A.accentReport({ "editor.selectionBackground": "#FF000040", "editor.findMatchBorder": "#FF0000" }, {}, desired),
    { keys: [], left: [] }, "سطرُ لون التطبيق قال طبقاتِ المحرّر");
  // ‏[THM-01c-3] وخلفيّتا الشريطين مجموعةٌ ثالثة (أعلى الملفّ وفي الكتلة)، وإطاراهما يُقالان وحدهما ولا يُعَدّان من التوابع.
  const bc = { "editor.rangeHighlightBorder": "#FF0000", "[محراب الداكنة]": { "editor.findRangeHighlightBackground": "#FF000040", "editor.findRangeHighlightBorder": "#00FF00" } };
  assert.deepStrictEqual(A.editorLeft(bc, {}, "dark"), { sel: [], find: [], bands: ["editor.findRangeHighlightBackground"],
    borders: ["editor.findRangeHighlightBorder", "editor.rangeHighlightBorder"], keys: [] }, "الشريطان وإطاراهما");
  assert.deepStrictEqual(A.editorLeft(bc, {}, "light"), { ...none, borders: ["editor.rangeHighlightBorder"] }, "إطارٌ أعلى الملفّ يسري في السمتين");
  // وخلفيّةُ أحدهما أعلى الملفّ — حيث يقول سطرُ لون التطبيق ما كتبه المستخدم، وحذفُها يُعيد الشريطين — لا تُقال فيه: لها سطرُ المحرّر.
  // (الخلفيّتان معًا لا تكشفان: حذفُ إحداهما لا يُعيد شيئًا — مراجعةُ الاختبارات.)
  assert.deepStrictEqual(A.accentReport({ [A.BAND_KEYS[1]]: "#FF000040" }, {}, desired), { keys: [], left: [] },
    "سطرُ لون التطبيق قال خلفيّتَي الشريطين");
});

// ‏[THM-01c-4] فروعٌ لا تبلغها سمتا محراب (حذفُها لا يغيّر ناتجًا على العيّنة)، فتُختبَر بسماتٍ اصطناعيّةٍ فوق ‏#F5EFFF: الشرطُ 6 عن التحديد
// وعن النتيجة الحاليّة (والسمتان لا يحسم فيهما إلّا «بقيّةُ النتائج»)، وعودةُ منطقة البحث حين لا تكفي كثافةٌ لتتميّز.
test("[THM-01c-4] الشريطان بسمةٍ اصطناعيّة: لا يقاربان التحديدَ ولا النتيجةَ الحاليّة، ومنطقةُ البحث لا تصير مُصمَتةً إن تعذّر تميّزُها", () => {
  const ed = "#F5EFFF", t = A.THEMES.light, [SCOPE, RANGE] = A.BAND_KEYS;
  // شريطان بلون التحديد نفسِه.
  const teal = { ...t, bands: ["#0F7C6E40", "#0F7C6E30"] }, S = A.layersFor(ed, teal);
  const sel = overlay(S["editor.selectionBackground"], ed);
  for (const k of A.BAND_KEYS) assert.ok(dE(overlay(S[k], ed), sel) >= DE_ACCENT, `${k}=${S[k]}: يقارب التحديدَ في السمة الاصطناعيّة`);
  // والنتيجةُ الحاليّةُ بلون شريط السطر فوق المحرّر.
  const cur = overlay(t.bands[1], ed), C = A.layersFor(ed, { ...t, findMatch: [cur, t.findMatch[1]] });
  for (const k of A.BAND_KEYS) assert.ok(dE(overlay(C[k], ed), cur) >= DE_ACCENT, `${k}=${C[k]}: يقارب النتيجةَ الحاليّة في السمة الاصطناعيّة`);
  // وشريطان بلونٍ واحد: لا كثافةَ لمنطقة البحث تُميّز عنها شريطَ السطر، فتبقى حيث كانت.
  const one = { ...t, bands: ["#98B2CD30", "#98B2CD40"] }, O = A.layersFor(ed, one);
  const apart = (v) => { const g = overlay(v, ed); return Math.min(dE(overlay(O[RANGE], ed), g), dE(overlay(O[RANGE], g), g)); };
  assert.ok(apart(O[SCOPE]) < DE_SCOPE, "السمةُ الاصطناعيّة لا تبلغ فرعَ العودة");
  assert.strictEqual(O[SCOPE], "#98B2CD37", "منطقةُ البحث لم تعد إلى حيث كانت");
});

// ‏[THM-01c-3] المجموعةُ الثالثة في الدمج: خلفيّةُ أحد الشريطين كتبها المستخدمُ تُبقيهما له (لا يُكتب الآخر)، ولا تمنع التحديدَ
// ولا البحث؛ وإطارُهما لا يمنعهما ويبقى له؛ ومجموعةُ البحث تبقى بإطارها (قاعدةُ الحضور).
test("[THM-01c-3] الدمج: خلفيّتا الشريطين مجموعةٌ مستقلّة، وإطاراهما لا يمنعانهما", () => {
  const D = "[محراب الداكنة]", want = A.desiredBlocks("teal", "", undefined, "#101A2C"), ours = want[D];
  const [SCOPE, RANGE] = A.BAND_KEYS;
  assert.ok(SCOPE in ours && RANGE in ours, "لا تُكتب خلفيّتا الشريطين");
  const darkOf = (user) => A.mergeCustomizations(user, {}, want).result[D] || {};
  const bg = darkOf({ [D]: { [RANGE]: "#FF000040" } });
  assert.strictEqual(bg[RANGE], "#FF000040");
  assert.ok(!(SCOPE in bg), "كُتبت منطقةُ البحث بجوار شريطٍ كتبه المستخدم");
  for (const k of [...A.LAYER_GROUPS[0], A.LAYER_KEYS[6]]) assert.strictEqual(bg[k], ours[k], `${k}: منعه الشريط`);
  // وأعلى الملفّ كذلك.
  assert.ok(!(RANGE in darkOf({ [SCOPE]: "#FF000040" })) && !(SCOPE in darkOf({ [SCOPE]: "#FF000040" })), "خلفيّةٌ أعلى الملفّ لم تمنع المجموعة");
  // والإطارُ وحدَه: يتبعان، ويبقى إطارُه.
  const br = darkOf({ [D]: { "editor.rangeHighlightBorder": "#FF0000", "editor.findRangeHighlightBorder": "#00FF00" } });
  assert.strictEqual(br[RANGE], ours[RANGE], "إطارُ الشريط منعه");
  assert.strictEqual(br[SCOPE], ours[SCOPE], "إطارُ منطقة البحث منعها");
  assert.strictEqual(br["editor.rangeHighlightBorder"], "#FF0000");
  // وإطارُ النتيجة الحاليّة يبقى يمنع مجموعةَ البحث وحدها.
  const fb = darkOf({ [D]: { "editor.findMatchBorder": "#FF0000" } });
  assert.ok(!(A.LAYER_KEYS[6] in fb) && fb[RANGE] === ours[RANGE], "إطارُ النتيجة الحاليّة: البحثُ كُتب أو منع الشريطين");
  // ومحرّرٌ من الملفّ بلا حالة: الشريطان لنا معه (‏recoverOwned)، فيُمحيان مع إعادة اللون.
  const first = A.mergeCustomizations({}, {}, want);
  const back = A.mergeCustomizations(first.result, A.recoverOwned(first.result, ""), A.desiredBlocks("teal", ""));
  assert.deepStrictEqual(back.result, {}, "بقي من الشريطين شيءٌ بعد إعادة اللون بلا حالة");
  // وشريطٌ ثبّته المستخدمُ بيده بقيمتنا نفسِها، والحالةُ لا تملكه: له لا لنا — لا تُكتب منطقةُ البحث بجواره، وتقوله الأداة، ولا يُمحى
  // بإعادة اللون (مراجعةُ الاختبارات: طبقاتُ المستخدم بـ‏LAYER_KEYS وحدها كانت تمحوه).
  const pin = { [D]: { [RANGE]: ours[RANGE] } };
  const pinned = A.mergeCustomizations(pin, {}, want);
  assert.ok(!(SCOPE in pinned.result[D]) && !(RANGE in (pinned.owned[D] || {})), "شريطٌ ثبّته المستخدمُ بقيمتنا عُدّ لنا");
  assert.deepStrictEqual(A.editorLeft(pinned.result, pinned.owned, "dark").bands, [RANGE], "شريطٌ ثبّته المستخدمُ لم يُقَل");
  const unpin = A.mergeCustomizations(pinned.result, pinned.owned, A.desiredBlocks("teal", "")).result;
  assert.deepStrictEqual(unpin, pin, "إعادةُ اللون محت شريطًا ثبّته المستخدم");
});

test("[AC-06] التفعيل: تغييرُ لون المحرّر يُطبَّق، وإفراغُه يعيد السمة", async () => {
  const f = fakeVscode({});
  A.activateAccent(f.vs, f.context); await settle();
  f.cfg["mihrab.appearance.editorColor"] = "#101A2C"; f.fire("mihrab.appearance.editorColor"); await settle();
  assert.strictEqual((dark(f) || {})["editor.background"], "#101A2C", "لونُ المحرّر لم يُطبَّق");
  f.cfg["mihrab.appearance.editorColor"] = ""; f.fire("mihrab.appearance.editorColor"); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined, "بقي لونُ المحرّر بعد إفراغه");
});

test("[AC-06] لونُ المحرّر تغيّر أثناء التطبيق بلا حدثٍ يصل (نافذةٌ أخرى) يُعاد له التطبيق", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, {
    onWrite: (n, cfg) => { if (n === 1) cfg["mihrab.appearance.editorColor"] = "#101A2C"; },
  });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual((dark(f) || {})["editor.background"], "#101A2C", "لونُ المحرّر الذي تغيّر أثناء التطبيق لم يُطبَّق");
});

test("[AC-06] حالةٌ ضاعت: مفاتيحُ المحرّر في الملفّ تُعرَف لنا ببصمتها ولو تغيّر اللونُ أو أُفرغ", () => {
  const current = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, "#101A2C")).result;
  // الإعدادُ صار فارغًا بعد أن ضاعت الحالة (مزامنةٌ، أو settings.json منسوخ): يُمحى ما كتبناه لا يعلَق.
  const owned = A.recoverOwned(current, "");
  assert.strictEqual((owned["[محراب الداكنة]"] || {})["editor.background"], "#101A2C", "لونُ المحرّر في الملفّ لم يُعرَف لنا");
  assert.deepStrictEqual(A.mergeCustomizations(current, owned, A.desiredBlocks("teal", "")).result, {}, "بقيت مفاتيحُ المحرّر بعد إفراغه");
  // وما كتبه المستخدمُ بيده لا يُعرَف لنا: خلفيّةٌ وحدها، أو تبويبٌ بلونٍ آخر، أو سطرٌ حاليٌّ ليس بفرق السمة.
  for (const b of [{ "editor.background": "#101A2C" }, { "editor.background": "#101A2C", "tab.activeBackground": "#000000", "editor.lineHighlightBackground": "#172436" },
    { "editor.background": "#101A2C", "tab.activeBackground": "#101A2C", "editor.lineHighlightBackground": "#202020" }]) {
    assert.deepStrictEqual(A.recoverOwned({ "[محراب الداكنة]": b }, ""), {}, `عُرف للمستخدم ما ليس لنا: ${JSON.stringify(b)}`);
  }
});

test("[THM-01b] بصمةٌ بلون السمة أو بمحرّرٍ لا يُقرأ أو بغير صيغة #RRGGBB ليست لنا: لا تُستعاد مع حالةٍ ضاعت، ولا يتبنّاها الدمج", () => {
  // شروطُ ‏editorStampOwned: لونُ السمة لا نكتبه (‏editorCustomizations لا تكتب له شيئًا)، ولا نكتب محرّرًا لا يُقرأ، ولا لونًا
  // بغير ‎#RRGGBB‎. فبصمةٌ كاملةٌ بأحدها كتبها المستخدمُ بيده. والدمجُ يسأل البصمةَ نفسَها حين لا تعرف الحالةُ محرّرَ الملفّ
  // (‏adoptedLayers): بلا علامة، أو بعلامةٍ ومحرّرٍ آخر — فيُحرَس الطريقان، والدمجُ بفرعَيه، بلا محرّرٍ مطلوب وبمحرّر.
  // تُجمع المخالفاتُ كلُّها ثمّ تُقال، فشرطٌ سقط يُري كلَّ طريقٍ سقط فيه لا أوّلَها وحده.
  const bad = [];
  const tryOr = (where, f) => { try { return f(); } catch (e) { bad.push(`${where}: رمى: ${e.message}`); return null; } };
  for (const t of ["dark", "light"]) {
    const th = A.THEMES[t], D = `[${th.label}]`, ok = A.fitEditor("#283040", th), grey = t === "dark" ? "#808080" : "#5A5A5A";
    const stamp = (e, base = e) => ({ "editor.background": e, "tab.activeBackground": e, "editor.lineHighlightBackground": A.lineHighlightOf(base, th), "terminal.background": e });
    // الضابط: البناءُ نفسه بمحرّرٍ نكتبه يُعَدّ لنا في الطريقين، فلا يصير ما تحته أخضرَ بلا معنى إن تغيّر شكلُ البصمة.
    assert.ok(Object.keys(A.recoverOwned({ [D]: stamp(ok) }, "")[D] || {}).length, `${D}: بصمةُ ${ok} التي نكتبها لم تُستعَد: تغيّر شكلُ البصمة`);
    assert.ok(A.mergeCustomizations({ [D]: stamp(ok) }, {}, A.desiredBlocks("teal", "")).adopted[D], `${D}: بصمةُ ${ok} التي نكتبها لم يتبنّها الدمج: تغيّر شكلُ البصمة`);
    assert.ok(!A.editorReadable(grey, th), `${D}: ${grey} صار مقروءًا: اختر غيرَه`);
    const states = [["بلا علامة", {}], ["بعلامةٍ ومحرّرٍ آخر", { [D]: { [A.LAYERS_KNOWN]: true, "editor.background": ok } }]];
    const wants = [["بلا محرّرٍ مطلوب", A.desiredBlocks("teal", "")], ["بمحرّرٍ مطلوب", A.desiredBlocks("teal", "", undefined, "#283040")]];
    for (const [why, b] of [["بلون السمة", stamp(th.editor)], ["لا يُقرأ", stamp(grey)], ["بغير صيغة #RRGGBB", stamp("#283040AA", "#283040")]]) {
      const cur = { [D]: b };
      const rec = tryOr(`${D} ${why}: الاستعادة`, () => A.recoverOwned(cur, ""));
      if (rec && Object.keys(rec).length) bad.push(`${D} ${why}: حالةٌ ضاعت فعُدّت بصمتُه لنا`);
      for (const [sl, owned] of states) for (const [wl, want] of wants) {
        const at = `${D} ${why}، ${sl}، ${wl}`;
        const on = tryOr(`${at}: الدمج`, () => A.mergeCustomizations(cur, owned, want));
        if (!on) continue;
        if (Object.keys(on.adopted).length) bad.push(`${at}: دمجٌ تبنّى بصمتَه`);
        for (const k of Object.keys(b)) if ((on.result[D] || {})[k] !== b[k]) bad.push(`${at}: ${k}: مُحي أو كُتب فوقه`);
      }
    }
  }
  assert.deepStrictEqual(bad, [], bad.join("\n"));
});

test("[9b] لونُ المحرّر لكلّ سمة: إعدادان بصيغة ‎#RRGGBB‎ للمستخدم وحدَه، والقديمُ مُهمَلٌ يدلّ عليهما", () => {
  const props = JSON.parse(fs.readFileSync(path.join(__dirname, "package.json"), "utf8")).contributes.configuration.properties;
  for (const [t, name] of [["dark", "الداكنة"], ["light", "الفاتحة"]]) {
    const key = A.SECTION + "." + A.EDITOR_KEYS[t];
    const p = props[key];
    assert.ok(p, `${key}: غائب`);
    assert.deepStrictEqual([p.type, p.default, p.scope], ["string", "", "application"], `${key}: النوعُ والافتراضُ والنطاق`);
    const re = new RegExp(p.pattern);
    assert.ok(re.test("") && re.test("#3a7BD5") && !re.test("#FFF") && !re.test("3A7BD5") && !re.test("#3A7BD5FF"), `${key}: الصيغة`);
    assert.match(p.markdownDescription, new RegExp(`سِمة محراب ${name}`), `${key}: الوصفُ لا يسمّي سمتَه`);
    assert.match(p.markdownDescription, /#mihrab\.appearance\.editorColor#/, `${key}: الوصفُ لا يذكر الإعدادَ القديمَ احتياطًا`);
    assert.match(p.markdownDescription, /`editor\.background`/, `${key}: الوصفُ لا يقول متى لا يُطبَّق`);
    assert.doesNotMatch(p.markdownDescription, /\[(AC|9b)/, `${key}: وسمٌ داخليٌّ في الوصف`);
  }
  const old = props[A.SECTION + "." + A.EDITOR_KEY];
  for (const f of ["deprecationMessage", "markdownDeprecationMessage"]) {
    assert.match(old[f] || "", /editorColorDark[\s\S]*editorColorLight/, `editorColor: ${f} لا يدلّ على الإعدادين`);
  }
});

test("[9b] لونُ كلّ سمة: إعدادُها يغلب، والفارغُ يأخذ القديم، وبلا شيءٍ لونُ السمة", () => {
  assert.deepStrictEqual(A.editorFor({ legacy: "", dark: "", light: "" }), { dark: "", light: "" });
  assert.deepStrictEqual(A.editorFor({ legacy: "#101A2C", dark: "", light: "" }), { dark: "#101A2C", light: "#101A2C" }, "القديمُ لم يبقَ للسمتين");
  assert.deepStrictEqual(A.editorFor({ legacy: "#101A2C", dark: "#202020", light: "" }), { dark: "#202020", light: "#101A2C" }, "إعدادُ السمة لا يغلب القديم");
  assert.deepStrictEqual(A.editorFor({ legacy: "", dark: "", light: "#F4F0E0" }), { dark: "", light: "#F4F0E0" }, "لونُ الفاتحة تسرّب إلى الداكنة");
  // وما ليس نصًّا في الإعدادات (يدويٌّ تالف) يُقرأ فارغًا.
  const conf = { get: (k, d) => ({ editorColor: 7, editorColorDark: "#202020", editorColorLight: null })[k] ?? d };
  assert.deepStrictEqual(A.editorSettings(conf), { legacy: "", dark: "#202020", light: "" });
  // وما كُتب بيدٍ في الملفّ ولم يمرّ بالصيغة فارغٌ كذلك: يأخذ القديمَ لا لونَ السمة (مراجعةُ الشيفرة).
  const bad = { get: (k, d) => ({ editorColor: "#101A2C", editorColorDark: "#FFF", editorColorLight: " " })[k] ?? d };
  assert.deepStrictEqual(A.editorFor(A.editorSettings(bad)), { dark: "#101A2C", light: "#101A2C" }, "قيمةٌ غيرُ صالحةٍ أسقطت القديم");
  // وما كان يُطبَّق في 1.143 يبقى: بلا ‏#، أو بمسافاتٍ حوله.
  for (const v of ["3a7bd5", " #3A7BD5 "]) {
    const old = { get: (k, d) => (k === "editorColor" ? v : d) };
    assert.strictEqual(A.editorFor(A.editorSettings(old)).dark, v, `قديمٌ كان يُطبَّق اختفى بالترقية: ${JSON.stringify(v)}`);
    assert.strictEqual(A.editorCustomizations(v, A.THEMES.dark)["editor.background"], A.fitEditor("#3A7BD5", A.THEMES.dark));
  }
});

test("[9b] لكلّ سمةٍ لونُها في كتلتها: لا يُقرَّب لونُ سمةٍ في الأخرى، والفارغُ لا يكتب فيها شيئًا", () => {
  const blocks = A.desiredBlocks("teal", "", undefined, { dark: "#101A2C", light: "#F4F0E0" });
  assert.strictEqual(blocks["[محراب الداكنة]"]["editor.background"], "#101A2C");
  assert.strictEqual(blocks["[محراب الفاتحة]"]["editor.background"], A.fitEditor("#F4F0E0", A.THEMES.light), "الفاتحةُ أخذت لونَ الداكنة");
  assert.notStrictEqual(blocks["[محراب الفاتحة]"]["editor.background"], A.fitEditor("#101A2C", A.THEMES.light), "الفاتحةُ أخذت لونَ الداكنة");
  const darkOnly = A.desiredBlocks("teal", "", undefined, { dark: "#101A2C", light: "" });
  assert.ok(!("[محراب الفاتحة]" in darkOnly), "كُتب في الفاتحة ولا لونَ لها: " + JSON.stringify(darkOnly));
  // والنصُّ الواحدُ ما زال للسمتين (المستدعون القدامى والاختبارُ الحيّ).
  assert.deepStrictEqual(A.desiredBlocks("teal", "", undefined, "#101A2C"), A.desiredBlocks("teal", "", undefined, { dark: "#101A2C", light: "#101A2C" }));
});

test("[9b] خلفيّةُ محرّرٍ كتبها المستخدمُ أعلى الملفّ (لكلّ السمات): لا يُكتب فوقها في كتلة السمة ولا توابعُها", () => {
  const want = A.desiredBlocks("teal", "", undefined, "#101A2C");
  const r = A.mergeCustomizations({ "editor.background": "#000000" }, {}, want).result;
  assert.ok(!("[محراب الداكنة]" in r) && !("[محراب الفاتحة]" in r), "كتلةُ السمة غلبت خلفيّةَ المستخدم: " + JSON.stringify(r));
  assert.strictEqual(r["editor.background"], "#000000");
  // وتابعٌ كتبه أعلى الملفّ (الطرفيّة): يبقى له، والمحرّرُ يُكتب.
  const t = A.mergeCustomizations({ "terminal.background": "#000000" }, {}, want).result["[محراب الداكنة]"] || {};
  assert.ok(!("terminal.background" in t) && t["editor.background"] === "#101A2C", "كُتبت طرفيّةٌ فوق ما كتبه المستخدمُ أعلى الملفّ: " + JSON.stringify(t));
  for (const k of ["tab.activeBackground", "editor.lineHighlightBackground"]) {
    const b = A.mergeCustomizations({ [k]: "#000000" }, {}, want).result["[محراب الداكنة]"] || {};
    assert.ok(!(k in b) && b["editor.background"] === "#101A2C", `كُتب ${k} فوق ما كتبه المستخدمُ أعلى الملفّ: ` + JSON.stringify(b));
  }
  // وخلفيّةٌ كُتبت أعلى الملفّ بعد أن كتبنا: يُمحى ما كتبناه ويبقى لونُه — بالملكيّة المحفوظة، وبالمستعادة بعد ضياع الحالة.
  const first = A.mergeCustomizations({}, {}, want);
  const later = { ...first.result, "editor.background": "#000000" };
  for (const owned of [first.owned, A.recoverOwned(later, "")]) {
    assert.deepStrictEqual(A.mergeCustomizations(later, owned, want).result, { "editor.background": "#000000" }, "بقي لونُنا فوق خلفيّةٍ كُتبت بعده");
  }
});

test("[9b] التفعيل: كلُّ إعدادٍ من الاثنين يُطبَّق في سمته، والقديمُ يبقى للسمة الفارغة", async () => {
  const f = fakeVscode({ "mihrab.appearance.editorColor": "#101A2C" });
  A.activateAccent(f.vs, f.context); await settle();
  const light = (x) => (x.cfg["workbench.colorCustomizations"] || {})["[محراب الفاتحة]"] || {};
  assert.strictEqual((dark(f) || {})["editor.background"], "#101A2C", "القديمُ لم يُطبَّق");
  f.cfg["mihrab.appearance.editorColorDark"] = "#202838"; f.fire("mihrab.appearance.editorColorDark"); await settle();
  assert.strictEqual((dark(f) || {})["editor.background"], A.fitEditor("#202838", A.THEMES.dark), "تغييرُ الداكنة لم يُطبَّق");
  assert.strictEqual(light(f)["editor.background"], A.fitEditor("#101A2C", A.THEMES.light), "الفاتحةُ لم تبقَ على القديم");
  f.cfg["mihrab.appearance.editorColorLight"] = "#F4F0E0"; f.fire("mihrab.appearance.editorColorLight"); await settle();
  assert.strictEqual(light(f)["editor.background"], A.fitEditor("#F4F0E0", A.THEMES.light), "تغييرُ الفاتحة لم يُطبَّق");
  delete f.cfg["mihrab.appearance.editorColor"]; f.cfg["mihrab.appearance.editorColorDark"] = ""; f.cfg["mihrab.appearance.editorColorLight"] = "";
  f.fire("mihrab.appearance.editorColorLight"); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined, "بقي لونُ المحرّر بعد إفراغ الثلاثة");
});

for (const k of ["editorColorDark", "editorColorLight"]) {
  test(`[9b] ‏${k} تغيّر أثناء التطبيق بلا حدثٍ يصل (نافذةٌ أخرى) يُعاد له التطبيق`, async () => {
    const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, {
      onWrite: (n, cfg) => { if (n === 1) cfg["mihrab.appearance." + k] = "#101A2C"; },
    });
    A.activateAccent(f.vs, f.context); await settle();
    const block = (f.cfg["workbench.colorCustomizations"] || {})[k.endsWith("Dark") ? "[محراب الداكنة]" : "[محراب الفاتحة]"] || {};
    assert.ok("editor.background" in block, `${k} الذي تغيّر أثناء التطبيق لم يُطبَّق: ` + JSON.stringify(block));
  });
}

test("[9b] حالةٌ ضاعت ولونا السمتين مختلفان، أو الداكنةُ وحدها: يُعرَف ما كتبناه لنا فيُمحى", () => {
  for (const ed of [{ dark: "#101A2C", light: "#F4F0E0" }, { dark: "#101A2C", light: "" }]) {
    const current = A.mergeCustomizations({}, {}, A.desiredBlocks("teal", "", undefined, ed)).result;
    const owned = A.recoverOwned(current, "");
    assert.deepStrictEqual(A.mergeCustomizations(current, owned, A.desiredBlocks("teal", "")).result, {}, "بقيت مفاتيحُ المحرّر: " + JSON.stringify(ed));
  }
});

test("[AC-01] التفعيل: تغييران سريعان بالترتيب — الأخيرُ يغلب بلا بقايا", async () => {
  const f = fakeVscode({});
  A.activateAccent(f.vs, f.context); await settle();
  f.cfg["mihrab.appearance.accentColor"] = "lapis"; f.fire("mihrab.appearance.accentColor");
  f.cfg["mihrab.appearance.accentColor"] = "teal"; f.fire("mihrab.appearance.accentColor");
  await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined);
});

test("[AC-01] التفعيل: إعدادٌ تغيّر أثناء التطبيق بلا حدثٍ يصل (نافذةٌ أخرى) يُعاد له التطبيق", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, {
    onWrite: (n, cfg) => { if (n === 1) cfg["mihrab.appearance.accentColor"] = "amethyst"; },
  });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(dark(f).focusBorder, A.ACCENTS.find((a) => a.id === "amethyst").dark);
});

test("[AC-01] التفعيل: حالةٌ غائبةٌ والملفُّ بلونٍ قديم — يُستعاد ويُبدَّل", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "carnelian", "workbench.colorCustomizations": A.desiredBlocks("emerald", "") });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(dark(f).focusBorder, A.ACCENTS.find((a) => a.id === "carnelian").dark);
  assert.deepStrictEqual(f.cfg["workbench.colorCustomizations"], A.desiredBlocks("carnelian", ""));
});

test("[AC-01] التفعيل: تخصيصاتُ مساحة العمل لا تُنسخ إلى الإعدادات العامّة", async () => {
  const ws = { "workbench.colorCustomizations": { "[محراب الداكنة]": { "editor.background": "#111111" } } };
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" }, { workspace: ws });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(dark(f).focusBorder, "#BE8F3F");
  assert.ok(!("editor.background" in dark(f)), JSON.stringify(dark(f)));
});

test("[AC-01] التفعيل: كتابةٌ فشلت مرّةً لا تُعلِق اللونَ القديم", async () => {
  let fail = false;
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, {
    beforeWrite: () => { if (fail) { fail = false; throw new Error("settings.json تالف"); } },
  });
  const errors = [], orig = console.error;
  console.error = (...a) => errors.push(a.join(" "));
  try {
    A.activateAccent(f.vs, f.context); await settle();
    fail = true;
    f.cfg["mihrab.appearance.accentColor"] = "emerald"; f.fire("mihrab.appearance.accentColor"); await settle();
    assert.ok(errors.some((e) => e.includes("settings.json تالف")), "الخطأُ يُسجَّل");
    f.fire("mihrab.appearance.accentColor"); await settle(); // إعادةٌ بعد إصلاح الملفّ
    assert.strictEqual(dark(f).focusBorder, A.ACCENTS.find((a) => a.id === "emerald").dark);
    // وبعد نجاح الكتابة تعود الملكيّةُ إلى الجديد وحده — لا اتّحادٌ يكبر مع كلّ تبديل.
    assert.deepStrictEqual(f.store["mihrab.accent.owned"], known(A.desiredBlocks("emerald", "")));
    f.cfg["mihrab.appearance.accentColor"] = "teal"; f.fire("mihrab.appearance.accentColor"); await settle();
    assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined);
  } finally {
    console.error = orig;
  }
});


test("[THM-01b] التفعيل: كتابةٌ فشلت مع حالةٍ لا تعرف الطبقات لا تُعلِق طبقاتِ المحرّر القديم", async () => {
  const D = "[محراب الداكنة]", LT = [...A.WRITTEN_LAYERS, A.TERMINAL_SELECTION];
  const old = A.desiredBlocks("teal", "", undefined, "#1E2A44");
  const file = A.mergeCustomizations({}, {}, old).result;
  const stale = Object.fromEntries(Object.entries(old).map(([blk, ks]) => [blk, Object.fromEntries(Object.entries(ks).filter(([k]) => !LT.includes(k)))]));
  let fail = true;
  const f = fakeVscode({ "mihrab.appearance.editorColor": "#3A1E2A", "workbench.colorCustomizations": file }, {
    beforeWrite: () => { if (fail) { fail = false; throw new Error("settings.json تالف"); } },
  });
  f.store["mihrab.accent.owned"] = stale;
  const orig = console.error;
  console.error = () => {};
  try {
    A.activateAccent(f.vs, f.context); await settle();
    assert.strictEqual(fail, false, "لم تُجرَّب الكتابةُ الفاشلة");
    f.fire("mihrab.appearance.editorColor"); await settle(); // إعادةٌ بعد إصلاح الملفّ
    const next = A.desiredBlocks("teal", "", undefined, "#3A1E2A")[D];
    for (const k of LT) assert.strictEqual((dark(f) || {})[k], next[k], `${k}: كتابةٌ فشلت: علقت طبقةُ المحرّر القديم`);
  } finally {
    console.error = orig;
  }
});

function fakeQuickPick() {
  const h = {};
  return {
    h, items: [], activeItems: [], selectedItems: [], shown: false,
    onDidChangeActive: (fn) => { h.active = fn; }, onDidAccept: (fn) => { h.accept = fn; }, onDidHide: (fn) => { h.hide = fn; },
    show() { this.shown = true; }, hide() { void h.hide(); }, dispose() {},
  };
}

test("[AC-01] القائمة: الإغلاقُ بلا اختيار يعيد اللونَ السابق بعد المعاينة", async () => {
  const qp = fakeQuickPick();
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" }, { quickPick: qp });
  A.activateAccent(f.vs, f.context); await settle();
  const done = f.commands[A.CHOOSE_CMD]();
  qp.h.active([qp.items.find((i) => i.id === "lapis")]); await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "lapis", "معاينة");
  qp.hide();
  assert.strictEqual(await done, false);
  await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "amber");
});

test("[AC-01] القائمة: Enter والمرشِّحُ لا يطابق شيئًا — يعود السابق", async () => {
  const qp = fakeQuickPick();
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" }, { quickPick: qp });
  A.activateAccent(f.vs, f.context); await settle();
  const done = f.commands[A.CHOOSE_CMD]();
  qp.h.active([qp.items.find((i) => i.id === "lapis")]); await settle();
  qp.activeItems = []; qp.selectedItems = [];
  await qp.h.accept();
  assert.strictEqual(await done, false);
  await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "amber");
});

test("[AC-02] القائمة: «لونٌ مخصَّص…» يفتح أداةَ الالتقاط — اعتمادُها يكتب، وإلغاؤها يعيد ما قبل معاينة القائمة", async () => {
  let qp = fakeQuickPick();
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" }, { quickPick: qp });
  A.activateAccent(f.vs, f.context); await settle();
  let done = f.commands[A.CHOOSE_CMD]();
  qp.selectedItems = [qp.items.find((i) => i.id === A.CUSTOM_ID)];
  const first = qp.h.accept(); // يعود حين تُغلَق الأداة
  await settle();
  assert.strictEqual(f.panels.length, 1, "لم تُفتح الأداة");
  await f.panels[0].send({ type: "preview", hex: "#FF0000" });
  await f.panels[0].send({ type: "accept", hex: "#FF0000" });
  await first;
  assert.strictEqual(await done, true);
  await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.customAccentColor"], "#FF0000");
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "custom");
  assert.strictEqual(dark(f).focusBorder, "#FC5454");
  // القائمةُ عاينت البنفسجيّ ثمّ فُتحت الأداة: يعود اللازورديُّ قبل الأداة، وإلغاؤها يُبقيه.
  qp = fakeQuickPick();
  const g = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, { quickPick: qp });
  A.activateAccent(g.vs, g.context); await settle();
  done = g.commands[A.CHOOSE_CMD]();
  qp.h.active([qp.items.find((i) => i.id === "amethyst")]); await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.accentColor"], "amethyst", "معاينة");
  qp.selectedItems = [qp.items.find((i) => i.id === A.CUSTOM_ID)];
  const opened = qp.h.accept();
  await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.accentColor"], "lapis", "معاينةُ القائمة تُعاد قبل الأداة");
  assert.match(g.panels[0].webview.html, /"preset":"lapis"/, "الأداةُ تبدأ من اللون السابق");
  await g.panels[0].send({ type: "preview", hex: "#00AA00" });
  assert.strictEqual(g.cfg["mihrab.appearance.accentColor"], "custom");
  await g.panels[0].send({ type: "cancel" });
  await opened;
  assert.strictEqual(await done, false);
  await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.accentColor"], "lapis");
  assert.ok(!("mihrab.appearance.customAccentColor" in g.cfg), "بقيت القيمةُ المخصَّصةُ بعد الإلغاء");
});

test("[AC-02] معاينةُ أداةٍ لم تُعتمَد ولم تُلغَ (انهار المضيف) يعود ما قبلها عند الإقلاع", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "custom", "mihrab.appearance.customAccentColor": "#C04080" });
  f.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "" };
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "lapis");
  assert.ok(!("mihrab.appearance.customAccentColor" in f.cfg));
  assert.ok(!(A.PICKER_PENDING_KEY in f.store) || f.store[A.PICKER_PENDING_KEY] === undefined);
  assert.strictEqual(dark(f).focusBorder, "#5B95E5", "ويُطبَّق اللونُ المُعاد");
  // وحالةٌ تالفةٌ لا تُكتب.
  const g = fakeVscode({ "mihrab.appearance.accentColor": "amber" });
  g.store[A.PICKER_PENDING_KEY] = "oops";
  A.activateAccent(g.vs, g.context); await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.accentColor"], "amber");
});

test("[T1173] إقلاعٌ بحالةٍ عالقةٍ من العطب في بناءٍ بلا زجاج: اللونان يعودان وتُمحى الحالة", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "custom", "mihrab.appearance.customAccentColor": "#C04080",
    "mihrab.appearance.editorColorDark": "#331020" }, { noGlass: true });
  // الكثافةُ زامنها المستخدمُ من المكتب ثمّ حُذفت من ملفّه: استعادتُها كانت ترمي عند كلّ إقلاع.
  f.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "", look: { frosted: null, opacity: 60, glow: null },
    editor: { dark: null, light: null, legacy: null } };
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "lapis");
  assert.ok(!("mihrab.appearance.editorColorDark" in f.cfg), "لونُ المحرّر المعايَنُ بقي");
  assert.ok(!("workbench.modernUIFrostedGlassOpacity" in f.cfg));
  assert.strictEqual(f.store[A.PICKER_PENDING_KEY], undefined, "الحالةُ باقيةٌ: تعود عند كلّ إقلاع");
});

test("[AC-03/04] والمظهرُ الذي عاينته الأداةُ يعود عند الإقلاع: المكتوبُ كما كان، وغيرُ المكتوب يُمحى", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis", "workbench.modernUIFrostedGlass": false,
    "workbench.modernUIFrostedGlassOpacity": 50, "mihrab.appearance.glowStrength": 20 });
  f.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "", look: { frosted: null, opacity: 90, glow: null } };
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.cfg["workbench.modernUIFrostedGlassOpacity"], 90);
  assert.ok(!("workbench.modernUIFrostedGlass" in f.cfg), "الزجاجُ المُطفأُ في المعاينة بقي");
  assert.ok(!("mihrab.appearance.glowStrength" in f.cfg), "قوّةُ المعاينة بقيت");
  // وحالةٌ من قبل هذا الحقل (بلا ‏look) لا تمسّ المظهر.
  const g = fakeVscode({ "mihrab.appearance.accentColor": "lapis", "mihrab.appearance.glowStrength": 20 });
  g.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "" };
  A.activateAccent(g.vs, g.context); await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.glowStrength"], 20);
});

test("[AC-02] القائمةُ تنتظر معاينتَها قبل فتح الأداة، وأداةٌ مفتوحةٌ تُبرَز بدل القائمة", async () => {
  const qp = fakeQuickPick();
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, { quickPick: qp, writeDelay: 60 });
  A.activateAccent(f.vs, f.context); await settle();
  const done = f.commands[A.CHOOSE_CMD]();
  qp.h.active([qp.items.find((i) => i.id === "amethyst")]);
  await new Promise((r) => setTimeout(r, 140)); // انطلقت المعاينةُ (‎120ms‎) وكتابتُها معلّقة (‎60ms‎)
  qp.selectedItems = [qp.items.find((i) => i.id === A.CUSTOM_ID)];
  void qp.h.accept();
  await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "lapis", "معاينةُ القائمة انتهت بعد أن قرأت الأداةُ «السابق»");
  assert.strictEqual(f.panels.length, 1);
  // القائمةُ وهي مفتوحة: تُبرَز الأداةُ ولا تُفتح قائمة.
  const again = f.commands[A.CHOOSE_CMD]();
  assert.strictEqual(f.panels[0].revealed, 1);
  f.panels[0].dispose();
  assert.strictEqual(await again, false);
  assert.strictEqual(await done, false);
  await settle();
});

// ── [AC-03/04] مظهرُ الزجاج: قوّةُ التوهّج وكثافةُ الزجاج ──
// القيمُ حرفيّة (نسبةٌ ‏‎0–100‎ وبايتُها): الحَكَمُ المستقلُّ عن ‏glowFor هو حارسُ L0 ‏_accent_look بنموذج Python
// (‏_glass_contrast وأخواتُه — تنفيذٌ آخرُ للمزج والتباين، لا هذه الوحدة).

test("[AC-03] المظهر: الإعداداتُ تُقصَر على مداها، وغيرُ العدد افتراضُه", () => {
  assert.deepStrictEqual(A.lookOf(undefined, undefined, undefined), { frosted: true, opacity: 80, glow: 100 });
  assert.deepStrictEqual(A.lookOf(false, 10, 150), { frosted: false, opacity: 50, glow: 100 });
  assert.deepStrictEqual(A.lookOf(true, 120, -5), { frosted: true, opacity: 100, glow: 0 });
  assert.deepStrictEqual(A.lookOf("x", "70", NaN), { frosted: true, opacity: 80, glow: 100 });
  // الكثافةُ كما هي (المنبعُ لا يقرّبها)، والقوّةُ عددٌ صحيح.
  assert.deepStrictEqual(A.lookOf(true, 64.6, 39.5), { frosted: true, opacity: 64.6, glow: 40 });
  assert.deepStrictEqual(A.DEFAULT_LOOK, { frosted: true, opacity: 80, glow: 100 });
});

test("[AC-04] نموذجُ الزجاج بالمظهر: الكثافةُ نقطةً بنقطة، والتوهّجاتُ الأربعُ تُضرَب في الشفافيّة", () => {
  const G = A.glassFor(80, 1);
  for (const [k, v] of Object.entries({ tint: 0.45, teal: 0.55, bottom: 0.3, tealInactive: 0.3, bottomInactive: 0.15 })) {
    assert.ok(Math.abs(G[k] - v) < 1e-12, `${k}: ${G[k]}`);
  }
  const L = A.glassFor(50, 0);
  assert.ok(Math.abs(L.tint - 0.15) < 1e-12 && L.teal === 0 && L.bottom === 0 && L.tealInactive === 0 && L.bottomInactive === 0);
  const H = A.glassFor(100, 0.4);
  assert.ok(Math.abs(H.tint - 0.65) < 1e-12 && Math.abs(H.teal - 0.22) < 1e-12 && Math.abs(H.bottomInactive - 0.06) < 1e-12);
  assert.strictEqual(H.header, 0.4, "ما سوى الكثافة والتوهّج كما هو");
  assert.strictEqual(A.alphaHex(0), "00"); assert.strictEqual(A.alphaHex(179), "B3"); assert.strictEqual(A.alphaHex(300), "FF");
});

test("[AC-04] كلُّ نسبةٍ تُكتب بايتًا يُرسَم بها نفسِها: المنبعُ يقرّب الشفافيّةَ إلى منزلتين (‏formatRGBA)", () => {
  for (let p = 0; p <= 100; p++) {
    const b = A.alphaByte(p);
    assert.strictEqual(+(b / 255).toFixed(2), p / 100, `${p}% ⇐ ${b}`);
  }
});

test("[AC-04] التخفيفُ أقوى نسبةٍ لا يرسب ما دونها، والكثافةُ الكسريّةُ تُقاس كما هي", () => {
  const ok = (accent, theme, op, p) => Object.values(A.glassChecks(accent, theme, A.glassFor(op, p / 100)).margin).every((m) => m >= 1);
  for (const [accent, t, op] of [["#31A796", "dark", 50], ["#0F7C6E", "light", 50], ["#3770B8", "light", 50], ["#31A796", "dark", 64.6]]) {
    const th = A.THEMES[t], p = A.glowFor(accent, th, A.lookOf(true, op, 100));
    for (let q = 0; q <= p; q++) assert.ok(ok(accent, th, op, q), `${accent} ${t} ${op}: ${q}% دون ${p}% يرسب`);
    assert.ok(p === 100 || !ok(accent, th, op, p + 1), `${accent} ${t} ${op}: ${p + 1}% يجتاز`);
  }
  assert.strictEqual(A.glowFor("#31A796", A.THEMES.dark, A.lookOf(true, 64.6, 100)), 83);
  assert.strictEqual(A.glowFor("#31A796", A.THEMES.dark, A.lookOf(true, 64, 100)), 81);
  // الرسوبُ ليس رتيبًا (الشفافيّةُ تُقرَّب إلى منزلتين): اللازورديُّ في الداكنة بكثافة ‏55 يجتاز ‏79 ويرسب ‏78 — فالبحثُ
  // من الأعلى يقع على ‏79 المعزولة، والصحيحُ ‏77 (آخرُ ما قبل أوّل رسوب).
  const lapis = "#5B95E5", dk = A.THEMES.dark;
  assert.ok(ok(lapis, dk, 55, 79) && !ok(lapis, dk, 55, 78), "حالةُ الرسوب غير الرتيب تغيّرت — اختر غيرها");
  assert.strictEqual(A.glowFor(lapis, dk, A.lookOf(true, 55, 100)), 77, "لا يرسب ما دونها: اللازورديُّ الداكن بكثافة ‏55");
  // السمةُ جزءٌ من الذاكرة: اللونُ نفسُه في السمتين يُخفَّف بقدرين.
  const same = "#3770B8";
  assert.notStrictEqual(A.glowFor(same, A.THEMES.dark, A.lookOf(true, 50, 100)), A.glowFor(same, A.THEMES.light, A.lookOf(true, 50, 100)));
});

test("[AC-04] زجاجٌ أشفّ: يُخفَّف التوهّجُ لكلّ سمةٍ بقدر ما يلزم، والفيروزيُّ يكتب توهّجَه وحدَه", () => {
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.DEFAULT_LOOK), {}, "الفيروزيُّ بالمظهر الافتراضيّ لا يكتب شيئًا");
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.lookOf(true, 50, 100)), {
    "[محراب الداكنة]": { "mihrab.glassGlow": "#31A796B3" },
    "[محراب الفاتحة]": { "mihrab.glassGlow": "#0F7C6E9C" },
  });
  const lapis = A.desiredBlocks("lapis", "", A.lookOf(true, 50, 100));
  assert.strictEqual(lapis["[محراب الداكنة]"]["mihrab.glassGlow"], "#5B95E5BD");
  assert.strictEqual(lapis["[محراب الفاتحة]"]["mihrab.glassGlow"], "#3770B8A3");
  assert.strictEqual(lapis["[محراب الداكنة]"].focusBorder, "#5B95E5", "ومفاتيحُ اللون كما هي");
  // أكثفُ من الافتراض: لا تخفيف ولا كتابة.
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.lookOf(true, 100, 100)), {});
  // أشفُّ من الافتراض ولم يخفّ (أو خفّ قليلًا): يُكتب — فلا ترسم الورقةُ احتياطَها المخفَّفَ لمن عطّل الامتداد.
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.lookOf(true, 79, 100)), {
    "[محراب الداكنة]": { "mihrab.glassGlow": "#31A796FF" }, "[محراب الفاتحة]": { "mihrab.glassGlow": "#0F7C6EFC" } });
});

test("[AC-03] قوّةُ التوهّج بيد المستخدم، وبلا زجاجٍ لا يُكتب توهّج", () => {
  const b = A.desiredBlocks("lapis", "", A.lookOf(true, 80, 40));
  assert.strictEqual(b["[محراب الداكنة]"]["mihrab.glassGlow"], "#5B95E566");
  assert.strictEqual(b["[محراب الفاتحة]"]["mihrab.glassGlow"], "#3770B866");
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.lookOf(true, 80, 0)), {
    "[محراب الداكنة]": { "mihrab.glassGlow": "#31A79600" }, "[محراب الفاتحة]": { "mihrab.glassGlow": "#0F7C6E00" } });
  // الطلبُ أخفُّ من الحدّ: يُكتب كما طُلب لا الحدّ.
  assert.strictEqual(A.desiredBlocks("teal", "", A.lookOf(true, 50, 30))["[محراب الداكنة]"]["mihrab.glassGlow"], "#31A7964D");
  const solid = A.desiredBlocks("lapis", "", A.lookOf(false, 50, 40));
  for (const blk of Object.values(solid)) assert.ok(!("mihrab.glassGlow" in blk), "بلا زجاجٍ كُتب توهّج");
  assert.deepStrictEqual(A.desiredBlocks("teal", "", A.lookOf(false, 50, 40)), {});
});

test("[AC-03/04] التطبيق: تغييرُ القوّة أو الكثافة أو الزجاج يُعيد الكتابة، والعودةُ للافتراض تمحوها", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "teal" });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined);
  const wb = f.vs.workspace.getConfiguration("workbench");
  await wb.update("modernUIFrostedGlassOpacity", 50); await settle();
  assert.strictEqual(dark(f)["mihrab.glassGlow"], "#31A796B3");
  await f.vs.workspace.getConfiguration("mihrab.appearance").update("glowStrength", 30); await settle();
  assert.strictEqual(dark(f)["mihrab.glassGlow"], "#31A7964D");
  await wb.update("modernUIFrostedGlass", false); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined, "بلا زجاجٍ بقي التوهّج");
  await wb.update("modernUIFrostedGlass", true); await settle();
  await f.vs.workspace.getConfiguration("mihrab.appearance").update("glowStrength", undefined); await settle();
  await wb.update("modernUIFrostedGlassOpacity", undefined); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined, "العودةُ للافتراض أبقت مفاتيح");
});

test("[AC-03] المستخدمُ كتب ‏mihrab.glassGlow بنفسه: لا يُدهَس، ويُستعاد ما كتبناه نحن حين تغيب الحالة", () => {
  const user = { "[محراب الداكنة]": { "mihrab.glassGlow": "#FF000080" } };
  const desired = A.desiredBlocks("teal", "", A.lookOf(true, 50, 100));
  const { result } = A.mergeCustomizations(user, {}, desired);
  assert.strictEqual(result["[محراب الداكنة]"]["mihrab.glassGlow"], "#FF000080");
  assert.strictEqual(result["[محراب الفاتحة]"]["mihrab.glassGlow"], "#0F7C6E9C");
  const ours = { "[محراب الفاتحة]": { "mihrab.glassGlow": "#0F7C6E9C" } };
  assert.deepStrictEqual(A.recoverOwned(ours, "", A.lookOf(true, 50, 100)), ours);
});

test("[AC-04] التفعيل: كثافةٌ تغيّرت أثناء التطبيق بلا حدثٍ يصل (نافذةٌ أخرى) يُعاد لها التطبيق", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, {
    onWrite: (n, cfg) => { if (n === 1) cfg["workbench.modernUIFrostedGlassOpacity"] = 50; },
  });
  A.activateAccent(f.vs, f.context);
  // تُنتظر الكتابةُ لا مهلةٌ ثابتة: قياسُ كثافة ‏50 أوّلَ مرّةٍ يتجاوز ‎300ms‎ على جهازٍ مشغول (قِيس: ‎2.2s‎).
  for (let t = Date.now(); Date.now() - t < 10000 && (dark(f) || {})["mihrab.glassGlow"] !== "#5B95E5BD";) await settle();
  assert.strictEqual((dark(f) || {})["mihrab.glassGlow"], "#5B95E5BD");
});

test("[AC-04] حالةٌ غائبةٌ ومظهرٌ تغيّر بعد كتابتنا: توهّجُنا القديمُ يُعرَف بلونه ويُمحى", async () => {
  const old = A.desiredBlocks("teal", "", A.lookOf(true, 50, 100));
  const f = fakeVscode({ "mihrab.appearance.accentColor": "teal", "workbench.colorCustomizations": old });
  A.activateAccent(f.vs, f.context); await settle();
  assert.strictEqual(f.cfg["workbench.colorCustomizations"], undefined, JSON.stringify(f.cfg["workbench.colorCustomizations"]));
  // ولونُ توهّجٍ ليس من ألواننا يبقى للمستخدم.
  const g = fakeVscode({ "mihrab.appearance.accentColor": "teal",
    "workbench.colorCustomizations": { "[محراب الداكنة]": { "mihrab.glassGlow": "#FF000080" } } });
  A.activateAccent(g.vs, g.context); await settle();
  assert.strictEqual(dark(g)["mihrab.glassGlow"], "#FF000080");
});

test("[AC-03] المستخدمُ كتب ‏focusBorder بنفسه: التوهّجُ يتبعه ولا يُكتب لونُنا", () => {
  const user = { "[محراب الداكنة]": { focusBorder: "#FF8800" } };
  const { result } = A.mergeCustomizations(user, {}, A.desiredBlocks("teal", "", A.lookOf(true, 50, 100)));
  assert.deepStrictEqual(result["[محراب الداكنة]"], { focusBorder: "#FF8800" });
  assert.strictEqual(result["[محراب الفاتحة]"]["mihrab.glassGlow"], "#0F7C6E9C");
});

test("[9b] لونُ المحرّر الذي عاينته أداةٌ انهار مضيفُها يعود عند الإقلاع: القديمُ كما كان، والمفتاحان يُمحيان", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis", "mihrab.appearance.editorColorDark": "#202838",
    "mihrab.appearance.editorColorLight": "#101A2C" });
  f.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "", editor: { legacy: "#101A2C", dark: null, light: null } };
  // الحالةُ تُمحى بعد الإعادة لا قبلها: انهيارٌ بينهما يُعيدها في الإقلاع التالي (مراجعةُ الاختبارات).
  let atClear = null;
  const up = f.context.globalState.update;
  f.context.globalState.update = async (k, v) => {
    if (k === A.PICKER_PENDING_KEY && v === undefined) atClear = ["", "Dark", "Light"].map((s) => f.cfg["mihrab.appearance.editorColor" + s]);
    return up(k, v);
  };
  A.activateAccent(f.vs, f.context); await settle();
  assert.deepStrictEqual(atClear, ["#101A2C", undefined, undefined], "مُحيت الحالةُ قبل إعادة لون المحرّر");
  assert.strictEqual(f.cfg["mihrab.appearance.editorColor"], "#101A2C", "بقي ما عاينته الأداة: القديمُ لم يُعَد");
  assert.ok(!("mihrab.appearance.editorColorDark" in f.cfg) && !("mihrab.appearance.editorColorLight" in f.cfg), "بقي ما عاينته الأداة");
  assert.strictEqual((dark(f) || {})["editor.background"], "#101A2C", "لم يُطبَّق القديمُ المُعاد");
  // وحالةٌ من قبل هذا الحقل (بلا ‏editor) لا تمسّ لونَ المحرّر.
  const g = fakeVscode({ "mihrab.appearance.accentColor": "lapis", "mihrab.appearance.editorColorDark": "#202838" });
  g.store[A.PICKER_PENDING_KEY] = { id: "lapis", hex: "" };
  A.activateAccent(g.vs, g.context); await settle();
  assert.strictEqual(g.cfg["mihrab.appearance.editorColorDark"], "#202838");
});

test("[9b] القائمة: «لونُ المحرّر…» لا يُعايَن لونًا، ويفتح الأداةَ على المحرّر", async () => {
  const qp = fakeQuickPick();
  const f = fakeVscode({ "mihrab.appearance.accentColor": "amber" }, { quickPick: qp });
  A.activateAccent(f.vs, f.context); await settle();
  const done = f.commands[A.CHOOSE_CMD]();
  const item = qp.items.find((i) => i.label === "لونُ المحرّر…");
  assert.ok(item, "لا بندَ للمحرّر في القائمة");
  qp.h.active([item]); await settle();
  assert.strictEqual(f.cfg["mihrab.appearance.accentColor"], "amber", "البندُ عُويِن لونًا");
  qp.selectedItems = [item];
  const opened = qp.h.accept();
  await settle();
  assert.strictEqual(f.panels.length, 1, "لم تُفتح الأداة");
  assert.match(f.panels[0].webview.html, /"target":"editor"/, "الأداةُ لا تبدأ على المحرّر");
  await f.panels[0].send({ type: "cancel" });
  await opened;
  assert.strictEqual(await done, false);
});

// ── [AC-09] ما كتبه المستخدمُ أعلى الملفّ من ألوان التطبيق ──

test("[AC-09] لونُ التطبيق ومفتاحٌ كتبه المستخدمُ أعلى الملفّ: لا يُكتب فوقه في كتلة السمة، ولا شركاؤه، والتوهّجُ يتبع حافّتَه", () => {
  const look = { frosted: true, opacity: 80, glow: 50 };
  const want = A.desiredBlocks("lapis", "", look);
  const blk = (cur) => A.mergeCustomizations(cur, {}, want).result["[محراب الداكنة]"] || {};
  assert.ok("mihrab.glassGlow" in blk({}), "الاختبارُ لا يكتب التوهّجَ أصلًا");
  const s = blk({ "statusBar.background": "#FFFFFF" });
  for (const k of ["statusBar.background", "statusBar.foreground", "statusBar.noFolderBackground"]) {
    assert.ok(!(k in s), `كُتب ${k} فوق شريط حالةٍ كتبه المستخدمُ أعلى الملفّ: ` + JSON.stringify(s));
  }
  assert.ok("button.background" in s && "focusBorder" in s, "مفتاحٌ أعلى الملفّ منع ما ليس في زوجه");
  // شريكٌ لا نكتبه نحن (نصُّ التحديد): خلفيّتُه لا تُكتب تحته، والتحديدُ غيرُ النشط (زوجٌ آخر) يُكتب.
  const l = blk({ "list.activeSelectionForeground": "#000000" });
  assert.ok(!("list.activeSelectionBackground" in l) && "list.inactiveSelectionBackground" in l,
    "كُتبت خلفيّةُ التحديد تحت نصٍّ كتبه المستخدمُ أعلى الملفّ: " + JSON.stringify(l));
  const f = blk({ focusBorder: "#FF0000" });
  assert.ok(!("focusBorder" in f) && !("mihrab.glassGlow" in f), "كُتب التوهّجُ بلوننا وحافّةُ التركيز للمستخدم أعلى الملفّ: " + JSON.stringify(f));
  // كُتب أعلى الملفّ بعد أن كتبنا: يُمحى ما كتبناه — بالملكيّة المحفوظة، وبالمستعادة بعد ضياع الحالة.
  const first = A.mergeCustomizations({}, {}, want);
  const later = { ...first.result, "statusBar.background": "#FFFFFF" };
  for (const owned of [first.owned, A.recoverOwned(later, "", look)]) {
    const b = A.mergeCustomizations(later, owned, want).result["[محراب الداكنة]"];
    assert.ok(!("statusBar.background" in b) && !("statusBar.foreground" in b), "بقي لونُنا فوق مفتاحٍ كُتب بعده أعلى الملفّ: " + JSON.stringify(b));
  }
});

test("[AC-09] ما يمنع لونَ التطبيق: مفاتيحُ المستخدم أعلى الملفّ وحدها، من الدمج نفسِه", () => {
  const want = A.desiredBlocks("lapis", "");
  const ours = want["[محراب الداكنة]"]["statusBar.background"];
  const cases = [
    ["لا شيء", {}, []],
    ["مفتاحٌ واحد", { "statusBar.background": "#FFFFFF" }, ["statusBar.background"]],
    ["شريكٌ لا نكتبه", { "list.activeSelectionForeground": "#000000" }, ["list.activeSelectionForeground"]],
    ["مساوٍ لما نكتبه يبقى ممنوعًا", { "statusBar.background": ours }, ["statusBar.background"]],
    ["حافّةُ التركيز", { focusBorder: "#FF0000" }, ["focusBorder"]],
    ["في كتلة السمة لا أعلى الملفّ", { "[محراب الداكنة]": { "statusBar.background": "#FFFFFF" } }, []],
    ["كتلةُ سمةٍ أخرى", { "[Default Dark Modern]": { "statusBar.background": "#FFFFFF" } }, []],
    ["بترتيب الكتلة بلا تكرار", { "badge.foreground": "#000000", "statusBar.foreground": "#000000", "statusBar.background": "#000000" },
      ["statusBar.background", "statusBar.foreground", "badge.foreground"]],
    // حذفُه لا يرفع المنع (نسخةٌ في كتلتَي السمتين): لا يُقال (مراجعةُ الشيفرة).
    ["حذفُه لا يرفع المنع", { "statusBar.background": "#FFFFFF", "[محراب الداكنة]": { "statusBar.background": "#FFFFFF" },
      "[محراب الفاتحة]": { "statusBar.background": "#FFFFFF" } }, []],
    ["حذفُه يرفعه في سمةٍ واحدة", { "statusBar.foreground": "#000000", "[محراب الداكنة]": { "statusBar.background": "#FFFFFF" } }, ["statusBar.foreground"]],
  ];
  for (const [name, cur, exp] of cases) assert.deepStrictEqual(A.accentBlockers(cur, {}, want), exp, `[${name}] الأداةُ تقول غيرَ ما يفعله الدمج`);
  assert.deepStrictEqual(A.accentBlockers({ "statusBar.background": "#FFFFFF" }, {}, A.desiredBlocks("teal", "")), [],
    "الفيروزيُّ لا يكتب شيئًا فلا يمنعه شيء");
  // لونُ المحرّر له سطرُه: ما يمنعه لا يُقال في سطر لون التطبيق.
  const withEd = A.desiredBlocks("lapis", "", undefined, "#101A2C");
  const edTop = { "editor.background": "#000000", "terminal.background": "#000000", "tab.activeBackground": "#000000", "editor.lineHighlightBackground": "#000000" };
  assert.deepStrictEqual(A.accentBlockers(edTop, {}, withEd), [], "ما يمنع لونَ المحرّر قيل في سطر لون التطبيق");
  // وكلٌّ وحدَه: معًا تمنع الخلفيّةُ توابعَها فلا يُرى استثناءُ تابع (مراجعةُ الاختبارات).
  for (const k of Object.keys(edTop)) {
    assert.deepStrictEqual(A.accentBlockers({ [k]: "#000000" }, {}, withEd), [], `ما يمنع لونَ المحرّر (${k}) قيل في سطر لون التطبيق`);
  }
  // لونُنا في الملفّ ومفتاحُ المستخدم أعلاه: الملكيّةُ تمحو لوننا، فيُقال المفتاح.
  const first = A.mergeCustomizations({}, {}, want);
  assert.deepStrictEqual(A.accentBlockers({ ...first.result, "badge.background": "#000000" }, first.owned, want), ["badge.background"],
    "مفتاحٌ أعلى الملفّ ولونُنا في كتلة السمة: لم يُقَل");
  // التوهّجُ الممنوعُ بحافّة التركيز يُقال بها — مع الفيروزيّ أيضًا (لا يكتب غيرَ التوهّج)، ومرّةً واحدةً مع غيره (مراجعةُ الاختبارات).
  const dim = { frosted: true, opacity: 80, glow: 50 };
  for (const id of ["teal", "lapis"]) {
    assert.deepStrictEqual(A.accentBlockers({ focusBorder: "#FF0000" }, {}, A.desiredBlocks(id, "", dim)), ["focusBorder"],
      `[${id}] التوهّجُ الممنوعُ بحافّة التركيز لم يُقَل`);
  }
  // يمنعه الاثنان معًا: يُقالان كلاهما — لا الحافّةُ وحدها ثمّ قيمتُه بعد حذفها (مراجعةُ الشيفرة).
  assert.deepStrictEqual(A.accentBlockers({ focusBorder: "#FF0000", "mihrab.glassGlow": "#FF000080" }, {}, A.desiredBlocks("lapis", "", dim)),
    ["focusBorder", "mihrab.glassGlow"], "التوهّجُ تمنعه حافّةُ التركيز وقيمتُه معًا: لم يُقَل إلّا أحدُهما");
});

test("[AC-09] التفعيل: مفتاحٌ يكتبه المستخدمُ أعلى الملفّ أو يحذفه يُطبَّق حين يتغيّر الملفّ، بلا دوران", async () => {
  let writes = 0;
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" }, { onWrite: (n) => { writes = n; } });
  A.activateAccent(f.vs, f.context); await settle();
  const CC = "workbench.colorCustomizations", dark = () => f.cfg[CC]["[محراب الداكنة]"] || {};
  assert.ok("statusBar.background" in dark(), "لم يُكتب لونُ التطبيق");
  // يكتبه المستخدمُ بيده في الملفّ (لا عبر الامتداد): يُطبَّق الآن لا عند الإقلاع، وبكتابةٍ واحدة.
  f.cfg[CC] = { ...f.cfg[CC], "statusBar.background": "#FFFFFF" };
  const before = writes;
  f.fire(CC); await settle();
  assert.ok(!("statusBar.background" in dark()) && !("statusBar.foreground" in dark()), "لم يُطبَّق ما كتبه المستخدمُ أعلى الملفّ حتّى يتغيّر إعدادُ محراب");
  assert.strictEqual(writes, before + 1, "دوران: كتابتُنا أطلقت كتابةً أخرى");
  // يحذفه: يعود لونُ التطبيق إليه بلا إعادة اختيار.
  const cc = { ...f.cfg[CC] };
  delete cc["statusBar.background"];
  f.cfg[CC] = cc;
  f.fire(CC); await settle();
  assert.ok("statusBar.background" in dark(), "حذفُ المستخدم مفتاحَه لم يُعِد لونَ التطبيق");
  // تغيّرُ كتل السمات وحدها (كتابتُنا، أو نافذةٌ أخرى، أو مفتاحٌ لنا حذفه المستخدم): لا تطبيقَ ولا كتابة — كانت نافذتان بمظهرين
  // تتبادلان الكتابةَ بلا نهاية، ومفتاحٌ حذفه المستخدمُ يعود وهو يحفظ (مراجعةُ الشيفرة).
  const mine = { ...f.cfg[CC], "[محراب الداكنة]": { ...dark() } };
  delete mine["[محراب الداكنة]"]["statusBar.background"];
  f.cfg[CC] = mine;
  const quiet = writes;
  f.fire(CC); await settle();
  assert.strictEqual(writes, quiet, "تغيّرٌ في كتل السمات وحدها أطلق كتابة");
  assert.ok(!("statusBar.background" in dark()), "مفتاحٌ لنا حذفه المستخدمُ أُعيد وهو يحفظ");
});

test("[AC-09] التفعيل والأداةُ مفتوحة: تغيّرُ الملفّ يصلها بما يمنع اللونين الآن", async () => {
  const f = fakeVscode({ "mihrab.appearance.accentColor": "lapis" });
  A.activateAccent(f.vs, f.context); await settle();
  void f.commands["mihrab.pickAccentColor"]();
  for (let i = 0; i < 500 && !f.panels.length; i++) await new Promise((r) => setTimeout(r, 10));
  assert.ok(f.panels.length, "لم تُفتح الأداة");
  const CC = "workbench.colorCustomizations";
  f.cfg[CC] = { ...f.cfg[CC], focusBorder: "#FF0000" };
  f.fire(CC); await settle();
  const b = f.panels[0].posted.filter((m) => m.type === "blocked").at(-1);
  assert.deepStrictEqual(b && b.accent, ["focusBorder"], "الأداةُ المفتوحةُ لم تعلم بما كتبه المستخدمُ في الملفّ");
  // ‏[THM-01b] وما كتبه من توابع المحرّر: يصلها مع ما يمنع.
  // وما كتبه في كتلة الداكنة وحدها لا يُقال عن الفاتحة (مراجعةُ الاختبارات).
  f.cfg[CC] = { ...f.cfg[CC], "editor.findMatchBorder": "#FF0000",
    "[محراب الداكنة]": { ...f.cfg[CC]["[محراب الداكنة]"], "editor.selectionBackground": "#FF000040" } };
  f.fire(CC); await settle();
  const l = f.panels[0].posted.filter((m) => m.type === "blocked").at(-1);
  const fm = { sel: [], find: ["editor.findMatchBorder"], bands: [], borders: [], keys: [] };
  assert.deepStrictEqual(l && l.editorLeft, { dark: { ...fm, sel: ["editor.selectionBackground"] }, light: fm }, "توابعُ كتبها المستخدمُ لم تصل الأداة");
  // حفظٌ واحدٌ يغيّر إعدادًا لمحراب والملفَّ معًا: تعلم الأداةُ أيضًا (مراجعةُ الاختبارات). ونصُّ المحرّر ولا لونَ له: لا يكتب
  // التطبيقُ شيئًا، فلا تغيّرَ ثانٍ يُبلغها بدلًا منه.
  const n = f.panels[0].posted.length;
  f.cfg[CC] = { ...f.cfg[CC], "editor.foreground": "#000000" };
  f.fire(["mihrab.appearance.glowStrength", CC]); await settle();
  const c = f.panels[0].posted.slice(n).filter((m) => m.type === "blocked").at(-1);
  assert.deepStrictEqual(c && c.editor, { dark: "editor.foreground", light: "editor.foreground" }, "حفظٌ يغيّر إعدادَ محراب والملفَّ معًا لم يصل الأداة");
  f.panels[0].dispose(); await settle();
});

// ── [AC-10] ما يقرؤه VS Code أعلى الملفّ، وما تُرك للسمة ──

test("[AC-10] قيمةٌ غيرُ نصّيّةٍ أعلى الملفّ يُهملها VS Code: لا تمنع لونَنا في الدمج ولا لونَ المحرّر ولا تُقال — والثلاثةُ متّفقة", () => {
  const want = A.desiredBlocks("lapis", "", { frosted: true, opacity: 80, glow: 50 });
  const blk = (cur) => A.mergeCustomizations(cur, {}, want).result["[محراب الداكنة]"] || {};
  for (const [name, v] of [["null", null], ["عدد", 5], ["كائن", { a: 1 }], ["مصفوفة", ["#FFFFFF"]]]) {
    const cur = { "statusBar.background": v, focusBorder: v, "editor.foreground": v, "editor.background": v };
    const b = blk(cur);
    for (const k of ["statusBar.background", "statusBar.foreground", "focusBorder", "mihrab.glassGlow"]) {
      assert.ok(k in b, `[${name}] لم يُكتب ${k} تحت قيمةٍ يُهملها VS Code: ` + JSON.stringify(b));
    }
    assert.deepStrictEqual(A.accentBlockers(cur, {}, want), [], `[${name}] الأداةُ تقول مفتاحًا لا يمنع شيئًا`);
    assert.strictEqual(A.editorBlocker(cur, {}, "dark"), "", `[${name}] سطرُ المحرّر يقول مفتاحًا لا يمنع شيئًا`);
    assert.strictEqual(A.userTop(cur, "statusBar.background"), false, `[${name}] يُعَدّ للمستخدم`);
  }
  // ‏"default" طلبٌ صريحٌ للون السمة، ونصٌّ تالفٌ يقرؤه VS Code لونًا (‏Color.fromHex): يبقيان للمستخدم في المواضع الثلاثة.
  for (const v of ["default", "#zz"]) {
    const cur = { "statusBar.background": v, "editor.foreground": v };
    assert.ok(!("statusBar.background" in blk(cur)), `[${v}] كُتب لونُنا فوق ما للمستخدم`);
    assert.deepStrictEqual(A.accentBlockers(cur, {}, want), ["statusBar.background"], `[${v}] الأداةُ لا تقوله`);
    assert.strictEqual(A.editorBlocker(cur, {}, "dark"), "editor.foreground", `[${v}] سطرُ المحرّر لا يقوله`);
  }
  // زوجٌ فيه قيمةٌ مُهمَلةٌ ونصّ: يُطلب حذفُ النصّ وحده (مراجعةُ الشيفرة).
  assert.deepStrictEqual(A.accentBlockers({ "statusBar.background": "#FFFFFF", "statusBar.foreground": null }, {}, want),
    ["statusBar.background"], "طُلب حذفُ قيمةٍ لا أثرَ لها");
});

test("[AC-10] ما تُرك للسمة: شركاءُ ما كتبه المستخدمُ بأسمائهم — الخلفيّةُ أو النصّ — من الدمج نفسِه، والتوهّجُ ليس منهم", () => {
  const want = A.desiredBlocks("lapis", "", { frosted: true, opacity: 80, glow: 50 });
  const r = (cur) => A.accentReport(cur, {}, want);
  assert.deepStrictEqual(r({}), { keys: [], left: [] });
  // قيمٌ ثابتةٌ مكتوبة (لا محسوبةٌ من الدمج): هي المرساةُ المعنويّة، والحلقةُ بعدها فحصُ اتّساق (مراجعةُ الاختبارات).
  assert.deepStrictEqual(r({ "statusBar.background": "#FFFFFF" }),
    { keys: ["statusBar.background"], left: ["statusBar.foreground", "statusBar.noFolderBackground"] }, "خلفيّةٌ كتبها: المتروكُ غيرُ ما يكتبه الدمجُ بعد حذفها");
  assert.deepStrictEqual(r({ "statusBar.foreground": "#000000" }),
    { keys: ["statusBar.foreground"], left: ["statusBar.background", "statusBar.noFolderBackground"] }, "نصٌّ كتبه: المتروكُ الخلفيّتان");
  assert.deepStrictEqual(r({ "button.background": "#123456" }),
    { keys: ["button.background"], left: ["button.hoverBackground", "button.foreground"] }, "زرٌّ كتبه: المتروكُ مرورُه ونصُّه");
  // ‏"default" ونصٌّ تالفٌ للمستخدم كلونٍ عاديّ: متروكُهما متروكُه.
  for (const v of ["default", "#zz"]) {
    assert.deepStrictEqual(r({ "statusBar.background": v }), r({ "statusBar.background": "#FFFFFF" }), `[${v}] متروكُه غيرُ متروك اللون العاديّ`);
  }
  // كلُّ متروكٍ يكتبه الدمجُ بعد حذف مفاتيح المستخدم ولا يكتبه الآن.
  for (const cur of [{ "statusBar.background": "#FFFFFF" }, { "statusBar.foreground": "#000000" }, { "button.background": "#123456" }, { "badge.foreground": "#000000" }]) {
    const { keys, left } = r(cur);
    const now = A.mergeCustomizations(cur, {}, want).result["[محراب الداكنة]"] || {};
    const rest = { ...cur }; for (const k of keys) delete rest[k];
    const after = A.mergeCustomizations(rest, {}, want).result["[محراب الداكنة]"] || {};
    for (const k of left) assert.ok(!(k in now) && k in after, `${k} ليس متروكًا حقًّا: ` + JSON.stringify(cur));
    for (const k of Object.keys(after)) if (!(k in now) && !keys.includes(k) && k !== "mihrab.glassGlow") assert.ok(left.includes(k), `${k} متروكٌ لم يُقَل: ` + JSON.stringify(cur));
  }
  const f = r({ focusBorder: "#FF0000" });
  assert.deepStrictEqual(f, { keys: ["focusBorder"], left: [] }, "التوهّجُ يُقال متروكًا وله جملتُه");
  // ما كتبه المستخدمُ لا يُقال متروكًا: الزوجُ كلُّه له.
  assert.deepStrictEqual(r({ "badge.background": "#111111", "badge.foreground": "#EEEEEE" }).left, [], "مفتاحُ المستخدم قيل متروكًا");
  assert.deepStrictEqual(A.accentReport({ "statusBar.background": "#FFFFFF" }, {}, A.desiredBlocks("teal", "")), { keys: [], left: [] },
    "الفيروزيُّ لا يكتب شيئًا فلا يُترك شيء");
});

// ── [WEB-19] التنشيطُ بالإعدادات الافتراضيّة لا يبحث عن التوهّج ──

test("[WEB-19] الألوانُ السبعةُ بالكثافة الافتراضيّة تجتاز التوهّجَ كلَّه: البحثُ الكاملُ يؤكّد كلَّ ما يُختصَر", () => {
  assert.strictEqual(A.GLOW_FULL_AT_DEFAULT.size, A.ACCENTS.length * 2, "الألوانُ السبعةُ في السمتين، لا غيرُها");
  for (const a of A.ACCENTS) for (const t of ["dark", "light"]) {
    assert.ok(A.GLOW_FULL_AT_DEFAULT.has(`${t}|${a[t]}`), `${a.id} ${t}`);
    // البحثُ نفسُه بلا اختصار: لونٌ يرسب يومًا بتغيّر النموذج يُرى هنا، فيُخرَج من المجموعة.
    assert.strictEqual(A.glowSearch(a[t], A.THEMES[t], A.DEFAULT_LOOK), 100, `${a.id} ${t} يرسب في توهّجٍ ما دون 100`);
    // والاختصارُ يعيد ما طلبه المستخدم كما يعيده البحث.
    for (const glow of [0, 37, 100]) {
      const look = A.lookOf(true, 80, glow);
      assert.strictEqual(A.glowFor(a[t], A.THEMES[t], look), A.glowSearch(a[t], A.THEMES[t], look), `${a.id} ${t} ${glow}`);
    }
  }
});

test("[WEB-19] تنشيطٌ بالإعدادات الافتراضيّة ولونٍ من السبعة لا يجري بحثَ التوهّج", () => {
  A._glowMemo.clear();
  for (const a of A.ACCENTS) A.desiredBlocks(a.id, "", A.DEFAULT_LOOK, "");
  // كلُّ بحثٍ يُحفَظ في الذاكرة: ذاكرةٌ خاويةٌ = لا بحث (كان ‎101‎ فحصِ تباينٍ لكلّ سمة: ‎~250ms‎ عند كلّ تنشيط).
  assert.strictEqual(A._glowMemo.size, 0);
  // وكثافةٌ غيرُ الافتراضيّة تبحث كما كانت.
  A.desiredBlocks("teal", "", A.lookOf(true, 60, 100), "");
  assert.ok(A._glowMemo.size > 0, "الكثافةُ المغيَّرة تمرّ بالبحث");
});

// ── [WEB-25] اللونُ المخصَّص: النصوعُ يُحسَب مرّةً للّون ──

/** النصوعُ بالصيغة نفسِها بلا ذاكرة: ما تعيده الذاكرةُ يُقارَن به. */
function luminanceFresh(hex) {
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

test("[WEB-25] النصوعُ من الذاكرة هو نصوعُ اللون نفسِه: ألوانٌ تتشارك أوّلَها لا تختلط", (t) => {
  t.after(() => A._luminanceMemo.clear());
  A._luminanceMemo.clear();
  const hexes = ["#FF0000", "#FF00FF", "#FFFF00", "#00FF00", "#3366CC", "#336600", "#000000", "#FFFFFF"];
  for (let round = 0; round < 2; round++) {
    for (const h of hexes) assert.strictEqual(A.luminance(h), luminanceFresh(h), `${h} في الدورة ${round + 1}`);
    // كلُّ لونٍ يُحفَظ مرّةً: الدورةُ الثانية لا تُدخل جديدًا.
    assert.strictEqual(A._luminanceMemo.size, hexes.length, `الذاكرةُ لم تحفظ كلَّ لونٍ مرّةً في الدورة ${round + 1}`);
  }
  // وما في الذاكرة يُعاد ولا يُحسَب: قيمةٌ مزروعةٌ تعود كما هي. والمفتاحُ بحروفٍ كبيرةٍ كما يكتبه ‏toHex، فقراءةٌ
  // تغيّر حالةَ الحروف لا تجده.
  A._luminanceMemo.set("#ABCDEF", 0.5);
  assert.strictEqual(A.luminance("#ABCDEF"), 0.5, "النصوعُ حُسب من جديد ولم يُقرأ من الذاكرة");
});

test("[WEB-25] ذاكرةُ النصوع محدودة: الأقدمُ يُطرَد والجديدُ يُحفَظ", (t) => {
  t.after(() => A._luminanceMemo.clear());
  A._luminanceMemo.clear();
  const hex = (n) => "#" + n.toString(16).padStart(6, "0").toUpperCase();
  const N = A.LUMINANCE_MEMO_MAX + 10;
  for (let n = 0; n < N; n++) A.luminance(hex(n));
  assert.strictEqual(A._luminanceMemo.size, A.LUMINANCE_MEMO_MAX, "ذاكرةُ النصوع تجاوزت حدَّها");
  assert.ok(!A._luminanceMemo.has(hex(0)), "الأقدمُ باقٍ");
  assert.ok(A._luminanceMemo.has(hex(N - 1)), "الأحدثُ لم يُحفَظ");
  // والقيمُ بعد الطرد صحيحةٌ كما قبله.
  assert.strictEqual(A.luminance(hex(0)), luminanceFresh(hex(0)));
});

test("[THM-01i] ألوانُ مثال الكود بأدوارها هي ما في ملفّ السمة", () => {
  for (const [name, t] of Object.entries(A.THEMES)) {
    const th = JSON.parse(fs.readFileSync(path.join(ROOT, "extensions", "mihrab-themes", "themes", `mihrab-${name}-color-theme.json`), "utf8"));
    // آخرُ قاعدةٍ بالنطاق نفسِه تغلب، كما في VS Code.
    const token = (scope) => th.tokenColors.filter((r) => [].concat(r.scope).includes(scope) && r.settings.foreground).at(-1).settings.foreground;
    assert.deepStrictEqual(t.sample, { text: th.colors["editor.foreground"], keyword: token("keyword.control"), fn: token("entity.name.function"),
      string: token("string"), comment: token("comment") }, name);
    // بقيّةُ النتائج بألوان الكود ما دامت السمةُ لا تضع هذا المفتاح — وعليه لونُ كلمة البحث في المثال.
    assert.ok(!("editor.findMatchForeground" in th.colors), `${name}: السمةُ تلوّن نصَّ بقيّة النتائج`);
  }
});

test("[THM-01i] مثالُ الكود يعرض ما سيُرسَم: كتلةُ السمة ثمّ أعلى الملفّ ثمّ السمة", () => {
  const D = "[محراب الداكنة]", T = A.THEMES.dark, SEL = "editor.selectionBackground", FIND = "editor.findMatchHighlightBackground";
  const at = (cc, ed = "", owned = {}) => A.sampleOf(cc, owned, ed, "dark");
  const theme = at({});
  assert.deepStrictEqual(theme, { ...T.sample, findText: "#A8CC85", editor: "#0F1C24", selection: "#45947159", find: "#E3BE6826" }, "لونُ السمة");
  const c = A.fitEditor("#3A7BD5", T), L = A.layersFor(c, T);
  const custom = at({}, "#3A7BD5");
  assert.deepStrictEqual([custom.editor, custom.selection, custom.find], [c, L[SEL], L[FIND]], "محرّرٌ مخصَّصٌ بطبقاته");
  // ما كتبناه نحن للمحرّر السابق لا يبقى في المثال.
  const old = { [D]: { ...A.editorCustomizations("#101A2C", T) } };
  assert.strictEqual(at(old, "#3A7BD5", old).editor, c, "بقي محرّرُنا السابق");
  assert.deepStrictEqual(at(old, "", old), theme, "الإرجاعُ إلى السمة لم يصل المثال");
  // ومن الحالة المحفوظة وحدها: خلفيّةٌ بلا بقيّة البصمة لا يعرفها الدمجُ من الملفّ.
  const bg = { [D]: { "editor.background": "#101A2C" } };
  assert.strictEqual(at(bg, "#3A7BD5", bg).editor, c, "محرّرُنا السابق حُسب للمستخدم");
  // ممنوع: محرّرُ المستخدم يبقى وإن اختار غيرَه، في الكتلة وأعلى الملفّ — والكتلةُ تغلب.
  assert.strictEqual(at({ [D]: { "editor.background": "#223344" } }, "#3A7BD5").editor, "#223344");
  assert.strictEqual(at({ "editor.background": "#223344" }, "#3A7BD5").editor, "#223344");
  assert.strictEqual(at({ "editor.background": "#223344", [D]: { "editor.background": "#445566" } }).editor, "#445566", "أعلى الملفّ غلب الكتلة");
  const fg = at({ [D]: { "editor.foreground": "#FFFFFF" } }, "#3A7BD5");
  assert.deepStrictEqual([fg.editor, fg.text], ["#0F1C24", "#FFFFFF"], "نصُّ المستخدم يمنع المحرّر");
  // ما كتبه من التحديد بلونه، والبحثُ يتبع.
  const mine = at({ [SEL]: "#F008" }, "#3A7BD5");
  assert.deepStrictEqual([mine.selection, mine.find], ["#F008", L[FIND]]);
  // كلمةُ البحث من بقيّة النتائج: مفتاحُها ‏findMatchForeground، والآخرُ للحاليّة وحدها فلا يصل المثال.
  assert.strictEqual(at({ [D]: { "editor.findMatchForeground": "#010203" } }).findText, "#010203");
  assert.strictEqual(at({ [D]: { "editor.findMatchHighlightForeground": "#010203" } }).findText, T.sample.string, "حبرُ النتيجة الحاليّة على بقيّة النتائج");
  // ما ليس كودًا: لونُ السمة، ولا يصل الصفحةَ نصٌّ آخر.
  for (const bad of ["default", "red", "#12", "#12345", "#1234567", "url(x)", "#FFFFFF;x", 5, null]) {
    assert.strictEqual(at({ [D]: { [SEL]: bad } }).selection, "#45947159", String(bad));
  }
  // والكتلةُ تغلب وإن لم تكن قيمتُها كودًا: أعلى الملفّ لا يُرسَم.
  assert.strictEqual(at({ [SEL]: "#FF000040", [D]: { [SEL]: "default" } }).selection, "#45947159", "أعلى الملفّ مكانَ كتلةٍ تغلبه");
  assert.strictEqual(A.sampleOf({ [D]: { [SEL]: "#FF000040" } }, {}, "", "light").selection, "#0F7C6E40", "كتلةُ سمةٍ في الأخرى");
  assert.deepStrictEqual(at({ [D]: "تالف" }), theme);
});
