// حالاتُ مِجَسّ الهاتف وحُكمُه [T392]، بلا إطلاق: يستعملها phone_web.live.mjs، وتختبرها phone_web_rules.test.mjs.
//
// كلُّ حالةٍ صفحةٌ مستقلّة: جهازٌ (‏mobile وحجمُ شاشته) وخطواتٌ متتابعة. ولكلّ خطوةٍ ما يُنتظر أن يُرى بعدها كلَّه.
// والأرقامُ مكتوبةٌ هنا لا مقروءةٌ من الشيفرة: لو تغيّر حجمُ خطّ الهاتف بلا قصدٍ احمرّ المِجَسّ.

export const PHONE_FONT = "13px";
export const PHONE_TERM = "11px";   // [T1188]
export const DESKTOP_FONT = "15px";
export const LATE_FONT = "21px";   // ما تسجّله phone/late

const PHONE = { phone: true, font: PHONE_FONT };
const NOT_PHONE = { phone: false, font: DESKTOP_FONT };
const size = (w, h, sw = w, sh = h) => ({ w, h, sw, sh });
const TALL = size(411, 914);

/**
 * ‏`alone`: لها خادمٌ وحدَها، فما تثبّته لا يبلغ غيرَها.
 * ‏`steps[].do`: ‏size (حجمُ النافذة والشاشة)، أو terminal، أو install، أو open (ملفّ)، أو set (إعدادٌ في مستوى المستخدم)، أو key، أو reload. والأولى بلا فعل.
 * ‏`see`: ‏phone الصنفُ على المنضدة، وfont خطُّ المحرّر، وterm خطُّ الطرفيّة، وdir اتّجاهُ السطر، وkeys كم مرّةً عمل اختصارٌ شرطُه mihrabPhone، وlost كم
 * مرّةً غاب الصنفُ والصفحةُ ذاهبة.
 */
export const CASES = [
  { id: "phone", name: "هاتف", mobile: true, at: TALL, steps: [
    { name: "طولًا", see: PHONE },
    { name: "مفتاحُ السياق: اختصارٌ شرطُه mihrabPhone يعمل", do: { key: true }, see: { keys: 1 } },
    { name: "مُدارًا", do: { size: size(914, 411) }, see: PHONE },
    { name: "مُدارًا ولوحةُ المفاتيح مفتوحة", do: { size: size(914, 200, 914, 411) }, see: PHONE },
    { name: "طولًا ولوحةُ المفاتيح مفتوحة، أو الشاشةُ مقسومة", do: { size: size(411, 450, 411, 914) }, see: PHONE },
  ] },
  { id: "fold", name: "هاتفٌ مطويٌّ والطرفيّةُ مفتوحة", mobile: true, at: TALL, steps: [
    { name: "مطويًّا", do: { terminal: true }, see: { ...PHONE, term: PHONE_TERM } },
    { name: "فُتح", do: { size: size(720, 840) }, see: { ...NOT_PHONE, term: DESKTOP_FONT } },
    { name: "وهو مفتوحٌ لا يعمل اختصارُه", do: { key: true }, see: { keys: 0 } },
    { name: "ثمّ طُوي", do: { size: TALL }, see: { ...PHONE, term: PHONE_TERM } },
    { name: "فعاد اختصارُه", do: { key: true }, see: { keys: 1 } },
  ] },
  { id: "late", name: "إضافةٌ تسجّل حجمَ خطٍّ والطرفيّةُ مفتوحة", mobile: true, at: TALL, alone: true, steps: [
    { name: "قبلها", do: { terminal: true }, see: { ...PHONE, term: PHONE_TERM } },
    { name: "بعدها يبقى خطُّ الهاتف", do: { install: true }, see: { ...PHONE, term: PHONE_TERM } },
    { name: "وفُتح الهاتف: قيمةُ الإضافة", do: { size: size(720, 840) }, see: { phone: false, font: LATE_FONT, term: LATE_FONT } },
  ] },
  { id: "alif", name: "هاتفٌ وملفُّ ألف", mobile: true, at: TALL, steps: [
    { name: "من اليمين وبخطّ الهاتف", do: { open: "a.alif" }, see: { ...PHONE, dir: "rtl" } },
  ] },
  // المحرّرُ قبل الطرفيّة: تغطّيه حين تُفتح على الهاتف، فلا يُعاد رسمُه ويُقرأ خطُّه القديم.
  { id: "own", name: "هاتفٌ وإعدادٌ من المستخدم", mobile: true, at: TALL, steps: [
    { name: "قبله", see: PHONE },
    { name: "كبّر الخطَّ والملفُّ مفتوح: إعدادُه يغلب", do: { set: { key: "editor.fontSize", value: 18 } }, see: { phone: true, font: "18px" } },
    { name: "ثمّ فتح الطرفيّة: خطُّها كما هو", do: { terminal: true }, see: { phone: true, term: PHONE_TERM } },
    { name: "وكبّره وهي مفتوحة: إعدادُه يغلب", do: { set: { key: "terminal.integrated.fontSize", value: 16 } }, see: { phone: true, term: "16px" } },
  ] },
  { id: "reload", name: "هاتفٌ يعيد التحميل", mobile: true, at: TALL, steps: [
    { name: "قبله", see: PHONE },
    { name: "لا يزول الوضعُ والصفحةُ ظاهرة", do: { reload: true }, see: { lost: 0 } },
    { name: "وبعده يعود", do: { open: "a.js" }, see: PHONE },
  ] },
  { id: "tablet", name: "جهازٌ لوحيّ", mobile: true, at: size(800, 1280), steps: [
    { name: "طولًا", do: { terminal: true }, see: { ...NOT_PHONE, term: DESKTOP_FONT } },
    { name: "ولا يعمل اختصارُه", do: { key: true }, see: { keys: 0 } },
    { name: "مُدارًا ولوحةُ المفاتيح مفتوحة", do: { size: size(1280, 400, 1280, 800) }, see: NOT_PHONE },
    { name: "بنصف الشاشة", do: { size: size(400, 1280, 800, 1280) }, see: NOT_PHONE },
  ] },
  { id: "desktop", name: "حاسوبٌ بنافذةٍ ضيّقة", mobile: false, at: size(411, 914, 1920, 1080), steps: [
    { name: "لا أثرَ للهاتف", do: { terminal: true }, see: { ...NOT_PHONE, term: DESKTOP_FONT } },
    { name: "ولا يعمل اختصارُه", do: { key: true }, see: { keys: 0 } },
  ] },
];

const NAMES = { phone: "وضعُ الهاتف", font: "خطُّ المحرّر", term: "خطُّ الطرفيّة", dir: "اتّجاهُ السطر", keys: "مرّاتُ عمل الاختصار", lost: "مرّاتُ غياب الوضع والصفحةُ ظاهرة" };
const say = v => v === true ? "يعمل" : v === false ? "لا يعمل" : v ?? "لا شيء";

/** ⇒ ما خالف المنتظَر نصًّا، أو "" إن طابق كلُّه. مفتاحٌ لم يُقَس مخالفةٌ لا نجاح. */
export function mismatch(see, got) {
  return Object.entries(see).filter(([k, v]) => !Object.is(got?.[k], v))
    .map(([k, v]) => `${NAMES[k]}: قُرئ ${say(got?.[k])} والمنتظَر ${say(v)}`).join(" · ");
}

/**
 * يقرأ حتّى يطابق المنتظَر قراءتين متتاليتين، أو تنقضي المهلة ⇒ "" أو المخالفة. القراءتان لأنّ القيمةَ الصحيحة قد تمرّ عابرةً قبل
 * أن يصل ما يغلبها.
 */
export async function settle(read, see, { timeout = 20000, every = 500, sleep }) {
  let bad = "لم يُقرأ شيء", good = 0;
  for (let waited = 0; ; waited += every) {
    bad = mismatch(see, await read());
    good = bad ? 0 : good + 1;
    if (good === 2) return "";
    if (waited >= timeout) return bad;
    await sleep(every);
  }
}
