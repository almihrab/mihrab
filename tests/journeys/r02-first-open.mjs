// ر02 أوّلُ فتح [UXJ-01]: المبتدئةُ تريد أن تفهم أين هي وتبدأ. بملفّ مستخدمٍ جديدٍ لم يُمسّ.
import { sleep } from "./harness.mjs";
import { App } from "./app.mjs";

const STEPS = [["mihrab.step.shortcuts", "اختصاراتك تعمل بالعربية"], ["mihrab.step.arabic", "محرابك عربي"], ["mihrab.step.fontSize", "حجم الخط عندك"], ["mihrab.step.share", "انسخ شيفرتك"]];
const VIEWS = [["explorer", "المستكشف", "explorer-view-icon"], ["search", "البحث", "search-view-icon"], ["scm", "التحكّم بالمصدر", "source-control-view-icon"], ["debug", "التشغيل", "run-view-icon"], ["extensions", "الإضافات", "extensions-view-icon"]];
const TOAST = ".notifications-toasts .notification-toast", ASK = "أتأذن لمحراب";

export default async function (step, { desktop, installed }) {
  const first = "r02-first", second = "r02-second";
  let app;
  const open = async dir => { await desktop.launch(installed, dir); app = await App.attach(desktop); await app.see(".gettingStartedContainer", "", 30000); };

  await step("start", { goal: "أن تفتح محرابًا أوّلَ مرّة", expect: "لا وميضَ بلونٍ آخر ولا نافذةَ إنجليزيّة قبل الواجهة. الصورُ المرقّمةُ متتابعةٌ أثناء الإقلاع" }, async s => {
    s.did("فتحُ محراب"); await desktop.launch(installed, first);
    for (let i = 0; i < 8; i++) { await s.shot(); await sleep(250); }
    app = await App.attach(desktop); await app.see(".gettingStartedContainer", "", 30000); await sleep(3000);
  });
  for (const [id, title] of STEPS) await step(`tour-${id.split(".").pop().toLowerCase()}`, { goal: "أن تتعلّم من جولة العربيّة", expect: `خطوةُ «${title}» مفتوحة، وشرحُها مقروءٌ بجانبها` }, async s => {
    s.did(`نقرُ الخطوة «${title}»`);
    const at = `.gettingStartedContainer .getting-started-step[data-step-id$="${id}"]`;
    if (!await app.count(`${at}.expanded`)) await app.click(at);
    await app.see(`${at}.expanded`); await sleep(1500);
  });
  await step("welcome-home", { goal: "أن ترى بقيّةَ صفحة الترحيب", expect: "بدءٌ وجولاتٌ بالعربيّة، وأوضحُ زرٍّ هو ما تحتاجه" }, async s => {
    s.did("«رجوع»"); await app.click(".gettingStartedContainer .prev-button"); await app.see(".gettingStartedContainer .gettingStartedSlideCategories .getting-started-category"); await sleep(1500);
  });
  for (const [id, title, icon] of VIEWS) await step(`view-${id}`, { goal: "أن تعرف ما في الشريط الجانبيّ", expect: `لوحةُ ${title} مفتوحةٌ يمينًا، وفيها ما يقول ماذا تفعل وهي فارغة` }, async s => {
    s.did(`نقرُ أيقونة ${title}`);
    await app.click(`.part.activitybar .action-label[class*="${icon}"]`);
    await app.see(`.part.activitybar .action-item.checked .action-label[class*="${icon}"]`); await app.see(".part.sidebar .composite.viewlet"); await sleep(1500);
  });
  await step("not-asked-yet", { goal: "ألّا تُقاطَع في أوّل جلسة", expect: "لا سؤالَ عن فحص الإصدارات حتى الآن" }, async () => {
    if (await app.count(TOAST, ASK)) throw new Error("سُئلت عن فحص الإصدارات في أوّل جلسة");
  });
  await step("close", { goal: "أن تغلقه", expect: "يُغلق بلا سؤال" }, async s => { s.did("إغلاقُ النافذة"); await app.quit(); });
  await step("reopen", { goal: "أن تعود إليه", expect: "يفتح بلا خطأ، والترحيبُ مفهومٌ لمن رآه أمس" }, async s => { s.did("فتحُه ثانيةً"); await open(first); await sleep(5000); });
  await step("consent-no", { goal: "أن تُسأل قبل أيّ اتّصالٍ بالشبكة، وترفض", expect: "سؤالٌ واضحٌ بزرَّين، ويختفي بعد «لا، شكرًا»" }, async s => {
    await app.see(TOAST, ASK, 30000); await s.shot();
    s.did("«لا، شكرًا»"); await app.click(`${TOAST} .monaco-button`, "لا، شكرًا"); await app.gone(TOAST, ASK);
  });
  await step("consent-remembered", { goal: "ألّا تُسأل مرّتين", expect: "لا سؤالَ بعد الفتح الثالث" }, async s => {
    s.did("إغلاقٌ ثمّ فتح"); await app.quit(); await open(first); await sleep(12000);
    if (await app.count(TOAST, ASK)) throw new Error("أُعيد سؤالُ الإذن بعد جوابه");
  });
  await step("consent-yes", { goal: "أن تقبل السؤالَ على جهازٍ آخر", expect: "يختفي السؤالُ بلا رسالة خطأ" }, async s => {
    await app.quit(); await open(second); await sleep(6000); await app.quit(); await open(second);
    s.did("«نعم، افحص»"); await app.click(`${TOAST} .monaco-button`, "نعم، افحص", { ms: 30000 }); await app.gone(TOAST, ASK); await sleep(4000);
    if (await app.count(TOAST, "تعذّر")) throw new Error(`بعد القبول: ${await app.text(TOAST)}`);
  });
  await step("close-last", { goal: "أن تغلقه", expect: "يُغلق بلا سؤال" }, () => app.quit());
}
