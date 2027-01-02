// اختبارُ قواعد الحكم في مجسّ منتقي الأيقونات [BR-15 · T55]: الشواهدُ على مقاطعَ حقيقيّةٍ من حزمتين، وعمرُ الحزمة من
// رقم إصدارها، وهندسةُ الصفّ، والخصائصُ المضمَّنة، وحبرُ القوس. بلا تطبيق: يعمل حيث يعمل ports.test.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { witnesses, WITNESS_PATTERNS, INTRODUCED_BY, commitHourFromVersion, freshness, rowVerdict, inlineStylesVerdict, inkVerdict, stripBidi }
  from "./icon_picker_rules.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const B = JSON.parse(readFileSync(join(HERE, "fixtures", "icon_picker_bundles.json"), "utf8"));

test("الشواهد: الحزمةُ بعد الرُّقَع تحملها كلَّها، والتي قبلها لا تحمل شيئًا", () => {
  assert.deepEqual(witnesses(B.after.js, B.after.css), { grid: true, keys: true, layout: true, label: true, arch: true, lexicon: true });
  assert.deepEqual(witnesses(B.before.js, B.before.css), { grid: false, keys: false, layout: false, label: false, arch: false, lexicon: false });
  assert.deepEqual(witnesses(null, null), { grid: null, keys: null, layout: null, label: null, arch: null, lexicon: null });
});

test("الشواهد: تحتمل تغيّرَ التصغير (أسماءٌ بـ$، وهكسٌ صغير، ومسافات، وفاصلٌ أطول)", () => {
  assert.ok(WITNESS_PATTERNS.label.re.test('var a$="vscode",$b="mihrab",c$=["vscode","\\u0645\\u062d\\u0631\\u0627\\u0628"]'));
  assert.ok(WITNESS_PATTERNS.label.re.test('x = "vscode", y = "mihrab", z = [ "vscode", "محراب" ]'));
  const pad = "x".repeat(900);
  assert.ok(WITNESS_PATTERNS.keys.re.test(`"iconSelectBoxInputEmpty",!0);${pad}function f(s){return g(s.domNode).getComputedStyle(s.domNode).direction === "rtl"}`));
  assert.ok(WITNESS_PATTERNS.layout.re.test(`"Insufficient width");${pad}a.style.marginInlineEnd = \`\${n}px\``));
  // والفيزيائيُّ لا يُقرأ منطقيًّا.
  assert.ok(!WITNESS_PATTERNS.layout.re.test(`"Insufficient width");a.style.marginRight=\`\${n}px\``));
});

test("عمرُ الحزمة: ساعةُ الإيداع من رقم الإصدار [VER-01]", () => {
  // ‏1.143.18514: الوسم 1.143.1 والساعة 8514 = اليوم 354 الساعة 18 ⇒ 20 ديسمبر 18:00 UTC.
  assert.equal(commitHourFromVersion("1.143.18514"), Date.UTC(2026, 11, 20, 18));
  assert.equal(commitHourFromVersion("1.143.17878"), Date.UTC(2026, 10, 24, 6)); // 7878 = اليوم 328 الساعة 6
  // العدُّ يستمرّ عبر رأس السنة [T1202]، وأوّلُه وآخرُه.
  assert.equal(commitHourFromVersion("1.143.18783"), Date.UTC(2026, 11, 31, 23));
  assert.equal(commitHourFromVersion("1.143.18784"), Date.UTC(2027, 0, 1));
  assert.equal(commitHourFromVersion("1.143.10024"), Date.UTC(2026, 0, 1));
  assert.equal(commitHourFromVersion("1.143.19999"), Date.UTC(2027, 1, 20, 15));
  for (const v of ["1.143.6", "1.143.10", "1.143.68514", "1.143.10023", "1.143.110000", "", null]) assert.equal(commitHourFromVersion(v), null, String(v));
});

test("عمرُ الحزمة: يحمل ⇒ يُقاس · أقدم ⇒ فجوة · أحدثُ ولا يحمل ⇒ فشل · لا يُعرف ⇒ فجوة", () => {
  const intro = Date.UTC(2026, 11, 12, 9, 40);
  assert.equal(freshness(true, null, null), "carries");
  assert.equal(freshness(false, Date.UTC(2026, 10, 24, 22), intro), "stale");
  assert.equal(freshness(false, Date.UTC(2026, 11, 20, 18), intro), "missing");
  // الساعةُ نفسُها: لا يُقال «أقدم» (فشلٌ كاذبٌ نادرٌ خيرٌ من نجاحٍ كاذب).
  assert.equal(freshness(false, Date.UTC(2026, 11, 12, 9), intro), "missing");
  assert.equal(freshness(false, null, intro), "unknown");
  assert.equal(freshness(false, Date.UTC(2026, 11, 20, 18), null), "unknown");
  assert.equal(freshness(null, Date.UTC(2026, 11, 20, 18), intro), "unknown");
});

const row = (n, right, w = 36, gap = 2) => Array.from({ length: n }, (_, i) => ({ r: right - i * (w + gap), l: right - i * (w + gap) - w }));

test("الصفّ: على الحافّة بفراغٍ واحد ⇒ نجح، ومميِّزٌ ما دام الفراغ أكبرَ من التسامح", () => {
  const v = rowVerdict(row(12, 868.8), 868.8);
  assert.ok(v.ok && v.discriminating, JSON.stringify(v));
  // الهامشُ الفيزيائيُّ في RTL: فراغٌ بمقدار الهامش قبل الأوّل.
  assert.ok(!rowVerdict(row(12, 866.8), 868.8).ok);
  // فراغٌ غيرُ متساوٍ.
  const r = row(12, 868.8); r[5] = { l: r[5].l - 3, r: r[5].r - 3 };
  assert.ok(!rowVerdict(r, 868.8).ok);
  // هامشُ صفر: يُقاس ولا يميّز.
  assert.equal(rowVerdict(row(12, 868.8, 38, 0), 868.8).discriminating, false);
  assert.equal(rowVerdict([{ l: 0, r: 1 }], 1).ok, false);
});

test("الخصائصُ المضمَّنة: منطقيّةٌ على الرموز والحاوية، ولا فيزيائيّ", () => {
  const ok = "width: 36px; height: 36px; margin-inline-end: 2px;";
  assert.ok(inlineStylesVerdict([ok, ok], "overflow: hidden; padding-inline: 0px;").ok);
  assert.ok(inlineStylesVerdict([ok], "padding-inline-start: 1px; padding-inline-end: 2px;").ok);
  assert.ok(!inlineStylesVerdict(["width: 36px; margin-right: 2px;"], "padding-inline: 0px;").ok);
  assert.ok(!inlineStylesVerdict([ok], "padding-left: 1px; padding-right: 2px;").ok);
  assert.ok(!inlineStylesVerdict([ok], "overflow: hidden;").ok, "الحاويةُ بلا حشوةٍ منطقيّة");
  assert.ok(!inlineStylesVerdict([], "padding-inline: 0px;").ok, "لا رموز");
});

test("حبرُ القوس: على مركز النصّ ⇒ نجح؛ مزاحٌ أو مقصوصٌ أو ليس القوس ⇒ فشل", () => {
  const base = { clipTop: 48.8, clipH: 32, labelCentre: 64.8, hiddenInk: null };
  assert.ok(inkVerdict({ ...base, ink: { top: 10, bottom: 21 } }).ok);
  assert.ok(!inkVerdict({ ...base, ink: { top: 12, bottom: 23 } }).ok, "إزاحةُ 2px");
  assert.ok(!inkVerdict({ ...base, ink: { top: 20, bottom: 31 } }).ok, "يلمس الحدَّ الأسفل");
  assert.ok(!inkVerdict({ ...base, ink: { top: 0, bottom: 11 } }).ok, "يلمس الحدَّ الأعلى");
  assert.ok(!inkVerdict({ ...base, ink: { top: 10, bottom: 21 }, hiddenInk: { top: 10, bottom: 21 } }).ok, "الحبرُ ليس القوس");
  assert.ok(!inkVerdict({ ...base, ink: null }).ok);
});

test("stripBidi: ينزع العزلَ وعلامتَي الاتّجاه", () => {
  assert.equal(stripBidi("⁨التقدّم الدائم⁩‏"), "التقدّم الدائم");
});

test("مصادرُ الرقع: كلُّ مسارٍ موجودٌ وفيه نصُّه، ولكلِّ شاهدٍ مصدر", () => {
  assert.deepEqual(Object.keys(INTRODUCED_BY).sort(), Object.keys(WITNESS_PATTERNS).sort());
  for (const [kind, [path, needle]] of Object.entries(INTRODUCED_BY)) {
    const f = join(ROOT, path);
    assert.ok(existsSync(f), `${kind}: ${path} غير موجود — نُقل؟ حدِّث INTRODUCED_BY`);
    if (needle) assert.ok(readFileSync(f, "utf8").includes(needle), `${kind}: «${needle}» ليس في ${path}`);
  }
});
