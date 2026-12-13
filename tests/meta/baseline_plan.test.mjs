// اختبارُ وحدةٍ لقاعدة الأساس في `mutation.mjs` [TST-08] — node --test tests/meta/baseline_plan.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { classify, entryHash, fingerprintOf, groupByGuard, runBlocks, secMiss } from "./baseline_plan.mjs";

const mu = (id, guard = "g1", o = {}) => ({ id, guard, expect: "E", ...o });

// ‏io مكتوبٌ سلفًا: ‏outcomes ⇒ حكمُ كلّ مُصاب، ‏fps ⇒ بصماتٌ متتالية (الأخيرةُ تتكرّر)، ‏bases ⇒ رموزُ الأساس.
// يُرجع سجلَّ النداءات بالترتيب: ‏B:<أمر> للأساس، ‏P:<معرّف> للزرع، ‏R:<معرّف> لأساسٍ أحمر.
function fakeIo({ outcomes = {}, fps = ["f"], bases = [], skip = [] } = {}) {
  const calls = [];
  let fi = 0, bi = 0;
  const io = {
    note: () => {},
    prepare: m => !skip.includes(m.id),
    baseline: cmd => { calls.push(`B:${cmd}`); return { code: bases[bi++] ?? 0, out: "" }; },
    baseRed: m => calls.push(`R:${m.id}`),
    plant: m => { calls.push(`P:${m.id}`); return { code: 1 }; },
    judge: m => outcomes[m.id] ?? "killed",
    fingerprint: () => { calls.push("F"); return fps[Math.min(fi++, fps.length - 1)]; },
  };
  return { io, calls };
}
// ‏calls بلا F (نداءاتُ البصمة) لمعظم الحالات؛ ‏raw معها.
const run = (ms, opt, each = false) => {
  const f = fakeIo(opt);
  const r = runBlocks(groupByGuard(ms), f.io, { each });
  return { ...r, calls: f.calls.filter(c => c !== "F"), raw: f.calls };
};

test("groupByGuard: بالأمر، بترتيب أوّل ظهور، والمُصاباتُ بترتيبها — والكتلةُ المقطوعةُ في السجلّ تلتئم", () => {
  const g = groupByGuard([mu("a", "x"), mu("b", "y"), mu("c", "x"), mu("d", "y --flag")]);
  assert.deepEqual(g.map(b => [b.cmd, b.mutants.map(m => m.id)]), [["x", ["a", "c"]], ["y", ["b"]], ["y --flag", ["d"]]]);
});

test("كتلةٌ نظيفة: أساسٌ واحدٌ ثمّ N زرعًا (‏N+1 لا 2N)", () => {
  const r = run([mu("a"), mu("b"), mu("c")]);
  assert.deepEqual(r.calls, ["B:g1", "P:a", "P:b", "P:c"]);
  assert.deepEqual([r.runs, r.baselines, r.planted, r.baseReds], [4, 1, 3, 0]);
});

test("‏each: أساسٌ قبل كلّ مُصاب — السلوكُ القديم", () => {
  const r = run([mu("a"), mu("b")], {}, true);
  assert.deepEqual(r.calls, ["B:g1", "P:a", "B:g1", "P:b"]);
  assert.deepEqual([r.runs, r.baselines], [4, 2]);
  assert.ok(!r.raw.includes("F"), "‏each لا يحتاج البصمة: git status لكلّ مُصابٍ بلا فائدة");
});

test("تبدُّلُ الأمر يُعيد الأساس، ولو عاد الأمرُ الأوّلُ بعده (خانةٌ واحدة لا جدول)", () => {
  // ترتيبُ الكتل من groupByGuard، فيُبنى الإدخالُ كتلًا مباشرةً ليُقاس العَودُ إلى أمرٍ سابق.
  const f = fakeIo();
  runBlocks([{ cmd: "g1", mutants: [mu("a")] }, { cmd: "g2", mutants: [mu("b", "g2")] }, { cmd: "g1", mutants: [mu("c")] }], f.io);
  assert.deepEqual(f.calls.filter(c => c !== "F"), ["B:g1", "P:a", "B:g2", "P:b", "B:g1", "P:c"]);
});

test("كلُّ ما ليس قتلًا نظيفًا يُعيد الأساسَ قبل التالي", () => {
  for (const outcome of ["survived", "timeout", "other", "secmiss"]) {
    const r = run([mu("a"), mu("b"), mu("c")], { outcomes: { a: outcome } });
    assert.deepEqual(r.calls, ["B:g1", "P:a", "B:g1", "P:b", "P:c"], `بعد «${outcome}» لم يُعَد الأساس`);
  }
});

test("بصمةٌ تغيّرت بعد قتلٍ نظيف تُعيد الأساس؛ ولم تتغيّر فلا", () => {
  // البصماتُ: بعد الأساس f، بعد a ‏f2 (تغيّرت)، بعد الأساس الثاني f2، بعد b ‏f2 (كما هي)، بعد c ‏f2.
  const r = run([mu("a"), mu("b"), mu("c")], { fps: ["f", "f2"] });
  assert.deepEqual(r.calls, ["B:g1", "P:a", "B:g1", "P:b", "P:c"]);
});

test("أساسٌ أحمر: لا يُزرَع المُصاب، ويُعاد الأساسُ للتالي — والحكمُ السابقُ لا يُمَسّ", () => {
  // ‏a نجا فأُعيد الأساس فاحمرّ: ‏b لا يُزرَع (‏R:b)، ثمّ أساسٌ جديدٌ أخضر لـc. (و‏b «سببٌ آخر» لو زُرع: يظهر
  // ‏P:b في التسلسل لا انهيارٌ يخفي السبب.)
  const r = run([mu("a"), mu("b"), mu("c")], { outcomes: { a: "survived", b: "other" }, bases: [0, 1, 0] });
  assert.deepEqual(r.calls, ["B:g1", "P:a", "B:g1", "R:b", "B:g1", "P:c"]);
  assert.deepEqual([r.planted, r.baseReds], [2, 1], "الطريقةُ القديمة كانت تعدّ أساسَ b الأحمرَ أيضًا");
});

test("كتلةٌ كلُّها مُتخطّاةٌ لا تُشغِّل الأساس، والمُتخطّى في وسطها لا يُعيده", () => {
  assert.deepEqual(run([mu("a"), mu("b")], { skip: ["a", "b"] }).calls, []);
  assert.deepEqual(run([mu("a"), mu("b"), mu("c")], { skip: ["b"] }).calls, ["B:g1", "P:a", "P:c"]);
});

test("classify: المهلةُ، والنجاة، وسببٌ آخر، والقسم، والقتل", () => {
  const m = mu("a", "g", { expect: "نصّ" });
  assert.equal(classify({ code: null, out: "" }, m).outcome, "timeout");
  assert.equal(classify({ code: 0, out: "❌ نصّ" }, m).outcome, "survived");
  assert.equal(classify({ code: 1, out: "❌ شيءٌ آخر" }, m).outcome, "other");
  assert.equal(classify({ code: 1, out: "  ✅ نصّ\n❌ شيءٌ آخر" }, m).outcome, "other", "‏expect في سطر نجاحٍ لا يُحسَب");
  assert.equal(classify({ code: 1, out: "❌ نصّ" }, m).outcome, "killed");
  const s = mu("s", "g", { expect: "نصّ", sec: "S1" });
  assert.equal(classify({ code: 1, out: "❌ نصّ", trace: [{ sec: "S2", kind: "bad", msg: "نصّ" }] }, s).outcome, "secmiss");
  assert.equal(classify({ code: 1, out: "❌ نصّ", trace: [{ sec: "S1", kind: "bad", msg: "نصّ" }] }, s).outcome, "killed");
  assert.match(secMiss(null, "S1", "x"), /لم يُكتب ملفُّ التتبّع/);
});

test("fingerprintOf: مرتَّبةٌ، ومجلّدُ التفريغ مستثنًى بحدِّ المسار، والإضافةُ تُحسَب", () => {
  const z = "?? b.txt\0 M a.py\0!! dump/x.txt\0!! dumpster/\0";
  const f = fingerprintOf(z, { ignore: ["dump"] });
  assert.equal(f, " M a.py\n!! dumpster/\n?? b.txt\n", "‏dumpster ليس تحت dump");
  assert.equal(fingerprintOf("?? b.txt\0 M a.py\0", { ignore: ["dump"] }), fingerprintOf(" M a.py\0?? b.txt\0", { ignore: ["dump"] }));
  assert.notEqual(fingerprintOf("", { extra: "site-mark" }), fingerprintOf(""));
});

test("fingerprintOf: المحتوى لا الحالةُ وحدها، والمتجاهَلُ بلا محتوى، والنقلُ بمساريه", () => {
  // تعديلٌ ثانٍ لملفٍّ معدَّلٍ أصلًا: ‏` M a.py` كما هو، والمحتوى تغيّر.
  const z = " M a.py\0?? new/f.txt\0!! build/x.pyc\0";
  const before = fingerprintOf(z, { hash: p => ({ "a.py": "1", "new/f.txt": "2" })[p] });
  const after = fingerprintOf(z, { hash: p => ({ "a.py": "9", "new/f.txt": "2" })[p] });
  assert.notEqual(before, after, "محتوى ملفٍّ معدَّلٍ أصلًا تغيّر ولم يُرَ");
  const seen = [];
  fingerprintOf(z, { hash: p => { seen.push(p); return "x"; } });
  assert.deepEqual(seen.sort(), ["a.py", "new/f.txt"], "المتجاهَلُ (!!) لا يُقرأ محتواه");
  // ‏-z: ‏`R  جديد\0قديم\0` — القديمُ بلا حالة، فيُقرأ مع الجديد لا مدخلًا مستقلًّا مبتورًا.
  assert.equal(fingerprintOf("R  b.py\0a.py\0 M c.py\0"), " M c.py\nR  b.py ← a.py\n");
});

test("fingerprintOf: ‏fold يستثني مجلّدَ التفريغ بلا حالة أحرف، وبلاه بحالتها", () => {
  const z = "!! Dump/x.txt\0 M a.py\0";
  assert.equal(fingerprintOf(z, { ignore: ["dump/"], fold: true }), " M a.py\n", "‏Dump هو dump على ويندوز");
  assert.equal(fingerprintOf(z, { ignore: ["dump"] }), " M a.py\n!! Dump/x.txt\n", "بلا fold الحالةُ تُحسَب");
  assert.equal(fingerprintOf("!! Dumpster/y\0", { ignore: ["dump"], fold: true }), "!! Dumpster/y\n", "‏fold لا يُسقط حدَّ المسار");
});

test("entryHash: الملفُّ بمحتواه، والمجلّدُ بما تحته، والغائبُ «غائب»", () => {
  const d = mkdtempSync(join(tmpdir(), "tst08-"));
  try {
    const f = join(d, "f.txt");
    writeFileSync(f, "a");
    const h1 = entryHash(f);
    writeFileSync(f, "b");
    assert.notEqual(entryHash(f), h1, "محتوى الملفّ تغيّر ولم يُرَ");
    const sub = join(d, "nested");
    mkdirSync(join(sub, "deep"), { recursive: true });
    writeFileSync(join(sub, "deep", "g.txt"), "x");
    const d1 = entryHash(sub);
    assert.notEqual(d1, "غائب", "المجلّدُ يُقرأ ما تحته لا «غائب» (‏EISDIR)");
    writeFileSync(join(sub, "deep", "g.txt"), "xyz");
    utimesSync(join(sub, "deep", "g.txt"), 1, 1);
    assert.notEqual(entryHash(sub), d1, "ملفٌّ داخل المجلّد تغيّر ولم يُرَ");
    const d2 = entryHash(sub);
    writeFileSync(join(sub, "deep", "h.txt"), "");
    assert.notEqual(entryHash(sub), d2, "ملفٌّ جديدٌ داخل المجلّد لم يُرَ");
    assert.equal(entryHash(join(d, "missing")), "غائب");
  } finally { rmSync(d, { recursive: true, force: true }); }
});
