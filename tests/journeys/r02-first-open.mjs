// ‏r02 أوّلُ فتح [UXJ-01]: المبتدئةُ تريد أن تفهم أين هي وتبدأ. بملفّ مستخدمٍ جديدٍ لم يُمسّ.
import { sleep } from "./harness.mjs";
import { basename } from "node:path";
import { App, until } from "./app.mjs";

/** خطواتُ الجولة، وما يلزم أن يظهر غيرَ مقصوصٍ في بطاقة كلٍّ منها، زيادةً على عنوانها ووصفها [T461]. */
const STEPS = [["mihrab.step.shortcuts", "اختصاراتك تعمل بالعربية", ".monaco-button"], ["mihrab.step.arabic", "محرابك عربي"], ["mihrab.step.fontSize", "حجم الخط عندك"], ["mihrab.step.share", "انسخ شيفرتك", ".monaco-button", ".monaco-keybinding-key"]];
const VIEWS = [["explorer", "المستكشف", "explorer-view-icon"], ["search", "البحث", "search-view-icon"], ["scm", "التحكّم بالمصدر", "source-control-view-icon"], ["debug", "التشغيل", "run-view-icon"], ["extensions", "الإضافات", "extensions-view-icon"]];
const TOAST = ".notifications-toasts .notification-toast", ASK = "أتأذن لمحراب";

/** رسالةُ إصدارٍ جديد بعد القبول ⇒ ما فيها من خطأ، أو null. لا تصحّ إلّا لإصدارٍ أحدثَ من المثبَّت، وبرقم المثبَّت نفسِه. */
export function wrongOffer(notice, version) {
  const m = /صدر محراب\S* ([\d.]+) \(عندك ([\d.]+)\)/.exec(notice);
  if (!m) return /صدر محراب/.test(notice) ? `خبرُ إصدارٍ لم تُفهم صيغتُه: ${notice}` : null;
  if (m[2] !== version) return `تقول الرسالةُ «عندك ${m[2]}»، والمثبَّتُ ${version}`;
  return m[1].localeCompare(version, "en", { numeric: true }) > 0 ? null : `عُرض ${m[1]}، والمثبَّتُ ${version} ليس أقدمَ منه`;
}

/** من قال «نعم، افحص» يُجاب دائمًا: محدَّثٌ، أو إصدارٌ أحدث، أو تعذّر. */
export const ANSWER = /محرابك محدث \([^)]*\)|صدر محراب[^)]*\)|تعذر فحص الإصدارات[^.]*/;
export const answered = notice => ANSWER.test(notice);
/** ⇒ جملةُ الجواب وحدَها (مركزُ الإشعارات يحمل أنماطَه نصًّا)، وترمي إن كان الخبرُ كاذبًا. */
export function answer(notice, version) {
  const wrong = wrongOffer(notice, version);
  if (wrong) throw new Error(wrong);
  return notice.match(ANSWER)[0];
}

export default async function (step, { desktop, installer, installed }) {
  const version = /-(\d+\.\d+\.\d+)-/.exec(basename(installer))?.[1];
  const first = "r02-first", second = "r02-second";
  let app;
  const open = async dir => { await desktop.launch(installed, dir); app = await App.attach(desktop); await app.see(".gettingStartedContainer", "", 30000); };

  await step("start", { goal: "أن تفتح محرابًا أوّلَ مرّة", expect: "لا وميضَ بلونٍ آخر ولا نافذةَ إنجليزيّة قبل الواجهة. الصورُ المرقّمةُ متتابعةٌ أثناء الإقلاع، ووقتُ كلٍّ منها في السجلّ، فتكرارُها يعني أنّ الشاشةَ لم تتغيّر" }, async s => {
    s.did("فتحُ محراب"); await desktop.launch(installed, first);
    const t = Date.now();
    for (let i = 1; i <= 8; i++) { s.did(`الصورة ${i} بعد ${Date.now() - t}ms`); await s.shot(); await sleep(250); }
    app = await App.attach(desktop); await app.see(".gettingStartedContainer", "", 30000); await sleep(3000);
  });
  for (const [id, title, ...more] of STEPS) await step(`tour-${id.split(".").pop().toLowerCase()}`, { goal: "أن تتعلّم من جولة العربيّة", expect: `خطوةُ «${title}» مفتوحة، وشرحُها مقروءٌ بجانبها` }, async s => {
    s.did(`نقرُ الخطوة «${title}»`);
    const at = `.gettingStartedContainer .getting-started-step[data-step-id$="${id}"]`;
    if (!await app.count(`${at}.expanded`)) await app.click(at);
    await app.see(`${at}.expanded`); await sleep(1500);
    s.did(`بلا قصّ: ${await app.whole([".step-title", ".step-container", ...more].map(c => `${at} ${c}`), ".getting-started-step")}`);
    // الرابطُ تحت الخطوة الأخيرة يظهر معها، إلّا في صفحةٍ قصيرةٍ قد لا تتّسع لهما.
    if (id === STEPS.at(-1)[0]) s.did(await app.count(".gettingStartedContainer.height-constrained") ? "الرابطُ لم يُقَس: الصفحةُ قصيرة" : `الرابطُ بلا قصّ: ${await app.whole([".gettingStartedContainer .done-next-container .all-done"])}`);
  });
  await step("welcome-home", { goal: "أن ترى بقيّةَ صفحة الترحيب", expect: "بدءٌ وجولاتٌ بالعربيّة، وأوضحُ زرٍّ هو ما تحتاجه" }, async s => {
    s.did("«رجوع»"); await app.click(".gettingStartedContainer .prev-button"); await app.see(".gettingStartedContainer .gettingStartedSlideCategories .getting-started-category"); await sleep(1500);
    // الصفحةُ القصيرةُ أو الضيّقةُ تُخفي الترويسةَ كلَّها، فلا شعارَ يُقاس [T462].
    const hidden = await app.count(".gettingStartedContainer.height-constrained, .gettingStartedContainer.width-constrained");
    s.did(hidden ? "الشعارُ لم يُقَس: الصفحةُ قصيرةٌ أو ضيّقة" : `الشعارُ بلا قصّ: ${await app.whole([".gettingStartedContainer .mihrab-welcome-mark"])}`);
  });
  for (const [id, title, icon] of VIEWS) await step(`view-${id}`, { goal: "أن تعرف ما في الشريط الجانبيّ", expect: `لوحةُ ${title} مفتوحةٌ يمينًا، وفيها ما يقول ماذا تفعل وهي فارغة` }, async s => {
    s.did(`نقرُ أيقونة ${title}`);
    await app.click(`.part.activitybar .action-label[class*="${icon}"]`);
    await app.see(`.part.activitybar .action-item.checked .action-label[class*="${icon}"]`); await app.see(".part.sidebar .composite.viewlet"); await sleep(id === "extensions" ? 5000 : 1500); // أيقوناتُ المتجر من الشبكة
  });
  await step("not-asked-yet", { goal: "ألّا تُقاطَع في أوّل جلسة", expect: "لا سؤالَ عن فحص الإصدارات حتى الآن" }, async s => {
    s.did("نقرُ الجرس"); if ((await app.notices()).includes(ASK)) throw new Error("سُئلت عن فحص الإصدارات في أوّل جلسة");
  });
  await step("close", { goal: "أن تغلقه", expect: "يُغلق بلا سؤال" }, async s => { s.did("إغلاقُ النافذة"); await app.quit(); });
  await step("reopen", { goal: "أن تعود إليه", expect: "يفتح بلا خطأ، والترحيبُ مفهومٌ لمن رآه أمس" }, async s => { s.did("فتحُه ثانيةً"); await open(first); await sleep(5000); });
  await step("updater-silent", { goal: "ألّا تُسأل ومحرابٌ يحدّث نفسَه", expect: "لا سؤالَ عن فحص الإصدارات في مركز الإشعارات" }, async s => {
    await sleep(10000); s.did("نقرُ الجرس"); if ((await app.notices()).includes(ASK)) throw new Error("سُئلت عن فحص الإصدارات مع وجود المحدِّث المدمج");
  });
  await step("consent-no", { goal: "أن تُسأل قبل فحص الإصدارات، وترفض", expect: "سؤالٌ واضحٌ بزرَّين، ويختفي بعد «لا، شكرًا»" }, async s => {
    await app.see(TOAST, ASK, 30000); await s.shot();
    s.did("«لا، شكرًا»"); await app.click(`${TOAST} .monaco-button`, "لا، شكرًا"); await app.gone(TOAST, ASK);
  });
  await step("consent-remembered", { goal: "ألّا تُسأل مرّتين", expect: "لا سؤالَ بعد الفتح الثالث" }, async s => {
    s.did("إغلاقٌ ثمّ فتح"); await app.quit(); await open(first); await sleep(12000);
    s.did("نقرُ الجرس"); if ((await app.notices()).includes(ASK)) throw new Error("أُعيد سؤالُ الإذن بعد جوابه");
  });
  await step("consent-yes", { goal: "أن تقبل السؤالَ على جهازٍ آخر", expect: "يختفي السؤال، ويُجاب: محدَّثٌ، أو إصدارٌ أحدثُ من المثبَّت، أو تعذّر الفحص — وبرقم المثبَّت الصحيح" }, async s => {
    s.did("فتحُه بملفّ مستخدمٍ جديد، ثمّ إغلاقُه وفتحُه"); await app.quit(); await open(second); await sleep(6000); await app.quit(); await open(second);
    await app.see(TOAST, ASK, 30000); await s.shot();
    s.did("«نعم، افحص»"); await app.click(`${TOAST} .monaco-button`, "نعم، افحص"); await app.gone(TOAST, ASK);
    s.did("نقرُ الجرس"); const notice = await until("جواب «نعم، افحص»", async () => { const n = await app.notices(); return answered(n) && n; }, 25000, 1000);
    s.did(`الجواب: ${answer(notice, version)}`);
  });
  await step("close-last", { goal: "أن تغلقه", expect: "يُغلق بلا سؤال" }, () => app.quit());
}
