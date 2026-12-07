// جدولُ حالاتِ وسائط المجسّات الحيّة ومنفذها — بلا تطبيق: يعمل في الوظيفة السريعة.
//     node --test tests/runtime/ports.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:net";
import { flagValue, parsePortArg, portBusy } from "./ports.mjs";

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
