"use strict";
/**
 * [AC-01] لونُ التطبيق — يختار المستخدمُ لونَ التمييز (الحافّةَ المركَّزة، والأزرار، وشريطَ الحالة،
 * والشارات، والتبويبَ النشِط، وتوهّجَ الزجاج) من ألوانٍ مقيسةٍ أو لونٍ يكتبه بنفسه.
 *
 * ## الآليّة: ‏`workbench.colorCustomizations` لا سماتٌ جديدة
 * سمةٌ لكلّ لونٍ تضاعف ملفّاتِ السمات سبعَ مرّات، وتُسقط ورقةَ الزجاج (المعلَّقةَ على صنفَي سِمتَي
 * محراب وحدهما). أمّا تخصيصُ الألوان فآليّةُ المنبع نفسُها لتعديل سمةٍ قائمة، وتُكتَب **بنطاق السمة**
 * (‏`"[محراب الداكنة]": {…}`) فلا تمسّ سمةً أخرى يختارها المستخدم.
 *
 * ## لا ندهس ما كتبه المستخدم
 * نحفظ في حالة الامتداد كلَّ مفتاحٍ كتبناه وقيمتَه. فعند التغيير نحذف مفتاحَنا **فقط إن بقي على ما
 * كتبناه** (لم يعدّله المستخدم بعدنا)، ولا نكتب مفتاحًا يملك المستخدمُ له قيمةً لم نكتبها نحن.
 * و«الفيروزيّ» هو السمةُ كما هي: اختيارُه يحذف مفاتيحَنا كلَّها ولا يكتب شيئًا.
 *
 * ## الألوانُ مقيسةٌ لا مختارةٌ بالعين
 * لكلّ لونٍ قيمتان (داكنةٌ وفاتحة)، وكلٌّ منها يجتاز في الاختبار (‏accent-color.test.js):
 * ‏(١) الحافّةُ المركَّزة ‎≥ 3:1‎ على خلفيّة المحرّر (‏WCAG 1.4.11 لعناصر الواجهة)،
 * ‏(٢) نصُّ الأزرار وشريطِ الحالة ‎≥ 4.5:1‎ على اللون وعلى لون التحويم،
 * ‏(٣) نصُّ التحديد في القوائم ‎≥ 4.5:1‎ على لون التحديد المشتقّ من اللون،
 * ‏(٤) ما تقيسه حرّاسُ الزجاج في L0 كلُّه بهذا اللون — النصُّ فوق البطاقات وحبّةِ العنوان عند ذروة التوهّج،
 *     والقوائمُ ولوحةُ الأوامر والإشعارات حتّى أدنى شفافيّة — **بالنموذج نفسِه** (‏MODEL أدناه)، لأنّ التوهّجَ
 *     وصبغةَ القوائم يُشتقّان من `focusBorder` الذي نغيّره هنا. وL0 يطابق النموذجين.
 * واللونُ المخصَّص يُقرَّب من الأبيض أو الأسود بأصغر خطوةٍ تجتاز القيودَ كلَّها معًا.
 */

const SECTION = "mihrab.appearance";
const ACCENT_KEY = "accentColor";
const CUSTOM_KEY = "customAccentColor";
const CHOOSE_CMD = "mihrab.chooseAccentColor";
const OWNED_STATE_KEY = "mihrab.accent.owned";
const CUSTOM_ID = "custom";
const DEFAULT_ID = "teal";

// قيمُ السمتين التي يقيس عليها الاختبار — ويتحقّق الاختبارُ نفسُه أنّها تطابق ملفّات السمات
// وورقةَ الزجاج، فلا تنجرف صامتةً إن تغيّر لونٌ هناك.
const THEMES = {
  dark: {
    label: "محراب الداكنة",
    editor: "#0F1C24",
    surfaces: ["#12212B", "#12212B"], // sideBar.background · panel.background
    shell: "#0A161C",
    text: ["#C4CFD1", "#B7C2C4", "#B2C3C6", "#D4DEDF", "#D4DEDF"],
    inks: ["#062420", "#F2F7F6"],
    hoverToward: "#FFFFFF",
    alpha: { tab: "33", activity: "38", sash: "99" },
    // التحديدُ في القوائم والأشجار: اللونُ ممزوجًا بسطح اللوحة، ونصُّه (النشِط · غيرُ النشِط).
    selection: { active: 0.28, inactive: 0.19 },
    selectionText: ["#EDE6D6", "#B7C2C4"],
    tabText: "#EDE6D6", // modernEditorTab.activeForeground
  },
  light: {
    label: "محراب الفاتحة",
    editor: "#F5F0E4",
    surfaces: ["#EFE8D8", "#EFE8D8"],
    shell: "#E4DCC8",
    text: ["#3A4940", "#3A4940", "#4A4336", "#33474C", "#33474C"],
    inks: ["#EAF6F2", "#10201C"],
    hoverToward: "#000000",
    alpha: { tab: "24", activity: "40", sash: "80" },
    selection: { active: 0.14, inactive: 0.09 },
    selectionText: ["#243B36", "#3A4940"],
    tabText: "#2C3B40",
  },
};

/*
 * نموذجُ حرّاس الزجاج في L0 (‏tests/static/lint_patchers.py: ‏_glass_contrast و_glass_menu_contrast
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
THEMES.dark.model = MODEL.dark;
THEMES.light.model = MODEL.light;

const HOVER_MIX = 0.1;

// قُرِّبت ثمانيةٌ من القيم الأصليّة بأصغر خطوة (‏fitAccent) لمّا اتّسع نموذجُ L0 في الأقسام 1–4 (التشبيعُ واللمعةُ
// والقوائمُ المصبوغةُ باللون): بقيمها الأولى كانت ترسب في الزجاج أو القوائم بسمةٍ واحدةٍ على الأقلّ.
const ACCENTS = [
  { id: "teal", label: "فيروزيّ", detail: "لونُ محراب — السمةُ كما هي", dark: "#31A796", light: "#0F7C6E" },
  { id: "emerald", label: "زمرّديّ", dark: "#48A669", light: "#1E7A46" },
  { id: "lapis", label: "لازورديّ", dark: "#5B95E5", light: "#3770B8" },
  { id: "amethyst", label: "بنفسجيّ", dark: "#9E84DB", light: "#795EBD" },
  { id: "carnelian", label: "عقيقيّ", dark: "#E37A86", light: "#AF4E5F" },
  { id: "amber", label: "كهرمانيّ", dark: "#BE8F3F", light: "#8F5E12" },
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

function luminance(hex) {
  const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = parseHex(hex).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

function hoverOf(accent, theme) {
  return mix(theme.hoverToward, accent, HOVER_MIX);
}

/** حبرُ النصّ على اللون: أعلى الحبرَين تباينًا — مع اللون ومع لون التحويم معًا. */
function inkFor(accent, theme) {
  const hover = hoverOf(accent, theme);
  return theme.inks.reduce((best, ink) =>
    Math.min(contrast(ink, accent), contrast(ink, hover)) >
      Math.min(contrast(best, accent), contrast(best, hover)) ? ink : best);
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
function glassChecks(accent, theme) {
  const G = MODEL.glass, T = theme.model, c = T.colors;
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

/** القيودُ الأربعة؛ تُرجع قائمةَ ما خُرِق (فارغةً حين يجتاز). */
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
  if (Math.min(contrast(ink, accent), contrast(ink, hoverOf(accent, theme))) < 4.5) out.push("ink");
  const g = glassChecks(accent, theme).margin;
  for (const k of ["glass", "menu", "popup"]) if (g[k] < 1) out.push(k);
  return out;
}

/**
 * يقرّب لونًا مخصَّصًا بأصغر خطوةٍ تجتاز القيود: نحو الأبيض أو الأسود (يرفع تباينَ الحافّة؛ الأبيضُ
 * أوّلًا في الداكنة والأسودُ في الفاتحة) أو نحو القشرة وخلفيّة المحرّر (يُخفّف التشبّعَ). والأخيران
 * لازمان: الأحمرُ الفاقعُ في الفاتحة يحتاج غمقًا ليُقرأ النصُّ عليه، والغمقُ المشبَّعُ يُعتِم التوهّجَ
 * تحت الزجاج — فلا يجتاز بالأسود وحدَه أبدًا (قِيس: ‎#FF0000‎). يُرجع null إن تعذّر.
 */
function fitAccent(hex, theme) {
  if (!parseHex(hex)) return null;
  const base = toHex(parseHex(hex));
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

/** اللونُ المعتمَد لكلّ سمة، أو null لـ«الفيروزيّ» (السمةُ كما هي) أو لمدخلٍ لا يصلح. */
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

/** مفاتيحُ السمة التي يحملها لونُ التمييز — وكلُّها في السمتين اليومَ بالفيروزيّ نفسِه. */
function customizationsFor(accent, theme) {
  const ink = inkFor(accent, theme);
  return {
    "focusBorder": accent,
    "button.background": accent,
    "button.hoverBackground": hoverOf(accent, theme),
    "button.foreground": ink,
    "statusBar.background": accent,
    "statusBar.foreground": ink,
    "activityBarBadge.background": accent,
    "activityBarBadge.foreground": ink,
    "badge.background": accent,
    "badge.foreground": ink,
    "activityBar.activeBorder": accent,
    "tab.activeBorderTop": accent,
    "modernTab.activeBackground": accent + theme.alpha.tab,
    "modernActivityBarItem.activeBackground": accent + theme.alpha.activity,
    "modernSash.gripForeground": accent + theme.alpha.sash,
    "modernEditorTab.activeBackground": tabPillOf(accent, theme),
    "list.activeSelectionBackground": selectionOf(accent, theme).active,
    "list.inactiveSelectionBackground": selectionOf(accent, theme).inactive,
  };
}

/** ما ينبغي أن نملكه: `{ "[لافتة السمة]": { مفتاح: قيمة } }`، فارغٌ للفيروزيّ. */
function desiredBlocks(id, customHex) {
  const r = resolveAccent(id, customHex);
  if (!r) return {};
  return {
    [`[${THEMES.dark.label}]`]: customizationsFor(r.dark, THEMES.dark),
    [`[${THEMES.light.label}]`]: customizationsFor(r.light, THEMES.light),
  };
}

/**
 * يدمج ما نريده في تخصيصات المستخدم. نقيّةٌ: لا تمسّ إعدادًا، تُرجع الناتجَ وما صرنا نملكه.
 * ‏(١) يُحذف مفتاحٌ كتبناه سابقًا إن بقي على قيمتنا (وإلّا فقد صار للمستخدم فيُترَك).
 * ‏(٢) يُكتب مفتاحٌ نريده إلّا إن كان للمستخدم فيه قيمةٌ ليست لنا.
 */
function mergeCustomizations(current, owned, desired) {
  const result = JSON.parse(JSON.stringify(current || {}));
  const nextOwned = {};
  for (const [block, keys] of Object.entries(owned || {})) {
    const b = result[block];
    if (!b || typeof b !== "object") continue;
    for (const [k, v] of Object.entries(keys)) if (b[k] === v) delete b[k];
  }
  for (const [block, keys] of Object.entries(desired)) {
    const b = result[block] && typeof result[block] === "object" ? result[block] : (result[block] = {});
    for (const [k, v] of Object.entries(keys)) {
      if (k in b && b[k] !== v) continue; // للمستخدم — لا ندهسه
      b[k] = v;
      (nextOwned[block] = nextOwned[block] || {})[k] = v;
    }
  }
  for (const [block, b] of Object.entries(result)) {
    if (block.startsWith("[") && b && typeof b === "object" && Object.keys(b).length === 0) delete result[block];
  }
  return { result, owned: nextOwned };
}

// ── الربطُ بالمحرّر ──

async function apply(vscode, state) {
  const conf = vscode.workspace.getConfiguration(SECTION);
  const desired = desiredBlocks(conf.get(ACCENT_KEY, DEFAULT_ID), conf.get(CUSTOM_KEY, ""));
  const wb = vscode.workspace.getConfiguration("workbench");
  const inspected = wb.inspect("colorCustomizations") || {};
  const current = inspected.globalValue || {};
  const { result, owned } = mergeCustomizations(current, state.get(OWNED_STATE_KEY) || {}, desired);
  if (JSON.stringify(result) !== JSON.stringify(current)) {
    const empty = Object.keys(result).length === 0;
    await wb.update("colorCustomizations", empty ? undefined : result, vscode.ConfigurationTarget.Global);
  }
  await state.update(OWNED_STATE_KEY, owned);
}

async function setAccent(vscode, id) {
  await vscode.workspace.getConfiguration(SECTION)
    .update(ACCENT_KEY, id, vscode.ConfigurationTarget.Global);
}

/** يسأل عن لونٍ مخصَّص بصيغة ‎#RRGGBB‎ ويخبر إن قُرِّب ليقرأ النصُّ فوقه. */
async function askCustom(vscode) {
  const conf = vscode.workspace.getConfiguration(SECTION);
  const value = await vscode.window.showInputBox({
    title: "لونٌ مخصَّص",
    prompt: "اكتب اللونَ بصيغة ‎#RRGGBB‎ — يُقرَّب قليلًا إن لزم كي يبقى النصُّ فوقه مقروءًا.",
    value: conf.get(CUSTOM_KEY, "") || "#31A796",
    validateInput: (v) => {
      if (!parseHex(v)) return "الصيغة: ‎#RRGGBB‎، مثل ‎#3A7BD5‎";
      return resolveAccent(CUSTOM_ID, v) ? null : "لا يمكن جعلُ هذا اللون مقروءًا في السمتين";
    },
  });
  if (value === undefined) return false;
  const hex = toHex(parseHex(value));
  await conf.update(CUSTOM_KEY, hex, vscode.ConfigurationTarget.Global);
  await setAccent(vscode, CUSTOM_ID);
  const r = resolveAccent(CUSTOM_ID, hex);
  if (r && (r.dark !== hex || r.light !== hex)) {
    void vscode.window.showInformationMessage(
      `قُرِّب اللونُ كي يبقى النصُّ مقروءًا: ‎${r.dark}‎ في الداكنة و‎${r.light}‎ في الفاتحة.`);
  }
  return true;
}

/** القائمةُ: معاينةٌ حيّةٌ وأنت تتنقّل، وتُعاد القيمةُ السابقة إن أُغلِقت بلا اختيار. */
async function choose(vscode) {
  const conf = vscode.workspace.getConfiguration(SECTION);
  const previous = conf.get(ACCENT_KEY, DEFAULT_ID);
  const items = ACCENTS.map((a) => ({
    id: a.id,
    label: a.label,
    description: `${a.dark} · ${a.light}`,
    detail: a.detail,
  }));
  items.push({ id: CUSTOM_ID, label: "لونٌ مخصَّص…", description: conf.get(CUSTOM_KEY, "") || "" });
  const qp = vscode.window.createQuickPick();
  qp.title = "لونُ التطبيق";
  qp.placeholder = "تنقّل لتعاين اللون، ثمّ Enter لاعتماده";
  qp.items = items;
  qp.activeItems = items.filter((i) => i.id === previous);
  let accepted = false;
  let previewTimer;
  qp.onDidChangeActive((active) => {
    const it = active[0];
    if (!it || it.id === CUSTOM_ID) return;
    clearTimeout(previewTimer);
    previewTimer = setTimeout(() => void setAccent(vscode, it.id), 120);
  });
  return new Promise((resolve) => {
    qp.onDidAccept(async () => {
      const it = qp.selectedItems[0] || qp.activeItems[0];
      accepted = true;
      clearTimeout(previewTimer);
      qp.hide();
      if (!it) return resolve(false);
      if (it.id === CUSTOM_ID) {
        const ok = await askCustom(vscode);
        if (!ok) await setAccent(vscode, previous);
        return resolve(ok);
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

/** يسجّل الأمرَ ومراقبةَ الإعداد، ويطبّق اللونَ عند الإقلاع (لا يكتب شيئًا إن لم يتغيّر). */
function activateAccent(vscode, context) {
  const state = context.globalState;
  let queue = Promise.resolve();
  const run = () => (queue = queue.then(() => apply(vscode, state)).catch(() => {}));
  void run();
  return [
    vscode.commands.registerCommand(CHOOSE_CMD, () => choose(vscode)),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration(SECTION + "." + ACCENT_KEY) || e.affectsConfiguration(SECTION + "." + CUSTOM_KEY)) run();
    }),
  ];
}

module.exports = {
  CHOOSE_CMD,
  SECTION,
  ACCENT_KEY,
  CUSTOM_KEY,
  CUSTOM_ID,
  DEFAULT_ID,
  THEMES,
  MODEL,
  ACCENTS,
  mix,
  contrast,
  inkFor,
  hoverOf,
  selectionOf,
  tabPillOf,
  glassContrast,
  glassChecks,
  saturate,
  violations,
  fitAccent,
  resolveAccent,
  customizationsFor,
  desiredBlocks,
  mergeCustomizations,
  activateAccent,
};
