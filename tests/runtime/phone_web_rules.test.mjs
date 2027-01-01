// اختبارُ حُكم مِجَسّ الهاتف وحالاتِه [T392]، بلا متصفّح: يعمل حيث يعمل ports.test.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { CASES, DESKTOP_FONT, LATE_FONT, PHONE_FONT, PHONE_TERM, mismatch, settle } from "./phone_web_rules.mjs";

const sleep = async () => {};
/** قارئٌ يعطي القيمَ بترتيبها، ثمّ آخرَها. */
const feed = (...xs) => { let i = 0; return async () => xs[Math.min(i++, xs.length - 1)]; };
const GOOD = { phone: true, font: PHONE_FONT };

test("المخالفة: تُسمّي المفتاحَ وما قُرئ وما يُنتظر، وما لم يُقَس مخالفة", () => {
  assert.equal(mismatch(GOOD, { ...GOOD, term: "9px" }), "");
  assert.equal(mismatch(GOOD, { phone: true, font: "15px" }), "خطُّ المحرّر: قُرئ 15px والمنتظَر 13px");
  assert.equal(mismatch({ keys: 0 }, {}), "مرّاتُ عمل الاختصار: قُرئ لا شيء والمنتظَر 0");
  assert.equal(mismatch({ phone: true }, { phone: false }), "وضعُ الهاتف: قُرئ لا يعمل والمنتظَر يعمل");
  const keys = new Set(CASES.flatMap(c => c.steps.flatMap(s => Object.keys(s.see))));
  for (const k of keys) assert.ok(!mismatch({ [k]: 1 }, {}).startsWith("undefined"), `${k}: لا اسمَ له في رسالة الفشل`);
  assert.notEqual(mismatch({ phone: false }, null), "", "صفحةٌ لم تُقرأ عُدّت مطابقة");
});

test("الاستقرار: قراءتان متتاليتان، فالقيمةُ العابرةُ لا تنجح", async () => {
  const bad = { phone: true, font: DESKTOP_FONT };
  assert.equal(await settle(feed(bad, GOOD, GOOD), GOOD, { sleep }), "");
  assert.equal(await settle(feed(GOOD, bad), GOOD, { sleep }), mismatch(GOOD, bad), "قيمةٌ عابرةٌ نجحت");
  assert.equal(await settle(feed(GOOD, bad, GOOD, bad), GOOD, { sleep }), mismatch(GOOD, bad));
});

test("الحالات: تقيس الهاتفَ وما ليس هاتفًا، وكلَّ ما يضيفه الوضع", () => {
  const all = CASES.flatMap(c => c.steps.map(s => ({ ...s, c })));
  assert.equal(new Set(CASES.map(c => c.id)).size, CASES.length);
  for (const k of ["phone", "font", "term", "keys"]) {
    for (const [on, id] of [["هاتف", /phone|fold/], ["حاسوب", /desktop/], ["جهازٍ لوحيّ", /tablet/]])
      assert.ok(all.some(s => id.test(s.c.id) && s.see[k] !== undefined), `${k}: لا يُقاس على ${on}`);
  }
  for (const [k, v] of Object.entries({ phone: false, font: DESKTOP_FONT, term: DESKTOP_FONT, keys: 0 }))
    assert.ok(all.some(s => s.c.id === "fold" && s.see[k] === v), `${k}: لا يُقاس زوالُه حين يُفتح المطويّ`);
  // الحاسوبُ واللوحيّ لا يُنتظر منهما شيءٌ من الهاتف، وإلّا نجح التسرّب.
  for (const s of all.filter(s => ["desktop", "tablet"].includes(s.c.id)))
    for (const [k, v] of Object.entries(s.see)) assert.ok(![true, 1, PHONE_FONT, PHONE_TERM].includes(v), `${s.c.id}: ينتظر ${k}=${v}`);
});

test("الإضافةُ المتأخّرة: افتراضُها ما تنتظره الحالة، ولا يساوي ما عداه", () => {
  const pkg = JSON.parse(readFileSync(new URL("./phone/late/package.json", import.meta.url), "utf8"));
  assert.deepEqual(pkg.contributes.configurationDefaults, { "editor.fontSize": parseInt(LATE_FONT, 10), "terminal.integrated.fontSize": parseInt(LATE_FONT, 10) });
  assert.equal(new Set([LATE_FONT, PHONE_FONT, PHONE_TERM, DESKTOP_FONT]).size, 4);
});

test("وما يكتبه المستخدمُ يغلب في المحرّر والطرفيّة: رقمٌ لا يضعه غيرُه [T1188]", () => {
  const { steps } = CASES.find(c => c.id === "own");
  for (const [key, k] of [["editor.fontSize", "font"], ["terminal.integrated.fontSize", "term"]]) {
    const step = steps.find(s => s.do?.set?.key === key);
    assert.equal(step?.see[k], `${step?.do.set.value}px`, `${key}: لا يُنتظر ما كتبه المستخدم`);
    assert.ok(![PHONE_FONT, PHONE_TERM, DESKTOP_FONT, LATE_FONT].includes(step.see[k]), `${key}: رقمٌ يضعه غيرُ المستخدم`);
  }
});
