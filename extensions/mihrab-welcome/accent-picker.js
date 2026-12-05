"use strict";
/**
 * [AC-02] أداةُ التقاط لون التطبيق — لوحةُ ويبٍ يختار فيها المستخدمُ اللونَ بيده بدل كتابة ‏‎#RRGGBB‎:
 * مربّعُ تشبّعٍ وإضاءة، وشريطُ درجة، وقطّارةٌ تلتقط لونًا من الشاشة (‏`EyeDropper` حيث يدعمه المضيف)،
 * وخانةُ الكود لمن يريد الكتابة، والألوانُ المقيسةُ جاهزة.
 *
 * ‏**المعاينةُ حيّة**: كلُّ تغييرٍ يُرسَل إلى الامتداد فيطبّقه على الواجهة، ويعيد اللونَ المعتمَد فعلًا في
 * السمتين بعد تقريبه فيراه المستخدم قبل الاعتماد. والإغلاقُ بلا «اعتماد» يعيد ما كان.
 *
 * ‏**الألوانُ الجاهزة تختار اللونَ نفسَه** لا كودَه: لكلّ لونٍ قيمتان مقيستان (داكنةٌ وفاتحة)، وكودُ إحداهما
 * لونًا مخصَّصًا يُقرَّب في السمة الأخرى إلى غير قيمتها المقيسة. فالضغطُ عليه يعاين اللونَ الجاهز، وأيُّ
 * تغييرٍ بعده (سحبٌ أو كودٌ أو قطّارة) يجعله مخصَّصًا.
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
  hint: "اسحب في المربّع والشريط، أو التقط لونًا من الشاشة — والواجهةُ تتلوّن وأنت تختار.",
  area: "التشبّعُ والإضاءة",
  hue: "درجةُ اللون",
  hex: "الكود",
  eyedropper: "التقط من الشاشة",
  presets: "ألوانٌ جاهزة",
  dark: "في الداكنة",
  light: "في الفاتحة",
  preset: "لونٌ جاهزٌ مقيسٌ في السمتين.",
  adjusted: "قُرِّب قليلًا كي يبقى النصُّ فوقه مقروءًا.",
  exact: "يُعتمَد كما هو في السمتين.",
  impossible: "لا يمكن جعلُ هذا اللون مقروءًا في السمتين — جرّب لونًا أفتح أو أقلَّ تشبّعًا.",
  badHex: "الصيغة: ‎#RRGGBB‎، مثل ‎#3A7BD5‎",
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
 * ‏`start`: ‏`{ hex, preset }` — اللونُ الذي تبدأ منه الأداة، و‏`preset` معرّفُ لونٍ جاهزٍ إن كان هو.
 * ‏`presets`: ‏`[{ id, label, dark, light }]`.
 */
function buildPickerHtml(start, presets) {
  const nonce = randomNonce();
  const csp = ["default-src 'none'", `style-src 'nonce-${nonce}'`, `script-src 'nonce-${nonce}'`].join("; ");
  const json = (v) => JSON.stringify(v).replace(/</g, "\\u003c");
  const swatches = presets.map((p, i) =>
    `<button class="swatch" data-i="${i}" title="${esc(p.label)}" aria-label="${esc(p.label)}"></button>`).join("");
  return `<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<style nonce="${nonce}">
  body { margin: 0; padding: 20px 24px; font-family: var(--vscode-font-family); font-size: 13px;
         color: var(--vscode-foreground); background: var(--vscode-editor-background); }
  h1 { font-size: 1.2em; margin: 0 0 4px; }
  .hint { margin: 0 0 16px; color: var(--vscode-descriptionForeground); }
  .picker { display: grid; grid-template-columns: minmax(0, 320px); gap: 12px; }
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
  .row { display: flex; gap: 8px; align-items: center; }
  .now { width: 34px; height: 34px; border-radius: 8px; flex: none; box-shadow: inset 0 0 0 1px #8886; }
  input { width: 110px; padding: 6px 8px; font: inherit; font-family: var(--vscode-editor-font-family);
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
  .swatch[aria-pressed="true"] { outline: 2px solid var(--vscode-foreground); outline-offset: 2px; }
  .result { display: flex; gap: 16px; flex-wrap: wrap; }
  .chip { display: flex; gap: 6px; align-items: center; white-space: nowrap; }
  .chip span:first-child { width: 16px; height: 16px; border-radius: 4px; box-shadow: inset 0 0 0 1px #8886; }
  .code { direction: ltr; unicode-bidi: isolate; font-family: var(--vscode-editor-font-family); }
  .note { min-height: 1.3em; margin: 6px 0 0; color: var(--vscode-descriptionForeground); }
  .note.bad { color: var(--vscode-errorForeground); }
  .actions { margin-top: 18px; display: flex; gap: 8px; }
</style>
</head>
<body>
<h1>${esc(COPY.title)}</h1>
<p class="hint">${esc(COPY.hint)}</p>
<div class="picker">
  <div id="area" class="area" role="slider" tabindex="0" aria-label="${esc(COPY.area)}"><div id="areaThumb" class="thumb"></div></div>
  <div id="hue" class="hue" role="slider" tabindex="0" aria-label="${esc(COPY.hue)}" aria-valuemin="0" aria-valuemax="360"><div id="hueThumb" class="thumb"></div></div>
  <div class="row">
    <div id="now" class="now"></div>
    <input id="hex" aria-label="${esc(COPY.hex)}" spellcheck="false" maxlength="7">
    <button id="drop" hidden>${esc(COPY.eyedropper)}</button>
  </div>
  <div>
    <div class="label">${esc(COPY.presets)}</div>
    <div class="swatches">${swatches}</div>
  </div>
  <div>
    <div class="result">
      <div class="chip"><span id="darkChip"></span><span>${esc(COPY.dark)}</span> <span id="darkHex" class="code"></span></div>
      <div class="chip"><span id="lightChip"></span><span>${esc(COPY.light)}</span> <span id="lightHex" class="code"></span></div>
    </div>
    <p id="note" class="note" aria-live="polite"></p>
  </div>
</div>
<div class="actions">
  <button id="accept" class="primary">${esc(COPY.accept)}</button>
  <button id="cancel">${esc(COPY.cancel)}</button>
</div>
<script nonce="${nonce}">
  const vscode = acquireVsCodeApi();
  const COPY = ${json(COPY)};
  const PRESETS = ${json(presets)};
  const START = ${json(start)};
  const $ = (id) => document.getElementById(id);
  // apply: الفتحُ نفسُه لا يكتب إعدادًا — يُطلب القياسُ وحدَه حتّى يغيّر المستخدمُ شيئًا.
  // preset: معرّفُ اللون الجاهز ما دام لم يتغيّر شيءٌ بعد اختياره.
  let h = 0, s = 0, v = 0, timer, fitOk = true, apply = false, preset = START.preset || null;

  const light = () => document.body.classList.contains('vscode-light') || document.body.classList.contains('vscode-high-contrast-light');
  const presetHex = (p) => (light() ? p.light : p.dark);
  const hexToRgb = (x) => { const m = /^#?([0-9a-f]{6})$/i.exec(String(x).trim()); return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)) : null; };
  const rgbToHex = (c) => '#' + c.map((x) => Math.round(x).toString(16).padStart(2, '0').toUpperCase()).join('');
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

  function render(fromInput) {
    const hex = current();
    $('area').style.backgroundColor = rgbToHex(hsvToRgb(h, 1, 1));
    $('areaThumb').style.left = (s * 100) + '%';
    $('areaThumb').style.top = ((1 - v) * 100) + '%';
    $('hueThumb').style.left = (h / 360 * 100) + '%';
    $('hue').setAttribute('aria-valuenow', Math.round(h));
    $('area').setAttribute('aria-valuetext', hex);
    $('now').style.backgroundColor = hex;
    document.querySelectorAll('.swatch').forEach((b) => b.setAttribute('aria-pressed', String(PRESETS[+b.dataset.i].id === preset)));
    if (!fromInput) { $('hex').value = hex; $('hex').removeAttribute('aria-invalid'); }
    clearTimeout(timer);
    const msg = preset ? { type: 'preset', id: preset, apply } : { type: 'preview', hex, apply };
    timer = setTimeout(() => vscode.postMessage(msg), ${PREVIEW_DELAY_MS});
    apply = true;
  }
  function setHex(hex, fromInput, keepPreset) {
    const rgb = hexToRgb(hex);
    if (!rgb) return false;
    const [nh, ns, nv] = rgbToHsv(rgb);
    // الرماديُّ لا درجةَ له: نُبقي الشريطَ حيث كان بدل أن يقفز إلى الأحمر.
    if (ns > 0 && nv > 0) h = nh;
    s = ns; v = nv;
    exact = rgbToHex(rgb);
    if (!keepPreset) preset = null;
    render(fromInput);
    return true;
  }
  const changed = () => { exact = null; preset = null; render(); };

  function drag(el, onMove) {
    el.addEventListener('pointerdown', (e) => {
      el.setPointerCapture(e.pointerId);
      const move = (ev) => { const r = el.getBoundingClientRect();
        onMove(Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height))); };
      move(e);
      el.onpointermove = move;
      el.onpointerup = () => { el.onpointermove = null; };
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

  $('hex').addEventListener('input', () => {
    const raw = $('hex').value.trim();
    const ok = setHex(raw.startsWith('#') ? raw : '#' + raw, true);
    $('hex').setAttribute('aria-invalid', ok ? 'false' : 'true');
    if (!ok) { clearTimeout(timer); fitOk = false; $('note').textContent = COPY.badHex; $('note').className = 'note bad'; $('accept').disabled = true; }
  });

  document.querySelectorAll('.swatch').forEach((b) => {
    const p = PRESETS[+b.dataset.i];
    b.style.backgroundColor = presetHex(p);
    b.addEventListener('click', () => { preset = p.id; setHex(presetHex(p), false, true); });
  });

  if ('EyeDropper' in window) {
    $('drop').hidden = false;
    $('drop').addEventListener('click', async () => {
      try { const r = await new EyeDropper().open(); setHex(r.sRGBHex); } catch { /* أُلغي الالتقاط */ }
    });
  }

  const accept = () => { if (fitOk) vscode.postMessage(preset ? { type: 'accept', id: preset } : { type: 'accept', hex: current() }); };
  $('accept').addEventListener('click', accept);
  $('cancel').addEventListener('click', () => vscode.postMessage({ type: 'cancel' }));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') vscode.postMessage({ type: 'cancel' });
    // ‏Enter على زرٍّ يضغطه هو (إلغاءٌ أو لونٌ جاهز) — لا يعتمد من فوقه.
    else if (e.key === 'Enter' && !(e.target instanceof HTMLButtonElement)) { e.preventDefault(); accept(); }
  });

  window.addEventListener('message', (e) => {
    const m = e.data;
    if (!m || m.type !== 'fit') return;
    // ردٌّ قديمٌ تجاوزه السحب: لا يُعرَض إلّا ردُّ ما هو معروضٌ الآن.
    if (preset ? m.id !== preset : (m.id || m.hex !== current())) return;
    fitOk = !!m.fit;
    $('accept').disabled = !fitOk;
    const show = (k, x) => { $(k + 'Chip').style.backgroundColor = x || 'transparent'; $(k + 'Hex').textContent = x || '—'; };
    show('dark', m.fit && m.fit.dark);
    show('light', m.fit && m.fit.light);
    $('note').className = fitOk ? 'note' : 'note bad';
    $('note').textContent = !fitOk ? COPY.impossible : m.id ? COPY.preset
      : (m.fit.dark !== m.hex || m.fit.light !== m.hex) ? COPY.adjusted : COPY.exact;
  });

  setHex(START.hex, false, true);
  $('area').focus();
</script>
</body>
</html>`;
}

/**
 * يفتح الأداة ويُرجع وعدًا: ‏`true` إن اعتُمد لون، و`false` إن أُغلِقت بلا اعتماد.
 * ‏`fit(hex)` و‏`fitPreset(id)` ⇐ ‏`{ dark, light } | null`؛ ‏`onPreview(choice)` يطبّق المعاينة؛
 * ‏`onAccept(choice)` يعتمد؛ ‏`onCancel()` يعيد ما كان. والاختيارُ ‏`{ hex }` أو ‏`{ id }`.
 * ‏**الرسائلُ في طابورٍ واحد**: معاينةٌ متأخّرةٌ لا تُكتب بعد الإلغاء فتُبقي لونًا رُفض.
 */
function openPicker(vscode, { start, presets, fit, fitPreset, onPreview, onAccept, onCancel }) {
  const panel = vscode.window.createWebviewPanel(
    PANEL_TYPE, PANEL_TITLE,
    { viewColumn: vscode.ViewColumn.Active, preserveFocus: false },
    { enableScripts: true, localResourceRoots: [] });
  panel.webview.html = buildPickerHtml(start, presets);
  let done = false;
  let queue = Promise.resolve();
  const enqueue = (f) => (queue = queue.then(f).catch((e) => console.error("[AC-02] أداةُ لون التطبيق:", e)));
  // يقرأ رسالةَ الصفحة: لونٌ مخصَّصٌ بكودٍ نصّيّ، أو لونٌ جاهزٌ بمعرّف — وما سواهما لا يُصدَّق. ومعرّفٌ مجهولٌ أو كودٌ
  // تالفٌ قياسُه ‏null (‏fitPreset و‏fit هما الحَكَم)، فلا يُعايَن ولا يُعتمَد.
  const choiceOf = (m) => {
    if (typeof m.hex === "string" && !("id" in m)) return { hex: m.hex, fit: fit(m.hex) };
    if (typeof m.id === "string" && !("hex" in m)) return { id: m.id, fit: fitPreset(m.id) };
    return null;
  };
  return new Promise((resolve) => {
    const finish = async (accepted, choice) => {
      if (done) return;
      done = true;
      if (accepted) await onAccept(choice); else await onCancel();
      resolve(accepted);
      panel.dispose();
    };
    panel.webview.onDidReceiveMessage((m) => enqueue(async () => {
      if (done || !m || typeof m !== "object") return;
      if (m.type === "preview" || m.type === "preset") {
        const c = choiceOf(m.type === "preset" ? { id: m.id } : { hex: m.hex });
        if (!c) return;
        void panel.webview.postMessage(c.id ? { type: "fit", id: c.id, fit: c.fit } : { type: "fit", hex: c.hex, fit: c.fit });
        if (c.fit && m.apply !== false) await onPreview(c.id ? { id: c.id } : { hex: c.hex });
      } else if (m.type === "accept") {
        const c = choiceOf(m);
        if (c && c.fit) await finish(true, c.id ? { id: c.id } : { hex: c.hex });
      } else if (m.type === "cancel") {
        await finish(false);
      }
    }));
    panel.onDidDispose(() => enqueue(() => finish(false)));
  });
}

module.exports = { PANEL_TYPE, PANEL_TITLE, COPY, buildPickerHtml, openPicker };
