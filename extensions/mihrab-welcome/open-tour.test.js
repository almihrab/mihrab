// [ON-07] الجولةُ فوق صفحة الترحيب، فيبقى زرُّ «رجوع».
"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const { openTour, OPEN_WALKTHROUGH_CMD } = require("./open-tour.js");

/** ‏`vscode` مزيّف: الأمرُ يعود فورًا، والتبويبُ يظهر بعده (كما في المنبع) حين يُنادى `tab()`. */
function fakeVs({ fail } = {}) {
  const calls = [], st = { calls, disposed: 0, tab: null };
  st.vscode = {
    window: { tabGroups: { onDidChangeTabs: (f) => { st.tab = f; return { dispose: () => { st.disposed++; } }; } } },
    commands: { executeCommand: async (...a) => { calls.push(a); if (fail) throw new Error("لا أمر"); } },
  };
  return st;
}
const tick = () => new Promise((r) => setTimeout(r, 10));

test("صفحةُ الترحيب أوّلًا، ولا تُفتح الجولةُ قبل أن تظهر", async () => {
  const st = fakeVs();
  const done = openTour(st.vscode, "mihrab.x#tour", 60_000);
  await tick();
  assert.deepStrictEqual(st.calls, [[OPEN_WALKTHROUGH_CMD]], "الصفحةُ وحدَها قبل ظهور تبويبها");
  st.tab();
  await done;
  assert.deepStrictEqual(st.calls[1], [OPEN_WALKTHROUGH_CMD, "mihrab.x#tour", false]);
  assert.strictEqual(st.disposed, 1, "المستمعُ يُزال");
});

test("صفحةٌ مفتوحةٌ سلفًا لا يتغيّر تبويبُها: تُفتح الجولةُ بعد المهلة", async () => {
  const st = fakeVs();
  await openTour(st.vscode, "mihrab.x#tour", 5);
  assert.strictEqual(st.calls.length, 2);
});

test("فشلُ الأمر يُرمى (فلا تُسجَّل الجولةُ معروضة) ويُزال المستمع", async () => {
  const st = fakeVs({ fail: true });
  await assert.rejects(openTour(st.vscode, "mihrab.x#tour", 5), /لا أمر/);
  assert.strictEqual(st.disposed, 1);
});

test("نقطتا الدخول تفتحان الجولةَ من هنا، لا بالأمر مباشرةً", () => {
  const fs = require("node:fs"), path = require("node:path");
  for (const f of ["extension.js", "extension.web.js"]) {
    const js = fs.readFileSync(path.join(__dirname, f), "utf8");
    assert.match(js, /await openTour\(vscode, fullId\);/, `${f} لا يفتح الجولةَ بـopenTour`);
    assert.doesNotMatch(js, /workbench\.action\.openWalkthrough/, `${f} يفتح الجولةَ بلا صفحة الترحيب`);
  }
});
