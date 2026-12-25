// جدولُ حالاتِ وسائط المجسّات الحيّة ومنفذها — بلا تطبيق: يعمل في الوظيفة السريعة.
//     node --test tests/runtime/ports.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:net";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { flagValue, parsePortArg, portBusy, suggestFreePort } from "./ports.mjs";

test("parsePortArg: الافتراضُ حين يغيب العَلَم، والقيمةُ حين تصحّ", () => {
  assert.deepEqual(parsePortArg([], 9335), { port: 9335 });
  assert.deepEqual(parsePortArg(["--keep", "--port", "9481"], 9335), { port: 9481 });
});

test("parsePortArg: عَلَمٌ بلا قيمة أو بقيمةٍ فاسدة خطأٌ لا رجوعٌ صامتٌ إلى الافتراض", () => {
  for (const argv of [["--port"], ["--port", "--keep"], ["--port", "abc"], ["--port", "0"],
                      ["--port", "65536"], ["--port", "93.5"]]) {
    const r = parsePortArg(argv, 9335);
    assert.ok(r.error, `توقّعتُ خطأً لـ ${argv.join(" ")}، وجاء ${JSON.stringify(r)}`);
    assert.match(r.error, /مثال: `--port \d+`/);
  }
  // مجسّا النسختين يأخذان N وN+1: ‏65535 يجعل N+1 خارجَ النطاق.
  assert.match(parsePortArg(["--port", "65535"], 9338, 65534).error, /بين 1 و65534/);
  assert.deepEqual(parsePortArg(["--port", "65534"], 9338, 65534), { port: 65534 });
});

test("flagValue: --exe بلا قيمة يُسمّي الشكلَ الصحيح", () => {
  assert.deepEqual(flagValue([], "--exe", "def", "x"), { value: "def" });
  assert.deepEqual(flagValue(["--exe", "D:/a/Mihrab.exe"], "--exe", "def", "x"), { value: "D:/a/Mihrab.exe" });
  assert.match(flagValue(["--exe", "--keep"], "--exe", "def", "D:/…/Mihrab.exe").error, /مثال: `--exe D:\/…\/Mihrab.exe`/);
});

const listenOn = (host) => new Promise(res => {
  const s = createServer(); s.listen(0, host, () => res(s));
});

test("portBusy: منفذٌ يُصغي عليه خادمٌ صامتٌ (ليس CDP) مشغول", async () => {
  const s = await listenOn("127.0.0.1");
  try { assert.ok(await portBusy(s.address().port)); } finally { s.close(); }
});

test("portBusy: منفذٌ يُصغي على العنوان الشامل مشغول", async () => {
  const s = await listenOn("0.0.0.0");
  try { assert.ok(await portBusy(s.address().port)); } finally { s.close(); }
});

test("portBusy: الحجزُ وحدَه يكشف المنفذَ المشغول حين لا يردّ المُصغي", async () => {
  // ‏probe يُحقَن «لا يقبل»: فالحكمُ للحجز على 127.0.0.1 ثمّ 0.0.0.0 — حلقةٌ لا يحرسها غيرُ هذا.
  for (const host of ["127.0.0.1", "0.0.0.0"]) {
    const s = await listenOn(host);
    try { assert.ok(await portBusy(s.address().port, { probe: async () => false }), host); } finally { s.close(); }
  }
});

test("portBusy: منفذٌ أُغلق حرّ", async () => {
  const s = await listenOn("127.0.0.1");
  const port = s.address().port;
  await new Promise(r => s.close(r));
  assert.equal(await portBusy(port), null);
});

test("suggestFreePort: أوّلُ منفذٍ حرٍّ والتالي له حرّ، خارجَ منافذ المجسّات", async () => {
  const taken = new Set([9400, 9403, 9405]);
  const busy = async p => taken.has(p) ? "LISTENING" : null;
  // ‏9400 مشغول، و9402 حرٌّ لكنّ 9403 مشغول، و9404 حرٌّ لكنّ 9405 مشغول ⇒ 9406.
  assert.equal(await suggestFreePort({ busy }), 9406);
  assert.equal(await suggestFreePort({ busy: async () => "EACCES", span: 6 }), null);
});

// ── حارسُ المجسّات: كلُّ مجسٍّ يفتح منفذَ تنقيحٍ يقرؤه بـ`portArgOrExit` ويسأل عنه بـ`assertPortFree` ──
// (كانت ستّةٌ على منافذَ ثابتةٍ بلا سؤال، واثنان متصادمان على 9337 — [SC-01]). يُقرأ المصدرُ
// **بلا تعليقات**: سؤالٌ معلَّقٌ بـ`//` لا يُرضي الحارس، و«PORT+1» في شرحٍ لا يُحسب منفذًا.
const RUNTIME = dirname(fileURLToPath(import.meta.url));
const stripComments = src => src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:\\"'`])\/\/.*$/gm, "$1");
const liveProbes = () => readdirSync(RUNTIME).filter(f => f.endsWith(".live.mjs"))
  .map(f => ({ f, code: stripComments(readFileSync(join(RUNTIME, f), "utf8")) }))
  .filter(p => p.code.includes("--remote-debugging-port"));
// الوسيطُ الثاني (الافتراض) لا آخرُ رقم: الثالثُ حدٌّ أعلى (‏65534) لمجسَّي النسختين.
const DEFAULT_RE = /portArgOrExit\([^,]+,[^;,]*?(\d{4,5})\s*[,)]/;
const offsets = code => [...new Set([...code.matchAll(/\bPORT\s*\+\s*(\d+)\b/g)].map(m => Number(m[1])))];
test("DEFAULT_RE: يقرأ الافتراضَ (الوسيطَ الثاني) لا الحدَّ الأعلى", () => {
  for (const [src, want] of [["portArgOrExit(argv, 9341)", "9341"],
                             ["portArgOrExit(process.argv.slice(2), 9338, 65534)", "9338"],
                             ["portArgOrExit(argv, 9341, has(\"--witness-only\") ? 65535 : 65534)", "9341"],
                             ["portArgOrExit(argv, Number(ENV_PORT) || 9336)", "9336"]])
    assert.equal(DEFAULT_RE.exec(src)?.[1], want, src);
});

// عددٌ مثبَّت: مجسٌّ جديدٌ أو محذوفٌ يُحدَّث هنا عمدًا، وجدولُ tests/README.md معه.
const PROBE_COUNT = 12;

test("المجسّاتُ الحيّة: كلُّ منفذِ تنقيحٍ يُقرأ بـportArgOrExit ويُسأل عنه قبل الإطلاق", () => {
  const probes = liveProbes();
  assert.equal(probes.length, PROBE_COUNT,
    `مجسّاتُ منفذِ التنقيح ${probes.length} لا ${PROBE_COUNT} — حدِّث PROBE_COUNT وجدولَ tests/README.md`);
  for (const { f, code } of probes) {
    assert.match(code, /portArgOrExit\(/, `${f}: المنفذُ ثابتٌ لا يُقرأ من --port`);
    assert.match(code, /await assertPortFree\(/, `${f}: لا يسأل عن حرّيّة المنفذ قبل الإطلاق`);
    // كلُّ ما يُمرَّر إلى --remote-debugging-port يُسأل عنه باسمه نفسِه.
    for (const [, v] of code.matchAll(/--remote-debugging-port=\$\{\s*([\w.]+)\s*\}/g))
      assert.match(code, new RegExp(String.raw`assertPortFree\(\s*${v.replaceAll(".", String.raw`\.`)}\b`),
        `${f}: المنفذُ ${v} يُطلَق عليه ولا يُسأل عنه`);
    // ونسخةُ N+k (ذراعٌ ثانية، شاهد) تُسأل كذلك.
    for (const k of offsets(code))
      assert.match(code, new RegExp(String.raw`assertPortFree\(\s*PORT\s*\+\s*${k}\b`),
        `${f}: PORT + ${k} يُستعمل ولا يُسأل عنه`);
    // وحدُّ --port يُبقي N+k في النطاق: بلاه ‏`--port 65535` يجعل listen(65536) يرمي خارجَ الوعد
    // فيخرج المجسُّ بـ1 — «تأكيدٌ فشل» لخطأٍ تشغيليّ.
    const ks = offsets(code);
    if (ks.length) {
      // الوسيطُ الثالث وجوبًا (آخرُ رقمٍ فيه: ‏`cond ? 65535 : 65534` ⇒ 65534)؛ بوسيطين يُقرأ غائبًا.
      // ويُكتب رقمًا حرفيًّا: ثابتٌ مسمًّى (‏`MAX_N1`) يُقرأ غائبًا كذلك — احمرارٌ لا تسريب.
      const max = /portArgOrExit\([^,;]+,[^,;]+,[^;]*?(\d+)\s*\)\s*;/.exec(code)?.[1];
      assert.ok(max && Number(max) <= 65535 - Math.max(...ks),
        `${f}: يستعمل PORT + ${Math.max(...ks)} وحدُّ --port ${max ?? "غائب"} — مرِّر ${65535 - Math.max(...ks)} ثالثًا لـportArgOrExit`);
    }
    // السؤالُ قبل أوّلِ إطلاق (حيث يُطلَق بـlaunch()؛ ومَن يُطلق بدالّةٍ أخرى يسأل داخلها قبل spawn).
    const firstLaunch = code.search(/^\s*(?:await\s+)?launch\(\);/m);
    if (firstLaunch >= 0)
      assert.ok(code.indexOf("await assertPortFree(") < firstLaunch, `${f}: يسأل عن المنفذ بعد الإطلاق`);
    // مساحةٌ زائلةٌ تُصنَع قبل السؤال تُحذف إن خرج بـ2: ‏process.exit يتخطّى finally، فإمّا
    // تنظيفٌ يُمرَّر إلى السؤال وإمّا معالجُ exit. (كان walkthrough_dir يترك mihrab-m16-*.)
    if (/^const \w+ = mkdtempSync\(/m.test(code) && !/process\.on\("exit"/.test(code)) {
      const bare = /await assertPortFree\(\s*PORT(?:\s*\+\s*\d+)?\s*\)/.exec(code);
      assert.ok(!bare, `${f}: ${bare?.[0]} بلا تنظيف — المساحةُ الزائلة تبقى حين يكون المنفذُ مشغولًا`);
    }
    // لا رقمَ منفذٍ حرفيٌّ خارجَ الافتراض: ‏`measure(f, 9339)` لا يحرّكه --port ولا يراه حارسُ التصادم.
    const rest = code.replace(DEFAULT_RE, "");
    const lit = /\b9[3-4]\d\d\b/.exec(rest);
    assert.ok(!lit, `${f}: رقمُ منفذٍ حرفيٌّ ${lit?.[0]} — اشتقّه من PORT، وإن لم يكن منفذًا فافصله: 9_400`);
  }
});

test("المجسّاتُ الحيّة: لا يتصادم منفذان افتراضيّان (ونُسخُ N+k تُحسب)", () => {
  // ‏scm_input وwalkthrough_dir على 9335 كلاهما، موثَّقًا في tests/README.md.
  const SHARED = new Set(["scm_input.live.mjs|walkthrough_dir.live.mjs"]);
  const owner = new Map();
  for (const { f, code } of liveProbes()) {
    const m = DEFAULT_RE.exec(code);
    assert.ok(m, `${f}: تعذّر قراءةُ المنفذ الافتراضيّ`);
    for (const p of [Number(m[1]), ...offsets(code).map(k => Number(m[1]) + k)]) {
      const prev = owner.get(p);
      if (prev && prev !== f) assert.ok(SHARED.has([prev, f].sort().join("|")), `${prev} و${f} على ${p}`);
      owner.set(p, f);
    }
  }
});
