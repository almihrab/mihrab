// [ON-07] الجولةُ فوق صفحة الترحيب، فيبقى زرُّ «رجوع».
"use strict";
const { test } = require("node:test");
const assert = require("node:assert");
const { hasOwnStart, openTour, OPEN_WALKTHROUGH_CMD, WELCOME_PAGE } = require("./open-tour.js");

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
    assert.match(js, /^const \{ hasOwnStart, openTour \} = require\("\.\/open-tour\.js"\);$/m, `${f} لا يستورد openTour، فلا تُفتح الجولةُ وبصمت`);
    assert.match(js, /await openTour\(vscode, fullId\);/, `${f} لا يفتح الجولةَ بـopenTour`);
    assert.doesNotMatch(js, /workbench\.action\.openWalkthrough/, `${f} يفتح الجولةَ بلا صفحة الترحيب`);
  }
});

test("[T404] لا جولةَ حيث للنسخة شاشةُ بدايتها، وما كتبه المستخدمُ لا يمنعها", () => {
  const vs = (values) => ({ workspace: { getConfiguration: (section) => ({ inspect: (key) => (assert.strictEqual(`${section}.${key}`, "workbench.startupEditor"), values) }) } });
  assert.strictEqual(hasOwnStart(vs({ defaultValue: "none" })), true);
  assert.strictEqual(hasOwnStart(vs({ defaultValue: "welcomePage", globalValue: "none" })), false);
  assert.strictEqual(hasOwnStart(vs(undefined)), false);
  const fs = require("node:fs"), path = require("node:path");
  for (const f of ["extension.js", "extension.web.js"])
    assert.match(fs.readFileSync(path.join(__dirname, f), "utf8"), /if \(context\.globalState\.get\(WELCOME_SHOWN_KEY\) \|\| hasOwnStart\(vscode\)\) return;/, `${f} يفتح الجولةَ فوق شاشة البداية`);
});

test("[T346] ما يقول «محرابٌ في متصفّحك» لا يظهر وخلف الصفحة خادم", () => {
  // الواجهةُ نفسُها قد يكون خلفها خادمُ محراب (تطبيقُ أندرويد مثلًا): ففيها طرفيّةٌ وتشغيل، والمجلّدُ على الخادم. فقولُ الجولة
  // «بلا خادم»، وقولُ المستكشف «يحرّر ملفّاتِ جهازك»، لا يصحّان هناك.
  const { viewsWelcome, walkthroughs } = require("./package.json").contributes;
  const browser = [...viewsWelcome, ...walkthroughs].filter((c) => /متصفّحك/.test(`${c.title ?? ""}${c.contents ?? ""}`));
  // ترحيبُ المستكشف كتلتان [T422]: حيث يفتح المتصفّحُ المجلّدات وحيث لا يفتحها.
  assert.deepStrictEqual(browser.map((c) => [c.id ?? c.view, c.when]), [
    ["workbench.explorer.emptyView", "isWeb && !remoteName && hasWebFileSystemAccess"],
    ["workbench.explorer.emptyView", "isWeb && !remoteName && !hasWebFileSystemAccess"],
    ["mihrab.web", "isWeb && !remoteName"],
  ]);
});

test("[T422] الجولةُ في المتصفّح: خطوةُ المجلّد حيث يُفتح مجلّد، وخطوةُ الملفّ حيث لا يُفتح، وكلٌّ تكتمل بزرّها", () => {
  const { steps } = require("./package.json").contributes.walkthroughs.find((w) => w.id === "mihrab.web");
  const got = steps.filter((s) => /web(Single)?Files$/.test(s.id)).map((s) => [s.id, s.when, /\(command:([^)]+)\)/.exec(s.description)?.[1], s.completionEvents]);
  const step = (id, when, cmd) => [id, when, cmd, [`onCommand:${cmd}`]];
  assert.deepStrictEqual(got, [
    step("mihrab.step.webFiles", "hasWebFileSystemAccess", "workbench.action.files.openFolder"),
    step("mihrab.step.webSingleFiles", "!hasWebFileSystemAccess", "workbench.action.files.openFile"),
  ]);
});
