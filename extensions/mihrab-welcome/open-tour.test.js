// [ON-07] الجولةُ فوق صفحة الترحيب، فيبقى زرُّ «رجوع».
"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const { openTour, OPEN_WALKTHROUGH_CMD, WELCOME_PAGE } = require("./open-tour.js");

/** ‏`vscode` مزيّف يسجّل متى بدأ كلُّ أمرٍ ومتى انتهى. */
function fakeVs({ failAt = 0 } = {}) {
  const log = [];
  const executeCommand = async (id, target, toSide) => {
    const n = log.push(["بدأ", id, target, toSide]);
    await new Promise((r) => setTimeout(r, 5));
    if (failAt && n >= failAt) throw new Error("لا أمر");
    log.push(["انتهى", target]);
  };
  return { log, vscode: { commands: { executeCommand } } };
}

test("صفحةُ الترحيب أوّلًا، ثمّ الجولةُ بعد أن ينتهي فتحُها", async () => {
  const { log, vscode } = fakeVs();
  await openTour(vscode, "mihrab.x#tour");
  assert.deepStrictEqual(log, [
    ["بدأ", OPEN_WALKTHROUGH_CMD, WELCOME_PAGE, false], ["انتهى", WELCOME_PAGE],
    ["بدأ", OPEN_WALKTHROUGH_CMD, "mihrab.x#tour", false], ["انتهى", "mihrab.x#tour"],
  ]);
  assert.deepStrictEqual(WELCOME_PAGE, { category: "" }, "صفحةُ الترحيب لا صفحةُ الوكلاء");
});

test("فشلُ أيٍّ من الأمرين يُرمى، فلا تُسجَّل الجولةُ معروضة", async () => {
  await assert.rejects(openTour(fakeVs({ failAt: 1 }).vscode, "x"), /لا أمر/);
  await assert.rejects(openTour(fakeVs({ failAt: 3 }).vscode, "x"), /لا أمر/);
});

test("نقطتا الدخول تفتحان الجولةَ من هنا، لا بالأمر مباشرةً", () => {
  const fs = require("node:fs"), path = require("node:path");
  for (const f of ["extension.js", "extension.web.js"]) {
    const js = fs.readFileSync(path.join(__dirname, f), "utf8");
    assert.match(js, /^const \{ openTour \} = require\("\.\/open-tour\.js"\);$/m, `${f} لا يستورد openTour، فلا تُفتح الجولةُ وبصمت`);
    assert.match(js, /await openTour\(vscode, fullId\);/, `${f} لا يفتح الجولةَ بـopenTour`);
    assert.doesNotMatch(js, /workbench\.action\.openWalkthrough/, `${f} يفتح الجولةَ بلا صفحة الترحيب`);
  }
});
