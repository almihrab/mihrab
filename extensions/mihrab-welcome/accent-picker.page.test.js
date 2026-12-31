"use strict";
/**
 * [AC-02] نصُّ صفحة الأداة نفسُه (‏buildPickerHtml) يُشغَّل في ‏node:vm على DOM مزيَّفٍ صغير: السحبُ ولوحةُ المفاتيح وتحويلُ
 * الألوان والكودُ وردودُ القياس — ما لا يبلغه اختبارُ المضيف (يرى الرسائلَ وحدها) ولا L3 إلّا بخطوةٍ واحدة (مراجعةُ الاختبارات).
 * والقيمُ المتوقَّعة حرفيّة.
 */
const test = require("node:test");
const assert = require("node:assert");
const vm = require("node:vm");
const P = require("./accent-picker.js");
const A = require("./accent-color.js");

const PRESETS = A.ACCENTS.map((a) => ({ id: a.id, label: a.label, dark: a.dark, light: a.light }));

class FakeElement {
  constructor(id, tag = "div") {
    this.id = id; this.tagName = tag; this.style = { setProperty(k, v) { this[k] = v; } }; this.attrs = {}; this.on = {}; this.value = ""; this.textContent = "";
    // كما في الصفحة: مخفيّةٌ حتّى يُظهرها النصّ.
    this.hidden = ["drop", "lookReset", "windowLink"].includes(id); this.disabled = false; this.className = ""; this.dataset = {}; this.tabIndex = 0;
    const cls = new Set();
    this.classList = { contains: (c) => cls.has(c), add: (c) => cls.add(c), remove: (c) => cls.delete(c),
      toggle: (c, f) => (f === undefined ? (cls.has(c) ? cls.delete(c) : cls.add(c)) : f ? cls.add(c) : cls.delete(c)) };
  }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(t, f) { (this.on[t] = this.on[t] || []).push(f); }
  fire(t, ev = {}) { const e = { target: this, preventDefault() {}, ...ev }; (this.on[t] || []).forEach((f) => f(e)); if (this["on" + t]) this["on" + t](e); return e; }
  focus() { this.page.active = this; }
  click() { this.fire("click"); }
  setPointerCapture() {}
  getBoundingClientRect() { return { left: 0, top: 0, width: 100, height: 100 }; }
}

/** يبني الصفحةَ ويشغّل نصَّها. ‏`opts`: ‏`{ light, dropper }`. */
function page(start, opts = {}) {
  const html = P.buildPickerHtml(start, PRESETS);
  const script = /<script nonce="[^"]+">([\s\S]*)<\/script>/.exec(html)[1];
  class HTMLButtonElement extends FakeElement {}
  const BUTTONS = new Set(["accept", "cancel", "drop", "lookGlass", "lookSolid", "lookReset", "windowLink"]);
  const els = {};
  const pg = { posted: [], timers: [], active: null };
  const el = (id) => {
    if (!els[id]) { els[id] = BUTTONS.has(id) ? new HTMLButtonElement(id, "button") : new FakeElement(id); els[id].page = pg; }
    return els[id];
  };
  const swatches = PRESETS.map((p, i) => { const b = new HTMLButtonElement("sw" + i, "button"); b.dataset.i = String(i); b.page = pg; return b; });
  const body = new FakeElement("body");
  if (opts.light) body.classList.add("vscode-light");
  const docOn = {}, winOn = {};
  let observer = null;
  const document = {
    body,
    getElementById: el,
    querySelectorAll: (q) => (q === ".swatch" ? swatches : []),
    addEventListener: (t, f) => { (docOn[t] = docOn[t] || []).push(f); },
  };
  const window = {
    document,
    // عبر JSON كما يعبر ‏postMessage — وكائناتُ عالَم ‏vm لا تطابق نماذجَ هذا العالَم في ‏deepStrictEqual.
    acquireVsCodeApi: () => ({ postMessage: (m) => pg.posted.push(JSON.parse(JSON.stringify(m))) }),
    setTimeout: (f) => { pg.timers.push(f); return pg.timers.length; },
    clearTimeout: (n) => { if (n) pg.timers[n - 1] = null; },
    addEventListener: (t, f) => { (winOn[t] = winOn[t] || []).push(f); },
    // يُستدعى المراقبُ لتبديل السمة إن رُبط بصنف ‏body وحدَه — كما في المتصفّح.
    MutationObserver: class { constructor(f) { this.f = f; }
      observe(t, o) { if (t === body && o && o.attributes && (o.attributeFilter || []).includes("class")) observer = this.f; } },
    HTMLButtonElement,
    Math, JSON, String, Number, Object, Array, Set, Promise, parseInt, isNaN,
  };
  if (opts.dropper) window.EyeDropper = class { async open() { return { sRGBHex: opts.dropper }; } };
  window.window = window;
  vm.createContext(window);
  vm.runInContext(script, window);
  return {
    $: el, swatches, body, pg,
    // المؤقّتات تُفرَغ يدويًّا: المعاينةُ بعد ‎150ms‎ في الصفحة الحقيقيّة.
    flush() { const t = pg.timers; pg.timers = []; t.forEach((f) => f && f()); return pg.posted.at(-1); },
    key(target, key, extra = {}) { const e = target.fire("keydown", { key, ...extra }); (docOn.keydown || []).forEach((f) => f(e)); },
    docKey(key, target = el("area")) { const e = { key, target, preventDefault() {} }; (docOn.keydown || []).forEach((f) => f(e)); },
    // ردُّ الامتداد يحمل المظهرَ الذي قاس به: ما لم يذكره الاختبارُ فالافتراضيّ (مظهرُ الصفحة بلا ‏START.look).
    reply(m) { const d = "look" in m ? m : { ...m, look: { frosted: true, opacity: 80, glow: 100 } }; (winOn.message || []).forEach((f) => f({ data: d })); },
    themeChange(light) { body.classList.toggle("vscode-light", light); if (observer) observer(); },
  };
}
const lapis = PRESETS.find((p) => p.id === "lapis");
const LOOK = { frosted: true, opacity: 80, glow: 100 };

test("[AC-02] الصفحة: القياسُ الأوّلُ بلا تطبيق، وما بعده يُطبَّق", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: LOOK, apply: false });
  assert.strictEqual(p.$("hex").value, "#5B95E5");
  p.key(p.$("area"), "ArrowUp");
  assert.strictEqual(p.flush().apply, true);
});

test("[AC-02] الصفحة: الأسهمُ بإحداثيّاتٍ فيزيائيّة وتحويلُ HSV — قيمٌ حرفيّة، وتغييرٌ بعد اللون الجاهز يجعله مخصَّصًا", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  // ‏#5B95E5: ‏H≈215°، ‏S≈0.603، ‏V≈0.898. ‏→ (‏+1%‏ تشبّعًا) ‏#5994E5؛ ‏↑ (‏+1%‏ إضاءةً) ‏#5C97E8.
  p.key(p.$("area"), "ArrowRight");
  assert.deepStrictEqual(p.flush(), { type: "preview", hex: "#5994E5", look: LOOK, apply: true }, "اللونُ الجاهزُ صار مخصَّصًا");
  assert.strictEqual(p.$("hex").value, "#5994E5");
  assert.strictEqual(p.swatches.find((b) => b.getAttribute("aria-checked") === "true"), undefined);
  p.key(p.$("area"), "ArrowLeft");
  p.key(p.$("area"), "ArrowUp");
  assert.strictEqual(p.flush().hex, "#5C97E8");
  // الشريط: ‏Shift+→ ‏+36°‏ (‏10%‏).
  p.key(p.$("hue"), "ArrowRight", { shiftKey: true });
  assert.strictEqual(p.flush().hex, "#755CE8");
  assert.strictEqual(p.$("hue").getAttribute("aria-valuetext"), "نيليّ، 251°");
});

test("[AC-02] الصفحة: السحبُ بالزرّ الأيسر وحده، وينتهي بضياع الالتقاط", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  const area = p.$("area");
  area.fire("pointerdown", { button: 2, clientX: 0, clientY: 0, pointerId: 1 });
  assert.strictEqual(p.$("hex").value, "#5B95E5", "النقرُ الأيمن لا يسحب");
  area.fire("pointerdown", { button: 0, clientX: 100, clientY: 0, pointerId: 1 });
  assert.strictEqual(p.$("hex").value, "#006BFF", "أقصى التشبّع والإضاءة بدرجة اللازورديّ (‎≈214.7°‎)");
  area.fire("lostpointercapture");
  area.fire("pointermove", { clientX: 0, clientY: 100 });
  assert.strictEqual(p.$("hex").value, "#006BFF", "التحويمُ بعد ضياع الالتقاط لا يغيّر اللون");
});

test("[AC-02] الصفحة: اللونُ الجاهزُ بقيمة السمة المفتوحة، والأسهمُ بينها، وتبديلُ السمة يعيد تلوينها بلا كتابة", () => {
  const p = page({ hex: "#3770B8", preset: "lapis" }, { light: true });
  p.flush();
  assert.strictEqual(p.swatches[2].style.backgroundColor, lapis.light);
  assert.strictEqual(p.swatches[2].tabIndex, 0, "‏Tab إلى المختار وحدَه");
  assert.strictEqual(p.swatches[0].tabIndex, -1);
  p.swatches[2].fire("keydown", { key: "ArrowLeft" }); // في اليمينيّ: الأيسرُ للتالي
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "amethyst", look: LOOK, apply: true });
  assert.strictEqual(p.$("hex").value, "#795EBD");
  p.themeChange(false);
  assert.strictEqual(p.swatches[2].style.backgroundColor, lapis.dark);
  assert.strictEqual(p.$("hex").value, "#9E84DB", "المختارُ بقيمة الداكنة");
  assert.strictEqual(p.pg.timers.filter(Boolean).length, 0, "تبديلُ السمة لا يرسل معاينة");
});

test("[AC-02] الصفحة: الكودُ — ناقصٌ محايد، وحرفٌ غريبٌ خطأ، و‏#RGB يُوسَّع، وردٌّ متأخّرٌ لا يُفعِّل «اعتماد»", () => {
  const p = page({ hex: "#3A7BD5", preset: null });
  p.flush();
  p.reply({ type: "fit", hex: "#3A7BD5", fit: { dark: "#3A7BD5", light: "#3A7BD5" } });
  assert.strictEqual(p.$("accept").disabled, false);
  const hex = p.$("hex");
  hex.value = "#3A7B"; hex.fire("input");
  assert.strictEqual(p.$("note").className, "note", "ناقصٌ وهو يُكتب: لا خطأ");
  assert.strictEqual(p.$("accept").disabled, true);
  assert.strictEqual(p.pg.timers.filter(Boolean).length, 0, "ولا معاينة");
  // ردٌّ متأخّرٌ للّون السابق يصل والكودُ ناقص: لا يُفعِّل «اعتماد» ولا يمحو الحالة.
  p.reply({ type: "fit", hex: "#3A7BD5", fit: { dark: "#3A7BD5", light: "#3A7BD5" } });
  assert.strictEqual(p.$("accept").disabled, true);
  p.docKey("Enter");
  assert.ok(!p.pg.posted.some((m) => m.type === "accept"), "‏Enter والكودُ ناقص لا يعتمد اللونَ السابق");
  hex.value = "#3A7Bz"; hex.fire("input");
  assert.strictEqual(p.$("note").className, "note bad");
  hex.value = "f80"; hex.fire("input"); hex.fire("change");
  assert.strictEqual(hex.value, "#FF8800");
  assert.deepStrictEqual(p.flush(), { type: "preview", hex: "#FF8800", look: LOOK, apply: true });
});

test("[AC-02] الصفحة: لا يُعرَض إلّا ردُّ ما هو معروض، والملاحظةُ تقول أيَّ السمتين عُدِّل وإلى أين", () => {
  const p = page({ hex: "#FF0000", preset: null });
  p.flush();
  p.reply({ type: "fit", hex: "#000001", fit: { dark: "#111111", light: "#222222" } });
  p.reply({ type: "fit", id: "lapis", fit: { dark: "#5B95E5", light: "#3770B8" } });
  p.reply({ type: "other", hex: "#FF0000", fit: null });
  assert.strictEqual(p.$("darkHex").textContent, "", "ردٌّ قديمٌ أو لغيره عُرض");
  p.reply({ type: "fit", hex: "#FF0000", fit: { dark: "#FC5454", light: "#B0534F" } });
  assert.strictEqual(p.$("darkHex").textContent, "#FC5454");
  assert.strictEqual(p.$("lightHex").textContent, "#B0534F");
  assert.strictEqual(p.$("darkNow").textContent, "(الحاليّة)");
  assert.strictEqual(p.$("note").textContent, "عُدِّل في الداكنة (أفتح) وفي الفاتحة (أغمق) كي يبقى النصُّ فوقه مقروءًا.");
  assert.strictEqual(p.$("now").style.background, "linear-gradient(#FF0000 50%, #FC5454 50%)", "المربّعُ: ما اخترتَه وما سيظهر");
  const q = page({ hex: "#9E84DB", preset: null });
  q.flush();
  q.reply({ type: "fit", hex: "#9E84DB", fit: { dark: "#9E84DB", light: "#7663A4" } });
  assert.strictEqual(q.$("note").textContent, "عُدِّل في الفاتحة (أغمق) كي يبقى النصُّ فوقه مقروءًا.");
  q.reply({ type: "fit", hex: "#9E84DB", fit: { dark: "#9E84DB", light: "#9E84DB" } });
  assert.strictEqual(q.$("note").textContent, "يظهر كما اخترتَه في السمتين.");
  q.reply({ type: "fit", hex: "#9E84DB", fit: null });
  assert.strictEqual(q.$("accept").disabled, true);
  assert.strictEqual(q.$("note").className, "note bad");
  q.docKey("Enter");
  assert.ok(!q.pg.posted.some((m) => m.type === "accept"), "لونٌ لا يُقرأ لا يُعتمَد");
});

test("[AC-02] الصفحة: ‏Enter يعتمد إلّا على زرّ، و‏Escape يلغي، والاعتمادُ يرسل المعرّفَ أو الكود", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  p.reply({ type: "fit", id: "lapis", fit: { dark: "#5B95E5", light: "#3770B8" } });
  p.docKey("Enter", p.$("cancel"));
  assert.ok(!p.pg.posted.some((m) => m.type === "accept"), "‏Enter على «إلغاء» اعتمد");
  p.docKey("Enter");
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", id: "lapis", look: LOOK });
  p.key(p.$("area"), "ArrowDown");
  const m = p.flush();
  p.reply({ type: "fit", hex: m.hex, fit: { dark: m.hex, light: m.hex } });
  p.$("accept").click();
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", hex: m.hex, look: LOOK });
  p.docKey("Escape");
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "cancel" });
});

test("[AC-02] الصفحة: القطّارةُ والتلميحُ يتبعان دعمَ المضيف", async () => {
  const no = page({ hex: "#5B95E5", preset: "lapis" });
  assert.strictEqual(no.$("drop").hidden, true);
  assert.notStrictEqual(no.$("hint").textContent, P.COPY.hint);
  const yes = page({ hex: "#5B95E5", preset: "lapis" }, { dropper: "#12ab34" });
  yes.flush();
  assert.strictEqual(yes.$("drop").hidden, false);
  assert.strictEqual(yes.$("hint").textContent, P.COPY.hint);
  yes.$("drop").click();
  await new Promise((r) => setTimeout(r, 0));
  assert.deepStrictEqual(yes.flush(), { type: "preview", hex: "#12AB34", look: LOOK, apply: true });
});

test("[AC-02] الصفحة: المربّعُ يُعلن قيمتيه لقارئ الشاشة", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  assert.strictEqual(p.$("area").getAttribute("aria-valuenow"), "60");
  assert.strictEqual(p.$("area").getAttribute("aria-valuetext"), "التشبّع 60٪، الإضاءة 90٪ — #5B95E5");
});

// ── ‏[AC-03/04] المظهر ──
const slide = (p, id, v) => { p.$(id).value = String(v); p.$(id).fire("input"); };

test("[AC-03/04] الصفحة: تبدأ بالمظهر المكتوب، والشفافيّةُ تُعرَض كما تُرى (‏135 − الكثافة)", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", look: { frosted: true, opacity: 60, glow: 40 } });
  assert.strictEqual(p.$("glow").value, "40");
  assert.strictEqual(p.$("clarity").value, "75", "كثافةُ ‏60 شفافيّةُ ‏75");
  assert.strictEqual(p.$("glowOut").textContent, "40٪");
  assert.strictEqual(p.$("clarityOut").textContent, "75٪");
  assert.strictEqual(p.$("clarity").getAttribute("aria-valuetext"), "75٪");
  assert.strictEqual(p.$("lookGlass").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.$("glow").disabled, false);
  // القياسُ الأوّلُ يحمل المظهرَ كما بدأ — بلا تطبيق.
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: { frosted: true, opacity: 60, glow: 40 }, apply: false });
});

test("[AC-03/04] الصفحة: المنزلقان يرسلان المظهرَ ويُبقيان اللونَ الجاهز، و«مُصمَت» يُطفئهما", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  slide(p, "clarity", 85);
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: { frosted: true, opacity: 50, glow: 100 }, apply: true },
    "الشفافيّةُ ‏85 كثافةُ ‏50، واللونُ الجاهزُ باقٍ");
  slide(p, "glow", 30);
  assert.deepStrictEqual(p.flush().look, { frosted: true, opacity: 50, glow: 30 });
  p.$("lookSolid").click();
  assert.deepStrictEqual(p.flush().look, { frosted: false, opacity: 50, glow: 30 }, "المنزلقان محفوظان لمن يعود إلى الزجاج");
  assert.strictEqual(p.$("glow").disabled, true);
  assert.strictEqual(p.$("clarity").disabled, true);
  assert.strictEqual(p.$("lookSolid").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.$("lookNote").textContent, P.COPY.solidHint);
  // مجموعةُ اختيار: ‏Tab واحدةٌ إليها، والأسهمُ تبدّل وتنقل التركيز.
  assert.strictEqual(p.$("lookSolid").tabIndex, 0);
  assert.strictEqual(p.$("lookGlass").tabIndex, -1);
  p.key(p.$("lookSolid"), "ArrowLeft");
  assert.strictEqual(p.$("lookGlass").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.pg.active, p.$("lookGlass"));
  assert.strictEqual(p.flush().look.frosted, true);
  // ‏Enter على زرّ المظهر يضغطه هو ولا يعتمد.
  p.docKey("Enter", p.$("lookGlass"));
  assert.ok(!p.pg.posted.some((m) => m.type === "accept"));
});

test("[AC-03/04] الصفحة: ردٌّ بمظهرٍ قديمٍ لا يُعرَض، وما خُفِّف من التوهّج يُقال لكلّ سمة — الحاليّةُ أوّلًا", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  slide(p, "clarity", 85);
  const m = p.flush();
  p.reply({ type: "fit", id: "lapis", look: { frosted: true, opacity: 80, glow: 100 }, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 100, light: 100 } });
  assert.strictEqual(p.$("darkHex").textContent, "", "ردٌّ بمظهرٍ قديمٍ عُرض");
  p.reply({ type: "fit", id: "lapis", look: m.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 74, light: 64 } });
  assert.strictEqual(p.$("darkHex").textContent, "#5B95E5");
  assert.strictEqual(p.$("lookNote").textContent, "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: في الداكنة 74٪، في الفاتحة 64٪.");
  // القوّةُ حدٌّ أعلى: يقوله المنزلقُ لقارئ الشاشة حين يُخفَّف في السمة الحاليّة.
  assert.strictEqual(p.$("glow").getAttribute("aria-valuetext"), "100٪ حدًّا أعلى");
  // في الفاتحة تُذكر أوّلًا، وما لم يُخفَّف لا يُذكر.
  p.themeChange(true);
  assert.strictEqual(p.$("lookNote").textContent, "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: في الفاتحة 64٪، في الداكنة 74٪.");
  // تحريكُ المنزلق لا يمسّ الملاحظةَ الحيّة (لا تُعاد قراءتُها مع كلّ خطوة) — يغيّرها الردُّ إن تغيّر نصُّها.
  slide(p, "glow", 70);
  assert.strictEqual(p.$("lookNote").textContent, "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: في الفاتحة 64٪، في الداكنة 74٪.");
  const n = p.flush();
  p.reply({ type: "fit", id: "lapis", look: n.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 70, light: 64 } });
  assert.strictEqual(p.$("lookNote").textContent, "يُخفَّف التوهّجُ ليبقى النصُّ مقروءًا: في الفاتحة 64٪.");
  p.reply({ type: "fit", id: "lapis", look: n.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 70, light: 70 } });
  assert.strictEqual(p.$("lookNote").textContent, "");
  assert.strictEqual(p.$("glow").getAttribute("aria-valuetext"), "70٪");
  // والاعتمادُ يحمل المظهرَ المعروض.
  p.$("accept").click();
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", id: "lapis", look: { frosted: true, opacity: 50, glow: 70 } });
});

test("[AC-03/04] الصفحة: تبدأ مُصمَتةً إن كان الإعدادُ كذلك، وردٌّ يصل لا يمحو تلميحَها", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", look: { frosted: false, opacity: 80, glow: 100 } });
  assert.strictEqual(p.$("lookSolid").getAttribute("aria-checked"), "true", "تبدأ بالزجاج والإعدادُ مُصمَت");
  assert.strictEqual(p.$("glow").disabled, true);
  assert.strictEqual(p.$("clarity").disabled, true);
  assert.strictEqual(p.$("lookNote").textContent, P.COPY.solidHint);
  const m = p.flush();
  assert.strictEqual(m.look.frosted, false);
  p.reply({ type: "fit", id: "lapis", look: m.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: null });
  assert.strictEqual(p.$("lookNote").textContent, P.COPY.solidHint, "ردٌّ محا تلميحَ المُصمَت");
});

test("[AC-03/04] الصفحة: مجموعةُ المظهر بالأسهم وHome وEnd وحدها، والخيارُ المختارُ لا يُرسل شيئًا", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", look: { frosted: true, opacity: 60, glow: 40 } });
  assert.strictEqual(p.$("glow").getAttribute("aria-valuetext"), "40٪");
  p.flush();
  for (const key of ["Tab", "Enter", " ", "a"]) {
    p.key(p.$("lookGlass"), key);
    assert.strictEqual(p.$("lookGlass").getAttribute("aria-checked"), "true", `مفتاحٌ غيرُ الأسهم بدّل المظهر: ${JSON.stringify(key)}`);
  }
  const sent = p.pg.posted.length;
  p.$("lookGlass").click();
  p.flush();
  assert.strictEqual(p.pg.posted.length, sent, "الخيارُ المختارُ أرسل معاينة");
  p.key(p.$("lookGlass"), "End");
  assert.strictEqual(p.$("lookSolid").getAttribute("aria-checked"), "true");
  p.key(p.$("lookSolid"), "Home");
  assert.strictEqual(p.$("lookGlass").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.pg.active, p.$("lookGlass"));
});

test("[AC-03/04] الصفحة: «الافتراضيّ» يظهر حين يختلف المظهرُ ويعيده معاينةً، وتحريكُ المنزلق لا يمسّ كودًا يُكتب", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis" });
  p.flush();
  assert.strictEqual(p.$("lookReset").hidden, true, "يظهر والمظهرُ افتراضيّ");
  slide(p, "glow", 30);
  p.$("lookSolid").click();
  assert.strictEqual(p.$("lookReset").hidden, false);
  p.flush();
  p.$("lookReset").click();
  assert.deepStrictEqual(p.flush().look, { frosted: true, opacity: 80, glow: 100 });
  assert.strictEqual(p.$("lookReset").hidden, true);
  // كودٌ لم يكتمل يبقى كما كُتب، والمعاينةُ باللون الصالح الأخير.
  p.$("hex").value = "#12"; p.$("hex").fire("input");
  slide(p, "clarity", 60);
  assert.strictEqual(p.$("hex").value, "#12", "المنزلقُ كتب فوق كودٍ يُكتب");
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: { frosted: true, opacity: 75, glow: 100 }, apply: true });
});

test("[AC-03/04] الصفحة: ما يضبطه إعدادُ مساحة العمل يُطفأ ويُقال، والزجاجُ الذي لا يُرسَم يُقال، ورابطُ النافذة بطلبه", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", locked: ["opacity"], glassOff: true, look: { frosted: true, opacity: 60, glow: 100 } });
  assert.strictEqual(p.$("clarity").disabled, true);
  assert.strictEqual(p.$("glow").disabled, false);
  assert.strictEqual(p.$("lookInfo").textContent, "يضبطه إعدادُ مساحة العمل — غيّره هناك: شفافيّةُ البطاقات. " + P.COPY.unavailable);
  // «الافتراضيّ» لا يمسّ المقفَل: الكثافةُ ‏60 كما هي.
  slide(p, "glow", 20);
  p.flush();
  p.$("lookReset").click();
  assert.deepStrictEqual(p.flush().look, { frosted: true, opacity: 60, glow: 100 });
  assert.strictEqual(p.$("lookReset").hidden, true, "المقفَلُ وحده يُظهر «الافتراضيّ»");
  assert.strictEqual(p.$("windowLink").hidden, true, "رابطُ النافذة بلا طلب");
  const w = page({ hex: "#5B95E5", preset: "lapis", windowLink: true });
  assert.strictEqual(w.$("windowLink").hidden, false);
  assert.strictEqual(w.$("lookInfo").textContent, "");
  w.$("windowLink").click();
  assert.deepStrictEqual(w.pg.posted.at(-1), { type: "windowSetting" });
});

// ── [9b] لونُ المحرّر في الصفحة ──
const TE = { dark: A.THEMES.dark.editor, light: A.THEMES.light.editor };
// ‏[THM-01b] جملةُ ما يتبع المحرّر: باسم السمة حين يُطبَّق محرّرٌ مخصَّصٌ في السمتين.
// ‏[THM-01c-3] وجملةُ الشريطين بعد جملتَي المجموعتين، بلا اسم سمة: ليست الأولى.
const BANDS_ON = P.COPY.edBands;
const follow = (theme) => P.COPY.edFollow.replace("{where}", theme ? P.COPY.inTheme.replace("{theme}", theme) : "") + " " + BANDS_ON;
const NOLEFT = { sel: [], find: [], keys: [] };
// ما تُرك من المجموعتين: بكلّ ما كتبه منها، وتحديدُ الطرفيّة مع التحديد ما لم تقله جملةُ الطرفيّة (مراجعةُ التجربة).
const list = (ks) => ks.map((x) => "\u200e" + x + "\u200e").join("، ");
const selLeft = (ks, term = true) => P.COPY.edSelLeft.replace("{term}", term ? P.COPY.edSelTerm : "").replace("{keys}", list(ks));
const findLeft = (ks) => P.COPY.edFindLeft.replace("{keys}", list(ks));
// ‏[T13] والمجموعتان متروكتان معًا: جملةٌ واحدةٌ بمفاتيح التحديد ثمّ البحث.
const selFindLeft = (ks, term = true) => P.COPY.edSelFindLeft.replace("{where}", "").replace("{term}", term ? P.COPY.edSelTerm : "").replace("{keys}", list(ks));
// جملةُ الطرفيّة: الخلفيّةُ وتحديدُها (‏"both")، أو بشرط حذف ما كتبه من التحديد أيضًا (‏"sel")، أو الخلفيّةُ وحدها (‏"bg").
const TERM_FOLLOW = { both: "edTermFollowBoth", sel: "edTermFollowSel", bg: "edTermFollowBg" };
const termLeft = (kind, mode = "both") => P.COPY[kind].replace("{follow}", P.COPY[TERM_FOLLOW[mode]]);
const ED0 = (o = {}) => ({ dark: "", light: "", from: { dark: "", light: "" }, themeEditor: TE, fit: { dark: "", light: "" }, blocked: { dark: "", light: "" }, themeOff: false, ...o });

test("[T1173] الصفحة: بناءٌ بلا زجاج لا يعرض قسمَ «المظهر» ولا يذكره، على التطبيق وبعد الرجوع من المحرّر", () => {
  const start = { hex: "#5B95E5", preset: "lapis", accBlocked: ["focusBorder"] };
  const p = page({ ...start, noGlass: true });
  assert.strictEqual(p.$("lookBox").hidden, true, "قسمُ «المظهر» ظاهر");
  assert.ok(p.$("accInfo").textContent && !p.$("accInfo").textContent.includes("التوهّج"), "يذكر منزلقًا لا يظهر");
  p.$("tgtEditor").click();
  p.$("tgtAccent").click();
  assert.strictEqual(p.$("lookBox").hidden, true, "الرجوعُ من المحرّر أظهره");
  const temp = (s) => /<p class="temp">([^<]*)<\/p>/.exec(P.buildPickerHtml(s, PRESETS))[1];
  assert.ok(!temp({ ...start, noGlass: true }).includes("المظهر"), "يَعِد بإعادة مظهرٍ لا يُضبط");
  // والتلميحُ بقطّارةٍ وبلاها، في الصفحة قبل نصّها وبعده.
  const hints = (s) => [/<p id="hint" class="hint">([^<]*)<\/p>/.exec(P.buildPickerHtml(s, PRESETS))[1],
    ...[{}, { dropper: "#000000" }].map((o) => page(s, o).$("hint").textContent)];
  for (const h of hints({ ...start, noGlass: true })) assert.ok(h && !h.includes("زجاج"), `التلميحُ يَعِد بزجاج: ${h}`);
  assert.ok(hints(start).every((h) => h.includes("زجاج")));
  // والبناءُ بزجاجٍ كما كان.
  const g = page(start);
  assert.strictEqual(g.$("lookBox").hidden, false);
  assert.ok(g.$("accInfo").textContent.includes("التوهّج"));
  assert.ok(temp(start).includes("المظهر"));
});

test("[9b] الصفحة: الانتقالُ إلى المحرّر لا يكتب، ويُخفي الجاهزةَ والمظهر، والأدواتُ تضبط محرّرَ السمة — ولونُ التطبيق محفوظ", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  p.flush();
  const n = p.pg.posted.length;
  p.$("tgtEditor").click();
  assert.strictEqual(p.flush(), p.pg.posted[n - 1], "الانتقالُ أرسل رسالة");
  assert.deepStrictEqual([p.$("presetsBox").hidden, p.$("lookBox").hidden, p.$("edBox").hidden], [true, true, false]);
  assert.strictEqual(p.$("edInfo").hidden, true, "ملاحظةٌ فارغةٌ ظاهرة");
  assert.strictEqual(p.$("title").textContent, P.COPY.titleEditor);
  assert.strictEqual(p.$("tgtEditor").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.$("hex").value, TE.dark, "لا يبدأ من محرّر السمة");
  p.$("hex").value = "#202838"; p.$("hex").fire("input");
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: LOOK, editor: { dark: "#202838", light: "" }, apply: true },
    "لونُ التطبيق لم يبقَ أو المحرّرُ لم يُرسَل");
  p.$("tgtAccent").click();
  assert.strictEqual(p.$("hex").value, "#5B95E5", "لم يعد لونُ التطبيق");
  assert.strictEqual(p.swatches.find((b) => b.getAttribute("aria-checked") === "true").dataset.i, String(PRESETS.indexOf(lapis)));
  assert.deepStrictEqual([p.$("presetsBox").hidden, p.$("lookBox").hidden, p.$("edBox").hidden], [false, false, true]);
});

test("[9b] الصفحة: السمتان — لكلٍّ لونُها، و«لونُ السمة» يُفرغ المختارةَ وحدها", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0({ dark: "#202838", light: "#F4F0E0" }), target: "editor" });
  assert.strictEqual(p.$("hex").value, "#202838", "لا يبدأ من لون الداكنة");
  assert.strictEqual(p.$("edReset").getAttribute("aria-disabled"), "false");
  p.$("edLight").click();
  assert.strictEqual(p.$("hex").value, "#F4F0E0");
  assert.strictEqual(p.$("edLight").getAttribute("aria-checked"), "true");
  p.$("edReset").click();
  assert.deepStrictEqual(p.flush().editor, { dark: "#202838", light: "" }, "«لونُ السمة» لم يُفرغ الفاتحةَ وحدها");
  assert.strictEqual(p.$("hex").value, TE.light, "الأدواتُ لا تُري محرّرَ السمة");
  assert.strictEqual(p.$("edReset").getAttribute("aria-disabled"), "true", "«لونُ السمة» يعمل وهو لونُها");
  assert.strictEqual(p.$("edReset").getAttribute("aria-label"), P.COPY.resetFor.replace("{theme}", P.COPY.themeLight));
  // ولونٌ يُختار بعده يُعيد «لونُ السمة» متاحًا — كان يبقى معطَّلًا حتّى تُبدَّل السمة (مراجعةُ الشيفرة).
  p.key(p.$("area"), "ArrowUp");
  assert.strictEqual(p.$("edReset").getAttribute("aria-disabled"), "false", "«لونُ السمة» بقي معطَّلًا بعد اختيار لون");
  // والأسهم: ‏Home للأولى، وأيُّ سهمٍ ينقل بين الاثنتين.
  p.key(p.$("edLight"), "Home");
  assert.strictEqual(p.$("edDark").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.pg.active, p.$("edDark"));
  p.key(p.$("edDark"), "ArrowLeft");
  assert.strictEqual(p.$("edLight").getAttribute("aria-checked"), "true");
});

test("[9b] الصفحة: تبدأ على السمة الحاليّة، والقياسُ الأوّلُ بلا تطبيقٍ ولا لونِ محرّر", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0({ light: "#F4F0E0" }), target: "editor" }, { light: true });
  assert.strictEqual(p.$("edLight").getAttribute("aria-checked"), "true");
  assert.strictEqual(p.$("hex").value, "#F4F0E0");
  assert.deepStrictEqual(p.flush(), { type: "preset", id: "lapis", look: LOOK, apply: false }, "أُرسل لونُ المحرّر ولم يُغيَّر");
});

test("[9b] الصفحة: النتيجةُ لكلّ سمة — ما يُرسَم أو «لونُ السمة»، و«من الإعداد القديم» حتّى يُغيَّر، وأيُّها عُدِّل", () => {
  const fitD = A.fitEditor("#3A7BD5", A.THEMES.dark);
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor",
    editor: ED0({ dark: "#3A7BD5", from: { dark: "legacy", light: "" }, fit: { dark: fitD, light: "" } }) });
  assert.deepStrictEqual([p.$("darkHex").textContent, p.$("darkTag").textContent], [fitD, P.COPY.fromLegacy]);
  assert.deepStrictEqual([p.$("lightHex").textContent, p.$("lightTag").textContent], ["", P.COPY.themeColor], "العبارةُ في خانة الكود");
  assert.strictEqual(p.$("lightChip").style.backgroundColor, TE.light);
  p.$("hex").value = "#3A7BD6"; p.$("hex").fire("input");
  const m = p.flush();
  const f2 = A.fitEditor("#3A7BD6", A.THEMES.dark);
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, editor: m.editor, edFit: { dark: f2, light: "" } });
  assert.strictEqual(p.$("darkHex").textContent, f2);
  assert.strictEqual(p.$("darkTag").textContent, "", "بقي «من الإعداد القديم» بعد تغييره");
  assert.strictEqual(p.$("note").textContent, P.COPY.edAdjusted.replace("{where}", P.COPY.dark + " (" + P.COPY.darker + ")") + " " + follow());
  // والسمةُ الأخرى التي لم تُمسّ: كُتبت صريحةً ومُحي القديم — فلا «من الإعداد القديم» فيها أيضًا (مراجعةُ الشيفرة).
  // وردٌّ بلونِ محرّرٍ غيرِ المعروض لا يُعرَض.
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, editor: { dark: "#000000", light: "" }, edFit: { dark: "#000000", light: "" } });
  assert.strictEqual(p.$("darkHex").textContent, f2, "عُرض ردٌّ قديم");
});

test("[9b] الصفحة: ما يمنع لونَ المحرّر يُقال باسم مفتاحه وسمته، والسمةُ التي لا يظهر فيها", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor",
    editor: ED0({ light: "#EEF3E8", fit: { dark: "", light: "#EEF3E8" }, blocked: { dark: "", light: "editor.foreground" } }) });
  assert.strictEqual(p.$("edInfo").textContent, P.COPY.edBlocked.replace("{theme}", P.COPY.themeLight).replace("{key}", "editor.foreground"));
  assert.strictEqual(p.$("edInfo").hidden, false);
  // والسمةُ الممنوعةُ تقول «لا يُطبَّق» في النتيجة لا لونًا لن يُرسَم (مراجعةُ التجربة).
  assert.deepStrictEqual([p.$("lightHex").textContent, p.$("lightTag").textContent], ["", P.COPY.notApplied], "السمةُ الممنوعةُ تعرض لونًا");
  // ولا «عُدِّل» ولا «كما اخترتَه» عن سمةٍ لا يُطبَّق فيها (مراجعتا الشيفرة والاختبارات).
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "", light: "#D0D8C8" } });
  assert.strictEqual(p.$("note").textContent, "", "ملاحظةٌ عن سمةٍ ممنوعة");
  // ومفتاحٌ واحدٌ يمنع السمتين يُقال مرّةً.
  const b = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ blocked: { dark: "editor.background", light: "editor.background" } }) });
  assert.strictEqual(b.$("edInfo").textContent, P.COPY.edBlocked.replace("{theme}", P.COPY.bothThemes).replace("{key}", "editor.background"));
  // وسمةٌ ليست لمحراب: يُقال، والتلميحُ لا يَعِد بمعاينةٍ حيّة.
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ themeOff: true }) });
  assert.strictEqual(q.$("edInfo").textContent, P.COPY.edThemeOff);
  assert.strictEqual(q.$("hint").textContent, P.COPY.hintEditorNoDropper, "التلميحُ يَعِد بمعاينةٍ في سمةٍ لا يظهر فيها");
  // وعلى لون التطبيق لا تظهر.
  q.$("tgtAccent").click();
  assert.strictEqual(q.$("edInfo").hidden, true, "ما يمنع المحرّرَ ظاهرٌ على لون التطبيق");
});

test("[9b] الصفحة: الامتدادُ ينقلها إلى المحرّر (أمرُه والأداةُ مفتوحة)، والاعتمادُ يحمل لونَه بعد تغييره", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  p.flush();
  p.reply({ type: "target", target: "editor" });
  assert.strictEqual(p.$("edBox").hidden, false, "لم ينتقل إلى المحرّر");
  p.docKey("Enter");
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", id: "lapis", look: LOOK }, "اعتمادٌ بلا تغييرٍ حمل المحرّر");
  p.key(p.$("area"), "ArrowUp");
  const ed = p.flush().editor;
  p.docKey("Enter");
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", id: "lapis", look: LOOK, editor: ed });
});


test("[9b] الصفحة: لونُ تطبيقٍ مخصَّصٌ يبقى في الرسالة والاعتماد والمحرّرُ يُضبط — كان يُرسَل بلا كود فيُسقطه الامتداد", () => {
  const p = page({ hex: "#123456", preset: null, editor: ED0() });
  p.flush();
  p.$("tgtEditor").click();
  p.$("hex").value = "#202838"; p.$("hex").fire("input");
  const m = p.flush();
  assert.deepStrictEqual(m, { type: "preview", hex: "#123456", look: LOOK, editor: { dark: "#202838", light: "" }, apply: true }, "لونُ التطبيق المخصَّصُ ضاع");
  p.reply({ type: "fit", hex: "#123456", fit: { dark: "#123456", light: "#123456" }, editor: m.editor, edFit: { dark: "#202838", light: "" } });
  assert.strictEqual(p.$("darkHex").textContent, "#202838", "ردُّ اللون المخصَّص رُفض");
  p.docKey("Enter");
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", hex: "#123456", look: LOOK, editor: m.editor }, "اعتمادٌ بلا كودِ التطبيق");
  p.$("tgtAccent").click();
  assert.strictEqual(p.$("hex").value, "#123456");
});

test("[9b] الصفحة: الانتقالُ لا يرسل شيئًا في الاتّجاهين، والتلميحُ والعنوانُ لكلّ هدف", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  p.flush();
  const n = p.pg.posted.length;
  p.$("tgtEditor").click();
  assert.strictEqual(p.$("hint").textContent, P.COPY.hintEditorNoDropper + " " + P.COPY.hintEditorLive, "تلميحُ المحرّر");
  p.$("tgtAccent").click();
  p.flush();
  assert.strictEqual(p.pg.posted.length, n, "الانتقالُ أرسل رسالة");
  assert.strictEqual(p.$("hint").textContent, P.COPY.hintNoDropper, "تلميحُ التطبيق لم يعد");
  assert.strictEqual(p.$("title").textContent, P.COPY.title);
});

test("[9b] الصفحة: مجموعةُ الهدف بالأسهم وHome وEnd، و‏tabIndex يتبع المختار في المجموعتين", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  p.key(p.$("tgtAccent"), "End");
  assert.strictEqual(p.$("edBox").hidden, false, "‏End لم ينقل إلى المحرّر");
  assert.strictEqual(p.pg.active, p.$("tgtEditor"));
  assert.deepStrictEqual([p.$("tgtAccent").tabIndex, p.$("tgtEditor").tabIndex], [-1, 0], "‏tabIndex لا يتبع الهدف");
  assert.deepStrictEqual([p.$("edDark").tabIndex, p.$("edLight").tabIndex], [0, -1], "‏tabIndex لا يتبع السمة");
  p.key(p.$("edDark"), "End");
  assert.deepStrictEqual([p.$("edDark").tabIndex, p.$("edLight").tabIndex], [-1, 0], "‏End لم ينقل إلى الفاتحة");
  p.key(p.$("tgtEditor"), "ArrowRight");
  assert.strictEqual(p.$("lookBox").hidden, false, "السهمُ لم يُعِد إلى التطبيق");
});

test("[9b] الصفحة: تبديلُ السمة والأدواتُ على المحرّر لا يكتب فوق لونه، و«(الحاليّة)» تتبعها", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#202838" }) });
  p.flush();
  p.themeChange(true);
  assert.strictEqual(p.$("hex").value, "#202838", "تبديلُ السمة كتب لونَ التطبيق في أدوات المحرّر");
  assert.deepStrictEqual([p.$("lightNow").textContent, p.$("darkNow").textContent], [P.COPY.currentTheme, ""], "«(الحاليّة)» لم تتبع السمة");
  p.themeChange(false);
  assert.strictEqual(p.$("hex").value, "#202838");
  assert.deepStrictEqual([p.$("lightNow").textContent, p.$("darkNow").textContent], ["", P.COPY.currentTheme]);
  assert.strictEqual(p.pg.timers.filter(Boolean).length, 0, "تبديلُ السمة أرسل رسالة");
});

test("[9b] الصفحة: كودٌ تالفٌ ثمّ تبديلُ الهدف أو السمة: «اعتماد» يعود والملاحظةُ تُمحى", () => {
  for (const sw of [(p) => p.$("tgtAccent").click(), (p) => p.$("edLight").click()]) {
    const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0() });
    p.flush();
    p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "", light: "" } });
    p.$("hex").value = "#zz"; p.$("hex").fire("input");
    assert.strictEqual(p.$("accept").disabled, true);
    sw(p);
    assert.strictEqual(p.$("accept").disabled, false, "«اعتماد» بقي معطَّلًا بعد الانتقال");
    assert.notStrictEqual(p.$("note").textContent, P.COPY.badHex, "بقيت ملاحظةُ الكود التالف");
  }
  // وبلا ردٍّ بعد (لا قياسَ يُعاد رسمُه): الانتقالُ إلى التطبيق يمحو ملاحظةَ الخطأ نفسَه (مراجعةُ الشيفرة).
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0() });
  q.$("hex").value = "#zz"; q.$("hex").fire("input");
  assert.strictEqual(q.$("note").textContent, P.COPY.badHex);
  q.$("tgtAccent").click();
  assert.strictEqual(q.$("note").textContent, "", "بقيت ملاحظةُ الكود التالف");
  assert.strictEqual(q.$("note").className, "note", "بقي لونُ الخطأ على الملاحظة");
});

test("[9b] الصفحة: «يظهر كما اخترتَه» حين لا يُعدَّل، والسمتان في اتّجاهٍ واحدٍ «في السمتين»، والمربّعُ الصغيرُ يُري ما يُرسَم", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#101A2C", light: "#F4F0E0" }) });
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#101A2C", light: "#F4F0E0" } });
  assert.strictEqual(p.$("note").textContent, P.COPY.edExact + " " + follow(P.COPY.themeDark), "«يظهر كما اخترتَه» غاب");
  assert.strictEqual(p.$("now").style.background, "linear-gradient(#101A2C 50%, #101A2C 50%)", "النصفُ الأسفلُ لا يُري ما يُرسَم في المحرّر");
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#808080", light: "#808080" }) });
  q.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#303030", light: "#505050" } });
  assert.strictEqual(q.$("note").textContent, P.COPY.edAdjusted.replace("{where}", P.COPY.both + " (" + P.COPY.darker + ")") + " " + follow(P.COPY.themeDark));
  assert.strictEqual(q.$("now").style.background, "linear-gradient(#808080 50%, #303030 50%)", "النصفُ الأسفلُ لا يُري ما يُرسَم في المحرّر");
  // وفي سمةٍ ليست لمحراب لا يُرسَم شيء: النصفان ما اخترتَه.
  const r = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#808080", themeOff: true }) });
  r.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#303030", light: "" } });
  assert.strictEqual(r.$("now").style.background, "linear-gradient(#808080 50%, #808080 50%)", "يُري لونًا لا يُرسَم");
});


test("[T202] جملُ أداة لون المحرّر حرفًا، وقواعدُ صياغتها في كلّ توليفةٍ ممّا كتبه المستخدم", () => {
  const fit = { dark: "#101A2C", light: "#F4F0E0" };
  const reply = (p, edFit = fit) => p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit });
  const blocked = (p, left) => p.reply({ type: "blocked", accent: [], accentLeft: [], editor: { dark: "", light: "" }, editorLeft: left });
  const L = (x) => "\u200e" + x + "\u200e", W = L("workbench.colorCustomizations");
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ ...fit, left: { dark: NOLEFT, light: NOLEFT } }) });
  reply(p);
  const ex = P.COPY.edExact + " ";
  // القواعدُ أوّلًا، في كلّ توليفة: مجموعتان وشريطان وإطارٌ والطرفيّةُ بمفاتيحها الثلاثة وتابع — كلٌّ موجودٌ أو غائب، وبالسمتين وبلا اسم سمة.
  const DIM = { sel: ["editor.selectionBackground"], find: ["editor.findMatchBorder"], bands: ["editor.rangeHighlightBackground"],
    borders: ["editor.rangeHighlightBorder"], fg: ["terminal.foreground"], bg: ["terminal.background"], ts: ["terminal.selectionBackground"], other: ["tab.activeBackground"] };
  const names = Object.keys(DIM), bad = [];
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: fit.dark, left: { dark: NOLEFT, light: NOLEFT } }) });
  reply(q, { dark: fit.dark, light: "" });
  for (const [pg, named] of [[q, false], [p, true]]) for (let m = 0; m < 1 << names.length; m++) {
    const on = (n) => (m >> names.indexOf(n)) & 1 ? DIM[n] : [];
    blocked(pg, { dark: { sel: on("sel"), find: on("find"), bands: on("bands"), borders: on("borders"),
      keys: [...on("other"), ...on("bg"), ...on("ts"), ...on("fg")] }, light: NOLEFT });
    const s = pg.$("note").textContent, at = `${named ? "بالسمة" : "بلا سمة"} ${names.filter((n) => on(n).length).join("+") || "لا شيء"}`;
    if (/[{}]/.test(s)) bad.push(`${at}: موضعٌ لم يُملأ: ${s}`);
    // «كتبتَ منها» لا يشمل ما لم يكتبه: لا طرفيّةَ في جملةٍ تقول سببَها، قبله أو بعد مفاتيحه (مراجعةُ الاختبارات).
    for (const x of s.split(/(?<=\.) /)) {
      const c = x.indexOf("لأنّك كتبتَ");
      if (c > 0 && x.includes("الطرفيّة")) bad.push(`${at}: تحديدُ الطرفيّة داخل «كتبتَ منها»: ${x}`);
      if (x.includes("خلفيّتُها") || /خلفيّةُ الطرفيّة[^؛]*خلفيّتَها/.test(x)) bad.push(`${at}: ضميرٌ يعود على الخلفيّة: ${x}`);
      if (x.includes("نصّها")) bad.push(`${at}: «نصّها» بلا اسم الطرفيّة: ${x}`);
    }
    if (named && !s.includes(" وفي الداكنة ")) bad.push(`${at}: اسمُ السمة ليس قبل الفعل في الجملة الأولى: ${s}`);
    if ((s.match(/في الداكنة/g) || []).length > (named ? 1 : 0)) bad.push(`${at}: اسمُ السمة في غير الجملة الأولى: ${s}`);
  }
  assert.deepStrictEqual(bad, [], bad.slice(0, 8).join("\n"));
  // و‏{where} في الجملة التي قد تأتي أوّلًا وحدها، وبعد الواو قبل الفعل: جملةٌ بعدها تحمله كانت تُملأ فارغًا (مراجعةُ الشيفرة).
  const tail = Object.keys(P.COPY).filter((k) => /^ed(Follow|SelLeft|SelFindLeft|FindLeft|Bands|BandBorder|Term|Left)/.test(k));
  assert.deepStrictEqual(tail.filter((k) => P.COPY[k].includes("{where}")).sort(), ["edFollow", "edFollowFind", "edFollowSel", "edSelFindLeft"],
    "{where} في جملةٍ لا تأتي أوّلًا، أو غاب عن جملةٍ تأتي أوّلًا");
  for (const k of ["edFollow", "edFollowFind", "edFollowSel", "edSelFindLeft"]) assert.ok(P.COPY[k].startsWith("و{where}"), `${k}: اسمُ السمة ليس قبل الفعل`);
  assert.ok(P.COPY.inTheme.endsWith(" ") && !P.COPY.inTheme.startsWith(" "), "inTheme: المسافةُ ليست بينه وبين الفعل");
  // ثمّ الحرفُ نفسُه لا ما يُبنى من ‏P.COPY: اختبارُ الترتيب يبني من النصوص فلا يرى ضميرًا عاد أو كلمةً تغيّرت (مراجعةُ التجربة).
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, ex + "وفي الداكنة تتبعه نتائجُ البحث، بشفافيّةٍ تُبقيها ظاهرةً والكودَ تحتها مقروءًا."
    + " ولا يتبعه التحديدُ وتظليلُ الكلمة، لأنّك كتبتَ منها بنفسك في " + W + ": " + L("editor.selectionBackground")
    + ". وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها، ومعها تحديدُ الطرفيّة."
    + " ويتبعه شريطُ السطر الذي تنتقل إليه ومنطقةُ البحث في التحديد.", "جملةُ التحديد واسمُ السمة قبل الفعل");
  // ‏[T13] وكلُّ شيءٍ متروك: جملةُ المجموعتين معًا، ثمّ جملةُ الشريطين مقصَّرةً (مراجعتا الشيفرة والاختبارات).
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: ["editor.findMatchBorder"], bands: ["editor.rangeHighlightBackground"], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, ex + "وفي الداكنة لا يتبعه التحديدُ وتظليلُ الكلمة ونتائجُ البحث، لأنّك كتبتَ منها بنفسك في " + W + ": "
    + L("editor.selectionBackground") + "، " + L("editor.findMatchBorder")
    + ". وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها، ومعها تحديدُ الطرفيّة."
    + " ولا يتبعه كذلك شريطُ السطر الذي تنتقل إليه ومنطقةُ البحث في التحديد، لأنّك كتبتَ منهما: " + L("editor.rangeHighlightBackground")
    + "؛ احذف ما كتبتَه ليتبعاه.", "جملةُ المجموعتين وجملةُ الشريطين المقصَّرة");
  // والبحثُ وحده متروك.
  blocked(p, { dark: { sel: [], find: ["editor.findMatchBorder"], keys: [] }, light: NOLEFT });
  assert.ok(p.$("note").textContent.includes(" ولا تتبعه نتائجُ البحث، لأنّك كتبتَ منها بنفسك في " + W + ": " + L("editor.findMatchBorder")
    + ". وما لم تكتبه منها يبقى على ألوان السمة وقد لا يظهر جيّدًا فوق لونك؛ احذف ما كتبتَه لتتبعه كلُّها."), "جملةُ البحث: " + p.$("note").textContent);
  // ونصُّ الطرفيّة مع تحديدٍ لها كتبه: يتبعه بحذف النصّ خلفيّتُها وحدها.
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.selectionBackground", "terminal.foreground"] }, light: NOLEFT });
  assert.ok(p.$("note").textContent.includes(" وكتبتَ بنفسك لونَ نصّ الطرفيّة " + L("terminal.foreground") + "؛ احذفه لتتبعه خلفيّةُ الطرفيّة."),
    "جملةُ النصّ وتحديدُ الطرفيّة له: " + p.$("note").textContent);
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.foreground"] }, light: NOLEFT });
  assert.ok(p.$("note").textContent.endsWith(" وكتبتَ بنفسك لونَ نصّ الطرفيّة " + L("terminal.foreground") + "؛ احذفه لتتبعه خلفيّةُ الطرفيّة وتحديدُها."),
    "جملةُ نصّ الطرفيّة: " + p.$("note").textContent);
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], keys: ["terminal.background", "terminal.foreground"] }, light: NOLEFT });
  assert.ok(p.$("note").textContent.includes(" وكتبتَ بنفسك لونَ نصّ الطرفيّة " + L("terminal.foreground") + " وخلفيّتَها " + L("terminal.background")
    + "؛ احذفهما معًا لتتبعه خلفيّةُ الطرفيّة، ويتبعه تحديدُها حين تحذف أيضًا ما كتبتَه من التحديد وتظليلِ الكلمة."), "جملةُ النصّ والخلفيّة: " + p.$("note").textContent);
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.background"] }, light: NOLEFT });
  assert.ok(p.$("note").textContent.endsWith(" وكتبتَ بنفسك خلفيّةَ الطرفيّة " + L("terminal.background") + "؛ احذفها لتتبعه خلفيّةُ الطرفيّة وتحديدُها."),
    "جملةُ الخلفيّة: " + p.$("note").textContent);
});

test("[T13] أطولُ رسالةٍ لأداة لون المحرّر في كلّ توليفةٍ ممّا يكتبه المستخدم لا تتجاوز حدَّها", () => {
  // التوليفاتُ من الجداول المصدَّرة وبـ‏A.editorLeft نفسها، لا من قائمةٍ باليد: مفتاحٌ يُضاف إلى جدولٍ يدخل القياسَ وحده، وجملةٌ
  // جديدةٌ في ‏edTail تُقاس لأنّ الصفحةَ تبنيها (مراجعةُ الشيفرة). وكلُّ بُعدٍ غائبٌ أو بمفاتيحه كلّها، بأطول مقدّمة: السمتان
  // مخصَّصتان وعُدِّل لونُهما في اتّجاهين، فاسمُ السمة في الجملة الأولى.
  const D = `[${A.THEMES.dark.label}]`, [G0, G1, G2] = A.LAYER_GROUPS;
  const DIM = { sel: G0, find: G1, bands: G2, borders: A.BAND_BORDERS, fg: ["terminal.foreground"], bg: ["terminal.background"],
    ts: [A.TERMINAL_SELECTION], other: A.EDITOR_FOLLOWERS.filter((k) => k !== "terminal.background") };
  const names = Object.keys(DIM);
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#808080", light: "#808080" }) });
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#303030", light: "#B0B0B0" } });
  const vis = (s) => s.replace(/[\u200e\u200f]/g, "").length;
  let worst = { n: 0, at: "", s: "" };
  for (let m = 0; m < 1 << names.length; m++) {
    const ks = names.filter((n, i) => (m >> i) & 1).flatMap((n) => DIM[n]);
    const left = A.editorLeft({ [D]: Object.fromEntries(ks.map((k) => [k, "#123456"])) }, {}, "dark");
    p.reply({ type: "blocked", accent: [], accentLeft: [], editor: { dark: "", light: "" }, editorLeft: { dark: left, light: { sel: [], find: [], keys: [] } } });
    const s = p.$("note").textContent;
    if (vis(s) > worst.n) worst = { n: vis(s), at: names.filter((n, i) => (m >> i) & 1).join("+"), s };
  }
  assert.ok(worst.n > 0, "لم يُقَس شيء");
  // الحدُّ أطولُ ما قيس (‎1095‎ حرفًا ظاهرًا؛ وكان ‎1347‎ قبل ‏T202، و‎1328‎ قبل ‏T13) بهامشٍ صغير. رفعُه قرارٌ يراه مراجعُ التجربة، لا رقمٌ يُعدَّل ليخضرّ.
  const MAX = 1100;
  assert.ok(worst.n <= MAX, `أطولُ رسالة ${worst.n} حرفًا (الحدّ ${MAX}) في ${worst.at}:\n${worst.s}`);
  assert.ok(worst.n > MAX - 60, `أطولُ رسالة ${worst.n} حرفًا، أقصرُ من الحدّ ${MAX} بكثير: اخفض الحدّ ليبقى حارسًا (${worst.at})`);
});

test("[9b] الصفحة: المربّعُ الصغيرُ على سمةٍ غيرِ الحاليّة يُري المختارَ وحدَه، والسمتان في اتّجاهين تُذكران كلٌّ وحدَها", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#808080", light: "#808080" }) });
  p.$("edLight").click();
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#303030", light: "#B0B0B0" } });
  assert.strictEqual(p.$("now").style.background, "linear-gradient(#808080 50%, #808080 50%)", "يُري ما يُرسَم في السمة الحاليّة لا المختارة");
  assert.strictEqual(p.$("note").textContent,
    P.COPY.edAdjusted.replace("{where}", P.COPY.dark + " (" + P.COPY.darker + ") و" + P.COPY.light + " (" + P.COPY.lighter + ")") + " " + follow(P.COPY.themeLight), "اتّجاهان قيلا «في السمتين»");
});

test("[THM-01b] الصفحة: ما يتبع المحرّرَ في السمة المختارة، وما تُرك منه وسببُه — ويتجدّد حين يتغيّر الملفّ", () => {
  const fit = { dark: "#101A2C", light: "#F4F0E0" };
  const reply = (p, edFit = fit) => p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit });
  const blocked = (p, left, editor = { dark: "", light: "" }) => p.reply({ type: "blocked", accent: [], accentLeft: [], editor, editorLeft: left });
  // لونُ السمة نفسُه: لا شيءَ يتبع.
  const t = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: TE.dark }) });
  reply(t, { dark: TE.dark, light: "" });
  assert.strictEqual(t.$("note").textContent, P.COPY.edExact, "«يتبعه» مع لون السمة");
  // سمةٌ واحدةٌ مخصَّصة: بلا اسم سمة؛ والمجموعةُ المتروكةُ تُقال بسببها، والأخرى وحدَها تتبع.
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor",
    editor: ED0({ dark: fit.dark, left: { dark: { sel: ["editor.selectionBackground"], find: [], keys: [] }, light: NOLEFT } }) });
  reply(p, { dark: fit.dark, light: "" });
  const exact = P.COPY.edExact + " ";
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", "") + " "
    + selLeft(["editor.selectionBackground"]) + " " + BANDS_ON, "التحديدُ متروكٌ وقيل يتبع");
  // المجموعتان متروكتان: لا «يتبعه» أصلًا، وجملةٌ واحدةٌ بكلّ ما كتبه منهما ‏[T13]؛ وتحديدُ الطرفيّة تقوله جملتُها بشرطَيه (حذفُ نصّها
  // وحذفُ ما كتبه من التحديد معًا — لا جملةَ تعِد به بأحدهما — مراجعتا التجربة والشيفرة)، ثمّ التوابعُ الأخرى بجملة الكثرة.
  blocked(p, { dark: { sel: ["editor.wordHighlightBackground", "editor.selectionBackground"], find: ["editor.findMatchBorder"], keys: ["tab.activeBackground", "editor.lineHighlightBackground", "terminal.foreground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + selFindLeft(["editor.wordHighlightBackground", "editor.selectionBackground", "editor.findMatchBorder"], false) + " "
    + BANDS_ON + " "
    + termLeft("edTermLeft", "sel") + " "
    + P.COPY.edLeftMany.replace("{keys}", "\u200etab.activeBackground\u200e، \u200eeditor.lineHighlightBackground\u200e"),
  "لم يتجدّد مع الملفّ، أو قيل تحديدُ الطرفيّة بغير شرطَيه");
  // ونصُّ الطرفيّة وحدَه: جملةُ الطرفيّة لا قائمةُ التوابع — ليس تابعًا، يمنع خلفيّتَها وتحديدَها (مراجعتا التجربة والشيفرة).
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.foreground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " " + termLeft("edTermLeft"),
    "نصُّ الطرفيّة قيل تابعًا متروكًا");
  // ومعه خلفيّتُها: جملةٌ تقول النصَّ والخلفيّة معًا (حذفُ أحدهما وحده لا يكفي — مراجعةُ التجربة)، فلا يُعادان في القائمة
  // (مراجعتا التجربة والشيفرة). وتحديدُها كتبه هو: في القائمة، والجملةُ تقول الخلفيّةَ وحدها.
  blocked(p, { dark: { sel: [], find: [], keys: ["tab.activeBackground", "editor.lineHighlightBackground", "terminal.background", "terminal.selectionBackground", "terminal.foreground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " " + termLeft("edTermBothLeft", "bg") + " "
    + P.COPY.edLeftMany.replace("{keys}", list(["tab.activeBackground", "editor.lineHighlightBackground", "terminal.selectionBackground"])),
    "مفاتيحُ الطرفيّة قيلت مرّتين، أو تحديدٌ كتبه قيل يتبع أو لم يُقَل");
  // ونصُّها وخلفيّتُها بلا مجموعةٍ متروكة ولا تحديدٍ كتبه: الجملةُ الكاملة، يتبعانه بحذفهما (مراجعةُ الاختبارات).
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.background", "terminal.foreground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " " + termLeft("edTermBothLeft"), "نصُّها وخلفيّتُها بلا تحديدِها");
  // وخلفيّتُها وحدَها: جملتُها، وتحديدُها معها.
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.background"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " " + termLeft("edTermBgLeft"),
    "خلفيّةُ الطرفيّة وحدَها");
  // ومجموعةُ التحديد وحدَها تتبع حين تُترك نتائجُ البحث؛ ومفتاحٌ واحدٌ بجملة الواحد.
  blocked(p, { dark: { sel: [], find: ["editor.findMatchBackground"], keys: ["terminal.selectionBackground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowSel.replace("{where}", "") + " "
    + findLeft(["editor.findMatchBackground"]) + " " + BANDS_ON + " "
    + P.COPY.edLeft1.replace("{key}", "terminal.selectionBackground"), "مفتاحٌ واحد");
  // وخلفيّتُها مع مجموعة تحديدٍ متروكة: تحديدُ الطرفيّة مرّةً واحدة، في جملتها بشرطَيه (مراجعتا الاختبارات والتجربة).
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], keys: ["terminal.background"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", "") + " " + selLeft(["editor.selectionBackground"], false) + " " + BANDS_ON + " "
    + termLeft("edTermBgLeft", "sel"), "تحديدُ الطرفيّة قيل مرّتين أو وُعد به بحذف الخلفيّة");
  // وتحديدُ الطرفيّة كتبه هو مع مجموعةٍ متروكة: في القائمة لا في جملة التحديد.
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], keys: ["terminal.selectionBackground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", "") + " " + selLeft(["editor.selectionBackground"], false) + " " + BANDS_ON + " "
    + P.COPY.edLeft1.replace("{key}", "terminal.selectionBackground"), "تحديدُ الطرفيّة الذي كتبه قيل تابعًا للتحديد");
  // ‏[T202] وخلفيّتُها مع تحديدٍ كتبه، بلا نصّها: لا جملةَ للطرفيّة (حذفُ الخلفيّة لا يجعل تحديدَه يتبع، فلا تَعِد بشيء)، والخلفيّةُ
  // في القائمة مع تحديدها بترتيب الملفّ.
  blocked(p, { dark: { sel: [], find: [], keys: ["terminal.background", "terminal.selectionBackground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " "
    + P.COPY.edLeftMany.replace("{keys}", list(["terminal.background", "terminal.selectionBackground"])),
    "خلفيّةُ الطرفيّة مع تحديدٍ كتبه قيلت في جملةٍ لا تَعِد بشيء، أو غابت عن القائمة");
  // والثلاثةُ معًا (تحديدٌ كتبه، ومجموعةٌ متروكة، ونصُّ الطرفيّة): جملتُها تقول الخلفيّةَ وحدها، فحذفُ ما كتبه من التحديد لا
  // يجعل تحديدًا كتبه هو يتبع (مراجعةُ الاختبارات).
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], keys: ["terminal.selectionBackground", "terminal.foreground"] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", "") + " " + selLeft(["editor.selectionBackground"], false) + " " + BANDS_ON + " "
    + termLeft("edTermLeft", "bg") + " " + P.COPY.edLeft1.replace("{key}", "terminal.selectionBackground"),
    "تحديدٌ كتبه وُعد بأنّه يتبع بحذف التحديد");
  // ‏[THM-01c-3] الشريطان: خلفيّةُ أحدهما كتبها هو فلا يتبعانه، والجملةُ بكلّ ما كتبه منهما؛ ومعها إطارٌ كتبه فلا تُقال جملةُ
  // الإطار (لا يتبعان أصلًا). وإطارٌ وحدَه: يتبعان، وجملةُ الإطار بعد جملتهما بكلّ ما كتبه من الإطارين.
  const bandsLeft = (ks) => P.COPY.edBandsLeft.replace("{keys}", list(ks));
  const bandsAlso = (ks) => P.COPY.edBandsAlso.replace("{keys}", list(ks));
  blocked(p, { dark: { sel: [], find: [], bands: ["editor.findRangeHighlightBackground", "editor.rangeHighlightBackground"], borders: ["editor.rangeHighlightBorder"], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollow.replace("{where}", "") + " "
    + bandsLeft(["editor.findRangeHighlightBackground", "editor.rangeHighlightBackground"]), "الشريطان المتروكان لم يُقالا بكلّ ما كتبه، أو قيل الإطار");
  blocked(p, { dark: { sel: [], find: [], bands: [], borders: ["editor.findRangeHighlightBorder", "editor.rangeHighlightBorder"], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + follow() + " "
    + P.COPY.edBandBorder.replace("{keys}", list(["editor.findRangeHighlightBorder", "editor.rangeHighlightBorder"])), "الإطارُ وحدَه لم يُقَل، أو منع الشريطين");
  // وكلُّ شيءٍ متروك: الأولى جملةُ المجموعتين معًا ‏[T13]، وجملةُ الشريطين بعدها مقصَّرةً (قالت تلك أين كتب وما يبقى على السمة).
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: ["editor.findMatchBorder"], bands: ["editor.rangeHighlightBackground"], borders: [], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + selFindLeft(["editor.selectionBackground", "editor.findMatchBorder"]) + " "
    + bandsAlso(["editor.rangeHighlightBackground"]), "ترتيبُ الجمل حين يُترك كلُّ شيء");
  // والمقصَّرةُ بعد أيٍّ من جملتَي المجموعة المتروكة، والكاملةُ وحدها (أعلاه) — مراجعةُ الشيفرة.
  blocked(p, { dark: { sel: ["editor.selectionBackground"], find: [], bands: ["editor.rangeHighlightBackground"], borders: [], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", "") + " " + selLeft(["editor.selectionBackground"]) + " "
    + bandsAlso(["editor.rangeHighlightBackground"]), "الشريطان بعد التحديد المتروك لم يُقصَّرا");
  blocked(p, { dark: { sel: [], find: ["editor.findMatchBorder"], bands: ["editor.rangeHighlightBackground"], borders: [], keys: [] }, light: NOLEFT });
  assert.strictEqual(p.$("note").textContent, exact + P.COPY.edFollowSel.replace("{where}", "") + " " + findLeft(["editor.findMatchBorder"]) + " "
    + bandsAlso(["editor.rangeHighlightBackground"]), "الشريطان بعد البحث المتروك لم يُقصَّرا");
  // السمتان مخصَّصتان: يُقال ما في السمة المختارة وحدها وباسمها — ما كتبه في الداكنة لا يُقال عن الفاتحة.
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor",
    editor: ED0({ ...fit, left: { dark: { sel: ["editor.selectionBackground"], find: [], keys: [] }, light: NOLEFT } }) });
  reply(q);
  assert.strictEqual(q.$("note").textContent, exact + P.COPY.edFollowFind.replace("{where}", P.COPY.inTheme.replace("{theme}", P.COPY.themeDark))
    + " " + selLeft(["editor.selectionBackground"]) + " " + BANDS_ON, "اسمُ السمة في الجملة الأولى");
  q.$("edLight").click(); reply(q);
  assert.strictEqual(q.$("note").textContent, exact + follow(P.COPY.themeLight), "قيل عن الفاتحة ما كتبه في الداكنة");
  // وسمةٌ ممنوعة: لا يُقال ما يتبعها.
  blocked(q, { dark: NOLEFT, light: NOLEFT }, { dark: "editor.foreground", light: "editor.foreground" });
  assert.strictEqual(q.$("note").textContent, "", "قيل ما يتبع محرّرًا ممنوعًا");
});

test("[9b] الصفحة: الملاحظةُ تُكتب حين يتغيّر نصُّها وحده — لا مع كلّ ردٍّ أثناء السحب", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#101A2C" }) });
  const note = p.$("note");
  let text = note.textContent, writes = 0;
  Object.defineProperty(note, "textContent", { get: () => text, set: (v) => { writes++; text = v; } });
  for (let i = 0; i < 3; i++) p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "#0A1018", light: "" } });
  // الردُّ الأوّلُ يغيّرها («يظهر كما اخترتَه» ⇐ «عُدِّل…»)، وما بعده بالنصّ نفسِه لا يُكتب.
  assert.strictEqual(writes, 1, "الملاحظةُ الحيّةُ أُعيدت كتابتُها مع كلّ ردّ");
});

test("[9b] الصفحة: قياسُ لون التطبيق فشل: الانتقالُ لا يُفعِّل «اعتماد»، وعلى المحرّر يُقال لماذا", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  p.reply({ type: "fit", id: "lapis", fit: null });
  assert.strictEqual(p.$("accept").disabled, true);
  p.$("hex").value = "#zz"; p.$("hex").fire("input");
  p.$("tgtEditor").click();
  assert.strictEqual(p.$("accept").disabled, true, "«اعتماد» فُعِّل ولونُ التطبيق لا يُقرأ");
  assert.strictEqual(p.$("note").textContent, P.COPY.accentUnreadable, "لا يُقال لماذا «اعتماد» معطَّل");
});

test("[9b] الصفحة: الانتقالُ إلى التطبيق قبل أوّل ردٍّ لا يُبقي صفوفَ المحرّر، ومفتوحةً على المحرّر يبدأ التركيزُ على السمة", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ dark: "#101A2C", from: { dark: "legacy", light: "" } }) });
  assert.strictEqual(p.pg.active, p.$("edDark"), "التركيزُ لا يبدأ على السمة");
  p.$("tgtAccent").click();
  assert.deepStrictEqual(["dark", "light"].map((k) => p.$(k + "Tag").textContent), ["", ""], "بقيت عباراتُ المحرّر على التطبيق");
  assert.strictEqual(p.$("note").textContent, "", "بقيت ملاحظةُ المحرّر على التطبيق");
  const q = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  assert.strictEqual(q.pg.active, q.$("area"));
});


test("[9b] الصفحة: كودٌ تالفٌ وتبديلُ السمة لا يمحو ملاحظتَه، وكودٌ اكتمل قبل ردّه ليس «لا يُقرأ»", () => {
  // (على التطبيق واللونُ جاهزٌ يُعيد تبديلُ السمة الجاهزَ بقيمتها فيُمحى الكودُ نفسُه — سلوكٌ أقدم من هذا العمل.)
  const cases = {
    editor: [{ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0() },
      { type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "", light: "" } }],
    // على التطبيق باللون المخصَّص (لا جاهزَ يُعاد فيمحو الكود) (مراجعةُ الاختبارات).
    accent: [{ hex: "#123456", preset: null, editor: ED0() },
      { type: "fit", hex: "#123456", fit: { dark: "#123456", light: "#123456" } }],
  };
  for (const [target, [start, fit]] of Object.entries(cases)) {
    const p = page(start);
    p.flush();
    p.reply(fit);
    p.$("hex").value = "#1g"; p.$("hex").fire("input");
    assert.strictEqual(p.$("note").textContent, P.COPY.badHex);
    p.themeChange(true);
    assert.strictEqual(p.$("note").textContent, P.COPY.badHex, `[${target}] تبديلُ السمة محا ملاحظةَ الكود التالف`);
    assert.strictEqual(p.$("note").className, "note bad");
  }
  const q = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0() });
  q.flush();
  q.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "", light: "" } });
  q.$("hex").value = "#12"; q.$("hex").fire("input");
  q.$("hex").value = "#123456"; q.$("hex").fire("input");
  q.$("edLight").click();
  assert.notStrictEqual(q.$("note").textContent, P.COPY.accentUnreadable, "«لا يُعتمَد شيء» ولونُ التطبيق يُقرأ");
  assert.strictEqual(q.$("note").className, "note");
  // على التطبيق واللونُ جاهز: يُعاد الجاهزُ فوق الكود التالف، فيعود «اعتماد» (مراجعةُ الشيفرة).
  const r = page({ hex: "#5B95E5", preset: "lapis", editor: ED0() });
  r.flush();
  r.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light } });
  r.$("hex").value = "#1g"; r.$("hex").fire("input");
  assert.strictEqual(r.$("accept").disabled, true);
  r.themeChange(true);
  assert.strictEqual(r.$("hex").value.toUpperCase(), lapis.light.toUpperCase(), "لم يُعَد الجاهزُ بقيمة الفاتحة");
  assert.strictEqual(r.$("accept").disabled, false, "«اعتماد» معطَّلٌ بعد أن أعاد تبديلُ السمة اللونَ الجاهز");
  assert.strictEqual(r.$("note").className, "note");
});

test("[9b] الصفحة: مفتوحةً على المحرّر في الفاتحة يبدأ التركيزُ على الفاتحة، و«لا يُعتمَد شيء» بلون الخطأ", () => {
  const p = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0() }, { light: true });
  assert.strictEqual(p.pg.active, p.$("edLight"), "التركيزُ على سمةٍ غيرِ المختارة");
  p.reply({ type: "fit", id: "lapis", fit: null, edFit: { dark: "", light: "" } });
  assert.deepStrictEqual([p.$("note").textContent, p.$("note").className], [P.COPY.accentUnreadable, "note bad"], "«لا يُعتمَد شيء» ليس خطأً");
});

test("[9b] الصفحة: على التطبيق أيضًا — كودٌ اكتمل قبل ردّه وتبديلُ السمة لا يقول «لا يمكن»", () => {
  const p = page({ hex: "#123456", preset: null, editor: ED0() });
  p.flush();
  p.reply({ type: "fit", hex: "#123456", fit: { dark: "#123456", light: "#123456" } });
  p.$("hex").value = "#12"; p.$("hex").fire("input");
  p.$("hex").value = "#123457"; p.$("hex").fire("input");
  p.themeChange(true);
  assert.notStrictEqual(p.$("note").textContent, P.COPY.impossible, "«لا يمكن» ولم يصل ردُّ الكود الجديد");
});

test("[AC-09] الصفحة: سطرُ ما يمنع لونَ التطبيق — مفتاحٌ أو اثنان بأسمائهما، وأكثرُ بأوّلها والقائمةُ في التلميح، وعلى التطبيق وحده", () => {
  const start = (accBlocked) => page({ hex: "#5B95E5", preset: "lapis", editor: ED0(), accBlocked });
  const one = start(["statusBar.background"]);
  assert.deepStrictEqual([one.$("accInfo").textContent, one.$("accInfo").hidden],
    [P.COPY.accBlocked1.replace("{key}", "statusBar.background"), false], "البدايةُ لا تقول ما يمنعه");
  one.$("tgtEditor").click();
  assert.strictEqual(one.$("accInfo").hidden, true, "سطرُ لون التطبيق على المحرّر");
  one.$("tgtAccent").click();
  assert.strictEqual(one.$("accInfo").hidden, false, "العودةُ إلى التطبيق لم تُظهر السطر");
  const two = start(["statusBar.background", "focusBorder"]);
  assert.strictEqual(two.$("accInfo").textContent, P.COPY.accBlocked2.replace("{key1}", "statusBar.background").replace("{key2}", "focusBorder") + " " + P.COPY.accGlow,
    "مفتاحان لا يُقالان باسميهما");
  // أكثرُ من اثنين: كلُّها في السطر نفسِه (التلميحُ لا يبلغه لوحُ المفاتيح ولا قارئُ الشاشة — مراجعةُ التجربة).
  const many = start(["statusBar.background", "focusBorder", "badge.background"]);
  assert.strictEqual(many.$("accInfo").textContent,
    P.COPY.accBlockedMany.replace("{keys}", "\u200estatusBar.background\u200e، \u200efocusBorder\u200e، \u200ebadge.background\u200e") + " " + P.COPY.accGlow,
    "المفاتيحُ كلُّها ليست في السطر");
  assert.strictEqual(start(undefined).$("accInfo").hidden, true, "سطرٌ بلا ما يمنع");
  // ردُّ المعاينة يحمله، وغيابُه فيه «لا شيء».
  const p = start(["statusBar.background"]);
  p.flush();
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, accBlocked: ["badge.background"] });
  assert.strictEqual(p.$("accInfo").textContent, P.COPY.accBlocked1.replace("{key}", "badge.background"), "ردُّ المعاينة لم يُحدِّث السطر");
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light } });
  assert.strictEqual(p.$("accInfo").hidden, true, "ردٌّ بلا ما يمنعه أبقى السطر");
  // تغيّرُ الملفّ: اللونان معًا.
  p.reply({ type: "blocked", accent: ["focusBorder"], editor: { dark: "editor.foreground", light: "" } });
  assert.strictEqual(p.$("accInfo").textContent, P.COPY.accBlocked1.replace("{key}", "focusBorder") + " " + P.COPY.accGlow, "تغيّرُ الملفّ لم يُحدِّث سطرَ التطبيق");
  p.$("tgtEditor").click();
  assert.ok(p.$("edInfo").textContent.includes("editor.foreground") && !p.$("edInfo").hidden, "تغيّرُ الملفّ لم يُحدِّث سطرَ المحرّر");
  // والأدواتُ على المحرّر: يتغيّر سطرُه حين يصل التغيّرُ، بلا نقرة (مراجعةُ الاختبارات).
  p.reply({ type: "blocked", accent: ["focusBorder"], editor: { dark: "", light: "" } });
  assert.strictEqual(p.$("edInfo").hidden, true, "تغيّرُ الملفّ والأدواتُ على المحرّر لم يُحدِّث سطرَه");
});

test("[AC-10] الصفحة: ما تُرك للسمة يُسمّى، والتوهّجُ يُقال مع حافّة التركيز وقيمتِه وحدهما، وثلاثُ جملٍ أقصى", () => {
  const start = (accBlocked, accLeft) => page({ hex: "#5B95E5", preset: "lapis", editor: ED0(), accBlocked, accLeft });
  const a1 = (k) => P.COPY.accBlocked1.replace("{key}", k);
  const one = start(["statusBar.background"], ["statusBar.foreground"]);
  assert.strictEqual(one.$("accInfo").textContent, a1("statusBar.background") + " " + P.COPY.accLeft1.replace("{key}", "statusBar.foreground"),
    "المتروكُ للسمة لا يُسمّى");
  // كتب النصَّ لا الخلفيّة: المتروكُ الخلفيّة — يُسمّى كما هو لا «نصُّه» (مراجعةُ التجربة).
  const fg = start(["statusBar.foreground"], ["statusBar.background", "statusBar.noFolderBackground"]);
  assert.strictEqual(fg.$("accInfo").textContent, a1("statusBar.foreground") + " "
    + P.COPY.accLeftMany.replace("{keys}", "‎statusBar.background‎، ‎statusBar.noFolderBackground‎"),
    "متروكان لا يُسمّيان");
  assert.strictEqual(start(["badge.background"], []).$("accInfo").textContent, a1("badge.background"), "جملةُ المتروك بلا متروك");
  assert.strictEqual(start(["badge.background"], undefined).$("accInfo").textContent, a1("badge.background"), "بدايةٌ بلا قائمة المتروك");
  // التوهّج: مع ‏focusBorder، ومع ‏mihrab.glassGlow، ولا مع غيرهما.
  assert.strictEqual(start(["mihrab.glassGlow"], []).$("accInfo").textContent, a1("mihrab.glassGlow") + " " + P.COPY.accGlow, "التوهّجُ مع قيمته لا يُقال");
  assert.ok(!start(["statusBar.background"], ["statusBar.foreground"]).$("accInfo").textContent.includes(P.COPY.accGlow), "التوهّجُ بلا حافّة التركيز");
  const both = start(["focusBorder", "mihrab.glassGlow"], []).$("accInfo").textContent;
  assert.strictEqual(both.split(P.COPY.accGlow).length - 1, 1, "جملةُ التوهّج مرّتين مع المفتاحين: " + both);
  // ثلاثُ جمل: الجملةُ ثمّ المتروكُ ثمّ التوهّج.
  const all = start(["statusBar.background", "focusBorder"], ["statusBar.foreground"]);
  assert.strictEqual(all.$("accInfo").textContent, P.COPY.accBlocked2.replace("{key1}", "statusBar.background").replace("{key2}", "focusBorder")
    + " " + P.COPY.accLeft1.replace("{key}", "statusBar.foreground") + " " + P.COPY.accGlow, "ترتيبُ الجمل");
  // المتروكُ وحده لا يُظهر السطر: لا يُقال إلّا مع ما يمنع.
  assert.strictEqual(start([], ["statusBar.foreground"]).$("accInfo").hidden, true, "متروكٌ بلا ما يمنع أظهر السطر");
  // ردُّ المعاينة ورسالةُ ‏blocked يحملانه، وغيابُه فيهما «لا شيء».
  const p = start(["statusBar.background"], ["statusBar.foreground"]);
  p.flush();
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, accBlocked: ["statusBar.background"] });
  assert.strictEqual(p.$("accInfo").textContent, a1("statusBar.background"), "ردٌّ بلا متروكٍ أبقاه");
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, accBlocked: ["badge.background"], accLeft: ["badge.foreground"] });
  assert.strictEqual(p.$("accInfo").textContent, a1("badge.background") + " " + P.COPY.accLeft1.replace("{key}", "badge.foreground"), "ردُّ المعاينة لم يحمل المتروك");
  p.reply({ type: "blocked", accent: ["badge.background"], accentLeft: [], editor: { dark: "", light: "" } });
  assert.strictEqual(p.$("accInfo").textContent, a1("badge.background"), "تغيّرُ الملفّ لم يُسقط المتروك");
  // من حالٍ مرسومةٍ صحيحًا إلى متروكٍ آخرَ والجملةُ الأولى كما هي: يُعاد الرسمُ لتغيّر المتروك وحده (مراجعةُ الاختبارات).
  p.reply({ type: "blocked", accent: ["badge.background"], accentLeft: ["badge.foreground", "badge.hover"], editor: { dark: "", light: "" } });
  assert.strictEqual(p.$("accInfo").textContent, a1("badge.background") + " "
    + P.COPY.accLeftMany.replace("{keys}", "\u200ebadge.foreground\u200e، \u200ebadge.hover\u200e"), "تغيّرُ المتروك وحده لم يُعِد الرسم");
  assert.strictEqual(p.$("accInfo").hidden, false, "السطرُ أُخفي");
});

test("[THM-01i] الصفحة: مثالُ الكود للسمة المختارة على المحرّر وحده، ويتبع الردَّ والملفَّ، ويبقى مع كودٍ تالف", () => {
  const S = (n) => ({ dark: { editor: "#00000" + n, selection: "#1111111" + n, text: "#AAAAAA" }, light: { editor: "#FFFFF" + n, selection: "#2222222" + n, text: "#BBBBBB" } });
  const vars = (p) => ["editor", "selection", "text"].map((k) => p.$("sample").style["--s-" + k]);
  const p = page({ hex: "#5B95E5", preset: "lapis", editor: ED0({ sample: S(1) }) });
  assert.strictEqual(p.$("sampleBox").hidden, true, "المثالُ ظاهرٌ على لون التطبيق");
  p.$("tgtEditor").click();
  assert.strictEqual(p.$("sampleBox").hidden, false);
  assert.deepStrictEqual(vars(p), ["#000001", "#11111111", "#AAAAAA"]);
  assert.strictEqual(p.$("sampleLabel").textContent, "مثالُ كودٍ في الداكنة");
  assert.match(p.$("sample").getAttribute("aria-label"), /^مثالُ كودٍ في الداكنة: /);
  p.$("edLight").click();
  assert.deepStrictEqual(vars(p), ["#FFFFF1", "#22222221", "#BBBBBB"], "المثالُ لا يتبع السمةَ المختارة");
  assert.strictEqual(p.$("sampleLabel").textContent, "مثالُ كودٍ في الفاتحة");
  assert.match(p.$("sample").getAttribute("aria-label"), /^مثالُ كودٍ في الفاتحة: /);
  p.reply({ type: "fit", id: "lapis", fit: { dark: lapis.dark, light: lapis.light }, edFit: { dark: "", light: "" }, sample: S(2) });
  assert.strictEqual(vars(p)[0], "#FFFFF2", "الردُّ لا يغيّر المثال");
  p.reply({ type: "blocked", accent: [], accentLeft: [], editor: { dark: "", light: "" }, editorLeft: {}, sample: S(3) });
  assert.strictEqual(vars(p)[0], "#FFFFF3", "تغيّرُ الملفّ لا يغيّر المثال");
  p.$("hex").value = "#12"; p.$("hex").fire("input");
  assert.deepStrictEqual([p.$("sampleBox").hidden, vars(p)[0]], [false, "#FFFFF3"], "كودٌ تالفٌ أخفى المثال");
  p.$("tgtAccent").click();
  assert.strictEqual(p.$("sampleBox").hidden, true, "بقي المثالُ على لون التطبيق");
  // والسمةُ المفتوحةُ لغير محراب يبقى: لا شيءَ غيرُه يُري الكودَ على اللون.
  const off = page({ hex: "#5B95E5", preset: "lapis", target: "editor", editor: ED0({ themeOff: true, sample: S(1) }) });
  assert.strictEqual(off.$("sampleBox").hidden, false, "اختفى المثالُ وسمةُ الواجهة لغير محراب");
});

test("[THM-01i] الصفحة: ألوانُ المثال التي يعطيها الامتدادُ هي ما ترسمه الورقة، ونصُّه صورةٌ لقارئ الشاشة", () => {
  const html = P.buildPickerHtml({ hex: "#31A796", preset: null }, PRESETS);
  const used = [...new Set([...html.matchAll(/var\(--s-([a-zA-Z]+)\)/g)].map((m) => m[1]))].sort();
  assert.deepStrictEqual(used, Object.keys(A.sampleOf({}, {}, "", "dark")).sort());
  assert.match(html, /<div id="sample" class="sample" role="img">/);
  // العربيُّ متّصلٌ حول الجزء الملوَّن: لا كتلةَ ولا عزلَ يقلب ترتيبَ كلمات التعليق.
  const css = /<style[^>]*>([\s\S]*)<\/style>/.exec(html)[1].replace(/\/\*[\s\S]*?\*\//g, "");
  const rules = [...css.matchAll(/([^{}]*)\{([^}]*)\}/g)].map((m) => [m[1].trim(), m[2]]);
  for (const [sel, body] of rules.filter(([s]) => /\.(?:sample|s[A-Z][a-z]+)\b/.test(s))) {
    assert.doesNotMatch(body, /display|float|position|isolate|bidi/, "قاعدةٌ تقطع السطرَ العربيّ: " + sel);
  }
  const code = /<div id="sample"[^>]*>(.*)<\/div>\n/.exec(html)[1];
  assert.doesNotMatch(code, /<bd[io]|dir=/, "عزلٌ داخل المثال يقلب كلماتِه");
  // كلُّ جزءٍ بلونه هو: ‏[لونُ النصّ، الخلفيّة].
  const paint = (cls, prop) => rules.filter(([s]) => s.split(",").some((x) => x.trim() === "." + cls))
    .map(([, b]) => (new RegExp("(?:^|;)\\s*" + prop + ":\\s*var\\(--s-([a-zA-Z]+)\\)").exec(b) || [])[1]).filter(Boolean).at(-1) || "";
  for (const [cls, ink, back] of [["sample", "text", "editor"], ["sKeyword", "keyword", ""], ["sFn", "fn", ""], ["sString", "string", ""],
    ["sComment", "comment", ""], ["sFind", "findText", "find"], ["sSel", "", "selection"]]) {
    assert.deepStrictEqual([paint(cls, "color"), paint(cls, "background")], [ink, back], "لونُ الجزء ." + cls);
    if (cls !== "sample") assert.match(code, new RegExp(`class="${cls}"`), "المثالُ بلا ." + cls);
  }
  assert.match(code, /class="sString">"<span class="sFind">/, "نتيجةُ البحث خارج النصّ المقتبس");
  assert.match(code, /class="sComment">[^<]*<span class="sSel">/, "التحديدُ خارج التعليق");
  // سطرا المثال لا ينكسران، فارتفاعُه ثابت.
  assert.match(rules.find(([s]) => s === ".sample")[1], /white-space: pre;/, "سطرُ المثال ينكسر فيتغيّر ارتفاعُه");
  // قبل صفّي اللونين: ما يطول ويقصر تحته، فلا يتحرّك أثناء السحب.
  assert.ok(html.indexOf('id="sampleBox"') < html.indexOf('id="darkRow"') && html.indexOf('id="resultLabel"') < html.indexOf('id="sampleBox"'));
});
