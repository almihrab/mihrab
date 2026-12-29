// فتحُ جولة الترحيب فوق صفحة الترحيب [ON-07]. للمكتب والمتصفّح معًا: لا `fs` هنا.
//
// أمرُ المنبع يفتح الجولةَ بمعرّفها بلا صفحة الترحيب تحتها (‏`showWelcome: false`). فإن فُتحت الجولةُ
// في أوّل إقلاعٍ قبل أن يفتح المنبعُ صفحةَ الترحيب اختفى زرُّ «رجوع»، ولا طريقَ إلى بقيّة الصفحة.
// ولذلك تُفتح الصفحةُ أوّلًا، ثمّ الجولةُ فيها: الفتحُ الثاني يجد الصفحةَ نفسَها فيُبقي زرَّها.
"use strict";

const OPEN_WALKTHROUGH_CMD = "workbench.action.openWalkthrough";
// صنفٌ فارغٌ لا غيابُ المعرّف: بلا معرّفٍ يفتح المنبعُ صفحةَ الوكلاء لمن اختارها في `workbench.startupEditor`.
const WELCOME_PAGE = { category: "" };

/**
 * @param {*} vscode
 * @param {string} walkthroughId المعرّفُ الكامل (‏`publisher.name#id`).
 */
async function openTour(vscode, walkthroughId) {
  await vscode.commands.executeCommand(OPEN_WALKTHROUGH_CMD, WELCOME_PAGE, false);
  await vscode.commands.executeCommand(OPEN_WALKTHROUGH_CMD, walkthroughId, false);
}

/**
 * أللنسخة شاشةُ بدايةٍ تغني عن الجولة؟ هي الهاتف [T404]: افتراضُه «لا صفحة» (‏PHONE_DEFAULTS في patches/core/mihrabPhone.ts).
 * والافتراضُ وحدَه لا ما كتبه المستخدم: من أطفأ صفحةَ الترحيب على الحاسوب تُعرض له الجولةُ مرّتَها.
 * @param {*} vscode
 */
function hasOwnStart(vscode) {
  return vscode.workspace.getConfiguration("workbench").inspect("startupEditor")?.defaultValue === "none";
}

module.exports = { openTour, hasOwnStart, OPEN_WALKTHROUGH_CMD, WELCOME_PAGE };
