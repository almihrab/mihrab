// سجلُّ الرحلات بلا تطبيقٍ ولا شاشة [UXJ-01]: ما الذي يُعَدّ نجاحًا، وما الذي يوقف الإصدار.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createJournal, unusedLimits } from "./journal.mjs";
import { arabicKeycodes, parseControls } from "./desktop.mjs";

const T = { goal: "غاية", expect: "ما يُنتظر" }, ok = () => {}, boom = () => { throw new Error("عطب"); };

async function record(t, run, { limits, shoot = f => writeFileSync(f, "x") } = {}) {
  const out = mkdtempSync(join(tmpdir(), "mihrab-journal-"));
  t.after(() => rmSync(out, { recursive: true, force: true }));
  const j = createJournal({ out, target: "هدف", shoot, limits, log: ok });
  await run(j);
  const read = f => JSON.parse(readFileSync(join(out, f), "utf8"));
  return { j, out, read, results: j.steps.map(s => `${s.journey}/${s.id}:${s.result}`) };
}

test("خطوةٌ نجحت: صورةٌ مرقّمةٌ على القرص، وما فعله المستخدم، والصورُ الإضافيّةُ قبلها", async t => {
  const { j, out, results } = await record(t, j => j.journey("r01", step => step("a", T, async s => { s.did("نقر"); await s.shot(); })));
  assert.deepEqual(results, ["r01/a:pass"]);
  assert.deepEqual(j.steps[0].did, ["نقر"]);
  assert.deepEqual(j.steps[0].shots, ["shots/r01-01-a-1.png", "shots/r01-01-a.png"]);
  assert.ok(j.steps[0].shots.every(f => existsSync(join(out, f))));
  assert.deepEqual(j.broken(), []);
});

test("خطوةٌ فشلت: تُصوَّر بسببها، وما بعدها في رحلتها لم يُبلَغ ولم يُشغَّل، والرحلةُ التالية تمضي", async t => {
  let ran = false;
  const { j, results } = await record(t, async j => {
    await j.journey("r01", async step => { await step("a", T, boom); await step("b", T, () => { ran = true; }); });
    await j.journey("r02", step => step("a", T, ok));
  });
  assert.deepEqual(results, ["r01/a:fail", "r01/b:blocked", "r02/a:pass"]);
  assert.equal(j.steps[0].reason, "عطب");
  assert.equal(j.steps[0].shots.length, 1);
  assert.equal(ran, false);
  assert.deepEqual(j.broken(), ["r01"]);
});

test("تعذُّرُ التصوير فشل: خطوةٌ لا يراها أحدٌ لا تُحسب نجاحًا", async t => {
  const { j, results } = await record(t, j => j.journey("r01", step => step("a", T, ok)), { shoot: boom });
  assert.deepEqual(results, ["r01/a:fail"]);
  assert.match(j.steps[0].reason, /تعذّر التصوير/);
});

test("«لا ينطبق» لما في جدول الحدود وحدَه: لا يُشغَّل، ولا يكسر الرحلة، ولا يُخفي فشلًا على هدفٍ آخر", async t => {
  const run = j => j.journey("r02", async step => { await step("consent", T, boom); await step("next", T, ok); });
  const here = await record(t, run, { limits: { "هدف": { "r02/consent": "سبب" } } });
  assert.deepEqual(here.results, ["r02/consent:na", "r02/next:pass"]);
  assert.equal(here.j.steps[0].reason, "سبب");
  assert.deepEqual(here.j.broken(), []);
  const other = await record(t, run, { limits: { "هدفٌ آخر": { "r02/consent": "سبب" } } });
  assert.deepEqual(other.results, ["r02/consent:fail", "r02/next:blocked"]);
});

test("عطبٌ خارج الخطوات، ورحلةٌ بلا خطوات، ومعرّفٌ مكرَّر: كلُّها رحلةٌ مكسورة لا صمت", async t => {
  const { j, results } = await record(t, async j => {
    await j.journey("r01", boom);
    await j.journey("r02", ok);
    await j.journey("r03", async step => { await step("a", T, ok); await step("a", T, ok); });
  });
  assert.deepEqual(results, ["r01/crash:fail", "r02/empty:fail", "r03/a:pass", "r03/crash:fail"]);
  assert.deepEqual(j.broken(), ["r01", "r02", "r03"]);
});

test("المتوقَّعُ في ملفٍّ منفصل: journey.json لا يكشفه لمن يقرأ الصورَ أوّلًا", async t => {
  const { read } = await record(t, j => j.journey("r01", step => step("a", T, ok)));
  assert.ok(!JSON.stringify(read("journey.json")).includes(T.expect));
  assert.equal(read("journey.json").steps[0].goal, T.goal);
  assert.deepEqual(read("expected.json").steps, [{ journey: "r01", n: 1, id: "a", expect: T.expect }]);
});

test("حدٌّ لا خطوةَ باسمه يُكشَف، إلّا لرحلةٍ لم تُشغَّل", () => {
  const limits = { "هدف": { "r01/old": "سبب", "r01/a": "سبب", "r09/x": "سبب" } };
  assert.deepEqual(unusedLimits(limits, "هدف", [{ journey: "r01", id: "a" }], ["r01"]), ["r01/old"]);
  assert.deepEqual(unusedLimits(limits, "هدفٌ آخر", [], ["r01"]), []);
});

test("مفاتيحُ اللوحة العربيّة: موضعُ كلّ حرفٍ على لوحة 101، وحرفٌ بلا مفتاحٍ مفردٍ خطأ", () => {
  assert.deepEqual(arabicKeycodes("مرحبا ذ"), [46, 55, 33, 41, 43, 65, 49]);
  assert.throws(() => arabicKeycodes("أ"), /«أ»/);
});

test("عناصرُ المثبّت: علامةُ الاختصار & تُحذف، والمعطّلُ يُعرَف، والسطرُ الناقص يُهمَل", () => {
  assert.deepEqual(parseControls("TNewButton\tال&تالي\t10\t20\t0\r\nناقص\nTNewButton\t&تثبيت\t1\t2\t1"), [
    { cls: "TNewButton", text: "التالي", x: "10", y: "20", on: false }, { cls: "TNewButton", text: "تثبيت", x: "1", y: "2", on: true }]);
});
