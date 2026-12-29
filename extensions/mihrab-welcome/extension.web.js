"use strict";
/**
 * مدخلُ المتصفّح لامتداد الترحيب [WEB-06].
 *
 * ## لماذا مِلفٌّ ثانٍ لا رايةٌ في الأوّل
 * مُضيفُ الامتدادات في المتصفّح عاملُ ويبٍ لا عقدة: `require` فيه يحلّ `vscode` وحدَها
 * (‏`extHostExtensionService.ts` في `api/worker` — `_fakeModules.getModule` وإلّا رمى
 * «‏Cannot load module»). فأيُّ `require("fs")` في **رأس** ملفٍّ يُسقِط الوحدةَ كلَّها قبل
 * أن يُنفَّذ منها سطر، وشرطٌ داخل `activate` لا ينفع لأنّ السقوطَ يقع عند التحميل.
 * ومن هنا مدخلٌ مستقلٌّ يستورد **الوحدات الخاليةَ من العقدة وحدَها**، ويُحزَم esbuildًا
 * ملفًّا واحدًا وقتَ البناء (`dist/web/extension.js`) لأنّ ذلك المُضيفَ لا يحلّ
 * `require("./x.js")` أيضًا.
 *
 * ## وما الذي يُشحَن هنا فعلًا
 * كلُّ ما لا يحتاج عمليّةً ولا قرصًا: حرّاسُ الاتّجاه (‏BS-01/02) وبابا الحافظة (‏BS-04)
 * وحارسُ الأسماء (‏BS-03) ومخرجُ الإطارات الصفراء (‏AR-04) ورسالةُ محرّر الفرق (‏DR-04)
 * ولوحةُ المساعدة (‏ON-03، بقارئٍ من `workspace.fs`).
 *
 * ## وما لا يُشحَن — **يُقال ولا يُخفى**
 * التشغيلُ والبناءُ والفحص تحتاج عمليّةً، والاستيرادُ من VS Code يحتاج قرصَ المستخدم،
 * والتصديرُ للطباعة يقرأ خطًّا محزومًا من القرص. وكلُّها **مُسهَمةٌ في المانيفست الواحد**
 * الذي تقرؤه المنصّتان، فبنودُها تظهر في لوحة الأوامر هنا أيضًا. والخياران: أن نتركها
 * بلا مُسجِّلٍ فتقول «الأمرُ غيرُ معروف» — وهي رسالةُ عطبٍ يقرؤها المستخدمُ على أنّها
 * خللٌ في جهازه؛ أو أن نُسجِّلها برسالةٍ تقول **ما الحدُّ وأين البديل**. والثانيةُ
 * هي الصدقُ نفسُه الذي أزلنا لأجله لوحَ الطرفيّة الميّت (‏م-٢٩): الغيابُ يُفهَم،
 * والصمتُ لا يُفهَم.
 */

const vscode = require("vscode");

const unicodeGuard = require("./unicode-guard.js");
const bidiGuard = require("./bidi-guard.js");
const bidiDecorate = require("./bidi-decorate.js");
const clipboard = require("./clipboard-safety.js");
const { activateNameGuard } = require("./name-guard.js");
const diffNotice = require("./diff-notice.js");
const { hasOwnStart, openTour } = require("./open-tour.js");
// [AC-01] لونُ التطبيق: إعداداتٌ وحسابٌ نقيّ — يعمل في المتصفّح كما على المكتب.
const { activateAccent } = require("./accent-color.js");
const { activateDiffNotice } = diffNotice;
const {
  HelpPanel,
  OPEN_CMD: OPEN_HELP_CMD,
  DATA_DIR,
  GLOSSARY_FILE,
  KEYBINDINGS_FILE,
} = require("./help-panel.js");

const RESET_UNICODE_CMD = "mihrab.resetUnicodeHighlight";
const REMOVE_BIDI_CMD = bidiGuard.REMOVE_CMD;
const TOGGLE_BIDI_MARKERS_CMD = bidiDecorate.TOGGLE_CMD;
const COPY_SAFE_CMD = clipboard.COPY_SAFE_CMD;
const STRIP_ISO_CMD = clipboard.STRIP_ISO_CMD;
const SHOW_DIFF_NOTICE_CMD = diffNotice.SHOW_AGAIN_CMD;
const SHOW_PROBLEMS_CMD = "workbench.actions.view.problems";

/** جولةُ المتصفّح — حيث لا تشغيلَ ولا قرص. */
const WEB_WALKTHROUGH_LOCAL_ID = "mihrab.web";
const WALKTHROUGH_ID_SEP = "#";
const DEFAULT_EXTENSION_ID = "mihrab.mihrab-welcome";
const WELCOME_SHOWN_KEY = "mihrab.web.welcome.shown";

// ‏[URL-02] من `data/urls.json` الذي يكتبه البناء — يحزمه esbuild مع المدخل.
const URLS = require("./data/urls.json");
const { plain } = require("./plain-text.js");
const DOWNLOAD_URL = URLS.download_page;

/**
 * نصُّ الحدّ — **موضعٌ واحد**. كان أوّلَ ما كُتِب مكرَّرًا في خمسة مُسجِّلات، ونسخةٌ
 * سادسةٌ تُضاف يومًا بصياغةٍ أخرى تجعل المنتَجَ يقول الشيءَ نفسَه بلسانَين.
 */
const COPY = {
  needsDisk:
    "الاستيرادُ يقرأ ملفَّ إعداداتك على جهازك، ولا سبيلَ لصفحةٍ في المتصفّح إلى " +
    "مجلّدات نظامك. افعلها في نسخة المكتب — ثمّ انقل النتيجةَ إن شئت.",
  // ‏**«تراجَع» سؤالُه غيرُ سؤال «استورِد».** كانت الرسالتان واحدةً، فيُقال لمن
  // يطلب الإلغاءَ كيف يستورد — وهو لم يستورد هنا شيئًا أصلًا. وسؤالُه الحقيقيُّ
  // «أتراجعتُ أم لا؟»، فيُجاب عنه صراحةً.
  // ‏**ولا إحالةَ هنا ولا زرّ.** من ضغط «تراجَع» يريد جوابًا لا وجهة: سؤالُه
  // «أتراجعتُ أم لا؟»، وقد أُجيب. وذيلٌ يحيله إلى نسخة المكتب يعيده إلى السؤال
  // الذي أُجيب عنه للتوّ. والقاعدةُ في هذا الملفّ: من يذكر نسخةَ المكتب يدلّ
  // عليها بزرّ — فلا يُذكَر هنا أصلًا.
  noImportHere:
    "لا استيرادَ في نسخة المتصفّح، فلا شيءَ يُتراجَع عنه هنا — إعداداتُك في هذه " +
    "الصفحة تخصُّ متصفّحك وحدَه.",
  // ‏**ولا طرفيّةَ**: كان نصًّا حرفيًّا عند موضع الاستدعاء، والملفُّ نفسُه يقول إنّ
  // نصَّ الحدّ «موضعٌ واحد». استثناءٌ بلا تعليلٍ يُغري بالثاني.
  noTerminal:
    "لا طرفيّةَ لأوامر النظام في نسخة المتصفّح — لا عمليّةَ خلف هذه الصفحة تستضيف صدَفة، " +
    "فلا رسالةَ اتّجاهٍ لها. ونسخةُ المكتب فيها الطرفيّةُ ورسالتُها.",
  // ‏**والحدُّ يُقال ومعه المخرج** — وبسببه الصحيح. قيل أوّلًا «الخطُّ غيرُ متاحٍ في
  // المتصفّح»، والخطُّ يعمل أمام الزائر في اللحظة نفسِها (الورقةُ تجلبه بـ@font-face
  // من `out/vs/workbench/kawkab-mono.woff2`). والمانعُ مقيسٌ في مكانٍ آخر:
  // `print-command.js:16` يستورد `node:path` في **رأس** الملفّ، و`bundled-font.js`
  // يقرأ بـ`node:fs` — أي أنّ مسارَ التصدير مكتوبٌ بواجهات العقدة، لا أنّ الخطَّ
  // بعيد. وسببٌ خاطئٌ في منتَجٍ يقول «الغيابُ يُفهَم» أسوأُ من الصمت: من يرى الخطَّ
  // أمامه يستنتج أنّ المنتَجَ لا يعرف نفسَه.
  needsBundledFont:
    "تصديرُ الطباعة مكتوبٌ ليقرأ الخطَّ والقالبَ بواجهات نظام الملفّات على جهازك، " +
    "وهي غيرُ موجودةٍ في متصفّح. والخطُّ نفسُه يعمل هنا أمامك — الناقصُ مسارُ " +
    "التصدير لا الخطّ. ونسخةُ المكتب تصدّر الصفحةَ كاملةً.",
  noUpdater:
    "لا مُحدِّثَ في نسخة المتصفّح: الصفحةُ تحمل دائمًا آخرَ ما نُشِر — أعِد التحميل وحسب.",
  // ‏[WEB-15] فشلُ جلبِ المساعدة هنا شبكةٌ لا تثبيت: نصُّ المكتب («أعِد التثبيت») لا معنى له في صفحة.
  helpLoadFailed: "تعذّر تحميلُ المساعدة — تحقّق من اتّصالك ثمّ أعِد المحاولة.",
  helpRetry: "أعِد المحاولة",
  helpLoading: "جارٍ تحميلُ المساعدة…",
  download: "افتح صفحةَ التنزيل",
  ok: "فهمت",
};

/**
 * يُسجِّل أمرًا **غيرَ متاحٍ هنا** برسالةٍ تقول الحدَّ والبديل.
 *
 * ولماذا `showInformationMessage` لا `showWarningMessage`: هذا ليس عطبًا ولا خطأً من
 * المستخدم — هو حدٌّ معلومٌ في منصّةٍ اختارها. والتحذيرُ يُلقي عليه لومًا لا يستحقّه.
 */
function unavailable(id, message, withDownload) {
  return vscode.commands.registerCommand(id, async () => {
    const buttons = withDownload ? [COPY.download, COPY.ok] : [COPY.ok];
    const pick = await vscode.window.showInformationMessage(plain(message), ...buttons);
    if (pick === COPY.download) {
      await vscode.env.openExternal(vscode.Uri.parse(DOWNLOAD_URL));
    }
  });
}

/**
 * يقرأ ملفَّي بيانات المساعدة، ويسلّم كلًّا منهما إلى ‏`put` حالَ وصوله.
 *
 * ‏`workspace.fs` غيرُ متزامنٍ و`HelpPanel.open()` متزامن — والقراءةُ عند **التنشيط**
 * تحلّ الاثنين بلا تغيير واجهةِ اللوحة على المكتب. وحجمُ الملفَّين معًا دون ‎40‎ ك.ب،
 * فالثمنُ لا يُقاس مقابل لوحةٍ تُفتَح فورَ طلبها.
 * ‏[WEB-26] والملفّان يُجلبان معًا لا واحدًا بعد الآخر، وكلٌّ يُسلَّم وحدَه: ملفٌّ عالقٌ لا يؤخّر
 * الآخرَ ولا يُضيعه إذا قطعت المهلةُ الانتظار. الوعدُ يُحسَم بحسم الاثنين، وصولًا أو فشلًا.
 */
function loadHelpData(context, put) {
  const dec = new TextDecoder("utf-8");
  return Promise.all([GLOSSARY_FILE, KEYBINDINGS_FILE].map(async (file) => {
    try {
      const uri = vscode.Uri.joinPath(context.extensionUri, DATA_DIR, file);
      put(file, dec.decode(await vscode.workspace.fs.readFile(uri)));
    } catch {
      // سقوطٌ لطيف: اللوحةُ نفسُها تقول «ملفّاتُ محرابٍ ناقصة» إن خلا الاثنان.
    }
  }));
}

/**
 * ‏[WEB-15] توقيتُ انتظار بيانات المساعدة. المؤشّرُ بعد مهلةٍ قصيرة فلا يومض في الحالة المعتادة،
 * والحدُّ الأقصى يقطع جلبًا عالقًا برسالةٍ وزرٍّ بدل صمتٍ لا ينتهي. كائنٌ يُعدَّل في الاختبار.
 * ‏[WEB-20] ومؤشّرُ شريط الحالة صغيرٌ في زاوية، والعينُ عند الرابط الذي نُقر: انتظارٌ أطولُ من
 * ثانيتين يُقال في إشعارٍ أيضًا، فلا يحسب المستخدمُ النقرةَ ضائعةً فيكرّرها أو يترك.
 */
const HELP_TIMING = { progressDelayMs: 300, notifyDelayMs: 2000, timeoutMs: 10000 };

/**
 * مساعدةُ المتصفّح: البياناتُ تُجلَب عند التنشيط، والأمرُ ينتظرها بإشارةٍ ومهلة، ويعيد الجلبَ
 * إن فشل سابقُه، وإن فشل قال ذلك بلغة الشبكة وعرض «أعِد المحاولة».
 */
function webHelp(context, helpPanel) {
  let pending = null;
  // ما وصل في أيّ جولة جلبٍ يبقى: الأحدثُ وصولًا يحلّ محلّ ما قبله (والملفّان ثابتان في الامتداد، فلا يهمّ
  // من أيّ جولةٍ جاء)، وما فشل في جولةٍ لا يمحو ما قبلها.
  const data = new Map();
  // يكفي أحدُ الملفّين كما على المكتب: اللوحةُ تعرض ما وصل، ولسانُ ما لم يصل فارغ [WEB-15].
  const got = (file) => data.has(file);
  const has = () => got(GLOSSARY_FILE) || got(KEYBINDINGS_FILE);
  const complete = () => got(GLOSSARY_FILE) && got(KEYBINDINGS_FILE);
  // ‏[WEB-21] ونصفُ جلبٍ يُعاد مرّةً قبل الفتح: اللوحةُ تُرسَم مرّةً ولا تُعاد ما بقيت مفتوحة، فما
  // لم يصل الآن لا يصل إليها. مرّةً في الجلسة لا لكلّ نقرة: ملفٌّ غائبٌ حقًّا لا يؤخّر كلَّ فتح.
  let partialRetried = false;
  helpPanel.read = (file) => (data.has(file) ? data.get(file) : null);
  const load = () => {
    const p = loadHelpData(context, (file, text) => data.set(file, text))
      .catch(() => {})
      .finally(() => { if (pending === p) pending = null; });
    pending = p;
    return p;
  };
  // ينتهي بوصول الجلب أو بالمهلة، أيّهما أسبق؛ ومؤقّتاه يُلغَيان معه فلا يبقى أحدُهما معلَّقًا.
  // وجلبٌ تجاوز المهلةَ يُنسى: «أعِد المحاولة» بعده يجلب من جديد لا ينتظر العالقَ نفسَه. وإن
  // وصل متأخّرًا فلا ضرر: يملأ البياناتِ للنقرة التالية.
  const wait = (p) => {
    let limit = null;
    const work = new Promise((resolve) => {
      limit = setTimeout(() => { if (pending === p) pending = null; resolve(); }, HELP_TIMING.timeoutMs);
      Promise.resolve(p).then(resolve, resolve);
    });
    // كلا المؤشّرين يُغلَق بانتهاء الانتظار نفسِه، وصولًا أو مهلة.
    const show = (location) => () => {
      void vscode.window.withProgress({ location, title: COPY.helpLoading }, () => work);
    };
    const hint = setTimeout(show(vscode.ProgressLocation.Window), HELP_TIMING.progressDelayMs);
    const notice = setTimeout(show(vscode.ProgressLocation.Notification), HELP_TIMING.notifyDelayMs);
    return work.finally(() => { clearTimeout(limit); clearTimeout(hint); clearTimeout(notice); });
  };
  // نقراتٌ أثناء التحميل تنتظر الفتحَ نفسَه: مؤشّرٌ واحدٌ وتحذيرٌ واحد، لا واحدٌ لكلّ نقرة.
  let busy = null;
  // ‏`self.p` وعدُ هذه النقرة، تعود به الانتظارَ الحاليّ بعد «أعِد المحاولة». يُضبط بعد أن يعود ‏`run(self)`،
  // ولا يُقرأ إلّا بعد تحذيرٍ يُنتظَر، فيكون قد ضُبط.
  const run = async (self) => {
    for (;;) {
      // جلبٌ فشل قبلُ لا يبقى فشلًا إلى إعادة تحميل الصفحة: ما لم تصل البيانات يُجلَب من جديد.
      if (!has()) await wait(pending || load());
      // ‏[WEB-26] ملفٌّ وصل والآخرُ في الطريق (نقرةٌ بين الوصولين): تُنتظَر الجولةُ نفسُها أوّلًا، وإلّا ذهبت
      // إعادةُ الجلسة الوحيدة في انتظارها هي لا في جولةٍ جديدة. والعالقُ تقطعه المهلةُ فتُعاد بعدها.
      if (has() && !complete() && pending) await wait(pending);
      if (has() && !complete() && !partialRetried) {
        partialRetried = true;
        await wait(pending || load());
      }
      if (has()) return helpPanel.open(wanted);
      // والتحذيرُ لا يُشارَك: وعدُه لا يُحسم ما لم يُغلَق، وتحذيرٌ اختفى بـEsc أو إلى مركز
      // الإشعارات كان سيحبس كلَّ نقرةٍ بعده. فالنقرةُ التالية تبدأ من جديد.
      // والانتظارُ الحاليّ هنا انتظارُ هذه النقرة دائمًا: نقرةٌ لا تملكه لا تعود إلى الحلقة، بل تنضمّ إليه
      // بعد «أعِد المحاولة» (أدناه) [WEB-22].
      busy = null;
      const pick = await vscode.window.showWarningMessage(COPY.helpLoadFailed, COPY.helpRetry);
      if (pick !== COPY.helpRetry) return false;
      // ونقرةٌ أحدثُ بدأت والتحذيرُ مفتوح: «أعِد المحاولة» ينضمّ إلى انتظارها لا يبدأ آخرَ بجانبه.
      // وإلّا عادت هذه هي الانتظارَ الحاليّ، فالنقراتُ بعدها تنتظرها.
      if (busy) return busy;
      busy = self.p;
    }
  };
  // ‏[WEB-27] التبويبُ المطلوب من آخر نقرةٍ طلبت: نقرةٌ تنضمّ إلى انتظارٍ قائمٍ تُفتح اللوحةُ على ما طلبته هي.
  // ونقرةٌ بلا طلبٍ (لوحةُ الأوامر) تنضمّ ولا تمحو طلبَ ما قبلها، كما لا يبدّل الفتحُ بلا طلبٍ تبويبَ لوحةٍ مفتوحة.
  let wanted;
  const open = (arg) => {
    if (arg || !busy) wanted = arg;
    if (busy) return busy;
    const self = {};
    const b = run(self);
    self.p = b;
    busy = b;
    const done = () => { if (busy === b) busy = null; };
    b.then(done, done);
    return b;
  };
  load();
  return open;
}

/** يفتح جولةَ المتصفّح مرّةً واحدةً في العمر (وتُعاد المحاولةُ إن فشل الفتحُ عابرًا). */
async function maybeShowWelcome(context) {
  if (context.globalState.get(WELCOME_SHOWN_KEY) || hasOwnStart(vscode)) return;
  const ext = context.extension;
  const fullId = (ext && ext.id ? ext.id : DEFAULT_EXTENSION_ID) +
    WALKTHROUGH_ID_SEP + WEB_WALKTHROUGH_LOCAL_ID;
  try {
    await openTour(vscode, fullId);
    await context.globalState.update(WELCOME_SHOWN_KEY, true);
  } catch {
    /* الجولةُ تحسينيّةٌ: فشلُها لا يُفشِل التنشيط ولا يُسجَّل معروضًا */
  }
}

function activate(context) {
  // ── ما يعمل هنا كما يعمل على المكتب، بالوحدات نفسِها ──────────────────────
  const bidiMarkers = new bidiDecorate.BidiMarkerDecorator(vscode);
  const helpPanel = new HelpPanel(vscode, context);
  // بياناتُ المساعدة تُجلَب عند التنشيط ولا تؤخّره [WEB-15].
  const openHelp = webHelp(context, helpPanel);
  const dfNotice = activateDiffNotice(vscode, context.globalState);

  context.subscriptions.push(
    bidiMarkers,
    helpPanel,
    dfNotice,
    vscode.commands.registerCommand(RESET_UNICODE_CMD,
      () => unicodeGuard.resetCommand(vscode, context.globalState)),
    vscode.commands.registerCommand(REMOVE_BIDI_CMD,
      (uri, range) => bidiGuard.removeCommand(vscode, uri, range)),
    vscode.commands.registerCommand(TOGGLE_BIDI_MARKERS_CMD, () => bidiMarkers.toggle()),
    // [WEB-15] الأمرُ ينتظر البيانات: التنشيطُ يأتي **من الأمر نفسِه** (‏onCommand)، فنقرةُ
    // «المساعدة» الأولى كانت تسبق الجلبَ وتقول «ملفّاتُ محرابٍ ناقصة. أعِد التثبيت».
    vscode.commands.registerCommand(OPEN_HELP_CMD, openHelp),
    vscode.commands.registerCommand(COPY_SAFE_CMD, () => clipboard.copyForSharing(vscode)),
    vscode.commands.registerCommand(STRIP_ISO_CMD, () => clipboard.stripIsolatesCommand(vscode)),
    vscode.commands.registerCommand(SHOW_DIFF_NOTICE_CMD, () => dfNotice.showAgain()),
    // المُحدِّدُ مشتقٌّ من المخطّطات التي يمسحها الحارسُ فعلًا — و`untitled` من بينها،
    // وهو أوّلُ ما يُلصَق فيه من الشابكة، أي أعلى لحظاتِ الخطر في المتصفّح خاصّةً.
    vscode.languages.registerCodeActionsProvider(
      [...bidiGuard.SCANNED_SCHEMES].map((scheme) => ({ scheme })),
      new bidiGuard.BidiCodeActionProvider(vscode),
      { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }
    )
  );

  context.subscriptions.push(...activateAccent(vscode, context));

  new bidiGuard.BidiGuard(vscode, context);
  activateNameGuard(vscode, context);
  clipboard.activatePasteNotice(vscode, context, {
    removeCommand: REMOVE_BIDI_CMD,
    showProblemsCommand: SHOW_PROBLEMS_CMD,
  });

  // ── وما لا يعمل: يُسجَّل ليقول لماذا، لا ليُترَك يقول «أمرٌ غيرُ معروف» ──────
  context.subscriptions.push(
    unavailable("mihrab.importVSCodeSettings", COPY.needsDisk, true),
    unavailable("mihrab.undoVSCodeImport", COPY.noImportHere, false),
    unavailable("mihrab.exportForPrint", COPY.needsBundledFont, true),
    unavailable("mihrab.checkForUpdate", COPY.noUpdater, false),
    // شارةُ الطرفيّة: لا طرفيّةَ لأوامر النظام في هذا البناء (‏م-٢٩)، فرسالةُ اتّجاهها بلا موضوع.
    // ومن يطلب رسالةَ اتّجاه الطرفيّة يريد الطرفيّة — فالزرُّ في محلّه.
    unavailable("mihrab.showTerminalDirectionNotice", COPY.noTerminal, true)
  );

  void unicodeGuard.maybeWarn(vscode, context.globalState).catch(() => {});
  void maybeShowWelcome(context).catch(() => {});
}

function deactivate() {}

module.exports = { activate, deactivate, COPY, HELP_TIMING };
