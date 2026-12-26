// سجلُّ الرحلات بلا تطبيقٍ ولا شاشة [UXJ-01]: ما الذي يُعَدّ نجاحًا، وما الذي يُفشل التشغيلة.
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { runInNewContext } from "node:vm";
import { createJournal, unusedLimits, verdict } from "./journal.mjs";
import { collisionsIn, cuts, cutsIn, measuredIn, overlaps, spread, uncut, until } from "./app.mjs";
import { LIMITS } from "./limits.mjs";
import { arabicKeycodes, parseControls, retryCrash, run as command, XTERM_FONT, xtermArgs } from "./desktop.mjs";
import r01, { INSTALLING, pageCommands } from "./r01-install.mjs";
import r02, { ANSWER, answer, answered, wrongOffer } from "./r02-first-open.mjs";
import r06 from "./r06-first-file.mjs";
import m9 from "./m9-interaction.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
/** نصُّ الخبر كما يكتبه محرابٌ نفسُه: إعادةُ صياغته تحمرّ هنا لا بعد البناء. */
const { COPY } = createRequire(import.meta.url)(join(ROOT, "extensions/mihrab-welcome/release-notice.js"));

const T = { goal: "غاية", expect: "ما يُنتظر" }, ok = () => {}, boom = () => { throw new Error("عطب"); };

async function record(t, run, { limits, check, shoot = f => writeFileSync(f, "x") } = {}) {
  const out = mkdtempSync(join(tmpdir(), "mihrab-journal-"));
  t.after(() => rmSync(out, { recursive: true, force: true }));
  const j = createJournal({ out, target: "هدف", shoot, check, limits, log: ok });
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
  const both = await record(t, j => j.journey("r01", step => step("a", T, () => { throw new Error("السببُ الأوّل"); })), { shoot: boom });
  assert.match(both.j.steps[0].reason, /السببُ الأوّل · تعذّر التصوير/);
  const empty = await record(t, j => j.journey("r01", step => step("a", T, ok)), { shoot: f => writeFileSync(f, "") });
  assert.deepEqual(empty.results, ["r01/a:fail"]);
});

test("خطوةٌ لم تنتهِ ليست نجاحًا: نُسي انتظارُها فانتهت رحلتُها قبلها", async t => {
  let end;
  const { j, results } = await record(t, j => j.journey("r01", async step => { await step("a", T, ok); step("b", T, () => new Promise(r => { end = r; })); }));
  assert.deepEqual(results, ["r01/a:pass", "r01/b:fail"]);
  assert.deepEqual(j.broken(), ["r01"]);
  end();
});

test("فحصٌ بعد كلّ فعل: رسالةُ خطأٍ في التطبيق تُفشل الخطوةَ التي ظهرت فيها", async t => {
  const { j, results } = await record(t, j => j.journey("r01", step => step("a", T, ok)), { check: boom });
  assert.deepEqual(results, ["r01/a:fail"]);
  assert.equal(j.steps[0].reason, "عطب");
});

test("حكمُ التشغيلة: رحلةٌ مكسورة، أو حدٌّ قديم، أو لا خطوات ⇒ 1. وحدودُ رحلةٍ مكسورةٍ ليست قديمة", () => {
  const limits = { "هدف": { "r02/x": "سبب" } }, at = { limits, target: "هدف", journeys: ["r02"] };
  const x = { journey: "r02", id: "x", result: "na" }, other = { journey: "r02", id: "installed", result: "fail" };
  assert.deepEqual(verdict({ ...at, steps: [x], broken: [] }), { errors: [], code: 0 });
  assert.equal(verdict({ ...at, steps: [{ ...x, id: "y" }], broken: [] }).code, 1);
  assert.equal(verdict({ ...at, journeys: [], steps: [], broken: [] }).code, 1);
  const bad = verdict({ ...at, steps: [other], broken: ["r02"] });
  assert.equal(bad.code, 1); assert.equal(bad.errors.length, 1); assert.match(bad.errors[0], /لم تكتمل: r02/);
});

test("‏until: ينجح حين يظهر المنتظَر، ويرمي باسمه وبآخر خطأٍ حين لا يظهر", async () => {
  let n = 0;
  assert.equal(await until("الثالثة", () => ++n === 3 && "ظهر", 1000, 1), "ظهر");
  await assert.rejects(until("نافذةٌ غائبة", () => false, 20, 5), /نافذةٌ غائبة/);
  await assert.rejects(until("نافذةٌ غائبة", boom, 20, 5), /نافذةٌ غائبة \(عطب\)/);
});

test("أمرٌ خرج بغير الصفر خطأ، إلّا رمزًا مسموحًا", () => {
  const exit = code => ["-e", `console.log("قال"); process.exit(${code})`];
  assert.equal(command(process.execPath, exit(0)), "قال");
  assert.throws(() => command(process.execPath, exit(3)), /3: قال/);
  assert.equal(command(process.execPath, exit(1), { ok: [0, 1] }), "قال");
  assert.throws(() => command("لا-أمر-بهذا-الاسم", []), /لا-أمر-بهذا-الاسم/);
});

test("انهيارُ PowerShell يُعاد مرّةً في أوامر القراءة وحدَها، ويُقال", () => {
  const CRASH = "pwsh shot ⇒ 3221225477: Fatal error.\r\nInternal CLR error. (0x80131506)";
  const attempt = (verb, ...errors) => {
    let calls = 0; const said = [];
    const call = () => { const e = errors[calls++]; if (e) throw new Error(e); return "تمّ"; };
    try { return [retryCrash(verb, call, s => said.push(s)), calls, said.length]; } catch (e) { return [e.message, calls, said.length]; }
  };
  for (const verb of ["shot", "windows", "controls", "running"]) assert.deepEqual(attempt(verb, CRASH), ["تمّ", 2, 1], verb);
  for (const verb of ["click", "key", "type", "run", "prepare", "stop"]) assert.deepEqual(attempt(verb, CRASH), [CRASH, 1, 0], verb);
  assert.deepEqual(attempt("shot", CRASH, CRASH), [CRASH, 2, 1], "انهيارٌ ثانٍ خطأ");
  assert.deepEqual(attempt("shot", "لا نافذة"), ["لا نافذة", 1, 0], "خطأٌ آخر لا يُعاد");
});

/** السطرُ في الملفّ ويُنفَّذ: لا يسبقه على سطره `//` ولا `#`. فحصُ r02 عُطّل مرّةً بوقوعه بعد تعليق. */
const runs = (text, line) => text.split("\n").some(l => l.includes(line) && !/\/\/|^\s*#/.test(l.slice(0, l.indexOf(line))));

test("ملفّاتُ الرحلات والمشغّلُ سليمةُ الصياغة قبل أن تبلغ العدّاء", () => {
  for (const r of [r01, r02, r06, m9]) assert.equal(typeof r, "function");
  for (const [target, reasons] of Object.entries(LIMITS)) for (const [k, why] of Object.entries(reasons)) assert.ok(/^(r\d\d|m\d)\/[a-z-]+$/.test(k) && why, `${target} ${k}`);
  const r = spawnSync(process.execPath, ["--check", fileURLToPath(new URL("run.mjs", import.meta.url))], { encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
  // ما لا يُشغَّل هنا يُشهَد على وصله: الحكمُ رمزُ الخروج، والفحصُ بعد كلّ خطوة، وصورةٌ لا يمنعها تطبيقٌ ميّت.
  const src = readFileSync(join(HERE, "run.mjs"), "utf8");
  for (const line of ["process.exit(code);", "check: () => desktop.app?.noErrors()", "await desktop.app?.rest().catch(() => {}); desktop.shot(f);"]) assert.ok(runs(src, line), `run.mjs بلا «${line}»، أو هو تعليق`);
  // شروطُ m9 التي تجعل الأحمرَ أحمر، وبقاءُ المؤشّر في صورته: لو سقطت نجح المسحُ ولم يرَ شيئًا.
  for (const [file, line] of [["run.mjs", "JOURNEYS = { r01, r02, r06, m9 }"], ["app.mjs", "if (this.menuOpen || this.hovering) return;"], ["app.mjs", 'some(e => e.contains(a))) return ""'],
    ["m9-interaction.mjs", 'await until("النصّ الطويل في الحقل", async () => (await app.focused(field))?.includes("English words"), 5000)'], ["m9-interaction.mjs", "if (grew < 80) throw"],
    ["r02-first-open.mjs", "s.did(`الجواب: ${answer(notice, version)}`);"],
    ["r02-first-open.mjs", 's.did(`بلا قصّ: ${await app.whole([".step-title", ".step-container", ...more].map(c => `${at} ${c}`), ".getting-started-step")}`);'], ["r02-first-open.mjs", '"اختصاراتك تعمل بالعربية", ".monaco-button"]'], ["r02-first-open.mjs", '"انسخ شيفرتك", ".monaco-button", ".monaco-keybinding-key"]'],
    ["r02-first-open.mjs", 'if (id === STEPS.at(-1)[0]) s.did(await app.count(".gettingStartedContainer.height-constrained") ? "الرابطُ لم يُقَس: الصفحةُ قصيرة" : `الرابطُ بلا قصّ: ${await app.whole([".gettingStartedContainer .done-next-container .all-done"])}`);'],
    ["r02-first-open.mjs", 'const hidden = await app.count(".gettingStartedContainer.height-constrained, .gettingStartedContainer.width-constrained");'],
    ["r02-first-open.mjs", 's.did(hidden ? "الشعارُ لم يُقَس: الصفحةُ قصيرةٌ أو ضيّقة" : `الشعارُ بلا قصّ: ${await app.whole([".gettingStartedContainer .mihrab-welcome-mark"])'],
    ["app.mjs", "return uncut(await this.cdp.evaluate(cutsIn(sels, within)));"],
    ["desktop.mjs", 'return retryCrash(a[0], () => run("pwsh",'],
    // نافذةُ WSL من محراب تُفشل فتحَه [T458]، ومنعُ wsl.exe عن حسابات العدّاء لا يشمل حسابَ محراب.
    ["desktop.mjs", "if (wsl()) { await sleep(2000); if (wsl()) throw new Error("], ["os/windows.ps1", "/deny '*S-1-5-32-544:(X)' '*S-1-5-18:(X)' '*S-1-5-19:(X)' '*S-1-5-20:(X)' |"]])
    assert.ok(runs(readFileSync(join(HERE, file), "utf8"), line), `${file} بلا «${line}»، أو هو تعليق`);
});

test("خطوةٌ خارج رحلةٍ خطأ، و`step` تقول أنجحت أم لا", async t => {
  const { j } = await record(t, ok);
  await assert.rejects(j.step("a", T, ok), /خارج رحلة/);
  const said = [];
  await record(t, j => j.journey("r01", async step => { said.push(await step("a", T, ok), await step("b", T, boom)); }));
  assert.deepEqual(said, [true, false]);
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
  assert.deepEqual(arabicKeycodes("ملفي الاول"), [46, 42, 28, 40, 65, 43, 42, 43, 59, 42]);
  assert.throws(() => arabicKeycodes("أ"), /«أ»/);
});

test("كلُّ هدفٍ في ux-journeys.yml يعرفه المشغّلُ ورحلةُ التثبيت وجدولُ الحدود وREADME، ولا هدفَ فيها غيرُه", () => {
  const read = (...f) => readFileSync(join(ROOT, ...f), "utf8"), names = (text, re) => [...text.matchAll(re)].map(m => m[1]).sort();
  const want = names(read(".github", "workflows", "ux-journeys.yml"), /\{ target: ([\w-]+),/g);
  assert.ok(want.includes("linux-x64-rpm") && want.includes("win-arm64-setup"), String(want));
  assert.deepEqual(names(read("tests", "journeys", "run.mjs"), /^  "([\w-]+)": \{ os:/gm), want);
  assert.deepEqual(names(/const INSTALL = \{(.*)\};/.exec(read("tests", "journeys", "r01-install.mjs"))[1], /"([\w-]+)":/g), want);
  assert.deepEqual(Object.keys(LIMITS).sort(), want);
  const table = read("tests", "journeys", "README.md");
  for (const t of want) assert.match(table, new RegExp(`^\\|[^|]*\`${t}\``, "m"), `README بلا ${t}`);
});

test("خبرُ الإصدار بعد القبول: لا يُقبل إلّا لأحدثَ من المثبَّت وبرقمه", () => {
  const say = (v, cur) => COPY.available(v, cur).replace(/[\u064B-\u0652]/g, "");
  assert.equal(wrongOffer("لا توجد إشعارات جديدة", "1.143.18387"), null);
  assert.equal(wrongOffer(say("1.143.18400", "1.143.18387"), "1.143.18387"), null);
  assert.equal(wrongOffer(say("1.143.18400", "1.143.9"), "1.143.9"), null);
  assert.match(wrongOffer(say("1.143.18359", "0.1.0"), "1.143.18387"), /عندك 0\.1\.0/);
  assert.match(wrongOffer(say("1.143.18359", "1.143.18387"), "1.143.18387"), /ليس أقدم/);
  assert.match(wrongOffer(say("1.143.18387", "1.143.18387"), "1.143.18387"), /ليس أقدم/);
  assert.match(wrongOffer("صدر محراب الجديد، نزّله الآن", "1.143.18387"), /لم تُفهم صيغتُه/);
  assert.throws(() => answer(say("1.143.18359", "0.1.0"), "1.143.18359"), /عندك 0\.1\.0/, "وجوابُ الخطوة يرمي على خبرٍ كاذب");
  assert.equal(answer(`.x{} ${say("1.143.18400", "1.143.18387")} .y{}`, "1.143.18387"), "صدر محراب 1.143.18400 (عندك 1.143.18387)");
});

test("عناصرُ المثبّت: علامةُ الاختصار & تُحذف، والمعطّلُ يُعرَف، والسطرُ الناقص يُهمَل", () => {
  assert.deepEqual(parseControls("TNewButton\tال&تالي\t10\t20\t0\r\nناقص\nTNewButton\t&تثبيت\t1\t2\t1"), [
    { cls: "TNewButton", text: "التالي", x: "10", y: "20", on: false }, { cls: "TNewButton", text: "تثبيت", x: "1", y: "2", on: true }]);
});

test("لقطاتُ الحركة ملفّاتٌ بزمنها، وحركةٌ بلا لقطةٍ تُفشل خطوتَها، والقياسُ في ملفٍّ منفصلٍ لا يُفشل", async t => {
  const { j, out, read, results } = await record(t, j => j.journey("m9", async step => {
    await step("a", T, async s => { s.film("open", [{ ms: 5, data: Buffer.from("صورة") }]); await s.shot(); await s.measure({ overlaps: ["تراكب"] }); });
    await step("b", T, s => s.film("open", []));
  }));
  assert.deepEqual(results, ["m9/a:pass", "m9/b:fail"]);
  assert.deepEqual(j.steps[0].films, [{ name: "open", frames: [{ file: "shots/m9-01-a-open-f01.jpg", ms: 5 }] }]);
  assert.equal(readFileSync(join(out, "shots/m9-01-a-open-f01.jpg"), "utf8"), "صورة");
  assert.match(j.steps[1].reason, /لا لقطةَ لحركة «open»/);
  assert.deepEqual(read("measured.json").steps, [{ journey: "m9", n: 1, id: "a", shot: 1, overlaps: ["تراكب"] }]);
  assert.ok(!JSON.stringify(read("journey.json")).includes("تراكب"));
});

test("التراكب: أيقونةٌ فوق نصٍّ تُذكر بقدرها، والملامسةُ وما بداخل الشيء لا يُذكران", () => {
  const text = { name: "«البحث»", box: [100, 0, 200, 20], id: 1, of: [9] };
  assert.deepEqual(overlaps([text, { name: "codicon-filter", box: [180, 2, 196, 18], id: 2, of: [9] }]), ["«البحث» × codicon-filter (16×16)"]);
  assert.deepEqual(overlaps([text, { name: "codicon-filter", box: [199, 2, 215, 18], id: 2, of: [9] }]), []);
  assert.deepEqual(overlaps([text, { name: "codicon-filter", box: [180, 19, 196, 35], id: 2, of: [9] }]), []);
  assert.deepEqual(overlaps([text, { name: "زرّ", box: [90, 0, 210, 20], id: 2, of: [1, 9] }]), []);
  assert.deepEqual(overlaps([{ name: "زرّ", box: [90, 0, 210, 20], id: 2, of: [1, 9] }, text]), []);
});

test("قياسٌ تعذّر لا يُفشل الخطوة، ويُكتب سببُه لا قياسٌ فارغ", async t => {
  const { read, results } = await record(t, j => j.journey("m9", step => step("a", T, async s => { await s.measure({ on: "زرّ" }, boom); await s.measure({ on: "حقل" }, () => ({ items: 2 })); })));
  assert.deepEqual(results, ["m9/a:pass"]);
  assert.deepEqual(read("measured.json").steps.map(({ on, error, items }) => ({ on, error, items })), [{ on: "زرّ", error: "عطب", items: undefined }, { on: "حقل", error: undefined, items: 2 }]);
});

test("ما لم يوجد لم يُقَس: ‏null لا قائمةٌ فارغة. وما يُحقن في الصفحة لا يحتاج شيئًا من خارجه", () => {
  assert.deepEqual(measuredIn([]), { items: 0, overlaps: null });
  assert.deepEqual(measuredIn([[]]), { items: 0, overlaps: [] });
  const page = { document: { querySelectorAll: () => [] } };
  assert.equal(JSON.stringify(runInNewContext(collisionsIn(".غائب"), page)), '{"items":0,"overlaps":null}');
  const two = [{ name: "أ", box: [0, 0, 20, 20], id: 1, of: [] }, { name: "ب", box: [10, 0, 30, 20], id: 2, of: [] }];
  assert.equal(JSON.stringify(runInNewContext(`${overlaps} ${measuredIn} measuredIn([${JSON.stringify(two)}])`)), '{"items":2,"overlaps":["أ × ب (10×20)"]}');
});

test("المقصوص [T461 · T462]: يُذكر بجهته وقدره، وبطاقةٌ أطولُ من مكانها لا يُحكم على أسفلها، وما لم يوجد خطأ", () => {
  const room = [0, 0, 100, 100], cut = (box, clips = [room], card = { box, clips }) => cuts([{ name: "«Ctrl»", box, clips, card }]);
  assert.deepEqual(cut([10, 10, 40, 30]), []);
  assert.deepEqual(cut([-12, 10, 40, 30]), ["«Ctrl» مقصوصٌ يسارًا 12"]);
  assert.deepEqual(cut([10, 10, 105, 30]), ["«Ctrl» مقصوصٌ يمينًا 5"]);
  assert.deepEqual(cut([10, -24, 40, 30]), ["«Ctrl» مقصوصٌ من أعلاه 24"]);
  assert.deepEqual(cut([10, 90, 40, 110]), ["«Ctrl» مقصوصٌ من أسفله 10"]);
  assert.deepEqual(cut([-1, 10, 40, 30]), [], "نقطةٌ من التقريب");
  assert.deepEqual(cut([-12, 10, 40, 30], [[-50, 0, 100, 100], room]), ["«Ctrl» مقصوصٌ يسارًا 12"], "كلُّ أبٍ يقصّ لا أقربُها");
  // نافذةٌ قصيرة: البطاقةُ 150 والقائمةُ 100 وحولها حاويةٌ 160 ينزل المفتاحُ عنها أيضًا.
  const outer = [0, -50, 100, 110], tall = { box: [0, 0, 100, 150], clips: [room, outer] };
  assert.deepEqual(cut([10, 120, 40, 140], [room, outer], tall), [], "مفتاحٌ في آخر بطاقةٍ أطولَ من قائمتها");
  assert.deepEqual(cut([-12, -20, 40, 0], [room], tall), ["«Ctrl» مقصوصٌ يسارًا 12", "«Ctrl» مقصوصٌ من أعلاه 20"], "ولا تُعفى من غير الأسفل");
  assert.deepEqual(cut([10, 25, 40, 45], [[0, 0, 100, 30], room], { box: [0, 0, 100, 90], clips: [room] }), ["«Ctrl» مقصوصٌ من أسفله 15"], "ما يقصّه شيءٌ داخل بطاقةٍ يتّسع لها مكانُها");
  assert.equal(uncut({ items: 3, missing: [], cuts: [] }), 3);
  assert.throws(() => uncut({ items: 1, missing: [], cuts: ["أ", "ب"] }), /أ · ب/);
  assert.throws(() => uncut({ items: 2, missing: [".غائب"], cuts: [] }), /لا شيءَ يُقاس قصُّه: \.غائب/, "وُجد غيرُه وغاب هو");
  assert.throws(() => uncut({ items: 0, missing: [], cuts: [] }), /لا شيءَ/);
  // ما يُحقن في الصفحة، على شجرةٍ وهميّة: أبٌ لا يقصّ ثمّ جدٌّ يقصّ، والبطاقةُ هي الأب.
  const el = (box, overflow, parentElement) => ({ textContent: "Ctrl", classList: [], parentElement, overflow, getAttribute: () => null, closest: s => s === ".card" ? parentElement : null,
    getBoundingClientRect: () => ({ left: box[0], top: box[1], right: box[2], bottom: box[3], width: box[2] - box[0], height: box[3] - box[1] }) });
  const seen = (box, card, ...a) => {
    const key = el(box, "visible", el(card, "visible", el(room, "hidden", null)));
    return JSON.stringify(runInNewContext(cutsIn(...a), { document: { querySelectorAll: s => s === ".x" ? [key] : [] }, getComputedStyle: e => ({ overflow: e.overflow, visibility: "visible" }) }));
  };
  assert.equal(seen([-12, 10, 40, 30], [-20, 0, 100, 100], [".x", ".y"]), '{"items":1,"missing":[".y"],"cuts":["«Ctrl» مقصوصٌ يسارًا 12"]}');
  assert.equal(seen([10, 120, 40, 140], [0, 0, 100, 150], [".x"], ".card"), '{"items":1,"missing":[],"cuts":[]}');
  assert.equal(seen([10, 120, 40, 140], [0, 0, 100, 150], [".x"]), '{"items":1,"missing":[],"cuts":["«Ctrl» مقصوصٌ من أسفله 40"]}');
});

test("لقطاتٌ متباعدة: فيها الأولى والأخيرة، وما قلّ يبقى كلُّه", () => {
  assert.deepEqual(spread([...Array(21).keys()], 5), [0, 5, 10, 15, 20]);
  assert.deepEqual(spread([1, 2], 5), [1, 2]);
});

test("جوابُ «نعم، افحص» يُعرف من نصوص محرابٍ نفسِها، والسكوتُ ليس جوابًا", () => {
  const plain = s => s.replace(/[\u064B-\u0652]/g, "");
  for (const s of [COPY.upToDate("1.2.3"), COPY.failed, COPY.available("1.2.4", "1.2.3")]) assert.ok(answered(plain(s)), s);
  for (const s of ["", COPY.ask]) assert.ok(!answered(plain(s)), s);
  assert.equal(`الإشعارات${plain(COPY.upToDate("1.2.3"))}.monaco-list { background: red; }`.match(ANSWER)[0], "محرابك محدث (1.2.3)", "والسجلُّ يأخذ الجملةَ وحدها");
});

test("رحلةُ التثبيت تنتظر عنوانَ صفحة التثبيت كما يكتبه المرقِّعُ العربيّ", () => {
  const src = readFileSync(join(ROOT, "build", "patch_installer_arabic.py"), "utf8");
  const m = /\("WizardInstalling", "([^"]+)"\)/.exec(src);
  assert.ok(m, "لا WizardInstalling في المرقِّع");
  assert.equal(INSTALLING, m[1], "عنوانٌ آخر: الرحلةُ تنتظر شاشةً لا تظهر");
});

test("طرفيّاتُ الرحلات بخطٍّ فيه العربيّة، قبل ‎-e‎، ويبقى عنوانُها أوّلَها [T237]", () => {
  const term = ["-T", "mihrab-ux-term", "-geometry", "130x20+0+0", "-e", "bash", "-c", "echo -e x"];
  const got = xtermArgs("xterm", term);
  assert.deepEqual(got, ["-T", "mihrab-ux-term", "-geometry", "130x20+0+0", ...XTERM_FONT, "-e", "bash", "-c", "echo -e x"]);
  // ‏`pgrep -f "^xterm -T mihrab-ux-term "` في r01 يجد الطرفيّةَ بسطر أمرها.
  assert.match(["xterm", ...got].join(" "), /^xterm -T mihrab-ux-term /);
  assert.deepEqual(xtermArgs("xterm", ["-geometry", "130x40"]), ["-geometry", "130x40", ...XTERM_FONT]);
  assert.deepEqual(xtermArgs("bash", term), term, "غيرُ xterm كما هو");
  // ‏طرفيّاتُ الرحلات الحقيقيّة على الشكل نفسه: ‎-e‎ في كلّ واحدة، والعنوانُ قبله.
  const calls = [...readdirSync(HERE).filter(f => f.endsWith(".mjs")).flatMap(f => readFileSync(join(HERE, f), "utf8").match(/desktop\.start\("xterm", \[[^\]]*/g) ?? [])];
  assert.ok(calls.length >= 4, `طرفيّاتُ الرحلات ${calls.length}`);
  for (const c of calls) {
    const e = c.indexOf('"-e"');
    assert.ok(e > 0 && !c.slice(e).includes('"-T"'), `طرفيّةٌ بلا ‎-e‎ أو عنوانُها بعده: ${c}`);
  }
  assert.ok(readFileSync(join(HERE, "desktop.mjs"), "utf8").includes("spawn(cmd, xtermArgs(cmd, args),"), "desktop.start لا يمرّ بـxtermArgs");
  // الخطُّ نفسُه يُثبَّت في سير الرحلات ويُفحص حضورُه في جلسة لينكس.
  const family = XTERM_FONT[XTERM_FONT.indexOf("-fa") + 1];
  assert.equal(family, "DejaVu Sans Mono");
  assert.match(readFileSync(join(ROOT, ".github", "workflows", "ux-journeys.yml"), "utf8"), /apt-get install[^\n]* fonts-dejavu-core\b/);
  assert.ok(readFileSync(join(HERE, "os", "linux-session.sh"), "utf8").includes(`grep -x '${family}' > /dev/null`), "linux-session.sh لا يفحص الخطّ");
});

test("أمرُ /opt الذي تشغّله الرحلة هو ما يُنسخ من صفحة التنزيل: بلا وسوم، واسمُ الأرشيف فيه مرّة [T431]", () => {
  // الرحلاتُ لا تعمل تلقائيًّا في طلبات الدمج: لفُّ الأسطر بـspan في #318 عطّلها على main، ولم يظهر إلّا في تشغيلةٍ بعده.
  const { install, start, published, link } = pageCommands();
  // وسمٌ في الفرق: انزعه في pageCommands ‏(r01-install.mjs). وأمرٌ تغيّر عمدًا: حدّث النصَّ هنا وفي tests/static/test_linux_tar.py.
  assert.equal(install, [
    'cd "$(xdg-user-dir DOWNLOAD)" &&',
    "sudo rm -rf /opt/mihrab.new &&",
    "sudo mkdir -m 755 /opt/mihrab.new &&",
    "sudo tar --no-same-owner -C /opt/mihrab.new \\",
    "  --transform='s|^mihrab-linux-[^/]*|.|' \\",
    `  -xzf ${published} &&`,
    "sudo rm -rf /opt/mihrab && sudo mv /opt/mihrab.new /opt/mihrab",
  ].join("\n"));
  assert.match(published, /^[\w.+-]+\.tar\.gz$/);
  assert.doesNotMatch(start, /[<>&]/);
  assert.match(link, /^https:\/\/[^<>\s]+#first-run-linux$/);
});
