// فتحُ جولة الترحيب فوق صفحة الترحيب [ON-07]. للمكتب والمتصفّح معًا: لا `fs` هنا.
//
// أمرُ المنبع يفتح الجولةَ بمعرّفها بلا صفحة الترحيب تحتها (‏`showWelcome: false`). فإن سبق محرابًا
// في أوّل إقلاعٍ اختفى زرُّ «رجوع»، ولا طريقَ من الجولة إلى بقيّة الصفحة. ولذلك تُفتح الصفحةُ أوّلًا
// (الأمرُ نفسُه بلا معرّف)، ثمّ الجولةُ فيها. وإن كانت مفتوحةً فالفتحُ الأوّل لا يغيّر شيئًا.
"use strict";

const OPEN_WALKTHROUGH_CMD = "workbench.action.openWalkthrough";
// الأمرُ يعود قبل أن تظهر الصفحة، فيُنتظر تبويبُها. وإن كانت مفتوحةً فلا تبويبَ يتغيّر، فتُقطع المهلة.
const HOME_TIMEOUT_MS = 1500;

/**
 * @param {*} vscode
 * @param {string} walkthroughId المعرّفُ الكامل (‏`publisher.name#id`).
 * @param {number} [timeout]
 */
async function openTour(vscode, walkthroughId, timeout = HOME_TIMEOUT_MS) {
  let sub, timer;
  const shown = new Promise((resolve) => {
    sub = vscode.window.tabGroups.onDidChangeTabs(resolve);
    timer = setTimeout(resolve, timeout);
  });
  try {
    await vscode.commands.executeCommand(OPEN_WALKTHROUGH_CMD);
    await shown;
  } finally {
    clearTimeout(timer);
    sub.dispose();
  }
  await vscode.commands.executeCommand(OPEN_WALKTHROUGH_CMD, walkthroughId, false);
}

module.exports = { openTour, OPEN_WALKTHROUGH_CMD };
