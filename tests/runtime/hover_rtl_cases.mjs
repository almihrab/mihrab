// حالاتُ مجسِّ التلميح في الأسطر اليمينيّة [RTL-18]: الملفّات والإعدادات والقياس، بلا إطلاق.
// يستعملها hover_rtl.live.mjs. والتلميحُ من خدمة CSS المدمجة، فلا يحتاج القياسُ إضافة.
import { sleep } from "./harness.mjs";

// كلمةُ `color` آخرُ نصٍّ في سطرها عمدًا: الموضعُ في الفراغ بعدها هو آخرُ السطر، فلو طُلب له تلميحٌ لظهر.
const RULE = "a {\n    color\n    : red;\n}\n";
/**
 * ذراعٌ لكلّ ملفّ: ‏`file` اسمُه في المستكشف والتبويب، و`name` وصفُه في المخرجات، و`dir` الاتّجاهُ الذي تعطيه SETTINGS للغته.
 * و`wide`: محتواه أعرضُ من المحرّر، ولا يُقاس قبل أن يعرُض فعلًا.
 */
export const ARMS = [
  { file: "rtl.css", dir: "rtl", name: "سطرٌ يمينيّ", text: RULE },
  { file: "rtl-long.css", dir: "rtl", wide: true, name: "سطرٌ يمينيٌّ قصيرٌ ومعه سطرٌ أعرضُ من المحرّر", text: `${RULE}/* ${"كلمة ".repeat(300)}*/\n` },
  { file: "ltr.less", dir: "ltr", name: "سطرٌ يساريّ (ضابط)", text: RULE },
];
export const SETTINGS = {
  "workbench.startupEditor": "none",
  "workbench.welcomePage.walkthroughs.openOnInstall": false,
  "security.workspace.trust.enabled": false,
  "window.restoreWindows": "none",
  "update.mode": "none",
  "editor.wordWrap": "off",
  // بلا خريطةٍ مصغّرة: في اليساريّ تقع فوق موضع الفراغ البعيد، فيُقاس شريطٌ لا سطر.
  "editor.minimap.enabled": false,
  // خطُّ نظامٍ لا الخطُّ المشحون: إن وصل المشحونُ بعد أوّل رسمٍ بقي عرضُ السطر المحفوظُ بالخطّ البديل، فغاب التلميحُ عن آخر حرف (قِيس في
  // محرّر المتصفّح، في الاتّجاهين). ذاك عيبٌ آخر لا يقيسه هذا المجسّ، ويُحمِّره لو تُرك.
  "editor.fontFamily": "Consolas, monospace",
  "editor.hover.delay": 100,
  "[css]": { "editor.textDirection": "rtl" },
  "[less]": { "editor.textDirection": "ltr" },
};

// تلميحُ محتوى المحرّر وحدَه، وفيه شرحُ `color`: تلميحُ زرٍّ في الواجهة لا يُحسب.
const VISIBLE_HOVER = `[...document.querySelectorAll('.monaco-resizable-hover .monaco-hover:not(.hidden)')].some(h => h.offsetWidth > 20 && /color/i.test(h.innerText))`;

/** صندوقُ الكلمة على الشاشة، واتّجاهُ سطرها المرسوم، وحدّا منطقة النصّ. ‏null إن لم يُرسَم السطر. */
const GEOMETRY = `(() => {
  const editor = document.querySelector('.editor-instance .monaco-editor');
  for (const line of editor?.querySelectorAll('.view-line') ?? []) {
    if (line.textContent.trim() !== 'color') continue;
    const walker = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode());) {
      const at = node.data.indexOf('color');
      if (at < 0) continue;
      const range = document.createRange();
      range.setStart(node, at); range.setEnd(node, at + 5);
      const word = range.getBoundingClientRect();
      const text = line.firstElementChild.getBoundingClientRect();
      const box = editor.querySelector('.editor-scrollable').getBoundingClientRect();
      return { dir: getComputedStyle(line.firstElementChild).direction, y: word.top + word.height / 2,
        left: word.left, right: word.right, textWidth: text.width,
        wide: editor.querySelector('.view-lines').getBoundingClientRect().width > box.width + 50, boxLeft: box.left, boxRight: box.right };
    }
  }
  return null;
})()`;

// مربّعُ اللون بجوار `red` يأتي من خدمة CSS نفسِها: ظهورُه يعني أنّها تُجيب. وقبله يغيب التلميحُ لأنّها لم تُقلع بعد.
const SERVICE_READY = `!!document.querySelector('.editor-instance .view-line .colorpicker-color-decoration')`;

/** يبعد الفأرةَ حتّى يختفي التلميح ويستقرّ المحرّر، ثمّ يحرّكها إلى الموضع ويسأل: هل ظهر؟ محاولتان لكلّ موضعٍ سواء. */
async function hoverAt(cdp, x, y, away) {
  const move = (mx, my) => cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: mx, y: my });
  for (let attempt = 0; attempt < 2; attempt++) {
    await move(away.x, away.y);
    for (let i = 0; i < 20 && await cdp.evaluate(VISIBLE_HOVER); i++) await sleep(150);
    if (await cdp.evaluate(VISIBLE_HOVER)) throw new Error("تلميحٌ سابقٌ لم يختفِ بعد إبعاد الفأرة");
    await sleep(600); // حركةٌ تلي الاختفاءَ فورًا قد تضيع
    await move(x - 2, y); await sleep(60); await move(x, y);
    // الظهورُ يُنتظر حتّى يقع؛ والغيابُ يُقاس بالمهلة كلِّها.
    for (let i = 0; i < 12; i++) { await sleep(150); if (await cdp.evaluate(VISIBLE_HOVER)) return true; }
  }
  return false;
}

/** يفتح ملفَّ الذراع من المستكشف. ‏false إن لم يظهر صفُّه. */
export async function openArm(cdp, arm) {
  const row = `(() => {
    for (const r of document.querySelectorAll('.explorer-folders-view .monaco-list-row')) {
      if (r.querySelector('.label-name')?.textContent !== ${JSON.stringify(arm.file)}) continue;
      const b = r.getBoundingClientRect();
      return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
    }
    return null;
  })()`;
  const active = `document.querySelector('.tabs-container .tab.active .label-name')?.textContent`;
  // عند الإقلاع يتحرّك الصفُّ بعد ظهوره، وقد تضيع النقرة. فلا يُنقر إلّا موضعٌ ثبت قراءتين، ويُعاد النقرُ حتّى يُفتح التبويب.
  let last = null;
  for (let i = 0; i < 60; i++) {
    const at = await cdp.evaluate(row);
    if (at && at.x === last?.x && at.y === last?.y) {
      for (const type of ["mousePressed", "mouseReleased"])
        await cdp.cmd("Input.dispatchMouseEvent", { type, x: at.x, y: at.y, button: "left", clickCount: 1 });
      for (let k = 0; k < 8; k++) { if (await cdp.evaluate(active) === arm.file) return true; await sleep(250); }
    }
    last = at;
    await sleep(500);
  }
  return false;
}

/**
 * يقيس ذراعًا ملفُّها مفتوح، ويسأل عن التلميح في أربعة مواضع: وسطِ الكلمة، وداخلِ نهاية السطر بـ3 نقاط، وبعدها بـ10، وفي الفراغ
 * البعيد. الأوّلان ينتظران تلميحًا والآخران لا. ويرمي بسببٍ مسمًّى إن تعذّر القياس. وإن لم يأخذ السطرُ اتّجاهَه أعاد `dir` وحده.
 */
export async function measure(cdp, { dir, wide = false }) {
  for (let i = 0; i < 120 && !(await cdp.evaluate(SERVICE_READY)); i++) await sleep(250);
  if (!await cdp.evaluate(SERVICE_READY)) throw new Error("خدمةُ CSS لم تُجب (لا مربّعَ لونٍ في الملفّ)");
  // السطرُ يُرسم قبل أن تصل الإعدادات: يساريًّا. والتبويبُ يتبدّل قبل المحتوى. فننتظر الاتّجاهَ والعرضَ المطلوبين، ثمّ ثباتَ الموضع.
  let g = null, still = 0;
  for (let i = 0; i < 80 && still < 4; i++) {
    const next = await cdp.evaluate(GEOMETRY);
    still = next?.dir === dir && next.wide === wide && next.left === g?.left && next.y === g?.y ? still + 1 : 0;
    g = next;
    await sleep(250);
  }
  if (!g) throw new Error("سطرُ `color` لم يُرسَم");
  if (g.dir !== dir) return { dir: g.dir };
  if (still < 4) throw new Error(g.wide === wide ? "موضعُ السطر لا يثبت" : `المحتوى ${g.wide ? "أعرضُ من المحرّر" : "ليس أعرضَ من المحرّر"}، والذراعُ تريد غيرَه`);
  const rtl = dir === "rtl";
  // قربَ الطرف المقابل لبداية السطر، على أقلَّ من عرض النصّ من حافّته: هناك كان المنبعُ يحسب المسافةَ سالبة.
  const blankX = rtl ? g.boxLeft + g.textWidth / 2 : g.boxRight - 40 - g.textWidth / 2;
  if (rtl ? blankX > g.left - 40 : blankX < g.right + 40) throw new Error("المحرّرُ أضيقُ من موضعٍ فارغ");
  const away = { x: (g.boxLeft + g.boxRight) / 2, y: g.y + 300 };
  return {
    dir,
    word: await hoverAt(cdp, (g.left + g.right) / 2, g.y, away),
    // هذان يحرسان الحدَّ نفسَه: خطأٌ بعرض شريط التمرير (14 نقطة) يُسقط الأوّلَ في جهةٍ والثانيَ في الأخرى.
    edge: await hoverAt(cdp, rtl ? g.left + 3 : g.right - 3, g.y, away),
    past: await hoverAt(cdp, rtl ? g.left - 10 : g.right + 10, g.y, away),
    blank: await hoverAt(cdp, blankX, g.y, away),
  };
}
