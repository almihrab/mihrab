"use strict";
/**
 * [AC-01] لونُ التطبيق — يختار المستخدمُ لونَ التمييز (حافّةَ التركيز، والأزرار، وشريطَ الحالة،
 * والشارات، والتبويبَ النشِط، وتوهّجَ الزجاج) من ألوانٍ مقيسةٍ أو لونٍ يلتقطه بنفسه بأداة الالتقاط
 * ([AC-02]، ‏accent-picker.js).
 *
 * ## الآليّة: ‏`workbench.colorCustomizations` لا سماتٌ جديدة
 * سمةٌ لكلّ لونٍ تضاعف ملفّاتِ السمات سبعَ مرّات، وتُسقط ورقةَ الزجاج (المعلَّقةَ على صنفَي سِمتَي
 * محراب وحدهما). أمّا تخصيصُ الألوان فآليّةُ المنبع نفسُها لتعديل سمةٍ قائمة، وتُكتَب **بنطاق السمة**
 * (‏`"[محراب الداكنة]": {…}`) فلا تمسّ سمةً أخرى يختارها المستخدم.
 *
 * ## لا ندهس ما كتبه المستخدم
 * نحفظ في حالة الامتداد كلَّ مفتاحٍ كتبناه وقيمتَه. فعند التغيير نحذف مفتاحَنا **فقط إن بقي على ما
 * كتبناه** (لم يعدّله المستخدم بعدنا)، ولا نكتب مفتاحًا يملك المستخدمُ له قيمةً لم نكتبها نحن —
 * ولا **شريكَه**: الخلفيّةُ ونصُّها زوجٌ (‏PAIRS)، فمن كتب خلفيّةَ شريط الحالة لا نكتب نصَّه بحبرٍ حُسب لغيرها.
 * ومفتاحٌ قيمتُه ما نكتبه نحن نعدّه لنا: لا نميّزه عن مفتاحٍ كتبناه وضاعت حالتُنا (مزامنةُ الإعدادات دون
 * حالة الامتداد، أو نسخُ settings.json) — وتركُه للمستخدم كان يُعلِق اللونَ القديم للأبد. وإن غابت الحالةُ
 * كلُّها (‏undefined) استُعيدت من الملفّ: كلُّ مفتاحٍ يساوي ما يكتبه أيُّ لونٍ في القائمة أو اللونُ المخصَّص.
 * و«الفيروزيّ» هو السمةُ كما هي: اختيارُه يحذف مفاتيحَنا كلَّها ولا يكتب شيئًا؛ وكذلك لونٌ مخصَّصٌ يساويه.
 *
 * ## الألوانُ مقيسةٌ لا مختارةٌ بالعين
 * لكلّ لونٍ قيمتان (داكنةٌ وفاتحة)، وكلٌّ منها يجتاز القيودَ السبع (‏violations، بأسمائها):
 * ‏focus: الحافّةُ المركَّزة ‎≥ 3:1‎ على خلفيّة المحرّر (‏WCAG 1.4.11 لعناصر الواجهة)؛
 * ‏ink: نصُّ الأزرار وشريطِ الحالة ‎≥ 4.5:1‎ على اللون وعلى لون التحويم وعلى لون «بلا مجلّد»؛
 * ‏selection: نصُّ التحديد في القوائم ‎≥ 4.5:1‎ على لون التحديد المشتقّ من اللون؛
 * ‏tab: حبّةُ التبويب النشط تتميّز عن الشريط ونصُّها مقروءٌ وحافّتُها ‎≥ 3:1‎؛
 * ‏glass و‏menu و‏popup: ما تقيسه حرّاسُ الزجاج في L0 كلُّه بهذا اللون — النصُّ فوق البطاقات وحبّةِ العنوان عند
 *     ذروة التوهّج، والقوائمُ ولوحةُ الأوامر والإشعارات حتّى أدنى شفافيّة — **بالنموذج نفسِه** (‏MODEL أدناه)، لأنّ
 *     التوهّجَ وصبغةَ القوائم يُشتقّان من `focusBorder` الذي نغيّره هنا. وL0 يطابق النموذجين، ويقيس بحرّاسه هو
 *     الألوانَ السبعةَ وعيّناتٍ من اللون المخصَّص بعد تقريبها.
 * واللونُ المخصَّص يُقرَّب بأصغر خطوةٍ تجتاز القيودَ كلَّها معًا (‏fitAccent). وإطارُ القوس المطابَق وحدَه يُقاس على التحديد
 * أيضًا، فيُقرَّب وحدَه (‏bracketBorderOf) ‏[THM-01p].
 */

const { openPicker, revealOpenPicker, refreshOpenPicker } = require("./accent-picker.js");
const { plain } = require("./plain-text.js");

const SECTION = "mihrab.appearance";
const ACCENT_KEY = "accentColor";
const CUSTOM_KEY = "customAccentColor";
const CHOOSE_CMD = "mihrab.chooseAccentColor";
const PICK_CMD = "mihrab.pickAccentColor";
// [9b] أداةُ الألوان نفسُها على لون المحرّر — ومفتوحةً تُبرَز وتنتقل إليه.
const EDITOR_PICK_CMD = "mihrab.pickEditorColor";
const EDITOR_ITEM = "editor"; // بندُه في قائمة «لونُ التطبيق» — ليس لونًا
const OWNED_STATE_KEY = "mihrab.accent.owned";
// [AC-02] ما كان قبل أداة الالتقاط ما دامت مفتوحة: معاينتُها تُكتب في الإعدادات، فانهيارُ المضيف أو إعادةُ تحميل
// النافذة قبل الاعتماد كانت تُبقي المعاينةَ كأنّها اعتُمدت — فتُعاد هذه عند الإقلاع التالي (مراجعةُ التجربة).
const PICKER_PENDING_KEY = "mihrab.accent.pickerPending";
const CUSTOM_ID = "custom";
const DEFAULT_ID = "teal";
// [AC-03/04] مظهرُ الزجاج: قوّةُ التوهّج (إعدادُنا)، وكثافةُ الزجاج و«الزجاجُ» نفسُه (إعدادا المنبع). ولونُ التوهّج
// يساهم به الامتداد (‏package.json ‏colors) وافتراضُه ‏focusBorder كاملًا — فلا يُكتب إلّا حين يخفّ.
const GLOW_KEY = "glowStrength";
const OPACITY_KEY = "modernUIFrostedGlassOpacity";
const FROSTED_KEY = "modernUIFrostedGlass";
const GLOW_COLOR = "mihrab.glassGlow";
const OPACITY_DEFAULT = 80, OPACITY_MIN = 50, OPACITY_MAX = 100;
const DEFAULT_LOOK = Object.freeze({ frosted: true, opacity: OPACITY_DEFAULT, glow: 100 });
// [AC-06] لونُ المحرّر ("" = لونُ السمة). يبقى المحرّرُ مُصمَتًا (قرارُ المالك بتوصية مراجعة التجربة): Monaco لا ينعّم
// الخطَّ بدقّة البكسل الفرعيّ إلّا فوق خلفيّةٍ مُصمَتة، وتعليقاتُ السمة ‎≈4.7:1‎ تنزل عن المقروء بأوّل شفافيّة.
const EDITOR_KEY = "editorColor";
// [9b] لونُ المحرّر لكلّ سمة (قرارُ المالك): لونٌ واحدٌ كان يُقرَّب في السمة المعاكسة إلى غير ما قُصد (الفاتحُ رماديٌّ داكنٌ
// في الداكنة). والقديمُ (‏EDITOR_KEY، صدر في 1.143) احتياطٌ لسمةٍ إعدادُها فارغ — لا يُنقَل تلقائيًّا.
const EDITOR_KEYS = Object.freeze({ dark: "editorColorDark", light: "editorColorLight" });

// قيمُ السمتين التي يقيس عليها الاختبار — ويتحقّق الاختبارُ نفسُه أنّها تطابق ملفّات السمات
// وورقةَ الزجاج، فلا تنجرف صامتةً إن تغيّر لونٌ هناك. (‏editor و‏text تُؤخذ من MODEL أدناه.)
const THEMES = {
  dark: {
    label: "محراب الداكنة",
    surfaces: ["#12212B", "#12212B"], // sideBar.background · panel.background
    shell: "#0A161C",
    inks: ["#062420", "#F2F7F6"],
    hoverToward: "#FFFFFF",
    alpha: { tab: "33", activity: "38", sash: "99" },
    // التحديدُ في القوائم والأشجار: اللونُ ممزوجًا بسطح اللوحة، ونصُّه (النشِط · غيرُ النشِط).
    selection: { active: 0.28, inactive: 0.19 },
    selectionText: ["#EDE6D6", "#B7C2C4"],
    tabText: "#EDE6D6", // modernEditorTab.activeForeground
    // ‏[AC-06] ألوانُ الكود: ‏editor.foreground وكلُّ لونٍ في tokenColors — يُقاس عليها لونُ المحرّر (‎≥ 4.5:1‎).
    code: ["#D4DEDF", "#6FB2D8", "#738991", "#7FD1C1", "#A8CC85", "#E2926A", "#E3BE68", "#F48771"],
    // وأرقامُ الأسطر (العاديّ · الحاليّ): ‎≥ 3:1‎، أو ما هي عليه في السمة إن كان دونه.
    lineNumbers: ["#5A6E77", "#9DB0B6"],
    lineHighlight: "#16262E",
    // وما يُرسَم أيضًا فوق لون المحرّر: نصُّ التبويب النشط (‏tab.activeForeground) وألوانُ أزواج الأقواس
    // (‏editorBracketHighlight.foreground1–3) والقوسُ الخاطئ، كما في السمة ‏[THM-01n]. تُقاس كالكود: ‎4.5:1‎ أو ما هي عليه في السمة.
    onEditor: ["#EDE6D6", "#FFD700", "#DA70D6", "#179FFF", "#FF4D40"],
    // ‏[AC-06] المحرّرُ يُقرَّب أيضًا نحو هذا الطرف: يغمق في الداكنة ويفتح في الفاتحة، فيبقى لونُه.
    editorToward: "#000000",
    // ‏[THM-01b] طبقاتُ التحديد والبحث الشفّافةُ في السمة (‏LAYER_KEYS) — يتبع منها لونَ المحرّر المخصَّص شفافيّتُها لا لونُها.
    layers: ["#45947126", "#45947126", "#45947126", "#45947126", "#45947159", "#45947138", "#E3BE6826"],
    // ‏[THM-01c] شريطا السطر (‏BAND_KEYS: نطاقُ البحث في التحديد، وشريطُ السطر الذي يُنتقل إليه)، يُرسَمان تحت الطبقات. لونُهما
    // في السمة ‏[THM-01c-2]، وتكتبهما الأداةُ فوق المحرّر المخصَّص بكثافةٍ له، أو بلونٍ بديل (‏bandsFor) ‏[THM-01c-3].
    bands: ["#0A0B1098", "#687AB124"],
    // ‏[THM-01c-4] النتيجةُ الحاليّة: لونُها المُصمَت (‏editor.findMatchBackground) وإطارُها (‏editor.findMatchBorder) — يُقاس عليهما الشريطان.
    findMatch: ["#6B5420", "#E3BE68"],
    // ‏[THM-01i] ألوانُ مثال الكود في الأداة بأدوارها (‏sampleOf): كما تُرسَم في السمة، والاختبارُ يطابقها بملفّها.
    sample: { text: "#D4DEDF", keyword: "#E3BE68", fn: "#7FD1C1", string: "#A8CC85", comment: "#738991" },
  },
  light: {
    label: "محراب الفاتحة",
    surfaces: ["#EFE8D8", "#EFE8D8"],
    shell: "#E4DCC8",
    inks: ["#EAF6F2", "#10201C"],
    hoverToward: "#000000",
    alpha: { tab: "24", activity: "40", sash: "80" },
    selection: { active: 0.14, inactive: 0.09 },
    selectionText: ["#243B36", "#3A4940"],
    tabText: "#2C3B40",
    code: ["#33474C", "#0E776A", "#255F87", "#43565A", "#4C6B22", "#626B75", "#8A5A0E", "#A6431A", "#B3261E"],
    lineNumbers: ["#8F856F", "#6E6552"],
    lineHighlight: "#ECE5D2",
    onEditor: ["#2C3B40", "#1D4FB8", "#9A2C6E", "#5E5A00", "#CC0000"],
    editorToward: "#FFFFFF",
    layers: ["#0F7C6E1F", "#0F7C6E1F", "#0F7C6E1F", "#0F7C6E1F", "#0F7C6E40", "#0F7C6E26", "#C79A3E59"],
    bands: ["#98B2CD30", "#FDFF0020"],
    findMatch: ["#E3BE68", "#8A5A0E"],
    sample: { text: "#33474C", keyword: "#8A5A0E", fn: "#0E776A", string: "#4C6B22", comment: "#626B75" },
  },
};

/*
 * نموذجُ حرّاس الزجاج في L0 (‏tests/static/lint_checks/patches/mihrab_glass_css.py: ‏_glass_contrast و_glass_menu_contrast
 * و_glass_popup_contrast) — لأنّ كلَّ ما يقيسونه يُشتقّ من ‏focusBorder، وهو ما يكتبه لونُ التطبيق.
 * ‏**L0 يقرأ هذا الكائنَ** (بين العلامتين، ‏JSON خالص) ويطابقه بالسمتين وورقة الزجاج، ويقيس الألوانَ السبعة
 * بنموذجه هو (وبحارس التبويبات ‏_glass_tabs_readable) فوق ما يكتبه ‏customizationsFor، ويشغّل نموذجَ هذه الوحدة
 * ليطابق أدنى تباينٍ فيه أدناه هناك — فلا ينجرف أحدُهما عن الآخر.
 */
// MODEL-BEGIN
const MODEL = {
  "glass": {
    "tint": 0.45,
    "teal": 0.55,
    "bottom": 0.3,
    "tealInactive": 0.3,
    "bottomInactive": 0.15,
    "titlebarOff": 0.05,
    "header": 0.4,
    "menuTint": 0.18,
    "menuSelection": 0.3,
    "menuOff": 0.1,
    "quickInputOff": 0.1,
    "notificationsOff": 0.1
  },
  "dark": {
    "sheen": 0.04,
    "saturate": 1.85,
    "keybindingOpacity": 0.7,
    "colors": {
      "editor": "#0F1C24",
      "sideBar": "#12212B",
      "panel": "#12212B",
      "activityBar": "#142129",
      "shell": "#0A161C",
      "inactiveShell": "#0D1A21",
      "sectionHeader": "#182A34",
      "text": [
        "#C4CFD1",
        "#B7C2C4",
        "#B2C3C6",
        "#D4DEDF",
        "#D4DEDF"
      ],
      "activityInactive": "#93A0A5",
      "titleActive": "#C4CFD1",
      "titleInactive": "#9BA9AC",
      "menuBackground": "#152530",
      "menuForeground": "#F0F0F0",
      "menuEdge": "#F0F0F0",
      "quickInputBackground": "#152530",
      "quickInputForeground": "#C4CFD1",
      "notificationsBackground": "#152530",
      "notificationsForeground": "#C4CFD1"
    }
  },
  "light": {
    "sheen": 0.16,
    "saturate": 1.25,
    "keybindingOpacity": 0.85,
    "colors": {
      "editor": "#F5F0E4",
      "sideBar": "#EFE8D8",
      "panel": "#EFE8D8",
      "activityBar": "#EAE3D1",
      "shell": "#E4DCC8",
      "inactiveShell": "#E9E2D0",
      "sectionHeader": "#E7E0CE",
      "text": [
        "#3A4940",
        "#3A4940",
        "#4A4336",
        "#33474C",
        "#33474C"
      ],
      "activityInactive": "#675F50",
      "titleActive": "#3E4E44",
      "titleInactive": "#57594C",
      "menuBackground": "#FBF7EC",
      "menuForeground": "#2A3730",
      "menuEdge": "#2A3730",
      "quickInputBackground": "#EFE8D8",
      "quickInputForeground": "#3A4940",
      "notificationsBackground": "#EFE8D8",
      "notificationsForeground": "#3A4940"
    }
  }
};
// MODEL-END
for (const t of ["dark", "light"]) {
  THEMES[t].model = MODEL[t];
  THEMES[t].editor = MODEL[t].colors.editor;
  THEMES[t].text = MODEL[t].colors.text;
}

const HOVER_MIX = 0.1;
// «بلا مجلّد» حالةٌ لا تحويم: مزجٌ أبعدُ يُميّزه عن الشريط في لمحة (‏ΔE‏ ‎≥10.8‎ في الألوان السبعة بالسمتين، وكان
// بلون التحويم ‎4.1‎ في الفيروزيّ الداكن — لا يُرى). وحبرُ الشريط عليه مقيسٌ بقيد ‏ink.
const NOFOLDER_MIX = 0.25;

// قُرِّبت ثمانيةٌ من القيم الأصليّة بأصغر خطوة (‏fitAccent) لمّا اتّسع نموذجُ L0 في الأقسام 1–4 (التشبيعُ واللمعةُ
// والقوائمُ المصبوغةُ باللون): بقيمها الأولى كانت ترسب في الزجاج أو القوائم بسمةٍ واحدةٍ على الأقلّ.
// والعقيقيُّ أحمرُ برتقاليّ (تدرّجٌ ‎≈10°‎؛ كان ‎350°‎ فقُرئ ورديًّا)، والكهرمانيُّ الفاتحُ أكثرُ تشبّعًا (كان بنّيًّا):
// ‏#E07A62 يجتاز كما هو، و‏#B04A36 قُرِّب إلى ‏#AE5240، و‏#9A6410 يجتاز كما هو (مراجعةُ التجربة).
// ولمعانُ ألوان الداكنة متقاربٌ عمدًا (‎0.28–0.32‎، والفيروزيُّ ‎0.305‎): ما يبدو أسطعَ منها تشبّعٌ لا ضوء.
const ACCENTS = [
  { id: "teal", label: "فيروزيّ", detail: "لونُ محراب — السمةُ كما هي", dark: "#31A796", light: "#0F7C6E" },
  { id: "emerald", label: "زمرّديّ", dark: "#48A669", light: "#1E7A46" },
  { id: "lapis", label: "لازورديّ", dark: "#5B95E5", light: "#3770B8" },
  { id: "amethyst", label: "بنفسجيّ", dark: "#9E84DB", light: "#795EBD" },
  { id: "carnelian", label: "عقيقيّ", dark: "#E07A62", light: "#AE5240" },
  { id: "amber", label: "كهرمانيّ", dark: "#BE8F3F", light: "#9A6410" },
  { id: "slate", label: "رصاصيّ", dark: "#8193A6", light: "#5C6E81" },
];

// ── حسابُ الألوان (sRGB كما يمزج المتصفّح في color-mix) ──

function parseHex(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex || "").trim());
  if (!m) return null;
  return [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16));
}

// التقريبُ إلى الزوجيّ عند النصف كما في ‏round() عند حرّاس L0 (‏_mix_hex): بـ‏Math.round اختلف لونُ الاختصار فوق
// توهّج الفاتحة بقناةٍ واحدة (‎#3F4B44‎ مقابل ‎#3F4A44‎) فاختلف التباينُ ‎0.05‎ — والنموذجان يجب أن يتطابقا.
function roundHalfEven(v) {
  const f = Math.floor(v);
  if (v - f !== 0.5) return Math.round(v);
  return f % 2 === 0 ? f : f + 1;
}

function toHex(rgb) {
  return "#" + rgb.map((v) => roundHalfEven(v).toString(16).padStart(2, "0").toUpperCase()).join("");
}

/** `color-mix(in srgb, a t, b)` */
function mix(a, b, t) {
  const ca = parseHex(a), cb = parseHex(b);
  return toHex(ca.map((x, i) => x * t + cb[i] * (1 - t)));
}

// النصوعُ دالّةٌ خالصةٌ للنصّ، وبحثُ اللون المخصَّص يطلبه للون نفسه آلافَ المرّات (نصفُ زمن التنشيط في القياس):
// يُحفَظ بحدٍّ أعلى، ويُطرَد الأقدمُ إذا امتلأ. الحدُّ فوق ما يمرّ به أوسعُ بحث (‎~22 ألفَ لونٍ‎ للأحمر بكثافة ‎80‎)،
// فلا يُطرَد لونٌ في بحثٍ واحد؛ وكلفتُه بضعةُ ميغابايتات.
const LUMINANCE_MEMO_MAX = 32768;
const luminanceMemo = new Map();

function luminance(hex) {
  const hit = luminanceMemo.get(hex);
  if (hit !== undefined) return hit;
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = parseHex(hex).map(lin);
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  if (luminanceMemo.size >= LUMINANCE_MEMO_MAX) luminanceMemo.delete(luminanceMemo.keys().next().value);
  luminanceMemo.set(hex, y);
  return y;
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

function hoverOf(accent, theme) {
  return mix(theme.hoverToward, accent, HOVER_MIX);
}

function noFolderOf(accent, theme) {
  return mix(theme.hoverToward, accent, NOFOLDER_MIX);
}

/** أدنى تباينٍ للحبر على أسطح الشريط والأزرار: اللون، ولونُ التحويم، ولونُ «بلا مجلّد». */
function inkContrast(ink, accent, theme) {
  return Math.min(contrast(ink, accent), contrast(ink, hoverOf(accent, theme)), contrast(ink, noFolderOf(accent, theme)));
}

/** حبرُ النصّ على اللون: أعلى الحبرَين تباينًا على الأسطح الثلاثة معًا. */
function inkFor(accent, theme) {
  return theme.inks.reduce((best, ink) => inkContrast(ink, accent, theme) > inkContrast(best, accent, theme) ? ink : best);
}

/** ‏`saturate()` بمصفوفة Filter Effects، في sRGB أو في الخطّيّ — يُحسَب الاثنان ويغلب الأسوأ (كما في L0). */
function saturate(hex, s, linear) {
  const m = [[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
    [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
    [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]];
  let c = parseHex(hex).map((x) => x / 255);
  if (linear) c = c.map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
  let out = m.map((row) => Math.min(1, Math.max(0, row[0] * c[0] + row[1] * c[1] + row[2] * c[2])));
  if (linear) out = out.map((x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055));
  return toHex(out.map((x) => x * 255));
}

/**
 * ما يقيسه L0 بهذا اللون: لكلّ مجموعةٍ أدنى «تباينٍ ÷ حدِّه» (‏‎≥1‎ يجتاز)، وأدنى تباينٍ خامٍ، وكلُّ تباينٍ قيس
 * (‏seen — يطابق L0 مجموعتَها بعينها: حالةٌ يُسقطها النموذجُ تُرى ولو لم تكن الدنيا).
 * ‏glass: النصُّ فوق البطاقات وحبّةِ العنوان عند ذروة التوهّج (والأيقوناتُ غيرُ النشطة ‎≥3‎)؛ ‏menu: نصُّ القوائم
 * واختصاراتُها وحافّةُ التحديد ‎≥3‎ حتّى أدنى شفافيّة؛ ‏popup: لوحةُ الأوامر والإشعارات حتّى أدنى شفافيّة.
 */
function glassChecks(accent, theme, G = MODEL.glass) {
  const T = theme.model, c = T.colors;
  const margin = { glass: Infinity, menu: Infinity, popup: Infinity };
  const raw = { glass: Infinity, menu: Infinity, popup: Infinity };
  const seen = { glass: [], menu: [], popup: [] };
  const note = (k, fg, bg, need) => {
    const r = contrast(fg, bg);
    seen[k].push(r);
    if (r < raw[k]) raw[k] = r;
    if (r / need < margin[k]) margin[k] = r / need;
  };
  const shells = [c.shell, c.inactiveShell];
  const sat = (h, lin) => saturate(h, T.saturate, lin);
  // حبّةُ شريط العنوان: نشطةً بقشرتها وذروتها، وغيرَ نشطةٍ بقشرتها وتوهّجها الخافت.
  for (const [fg, shell, teal, bottom] of [[c.titleActive, c.shell, G.teal, G.bottom],
    [c.titleInactive, c.inactiveShell, G.tealInactive, G.bottomInactive]]) {
    for (const a of [teal, bottom]) for (const lin of [false, true]) {
      const back = sat(mix(accent, shell, a), lin);
      for (const sheen of [0, T.sheen]) note("glass", fg, mix("#FFFFFF", mix(c.sideBar, back, G.tint - G.titlebarOff), sheen), 4.5);
    }
  }
  // البطاقات: الشريطُ الجانبيّ (ورأسُ قسمه) واللوحةُ وشريطُ الأنشطة، فوق كلِّ ذروة.
  const peaks = [];
  for (const shell of shells) for (const a of [G.teal, G.bottom]) for (const lin of [false, true]) peaks.push(sat(mix(accent, shell, a), lin));
  [c.sideBar, c.panel, c.activityBar].forEach((surface, i) => {
    for (const back of peaks) for (const sheen of [0, T.sheen]) {
      const glass = mix("#FFFFFF", mix(surface, back, G.tint), sheen);
      const grounds = [glass];
      if (i === 0 && c.sectionHeader) grounds.push(mix(c.sectionHeader, glass, G.header));
      for (const g of grounds) {
        for (const t of c.text) note("glass", t, g, 4.5);
        if (i === 2) note("glass", c.activityInactive, g, 3);
      }
    }
  });
  // القوائمُ ولوحةُ الأوامر والإشعارات: فوق المحرّر والقشرتين وتوهّجهما (بلا تشبيع)، بالشفافيّة الافتراضيّة والدنيا.
  const grounds = [c.editor];
  for (const shell of shells) grounds.push(shell, mix(accent, shell, G.teal), mix(accent, shell, G.bottom));
  const inner = mix(accent, c.menuBackground, G.menuTint);
  for (const opacity of [0.8, 0.5]) {
    for (const back of grounds) {
      const bg = mix(inner, back, opacity - G.menuOff);
      const sel = mix(accent, bg, G.menuSelection);
      note("menu", c.menuForeground, bg, 4.5);
      note("menu", c.menuForeground, sel, 4.5);
      note("menu", mix(c.menuForeground, bg, T.keybindingOpacity), bg, 4.5);
      note("menu", c.menuEdge, bg, 3);
      note("menu", c.menuEdge, sel, 3);
      for (const [pbg, pfg, off] of [[c.quickInputBackground, c.quickInputForeground, G.quickInputOff],
        [c.notificationsBackground, c.notificationsForeground, G.notificationsOff]]) {
        note("popup", pfg, mix(pbg, back, opacity - off), 4.5);
      }
    }
  }
  return { margin, raw, seen };
}

/**
 * [AC-03/04] نموذجُ الزجاج بالمظهر: الكثافةُ تتبع ‏modernUIFrostedGlassOpacity كما هي (كمعادلة ‏--mihrab-glass-tint في
 * الورقة، بلا تقريب: المنبعُ يقصرها على مداها ولا يقرّبها)، والتوهّجاتُ الأربعُ (النشطةُ وغيرُ النشطة) تُضرَب في
 * شفافيّة لون التوهّج ‏`k` ‏(‎0–1‎).
 */
function glassFor(opacity, k) {
  const G = MODEL.glass;
  return { ...G, tint: G.tint + (opacity - OPACITY_DEFAULT) / 100,
    teal: G.teal * k, bottom: G.bottom * k, tealInactive: G.tealInactive * k, bottomInactive: G.bottomInactive * k };
}

/** حدودُ الإعدادات: قيمةٌ تالفةٌ أو خارجَ المدى تُقصَر عليه، وغيرُ العدد افتراضُها. والقوّةُ عددٌ صحيح، والكثافةُ كما هي. */
function lookOf(frosted, opacity, glow) {
  const num = (x) => typeof x === "number" && Number.isFinite(x);
  return { frosted: frosted !== false,
    opacity: num(opacity) ? Math.min(OPACITY_MAX, Math.max(OPACITY_MIN, opacity)) : OPACITY_DEFAULT,
    glow: num(glow) ? Math.min(100, Math.max(0, Math.round(glow))) : 100 };
}

/**
 * [AC-04] قوّةُ التوهّج المكتوبة: نسبةٌ صحيحةٌ ‏‎0–100‎ — لأنّ المنبع يرسم شفافيّةَ اللون مقرَّبةً إلى منزلتين (‏formatRGBA:
 * ‏toFixed(2))، فالمستوياتُ المرسومةُ مئةٌ وواحد لا ‏256. ‏`alphaByte(p)` بايتٌ يعود إلى ‏p/100 نفسِها حين يُرسَم (يحرسه
 * اختبار): فما يقيسه النموذجُ هو المرسومُ لا تقريبُه — كان البايتُ يُرسَم أقوى بنحو ‏1.3‏ فيرسب ‎17%‎ ممّا خُفِّف (مراجعتا
 * الشيفرة والاختبارات).
 */
function alphaByte(p) {
  return Math.round(p * 2.55);
}

/**
 * [AC-04] أقوى توهّجٍ (نسبةٌ ‏‎0–100‎) لا يتجاوز ما طلبه المستخدم **ولا يرسب ما دونه**، بهذا اللون وهذه الكثافة: زجاجٌ أشفُّ
 * يُظهر التوهّجَ من خلف البطاقات فينخفض التباين، فالكثافةُ تُطبَّق كما اختيرت ويُخفَّف التوهّجُ وحدَه. صعودٌ من الصفر حتّى
 * أوّل رسوب: الرسوبُ ليس رتيبًا تمامًا بالتوهّج (تقريبُ ‏mix إلى ‎8‎ بتّات يترك قيمًا ناجحةً معزولةً فوق أوّل رسوب)، والبحثُ
 * الثنائيّ كان يقع على إحداها أو دونها بحسب مساره (مراجعةُ الشيفرة). وبلا توهّجٍ تجتاز الألوانُ أدنى كثافة (يحرسه L0
 * للألوان السبعة وعيّنات)؛ ولونٌ لا يجتاز حتّى بلا توهّجٍ يُقال في سجلّ المضيف ويُكتب بلا توهّج.
 */
const glowMemo = new Map();
const glowWarned = new Set(); // سطرٌ واحدٌ لكلّ لونٍ وسمة: منزلقُ الأداة يمرّ بكثافاتٍ كثيرة (مراجعةُ الشيفرة)
// ‏[WEB-19] الألوانُ السبعةُ بالكثافة الافتراضيّة تجتاز التوهّجَ كلَّه (‎0–100‎) في السمتين، فالجوابُ ما طلبه المستخدم
// بلا بحث. والبحثُ ‎101‎ فحصِ تباينٍ لكلّ سمة، يجريه كلُّ تنشيطٍ بالإعدادات الافتراضيّة: نحو ‎250ms‎ في node على
// المكتب، ويجري كذلك في عامل الويب. اختبارٌ يعيد البحثَ لكلّ لونٍ هنا (‏glowSearch)، فلونٌ يرسب يومًا يُرى لا يُفترَض.
const GLOW_FULL_AT_DEFAULT = new Set(ACCENTS.flatMap((a) => [`dark|${a.dark}`, `light|${a.light}`]));
function glowFor(accent, theme, look) {
  const t = theme === THEMES.dark ? "dark" : theme === THEMES.light ? "light" : "";
  if (look.opacity === OPACITY_DEFAULT && GLOW_FULL_AT_DEFAULT.has(`${t}|${accent}`)) return look.glow;
  return glowSearch(accent, theme, look);
}
function glowSearch(accent, theme, look) {
  const key = `${theme.label}|${accent}|${look.opacity}|${look.glow}`;
  if (glowMemo.has(key)) return glowMemo.get(key);
  const ok = (p) => Object.values(glassChecks(accent, theme, glassFor(look.opacity, p / 100)).margin).every((m) => m >= 1);
  let best = -1;
  while (best < look.glow && ok(best + 1)) best++;
  if (best < 0) {
    if (!glowWarned.has(theme.label + accent)) {
      glowWarned.add(theme.label + accent);
      console.error(`[AC-04] ${accent} لا يُقرأ فوق زجاج ${theme.label} بكثافة ${look.opacity} حتّى بلا توهّج`);
    }
    best = 0;
  }
  if (glowMemo.size >= FIT_MEMO_MAX) glowMemo.delete(glowMemo.keys().next().value);
  glowMemo.set(key, best);
  return best;
}

/** شفافيّةٌ ‎0–255‎ بايتًا ست عشريًّا يُلحَق بـ‎#RRGGBB‎. */
function alphaHex(a) {
  return Math.min(255, Math.max(0, Math.round(a))).toString(16).padStart(2, "0").toUpperCase();
}

/** أدنى «تباينٍ ÷ حدِّه» للنصّ فوق الزجاج عند ذروة التوهّج بهذا اللون (‏‎≥1‎ يجتاز). */
function glassContrast(accent, theme) {
  return glassChecks(accent, theme).margin.glass;
}

// حبّةُ التبويب النشط: لونُ المحرّر ممزوجًا بالتمييز (‏gen_themes.py) — وإلّا بقيت فيروزيّةً مع كلّ لون.
const TAB_MIX = 0.22;

function tabPillOf(accent, theme) {
  return mix(accent, theme.editor, TAB_MIX);
}

function selectionOf(accent, theme) {
  return {
    active: mix(accent, theme.surfaces[0], theme.selection.active),
    inactive: mix(accent, theme.surfaces[0], theme.selection.inactive),
  };
}

/** القيودُ السبع (‏focus، ‏selection، ‏tab، ‏ink، ‏glass، ‏menu، ‏popup)؛ تُرجع قائمةَ ما خُرِق (فارغةً حين يجتاز). */
function violations(accent, theme) {
  const out = [];
  const sel = selectionOf(accent, theme);
  if (contrast(theme.selectionText[0], sel.active) < 4.5 ||
      contrast(theme.selectionText[1], sel.inactive) < 4.5) out.push("selection");
  if (contrast(accent, theme.editor) < 3) out.push("focus");
  // حبّةُ التبويب النشط (‏_glass_tabs_readable في L0): تتميّز عن الشريط ‎≥1.3‎، ونصُّها ‎≥4.5‎، وحافّةُ الحالة
  // بلون التمييز ‎≥3‎ فوقها وفوق الصفّ المحدَّد غيرِ النشط.
  const pill = tabPillOf(accent, theme);
  if (contrast(pill, theme.editor) < 1.3 || contrast(theme.tabText, pill) < 4.5 ||
      contrast(accent, pill) < 3 || contrast(accent, sel.inactive) < 3) out.push("tab");
  const ink = inkFor(accent, theme);
  if (inkContrast(ink, accent, theme) < 4.5) out.push("ink");
  const g = glassChecks(accent, theme).margin;
  for (const k of ["glass", "menu", "popup"]) if (g[k] < 1) out.push(k);
  return out;
}

/**
 * يقرّب لونًا مخصَّصًا بأصغر خطوةٍ تجتاز القيود: نحو الأبيض أو الأسود (يرفع تباينَ الحافّة؛ الأبيضُ
 * أوّلًا في الداكنة والأسودُ في الفاتحة) ثمّ نحو لون نصّ السمة (‏theme.text[0]: رماديٌّ محايدٌ فيها يُخفّف
 * التشبّع). والاثنان لازمان: الأحمرُ الفاقعُ في الفاتحة يحتاج غمقًا ليُقرأ النصُّ عليه، والغمقُ المشبَّعُ يُعتِم
 * التوهّجَ تحت الزجاج — فلا يجتاز بالأسود وحدَه أبدًا (قِيس: ‎#FF0000‎). يُرجع null إن تعذّر.
 * والبحثُ ثقيل (‎0.1–0.45s‎: مئاتُ النماذج الزجاجيّة)، فيُحفَظ ناتجُه لكلّ لونٍ وسمة: التحقّقُ في صندوق الإدخال،
 * ثمّ الحفظُ، ثمّ التطبيقُ — ثلاثُ مرّاتٍ للّون نفسِه — بحسابٍ واحد. وعند الإقلاع يُبذَر من حالة الامتداد (‏seedFit).
 */
const fitMemo = new Map();
// حدُّ الذاكرة: كلُّ لونٍ تعاينه أداةُ الالتقاط يُحفَظ، فسحبٌ طويلٌ كان ينمّيها بلا حدّ (مراجعةُ الشيفرة).
const FIT_MEMO_MAX = 64;

function fitAccent(hex, theme) {
  if (!parseHex(hex)) return null;
  const base = toHex(parseHex(hex));
  const key = theme.label + base;
  if (!fitMemo.has(key)) {
    if (fitMemo.size >= FIT_MEMO_MAX) fitMemo.delete(fitMemo.keys().next().value);
    fitMemo.set(key, fitSearch(base, theme));
  }
  return fitMemo.get(key);
}

/** يبذر الذاكرةَ بناتجٍ محفوظ — لا يُقبَل إلّا إن اجتاز القيودَ الآن (فنموذجٌ تغيّر بتحديثٍ لا يُطبّق قديمًا). */
function seedFit(hex, theme, fitted) {
  const base = parseHex(hex) && toHex(parseHex(hex));
  if (base && parseHex(fitted) && violations(fitted, theme).length === 0) fitMemo.set(theme.label + base, fitted);
}

function fitSearch(base, theme) {
  if (violations(base, theme).length === 0) return base;
  // بحثٌ ثنائيّ الأبعاد: خطوةٌ نحو الأبيض/الأسود (الإضاءة) ثمّ خطوةٌ نحو رماديّ السمة (التشبّع)،
  // ويُختار أقربُ ناجحٍ إلى الأصل (أصغرُ مجموع خطوتين). الرماديُّ لونُ نصّ السمة: محايدٌ فيها.
  const tones = theme === THEMES.dark ? ["#FFFFFF", "#000000"] : ["#000000", "#FFFFFF"];
  const neutral = theme.text[0];
  let best = null;
  for (let total = 1; total <= 24 && !best; total++) {
    for (let a = 0; a <= total && !best; a++) {
      const b = total - a;
      for (const tone of tones) {
        const c = mix(neutral, mix(tone, base, a * 0.05), b * 0.05);
        if (a * 0.05 <= 1 && b * 0.05 <= 1 && violations(c, theme).length === 0) { best = c; break; }
      }
    }
  }
  return best;
}

/**
 * اللونُ المعتمَد لكلّ سمة، أو null لـ«الفيروزيّ» (السمةُ كما هي) أو لمدخلٍ لا يصلح. وشرطُ السمتين معًا دفاعيّ:
 * لم يوجد لونٌ يتعذّر تقريبُه في إحداهما (‏216‏ لونًا على شبكةٍ و‏54‏ عيّنة) — فهو ورسالةُ «لا يمكن» في أداة الالتقاط
 * لا يبلغهما اختبار، ويبقيان لأنّ نموذجًا يتغيّر قد يجعل لونًا متعذّرًا.
 */
function resolveAccent(id, customHex) {
  if (!id || id === DEFAULT_ID) return null;
  if (id === CUSTOM_ID) {
    const dark = fitAccent(customHex, THEMES.dark);
    const light = fitAccent(customHex, THEMES.light);
    return dark && light ? { dark, light } : null;
  }
  const a = ACCENTS.find((x) => x.id === id);
  return a ? { dark: a.dark, light: a.light } : null;
}

/**
 * مفاتيحُ السمة التي يحملها لونُ التمييز (واختبارُ الاكتمال يسرد ما بصبغته في السمتين ولا نكتبه، بعلّته).
 * التحويمُ والتحديدُ هنا **مشتقّةٌ** من اللون، وفي السمتين مختارةٌ باليد للفيروزيّ (‏#3BB9A8 مثلًا لا يُشتقّ) —
 * فلا تطابقها بالفيروزيّ، ولذا لا يكتب الفيروزيُّ شيئًا (ولا لونٌ مخصَّصٌ يساويه: ‏desiredBlocks).
 */
function customizationsFor(accent, theme) {
  const ink = inkFor(accent, theme);
  const sel = selectionOf(accent, theme);
  return {
    "focusBorder": accent,
    // ‏[THM-01k] إطارُ الخيار المفعَّل في حقول البحث وغيرها: المنبعُ يشتقّ تعبئتَه من ‏focusBorder، وإطارُه أزرقُ ثابت.
    "inputOption.activeBorder": accent,
    "button.background": accent,
    "button.hoverBackground": hoverOf(accent, theme),
    "button.foreground": ink,
    "statusBar.background": accent,
    "statusBar.foreground": ink,
    // «بلا مجلّد»: اشتقاقٌ أبعدُ من التحويم (‏NOFOLDER_MIX) — حبرُ الشريط فوقه مقيسٌ بقيد ‏ink، والسمتان على الاشتقاق نفسِه.
    "statusBar.noFolderBackground": noFolderOf(accent, theme),
    "activityBarBadge.background": accent,
    "activityBarBadge.foreground": ink,
    "badge.background": accent,
    "badge.foreground": ink,
    "activityBar.activeBorder": accent,
    "tab.activeBorderTop": accent,
    "editorBracketMatch.border": accent,
    "modernTab.activeBackground": accent + theme.alpha.tab,
    "modernActivityBarItem.activeBackground": accent + theme.alpha.activity,
    "modernSash.gripForeground": accent + theme.alpha.sash,
    "modernEditorTab.activeBackground": tabPillOf(accent, theme),
    "list.activeSelectionBackground": sel.active,
    "list.inactiveSelectionBackground": sel.inactive,
    // ونصُّ البند المحدَّد في الاقتراحات ‏list.activeSelectionForeground (افتراضُ المنبع) — مقيسٌ بقيد ‏selection.
    "editorSuggestWidget.selectedBackground": sel.active,
  };
}

// ‏[THM-01p] إطارُ تطابق القوس وحدَه يُري القوسين (التعبئةُ شفّافة)، فحدُّه ‎3:1‎ على ما تحته كما في حارس السمة.
const BRACKET_BORDER = "editorBracketMatch.border";
const BRACKET_SELECTION = "editor.selectionBackground";
const BRACKET_STEP = 0.01;

/**
 * ‏[THM-01p] إطارُ تطابق القوس بلون التمييز ‏`accent`: هو نفسُه إن رُئي ‎3:1‎ على المحرّر والسطر الحاليّ والتحديد، وإلّا فأقربُ درجةٍ منه
 * تبلغها نحو الأبيض في الداكنة والأسود في الفاتحة. ‏fitAccent لا يقيس التحديد، ولو قيّدناه به لتغيّر لونُ المستخدم في الأزرار وشريط
 * الحالة وغيرها من أجل إطارٍ واحد. ‏`keys`: ما يُكتب في كتلة السمة، وفيها ألوانُ المحرّر المخصَّص إن وُجد؛ وما غاب منها فمن السمة.
 * ولا يجتمع تظليلُ السطر الحاليّ مع التحديد في المنبع، فيُقاس كلٌّ وحدَه.
 */
function bracketBorderOf(accent, theme, keys) {
  const editor = keys["editor.background"] || theme.editor;
  const line = keys["editor.lineHighlightBackground"] || theme.lineHighlight;
  const selection = keys[BRACKET_SELECTION] || theme.layers[LAYER_KEYS.indexOf(BRACKET_SELECTION)];
  const grounds = [editor, line, layerOver(selection, editor)];
  let border = accent;
  for (let i = 1; i * BRACKET_STEP <= 1 && grounds.some((g) => contrast(border, g) < 3); i++) {
    border = mix(theme.hoverToward, accent, i * BRACKET_STEP);
  }
  return border;
}

/**
 * ‏[9b] إعداداتُ لون المحرّر كما كُتبت: ‏`{ legacy, dark, light }`. وما لا يقرؤه ‏parseHex (لم يُكتب، أو كُتب بيدٍ في الملفّ
 * فلم يمرّ بالصيغة) فارغ: فيأخذ القديمَ كالفارغ بدل أن يُسقِطه إلى لون السمة (مراجعةُ الشيفرة). وما يقرؤه يبقى كما كان
 * في 1.143 (‏`3a7bd5` بلا ‏#، أو بمسافات): لا يختفي لونٌ كان يُطبَّق بالترقية (مراجعةُ الاختبارات).
 */
function editorSettings(conf) {
  const s = (k) => { const v = conf.get(k, ""); return typeof v === "string" && parseHex(v) ? v : ""; };
  return { legacy: s(EDITOR_KEY), dark: s(EDITOR_KEYS.dark), light: s(EDITOR_KEYS.light) };
}

/** ‏[9b] لونُ المحرّر في كلّ سمة: إعدادُها، وإن كان فارغًا فالقديمُ الواحد، وإلّا لونُ السمة (‏""). */
function editorFor(e) {
  return { dark: e.dark || e.legacy || "", light: e.light || e.legacy || "" };
}

/**
 * ما ينبغي أن نملكه: `{ "[لافتة السمة]": { مفتاح: قيمة } }`، فارغٌ للفيروزيّ بالمظهر الافتراضيّ. ولونُ التوهّج
 * (‏mihrab.glassGlow) يُكتب حين يخفّ عن الكامل وحدَه — بلونها في كلّ سمة، والفيروزيُّ معه بقيمة السمة —
 * ولا يُكتب بلا زجاج (البوّابةُ مطفأةٌ فلا توهّجَ يُرسَم).
 * ‏`editorHex`: لونُ المحرّر — نصٌّ للسمتين معًا، أو ‏`{ dark, light }` لكلّ سمةٍ لونُها (‏editorFor) [9b].
 */
function desiredBlocks(id, customHex, look = DEFAULT_LOOK, editorHex = "") {
  const editor = typeof editorHex === "string" ? { dark: editorHex, light: editorHex } : editorHex || {};
  const r = resolveAccent(id, customHex);
  const teal = ACCENTS.find((a) => a.id === DEFAULT_ID);
  const out = {};
  for (const t of ["dark", "light"]) {
    const accent = r ? r[t] : teal[t];
    const keys = r && r[t] !== teal[t] ? customizationsFor(accent, THEMES[t]) : {};
    // يُكتب حين يخفّ التوهّج، **وحين يشفّ الزجاجُ عن الافتراض ولو لم يخفّ**: بلا قيمةٍ مكتوبةٍ ترسم الورقةُ احتياطَها
    // المخفَّفَ بالكثافة (لمن عطّل الامتداد) — وهو أخفُّ ممّا يُقرأ فعلًا بهذا اللون.
    if (look.frosted) {
      const p = glowFor(accent, THEMES[t], look);
      if (p < 100 || look.opacity < OPACITY_DEFAULT) keys[GLOW_COLOR] = accent + alphaHex(alphaByte(p));
    }
    // ‏[AC-06] ولونُ المحرّر مستقلٌّ عن لون التطبيق: يُكتب مع الفيروزيّ أيضًا.
    Object.assign(keys, editorCustomizations(editor[t] || "", THEMES[t]));
    // ‏[THM-01p] بعد لون المحرّر: التحديدُ الذي يُقاس عليه الإطارُ تحديدُه.
    if (BRACKET_BORDER in keys) keys[BRACKET_BORDER] = bracketBorderOf(accent, THEMES[t], keys);
    if (Object.keys(keys).length) out[`[${THEMES[t].label}]`] = keys;
  }
  return out;
}

/**
 * ‏[T1173] أيعرف هذا البناءُ الإعداد؟ المنبعُ يسجّل إعدادَي الزجاج في سطح المكتب وحدَه، وكتابةُ غير المسجَّل ترمي فلا يُحفظ اللونُ
 * بعدها. وللمسجَّل افتراضٌ دائمًا، وقيمةٌ في ملفّ المستخدم (زامنها من المكتب) لا تعني أنّه مسجَّل.
 */
function registered(vscode, section, key) {
  const ins = vscode.workspace.getConfiguration(section).inspect(key);
  return !!ins && ins.defaultValue !== undefined;
}

/** أفي هذا البناء زجاج؟ بلا إعدادَيه لا يُرسَم زجاجٌ ولا توهّج، فلا تعرض الأداةُ أدواتِهما. */
function hasGlass(vscode) {
  return registered(vscode, "workbench", FROSTED_KEY) && registered(vscode, "workbench", OPACITY_KEY);
}

/** المظهرُ الحاليّ من الإعدادات. */
function readLook(vscode) {
  const wb = vscode.workspace.getConfiguration("workbench");
  return lookOf(wb.get(FROSTED_KEY, true), wb.get(OPACITY_KEY, OPACITY_DEFAULT),
    vscode.workspace.getConfiguration(SECTION).get(GLOW_KEY, 100));
}

/**
 * ‏[AC-03/04] مدى المظهر لأداة الالتقاط: الشفافيّةُ المعروضة ‏`offset − opacity` ‏= ‎100‎ − كثافةِ البطاقة، والكثافةُ
 * ‏`tint + opacity − 80` (‏glassFor) — فالإزاحةُ من النموذج لا رقمٌ يُنسى حين تتغيّر الكثافة.
 */
const LOOK_MODEL = Object.freeze({ min: OPACITY_MIN, max: OPACITY_MAX, offset: Math.round(100 - MODEL.glass.tint * 100 + OPACITY_DEFAULT) });

/** مفاتيحُ المظهر الثلاثة: ‏`[حقل، قسم، مفتاح، افتراض]`. */
const LOOK_KEYS = [["frosted", "workbench", FROSTED_KEY, true], ["opacity", "workbench", OPACITY_KEY, OPACITY_DEFAULT],
  ["glow", SECTION, GLOW_KEY, 100]];

/** يصدّق مظهرًا آتيًا من الصفحة: الأنواعُ والمدى كما يكتبها الإعداد — وما سواه ‏null (لا يُقصَر على المدى فيُكتب ما لم يُطلب). */
function checkLook(l) {
  if (!l || typeof l !== "object" || typeof l.frosted !== "boolean") return null;
  const { opacity, glow } = l;
  if (typeof opacity !== "number" || !Number.isFinite(opacity) || opacity < OPACITY_MIN || opacity > OPACITY_MAX) return null;
  if (!Number.isInteger(glow) || glow < 0 || glow > 100) return null;
  return { frosted: l.frosted, opacity, glow };
}

/** القيمُ المكتوبةُ في إعدادات المستخدم كما هي (‏null: غيرُ مكتوبة) — ما يُعاد إليه عند الإلغاء. */
function lookGlobals(vscode) {
  const out = {};
  for (const [f, section, key] of LOOK_KEYS) {
    const ins = vscode.workspace.getConfiguration(section).inspect(key);
    out[f] = ins && ins.globalValue !== undefined ? ins.globalValue : null;
  }
  return out;
}

/**
 * المظهرُ كما تعرضه الأداة: المنزلقان بخطوة ‏1 فالقيمُ تُقرَّب كما يقرّبها المتصفّح (‏`72.5` ⇐ شفافيّةُ ‏63 ⇐ ‏72). هو ما تبدأ
 * به الصفحة، وما يُقارَن به ما تُرسله: الحقلُ المساوي له لم يمسّه المستخدم.
 */
function pageLook(look) {
  return { frosted: look.frosted, opacity: LOOK_MODEL.offset - Math.round(LOOK_MODEL.offset - look.opacity), glow: Math.round(look.glow) };
}

/** حقولُ المظهر التي يضبطها إعدادُ مساحة العمل: كتابتُنا العامّةُ لا تظهر تحتها، فتُطفأ في الأداة. */
function lockedLook(vscode) {
  return LOOK_KEYS.filter(([, section, key]) => {
    const ins = vscode.workspace.getConfiguration(section).inspect(key);
    return !!ins && (ins.workspaceValue !== undefined || ins.workspaceFolderValue !== undefined);
  }).map(([f]) => f);
}

/**
 * يكتب المظهرَ: ما غيّره المستخدمُ وحدَه (‏`base`: ما بدأت به الصفحة). والحقلُ الذي عاد إلى ما بدأ به يُعاد إلى المكتوب قبل
 * الأداة (‏`prev` من lookGlobals) — لا تُكتب قيمتُه المقرَّبةُ أو المقصورةُ على المدى (‏72.5 لا تصير 72 بالاعتماد — مراجعةُ
 * الشيفرة). والقيمةُ التي تساوي الافتراضَ تُمحى بدل أن تُكتب. وما لا يعرفه البناءُ لا يُكتب ‏[T1173].
 */
async function writeLook(vscode, look, base, prev) {
  for (const [f, section, key, def] of LOOK_KEYS) {
    if (!registered(vscode, section, key)) continue;
    const conf = vscode.workspace.getConfiguration(section);
    if (base && look[f] === base[f]) {
      const was = prev && prev[f] !== null && prev[f] !== undefined ? prev[f] : undefined;
      const ins = conf.inspect(key);
      if ((ins ? ins.globalValue : undefined) !== was) await conf.update(key, was, vscode.ConfigurationTarget.Global);
      continue;
    }
    if (conf.get(key, def) === look[f]) continue;
    const d = conf.inspect(key).defaultValue; // مسجَّلٌ، فله افتراض
    await conf.update(key, look[f] === d ? undefined : look[f], vscode.ConfigurationTarget.Global);
  }
}

/** يعيد القيمَ المكتوبةَ كما كانت (‏lookGlobals)، ولا يكتب ما لم يتغيّر ولا ما لا يعرفه البناء. */
async function restoreLook(vscode, prev) {
  for (const [f, section, key] of LOOK_KEYS) {
    if (!registered(vscode, section, key)) continue;
    const conf = vscode.workspace.getConfiguration(section);
    const was = prev && prev[f] !== null && prev[f] !== undefined ? prev[f] : undefined;
    const ins = conf.inspect(key);
    if ((ins ? ins.globalValue : undefined) !== was) await conf.update(key, was, vscode.ConfigurationTarget.Global);
  }
}

/** التوهّجُ الذي يُرسَم فعلًا بهذا اللون المقرَّب وهذا المظهر في كلّ سمة (‏glowFor) — أو ‏null بلا زجاج. */
function glowOf(fit, look) {
  return look.frosted ? { dark: glowFor(fit.dark, THEMES.dark, look), light: glowFor(fit.light, THEMES.light, look) } : null;
}

/**
 * ما نكتبه لأيّ لونٍ في القائمة أو للّون المخصَّص الحاليّ، لكلّ كتلة — لاستعادة الملكيّة حين تغيب حالتُنا كلُّها:
 * كلُّ مفتاحٍ في الملفّ قيمتُه إحدى هذه نعدّه لنا (ولا يُستعاد ما عدّله المستخدم).
 */
function recoverOwned(current, customHex, look = DEFAULT_LOOK) {
  const owned = {};
  const ids = ACCENTS.map((a) => a.id).concat(parseHex(customHex) ? [CUSTOM_ID] : []);
  for (const id of ids) {
    for (const [block, keys] of Object.entries(desiredBlocks(id, customHex, look))) {
      const b = current && current[block];
      if (!b || typeof b !== "object") continue;
      for (const [k, v] of Object.entries(keys)) if (b[k] === v) (owned[block] = owned[block] || {})[k] = v;
    }
  }
  // ‏[AC-04] ولونُ التوهّج بأيّ شفافيّة: كتبناه بمظهرٍ تغيّر منذ ذلك (كثافةٌ أو قوّة) — فلا يطابق ما نريده الآن، وكان
  // يُعَدّ للمستخدم فيبقى توهّجٌ مخفَّفٌ لا يُمحى (مراجعتا الشيفرة والاختبارات). لنا إن كان لونُه لوناً نكتبه في هذه السمة.
  for (const t of ["dark", "light"]) {
    const block = `[${THEMES[t].label}]`, b = current && current[block];
    const v = b && typeof b === "object" && b[GLOW_COLOR];
    if (typeof v !== "string" || !/^#[0-9A-F]{8}$/.test(v)) continue;
    const ours = ids.map((id) => (resolveAccent(id, customHex) || ACCENTS.find((a) => a.id === DEFAULT_ID))[t]);
    if (ours.includes(v.slice(0, 7))) (owned[block] = owned[block] || {})[GLOW_COLOR] = v;
  }
  // ‏[AC-06] ولونُ المحرّر بأيّ لون — لا يُعَدّ كألوان التطبيق (مراجعةُ الاختبارات: حالةٌ ضاعت ثمّ تغيّر اللونُ أو أُفرغ فعلِقت
  // مفاتيحُه للأبد): بصمته. محرّرٌ مقروءٌ (ناتجُ ‏fitEditor) وتبويبُه بلونه حرفًا وسطرُه الحاليُّ بفرق السمة — ثلاثةٌ لا يكتبها
  // المستخدمُ هكذا معًا. والطرفيّةُ معها إن كانت بلونه.
  for (const t of ["dark", "light"]) {
    const block = `[${THEMES[t].label}]`, b = current && current[block];
    const o0 = editorStampOwned(b, THEMES[t]);
    if (o0) Object.assign((owned[block] = owned[block] || {}), o0);
  }
  // ‏[THM-01p] وإطارُ القوس بلون التمييز نفسِه، كما كتبناه قبل ‏bracketBorderOf، أو مقيسًا على لون المحرّر المكتوب في الملفّ
  // وما نكتبه نحن معه (لا كتلةِ المستخدم كما هي: قد يكتب التحديدَ بلونه أو بصيغةٍ لا نكتبها):
  // كلاهما لا يطابق ما نريده الآن بلا لون محرّر، فكان يُعَدّ للمستخدم ولا يُمحى.
  for (const t of ["dark", "light"]) {
    const block = `[${THEMES[t].label}]`, b = current && current[block];
    if (!b || typeof b !== "object" || typeof b[BRACKET_BORDER] !== "string") continue;
    const ours = editorCustomizations(b["editor.background"] || "", THEMES[t]);
    const accents = ids.map((id) => resolveAccent(id, customHex)).filter(Boolean).map((r) => r[t]);
    if (accents.some((a) => b[BRACKET_BORDER] === a || b[BRACKET_BORDER] === bracketBorderOf(a, THEMES[t], ours))) {
      (owned[block] = owned[block] || {})[BRACKET_BORDER] = b[BRACKET_BORDER];
    }
  }
  return owned;
}

/**
 * مفاتيحُ المحرّر التي هي لنا في كتلة سمةٍ بلا حالة (‏recoverOwned)، أو ‏null إن لم تكن فيها بصمةُ محرّرنا: البصمةُ وخلفيّةُ
 * الطرفيّة والطبقاتُ وتحديدُ الطرفيّة. والدمجُ يسأله حين لا تعرف الحالةُ طبقاتِ محرّر الملفّ (‏adoptedLayers).
 */
function editorStampOwned(b, theme) {
  const e = b && typeof b === "object" && b["editor.background"];
  if (typeof e !== "string" || !/^#[0-9A-F]{6}$/.test(e) || e === theme.editor) return null;
  if (b["tab.activeBackground"] !== e || b["editor.lineHighlightBackground"] !== lineHighlightOf(e, theme) || !editorReadable(e, theme)) return null;
  const o = {};
  for (const k of ["editor.background", "tab.activeBackground", "editor.lineHighlightBackground"]) o[k] = b[k];
  if (b["terminal.background"] === e) o["terminal.background"] = e;
  // ‏[THM-01b] والطبقاتُ بما نكتبه لهذا المحرّر حرفًا (‏layersFor حتميّةٌ فيه): طبقةٌ غيّر المستخدمُ شفافيّتَها بيده، أو كتبها
  // بلون السمة قبل هذه الأداة، تبقى له ما لم تطابق مجموعتُها كلُّها ناتجَنا حرفًا (مراجعةُ الشيفرة). وتحديدُ الطرفيّة لنا إن كان
  // بقيمة تحديدنا، مع طرفيّتنا ومجموعةِ التحديد كاملةً.
  // وبالمجموعة كاملةً: الدمجُ يكتب طبقاتِ المجموعة كلَّها أو لا شيءَ منها، فمجموعةٌ ناقصةٌ أو فيها مفتاحٌ لا نكتبه ليست لنا —
  // وطبقتُنا تساوي قيمةَ السمة كثيرًا، فطبقةٌ واحدةٌ كتبها بيده بقيمة السمة كانت تُعَدّ لنا فتُمحى (مراجعةُ الشيفرة).
  // والثمنُ مقبول: إن عدّل منها مفتاحًا واحدًا (أو أضاف إليها مفتاحًا لا نكتبه) ثمّ ضاعت الحالة، بقيت طبقاتُنا الأخرى فيها
  // له لا تُمحى، والأداةُ تقولها كلَّها له فيحذفها بيده؛ ومع الحالة تُمحى (مراجعتا الشيفرة والاختبارات).
  const L = layersFor(e, theme);
  const whole = LAYER_GROUPS.filter((g) => g.every((k) => (WRITTEN_LAYERS.includes(k) ? b[k] === L[k] : !(k in b))));
  for (const g of whole) for (const k of g) if (k in b) o[k] = b[k];
  if (o["terminal.background"] && whole.includes(LAYER_GROUPS[0]) && b[TERMINAL_SELECTION] === L["editor.selectionBackground"]) o[TERMINAL_SELECTION] = b[TERMINAL_SELECTION];
  return o;
}

/**
 * يدمج ما نريده في تخصيصات المستخدم. نقيّةٌ: لا تمسّ إعدادًا، تُرجع الناتجَ وما صرنا نملكه.
 * ‏(١) يُحذف مفتاحٌ كتبناه سابقًا إن بقي على قيمتنا (وإلّا فقد صار للمستخدم فيُترَك). وللمفتاح في الملكيّة قيمةٌ أو
 *     قائمةُ قيم: أثناء الكتابة تُحفظ القديمةُ والجديدةُ معًا (‏unionOwned)، فكتابةٌ فشلت لا تُيتِّم مفاتيحَ اللون القديم.
 *     وفي كلّ كتلةٍ دمجناها علامةُ ‏LAYERS_KNOWN (‏true). ويُرجَع ما تبنّيناه من الملفّ (‏adopted) ليُحفظ مع القديم أثناء الكتابة.
 * ‏(٢) يُكتب مفتاحٌ نريده إلّا إن كان للمستخدم فيه قيمةٌ ليست لنا — **هو وشركاؤه في زوجه** (‏PAIRS): نصٌّ حُسب
 *     حبرُه على لوننا لا يُكتب فوق خلفيّةٍ اختارها المستخدم (قِيس: ‎1.11:1‎ على شريط حالةٍ أبيض)، ولا خلفيّةٌ تحت
 *     نصٍّ اختاره (نصُّ التحديد مثلًا — نحن لا نكتبه، فكتابتُه منه وحدَه).
 * ‏(٣) كتلةُ سمةٍ ليست كائنًا (قيمةٌ تالفةٌ في الملفّ) تُترك كما هي ولا يُكتب فيها.
 */
const PAIRS = [
  ["button.background", "button.hoverBackground", "button.foreground"],
  ["statusBar.background", "statusBar.noFolderBackground", "statusBar.foreground"],
  ["activityBarBadge.background", "activityBarBadge.foreground"],
  ["badge.background", "badge.foreground"],
  ["list.activeSelectionBackground", "list.activeSelectionForeground"],
  ["list.inactiveSelectionBackground", "list.inactiveSelectionForeground"],
  ["editorSuggestWidget.selectedBackground", "editorSuggestWidget.selectedForeground"],
];

/**
 * ‏[AC-06] حمايةُ المحرّر في اتّجاهٍ واحد (لا زوجٌ متماثل — مراجعةُ الشيفرة: تبويبٌ كتبه المستخدمُ كان يُبطل لونَ المحرّر كلَّه
 * بصمت): المحرّرُ قُرِّب على ألوان الكود، فمن كتب نصَّه (‏editor.foreground، في كتلة السمة أو أعلى الملفّ) لا يُكتب له شيء؛
 * ومن كتب خلفيّتَه لا تُكتب توابعُها؛ والطرفيّةُ لا تُكتب تحت نصٍّ كتبه لها. وما كتبه من التوابع يبقى له وحدَه.
 */
const EDITOR_FOLLOWERS = ["tab.activeBackground", "editor.lineHighlightBackground", "terminal.background"];

// ── [THM-01b] طبقاتُ التحديد والبحث فوق لون المحرّر ──

// تكرارُ التحديد ثمّ أنواعُ تظليل الكلمة الثلاثة (‏OCCURRENCES في حارس L0).
const OCC_KEYS = ["editor.selectionHighlightBackground", "editor.wordHighlightBackground",
  "editor.wordHighlightTextBackground", "editor.wordHighlightStrongBackground"];
/**
 * الطبقاتُ التي تتبع المحرّر: ‏OCC_KEYS، ثمّ التحديد، ثمّ التحديدُ غيرُ النشِط (والبحثُ مفتوحٌ يُرسَم به)، ثمّ بقيّةُ نتائج البحث —
 * بترتيب ‏THEMES[t].layers. لونُها لونُ السمة وتتبع المحرّرَ شفافيّتُها: فوق محرّرٍ آخرَ كانت شفافيّةُ السمة تُخفيها أو تطمس الكود.
 */
const LAYER_KEYS = [...OCC_KEYS, "editor.selectionBackground", "editor.inactiveSelectionBackground",
  "editor.findMatchHighlightBackground"];
// ‏[THM-01c] مفتاحا شريطَي السطر بترتيب ‏THEMES[t].bands: يُرسَمان على السطر كلّه تحت الزخارف العاديّة كلّها، وبينهما باسم الصنف
// (‏findScope ثمّ rangeHighlight — حارسُ L0 وعقودُ L1).
const BAND_KEYS = ["editor.findRangeHighlightBackground", "editor.rangeHighlightBackground"];
// ‏[THM-01d] التراكباتُ التي يرسمها المحرّرُ فعلًا، من الأسفل: التحديدُ (أو غيرُ النشِط، أو السطرُ الحاليّ) أرضيّةٌ إن كان، ثمّ
// شريطا السطر ‏[THM-01c]، ثمّ الزخارفُ بترتيبها في المنبع (تكرارُ التحديد ثمّ تظليلُ الكلمة ثمّ بقيّةُ نتائج البحث؛ ‏`many:` فوق ألف نتيجةٍ تنزل البقيّةُ
// تحت التكرار وتظليل الكلمة). هي معرِّفاتُ ‏tests/static/editor_layer_stacks.json بترتيبها، والاختبارُ يطابقها بالملفّ.
const LAYER_STACKS = ["selection+word", "inactive+word", "occurrence+word", "selection+other", "inactive+other",
  "selection+word+other", "inactive+word+other", "word+other", "line+word+other", "occurrence+other",
  "occurrence+word+other", "many:other+occurrence", "many:other+word", "many:other+occurrence+word",
  "many:line+other+word", "many:selection+other+word", "many:inactive+other+word", "range", "range+occurrence",
  "range+other", "range+word", "line+range", "selection+range", "inactive+range", "range+occurrence+other",
  "range+occurrence+word", "range+word+other", "line+range+other", "line+range+word", "selection+range+other",
  "selection+range+word", "inactive+range+other", "inactive+range+word", "range+occurrence+word+other",
  "line+range+word+other", "selection+range+word+other", "inactive+range+word+other", "many:range+other+occurrence",
  "many:range+other+word", "many:range+other+occurrence+word", "many:line+range+other+word",
  "many:selection+range+other+word", "many:inactive+range+other+word", "scope", "scope+occurrence", "scope+other",
  "scope+word", "line+scope", "selection+scope", "inactive+scope", "scope+occurrence+other", "scope+occurrence+word",
  "scope+word+other", "line+scope+other", "line+scope+word", "selection+scope+other", "selection+scope+word",
  "inactive+scope+other", "inactive+scope+word", "scope+occurrence+word+other", "line+scope+word+other",
  "selection+scope+word+other", "inactive+scope+word+other", "many:scope+other+occurrence", "many:scope+other+word",
  "many:scope+other+occurrence+word", "many:line+scope+other+word", "many:selection+scope+other+word",
  "many:inactive+scope+other+word", "scope+range", "scope+range+occurrence", "scope+range+other", "scope+range+word",
  "line+scope+range", "selection+scope+range", "inactive+scope+range", "scope+range+occurrence+other",
  "scope+range+occurrence+word", "scope+range+word+other", "line+scope+range+other", "line+scope+range+word",
  "selection+scope+range+other", "selection+scope+range+word", "inactive+scope+range+other",
  "inactive+scope+range+word", "scope+range+occurrence+word+other", "line+scope+range+word+other",
  "selection+scope+range+word+other", "inactive+scope+range+word+other", "many:scope+range+other+occurrence",
  "many:scope+range+other+word", "many:scope+range+other+occurrence+word", "many:line+scope+range+other+word",
  "many:selection+scope+range+other+word", "many:inactive+scope+range+other+word"];
const LINE = "line"; // السطرُ الحاليّ: مُصمَتٌ، فلا يكون إلّا أرضيّة
const STACK_KEYS = { line: [LINE], selection: ["editor.selectionBackground"], inactive: ["editor.inactiveSelectionBackground"],
  scope: [BAND_KEYS[0]], range: [BAND_KEYS[1]], occurrence: [OCC_KEYS[0]], word: OCC_KEYS.slice(1),
  other: ["editor.findMatchHighlightBackground"] };
// ما يُرسَم وحدَه على السطر الحاليّ: تظليلُ الكلمة وبقيّةُ النتائج. لا التحديدان (السطرُ يغيب مع أيّ تحديد —
// ‏currentLineHighlight.ts) ولا تكرارُ التحديد (لا يُرسَم إلّا مع تحديد). والسطرُ لا يقيّد طبقةً في سِمتَينا اليوم (فُحص نحوُ
// ‎5500‎ محرّرٍ مقرَّب)؛ يبقى في القياس لأنّ المحرّرَ يرسمه، والاختبارُ يقيسه من ملفّ البيانات.
const LAYER_ON_LINE = [...OCC_KEYS.slice(1), "editor.findMatchHighlightBackground"];
// ‏[THM-01d] وما يسوء فيه الكودُ عن السمة بـ‎0.05‎ لا ‎0.1‎: أضيقُ التراكبات في ملفّ البيانات (الاستثناءاتُ المسمّاة:
// وصفُ كلٍّ منها هناك، ‏what، يبدأ بـ«استثناءٌ مسمًّى» ويقول متى يقع) — هامشُها هناك (‏measured − floor) هو هذا، والاختبارُ يطابقه.
// ‏[THM-01c-2] وكلُّ تراكبٍ فيه شريطُ سطر (‏BAND_STACK) بالقاعدة لا بالقائمة: الشريطان يُنزلان الكودَ فيضيق ما فوقهما.
const TIGHT_STACKS = ["selection+other", "selection+word+other", "many:selection+other+word"];
const BAND_STACK = (id) => /(^|[:+])(range|scope)(\+|$)/.test(id);
const LAYER_MARGIN = 0.1, TIGHT_MARGIN = 0.05;
const stackMargin = (id) => (TIGHT_STACKS.includes(id) || BAND_STACK(id) ? TIGHT_MARGIN : LAYER_MARGIN);
// كلُّ تراكبٍ يُقاس: كلُّ طبقةٍ وحدَها فوق المحرّر، وما يُرسَم على السطر فوقه، ثمّ التراكباتُ — وكلُّ بديلٍ في موضعٍ تراكبٌ
// مستقلّ (موضعُ word ثلاثةُ تراكبات). ‏`{ keys, margin }`.
// ‏[THM-01c-3] والطبقاتُ تُقاس بما ليس فيه شريط (‏LAYER_PAINTS)، والشريطان بما هما فيه (‏BAND_PAINTS، و‏rest ما فيه من غيرهما):
// منطقةُ البحث الكحليّةُ تُغمّق ما تحتها فترفع الكودَ في السمة، فكانت حدودُ تراكباتها تطلب من الطبقات ما أعطاه الشريطُ هناك —
// فتنطفئ فوق محرّرٍ لا يحتاج الشريطَ كثيفًا (التحديدُ غيرُ النشِط ‎2%‎ من ظهوره على محرّرٍ شبهِ أسود).
const ALL_PAINTS = [...LAYER_KEYS.map((k) => [k]), ...LAYER_ON_LINE.map((k) => [LINE, k])]
  .map((keys) => ({ keys, margin: LAYER_MARGIN }))
  .concat(LAYER_STACKS.flatMap((id) => id.replace(/^many:/, "").split("+")
    .reduce((acc, tok) => acc.flatMap((s) => STACK_KEYS[tok].map((k) => [...s, k])), [[]])
    .map((keys) => ({ keys, margin: stackMargin(id) }))));
const LAYER_PAINTS = ALL_PAINTS.filter((p) => !p.keys.some((k) => BAND_KEYS.includes(k)));
const BAND_PAINTS = ALL_PAINTS.filter((p) => p.keys.some((k) => BAND_KEYS.includes(k)))
  .map((p) => ({ ...p, rest: p.keys.filter((k) => !BAND_KEYS.includes(k)) }));
const BAND_PAINTS_OF = Object.fromEntries(BAND_KEYS.map((k) => [k, BAND_PAINTS.flatMap((p, i) => (p.keys.includes(k) ? [i] : []))]));
// ‏[THM-01c] فهارسُ تراكبات ‏LAYER_PAINTS التي فيها كلُّ طبقة (يعيد ‏computeLayers حسابَها وحدَها حين تتغيّر الطبقة).
const PAINTS_OF = Object.fromEntries(LAYER_KEYS.map((k) => [k, LAYER_PAINTS.flatMap((p, i) => (p.keys.includes(k) ? [i] : []))]));
// والطرفيّةُ تحديدُها لونُ تحديد المحرّر في السمة — يُكتب معه ما دامت خلفيّةُ الطرفيّة ونصُّها لم يكتبهما المستخدم،
// ولا يُكتب إن تُركت مجموعةُ التحديد للسمة. وليس من المجموعة: من كتب تحديدَ الطرفيّة وحدَه لا تُترك مجموعةُ تحديد المحرّر للسمة، بل تتبع (مراجعةُ الشيفرة).
const TERMINAL_SELECTION = "terminal.selectionBackground";
// ‏[THM-01b] علامةُ حالةٍ تعرف الطبقات في كتلةٍ دمجناها: في الحالة وحدها، لا تُكتب في الملفّ. بغيابها تُقرأ طبقاتُنا من الملفّ
// نفسه (‏adoptedLayers)، وبحضورها ما ليس في الحالة منها للمستخدم بوجوده. وهي مفتاحٌ غيرُ لونيٍّ بين مفاتيح الألوان في
// الملكيّة، لا يستثنيها شيءٌ اليوم ولا يلزمه: حلقةُ الحذف لا تحذف بها شيئًا (لا مفتاحَ بهذا الاسم في الملفّ بقيمة ‏true)،
// والاتّحادُ يجعلها ‏[true] فتبقى صادقة. وما يمرّ لاحقًا على مفاتيح الملكيّة ألوانًا يستثنيها.
const LAYERS_KNOWN = "mihrab.layersKnown";
const THEME_BLOCKS = ["dark", "light"].map((t) => `[${THEMES[t].label}]`);
// ‏[THM-01b] إن كتب المستخدمُ مفتاحًا من مجموعةٍ لا نكتب منها شيئًا (يبقى ما كتبه بلونه وما لم يكتبه على السمة): تظليلُ كلمةٍ بشفافيّتنا فوق تحديدٍ بلونه لم يُقَس
// على لونه (‏selection+word)، ونتيجةٌ أخرى بشفافيّتنا يُختبر بيانُها عن النتيجة الحاليّة التي في السمة (فإن غيّرها لم يبقَ
// الاختبارُ اختبارًا).
// ‏[THM-01c-3] إطارا الشريطين (للمستخدم دائمًا، تقولهما الأداة).
const BAND_BORDERS = ["editor.findRangeHighlightBorder", "editor.rangeHighlightBorder"];
// ‏[THM-01c-3] والمجموعةُ الثالثة خلفيّتا الشريطين وحدهما (قرارُ المالك): إطاراهما (‏BAND_BORDERS) للمستخدم ولا يمنعانهما، لأنّ
// الإطارَ خطٌّ حول السطر لا يغطّي الكود، والشريطان تحته يُقاسان على المحرّر وحده. أمّا إطارُ النتيجة الحاليّة فيبقى في مجموعة
// البحث بقاعدة الحضور: يُقاس على بقيّة النتائج وعلى شريط السطر (‏NON_TEXT في حارس L0)، فإطارٌ بلون المستخدم فوق نتائجَ بلوننا
// لم يُقَس. ومجموعةٌ مستقلّة: مفتاحٌ فيها لا يمنع التحديدَ ولا البحث.
const LAYER_GROUPS = [
  LAYER_KEYS.slice(0, 6),
  ["editor.findMatchBackground", "editor.findMatchHighlightBackground", "editor.findMatchBorder"],
  BAND_KEYS,
];
// ما تكتبه الأداةُ من الطبقات: السبعُ ثمّ الشريطان (‏layersFor لمحرّرٍ غير محرّر السمة).
const WRITTEN_LAYERS = [...LAYER_KEYS, ...BAND_KEYS];

const layerOver = (v, g) => mix(v.slice(0, 7), g, parseInt(v.slice(7), 16) / 255);
// اللونُ تحت الكود في تراكبٍ ‏`s` (مفاتيحُ من الأسفل) بطبقات ‏`L` فوق المحرّر والسطرِ الحاليّ ‏`line`، وأضعفُ ألوان الكود عليه.
const paint = (L, s, editor, line) => s.reduce((g, k) => (k === LINE ? line : layerOver(L[k], g)), editor);
const weakestCode = (g, theme) => Math.min(...theme.code.map((c) => contrast(c, g)));

// ‏[THM-01b] ذاكرةُ ‏layersFor لكلّ كائنِ سمة (حتميّة؛ وبلغت يومَها ‎140 ms‎ على محرّرٍ داكنٍ مشبع، وتُستدعى في كلّ معاينة — مراجعةُ الشيفرة).
// بالكائن لا بالاسم: نسخةٌ معدَّلةٌ من السمة (في الاختبار) لا تأخذ ناتجَ الأصل.
const layersMemo = new WeakMap();
const floorsMemo = new WeakMap();

/**
 * طبقاتُ السمة فوق المحرّر ‏`editor` (ناتجِ ‏fitEditor). لكلّ طبقةٍ أوّلًا أصغرُ شفافيّةٍ (بايت) تُبلغها تباينَها مع المحرّر في السمة —
 * فتظهر كما تظهر هناك. ثمّ ما دام تراكبٌ (‏LAYER_PAINTS، بلا شريط) أضعفُ ألوان الكود فيه دون حدّه — ما هو عليه في التراكب نفسِه في السمة
 * ناقصَ هامشه (‎0.1‎، و‎0.05‎ لـ‏TIGHT_STACKS) — يُخفَّف بايتًا أظهرُ طبقات التراكبات الفاشلة نسبةً إلى ظهورها في السمة: فيتوزّع
 * التخفيفُ على طبقات التراكب ولا تدفعه طبقةٌ وحدها. ولا تنزل طبقةٌ عن ‎01‎: يقف التخفيفُ حين لا يبقى في التراكبات الفاشلة طبقةٌ
 * فوقها، فيبقى ما عَلِق منها دون حدّه (محرّرٌ بلون الكود). ثمّ تُرفع كلُّ طبقةٍ خُفّفت، بترتيب ‏LAYER_KEYS، ما بقيت
 * التراكباتُ التي هي فيها فوق حدودها. والسطرُ الحاليُّ ‏lineHighlightOf(editor) أرضيّةٌ لا تُخفَّف. ثمّ الشريطان بعدها (‏bandsFor) ‏[THM-01c-3].
 * لمحرّر السمة طبقاتُها السبعُ هي (ولا تكتب الأداةُ له شيئًا). ‏`{ key: #RRGGBBAA }` بترتيب ‏WRITTEN_LAYERS.
 *
 * ‏recoverOwned يعرف طبقاتِنا بهذا الناتج حرفًا: تغييرُ الخوارزميّة أو ‏THEMES.layers أو ‏THEMES.bands أو ألوانِ الكود يجعل الطبقاتِ التي كتبتها
 * نسخةٌ سابقةٌ تُحسَب للمستخدم فلا تُمحى، إن ضاعت الحالةُ المحفوظة (مزامنةُ إعدادات) — كـ‏lineHighlightOf اليوم (مراجعةُ الشيفرة).
 */
function layersFor(editor, theme) {
  let memo = layersMemo.get(theme);
  if (!memo) layersMemo.set(theme, (memo = new Map()));
  if (!memo.has(editor)) {
    if (memo.size >= FIT_MEMO_MAX) memo.delete(memo.keys().next().value);
    memo.set(editor, computeLayers(editor, theme));
  }
  return { ...memo.get(editor) };
}

function computeLayers(editor, theme) {
  const L0 = Object.fromEntries(LAYER_KEYS.map((k, i) => [k, theme.layers[i]]));
  if (editor === theme.editor) return L0;
  const line = lineHighlightOf(editor, theme);
  // حدُّ كلِّ تراكب: أضعفُ الكود فيه بطبقات السمة على محرّرها ناقصَ هامشه (ليس ‏floor ملفِّ البيانات: ذاك حدُّ السمة نفسِها).
  // وهو لا يتعلّق بمحرّر المستخدم، فيُحسب مرّةً لكلّ كائنِ سمة.
  let floors = floorsMemo.get(theme);
  if (!floors) {
    floors = LAYER_PAINTS.map((p) => weakestCode(paint(L0, p.keys, theme.editor, theme.lineHighlight), theme) - p.margin);
    floorsMemo.set(theme, floors);
  }
  const target = Object.fromEntries(LAYER_KEYS.map((k) => [k, contrast(layerOver(L0[k], theme.editor), theme.editor)]));
  const hex = (k, a) => L0[k].slice(0, 7) + a.toString(16).padStart(2, "0").toUpperCase();
  const L = {}, A = {}, top = {};
  // ‏[THM-01c] أضعفُ الكود في كلّ تراكب محفوظٌ، وتغييرُ طبقةٍ يعيد حسابَ التراكبات التي هي فيها وحدَها: الخوارزميّةُ نفسُها
  // والناتجُ نفسُه حرفًا (كانت تراكباتُ شريطَي السطر تخمّس عددَها، فبلغت أسوأُ معاينةٍ ‏‎257 ms‎، وتزايديًّا ‏‎105 ms‎).
  const code = [];
  const set = (k, a) => {
    A[k] = a; L[k] = hex(k, a);
    if (code.length) for (const i of PAINTS_OF[k]) code[i] = weakestCode(paint(L, LAYER_PAINTS[i].keys, editor, line), theme);
  };
  // ما بقي من ظهورها في السمة: ما فوق ‎1:1‎ منه (كما يقيسه الاختبار) — النسبةُ الخامُ تنضغط قرب ‎1‎ (مراجعةُ الشيفرة).
  const shown = (k) => (contrast(layerOver(L[k], editor), editor) - 1) / (target[k] - 1);
  // التراكباتُ الفاشلة بترتيب ‏LAYER_PAINTS (يحكم ترتيبُها كسرَ التعادل أدناه).
  const failing = () => LAYER_PAINTS.filter((p, i) => code[i] < floors[i]).map((p) => p.keys);
  for (const k of LAYER_KEYS) {
    let a = 1;
    while (a < 255 && contrast(layerOver(hex(k, a), editor), editor) < target[k]) a++;
    set(k, a);
    top[k] = a;
  }
  LAYER_PAINTS.forEach((p, i) => { code[i] = weakestCode(paint(L, p.keys, editor, line), theme); });
  for (let bad = failing(); bad.length; bad = failing()) {
    const ks = [...new Set(bad.flat())].filter((k) => k !== LINE && A[k] > 1);
    if (!ks.length) break;
    const k = ks.reduce((m, x) => (shown(x) > shown(m) ? x : m));
    set(k, A[k] - 1);
  }
  for (const k of LAYER_KEYS) {
    while (A[k] < top[k]) {
      const prev = A[k];
      set(k, prev + 1);
      if (PAINTS_OF[k].some((i) => code[i] < floors[i])) { set(k, prev); break; }
    }
  }
  return { ...Object.fromEntries(LAYER_KEYS.map((k) => [k, L[k]])), ...bandsFor(editor, theme, L, line) };
}

// ── [THM-01c-3] شريطا السطر فوق لون المحرّر ──

/** ‏CIELAB كما يحسبه حارسُ L0 (‏_lab في ‏lint_checks/extensions/mihrab_themes/gen_themes.py): ‏sRGB ← ‏XYZ ‏(D65) ← ‏Lab. */
function labOf(hex) {
  const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = parseHex(hex).map(lin);
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const fx = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047), fy = f(0.2126 * r + 0.7152 * g + 0.0722 * b);
  const fz = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883);
  return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)];
}

/** فرقُ اللونين ‏ΔE76 (‏_delta_e في الحارس نفسِه). */
function deltaE(a, b) {
  const p = labOf(a), q = labOf(b);
  return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
}

// حدودُ الشريطين، كلٌّ باسمه في حارس L0 (‏_line_bands): كلٌّ منهما فوق المحرّر يتميّز عنه بهذا الفرق على الأقلّ
// (‏BAND_DE_EDITOR)، وشريطُ السطر كذلك عن السطر الحاليّ، وفوقه عنه (‏BAND_DE_LINE). والتحديدُ النشِطُ وغيرُ النشِط تحت شريط
// السطر يبقى من ظهوره بلا شريطٍ هذه النسبة (‏BAND_SELECTION_KEEP، و‏VISIBLE_KEEP في accent-color.test.js بالقيمة نفسِها)، وتحت
// منطقة البحث ما يبقى منه تحتها في السمة إن كان أدنى (ربعُه في الداكنة؛ والحارسُ لا يشترط فيها شيئًا).
const BAND_DE_MIN = 5;
const BAND_SELECTION_KEEP = 0.65;
// ‏[THM-01c-4] وباقي شروط الحارس، بأسمائها فيه (قرارُ المالك 2026-12-23): بقيّةُ النتائج تُرى فوق شريط السطر (‏BAND_OTHER_MIN) وإطارُ
// النتيجة الحاليّة كذلك (‏NON_TEXT) — الشرط 1؛ وشريطُ السطر عن منطقة البحث (‏BAND_DE_SCOPE) — 4؛ وكلٌّ من الشريطين عن بقيّة النتائج
// والحاليّة والتحديد (‏BAND_DE_ACCENT) — 6 (وللكود، شقِّه الآخر، حدُّ الأداة النسبيّ: ‏bandsFor). لا تكاد تحسم إلّا على الأصفر الصارخ في الفاتحة.
const BAND_OTHER_MIN = 1.25;
const NON_TEXT = 3;
const BAND_DE_SCOPE = 3;
const BAND_DE_ACCENT = 10;
// والتحديدُ غيرُ النشِط كالحارس، احتياطًا: لم يحسم الكثافةَ على محرّرٍ من شبكةٍ بخطوة ‎0x11‎ (‎5563‎ محرّرًا) — النشِطُ أشدُّ دائمًا.
const SELECTION_KEYS = ["editor.selectionBackground", "editor.inactiveSelectionBackground"];
const bandFloorsMemo = new WeakMap();

// أدنى ما يُبقيه الشريطُ ‏`band` (‏#RRGGBBAA) من ظهور التحديدين تحته (من طبقات ‏`S`) فوق ‏`editor`، نسبةً إلى ظهورهما بلا شريط —
// معادلةُ الحارس نفسُها.
function selectionKept(S, band, editor) {
  return Math.min(...SELECTION_KEYS.map((s) => {
    const sel = layerOver(S[s], editor), d = contrast(sel, editor) - 1;
    return d > 0 ? (contrast(layerOver(band, sel), layerOver(band, editor)) - 1) / d : Infinity;
  }));
}

/**
 * ‏[THM-01c-3] خلفيّتا الشريطين (‏BAND_KEYS) فوق المحرّر ‏`editor`، بعد طبقاته ‏`L` (وهي لا تُقاس بهما: ‏LAYER_PAINTS بلا شريط).
 * كثافاتُ الشريط المقبولة ما يتميّز بها (‏BAND_DE_MIN): عن المحرّر، ولشريط السطر عن السطر الحاليّ ‏`line` وفوقه عنه، ولا يختلط بها
 * بألوان النتائج والتحديد، ولا تختفي النتائجُ فوق شريط السطر (‏apart) ‏[THM-01c-4] — وليست
 * متّصلة: شريطُ السطر يمرّ قربَ السطر الحاليّ ثمّ يتجاوزه. لكلٍّ منهما لونُ السمة بأخفّ كثافةٍ مقبولةٍ تُبلغه فرقَه عن المحرّر في السمة
 * (‏ΔE)، أو بأكثفها إن لم يبلغه. فإن لم يُقبَل منه شيءٌ ولو مُصمَتًا (منطقةُ البحث الكحليّةُ على محرّرٍ شبهِ أسود، وشريطُ السطر
 * الزبديُّ على الأصفر)، أو كان أخفُّ المقبول منه يُخفي التحديدَ تحته والبديلُ يُبقي منه أكثر، فاللونُ ‏theme.hoverToward بأخفّ كثافةٍ مقبولة: أفتحُ في
 * الداكنة وأغمقُ في الفاتحة (قرارُ المالك: «ولو صار أفتحَ من المحرّر الأسود»). ‏[THM-01c-4] وبالقاعدة نفسِها ‏theme.editorToward إن لم يصلح
 * البديلُ كذلك، بأخفّ كثافةٍ تُبلغه فرقَ السمة: على أكثر الأصفر الصارخ لا تُرى بقيّةُ النتائج فوق شريطٍ أسودَ خفيف، والكثيفُ يُخفي التحديد،
 * فيصير الشريطُ أبيض (قرارُ المالك 2026-12-24، استثناءً من «أغمقُ في الفاتحة»). ويُخفَّف أوّلًا إلى أكثف مقبولٍ لا يُخفي التحديد.
 * ثمّ يُخفَّف إلى الكثافة المقبولة التالية، أظهرُهما نسبةً إلى ما بدأ يطلبه، ما دام أحدُهما يُخفي التحديد أو سببًا (الكودُ بلاه
 * أعلى) في تراكبٍ (‏BAND_PAINTS) أضعفُ الكود فيه دون حدّه. حدُّ التراكب: ما هو عليه في السمة ناقصَ هامشه، أو ما هو عليه هنا بلا
 * الشريطين ناقصَ ما يُنزله الشريطان في السمة وهامشِه — أيُّهما أدنى: فالشريطُ لا يُنزل الكودَ فوق محرّرٍ أكثرَ ممّا يُنزله في السمة.
 * ولا ينزل شريطٌ عن أخفّ مقبول: يبقى عنده ما عَلِق دون حدّه، كالطبقة عند ‎01‎ — وهو في أكثر المحرّرات الداكنة (158 من 210
 * في العيّنة، وسيطُ العجز ‎0.38‎): شريطُ السطر عند أخفّ ما يميّزه عن السطر الحاليّ، وقرارُ المالك أن يُقدَّم تميّزُه (2026-12-22).
 * فإن لم يُقبَل شيءٌ من الألوان الثلاثة فلونُ السمة بكثافتها. ثمّ يُرفع كلٌّ ما لم يَصِر به شريطٌ فوق أخفّ مقبوله في حالٍ يُخفَّف لها: فيبقى كلٌّ عند أخفّ مقبوله أو سليمًا.
 * وآخرًا ‏[THM-01c-4] تُرفع منطقةُ البحث ما لم يتميّز عنها شريطُ السطر (‏#FFFF44 وحدَه على شبكةٍ بخطوة ‎0x11‎: بايتٌ واحد).
 */
function bandsFor(editor, theme, L, line) {
  let F = bandFloorsMemo.get(theme);
  if (!F) {
    const T = Object.fromEntries([...LAYER_KEYS.map((k, i) => [k, theme.layers[i]]), ...BAND_KEYS.map((k, i) => [k, theme.bands[i]])]);
    const w = (keys) => weakestCode(paint(T, keys, theme.editor, theme.lineHighlight), theme);
    F = {
      paints: BAND_PAINTS.map((p) => ({ floor: w(p.keys) - p.margin, drop: Math.max(0, w(p.rest) - w(p.keys)) })),
      keep: BAND_KEYS.map((k, i) => (k === BAND_KEYS[1] ? BAND_SELECTION_KEEP
        : Math.min(BAND_SELECTION_KEEP, selectionKept(T, theme.bands[i], theme.editor)))),
    };
    bandFloorsMemo.set(theme, F);
  }
  const B = { ...L }, col = {}, ok = {}, at = {}, top = {}, norm = {};
  const hex = (k, a, c = col[k]) => c + a.toString(16).padStart(2, "0").toUpperCase();
  const seen = (k, a, c = col[k]) => deltaE(layerOver(hex(k, a, c), editor), editor);
  const distinct = (k, a, c) => {
    const v = hex(k, a, c), d = seen(k, a, c);
    return k === BAND_KEYS[1] ? Math.min(d, deltaE(layerOver(v, editor), line), deltaE(layerOver(v, line), line)) : d;
  };
  const [SCOPE, RANGE] = BAND_KEYS, OTHER = "editor.findMatchHighlightBackground";
  const accents = [layerOver(L[OTHER], editor), theme.findMatch[0], layerOver(L[SELECTION_KEYS[0]], editor)];
  // الشرطان 1 و6.
  const apart = (k, a, c) => {
    const g = layerOver(hex(k, a, c), editor);
    return accents.every((x) => deltaE(g, x) >= BAND_DE_ACCENT)
      && (k !== RANGE || (contrast(layerOver(L[OTHER], g), g) >= BAND_OTHER_MIN && contrast(theme.findMatch[1], g) >= NON_TEXT));
  };
  const accepted = (k, c) => {
    const r = [];
    for (let a = 1; a < 256; a++) if (distinct(k, a, c) >= BAND_DE_MIN && apart(k, a, c)) r.push(a);
    return r;
  };
  const hidesAt = (k, a, c = col[k]) => selectionKept(B, hex(k, a, c), editor) < F.keep[BAND_KEYS.indexOf(k)];
  BAND_KEYS.forEach((k, i) => {
    const target = deltaE(layerOver(theme.bands[i], theme.editor), theme.editor);
    let c = theme.bands[i].slice(0, 7), r = accepted(k, c), want = Math.max(BAND_DE_MIN, target);
    norm[k] = target;
    // والبديلُ إن أبقى من التحديد أكثرَ ممّا يُبقيه لونُ السمة بأخفّ مقبوله (مراجعةُ الشيفرة: لا يُختار أسوأ).
    const kept = (cc, a) => selectionKept(B, hex(k, a, cc), editor);
    for (const cc of [theme.hoverToward, theme.editorToward]) {
      if (r.length && !hidesAt(k, r[0], c)) break;
      const alt = accepted(k, cc);
      if (alt.length && (!r.length || kept(cc, alt[0]) > kept(c, r[0]))) {
        c = cc; r = alt;
        // والأبيضُ على الأصفر بفرق السمة لا بأخفّ مقبول: ‏ΔE76 يبالغ في فروق الأصفر المشبع، فأخفُّه لا تكاد العينُ تراه (قرارُ المالك 2026-12-24).
        want = norm[k] = cc === theme.editorToward ? Math.max(BAND_DE_MIN, target) : BAND_DE_MIN;
      }
    }
    // لا يُقبل لونٌ منها (لا يقع بسمتَي محراب على شبكةٍ بخطوة ‎0x11‎): لونُ السمة بكثافتها، لا مُصمَتًا يغطّي التحديد.
    if (!r.length) r = [parseInt(theme.bands[i].slice(7), 16)];
    col[k] = c; ok[k] = r;
    let j = r.findIndex((a) => seen(k, a) >= want);
    if (j < 0) j = r.length - 1; // لا يبلغ فرقَه في السمة: أكثفُ المقبول (ويُخفَّف بعدُ كغيره)
    // التخفيفُ لأجل التحديد قبل حلقة التراكبات: ‏hidesAt رخيص، وحسابُ التراكبات بايتًا بايتًا كان يبلغ ‎488 ms‎ في الفاتحة. والحلقةُ
    // تسأل عنه كذلك (‏bad) فيبقى الناتجُ واحدًا بلا هذه الخطوة — سرعةٌ لا سلوك.
    while (j > 0 && hidesAt(k, r[j])) j--;
    at[k] = top[k] = j; B[k] = hex(k, r[j]);
  });
  const A = (k) => ok[k][at[k]];
  // حدُّ كلّ تراكبٍ هنا ثابتٌ في الحلقة (ما تحت الشريطين وما فوقهما من الطبقات لا يتغيّر)، والكودُ فيه يُعاد حسابُه للشريط
  // الذي تغيّر وحده (‏BAND_PAINTS_OF) — كحلقة الطبقات.
  const lim = BAND_PAINTS.map((p, i) => Math.min(F.paints[i].floor,
    weakestCode(paint(B, p.rest, editor, line), theme) - F.paints[i].drop - p.margin));
  const code = BAND_PAINTS.map((p) => weakestCode(paint(B, p.keys, editor, line), theme));
  // والشريطُ سببٌ في تراكبٍ دون حدّه إن كان الكودُ فيه بلاه أعلى: منطقةُ البحث الكحليّةُ ترفع الكود، فلا تُخفَّف لأجل شريط السطر
  // فوقها (كانت تنزل إلى حدّها على أكثرِ المحرّرات الداكنة، والتراكبُ يسوء).
  const without = (i, k) => weakestCode(paint(B, BAND_PAINTS[i].keys.filter((x) => x !== k), editor, line), theme);
  const bad = (k) => hidesAt(k, A(k)) || BAND_PAINTS_OF[k].some((i) => code[i] < lim[i] && without(i, k) > code[i]);
  const set = (k, j) => {
    at[k] = j; B[k] = hex(k, A(k));
    for (const i of BAND_PAINTS_OF[k]) code[i] = weakestCode(paint(B, BAND_PAINTS[i].keys, editor, line), theme);
  };
  for (;;) {
    const ks = BAND_KEYS.filter((k) => at[k] > 0 && bad(k));
    if (!ks.length) break;
    const k = ks.reduce((m, x) => (seen(x, A(x)) / norm[x] > seen(m, A(m)) / norm[m] ? x : m));
    set(k, at[k] - 1);
  }
  // ثمّ يُرفع كلٌّ منهما ما لم يصر أحدُهما فوق أخفّ مقبوله سببًا في تراكبٍ دون حدّه أو مُخفيًا للتحديد: خُفّف أحدُهما لأجل تراكبٍ
  // سببُه الآخرُ قبل أن يُخفَّف (منطقةُ البحث على الأحمر الغامق ‏#440000). فالناتج: كلُّ شريطٍ عند أخفّ مقبوله، أو ليس سببًا في
  // تراكبٍ دون حدّه ولا يُخفي التحديد — وهذا ما يقيسه الاختبار.
  for (const k of BAND_KEYS) {
    while (at[k] < top[k]) {
      const prev = at[k];
      set(k, prev + 1);
      if (BAND_KEYS.some((x) => at[x] > 0 && bad(x))) { set(k, prev); break; }
    }
  }
  // الشرط 4: شريطُ السطر عن منطقة البحث، وفوقها عنها. ولا يُسأل هنا عن التحديد تحتها: الرفعُ بايتٌ أو اثنان، وظهورُه بعده فوق حدّه بهامش (يقيسه الاختبار).
  const scopeApart = () => {
    const g = layerOver(B[SCOPE], editor);
    return Math.min(deltaE(layerOver(B[RANGE], editor), g), deltaE(layerOver(B[RANGE], g), g)) >= BAND_DE_SCOPE;
  };
  const from = at[SCOPE];
  while (!scopeApart() && at[SCOPE] < ok[SCOPE].length - 1) set(SCOPE, at[SCOPE] + 1);
  if (!scopeApart()) set(SCOPE, from); // لا كثافةَ تميّزهما (لا يقع على الشبكة): لا منطقةَ مُصمَتةٌ تغطّي الكود
  return Object.fromEntries(BAND_KEYS.map((k) => [k, B[k]]));
}

function editorBlocked(k, users, top) {
  const mine = (x) => users(x) || top(x);
  // ‏[THM-01b] وطبقاتُ التحديد والبحث وتحديدُ الطرفيّة توابعُ كذلك.
  const follower = EDITOR_FOLLOWERS.includes(k) || WRITTEN_LAYERS.includes(k) || k === TERMINAL_SELECTION;
  if ((k === "editor.background" || follower) && mine("editor.foreground")) return true;
  // وما كتبه أعلى الملفّ (لكلّ السمات) — الخلفيّةُ أو تابعٌ منها: كتلةُ السمة تغلبه، فكان لونُنا يُكتب فوقه والوصفُ
  // يقول لا [9b]. والخلفيّةُ تمنع توابعَها معها؛ والتابعُ نفسُه يمنعه الدمجُ قبل هنا (‏mine في mergeCustomizations).
  if ((k === "editor.background" || follower) && top("editor.background")) return true;
  if (follower && users("editor.background")) return true;
  // وتحديدُ الطرفيّة لا يُكتب فوق طرفيّةٍ خلفيّتُها للمستخدم (قِيس على خلفيّتنا)، ولا إن تُركت مجموعةُ التحديد للسمة: وإلّا
  // كان بلوننا والتحديدُ في المحرّر بلونها.
  if (k === TERMINAL_SELECTION && (mine("terminal.background") || LAYER_GROUPS[0].some(mine))) return true;
  return (k === "terminal.background" || k === TERMINAL_SELECTION) && mine("terminal.foreground");
}

/** اتّحادُ ملكيّتين: لكلّ مفتاحٍ كلُّ قيمه (يُحذف ما يساوي أيًّا منها). */
function unionOwned(a, b) {
  const out = {};
  for (const src of [a || {}, b || {}]) {
    for (const [block, keys] of Object.entries(src)) {
      for (const [k, v] of Object.entries(keys)) {
        const o = (out[block] = out[block] || {});
        o[k] = [...new Set([].concat(o[k] === undefined ? [] : o[k], v))];
      }
    }
  }
  return out;
}

/**
 * ‏[AC-10] ما كتبه المستخدمُ أعلى ‏`workbench.colorCustomizations` ويقرؤه VS Code: نصٌّ وحده (‏`"default"` أو لون).
 * ‏`null` والعددُ والكائنُ يُهمَلها (‏colorThemeData.ts: ‏overwriteCustomColors) — فلا تمنع لونَنا، ولا تُقال في الأداة.
 * والمواضعُ الثلاثة (الدمج، وeditorBlocker، وaccentBlockers) تسأله هو كي لا تختلف (مراجعةُ الشيفرة).
 */
const userTop = (cc, k) => typeof cc[k] === "string";

/**
 * ‏[THM-01b] مفاتيحُ محرّرنا وطبقاتُه وتحديدُ الطرفيّة في كتلةٍ لا تعرف حالتُها طبقاتِ محرّر الملفّ: بلا ‏LAYERS_KNOWN (حالةٌ
 * محفوظةٌ قبل الطبقات، أو فارغةٌ، أو مزامنةٌ تأتي بالملفّ دون حالته)، أو معها ومحرّرُ الملفّ ليس فيها. كانت الطبقاتُ تُعَدّ للمستخدم (بوجودها) فتعلق على المحرّر القديم وتقول
 * الأداةُ إنّه كتبها (مراجعةُ الشيفرة). تُقرأ من الملفّ نفسه لا ممّا نريده الآن، كما في ‏recoverOwned (‏editorStampOwned):
 * بصمةُ المحرّر الذي فيه، والمجموعةُ كاملةً بما نكتبه له حرفًا — فتغييرُ اللون أو إرجاعُه للسمة يمحوها، وما مُنعت كتابتُه
 * يُحذف ولا يبقى يتيمًا، والأداةُ تقول ما يفعله الدمج (مراجعةُ الشيفرة). ومع العلامة لا تُقرأ إلّا لمحرّرٍ ليس في الحالة: ما ليس
 * فيها للمستخدم بوجوده، فمفتاحٌ ثبّته بقيمة السمة لا يُكمل مجموعةً بجوار بصمةٍ كتبناها نحن؛ أمّا محرّرٌ لم نكتبه هنا (مزامنةٌ
 * تأتي بالملفّ من جهازٍ آخر قبل حالته) فطبقاتُه من الملفّ (مراجعةُ الشيفرة).
 * والثمنُ كما في ‏recoverOwned: من كتب البصمةَ كلَّها بيده (المحرّرُ والتبويبُ بلونه حرفًا، والسطرُ الحاليُّ بفرق السمة قناةً قناة،
 * ولونٌ مقروء) وحالتُه لا تملك هذا المحرّر، تُتبنّى بصمتُه وتُمحى. واشتراطُ المحرّر المطلوب يمنعه، لكنّه يفرّق بين ما تقوله الأداةُ
 * (تدمج بلا شيءٍ نريده) وما يفعله الدمج، فلم يُفعل (مراجعةُ الشيفرة).
 */
function adoptedLayers(b, block, keys) {
  const t = ["dark", "light"].find((x) => `[${THEMES[x].label}]` === block);
  if (!t || (keys[LAYERS_KNOWN] && [].concat(keys["editor.background"] ?? []).includes(b["editor.background"]))) return {};
  return editorStampOwned(b, THEMES[t]) || {};
}

function mergeCustomizations(current, owned, desired) {
  const result = JSON.parse(JSON.stringify(current || {}));
  const nextOwned = {}, adopted = {};
  // وكتلتا السمتين دائمًا، لا كتلُ ما نريده وحدها: الأداةُ تدمج بلا شيءٍ نريده، فكانت لا تقرأ كتلةً لا ذكرَ لها في الحالة
  // ويقرؤها التطبيق، فتقول لونَ محرّرنا للمستخدم ثمّ يُطبَّق (مراجعتا التجربة والشيفرة).
  for (const block of new Set([...Object.keys(owned || {}), ...THEME_BLOCKS])) {
    const b = result[block], keys0 = (owned && owned[block]) || {};
    if (!b || typeof b !== "object") continue;
    const ad = adoptedLayers(b, block, keys0);
    if (Object.keys(ad).length) adopted[block] = ad;
    const keys = { ...keys0, ...ad };
    for (const [k, v] of Object.entries(keys)) if ([].concat(v).includes(b[k])) delete b[k];
  }
  for (const [block, keys] of Object.entries(desired)) {
    if (block in result && (!result[block] || typeof result[block] !== "object" || Array.isArray(result[block]))) continue;
    const b = result[block] || (result[block] = {});
    (nextOwned[block] = nextOwned[block] || {})[LAYERS_KNOWN] = true;
    // للمستخدم — لا ندهسه. ‏[THM-01b] والطبقاتُ وتحديدُ الطرفيّة له بوجودها لا بقيمتها: ما نكتبه منها حُذف قبل هنا (‏owned،
    // ومعه ما قُرئ لنا من الملفّ مع حالةٍ لا تعرف الطبقات أو لا تعرف محرّرَه: ‏adoptedLayers)،
    // وكثيرًا ما تساوي طبقتُنا قيمةَ السمة، فكان مفتاحٌ كتبه بيده بقيمة السمة يُعَدّ لنا — يُكتب فوقه ما تقول الأداةُ إنّه
    // تُرك، ثمّ يُحذف مع إعادة اللون (مراجعةُ الشيفرة).
    // ويُسأل عن الكتلة قبل الكتابة: ما نكتبه في هذه الحلقة ليس له.
    const b0 = { ...b };
    const users = (k) => k in b0 && (WRITTEN_LAYERS.includes(k) || k === TERMINAL_SELECTION || b0[k] !== keys[k]);
    const top = (k) => userTop(result, k); // ما كتبه المستخدمُ أعلى الملفّ لكلّ السمات
    // ‏[AC-09] وما كتبه أعلى الملفّ له كذلك: كتلةُ السمة تغلبه، فكان لونُنا يُخفي لونَه في سِمتَي محراب وحدهما (ومع
    // الفيروزيّ يظهر لأنّا لا نكتب شيئًا) — والزوجُ والتوهّجُ معه كما في كتلة السمة (مراجعةُ التجربة).
    const mine = (k) => users(k) || top(k);
    for (const [k, v] of Object.entries(keys)) {
      if (mine(k)) continue;
      // ‏[AC-03] التوهّجُ بلون التمييز: إن كتب المستخدمُ ‏focusBorder بنفسه فالتوهّجُ يتبعه (افتراضُ اللون المساهَم) —
      // ولونُنا بشفافيّةٍ كان يقلب لونَ التوهّج إلى لوننا حين يخفّ (مراجعةُ الشيفرة).
      if (k === GLOW_COLOR && mine("focusBorder")) continue;
      if (editorBlocked(k, users, top)) continue;
      const pair = PAIRS.find((g) => g.includes(k)) || LAYER_GROUPS.find((g) => g.includes(k));
      if (pair && pair.some((x) => x !== k && (top(x) || (x in keys ? users(x) : x in b)))) continue;
      b[k] = v;
      (nextOwned[block] = nextOwned[block] || {})[k] = v;
    }
  }
  for (const [block, b] of Object.entries(result)) {
    if (block.startsWith("[") && b && typeof b === "object" && !Array.isArray(b) && Object.keys(b).length === 0) delete result[block];
  }
  return { result, owned: nextOwned, adopted };
}

// ── [AC-06] لونُ المحرّر ──

/** السطرُ الحاليّ يتبع المحرّر: الفرقُ نفسُه بينهما في السمة، قناةً قناة (مقصورًا على ‎0–255‎). */
function lineHighlightOf(editor, theme) {
  const e = parseHex(editor), e0 = parseHex(theme.editor), h0 = parseHex(theme.lineHighlight);
  return toHex(e.map((v, i) => Math.min(255, Math.max(0, v + h0[i] - e0[i]))));
}

/**
 * هل تُقرأ ألوانُ الكود فوق هذا المحرّر وسطرِه الحاليّ؟ ألوانُ الكود ‎≥ 4.5:1‎ وأرقامُ الأسطر ‎≥ 3:1‎ — أو ما هي عليه
 * فوق الأرضيّة نفسِها في السمة إن كان دونه: السمةُ نفسُها تُنزل التعليقاتِ فوق السطر الحاليّ إلى ‎4.23:1‎ (الداكنة)،
 * فالحدُّ «لا يسوء عن السمة» لا رقمٌ لا تبلغه هي.
 */
function editorReadable(editor, theme) {
  const pairs = [[editor, theme.editor], [lineHighlightOf(editor, theme), theme.lineHighlight]];
  for (const [g, g0] of pairs) {
    if (theme.code.concat(theme.onEditor).some((t) => contrast(t, g) < Math.min(4.5, contrast(t, g0)))) return false;
    if (theme.lineNumbers.some((t) => contrast(t, g) < Math.min(3, contrast(t, g0)))) return false;
  }
  return true;
}

/**
 * لونُ المحرّر الذي اختاره المستخدم مُقرَّبًا إلى أقرب لونٍ تُقرأ عليه ألوانُ الكود كلُّها، بخطواتٍ من ‎1%‎ في طريقين:
 * نحو طرف السمة (‏editorToward: يغمق في الداكنة ويفتح في الفاتحة — فيبقى لونُه، كحليٌّ يصير كحليًّا أغمق) ونحو محرّر
 * السمة. أقلُّ الخطوات يغلب، والتعادلُ لطرف السمة. ومحرّرُ السمة في آخر الطريق الثاني يجتاز دائمًا. ‏null لمدخلٍ تالف.
 */
function fitEditor(hex, theme) {
  if (!parseHex(hex)) return null;
  const base = toHex(parseHex(hex));
  for (let k = 0; k <= 100; k++) {
    for (const toward of [theme.editorToward, theme.editor]) {
      const c = mix(toward, base, k / 100);
      if (editorReadable(c, theme)) return c;
    }
  }
  return theme.editor;
}

/** مفاتيحُ المحرّر في كتلة السمة: لا شيءَ للونِ السمة. والتبويبُ النشطُ المتّصلُ يتبع ‏editor.background في الورقة. */
function editorCustomizations(editorHex, theme) {
  const c = editorHex ? fitEditor(editorHex, theme) : null;
  if (!c || c === theme.editor) return {};
  // والطرفيّةُ بلون المحرّر حرفًا في السمة (‏terminal.background) — فتتبعه، وإلّا بدت بلونٍ آخرَ بجواره (مراجعةُ الشيفرة).
  // وألوانُ ‏ANSI يحرسها ‏terminal.minimumContrastRatio (‎4.5‎ افتراضًا في المنبع).
  // ‏[THM-01b] وطبقاتُ التحديد والبحث وخلفيّتا الشريطين بشفافيّةٍ لهذا المحرّر (‏layersFor)، وتحديدُ الطرفيّة تحديدُه كما في السمة.
  const layers = layersFor(c, theme);
  return { "editor.background": c, "tab.activeBackground": c, "editor.lineHighlightBackground": lineHighlightOf(c, theme),
    "terminal.background": c, ...layers, [TERMINAL_SELECTION]: layers["editor.selectionBackground"] };
}

/**
 * ‏[9b] ما يمنع لونَ المحرّر في سمة ‏`t` الآن: ‏`"editor.foreground"` أو ‏`"editor.background"` كتبه المستخدمُ (في كتلتها أو أعلى
 * الملفّ)، أو ‏`""`. هو ‏editorBlocked نفسُه على ما يبقى بعد محو ما نملكه — فما تقوله الأداةُ هو ما يفعله الدمج.
 */
function editorBlocker(current, owned, t) {
  const { result } = mergeCustomizations(current, owned, {});
  const raw = result[`[${THEMES[t].label}]`];
  const b = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
  const users = (k) => k in b, top = (k) => userTop(result, k);
  if (!users("editor.background") && !editorBlocked("editor.background", users, top)) return "";
  return users("editor.foreground") || top("editor.foreground") ? "editor.foreground" : "editor.background";
}

/**
 * ‏[THM-01i] ألوانُ مثال الكود في الأداة لسمة ‏`t` ومحرّرٍ اختير لها ‏`editorHex` (‏"" لونُ السمة): **ما سيُرسَم فعلًا** بعد الدمج —
 * ما في كتلة السمة (لنا أو للمستخدم)، وإلّا فأعلى الملفّ، وإلّا فلونُ السمة. فالممنوعُ يُرى بلون المستخدم، والتحديدُ الذي كتبه بلونه.
 * والنتيجةُ هنا من بقيّة النتائج لا الحاليّة: كلمتُها بلون الكود (نصٌّ مقتبس)، أو بما كتبه المستخدمُ في ‏`editor.findMatchForeground`
 * — والمفتاحان معكوسان في VS Code عن وصفهما (‏gen_themes.py). وأوّلُ قيمةٍ نصّيّةٍ تغلب كما في VS Code؛ فإن لم تكن كودًا سداسيًّا
 * عُرض لونُ السمة تقريبًا: ‏VS Code يرسم لـ‏`"default"` لونَه الأصليَّ هو، وللتالف أحمر. وألوانُ الكود من السمة: لا يُقرأ ‏`editor.tokenColorCustomizations`.
 */
function sampleOf(current, owned, editorHex, t) {
  const theme = THEMES[t], block = `[${theme.label}]`;
  const { result } = mergeCustomizations(current, owned, { [block]: editorCustomizations(editorHex, theme) });
  const b = result[block] && typeof result[block] === "object" ? result[block] : {};
  const color = (k, own) => {
    const v = [b[k], result[k]].find((x) => typeof x === "string");
    return SAMPLE_HEX.test(v) ? v : own;
  };
  const layer = (k) => color(k, theme.layers[LAYER_KEYS.indexOf(k)]);
  return { ...theme.sample, text: color("editor.foreground", theme.sample.text), findText: color("editor.findMatchForeground", theme.sample.string),
    editor: color("editor.background", theme.editor), selection: layer("editor.selectionBackground"), find: layer("editor.findMatchHighlightBackground") };
}
const SAMPLE_HEX = /^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i; // ما يقبله VS Code

/**
 * ‏[THM-01b] ما كتبه المستخدمُ بنفسه من توابع المحرّر في سمة ‏`t` (في كتلتها أو أعلى الملفّ) فلا يتبع لونَه — يُقال في الأداة:
 * ‏`{ sel, find, bands, borders, keys }` — كلُّ ما كتبه من مجموعة التحديد ومن مجموعة البحث ومن خلفيّتَي الشريطين (قائمةٌ فارغةٌ
 * إن لم يكتب منها شيئًا، فالمجموعةُ تتبع)، وما كتبه من إطارَي الشريطين (لا يمنعانهما)، وما كتبه من التوابع الأخرى. لا شيءَ حين يمنع المحرّرَ كلَّه شيءٌ (‏editorBlocker): لأنّ للمنع جملتَه في الأداة (‏edBlocked).
 */
function editorLeft(current, owned, t) {
  const none = { sel: [], find: [], bands: [], borders: [], keys: [] };
  if (editorBlocker(current, owned, t)) return none;
  const { result } = mergeCustomizations(current, owned, {});
  const raw = result[`[${THEMES[t].label}]`];
  const b = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
  const mine = (k) => k in b || userTop(result, k);
  // المجموعاتُ تُقال بالمجموعة (يُترك منها ما لم يكتبه أيضًا) وبكلِّ ما كتبه منها: يحذفها كلَّها لتتبع، لا واحدًا ثمّ
  // يرى التاليَ (مراجعةُ التجربة). والتوابعُ الأخرى بمفاتيحها، ونصُّ الطرفيّة منها: يمنع خلفيّتَها وتحديدَها.
  // ‏[THM-01c-3] وإطارا الشريطين يُقالان وحدهما: له، ولا يمنعان الشريطين (‏LAYER_GROUPS).
  const [sel, find, bands] = LAYER_GROUPS.map((g) => g.filter(mine));
  const borders = BAND_BORDERS.filter(mine);
  const keys = [...EDITOR_FOLLOWERS, TERMINAL_SELECTION, "terminal.foreground"].filter(mine);
  return { sel, find, bands, borders, keys };
}

/** مفاتيحُ لون المحرّر (‏editorCustomizations) — لها سطرُها في الأداة، فلا تُعَدّ في سطر لون التطبيق. */
const EDITOR_COLOR_KEYS = ["editor.background", ...EDITOR_FOLLOWERS, ...WRITTEN_LAYERS, TERMINAL_SELECTION];

/**
 * ‏[AC-09] ما كتبه المستخدمُ أعلى ‏`workbench.colorCustomizations` فمنع شيئًا من لون التطبيق ‏`desired`: مفاتيحُه هو وحدها
 * (ما يستطيع حذفه)، بترتيب الكتل، بلا تكرار. ويُحسب بالدمج نفسِه: مفاتيحُ زوجٍ أعلى الملفّ تُقال إن كان حذفُها يجعل الدمجَ
 * يكتب أكثر — فلا يُقال مفتاحٌ يبقى اللونُ ممنوعًا بعد حذفه (نسخةٌ منه في كتلتَي السمتين — مراجعةُ الشيفرة). ومساويةٌ قيمتُه
 * لما نكتبه تُعَدّ أيضًا: يبقى ممنوعًا، واللونُ التالي لا يتبعه. والتوهّجُ الممنوعُ بـ‏focusBorder يُقال بها — مع الفيروزيّ
 * أيضًا، وفيه لا يُكتب غيرُ التوهّج (مراجعةُ الاختبارات). ولا يُقال لونُ المحرّر: له سطرُه.
 */
function accentBlockers(current, owned, desired) {
  return accentReport(current, owned, desired).keys;
}

/**
 * ‏[AC-10] ما يقوله سطرُ الأداة: ‏`keys` (‏accentBlockers)، و‏`left`: ما لم يكتبه المستخدمُ من أزواجها فتُرك للسمة كي لا
 * يجتمع لونُه مع نصٍّ أو خلفيّةٍ منّا — يُسمّى لأنّ المتروكَ خلفيّةٌ أو نصٌّ بحسب ما كتب (مراجعةُ التجربة). ويُحسب بالدمج
 * نفسِه: يُكتب بعد حذف مفاتيحه ولا يُكتب الآن. والتوهّجُ ليس منه: يتبع ‏focusBorder، وله جملتُه في الأداة.
 */
function accentReport(current, owned, desired) {
  const cur = current && typeof current === "object" && !Array.isArray(current) ? current : {};
  const written = (cc) => {
    const { result } = mergeCustomizations(cc, owned, desired);
    const got = new Set();
    for (const [block, keys] of Object.entries(desired)) {
      const raw = result[block];
      const b = raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {};
      for (const [k, v] of Object.entries(keys)) if (b[k] === v) got.add(block + "\n" + k);
    }
    return got;
  };
  const base = written(cur), out = [], left = [], seen = new Set();
  for (const keys of Object.values(desired)) {
    for (const k of Object.keys(keys)) {
      if (EDITOR_COLOR_KEYS.includes(k)) continue;
      const group = [...(PAIRS.find((g) => g.includes(k)) || [k]), ...(k === GLOW_COLOR ? ["focusBorder"] : [])];
      // كلُّ ما في الزوج أعلى الملفّ، ولو قيل من قبل: التوهّجُ تمنعه حافّةُ التركيز وقيمتُه معًا (مراجعةُ الشيفرة).
      const tops = group.filter((x) => userTop(cur, x));
      const id = tops.join("\n");
      if (!tops.length || seen.has(id)) continue;
      seen.add(id);
      const rest = { ...cur };
      for (const x of tops) delete rest[x];
      const more = [...written(rest)].filter((bk) => !base.has(bk));
      if (!more.length) continue;
      for (const x of tops) if (!out.includes(x)) out.push(x);
      for (const bk of more) {
        const x = bk.slice(bk.indexOf("\n") + 1);
        if (x !== GLOW_COLOR && !left.includes(x)) left.push(x);
      }
    }
  }
  return { keys: out, left: left.filter((x) => !out.includes(x)) };
}

/** ‏[9b] يصدّق لونَ المحرّر الآتي من الأداة: ‏`{ dark, light }` كلٌّ ‏#RRGGBB أو ‏"" — موحَّدًا بحروفٍ كبيرة، وما سواه ‏null. */
function checkEditor(e) {
  if (!e || typeof e !== "object" || Array.isArray(e)) return null;
  const one = (v) => (v === "" ? "" : typeof v === "string" && /^#[0-9a-fA-F]{6}$/.test(v) ? v.toUpperCase() : null);
  const dark = one(e.dark), light = one(e.light);
  return dark === null || light === null ? null : { dark, light };
}

/** ‏[9b] القيمُ المكتوبةُ في إعدادات المستخدم كما هي (‏null: غيرُ مكتوبة) — ما يُعاد إليه عند الإلغاء. */
function editorGlobals(vscode) {
  const conf = vscode.workspace.getConfiguration(SECTION), out = {};
  for (const [f, k] of [["legacy", EDITOR_KEY], ["dark", EDITOR_KEYS.dark], ["light", EDITOR_KEYS.light]]) {
    const ins = conf.inspect(k);
    out[f] = ins && ins.globalValue !== undefined ? ins.globalValue : null;
  }
  return out;
}

/** يكتب ‏`[مفتاح، قيمة]` بالترتيب، ولا يكتب ما يساوي المكتوب (‏undefined: يُمحى). */
async function writeEditorKeys(vscode, pairs) {
  const conf = vscode.workspace.getConfiguration(SECTION);
  for (const [k, v] of pairs) {
    const ins = conf.inspect(k);
    if ((ins ? ins.globalValue : undefined) !== v) await conf.update(k, v, vscode.ConfigurationTarget.Global);
  }
}

/**
 * ‏[9b] يكتب لونَي المحرّر صريحَين ثمّ يمحو القديم: السمةُ التي لم يمسّها المستخدمُ تحمل ما كان يُرسَم فيها (القديمَ إن كان
 * احتياطَها) فلا يتغيّر ما يراه. والترتيبُ الداكنةُ فالفاتحةُ فالقديم: لا لحظةَ تفقد فيها سمةٌ لونَها.
 */
async function writeEditor(vscode, ed) {
  await writeEditorKeys(vscode, [[EDITOR_KEYS.dark, ed.dark || undefined], [EDITOR_KEYS.light, ed.light || undefined],
    [EDITOR_KEY, undefined]]);
}

/** ‏[9b] يعيد الثلاثةَ كما كانت (‏editorGlobals): القديمُ أوّلًا، فلا لحظةَ تفقد فيها سمةٌ احتياطَها. */
async function restoreEditor(vscode, prev) {
  const v = (x) => (x === null || x === undefined ? undefined : x);
  await writeEditorKeys(vscode, [[EDITOR_KEY, v(prev.legacy)], [EDITOR_KEYS.dark, v(prev.dark)], [EDITOR_KEYS.light, v(prev.light)]]);
}

/** ‏[9b] ما يُرسَم من لون المحرّر في كلّ سمة: مُقرَّبًا، أو ‏"" للونِ السمة. */
function editorFits(ed) {
  const one = (t) => (ed[t] ? fitEditor(ed[t], THEMES[t]) || "" : "");
  return { dark: one("dark"), light: one("light") };
}

// ── الربطُ بالمحرّر ──

const FIT_STATE_KEY = "mihrab.accent.fit";

// ‏[THM-01q] الألوانُ التي أُشعِر المستخدمُ بمحوها (‏"dark|#RRGGBB"): مرّةً لكلّ لون. محلّيّةٌ لا تُزامَن: المحوُ في هذا الجهاز.
const ERASED_STATE_KEY = "mihrab.editor.erasedNotified";
// وما سيُمحى، يُحفظ قبل الكتابة: كتابةٌ فشلت (‏settings.json فيه تعديلٌ لم يُحفظ) تُبقي الملفَّ والحالةُ صارت تملك ما فيه، فلولاه لمُحي
// في المرّة التالية بلا إشعار.
const ERASED_PENDING_KEY = "mihrab.editor.erasedPending";
const ERASED_COPY = {
  one: (hex, label) => `أزال محراب لون خلفيّة المحرّر \u200E${hex}\u200E من سمة «${label}»: وجده في ملفّ الإعدادات، ولا إعدادَ يطلبه. اجعله لون المحرّر ليعود ويبقى.`,
  both: (dark, light) => `أزال محراب لونَي خلفيّة المحرّر: \u200E${dark}\u200E من سمة «${THEMES.dark.label}» و\u200E${light}\u200E من سمة «${THEMES.light.label}». وجدهما في ملفّ الإعدادات، ولا إعدادَ يطلبهما. اجعلهما لونَي المحرّر ليعودا ويبقيا.`,
  keep: "اجعله لون المحرّر",
  keepBoth: "اجعلهما لونَي المحرّر",
  failed: (why) => `تعذّر حفظ لون خلفيّة المحرّر في الإعدادات: \u2068${why}\u2069`,
};

/**
 * ‏[THM-01q] ألوانُ محرّرٍ يمحوها الدمجُ ولم نكتبها نحن: ‏`{ dark?, light? }`. بصمةُ محرّرنا في الملفّ (‏adopted) والحالةُ لا تملكها
 * — كمن نسخ كتلةَ الألوان من جهازٍ آخر بلا إعداد «لون المحرّر». والحالةُ تُسأل ولو تبنّى الدمجُ المحرّر: حالةُ 1.143 بلا علامة
 * ‏LAYERS_KNOWN يُتبنّى معها ما تملكه. ولا يُقال لمن يمنع لونَنا بمفتاحٍ كتبه (‏editorBlocker): زرُّ الإشعار لا يعيده.
 * و‏`pending`: ما كان سيُمحى وفشلت كتابتُه (‏ERASED_PENDING_KEY)، يُقال ما دام في الملفّ ولو ملكته الحالةُ منذ ذلك.
 */
function erasedEditors(current, saved, adopted, pending, result, owned) {
  const out = {};
  for (const t of ["dark", "light"]) {
    const block = `[${THEMES[t].label}]`, e = current[block] && current[block]["editor.background"];
    if (!e || (result[block] && result[block]["editor.background"] === e)) continue;
    const ours = [].concat((saved && saved[block] && saved[block]["editor.background"]) ?? []).includes(e);
    if (pending[t] !== e && (ours || !(adopted[block] && adopted[block]["editor.background"]))) continue;
    if (editorBlocker(result, owned, t)) continue;
    out[t] = e;
  }
  return out;
}

/**
 * ‏[THM-01q] يقول ما مُحي ويعرض حفظَه في إعداده. ومن عنده إعدادٌ مكتوبٌ لهذه السمة اختار لونَه، ولو على جهازٍ آخر (الإعدادُ والألوانُ
 * في ملفٍّ واحد يُزامَن معًا)، فلا يُعرض عليه لونٌ تركه. يُوسَم «قيل» قبل انتظار الجواب، فتطبيقٌ ثانٍ وهو ظاهرٌ لا يعيده.
 */
async function noticeErased(vscode, state, erased) {
  // يُقرأ الإعدادُ الآن وعند الضغط: مزامنةٌ أو اختيارٌ والإشعارُ ظاهرٌ يغلبان، فلا يُكتب إلّا في إعدادٍ ما زال فارغًا.
  const unset = ([t]) => !editorFor(editorSettings(vscode.workspace.getConfiguration(SECTION)))[t];
  const told = [].concat(state.get(ERASED_STATE_KEY) || []);
  const fresh = Object.entries(erased).filter(([t, hex]) => !told.includes(`${t}|${hex}`)).filter(unset);
  if (!fresh.length) return;
  await state.update(ERASED_STATE_KEY, told.concat(fresh.map(([t, hex]) => `${t}|${hex}`)));
  const two = fresh.length === 2, keep = two ? ERASED_COPY.keepBoth : ERASED_COPY.keep;
  const text = two ? ERASED_COPY.both(erased.dark, erased.light) : ERASED_COPY.one(fresh[0][1], THEMES[fresh[0][0]].label);
  if (await vscode.window.showInformationMessage(plain(text), keep) !== keep) return;
  try {
    for (const [t, hex] of fresh.filter(unset)) {
      await vscode.workspace.getConfiguration(SECTION).update(EDITOR_KEYS[t], hex, vscode.ConfigurationTarget.Global);
    }
  } catch (e) {
    void vscode.window.showErrorMessage(plain(ERASED_COPY.failed((e && e.message) || e)));
  }
}

/** ما يُطبَّق الآن: يُرجع المعرّفَ واللونَ المخصَّص اللذين طُبِّقا، وما مُحي من ألوان محرّرٍ لم نكتبها (‏erasedEditors). */
async function apply(vscode, state) {
  const conf = vscode.workspace.getConfiguration(SECTION);
  const id = conf.get(ACCENT_KEY, DEFAULT_ID), hex = conf.get(CUSTOM_KEY, ""), editor = editorSettings(conf);
  const fit = state.get(FIT_STATE_KEY);
  if (id === CUSTOM_ID && fit && fit.hex === hex) {
    seedFit(hex, THEMES.dark, fit.dark);
    seedFit(hex, THEMES.light, fit.light);
  }
  const look = readLook(vscode);
  const desired = desiredBlocks(id, hex, look, editorFor(editor));
  if (id === CUSTOM_ID) {
    const r = resolveAccent(CUSTOM_ID, hex);
    if (r && !(fit && fit.hex === hex && fit.dark === r.dark && fit.light === r.light)) {
      await state.update(FIT_STATE_KEY, { hex, dark: r.dark, light: r.light });
    }
  }
  const wb = vscode.workspace.getConfiguration("workbench");
  const inspected = wb.inspect("colorCustomizations") || {};
  const current = inspected.globalValue || {};
  const saved = state.get(OWNED_STATE_KEY);
  const before = saved === undefined ? recoverOwned(current, hex, look) : saved;
  const { result, owned, adopted } = mergeCustomizations(current, before, desired);
  const pending = state.get(ERASED_PENDING_KEY), erased = erasedEditors(current, saved, adopted, pending || {}, result, owned);
  if (JSON.stringify(result) !== JSON.stringify(current)) {
    if (Object.keys(erased).length) await state.update(ERASED_PENDING_KEY, erased);
    // أثناء الكتابة نملك القديمَ والجديدَ معًا: إن فشلت (ملفٌّ تالفٌ، أو نافذتان) بقي في الملفّ القديمُ والحالةُ تعرفه —
    // لا مفاتيحُ يتيمةٌ تُعَدّ للمستخدم فيعلَق اللون. وبعد نجاحها الجديدُ وحدَه. ‏[THM-01b] وما تبنّيناه من الملفّ معهما: الاتّحادُ
    // يحمل العلامةَ من الجديد، فبدونه تعلق الطبقاتُ القديمة بعد كتابةٍ فاشلة (مراجعةُ الاختبارات).
    await state.update(OWNED_STATE_KEY, unionOwned(unionOwned(before, adopted), owned));
    const empty = Object.keys(result).length === 0;
    await wb.update("colorCustomizations", empty ? undefined : result, vscode.ConfigurationTarget.Global);
  }
  await state.update(OWNED_STATE_KEY, owned);
  if (state.get(ERASED_PENDING_KEY)) await state.update(ERASED_PENDING_KEY, undefined);
  return { id, hex, look, editor, erased };
}

async function setAccent(vscode, id) {
  await vscode.workspace.getConfiguration(SECTION)
    .update(ACCENT_KEY, id, vscode.ConfigurationTarget.Global);
}

/**
 * [AC-02] أداةُ الالتقاط (‏accent-picker.js): يختار المستخدمُ لونًا مخصَّصًا بيده، أو لونًا جاهزًا، ويعاينه حيًّا.
 * تبدأ من اللون الحاليّ بقيمة السمة المفتوحة، والإغلاقُ بلا اعتمادٍ يعيد اللونَ السابقَ وقيمتَه المخصَّصة كما كانا.
 * ‏`previousId`: اللونُ قبل قائمة الاختيار (‏choose) — فما عاينته القائمةُ قبل فتح الأداة يُعاد أوّلًا.
 * ‏`ctx`: ‏`{ state, extensionUri }` من التفعيل — حالةُ «ما قبل الأداة» تُحفَظ ما دامت مفتوحة، وأيقونةُ تبويبها.
 * وأداةٌ مفتوحةٌ تُبرَز ولا تُفتح ثانية: الثانيةُ كانت تحفظ معاينةَ الأولى «سابقًا» (مراجعةُ الشيفرة).
 */
async function pickCustom(vscode, previousId, ctx = {}, target = "accent") {
  const existing = revealOpenPicker(target);
  if (existing) return existing;
  const conf = () => vscode.workspace.getConfiguration(SECTION);
  const prevId = previousId || conf().get(ACCENT_KEY, DEFAULT_ID);
  const previousHex = conf().get(CUSTOM_KEY, "");
  if (conf().get(ACCENT_KEY, DEFAULT_ID) !== prevId) await setAccent(vscode, prevId);
  const kind = vscode.window.activeColorTheme && vscode.window.activeColorTheme.kind;
  const side = kind === 1 || kind === 4 ? "light" : "dark"; // ‏ColorThemeKind: ‏Light = 1، ‏HighContrastLight = 4
  const preset = ACCENTS.find((a) => a.id === prevId);
  const start = prevId === CUSTOM_ID && parseHex(previousHex)
    ? { hex: toHex(parseHex(previousHex)), preset: null }
    : { hex: (preset || ACCENTS[0])[side], preset: (preset || ACCENTS[0]).id };
  // ‏[AC-03/04] والمظهرُ معه: تبدأ الأداةُ به كما تعرضه، ويُعاد ما كان مكتوبًا منه عند الإلغاء. وما يضبطه إعدادُ مساحة
  // العمل يُطفأ فيها، والتوهّجُ المقيسُ بقيمته الفعليّة لا بقيمة الصفحة (مراجعةُ الشيفرة).
  start.look = pageLook(readLook(vscode));
  const locked = lockedLook(vscode);
  if (locked.length) start.locked = locked;
  const glass = hasGlass(vscode);
  if (!glass) start.noGlass = true;
  // الزجاجُ لا يُرسَم إلّا مع سِمتَي محراب والواجهةِ الحديثة: يُقال ذلك ولا يُخفى ما يُحفَظ لهما.
  const theme = vscode.workspace.getConfiguration("workbench").get("colorTheme", "");
  if (vscode.workspace.getConfiguration("workbench").get("experimental.modernUI", true) === false ||
      ![THEMES.dark.label, THEMES.light.label].includes(theme)) start.glassOff = true;
  // شفافيّةُ النافذة نفسِها [AC-05] إعدادٌ آخرُ على ويندوز وماك: رابطٌ إليه، لا منزلقٌ هنا (يحتاج إعادةَ تشغيل).
  if (typeof process !== "undefined" && ["win32", "darwin"].includes(process.platform)) start.windowLink = true;
  const previousLook = lookGlobals(vscode);
  // ‏[9b] لونُ المحرّر: ما يُرسَم في كلّ سمةٍ الآن (موحَّدًا)، ومن أين جاء، وما يمنعه — والمكتوبُ قبل الأداة لما يُعاد.
  const edNow = editorSettings(conf()), edEff = editorFor(edNow);
  const norm = (x) => (x ? toHex(parseHex(x)) : "");
  const edStart = { dark: norm(edEff.dark), light: norm(edEff.light) };
  const wbConf = vscode.workspace.getConfiguration("workbench");
  const ccNow = (wbConf.inspect("colorCustomizations") || {}).globalValue || {};
  const savedOwned = ctx.state ? ctx.state.get(OWNED_STATE_KEY) : undefined;
  const ownedNow = savedOwned === undefined ? recoverOwned(ccNow, previousHex, readLook(vscode)) : savedOwned;
  const samples = (cc, ow, ed) => ({ dark: sampleOf(cc, ow, ed.dark, "dark"), light: sampleOf(cc, ow, ed.light, "light") });
  // ‏[AC-09] ما يمنع لونَ التطبيق وما يمنع لونَ المحرّر، من الملفّ والملكيّة الآن: للّون المعروض في الأداة، ويُعاد حين
  // يتغيّر الملفّ (حذفُ المستخدم مفتاحَه يُخفي السطر بلا إعادة اختيار — مراجعةُ التجربة).
  const blocked = (c) => {
    const cc = (vscode.workspace.getConfiguration("workbench").inspect("colorCustomizations") || {}).globalValue || {};
    const saved = ctx.state ? ctx.state.get(OWNED_STATE_KEY) : undefined;
    const ow = saved === undefined ? recoverOwned(cc, previousHex, readLook(vscode)) : saved;
    // المظهرُ المعايَن نفسُه (يُقاس قبل أن يُكتب): منزلقُ التوهّج يغيّر ما يُكتب (مراجعةُ الاختبارات).
    const lk = c && c.look ? effective(c.look) : readLook(vscode);
    const desired = desiredBlocks(c && c.id ? c.id : CUSTOM_ID, c && c.hex ? c.hex : "", lk);
    const acc = accentReport(cc, ow, desired);
    return { accent: acc.keys, accentLeft: acc.left, editor: { dark: editorBlocker(cc, ow, "dark"), light: editorBlocker(cc, ow, "light") },
      sample: samples(cc, ow, (c && c.editor) || edStart),
      editorLeft: { dark: editorLeft(cc, ow, "dark"), light: editorLeft(cc, ow, "light") } };
  };
  const b0 = blocked(start.preset ? { id: start.preset } : { hex: start.hex });
  start.accBlocked = b0.accent;
  start.accLeft = b0.accentLeft;
  start.editor = {
    ...edStart,
    from: { dark: edNow.dark ? "own" : edNow.legacy ? "legacy" : "", light: edNow.light ? "own" : edNow.legacy ? "legacy" : "" },
    themeEditor: { dark: THEMES.dark.editor, light: THEMES.light.editor },
    fit: editorFits(edStart),
    blocked: { dark: editorBlocker(ccNow, ownedNow, "dark"), light: editorBlocker(ccNow, ownedNow, "light") },
    left: { dark: editorLeft(ccNow, ownedNow, "dark"), light: editorLeft(ccNow, ownedNow, "light") },
    sample: b0.sample,
    themeOff: ![THEMES.dark.label, THEMES.light.label].includes(theme),
  };
  if (target === "editor") start.target = "editor";
  const previousEditor = editorGlobals(vscode);
  const effective = (look) => {
    const now = readLook(vscode);
    return { ...look, ...Object.fromEntries(locked.map((f) => [f, now[f]])) };
  };
  const write = async (choice) => {
    // المظهرُ قبل اللون: كتابتُه بعد اللون كانت تطبّق اللونَ الجديدَ بالمظهر القديم ثمّ تعيد (مراجعةُ الشيفرة).
    if (choice.look) await writeLook(vscode, choice.look, start.look, previousLook);
    if (choice.id) await setAccent(vscode, choice.id);
    else {
      await conf().update(CUSTOM_KEY, toHex(parseHex(choice.hex)), vscode.ConfigurationTarget.Global);
      if (conf().get(ACCENT_KEY, DEFAULT_ID) !== CUSTOM_ID) await setAccent(vscode, CUSTOM_ID);
    }
    if (choice.editor) await writeEditor(vscode, choice.editor);
  };
  const state = ctx.state;
  if (state) await state.update(PICKER_PENDING_KEY, { id: prevId, hex: previousHex, look: previousLook, editor: previousEditor });
  const clearPending = async () => { if (state) await state.update(PICKER_PENDING_KEY, undefined); };
  const icon = (n) => vscode.Uri.joinPath(ctx.extensionUri, "media", `accent-picker-${n}.svg`);
  return openPicker(vscode, {
    start,
    model: LOOK_MODEL,
    checkLook,
    glowOf: (fit, look) => (glass ? glowOf(fit, effective(look)) : null),
    onWindowSetting: () => vscode.commands.executeCommand("workbench.action.openSettings", "mihrab.appearance.windowBackdrop"),
    presets: ACCENTS.map((a) => ({ id: a.id, label: a.label, dark: a.dark, light: a.light })),
    fit: (hex) => (parseHex(hex) ? resolveAccent(CUSTOM_ID, hex) : null),
    checkEditor,
    fitEditors: (ed) => editorFits(ed || edStart),
    blocked,
    fitPreset: (id) => {
      const a = ACCENTS.find((x) => x.id === id);
      return a ? { dark: a.dark, light: a.light } : null;
    },
    iconPath: ctx.extensionUri && vscode.Uri ? { light: icon("light"), dark: icon("dark") } : undefined,
    target,
    onPreview: write,
    onAccept: async (choice) => { await write(choice); await clearPending(); },
    onCancel: async () => {
      await restoreAccent(vscode, prevId, previousHex);
      await restoreLook(vscode, previousLook);
      await restoreEditor(vscode, previousEditor);
      await clearPending();
    },
  });
}

/**
 * يعيد اللونَ ثمّ قيمتَه المخصَّصة، ولا يكتب ما لم يتغيّر. المعرّفُ أوّلًا: حذفُ المخصَّص والمعرّفُ ما زال «مخصَّصًا»
 * كان يُطبّق الفيروزيَّ لحظةً ثمّ اللونَ السابق — وميضٌ وكتابتان (مراجعةُ الشيفرة).
 */
async function restoreAccent(vscode, id, hex) {
  const conf = () => vscode.workspace.getConfiguration(SECTION);
  if (conf().get(ACCENT_KEY, DEFAULT_ID) !== id) await setAccent(vscode, id);
  if (conf().get(CUSTOM_KEY, "") !== hex) await conf().update(CUSTOM_KEY, hex || undefined, vscode.ConfigurationTarget.Global);
}

/** القائمةُ: معاينةٌ حيّةٌ وأنت تتنقّل، وتُعاد القيمةُ السابقة إن أُغلِقت بلا اختيار. */
async function choose(vscode, ctx) {
  const open = revealOpenPicker();
  if (open) return open; // الأداةُ مفتوحة: تُبرَز — قائمةٌ فوقها كانت تعاين لونًا تحسبه الأداةُ «سابقًا»
  const conf = vscode.workspace.getConfiguration(SECTION);
  const previous = conf.get(ACCENT_KEY, DEFAULT_ID);
  const items = ACCENTS.map((a) => ({
    id: a.id,
    label: a.label,
    description: `${a.dark} · ${a.light}`,
    detail: a.detail,
  }));
  items.push({ id: CUSTOM_ID, label: "لونٌ مخصَّص…", description: conf.get(CUSTOM_KEY, "") || "", detail: "مربّعُ ألوانٍ وشريطُ درجةٍ وقطّارة" });
  // ‏[9b] ولونُ المحرّر من هنا أيضًا: من يبحث عنه في «لونُ التطبيق» يجده (مراجعةُ التجربة).
  items.push({ id: EDITOR_ITEM, label: "لونُ المحرّر…", detail: "لكلّ سمةٍ لونُ خلفيّة محرّرها" });
  const qp = vscode.window.createQuickPick();
  qp.title = "لونُ التطبيق";
  qp.placeholder = "تنقّل لتعاين اللون، ثمّ Enter لاعتماده";
  qp.items = items;
  qp.activeItems = items.filter((i) => i.id === previous);
  let accepted = false;
  let previewTimer;
  let previewing = Promise.resolve(); // آخرُ معاينةٍ تُكتب — تُنتظر قبل فتح الأداة فلا تنتهي بعد أن تقرأ «السابق»
  qp.onDidChangeActive((active) => {
    const it = active[0];
    if (!it || it.id === CUSTOM_ID || it.id === EDITOR_ITEM) return;
    clearTimeout(previewTimer);
    previewTimer = setTimeout(() => { previewing = setAccent(vscode, it.id); }, 120);
  });
  return new Promise((resolve) => {
    qp.onDidAccept(async () => {
      const it = qp.selectedItems[0] || qp.activeItems[0];
      accepted = true;
      clearTimeout(previewTimer);
      qp.hide();
      if (!it) {
        // Enter والمرشِّحُ لا يطابق شيئًا: لا اختيار — والمعاينةُ الأخيرة تُعاد إلى السابق.
        await setAccent(vscode, previous);
        return resolve(false);
      }
      if (it.id === CUSTOM_ID || it.id === EDITOR_ITEM) {
        await previewing.catch(() => {});
        return resolve(await pickCustom(vscode, previous, ctx, it.id === EDITOR_ITEM ? "editor" : "accent"));
      }
      await setAccent(vscode, it.id);
      resolve(true);
    });
    qp.onDidHide(async () => {
      clearTimeout(previewTimer);
      if (!accepted) await setAccent(vscode, previous);
      qp.dispose();
      if (!accepted) resolve(false);
    });
    qp.show();
  });
}

/**
 * يسجّل الأمرَ ومراقبةَ الإعداد، ويطبّق اللونَ عند الإقلاع (لا يكتب شيئًا إن لم يتغيّر).
 * لكلّ نافذةٍ مضيفُ امتداداتها، وكلُّها تطبّق: الطابورُ يرتّب داخل النافذة، و**آخرُ تطبيقٍ فيها يقرأ الإعدادَ من
 * جديد** فيُعيد إن تغيّر أثناءه (معاينةٌ كلَّ ‎120ms‎ ونافذةٌ ثانيةٌ متأخّرة) — فما يبقى في الملفّ هو الإعدادُ الأخير.
 * والخطأُ يُسجَّل في سجلّ مضيف الامتدادات لا يُبتلَع (ملفُّ إعداداتٍ تالفٌ يجعل الاختيارَ «لا يفعل شيئًا»).
 */
function activateAccent(vscode, context) {
  const state = context.globalState;
  // الملكيّةُ تُزامَن مع الإعدادات (‏Settings Sync)، فلا تصل التخصيصاتُ إلى جهازٍ آخر بلا مالكها.
  if (typeof state.setKeysForSync === "function") state.setKeysForSync([OWNED_STATE_KEY]);
  const ctx = { state, extensionUri: context.extensionUri };
  let queue = Promise.resolve();
  const settled = async () => {
    for (let i = 0; i < 3; i++) {
      const done = await apply(vscode, state);
      // لا يُنتظَر: الإشعارُ يبقى حتّى يُغلقه المستخدم، والطابورُ لا يقف عليه.
      if (Object.keys(done.erased).length) {
        noticeErased(vscode, state, done.erased).catch((e) => console.error("[THM-01q] تعذّر إشعارُ محو لون المحرّر:", e));
      }
      const conf = vscode.workspace.getConfiguration(SECTION);
      if (conf.get(ACCENT_KEY, DEFAULT_ID) === done.id && conf.get(CUSTOM_KEY, "") === done.hex &&
          JSON.stringify(editorSettings(conf)) === JSON.stringify(done.editor) &&
          JSON.stringify(readLook(vscode)) === JSON.stringify(done.look)) return;
    }
  };
  const run = () => (queue = queue.then(settled).catch((e) => console.error("[AC-01] تعذّر تطبيقُ لون التطبيق:", e)));
  // معاينةُ أداةٍ لم تُعتمَد ولم تُلغَ (انهار المضيفُ أو أُعيد تحميلُ النافذة): يعود ما كان قبلها، ثمّ يُطبَّق.
  // ونافذةٌ ثانيةٌ تُفتح والأداةُ مفتوحةٌ في الأولى تعيده أيضًا — والمعاينةُ التالية فيها تُكتب من جديد.
  const pending = state.get(PICKER_PENDING_KEY);
  queue = queue.then(async () => {
    if (pending && typeof pending === "object" && typeof pending.id === "string") {
      await restoreAccent(vscode, pending.id, typeof pending.hex === "string" ? pending.hex : "");
      // ‏[AC-03/04] والمظهرُ الذي عاينته (حالةٌ قبل هذا الحقل لا ‏look فيها: لم تُعايِن مظهرًا).
      if (pending.look && typeof pending.look === "object") await restoreLook(vscode, pending.look);
      // ‏[9b] ولونُ المحرّر (حالةٌ قبل هذا الحقل: لم تُعايِنه).
      if (pending.editor && typeof pending.editor === "object") await restoreEditor(vscode, pending.editor);
      await state.update(PICKER_PENDING_KEY, undefined);
    }
  }).catch((e) => console.error("[AC-02] تعذّرت إعادةُ ما قبل أداة الالتقاط:", e));
  void run();
  // ‏[AC-09] ما كتبه المستخدمُ أعلى ‏workbench.colorCustomizations (لا كتلُ السمات): بصمتُه تقول إن تغيّر.
  const topOf = () => {
    const cc = (vscode.workspace.getConfiguration("workbench").inspect("colorCustomizations") || {}).globalValue || {};
    return JSON.stringify(Object.keys(cc).filter((k) => !k.startsWith("[")).sort().map((k) => [k, cc[k]]));
  };
  let lastTop = topOf();
  return [
    vscode.commands.registerCommand(CHOOSE_CMD, () => choose(vscode, ctx)),
    vscode.commands.registerCommand(PICK_CMD, () => pickCustom(vscode, undefined, ctx)),
    vscode.commands.registerCommand(EDITOR_PICK_CMD, () => pickCustom(vscode, undefined, ctx, "editor")),
    vscode.workspace.onDidChangeConfiguration((e) => {
      // ‏[AC-03/04] والمظهرُ: قوّةُ التوهّج، وكثافةُ الزجاج (يُخفَّف التوهّجُ بها)، والزجاجُ نفسُه (بلا زجاجٍ لا توهّج).
      if ([SECTION + "." + ACCENT_KEY, SECTION + "." + CUSTOM_KEY, SECTION + "." + GLOW_KEY, SECTION + "." + EDITOR_KEY,
        SECTION + "." + EDITOR_KEYS.dark, SECTION + "." + EDITOR_KEYS.light,
        "workbench." + OPACITY_KEY, "workbench." + FROSTED_KEY].some((k) => e.affectsConfiguration(k))) run();
      // ‏[AC-09] والملفُّ نفسُه: مفتاحٌ كتبه المستخدمُ **أعلاه** أو حذفه يُطبَّق الآن لا عند الإقلاع، والأداةُ المفتوحةُ تقول ما يمنع.
      // ولا يُطبَّق إلّا إن تغيّر أعلاه: نحن لا نكتب فيه، فكتابتُنا وكتابةُ نافذةٍ أخرى (مظهرُ مساحة عملٍ آخر يريد توهّجًا آخر)
      // لا تُطلقان تطبيقًا — كانتا تتبادلان الكتابةَ بلا نهاية؛ ومفتاحٌ لنا حذفه المستخدمُ من كتلة السمة لا يُعاد وهو يحفظ
      // (مراجعةُ الشيفرة).
      if (e.affectsConfiguration("workbench.colorCustomizations")) {
        refreshOpenPicker();
        const t = topOf();
        if (t !== lastTop) { lastTop = t; run(); }
      }
    }),
  ];
}

module.exports = {
  PICK_CMD,
  EDITOR_PICK_CMD,
  PICKER_PENDING_KEY,
  pickCustom,
  FIT_MEMO_MAX,
  fitMemoSize: () => fitMemo.size,
  layersMemoSize: (theme) => (layersMemo.get(theme) || new Map()).size,
  CHOOSE_CMD,
  SECTION,
  ACCENT_KEY,
  CUSTOM_KEY,
  EDITOR_KEY,
  EDITOR_KEYS,
  editorSettings,
  editorFor,
  editorBlocker,
  editorLeft,
  sampleOf,
  layersFor,
  LAYER_KEYS,
  LAYER_GROUPS,
  BAND_KEYS,
  BAND_BORDERS,
  WRITTEN_LAYERS,
  BAND_PAINTS,
  BAND_DE_MIN,
  BAND_SELECTION_KEEP,
  BAND_OTHER_MIN,
  NON_TEXT,
  BAND_DE_SCOPE,
  BAND_DE_ACCENT,
  deltaE,
  LAYER_STACKS,
  STACK_KEYS,
  TIGHT_STACKS,
  stackMargin,
  LAYER_MARGIN,
  TIGHT_MARGIN,
  TERMINAL_SELECTION,
  LAYERS_KNOWN,
  accentBlockers,
  accentReport,
  userTop,
  checkEditor,
  editorGlobals,
  writeEditor,
  restoreEditor,
  editorFits,
  fitEditor,
  editorReadable,
  lineHighlightOf,
  editorCustomizations,
  CUSTOM_ID,
  DEFAULT_ID,
  THEMES,
  MODEL,
  ACCENTS,
  mix,
  luminance,
  contrast,
  inkFor,
  hoverOf,
  noFolderOf,
  selectionOf,
  tabPillOf,
  glassContrast,
  glassChecks,
  glassFor,
  glowFor, glowSearch, GLOW_FULL_AT_DEFAULT, _glowMemo: glowMemo, _luminanceMemo: luminanceMemo, LUMINANCE_MEMO_MAX,
  alphaByte,
  lookOf,
  readLook,
  LOOK_MODEL,
  LOOK_KEYS,
  pageLook,
  lockedLook,
  checkLook,
  lookGlobals,
  writeLook,
  restoreLook,
  glowOf,
  alphaHex,
  ERASED_STATE_KEY,
  ERASED_COPY,
  GLOW_KEY,
  OPACITY_KEY,
  FROSTED_KEY,
  GLOW_COLOR,
  DEFAULT_LOOK,
  OPACITY_MIN,
  saturate,
  seedFit,
  recoverOwned,
  unionOwned,
  PAIRS,
  EDITOR_FOLLOWERS,
  violations,
  fitAccent,
  resolveAccent,
  customizationsFor,
  bracketBorderOf,
  desiredBlocks,
  mergeCustomizations,
  activateAccent,
};
