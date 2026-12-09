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
    this.id = id; this.tagName = tag; this.style = {}; this.attrs = {}; this.on = {}; this.value = ""; this.textContent = "";
    this.hidden = id === "drop"; this.disabled = false; this.className = ""; this.dataset = {}; this.tabIndex = 0;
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
  const BUTTONS = new Set(["accept", "cancel", "drop", "lookGlass", "lookSolid"]);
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

test("[AC-03/04] الصفحة: المنزلقان يرسلان المظهرَ ويُبقيان اللونَ الجاهز، و«لونٌ واحد» يُطفئهما", () => {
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
  assert.strictEqual(p.$("lookNote").textContent, "خُفِّف التوهّجُ كي يبقى النصُّ مقروءًا: في الداكنة إلى 74٪، وفي الفاتحة إلى 64٪.");
  // في الفاتحة تُذكر أوّلًا، وما لم يُخفَّف لا يُذكر.
  p.themeChange(true);
  assert.strictEqual(p.$("lookNote").textContent, "خُفِّف التوهّجُ كي يبقى النصُّ مقروءًا: في الفاتحة إلى 64٪، وفي الداكنة إلى 74٪.");
  slide(p, "glow", 70);
  assert.strictEqual(p.$("lookNote").textContent, "", "ملاحظةُ مظهرٍ قديمٍ بقيت");
  const n = p.flush();
  p.reply({ type: "fit", id: "lapis", look: n.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 70, light: 64 } });
  assert.strictEqual(p.$("lookNote").textContent, "خُفِّف التوهّجُ كي يبقى النصُّ مقروءًا: في الفاتحة إلى 64٪.");
  p.reply({ type: "fit", id: "lapis", look: n.look, fit: { dark: "#5B95E5", light: "#3770B8" }, glow: { dark: 70, light: 70 } });
  assert.strictEqual(p.$("lookNote").textContent, "");
  // والاعتمادُ يحمل المظهرَ المعروض.
  p.$("accept").click();
  assert.deepStrictEqual(p.pg.posted.at(-1), { type: "accept", id: "lapis", look: { frosted: true, opacity: 50, glow: 70 } });
});
