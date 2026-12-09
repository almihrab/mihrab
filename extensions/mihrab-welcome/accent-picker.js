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
 * الوحدةُ لا تعرف الإعدادات: الحسابُ والكتابةُ في accent-color.js، وهنا الواجهةُ والرسائلُ فقط.
 * ولا تستورد شيئًا من العقدة، فتعمل في مضيف المتصفّح كما على المكتب.
 */

const { randomNonce } = require("./help-panel.js");

const PANEL_TYPE = "mihrab.accentPicker";
const PANEL_TITLE = "لونُ التطبيق";
const PREVIEW_DELAY_MS = 150;

const COPY = {
  title: "اختر لونَ التطبيق",
  hint: "اسحب في المربّع والشريط، أو التقط لونًا من الشاشة، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار؛ واختر تحتها مظهرَ البطاقات: زجاجًا أو مُصمَتًا.",
  hintNoDropper: "اسحب في المربّع والشريط، أو اختر لونًا جاهزًا أو اكتب كودَه — والواجهةُ تتلوّن وأنت تختار؛ واختر تحتها مظهرَ البطاقات: زجاجًا أو مُصمَتًا.",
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
  badHex: "الصيغة: ‎#RRGGBB‎ أو ‎#RGB‎، مثل ‎#3A7BD5‎",
  temporary: "ما تراه معاينة: «إلغاء» أو إغلاقُ التبويب يعيد ما كان — اللونَ والمظهر.",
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
 * ‏`{ frosted, opacity, glow }` المظهرُ الحاليّ. ‏`presets`: ‏`[{ id, label, dark, light }]`. ‏`model`: مدى المظهر (‏LOOK_MODEL).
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
  .code { direction: ltr; unicode-bidi: isolate; font-family: var(--vscode-editor-font-family); }
  .note { min-height: 1.3em; margin: 6px 0 0; color: var(--vscode-descriptionForeground); }
  .note.bad { color: var(--vscode-errorForeground); }
  /* المظهرُ قسمٌ مستقلٌّ تحت نتيجة اللون: فاصلٌ فوقه وعنوانٌ أثقل (مراجعةُ التجربة). */
  .look { border-top: 1px solid #8884; padding-top: 12px; }
  .look .label { color: var(--vscode-foreground); font-weight: 600; }
  .lookHead { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .link { padding: 0; background: none; color: var(--vscode-textLink-foreground); text-decoration: underline; }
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
  .actions { display: flex; gap: 8px; }
  .temp { margin: 0; color: var(--vscode-descriptionForeground); }
</style>
</head>
<body>
<h1 id="title">${esc(COPY.title)}</h1>
<p id="hint" class="hint">${esc(COPY.hintNoDropper)}</p>
<p id="keys" class="sr">${esc(COPY.keys)}</p>
<div class="layout">
  <div class="col">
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
    <div>
      <div id="presetsLabel" class="label">${esc(COPY.presets)}</div>
      <div class="swatches" role="radiogroup" aria-labelledby="presetsLabel">${swatches}</div>
    </div>
    <div>
      <div id="resultLabel" class="label">${esc(COPY.result)}</div>
      <div class="result" role="group" aria-labelledby="resultLabel">
        <div id="darkRow" class="chip"><span id="darkChip" class="dot"></span><span>${esc(COPY.dark)}</span> <span id="darkHex" class="code"></span> <span id="darkNow"></span></div>
        <div id="lightRow" class="chip"><span id="lightChip" class="dot"></span><span>${esc(COPY.light)}</span> <span id="lightHex" class="code"></span> <span id="lightNow"></span></div>
      </div>
      <p id="note" class="note" aria-live="polite"></p>
    </div>
    <div class="look">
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
    <p class="temp">${esc(COPY.temporary)}</p>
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
    const hex = current(), applied = lastFit && lastFit.fit ? lastFit.fit[light() ? 'light' : 'dark'] : hex;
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
    clearTimeout(timer);
    const msg = preset ? { type: 'preset', id: preset, look: look(), apply } : { type: 'preview', hex, look: look(), apply };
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

  if ('EyeDropper' in window) {
    $('drop').hidden = false;
    $('hint').textContent = COPY.hint;
    $('drop').addEventListener('click', async () => {
      try { const r = await new EyeDropper().open(); setHex(r.sRGBHex); } catch { /* أُلغي الالتقاط */ }
    });
  }

  // ‏fitOk وحدَه: الكودُ التالفُ يُطفئه، ولا يُعيده إلّا ردٌّ يُهمَل ما دام تالفًا.
  const accept = () => { if (fitOk) vscode.postMessage(preset ? { type: 'accept', id: preset, look: look() } : { type: 'accept', hex: current(), look: look() }); };
  $('accept').addEventListener('click', accept);
  $('cancel').addEventListener('click', () => vscode.postMessage({ type: 'cancel' }));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') vscode.postMessage({ type: 'cancel' });
    // ‏Enter على زرٍّ يضغطه هو (إلغاءٌ أو لونٌ جاهز) — لا يعتمد من فوقه.
    else if (e.key === 'Enter' && !(e.target instanceof HTMLButtonElement)) { e.preventDefault(); accept(); }
  });

  function showFit(m) {
    const cur = light() ? 'light' : 'dark';
    const show = (k, x) => {
      $(k + 'Chip').style.backgroundColor = x || 'transparent'; $(k + 'Hex').textContent = x || '—';
      $(k + 'Row').classList.toggle('current', k === cur); $(k + 'Now').textContent = k === cur ? COPY.currentTheme : '';
    };
    show('dark', m.fit && m.fit.dark);
    show('light', m.fit && m.fit.light);
    $('note').className = fitOk ? 'note' : 'note bad';
    if (!fitOk) { $('note').textContent = COPY.impossible; return; }
    if (m.id) { $('note').textContent = COPY.preset; return; }
    // أيُّ السمتين عُدِّل، وإلى أين: «قُرِّب» وحدَها لا تقول شيئًا (مراجعةُ التجربة).
    const moved = ['dark', 'light'].filter((k) => m.fit[k] !== m.hex);
    if (!moved.length) { $('note').textContent = COPY.exact; return; }
    const dir = (k) => (lum(m.fit[k]) < lum(m.hex) ? COPY.darker : COPY.lighter);
    const where = moved.length === 2
      ? (dir('dark') === dir('light') ? COPY.both + ' (' + dir('dark') + ')' : COPY.dark + ' (' + dir('dark') + ') و' + COPY.light + ' (' + dir('light') + ')')
      : (moved[0] === 'dark' ? COPY.dark : COPY.light) + ' (' + dir(moved[0]) + ')';
    $('note').textContent = COPY.adjustedIn.replace('{where}', where);
  }
  window.addEventListener('message', (e) => {
    const m = e.data;
    if (!m || m.type !== 'fit' || invalid) return;
    // ردٌّ قديمٌ تجاوزه السحب: لا يُعرَض إلّا ردُّ ما هو معروضٌ الآن — اللونِ والمظهرِ معًا.
    if (preset ? m.id !== preset : (m.id || m.hex !== current())) return;
    if (JSON.stringify(m.look) !== JSON.stringify(look())) return;
    fitOk = !!m.fit;
    lastFit = m;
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
    if (p) setHex(presetHex(p), false, true, true);
    if (lastFit) showFit(lastFit);
    if (lastFit && JSON.stringify(lastFit.look) === JSON.stringify(look())) showGlow(lastFit);
    paintNow();
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });

  paintSwatches();
  setHex(START.hex, false, true);
  $('area').focus();
</script>
</body>
</html>`;
}

let open = null; // ‏{ panel, promise } — أداةٌ واحدةٌ مفتوحة

/** يُبرز الأداةَ المفتوحة ويُرجع وعدَها، أو ‏null إن لم تكن مفتوحة. */
function revealOpenPicker() {
  if (!open) return null;
  open.panel.reveal();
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
 * ‏`onWindowSetting()` يفتح إعدادَ شفافيّة النافذة (رابطُ الصفحة على ويندوز).
 */
function openPicker(vscode, { start, presets, model, fit, fitPreset, checkLook, glowOf, onPreview, onAccept, onCancel, onWindowSetting, iconPath }) {
  const existing = revealOpenPicker();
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
    void vscode.window.showErrorMessage(`تعذّرت كتابةُ لون التطبيق في الإعدادات: ${(e && e.message) || e}`);
  };
  const enqueue = (f) => (queue = queue.then(f).catch((e) => console.error("[AC-02] أداةُ لون التطبيق:", e)));
  // يقرأ رسالةَ الصفحة: لونٌ مخصَّصٌ بكودٍ نصّيّ، أو لونٌ جاهزٌ بمعرّف — وما سواهما لا يُصدَّق. ومعرّفٌ مجهولٌ أو كودٌ
  // تالفٌ قياسُه ‏null (‏fitPreset و‏fit هما الحَكَم)، فلا يُعايَن ولا يُعتمَد. والمظهرُ معه: تالفٌ أو غائبٌ يُسقط الرسالة.
  const choiceOf = (m) => {
    const look = checkLook(m.look);
    if (!look) return null;
    if (typeof m.hex === "string" && !("id" in m)) return { hex: m.hex, look, fit: fit(m.hex) };
    if (typeof m.id === "string" && !("hex" in m)) return { id: m.id, look, fit: fitPreset(m.id) };
    return null;
  };
  const picked = (c) => (c.id ? { id: c.id, look: c.look } : { hex: c.hex, look: c.look });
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
          const c = choiceOf(m.type === "preset" ? { id: m.id, look: m.look } : { hex: m.hex, look: m.look });
          if (!c) return;
          const glow = c.fit ? glowOf(c.fit, c.look) : null;
          void panel.webview.postMessage({ type: "fit", ...(c.id ? { id: c.id } : { hex: c.hex }), look: c.look, fit: c.fit, glow });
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
  open = { panel, promise };
  return promise;
}

module.exports = { PANEL_TYPE, PANEL_TITLE, COPY, LOOK_MODEL, buildPickerHtml, openPicker, revealOpenPicker };
