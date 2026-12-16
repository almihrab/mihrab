// نافذةُ محراب كما يستعملها المستخدم [UXJ-01]: فأرةٌ ولوحةُ مفاتيح عبر CDP، والقراءةُ لمعرفة الموضع وانتظار النتيجة وحدَهما.
// لا يُستدعى أمرٌ من الشيفرة ولا يُغيَّر DOM.
import { CDP, sleep } from "./harness.mjs";

export const PORT = 9555;
const MODS = { alt: 1, ctrl: 2, cmd: 4, shift: 8 };
const KEYS = { enter: [13, "Enter"], end: [35, "End"], home: [36, "Home"], escape: [27, "Escape"], backspace: [8, "Backspace"], ",": [188, "Comma"] };

/** دالّةٌ تُحقن في كلّ سؤال: العناصرُ الظاهرةُ التي تطابق المحدِّد، وفيها النصّ. التشكيلُ والعوازلُ لا تدخل في المقارنة. */
const FIND = `const clean = s => (s || "").replace(/[\\u064B-\\u0652\\u200B\\u200E\\u200F\\u2066-\\u2069]/g, "").replace(/\\s+/g, " ").trim();
const find = (sel, text, exact) => [...document.querySelectorAll(sel)].filter(e => {
  const r = e.getBoundingClientRect();
  return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden"
    && (!text || (exact ? clean(e.textContent) === clean(text) : clean(e.textContent + " " + (e.getAttribute("aria-label") || "")).includes(clean(text))));
});`;
const ask = body => `(() => { ${FIND} ${body} })()`;
const args = (sel, text, exact = false) => `${JSON.stringify(sel)}, ${JSON.stringify(text ?? "")}, ${exact}`;

/**
 * ما تقاطع من النصوص والأيقونات ⇒ ‏`["«البحث» × codicon-filter (16×18)"]`. وحافّتان تتلامسان ليستا تقاطعًا.
 * تُحقن في الصفحة بنصّها، فلا تستعمل شيئًا من خارجها.
 * @param {{ name: string, box: number[], id: number, of: number[] }[]} items ‏`box` ‏[x1, y1, x2, y2]، و`id` رقمُ عنصره، و`of` أرقامُ العناصر التي تحويه وهو منها: الأيقونةُ لا تتقاطع مع ما بداخلها.
 */
export function overlaps(items, slack = 2) {
  const found = [];
  for (const [i, a] of items.entries()) for (const b of items.slice(i + 1)) {
    const w = Math.min(a.box[2], b.box[2]) - Math.max(a.box[0], b.box[0]), h = Math.min(a.box[3], b.box[3]) - Math.max(a.box[1], b.box[1]);
    if (w > slack && h > slack && !a.of.includes(b.id) && !b.of.includes(a.id)) found.push(`${a.name} × ${b.name} (${Math.round(w)}×${Math.round(h)})`);
  }
  return found;
}

/** حكمُ القياس. جذرٌ لم يوجد لم يُقَس ⇒ ‏`overlaps: null`، لا قائمةٌ فارغة تُقرأ «سليم». تُحقن مثلَ `overlaps` وتستعملها. */
export function measuredIn(groups) {
  return { items: groups.reduce((n, g) => n + g.length, 0), overlaps: groups.length ? groups.flatMap(g => overlaps(g)) : null };
}
/** ما يُسأل عنه المتصفّحُ لقياس التراكب داخل كلّ ما يطابق `root`. */
export const collisionsIn = root => ask(`${BOXES} ${overlaps} ${measuredIn} return measuredIn(find(${args(root)}).map(boxes));`);

/** لقطاتٌ متباعدةٌ بالتساوي، فيها الأولى والأخيرة. */
export function spread(frames, n) {
  if (frames.length <= n) return frames;
  return Array.from({ length: n }, (_, i) => frames[Math.round(i * (frames.length - 1) / (n - 1))]);
}

/** يجمع النصوصَ والأيقوناتِ الظاهرةَ داخل `root`، مقصوصةً بما يقصّها، لتقيسها `overlaps`. */
const BOXES = `const boxes = root => {
  const ids = new Map(), id = e => ids.get(e) ?? (ids.set(e, ids.size + 1), ids.size);
  const up = e => { const a = []; for (; e && e !== root.parentElement; e = e.parentElement) a.push(e); return a; };
  const seen = e => up(e).every(x => { const c = getComputedStyle(x); return c.visibility !== "hidden" && c.display !== "none" && +c.opacity > 0.05; });
  const clip = (r, e) => {
    let b = [r.left, r.top, r.right, r.bottom];
    for (const x of up(e)) if (getComputedStyle(x).overflow !== "visible") { const c = x.getBoundingClientRect(); b = [Math.max(b[0], c.left), Math.max(b[1], c.top), Math.min(b[2], c.right), Math.min(b[3], c.bottom)]; }
    return b;
  };
  const out = [], add = (name, r, e) => { const box = clip(r, e); if (box[2] - box[0] > 1 && box[3] - box[1] > 1 && seen(e)) out.push({ name, box, id: id(e), of: up(e).map(id) }); };
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let t; (t = walk.nextNode());) {
    if (!clean(t.data)) continue;
    const r = document.createRange(), lines = []; r.selectNodeContents(t);
    // نصٌّ ملتفٌّ يُقاس سطرًا سطرًا: فراغُ آخر السطر ليس نصًّا. والسطرُ الواحدُ قطعٌ حين يختلط فيه الاتّجاهان.
    for (const q of r.getClientRects()) {
      const l = lines.find(l => Math.min(l.bottom, q.bottom) - Math.max(l.top, q.top) > q.height / 2);
      if (l) { l.left = Math.min(l.left, q.left); l.right = Math.max(l.right, q.right); l.top = Math.min(l.top, q.top); l.bottom = Math.max(l.bottom, q.bottom); }
      else lines.push({ left: q.left, right: q.right, top: q.top, bottom: q.bottom });
    }
    for (const l of lines) add("«" + clean(t.data).slice(0, 40) + "»", l, t.parentElement);
  }
  for (const e of root.querySelectorAll("[class*='codicon-'], img, svg")) add([...e.classList].find(c => c.startsWith("codicon-")) ?? e.tagName.toLowerCase(), e.getBoundingClientRect(), e);
  // نصُّ الحقل ليس في DOM: يُقاس بخطّه ويوضع حيث يبدأ.
  for (const e of root.querySelectorAll("input, textarea")) {
    const text = e.value || e.placeholder, c = getComputedStyle(e), r = e.getBoundingClientRect();
    if (!text || r.width < 20) continue;
    const g = document.createElement("canvas").getContext("2d"); g.font = c.font;
    const l = r.left + parseFloat(c.paddingLeft) + parseFloat(c.borderLeftWidth), end = r.right - parseFloat(c.paddingRight) - parseFloat(c.borderRightWidth), w = Math.min(g.measureText(text).width, end - l), rtl = c.direction === "rtl";
    add("حقل «" + clean(text).slice(0, 40) + "»", { left: rtl ? end - w : l, right: rtl ? end : l + w, top: r.top, bottom: r.bottom }, e);
  }
  return out;
};`;

export async function until(what, probe, ms = 15000, every = 250) {
  const end = Date.now() + ms;
  let last;
  for (;;) {
    try { const v = await probe(); if (v) return v; last = undefined; } catch (e) { last = e; }
    if (Date.now() > end) throw new Error(`لم يظهر بعد ${Math.round(ms / 1000)} ثانية: ${what}${last ? ` (${last.message})` : ""}`);
    await sleep(every);
  }
}

export const portAnswers = async () => { try { return (await fetch(`http://127.0.0.1:${PORT}/json/version`)).ok; } catch { return false; } };

export class App {
  constructor(cdp, desktop) { this.cdp = cdp; this.desktop = desktop; }
  static async attach(desktop, ms = 90000) {
    const cdp = await until("نافذة محراب", async () => {
      const c = await CDP.attach(PORT);
      if (await c.evaluate("!!document.querySelector('.monaco-workbench .part.activitybar')")) return c;
      c.close();
    }, ms, 1000);
    const app = new App(cdp, desktop);
    await cdp.evaluate(`(() => { const e = document.createElement('style'); e.textContent = ${JSON.stringify("/* \u2500\u2500 51. \u0623\u064a\u0642\u0648\u0646\u0627\u062a\u064f \u062d\u0642\u0644\u064e\u064a \u0628\u062d\u062b \u0627\u0644\u0625\u0636\u0627\u0641\u0627\u062a \u0648\u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a \u0641\u064a \u0622\u062e\u0631 \u0627\u0644\u062d\u0642\u0644 [RTL-6]. \u0627\u0644\u0645\u0646\u0628\u0639\u064f (\u200fextensionsViewlet.css \u0648settingsEditor2.css)\n   \u064a\u062b\u0628\u0651\u062a\u0647\u0627 \u0628\u0640\u200f`right: 0`\u060c \u0641\u0643\u0627\u0646\u062a \u0641\u064a \u0627\u0644\u0642\u0634\u0631\u0629 \u0627\u0644\u064a\u0645\u064a\u0646\u064a\u0651\u0629 \u0641\u0648\u0642 \u0623\u0648\u0651\u0644 \u0645\u0627 \u064a\u064f\u0643\u062a\u0628\u060c \u0648\u0639\u0628\u0627\u0631\u0629\u064f \u0639\u062f\u062f \u0627\u0644\u0646\u062a\u0627\u0626\u062c \u0641\u0648\u0642\u0647 \u0643\u0630\u0644\u0643. \u0648\u0627\u0644\u062d\u0642\u0644\u064f \u0623\u0636\u064a\u0642\u064f \u0645\u0646\n   \u062d\u0627\u0648\u064a\u062a\u0647 \u0628\u0642\u062f\u0631\u0647\u0627 (\u200f`layout` \u0641\u064a \u0627\u0644\u0645\u0644\u0641\u0651\u064a\u0646)\u060c \u0648\u064a\u0628\u062f\u0623 \u064a\u0645\u064a\u0646\u064b\u0627\u060c \u0641\u0645\u0643\u0627\u0646\u064f\u0647\u0627 \u0627\u0644\u0641\u0627\u0631\u063a\u064f \u064a\u0633\u0627\u0631\u064b\u0627: \u0627\u0644\u0625\u0632\u0627\u062d\u0629\u064f \u0648\u0627\u0644\u0647\u0648\u0627\u0645\u0634\u064f \u0648\u062d\u062f\u064e\u0647\u0627 \u062a\u0646\u062a\u0642\u0644.\n   \u0648\u0627\u0644\u0645\u062d\u062f\u0650\u0651\u062f\u064f \u0628\u0640`html[dir=\"rtl\"]` \u0643\u0627\u0644\u0642\u0633\u0645 50: \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a\u064f \u062a\u064f\u0641\u062a\u062d \u0641\u064a \u0646\u0627\u0641\u0630\u0629\u064d \u0645\u0633\u0627\u0639\u062f\u0629\u060c \u0648\u062d\u0627\u0648\u064a\u062a\u064f\u0647\u0627 \u062a\u0623\u062e\u0630 \u0627\u0644\u0623\u0635\u0646\u0627\u0641\u064e \u0628\u0644\u0627 `dir`. \u2500\u2500 */\nhtml[dir=\"rtl\"] .monaco-workbench .extensions-viewlet > .header > .extensions-search-container > .extensions-search-actions-container {\n\tright: auto;\n\tleft: 0;\n}\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor > .settings-header > .search-container > .search-container-widgets {\n\tright: auto;\n\tleft: 0;\n\tmargin-right: 0;\n\tmargin-left: 1px;\n}\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor > .settings-header > .search-container > .search-container-widgets > .settings-count-widget {\n\tmargin-right: 0;\n\tmargin-left: 3px;\n}\n\n/* \u2500\u2500 52. \u0633\u0647\u0645\u064f \u0627\u0644\u0642\u0648\u0627\u0626\u0645 \u0627\u0644\u0645\u0646\u0633\u062f\u0644\u0629 \u0641\u064a \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a \u0641\u064a \u0622\u062e\u0631\u0647\u0627 [RTL-6]. \u0627\u0644\u0645\u0646\u0628\u0639\u064f (\u200fstyle.css) \u064a\u062b\u0628\u0651\u062a\u0647 \u0628\u0640\u200f`right: 4px`\u060c \u0648\u062d\u0634\u0648\u0629\u064f \u0627\u0644\u0642\u0627\u0626\u0645\u0629\n   \u0647\u0646\u0627\u0643 \u0645\u062a\u0645\u0627\u062b\u0644\u0629 (\u200f`2px 6px`)\u060c \u0641\u0643\u0627\u0646 \u0641\u0648\u0642 \u0623\u0648\u0651\u0644 \u0627\u0644\u0642\u064a\u0645\u0629. \u0648\u0645\u0639\u0638\u0645\u064f \u0627\u0644\u0642\u0648\u0627\u0626\u0645 \u062e\u0627\u0631\u062c \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a \u064a\u062d\u062c\u0632 \u0644\u0647 \u200e20\u200e \u0625\u0644\u0649 \u200e24\u200e \u0646\u0642\u0637\u0629\u064b\n   \u064a\u0645\u064a\u0646\u064b\u0627 \u0628\u062d\u0634\u0648\u062a\u0647\u060c \u0641\u0646\u0642\u0644\u064f\u0647 \u0641\u064a\u0647\u0627 \u0648\u062d\u062f\u064e\u0647 \u064a\u0635\u0646\u0639 \u0627\u0644\u062a\u0631\u0627\u0643\u0628: \u0641\u0627\u0644\u0642\u0627\u0639\u062f\u0629\u064f \u0645\u0642\u0635\u0648\u0631\u0629\u064c \u0639\u0644\u0649 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a. \u2500\u2500 */\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor > .settings-body .select-container::after {\n\tright: auto;\n\tleft: 4px;\n}\n\n/* \u2500\u2500 53. \u0627\u0644\u0642\u064a\u0645\u064f \u0641\u064a \u0642\u0648\u0627\u0626\u0645 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a\u060c \u0648\u0627\u0644\u0634\u064a\u0641\u0631\u0629\u064f \u0641\u064a \u0648\u0635\u0641 \u0627\u0644\u0625\u0639\u062f\u0627\u062f\u060c \u062a\u064f\u0642\u0631\u0623 \u0628\u0627\u062a\u0651\u062c\u0627\u0647 \u0645\u062d\u062a\u0648\u0627\u0647\u0627 [RTL-7]. \u0643\u0644\u0627\u0647\u0645\u0627 \u0641\u064a \u0641\u0642\u0631\u0629\u064d \u064a\u0645\u064a\u0646\u064a\u0651\u0629\u060c \u0641\u0643\u0627\u0646\n   \u0646\u0645\u0637\u064f \u0627\u0644\u0627\u0633\u062a\u062b\u0646\u0627\u0621 \u064a\u064f\u0639\u0631\u064e\u0636 \u00abgit./**\u00bb \u0648\u0627\u0644\u0642\u064a\u0645\u0629\u064f \u0633\u0644\u064a\u0645\u0629\u060c \u0648\u0627\u0633\u0645\u064f \u0627\u0644\u0645\u0644\u0641\u0651 \u0641\u064a \u0627\u0644\u0648\u0635\u0641 \u00abgitignore.\u00bb. \u0648\u0627\u0644\u0639\u0632\u0644\u064f \u0648\u062d\u062f\u064e\u0647 \u0644\u0627 \u064a\u0643\u0641\u064a (\u0627\u0644\u0642\u0633\u0645 21):\n   \u064a\u064f\u0628\u0642\u064a \u0627\u062a\u0651\u062c\u0627\u0647\u064e \u0627\u0644\u0641\u0642\u0631\u0629 \u064a\u0645\u064a\u0646\u064a\u064b\u0651\u0627. \u0648`plaintext` \u064a\u0634\u062a\u0642\u0651\u0647 \u0645\u0646 \u0623\u0648\u0651\u0644 \u062d\u0631\u0641\u060c \u0648\u0645\u0627 \u0644\u0627 \u062d\u0631\u0641\u064e \u0641\u064a\u0647 (\u200f`**`) \u064a\u0628\u0642\u0649 \u0643\u0645\u0627 \u0647\u0648.\n   \u0648\u0627\u0644\u0645\u062d\u0627\u0630\u0627\u0629\u064f \u064a\u0645\u064a\u0646\u064b\u0627 \u0635\u0631\u064a\u062d\u0629: \u0628\u0644\u0627 \u0647\u0630\u0627 \u0627\u0644\u0633\u0637\u0631 \u064a\u0642\u0641\u0632 \u0627\u0644\u0646\u0645\u0637\u064f \u0627\u0644\u0644\u0627\u062a\u064a\u0646\u064a\u064f\u0651 \u0625\u0644\u0649 \u064a\u0633\u0627\u0631 \u0627\u0644\u062e\u0627\u0646\u0629 \u0628\u0639\u064a\u062f\u064b\u0627 \u0639\u0646 \u0639\u0645\u0648\u062f\u0647. \u0648\u0642\u0650\u064a\u0633 \u0627\u0644\u0642\u0635\u064f\u0651: \u0627\u0644\u0637\u0648\u064a\u0644\u064f\n   \u064a\u064f\u0642\u0635\u0651 \u0645\u0646 \u0622\u062e\u0631\u0647 \u0644\u0627 \u0645\u0646 \u0623\u0648\u0651\u0644\u0647. \u0648\u0627\u0644\u0645\u062d\u062f\u0650\u0651\u062f\u064f \u0628\u0640`html[dir=\"rtl\"]` \u0644\u0644\u0646\u0627\u0641\u0630\u0629 \u0627\u0644\u0645\u0633\u0627\u0639\u062f\u0629 \u0643\u0627\u0644\u0642\u0633\u0645 51. \u2500\u2500 */\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor .setting-item-list .setting-list-value,\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor .setting-item-list .setting-list-sibling,\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor .setting-item-list .setting-list-object-key,\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor .setting-item-list .setting-list-object-value {\n\tunicode-bidi: plaintext;\n\ttext-align: right;\n}\nhtml[dir=\"rtl\"] .monaco-workbench .settings-editor .setting-item-markdown code,\nhtml[dir=\"rtl\"] .monaco-workbench .select-box-description-markdown code {\n\tunicode-bidi: plaintext;\n}\n")}; document.head.append(e); })()`);
    // ويندوز لا ينقل التركيزَ إلى نافذةٍ فتحها مستخدمٌ آخر، فتُنقر بفأرة النظام في فراغ شريط الحالة كما يفعل صاحبُها.
    if (desktop.os === "win") desktop.click(...await cdp.evaluate("[screenX + innerWidth / 2, screenY + innerHeight - 20].map(Math.round)"));
    desktop.app = app;
    return app;
  }
  count(sel, text, exact) { return this.cdp.evaluate(ask(`return find(${args(sel, text, exact)}).length`)); }
  text(sel) { return this.cdp.evaluate(ask(`return clean(find(${args(sel)})[0]?.textContent)`)); }
  see(sel, text, ms, exact) { return until(text ? `«${text}» في ${sel}` : sel, () => this.count(sel, text, exact), ms); }
  gone(sel, text, ms) { return until(`اختفاء ${text ? `«${text}»` : sel}`, async () => !(await this.count(sel, text)), ms); }

  /** رسالةُ خطأٍ من محراب تُفسد أيَّ خطوةٍ ظهرت فيها. */
  async noErrors() {
    const said = await this.text(".notifications-toasts .notification-toast:has(.codicon-error)");
    if (said) throw new Error(`رسالةُ خطأٍ في محراب: ${said}`);
  }
  /** يُبعد المؤشّرَ قبل الصورة إلى حدّ النافذة: تلميحُ ما تحته يغطّي المحتوى. ولا يُبعَد عن قائمةٍ مفتوحة. */
  async rest() {
    if (this.menuOpen || this.hovering) return;
    const [x, y] = await this.cdp.evaluate("[innerWidth / 2, innerHeight - 2]");
    await this.cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x, y }); await sleep(500);
  }
  async click(sel, text, { ms, exact } = {}) {
    await this.see(sel, text, ms, exact);
    // الموضعُ يُقرأ بعد أن يثبت: قائمةٌ تنزلق أو تبويبٌ يُرسَم يغيّر ما تحت المؤشّر.
    let prev = "", at;
    await until(`ثبات موضع ${text || sel}`, async () => {
      at = await this.cdp.evaluate(ask(`const e = find(${args(sel, text, exact)})[0]; if (!e) return null; e.scrollIntoViewIfNeeded?.(); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]`));
      const same = at && String(at) === prev; prev = String(at); return same;
    }, 5000, 120);
    await this.clickAt(...at);
  }
  async clickAt(x, y) {
    this.hovering = false;
    const ev = (type, extra) => this.cdp.cmd("Input.dispatchMouseEvent", { type, x, y, ...extra });
    await ev("mouseMoved"); await sleep(80);
    await ev("mousePressed", { button: "left", clickCount: 1 });
    await ev("mouseReleased", { button: "left", clickCount: 1 });
    await sleep(250);
  }
  /** النصوصُ والأيقوناتُ المتقاطعةُ داخل كلّ ما يطابق `root`. قراءةٌ لا تغيّر شيئًا. */
  collisions(root) { return this.cdp.evaluate(collisionsIn(root)); }
  /** مراكزُ كلّ ما يطابق، بأسمائها. */
  places(sel) {
    return this.cdp.evaluate(ask(`return find(${args(sel)}).map(e => { const r = e.getBoundingClientRect(); return { name: clean(e.getAttribute("aria-label") || e.textContent || e.querySelector("[aria-label]")?.getAttribute("aria-label")).slice(0, 60), x: r.x + r.width / 2, y: r.y + r.height / 2, box: [r.left, r.top, r.right, r.bottom].map(Math.round) }; })`));
  }
  /** يقف بالمؤشّر على الموضع حتى يظهر ما يظهر، ويبقى عليه في الصورة. يُبعَد أوّلًا، فكلُّ تلميحٍ يبدأ من جديد. */
  async hover({ x, y }) {
    const move = (x, y) => this.cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
    this.hovering = false; await this.rest();
    for (const d of [6, 3, 0]) { await move(x + d, y); await sleep(40); }
    this.hovering = true; await sleep(1500);
  }
  /**
   * التلميحُ الظاهر ونصُّه: أخارجٌ عن النافذة؟ أيغطّي ما تحته؟ و`native` نصُّ تلميحٍ يرسمه النظامُ لا محراب (‏`title`):
   * ليس في الصفحة، فلا يُعرف أظهر ولا أين.
   */
  tip({ x, y, box }) {
    return this.cdp.evaluate(ask(`const t = find(".monaco-hover, .workbench-hover")[0], title = document.elementFromPoint(${x}, ${y})?.closest("[title]")?.title;
      if (!t) return { tip: "", ...(title ? { native: clean(title).slice(0, 200) } : {}) };
      const r = t.getBoundingClientRect(), b = ${JSON.stringify(box)}, over = (a, b, c, d) => Math.max(0, Math.min(b, d) - Math.max(a, c));
      return { tip: clean(t.textContent).slice(0, 200), box: [r.left, r.top, r.right, r.bottom].map(Math.round),
        outside: r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight, covers: over(r.left, r.right, b[0], b[2]) * over(r.top, r.bottom, b[1], b[3]) > 4 }`));
  }
  async drag(from, to) {
    this.hovering = false;
    const ev = (type, [x, y], extra) => this.cdp.cmd("Input.dispatchMouseEvent", { type, x, y, button: "left", ...extra });
    await this.cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: from[0], y: from[1] }); await sleep(400);
    await ev("mousePressed", from, { buttons: 1, clickCount: 1 });
    for (let i = 1; i <= 12; i++) { await ev("mouseMoved", [from[0] + (to[0] - from[0]) * i / 12, from[1] + (to[1] - from[1]) * i / 12], { buttons: 1 }); await sleep(30); }
    await ev("mouseReleased", to, { clickCount: 1 });
  }
  /** يصوّر ما ترسمه النافذةُ أثناء `act` وبعده ⇒ لقطاتٌ بزمنها من بدء `act`، والسالبُ قبلَه. صورةُ النظام أبطأُ من الحركة، فهذه من داخل النافذة. */
  async film(act, { after = 900, most = 8 } = {}) {
    const frames = [], ws = this.cdp.ws; let t = Date.now();
    const on = e => {
      const m = JSON.parse(e.data);
      if (m.method !== "Page.screencastFrame") return;
      frames.push({ at: Date.now(), data: Buffer.from(m.params.data, "base64") });
      this.cdp.cmd("Page.screencastFrameAck", { sessionId: m.params.sessionId }).catch(() => {});
    };
    ws.addEventListener("message", on);
    try {
      await this.cdp.cmd("Page.startScreencast", { format: "jpeg", quality: 80 }); await sleep(300);
      t = Date.now(); await act(); await sleep(after);
    } finally { ws.removeEventListener("message", on); await this.cdp.cmd("Page.stopScreencast").catch(() => {}); }
    return spread(frames, most).map(({ at, data }) => ({ ms: at - t, data }));
  }
  /** ‏`press("ctrl+s")`؛ و`mod` يصير cmd على ماك وctrl على غيره. */
  async press(combo) {
    const parts = combo.replace("mod", this.desktop.mod).split("+"), k = parts.pop();
    const [vk, code] = KEYS[k] ?? [k.toUpperCase().charCodeAt(0), `Key${k.toUpperCase()}`];
    const p = { windowsVirtualKeyCode: vk, code, key: KEYS[k] ? code : k, modifiers: parts.reduce((m, x) => m | MODS[x], 0) };
    await this.cdp.cmd("Input.dispatchKeyEvent", { type: k === "enter" ? "keyDown" : "rawKeyDown", ...p, ...(k === "enter" ? { text: "\r" } : {}) });
    await this.cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", ...p });
    await sleep(200);
  }
  /** يُدخل النصَّ سطرًا سطرًا دفعةً واحدة، لا مفتاحًا مفتاحًا: أحداثُ المفاتيح لا تُختبر هنا. */
  async type(text) {
    for (const [i, line] of text.split("\n").entries()) {
      if (i) await this.press("enter");
      if (line) await this.cdp.cmd("Input.insertText", { text: line });
      await sleep(120);
    }
  }
  /** يكتب حرفًا حرفًا كما تكتب اليد، فيمرّ كلُّ حرفٍ بمعالجة المفاتيح وبما يتغيّر أثناء الكتابة. */
  async typeKeys(text) {
    for (const c of text) {
      await this.cdp.cmd("Input.dispatchKeyEvent", { type: "keyDown", key: c, text: c, unmodifiedText: c }); await this.cdp.cmd("Input.dispatchKeyEvent", { type: "keyUp", key: c });
      await sleep(15);
    }
  }
  /** ما في الحقل `sel` والمؤشّرُ فيه: حقلٌ عاديّ، أو محرّرٌ صغير. وإن كان المؤشّرُ في غيره فلا شيء. */
  focused(sel) {
    return this.cdp.evaluate(ask(`const a = document.activeElement; if (!find(${args(sel)}).some(e => e.contains(a))) return ""; return clean(a?.value || a?.closest(".monaco-editor")?.querySelector(".view-lines")?.textContent)`));
  }
  /** نصُّ المحرّر المعروض سطرًا سطرًا، بترتيب موضعه لا بترتيبه في DOM. */
  editorText() {
    return this.cdp.evaluate(ask(`return find(".editor-instance .view-line").map(e => [e.getBoundingClientRect().y, e.textContent.replace(/\\u00a0/g, " ").replace(/\\u200b/g, "")]).sort((a, b) => a[0] - b[0]).map(x => x[1]).join("\\n")`));
  }
  /**
   * بندٌ في شريط القوائم بنصّه كاملًا، أو بجزءٍ منه: ‏`{ has: "ملفي" }`. داخل النافذة على ويندوز ولينكس، ومن النظام على ماك.
   * والقائمةُ تُصوَّر بـ`shot` وهي مفتوحةٌ قبل النقر الأخير.
   */
  async menu(shot, ...path) {
    this.menuOpen = true;
    try {
      if (this.desktop.os === "mac") return await this.desktop.menu(shot, ...path);
      await this.click(".menubar .menubar-menu-button", path[0]);
      for (const item of path.slice(1)) {
        const at = [".monaco-menu .action-item:not(.disabled) .action-label", item.has ?? item], exact = !item.has;
        if (item === path.at(-1)) { await this.see(...at, undefined, exact); await sleep(400); await shot(); }
        await this.click(...at, { exact });
      }
    } finally { this.menuOpen = false; }
  }
  /** يكتب ما يصفّي القائمة ثمّ ينقر السطر، فالقوائمُ الطويلة لا تُرسَم كلُّها. */
  async choose(row) {
    const list = ".quick-input-widget .quick-input-list .monaco-list-row";
    await this.see(list); await this.type(row); await this.see(list, row);
    // ‏«LF» جزءٌ من «CRLF»: الاسمُ المطابقُ كاملًا أولى.
    const name = `${list} .label-name`;
    await (await this.count(name, row, true) ? this.click(name, row, { exact: true }) : this.click(list, row));
  }
  /** ما يقوله مركزُ الإشعارات بنقر الجرس: إشعارٌ بأزرارٍ يختفي وحدَه بعد ثوانٍ ويبقى فيه، فغيابُه عن الشاشة ليس دليلًا. */
  async notices() {
    const bell = '.part.statusbar .statusbar-item[id="status.notifications"] a', center = ".notifications-center.visible";
    if (!await this.count(center)) await this.click(bell);
    await this.see(center); await sleep(600);
    return this.text(center);
  }
  async quit() {
    if (!this.desktop.running()) throw new Error("انتهى محرابٌ قبل أن يُغلَق");
    await this.noErrors();
    if (this.desktop.os === "mac") this.desktop.key("cmd", "q");
    else await this.click(".part.titlebar .window-controls-container .window-close");
    this.desktop.app = null; this.cdp.close();
    await until("إغلاق محراب", async () => !(await portAnswers()) && !this.desktop.running(), 30000, 500);
  }
}
