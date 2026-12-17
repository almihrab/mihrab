// ‏m9 مسحُ التفاعل [UXJ-01]: ما لا تراه صورةٌ ساكنة. ما يظهر حين يقف المؤشّر، وما يتحرّك، وما يحدث في الحقل والنصُّ يطول.
// لا يحكم على الحسن: التراكبُ والتلميحُ يُقاسان في measured.json، واللقطاتُ تُراجَع. ويفشل ما لم يعمل: حقلٌ لم يقبل الكتابة، أو شريطٌ لم يُفتح.
import { sleep } from "./harness.mjs";
import { App, until } from "./app.mjs";

const SHORT = "بحث", LONG = " عن نص طويل فيه English words ورقم 2026 ثم كلام آخر يكمله حتى يزيد على عرض أوسع حقل في النافذة كلها ولا يبقى في آخره موضع لحرف واحد فيظهر ما يفعله الحقل حين يضيق بما فيه ويمضي المستخدم في الكتابة";
const ICON = n => `.part.activitybar .action-label[class*="${n}-view-icon"]`, SIDEBAR = ".part.sidebar .composite.viewlet";
const QUICK = ".quick-input-widget", FIND = ".editor-widget.find-widget";

/** ما يقف عليه المؤشّر: المعرّف، والعنوان، والمحدِّد، وأكثرُ ما يُصوَّر منه. */
const HOVERS = [
  ["activity", "أيقونات الشريط الجانبيّ", ".part.activitybar .action-item .action-label", 7],
  ["title", "أزرار شريط العنوان", ".part.titlebar .titlebar-right .action-label, .part.titlebar .action-toolbar-container .action-label, .part.titlebar .command-center .action-item:not(:has(.action-item))", 7],
  ["menu", "أسماء القوائم", ".menubar .menubar-menu-button", 3],
  ["welcome", "روابط الترحيب وبطاقاته", ".gettingStartedContainer .start-container .button-link, .gettingStartedContainer .getting-started-category", 3],
  ["tab", "التبويب وزرّ إغلاقه", ".part.editor .tabs-container > .tab, .part.editor .tabs-container > .tab .action-label", 2],
  ["status", "بنود شريط الحالة", ".part.statusbar .statusbar-item a", 4],
];

export default async function (step, { desktop, installed }) {
  let app;
  const reduced = () => app.cdp.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches");
  /** ‏[المعرّف، العنوان، كيف يُبلَغ، الحقل، ما يُقاس فيه التراكب، ما يُفعل بعده]. */
  const FIELDS = [
    ["search", "البحث في الملفّات", () => app.click(ICON("search")), ".search-view .search-container textarea", ".search-view .search-widget"],
    ["replace", "الاستبدال", () => {}, ".search-view .replace-container textarea", ".search-view .search-widget"],
    ["extensions", "بحث الإضافات", () => app.click(ICON("extensions")), ".extensions-viewlet .suggest-input-container", ".extensions-viewlet > .header"],
    ["quick", "مربّع البحث في شريط العنوان", () => app.click(".part.titlebar .command-center .command-center-center"), `${QUICK} .quick-input-box input`, `${QUICK} .quick-input-header`, () => app.press("escape")],
    ["settings", "بحث الإعدادات", () => app.press("mod+,"), ".settings-editor .suggest-input-container", ".settings-editor > .settings-header", async () => { await app.press("escape"); await app.gone(".settings-editor"); }],
    ["find", "البحث في ملفٍّ مفتوح", async () => { await app.press("mod+n"); await app.see(".part.editor .tab.active", "Untitled-1"); await sleep(800); await app.press("mod+f"); }, `${FIND} .find-part textarea`, FIND],
  ];

  await step("open", { goal: "أن تفتح محرابًا", expect: "صفحةُ الترحيب" }, async s => {
    s.did("فتحُ محراب، ثمّ «رجوع»"); await desktop.launch(installed, "m9"); app = await App.attach(desktop);
    // عدّاءاتُ ويندوز وماك تطفئ حركةَ النظام، فيُسكِت محرابٌ حركتَه كلَّها. ومعظمُ المستخدمين لم يطفئوها.
    await s.measure({}, async () => ({ systemReducesMotion: await reduced() }));
    await app.cdp.cmd("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "no-preference" }] });
    await app.see(".gettingStartedContainer", "", 30000); await sleep(3000);
    await app.click(".gettingStartedContainer .prev-button"); await app.see(".gettingStartedContainer .gettingStartedSlideCategories .getting-started-category"); await sleep(1000);
  });

  for (const [id, title, sel, most] of HOVERS) await step(`hover-${id}`, { goal: `أن تعرف ما هذا بالوقوف عليه: ${title}`, expect: "تلميحٌ بالعربيّة قربَ ما يقف عليه المؤشّر، داخل النافذة ولا يغطّيه، أو تغيّرُ لونٍ يقول إنّه يُنقر" }, async s => {
    await app.see(sel);
    for (const at of (await app.places(sel)).slice(0, most)) {
      s.did(`الوقوفُ على «${at.name}»`); await app.hover(at); await s.shot();
      await s.measure({ on: at.name }, async () => { const got = await app.tip(at); return got.tip ? { ...got, ...await app.collisions(".monaco-hover, .workbench-hover") } : got; });
    }
  });

  await step("motion-sidebar", { goal: "أن تُظهر الشريطَ الجانبيَّ وتخفيه", expect: "يظهر يمينًا ويختفي بلا ومضةٍ ولا قفزةٍ في بقيّة النافذة" }, async s => {
    await s.measure({}, async () => ({ reducedMotion: await reduced() }));
    for (const name of ["open", "close", "reopen"]) {
      s.did(`نقرُ أيقونة المستكشف: ${name}`); s.film(name, await app.film(() => app.click(ICON("explorer"))));
      await (name === "close" ? app.gone(SIDEBAR) : app.see(SIDEBAR));
    }
  });
  await step("motion-resize", { goal: "أن توسّع الشريطَ الجانبيّ بالسحب", expect: "يتّسع مع المؤشّر، وما فيه يتبعه بلا قصٍّ ولا تراكب" }, async s => {
    const width = async () => { const [p] = await app.places(".part.sidebar"); return p.box; };
    const [left, top, right, bottom] = await width(), y = (top + bottom) / 2;
    // حدُّ الشريط هو الذي يلي المحرّر: يسارُه حين يكون الشريطُ يمينًا.
    s.did("سحبُ حدّ الشريط 160 نقطةً نحو المحرّر"); s.film("drag", await app.film(() => app.drag([left - 1, y], [left - 161, y])));
    const after = await width(), grew = after[2] - after[0] - (right - left);
    await s.measure({ grew }); if (grew < 80) throw new Error(`لم يتّسع الشريطُ مع السحب: ${grew} نقطة`);
    // عناوينُ بطاقات الجولات والمحرّرُ ضيّق: هل تظهر كاملة؟
    await s.measure({ what: "عناوين بطاقات الترحيب" }, () => app.cdp.evaluate(`[...document.querySelectorAll(".gettingStartedSlideCategories .getting-started-category .category-title")].map(e => {
      const r = e.getBoundingClientRect(), c = getComputedStyle(e);
      return { text: e.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), sw: e.scrollWidth, cw: e.clientWidth, cut: e.scrollWidth > e.clientWidth + 1, ws: c.whiteSpace, to: c.textOverflow }; })`));
    await s.shot();
  });
  await step("motion-quick", { goal: "أن تفتح مربّعَ البحث وتغلقه", expect: "تظهر القائمةُ في موضعها دفعةً واحدة" }, async s => {
    s.did("نقرُ مربّع البحث"); s.film("open", await app.film(() => app.click(".part.titlebar .command-center .command-center-center"))); await app.see(QUICK); await s.shot();
    // الفأرةُ باقيةٌ حيث نقرت، وتتحرّك قليلًا كما تتحرّك اليد: أيظهر تلميحٌ بعد مهلته فوق القائمة؟
    const [mx, my] = await app.cdp.evaluate(`(() => { const r = document.querySelector("${QUICK} .quick-input-box input").getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
    for (const dx of [0, 3, 6]) { await app.cdp.cmd("Input.dispatchMouseEvent", { type: "mouseMoved", x: mx + dx, y: my }); await sleep(80); }
    await sleep(2500); await s.measure({ what: "تلميحٌ فوق مربّع البحث" }, () => app.cdp.evaluate(`[...document.querySelectorAll(".monaco-hover, .workbench-hover")].filter(e => e.getBoundingClientRect().width > 0).map(e => e.innerText.trim().slice(0, 80))`)); await s.shot();
    s.did("Escape"); s.film("close", await app.film(() => app.press("escape"))); await app.gone(QUICK);
  });
  await step("motion-panel", { goal: "أن تفتح اللوحةَ السفلى وتغلقها", expect: "تظهر من الأسفل ولا تقفز صفحةُ الترحيب" }, async s => {
    s.did("اختصارُ اللوحة"); s.film("open", await app.film(() => app.press("mod+j"), { after: 2500 })); await app.see(".part.panel"); await s.shot();
    // تلميحُ الطرفيّة: صناديقُه وصندوقُ الشاشة، لنعرف من أين يبدأ القصّ.
    await s.measure({ what: "تلميح الطرفيّة" }, () => app.cdp.evaluate(`(() => {
      const box = e => { if (!e) return null; const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        return { x: Math.round(r.x), r: Math.round(r.right), w: Math.round(r.width), sw: e.scrollWidth, dir: c.direction, ov: c.overflow, pad: c.paddingLeft + "/" + c.paddingRight, bs: c.boxSizing, st: e.getAttribute("style") }; };
      const hint = document.querySelector(".part.panel .xterm-decoration.terminal-initial-hint") || document.querySelector(".part.panel .terminal-initial-hint");
      const q = s => box(document.querySelector(".part.panel " + s));
      return { hint: box(hint), inner: box(hint?.firstElementChild), text: box(hint?.querySelector(".terminal-initial-hint-prose, span, div")),
        screen: q(".xterm-screen"), xterm: q(".xterm"), deco: q(".xterm-decoration-container"), viewport: q(".xterm-viewport"), wrap: q(".terminal-wrapper"),
        cols: document.querySelector(".part.panel .xterm-rows")?.firstElementChild?.textContent?.length ?? null };
    })()`));
    s.film("close", await app.film(() => app.press("mod+j"))); await app.gone(".part.panel");
  });
  await step("terminal-arabic", { goal: "أن تطبع سطرًا عربيًّا طويلًا في الطرفيّة وتعرف لماذا ينكسر", expect: "لا شارةَ قبل العربيّة؛ بعدها شارةٌ تقول أين، ونقرُها يشرح ويعرض «كبّر الطرفيّة» و«أخفِ الشارة»، والتكبيرُ يكبّر" }, async s => {
    const BADGE = '.part.statusbar .statusbar-item[id$="mihrab.terminalBidiBadge"]';
    const state = () => app.cdp.evaluate(`(() => { const b = document.querySelector('${BADGE}'), r = b?.getBoundingClientRect();
      const toasts = [...document.querySelectorAll(".notifications-toasts .notification-toast")].map(t => t.innerText.replace(/\\s+/g, " ").trim());
      const panel = document.querySelector(".part.panel")?.getBoundingClientRect(), wb = document.querySelector(".monaco-workbench").getBoundingClientRect();
      return { badge: b && r.width > 0 ? { text: b.innerText.trim(), x: Math.round(r.x), w: Math.round(r.width), aria: b.querySelector("a")?.getAttribute("aria-label") } : null, toasts,
        panelShare: panel ? Math.round(panel.height / wb.height * 100) : 0 }; })()`);
    s.did("فتحُ الطرفيّة"); await app.press("mod+j"); await app.see(".part.panel .xterm"); await sleep(6000);
    await s.measure({ when: "طرفيّةٌ مفتوحةٌ بلا عربيّة" }, state); await s.shot();
    const line = "مرحبا يا عالم، هذا سطرٌ عربيٌّ طويلٌ يلتفّ في الطرفيّة ".repeat(6).trim();
    s.did("كتابةُ echo بسطرٍ عربيٍّ طويل ثمّ Enter"); await app.click(".part.panel .xterm");
    // حرفًا حرفًا: الطرفيّةُ لا تقبل النصَّ المُدرَج دفعةً (‏insertText)، بل المفاتيح.
    await app.typeKeys(`echo "${line}"`); await app.press("enter");
    await until("ظهور الشارة", async () => (await state()).badge, 15000).catch(() => {});
    await sleep(1000); await s.measure({ when: "بعد السطر العربيّ" }, state); await s.shot();
    s.did("نقرُ الشارة"); await app.click(BADGE); await sleep(1200);
    await s.measure({ when: "بعد نقر الشارة" }, state); await s.shot();
    s.did("نقرُ «وسّع اللوحة»"); await app.click(".notifications-toasts .notification-toast .monaco-button", "وسّع اللوحة"); await sleep(1500);
    await s.measure({ when: "بعد التوسيع" }, state); await s.shot();
    s.did("إخفاءُ اللوحة"); await app.press("mod+j"); await sleep(800);
    s.did("لوحةُ الأوامر: كتابةُ «طرفية» بلا شدّة"); await app.press("mod+shift+p"); await app.see(QUICK); await app.type("طرفية ينكسر"); await sleep(1200);
    await s.measure({ when: "بحثُ الأمر بلا شدّة" }, () => app.cdp.evaluate(`[...document.querySelectorAll(".quick-input-list .monaco-list-row")].slice(0, 5).map(r => r.innerText.replace(/\\s+/g, " ").trim())`)); await s.shot();
    await app.press("escape"); await app.gone(QUICK);
  });

  for (const [id, title, go, field, root, done] of FIELDS) await step(`type-${id}`, { goal: `أن تكتب في حقل «${title}» نصًّا طويلًا`, expect: "يبدأ النصُّ يمينًا، ولا يدخل تحت الأيقونات مهما طال، والمؤشّرُ ظاهرٌ في آخره ثمّ في أوّله" }, async s => {
    const look = when => s.measure({ when }, () => app.collisions(root));
    s.did("بلوغُ الحقل ونقرُه"); await go(); await app.click(field); await sleep(800); await s.shot(); await look("فارغ");
    s.did(`كتابةُ «${SHORT}» حرفًا حرفًا`); await app.typeKeys(SHORT); await sleep(400); await s.shot(); await look("قصير");
    s.did("إكمالُ نصٍّ طويل"); s.film("typing", await app.film(() => app.typeKeys(LONG)));
    await until("النصّ الطويل في الحقل", async () => (await app.focused(field))?.includes("English words"), 5000); await s.shot(); await look("طويل، والمؤشّرُ في آخره");
    s.did("Home"); await app.press("home"); await sleep(400); await s.shot(); await look("طويل، والمؤشّرُ في أوّله");
    s.did("مسحُ الحقل"); await app.press("mod+a"); await app.press("backspace"); await done?.();
  });
  await step("close", { goal: "أن تغلقه", expect: "يُغلق بلا سؤال" }, async s => { s.did("إغلاقُ النافذة"); await app.quit(); });
}
