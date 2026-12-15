// نافذةُ محراب كما يستعملها المستخدم [UXJ-01]: فأرةٌ ولوحةُ مفاتيح عبر CDP، والقراءةُ لمعرفة الموضع وانتظار النتيجة وحدَهما.
// لا يُستدعى أمرٌ من الشيفرة ولا يُغيَّر DOM.
import { CDP, sleep } from "./harness.mjs";

export const PORT = 9555;
const MODS = { alt: 1, ctrl: 2, cmd: 4, shift: 8 };
const KEYS = { enter: [13, "Enter"], end: [35, "End"] };

/** دالّةٌ تُحقن في كلّ سؤال: العناصرُ الظاهرةُ التي تطابق المحدِّد، وفيها النصّ. التشكيلُ والعوازلُ لا تدخل في المقارنة. */
const FIND = `const clean = s => (s || "").replace(/[\\u064B-\\u0652\\u200B\\u200E\\u200F\\u2066-\\u2069]/g, "").replace(/\\s+/g, " ").trim();
const find = (sel, text, exact) => [...document.querySelectorAll(sel)].filter(e => {
  const r = e.getBoundingClientRect();
  return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden"
    && (!text || (exact ? clean(e.textContent) === clean(text) : clean(e.textContent + " " + (e.getAttribute("aria-label") || "")).includes(clean(text))));
});`;
const ask = body => `(() => { ${FIND} ${body} })()`;
const args = (sel, text, exact = false) => `${JSON.stringify(sel)}, ${JSON.stringify(text ?? "")}, ${exact}`;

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
    if (this.menuOpen) return;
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
    const ev = (type, extra) => this.cdp.cmd("Input.dispatchMouseEvent", { type, x, y, ...extra });
    await ev("mouseMoved"); await sleep(80);
    await ev("mousePressed", { button: "left", clickCount: 1 });
    await ev("mouseReleased", { button: "left", clickCount: 1 });
    await sleep(250);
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
