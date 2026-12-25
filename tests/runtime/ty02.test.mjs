// [TY-02] جدولُ حالاتِ حكم الحبر — بلا تطبيق: يعمل في الوظيفة السريعة.
//     node --test tests/runtime/ty02.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { proseModes, ty02Verdict } from "./ty02.mjs";

const ink = { plainInkEm: 1.867, composedInkEm: 2.683 };
const prose = proseModes({
  "editor.lineHeight": 2.0,
  "[markdown]": { "editor.textDirection": "rtl", "editor.lineHeight": 2.8 },
  "[plaintext]": { "editor.textDirection": "rtl", "editor.lineHeight": 2.8 },
  "[python]": { "editor.textDirection": "ltr" },
});
// القياسُ عند حجم ‎15‎: بلا تشكيل ‎28px‎ · الأطراف ‎40.25px‎ · المشكولة ‎34.61px‎.
const at = (lh, modeId) => ({
  present: true, modeId, fontSizePx: 15, lineHeightPx: lh, lineHeightEm: +(lh / 15).toFixed(3),
  plainHamza: 28, extremes: 40.25, tashkeel: 34.61, tashkeelExtraPx: 11,
  plainHamzaRatio: +(28 / lh).toFixed(3), extremesRatio: +(40.25 / lh).toFixed(3),
  tashkeelRatio: +(34.61 / lh).toFixed(3),
});

test("proseModes: كتلُ rtl وحدَها، والمفتاحُ المدموجُ يُفكّ", () => {
  assert.deepEqual([...prose].sort(), ["markdown", "plaintext"]);
  assert.deepEqual([...proseModes({ "[markdown][plaintext]": { "editor.textDirection": "rtl" } })].sort(),
    ["markdown", "plaintext"]);
});

test("proseModes: لغةُ الكود اليمينيّةُ ليست نثرًا، وحدَها أو في مفتاحٍ مدموج", () => {
  assert.deepEqual([...proseModes({ "[alif]": { "editor.textDirection": "rtl" } })], []);
  assert.deepEqual([...proseModes({ "[markdown][alif]": { "editor.textDirection": "rtl" } })], ["markdown"]);
});

test("الكودُ على ‎30px‎ ينجح بأرضيّة الكود", () => {
  assert.equal(ty02Verdict(at(30, "python"), prose, ink).status, "pass");
});

test("النثرُ على ‎42px‎ ينجح، وعلى ‎30px‎ (سقطت كتلتُه) يحمرّ", () => {
  assert.equal(ty02Verdict(at(42, "markdown"), prose, ink).status, "pass");
  assert.equal(ty02Verdict(at(30, "plaintext"), prose, ink).status, "fail");
});

test("لغةٌ مجهولةٌ تُتخطّى ولا تُحسَب كودًا", () => {
  // سطرُ ‎30px‎ بلا modeId: لو عُدّ كودًا لخضرّ.
  assert.equal(ty02Verdict(at(30, null), prose, ink).status, "skip");
});

test("الكودُ دون الأرضيّة أو بهامشٍ ضيّق يحمرّ", () => {
  assert.equal(ty02Verdict(at(27, "python"), prose, ink).status, "fail"); // يتجاوز السطر
  assert.equal(ty02Verdict(at(29, "python"), prose, ink).status, "fail"); // هامش ‎3.4٪‎
});

test("قياسٌ حيٌّ يبتعد عن الملفّ يحمرّ", () => {
  const m = at(30, "python");
  m.plainHamza = 25; m.plainHamzaRatio = +(25 / 30).toFixed(3);
  const v = ty02Verdict(m, prose, ink);
  assert.equal(v.status, "fail");
  assert.match(v.detail, /أعد القياس/);
  const p = at(42, "markdown");
  p.extremes = 36; p.extremesRatio = +(36 / 42).toFixed(3);
  const vp = ty02Verdict(p, prose, ink);
  assert.equal(vp.status, "fail");
  assert.match(vp.detail, /أعد القياس/);
});

test("النثرُ بهامشٍ ضيّق يحمرّ", () => {
  assert.equal(ty02Verdict(at(41, "markdown"), prose, ink).status, "fail"); // هامش ‎1.8٪‎
});

test("سطحٌ غيرُ المطلوب يحمرّ ولو نجح بأرضيّته", () => {
  // العيّنةُ النصّيّةُ بقيت نشطةً، أو فُتح ملفُّ .py بلغة plaintext: نجاحٌ باسمٍ خطأ.
  assert.equal(ty02Verdict(at(42, "plaintext"), prose, ink, "code").status, "fail");
  assert.equal(ty02Verdict(at(30, "python"), prose, ink, "prose").status, "fail");
  assert.equal(ty02Verdict(at(30, "python"), prose, ink, "code").status, "pass");
  assert.equal(ty02Verdict(at(42, "markdown"), prose, ink, "prose").status, "pass");
});

test("قياسٌ ليس رقمًا يحمرّ ولا ينجح", () => {
  const m = at(30, "python");
  m.plainHamzaRatio = NaN; m.plainHamza = NaN;
  assert.equal(ty02Verdict(m, prose, ink).status, "fail");
  const n = at(30, "python"); n.lineHeightPx = NaN;
  assert.equal(ty02Verdict(n, prose, ink).status, "fail");
});

test("لا سطرَ ⇒ تخطٍّ", () => {
  assert.equal(ty02Verdict({ present: false }, prose, ink).status, "skip");
});
