"use strict";
/**
 * [AC-02] أداةُ التقاط لون التطبيق — لوحةُ ويبٍ يختار فيها المستخدمُ اللونَ بيده بدل كتابة ‏‎#RRGGBB‎:
 * مربّعُ تشبّعٍ وإضاءة، وشريطُ درجة، وقطّارةٌ تلتقط لونًا من الشاشة (‏`EyeDropper` حيث يدعمه المضيف)،
 * وخانةُ الكود لمن يريد الكتابة، والألوانُ الجاهزة.
 *
 * ‏**المعاينةُ حيّة**: كلُّ تغييرٍ يُرسَل إلى الامتداد فيطبّقه على الواجهة، ويعيد اللونَ المعتمَد فعلًا في
 * السمتين بعد تقريبه فيراه المستخدم قبل الاعتماد. والإغلاقُ بلا «اعتماد» يعيد ما كان.
 *
 * ‏**الألوانُ الجاهزة تختار اللونَ نفسَه** لا كودَه: لكلّ لونٍ قيمتان مضبوطتان (داكنةٌ وفاتحة)، وكودُ إحداهما
 * لونًا مخصَّصًا يُقرَّب في السمة الأخرى إلى غير قيمتها. فالضغطُ عليه يعاين اللونَ الجاهز، وأيُّ تغييرٍ بعده
 * (سحبٌ أو كودٌ أو قطّارة) يجعله مخصَّصًا.
 *
 * ‏**[AC-03/04] والمظهرُ معه**: «زجاج» أو «مُصمَت» (يطفئ الزجاجَ والتوهّجَ فتصير البطاقاتُ مُصمَتة)، ومنزلقا قوّةِ
 * التوهّج والشفافيّة. واللونُ والمظهرُ **حالٌ واحدة**: كلُّ رسالةٍ تحملهما، فتُعايَن وتُعتمَد وتُلغى معًا. والشفافيّةُ تُعرَض
 * كما تُرى — ما يظهر من خلال البطاقة، ‏= ‎100‎ − كثافتِها — لا الكثافةُ التي يكتبها الإعداد. وما يُخفِّفه محرابُ من التوهّج
 * كي يبقى النصُّ مقروءًا يُقال تحت المنزلقين، لكلّ سمة.
 *
 * ‏**أداةٌ واحدة**: طلبُها وهي مفتوحةٌ يُبرزها ويُرجع وعدَها — أداتان تحفظ الثانيةُ معاينةَ الأولى «سابقًا» فيبقى
 * لونٌ أُلغي مرّتين (مراجعةُ الشيفرة). ‏**وتحفظ حالَها حين يُخفى تبويبُها** (‏retainContextWhenHidden): كانت تُبنى من
 * البداية فيُعتمَد غيرُ ما تراه الواجهة.
 *
 * ‏**[9b] ولونُ المحرّر فيها**: مفتاحٌ أعلاها «التطبيق | المحرّر»، وفي المحرّر «الداكنة | الفاتحة» — الأدواتُ نفسُها تضبط لونَ
 * محرّر السمة المختارة، و«لونُ السمة» يُفرغه. والحالُ الواحدةُ تحمله أيضًا (‏`editor: { dark, light }`، منذ أوّل تغييرٍ فيه
 * لا قبله): يُعايَن ويُعتمَد ويُلغى مع اللون والمظهر. وتحت «سيظهر هكذا» مثالُ كودٍ للسمة المختارة ‏[THM-01i]: ألوانُه من
 * الامتداد بما سيُرسَم فعلًا (‏sampleOf)، لا من الواجهة.
 *
 * الوحدةُ لا تعرف الإعدادات: الحسابُ والكتابةُ في accent-color.js، وهنا الواجهةُ والرسائلُ فقط.
 * ولا تستورد شيئًا من العقدة، فتعمل في مضيف المتصفّح كما على المكتب.
 */

const { randomNonce } = require("./help-panel.js");
const { plain } = require("./plain-text.js");

const PANEL_TYPE = "mihrab.accentPicker";
const PANEL_TITLE = "ألوانُ محراب";
const PREVIEW_DELAY_MS = 150;

const COPY = {
  title: "اختر لونَ التطبيق",
  hint: "اسحب في المربّع والشريط، أو التقط لونًا من الشاشة، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار؛ واختر تحتها مظهرَ البطاقات: زجاجًا أو مُصمَتًا.",
  hintNoDropper: "اسحب في المربّع والشريط، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار؛ واختر تحتها مظهرَ البطاقات: زجاجًا أو مُصمَتًا.",
  // ‏[T1173] في بناءٍ بلا زجاجٍ لا مظهرَ للبطاقات يُختار.
  hintNoGlass: "اسحب في المربّع والشريط، أو التقط لونًا من الشاشة، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار.",
  hintNoDropperNoGlass: "اسحب في المربّع والشريط، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار.",
  keys: "الأسهمُ الأفقيّةُ للتشبّع والعموديّةُ للإضاءة، وShift لخطوةٍ أكبر.",
  area: "التشبّعُ والإضاءة",
  areaRole: "مربّعُ ألوان",
  saturation: "التشبّع",
  brightness: "الإضاءة",
  hue: "درجةُ اللون",
  hueNames: ["أحمر", "برتقاليّ", "أصفر", "أخضرُ مصفرّ", "أخضر", "أخضرُ مزرقّ", "سماويّ", "أزرق", "نيليّ", "بنفسجيّ", "أرجوانيّ", "ورديّ"],
  hex: "الكود",
  now: "النصفُ الأعلى ما اخترتَه، والأسفلُ ما سيظهر في السمة الحاليّة.",
  eyedropper: "التقط من الشاشة",
  presets: "ألوانٌ جاهزة",
  result: "سيظهر هكذا",
  dark: "في الداكنة",
  light: "في الفاتحة",
  currentTheme: "(الحاليّة)",
  preset: "لونٌ جاهز، مضبوطٌ مسبقًا للسمتين.",
  exact: "يظهر كما اخترتَه في السمتين.",
  adjustedIn: "عُدِّل {where} كي يبقى النصُّ فوقه مقروءًا.",
  both: "في السمتين",
  darker: "أغمق",
  lighter: "أفتح",
  impossible: "لا يمكن جعلُ هذا اللون مقروءًا في السمتين — جرّب لونًا أفتح أو أقلَّ تشبّعًا.",
  // ‏[9b] على المحرّر و«اعتماد» معطَّلٌ بلون التطبيق: يُقال لماذا (مراجعةُ الشيفرة).
  accentUnreadable: "لا يُعتمَد شيء: لونُ التطبيق المختارُ لا يمكن جعلُه مقروءًا في السمتين — عُد إلى «التطبيق» وغيّره.",
  badHex: "الصيغة: ‎#RRGGBB‎ أو ‎#RGB‎، مثل ‎#3A7BD5‎",
  temporary: "ما تراه معاينة: «إلغاء» أو إغلاقُ التبويب يعيد ما كان — الألوانَ والمظهر.",
  // ‏[T1173] في بناءٍ بلا زجاجٍ لا يظهر قسمُ «المظهر»، فلا يُسمّى.
  temporaryNoGlass: "ما تراه معاينة: «إلغاء» أو إغلاقُ التبويب يعيد الألوانَ كما كانت.",
  look: "المظهر",
  glass: "زجاج",
  solid: "مُصمَت",
  reset: "الافتراضيّ",
  solidHint: "بطاقاتٌ مُصمَتةٌ بلا شفافيّةٍ ولا توهّج — ولونُ التطبيق باقٍ في الحوافّ والأزرار وشريط الحالة.",
  glow: "قوّةُ التوهّج",
  clarity: "شفافيّةُ البطاقات",
  softened: "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: {where}.",
  softenedTo: "{theme} {n}",
  ceiling: "{n} حدًّا أعلى",
  locked: "يضبطه إعدادُ مساحة العمل — غيّره هناك: {what}.",
  unavailable: "لا يظهر الزجاجُ إلّا مع سِمتَي محراب والواجهةِ الحديثة — ويُحفَظ اختيارُك لهما.",
  windowLink: "شفافيّةُ النافذة نفسِها في الإعدادات (تحتاج إعادةَ تشغيل)",
  accept: "اعتماد",
  cancel: "إلغاء",
  // ‏[9b] لونُ المحرّر.
  target: "ما تلوّنه",
  targetAccent: "التطبيق",
  targetEditor: "المحرّر",
  titleEditor: "اختر لونَ المحرّر",
  hintEditor: "لكلّ سمةٍ لونُ محرّرها: اختر السمة، ثمّ اسحب في المربّع والشريط أو التقط لونًا من الشاشة أو اكتب كودَه.",
  hintEditorNoDropper: "لكلّ سمةٍ لونُ محرّرها: اختر السمة، ثمّ اسحب في المربّع والشريط أو اكتب كودَه.",
  // يُضاف إلى التلميح مع سِمتَي محراب وحدهما: في غيرهما لا يتلوّن شيء (مراجعةُ التجربة).
  hintEditorLive: "تتلوّن السمةُ الحاليّةُ وأنت تختار، وتحت «سيظهر هكذا» مثالُ كودٍ للسمة التي تضبط لونَها.",
  edTheme: "لأيّ سمة",
  resetFor: "أرجِع محرّرَ {theme} إلى لونِ السمة",
  notApplied: "لا يُطبَّق",
  themeColor: "لونُ السمة",
  // ‏[THM-01i] مثالُ الكود: عنوانُه، ووصفُه لقارئ الشاشة (نصُّ المثال نفسُه لا يُقرأ).
  sample: "مثالُ كودٍ في {theme}",
  sampleAria: "مثالُ كودٍ في {theme}: كلمةٌ مفتاحيّةٌ ونصٌّ عربيٌّ وتعليق، وفيه نتيجةُ بحثٍ ونصٌّ محدّد.",
  fromLegacy: "(من الإعداد القديم)",
  edExact: "يظهر كما اخترتَه.",
  edAdjusted: "عُدِّل اللونُ {where} كي تبقى ألوانُ الكود فوقه مقروءة.",
  // ‏[THM-01b] مع محرّرٍ مخصَّصٍ يُطبَّق في السمة المختارة: ما يتبعه من المجموعتين، وما تُرك منهما لأنّ المستخدمَ كتب مفتاحًا
  // منها (لا نكتب منها شيئًا — مراجعةُ التجربة)، وما كتبه من التوابع الأخرى. و‏{where} اسمُ السمة في الجملة الأولى حين
  // يُطبَّق محرّرٌ مخصَّصٌ في الأخرى أيضًا، قبل الفعل لا بينه وبين فاعله: «وفي الداكنة يتبعه…» ‏[T16]. ولا يكون إلّا في جملةٍ
  // قد تأتي أوّلًا (هذه الثلاث وedSelFindLeft؛ وedSelLeft بعد edFollowFind دائمًا)، فجملةٌ بعدها لا تحمله فارغًا يُنسى (مراجعةُ الشيفرة).
  edFollow: "و{where}يتبعه التحديدُ وتظليلُ الكلمة ونتائجُ البحث، بشفافيّةٍ تُبقيها ظاهرةً والكودَ تحتها مقروءًا.",
  edFollowSel: "و{where}يتبعه التحديدُ وتظليلُ الكلمة، بشفافيّةٍ تُبقيهما ظاهرَين والكودَ تحتهما مقروءًا.",
  edFollowFind: "و{where}تتبعه نتائجُ البحث، بشفافيّةٍ تُبقيها ظاهرةً والكودَ تحتها مقروءًا.",
  // ما كتبه بلونه يظهر بلونه، وما لم يكتبه من المجموعة يبقى على السمة — لا «تبقى المجموعةُ على السمة» ولونُه أمامه
  // (مراجعةُ التجربة). والسببُ في صدرها وما كتبه بعده، ثمّ ما يبقى وما يُحذف (مراجعةُ التجربة). و‏{keys} كلُّ ما كتبه منها
  // (‏editorLeft). و‏{term} تحديدُ الطرفيّة: لا يُكتب ومجموعةُ التحديد للسمة، فيُقال هنا ما لم يكتبه هو (فهو في قائمة التوابع)
  // ولم يمنعه نصُّ الطرفيّة أو خلفيّتُها أيضًا (فتقوله جملتُها بشرطَيه — مراجعةُ التجربة). وهو في آخرها لا مع ما كتبه ‏[T202]:
  // «كتبتَ منها» لا يشمل ما لم يكتبه.
  edSelLeft: "ولا يتبعه التحديدُ وتظليلُ الكلمة، لأنّك كتبتَ منها بنفسك في ‎workbench.colorCustomizations‎: {keys}. وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها{term}.",
  edSelTerm: "، ومعها تحديدُ الطرفيّة",
  // ‏[T13] والمجموعتان متروكتان معًا: جملةٌ واحدةٌ بكلّ ما كتبه منهما، لا جملتان تعيدان السببَ وما يبقى وما يُحذف.
  edSelFindLeft: "و{where}لا يتبعه التحديدُ وتظليلُ الكلمة ونتائجُ البحث، لأنّك كتبتَ منها بنفسك في ‎workbench.colorCustomizations‎: {keys}. وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها{term}.",
  // ‏[THM-01c-3] الشريطان في جملةٍ مستقلّة لا تُطيل ما قبلها (قرارُ المالك، بأسمائهما للمستخدم): يتبعان، أو تُركا لأنّه كتب
  // خلفيّةَ أحدهما (‏{keys} كلُّ ما كتبه منهما). وإطاراهما له ولا يمنعانهما، فيُقالان حين يتبعان (‏edBandBorder).
  edBands: "ويتبعه شريطُ السطر الذي تنتقل إليه ومنطقةُ البحث في التحديد.",
  edBandsLeft: "ولا يتبعه شريطُ السطر الذي تنتقل إليه ومنطقةُ البحث في التحديد، لأنّك كتبتَ منهما بنفسك في ‎workbench.colorCustomizations‎: {keys}. وما لم تكتبه منهما يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه ليتبعاه.",
  // ‏[T13] وبعد جملة مجموعةٍ متروكة: قالت تلك أين كتب وما يبقى على السمة، فلا تُعاد (قرارُ المالك). ووحدها تبقى كاملة.
  edBandsAlso: "ولا يتبعه كذلك شريطُ السطر الذي تنتقل إليه ومنطقةُ البحث في التحديد، لأنّك كتبتَ منهما: {keys}؛ احذف ما كتبتَه ليتبعاه.",
  edBandBorder: "وما كتبتَه من إطارَي الشريطين يبقى كما هو: {keys}. والإطارُ لا يمنعهما أن يتبعاه، فهو لا يغطّي الكود.",
  edFindLeft: "ولا تتبعه نتائجُ البحث، لأنّك كتبتَ منها بنفسك في ‎workbench.colorCustomizations‎: {keys}. وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها.",
  // ‏terminal.foreground ليس تابعًا: يمنع خلفيّةَ الطرفيّة وتحديدَها أن يتبعا (مراجعتا التجربة والشيفرة). ومعه خلفيّتُها: يُقالان
  // معًا، فحذفُ أحدهما وحده لا يجعلهما يتبعان (مراجعةُ التجربة). و‏terminal.background وحدَه يمنع تحديدَها أيضًا (يُرسم فوق
  // خلفيّةٍ لم تُقَس عليها الطبقات). ‏[T202] والسببُ أوّلًا والطرفيّةُ باسمها (لا ضميرَ يعود على «الخلفيّة»)، ثمّ ‏{follow}:
  // الخلفيّةُ وتحديدُها؛ أو الخلفيّةُ وتحديدُها، والتحديدُ بشرط حذف ما كتبه من التحديد وتظليل الكلمة أيضًا إن كانت مجموعتُه
  // متروكة؛ أو الخلفيّةُ وحدها إن كتب تحديدَها هو (فهو في قائمة التوابع) — (مراجعتا التجربة والشيفرة). وخلفيّتُها بلا نصّها
  // وتحديدُها كتبه هو: لا جملةَ لها، فالخلفيّةُ في قائمة التوابع ككلّ ما كتبه (‏bgSentence في ‏edTail).
  edTermLeft: "وكتبتَ بنفسك لونَ نصّ الطرفيّة ‎terminal.foreground‎؛ احذفه {follow}.",
  edTermBothLeft: "وكتبتَ بنفسك لونَ نصّ الطرفيّة ‎terminal.foreground‎ وخلفيّتَها ‎terminal.background‎؛ احذفهما معًا {follow}.",
  edTermBgLeft: "وكتبتَ بنفسك خلفيّةَ الطرفيّة ‎terminal.background‎؛ احذفها {follow}.",
  edTermFollowBoth: "لتتبعه خلفيّةُ الطرفيّة وتحديدُها",
  edTermFollowBg: "لتتبعه خلفيّةُ الطرفيّة",
  edTermFollowSel: "لتتبعه خلفيّةُ الطرفيّة، ويتبعه تحديدُها حين تحذف أيضًا ما كتبتَه من التحديد وتظليلِ الكلمة",
  edLeft1: "ويبقى ‎{key}‎ كما كتبتَه بنفسك فلا يتبعه.",
  edLeftMany: "ويبقى ما كتبتَه بنفسك كما هو فلا يتبعه: {keys}.",
  inTheme: "في {theme} ",
  edBlocked: "لا يُطبَّق لونُ المحرّر في {theme}: كتبتَ ‎{key}‎ بنفسك في ‎workbench.colorCustomizations‎ — احذفه ليعمل.",
  bothThemes: "السمتين",
  // ‏[AC-09] ما كتبه المستخدمُ أعلى الملفّ فمنع لونَ التطبيق: مفتاحُه هو (ما يحذفه)، بلا سمة (يمنع السمتين معًا)، وبلا عدد.
  accBlocked1: "لا يُطبَّق لونُ التطبيق على ‎{key}‎: كتبتَه بنفسك في ‎workbench.colorCustomizations‎ — احذفه ليعمل.",
  accBlocked2: "لا يُطبَّق لونُ التطبيق على ‎{key1}‎ و‎{key2}‎: كتبتَهما بنفسك في ‎workbench.colorCustomizations‎ — احذفهما ليعمل.",
  accBlockedMany: "لا يُطبَّق لونُ التطبيق كاملًا: كتبتَ بنفسك في ‎workbench.colorCustomizations‎ مفاتيحَ منه — احذفها ليعمل كاملًا: {keys}",
  // ‏[AC-10] ما تُرك للسمة من أزواجها (يُسمّى: خلفيّةٌ أو نصٌّ بحسب ما كتب)، والتوهّجُ الذي يتبع ‏focusBorder.
  accLeft1: "وتُرك ‎{key}‎ للسمة أيضًا ليناسب لونَك.",
  accLeftMany: "وتُرك للسمة أيضًا ليناسب لونَك: {keys}.",
  accGlow: "والتوهّجُ حول ما عليه التركيز يأخذ لونَك المكتوب لا لونَ التطبيق، ولا يغيّره منزلقُ قوّة التوهّج.",
  edThemeOff: "لا يظهر لونُ المحرّر إلّا مع سِمتَي محراب — ويُحفَظ اختيارُك لهما.",
  themeDark: "الداكنة",
  themeLight: "الفاتحة",
};

/** يهرب النصَّ لإدراجه في HTML. */
function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

/**
 * ‏[AC-04] مدى المظهر كما يكتبه الإعداد: الكثافةُ ‏`opacity` (‏modernUIFrostedGlassOpacity) بين ‏`min` و‏`max`، والشفافيّةُ
 * المعروضةُ ‏`offset − opacity` (‏= ‎100‎ − كثافةِ البطاقة: ‏`45% + opacity − 80%` في الورقة). يمرّره ‏accent-color.js من نموذجه.
 */
const LOOK_MODEL = Object.freeze({ min: 50, max: 100, offset: 135 });
const START_LOOK = Object.freeze({ frosted: true, opacity: 80, glow: 100 });

/**
 * ‏`start`: ‏`{ hex, preset, look? }` — اللونُ الذي تبدأ منه الأداة، و‏`preset` معرّفُ لونٍ جاهزٍ إن كان هو، و‏`look`
 * ‏`{ frosted, opacity, glow }` المظهرُ الحاليّ، و‏`noGlass` بناءٌ بلا زجاج: لا يظهر قسمُ «المظهر» [T1173]. ‏`presets`: ‏`[{ id, label, dark, light }]`. ‏`model`: مدى المظهر (‏LOOK_MODEL).
 * ‏[9b] ‏`start.target`: ‏`"editor"` تبدأ على لون المحرّر. ‏`start.editor`: ‏`{ dark, light, from, themeEditor, fit, blocked, left, themeOff, sample }` —
 * لونُ كلّ سمةٍ الآن (‏"" لونُ السمة)، ومن أين جاء (‏`"legacy"`: من الإعداد القديم)، ومحرّرُ السمة، وما يُرسَم منه، وما يمنعه،
 * وما كتبه المستخدمُ من التوابع لكلّ سمة (‏`left`: ‏`{ sel, find, keys }` من ‏editorLeft)، وهل السمةُ الحاليّةُ لغير محراب،
 * وألوانُ مثال الكود لكلّ سمة (‏`sample` من ‏sampleOf) ‏[THM-01i].
 */
function buildPickerHtml(start, presets, model = LOOK_MODEL) {
  const nonce = randomNonce();
  const csp = ["default-src 'none'", `style-src 'nonce-${nonce}'`, `script-src 'nonce-${nonce}'`].join("; ");
  const json = (v) => JSON.stringify(v).replace(/</g, "\\u003c");
  const swatches = presets.map((p, i) =>
    `<button class="swatch" role="radio" aria-checked="false" tabindex="-1" data-i="${i}" title="${esc(p.label)}" aria-label="${esc(p.label)}"></button>`).join("");
  const lo = model.offset - model.max, hi = model.offset - model.min;
  return `<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<style nonce="${nonce}">
  body { margin: 0; padding: 20px 24px; font-family: var(--vscode-font-family); font-size: 13px;
         color: var(--vscode-foreground); background: var(--vscode-editor-background); }
  h1 { font-size: 1.2em; margin: 0 0 4px; }
  .hint { margin: 0 0 16px; max-width: 680px; color: var(--vscode-descriptionForeground); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  /* عمودان على الشاشة العريضة: أدواتُ الالتقاط يمينًا، والجاهزةُ والنتيجةُ والزرّان يسارًا — كتلةٌ متماسكة. */
  .layout { display: grid; grid-template-columns: minmax(0, 320px); gap: 16px 32px; align-items: start; }
  @media (min-width: 720px) { .layout { grid-template-columns: 320px minmax(0, 320px); } }
  .col { display: grid; gap: 12px; }
  /* المربّعُ والشريطُ بإحداثيّاتٍ فيزيائيّةٍ (يسار ⇐ يمين) مهما كان اتّجاه الصفحة: التشبّعُ يزيد يمينًا كما في
     كلّ أداة ألوان، والشريطُ يبدأ بالأحمر يسارًا — والأسهمُ تتبع ما تراه العينُ لا اتّجاهَ النصّ. */
  .area, .hue { position: relative; direction: ltr; border-radius: 10px; cursor: crosshair; touch-action: none;
                outline-offset: 2px; }
  .area { height: 180px; background-image: linear-gradient(to top, #000, transparent),
          linear-gradient(to right, #fff, transparent); }
  .hue { height: 14px; border-radius: 999px; cursor: ew-resize;
         background: linear-gradient(to right, #f00, #ff0, #0f0, #0ff, #00f, #f0f, #f00); }
  .area:focus-visible, .hue:focus-visible { outline: 2px solid var(--vscode-focusBorder); }
  .thumb { position: absolute; width: 14px; height: 14px; margin: -9px 0 0 -9px; border-radius: 50%;
           border: 2px solid #fff; box-shadow: 0 0 0 1px #0008, 0 1px 4px #0008; pointer-events: none; }
  .hue .thumb { top: 50%; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .now { width: 34px; height: 34px; border-radius: 8px; flex: none; box-shadow: inset 0 0 0 1px #8886; }
  .field { display: flex; gap: 6px; align-items: center; }
  input { width: 100px; padding: 6px 8px; font: inherit; font-family: var(--vscode-editor-font-family);
          direction: ltr; color: var(--vscode-input-foreground); background: var(--vscode-input-background);
          border: 1px solid var(--vscode-input-border, transparent); border-radius: 6px; }
  input:focus-visible { outline: 2px solid var(--vscode-focusBorder); outline-offset: -1px; }
  input[aria-invalid="true"] { border-color: var(--vscode-inputValidation-errorBorder, #e55); }
  button { font: inherit; padding: 6px 14px; white-space: nowrap; border-radius: 6px; cursor: pointer; border: 1px solid transparent;
           color: var(--vscode-button-secondaryForeground); background: var(--vscode-button-secondaryBackground); }
  button.primary { color: var(--vscode-button-foreground); background: var(--vscode-button-background); }
  button:disabled { opacity: .5; cursor: default; }
  button:focus-visible { outline: 2px solid var(--vscode-focusBorder); outline-offset: 2px; }
  .label { margin: 4px 0 6px; color: var(--vscode-descriptionForeground); }
  .swatches { display: flex; gap: 8px; flex-wrap: wrap; }
  .swatch { width: 28px; height: 28px; padding: 0; border-radius: 50%; box-shadow: inset 0 0 0 1px #8886; }
  .swatch[aria-checked="true"] { outline: 2px solid var(--vscode-foreground); outline-offset: 2px; }
  .result { display: flex; gap: 16px; flex-wrap: wrap; }
  .chip { display: flex; gap: 6px; align-items: center; white-space: nowrap; }
  .chip .dot { width: 16px; height: 16px; border-radius: 4px; box-shadow: inset 0 0 0 1px #8886; }
  .chip.current { font-weight: 600; }
  /* ‏[THM-01i] مثالُ كودٍ بألوان السمة المختارة لا بألوان الواجهة: سطران بلا التفافٍ فلا يتغيّر ارتفاعُه، ومن اليسار كما يعرضه
     المحرّر. والتباينُ العالي لا يمحو ألوانَه: هو عيّنة. */
  .sample { direction: ltr; margin: 0 0 10px; padding: 6px 10px; border: 1px solid var(--vscode-contrastBorder, #8886); border-radius: 6px;
            overflow: hidden; white-space: pre; font-family: var(--vscode-editor-font-family); font-size: 13px; line-height: 24px;
            forced-color-adjust: none; color: var(--s-text); background: var(--s-editor); }
  .sample div { height: 24px; }
  .sKeyword { color: var(--s-keyword); } .sFn { color: var(--s-fn); } .sString { color: var(--s-string); }
  .sComment { color: var(--s-comment); font-style: italic; }
  /* الملوَّنُ داخل السطر لا كتلة: كتلةٌ (‏inline-block) تقطع العربيَّ فتنقلب كلماتُ التعليق حولها (رُئي في التطبيق). */
  .sFind, .sSel { padding: 3px 0; }
  .sFind { color: var(--s-findText); background: var(--s-find); } .sSel { background: var(--s-selection); }
  .code { direction: ltr; unicode-bidi: isolate; font-family: var(--vscode-editor-font-family); }
  .note { min-height: 1.3em; margin: 6px 0 0; color: var(--vscode-descriptionForeground); }
  .note.bad { color: var(--vscode-errorForeground); }
  /* المظهرُ قسمٌ مستقلٌّ تحت نتيجة اللون: فاصلٌ فوقه وعنوانٌ أثقل (مراجعةُ التجربة). */
  .look { border-top: 1px solid #8884; padding-top: 12px; }
  .look .label { color: var(--vscode-foreground); font-weight: 600; }
  .lookHead { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .link { padding: 0; background: none; color: var(--vscode-textLink-foreground); text-decoration: underline; }
  /* «لونُ السمة» لا يُعطَّل (يُضيّع التركيز) بل ‏aria-disabled — فيبدو كذلك (مراجعةُ التجربة). */
  button[aria-disabled="true"] { opacity: .5; cursor: default; text-decoration: none; }
  .seg { display: inline-flex; gap: 4px; padding: 3px; border-radius: 8px; box-shadow: inset 0 0 0 1px #8886; }
  .seg button { padding: 4px 12px; background: transparent; color: var(--vscode-foreground); }
  .seg button[aria-checked="true"] { color: var(--vscode-button-foreground); background: var(--vscode-button-background); }
  /* المنزلقان باتّجاه الصفحة: الأكثرُ يسارًا كما يُقرأ العربيّ، والأسهمُ تتبعه (‏Chromium يعكس الأسهمَ في ‏rtl).
     والمسارُ مرسومٌ بلون النصّ ‎55%‎ لا بلون المتصفّح: الأصليُّ يكاد يختفي فوق الفاتحة (أقلُّ من ‎3:1‎ — مراجعةُ التجربة). */
  .slider { display: grid; grid-template-columns: 8.5em minmax(0, 1fr) 3em; gap: 8px; align-items: center; margin-top: 8px; }
  .slider input { -webkit-appearance: none; appearance: none; width: 100%; height: 6px; padding: 0; direction: rtl; border: none;
                  border-radius: 3px; background: color-mix(in srgb, var(--vscode-foreground) 55%, transparent); }
  .slider input::-webkit-slider-thumb { -webkit-appearance: none; width: 16px; height: 16px; border-radius: 50%;
                  background: var(--vscode-button-background); border: 2px solid var(--vscode-editor-background); box-shadow: 0 0 0 1px #0006; }
  .slider input:focus-visible { outline: 2px solid var(--vscode-focusBorder); outline-offset: 4px; }
  .slider output { font-variant-numeric: tabular-nums; }
  .slider:has(input:disabled) span, .slider input:disabled, .slider input:disabled + output { opacity: .5; }
  /* سطران محجوزان: ظهورُ الملاحظة واختفاؤها لا يدفعان الزرّين (مراجعةُ التجربة). */
  #lookNote { min-height: 2.6em; }
  .seg.target { margin: 0 0 8px; }
  #edBox .seg { margin-bottom: 4px; }
  [hidden] { display: none !important; }
  .actions { display: flex; gap: 8px; }
  .temp { margin: 0; color: var(--vscode-descriptionForeground); }
</style>
</head>
<body>
<h1 id="title">${esc(COPY.title)}</h1>
<div class="seg target" role="radiogroup" aria-label="${esc(COPY.target)}">
  <button id="tgtAccent" role="radio" aria-checked="true">${esc(COPY.targetAccent)}</button>
  <button id="tgtEditor" role="radio" aria-checked="false" tabindex="-1">${esc(COPY.targetEditor)}</button>
</div>
<p id="hint" class="hint">${esc(start.noGlass ? COPY.hintNoDropperNoGlass : COPY.hintNoDropper)}</p>
<p id="keys" class="sr">${esc(COPY.keys)}</p>
<div class="layout">
  <div class="col">
    <div id="edBox" hidden>
      <div class="lookHead"><div id="edThemeLabel" class="label">${esc(COPY.edTheme)}</div><button id="edReset" class="link">${esc(COPY.themeColor)}</button></div>
      <div class="seg" role="radiogroup" aria-labelledby="edThemeLabel" aria-describedby="hint edInfo">
        <button id="edDark" role="radio" aria-checked="true">${esc(COPY.themeDark)}</button>
        <button id="edLight" role="radio" aria-checked="false" tabindex="-1">${esc(COPY.themeLight)}</button>
      </div>
    </div>
    <div id="area" class="area" role="slider" tabindex="0" aria-label="${esc(COPY.area)}" aria-roledescription="${esc(COPY.areaRole)}"
         aria-describedby="hint keys" aria-valuemin="0" aria-valuemax="100"><div id="areaThumb" class="thumb"></div></div>
    <div id="hue" class="hue" role="slider" tabindex="0" aria-label="${esc(COPY.hue)}" aria-valuemin="0" aria-valuemax="360"><div id="hueThumb" class="thumb"></div></div>
    <div class="row">
      <div id="now" class="now" title="${esc(COPY.now)}"></div>
      <label class="field"><span>${esc(COPY.hex)}</span><input id="hex" spellcheck="false" maxlength="7" placeholder="#RRGGBB"></label>
      <button id="drop" hidden>${esc(COPY.eyedropper)}</button>
    </div>
  </div>
  <div class="col">
    <div id="presetsBox">
      <div id="presetsLabel" class="label">${esc(COPY.presets)}</div>
      <div class="swatches" role="radiogroup" aria-labelledby="presetsLabel">${swatches}</div>
    </div>
    <div>
      <div id="resultLabel" class="label">${esc(COPY.result)}</div>
      <div id="sampleBox" hidden>
        <div id="sampleLabel" class="label"></div>
        <div id="sample" class="sample" role="img"><div><span class="sKeyword">return</span> <span class="sFn">total</span>(<span class="sString">"<span class="sFind">نتيجة بحث</span>"</span>)</div><div class="sComment"># تعليق وفيه <span class="sSel">نصّ محدّد</span></div></div>
      </div>
      <div class="result" role="group" aria-labelledby="resultLabel" aria-describedby="accInfo">
        <div id="darkRow" class="chip"><span id="darkChip" class="dot"></span><span>${esc(COPY.dark)}</span> <span id="darkHex" class="code"></span> <span id="darkTag"></span> <span id="darkNow"></span></div>
        <div id="lightRow" class="chip"><span id="lightChip" class="dot"></span><span>${esc(COPY.light)}</span> <span id="lightHex" class="code"></span> <span id="lightTag"></span> <span id="lightNow"></span></div>
      </div>
      <p id="note" class="note" aria-live="polite"></p>
      <p id="accInfo" class="note" aria-live="polite" hidden></p>
      <p id="edInfo" class="note" hidden></p>
    </div>
    <div id="lookBox" class="look">
      <div class="lookHead"><div id="lookLabel" class="label">${esc(COPY.look)}</div><button id="lookReset" class="link" hidden>${esc(COPY.reset)}</button></div>
      <div class="seg" role="radiogroup" aria-labelledby="lookLabel">
        <button id="lookGlass" role="radio" aria-checked="true">${esc(COPY.glass)}</button>
        <button id="lookSolid" role="radio" aria-checked="false" tabindex="-1">${esc(COPY.solid)}</button>
      </div>
      <label class="slider"><span id="glowLabel">${esc(COPY.glow)}</span><input id="glow" type="range" min="0" max="100" step="1" aria-labelledby="glowLabel"><output id="glowOut"></output></label>
      <label class="slider"><span id="clarityLabel">${esc(COPY.clarity)}</span><input id="clarity" type="range" min="${lo}" max="${hi}" step="1" aria-labelledby="clarityLabel"><output id="clarityOut"></output></label>
      <p id="lookNote" class="note" aria-live="polite"></p>
      <p id="lookInfo" class="note"></p>
      <button id="windowLink" class="link" hidden>${esc(COPY.windowLink)}</button>
    </div>
    <div class="actions">
      <button id="accept" class="primary">${esc(COPY.accept)}</button>
      <button id="cancel">${esc(COPY.cancel)}</button>
    </div>
    <p class="temp">${esc(start.noGlass ? COPY.temporaryNoGlass : COPY.temporary)}</p>
  </div>
</div>
<script nonce="${nonce}">
  const vscode = acquireVsCodeApi();
  const COPY = ${json(COPY)};
  const PRESETS = ${json(presets)};
  const START = ${json(start)};
  const MODEL = ${json(model)};
  const LOOK0 = START.look || ${json(START_LOOK)};
  const DEFAULT_LOOK = ${json(START_LOOK)};
  // ‏locked: حقولٌ يضبطها إعدادُ مساحة العمل — تُطفأ ويُقال ذلك (كتابتُنا العامّةُ لا تظهر تحتها).
  const LOCKED = START.locked || [];
  const $ = (id) => document.getElementById(id);
  // المظهر: الزجاجُ أو مُصمَت، والمنزلقان. والشفافيّةُ المعروضةُ ‏offset − الكثافة.
  let frosted = LOOK0.frosted !== false;
  const look = () => ({ frosted, opacity: MODEL.offset - +$('clarity').value, glow: +$('glow').value });
  // apply: الفتحُ نفسُه لا يكتب إعدادًا — يُطلب القياسُ وحدَه حتّى يغيّر المستخدمُ شيئًا.
  // preset: معرّفُ اللون الجاهز ما دام لم يتغيّر شيءٌ بعد اختياره.
  // invalid: الكودُ المكتوبُ لا يصلح — فلا يُفعِّل ردٌّ متأخّرٌ «اعتماد» على اللون السابق (مراجعةُ الشيفرة).
  let h = 0, s = 0, v = 0, timer, fitOk = true, apply = false, preset = START.preset || null, invalid = false, lastFit = null;
  // ‏[9b] لونُ المحرّر: ‏target ما تضبطه الأدوات، و‏ed لونُ كلّ سمة (‏"" لونُ السمة). ولا يُرسَل قبل أوّل تغييرٍ فيه
  // (‏edTouched): فتحُ الأداة للون التطبيق لا يكتب مفاتيحَ المحرّر ولا يمحو القديم. وبعده لا «من الإعداد القديم»: أوّلُ معاينةٍ
  // تكتب السمتين صريحتين وتمحوه (مراجعةُ الشيفرة). و‏acc: حالُ لون التطبيق محفوظةً (وكودُه) ما دامت الأدواتُ على المحرّر.
  const ED0 = START.editor || { dark: '', light: '', from: {}, themeEditor: { dark: '#000000', light: '#FFFFFF' }, blocked: {} };
  let target = 'accent', edTouched = false, acc = null; // ‏START.target يُطبَّق في آخر البدء
  const ed = { dark: ED0.dark || '', light: ED0.light || '' };
  let edTheme = 'dark';
  // ‏[AC-09] مفاتيحُ كتبها المستخدمُ أعلى الملفّ فمنعت لونَ التطبيق المعروض — من الامتداد (البداية، والردّ، وتغيّرُ الملفّ).
  let accBlocked = Array.isArray(START.accBlocked) ? START.accBlocked : [];
  let accLeft = Array.isArray(START.accLeft) ? START.accLeft : [];

  const light = () => document.body.classList.contains('vscode-light') || document.body.classList.contains('vscode-high-contrast-light');
  const presetHex = (p) => (light() ? p.light : p.dark);
  const hexToRgb = (x) => {
    let m = /^#?([0-9a-f]{6})$/i.exec(String(x).trim());
    if (!m) { const k = /^#?([0-9a-f]{3})$/i.exec(String(x).trim()); if (k) m = [0, k[1].replace(/./g, '$&$&')]; }
    return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)) : null;
  };
  const rgbToHex = (c) => '#' + c.map((x) => Math.round(x).toString(16).padStart(2, '0').toUpperCase()).join('');
  const lum = (x) => { const c = hexToRgb(x).map((u) => { u /= 255; return u <= 0.03928 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
  function hsvToRgb(h, s, v) {
    const f = (n) => { const k = (n + h / 60) % 6; return v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1))) * 255; };
    return [f(5), f(3), f(1)];
  }
  function rgbToHsv([r, g, b]) {
    r /= 255; g /= 255; b /= 255;
    const max = Math.max(r, g, b), d = max - Math.min(r, g, b);
    let hh = 0;
    if (d) hh = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [(hh * 60 + 360) % 360, max ? d / max : 0, max];
  }
  // الكودُ الحاليّ: المكتوبُ أو الملتقَطُ كما هو (لا يمرّ بـHSV فيتغيّر بتقريبه)، وإلّا ما في المربّع.
  let exact = null;
  const current = () => exact || rgbToHex(hsvToRgb(h, s, v));
  const pct = (x) => Math.round(x * 100) + '٪';

  function paintNow() {
    const hex = current(), cur = light() ? 'light' : 'dark';
    // على المحرّر: ما يُرسَم في السمة الحاليّة إن كانت هي المختارة — ولا شيءَ يُرسَم في سمةٍ ليست لمحراب (مراجعةُ الشيفرة).
    const applied = target === 'editor'
      ? (edTheme === cur && !ED0.themeOff && lastFit && lastFit.edFit ? lastFit.edFit[cur] || ED0.themeEditor[cur] : hex)
      : lastFit && lastFit.fit ? lastFit.fit[cur] : hex;
    $('now').style.background = 'linear-gradient(' + hex + ' 50%, ' + applied + ' 50%)';
  }
  function render(fromInput, silent) {
    const hex = current();
    $('area').style.backgroundColor = rgbToHex(hsvToRgb(h, 1, 1));
    $('areaThumb').style.left = (s * 100) + '%';
    $('areaThumb').style.top = ((1 - v) * 100) + '%';
    $('hueThumb').style.left = (h / 360 * 100) + '%';
    $('area').setAttribute('aria-valuenow', Math.round(s * 100));
    $('area').setAttribute('aria-valuetext', COPY.saturation + ' ' + pct(s) + '، ' + COPY.brightness + ' ' + pct(v) + ' — ' + hex);
    $('hue').setAttribute('aria-valuenow', Math.round(h));
    $('hue').setAttribute('aria-valuetext', COPY.hueNames[Math.round(h / 30) % 12] + '، ' + Math.round(h) + '°');
    paintNow();
    document.querySelectorAll('.swatch').forEach((b) => {
      const on = PRESETS[+b.dataset.i].id === preset;
      b.setAttribute('aria-checked', String(on));
    });
    rovingTab();
    if (!fromInput) { $('hex').value = hex; $('hex').removeAttribute('aria-invalid'); invalid = false; }
    if (silent) return;
    if (target === 'editor') { ed[edTheme] = hex; edTouched = true; paintReset(); }
    send();
  }
  // لونُ التطبيق كما يُرسَل: من الأدوات، أو المحفوظُ ما دامت على المحرّر.
  const accentPart = () => {
    const a = target === 'accent' ? { preset, hex: current() } : acc;
    return a.preset ? { type: 'preset', id: a.preset } : { type: 'preview', hex: a.hex };
  };
  const edPart = () => (edTouched ? { editor: { dark: ed.dark, light: ed.light } } : {});
  function send() {
    clearTimeout(timer);
    const msg = { ...accentPart(), look: look(), ...edPart(), apply };
    timer = setTimeout(() => vscode.postMessage(msg), ${PREVIEW_DELAY_MS});
    apply = true;
  }
  function setHex(hex, fromInput, keepPreset, silent) {
    const rgb = hexToRgb(hex);
    if (!rgb) return false;
    const [nh, ns, nv] = rgbToHsv(rgb);
    // الرماديُّ لا درجةَ له: نُبقي الشريطَ حيث كان بدل أن يقفز إلى الأحمر.
    if (ns > 0 && nv > 0) h = nh;
    s = ns; v = nv;
    exact = rgbToHex(rgb);
    invalid = false;
    if (!keepPreset) preset = null;
    render(fromInput, silent);
    return true;
  }
  const changed = () => { exact = null; preset = null; render(); };

  // السحبُ بالزرّ الأيسر وحده، وينتهي إن ضاع الالتقاط — وإلّا تغيّر اللونُ بالتحويم وحده (مراجعةُ الشيفرة).
  function drag(el, onMove) {
    el.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      el.setPointerCapture(e.pointerId);
      const move = (ev) => { const r = el.getBoundingClientRect();
        onMove(Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height))); };
      move(e);
      el.onpointermove = move;
      el.onpointerup = el.onlostpointercapture = el.onpointercancel = () => { el.onpointermove = null; };
    });
  }
  drag($('area'), (x, y) => { s = x; v = 1 - y; changed(); });
  drag($('hue'), (x) => { h = Math.min(359.9, x * 360); changed(); });

  // لوحةُ المفاتيح: الأسهمُ بخطوة ‎1%‎ (‏Shift: ‎10%‎) — بإحداثيّاتٍ فيزيائيّةٍ كالفأرة.
  const step = (e) => (e.shiftKey ? 0.1 : 0.01);
  $('area').addEventListener('keydown', (e) => {
    const d = step(e);
    if (e.key === 'ArrowRight') s = Math.min(1, s + d); else if (e.key === 'ArrowLeft') s = Math.max(0, s - d);
    else if (e.key === 'ArrowUp') v = Math.min(1, v + d); else if (e.key === 'ArrowDown') v = Math.max(0, v - d);
    else return;
    e.preventDefault(); changed();
  });
  $('hue').addEventListener('keydown', (e) => {
    const d = step(e) * 360;
    if (e.key === 'ArrowRight' || e.key === 'ArrowUp') h = Math.min(359.9, h + d);
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') h = Math.max(0, h - d);
    else return;
    e.preventDefault(); changed();
  });

  // الكود: ناقصٌ وهو يُكتب حالٌ محايدة (لا خطأ مع أوّل حرف)، والخطأُ لحرفٍ غيرِ ست عشريّ أو عند مغادرة الخانة.
  const showBad = () => { $('hex').setAttribute('aria-invalid', 'true'); $('note').textContent = COPY.badHex; $('note').className = 'note bad'; };
  $('hex').addEventListener('input', () => {
    const raw = $('hex').value.trim().replace(/^#/, '');
    const ok = raw.length === 6 && setHex('#' + raw, true);
    if (ok) { $('hex').setAttribute('aria-invalid', 'false'); return; }
    clearTimeout(timer); invalid = true; fitOk = false; $('accept').disabled = true;
    if (/[^0-9a-f]/i.test(raw) || raw.length > 6) showBad();
    else { $('hex').removeAttribute('aria-invalid'); $('note').textContent = ''; $('note').className = 'note'; }
  });
  $('hex').addEventListener('change', () => {
    if (!invalid) return;
    const raw = $('hex').value.trim();
    if (/^#?[0-9a-f]{3}$/i.test(raw) && setHex(raw)) return; // ‏#RGB يُوسَّع
    showBad();
  });

  // الألوانُ الجاهزة: مجموعةُ اختيارٍ واحد — ‏Tab واحدةٌ إليها، والأسهمُ بينها (في اليمينيّ: الأيسرُ للتالي).
  const swatchList = () => [...document.querySelectorAll('.swatch')];
  function rovingTab() {
    const list = swatchList(), on = list.find((b) => b.getAttribute('aria-checked') === 'true') || list[0];
    list.forEach((b) => { b.tabIndex = b === on ? 0 : -1; });
  }
  const pick = (b) => { const p = PRESETS[+b.dataset.i]; preset = p.id; setHex(presetHex(p), false, true); };
  swatchList().forEach((b, i, list) => {
    b.addEventListener('click', () => pick(b));
    b.addEventListener('keydown', (e) => {
      const next = { ArrowLeft: 1, ArrowDown: 1, ArrowRight: -1, ArrowUp: -1 }[e.key];
      if (!next) return;
      e.preventDefault();
      const t = list[(i + next + list.length) % list.length];
      t.focus(); pick(t);
    });
  });
  function paintSwatches() { swatchList().forEach((b) => { b.style.backgroundColor = presetHex(PRESETS[+b.dataset.i]); }); }

  const dropper = 'EyeDropper' in window;
  if ('EyeDropper' in window) {
    $('drop').hidden = false;
    $('hint').textContent = START.noGlass ? COPY.hintNoGlass : COPY.hint;
    $('drop').addEventListener('click', async () => {
      try { const r = await new EyeDropper().open(); setHex(r.sRGBHex); } catch { /* أُلغي الالتقاط */ }
    });
  }

  // ‏fitOk وحدَه: الكودُ التالفُ يُطفئه، ولا يُعيده إلّا ردٌّ يُهمَل ما دام تالفًا.
  const accept = () => {
    if (!fitOk) return;
    const a = accentPart();
    vscode.postMessage({ type: 'accept', ...(a.id ? { id: a.id } : { hex: a.hex }), look: look(), ...edPart() });
  };
  $('accept').addEventListener('click', accept);
  $('cancel').addEventListener('click', () => vscode.postMessage({ type: 'cancel' }));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') vscode.postMessage({ type: 'cancel' });
    // ‏Enter على زرٍّ يضغطه هو (إلغاءٌ أو لونٌ جاهز) — لا يعتمد من فوقه.
    else if (e.key === 'Enter' && !(e.target instanceof HTMLButtonElement)) { e.preventDefault(); accept(); }
  });

  // ‏[9b] نتيجةُ المحرّر: ما يُرسَم في كلّ سمة (أو «لونُ السمة»)، ومن أين جاء، وأيُّها عُدِّل كي تُقرأ ألوانُ الكود.
  // والكودُ وحدَه بخطّ الكود ومن اليسار، والعبارةُ العربيّةُ بجانبه (مراجعةُ التجربة). وسمةٌ يمنعه فيها ما كتبه المستخدم:
  // «لا يُطبَّق» لا لونٌ لن يُرسَم.
  function showEditorFit(m) {
    const cur = light() ? 'light' : 'dark', f = (m && m.edFit) || ED0.fit || { dark: '', light: '' };
    const bl = ED0.blocked || {};
    for (const k of ['dark', 'light']) {
      const x = bl[k] ? '' : f[k], legacy = !edTouched && ED0.from && ED0.from[k] === 'legacy';
      $(k + 'Chip').style.backgroundColor = bl[k] ? 'transparent' : x || ED0.themeEditor[k];
      $(k + 'Hex').textContent = x;
      $(k + 'Tag').textContent = bl[k] ? COPY.notApplied : (x ? '' : COPY.themeColor) + (legacy ? (x ? '' : ' ') + COPY.fromLegacy : '');
      $(k + 'Row').classList.toggle('current', k === cur); $(k + 'Now').textContent = k === cur ? COPY.currentTheme : '';
    }
    // الكودُ التالفُ يُكتب: ملاحظتُه له، لا يمحوها تبديلُ السمة (مراجعةُ الشيفرة).
    if (invalid) return;
    $('note').className = 'note';
    // من الردّ نفسِه لا من ‏fitOk: كودٌ اكتمل ولم يصل ردُّه بعدُ ليس «لا يُقرأ» (مراجعةُ الشيفرة).
    if (lastFit && !lastFit.fit) { $('note').className = 'note bad'; say(COPY.accentUnreadable); return; }
    const moved = ['dark', 'light'].filter((k) => !bl[k] && ed[k] && f[k] && f[k] !== ed[k].toUpperCase());
    // «كما اخترتَه» عن سمةٍ يُطبَّق فيها وحدها: سمةٌ ممنوعةٌ لا «يظهر» فيها شيء (مراجعةُ الشيفرة).
    // ‏[THM-01b] وما يتبعه وما لا يتبعه — في السمة المختارة وحدها، إن طُبِّق فيها محرّرٌ غيرُ محرّرها (مراجعةُ التجربة: الاتّحادُ
    // بين السمتين كان يقول عن الفاتحة ما كتبه المستخدمُ في الداكنة).
    const on = ['dark', 'light'].filter((k) => !bl[k] && ed[k]);
    const custom = on.filter((k) => f[k] && f[k] !== ED0.themeEditor[k]);
    const tail = custom.includes(edTheme) ? ' ' + edTail(edTheme, custom.length === 2) : '';
    if (!moved.length) { say(on.length ? COPY.edExact + tail : ''); return; }
    const dir = (k) => (lum(f[k]) < lum(ed[k]) ? COPY.darker : COPY.lighter);
    const where = moved.length === 2 && dir('dark') === dir('light')
      ? COPY.both + ' (' + dir('dark') + ')'
      : moved.map((k) => COPY[k] + ' (' + dir(k) + ')').join(' و');
    say(COPY.edAdjusted.replace('{where}', where) + tail);
  }
  // الملاحظةُ حيّةٌ لقارئ الشاشة: تُكتب حين يتغيّر نصُّها وحده — لا مع كلّ ردٍّ أثناء السحب (مراجعةُ التجربة).
  // ‏[THM-01b] جملُ السمة ‏t: ما يتبع (من المجموعتين ما لم يُترك)، ثمّ ما تُرك منهما بسببه (جملةً واحدةً إن تُركتا معًا ‏[T13])، ثمّ الشريطان ‏[THM-01c-3]، ثمّ
  // الطرفيّةُ إن كتب نصَّها أو خلفيّتَها، ثمّ التوابعُ الأخرى.
  function edTail(t, named) {
    const L = (ED0.left && ED0.left[t]) || {}, sel = L.sel || [], find = L.find || [];
    // ‏[THM-01b] جملةُ الطرفيّة تقول نصَّها وخلفيّتَها، فلا يُعادان في القائمة (مراجعتا التجربة والشيفرة). وتحديدُها إن كتبه
    // هو يبقى في القائمة: حذفُ نصّها لا يجعله يتبع.
    const all = L.keys || [], term = all.includes('terminal.foreground'), termBg = all.includes('terminal.background');
    const tsMine = all.includes('terminal.selectionBackground');
    // ‏[T202] وخلفيّتُها وحدها مع تحديدٍ كتبه: جملتُها لا تَعِد بشيءٍ لا تقوله القائمة (حذفُها لا يجعل تحديدَه يتبع)، فهي في القائمة.
    const bgSentence = termBg && (term || !tsMine);
    const keys = all.filter((k) => k !== 'terminal.foreground' && (k !== 'terminal.background' || !bgSentence));
    const list = (ks) => ks.map((x) => '\u200e' + x + '\u200e').join('، ');
    const out = [];
    if (!sel.length && !find.length) out.push(COPY.edFollow);
    else if (!sel.length) out.push(COPY.edFollowSel);
    else if (!find.length) out.push(COPY.edFollowFind);
    const selTerm = tsMine || term || termBg ? '' : COPY.edSelTerm;
    if (sel.length && find.length) out.push(COPY.edSelFindLeft.replace('{term}', selTerm).replace('{keys}', list([...sel, ...find])));
    else if (sel.length) out.push(COPY.edSelLeft.replace('{term}', selTerm).replace('{keys}', list(sel)));
    else if (find.length) out.push(COPY.edFindLeft.replace('{keys}', list(find)));
    const bands = L.bands || [], borders = L.borders || [];
    if (bands.length && (sel.length || find.length)) out.push(COPY.edBandsAlso.replace('{keys}', list(bands)));
    else if (bands.length) out.push(COPY.edBandsLeft.replace('{keys}', list(bands)));
    else {
      out.push(COPY.edBands);
      if (borders.length) out.push(COPY.edBandBorder.replace('{keys}', list(borders)));
    }
    const termT = term && termBg ? COPY.edTermBothLeft : term ? COPY.edTermLeft : bgSentence ? COPY.edTermBgLeft : '';
    const follow = tsMine ? COPY.edTermFollowBg : sel.length ? COPY.edTermFollowSel : COPY.edTermFollowBoth;
    if (termT) out.push(termT.replace('{follow}', follow));
    if (keys.length) out.push(keys.length === 1 ? COPY.edLeft1.replace('{key}', keys[0]) : COPY.edLeftMany.replace('{keys}', list(keys)));
    const where = named ? COPY.inTheme.replace('{theme}', t === 'dark' ? COPY.themeDark : COPY.themeLight) : '';
    return out.map((x, i) => x.replace('{where}', i ? '' : where)).join(' ');
  }
  // ‏[THM-01i] مثالُ الكود للسمة المختارة بما سيُرسَم فيها، من الامتداد (البداية، والردّ، وتغيّرُ الملفّ) — والكودُ التالفُ يُبقي آخرَ مثال.
  let samples = ED0.sample || null;
  function paintSample() {
    const c = samples && samples[edTheme];
    $('sampleBox').hidden = target !== 'editor' || !c;
    if (!c) return;
    const name = edTheme === 'dark' ? COPY.themeDark : COPY.themeLight;
    $('sampleLabel').textContent = COPY.sample.replace('{theme}', name);
    $('sample').setAttribute('aria-label', COPY.sampleAria.replace('{theme}', name));
    for (const k of Object.keys(c)) $('sample').style.setProperty('--s-' + k, c[k]);
  }
  function say(t) { if ($('note').textContent !== t) $('note').textContent = t; }
  function showFit(m) {
    if (target === 'editor') return showEditorFit(m);
    const cur = light() ? 'light' : 'dark';
    const show = (k, x) => {
      $(k + 'Chip').style.backgroundColor = x || 'transparent'; $(k + 'Hex').textContent = x || '—'; $(k + 'Tag').textContent = '';
      $(k + 'Row').classList.toggle('current', k === cur); $(k + 'Now').textContent = k === cur ? COPY.currentTheme : '';
    };
    show('dark', m.fit && m.fit.dark);
    show('light', m.fit && m.fit.light);
    // كما في المحرّر: الكودُ التالفُ له ملاحظتُه، و«لا يمكن» من الردّ نفسِه (مراجعةُ الشيفرة).
    if (invalid) return;
    $('note').className = m.fit ? 'note' : 'note bad';
    if (!m.fit) { say(COPY.impossible); return; }
    if (m.id) { say(COPY.preset); return; }
    // أيُّ السمتين عُدِّل، وإلى أين: «قُرِّب» وحدَها لا تقول شيئًا (مراجعةُ التجربة).
    const moved = ['dark', 'light'].filter((k) => m.fit[k] !== m.hex);
    if (!moved.length) { say(COPY.exact); return; }
    const dir = (k) => (lum(m.fit[k]) < lum(m.hex) ? COPY.darker : COPY.lighter);
    const where = moved.length === 2
      ? (dir('dark') === dir('light') ? COPY.both + ' (' + dir('dark') + ')' : COPY.dark + ' (' + dir('dark') + ') و' + COPY.light + ' (' + dir('light') + ')')
      : (moved[0] === 'dark' ? COPY.dark : COPY.light) + ' (' + dir(moved[0]) + ')';
    say(COPY.adjustedIn.replace('{where}', where));
  }
  window.addEventListener('message', (e) => {
    const m = e.data;
    if (m && m.type === 'target') { setTarget(m.target === 'editor' ? 'editor' : 'accent'); return; }
    // ‏[AC-09] تغيّر الملفُّ والأداةُ مفتوحة: ما يمنع اللونين الآن.
    if (m && m.type === 'blocked') {
      const acc0 = JSON.stringify([accBlocked, accLeft]), ed0 = JSON.stringify([ED0.blocked || {}, ED0.left || {}]);
      if (Array.isArray(m.accent)) { accBlocked = m.accent; accLeft = Array.isArray(m.accentLeft) ? m.accentLeft : []; }
      if (m.editor && typeof m.editor === 'object') ED0.blocked = m.editor;
      if (m.editorLeft && typeof m.editorLeft === 'object') ED0.left = m.editorLeft;
      // كلُّ معاينةٍ تكتب الملفَّ فتعود بما لم يتغيّر: لا يُعاد الرسم (والملاحظةُ الحيّة) إلّا إن تغيّر (مراجعةُ الشيفرة).
      if (JSON.stringify([accBlocked, accLeft]) !== acc0 || JSON.stringify([ED0.blocked, ED0.left || {}]) !== ed0) renderTarget();
      if (m.sample && typeof m.sample === 'object') { samples = m.sample; paintSample(); }
      return;
    }
    if (!m || m.type !== 'fit' || invalid) return;
    // ردٌّ قديمٌ تجاوزه السحب: لا يُعرَض إلّا ردُّ ما هو معروضٌ الآن — اللونِ والمظهرِ ولونِ المحرّر معًا.
    const a = accentPart();
    if (a.id ? m.id !== a.id : (m.id || m.hex !== a.hex)) return;
    if (JSON.stringify(m.look) !== JSON.stringify(look())) return;
    if (JSON.stringify(m.editor || null) !== JSON.stringify(edTouched ? edPart().editor : null)) return;
    fitOk = !!m.fit;
    lastFit = m;
    accBlocked = Array.isArray(m.accBlocked) ? m.accBlocked : [];
    accLeft = Array.isArray(m.accLeft) ? m.accLeft : [];
    if (m.sample) { samples = m.sample; paintSample(); }
    paintAccInfo();
    $('accept').disabled = !fitOk;
    showFit(m);
    showGlow(m);
    paintNow();
  });

  // ‏[AC-03/04] المظهر: «مُصمَت» يُطفئ المنزلقين (لا زجاجَ يشفّ ولا توهّج)، والأرقامُ كما تُرى.
  // الملاحظةُ حيّةٌ لقارئ الشاشة: تُكتب حين يتغيّر نصُّها وحده — لا مع كلّ خطوة سهمٍ في المنزلق (مراجعةُ التجربة).
  const setNote = (t) => { if ($('lookNote').textContent !== t) $('lookNote').textContent = t; };
  let soft = [];
  function renderLook() {
    $('lookGlass').setAttribute('aria-checked', String(frosted));
    $('lookSolid').setAttribute('aria-checked', String(!frosted));
    $('lookGlass').tabIndex = frosted ? 0 : -1;
    $('lookSolid').tabIndex = frosted ? -1 : 0;
    $('lookGlass').disabled = $('lookSolid').disabled = LOCKED.includes('frosted');
    $('glow').disabled = !frosted || LOCKED.includes('glow');
    $('clarity').disabled = !frosted || LOCKED.includes('opacity');
    $('glowOut').textContent = $('glow').value + '٪';
    $('clarityOut').textContent = $('clarity').value + '٪';
    // القوّةُ حدٌّ أعلى: إن خُفِّف التوهّجُ في السمة الحاليّة قيل ذلك مع قيمتها.
    const cur = light() ? 'light' : 'dark';
    $('glow').setAttribute('aria-valuetext', frosted && soft.includes(cur) ? COPY.ceiling.replace('{n}', $('glow').value + '٪') : $('glow').value + '٪');
    $('clarity').setAttribute('aria-valuetext', $('clarity').value + '٪');
    const l = look();
    $('lookReset').hidden = Object.keys(DEFAULT_LOOK).every((k) => LOCKED.includes(k) || l[k] === DEFAULT_LOOK[k]);
    if (!frosted) setNote(COPY.solidHint);
  }
  // ما يُخفّفه محرابُ من التوهّج في كلّ سمة كي يبقى النصُّ مقروءًا — والسمةُ الحاليّةُ أوّلًا.
  function showGlow(m) {
    const g = m.glow, want = look().glow, cur = light() ? 'light' : 'dark';
    soft = frosted && g ? [cur, cur === 'dark' ? 'light' : 'dark'].filter((k) => g[k] < want) : [];
    if (frosted) {
      $('lookNote').className = 'note';
      setNote(soft.length
        ? COPY.softened.replace('{where}', soft.map((k) => COPY.softenedTo.replace('{theme}', COPY[k]).replace('{n}', g[k] + '٪')).join('، '))
        : '');
    }
    renderLook();
  }
  // تغييرُ المظهر يرسل الحالَ ولا يمسّ خانةَ الكود: كودٌ يُكتب لم يكتمل لا يُكتب فوقه (مراجعةُ الشيفرة).
  const lookChanged = () => { renderLook(); render(true); };
  const setFrosted = (on) => { if (frosted === on) return; frosted = on; lookChanged(); };
  $('lookGlass').addEventListener('click', () => setFrosted(true));
  $('lookSolid').addEventListener('click', () => setFrosted(false));
  for (const b of ['lookGlass', 'lookSolid']) {
    $(b).addEventListener('keydown', (e) => {
      const to = { ArrowLeft: !frosted, ArrowRight: !frosted, ArrowUp: !frosted, ArrowDown: !frosted, Home: true, End: false }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      setFrosted(to);
      $(frosted ? 'lookGlass' : 'lookSolid').focus();
    });
  }
  for (const id of ['glow', 'clarity']) $(id).addEventListener('input', lookChanged);
  // «الافتراضيّ»: زجاجٌ وقوّةٌ كاملةٌ وكثافةُ التصميم — معاينةٌ كغيرها تحتاج «اعتماد»، ولا يمسّ ما يضبطه إعدادُ مساحة العمل.
  $('lookReset').addEventListener('click', () => {
    if (!LOCKED.includes('frosted')) frosted = DEFAULT_LOOK.frosted;
    if (!LOCKED.includes('glow')) $('glow').value = String(DEFAULT_LOOK.glow);
    if (!LOCKED.includes('opacity')) $('clarity').value = String(MODEL.offset - DEFAULT_LOOK.opacity);
    lookChanged();
  });
  if (START.windowLink) {
    $('windowLink').hidden = false;
    $('windowLink').addEventListener('click', () => vscode.postMessage({ type: 'windowSetting' }));
  }
  $('glow').value = String(LOOK0.glow);
  $('clarity').value = String(Math.round(MODEL.offset - LOOK0.opacity));
  // ما لا تبلغه الأداة: حقولٌ في مساحة العمل، وزجاجٌ لا يُرسَم الآن (سمةٌ أخرى أو بلا الواجهة الحديثة).
  const names = { frosted: COPY.glass, glow: COPY.glow, opacity: COPY.clarity };
  $('lookInfo').textContent = [LOCKED.length ? COPY.locked.replace('{what}', LOCKED.map((k) => names[k]).join('، ')) : '',
    START.glassOff ? COPY.unavailable : ''].filter(Boolean).join(' ');
  renderLook();

  // تبديلُ السمة والأداةُ مفتوحة: الجاهزةُ بقيمة السمة الجديدة، واللونُ الجاهزُ المختارُ معها — بلا كتابة.
  new MutationObserver(() => {
    paintSwatches();
    const p = PRESETS.find((x) => x.id === preset);
    // الجاهزُ يُعاد فوق كودٍ تالفٍ فيمحوه: يعود «اعتماد» إلى آخر قياس (مراجعةُ الشيفرة).
    if (p) { const wasInvalid = invalid; setHex(presetHex(p), false, true, true); recover(wasInvalid); }
    // على المحرّر تُرسَم النتيجةُ بلا ردٍّ أيضًا (من البداية): «(الحاليّة)» تتبع السمة.
    if (lastFit || target === 'editor') showFit(lastFit);
    if (lastFit && JSON.stringify(lastFit.look) === JSON.stringify(look())) showGlow(lastFit);
    paintNow();
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });

  // ‏[9b] الهدف: لونُ التطبيق أو المحرّر — الأدواتُ نفسُها تضبط ما اختير، وحالُ الآخر محفوظة. الانتقالُ لا يكتب شيئًا.
  const loadEd = () => setHex(ed[edTheme] || ED0.themeEditor[edTheme], false, false, true);
  function setTarget(t) {
    if (t !== target) {
      const wasInvalid = invalid;
      // الكودُ يُحفَظ معه: لونٌ مخصَّصٌ بلا كودٍ محفوظٍ كان يُرسَل بلا ‏hex فيُسقطه الامتدادُ (مراجعةُ الشيفرة).
      if (t === 'editor') { acc = { h, s, v, exact, preset, hex: current() }; target = 'editor'; loadEd(); }
      else {
        target = 'accent';
        ({ h, s, v, exact, preset } = acc);
        const p = PRESETS.find((x) => x.id === preset);
        if (p) setHex(presetHex(p), false, true, true); else render(false, true);
      }
      recover(wasInvalid);
    }
    renderTarget();
  }
  // كودٌ تالفٌ كان يُكتب: الانتقالُ (إلى الهدف الآخر أو السمة الأخرى) يمحوه، فيعود «اعتماد» إلى آخر قياسٍ وتُمحى ملاحظةُ
  // الخطأ — كان «اعتماد» يبقى معطَّلًا بعد تبديل السمة (مراجعةُ الشيفرة).
  function recover(wasInvalid) {
    if (!wasInvalid) return;
    fitOk = !lastFit || !!lastFit.fit; $('accept').disabled = !fitOk;
    say(''); $('note').className = 'note';
  }
  function setEdTheme(t) { if (t === edTheme) return; const wasInvalid = invalid; edTheme = t; loadEd(); recover(wasInvalid); renderTarget(); }
  // «لونُ السمة» لا يُعطَّل (يُضيّع التركيز وهو عليه): ‏aria-disabled، والضغطُ بلا لونٍ لا يفعل شيئًا (مراجعةُ التجربة).
  function paintReset() {
    $('edReset').setAttribute('aria-disabled', String(!ed[edTheme]));
    $('edReset').setAttribute('aria-label', COPY.resetFor.replace('{theme}', edTheme === 'dark' ? COPY.themeDark : COPY.themeLight));
  }
  function renderTarget() {
    const onEd = target === 'editor';
    const radio = (id, on) => { $(id).setAttribute('aria-checked', String(on)); $(id).tabIndex = on ? 0 : -1; };
    radio('tgtAccent', !onEd); radio('tgtEditor', onEd);
    radio('edDark', edTheme === 'dark'); radio('edLight', edTheme === 'light');
    $('presetsBox').hidden = onEd; $('lookBox').hidden = onEd || !!START.noGlass; $('edBox').hidden = !onEd;
    $('title').textContent = onEd ? COPY.titleEditor : COPY.title;
    $('hint').textContent = onEd
      ? (dropper ? COPY.hintEditor : COPY.hintEditorNoDropper) + (ED0.themeOff ? '' : ' ' + COPY.hintEditorLive)
      : START.noGlass ? (dropper ? COPY.hintNoGlass : COPY.hintNoDropperNoGlass) : (dropper ? COPY.hint : COPY.hintNoDropper);
    paintReset();
    // ما يمنعه: مفتاحٌ واحدٌ يمنع السمتين يُقال مرّةً (مراجعةُ التجربة).
    const name = (k) => (k === 'dark' ? COPY.themeDark : COPY.themeLight);
    const bl = ED0.blocked || {};
    const sides = ['dark', 'light'].filter((k) => bl[k]);
    const info = sides.length === 2 && bl.dark === bl.light
      ? [COPY.edBlocked.replace('{theme}', COPY.bothThemes).replace('{key}', bl.dark)]
      : sides.map((k) => COPY.edBlocked.replace('{theme}', name(k)).replace('{key}', bl[k]));
    if (ED0.themeOff) info.push(COPY.edThemeOff);
    $('edInfo').textContent = info.join(' ');
    $('edInfo').hidden = !onEd || !info.length;
    paintAccInfo();
    paintSample();
    if (lastFit || onEd) showFit(lastFit);
    else clearRows(); // على التطبيق قبل أوّل ردّ: لا تبقى صفوفُ المحرّر (مراجعةُ الشيفرة)
    paintNow();
  }
  // سطرٌ واحد بالمفاتيح كلِّها: التلميحُ لا يبلغه لوحُ المفاتيح ولا قارئُ الشاشة (مراجعةُ التجربة). ويُكتب حين يتغيّر نصُّه وحده:
  // السطرُ حيٌّ، وكلُّ معاينةٍ في السحب تعيده.
  function paintAccInfo() {
    const k = accBlocked;
    const t = !k.length ? '' : k.length === 1 ? COPY.accBlocked1.replace('{key}', k[0])
      : k.length === 2 ? COPY.accBlocked2.replace('{key1}', k[0]).replace('{key2}', k[1])
      : COPY.accBlockedMany.replace('{keys}', k.map((x) => '\u200e' + x + '\u200e').join('، '));
    // ‏[AC-10] الجملةُ ثمّ المتروكُ ثمّ التوهّج — ثلاثُ جملٍ أقصى (مراجعةُ التجربة).
    const parts = t ? [t] : [];
    if (t && accLeft.length) parts.push(accLeft.length === 1 ? COPY.accLeft1.replace('{key}', accLeft[0])
      : COPY.accLeftMany.replace('{keys}', accLeft.map((x) => '\u200e' + x + '\u200e').join('، ')));
    if (t && !START.noGlass && (k.includes('focusBorder') || k.includes('mihrab.glassGlow'))) parts.push(COPY.accGlow);
    const text = parts.join(' ');
    if ($('accInfo').textContent !== text) $('accInfo').textContent = text;
    $('accInfo').hidden = target === 'editor' || !text;
  }
  function clearRows() {
    for (const k of ['dark', 'light']) {
      $(k + 'Chip').style.backgroundColor = 'transparent'; $(k + 'Hex').textContent = ''; $(k + 'Tag').textContent = '';
    }
    if (!invalid) say('');
  }
  // مجموعتا الاختيار: ‏Tab واحدةٌ إليها، والأسهمُ تنقل (في اليمينيّ: الأيسرُ للتالي)، و‏Home وEnd للطرفين.
  function segKeys(ids, index, set) {
    ids.forEach((id) => $(id).addEventListener('keydown', (e) => {
      const n = ids.length, d = { ArrowLeft: 1, ArrowDown: 1, ArrowRight: -1, ArrowUp: -1 }[e.key];
      const j = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : d ? (index() + d + n) % n : -1;
      if (j < 0) return;
      e.preventDefault(); set(j); $(ids[j]).focus();
    }));
  }
  const TARGETS = ['accent', 'editor'], SIDES = ['dark', 'light'];
  $('tgtAccent').addEventListener('click', () => setTarget('accent'));
  $('tgtEditor').addEventListener('click', () => setTarget('editor'));
  segKeys(['tgtAccent', 'tgtEditor'], () => TARGETS.indexOf(target), (j) => setTarget(TARGETS[j]));
  $('edDark').addEventListener('click', () => setEdTheme('dark'));
  $('edLight').addEventListener('click', () => setEdTheme('light'));
  segKeys(['edDark', 'edLight'], () => SIDES.indexOf(edTheme), (j) => setEdTheme(SIDES[j]));
  // «لونُ السمة»: يُفرغ لونَ محرّر السمة المختارة — معاينةٌ كغيرها تحتاج «اعتماد».
  $('edReset').addEventListener('click', () => {
    if (!ed[edTheme]) return;
    const wasInvalid = invalid;
    ed[edTheme] = ''; edTouched = true;
    loadEd(); recover(wasInvalid); renderTarget(); send();
  });

  paintSwatches();
  setHex(START.hex, false, true);
  edTheme = light() ? 'light' : 'dark';
  if (START.target === 'editor') setTarget('editor'); else renderTarget();
  // مفتوحةً على المحرّر يبدأ التركيزُ على السمة: قارئُ الشاشة يسمع لأيّها وما يمنعه قبل المربّع (مراجعةُ التجربة).
  $(START.target === 'editor' ? (edTheme === 'dark' ? 'edDark' : 'edLight') : 'area').focus();
</script>
</body>
</html>`;
}

let open = null; // ‏{ panel, promise } — أداةٌ واحدةٌ مفتوحة

/**
 * يُبرز الأداةَ المفتوحة ويُرجع وعدَها، أو ‏null إن لم تكن مفتوحة. و‏`target` ‏(‏"accent" أو ‏"editor") ينقلها إليه [9b]:
 * أمرُ «اختر لونَ المحرّر» والأداةُ مفتوحةٌ على لون التطبيق يُريه المحرّرَ لا ما كان.
 */
function revealOpenPicker(target) {
  if (!open) return null;
  open.panel.reveal();
  if (target) void open.panel.webview.postMessage({ type: "target", target });
  return open.promise;
}

/**
 * يفتح الأداة ويُرجع وعدًا: ‏`true` إن اعتُمد لون، و`false` إن أُغلِقت بلا اعتماد.
 * ‏`fit(hex)` و‏`fitPreset(id)` ⇐ ‏`{ dark, light } | null`؛ ‏`onPreview(choice)` يطبّق المعاينة؛
 * ‏`onAccept(choice)` يعتمد؛ ‏`onCancel()` يعيد ما كان. والاختيارُ ‏`{ hex }` أو ‏`{ id }`.
 * ‏**الرسائلُ في طابورٍ واحد**: معاينةٌ متأخّرةٌ لا تُكتب بعد الإلغاء فتُبقي لونًا رُفض. ‏**والمعاينةُ المتقادمة تُهمَل**:
 * إن وصلت بعدها معاينةٌ أخرى فلا تُقاس ولا تُكتب — القياسُ ثقيلٌ (حتّى ‎0.9s‎ لكلّ لونٍ جديد) فسحبٌ بطيءٌ كان يصفّ
 * ثوانيَ من العمل المتأخّر أمام «اعتماد» (مراجعةُ الشيفرة).
 * ‏**الكتابةُ الفاشلة تُقال ولا تُجمّد الأداة**: اعتمادٌ فشل يُبقيها مفتوحةً ليُعاد أو يُلغى، وإلغاءٌ فشل يُغلقها.
 * ‏[AC-03/04] ‏`checkLook(look)` يصدّق المظهرَ الآتي من الصفحة (‏`{ frosted, opacity, glow }` أو ‏null)، و‏`glowOf(fit, look)`
 * ⇐ ‏`{ dark, light } | null` التوهّجُ الذي يُرسَم فعلًا في كلّ سمة؛ والاختيارُ يحمل ‏`look` معه. ‏`model`: مدى المظهر.
 * ‏`onWindowSetting()` يفتح إعدادَ شفافيّة النافذة (رابطُ الصفحة على ويندوز وماك).
 * ‏[9b] ‏`checkEditor(e)` يصدّق لونَ المحرّر الآتي من الصفحة (‏`{ dark, light }` موحَّدًا، أو ‏null فتسقط الرسالة)، و‏`fitEditors(e)`
 * ‏⇐ ‏`{ dark, light }` ما يُرسَم منه في كلّ سمة (‏e ‏null: ما في الإعدادات الآن). والاختيارُ يحمل ‏`editor` إن أرسلته الصفحة.
 */
function openPicker(vscode, { start, presets, model, fit, fitPreset, checkLook, glowOf, checkEditor, fitEditors, blocked, onPreview, onAccept, onCancel, onWindowSetting, iconPath, target }) {
  // ‏target: أمرُ المحرّر يصل ولم تُفتح بعدُ الأداةُ التي طُلبت قبله — تُبرَز وتنتقل إليه (مراجعةُ الشيفرة).
  const existing = revealOpenPicker(target);
  if (existing) return existing;
  const panel = vscode.window.createWebviewPanel(
    PANEL_TYPE, PANEL_TITLE,
    { viewColumn: vscode.ViewColumn.Active, preserveFocus: false },
    { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [] });
  if (iconPath) panel.iconPath = iconPath;
  panel.webview.html = buildPickerHtml(start, presets, model);
  let done = false;
  let queue = Promise.resolve();
  let previews = 0;
  let warned = false;
  const fail = (e) => {
    console.error("[AC-02] أداةُ لون التطبيق:", e);
    void vscode.window.showErrorMessage(plain(`تعذّرت كتابةُ لون التطبيق في الإعدادات: ${(e && e.message) || e}`));
  };
  const enqueue = (f) => (queue = queue.then(f).catch((e) => console.error("[AC-02] أداةُ لون التطبيق:", e)));
  // يقرأ رسالةَ الصفحة: لونٌ مخصَّصٌ بكودٍ نصّيّ، أو لونٌ جاهزٌ بمعرّف — وما سواهما لا يُصدَّق. ومعرّفٌ مجهولٌ أو كودٌ
  // تالفٌ قياسُه ‏null (‏fitPreset و‏fit هما الحَكَم)، فلا يُعايَن ولا يُعتمَد. والمظهرُ معه: تالفٌ أو غائبٌ يُسقط الرسالة.
  // ‏[9b] ولونُ المحرّر إن حملته: تالفٌ يُسقطها كالمظهر.
  const choiceOf = (m) => {
    const look = checkLook(m.look);
    if (!look) return null;
    let ed = null;
    if ("editor" in m) { ed = checkEditor ? checkEditor(m.editor) : null; if (!ed) return null; }
    const e = ed ? { editor: ed } : {};
    if (typeof m.hex === "string" && !("id" in m)) return { hex: m.hex, look, fit: fit(m.hex), ...e };
    if (typeof m.id === "string" && !("hex" in m)) return { id: m.id, look, fit: fitPreset(m.id), ...e };
    return null;
  };
  // ‏[AC-09] اللونُ المعروضُ الآن (آخرُ معاينةٍ صالحة): ما يمنعه يُعاد له حين يتغيّر الملفّ.
  let shown = start.preset ? { id: start.preset } : { hex: start.hex };
  const picked = (c) => ({ ...(c.id ? { id: c.id } : { hex: c.hex }), look: c.look, ...(c.editor ? { editor: c.editor } : {}) });
  const promise = new Promise((resolve) => {
    const finish = async (accepted, choice) => {
      if (done) return;
      done = true;
      try {
        if (accepted) await onAccept(choice); else await onCancel();
      } catch (e) {
        fail(e);
        if (accepted) { done = false; return; } // تبقى مفتوحةً: يُعاد الاعتمادُ أو يُلغى
      }
      open = null;
      resolve(accepted);
      panel.dispose();
    };
    panel.webview.onDidReceiveMessage((m) => {
      const isPreview = m && typeof m === "object" && (m.type === "preview" || m.type === "preset");
      const n = isPreview ? ++previews : previews;
      return enqueue(async () => {
        if (done || !m || typeof m !== "object") return;
        if (isPreview) {
          if (n !== previews) return; // تجاوزتها معاينةٌ أحدث
          const ed = "editor" in m ? { editor: m.editor } : {};
          const c = choiceOf(m.type === "preset" ? { id: m.id, look: m.look, ...ed } : { hex: m.hex, look: m.look, ...ed });
          if (!c) return;
          if (c.fit) shown = c; // لونٌ لا يمكن تقريبُه لا يُكتب: ما يُطبَّق ما زال السابق (مراجعةُ الاختبارات)
          const glow = c.fit ? glowOf(c.fit, c.look) : null;
          const edFit = fitEditors ? { edFit: fitEditors(c.editor || null) } : {};
          // ‏[AC-09] وما يمنعه: يُرسَل إن وُجد، وغيابُه في الردّ «لا شيء» (فيُخفى السطر).
          const bl = blocked ? blocked(c) : { accent: [], accentLeft: [] };
          const accBlocked = bl.accent, accLeft = bl.accentLeft || [];
          const acc = { ...(accBlocked.length ? { accBlocked } : {}), ...(accLeft.length ? { accLeft } : {}) };
          void panel.webview.postMessage({ type: "fit", ...(c.id ? { id: c.id } : { hex: c.hex }), look: c.look, fit: c.fit, glow,
            ...(c.editor ? { editor: c.editor } : {}), ...(bl.sample ? { sample: bl.sample } : {}), ...edFit, ...acc });
          if (c.fit && m.apply !== false) {
            try { await onPreview(picked(c)); } catch (e) { if (!warned) { warned = true; fail(e); } }
          }
        } else if (m.type === "accept") {
          const c = choiceOf(m);
          if (c && c.fit) await finish(true, picked(c));
        } else if (m.type === "cancel") {
          await finish(false);
        } else if (m.type === "windowSetting" && onWindowSetting) {
          // يفتح الإعدادَ ولا يمسّ الأداة: معاينتُها باقيةٌ حتّى تُعتمَد أو تُلغى.
          await onWindowSetting();
        }
      });
    });
    panel.onDidDispose(() => enqueue(() => finish(false)));
  });
  // ‏[AC-09] الملفُّ تغيّر (من الامتداد أو بيد المستخدم): ما يمنع اللونين يُعاد حسابُه ويُرسَل.
  const refresh = () => {
    if (done || !blocked) return;
    const b = blocked(shown);
    void panel.webview.postMessage({ type: "blocked", ...(b.sample ? { sample: b.sample } : {}),
      accent: b.accent, accentLeft: b.accentLeft || [], editor: b.editor, editorLeft: b.editorLeft });
  };
  open = { panel, promise, refresh };
  return promise;
}

/** ‏[AC-09] يُعيد للأداة المفتوحة (إن كانت) ما يمنع اللونين الآن — يُستدعى حين يتغيّر ‏`workbench.colorCustomizations`. */
function refreshOpenPicker() {
  if (open && open.refresh) open.refresh();
}

module.exports = { PANEL_TYPE, PANEL_TITLE, COPY, LOOK_MODEL, buildPickerHtml, openPicker, revealOpenPicker, refreshOpenPicker };
