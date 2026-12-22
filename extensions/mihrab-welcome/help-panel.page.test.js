"use strict";
/**
 * [WEB-16] نصُّ صفحة لوحة المساعدة (‏buildHtml) يُشغَّل في ‏node:vm على DOM مزيَّفٍ صغير، فيُرى الجدولُ
 * كما يبنيه المتصفّح: أيُّ عنصرٍ يحمل الاتّجاه، وأيُّ قيمةٍ تُكتب فيه.
 */
const test = require("node:test");
const assert = require("node:assert");
const vm = require("node:vm");
const H = require("./help-panel.js");

class FakeElement {
  constructor(tag) {
    this.tagName = tag.toUpperCase(); this.children = []; this.attrs = {}; this.on = {};
    this.className = ""; this.dir = ""; this.value = ""; this.colSpan = 1; this.tabIndex = 0;
    this._text = "";
  }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(""); }
  appendChild(c) { this.children.push(c); return c; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  addEventListener(t, f) { (this.on[t] = this.on[t] || []).push(f); }
  focus() { FakeElement.active = this; }
}

/** يبني الصفحةَ ويشغّل نصَّها، ويعيد عناصرَها المسمّاة. */
function page(glossary, keys, opts = {}) {
  const html = H.buildHtml(glossary, keys, false, opts.startTab);
  const script = /<script nonce="[^"]+">([\s\S]*)<\/script>/.exec(html)[1];
  const els = {};
  const docOn = {};
  const posted = [];
  const document = {
    createElement: (tag) => new FakeElement(tag),
    getElementById: (id) => (els[id] = els[id] || Object.assign(new FakeElement(id === "q" ? "input" : "div"), { id })),
    addEventListener: (t, f) => { (docOn[t] = docOn[t] || []).push(f); },
    get activeElement() { return FakeElement.active; },
  };
  FakeElement.active = null;
  // ‏acquireVsCodeApi يُنادى مرّةً في الصفحة كما يشترط المضيف (الثانيةُ ترمي).
  let acquired = 0;
  const acquireVsCodeApi = () => {
    if (acquired++) throw new Error("acquireVsCodeApi مرّتين");
    return { postMessage: (m) => posted.push(JSON.parse(JSON.stringify(m))) };
  };
  // ‏matchMedia مزيَّف: ‏`opts.narrow` عرضُ البداية، و‏`els.resize(narrow)` يبدّله ويُطلق ‏change.
  const mq = { matches: !!opts.narrow, on: [], addEventListener(t, f) { if (t === "change") this.on.push(f); } };
  const winOn = {};
  const window = {
    matchMedia: (q) => { mqQuery.push(q); return mq; },
    addEventListener: (t, f) => { (winOn[t] = winOn[t] || []).push(f); },
  };
  const mqQuery = [];
  vm.runInNewContext(script, { document, acquireVsCodeApi, window });
  els.resize = (narrow) => { mq.matches = narrow; mq.on.forEach((f) => f({ matches: narrow })); };
  els.mqQuery = mqQuery;
  // الحدثُ من عنصرٍ بعينه (‏`target`)، افتراضُه خانةُ البحث: الصفحةُ تضع التركيزَ فيها عند الفتح.
  els.keydown = (key, opts = {}) => (docOn.keydown || []).forEach((f) =>
    f({ key, target: "target" in opts ? opts.target : els.q, isComposing: !!opts.isComposing, preventDefault() {} }));
  els.posted = posted;
  // رسالةٌ من المضيف (‏`webview.postMessage`) تصل الصفحةَ حدثَ ‏message على النافذة.
  els.message = (data) => (winOn.message || []).forEach((f) => f({ data }));
  return els;
}

/** صفوفُ الجدول (بلا العنوان ولا صفوف المجموعات) خلايا. */
function bodyRows(out) {
  const table = out.children.find((c) => c.tagName === "TABLE");
  assert.ok(table, "الجدولُ مرسوم");
  return table.children.slice(1).filter((tr) => tr.children.length === 2);
}

for (const [tab, cls, rows] of [
  ["glossary", "en", { glossary: [{ ar: "مستودع", en: "repository" }], keys: [] }],
  ["keys", "key", { glossary: [], keys: [{ ar: "لوحة الأوامر", win: "Ctrl+Shift+P", mac: "Cmd+Shift+P", group: "عامّ" }] }],
]) {
  test(`‏[WEB-16] تبويبُ ${tab}: خليّةُ القيمة على اتّجاه الصفحة، والقيمةُ وحدَها معزولةٌ ‎ltr‎`, () => {
    const els = page(rows.glossary, rows.keys);
    if (tab === "keys") els["t-keys"].on.click[0]();
    const [tr] = bodyRows(els.out);
    const td = tr.children[1];
    // خليّةٌ تحمل ‎ltr‎ تحاذي بدايتَها يسارًا، فتنفصل القيمُ عن عنوان عمودها في اليمين.
    assert.strictEqual(td.className, "", "لا صنفَ اتّجاهٍ على الخليّة نفسِها");
    assert.strictEqual(td.dir, "", "ولا ‎dir‎ عليها: تبقى على ‎rtl‎ الموروث");
    assert.strictEqual(td.children.length, 1);
    const [val] = td.children;
    assert.strictEqual(val.tagName, "BDI", "القيمةُ في ‎<bdi>‎ يعزلها عن جيرانها");
    assert.strictEqual(val.dir, "ltr");
    assert.strictEqual(val.className, cls, "والصنفُ عليها يعطيها خطَّ المحرّر");
    const want = tab === "glossary" ? "repository" : (H.isMacHost() ? "Cmd+Shift+P" : "Ctrl+Shift+P");
    assert.strictEqual(val.textContent, want);
  });
}

test("‏[WEB-16] القيمةُ تبقى داخليّة: كتلةٌ ‎ltr‎ تحاذي بدايتَها يسارًا ولو بلا ‎text-align‎", () => {
  // ‏‎text-align: start‎ موروثةٌ من الخليّة، وتُحسب على اتّجاه العنصر نفسِه: ‎<bdi>‎ كتلةً بـ‎ltr‎
  // يعيد القيمَ إلى أقصى اليسار. وعلى عنصرٍ داخليٍّ لا أثرَ لها، فلا تُمنع هي بل الكتلة.
  const html = H.buildHtml([], []);
  const rule = /\.key, \.en \{([^}]*)\}/.exec(html);
  assert.ok(rule, "قاعدةُ ‎.key, .en‎ موجودة");
  assert.ok(/direction: ltr/.test(rule[1]) && /unicode-bidi: isolate/.test(rule[1]), "العزلُ باقٍ");
  assert.ok(!/display\s*:(?!\s*inline\b)/.test(rule[1]), "لا ‎display‎ يجعل القيمةَ كتلة");
});

test("‏[WEB-17] اسمُ اللوحة لا يتكرّر للعين تحت تبويبها، ويبقى عنوانًا لقارئ الشاشة", () => {
  const html = H.buildHtml([], []);
  assert.ok(html.includes(`<h1>${H.COPY.title}</h1>`), "‏h1 باقٍ باسم اللوحة: عنوانُ الصفحة ومَعلَمُها");
  const rule = /\n  h1 \{([^}]*)\}/.exec(html);
  assert.ok(rule, "قاعدةُ h1 موجودة");
  assert.ok(/position: absolute/.test(rule[1]) && /clip-path: inset\(50%\)/.test(rule[1]) && /width: 1px/.test(rule[1]),
    "مخفيٌّ عن العين: خارجَ التدفّق ومقصوص");
  // ‏display:none وvisibility:hidden يُسقطانه من شجرة الإتاحة أيضًا، فيفقد قارئُ الشاشة العنوان.
  assert.ok(!/display\s*:\s*none|visibility\s*:\s*hidden/.test(rule[1]), "لا يُخفى عن قارئ الشاشة");
});

test("‏[WEB-18] تحت ‎560px‎ يصير كلُّ صفٍّ بطاقة، وصفُّ العناوين يُخفى، والقيمةُ تبقى داخليّة", () => {
  const html = H.buildHtml([], []);
  const m = /@media \(max-width: (\d+)px\) \{([\s\S]*?)\n  \}/.exec(html);
  assert.ok(m, "قاعدةُ العرض الضيّق موجودة");
  // نصفُ ما يبقى بعد الشريط الجانبيّ على حاسوبٍ بعرض ‎1366px‎ نحو ‎510px‎ (بطاقات)، وعلى ‎1920px‎ نحو ‎790px‎ (جدول).
  assert.strictEqual(m[1], "560");
  assert.ok(/table, tbody, tr, td \{ display: block;/.test(m[2]), "الصفوفُ والخلايا كتلٌ متراصّة");
  const head = /tr\.head \{([^}]*)\}/.exec(m[2]);
  assert.ok(head && /position: absolute/.test(head[1]) && /clip-path: inset\(50%\)/.test(head[1]),
    "صفُّ العناوين يُخفى عن العين في البطاقات");
  // ‏display:none وvisibility:hidden يُسقطان عناوينَ الأعمدة من شجرة الإتاحة، فتُقرأ الخلايا بلا عنوان عمودها.
  assert.ok(!/display\s*:\s*none|visibility\s*:\s*hidden/.test(head[1]), "ويبقى لقارئ الشاشة");
  assert.ok(/overflow-wrap: anywhere/.test(m[2]), "القيمةُ الطويلة تلتفّ ولا تمرّر أفقيًّا");
  assert.ok(!/\.key|\.en|bdi/.test(m[2]), "القيمةُ لا تُمَسّ: كتلةٌ ‎ltr‎ تحاذي يسارًا [WEB-16]");
});

test("‏[WEB-18] صفُّ العناوين يحمل الصنفَ ‎head‎ الذي تُخفيه البطاقات", () => {
  const els = page([{ ar: "مستودع", en: "repository" }], []);
  const table = els.out.children.find((c) => c.tagName === "TABLE");
  const [head] = table.children;
  assert.strictEqual(head.children[0].tagName, "TH");
  assert.strictEqual(head.className, "head");
});

/** ‏vscode مزيَّفٌ يكفي ‎HelpPanel.open‎: يسجّل ما تُنشأ به اللوحةُ وما يُنادى عليها. */
function hostVscode() {
  const seen = { created: [], reveals: [], posted: [], panels: [] };
  const disposable = { dispose() {} };
  const vscode = {
    ViewColumn: { Active: -1, Beside: -2, One: 1 },
    workspace: { getConfiguration: () => ({ get: () => undefined }) },
    window: {
      showWarningMessage() {},
      createWebviewPanel(type, title, show, opts) {
        const panel = {
          webview: { html: "", onDidReceiveMessage: () => disposable,
            postMessage: (m) => { seen.posted.push(m); return Promise.resolve(true); } },
          onDidDispose: () => disposable,
          reveal: (...args) => seen.reveals.push(args),
          dispose() {},
        };
        seen.created.push({ type, title, show, opts });
        seen.panels.push(panel);
        return panel;
      },
    },
  };
  return { vscode, seen };
}

test("‏[WEB-18] اللوحةُ تُفتح بجانب ما يُقرأ، ومرّةً ثانيةً تظهر حيث تركها المستخدم", () => {
  const { vscode, seen } = hostVscode();
  const read = (f) => (f === H.GLOSSARY_FILE ? JSON.stringify({ terms: [{ ar: "مستودع", en: "repository" }] }) : null);
  const p = new H.HelpPanel(vscode, {}, read);
  assert.strictEqual(p.open(), true);
  assert.strictEqual(seen.created.length, 1);
  // بجانبها لا فوقها: الجولةُ (أو الملفّ) تبقى مقروءةً والمرجعُ إلى جانبها.
  assert.deepStrictEqual(seen.created[0].show, { viewColumn: vscode.ViewColumn.Beside, preserveFocus: false });
  assert.strictEqual(p.open(), true);
  assert.strictEqual(seen.created.length, 1, "لا لوحةَ ثانية");
  // ‏reveal بلا عمود: إن سحبها المستخدمُ تبويبًا في مجموعته بقيت هناك.
  assert.deepStrictEqual(seen.reveals, [[]]);
});

test("‏[WEB-23] Escape يطلب من المضيف إغلاقَ اللوحة، ولا يرمي", () => {
  const els = page([{ ar: "مستودع", en: "repository" }], []);
  els.keydown("a");
  assert.deepStrictEqual(els.posted, [], "مفتاحٌ آخرُ لا يُغلق");
  els.keydown("Escape");
  assert.deepStrictEqual(els.posted, [{ type: "close" }], "خانةُ البحث فارغة: يغلق");
  els.keydown("Escape", { target: els.out });
  assert.deepStrictEqual(els.posted, [{ type: "close" }, { type: "close" }], "والتركيزُ في الجدول: يغلق");
  // والخانةُ غيرُ فارغة والتركيزُ خارجها: Escape للّوحة لا للبحث.
  els.q.value = "فرع";
  els.keydown("Escape", { target: els.out });
  assert.strictEqual(els.posted.length, 3, "في الجدول والخانةُ غيرُ فارغة: يغلق");
  assert.strictEqual(els.q.value, "فرع", "ولا يمسّ البحث");
});

test("‏[WEB-23] Escape في خانة البحث وفيها نصٌّ يمسحه أوّلًا ويعيد الجدول، والثانيةُ تغلق", () => {
  const els = page([{ ar: "مستودع", en: "repository" }, { ar: "فرع", en: "branch" }], []);
  els.q.value = "فرع";
  els.q.on.input[0]();
  assert.strictEqual(bodyRows(els.out).length, 1, "البحثُ يصفّي");
  els.keydown("Escape");
  assert.deepStrictEqual(els.posted, [], "الأولى لا تُغلق");
  assert.strictEqual(els.q.value, "", "بل تمسح البحث");
  assert.strictEqual(bodyRows(els.out).length, 2, "ويعود الجدولُ كاملًا");
  assert.strictEqual(els.count.textContent, "", "والعدّادُ الناطقُ يُفرَغ");
  els.keydown("Escape");
  assert.deepStrictEqual(els.posted, [{ type: "close" }], "والثانيةُ تغلق");
});

test("‏[WEB-23] Escape أثناء التركيب لا يمسح ولا يغلق: يُلغي التركيبَ وحدَه", () => {
  const els = page([{ ar: "مستودع", en: "repository" }], []);
  els.q.value = "مس";
  els.keydown("Escape", { isComposing: true });
  assert.deepStrictEqual(els.posted, []);
  assert.strictEqual(els.q.value, "مس");
});

test("‏[WEB-23] رسالةُ الإغلاق من الصفحة تُغلق اللوحةَ في المضيف", () => {
  const disposable = { dispose() {} };
  let handler = null, disposed = 0;
  const vscode = {
    ViewColumn: { Beside: -2 },
    workspace: { getConfiguration: () => ({ get: () => undefined }) },
    window: {
      showWarningMessage() {},
      createWebviewPanel: () => ({
        webview: { html: "", onDidReceiveMessage: (f) => { handler = f; return disposable; } },
        onDidDispose: () => disposable, reveal() {}, dispose: () => { disposed++; },
      }),
    },
  };
  const read = (f) => (f === H.GLOSSARY_FILE ? JSON.stringify({ terms: [{ ar: "مستودع", en: "repository" }] }) : null);
  new H.HelpPanel(vscode, {}, read).open();
  handler({ type: "other" });
  assert.strictEqual(disposed, 0);
  handler({ type: "close" });
  assert.strictEqual(disposed, 1);
});

test("‏[WEB-24] النائبُ على قدر الخانة: كاملٌ في العريض، وقصيرٌ في الضيّق والتلميحُ سطرٌ تحتها", () => {
  const wide = page([], []);
  assert.deepStrictEqual(wide.mqQuery, ["(max-width: 560px)"], "العتبةُ نفسُها التي تصير بها الصفوفُ بطاقات");
  assert.strictEqual(wide.q.placeholder, H.COPY.searchPlaceholder);
  wide.resize(true);
  assert.strictEqual(wide.q.placeholder, H.COPY.searchPlaceholderShort, "يتبدّل مع تضييق اللوحة");
  wide.resize(false);
  assert.strictEqual(wide.q.placeholder, H.COPY.searchPlaceholder, "ويعود مع توسيعها");
  assert.strictEqual(page([], [], { narrow: true }).q.placeholder, H.COPY.searchPlaceholderShort, "ويُفتح ضيّقًا قصيرًا");
  // القصيرُ والتلميحُ معًا يقولان ما يقوله الكامل، لا أقلّ.
  assert.ok(H.COPY.searchPlaceholder.startsWith(H.COPY.searchPlaceholderShort));
  assert.ok(H.COPY.searchPlaceholder.includes(H.COPY.searchHint.replace(/\.$/, "")));
});

test("‏[WEB-24] سطرُ التلميح يظهر في الضيّق وحدَه، ولا يُقرأ مرّتين", () => {
  const html = H.buildHtml([], []);
  assert.ok(html.includes(`<p id="hint" class="hint" aria-hidden="true">${H.COPY.searchHint}</p>`));
  assert.ok(/\n  \.hint \{ display: none;/.test(html), "مخفيٌّ في العريض");
  const m = /@media \(max-width: 560px\) \{([\s\S]*?)\n  \}/.exec(html);
  assert.ok(/\.hint \{ display: block; \}/.test(m[1]), "ظاهرٌ في الضيّق");
  assert.ok(html.includes(`aria-label="${H.COPY.searchPlaceholder}"`), "والخانةُ تُسمّى بالنصّ الكامل");
});

// ── [WEB-27] المدخلُ يطلب التبويب: رابطُ خطوة الاختصارات في الجولة يفتح على الاختصارات ──

const ROWS = { glossary: [{ ar: "مستودع", en: "repository" }], keys: [{ ar: "لوحة الأوامر", win: "Ctrl+Shift+P", mac: "Cmd+Shift+P", group: "عامّ" }] };

/** التبويبُ الظاهر: أيُّ زرٍّ محدَّد، وما يسمّي الجدولَ، وعنوانُ عموده الأوّل. */
function shownTab(els) {
  const table = els.out.children.find((c) => c.tagName === "TABLE");
  return {
    selected: ["t-glossary", "t-keys"].filter((id) => els[id].getAttribute("aria-selected") === "true"),
    labelledby: els.out.getAttribute("aria-labelledby"),
    firstColumn: table.children[0].children[0].textContent,
  };
}

test("‏[WEB-27] الصفحةُ تبدأ بالتبويب المطلوب، وبلا طلبٍ بالمصطلحات كما كانت", () => {
  assert.deepStrictEqual(shownTab(page(ROWS.glossary, ROWS.keys, { startTab: "keys" })),
    { selected: ["t-keys"], labelledby: "t-keys", firstColumn: H.COPY.colAction }, "طُلبت الاختصاراتُ فبدأت بغيرها");
  assert.deepStrictEqual(shownTab(page(ROWS.glossary, ROWS.keys)),
    { selected: ["t-glossary"], labelledby: "t-glossary", firstColumn: H.COPY.colTerm });
  // اسمٌ غيرُ معروفٍ لا يكسر الصفحة: تبدأ بالأوّل.
  assert.deepStrictEqual(shownTab(page(ROWS.glossary, ROWS.keys, { startTab: "x" })).selected, ["t-glossary"]);
});

test("‏[WEB-27] رسالةُ المضيف تبدّل التبويبَ في لوحةٍ مفتوحة، والبحثُ باقٍ؛ وغيرُها لا يغيّر شيئًا", () => {
  const els = page(ROWS.glossary, ROWS.keys);
  els.q.value = "لوحة";
  for (const bad of [{ type: "tab", tab: "x" }, { type: "tab", tab: "__proto__" }, { type: "other", tab: "keys" }, null]) {
    // صفحةٌ ترمي من رسالةٍ كهذه عطبٌ مثلُ تبديلها: كلاهما يُقال بالجملة نفسِها.
    try { els.message(bad); } catch (err) {
      assert.fail(`رسالةٌ غيرُ مقصودةٍ بدّلت التبويب (رمت): ${JSON.stringify(bad)} — ${err.message}`);
    }
    assert.deepStrictEqual(shownTab(els).selected, ["t-glossary"], `رسالةٌ غيرُ مقصودةٍ بدّلت التبويب: ${JSON.stringify(bad)}`);
  }
  els.message({ type: "tab", tab: "keys" });
  assert.deepStrictEqual(shownTab(els).selected, ["t-keys"], "رسالةُ التبويب لم تبدّله");
  assert.strictEqual(els.q.value, "لوحة", "تبديلُ التبويب مسح البحث");
});

test("‏[WEB-27] معاملُ الأمر: لا يُقبل إلّا تبويبٌ معروفٌ في كائن", () => {
  assert.strictEqual(H.requestedTab({ tab: "keys" }), "keys");
  assert.strictEqual(H.requestedTab({ tab: "glossary" }), "glossary");
  for (const bad of [undefined, null, "keys", ["keys"], { tab: "x" }, { tab: "__proto__" }, { tab: "constructor" }]) {
    assert.strictEqual(H.requestedTab(bad), null, JSON.stringify(bad));
  }
});

test("‏[WEB-27] المضيفُ يفتح على التبويب المطلوب، ومفتوحةً يرفعها ويرسل التبويب؛ وبلا طلبٍ لا يرسل شيئًا", () => {
  const { vscode, seen } = hostVscode();
  const read = (f) => (f === H.GLOSSARY_FILE ? JSON.stringify({ terms: ROWS.glossary }) : null);
  const p = new H.HelpPanel(vscode, {}, read);
  assert.strictEqual(p.open({ tab: "keys" }), true);
  assert.match(seen.panels[0].webview.html, /const START_TAB = "keys";/, "اللوحةُ لم تُبنَ على التبويب المطلوب");
  p.open();
  assert.deepStrictEqual(seen.posted, [], "فتحٌ بلا طلبٍ بدّل التبويب");
  p.open({ tab: "glossary" });
  assert.deepStrictEqual(seen.posted, [{ type: "tab", tab: "glossary" }], "اللوحةُ المفتوحة لم يصلها التبويبُ المطلوب");
  // وتُرفع كلَّ مرّة: رابطُ الجولة واللوحةُ خلف محرّرٍ آخر يُظهرها، لا يبدّل تبويبًا لا يُرى.
  assert.deepStrictEqual(seen.reveals, [[], []], "اللوحةُ المفتوحة لم تُرفع مع طلب التبويب");
  p.open({ tab: "x" });
  assert.strictEqual(seen.posted.length, 1, "تبويبٌ غيرُ معروفٍ أُرسل");
  assert.strictEqual(seen.created.length, 1);
});

test("‏[WEB-27] رابطُ خطوة الاختصارات في الجولة يطلب تبويبَ الاختصارات، كما يقرؤه VS Code", () => {
  const pkg = require("./package.json");
  const steps = pkg.contributes.walkthroughs.flatMap((w) => w.steps);
  const step = steps.find((st) => st.id === "mihrab.step.shortcuts");
  const link = /\(command:([A-Za-z0-9_.]+)\?([^)]*)\)/.exec(step.description);
  assert.ok(link, "الرابطُ بلا معامل");
  assert.strictEqual(link[1], H.OPEN_CMD);
  // كما في ‏runStepCommand في gettingStarted.ts: ‏decodeURIComponent ثمّ JSON.
  assert.strictEqual(H.requestedTab(JSON.parse(decodeURIComponent(link[2]))), "keys");
  // والخطوةُ تكتمل بالأمر نفسِه، والمعاملُ لا يمسّ اسمَه.
  assert.ok(step.completionEvents.includes("onCommand:" + H.OPEN_CMD));
});

test("‏[WEB-27] مدخلُ المكتب يمرّر معاملَ الأمر إلى اللوحة", () => {
  // لا مزيَّفَ لتنشيط المكتب (يلمس عشراتِ الواجهات)، فيُقرأ سطرُ التسجيل نفسُه: بلا تمريرٍ يضيع طلبُ التبويب
  // على المكتب وحدَه، والويبُ يمرّره (يحرسه ‏help-web.test.js).
  const src = require("node:fs").readFileSync(require("node:path").join(__dirname, "extension.js"), "utf-8");
  assert.match(src, /registerCommand\(OPEN_HELP_CMD,\s*\((\w+)\)\s*=>\s*helpPanel\.open\(\1\)\)/,
    "أمرُ المساعدة على المكتب لا يمرّر معاملَه");
});

test("‏[WEB-27] التركيزُ على زرّ تبويبٍ ينتقل إلى التبويب المختار، وفي خانة البحث يبقى فيها", () => {
  const els = page(ROWS.glossary, ROWS.keys);
  assert.strictEqual(FakeElement.active, els.q, "الخانةُ تأخذ التركيزَ عند الفتح");
  els.message({ type: "tab", tab: "keys" });
  assert.strictEqual(FakeElement.active, els.q, "تبديلُ التبويب أخذ التركيزَ من خانة البحث");
  els["t-keys"].focus();
  els.message({ type: "tab", tab: "glossary" });
  assert.strictEqual(FakeElement.active, els["t-glossary"], "التركيزُ بقي على زرٍّ صار غيرَ محدَّد");
});
