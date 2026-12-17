// ‏r06 أوّلُ ملفّ [UXJ-01]: المبتدئةُ تريد أن تكتب وتحفظ وتجد ما كتبت. تستعمل القوائمَ لا الاختصارات، فهي لا تعرفها بعد.
import { readFileSync } from "node:fs";
import { sleep } from "./harness.mjs";
import { App, until } from "./app.mjs";

const NAME = "ملفي الاول.txt", TEXT = "السلام عليكم\nهذا أول ملف لي في Mihrab 2026";
const TAB = ".part.editor .tabs-container > .tab", STATUS = id => `.part.statusbar .statusbar-item[id="status.editor.${id}"] a`;
const DIALOG = ".monaco-dialog-box";
const SAVE_AS = "حفظ باسم";

export default async function (step, { desktop, installed }) {
  let app, file, before;
  const opened = async () => {
    await until("نافذة الحفظ", () => desktop.dialogs(SAVE_AS) > before, 15000, 800).catch(e => { throw new Error(`${e.message}. النوافذ: ${desktop.windows().join(" | ")}`); });
    await sleep(2000);
  };
  const disk = () => readFileSync(file, "utf8"), disk16 = () => readFileSync(file, "utf16le");
  const saved = what => until(what, () => disk().replace(/\r\n/g, "\n") === TEXT, 10000);

  await step("new-file", { goal: "أن تبدأ ملفًّا جديدًا", expect: "تبويبٌ فارغٌ جديدٌ والمؤشّرُ فيه يمينًا" }, async s => {
    await desktop.launch(installed, "r06"); app = await App.attach(desktop); await app.see(".gettingStartedContainer", "", 30000); await sleep(3000);
    s.did("ملف، ثمّ «ملف نصي جديد»"); await app.menu(s.shot, "ملف", "ملف نصي جديد"); await app.see(`${TAB}.active`, "Untitled-1"); await sleep(800);
    // تلميحُ الملفّ الفارغ: صناديقُه وصندوقُ المؤشّر والنصّ وما يقصّه.
    await s.measure({ what: "تلميح الملفّ الفارغ" }, () => app.cdp.evaluate(`(() => {
      const box = e => { if (!e) return null; const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        return { tag: e.tagName + "." + [...e.classList].join("."), x: Math.round(r.x), r: Math.round(r.right), w: Math.round(r.width), sw: e.scrollWidth, dir: c.direction, ov: c.overflow, pos: c.position, st: e.getAttribute("style"), txt: (e.textContent || "").slice(0, 80) }; };
      const ed = document.querySelector(".editor-group-container.active .monaco-editor");
      const hint = ed?.querySelector(".empty-editor-hint");
      const kids = hint ? [...hint.querySelectorAll("*")].slice(0, 12).map(box) : [];
      return { hint: box(hint), parent: box(hint?.parentElement), kids, cursor: box(ed?.querySelector(".cursors-layer .cursor")),
        lines: box(ed?.querySelector(".view-lines")), guard: box(ed?.querySelector(".overflow-guard")), scrollable: box(ed?.querySelector(".lines-content")), editor: box(ed) };
    })()`));
  });
  await step("write", { goal: "أن تكتب سطرين فيهما عربيّةٌ وإنجليزيّةٌ وأرقام", expect: "السطران من اليمين، والكلمةُ الإنجليزيّةُ والرقمُ في موضعهما" }, async s => {
    s.did("كتابةُ السطرين"); await app.type(TEXT);
    await until("ظهور ما كُتب", async () => (await app.editorText()) === TEXT, 8000);
  });
  await step("save-dialog", { goal: "أن تحفظه", expect: "نافذةُ الحفظ من النظام، وفيها اسمٌ مقترح" }, async s => {
    before = desktop.dialogs(SAVE_AS); s.did("ملف، ثمّ «حفظ»"); await app.menu(s.shot, "ملف", "حفظ"); await opened();
  });
  await step("save-cancel", { goal: "أن تتراجع عن الحفظ", expect: "تعود إلى الملفّ، وما كتبته باقٍ غيرَ محفوظ" }, async s => {
    s.did("Escape"); desktop.focusFileName(); desktop.key("", "escape");
    await until("إغلاق نافذة الحفظ", () => desktop.dialogs(SAVE_AS) <= before, 8000, 700); await sleep(800);
    await app.see(`${TAB}.active.dirty`); if (await app.editorText() !== TEXT) throw new Error("تغيّر النصُّ بعد إلغاء الحفظ");
  });
  await step("save-arabic-name", { goal: "أن تحفظه باسمٍ عربيّ", expect: "الاسمُ العربيُّ في التبويب، ولا علامةَ «غير محفوظ»" }, async s => {
    s.did("ملف، ثمّ «حفظ»"); await app.menu(s.shot, "ملف", "حفظ"); await opened(); desktop.focusFileName();
    s.did(`كتابةُ الاسم «${NAME}»`); desktop.key(desktop.mod, "a"); await sleep(700); desktop.type(NAME); await sleep(800); await s.shot();
    // ‏Enter لا يضغط «Save» في نافذة GTK التي يفتحها Electron، فيُضغط الزرُّ بحرفه.
    if (desktop.os === "linux") { s.did("Alt+S"); desktop.key("alt", "s"); } else { s.did("Enter"); desktop.key("", "enter"); }
    await app.see(`${TAB}.active:not(.dirty)`, NAME);
    file = await until(`الملفّ «${NAME}» على القرص`, () => desktop.findFile(NAME)); await saved("النصّ نفسه في الملفّ"); await sleep(1500);
  });
  await step("close-tab", { goal: "أن تغلقه", expect: "يُغلق التبويبُ بلا سؤالٍ لأنّه محفوظ" }, async s => {
    s.did("نقرُ × على التبويب"); await app.click(`${TAB}.active .tab-actions .action-label`); await app.gone(TAB, NAME);
  });
  await step("open-recent", { goal: "أن تجد ما كتبت", expect: "الملفُّ باسمه في «فتح العناصر الأخيرة»، وفيه ما كتبته. وإن سُئلت عن الثقة فالسؤالُ مفهومٌ لمن كتب الملفَّ بنفسه" }, async s => {
    s.did(`ملف، ثمّ «فتح العناصر الأخيرة»، ثمّ «${NAME}»`); await app.menu(s.shot, "ملف", "فتح العناصر الأخيرة", { has: NAME });
    await until("الملفّ أو سؤال الثقة", async () => await app.count(`${TAB}.active`, NAME) || await app.count(DIALOG));
    if (await app.count(DIALOG)) { await sleep(800); await s.shot(); s.did("«فتح» في سؤال الثقة"); await app.click(`${DIALOG} .monaco-button`, "فتح", { exact: true }); }
    await app.see(`${TAB}.active`, NAME); await until("النصّ كما حُفظ", async () => (await app.editorText()) === TEXT, 8000);
  });
  for (const [id, title, rows, now, onDisk] of [
    ["mode", "اللغة", ["Markdown"], /Markdown/],
    ["indentation", "الإزاحة", ["مسافة بادئة بالمسافات", "2"], /2/],
    ["encoding", "الترميز", ["حفظ بالترميز", "UTF-16 LE"], /UTF-16 LE/, () => disk16().startsWith("\uFEFF")],
    ["eol", "نهاية السطر", [desktop.os === "win" ? "LF" : "CRLF"], desktop.os === "win" ? /^LF/ : /CRLF/, () => disk16().includes("\r\n") === (desktop.os !== "win")],
  ]) await step(`status-${id}`, { goal: `أن تفهم «${title}» في شريط الحالة وتغيّرها`, expect: "قائمةٌ بالعربيّة تقول ما الاختيار، ثمّ يتغيّر البندُ في الشريط" }, async s => {
    s.did(`نقرُ بند ${title}`); await app.click(STATUS(id));
    for (const r of rows) { await app.see(".quick-input-widget .monaco-list-row"); await sleep(600); await s.shot(); s.did(`اختيارُ «${r}»`); await app.choose(r); }
    await sleep(1200); await until(`تغيّر بند ${title}`, async () => now.test(await app.text(STATUS(id)) ?? ""), 8000);
    // الشريطُ يقول ما اختير، والملفُّ يقول ما حُفظ.
    if (onDisk) { s.did("ملف، ثمّ «حفظ»"); await app.menu(s.shot, "ملف", "حفظ"); await app.see(`${TAB}.active:not(.dirty)`); await until(`${title} في الملفّ نفسِه`, onDisk, 8000); }
  });
  await step("auto-save", { goal: "أن يُحفظ ما تكتبه وحدَه", expect: "بعد تفعيله لا تبقى علامةُ «غير محفوظ»" }, async s => {
    s.did("ملف، ثمّ «حفظ تلقائي»"); await app.menu(s.shot, "ملف", "حفظ تلقائي");
    const size = readFileSync(file).length; await app.click(".editor-instance .view-line"); await app.press("end"); s.did("كتابةُ كلمة"); await app.type(" تم");
    await until("حفظ الكلمة بلا أمر", () => readFileSync(file).length > size, 8000); await app.see(`${TAB}.active:not(.dirty)`);
  });
  await step("close", { goal: "أن تغلق محرابًا مطمئنّة", expect: "يُغلق بلا سؤال" }, async s => { s.did("إغلاقُ النافذة"); await app.quit(); });
}
