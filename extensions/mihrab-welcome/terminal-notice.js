"use strict";
/**
 * شارةُ الطرفيّة ورسالتُها [DR-03] — علاجُ تجربةٍ لقيدٍ منبعيٍّ مؤكَّد.
 *
 * ## القيد
 *
 * صار `terminal.integrated.gpuAcceleration` = `off` [DR-05/ب]، فيرسم xterm بمسار DOM:
 * **الحروفُ تتّصل والترتيبُ يمينيٌّ صحيح** — مقيسٌ على المشحون. والباقي أنّ الصفَّ وحدةُ
 * الترتيب: سطرٌ عربيٌّ طويلٌ يلتفّ على أكثر من صفٍّ يُرتَّب كلُّ صفٍّ منه وحدَه، فينكسر
 * التتابعُ عند حدّ الالتفاف (قِيس: ثلاثةُ صفوفٍ لجملةٍ واحدة). و`@xterm/xterm` بلا خيارِ
 * اتّجاه، فلا نصلحه؛ لكنّ من يرى سطرَ برنامجه مبعثرًا يستنتج أنّ برنامجَه أو محرابًا لا
 * يُخرِج العربيّةَ صحيحة — فنقول له السببَ والحلَّ في لحظتها.
 *
 * ## متى يظهر ما يظهر [UXJ-01]
 *
 * كانت الشارةُ تظهر ما دامت طرفيّةٌ موجودة: قبل أيّ سطرٍ عربيّ، وبعد إخفاء اللوحة
 * (‏Ctrl+J يُبقي الطرفيّة)، ونصُّها لا يقول أين ولا ما العمل (رحلةُ التفاعل). وواجهةُ
 * الامتدادات لا تعرف أظاهرةٌ لوحةُ الطرفيّة أم لا. فصارت مربوطةً بما وقع فعلًا:
 *
 *   (أ) **الشارة** تظهر حين تكون **الطرفيّةُ النشطة** قد طبعت حرفًا عربيًّا (تُقرأ مخرجاتُ
 *       الأوامر بتكامل الصدفة حتّى أوّل حرفٍ عربيّ)، وتختفي بالانتقال إلى طرفيّةٍ لم تطبعه
 *       أو بإغلاقها. نصُّها يسمّي الطرفيّة، والنقرُ عليها يشرح ويعرض الحلّ.
 *   (ب) **الرسالة** لمرّةٍ واحدةٍ للأبد، حين تظهر الشارةُ أوّلَ مرّة — أي حين تكون الطرفيّةُ
 *       التي طبعت العربيّةَ هي المعروضة، فيقع زرُّ «وسّع اللوحة» على ما يراه المستخدم. وحيث لا
 *       تكاملَ صدفة (‏cmd، أو صدفةٌ لم يُفعَّل فيها) لا دليلَ على المخرجات: تبقى الرسالةُ بشرطها
 *       القديم — طرفيّةٌ تُفتَح والمحرّرُ النشط فيه عربيّة — ولا شارة.
 *   (ج) **أمرُ لوحة الأوامر** يعرض الشرحَ نفسَه في أيّ وقت، ويُعيد الشارةَ إن أُخفيت.
 *
 * **حدودٌ مقبولة**: أمرُ المنبع الوحيدُ لتكبير اللوحة **مفتاحُ تبديل**، والامتدادُ لا يقرأ
 * سياقَ `panelMaximized`؛ فمن كانت لوحتُه مكبَّرةً أصلًا يُعيدها الزرُّ إلى حجمها، ومن كانت
 * لوحتُه جانبيّةً غيرَ موسَّطة يرى تحذيرَ المنبع. وإخفاءُ الشارة من قائمة شريط الحالة نفسِها
 * قرارُ المحرّر لا قرارُنا: يُعاد من القائمة ذاتها، لا من أمرنا.
 *
 * لا رقعةَ نواةٍ ولا مسَّ بالمنبع — الطبقةُ الأولى وحدَها.
 */

/** مفتاحُ الحالة: هل عُرِضت رسالةُ الطرفيّة مرّةً على هذا الملفّ الشخصيّ؟ */
const STATE_KEY = "mihrab.terminal.bidiNoticeShown";
/** مفتاحُ الحالة: هل أخفى المستخدمُ الشارةَ عمدًا؟ (قرارُه يصمد؛ لا يُلغيه إلّا الأمر.) */
const BADGE_HIDDEN_KEY = "mihrab.terminal.badgeHidden";
/** أولويّةُ شارةِ شريط الحالة — بعيدًا عن افتراضيّات اللغة والترميز. */
const STATUS_PRIORITY = 90;
/** سياقُ الرسالة: حرفٌ عربيّ (وحدةٌ مشتركةٌ مع رسالة المقارنة). */
const { hasArabic } = require("./arabic-context.js");
/** أمرُ الشرح: من النقر على الشارة ومن لوحة الأوامر. */
const SHOW_AGAIN_CMD = "mihrab.showTerminalDirectionNotice";
/** الحلُّ بضغطة: تكبيرُ اللوحة يوسّع الصفّ فلا يلتفّ السطر. (مفتاحُ تبديل — انظر «حدودٌ مقبولة».) */
const MAXIMIZE_CMD = "workbench.action.toggleMaximizedPanel";
/** معرّفٌ ثابت: إخفاؤها من قائمة شريط الحالة يصمد، والرحلاتُ تجدها به. */
const STATUS_ID = "mihrab.terminalBidiBadge";
/** كم ننتظر تكاملَ الصدفة في طرفيّةٍ جديدة قبل أن نحكم أنّه غائب. */
const SHELL_INTEGRATION_WAIT_MS = 5000;

const COPY = {
  // يسمّي **المكان** (الطرفيّة) و**ما يراه المستخدم**. والأيقونةُ info لا warning: قيدٌ معروفٌ لا عطلٌ جارٍ.
  // قصيرٌ لشريط الحالة؛ والتفصيلُ في الوصف المقروء وفي الشرح.
  badge: "$(info) الطرفيّة: التفافُ العربيّة",
  // اسمٌ يظهر في «إدارة عناصر شريط الحالة» — بدونه لا يعرف الخبيرُ ما الذي يخفيه.
  itemName: "اتّجاه العربيّة في الطرفيّة",
  ariaLabel: "في هذه الطرفيّة نصٌّ عربيّ، والسطرُ العربيّ الطويل ينكسر ترتيبُه حيث يلتفّ. اضغط لمعرفة السبب والحلّ.",
  tooltip: "اضغط لمعرفة السبب والحلّ.",
  // **القيدُ مسمًّى بمصدره.** بلا ذلك يُحمَّل البرنامجُ وزرَ مكتبةٍ منبعيّة. والحلُّ في الجملة الأخيرة.
  notice:
    "في الطرفيّة يُرتَّب كلُّ صفٍّ على الشاشة وحدَه، فإذا طال السطرُ العربيّ والتفّ انكسر ترتيبُه. " +
    "هذا قيدٌ في مكتبة الطرفيّة (xterm)، لا في برنامجك. الحلّ: وسّع اللوحة أو صغّر الخطّ.",
  // «كبّر الطرفيّة» تُقرأ تكبيرَ الخطّ، وهو يزيد الالتفاف. والذي يتّسع هو اللوحة.
  maximize: "وسّع اللوحة",
  hideBadge: "أخفِ الشارة",
  hidden:
    "أُخفيت الشارة. لإعادتها: لوحة الأوامر ← «محراب: لماذا ينكسر السطر العربي في الطرفية؟».",
};

/**
 * ما يُرى من المخرجات: تُنزع سلاسلُ OSC (‏`ESC ] … BEL` أو `ESC ] … ESC \`)، لأنّ تكاملَ الصدفة
 * يحمل فيها مسارَ المجلّد (‏OSC 633 ; P ; Cwd=…) — ومجلّدٌ اسمُه عربيٌّ ليس سطرًا عربيًّا مطبوعًا.
 */
const printable = (data) => String(data).replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "");

/**
 * يبني الشارةَ والرسالة ويُبقيهما متزامنتين مع الطرفيّة النشطة ومع رغبة المستخدم.
 * يعيد كائنًا فيه `dispose` و`showAgain` (يستدعيه أمرُ الشرح).
 *
 * @param {*} vscode واجهةُ المحرّر (محقونةٌ للاختبار).
 * @param {*} memento ذاكرةُ الحالة العامّة (`context.globalState`).
 * @param {{ wait?: (ms: number) => Promise<void> }} [opts] الانتظارُ محقونٌ للاختبار.
 */
function activateTerminalNotice(vscode, memento, opts = {}) {
  const wait = opts.wait || ((ms) => new Promise((r) => setTimeout(r, ms)));
  const win = vscode.window;
  const canRead = typeof win.onDidStartTerminalShellExecution === "function";

  const item = win.createStatusBarItem(STATUS_ID, vscode.StatusBarAlignment.Right, STATUS_PRIORITY);
  item.text = COPY.badge;
  item.tooltip = COPY.tooltip;
  item.name = COPY.itemName;
  item.command = SHOW_AGAIN_CMD;
  item.accessibilityInformation = { label: COPY.ariaLabel };
  // لا خلفيّةَ تحذير: الخلفيّةُ الملوّنةُ في شريط الحالة تُقرأ عطلًا جاريًا، وهذا حدٌّ ثابت.

  /** الطرفيّاتُ التي طبعت حرفًا عربيًّا. */
  const arabic = new Set();
  let disposed = false;

  const sync = () => {
    if (disposed) return;
    const hidden = memento && memento.get(BADGE_HIDDEN_KEY);
    if (!hidden && win.activeTerminal && arabic.has(win.activeTerminal)) {
      item.show();
      // الرسالةُ مع أوّل ظهورٍ للشارة، لا مع عربيّةٍ في طرفيّةٍ لا يراها المستخدم.
      noticeOnce().catch(() => {});
    } else item.hide();
  };

  /** الشرحُ بزرّيه. يُعاد الوعدُ ليُنتظَر في الاختبار. */
  const explain = async () => {
    const pick = await win.showInformationMessage(COPY.notice, COPY.maximize, COPY.hideBadge);
    if (pick === COPY.maximize) {
      await vscode.commands.executeCommand(MAXIMIZE_CMD);
    } else if (pick === COPY.hideBadge) {
      if (memento) await memento.update(BADGE_HIDDEN_KEY, true);
      sync();
      win.showInformationMessage(COPY.hidden);
    }
  };

  /** رسالةُ المرّة الواحدة. نسِم «عُرِضت» **قبل** الانتظار: لا رسالتين لو وقع سببان معًا. */
  const noticeOnce = async () => {
    if (!memento || memento.get(STATE_KEY)) return;
    await memento.update(STATE_KEY, true);
    await explain();
  };

  /** طرفيّةٌ طبعت عربيّة: تُسجَّل، وتظهر الشارةُ (ومعها الرسالةُ أوّلَ مرّة) إن كانت النشطة. */
  const markArabic = (terminal) => {
    if (disposed || !terminal || arabic.has(terminal)) return;
    arabic.add(terminal);
    sync();
  };

  /** يقرأ مخرجاتِ أمرٍ حتّى أوّل حرفٍ عربيّ ثمّ يكفّ — أو حتّى تُعلَّم طرفيّتُه من أمرٍ آخر. */
  const watch = async (event) => {
    const execution = event && event.execution;
    if (!execution || typeof execution.read !== "function" || arabic.has(event.terminal)) return;
    try {
      for await (const data of execution.read()) {
        if (disposed || arabic.has(event.terminal)) return;
        if (hasArabic(printable(data))) {
          markArabic(event.terminal);
          return;
        }
      }
    } catch {
      /* مخرجاتٌ انقطعت (أُغلقت الطرفيّة): لا شيء نفعله */
    }
  };

  /** بلا تكامل صدفة: الشرطُ القديم — طرفيّةٌ تُفتَح والمحرّرُ النشط فيه عربيّة. */
  const fallback = async (terminal) => {
    if (canRead) {
      await wait(SHELL_INTEGRATION_WAIT_MS);
      if (disposed || (terminal && terminal.shellIntegration)) return;
    }
    const ed = win.activeTextEditor;
    if (!ed || !ed.document || !hasArabic(ed.document.getText())) return;
    await noticeOnce();
  };

  const subs = [
    item,
    // **يُعاد الوعدُ عمدًا**: VS Code يتجاهل عائدَ المستمع، والاختبارُ ينتظره.
    win.onDidOpenTerminal((t) => fallback(t).catch(() => {})),
    win.onDidCloseTerminal((t) => {
      arabic.delete(t);
      sync();
    }),
  ];
  if (typeof win.onDidChangeActiveTerminal === "function") subs.push(win.onDidChangeActiveTerminal(() => sync()));
  if (canRead) subs.push(win.onDidStartTerminalShellExecution((e) => watch(e)));
  sync();

  return {
    item,
    /** أمرُ الشرح: يُلغي الإخفاءَ ويعرض الشرح. */
    async showAgain() {
      // الشرحُ معروضٌ الآن؛ فلا تعرضه رسالةُ المرّة الواحدة ثانيةً حين تعود الشارة.
      if (memento && !memento.get(STATE_KEY)) await memento.update(STATE_KEY, true);
      if (memento && memento.get(BADGE_HIDDEN_KEY)) await memento.update(BADGE_HIDDEN_KEY, undefined);
      sync();
      await explain();
    },
    dispose() {
      disposed = true;
      for (const s of subs) {
        try {
          s.dispose();
        } catch {
          /* تجاهُلٌ مقصود عند الإغلاق */
        }
      }
    },
  };
}

module.exports = {
  activateTerminalNotice,
  STATE_KEY,
  BADGE_HIDDEN_KEY,
  STATUS_PRIORITY,
  SHOW_AGAIN_CMD,
  STATUS_ID,
  MAXIMIZE_CMD,
  SHELL_INTEGRATION_WAIT_MS,
  COPY,
  printable,
};
