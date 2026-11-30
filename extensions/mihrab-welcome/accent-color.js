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
 * ‏(٤) نصُّ اللوحات ‎≥ 4.5:1‎ فوق الزجاج عند ذروة التوهّج — **النموذجُ نفسُه** الذي يحرس به L0 ورقةَ
 *     الزجاج (‏`_glass_contrast`)، لأنّ التوهّجَ يُشتقّ من `focusBorder` الذي نغيّره هنا.
 * واللونُ المخصَّص يُقرَّب من الأبيض أو الأسود بأصغر خطوةٍ تجتاز الثلاثة معًا.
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
    text: ["#C4CFD1", "#B7C2C4", "#AFC0C4", "#D4DEDF", "#D4DEDF"],
    inks: ["#062420", "#F2F7F6"],
    hoverToward: "#FFFFFF",
    alpha: { tab: "33", activity: "38", sash: "99" },
    // التحديدُ في القوائم والأشجار: اللونُ ممزوجًا بسطح اللوحة، ونصُّه (النشِط · غيرُ النشِط).
    selection: { active: 0.28, inactive: 0.19 },
    selectionText: ["#EDE6D6", "#B7C2C4"],
  },
  light: {
    label: "محراب الفاتحة",
    editor: "#F5F0E4",
    surfaces: ["#EFE8D8", "#EFE8D8"],
    shell: "#E4DCC8",
    text: ["#3A4940", "#3A4940", "#4A4336", "#33474C", "#33474C"],
    inks: ["#EAF6F2", "#10201C"],
    hoverToward: "#000000",
    alpha: { tab: "24", activity: "26", sash: "80" },
    selection: { active: 0.14, inactive: 0.09 },
    selectionText: ["#243B36", "#3A4940"],
  },
};

// يُقرأ من patches/mihrab-glass.css (والاختبارُ يطابقهما).
const GLASS = { tint: 0.45, glow: 0.55 };
const HOVER_MIX = 0.1;

const ACCENTS = [
  { id: "teal", label: "فيروزيّ", detail: "لونُ محراب — السمةُ كما هي", dark: "#31A796", light: "#0F7C6E" },
  { id: "emerald", label: "زمرّديّ", dark: "#4CAF6E", light: "#1E7A46" },
  { id: "lapis", label: "لازورديّ", dark: "#5B95E5", light: "#2160B0" },
  { id: "amethyst", label: "بنفسجيّ", dark: "#A68BE6", light: "#6A4CB6" },
  { id: "carnelian", label: "عقيقيّ", dark: "#E37A86", light: "#A63A4D" },
  { id: "amber", label: "كهرمانيّ", dark: "#E0A84A", light: "#8F5E12" },
  { id: "slate", label: "رصاصيّ", dark: "#8FA3B8", light: "#4A5E73" },
];

// ── حسابُ الألوان (sRGB كما يمزج المتصفّح في color-mix) ──

function parseHex(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex || "").trim());
  if (!m) return null;
  return [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16));
}

function toHex(rgb) {
  return "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0").toUpperCase()).join("");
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

/** أدنى تباينٍ لنصّ اللوحات فوق الزجاج عند ذروة التوهّج بهذا اللون. */
function glassContrast(accent, theme) {
  const backdrop = mix(accent, theme.shell, GLASS.glow);
  let min = Infinity;
  for (const surface of theme.surfaces) {
    const glass = mix(surface, backdrop, GLASS.tint);
    for (const t of theme.text) min = Math.min(min, contrast(t, glass));
  }
  return min;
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
  const ink = inkFor(accent, theme);
  if (Math.min(contrast(ink, accent), contrast(ink, hoverOf(accent, theme))) < 4.5) out.push("ink");
  if (glassContrast(accent, theme) < 4.5) out.push("glass");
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
  GLASS,
  ACCENTS,
  mix,
  contrast,
  inkFor,
  hoverOf,
  selectionOf,
  glassContrast,
  violations,
  fitAccent,
  resolveAccent,
  customizationsFor,
  desiredBlocks,
  mergeCustomizations,
  activateAccent,
};
