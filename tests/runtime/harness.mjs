// حزام CDP لاختبارات محراب الوقتيّة (L3) — مساعدات اتّصال وإدخال وقياس.
// يتّصل بنسخة Mihrab **مُطلَقة مسبقًا** بـ--remote-debugging-port (لا يُطلقها: صدفة الأتمتة
// معزولة عن سطح المكتب). دروس مُدمَجة من جلسات التحقّق: bringToFront أوّلًا، insertText لا
// مفاتيح للنصّ، Escape قبل كلّ محفّز، انتظار استقرار الودجة، إحداثيّات CSS-px.
// Node ≥ 22 (WebSocket مدمج).
//
// ⚠️ **قاعدةٌ ملزِمة في هذا الملفّ: لا شاهدة خلفيّة (`) داخل تعليقٍ داخل قالبٍ نصّيّ.**
// مِجَسّاتنا كلُّها نصوصُ JS داخل قوالب نصّيّة، والشاهدةُ في تعليقٍ عربيٍّ داخلها **تُنهي
// القالب** فيسقط الملفّ كلّه بـSyntaxError — وهو خطأٌ يشير إلى سطرٍ بعيد عن موضعه فيُضلّل.
// أوقعنا هذا الفخّ خمس مرّات في جلسةٍ واحدة (وفي لوحةٍ أُزيلت لاحقًا مرّةً قبلها). البديل: علامة
// الاتّجاه اليسرى U+200E حول الرمز — ‎مثل هذا‎ — تُعطي التمييز البصريّ نفسه بلا خطر.
// وحارسٌ في L0 يمنع الانحدار: «لا شاهدة خلفيّة في تعليقٍ داخل قالب نصّيّ».
//
// ⚠️ **وقاعدةٌ ثانية ألزم: كلُّ هروبٍ نمطيّ داخل قالبٍ نصّيّ يُضاعَف — ‎\\p‎ لا ‎\p‎.**
// الشيفرة هنا تمرّ **بمرحلتَي تأويل** (قالبُنا، ثمّ الصفحة)، فالشرطةُ الواحدة يبتلعها
// القالب. والفرق عن الفخّ الأوّل أنّ هذا **لا يصرخ**: لا خطأ نحويّ ولا تحذير، بل تعبيرٌ
// صحيحٌ يطابق شيئًا آخر. أوقعنا مرّتين: ‎\s‎ ⇒ ‎s‎ فشُطِرت أسماءُ الأصناف على حرف «s»
// (‏25 بلاغًا كاذبًا)، و‎\p{L}‎ ⇒ ‎p{L}‎ فمات **فرعُ كشفٍ كامل** والفحص أخضر.
// حارسُ L0: «لا هروب نمطيّ بشرطةٍ واحدة داخل قالب نصّيّ».

import { flagValue, parsePortArg, portBusy, suggestFreePort, BUSY_REASON } from "./ports.mjs";

export async function listTargets(port = 9222) {
  const res = await fetch(`http://127.0.0.1:${port}/json/list`);
  return res.json();
}

// يختار صفحة الـworkbench (يفضّل نافذةَ العيّنة).
export async function pickPage(port = 9222) {
  const targets = await listTargets(port);
  // وضع التطوير يقدّم `workbench-dev.html` بينما الحزمة المشحونة تقدّم `workbench.html`؛
  // نطابق الاثنين كي يعمل نفس الحزام على المسارين (اكتُشف حيًّا: التطوير كان لا يُطابَق أصلًا).
  const pages = targets.filter(t => t.type === "page" && /workbench(-dev)?\.html/.test(t.url));
  if (!pages.length) throw new Error("لا صفحة workbench — هل Mihrab مُطلَق بالمنفذ وبملفّ مفتوح؟");
  // العيّنةُ `rtl_fixture.txt` نصٌّ عاديّ: له في القشرة كتلةُ `rtl` وإطفاءُ `nonBasicASCII`،
  // فتُقاس عليها هندسةُ الاتّجاه والإبراز كما تُقاس على أيّ نصٍّ عربيّ.
  //
  // الترتيب: العيّنةُ أوّلًا، ثمّ **أيّ نافذة فيها ملفّ/مجلّد مفتوح** (عنوانها يحوي « - »
  // فاصلًا بين الملفّ والمساحة والمنتج)، ثمّ الأولى. البند الأوسط أضفناه بعد قياس: مع
  // نافذة ترحيب فارغة عنوانها «محراب Dev» وحده، كان `pages[0]` يقع عليها فيتخطّى الحزام
  // أحد عشر مِجَسًّا — والنافذة العاملة بجانبها.
  return pages.find(p => /rtl_fixture\.txt/i.test(p.title))
      || pages.find(p => / - /.test(p.title))
      || pages[0];
}

/**
 * كلّ صفحات الـworkbench المفتوحة (نافذة لكلّ صفحة) لا الأولى وحدها.
 *
 * **لماذا:** أسطحٌ كثيرة لا تُصيَّر إلّا حين تكون المحرّرَ النشط — صفحة الترحيب مثلًا
 * تُستبدَل بالملفّ فور فتحه، فتُبلَّغ مِجَسّاتها «غير مفتوحة» بينما هي مفتوحة في نافذة أخرى.
 * فبدل قبول تخطٍّ دائم، نفتح نافذةً ثانية (‏`--welcome` في launch.mjs) ونسأل الصفحتين.
 */
export async function attachAllPages(port = 9222) {
  const targets = await listTargets(port);
  const pages = targets.filter(t => t.type === "page" && /workbench(-dev)?\.html/.test(t.url));
  const out = [];
  for (const p of pages) {
    try {
      const cdp = new CDP(p.webSocketDebuggerUrl);
      await new Promise((res, rej) => { cdp.ws.onopen = res; cdp.ws.onerror = () => rej(new Error("WS فشل")); });
      cdp.ws.onmessage = e => {
        const m = JSON.parse(e.data);
        if (m.id && cdp._pend[m.id]) { cdp._pend[m.id](m); delete cdp._pend[m.id]; }
      };
      await cdp.cmd("Runtime.enable");
      out.push({ title: p.title, cdp });
    } catch { /* نافذة تُغلَق أثناء الفحص — نتجاوزها */ }
  }
  return out;
}

/**
 * يشغّل مِجَسّ سطحٍ على الصفحة الحاليّة، فإن لم يجد السطح جرّب بقيّة النوافذ.
 * يُعيد `{ result, windowTitle }`، و`result.present === false` فقط إن غاب عن **كلّها**.
 */
export async function onAnyWindow(cdp, probe, port = 9222) {
  const first = await probe(cdp);
  if (first && first.present) return { result: first, windowTitle: null };
  const others = await attachAllPages(port);
  try {
    for (const w of others) {
      // ‏`Page.bringToFront` لازم: النافذة الخلفيّة قد تُصيَّر بلا تخطيط فتبدو أسطحها غائبة.
      try { await w.cdp.cmd("Page.enable"); await w.cdp.cmd("Page.bringToFront"); } catch { /* */ }
      await sleep(400);
      const r = await probe(w.cdp);
      if (r && r.present) return { result: r, windowTitle: w.title };
    }
  } finally {
    for (const w of others) w.cdp.close();
    // أعِد نافذة الفحص الأصليّة إلى المقدّمة كي لا تتأثّر المِجَسّات التالية.
    await bringToFront(cdp);
  }
  return { result: first, windowTitle: null };
}

export class CDP {
  constructor(wsUrl) { this.ws = new WebSocket(wsUrl); this._id = 0; this._pend = {}; }
  static async attach(port = 9222) {
    const page = await pickPage(port);
    const cdp = new CDP(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => { cdp.ws.onopen = res; cdp.ws.onerror = () => rej(new Error("WS فشل")); });
    cdp.ws.onmessage = e => {
      const m = JSON.parse(e.data);
      if (m.id && cdp._pend[m.id]) { cdp._pend[m.id](m); delete cdp._pend[m.id]; }
    };
    await cdp.cmd("Runtime.enable");
    await cdp.cmd("Page.enable");
    return cdp;
  }
  cmd(method, params = {}, timeout = 6000) {
    return new Promise((res, rej) => {
      const id = ++this._id;
      this._pend[id] = m => (m.error ? rej(new Error(m.error.message || JSON.stringify(m.error))) : res(m.result));
      this.ws.send(JSON.stringify({ id, method, params }));
      setTimeout(() => { if (this._pend[id]) { delete this._pend[id]; rej(new Error("مهلة " + method)); } }, timeout);
    });
  }
  // awaitPromise: مِجَسّاتٌ كثيرة في VS Code غير متزامنة (resolveConfiguration مثلًا)؛ بدونه
  // يعود كائن Promise لا قيمته. غير ضارّ للتعابير المتزامنة (يتجاهله CDP حينها).
  async evaluate(expression, timeout = 6000) {
    const r = await this.cmd("Runtime.evaluate",
      { expression, returnByValue: true, awaitPromise: true }, timeout);
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text || "استثناء أثناء التقييم");
    return r.result?.value;
  }
  close() { try { this.ws.close(); } catch { /* */ } }
}

export const sleep = ms => new Promise(r => setTimeout(r, ms));

export async function bringToFront(cdp) { try { await cdp.cmd("Page.bringToFront"); } catch { /* */ } await sleep(200); }

export async function key(cdp, vk, code, mods = 0) {
  await cdp.cmd("Input.dispatchKeyEvent", { type: "rawKeyDown", windowsVirtualKeyCode: vk, code, modifiers: mods });
  await cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", windowsVirtualKeyCode: vk, code, modifiers: mods });
}
export const KEY = { ESC: [27, "Escape"], END: [35, "End"], SPACE: [32, "Space"], F: [70, "KeyF"] };
export const MOD = { ALT: 1, CTRL: 2, SHIFT: 8 };

export async function escape(cdp) { await key(cdp, ...KEY.ESC); await sleep(120); }
/**
 * إدخالُ نصٍّ **بإقرارِ وصوله** لا بإطلاقه ونسيانه.
 *
 * كان هذا سطرًا واحدًا: `Input.insertText` ثمّ مهلةٌ ثابتة. وكان مصدرَ الشذوذة التي
 * لم نفسّرها تشغيلتين: ملفٌّ نظيف يردّ **‎4 فشل · 4 تخطٍّ** بلا سبب. وأمسكناها أخيرًا
 * بأثرٍ تركته: صندوقُ استعلام الامتدادات احتوى «‏ك@builtinتابت» — **نصَّين متشابكين**.
 * أي أنّ الاستعلام حُقن في حقلٍ ما يزال يحمل بقيّةَ استعلامٍ سابق ومؤشّرُه في وسطها.
 * فالحقلُ لم يكن فارغًا، و«‎@builtin» دخل عند موضع المؤشّر لا في أوّله.
 *
 * والعلاجُ ليس مهلةً أطول — المهلةُ الثابتة تُخفي السباق ولا تُزيله، وتشغيلةٌ من أربعٍ
 * ستبقى حمراء بلا سبب، وطقمٌ كهذا يُعلِّم قارئَه تجاهُلَ الأحمر. العلاجُ **إقرارٌ**:
 * نُفرغ الحقلَ أوّلًا (تحديدُ الكلّ ثمّ الحقن يستبدل)، ثمّ نقرأ ما فيه حتّى يطابق
 * المطلوب أو تنفد المحاولات.
 *
 * ‏**والإقرارُ أفضلُ جهد لا شرط.** بعضُ أهدافنا لا قيمةَ لها تُقرأ أصلًا: محرّرُ Monaco
 * يستعمل `native-edit-context` فلا `value` على العنصر المركَّز عليه. هناك نُقرّ بأنّ
 * القياس **غيرُ متاح** ونمضي — لا نزعم إقرارًا لم يقع، ولا نُفشِل مِجَسًّا لعجزٍ عن قراءة.
 * يُعيد: `true` مُقَرًّا، `null` غيرَ قابلٍ للقراءة، `false` أُدخِل ولم يطابق.
 *
 * **والموضعان غيرُ المقروءين مضمونان بأثرهما لا بقراءتهما**، وهو أقوى: الحقنُ في المحرّر
 * (`confirmDialog`، `suggestGap`) يُقاس بما أحدثه — حوارٌ ظهر، وودجةُ اقتراحاتٍ ظهرت —
 * فإن لم يصل النصُّ لم يظهر شيءٌ ويُبلَّغ صراحةً. **ولا `Ctrl+A` هناك بحال**: التفريغُ
 * في محرّرِ المستخدم محوٌ لملفّه، وهو خطرٌ رصدناه حيًّا مرّةً (‏`package.json` موسَّخًا
 * بعد تشغيلة). فالخروجُ المبكر عند `null` قبل أيّ تفريغٍ **شرطُ سلامةٍ لا تفصيلَ تنفيذ**.
 */
export async function insertText(cdp, text, opts = {}) {
  const { selector = null, tries = 6 } = opts;
  // ‏**حقولُ Monaco لا `value` لها.** حقلُ بحث الامتدادات محرّرُ Monaco مُصغَّر، فقراءةُ
  // العنصر المركَّز عليه تعود `null` — وهو **بعينه** الحقل الذي تشابك فيه النصّان.
  // فالإقرارُ فيه يقرأ **النصَّ المُصيَّر** لا خاصّيّةً غيرَ موجودة. و`​` (المسافة
  // الصفريّة) تُحشر في `.view-line` فتُنزَع قبل المقارنة، وإلّا لم يطابق شيءٌ أبدًا.
  const read = () => cdp.evaluate(selector ? `(() => {
    const e = document.querySelector(${JSON.stringify(selector)});
    return e ? (e.textContent || "").replace(/\\u200b/g, "").trim() : null;
  })()` : `(() => {
    const a = document.activeElement;
    if (!a) return null;
    if (typeof a.value === "string") return a.value;
    if (a.isContentEditable) return a.textContent || "";
    return null;
  })()`);
  const before = await read();
  // الحقلُ غيرُ مقروء (‏native-edit-context مثلًا) ⇒ حقنٌ مباشر بلا ادّعاء إقرار.
  if (before === null) { await cdp.cmd("Input.insertText", { text }); return null; }
  // ⚠️ **والتفريغُ الأعمى كان يُغيّر السطحَ المقيس نفسه.** أوّلُ صيغةٍ لهذا الإقرار كانت
  // تُفرِّغ الحقلَ دائمًا ثمّ تحقن. أمسكها شاهدٌ إيجابيّ: لوحةُ الأوامر تُفتَح وفيها
  // «‏>» — **بادئةُ الوضع** لا بقيّةُ استعلام. فمحاها التفريغُ فصار «‏git» بحثًا عن
  // **ملفّات** لا عن أوامر، والتشغيلةُ تبقى خضراء وهي تقيس سطحًا آخر. أي أنّ إصلاحَ
  // السباق كان سيُدخِل عطبًا أخبثَ منه: خضرةٌ صادقةُ الشكل على غير موضوعها.
  // فالمطلوبُ ليس حقلًا فارغًا بل **حقلًا معلومَ المحتوى**: نُبقي ما كان ونُلحق نصَّنا
  // في آخره (‏`End` قبل الحقن)، والمرجعُ `before + text`. والتفريغُ ملاذٌ أخيرًا فقط،
  // وحتّى حينها نُعيد كتابة `before` معه فلا تضيع بادئةُ الوضع.
  // ‏`replace` للحقل الذي **يُقصَد استبدالُ محتواه** (بحثُ الامتدادات: نصُّه السابق
  // استعلامٌ لا بادئةُ وضع). لا يُستعمل إلّا حيث ثبت أنّ الحقل حقلُ بحثٍ لا محرّرُ نصّ.
  const want = opts.replace ? text : before + text;
  for (let i = 0; i < tries; i++) {
    if (i === 0 && !opts.replace) {
      await key(cdp, 35, "End", 0); await sleep(120);
      await cdp.cmd("Input.insertText", { text });
    } else {
      await key(cdp, 65, "KeyA", MOD.CTRL); await sleep(120);
      await cdp.cmd("Input.insertText", { text: want });
    }
    for (let j = 0; j < 6; j++) {
      await sleep(200);
      if ((await read()) === want) return true;
    }
  }
  return false;
}

// نقرة يسار عند إحداثيّة CSS-px (تُسجَّل بعد bringToFront).
export async function click(cdp, x, y) {
  await cdp.cmd("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
  await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
  await sleep(150);
}

/**
 * يُنشِّط تبويبًا يطابق نصُّه `pattern` بالنقر عليه — **حتميّ، مستقلّ عن الحالة المحفوظة.**
 *
 * جرّبنا ترتيب الوسائط أوّلًا فلم يكفِ: محراب يستعيد المحرّر النشط من حالة مساحة العمل،
 * فيبقى ملفٌّ لاتينيّ نشطًا مهما مرّرنا العيّنة أخيرًا (قِسنا عنوان النافذة:
 * «harness.mjs - runtime») فتُبلَّغ مِجَسّات bidi و[AR-04] «لا سطر عربيّ» زورًا.
 * وجرّبنا نافذةً ثانية للترحيب فكانت أسوأ: نافذتان تتنازعان المقدّمة، والخلفيّة تُقاس
 * بلا تخطيط. النقر على التبويب داخل **نافذة واحدة** يحسم الأمرين.
 *
 * يُعيد `true` إن نُشِّط (أو كان نشطًا)، و`false` إن لا تبويب مطابق.
 */
export async function activateTab(cdp, pattern) {
  await bringToFront(cdp);
  const box = await cdp.evaluate(`(() => {
    const re = new RegExp(${JSON.stringify(pattern)});
    const tabs = [...document.querySelectorAll('.tabs-container > .tab')];
    const hit = tabs.find(t => re.test((t.textContent || '').trim()));
    if (!hit) return null;
    if (hit.classList.contains('active')) return { active: true };
    const r = hit.getBoundingClientRect();
    return { active: false, x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) };
  })()`);
  if (!box) return false;
  if (box.active) return true;
  await click(cdp, box.x, box.y);
  await sleep(800);
  return true;
}

/**
 * تثبيتُ التبويب النشط بإبطالِ صفةِ **المعاينة** — بالارتباط `Ctrl+K Shift+Enter`
 * (‏workbench.action.keepEditor)، لا بنقرةٍ مزدوجة: النقرةُ المزدوجة قِسناها فلم تُثبِّت.
 * والارتباطُ معرِّفٌ ثابت لا اسمٌ مترجَم، فلا يسقط بتغيُّر التعريب.
 *
 * ويعود **بشاهدٍ مقيس** لا بادّعاء: تبويبُ المعاينة يحمل صفَّ `italic` على تسميته،
 * فذهابُه هو الإثبات. { found, pinnedBefore, pinnedAfter } — و`false` إن لم يوجد تبويب.
 */
export async function pinActiveTab(cdp) {
  const state = () => cdp.evaluate(`(() => {
    const t = document.querySelector('.tabs-container > .tab.active');
    if (!t) return null;
    const lbl = t.querySelector('.tab-label') || t;
    return { preview: t.classList.contains('italic') || lbl.classList.contains('italic'),
             label: (t.textContent || '').trim().slice(0, 40) };
  })()`);
  const before = await state();
  if (!before) return { found: false };
  await key(cdp, 75, "KeyK", MOD.CTRL);
  await sleep(150);
  await key(cdp, 13, "Enter", MOD.SHIFT);
  await sleep(400);
  const after = await state();
  return { found: true, label: before.label, pinnedBefore: !before.preview, pinnedAfter: !!after && !after.preview };
}

/**
 * استعادةُ تبويب الترحيب إن **أُغلِق** — بـ`Ctrl+Shift+T` (‏reopenClosedEditor)، ارتباطٌ
 * ثابت لا اسمُ أمرٍ مترجَم (وأسماءُ الأوامر تسقط بالتعريب — كسرَنا ذلك مرّةً من قبل).
 *
 * وسببُ الحاجة مقيس: التثبيتُ يُنجي الترحيبَ من **ابتلاعِ تبويب المعاينة**، ولا يُنجيه
 * من إغلاقٍ صريح تُحدثه تشغيلةٌ سابقة. فالتثبيتُ وقايةٌ والاستعادةُ علاج، ونحتاجهما معًا
 * لتكون التشغيلةُ الثانية **قابلةً للمقارنة** بالأولى — وإلّا قُرئ اختلافُهما انحدارًا زورًا.
 */
export async function recoverWelcomeTab(cdp, tries = 3) {
  const present = () => cdp.evaluate(`(() => [...document.querySelectorAll('.tabs-container > .tab')]
    .some(t => /\\u0645\\u0631\\u062d|Welcome|Get Started/i.test(t.textContent || '')))()`);
  if (await present()) return true;
  for (let i = 0; i < tries; i++) {
    await key(cdp, 84, "KeyT", MOD.CTRL | MOD.SHIFT);
    await sleep(700);
    if (await present()) return true;
  }
  return false;
}

/** تبويبُ العيّنة: أوّلُ ملفٍّ `.txt` (العيّنةُ المشتركة، أو ملفُّ المِجَسّ الذي كتبه بنفسه). */
export const activateFixtureTab = cdp => activateTab(cdp, "\\.txt");
/** تبويب عيّنة تصيير ملاحظات الإصدار (‏release_notes_probe.md — يفتحها المُطلِق دائمًا). */
export const activateNotesProbeTab = cdp => activateTab(cdp, "release_notes_probe");
/** تبويب الترحيب («مرحبًا» بأيّ صيغة همزة/تنوين، أو Welcome في وضع التطوير غير المخبوز). */
export const activateWelcomeTab = cdp => activateTab(cdp, "مرح|Welcome|Get Started");

// هندسة تخطيط المحرّر (بلا إدخال مُصطنَع) — مصدر معظم تأكيدات RTL.
export async function editorGeometry(cdp) {
  // **أحضِر النافذة للمقدّمة قبل القياس.** مع أكثر من نافذة، النافذة الخلفيّة قد تكون بلا
  // تخطيط: قِسنا `.monaco-editor` بعرض ‎0‎ ومزرابًا ‎[281,281]‎ — أرقامٌ لا معنى لها تُنتِج
  // فشلًا كاذبًا. بقيّة المِجَسّات تفعلها أصلًا؛ هذا كان الاستثناء.
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench');
    // **نختار الأكبر مساحةً لا الأوّل في DOM.** مع أكثر من تبويب تتعايش عدّة نسخ محرّر في
    // المجموعة، والمخفيّة منها بمقاس صفر. أخذُ الأوّل كان يُنتِج قياساتٍ متناقضة (محرّر
    // بعرض ‎0‎ ومزراب ‎[281,281]‎ وأرقام عند ‎801‎) فيفشل ثلاثة تأكيدات لسببٍ واحد.
    // العنصر المرئيّ هو الأكبر مساحةً قطعًا؛ وإن كان واحدًا فالنتيجة نفسها.
    const q = sel => {
      let best = null, area = -1;
      for (const e of document.querySelectorAll(sel)) {
        const r = e.getBoundingClientRect();
        const a = r.width * r.height;
        if (a > area) { area = a; best = r; }
      }
      if (!best) return null;
      return { l: Math.round(best.left), r: Math.round(best.right), w: Math.round(best.width),
               t: Math.round(best.top), b: Math.round(best.bottom) };
    };
    return {
      dir: wb ? wb.getAttribute('dir') : null,
      // هل نحن في تشغيلة ترحيب؟ يُستعمَل لتمييز «لا محرّر» المشروع عن «لا محرّر» الانحدار.
      welcomePresent: !!document.querySelector('.gettingStartedContainer'),
      editor: q('.monaco-editor'),
      minimap: q('.monaco-editor .minimap'),
      content: q('.monaco-editor .view-lines'),
      // **إطار المحتوى المرئيّ** لا طبقةَ المحتوى القابلة للتمرير. عرضُ ‎.view-lines‎ هو
      // عرضُ أطول سطر، فيصير ‎left‎ سالبًا كلّما فاض السطر عن النافذة — وهو **سلوك RTL
      // صحيح** (المحتوى مرسًى يمينًا فيمتدّ يسارًا خارج الإطار). قياس الاحتواء عليها كان
      // يمرّ صدفةً ما دام لا سطر يفيض، ويسقط زورًا بمجرّد تضييق المحرّر (فتحُ مجلّد كفى).
      contentView: q('.monaco-editor .monaco-scrollable-element.editor-scrollable'),
      gutter: q('.monaco-editor .margin'),
      lineNumbers: q('.monaco-editor .line-numbers'),
      scrollbarV: q('.monaco-editor .monaco-scrollable-element > .scrollbar.vertical'),
      // تشخيصٌ مؤقّت: عرضُ الشريط وحافّةُ الأسطر — يميّز «مخفيٌّ عند الأصل» من «يسارًا فعلًا».
      linesRight: (() => { const l = document.querySelector('.monaco-editor .view-lines'); return l ? Math.round(l.getBoundingClientRect().right) : null; })(),
      scrollableBox: (() => { const e = document.querySelector('.monaco-editor .monaco-scrollable-element.editor-scrollable'); if (!e) return null; const b = e.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width) }; })(),
      overviewRuler: q('.monaco-editor .decorationsOverviewRuler'),
      activityBar: q('.monaco-workbench .activitybar'),
      firstLineDir: (() => { const l = document.querySelector('.monaco-editor .view-line'); return l ? getComputedStyle(l).direction : null; })(),
      // خلفيّة **المحرّر المرئيّ** (الأكبر مساحةً) لا أوّل عقدة: النسخة المخفيّة تعطي لونًا
      // آخر فيبدو أنّ سمةً غير سمة محراب مطبَّقة.
      editorBg: (() => {
        let best = null, area = -1;
        for (const e of document.querySelectorAll('.monaco-editor')) {
          const r = e.getBoundingClientRect(), a = r.width * r.height;
          if (a > area) { area = a; best = e; }
        }
        return best ? getComputedStyle(best).backgroundColor : null;
      })(),
    };
  })()`);
}

/**
 * موضعُ النافذة الأفقيّ في محرّرٍ RTL: هل تفتح عند **بداية** الأسطر (حافّة الصندوق اليمنى)؟
 *
 * كلُّ الأسطر بعرض أعرض سطر، والأسطر اليمينيّة تُحاذى يمين ذلك الصندوق — فـ`scrollLeft = 0`
 * (وهو ما يبدأ به المحرّر، وما تحمله حالةُ عرضٍ حُفِظت قبل أن يفيض السطر) يعرض **الطرف
 * الفارغ**. القياسُ حتميّ: `scrollLeft` مأخوذٌ من إزاحة `.lines-content`، وأقصاه
 * `عرضُ التمرير − عرضُ إطار المحتوى`. لا فيضَ ⇒ لا مشهودَ عليه (تخطٍّ صريح).
 */
export async function horizontalAnchorRtl(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const r = e.getBoundingClientRect(), a = r.width * r.height;
      if (a > area) { area = a; ed = e; }
    }
    if (!ed) return { present: false };
    const lc = ed.querySelector('.lines-content');
    const vls = ed.querySelector('.view-lines');
    const box = ed.querySelector('.monaco-scrollable-element.editor-scrollable');
    if (!lc || !vls || !box) return { present: false };
    const viewportW = Math.round(box.getBoundingClientRect().width);
    const scrollW = Math.round(parseFloat(vls.style.width) || vls.getBoundingClientRect().width);
    const scrollLeft = Math.round(-(parseFloat(lc.style.left) || 0));
    return {
      present: true,
      rtl: ed.className.includes('text-direction-rtl'),
      viewportW, scrollW, scrollLeft,
      maxScrollLeft: Math.max(0, scrollW - viewportW),
    };
  })()`);
}

// يفتح الاقتراحات ويقيس الفجوة (يسار الـcaret المرساة − يمين الودجة).
// **القياس الحاسم (درس مثبَت): طابِق الودجة بالـcaret المُرسي بالتجاور** لا cs[0] (قد يكون
// مؤشّرًا شبحيًّا/ثانويًّا ⇒ فشل زائف): الودجة تفتح أسفل مرساتها فـ`caret.bottom ≈ widget.top`
// (أو أعلى: `caret.top ≈ widget.bottom`). النقر على سطر كود واضح (لا شريط علويّ).
export async function suggestGap(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  // أغلق أيّ ودجة اقتراحات عالقة قبل التحفيز (وإلّا نقيس ودجةً بائتة على موضع خاطئ).
  for (let i = 0; i < 6; i++) {
    const n = await cdp.evaluate(`document.querySelectorAll('.suggest-widget.visible').length`);
    if (!n) break;
    await escape(cdp);
  }
  // ⚠️ **الإزاحةُ الثابتة ‎+130‎ كانت تُخطئ الملفّ كلَّه.** كانت النقرة تُحسَب من أعلى
  // ‏`.monaco-editor` زائدًا ‎130‎ بكسل — أي السطر التاسع تقريبًا. على عيّنةٍ أقصر من ذلك
  // تقع النقرةُ تحت آخر سطر: لا caret ولا كلماتٍ تُطابق البادئة، فأبلغ المِجَسّ «لم تظهر
  // الودجة» وتُخطّى — وهو **التخطّي الأخير الباقي** في التشغيلة المشحونة. وقد نقض القياسُ
  // العلّةَ التي علّلناه بها (‏«لا إكمالات؟»): `focusEditor` + `Ctrl+Space` وحدهما يفتحان
  // الودجة على السطر الأوّل. والبادئةُ تبقى محاولةً أولى لأنّها تعطي قائمةً أضيق وأثبت.
  // **وأيُّ محرّرٍ نقيس؟** بلا تنشيطٍ صريح نقع على ما تركته المِجَسّاتُ قبلنا: على ملفّ
  // مستخدمٍ نظيف يكون تبويبُ الترحيب هو النشط (لا `.view-lines` ⇒ تخطٍّ)، وبعد تشغيلةٍ
  // سابقة يكون `README.md` أو محرّرُ الإعدادات (فقِسنا فجوة ‎-41px‎ على محرّرٍ آخر
  // وأُبلِغت «انحدارًا» — إنذارٌ كاذبٌ سببُه هويّةُ المقيس لا هندستُه). ننشّط العيّنة.
  await activateFixtureTab(cdp);
  await sleep(400);
  if (!(await focusEditor(cdp))) return { visible: false };
  await sleep(150);
  await insertText(cdp, " التم");              // بادئة تُطابق كلمات الملفّ
  await sleep(400);
  await key(cdp, ...KEY.SPACE, MOD.CTRL);       // Ctrl+Space
  await sleep(1200);                           // انتظر استقرار الودجة (أوّل إطار انتقاليّ خاطئ)
  // ‏`insertText` لا يبلغ `native-edit-context` في كلّ الحالات؛ فإن لم تظهر الودجة
  // بالبادئة نُعيد المحاولة **بلا كتابة** — الصيغةُ التي قِسناها تفتحها بلا استثناء.
  if (!(await cdp.evaluate(`document.querySelectorAll('.suggest-widget.visible').length`))) {
    await escape(cdp);
    await focusEditor(cdp);
    await key(cdp, ...KEY.SPACE, MOD.CTRL);
    await sleep(1200);
  }
  // **قياس حاسم: زاوِج كلّ ودجة مرئيّة بالـcaret المُجاور لها عموديًّا** (يتجاهل ودجةً بائتة
  // بعيدة عن المؤشّر، ومؤشّرًا شبحيًّا). الفجوة = يسار الـcaret المُجاور − يمين الودجة المُجاورة.
  const result = await cdp.evaluate(`(() => {
    const ws = [...document.querySelectorAll('.suggest-widget')].filter(x => x.classList.contains('visible') && x.getBoundingClientRect().width > 10).map(x => x.getBoundingClientRect());
    const cs = [...document.querySelectorAll('.monaco-editor .cursors-layer .cursor')].map(c => { const b = c.getBoundingClientRect(); return { x: Math.round(b.left), t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) }; }).filter(c => c.h > 0);
    if (!ws.length) return { visible: false };
    for (const w of ws) for (const c of cs) {
      const below = Math.abs(c.b - Math.round(w.top)) <= 12;
      const above = Math.abs(c.t - Math.round(w.bottom)) <= 12;
      if (below || above) return { visible: true, widgetRight: Math.round(w.right), widgetLeft: Math.round(w.left), caretLeft: c.x, mode: below ? 'below' : 'above', gap: c.x - Math.round(w.right), cursorCount: cs.length };
    }
    return { visible: true, caretLeft: null, mode: 'none', cursorCount: cs.length, widgetCount: ws.length };
  })()`);
  // نظافة: أغلق الودجة وتراجع عن النصّ المُدخَل كي لا يلوّث المخزن التأكيداتِ/التشغيلاتِ التالية.
  await escape(cdp);
  for (let i = 0; i < 4; i++) await key(cdp, 90, "KeyZ", MOD.CTRL);
  return result;
}

// يقرأ ترويسة صفحة الترحيب (Get Started): شعار القوس (mihrab-welcome-mark) + العنوان الفرعيّ.
// لا يفتح الصفحة (تحتاج أمرًا/بدء تشغيل)؛ يعيد present=false إن لم تكن مفتوحة ⇒ تخطٍّ best-effort.
export async function welcomeHeader(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const mark = document.querySelector('.gettingStartedCategoriesContainer .header .mihrab-welcome-mark');
    // العنوان الفرعيّ من نفس ترويسة الشعار (لا .gettingStartedContainer الأعمّ) فيبقى المِجَسّان متّسقين:
    // لو تغيّر الصنف الخارجيّ في المنبع لا يصير subtitle=null فشلًا كاذبًا بينما الشعار حاضر.
    const sub = document.querySelector('.gettingStartedCategoriesContainer .header .subtitle');
    if (!mark && !sub) return { present: false };
    const mr = mark ? mark.getBoundingClientRect() : null;
    const bg = mark ? getComputedStyle(mark).backgroundImage : '';
    return {
      present: true,
      markVisible: !!mr && mr.width > 4 && mr.height > 4 && /data:image\\/svg/.test(bg),
      markWidth: mr ? Math.round(mr.width) : 0,
      subtitle: sub ? sub.textContent.trim() : null,
    };
  })()`);
}

// رأس التطبيق: أيقونة شريط العنوان (.window-appicon) تحمل شعار القوس (code-icon.svg في بناء محراب).
// حاضرة دائمًا مع شريط عنوان مخصّص (custom titlebar). صحّة **المحتوى** (قوس محراب لا VSCodium)
// مضمونة بـL2 (توقيع لونيّ في out/media)؛ هنا نؤكّد الحضور والارتباط والرسم في التطبيق الحيّ.
export async function titlebarAppicon(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const e = document.querySelector('.window-appicon');
    if (!e) return { present: false };
    const bg = getComputedStyle(e).backgroundImage || '';
    const r = e.getBoundingClientRect();
    const at = bg.indexOf('/media/'); return { present: true, wired: bg.includes('/media/code-icon.svg'), visible: r.width > 4 && r.height > 4, bg: at >= 0 ? bg.slice(at) : bg.slice(0, 90) };
  })()`);
}

// خلفية المحرّر الفارغ: عنصر .letterpress يحمل قوس محراب (letterpress-*.svg). مرئيّ فقط حين لا محرّر
// مفتوح (شاشة ترحيب المجموعة الفارغة)؛ best-effort. المحتوى مضمون بـL2؛ هنا الحضور والارتباط.
export async function editorLetterpress(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const e = document.querySelector('.letterpress');
    if (!e) return { present: false };
    const bg = getComputedStyle(e).backgroundImage || '';
    const r = e.getBoundingClientRect();
    const at = bg.indexOf('/media/');
    return { present: true, wired: bg.includes('/media/letterpress-'), visible: r.width > 4 && r.height > 4, bg: at >= 0 ? bg.slice(at) : bg.slice(0, 90) };
  })()`);
}

// تحقّق bidi المحرّر (م3، البند #24 اتّجاه السطر + محاذاة النصّ) — يحتاج rtl_fixture.txt مفتوحًا.
// برهان حتميّ بلا إدخال مُصطنَع: في سطر عربيّ قصير، مدى النصّ يلتصق **بيمين** السطر (RTL)
// لا بيساره. يتجنّب السطر الطويل (يتجاوز النافذة فيمتدّ يسارًا).
export async function editorBidi(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const lines = [...document.querySelectorAll('.monaco-editor .view-line')];
    const arb = lines.find(l => /اطبع/.test(l.textContent) && !/الطويل/.test(l.textContent));
    if (!arb) return { present: false };
    const lr = arb.getBoundingClientRect();
    const dir = getComputedStyle(arb).direction;
    const spans = [...arb.querySelectorAll('span')].filter(s => s.textContent.trim());
    if (!spans.length) return { present: true, dir, hasText: false };
    let l = Infinity, r = -Infinity;
    for (const s of spans) { const b = s.getBoundingClientRect(); l = Math.min(l, b.left); r = Math.max(r, b.right); }
    return { present: true, dir, hasText: true,
      lineLeft: Math.round(lr.left), lineRight: Math.round(lr.right), lineMid: Math.round(lr.left + lr.width / 2),
      textLeft: Math.round(l), textRight: Math.round(r) };
  })()`);
}

// البند #18 (رقعة mihrab-rtl-tabdrop): يتحقّق من حارس اتّجاه إفلات التبويبات حيًّا.
// يقيس (أ) اتّجاه `.tabs-container` المحسوب — عليه تتوقّف الرقعة كلّها؛ (ب) الافتراض الأساس:
// تبويب DOM الأوّل يُصيَّر فيزيائيًّا أقصى اليمين (انعكاس محور الـflex تحت dir=rtl). إن انهار
// الافتراض (المنبع ضبط direction على الحاوية مثلًا) فالرقعة صامتة الخطأ — هذا الحارس يرصده.
export async function tabsDropRtl(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const conts = [...document.querySelectorAll('.tabs-container')]
      .filter(c => c.querySelectorAll('.tab').length >= 2);
    if (!conts.length) return { present: false };
    const c = conts[0];
    const dir = getComputedStyle(c).direction;
    const tabs = [...c.querySelectorAll(':scope > .tab')];
    const first = tabs[0].getBoundingClientRect();
    const last = tabs[tabs.length - 1].getBoundingClientRect();
    return { present: true, dir, tabCount: tabs.length,
      firstLeft: Math.round(first.left), firstRight: Math.round(first.right),
      lastLeft: Math.round(last.left), lastRight: Math.round(last.right),
      // في RTL: تبويب DOM الأوّل فيزيائيًّا يمينَ الأخير (firstLeft > lastLeft).
      firstIsPhysicallyRight: first.left > last.left };
  })()`);
}

/**
 * يركّز المحرّرَ المرئيّ بنقرةٍ **محسوبةٍ وقتَ النداء** على أكبر `.view-lines`.
 *
 * لا إحداثيّةَ ثابتة: الدرسُ المدفوع في `findWidget` أدناه — نقطةٌ ثابتة عند ‎(700,60)‎
 * وقعت داخل شريط التبويبات فأغلقت تبويبَ العيّنة وقلبت خمسةَ تأكيداتٍ إلى تخطٍّ.
 * يُعيد `false` إن لم يوجد محرّرٌ مرئيّ، فيُحتسب السطحُ «لم ينفتح» لا نجاحًا صامتًا.
 */
export async function focusEditor(cdp) {
  await bringToFront(cdp);
  const pt = await cdp.evaluate(`(() => { let b = null, a = -1;
    for (const e of document.querySelectorAll('.monaco-editor .view-lines')) {
      const r = e.getBoundingClientRect(), s = r.width * r.height;
      if (s > a) { a = s; b = r; } }
    return b && b.height >= 8
      ? { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + Math.min(12, b.height / 2)) }
      : null; })()`);
  if (!pt) return false;
  await click(cdp, pt.x, pt.y);
  return true;
}

/**
 * يفتح **محرّرَ المقارنة** بنقر أوّل مَورِدٍ متغيّر في جزء التحكّم بالمصادر.
 *
 * لا اختصارَ يفتح مقارنةً بلا تسميةِ أمرٍ مترجَمة (وأسماءُ الأوامر تختلف بين التطوير
 * والحزمة، فمِجَسٌّ عليها يقيس لغةً لا سطحًا). النقرُ على صفٍّ في الجزء لا يعتمد على
 * لغةٍ إطلاقًا. **مستوى الصفّ مقيسٌ لا مُخمَّن**: ‎1‎ للمستودع، ‎2‎ لصندوق الرسالة وزرّ
 * الإيداع وترويسة «التغييرات»، و‎3‎ للموارد نفسها — أوّلُ ثلاثة صفوفٍ ليست ملفّات، وقد
 * ردّ اختيارُ «الصفّ الأوّل» صندوقَ الرسالة فلم تُفتَح مقارنة. ويشترط مستودعًا ذا تغييرات.
 * يُعيد `false` إن لم يوجد مورِد أو لم يظهر `.monaco-diff-editor` — «لم ينفتح» لا نجاحًا صامتًا.
 */
export async function openDiffFromScm(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  // **الوترُ مبدِّلٌ لا فاتح — فنُطفئه ونستعمل أيقونةَ شريط الأنشطة.** أوّلُ صيغةٍ أرسلت
  // ‏`Ctrl+Shift+G G` وانتظرت ‎1800ms‎، فتناوبت النتيجةُ بين نجاحٍ وفشل: الوترُ يفتح
  // الجزءَ حين يكون مغلقًا **ويُبدّله حين يكون مفتوحًا**، ومِجَسُّ «التحكّم بالمصادر»
  // قبلنا في القائمة يتركه مفتوحًا — فكانت التشغيلةُ الكاملة تفشل حيث ينجح المِجَسّ
  // منفردًا (قِسنا الاثنين). والأيقونةُ فِعلٌ لا تبديل، وصنفُها `codicon-source-control-
  // view-icon` **لا يتغيّر بتغيّر اللغة** بخلاف `aria-label` المترجَمة.
  // ويبقى التصييرُ على دفعات، فنستطلع الصفوفَ بدل انتظارِ مهلةٍ ثابتة.
  // والأيقونةُ نفسها مبدِّلة: نقرةٌ على الجزء **النشط** تُخفي الشريط الجانبيّ. فلا نقرةَ
  // مسبقة عمياء (جرّبناها فأخفت الشريط وأعادت صفرَ موارد)، بل نقرةٌ **داخل حلقة تحقّق**:
  // كلُّ دورةٍ تسأل أوّلًا، ولا تنقر إلّا إن لم تجد — فتصحّح الحلقةُ إخفاءها بنفسها.
  // ‏(`pt` مصفوفةُ مرشّحين؛ والمصفوفةُ الفارغة **صادقة** في JS — فالشرطُ على طولها.)
  let pt = null;
  for (let i = 0; i < 6 && !(pt && pt.length); i++) {
    if (i) {
      // **الأيقونةُ تُظهِر الجزءَ والوترُ يُركِّزه — والتركيزُ هو ما يُصيّر قائمةَ الموارد.**
      // قِسنا الفرق: بالأيقونة وحدها بقي `.scm-view` واحدًا (رسمُ الإيداعات) و`.resource`
      // صفرًا مهما طال الانتظار؛ ومع الوتر ظهر `.scm-view` ثانٍ بستّةَ عشرَ مورِدًا.
      await cdp.evaluate(`(document.querySelector('.part.activitybar .codicon-source-control-view-icon')
        ?.closest('.action-item')?.querySelector('a, .action-label')?.click(), 1)`);
      await sleep(700);
      await key(cdp, 71, "KeyG", MOD.CTRL | MOD.SHIFT); await sleep(300);
      await key(cdp, 71, "KeyG", 0); await sleep(1400);
    }
    pt = await cdp.evaluate(`(() => {
    // **الصفُّ مورِدٌ لا أيَّ صفٍّ في المستوى الثالث.** جرّبنا «المستوى 3» فأصاب أحيانًا
    // عنصرَ **سِجِلّ** (رسم الإيداعات يسكن المستوى نفسه) والنقرُ عليه لا يفتح مقارنة،
    // فبُلِّغ «لم ينفتح» بلا سببٍ ظاهر. صفُّ المورِد وحده يحوي div.resource.
    //
    // ⚠️ **ومركزُ المستطيل ليس بالضرورة فوق الصفّ.** أوّلُ صفٍّ في القائمة يقع غالبًا
    // **تحت ترويسة اللوحة اللاصقة**، فأعادت ‎elementFromPoint‎ عند مركزه
    // ‏‎pane-header expanded‎ — أي أنّ النقرة كانت تصيب الترويسة وتُبلَّغ «لم تُفتَح
    // مقارنة». نختبر الإصابة قبل النقر ونأخذ أوّلَ صفٍّ **يملك** نقطته فعلًا.
    // ‏(ولا شَولةً مائلةً هنا: الكتلةُ داخل قالبٍ نصّيّ — الدرسُ نفسه المدوَّن في الماسح.)
    const pts = [];
    for (const r of document.querySelectorAll('.scm-view .monaco-list-row')) {
      if (!r.querySelector('.resource .monaco-icon-label')) continue;
      const b = r.getBoundingClientRect();
      if (b.height < 8) continue;
      const x = Math.round(b.left + b.width / 2), y = Math.round(b.top + b.height / 2);
      const at = document.elementFromPoint(x, y);
      if (at && r.contains(at)) pts.push({ x, y });
      if (pts.length >= 8) break;
    }
    return pts; })()`);
  }
  if (!pt || !pt.length) return false;
  // **ليس كلُّ مورِدٍ يفتح مقارنة.** الملفُّ **غير المتتبَّع** يُفتَح محرّرًا عاديًّا لا
  // مقارنة (لا نسخةَ أصليّة تُقارَن بها) — وقائمةُ التغييرات في مستودعٍ عمليّ تبدأ
  // بملفّاتٍ غير متتبَّعة كثيرًا. قِسنا ذلك: النقرةُ نجحت وفُتح تبويبٌ… عاديّ. فنجرّب
  // المرشّحين تِباعًا حتى يظهر `.monaco-diff-editor` فعلًا، ولا نعدّ الفتحَ إلّا به.
  for (const p of pt.slice(0, 8)) {
    await click(cdp, p.x, p.y);
    await sleep(2200);
    if (await cdp.evaluate(`document.querySelectorAll('.monaco-diff-editor').length`)) return true;
  }
  return false;
}

/**
 * يفتح **الحوارَ المشروط** (احفظ/لا تحفظ/إلغاء) على ملفٍّ بلا عنوان مُلوَّث.
 *
 * الملفُّ بلا عنوان مقصود: لا يمسّ ملفًّا حقيقيًّا فلا يخاطر بعملٍ للمستخدم، ويُلوَّث
 * بمحرفٍ واحد. و`Ctrl+W` عليه يستدعي الحوار.
 *
 * ⚠️ **لا يظهر إلّا و`window.dialogStyle` = `custom`.** افتراضُ المنبع `native`، فيعرض
 * ويندوز حوارَه — لا شيءَ منه في DOM، ويحجب النافذة حتى يُجاب: قِسنا ذلك حيًّا (صفرُ
 * ‏`.monaco-dialog-box` والتبويبُ لا يُغلَق، ثمّ تعطّل أوّلُ `Input.dispatchKeyEvent` تالٍ).
 * لذلك رقّعنا الافتراض في `build/patch_dialog_style.py`. وإن غاب الحوار هنا فالسطحُ
 * «لم ينفتح» — وهو **إنذارُ انحدارٍ للرُقعة نفسها** لا مِجَسٌّ هشّ.
 *
 * يُغلق الحوارَ بـ`Escape` (إلغاءُ الإغلاق) قبل أن يعود: مودالٌ متروكٌ مفتوحًا يُعطّل
 * كلَّ مِجَسٍّ بعده.
 */
export async function confirmDialog(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  await key(cdp, 78, "KeyN", MOD.CTRL); await sleep(1200);
  await insertText(cdp, "س"); await sleep(600);
  await key(cdp, 87, "KeyW", MOD.CTRL); await sleep(2500);
  return !!(await cdp.evaluate(`document.querySelectorAll('.monaco-dialog-box').length`));
}

// يفتح البحث (Ctrl+F) ويقيس موضعه.
/**
 * ⚠️ **الإحداثيّة العمياء كانت تُغلق تبويبًا.** كانت النقرةُ ثابتةً عند ‎(700, 60)‎ بنيّة
 * «انقر داخل المحرّر لتركيزه». قِسنا ما يقع فعلًا عند تلك النقطة: شريطُ التبويبات يمتدّ
 * من ‎35‎ إلى ‎70‎ عموديًّا، فالنقطة **داخله**، و`elementFromPoint` أعادت
 * `monaco-icon-label-container` — أي تسميةَ تبويب. النتيجة أنّ تبويبَ العيّنة كان يختفي
 * أثناء التشغيلة، فتنقلب خمسةُ تأكيداتٍ إلى «تخطٍّ» في التشغيلة التالية بلا سببٍ ظاهر.
 * بحثنا عن الجاني في أوتار المفاتيح أوّلًا (قسّمنا الاثني عشر سطحًا واحدًا واحدًا فنجت
 * التبويبات كلُّها) — الجاني كان النقرةَ نفسها.
 *
 * الآن تُحسَب من `.view-lines` وقتَ النداء؛ والثابتان بقيا احتياطًا إن لم يوجد محرّر.
 */
/**
 * مقابضُ حقول البحث (‏`monaco-findInput > .controls`) لا تركب النصّ المكتوب.
 *
 * الحجزُ في المنبع تضييقُ الحقل لا حشوٌ (`inputBox.paddingRight` ⇒ `width: calc(100% - Npx)`)،
 * فنقلُ المقابض إلى الحافّة التابعة في RTL بلا نقلِ الفراغ يضعها **فوق بداية النصّ**. القياسُ
 * تقاطعُ مستطيلين: صندوقُ المقابض وصندوقُ الحقل. يمسح كلَّ حقلِ بحثٍ ظاهرٍ في اللحظة (جزء
 * البحث، ودجةُ المحرّر، بحثُ الطرفيّة…) ويعيد المتقاطعَ منها.
 */
export async function findInputControls(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  // **يفتح جزءَ البحث بنفسه.** المقاسُ يحتاج حقلًا **ظاهرًا وبعرضٍ حقيقيّ**: ودجةُ بحث
  // المحرّر تنكمش مع الشريط الجانبيّ مفتوحًا حتّى تصير مقابضُها بعرض صفر، فيُبلَّغ تخطٍّ
  // بلا قياس. وجزءُ البحث هو السطحُ المُبلَّغ عنه أصلًا، وعرضُه ثابتٌ لا يتبع المحرّر.
  await key(cdp, 70, "KeyF", MOD.CTRL | MOD.SHIFT);
  await sleep(1200);
  // ويُفتَح صفُّ الاستبدال في جزء البحث كذلك — القاعدةُ عامّةٌ فليشملها المسح.
  await key(cdp, 72, "KeyH", MOD.CTRL | MOD.SHIFT);
  await sleep(900);
  const scan = `(() => {
    const out = [];
    for (const fi of document.querySelectorAll('.monaco-findInput')) {
      const box = fi.getBoundingClientRect();
      if (box.width < 40 || box.height < 8) continue;
      const c = fi.querySelector('.controls');
      const f = fi.querySelector('textarea.input, input.input');
      if (!c || !f) continue;
      const cb = c.getBoundingClientRect(), fb = f.getBoundingClientRect();
      if (cb.width < 2 || fb.width < 2) continue;
      const overlap = Math.round(Math.min(cb.right, fb.right) - Math.max(cb.left, fb.left));
      out.push({
        host: (fi.closest('.replace-part') ? (fi.closest('.search-view') ? 'استبدال جزء البحث' : 'صفّ الاستبدال في ودجة المحرّر')
             : fi.closest('.search-view') ? 'جزء البحث'
             : fi.closest('.find-part, .find-widget') ? 'ودجة بحث المحرّر'
             : fi.closest('.terminal-outer-container, .panel') ? 'بحث اللوحة' : 'حقل بحث'),
        box: [Math.round(box.left), Math.round(box.right)],
        controls: [Math.round(cb.left), Math.round(cb.right)],
        field: [Math.round(fb.left), Math.round(fb.right)],
        controlsOnLeadingSide: cb.right <= fb.left + 2,
        overlap: overlap > 0 ? overlap : 0,
      });
    }
    return out;
  })()`;
  const result = await cdp.evaluate(scan);
  // **وودجةُ بحث المحرّر كذلك — وإلّا بقي نصفُ الإصلاح بلا حارس.** قاعدةُ `margin-left: auto`
  // تخصّها وحدَها (صندوقُها يجري في تدفّقٍ يساريّ لأنّ `.monaco-editor` جذرُه ltr)، ومقابضُها
  // تنكمش إلى عرضِ صفرٍ ما دام الشريطُ الجانبيّ مفتوحًا فتُتخطّى بلا قياس. فنطوي الشريطَ،
  // ونفتحها، ونقيس، ثمّ نعيد ما كان.
  await escape(cdp);
  const sidebarWasOpen = await cdp.evaluate(`(() => {
    const p = document.querySelector('.part.sidebar');
    return !!p && !p.classList.contains('hidden') && p.getBoundingClientRect().width > 40;
  })()`);
  if (sidebarWasOpen) { await key(cdp, 66, "KeyB", MOD.CTRL); await sleep(900); }
  try { await focusEditor(cdp); } catch { /* لا محرّر — تُقاس الأسطحُ المتاحة وحدَها */ }
  await key(cdp, ...KEY.F, MOD.CTRL);
  await sleep(900);
  for (const one of await cdp.evaluate(scan)) {
    if (!result.some(r => r.host === one.host)) result.push(one);
  }
  // **وصفُّ الاستبدال كذلك — `Ctrl+F` وحدَه لا يعرضه.** وهو السطحُ الذي ينكسر فعلًا: المنبع
  // يخصّه بقاعدتَي `findWidget.css:193` و`:364` بخصوصيّةٍ تغلب قاعدتَنا العامّة، فمقابضُه
  // تتمدّد على الحقل بينما صفُّ البحث فوقه سليم. حارسٌ لا يفتحه يمرّ خضراءَ على البلاغ نفسِه.
  await key(cdp, 72, "KeyH", MOD.CTRL);
  await sleep(1100);
  for (const one of await cdp.evaluate(scan)) {
    if (!result.some(r => r.host === one.host)) result.push(one);
  }
  await escape(cdp);
  if (sidebarWasOpen) { await key(cdp, 66, "KeyB", MOD.CTRL); await sleep(900); }
  // أعِد المستكشفَ سطحًا نشطًا كي لا يرث ما بعده حالةً لم يطلبها.
  await key(cdp, 69, "KeyE", MOD.CTRL | MOD.SHIFT);
  await sleep(600);
  return result;
}

/**
 * كشفُ **نهاية** أطولِ سطرٍ في محرّرٍ يمينيّ: هل تتبع النافذةُ المؤشّرَ إليها؟
 *
 * في التخطيط اليمينيّ تقع نهايةُ أعرضِ سطرٍ عند **الحافّة اليسرى** لصندوق المحتوى، أي عند
 * `scrollLeft = 0` بالضبط — وهو الرقمُ نفسُه الذي تحمله الحالاتُ التي «لا تعني موضعًا».
 * فمن يخلط بينهما يبتلع كشفًا مشروعًا ويترك المؤشّرَ خارج الشاشة والكتابةُ تجري حيث لا يُرى.
 * القياسُ: مستطيلُ المؤشّر داخل مستطيل إطار المحتوى.
 */
/**
 * موضعُ القارئ الأفقيّ يُستعاد كما تركه — **مسافةً من بداية الأسطر لا رقمًا من اليسار**.
 *
 * `scrollLeft` مقيسٌ من الحافّة اليسرى، وأسطرُ التخطيط اليمينيّ مرساةٌ في اليمنى، فالرقمُ
 * نفسُه يقع في مكانٍ آخر متى تغيّرت حافّةٌ (تكبير · حجمُ نافذة · تحريرٌ يوسّع أعرضَ سطر).
 * فتُحفَظ المسافةُ (`IViewState.scrollLeftFromRightEdge`) وتُستعاد. القياسُ: مرِّرْ، ثمّ بدِّلِ
 * الملفَّ وعُدْ، ثمّ أغلقِ التبويبَ وأعِدْ فتحَه — والمسافةُ هي هي في الثلاثة.
 */
export async function restoredHorizontalPositionRtl(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  // **فعِّلْ تبويبَ العيّنة أوّلًا.** المِجَسّ يقيس أكبرَ محرّرٍ ظاهرٍ ثمّ يغلق التبويبَ **النشط**:
  // لو لم يكونا واحدًا لقارنّا ملفَّين مختلفَين وأبلغنا نتيجةً لا تخصّ المنتَج.
  const tabIsActive = await activateFixtureTab(cdp);
  if (!tabIsActive) return { present: true, activated: false };
  await sleep(600);
  const M = `(() => {
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const r = e.getBoundingClientRect(), a = r.width * r.height;
      if (a > area) { area = a; ed = e; }
    }
    if (!ed) return null;
    const lc = ed.querySelector('.lines-content');
    const vls = ed.querySelector('.view-lines');
    const box = ed.querySelector('.monaco-scrollable-element.editor-scrollable');
    if (!lc || !vls || !box) return null;
    const b = box.getBoundingClientRect();
    const scrollLeft = Math.round(-(parseFloat(lc.style.left) || 0));
    const max = Math.max(0, Math.round((parseFloat(vls.style.width) || 0) - b.width));
    return { rtl: ed.className.includes('text-direction-rtl'), scrollLeft, max, gap: max - scrollLeft,
             at: { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + b.height / 2) } };
  })()`;
  const before = await cdp.evaluate(M);
  if (!before) return { present: false };
  if (!before.rtl) return { present: true, activated: true, rtl: false };
  if (before.max < 200) return { present: true, activated: true, rtl: true, overflow: false, max: before.max };
  // ضَعِ الموضعَ بالعجلة (إيماءةُ القارئ نفسُها) بعيدًا عن الطرفين كي لا يُخلَط بالمرساة.
  // النقطةُ مشتقّةٌ من مستطيل الصندوق لا ثابتةً: إحداثيّاتٌ مكتوبةٌ بيدٍ قد تقع خارجه في هندسةٍ
  // أخرى، والعجلةُ عندها لا تصل والحارسُ يتخطّى صامتًا بدل أن يُنذر.
  await cdp.cmd("Input.dispatchMouseEvent", { type: "mouseWheel", x: before.at.x, y: before.at.y, deltaX: -120, deltaY: 0, modifiers: 0 });
  await sleep(1200);
  const placed = await cdp.evaluate(M);
  // أغلقِ التبويبَ (تُحفَظ حالتُه).
  await key(cdp, 87, "KeyW", MOD.CTRL);
  await sleep(1800);
  // **وغيِّرْ عرضَ الصندوق قبل إعادة الفتح — وإلّا فالحارسُ لا يختبر علّةَ وجود الحقل أصلًا.**
  // ‏`scrollLeftFromRightEdge` وُجِد لأنّ الحافّةَ تتحرّك بين الجلستين؛ وفي هندسةٍ ثابتةٍ تعطي
  // استعادةُ `scrollLeft` الخام النتيجةَ نفسَها بالضبط، فيمرّ انحدارٌ كاملٌ بلا إنذار. وطيُّ
  // الشريط الجانبيّ أرخصُ من التكبير ويحرّك الحافّةَ بالقدر نفسِه.
  const sidebarWasOpen = await cdp.evaluate(`(() => {
    const p = document.querySelector('.part.sidebar');
    return !!p && !p.classList.contains('hidden') && p.getBoundingClientRect().width > 40;
  })()`);
  await key(cdp, 66, "KeyB", MOD.CTRL);
  await sleep(900);
  await key(cdp, 84, "KeyT", MOD.CTRL | MOD.SHIFT);
  await sleep(5000);
  // ‏`activateTab` **تُعيد `false` ولا ترمي**، فـ`try/catch` هنا معالجةٌ ميّتة: لو لم يعد
  // التبويبُ لقِسنا محرّرًا آخرَ وأبلغنا فشلًا لا يخصّ المنتَج. نقرأ القيمةَ ونُبلِغ بها.
  const tabIsBack = await activateFixtureTab(cdp);
  await sleep(2500);
  const after = tabIsBack ? await cdp.evaluate(M) : null;
  // أعِدِ الشريطَ الجانبيَّ إلى ما كان عليه قبل المِجَسّ.
  const sidebarIsOpen = await cdp.evaluate(`(() => {
    const p = document.querySelector('.part.sidebar');
    return !!p && !p.classList.contains('hidden') && p.getBoundingClientRect().width > 40;
  })()`);
  if (sidebarIsOpen !== sidebarWasOpen) { await key(cdp, 66, "KeyB", MOD.CTRL); await sleep(900); }
  // **أعِدِ النافذةَ إلى بداية الأسطر.** الموضعُ الذي وضعناه صار مملوكًا **ومحفوظًا**، فمِجَسُّ
  // المرساة بعده كان يقرأ ‎70px‎ إزاحةً ويُبلِّغ فشلًا صنعناه نحن (وقع فعلًا في تشغيلة).
  // و`Ctrl+Home` أحسمُ من عجلةٍ معاكسة: كشفُ أوّلِ الملفّ يضع النافذةَ على الحافّة اليمنى
  // قطعًا (بدايةُ السطر الأوّل)، بينما مقدارُ العجلة تخمينٌ قد يقصّر أو يتجاوز.
  const pt = await cdp.evaluate(`(() => {
    const box = document.querySelector('.monaco-editor .monaco-scrollable-element.editor-scrollable');
    if (!box) return null;
    const b = box.getBoundingClientRect();
    return { x: Math.round(b.right - 40), y: Math.round(b.top + 40) };
  })()`);
  if (pt) { await click(cdp, pt.x, pt.y); await sleep(400); }
  await key(cdp, 36, "Home", MOD.CTRL);
  await sleep(1200);
  return {
    present: true, activated: true, rtl: true, overflow: true,
    reopened: tabIsBack,
    placedGap: placed ? placed.gap : null,
    restoredGap: after ? after.gap : null,
    placedMax: placed ? placed.max : null,
    restoredMax: after ? after.max : null,
    // شاهدُ أنّ الحافّةَ تحرّكت فعلًا بين الحفظ والاستعادة: بدونه الحكمُ أضعفُ ممّا يبدو.
    geometryMoved: !!placed && !!after && Math.abs(placed.max - after.max) > 20,
    moved: !!placed && placed.gap > 2,
    kept: !!placed && !!after && Math.abs(placed.gap - after.gap) <= 3,
  };
}

/**
 * اتّجاهُ حقل الإدخال يتبع محتواه، **وافتراضُه اتّجاهُ التطبيق لا اليسار**.
 *
 * محرابٌ عربيٌّ أصلًا واللاتينيّةُ فيه لاحقة، فحقلٌ فارغٌ — أو فيه أرقامٌ ورموزٌ لا محرفَ قويَّ
 * فيها — يقف يمينًا. و`dir="auto"` المنصوصُ عليه في HTML يرتدّ إلى **اليسار** في هذه الحال،
 * ولذلك لا يكفي وحدَه (رقعةُ النواة ‎035‎ تحسب الأوّلَ القويَّ وترتدّ إلى اتّجاه المستند).
 *
 * **يُقاس على السطحين، وتُقرأ سِمةُ `dir` نفسُها لا الاتّجاهُ المحسوبُ وحدَه.** حقلُ جزء البحث
 * يرث `rtl` من `.monaco-workbench[dir="rtl"]` سواءٌ طُبِّقت الرقعةُ أم لا، فأحكامُ «فارغ» و«أرقام»
 * و«عربيّ» عليه تنجح بالوراثة لا بالرقعة — واللاتينيُّ وحدَه له أنياب. أمّا ودجةُ بحث المحرّر
 * فداخل `.monaco-editor` وجذرُه `ltr` بنيةً، وهناك وحدَه يظهر الارتدادُ إلى اتّجاه المستند.
 * والسِّمةُ شاهدٌ مباشرٌ على فعل الرقعة: لا يكتبها غيرُها.
 */
export async function inputDirectionFollowsContent(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  const read = (host) => `(() => {
    const fi = document.querySelector('${host}');
    if (!fi) return null;
    const field = fi.querySelector('textarea.input, input.input');
    if (!field) return null;
    return { dir: getComputedStyle(field).direction, attr: field.getAttribute('dir'), value: field.value };
  })()`;
  const clear = async () => { await key(cdp, 65, "KeyA", MOD.CTRL); await sleep(200); await cdp.cmd("Input.dispatchKeyEvent", { type: "rawKeyDown", windowsVirtualKeyCode: 8, code: "Backspace" }); await cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", windowsVirtualKeyCode: 8, code: "Backspace" }); await sleep(500); };
  const type = async (text) => { await key(cdp, 65, "KeyA", MOD.CTRL); await sleep(200); await cdp.cmd("Input.insertText", { text }); await sleep(700); };
  const sweep = async (host) => {
    const READ = read(host);
    await clear();
    const empty = await cdp.evaluate(READ);
    if (!empty) { return null; }
    await type("123 --> [7]");
    const neutral = await cdp.evaluate(READ);
    await type("بحث عن نصّ عربيّ");
    const arabic = await cdp.evaluate(READ);
    await type("latin query");
    const latin = await cdp.evaluate(READ);
    await clear();
    return {
      // **شاهدُ وصولِ الإدخال**: بلا نصٍّ وصل لا معنى لأحكام المحتوى، فالحكمُ تخطٍّ لا نجاح.
      typed: !!arabic && arabic.value.length > 0 && !!latin && latin.value.length > 0,
      empty: empty.dir, neutral: neutral && neutral.dir, arabic: arabic && arabic.dir, latin: latin && latin.dir,
      attrs: [empty.attr, neutral && neutral.attr, arabic && arabic.attr, latin && latin.attr],
    };
  };

  await key(cdp, 70, "KeyF", MOD.CTRL | MOD.SHIFT);
  await sleep(1400);
  const searchView = await sweep('.search-view .monaco-findInput');

  // ودجةُ بحث المحرّر: تنكمش مع الشريط الجانبيّ مفتوحًا حتّى يصير حقلُها بعرضِ صفر، فيُطوى
  // الشريطُ للقياس ثمّ يُعاد كما كان — الإيماءةُ نفسُها التي يستعملها `findInputControls`.
  await escape(cdp);
  const sidebarWasOpen = await cdp.evaluate(`(() => {
    const p = document.querySelector('.part.sidebar');
    return !!p && !p.classList.contains('hidden') && p.getBoundingClientRect().width > 40;
  })()`);
  if (sidebarWasOpen) { await key(cdp, 66, "KeyB", MOD.CTRL); await sleep(900); }
  let findWidget = null;
  try {
    await focusEditor(cdp);
    await key(cdp, ...KEY.F, MOD.CTRL);
    await sleep(1000);
    findWidget = await sweep('.monaco-editor .find-widget .monaco-findInput');
  } catch { /* لا محرّر — يُقاس السطحُ المتاحُ وحدَه */ }
  await escape(cdp);
  if (sidebarWasOpen) { await key(cdp, 66, "KeyB", MOD.CTRL); await sleep(900); }
  await key(cdp, 69, "KeyE", MOD.CTRL | MOD.SHIFT);
  await sleep(500);
  if (!searchView && !findWidget) { return { present: false }; }
  return { present: true, searchView, findWidget };
}

/**
 * **تصييرُ مستند ملاحظات الإصدار يمينيًّا — على بنًى لا يقلبها `dir` وحدَه.**
 *
 * مستندُ الملاحظات يعيش في webview، وهو مستندٌ مستقلٌّ **لا يحمّل `mihrab-rtl.css`**؛
 * فكلُّ تصحيحٍ اتّجاهيٍّ له يعيش في `<style>` رقعة النواة ‎036‎ وحدَها. وثلاثُ بنًى تنجو
 * من `dir` لأنّ أنماطَ المنبع تصفها بجهةٍ **فيزيائيّة** أو تتركها ترث اتّجاهَ الفقرة:
 * عنوانُ الجدول (`text-align: left`)، وشريطُ الاقتباس (`border-left`)، والشيفرةُ
 * السطريّةُ والروابطُ وكتلُ الشيفرة (محارفُها المحايدةُ في الطرف تقفز).
 *
 * **ولم يكن شيءٌ من هذا مقيسًا** حين كُتبت الرقعة: ملاحظاتُ ‎1.126‎ لا جدولَ فيها ولا
 * كتلةَ شيفرةٍ ولا قائمةً مرقّمة، فمرّت القواعدُ مطبَّقةً بلا شاهد. ولذلك عيّنةٌ مخصوصة
 * (`fixtures/release_notes_probe.md`) وأمرُ «افتح الملفَّ الحاليَّ كملاحظاتِ إصدار» —
 * وهو يسلك مسارَ التصيير نفسَه (`renderBody`) **بلا جلبٍ من الشبكة**، فيعمل الحارسُ
 * قبل نشر أيّ شيءٍ على الخادم.
 *
 * القياسُ حتميّ: مواضعُ العناصر ومحاذاتُها، وترتيبُ المحارف **بصريًّا** (من إحداثيّاتها
 * لا من ترتيبها في DOM) — فانقلابُ طرفٍ يظهر رقمًا لا انطباعًا.
 */
export async function releaseNotesRendering(cdp, port = 9222) {
  await bringToFront(cdp);
  await escape(cdp);
  // الإشعاراتُ تسرق التركيزَ فيذهب Enter إلى أزرارها لا إلى اللوحة (أُوقِع فعلًا).
  await cdp.evaluate(`(() => { document.querySelectorAll('.notifications-toasts .codicon-notifications-clear').forEach(b => b.click()); return 1; })()`);
  await sleep(500);
  if (!await activateNotesProbeTab(cdp)) { return { present: false }; }
  await sleep(800);
  // الأمرُ **بمعرِّفه الإنجليزيّ في اللوحة**: عنوانُه يُترجَم، والبحثُ بالعربيّة يتبع
  // حزمةَ اللغة فيسقط في وضع التطوير غير المخبوز.
  await key(cdp, 80, "KeyP", MOD.CTRL | MOD.SHIFT);
  await sleep(1100);
  await cdp.cmd("Input.insertText", { text: ">Open Current File as Release Notes" });
  await sleep(1300);
  await key(cdp, 13, "Enter");
  await sleep(6000);

  // المستندُ داخل إطارٍ متداخلٍ في هدف `vscode-webview:` — هدفٌ آخرُ لا يبلغه عارضُ القشرة.
  const wv = (await listTargets(port)).find(t => /vscode-webview:/.test(t.url || ""));
  if (!wv) { await key(cdp, 87, "KeyW", MOD.CTRL); await sleep(1200); return { present: true, opened: false }; }
  const inner = new CDP(wv.webSocketDebuggerUrl);
  await new Promise((res, rej) => { inner.ws.onopen = res; inner.ws.onerror = () => rej(new Error("WS فشل (webview)")); });
  inner.ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id && inner._pend[m.id]) { inner._pend[m.id](m); delete inner._pend[m.id]; }
  };
  await inner.cmd("Runtime.enable");
  let out;
  try {
    out = JSON.parse(await inner.evaluate(`(() => {
      const f = document.querySelector('iframe');
      const d = f && (f.contentDocument || (f.contentWindow && f.contentWindow.document));
      if (!d || !d.querySelector('h1')) { return JSON.stringify({ rendered: false }); }
      const w = d.defaultView, cs = e => w.getComputedStyle(e);
      const R = e => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right)]; };
      // الترتيبُ **البصريّ**: تُقرأ المحارفُ بمواضعها لا بترتيبها في DOM.
      const visual = (el) => {
        const walk = (n, o) => { for (const x of n.childNodes) { x.nodeType === 3 ? o.push(x) : walk(x, o); } return o; };
        const r = d.createRange(), ch = [];
        for (const t of walk(el, [])) {
          for (let i = 0; i < t.length; i++) {
            r.setStart(t, i); r.setEnd(t, i + 1);
            const b = r.getBoundingClientRect();
            if (b.width || b.height) { ch.push([b.left, t.data[i]]); }
          }
        }
        ch.sort((a, b) => a[0] - b[0]);
        return { nass: ch.map(x => x[1]).join(''), mada: ch.length ? [Math.round(ch[0][0]), Math.round(ch[ch.length - 1][0])] : null };
      };
      const th = d.querySelector('th'), tbl = d.querySelector('table');
      const ol = d.querySelector('ol'), bq = d.querySelector('blockquote'), pre = d.querySelector('pre');
      const code = [...d.querySelectorAll('code')].filter(e => e.textContent.trim() === '/code-review')[0];
      const link = [...d.querySelectorAll('a')].filter(e => e.textContent.charAt(0) === '@')[0];
      const preText = pre ? visual(pre.querySelector('code') || pre) : null;
      return JSON.stringify({
        rendered: true,
        dir: d.documentElement.getAttribute('dir'),
        lang: d.documentElement.getAttribute('lang'),
        // عنوانُ الجدول: المحاذاةُ منطقيّةٌ، والخانةُ الأولى في الطرف اليمينيّ من الجدول.
        thAlign: th ? cs(th).textAlign : null,
        thBox: th ? R(th) : null,
        tableBox: tbl ? R(tbl) : null,
        olDir: ol ? cs(ol).direction : null,
        // شريطُ الاقتباس: صفرٌ على اليسار وعرضٌ على اليمين في مستندٍ يمينيّ.
        bqStart: bq ? cs(bq).borderRightWidth : null,
        bqEnd: bq ? cs(bq).borderLeftWidth : null,
        // كتلةُ الشيفرة: سطرٌ لاتينيٌّ يبدأ من حافّة الكتلة لا يُلصَق بالطرف المقابل.
        preBox: pre ? R(pre) : null,
        preText: preText,
        codeSrc: code ? code.textContent : null,
        codeVisual: code ? visual(code).nass : null,
        linkSrc: link ? link.textContent : null,
        linkVisual: link ? visual(link).nass : null
      });
    })()`));
  } finally { inner.close(); }

  // أغلقْ محرّرَ الملاحظات وأعِدْ العيّنةَ نشطةً: ما بعده يرث ما يجد.
  await key(cdp, 87, "KeyW", MOD.CTRL);
  await sleep(1500);
  await activateFixtureTab(cdp);
  await sleep(600);
  return { present: true, opened: true, ...out };
}

export async function revealLineEndRtl(cdp) {
  await bringToFront(cdp);
  await escape(cdp);
  const CURSOR = `(() => {
    const c = document.querySelector('.monaco-editor .cursors-layer .cursor');
    if (!c) return null;
    const r = c.getBoundingClientRect();
    return [Math.round(r.left), Math.round(r.top)];
  })()`;
  // انقر على صفّ **أعرضِ** سطرٍ مصيَّر — نهايتُه وحدَها تقع عند الصفر — **داخل صندوق المحتوى
  // لا عند حافّة السطر**: في RTL يجاور طرفُ السطر الأيمنُ المزرابَ وأرقامَ الأسطر، والنقرُ
  // هناك لا يحرّك المؤشّر (أوقعناه حيًّا: بقي «Ln 1, Col 1» بعد النقر، ومرّ الحارسُ على العمى).
  const pt = await cdp.evaluate(`(() => {
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const r = e.getBoundingClientRect(), a = r.width * r.height;
      if (a > area) { area = a; ed = e; }
    }
    if (!ed) return null;
    const box = ed.querySelector('.monaco-scrollable-element.editor-scrollable');
    if (!box) return null;
    const bb = box.getBoundingClientRect();
    let row = null, w = -1;
    for (const l of ed.querySelectorAll('.view-line')) {
      const s = l.firstElementChild;
      if (!s) continue;
      const b = s.getBoundingClientRect();
      if (b.width > w) { w = b.width; row = l.getBoundingClientRect(); }
    }
    if (!row || w < 200) return null;
    return { x: Math.round(bb.right - 30), y: Math.round(row.top + row.height / 2) };
  })()`);
  if (!pt) return { present: false };
  await click(cdp, pt.x, pt.y);
  await sleep(400);
  const beforeCursor = await cdp.evaluate(CURSOR);
  await key(cdp, ...KEY.END);
  await sleep(900);
  const measured = await cdp.evaluate(`(() => {
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const r = e.getBoundingClientRect(), a = r.width * r.height;
      if (a > area) { area = a; ed = e; }
    }
    if (!ed) return { present: false };
    const box = ed.querySelector('.monaco-scrollable-element.editor-scrollable');
    const cur = ed.querySelector('.cursors-layer .cursor');
    const lc = ed.querySelector('.lines-content');
    if (!box || !cur || !lc) return { present: false };
    const bb = box.getBoundingClientRect(), cb = cur.getBoundingClientRect();
    const before = ${JSON.stringify(beforeCursor)};
    return {
      present: true,
      rtl: ed.className.includes('text-direction-rtl'),
      cursor: [Math.round(cb.left), Math.round(cb.right)],
      viewport: [Math.round(bb.left), Math.round(bb.right)],
      scrollLeft: Math.round(-(parseFloat(lc.style.left) || 0)),
      // **شاهدُ وصولِ الإدخال**: بلا حركةِ مؤشّرٍ لم يقع كشفٌ أصلًا، فالحكمُ تخطٍّ لا نجاح.
      moved: !before || Math.abs(before[0] - Math.round(cb.left)) > 1 || Math.abs(before[1] - Math.round(cb.top)) > 1,
      inside: cb.left >= bb.left - 2 && cb.right <= bb.right + 2,
    };
  })()`);
  // **أعِد المؤشّرَ إلى بداية السطر.** `End` يترك النافذةَ عند الطرف الفارغ وقد ملكها الكشف،
  // فمِجَسُّ المرساة بعده كان سيقرأ موضعًا مملوكًا ويُبلِّغ فشلًا لا يخصّه. `Home` يكشف بدايةَ
  // السطر ⇒ تعود النافذةُ إلى الحافّة اليمنى، فلا يرث ما بعده حالةً صنعناها نحن.
  await key(cdp, 36, "Home");
  await sleep(700);
  return measured;
}

export async function findWidget(cdp, clickX = 700, clickY = 60) {
  await bringToFront(cdp);
  await escape(cdp);
  const pt = await cdp.evaluate(`(() => {
    let best = null, area = -1;
    for (const e of document.querySelectorAll(".monaco-editor .view-lines")) {
      const b = e.getBoundingClientRect(), a = b.width * b.height;
      if (a > area) { area = a; best = b; }
    }
    if (!best || best.height < 8) return null;
    return { x: Math.round(best.left + best.width / 2),
             y: Math.round(best.top + Math.min(12, best.height / 2)) };
  })()`);
  await click(cdp, pt ? pt.x : clickX, pt ? pt.y : clickY);
  await key(cdp, ...KEY.F, MOD.CTRL);
  await sleep(600);
  return cdp.evaluate(`(() => {
    const f = document.querySelector('.monaco-editor .find-widget');
    if (!f) return { visible: false };
    const r = f.getBoundingClientRect();
    // المحرّر **المرئيّ** (الأكبر مساحةً): مع أكثر من تبويب توجد نسخٌ مخفيّة بمقاس صفر،
    // فتصير عتبة «قرب الحافّة اليسرى» صفرًا ويفشل التأكيد مهما كان الموضع صحيحًا.
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const b = e.getBoundingClientRect(), a = b.width * b.height;
      if (a > area) { area = a; ed = b; }
    }
    if (!ed) return { visible: false };
    return { visible: true, left: Math.round(r.left), right: Math.round(r.right), editorWidth: Math.round(ed.width), editorLeft: Math.round(ed.left) };
  })()`);
}

// ───────────────────── مِجَسّات التصميم العربيّ (AR-03 وما بعده) ─────────────────────

// [AR-03] يقرأ مكدّسَي خطّ القشرة **كما حلّهما المتصفّح فعليًّا** + لغة المستند + منصّة القشرة.
// يثبت أنّ قاعدة `:lang(ar)` تغلب قاعدة المنبع حيًّا (لا استنتاجًا من التخصيص على الورق).
export async function chromeTypography(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench');
    if (!wb) return { present: false };
    const cs = getComputedStyle(wb);
    const plat = ['windows','mac','linux'].find(p => wb.classList.contains(p)) || null;
    return {
      present: true,
      lang: document.documentElement.lang || null,
      // مخبوز = بناء مشحون (رسائله عربيّة) ⇒ يُتوقَّع lang=ar. غير مخبوز = وضع تطوير
      // (نصّه إنجليزيّ) ⇒ lang=en صحيحٌ لا انحدار؛ الآليّة يبرهنها langRuleProof.
      baked: Array.isArray(globalThis._VSCODE_NLS_MESSAGES) && globalThis._VSCODE_NLS_MESSAGES.length > 0,
      dir: wb.getAttribute('dir'),
      platform: plat,
      // قيم المتغيّرات المخصّصة بعد التتالي (المصدر الحقيقيّ لِما يُرسَم به).
      monacoFont: cs.getPropertyValue('--monaco-font').trim(),
      monospaceFont: cs.getPropertyValue('--monaco-monospace-font').trim(),
      // الوجه المستعمَل فعلًا للقشرة (قد يدوسه إعداد المستخدم عبر --vscode-workbench-font-family).
      usedFontFamily: cs.fontFamily,
      fontSizePx: parseFloat(cs.fontSize),
      lineHeightPx: cs.lineHeight === 'normal' ? null : parseFloat(cs.lineHeight),
    };
  })()`);
}

// [بند مراجعة التجربة] قياس اقتطاع التشكيل: هل صندوق حبر العربيّة المُشكَّلة يتجاوز صندوق السطر؟
// يقيس بـCanvas TextMetrics (actualBoundingBoxAscent/Descent) بخطّ القشرة وقياسها الفعليَّين —
// رقمٌ حاسم بدل حدس. يقارن حبر العربيّة المُشكَّلة بحبر اللاتينيّة وبارتفاع السطر المتاح.
export async function arabicInkMetrics(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench');
    if (!wb) return { present: false };
    const cs = getComputedStyle(wb);
    const size = parseFloat(cs.fontSize);
    const lh = cs.lineHeight === 'normal' ? size * 1.4 : parseFloat(cs.lineHeight);
    const ctx = document.createElement('canvas').getContext('2d');
    ctx.font = size + 'px ' + cs.fontFamily;
    const ink = s => {
      const m = ctx.measureText(s);
      return {
        ascent: +(m.actualBoundingBoxAscent || 0).toFixed(2),
        descent: +(m.actualBoundingBoxDescent || 0).toFixed(2),
        height: +((m.actualBoundingBoxAscent || 0) + (m.actualBoundingBoxDescent || 0)).toFixed(2),
      };
    };
    // عيّنات من نصوص المشروع الحقيقيّة: مُشكَّلة بكثافة (شدّة+كسرة+فتحة) مقابل مجرّدة مقابل لاتينيّة.
    const tashkeel = ink('مِصباحٌ مُرقَّعٌ الافتتاحيّة لِلمِحرابِ');
    const plain    = ink('مصباح مرقع الافتتاحية للمحراب');
    const latin    = ink('Editing evolved Mihrab gjpqy');
    return {
      present: true, fontSizePx: size, lineHeightPx: +lh.toFixed(2),
      tashkeel, plain, latin,
      // النسبة الحاسمة: حبر المُشكَّلة ÷ ارتفاع السطر. >1 ⇒ اقتطاع مؤكَّد حيث overflow:hidden.
      tashkeelRatio: +(tashkeel.height / lh).toFixed(3),
      latinRatio: +(latin.height / lh).toFixed(3),
      // كم يزيد التشكيل على المجرّدة (تكلفة التشكيل وحدها).
      tashkeelExtraPx: +(tashkeel.height - plain.height).toFixed(2),
    };
  })()`);
}

// [القاعدة 19] الزخرفة النجميّة: حاضرة، خافتة، ومحجوبة سفليًّا فلا تنزّ فوق البطاقات.
export async function welcomePattern(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const p = document.querySelector('.gettingStartedCategoriesContainer .header .mihrab-welcome-pattern');
    const h = document.querySelector('.gettingStartedCategoriesContainer .header');
    if (!p || !h) return { present: false };
    const cs = getComputedStyle(p);
    const pr = p.getBoundingClientRect(), hr = h.getBoundingClientRect();
    return {
      present: true,
      opacity: parseFloat(cs.opacity),
      // مضاعفة الشرطة مقصودة: هذا نصّ داخل قالب JS، فالشرطة المفردة تنهار قبل التقييم
      // وينكسر التعبير النمطيّ (SyntaxError يظهر في CDP كـ«Uncaught» بلا تفصيل).
      // أُمسِك حيًّا لا بالمراجعة الساكنة. ولا تضع علامة قالب داخل هذا القالب.
      hasTile: /data:image\\/svg/.test(cs.backgroundImage),
      hasMask: !!(cs.maskImage && cs.maskImage !== 'none') || !!(cs.webkitMaskImage && cs.webkitMaskImage !== 'none'),
      // الأثر التخطيطيّ يجب أن يكون صفرًا (ارتفاع + هامش سالب مساوٍ) — نقيسه بموضع الشقيق التالي.
      patternBottom: Math.round(pr.bottom), headerBottom: Math.round(hr.bottom),
      bleedPx: Math.round(pr.bottom - hr.bottom),
    };
  })()`);
}

/**
 * [القاعدة 32] محاذاة الجولة — يفتح جولة محراب ويقيس **موضع** النصّ لا ترتيبه.
 *
 * لماذا مِجَسّ منفصل عن مسح bidi: المسحُ يسأل عن ترتيب المحارف داخل الفقرة، وهذا السطح
 * كان يمرّ فيه نظيفًا وهو **ملصَقٌ بالحافّة اليسرى** — `direction: rtl` صحيحة و
 * `text-align: left` من المنبع تغلبها. فالسؤال هنا سؤالُ محاذاة: هل تشترك أوراقُ النصّ
 * في حافّةٍ **يمنى** واحدة (فقرةٌ تبدأ من اليمين)، أم في حافّةٍ يسرى (العطب)؟
 *
 * نقيس بالأثر لا بقراءة `text-align`: نجمع صناديقَ أوراق النصّ متعدّدةِ الأطوال داخل
 * قائمة الخطوات، فإن تطابقت أطرافُها اليمنى وتباينت اليسرى ⇒ محاذاةُ يمين. والعكس عطب.
 * سطرٌ واحد لا يُثبت شيئًا (طرفاه يتطابقان مع نفسه) فنشترط تباينًا حقيقيًّا في الأطوال.
 *
 * يُعيد الصفحة إلى قائمة الفئات بعده (‏`prev-button`) كي لا يترك السطحَ مبدَّلًا لمن بعده.
 */
export async function walkthroughAlign(cdp) {
  await bringToFront(cdp);
  const opened = await cdp.evaluate(`(() => {
    if (document.querySelector('.gettingStartedSlideDetails .step-list-container')) return 1;
    for (const b of document.querySelectorAll('.gettingStartedContainer button.getting-started-category')) {
      if ((b.textContent || '').includes('محراب')) { b.click(); return 1; }
    }
    return 0;
  })()`);
  if (!opened) return { present: false };
  await sleep(1200);
  const r = await cdp.evaluate(`(() => {
    const list = document.querySelector('.gettingStartedSlideDetails .step-list-container');
    if (!list) return { present: false };
    const leaves = [];
    for (const n of list.querySelectorAll('*')) {
      if (![...n.childNodes].some(x => x.nodeType === 3 && x.textContent.trim())) continue;
      const b = n.getBoundingClientRect();
      if (b.width < 8 || b.height < 4) continue;
      if (getComputedStyle(n).textAlign === 'center') continue; // أزرارٌ مُتمركِزة عمدًا
      leaves.push({ l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width) });
    }
    if (leaves.length < 2) return { present: true, leaves: leaves.length };
    const uniq = a => [...new Set(a)];
    return {
      present: true, leaves: leaves.length,
      rights: uniq(leaves.map(x => x.r)).length,
      lefts: uniq(leaves.map(x => x.l)).length,
      widths: uniq(leaves.map(x => x.w)).length,
    };
  })()`);
  await cdp.evaluate(`(() => { const b = document.querySelector('.gettingStartedContainer .prev-button'); if (b) b.click(); return 1; })()`);
  await sleep(600);
  return r;
}

/**
 * [AR-03] إثبات **آليّة** قاعدة `:lang(ar)` مستقلًّا عن حلّ NLS.
 *
 * لماذا لزم مِجَسّ خاصّ: في وضع التطوير لا تُخبَز الرسائل ⇒ `<html lang>` يبقى `en` بحقّ
 * (نصّ التطوير إنجليزيّ فعلًا)، فلا تُطابَق القاعدة ولا يمكن قياسها مباشرةً — بينما في
 * البناء المشحون تُطابَق. فبدل تخطّي الفحص، **نقود** السمة حيًّا: نقرأ المكدّس عند `en`،
 * نضبط `lang=ar`، نقرأ ثانيةً، ثمّ **نُعيد القيمة الأصليّة** (لا نترك المستند مُلوَّثًا).
 * تبدُّل المكدّس بين القراءتين = برهانٌ حيّ أنّ القاعدة تغلب قاعدة المنبع فعلًا.
 */
export async function langRuleProof(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench');
    const html = document.documentElement;
    if (!wb) return { present: false };
    const read = () => {
      const cs = getComputedStyle(wb);
      return { font: cs.getPropertyValue('--monaco-font').trim(),
               mono: cs.getPropertyValue('--monaco-monospace-font').trim() };
    };
    const original = html.getAttribute('lang');
    try {
      // **البرهان ثنائيّ الاتّجاه — لا يفترض حالةً ابتدائيّة.** كان يضبط lang=ar ويتوقّع
      // تبدّلًا؛ وهذا يصحّ في وضع التطوير (يبدأ من en) ويسقط زورًا على البناء المشحون
      // حيث lang=ar **أصلًا** فلا يتبدّل شيء. فنقيس الطرفين: نضبط لغةً غير عربيّة
      // (‎'en'‎) ثمّ العربيّة، ونطالب باختلافهما. صالح مهما كانت نقطة البدء.
      html.setAttribute('lang', 'en');
      // قراءة متزامنة بعد التبديل: تغيير السمة يُبطِل مطابقة المحدِّدات فورًا،
      // وgetComputedStyle يفرض إعادة حساب الأنماط — لا حاجة لانتظار إطار.
      const before = read();
      html.setAttribute('lang', 'ar');
      const after = read();
      return { present: true, originalLang: original, before, after,
               changed: before.font !== after.font || before.mono !== after.mono };
    } finally {
      if (original === null) html.removeAttribute('lang'); else html.setAttribute('lang', original);
    }
  })()`);
}

/**
 * [القاعدة 21] اتّجاه التسميات المحايدة: التسميات المستهدَفة يجب أن تكون `plaintext` حيًّا.
 * تُفحَص المحدِّدات التي **رُصد عطبها بالقياس** لا كلّ ما في الورقة؛ الغائب منها يُبلَّغ
 * تخطّيًا (‏فتات المسار مثلًا تظهر فقط مع ملفّ مفتوح) لا فشلًا.
 */
export async function bidiLabels(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const SELECTORS = [
      '.monaco-icon-label .label-name',
      '.monaco-breadcrumbs .monaco-icon-label',
      '.gettingStartedContainer .button-link > span',
      '.gettingStartedContainer .path.detail',
    ];
    const found = [], missing = [], wrong = [];
    for (const sel of SELECTORS) {
      const e = document.querySelector(sel);
      if (!e) { missing.push(sel); continue; }
      const b = getComputedStyle(e).unicodeBidi;
      (b === 'plaintext' ? found : wrong).push(sel + '=' + b);
    }
    return { checked: SELECTORS.length, found, missing, wrong };
  })()`);
}

/**
 * [VA-03] ترتيبُ التركيز في تخطيطٍ معكوس — **يتبع DOM لا البصر**.
 *
 * قلبنا التخطيطَ بوسائلَ مختلفة: منها ما يقلب **الترتيبَ المنطقيّ** (`direction: rtl`)
 * ومنها ما يقلب **الشكلَ وحدَه** (`row-reverse`، `float: right`، `scaleX(-1)`،
 * ‏`setLeft/setRight` في الرُقَع). فحيثما كان القلبُ بصريًّا محضًا، **يقفز التركيزُ قفزاتٍ
 * لا يفسّرها البصر** — ومَن يقود بلوحة المفاتيح يتنقّل بين عناصرَ متباعدةٍ على الشاشة بلا
 * منطقٍ يراه.
 *
 * والحوارُ المشروط أخطرُ مواضعه: لحظةُ «احفظ/لا تحفظ/إلغاء» يقودها كثيرون بلوحة المفاتيح
 * **تحت ضغط**، وقد قِسنا أنّ الأزرارَ مقلوبةٌ بصريًّا.
 *
 * يقيس بـ`Tab` فعليًّا (لا بقراءة `tabindex`) ويسجّل الإحداثيَّ الأفقيَّ لكلّ توقّف.
 * @param {string} container محدِّدُ الحاوية المفحوصة.
 * @param {number} steps عددُ ضغطات `Tab`.
 */
export async function focusOrder(cdp, container, steps = 8) {
  await bringToFront(cdp);
  return cdp.evaluate(`(async () => {
    const root = document.querySelector(${JSON.stringify(container)});
    if (!root) return { present: false };
    // العناصرُ القابلةُ للتركيز **بترتيب DOM** — وهو ترتيبُ Tab ما لم يُدَس بـtabindex موجب.
    const SEL = 'a[href],button:not([disabled]),input:not([disabled]),select,textarea,' +
                '[tabindex]:not([tabindex="-1"])';
    const focusables = [...root.querySelectorAll(SEL)].filter((e) => {
      const r = e.getBoundingClientRect();
      const cs = getComputedStyle(e);
      return r.width > 1 && r.height > 1 && cs.visibility !== 'hidden' && cs.display !== 'none';
    });
    const stops = [];
    for (const e of focusables.slice(0, ${steps})) {
      const r = e.getBoundingClientRect();
      stops.push({
        x: Math.round(r.left + r.width / 2),
        y: Math.round(r.top + r.height / 2),
        label: (e.getAttribute('aria-label') || e.textContent || e.className || '').trim().slice(0, 40),
      });
    }
    // نفحص كلَّ **صفٍّ** على حدة: التنقّلُ بين الصفوف عموديٌّ لا يعنينا، والقفزةُ المُربِكة
    // هي التي تقع **داخل الصفّ الواحد** فتذهب يسارًا في تخطيطٍ يُقرأ يمينًا.
    const rows = new Map();
    for (const s of stops) {
      const key = Math.round(s.y / 12);
      if (!rows.has(key)) rows.set(key, []);
      rows.get(key).push(s);
    }
    const violations = [];
    for (const [, row] of rows) {
      for (let i = 1; i < row.length; i++) {
        if (row[i].x > row[i - 1].x) {
          violations.push(row[i - 1].label + ' (x=' + row[i - 1].x + ') ⇐ ' +
                          row[i].label + ' (x=' + row[i].x + ')');
        }
      }
    }
    return { present: true, count: stops.length, rows: rows.size, violations, stops };
  })()`);
}

/**
 * [TY-02] حبرُ العربيّة داخل سطر **المحرّر** — لا سطرِ القشرة.
 *
 * ‏`arabicInkMetrics` أعلاه يقيس `.monaco-workbench`: خطُّها خطُّ الواجهة وارتفاعُ سطرها
 * مثبَّتٌ منبعيًّا (`style.css`) — و**`editor.lineHeight` لا يمسّه إطلاقًا**. فرسالةُ فشلٍ
 * تُحيل إلى `editor.lineHeight` بناءً على ذلك القياس تُرسِل المطوّرَ إلى مقبضٍ لا يحرّك ما
 * قِيس. وهذا المِجَسُّ يسدّ الفجوة: يقيس `.view-line` حيث يسري الإعدادُ فعلًا.
 *
 * ويقيس معه **أحاديّةَ العرض حيًّا** (`م`/`ص`/`ا` مقابل `M`): إن تفاوتت فقد سقط الوجهُ
 * المحزوم ولا مسطرةَ صادقةً بعد ذلك — وهو نظيرُ TY-03 من جهة الحارس لا جهة المستخدم.
 */
export async function editorInkMetrics(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    // ⚠️ **الأكبرُ مساحةً لا الأوّلُ في DOM — والدرسُ مدفوعٌ في editorGeometry أعلاه.**
    // ⚠️ لا شَولةً مائلةً في هذه الكتلة: هي داخل قالبٍ نصّيّ (الدرسُ المدوَّن في الماسح).
    // كان هذا المِجَسُّ يأخذ أوّلَ ‎.view-line‎ في المستند. وما دام جزءُ المصادر مغلقًا فهي
    // سطرُ المحرّر؛ فإن فُتح الجزءُ (وقد صار يُفتَح: مِجَسُّ ‎SC-01‎ يفتحه) دخل **سطرُ صندوق
    // رسالة الالتزام** ترتيبَ DOM، وهو محرّرُ Monaco كامل بخطٍّ وارتفاعِ سطرٍ **مختلفَين**
    // (‏قائمةُ سماحٍ مغلقة، scmInput.ts:310). فكان TY-02 وTY-03 يقيسان الصندوقَ ويظنّان
    // أنّهما يقيسان المحرّر — انحدارٌ صامتٌ يُبلِّغ رقمًا صحيحًا عن السطح الخطأ.
    // نستثني ‎.scm-view‎ صراحةً ثمّ نأخذ الأكبرَ مساحة.
    let line = null, area = -1;
    for (const ed of document.querySelectorAll('.monaco-editor')) {
      if (ed.closest('.scm-view')) continue;
      const r = ed.getBoundingClientRect();
      const a = r.width * r.height;
      if (a <= area) continue;
      const l = ed.querySelector('.view-line');
      if (!l) continue;
      area = a; line = l;
    }
    if (!line) return { present: false };
    const cs = getComputedStyle(line);
    const size = parseFloat(cs.fontSize);
    const lh = cs.lineHeight === 'normal' ? size * 1.35 : parseFloat(cs.lineHeight);
    const ctx = document.createElement('canvas').getContext('2d');
    ctx.font = size + 'px ' + cs.fontFamily;
    const ink = (s) => {
      const m = ctx.measureText(s);
      return +(((m.actualBoundingBoxAscent || 0) + (m.actualBoundingBoxDescent || 0))).toFixed(2);
    };
    // الطرفان الموثَّقان في الاشتقاق: الألفُ بهمزةٍ فوق (أعلى حبرٍ عربيّ) وتنوينُ الكسر
    // (أدناه). العيّنةُ السابقة لم تحوِ أيًّا منهما، فكانت تقيس حالةً أرخى من الحدّيّة.
    const extremes = ink('أٌإٍآً');
    const tashkeel = ink('مِصباحٌ مُرقَّعٌ الافتتاحيّة لِلمِحرابِ');
    const plain = ink('مصباح مرقع الافتتاحية للمحراب');
    // عربيّةُ الكود بلا تشكيل **بطرفَيها**: قمّةُ همزة «أ» وذيلُ «ع» وهمزةُ «إ» — أرضيّةُ
    // جذر الكود (‏plainInkEm). العيّنةُ أعلاه بلا همزةٍ فوق، فأرخى منها بثلاثة بكسلات.
    const plainHamza = ink('أرجع إجمالي آخر ؤ ئ');
    // ‏data-mode-id على **حاوية** المحرّر لا على ‎.monaco-editor‎ (codeEditorWidget.ts:1759).
    const host = line.closest('[data-mode-id]');
    const modeId = host ? host.getAttribute('data-mode-id') : null;
    const latin = ink('Editing evolved Mihrab gjpqy');
    const w = (s) => +ctx.measureText(s).width.toFixed(3);
    const widths = { M: w('M'), ا: w('ا'), م: w('م'), ص: w('ص') };
    const vals = Object.values(widths);
    const spread = +((Math.max(...vals) - Math.min(...vals)) / Math.max(...vals)).toFixed(4);
    return {
      present: true, fontFamily: cs.fontFamily, fontSizePx: size,
      lineHeightPx: +lh.toFixed(2), lineHeightEm: +(lh / size).toFixed(3),
      extremes, tashkeel, plain, plainHamza, latin, modeId,
      extremesRatio: +(extremes / lh).toFixed(3),
      plainHamzaRatio: +(plainHamza / lh).toFixed(3),
      tashkeelRatio: +(tashkeel / lh).toFixed(3),
      tashkeelExtraPx: +(tashkeel - plain).toFixed(2),
      widths, monoSpread: spread,
    };
  })()`);
}

/**
 * [TY-07] مسحُ مزجٍ **عامّ** بدل مطاردة الأسطح سطحًا سطحًا.
 *
 * القواعد ٢١ و٢٤–٣١ تعالج المزجَ ثنائيَّ الاتّجاه بنحوِ ثلاثين محدِّدًا مكتوبًا **يدويًّا**،
 * وكلُّ سطحٍ جديدٍ في المنبع = قاعدةٌ جديدةٌ تُكتشَف بالعين. والجردُ سجّل أنّ هذه المطاردةَ
 * **لا تنتهي**: تنتهي دورةٌ وتبدأ أخرى مع كلّ مزامنةِ منبع، والمستخدمُ هو من يكتشف الباقي
 * (القاعدة ٣٢ وُلِدت من عطبٍ نجا من ثلاثين توكيدًا).
 *
 * فهذا يقلب العلاقةَ من «اكتشِف ثمّ عالِج» إلى «امنع الانحدارَ ابتداءً»: يمسح **كلَّ** عقدةٍ
 * نصّيّةٍ مرئيّةٍ في القشرة، ويبلّغ عن كلّ نصٍّ **يبدأ بمحرفٍ لاتينيٍّ قويٍّ داخل حاويةٍ
 * اتّجاهُها RTL ولا يحمل عزلًا فعّالًا**.
 *
 * **قياسٌ بالأثر لا بقراءة الأنماط:** جردُنا سجّل بنفسه أنّه «لا يُصدَّق `getComputedStyle`
 * في هذا الباب» — فالفحصُ الحاسمُ هنا `Range.getBoundingClientRect()` على أوّل محرفٍ وآخره.
 *
 * **واتّجاهُ الحكم مشتقٌّ من UAX #9 لا من الحدس** (وقد انقلب مرّةً في أوّل صياغةٍ لهذا
 * المِجَسّ، فكان يُرسِب السليمَ ويُنجِح المكسور — وهو أسوأُ ما يصيب حارسًا):
 *   • النصُّ اللاتينيُّ **قويُّ الاتّجاه**، فيُعرَض من اليسار إلى اليمين مهما كانت الحاوية.
 *     فالسليمُ أن يقع أوّلُ محرفٍ **يسارَ** آخره: `ra.left < rb.left`.
 *   • أمّا حين تبتلع الفقرةُ RTL محايدَه الأخير — «‏`Foo)`» مثلًا — فمستوياتُ UAX #9
 *     ‏`[2,2,2,1]` تُعيد الترتيبَ إلى «‏`)Foo`»، فيقع القوسُ يسارَ الحرف الأوّل ⇒ ينعكس
 *     الشرط. وهو المثالُ العالميُّ نفسُه: «‏`Hello!`» في فقرةٍ عربيّةٍ يظهر «‏`!Hello`».
 * ‏`unicode-bidi` يُقرأ للتشخيص لا للحكم.
 */
export async function bidiSweep(cdp, limit = 40, maxNodes = 20000) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const wb = document.querySelector('.monaco-workbench');
    if (!wb) return { present: false };
    // **حدٌّ معلَن:** createTreeWalker يمشي في شجرة الوثيقة الضوئيّة ولا ينزل إلى
    // ‏Shadow DOM (تستعمله القوائمُ السياقيّة) ولا يعبر iframe/webview. فهذا مسحٌ عامٌّ
    // للقشرة لا للتطبيق كلِّه — وقصورُه معروفٌ لا مُدَّعًى خلافُه.
    // نستثني منطقةَ الشيفرة: اتّجاهُ المحرّر شأنٌ مستقلٌّ يحرسه AR/DR، ونصُّه محتوى المستخدم.
    const SKIP = ['.monaco-editor', '.xterm', 'script', 'style', '.mihrab-welcome-pattern'];
    // نصٌّ يبدأ بلاتينيٍّ قويّ **وينتهي بمحايدٍ أو رقم** — وهو تحديدًا ما تقفز أطرافُه.
    const LATIN_START = /^[A-Za-z]/;
    const NEUTRAL_END = /[)\\]}>.,:;!?%+\\-\\/\\\\|'"\`\\d]$/;
    const walker = document.createTreeWalker(wb, NodeFilter.SHOW_TEXT);
    const flagged = [], checked = [];
    let scanned = 0, visited = 0, truncated = false;
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      // سقفٌ على **العقد المزارة** لا على المُبلَّغ عنها وحدَه: بلا هذا يمشي المسحُ على
      // كلّ عقدةٍ في القشرة حين تكون النتيجةُ خضراء — وهو أشيعُ الحالات.
      if (++visited > ${maxNodes}) { truncated = true; break; }
      const raw = n.nodeValue || '';
      const t = raw.trim();
      if (t.length < 3 || !LATIN_START.test(t) || !NEUTRAL_END.test(t)) continue;
      const el = n.parentElement;
      if (!el || !el.isConnected) continue;
      if (SKIP.some((s) => el.closest(s))) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;           // غيرُ مرئيّ
      const cs = getComputedStyle(el);
      if (cs.direction !== 'rtl') continue;                 // حاويةٌ LTR ⇒ لا مشكلةَ أصلًا
      if (cs.visibility === 'hidden' || cs.opacity === '0') continue;
      scanned++;
      // **القياسُ الحاسم:** موضعُ أوّل محرفٍ مقابلَ آخرِه داخل عقدة النصّ نفسِها.
      // الإزاحاتُ تُحسَب من النصّ **الخام** لا المشذَّب: فراغٌ بادئٌ عرضُه صفرٌ يُسقِط
      // القياسَ صامتًا، وفراغٌ من الطرفين يقيس محارفَ داخليّةً فيحكم عشوائيًّا.
      const off = raw.indexOf(t);
      let verdict = null;
      try {
        const a = document.createRange(); a.setStart(n, off); a.setEnd(n, off + 1);
        const b = document.createRange();
        b.setStart(n, off + t.length - 1); b.setEnd(n, off + t.length);
        const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
        // التفافٌ سطريّ ⇒ الطرفان على سطرين ومقارنةُ الأفقيّ بلا معنًى ⇒ لا حكم.
        if (ra.width > 0 && rb.width > 0 && Math.abs(ra.top - rb.top) <= 1) {
          // اللاتينيُّ قويُّ الاتّجاه: السليمُ أن يقع أوّلُه **يسارَ** آخره (انظر الترويسة).
          verdict = ra.left < rb.left;
        }
      } catch (e) { /* مدًى يتعذّر قياسُه ⇒ لا حكم */ }
      if (verdict === null) continue;
      const entry = { text: t.slice(0, 60), selector: el.className || el.tagName,
                      bidi: cs.unicodeBidi, ok: verdict };
      checked.push(entry);
      if (!verdict && flagged.length < ${limit}) flagged.push(entry);
    }
    return { present: true, scanned, visited, truncated,
             checked: checked.length, flaggedTotal: checked.filter((c) => !c.ok).length, flagged };
  })()`);
}

/**
 * [VA-02] حارسُ لغةِ المستند ودورِ الاتّجاه — **دائمٌ لا برهانُ آليّةٍ عابر**.
 *
 * وثيقتُنا تسجّل العطبَ بوضوح: خبزُ العربيّة يتجاوز حلَّ اللغة، فيبقى
 * `configuration.nls.language` غيرَ معرَّفٍ ويكتب `setupNLS` ‏`lang="en"` — واجهةٌ عربيّةٌ
 * كاملةٌ ومستندٌ يقول إنّه إنجليزيّ. والمهمُّ في القصّة أنّ المحدِّدَ `:lang(ar)` **مات
 * صامتًا فعلًا**، واجتاز حارسَي L0 وL2، ولم يكشفه إلّا قياسٌ حيّ.
 *
 * وثلاثةُ أشياءَ تنكسر معًا حين تسقط السمة: نطقُ قارئات الشاشة (WCAG 3.1.1)، و**كلُّ
 * طباعتنا العربيّة** — لأنّ القاعدة ٢٠ كلَّها معلَّقةٌ بـ`:lang(ar)` — وتلميحُ محرّك تشكيل
 * النصّ. أي أنّ سمةً واحدةً تحمل الوصولَ والخطَّ العربيَّ معًا، وقد سقطت مرّةً بلا صوت.
 *
 * ولذلك **لا يكفي أن تكون القاعدةُ مكتوبةً**: نطالب بعرضِ خطٍّ **مقيسٍ فعلًا** يثبت أنّها
 * طُبِّقت. ونقيس معها الأسطحَ الفرعيّة (`iframe`/`webview`) التي تحمل نصًّا عربيًّا.
 */
export async function documentLangDir(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const html = document.documentElement;
    const wb = document.querySelector('.monaco-workbench');
    if (!wb) return { present: false };
    const cs = getComputedStyle(wb);
    // برهانُ **التطبيق** لا الكتابة: قياسُ عرضِ نصٍّ عربيٍّ بالوجه الجاري. لو مات
    // محدِّدُ اللغة لتغيّر المكدّسُ فتغيّر العرضُ — وهو ما لا يراه فحصٌ نصّيّ.
    // (بلا شواهدَ خلفيّةٍ في هذا التعليق: نحن داخل قالبٍ نصّيّ، والشاهدةُ تُنهيه.)
    let arabicWidth = null, charWidths = null, charSpread = null;
    try {
      const ctx = document.createElement('canvas').getContext('2d');
      ctx.font = cs.fontSize + ' ' + cs.getPropertyValue('--monaco-monospace-font').trim();
      arabicWidth = +ctx.measureText('نصاب_الفضة').width.toFixed(2);
      // **البرهانُ الحاسم:** أحاديّةُ العرض للعربيّة. لو مات محدِّدُ اللغة وسقط المكدّسُ إلى
      // خطّ نظامٍ متناسب لتفاوتت هذه الأربعة — وهو ما لا يراه فحصٌ نصّيٌّ على اسم المكدّس.
      const w = { M: +ctx.measureText('M').width.toFixed(3),
                  a: +ctx.measureText('ا').width.toFixed(3),
                  m: +ctx.measureText('م').width.toFixed(3),
                  s: +ctx.measureText('ص').width.toFixed(3) };
      const v = Object.values(w);
      charWidths = w;
      charSpread = +((Math.max(...v) - Math.min(...v)) / Math.max(...v)).toFixed(4);
    } catch (e) { /* بلا canvas ⇒ لا برهانَ عرض */ }
    return {
      present: true,
      lang: html.lang || null,
      dir: html.getAttribute('dir'),
      workbenchDir: wb.getAttribute('dir'),
      baked: Array.isArray(globalThis._VSCODE_NLS_MESSAGES) && globalThis._VSCODE_NLS_MESSAGES.length > 0,
      monospaceFont: cs.getPropertyValue('--monaco-monospace-font').trim(),
      arabicWidth, charWidths, charSpread,
    };
  })()`);
}

/**
 * [القاعدة 22] الرموز الاتّجاهيّة: تُقاس **بالأثر لا بالإعلان**.
 *   • مثلّث الشجرة: نقارن مربّع الرمز عند عمقين ⇒ يجب أن **يتدرّج** مع العمق (كان مثبَّتًا).
 *   • أدلّة التشجير: يجب أن تُرسى على جهة الصفوف نفسها لا الحافّة المقابلة.
 *   • الأسهم المخصَّصة: `transform` معكوس على `::before`.
 * الغائب عن الشاشة (لوحة بحث مغلقة مثلًا) يُبلَّغ **تخطّيًا** لا فشلًا.
 */
export async function directionalGlyphs(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    const rows = [...document.querySelectorAll('.monaco-list-row .monaco-tl-twistie')];
    // مربّع الرمز المرئيّ بعد scaleX(-1): انعكاس صندوق المحتوى حول مركز الصندوق.
    const glyph = el => {
      const b = el.getBoundingClientRect(), cs = getComputedStyle(el);
      const cx = (b.left + b.right) / 2;
      const cl = b.left + parseFloat(cs.paddingLeft), cr = b.right - parseFloat(cs.paddingRight);
      const flipped = cs.transform.startsWith('matrix(-1');
      return flipped ? [2 * cx - cr, 2 * cx - cl] : [cl, cr];
    };
    // عمقان مختلفان: نميّزهما بحشوة العمق التي يضبطها abstractTree.
    const byPad = new Map();
    for (const t of rows) {
      const p = parseFloat(getComputedStyle(t).paddingLeft);
      if (!byPad.has(p)) byPad.set(p, glyph(t));
    }
    const pads = [...byPad.keys()].sort((a, b) => a - b);
    let step = null;
    if (pads.length >= 2) {
      const [a, b] = [byPad.get(pads[0]), byPad.get(pads[1])];
      step = Math.round(a[0] - b[0]);   // في RTL يتدرّج الرمز **يسارًا** ⇒ فارق موجب
    }
    const row = document.querySelector('.monaco-list-row .monaco-tl-row');
    const ind = document.querySelector('.monaco-list-row .monaco-tl-indent');
    let indSide = null;
    if (row && ind) {
      const rb = row.getBoundingClientRect(), ib = ind.getBoundingClientRect();
      indSide = Math.round(rb.right - ib.right);   // قربُ الأدلّة من حافّة الصفّ اليمنى
    }
    // **العنصر المخفيّ لا يُقاس.** المتصفّح لا يُنشئ صندوق ‎::before‎ لعنصر ‎display:none‎،
    // فيعود ‎transform‎ بقيمته الابتدائيّة ‎none‎ مهما كانت القاعدة المطابِقة — وهو ما أوقعنا
    // في تقرير فشلٍ كاذب لـ‎suggest-more-info‎ (زرّ «مزيد» مخفيّ حتى يُركَّز الصفّ: 12 عقدة
    // بعرض ‎0px‎). فنعدّ المخفيّ **غائبًا** لا مكسورًا.
    const arrows = {};
    for (const c of ['breadcrumb-separator', 'view-pane-container-collapsed',
                     'search-hide-replace', 'suggest-more-info']) {
      const e = [...document.querySelectorAll('.codicon-' + c)]
        .find(x => { const b = x.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
      arrows[c] = e ? getComputedStyle(e, '::before').transform : null;
    }
    // زرّ «رجوع» في الجولة: صنفه عامّ فنستهدفه بحاويته (كما في الورقة).
    {
      const e = [...document.querySelectorAll('.prev-button > .codicon-chevron-left')]
        .find(x => { const b = x.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
      arrows['walkthrough-back'] = e ? getComputedStyle(e, '::before').transform : null;
    }
    return { depths: pads.length, step, indSide, arrows };
  })()`);
}

/**
 * **مسح bidi شامل** — يُبدِّل التخمين بالقياس. يمشي على كلّ **ورقة نصّ ظاهرة** في القشرة
 * ويُبلِّغ عن كلّ ما يجتمع فيه شرطان: (١) نصُّه **معرَّض** — إمّا مختلط قويّ الاتّجاهين
 * (عربيّ+لاتينيّ) وإمّا ذو محايدٍ طرفيّ (نقطة/قوس/شَرطة) بجوار محرف قويّ؛ (٢) و`unicode-bidi`
 * المحسوب عليه `normal` ⇒ يرث اتّجاه فقرة الحاوية RTL فتقفز محايداته.
 *
 * تُستثنى **مناطق LTR المقصودة**: المحرّر والطرفيّة والفروق — هذه نحميها LTR عمدًا
 * (القاعدتان 1 و2) فاتّجاه فقرتها صحيح أصلًا ولا يعنيها هذا المسح.
 *
 * المخرَج مُجمَّع بتوقيع صنفٍ لا بعنصر: نريد **محدِّدًا نكتبه في الورقة**، لا قائمة عقد.
 */
export async function bidiAudit(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    // نستثني مناطق LTR المقصودة، و‎.monaco-aria-container‎: حاوية إعلانات قارئ الشاشة —
    // لها صندوق غير صفريّ لكنّها غير مرئيّة، ونصُّها يُنطَق لا يُرسَم فلا معنى لاتّجاهه.
    const SKIP = '.monaco-editor, .terminal, .xterm, .monaco-diff-editor,' +
                 ' .part.editor > .content .editor-instance, .monaco-aria-container';
    const STRONG_RTL = /[\\u0590-\\u08FF\\uFB1D-\\uFDFF\\uFE70-\\uFEFF]/;
    const STRONG_LTR = /[A-Za-z\\u00C0-\\u024F]/;
    const NEUT_EDGE  = /^[\\s\\p{P}\\p{S}]+|[\\s\\p{P}\\p{S}]+$/u;
    const sig = e => {
      const parts = [];
      for (let n = e, i = 0; n && n !== document.body && i < 3; n = n.parentElement, i++) {
        const cls = (n.className || '').toString().trim().split(/\\s+/).filter(Boolean).slice(0, 2);
        parts.unshift(n.tagName.toLowerCase() + (cls.length ? '.' + cls.join('.') : ''));
      }
      return parts.join(' > ');
    };
    const groups = new Map();
    let scanned = 0, exposed = 0;
    for (const e of document.querySelectorAll('.monaco-workbench *')) {
      if (e.closest(SKIP)) continue;
      // ورقة نصّ: لا ابن عنصريّ يحمل نصًّا (النصّ كلّه لهذا العنصر مباشرةً أو لأبناء فارغين)
      if ([...e.children].some(c => (c.textContent || '').trim())) continue;
      const t = (e.textContent || '').trim();
      if (!t) continue;
      const r = e.getBoundingClientRect();
      if (!r.width || !r.height) continue;
      scanned++;
      const mixed = STRONG_RTL.test(t) && STRONG_LTR.test(t);
      const edge  = NEUT_EDGE.test(t) && (STRONG_RTL.test(t) || STRONG_LTR.test(t));
      if (!mixed && !edge) continue;
      exposed++;
      // **نصعد السلالة، لا نقرأ الورقة وحدها.** الخاصّيّة ‎unicode-bidi‎ ليست وراثيّة، لكنّ أثرها
      // كذلك: ‎plaintext‎ على ‎.label-name‎ يُنشئ فقرةً يشتقّ اتّجاهها من محتواها، فتنتفع
      // بها أبناؤها (‏‎.monaco-highlighted-label‎ مثلًا) وإن بقيت قيمتُهم ‎normal‎.
      // قراءة الورقة وحدها كانت تُبلِّغ ستّ عقدٍ سليمةٍ كأنّها مكسورة — أوقفناها بالقياس.
      let handled = false;
      for (let n = e; n && n !== document.body; n = n.parentElement) {
        if (getComputedStyle(n).unicodeBidi === 'plaintext') { handled = true; break; }
      }
      if (handled) continue;
      const k = sig(e);
      if (!groups.has(k)) groups.set(k, { sig: k, n: 0, mixed: 0, sample: t.slice(0, 48) });
      const g = groups.get(k); g.n++; if (mixed) g.mixed++;
    }
    return {
      scanned, exposed,
      atRisk: [...groups.values()].sort((a, b) => b.n - a.n).slice(0, 25),
    };
  })()`);
}

/**
 * ‏[AR-04] إبراز يونيكود: يجب ألّا يُبرَز حرفٌ واحد في نصٍّ عربيّ — **ولو كانت المساحة غير موثوقة**.
 *
 * الخلفيّة المقيسة: `editor.unicodeHighlight.nonBasicASCII` افتراضُه `inUntrustedWorkspace`
 * ويُبرِز كلّ محرف خارج ‎U+0020–U+007E‎، وأكثرُ محارف النصّ العربيّ كذلك. الإعفاء
 * مقصورٌ على نطاقات النصّ العربيّ (`[plaintext]` وأخواتها) في mihrab-shell، فهذا المِجَسّ يقيس **الأثر** لا الإعلان: عدد عُقَد
 * ‏`.unicode-highlight` في المحرّر النشط (الصنف من unicodeHighlighter.ts:561).
 *
 * يعيد كذلك حالة الثقة، فقياسٌ في مساحةٍ موثوقة لا يُثبت شيئًا (الإبراز مُعطَّل فيها أصلًا).
 */
export async function unicodeHighlight(cdp) {
  await bringToFront(cdp);
  return cdp.evaluate(`(() => {
    // المحرّر **المرئيّ** (الأكبر مساحةً): مع أكثر من تبويب توجد نسخٌ مخفيّة بلا أسطر،
    // فيُبلَّغ «لا سطر عربيّ» بينما العيّنة معروضة (مقيس).
    let ed = null, area = -1;
    for (const e of document.querySelectorAll('.monaco-editor')) {
      const r = e.getBoundingClientRect(), a = r.width * r.height;
      if (a > area) { area = a; ed = e; }
    }
    if (!ed) return { present: false };
    const marks = ed.querySelectorAll('.unicode-highlight').length;
    const arabic = [...ed.querySelectorAll('.view-line')]
      .some(l => /[\u0600-\u06FF]/.test(l.textContent || ''));
    // شارة الثقة في شريط الحالة تظهر فقط في المساحات المقيَّدة (workspace trust).
    const restricted = !!document.querySelector('.statusbar-item[id*="trust" i], .codicon-workspace-untrusted');
    return { present: true, marks, arabic, restricted };
  })()`);
}


/**
 * مِجَسّ القاعدة 24 — **ماسحٌ عامّ** لا قائمةُ أهدافٍ ثابتة.
 *
 * القاعدة 21 وُلدت من فحص أسطحٍ سمّيناها بأنفسنا، فبقيت أسطحُ اللوحات (بحث · امتدادات ·
 * مشاكل · Git · عناوين الأجزاء) بلا قياسٍ أصلًا حتى كتبنا هذا. الفكرة: بدل أن نسأل «هل
 * العنصر س سليم؟» نسأل الصفحةَ نفسها «أيّ ورقةِ نصٍّ فيك معرّضة؟» — فيكشف ما لم نفكّر فيه.
 *
 * ورقةٌ **معرّضة** إن كانت ظاهرة، واتّجاهها RTL، ولا ترث `plaintext` من أيّ سلف، و:
 *   • يبدأ نصّها أو ينتهي بمحايد (‏`@`، `.`، `[`، `<`…) — يقفز إلى الطرف المقابل، أو
 *   • تخلط العربيّة باللاتينيّة — يُعاد ترتيب مقاطعها، أو
 *   • تُقَصّ بـ`ellipsis` ونصّها لاتينيّ — تُقَصّ **بدايتُها** لا نهايتُها.
 *
 * استثناءان مقيسان لا مفترَضان:
 *   • `.monaco-aria-container` — نصُّ قارئ الشاشة، لا يُصيَّر بصريًّا (كان يُبلَّغ زورًا).
 *   • `.editor-instance .view-lines` — **شيفرةُ المستخدم لا واجهة**؛ اتّجاه أسطرها شأنُ
 *     `patch_editor_rtl.py`، وكلُّ رمزٍ فيها محايدٌ بطبعه فيغرق الماسح بضجيجٍ لا معنى له.
 */
export async function bidiPanels(cdp) {
  return cdp.evaluate(`(() => {
    // ‏‎\p{M}‎ (العلامات الجامعة) **ضمن الحروف لا المحايدات.** بدونها تُحسَب كلُّ كلمةٍ
    // عربيّة تنتهي بتشكيل «منتهيةً بمحايد» ⇒ بلاغٌ كاذب. ولم يظهر إلّا على البناء
    // **المشحون** (واجهته مخبوزة عربيّةً): «الأكثر استخداماً» تنتهي بتنوين فتحٍ وهو ‎Mn‎
    // لا ‎L‎. أي أنّ المِجَسّ كان سيُنذر عن الواجهة العربيّة السليمة نفسها — ولم يكن ليظهر
    // في التطوير أبدًا لأنّ رسائله غير مخبوزة. قِسناه على الحزمة لا على شجرة المصدر.
    const NEUTRAL = /^[^\\p{L}\\p{N}\\p{M}]|[^\\p{L}\\p{N}\\p{M}]$/u;
    const AR = /[\\u0600-\\u06ff]/, LAT = /[A-Za-z]/;
    // **الوراثة ليست «هل لسلفٍ ما plaintext؟» بل «هل تصل الورقةَ فعلًا؟»** أثبتنا حيًّا
    // أنّ ‎plaintext‎ على حاويةٍ **لا تفعل شيئًا** إن كان النصّ داخل ابنٍ يعزل بنفسه
    // (‎.monaco-highlighted-label‎ مثلًا): يأخذ الابنُ اتّجاهه من ‎direction‎ الموروث لا من
    // أوّل حرفٍ قويّ. قِسناه على شرط ‎when‎: بلا قاعدة ‎RTL‎، على الحاوية ‎RTL‎، على الذرّيّة
    // ‎LTR‎. فالماسح الأوّل كان **يُبرّئ العنصر زورًا** لمجرّد وجود القاعدة على سلفه.
    // فنمشي صعودًا ونتوقّف عند أوّل عازلٍ يعترض الطريق.
    const ISOLATORS = ["isolate", "isolate-override", "bidi-override"];
    // **علاجٌ ثانٍ لم يكن الماسحُ يراه: العزلُ في النصّ نفسِه.** رقعةُ معجم العناوين
    // (‏mihrabSettingsLexicon.ts) تلفّ كلَّ مقطعٍ من تسمية الإعداد وفئته بـFSI…PDI في
    // **المحتوى**، لأنّ النصَّ يبلغ ‏aria-label‏ حيث لا تصله قاعدةُ نمط؛ ولذلك أُعطي
    // الصنفان ‏unicode-bidi: isolate‏ لا ‏plaintext‏ (القاعدة 35: ‏plaintext‏ بعد عزلٍ
    // كاملٍ تقلب P2/P3 فتُلحِق ضررًا). فكان الماسحُ يبلّغ «معرَّضة» عن أشدّ أسطحنا
    // معالجةً — قِسناه: «⁨حجم الخطّ⁩» رمزُ أوّلِ محرفٍ فيها ‎U+2068‎ وحالُها ‏isolate‏.
    // فالشرطُ هنا **مزدوجٌ لا متساهل**: نصٌّ يحمل محرفَ عزلٍ صريحًا **و** عنصرٌ معزولٌ
    // عمّا حوله. مجرّدُ ‏isolate‏ موروثٍ لا يكفي — وتلك بالضبط الثغرةُ التي أُغلقت أوّلًا
    // (‏‏.monaco-highlighted-label‏ تعزل نفسها بلا أن تعالج شيئًا، ونصُّها بلا FSI).
    // محارفُ العزل غيرُ مرئيّة، فتُفحَص **برموزها** لا بكتابتها: محرفٌ غيرُ مرئيٍّ
    // في مصدرٍ لا يُرى ولا يُراجَع.
    const isIsolateMark = c => c >= 0x2066 && c <= 0x2069;
    const carriesOwnIsolation = el =>
      [...(el.textContent || "")].some(ch => isIsolateMark(ch.codePointAt(0))) &&
      ISOLATORS.includes(getComputedStyle(el).unicodeBidi);
    const handled = el => {
      if (carriesOwnIsolation(el)) return true;
      for (let n = el; n && n !== document.body; n = n.parentElement) {
        const b = getComputedStyle(n).unicodeBidi;
        if (b === "plaintext") return true;
        if (n !== el && ISOLATORS.includes(b)) return false;   // عازلٌ يقطع أثر السلف
      }
      return false;
    };
    const path = el => { const p = [];
      for (let n = el; n && n !== document.body && p.length < 5; n = n.parentElement) {
        const c = typeof n.className === "string"
          ? n.className.trim().split(/\\s+/).slice(0, 2).join(".") : "";
        p.push(n.tagName.toLowerCase() + (c ? "." + c : "")); }
      return p.reverse().join(" > "); };
    // **النطاق: الشريط الجانبيّ واللوحة السفلى وحدهما.** مسحنا أوّلًا ‎.monaco-workbench *‎
    // كلَّها فعاد ‎25‎ ورقة، جُلُّها شريطُ العنوان ولوحةُ المحادثة المدمجة — أسطحٌ ليست موضوع
    // هذا المِجَسّ، فأغرقت الإشارةَ بالضجيج وكانت ستُبقي الفحص أحمر أبدًا بلا عطبٍ حقيقيّ.
    // ‏‎auxiliarybar‎ مستثنًى صراحةً: لوحةُ المحادثة المدمجة سطحُ منتجٍ منفصل لم نعرّبه بعد،
    // فإدخالُه هنا يخلط عملًا لم نبدأه بانحدارٍ في عملٍ أنجزناه.
    // ‏‎.quick-input-widget‎ ضمن النطاق: مسحُ الأسطح الطافية (بعد أن ظنّنا الباب مغلقًا)
    // ردّ عطبًا حقيقيًّا فيها — شارةُ العدد «‎83 Results‎» تُعرَض «‎Results 83‎». فما دام سطحٌ
    // ردّ عطبًا مرّة، يدخل الحارس الدائم لا المسح العابر.
    // ‏‎.settings-editor‎ و‎.keybindings-editor‎ سطحان في **جزء المحرّر** لا في اللوحات،
    // فلم يبلغهما النطاق الأوّل. مسحٌ منفصل ردّ منهما عطبين مُثبَتين (وصفُ الإعداد يُقَصّ
    // من بدايته، وشرطُ ‎when‎ يُعاد ترتيبه) ⇒ يدخلان الحارس الدائم.
    // ‏‎.part.statusbar‎ و‎.monaco-hover‎ و‎.notifications-*‎ و‎.context-view‎: أسطحٌ ظاهرةٌ
    // دائمًا أو عابرة لم يبلغها النطاق قطّ. شريطُ الحالة أوضحها إهمالًا — لا يحتاج فتحًا
    // أصلًا وفيه أكثرُ نصوص القشرة اختلاطًا («‎UTF-8‎» · «مسافات: 4» · «س 1، ع 1»).
    // قِسناه فوجدناه نظيفًا، فدخل حارسًا لا إصلاحًا: يمنع انحدارًا لم يقع بعد.
    // ‏‎.context-view‎ يفتحها مِجَسُّ «قائمة السياق» بـ‎Shift+F10‎ فتُمسَح فعلًا.
    //
    // ⚠️ **كنّا نصف ‎.notifications-*‎ و‎.monaco-breadcrumbs‎ بـ«الانتهازيّة» — وكان الوصفُ
    // خطأً.** الأولى: زعمنا «لا محفّز حتميًّا بلا أثرٍ جانبيّ» ولم نبحث عن محفّزٍ **غير
    // لفظيّ** — وزرُّ الجرس ‎#status.notifications‎ موجودٌ ومعرّفُه ثابت. والثانية: قِسناها
    // فارغةً (‏0 بند، عرض 0) واستنتجنا أنّها لا تُملأ، والسببُ أنّ **صفحة الترحيب كانت
    // المحرّرَ النشط** و‎BreadcrumbsControl‎ يُخفي الشريط بلا URI. الاثنتان مفتوحتان
    // ومقيستان الآن، وأعادتا القاعدتين 26 و27. و‎scanned‎ يمنع أن يُحسَب غيابُ سطحٍ
    // «مسحًا نظيفًا» — وهو الحارسُ الذي بقي صحيحًا في الحالتين.
    const SCOPE = [...document.querySelectorAll(".part.sidebar, .part.panel, .quick-input-widget,"
      + " .settings-editor, .keybindings-editor, .part.statusbar, .monaco-hover,"
      + " .notifications-toasts, .notifications-center, .context-view,"
      // الحوارُ المشروط: سطحٌ **يحجب التطبيق كلَّه** حتى يُجاب، ولم يبلغه مِجَسٌّ قطّ.
      // نصُّه كثيفُ الخلط: رسالةٌ وتفصيلٌ وأزرارٌ تسمياتُها محايدةُ الأطراف.
      + " .monaco-dialog-box,"
      // **شريط العنوان: جزءٌ كاملٌ ظلّ خارج النطاق حتى الآن.** حاضرٌ في كلّ لقطة،
      // ومع ذلك لم يمسحه مِجَسّ. أوّلُ مسحةٍ له أعادت ورقةً معرَّضة (القاعدة 29).
      + " .part.titlebar, .part.activitybar, .part.editor .title.tabs,"
      // **سطحُ النثر الكتليّ في جزء المحرّر.** بُعدُ المحاذاة عُمِّم على اللوحات كلِّها،
      // وفيها جُلُّ الأوراق منكمشةٌ على نصّها فلا فسحةَ تُقاس. أمّا صفحةُ الترحيب
      // والجولة فأوراقُها فقراتٌ عريضة — هناك للمحاذاة مقامٌ كبير، وهناك وقع البلاغُ
      // الذي أفلت من ثلاثين تأكيدًا (القاعدة 32). فيدخل السطحُ الحارسَ الدائم لا
      // مِجَسًّا مفردًا: ‎walkthroughAlign‎ يقيس شريحةَ الجولة وحدها، وهذا يقيس السطحَ كلَّه.
      + " .gettingStartedContainer,"
      // ودجاتٌ عائمة **داخل حاوية المحرّر LTR**: نصُّها واجهةٌ مترجَمة لا كود.
      + " .editor-widget.find-widget, .suggest-widget, .action-widget, .zone-widget,"
      // **عدساتُ الكود [LN-01] — خامسُ أفراد عائلة «القاعدة 30»، ولم يُفتَح قطّ.**
      // امتدادُ merge-conflict المحزوم يضيف عدساتِه العربيّة فوق كتلة التعارض.
      // والعائلةُ نفسُها قِيست فوُجدت مكسورةً في أربعة أسطحٍ متتالية. والعدسةُ لم تكن في
      // النطاق **أصلًا**: لا تُبلِّغ نظيفًا ولا تُبلِّغ شيئًا — وهي حالٌ أشدُّ من «نطاقٍ بلا
      // محتوًى». وهي ودجةُ محتوًى (‏allowEditorOverflow: false) تسكن ‎.contentWidgets‎
      // **أختًا** لـ‎.view-lines‎ لا ابنةً لها، فلا يُسقِطها استثناءُ سطور المحرّر أدناه.
      + " .codelens-decoration,"
      // محرّرُ المقارنة: **أوراقُ واجهته وحدها** لا سطورُه. سطورُ المقارنة كودُ المستخدم
      // (مقاطعُ ومساراتٌ ومحايدات) فتُغرِق الماسحَ كما أغرقته ‎.view-lines‎ و‎.xterm-rows‎.
      // ما نمسحه: شريطُ الأسطر المطويّة ومراجعةُ المقارنة الميسورة — نصُّهما واجهةٌ مترجَمة.
      // ⚠️ **لا شَولةً مائلةً (backtick) في تعليقات هذه الكتلة**: الكتلةُ كلُّها داخل قالبٍ
      // نصّيّ يُرسَل إلى ‎cdp.evaluate‎، فأوّلُ شَولةٍ تُنهي القالبَ وتحوّل الماسحَ إلى
      // ‏ReferenceError صامت — تشغيلةٌ كاملة أبلغت «لم يُفتَح أيّ سطح» لهذا السبب وحده.
      + " .monaco-diff-editor .diff-hidden-lines, .monaco-diff-editor .diff-review,"
      + " .monaco-breadcrumbs")]
      .filter(p => p.getBoundingClientRect().width > 40);
    const seen = new Set(), out = [], texts = [], mis = [], misSeen = new Set();
    let alignable = 0;
    // **البُعد الثالث: من أيّ حافّةٍ يبدأ السطر؟** كان الماسحُ يسأل عن ترتيب المحارف
    // وحده، فمرّت جولةُ الترحيب نظيفةً وهي ملصَقةٌ باليسار (محاذاةٌ يسرى صريحة من
    // المنبع تغلب اتّجاه القشرة). فما أفلت مرّةً يُفلت مرّاتٍ ما لم يُسأل عنه صراحةً.
    //
    // الحكمُ **بالحبر لا بالإعلان**: نقيس صندوقَ حبر النصّ (Range على محتوى العنصر)
    // ونقارنه بصندوق المحتوى. الفسحةُ وحدها ليست عطبًا — العطبُ أن يكون الحبرُ ملتصقًا
    // بالحافّة **التابعة** (اليسرى في RTL) وبينه وبين **القائدة** فسحةٌ حقيقيّة.
    // ثلاثةُ قيودٍ تمنع البلاغ الكاذب:
    //   • العنصرُ المُقتطع (ellipsis وفيضٌ فعليّ) يملأ صندوقه فلا محاذاةَ تُقاس.
    //   • المحاذاة الوسطى نيّةٌ صريحة من المصمّم لا عطب.
    //   • عتبةُ ‎8px‎ للفسحة: ما دونها فروقُ قياسٍ لا إزاحةٌ مرئيّة.
    const inkBox = el => {
      const g = document.createRange();
      g.selectNodeContents(el);
      const rs = [...g.getClientRects()].filter(b => b.width > 0.5 && b.height > 0.5);
      if (!rs.length) return null;
      return { l: Math.min(...rs.map(b => b.left)), r: Math.max(...rs.map(b => b.right)) };
    };
    // الحاويات LTR التي نقبل مسحَ نصوصها: ودجات المحرّر العائمة (نصُّها واجهةٌ مترجَمة).
    // ⚠️ **سطران لا سطر، وإلّا فصفرٌ صامت.** إدخالُ ‎.codelens-decoration‎ في ‎SCOPE‎ وحده
    // لا يقيس شيئًا: الشرطُ أدناه يُسقِط كلَّ عنصرٍ اتّجاهُه ليس ‎rtl‎ ما لم يكن داخل
    // ‏‎LTRHOST‎ — ورقعةُ المنبع تُثبِّت ‎.monaco-editor.text-direction-rtl { direction: ltr }‎
    // لحماية الكود، فالعدسةُ داخل حاويةٍ ‎LTR‎ بالتصميم. فلولا هذا السطرُ لَمرّ البندُ
    // «منفَّذًا» بلا ورقةٍ واحدةٍ تُقاس — وهو أخبثُ من الأخضر الكاذب: لا يُبلِّغ نظيفًا،
    // بل يجعلنا نظنّ أنّنا أضفنا حارسًا.
    const LTRHOST = ".find-widget, .suggest-widget, .action-widget, .zone-widget, .codelens-decoration";
    let scanned = 0;
    for (const root of SCOPE) for (const el of root.querySelectorAll("*")) {
      if (el.children.length) continue;
      if (el.closest(".monaco-aria-container")) continue;
      if (el.closest(".editor-instance .view-lines")) continue;
      // ‏‎.xterm-rows‎ **مخرَجُ المستخدم لا واجهة**، بالضبط كسطور المحرّر: كلُّ صفٍّ فيها
      // مقاطعُ محايدةٌ ومسارات، فتُغرِق الماسح. دخلت مع سطح «الطرفيّة» فاستُثنيت معه.
      if (el.closest(".xterm-rows, .xterm-helper-textarea")) continue;
      const t = (el.textContent || "").trim();
      if (t.length < 3 || t.length > 120) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 8 || r.height < 4) continue;
      const cs = getComputedStyle(el);
      // ⚠️ **بقعةٌ عمياء عمرُها كلُّ الماسح:** كان الشرطُ يُسقِط كلَّ حاويةٍ LTR، فيمسح
      // نصفَ التناقضات فقط (لاتينيٌّ في RTL) ويعمى عن نصفها الآخر (**عربيٌّ في LTR**) —
      // وهو النصف الذي **صنعناه نحن**: حاويةُ المحرّر تبقى LTR لحماية الكود، وفيها
      // ودجاتٌ نصُّها واجهةٌ مترجَمة. القاعدة 30 نجت من كلّ تشغيلاتنا بهذا الشرط وحده.
      if (cs.visibility === "hidden") continue;
      if (cs.direction !== "rtl" && !el.closest(LTRHOST)) continue;
      scanned++;
      if (texts.length < 400) texts.push(t.slice(0, 40));
      // عتبة الفيض ‎4px‎ لا ‎1px‎: الفروق دون البكسل في القياس تجعل نصًّا ظاهرًا كاملًا
      // يُبلَّغ «مقصوصًا». رفعناها بعد أن أعاد المسحُ نصوصًا تُعرَض بتمامها في اللقطة.
      const clipped = cs.textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 4;
      // **المحايد الطرفيّ خطرٌ فقط إن خالف اتّجاهُ النصّ اتّجاهَ الحاوية.** جملةٌ عربيّة
      // تنتهي بنقطة في قشرةٍ عربيّة سليمةٌ تمامًا — النقطة تأخذ اتّجاه الفقرة فتقع يسارًا
      // وهو صوابها. رصدنا هذا على البناء المشحون: «لم يتم اكتشاف مشاكل في مساحة العمل.»
      // بُلِّغت في أربعة أسطح وهي صحيحة. فنشترط أن يكون **أوّل حرفٍ قويّ لاتينيًّا**:
      // حينها يقع النصّ في فقرةٍ RTL بخلاف اتّجاهه، وتقفز محايداته فعلًا.
      // ‏**‎\\p‎ لا ‎\p‎.** داخل القالب النصّيّ يُبتلَع الشرطةُ المائلة الواحدة، فيصل إلى
      // الصفحة ‎/[p{L}]/u‎ — صنفُ محارفٍ حرفيّ لا فئةٌ يونيكوديّة. النتيجة أنّ ‎strong‎ كان
      // ‎null‎ في كلّ نصٍّ لا يحوي ‎p‎ أو ‎L‎، فـ‎startsLTR‎ ‎false‎ دائمًا، ففرعُ «المحايد
      // الطرفيّ» **ميّتٌ كلَّه**. قِسناه: «‎Results 83‎» ⇒ ‎null‎ بالخطأ، ‎R‎ بالصواب.
      const strong = t.match(/[\\p{L}]/u);
      const startsLTR = !!strong && !AR.test(strong[0]);
      const startsRTL = !!strong && AR.test(strong[0]);
      // **بوّابةٌ واحدة لكلّ الأنماط: أوّلُ حرفٍ قويٍّ لاتينيّ.** كان الخلطُ عربيّ+لاتينيّ
      // بندًا مستقلًّا فيُبلِّغ عن نصٍّ **سليمٍ تمامًا**: قِسنا تلميح شريط الأنشطة
      // «المستكشف (Ctrl+Shift+E) - ملف واحد غير محفوظ» فوجدنا ترتيبه البصريّ صحيحًا
      // يمينًا-يسارًا (‏المستكشف 1324 ← الاختصار 1252 ← الشرطة 1240 ← ملف 1214) —
      // لأنّ فقرةً اتّجاهُها RTL وأوّلُ حرفٍ قويٍّ فيها عربيّ **متوافقان**، فخوارزميّة
      // ‏bidi تُرتّب المقطع اللاتينيّ ومحايداته على الصواب بلا أيّ قاعدة منّا.
      // الخطرُ الحقيقيّ هو **التناقض**: نصٌّ يبدأ بلاتينيٍّ داخل حاوية RTL.
      // شاهدٌ إيجابيّ قِسناه قبل الاستبدال (إبطال معالجة القاعدة 24 حيًّا على الامتدادات):
      // القديم ‎0 ⇒ 5 ⇒ 0‎ والجديد ‎0 ⇒ 5 ⇒ 0‎ — **صفرُ اختلاف**. أي أنّنا حذفنا ضجيجًا
      // لا كشفًا. ولولا هذا القياس لكان الاستبدالُ إضعافًا صامتًا للماسح.
      // **كشفٌ بالقياس لا بالأمارة.** الشروطُ أعلاه أماراتٌ (محايدٌ في النصّ، خلطُ خطّين،
      // قصٌّ) تدلّ على **احتمال** انقلاب. جرّبنا بديلًا يكشف بالسبب — كلُّ ورقةٍ لاتينيّة
      // الرأس في حاوية RTL بـ‎unicode-bidi: normal‎ — فأعاد اثني عشر اسمَ ملفٍّ في
      // المستكشف («‏.github‎»، «‏.vscode‎») **وكلُّها سليمةُ التصيير**: قِسنا ‎.github‎
      // فوجدنا محارفها ‎1300 → 1332‎ صاعدةً بانتظام. فالسببُ وحده لا يكفي حكمًا.
      //
      // فالحكمُ القاطع هو الترتيبُ البصريّ نفسه: نصٌّ سليمٌ محارفُه **تصعد يسارًا←يمينًا**
      // بترتيبها المنطقيّ. أيُّ تراجعٍ في ‎left‎ انقلابٌ مقيسٌ لا مظنون. وهو ما أمسك
      // القاعدة 29: اسمُ العيّنة السابقة (امتدادُها حرفٌ عربيٌّ واحد) أعطى ‎…961‎ ثمّ ‎.‎ عند ‎915‎
      // ثمّ الامتدادَ عند ‎899‎.
      // نقصره على ‎60‎ محرفًا وعقدةٍ نصّيّةٍ واحدة (كلفة ‎Range‎ لكلّ محرف)، ونُسقِط
      // الحكمَ على النصّ **الملفوف** — سطرٌ ثانٍ يعيد ‎left‎ إلى أوّله بلا أيّ انقلاب.
      //
      // وللاتّجاه المعاكس (**عربيٌّ في حاوية LTR**، وهو ما كشف القاعدة 30) لا يصلح شرطُ
      // الصعود: التصييرُ السليم هناك **هابط**، ومقاطعُ الأرقام داخله تصعد بحقٍّ («‏146»).
      // فنحكم بالفرق لا بالاتّجاه: نقيس رتبةَ المحارف كما هي، ثمّ نفرض ‎plaintext‎ آنيًّا
      // ونعيد القياس ونستعيد النمط **في المهمّة نفسها** (لا رسمَ بينهما). اختلافُ الرتبة
      // يعني أنّ التصيير الحاليّ غيرُ ما تُنتجه فقرةٌ يشتقّ اتّجاهُها من نصّها = انقلاب.
      let reordered = false, monoDiag = null;
      const oneText = t.length <= 60 && el.childNodes.length === 1
        && el.firstChild && el.firstChild.nodeType === 3;
      if (oneText && (startsLTR || (startsRTL && cs.direction !== "rtl"))) {
        const n = el.firstChild, s = n.textContent, g = document.createRange();
        // **محارفُ التحكّم الاتّجاهيّ لا حبرَ لها، ورقعتُها ليست موضعَ نصّ.** قِسنا
        // «⁨Default Formatter⁩»: ‎19‎ صندوقًا لسبعةَ عشرَ حرفًا — الزائدان FSI وPDI،
        // ويقعان عند طرفَي الفقرة لا عند طرفَي الكلمة، فيكسران الرتابةَ ويُدينان
        // تصييرًا سليمًا. (الرقمُ ‎19‎ هو ما كشفها؛ قبله كان الحكمُ صحيحَ الشكل باطلَ
        // المُدخَل.) فتُستبعَد من القياس: ‎U+200E/200F‎ و‎U+202A–202E‎ و‎U+2066–2069‎.
        const isBidiControl = c => c === 0x200e || c === 0x200f
          || (c >= 0x202a && c <= 0x202e) || (c >= 0x2066 && c <= 0x2069);
        const xs = () => { const a = []; let top = null;
          for (let i = 0; i < s.length; i++) {
            if (isBidiControl(s.charCodeAt(i))) continue;
            g.setStart(n, i); g.setEnd(n, i + 1);
            const b = g.getBoundingClientRect();
            if (!b.width && !b.height) continue;
            if (top === null) top = b.top;
            if (Math.abs(b.top - top) > 2) return null;      // نصٌّ ملفوف: لا حكم
            a.push(b.left);
          }
          return a; };
        // ⚠️ **شرطُ «الصعود المطّرد» كان يُدين تصييرًا صحيحًا.** كان الاتّجاهُ الأوّل
        // (لاتينيٌّ في حاوية RTL) يُحكَم عليه بأنّ كلَّ تراجعٍ في ‎left‎ انقلاب. وهذا
        // صحيحٌ لسلسلةٍ بلا مقطعٍ عربيٍّ طويل، وخطأٌ قاطعٌ لجملةٍ مختلطة: «‏fix(محراب):
        // تشغيل الملفّ…» فقرتُها LTR بحقٍّ (أوّلُ قويٍّ لاتينيّ) ومقطعُها العربيُّ **يهبط
        // بحقٍّ** — وهو ما يعرضه GitHub وكلُّ عارضٍ سليم. قِسناه على عنوان إيداعٍ حقيقيّ
        // في جزء المصادر: أُدين وسلفُه ‎plaintext‎ فعلًا (قِسنا الحوسبة: ‎label-name‎ =
        // ‎plaintext‎)، أي أنّ المِجَسّ كان يطلب ما لا تُنتجه أيُّ قاعدة.
        //
        // فالمعيارُ واحدٌ في الاتّجاهين: **الفرقُ عن فقرةٍ يشتقّ اتّجاهُها من نصّها**.
        // نقيس الرتبة كما هي، ثمّ نفرض ‎plaintext‎ آنيًّا ونعيد القياس ونستعيد النمط في
        // المهمّة نفسها (لا رسمَ بينهما). اختلافُ الرتبة = انقلابٌ قابلٌ للإصلاح بقاعدة.
        // وتساويها = التصييرُ هو التصييرُ المرجعيُّ نفسه، فلا شيءَ يُدان ولا يُصلَح.
        // الثمنُ المصرَّح به: عطبٌ لا يُصلحه ‎plaintext‎ (يحتاج عزلًا مثلًا) لا يُرصَد هنا —
        // ومِجَسٌّ يطلب المستحيل يُبقي الفحصَ أحمرَ أبدًا فيُلغى، وذلك أسوأ.
        const now = xs();
        if (now) {
          const rank = a => a.map((_, i) => i).sort((p, q) => a[p] - a[q]).join(",");
          const before = el.style.unicodeBidi;
          el.style.unicodeBidi = "plaintext";
          const alt = xs();
          el.style.unicodeBidi = before;
          if (alt && alt.length === now.length && rank(alt) !== rank(now)) reordered = true;
          // **ومعيارٌ مطلَقٌ يعلو النسبيَّ في الحالة التي لا لبسَ فيها.** المقارنةُ بـplaintext
          // مقياسٌ **نسبيّ**: تقول «يختلف عن مرجع» لا «مقلوب». وهي لا تصلح مرجعًا لما
          // عولج بالعزل النصّيّ: القاعدة 35 تُعطي تسمياتِ الإعدادات unicode-bidi: isolate
          // عمدًا لأنّ محتواها ملفوفٌ بـFSI…PDI، وplaintext بعدها تقلب P2/P3 فتضرّ. فكان
          // الماسحُ يُدين «⁨Default Formatter⁩» (قِيس: bidi=isolate · انقلاب=true) وهي
          // مُعالَجةٌ بأشدّ ما عالجنا به سطحًا.
          // فحين يكون النصُّ **أُحاديَّ الكتابة** — لاتينيٌّ خالصٌ أو عربيٌّ خالص — يكون
          // الصوابُ مطلقًا لا نسبيًّا: محارفُه تمشي في اتّجاه كتابته. فإن مشت، فالتصييرُ
          // صحيحٌ مهما قال plaintext، ولا إدانة. والمختلطُ يبقى على المقياس النسبيّ.
          if (reordered && now.length > 1) {
            const onlyLat = LAT.test(t) && !AR.test(t);
            const onlyAr = AR.test(t) && !LAT.test(t);
            const nonDecreasing = now.every((v, i) => i === 0 || v >= now[i - 1]);
            const nonIncreasing = now.every((v, i) => i === 0 || v <= now[i - 1]);
            if ((onlyLat && nonDecreasing) || (onlyAr && nonIncreasing)) reordered = false;
            monoDiag = (onlyLat ? "lat" : onlyAr ? "ar" : "mix") +
              "/" + (nonDecreasing ? "↑" : nonIncreasing ? "↓" : "≠") + "/" + now.length;
          }
        }
      }
      // قياسُ المحاذاة — مستقلٌّ عن حكم الانقلاب أعلاه (بُعدان لا يتداخلان).
      // **العنصرُ المرن النامي مستثنًى — والاستثناءُ مقيسٌ لا مفترَض.** أوّلُ تشغيلةٍ
      // لهذا الفحص ردّت بلاغًا واحدًا: اختصارُ بند القائمة «‏Ctrl+Enter». قِسناه حيًّا
      // فإذا هو ‎flex-grow: 2‎ في أبٍ ‎display: flex‎، وصندوقُه ‎[1110‥1245]‎ وحبرُه
      // ‎[1136‥1175]‎ — أي أنّ الصندوقَ **مُصمَّمٌ ليحمل فسحةً** ويدفع نصَّه إلى الحافّة
      // الخارجيّة للقائمة (المنبع: ‎flex: 2 1 auto‎ مع محاذاةٍ إلى الطرف). وهذا في RTL
      // هو اليسار بحقّ — فالتصييرُ **مرآةٌ صحيحة** لا عطب. فلو أبقينا البلاغَ لأحمرنا
      // الطقمَ على تصميمٍ سليم، ولعلّمنا القارئَ تجاهُلَ الأحمر.
      const grown = el.parentElement
        && getComputedStyle(el.parentElement).display.includes("flex")
        && parseFloat(cs.flexGrow || 0) > 0;
      // **والنصُّ الطافح لا محاذاةَ له تُقاس.** بلاغٌ متقطّع لاحقَنا عبر تشغيلاتٍ عدّة
      // (وصفُ امتدادٍ إنجليزيّ، «فسحة 9px») صرفناه مرّتين بوصفه «أثرَ نسخةٍ متحوّلة».
      // ثمّ قِسناه: «scrollWidth > clientWidth» — النصُّ **يطفح** ويُقصّ بحذفٍ (ellipsis)،
      // وحبرُه يمتدّ خارج الصندوق (‏ink‏ ‎[1109‥1559]‎ في صندوق ‎[1109‥1334]‎). وفسحةٌ
      // تُحسَب من حبرٍ مقصوصٍ ليست فسحة، فالورقةُ ملأى بحقّ. والقياسُ يتقلّب مع عرض
      // القائمة، فيحمرّ الطقمُ تشغيلةً ويخضرّ أخرى بلا تغيّرٍ في المنتج — وذاك أخبثُ من
      // الأحمر الثابت لأنّه يعلّم قارئَه ألّا يصدّق الأحمر.
      const overflowing = el.scrollWidth > el.clientWidth + 1;
      // **ونصٌّ لاتينيٌّ في ورقة plaintext يقف يسارًا بحقّ.** بقي بعد استثناء الطافح بلاغٌ
      // واحدٌ متقطّع: «‏Abyss theme for Visual Studio Code» بفسحة ‎9px‎. وورقتُه
      // ‏«unicode-bidi: plaintext»، ومعناها أنّ اتّجاه الفقرة يُؤخَذ من **أوّل حرفٍ قويّ**
      // فيها — وهو لاتينيّ — فتصير الفقرةُ LTR وتُحاذى إلى اليسار. وهذه هي المعالجةُ التي
      // طلبناها نحن لهذه الأوراق (القاعدة 24)، فلو أدنّاها لأدنّا تصييرًا **نحن سبَبُه**.
      // ‏وظهورُه رهنُ الاستعلام (‏@builtin يُظهر صفًّا وصفُه قصيرٌ لا يطفح)، فبدا «متقطّعًا».
      const firstStrong = (() => {
        const m = /[A-Za-zÀ-ʯ]|[֐-ࣿיִ-﷿ﹰ-﻿]/.exec(t || "");
        return m ? (/[֐-ࣿיִ-﷿ﹰ-﻿]/.test(m[0]) ? "rtl" : "ltr") : null;
      })();
      const plaintextLtr = (cs.unicodeBidi || "").includes("plaintext") && firstStrong === "ltr";
      if (cs.direction === "rtl" && cs.textAlign !== "center" && !clipped && !grown && !overflowing && !plaintextLtr) {
        const ink = inkBox(el);
        if (ink) {
          const cl = r.left + parseFloat(cs.borderLeftWidth || 0) + parseFloat(cs.paddingLeft || 0);
          const cr = r.right - parseFloat(cs.borderRightWidth || 0) - parseFloat(cs.paddingRight || 0);
          const headGap = cr - ink.r;   // الفسحة عند الحافّة القائدة (اليمنى في RTL)
          const tailGap = ink.l - cl;   // الفسحة عند التابعة
          // **المقام قبل البسط.** ورقةٌ صندوقُها بمقاس حبرها لا محاذاةَ فيها تُقاس أصلًا
          // (وجُلُّ أوراق اللوحات كذلك: عناصرُ مرنة أو سطريّة تنكمش على نصّها). فلو
          // اكتفينا بعدّ المخالفات لأعلنّا «‎0 ملصَقة» على سطحٍ لم يكن فيه ما يُقاس —
          // وهو الخطأُ نفسه الذي منعه ‎scanned‎ في بُعد الانقلاب.
          if (headGap + tailGap > 8) alignable++;
          if (headGap > 8 && tailGap <= 2) {
            const km = path(el);
            if (!misSeen.has(km)) {
              misSeen.add(km);
              mis.push({ path: km, ta: cs.textAlign, headGap: Math.round(headGap), text: t.slice(0, 40) });
            }
          }
        }
      }
      const risky = (startsLTR && cs.direction === "rtl"
        && (NEUTRAL.test(t) || (AR.test(t) && LAT.test(t)) || clipped)) || reordered;
      // ‏‎handled‎ إعفاءٌ **بالأمارة**: سلفٌ عليه ‎plaintext‎. أمّا الانقلابُ المقيس
      // فحكمٌ نهائيّ — لو صار رغم القاعدة فالقاعدةُ لم تكفِ، وإخفاؤه أسوأُ من إظهاره.
      if (!reordered && (!risky || handled(el))) continue;
      const k = path(el);
      if (seen.has(k)) continue; seen.add(k);
      out.push({ path: k, bidi: cs.unicodeBidi, clipped, reordered, monoDiag, text: t.slice(0, 46) });
    }
    // ‏‎scanned‎ ليس زينة: بدونه كان «‎0 معرَّضة» يعني أحد أمرين لا يُفرَّق بينهما — سطحٌ
    // نظيف، أو سطحٌ **لم يُفتَح أصلًا** فمُسِح فراغ. اختصارُ مفتاحٍ يبتلعه المحرّر يكفي
    // لصنع الثاني. فنُعيد العدد ونشترط أن يكون موجبًا قبل احتساب السطح مقيسًا.
    //
    // ⚠️ **لكنّ ‎scanned > 0‎ وحده لا يُثبت أنّ السطحَ المقصود انفتح.** في النطاق أسطحٌ
    // حاضرةٌ دائمًا (شريط الحالة، التلميح)، فأيّ محفّزٍ فاشل يُعيد ‎scanned‎ موجبًا من
    // نصوصها ويُحسَب «سطحًا مسحناه». وقعنا فيه حرفيًّا: أضفنا الحوارَ المشروط فأبلغ
    // المُطالِبُ «‎14/14 أسطح» بينما **الحوارُ لم يُفتَح قطّ** (الكتابةُ لم تصل المحرّر
    // فلم يتّسخ فأغلق ‎Ctrl+W‎ التبويبَ بلا سؤال). فنُعيد نصوصَ الأوراق أيضًا: السطح
    // يُحتسَب مفتوحًا فقط إن أضاف نصًّا **لم يكن في القياس الخامل** قبل المحفّز.
    return { scanned, offenders: out, texts, misaligned: mis, alignable };
  })()`, 25000);
}

/**
 * الترتيب **البصريّ** لأوّل محرفٍ وآخره في ورقة نصّ — الشاهد الوحيد على أنّ `plaintext`
 * فعلت شيئًا فعلًا. اضطُررنا إليه لأنّ `getComputedStyle` **كذب علينا**: أعاد `plaintext`
 * على `.view-line` بينما العرض لم يتغيّر قيد بكسل (سمة `dir` من Monaco تغلبها). فمنذئذٍ
 * لا نصدّق الخاصّية المحسوبة في هذا الباب — نقيس مواضع المحارف.
 */
export async function glyphOrder(cdp, selector) {
  return cdp.evaluate(`(() => {
    const el = document.querySelector(${JSON.stringify(selector)});
    if (!el) return null;
    const n = document.createTreeWalker(el, NodeFilter.SHOW_TEXT).nextNode();
    if (!n) return null;
    const text = n.data.replace(/\\s+$/, "");
    if (text.length < 3) return null;
    const at = i => { const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + 1);
      return g.getBoundingClientRect().left; };
    const a = at(0), b = at(text.length - 1);
    return { text: text.slice(0, 40), ltr: a < b,
             first: Math.round(a), last: Math.round(b) };
  })()`);
}

/**
 * فتاتُ المسار — سطحٌ وسمناه «انتهازيًّا» بناءً على **قياسٍ ملوَّث**.
 *
 * قِسناه مرّةً فأعاد `{bars:1, items:0, w:0}` فاستنتجنا أنّه لا يُملأ ولو فُعِّل في
 * الإعدادات. الحقيقة أنّ `BreadcrumbsControl.update()` يخفيه حين لا يكون للمحرّر النشط
 * ‏URI (‏`breadcrumbsControl.ts:377`)، **وصفحةُ الترحيب كانت هي المحرّر النشط لحظةَ
 * القياس**. بتنشيط تبويب العيّنة صار: 4 بنود، ارتفاع ‎22‎، عرض ‎792‎.
 *
 * درسٌ يتكرّر: «صفرٌ» من ماسحٍ عامّ ليس دليلَ نظافة حتى نُثبت أنّ السطح **مأهول**.
 * لذلك يُعيد هذا المِجَسّ عددَ البنود صراحةً، ويُفشِله المُطالِبُ إن كان صفرًا.
 */
export async function breadcrumbsBar(cdp) {
  return cdp.evaluate(`(() => {
    const c = document.querySelector(".breadcrumbs-control");
    if (!c) return { present: false };
    const box = c.getBoundingClientRect();
    const items = [...c.querySelectorAll(".monaco-breadcrumb-item")].map(el => {
      const n = document.createTreeWalker(el, NodeFilter.SHOW_TEXT).nextNode();
      const t = n ? n.data.trim() : "";
      let ltr = null;
      if (n && t.length > 2) {
        const at = i => { const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + 1);
          return g.getBoundingClientRect().left; };
        ltr = at(0) < at(n.data.length - 1);
      }
      const leaf = el.querySelector(".monaco-icon-label") || el;
      return { t: t.slice(0, 30), left: Math.round(el.getBoundingClientRect().left),
               ltr, ub: getComputedStyle(leaf).unicodeBidi };
    });
    return { present: true, hidden: c.classList.contains("hidden"),
             w: Math.round(box.width), h: Math.round(box.height), items };
  })()`);
}

/**
 * ينتظر **شرطًا** لا زمنًا. المُهَلُ الثابتة في المِجَسّات كلفتنا مرّتين: مهلةٌ قصيرة ⇒
 * قياسٌ قبل التصيير («‏14/14 · 0 معرَّضة» على لوحةٍ لم تُملأ بعد)، ومهلةٌ طويلة ⇒ تشغيلةٌ
 * تُقارب العشر دقائق فتُغري بألّا تُعاد. والشرطُ يعطي الاثنين: يعود فورَ تحقّقه، ويصبر
 * إلى الحدّ الأقصى إن تأخّر. يعود `true`/`false` لا يرمي: «لم يتحقّق» حالةٌ نُبلِّغها.
 */
export async function waitFor(cdp, expr, ms = 4000, step = 150) {
  const tries = Math.max(1, Math.ceil(ms / step));
  for (let i = 0; i < tries; i++) {
    let v = false;
    try { v = await cdp.evaluate(`(() => { try { return !!(${expr}); } catch { return false; } })()`); } catch { /* */ }
    if (v) return true;
    await sleep(step);
  }
  return false;
}

/**
 * **يُعيد سطحَ العمل إلى حالٍ معلومة قبل كلّ سطح.** كانت الحلقةُ تراكم أثرَها: لوحةٌ سفلى
 * مفتوحة، وودجةُ بحثٍ عالقة، ومحرّرٌ نشطٌ ليس محرّرَنا — فتشغيلةٌ ثانية على النسخة نفسها
 * تقيس حالةً متحوّلة، وقد أهدرنا ثلاثَ تشغيلاتٍ على بلاغاتٍ من هذا الجنس (منها محاذاةٌ
 * «معطوبة» ‎9px‎ ظهرت في الثانية دون الأولى). الإرجاعُ هنا **مشروط لا أعمى**: نطوي اللوحة
 * السفلى إن كانت مفتوحة فقط — و`Ctrl+J` عمياءَ كانت لتفتحها لا أن تغلقها.
 */
export async function resetWorkbench(cdp) {
  await escape(cdp); await sleep(120);
  await escape(cdp); await sleep(120);
  const panelOpen = await cdp.evaluate(`(() => { const p = document.getElementById("workbench.parts.panel");
    return !!(p && p.getBoundingClientRect().height > 40); })()`);
  if (panelOpen) { await key(cdp, 74, "KeyJ", MOD.CTRL); await sleep(400); }
  const find = await cdp.evaluate(`document.querySelectorAll(".find-widget.visible").length`);
  if (find) { await escape(cdp); await sleep(200); }
  return true;
}

/**
 * **التحويم بالمفتاح لا بالفأرة.** كان `.monaco-hover` في نطاق الماسح منذ الجولة الأولى
 * **بلا أن يُفتَح قطّ**: جرّبنا `Input.dispatchMouseEvent` على هدفين مستقلّين فلم يُنتج
 * تحويمًا (المُصطنَع لا يمرّ في مسار Monaco)، فبقي السطحُ «أخضرَ» وهو **مجهول** لا نظيف —
 * وذاك الفخُّ الموثَّق هنا خمسَ مرّات. والمخرجُ أنّ للتحويم أمرًا باختصارٍ ثابت:
 * ‏`editor.action.showHover` = ‏Ctrl+K ثمّ Ctrl+I، لا اسمَ أمرٍ مترجَمًا في الطريق.
 * ويشترط مؤشّرًا على رمزٍ له معلومة: ننقل المؤشّرَ إلى أوّل كلمة (‏Home ثمّ →).
 *
 * ⚠️ **ولم ينجح هذا أيضًا — والنتيجةُ مُبلَّغة لا مكتومة.** قِسنا الوترَ على العيّنة وعلى
 * ‏`package.json` (لـJSON مزوّدُ تحويمٍ مدمج) فبقيت `.monaco-hover` **قائمةً بحجم ‎0×0‎** في
 * الحالتين — أي أنّ العنصر في الصفحة دائمًا وفارغٌ دائمًا، وهو ما جعل إدراجَه في نطاق
 * الماسح يُسهم بصفرٍ بينما يُقرأ «نظيفًا». فالسطحُ **غيرُ مقيسٍ بثلاث طرقٍ مجرَّبة**
 * (فأرةٌ مُصطنَعة على هدفين، ووترُ الأمر)، ويُبلَّغ تخطّيًا صريحًا لا خضرةً صامتة.
 */
export async function editorHover(cdp) {
  await bringToFront(cdp);
  await activateFixtureTab(cdp); await sleep(300);
  if (!(await focusEditor(cdp))) return false;
  await key(cdp, 36, "Home", 0); await sleep(120);
  await key(cdp, 39, "ArrowRight", 0); await sleep(120);
  await key(cdp, 75, "KeyK", MOD.CTRL); await sleep(200);
  await key(cdp, 73, "KeyI", MOD.CTRL);
  return waitFor(cdp, `[...document.querySelectorAll(".monaco-hover")].some(e => e.getBoundingClientRect().height > 10)`, 4000);
}

/**
 * **صفحةُ تفاصيل الامتداد** — آخرُ نثرٍ عريضٍ في جزء المحرّر لم يُسأل سؤالَ المحاذاة.
 * صفحةُ الترحيب علّمتنا أنّ نصفَ ما نقيسه في هذا البُعد يأتي من النثر العريض لا من أوراق
 * اللوحات (تشرنق أوراقُها على محتواها فلا فسحةَ فيها تُقاس).
 *
 * ⚠️ **بالنقر على البطاقة لا بـ`Tab` ثمّ `Enter`.** جرّبنا الملاحةَ بالمفاتيح فقِسنا أنّ
 * ‏`document.activeElement` بقي `native-edit-context` بعد أربع ضغطات Tab — أي أنّ التركيز
 * **لم يغادر المحرّر أصلًا**، فذهبت `Tab` و`Enter` إلى **نصّ المستخدم**. هو بعينه خطرُ
 * ‏`Ctrl+A` الذي رصدناه قبلُ: مفتاحٌ يُرسَل بلا إثباتِ موضع التركيز يكتب حيث لا نريد.
 * النقرُ على العنصر يبلغ هدفَه بلا افتراضٍ عن التركيز، وقِسناه: `.extension-editor` = 1.
 */
export async function openExtensionDetails(cdp) {
  await escape(cdp);
  await key(cdp, 88, "KeyX", MOD.CTRL | MOD.SHIFT);
  if (!(await waitFor(cdp, `document.querySelectorAll(".extension-list-item").length > 0`, 8000))) return false;
  await cdp.evaluate(`(() => {
    const it = document.querySelector(".extension-list-item");
    if (!it) return 0;
    const tgt = it.closest(".monaco-list-row") || it;
    for (const ty of ["mousedown", "mouseup", "click"]) tgt.dispatchEvent(new MouseEvent(ty, { bubbles: true, detail: 1 }));
    return 1;
  })()`);
  return waitFor(cdp, `[...document.querySelectorAll(".extension-editor")].some(e => e.getBoundingClientRect().width > 100)`, 8000);
}

/**
 * **ترتيبُ أزرار الحوار — سؤالٌ ثقافيّ لا زخرفة.** في RTL يبدأ القارئ من اليمين، فالزرُّ
 * الأوّل (الفعلُ المؤكِّد) يجب أن يكون **أيمنَ** إخوته، والتركيزُ عليه ابتداءً. قِسناه
 * بترتيب DOM مقابل الترتيب البصريّ: تطابقٌ عكسيّ = صحيح في RTL.
 */
export async function dialogButtons(cdp) {
  return cdp.evaluate(`(() => {
    const box = document.querySelector(".monaco-dialog-box");
    if (!box) return { present: false };
    const bs = [...box.querySelectorAll(".dialog-buttons-row .monaco-button, .dialog-buttons .monaco-button")]
      .map(b => ({ t: (b.textContent || "").trim().slice(0, 24),
                   left: Math.round(b.getBoundingClientRect().left),
                   focused: b === document.activeElement || b.contains(document.activeElement) }));
    return { present: true, dir: getComputedStyle(box).direction, buttons: bs };
  })()`);
}

/**
 * **شريطُ الحالة: مِرساةٌ لا ترتيبَ نصّ.** الشريطُ يُمسَح خاملًا في كلّ تشغيلة، لكنّ
 * المسحَ يسأل عن اتّجاه **النصّ** داخل كلّ بند ولا يسأل عن **موضع** البنود. وفي RTL
 * البنودُ المُرساةُ `left` منطقيًّا (حالةُ المستودع وما إليها) يجب أن تُصيَّر على
 * **اليمين**، وإلّا انقلبت أولويّةُ القراءة كلُّها وإن كان كلُّ بندٍ سليمَ الاتّجاه.
 */
export async function statusbarOrder(cdp) {
  return cdp.evaluate(`(() => {
    const bar = document.getElementById("workbench.parts.statusbar");
    if (!bar) return { present: false };
    const mid = (el) => { const r = el.getBoundingClientRect(); return r.left + r.width / 2; };
    const g = { left: [], right: [] };
    for (const el of bar.querySelectorAll(".statusbar-item")) {
      const r = el.getBoundingClientRect();
      if (r.width < 4) continue;
      const side = el.classList.contains("left") ? "left" : el.classList.contains("right") ? "right" : null;
      if (side) g[side].push(mid(el));
    }
    const avg = a => a.length ? Math.round(a.reduce((x, y) => x + y, 0) / a.length) : null;
    return { present: true, dir: getComputedStyle(bar).direction,
             nLeft: g.left.length, nRight: g.right.length,
             leftMid: avg(g.left), rightMid: avg(g.right) };
  })()`);
}

/**
 * **يُزيل أثرَ مِجَسّ الحوار.** `confirmDialog` يُنشئ ملفًّا بلا عنوان ويُلوّثه ثمّ يُلغي
 * الإغلاق بـ`Escape` — فيبقى التبويبُ المتّسخ. قِسنا الأثر: تبويبان `سUntitled-1/2` عالقان
 * بعد تشغيلةٍ واحدة، وهما يزاحمان تبويبَ المعاينة فيبتلعان **صفحةَ الترحيب** — أي أنّ
 * أثرَ مِجَسٍّ أسقط سطحَ مِجَسٍّ آخر. `Ctrl+A` هنا آمنٌ **بشرطٍ يُتحقَّق منه**: أن يكون
 * المحرّرُ النشط بلا عنوان (ملفُّنا نحن). وإلّا فلا نلمسه — فذاك ملفُّ المستخدم.
 */
export async function discardUntitled(cdp) {
  for (let i = 0; i < 4; i++) {
    const isUntitled = await cdp.evaluate(`(() => {
      const t = document.querySelector(".tabs-container .tab.active");
      return !!(t && /Untitled/i.test(t.textContent || ""));
    })()`);
    if (!isUntitled) {
      const any = await cdp.evaluate(`(() => {
        const t = [...document.querySelectorAll(".tabs-container .tab")].find(x => /Untitled/i.test(x.textContent || ""));
        if (!t) return 0;
        for (const ty of ["mousedown", "mouseup", "click"]) t.dispatchEvent(new MouseEvent(ty, { bubbles: true }));
        return 1;
      })()`);
      if (!any) return true;
      await sleep(500);
      continue;
    }
    await key(cdp, 65, "KeyA", MOD.CTRL); await sleep(150);
    await key(cdp, 46, "Delete", 0); await sleep(300);
    await key(cdp, 87, "KeyW", MOD.CTRL); await sleep(600);
    await escape(cdp); await sleep(200);
  }
  return true;
}

// ‏**وسائطُ المجسّات الحيّة ومنفذُها**: المنطقُ في ports.mjs (دوالُّ خالصةٌ مختبَرة)، وهنا
// الأغلفةُ التي تطبع وتخرج بـ2 — «خطأٌ تشغيليّ» في عقد الخروج (0 قِيس · 1 تأكيدٌ فشل · 2 تشغيل).

/** قيمةُ عَلَمٍ أو خروجٌ بـ2 برسالةٍ تسمّي الشكلَ الصحيح. */
export function flagOrExit(argv, flag, fallback, example) {
  const r = flagValue(argv, flag, fallback, example);
  if (r.error) { console.error(`❌ ${r.error}`); process.exit(2); }
  return r.value;
}

/** رقمُ المنفذ من `--port` أو خروجٌ بـ2. يُقرأ أوّلَ المجسّ، ويُسأل عن حرّيّته قبل الإطلاق مباشرة. */
export function portArgOrExit(argv, fallback, max) {
  const r = parsePortArg(argv, fallback, max);
  if (r.error) { console.error(`❌ ${r.error}`); process.exit(2); }
  return r.port;
}

/**
 * المنفذُ حرٌّ **الآن** أو خروجٌ بـ2. يُستدعى قبيل `spawn` لا أوّلَ المجسّ: بينهما ثوانٍ من
 * عمليّات git قد يأخذ فيها غيرُنا المنفذ. ويبقى ضمانٌ ثانٍ بعده: `CDP.attach` يرمي «لا صفحة
 * workbench» إن اتّصل بدخيل.
 */
export async function assertPortFree(port, cleanup = () => {}, role = "") {
  const busy = await portBusy(port);
  if (busy) {
    cleanup(); // ما صنعه المجسُّ قبل السؤال (مستودعٌ زائل) لا يبقى بعد الخروج
    const free = await suggestFreePort();
    const lines = [`❌ المنفذ ${port}${role ? ` (${role})` : ""} غيرُ متاح: ${BUSY_REASON[busy] || busy}.`];
    if (busy === "EACCES") {
      lines.push("   النطاقاتُ التي يحجزها ويندوز (Hyper-V): netsh interface ipv4 show excludedportrange protocol=tcp");
      lines.push("   واختر منفذًا خارجها.");
    } else {
      lines.push(`   لمعرفة مَن يشغله: netstat -ano | findstr ":${port} "`);
    }
    lines.push(free
      ? `   أعِد التشغيل بمنفذٍ حرٍّ الآن (والتالي له حرٌّ أيضًا): --port ${free}`
      : "   أعِد التشغيل بمنفذٍ حرّ: --port N (لم يُعثَر على منفذٍ حرٍّ بين 9400 و9460)");
    console.error(lines.join("\n"));
    process.exit(2);
  }
}
