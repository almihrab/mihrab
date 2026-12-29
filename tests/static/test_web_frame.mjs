// [WEB-12] محرابُ المتصفّح لا يُقلِع داخل إطار: يُشغَّل `boot-early.js` و`boot.js` كما هما على صفحةٍ مزيّفة.
//
// منعُ الإطار سلوكٌ لا نصّ: سطرٌ مقلوبٌ أو إظهارٌ قبل الفحص أو `boot.js` يتجاهل العلَم يمرّ على كلّ
// قراءةٍ للشيفرة ويبقى المحرِّرُ قابلًا للتأطير. فيُنفَّذ الملفّان في `vm` على نافذةٍ عليا وعلى إطارٍ
// وعلى إطارٍ يرمي عند سؤال `top`، ويُقاس ما يراه الزائر: الصنفُ المخفي، والرسالةُ والرابط، وغيابُ
// آلة الحالة، واستيرادُ الحزمة. ومعه «نافذة جديدة» من ‏`boot.js` نفسِه [T442]. وما في index.html (الصنفُ وقاعدتُه و`<noscript>`) يُقرأ نصًّا.
//
//     node tests/static/test_web_frame.mjs
import { readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
const WEB = join(ROOT, "web");
const EARLY = readFileSync(join(WEB, "boot-early.js"), "utf8");
const BOOT = readFileSync(join(WEB, "boot.js"), "utf8");
const HTML = readFileSync(join(WEB, "index.html"), "utf8");

let ran = 0, bad = 0;
const TOTAL = 37;
function report(ok, msg) {
  ran++;
  if (!ok) bad++;
  console.log(`  ${ok ? "✅" : "❌"} ${msg}`);
}

// ── صفحةٌ مزيّفة: أدنى ما يلمسه `boot-early.js` ──
class El {
  constructor(tag, id) {
    this.tagName = tag.toUpperCase();
    this.id = id || "";
    this.children = [];
    this.attrs = {};
    this._text = "";
    this.className = "";
    this.href = ""; this.target = ""; this.rel = "";
  }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(""); }
  set textContent(v) { this._text = String(v); this.children = []; }
  set innerHTML(v) { this.textContent = ""; }
  appendChild(c) { this.children.push(c); return c; }
  setAttribute(n, v) { this.attrs[n] = String(v); }
  remove() {}
  focus() {}
  addEventListener() {}
  get classList() { const s = this; return { add(c) { s.className += " " + c; } }; }
  find(pred) { if (pred(this)) return this; for (const c of this.children) { const r = c.find(pred); if (r) return r; } return null; }
}

// `top`: ‏"self" نافذةٌ عليا، ‏"other" إطار، ‏"throw" إطارٌ يرمي سؤالُه.
function page(top) {
  const log = [];
  const boot = new El("div", "mihrab-boot");
  boot.appendChild(new El("div")).textContent = "محراب";
  const hint = boot.appendChild(new El("div", "mihrab-hint"));
  hint.textContent = "يُهيَّأ المحراب…";
  const pending = new Set(["mihrab-pending"]);
  const root = { classList: { remove(c) { log.push("reveal"); pending.delete(c); }, contains: (c) => pending.has(c) } };
  const timers = [];
  const g = {
    console: { error() {}, log() {} },
    URL,
    performance: { mark() {} },
    localStorage: { getItem() { return null; }, setItem() {} },
    location: { href: "https://app.example.test/web/?payload=x&folder=y#z", origin: "https://app.example.test", pathname: "/web/" },
    setTimeout(fn, ms) { timers.push([ms, fn]); return timers.length; },
    clearTimeout() {},
    addEventListener() {},
    document: {
      baseURI: "https://app.example.test/",
      documentElement: root,
      getElementById(id) { return id === "mihrab-boot" ? boot : id === "mihrab-hint" ? hint : null; },
      createElement(t) { return new El(t); },
      querySelector() { return null; },
    },
  };
  // ‏`window` كائنٌ مستقلّ لا السياقُ نفسُه: جالبٌ على كائن السياق لا يُستدعى من داخل `vm`
  // (قِيس: `window.top` يعيد قيمةً ولا يرمي)، فيمرّ فرعُ «السؤالُ يرمي» بلا اختبار.
  const win = {};
  win.self = win;
  const other = {};
  Object.defineProperty(win, "top", {
    get() {
      log.push("top");
      if (top === "throw") throw new Error("SecurityError");
      return top === "self" ? win : other;
    },
  });
  g.window = win;
  return { g, boot, pending, timers, log };
}

function runEarly(top) {
  const p = page(top);
  vm.runInNewContext(EARLY, p.g, { filename: "boot-early.js" });
  return p;
}

// ── ١) نافذةٌ عليا: يمضي الإقلاع ──
{
  const p = runEarly("self");
  report(p.g.__mihrabFramed === false, "نافذةٌ عليا ⇒ `__mihrabFramed` = false");
  report(!p.pending.has("mihrab-pending"), "نافذةٌ عليا ⇒ الصفحةُ تظهر (يُزال `mihrab-pending`)");
  report(!!p.g.__mihrabBoot, "نافذةٌ عليا ⇒ آلةُ الحالة تعمل (`__mihrabBoot`)");
  report(p.timers.some(([ms]) => ms === 120000), "نافذةٌ عليا ⇒ مهلةُ الإقلاع مضبوطة");
  report(!p.boot.find((e) => e.tagName === "A"), "نافذةٌ عليا ⇒ لا رسالةَ إطارٍ في شاشة الإقلاع");
}

// ── ٢) إطار: رسالةٌ ورابطٌ بدل المحرِّر ──
for (const top of ["other", "throw"]) {
  const what = top === "other" ? "إطار" : "إطارٌ يرمي سؤالُه عن `top`";
  const p = runEarly(top);
  const a = p.boot.find((e) => e.tagName === "A");
  report(p.g.__mihrabFramed === true, `${what} ⇒ \`__mihrabFramed\` = true`);
  report(!p.pending.has("mihrab-pending"), `${what} ⇒ الرسالةُ تظهر`);
  report(!!a && a.href === "https://app.example.test/web/" && a.target === "_blank"
    && /(^|\s)(noopener|noreferrer)(\s|$)/.test(a.rel),
    `${what} ⇒ رابطٌ إلى الصفحة نفسِها بلا استعلام المؤطِّر، في نافذةٍ جديدة بلا مقبضٍ إليه (href=${a && a.href}، rel=${a && JSON.stringify(a.rel)})`);
  report(!p.g.__mihrabBoot && p.timers.length === 0,
    `${what} ⇒ لا آلةَ حالة: لا مهلةَ ترسم فشلًا فوق الرسالة (${p.timers.length} مؤقّت)`);
}

// ── ٣) لا إظهارَ قبل القرار ──
for (const top of ["self", "other"]) {
  const p = runEarly(top);
  const iTop = p.log.indexOf("top"), iShow = p.log.indexOf("reveal");
  report(iTop >= 0 && iShow > iTop, `${top === "self" ? "نافذةٌ عليا" : "إطار"} ⇒ السؤالُ عن \`top\` قبل الإظهار (${p.log.join(" ← ")})`);
}

// ── ٤) ‏boot.js يستورد الحزمةَ على `false` صريحٍ وحده ──
async function runBoot(flag, over = {}) {
  let imports = 0, options;
  const g = {
    console: { error() {} },
    URL,
    __mihrabFramed: flag,
    _MIHRAB_PRODUCT: {},
    location: { origin: "https://app.example.test" },
    document: { baseURI: "https://app.example.test/", body: {}, querySelector() { return null; } },
    MutationObserver: class { observe() {} disconnect() {} },
    localStorage: { getItem() { return null; }, setItem() {} },
    __imp: async () => { imports++; return { create(_, o) { options = o; } }; },
    ...over,
  };
  if (flag === undefined) delete g.__mihrabFramed;
  const src = BOOT.replace("await import(", "await __imp(");
  if (src === BOOT) throw new Error("لا `await import(` في boot.js — الاختبارُ لا يرى الاستيراد");
  vm.runInNewContext(`(async () => {\n${src}\n})().catch((e) => { globalThis.__err = e; });`, g, { filename: "boot.js" });
  for (let i = 0; i < 20; i++) await new Promise((r) => setImmediate(r));
  return { imports, err: g.__err, options };
}
for (const [flag, want, what] of [[false, 1, "`false` (نافذةٌ عليا)"], [true, 0, "`true` (إطار)"],
                                  [undefined, 0, "غائب (لم يُنفَّذ boot-early.js)"]]) {
  const r = await runBoot(flag);
  report(r.imports === want && !r.err,
    `boot.js والعلَمُ ${what} ⇒ ${want ? "يستورد الحزمة" : "لا يستورد"} (${r.imports}${r.err ? "، " + r.err.message : ""})`);
}

// ── ٥) «نافذة جديدة» و«إغلاق المجلّد» [T442] ──
{
  class Store { constructor(o = {}) { this.m = { ...o }; } getItem(k) { return this.m[k] ?? null; } setItem(k, v) { this.m[k] = String(v); } removeItem(k) { delete this.m[k]; } }
  const opened = [], tab = (session, over = {}) => {
    const shared = new Store();
    const calls = { reload: 0 };
    const location = { origin: "https://app.example.test", pathname: "/web/", href: "https://app.example.test/web/?payload=x#z", reload() { calls.reload++; } };
    return runBoot(false, { location, sessionStorage: session, localStorage: shared, window: { open(url, target, features) { opened.push({ url, target, features, session: new Store(session.m) }); return over.blocked ? null : {}; } } })
      .then((r) => ({ ...r, session, shared, calls, open: r.options.workspaceProvider.open, payload: r.options.workspaceProvider.payload }));
  };
  const mine = () => new Store({ "mihrab.tabWindow": "empty-window" });
  const A = await tab(mine());
  report(A.payload === undefined && A.shared.m["mihrab.tabWindow.back.empty-window"] > 0, "علامةٌ أُعيد تحميلُها ⇒ بلا طلب، وتقول إنّها عائدة");
  report(await A.open(undefined, { payload: [["profile", "عمل"]] }) === true && opened.length === 1 && opened[0].target === "_blank"
    && opened[0].url === "https://app.example.test/web/", `«نافذة جديدة» ⇒ علامةٌ على الصفحة نفسِها بلا استعلامها (${opened[0]?.url})`);
  report(!/noopener|noreferrer/.test(opened[0]?.features ?? ""), "وبلا `noopener`: معه لا يصلها ما طُلب، ويبدو المتصفّحُ مانعًا");
  report(!("mihrab.newWindow" in A.session.m) && A.session.m["mihrab.tabWindow"] === "empty-window", "والعلامةُ الأولى بلا أثرٍ للطلب، ومعرّفُها باقٍ");
  const F = new Store(opened[0].session.m), put = F.setItem.bind(F); F.setItem = (k, v) => { if (k === "mihrab.tabWindow.opener") throw new Error("ممتلئ"); put(k, v); };
  const B = await tab(opened[0].session);
  report(JSON.stringify(B.payload) === '[["profile","عمل"]]', `والجديدةُ يصلها ما طُلب معها (${JSON.stringify(B.payload)})`);
  report(!("mihrab.tabWindow" in B.session.m) && !("mihrab.newWindow" in B.session.m) && Object.keys(B.shared.m).length === 0, "ولا تحمل معرّفَ صاحبتها، ولا الطلبَ إن أُعيد تحميلُها");
  report(B.session.m["mihrab.tabWindow.opener"] === "empty-window" && !("mihrab.tabWindow.opener" in A.session.m), "وتعرف من فتحها، فتبدأ فارغة [T746]");
  const E = await tab(F);
  report(JSON.stringify(E.payload) === '[["profile","عمل"]]' && !("mihrab.tabWindow" in E.session.m), "تخزينٌ ممتلئٌ ⇒ يصلها ما طُلب معها، ولا تحمل معرّفَ صاحبتها [T746]");
  const again = await tab(B.session);
  report(again.payload === undefined && B.session.m["mihrab.tabWindow.opener"] === "empty-window", "وإن أُعيد تحميلُها قبل أن تعمل الحزمة ⇒ تعرف من فتحها، ولا يُعاد ما طُلب [T746]");
  const C = await tab(mine(), { blocked: true });
  report(await C.open(undefined, undefined) === false && !("mihrab.newWindow" in C.session.m), "متصفّحٌ يمنع العلامات ⇒ `false`، فيظهر حوارُ المنبع");
  const n = opened.length;
  report(await A.open({ folderUri: {} }, {}) === false && opened.length === n && A.calls.reload === 0, "مجلّدٌ في علامةٍ أخرى ⇒ `false`: لا تُفتح علامةٌ بلا مجلّدها");
  report(await A.open({ folderUri: {} }, { reuse: true }) === false && A.calls.reload === 0, "مجلّدٌ في العلامة نفسِها ⇒ `false`: لا تُعاد الصفحةُ بلا مجلّدها");
  report(await A.open(undefined, { reuse: true }) === true && A.calls.reload === 1 && opened.length === n, "«إغلاق المجلّد» ⇒ إعادةُ تحميلٍ، لا علامةٌ ثانية");
  const D = await tab(new Store({ "mihrab.newWindow": "{" }));
  report(D.imports === 1 && !D.err && D.payload === undefined, "طلبٌ تالفٌ لا يوقف الإقلاع");
}

// ── ٦) ‏index.html: لا رسمَ قبل القرار، ولا صمتَ بلا جافاسكربت ──
const code = HTML.replace(/<!--[\s\S]*?-->/g, "");
const head = code.slice(0, code.indexOf("</head>"));
report(/<html\b[^>]*\bclass="[^"]*\bmihrab-pending\b/.test(code), "‏<html> يبدأ بالصنف `mihrab-pending`");
report(/<style>[\s\S]*html\.mihrab-pending\s*\{\s*visibility:\s*hidden;?\s*\}[\s\S]*?<\/style>/.test(head),
  "‏`html.mihrab-pending { visibility: hidden }` في ورقة الرأس");
const ns = (head.match(/<noscript>\s*<style>([\s\S]*?)<\/style>\s*<\/noscript>/) || [])[1] || "";
report(/html\.mihrab-pending\s*\{\s*visibility:\s*visible;?\s*\}/.test(ns),
  "‏`<noscript>` في الرأس يُظهر الصفحةَ بلا جافاسكربت");
report(/#mihrab-boot\s*\{\s*display:\s*none;?\s*\}/.test(ns),
  "‏`<noscript>` يُخفي شاشةَ الإقلاع: لا شريطَ ولا روابطَ في إطارٍ معزولٍ بلا سكربت");

report(ran + 1 === TOTAL, `عددُ الفحوص ثابت (${TOTAL})`);
console.log(`─── ${ran - bad}/${ran} ───`);
process.exit(bad ? 1 : 0);
