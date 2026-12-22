"use strict";
/**
 * ‏[WEB-15] «المساعدة» في المتصفّح: النقرةُ الأولى، والشبكةُ البطيئة، والجلبُ الفاشل.
 *
 * في المتصفّح يُنشَّط الامتدادُ **بالأمر نفسِه**، وبياناتُ المساعدة تُجلَب من `workspace.fs`
 * بلا تزامن. فكان الأمرُ يفتح اللوحةَ قبل أن يصل الجلب، فتقول «ملفّاتُ محرابٍ ناقصة. أعِد
 * التثبيت» — في صفحةٍ لا تثبيتَ فيها. والثانيةُ تنجح، فلا يراه من يجرّب مرّتين.
 *
 * يُحمَّل مدخلُ الويب كما هو، و`vscode` مزيّفٌ يتحكّم في كلّ جولةِ جلب: تأخيرُها، وفشلُها، وتعليقُها.
 */
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");

const HERE = __dirname;
const SITE_DATA = path.join(HERE, "..", "..", "site", "data");
// كلُّ جولة جلبٍ تبدأ بهذا الملفّ (‏loadHelpData يطلبه أوّلًا)، فطلبُه يَعُدّ الجولة.
const FIRST_FILE = "glossary.json";

/**
 * ‏`vscode` مزيّفٌ بما يلمسه التنشيطُ وحده، ويسجّل ما يُعرَض للمستخدم.
 * ‏`rounds[i]` يصف جولةَ الجلب رقم i: ‏`{ ms, fail, hang, failFiles, hangFiles }`؛ وما بعد آخرها مثلُ آخرها.
 * ‏`failFiles`: أسماءُ ملفّاتٍ تفشل وحدَها في الجولة، والباقي يصل؛ و`hangFiles` ملفّاتٌ تعلق وحدَها؛
 * و`fileMs` زمنُ ملفٍّ بعينه بدل ‏`ms`.
 * ‏`seen.inFlightMax`: أكثرُ ما طُلب من الملفّات معًا ولم يُحسَم.
 * ‏`content`: محتوى بديلٌ لملفٍّ بعينه في الجولة، ليُعرف من أيّ جولةٍ جاء ما في اللوحة.
 * ‏`answer` ما يختاره المستخدمُ من أزرار التحذير (أو لا شيء).
 */
function fakeVscode({ rounds, answer }) {
  const commands = new Map();
  const seen = { warnings: [], panels: [], progress: [], progressAt: [], progressClosed: [], reads: 0, loads: 0, inFlight: 0, inFlightMax: 0 };
  const disposable = { dispose() {} };
  const event = () => disposable;
  const vscode = {
    commands: {
      registerCommand(id, fn) { commands.set(id, fn); return disposable; },
      executeCommand: async () => undefined,
    },
    window: {
      showWarningMessage: (m, ...buttons) => {
        seen.warnings.push(m);
        seen.closedAtWarning = [...seen.progressClosed];
        const pick = typeof answer === "function" ? answer(seen.warnings.length, buttons) : undefined;
        return Promise.resolve(pick);
      },
      showInformationMessage: () => Promise.resolve(),
      showErrorMessage: () => Promise.resolve(),
      withProgress: (opts, task) => {
        seen.progress.push(opts.title);
        seen.progressAt.push(opts.location);
        // الإشعارُ يبقى ما بقي وعدُ العمل: يُسجَّل إغلاقُه ليُرى أنّه لا يعلق.
        return task().then((v) => { seen.progressClosed.push(opts.location); return v; });
      },
      createWebviewPanel: (type, title) => {
        const panel = {
          type, title, html: "",
          webview: { onDidReceiveMessage: event, set html(v) { panel.html = v; }, get html() { return panel.html; } },
          onDidDispose: event, reveal() {}, dispose() {},
        };
        seen.panels.push(panel);
        return panel;
      },
      createTextEditorDecorationType: () => disposable,
      activeTextEditor: undefined,
      visibleTextEditors: [],
      tabGroups: { all: [], onDidChangeTabs: event },
    },
    workspace: {
      getConfiguration: () => ({ get: (_k, d) => d, inspect: () => undefined, has: () => false,
        update: async () => undefined }),
      textDocuments: [],
      isTrusted: true,
      fs: {
        // الملفُّ من الموقع (‏`site/data/`)، مصدرُ ما يحزمه البناء في `data/`.
        readFile: (uri) => {
          seen.reads++;
          if (path.basename(uri.path) === FIRST_FILE) seen.loads++;
          const round = rounds[Math.min(seen.loads - 1, rounds.length - 1)];
          if (round.hang || (round.hangFiles || []).includes(path.basename(uri.path))) return new Promise(() => {});
          seen.inFlight++;
          seen.inFlightMax = Math.max(seen.inFlightMax, seen.inFlight);
          return new Promise((resolve, reject) => {
            setTimeout(() => {
              const name = path.basename(uri.path);
          if (round.fail || (round.failFiles || []).includes(name)) return reject(new Error("network"));
          if (round.content && name in round.content) return resolve(Buffer.from(round.content[name], "utf-8"));
              try { resolve(fs.readFileSync(path.join(SITE_DATA, path.basename(uri.path)))); } catch (e) { reject(e); }
            }, (round.fileMs && path.basename(uri.path) in round.fileMs ? round.fileMs[path.basename(uri.path)] : round.ms) || 0);
          }).finally(() => { seen.inFlight--; });
        },
      },
    },
    languages: {
      registerCodeActionsProvider: () => disposable,
      createDiagnosticCollection: () => ({ set() {}, delete() {}, clear() {}, dispose() {} }),
    },
    env: { openExternal: async () => true },
    Uri: {
      parse: (s) => ({ path: s, toString: () => s }),
      joinPath: (base, ...parts) => ({ path: [base.path, ...parts].join("/") }),
    },
    ViewColumn: { Beside: -2 },
    ProgressLocation: { Window: 10, Notification: 15 },
    ThemeColor: function ThemeColor(id) { this.id = id; },
    DecorationRangeBehavior: { ClosedClosed: 1 },
    Range: function Range() {},
    Position: function Position() {},
    CodeActionKind: { QuickFix: "quickfix" },
  };
  // أحداثُ الواجهة كثيرة، ولا يلزم الاختبارَ منها شيء: كلُّ `onDid…`/`onWill…` غائبٍ اشتراكٌ لا يفعل شيئًا.
  for (const ns of ["window", "workspace", "languages", "env"]) {
    vscode[ns] = new Proxy(vscode[ns], {
      get: (t, k) => (k in t || typeof k !== "string" || !/^on(Did|Will)/.test(k) ? t[k] : event),
    });
  }
  return { vscode, commands, seen };
}

function loadWebEntry(vscode) {
  const entry = path.join(HERE, "extension.web.js");
  const origLoad = Module._load;
  Module._load = function (request, parent, isMain) {
    if (request === "vscode") return vscode;
    // ‏`data/urls.json` يكتبه البناءُ ولا يُحفَظ في المصدر.
    if (request === "./data/urls.json") return { download_page: "https://example.invalid/download/" };
    // لونُ التطبيق يحسب لوحتَه عند التنشيط ثوانيَ على الآلة البطيئة، فيُفسد قياسَ المُهَل هنا،
    // ولا شأنَ له بالمساعدة.
    if (request === "./accent-color.js") return { activateAccent: () => [] };
    return origLoad.apply(this, arguments);
  };
  try {
    for (const k of Object.keys(require.cache)) {
      if (k.startsWith(HERE + path.sep) && !k.endsWith(".test.js")) delete require.cache[k];
    }
    return require(entry);
  } finally {
    Module._load = origLoad;
  }
}

function fakeContext() {
  const store = new Map();
  const memento = { get: (k) => store.get(k), update: async (k, v) => { store.set(k, v); } };
  return {
    subscriptions: [],
    globalState: memento,
    workspaceState: memento,
    extensionUri: { path: "/ext/mihrab-welcome" },
    extension: { id: "mihrab.mihrab-welcome" },
  };
}

/** يُنشِّط مدخلَ الويب ويعيد أمرَ المساعدة بمعرّفه من `help-panel.js` لا بتخمين. */
function activateWeb(opts, timing) {
  const fake = fakeVscode(opts);
  const ext = loadWebEntry(fake.vscode);
  Object.assign(ext.HELP_TIMING, timing || {});
  ext.activate(fakeContext());
  const { OPEN_CMD } = require("./help-panel.js");
  const open = fake.commands.get(OPEN_CMD);
  assert.ok(open, "أمرُ المساعدة " + OPEN_CMD + " مسجَّلٌ عند التنشيط");
  return { ext, open, seen: fake.seen };
}

const filled = (panel) => panel.html.includes("const DATA =");

test("‏[WEB-15] أمرُ المساعدة فورَ التنشيط ينتظر البياناتِ البطيئة ويفتح لوحةً مملوءة", async () => {
  const { open, seen } = activateWeb({ rounds: [{ ms: 150 }] });
  const ok = await open();
  assert.deepStrictEqual(seen.warnings, [], "لا تحذيرَ على النقرة الأولى");
  assert.strictEqual(ok, true, "الأمرُ يقول إنّ اللوحةَ فُتحت");
  assert.strictEqual(seen.panels.length, 1, "لوحةٌ واحدةٌ أُنشئت");
  assert.strictEqual(seen.panels[0].type, require("./help-panel.js").PANEL_TYPE, "ولوحةُ المساعدة لا غيرُها");
  assert.ok(filled(seen.panels[0]), "واللوحةُ تحمل بياناتِها لا صفحةً فارغة");
});

test("‏[WEB-15] انتظارٌ أطولُ من المهلة القصيرة يُظهر «جارٍ تحميلُ المساعدة…»، والسريعُ لا يومض", async () => {
  const slow = activateWeb({ rounds: [{ ms: 120 }] }, { progressDelayMs: 30 });
  await slow.open();
  assert.deepStrictEqual(slow.seen.progress, [slow.ext.COPY.helpLoading], "مؤشّرٌ واحدٌ بنصّه");
  assert.strictEqual(slow.seen.panels.length, 1);
  // جلبٌ يستغرق وقتًا أقصرَ من المهلة، لا صفرًا: ملفّان يصلان قبل مؤقّتٍ صفريٍّ سُجّل بعدهما لا يقيسان المهلةَ أصلًا.
  const fast = activateWeb({ rounds: [{ ms: 20 }] }, { progressDelayMs: 200 });
  await fast.open();
  await new Promise((r) => setTimeout(r, 250));
  assert.deepStrictEqual(fast.seen.progress, [], "جلبٌ أسرعُ من المهلة بلا مؤشّر");
});

test("‏[WEB-15] جلبٌ فاشلٌ يقول ذلك بلغة الشبكة لا «أعِد التثبيت»، و«أعِد المحاولة» يجلب من جديد", async () => {
  const { ext, open, seen } = activateWeb({
    rounds: [{ fail: true }, { ms: 10 }],
    // يضغط «أعِد المحاولة» مرّةً واحدة: عطبٌ يعيد التحذيرَ يفشل بعدده، لا بحلقةٍ لا تنتهي.
    answer: (n, buttons) => (n === 1 ? buttons[0] : undefined),
  });
  const ok = await open();
  assert.deepStrictEqual(seen.warnings, [ext.COPY.helpLoadFailed],
    "تحذيرٌ واحدٌ بنصّ الويب: النقرةُ انتظرت جلبَ التنشيط نفسَه ولم تبدأ غيرَه");
  assert.ok(!/التثبيت/.test(seen.warnings[0]), "لا ذكرَ للتثبيت في صفحة");
  assert.strictEqual(ok, true, "«أعِد المحاولة» جلب ثانيةً ففتح اللوحة");
  assert.strictEqual(seen.panels.length, 1);
  assert.ok(filled(seen.panels[0]));
});

test("‏[WEB-15] فشلُ النقرة الأولى لا يبقى إلى إعادة تحميل الصفحة: النقرةُ التالية تجلب من جديد", async () => {
  const { open, seen } = activateWeb({ rounds: [{ fail: true }, { ms: 10 }] });
  assert.strictEqual(await open(), false, "النقرةُ الأولى فشلت (والمستخدمُ أغلق التحذير)");
  assert.strictEqual(await open(), true, "والثانيةُ جلبت من جديد ونجحت");
  assert.strictEqual(seen.panels.length, 1);
});

test("‏[WEB-15] جلبٌ عالقٌ يُقطَع بعد المهلة برسالةٍ وزرّ، لا صمتٌ لا ينتهي", async () => {
  const { ext, open, seen } = activateWeb({ rounds: [{ hang: true }] }, { progressDelayMs: 10, timeoutMs: 60 });
  const ok = await open();
  assert.strictEqual(ok, false);
  assert.deepStrictEqual(seen.warnings, [ext.COPY.helpLoadFailed]);
  assert.deepStrictEqual(seen.panels, [], "لا لوحةَ فارغة");
});

test("‏[WEB-15] «أعِد المحاولة» بعد المهلة يجلب من جديد، لا ينتظر الجلبَ العالقَ نفسَه", async () => {
  const { ext, open, seen } = activateWeb({
    rounds: [{ hang: true }, { ms: 10 }],
    answer: (n, buttons) => (n === 1 ? buttons[0] : undefined),
  }, { progressDelayMs: 10, timeoutMs: 60 });
  const ok = await open();
  assert.deepStrictEqual(seen.warnings, [ext.COPY.helpLoadFailed], "تحذيرٌ واحدٌ بعد المهلة الأولى");
  assert.strictEqual(ok, true, "والمحاولةُ الثانيةُ جلبت جديدًا ففتحت اللوحة");
  assert.ok(filled(seen.panels[0]));
});

test("‏[WEB-15] نقرتان أثناء التحميل: فتحٌ واحدٌ ومؤشّرٌ واحدٌ وتحذيرٌ واحد", async () => {
  const slow = activateWeb({ rounds: [{ ms: 80 }] }, { progressDelayMs: 10 });
  const [a, b] = await Promise.all([slow.open(), slow.open()]);
  assert.deepStrictEqual([a, b], [true, true]);
  assert.strictEqual(slow.seen.panels.length, 1, "لوحةٌ واحدة");
  assert.strictEqual(slow.seen.progress.length, 1, "مؤشّرٌ واحد");
  const bad = activateWeb({ rounds: [{ fail: true, ms: 30 }] });
  await Promise.all([bad.open(), bad.open()]);
  assert.strictEqual(bad.seen.warnings.length, 1, "تحذيرٌ واحدٌ لا تحذيرٌ لكلّ نقرة");
});

test("‏[WEB-15] تحذيرٌ اختفى ولم يُغلَق لا يحبس أمرَ المساعدة: النقرةُ التالية تجلب من جديد", async () => {
  // وعدُ التحذير الأوّل لا يُحسم أبدًا، كإشعارٍ أُخفي بـEsc أو بقي في مركز الإشعارات.
  const { open, seen } = activateWeb({
    rounds: [{ fail: true }, { ms: 10 }],
    answer: (n) => (n === 1 ? new Promise(() => {}) : undefined),
  });
  void open();
  // حدٌّ للانتظار: عطبٌ يفشل بصمتٍ بلا تحذيرٍ يُحمِّر هنا لا يعلّق الملفَّ إلى مهلة CI.
  for (let i = 0; i < 400 && !seen.warnings.length; i++) await new Promise((r) => setTimeout(r, 5));
  assert.strictEqual(seen.warnings.length, 1, "النقرةُ الأولى قالت فشلَها");
  assert.strictEqual(await open(), true, "النقرةُ الثانيةُ جلبت وفتحت اللوحة");
  assert.ok(filled(seen.panels[0]));
});

test("‏[WEB-20] انتظارٌ أطولُ من ثانيتين يُقال في إشعارٍ أيضًا، ويُغلَق معه حين تصل البيانات", async () => {
  const slow = activateWeb({ rounds: [{ ms: 150 }] }, { progressDelayMs: 20, notifyDelayMs: 60 });
  assert.strictEqual(await slow.open(), true);
  await new Promise((r) => setImmediate(r));
  assert.deepStrictEqual(slow.seen.progressAt, [10, 15], "شريطُ الحالة أوّلًا، ثمّ الإشعار");
  assert.deepStrictEqual(slow.seen.progress, [slow.ext.COPY.helpLoading, slow.ext.COPY.helpLoading]);
  assert.deepStrictEqual(slow.seen.progressClosed.sort(), [10, 15], "والمؤشّران أُغلقا مع الوصول");
  // الافتراضُ ثانيتان، تقديرٌ لا قياس: بين الثانية التي ينقطع بعدها انتباهُ المستخدم عن عمله، والعشرِ التي
  // يترك بعدها. ولم يُقَس على شبكةٍ بطيئةٍ حقيقيّة.
  assert.strictEqual(loadWebEntry(fakeVscode({ rounds: [{}] }).vscode).HELP_TIMING.notifyDelayMs, 2000);
});

test("‏[WEB-20] انتظارٌ أقصرُ من مهلة الإشعار لا يُظهره: شريطُ الحالة وحدَه", async () => {
  const mid = activateWeb({ rounds: [{ ms: 80 }] }, { progressDelayMs: 10, notifyDelayMs: 300 });
  await mid.open();
  await new Promise((r) => setTimeout(r, 350));
  assert.deepStrictEqual(mid.seen.progressAt, [10], "لا إشعارَ بعد وصول البيانات");
});

test("‏[WEB-20] جلبٌ عالقٌ: الإشعارُ يُغلَق بالمهلة ثمّ يظهر التحذير، لا يبقى بجانبه", async () => {
  const { ext, open, seen } = activateWeb({ rounds: [{ hang: true }] }, { progressDelayMs: 10, notifyDelayMs: 20, timeoutMs: 80 });
  assert.strictEqual(await open(), false);
  assert.deepStrictEqual(seen.warnings, [ext.COPY.helpLoadFailed]);
  assert.ok(seen.closedAtWarning.includes(15), "إشعارُ التحميل أُغلق قبل أن يظهر التحذير");
});

// ‏[WEB-21] نصفُ جلب: وصل ملفٌّ وفشل الآخر.
const keysTab = (panel) => /"keys":\[\{/.test(panel.html);
const glossaryTab = (panel) => /"glossary":\[\{/.test(panel.html);

test("‏[WEB-21] وصل ملفٌّ وحدَه: يُعاد جلبُ الناقص مرّةً قبل الفتح، فتُفتح اللوحةُ بالاثنين", async () => {
  const { open, seen } = activateWeb({ rounds: [{ failFiles: ["keybindings.json"] }, {}] });
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.loads, 2, "جولتان: الأولى نصفُها فاشل، والثانيةُ كاملة");
  assert.ok(glossaryTab(seen.panels[0]) && keysTab(seen.panels[0]), "اللسانان مملوءان");
  assert.deepStrictEqual(seen.warnings, []);
});

test("‏[WEB-21] إعادةٌ فشلت كلُّها لا تُضيع ما وصل: تُفتح اللوحةُ بالنصف الأوّل", async () => {
  const { open, seen } = activateWeb({ rounds: [{ failFiles: ["keybindings.json"] }, { fail: true }] });
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.loads, 2);
  assert.ok(glossaryTab(seen.panels[0]), "المصطلحاتُ من الجولة الأولى باقية");
  assert.ok(!keysTab(seen.panels[0]), "والاختصاراتُ فارغةٌ كما وصلت");
  assert.deepStrictEqual(seen.warnings, [], "نصفُ بياناتٍ ليس فشلًا يُحذَّر منه");
});

test("‏[WEB-21] الجديدُ يحلّ محلّ القديم: ما في اللوحة من الجولة الأحدث لا الأولى", async () => {
  const fresh = JSON.stringify({ terms: [{ ar: "جديدٌ", en: "fresh-from-round-two" }] });
  const { open, seen } = activateWeb({ rounds: [{ failFiles: ["keybindings.json"] }, { content: { "glossary.json": fresh } }] });
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.loads, 2);
  assert.ok(seen.panels[0].html.includes("fresh-from-round-two"), "المصطلحاتُ من الجولة الثانية");
  assert.ok(keysTab(seen.panels[0]), "والاختصاراتُ وصلت فيها");
});

test("‏[WEB-21] الإعادةُ مرّةً في الجلسة: ملفٌّ غائبٌ حقًّا لا يؤخّر كلَّ فتح", async () => {
  const { open, seen } = activateWeb({ rounds: [{ failFiles: ["keybindings.json"] }] });
  await open();
  await open();
  assert.strictEqual(seen.loads, 2, "جلبُ التنشيط وإعادةٌ واحدة، لا إعادةٌ لكلّ نقرة");
});

test("‏[WEB-21] جلبٌ كاملٌ لا يُعاد: الإعادةُ للنصف وحدَه", async () => {
  const { open, seen } = activateWeb({ rounds: [{}] });
  await open();
  await open();
  assert.strictEqual(seen.loads, 1, "جلبُ التنشيط وحدَه");
});

const until = async (cond) => { for (let i = 0; i < 400 && !cond(); i++) await new Promise((r) => setTimeout(r, 5)); };

test("‏[WEB-22] «أعِد المحاولة» يجعل النقرةَ الانتظارَ الحاليّ: نقرةٌ أثناءها تنتظرها، وبعد تحذيرها الثاني تبدأ من جديد", async () => {
  // تحذيرٌ يبقى مفتوحًا حتّى يُجاب بيد الاختبار.
  const answers = [];
  const { ext, open, seen } = activateWeb({
    rounds: [{ fail: true }, { hang: true }],
    answer: () => new Promise((resolve) => answers.push(resolve)),
  }, { progressDelayMs: 1000, notifyDelayMs: 1000, timeoutMs: 400 });
  const a = open();                   // ‏(أ) جلبُ التنشيط فشل: تحذيرُها مفتوح، والانتظارُ فارغ
  await until(() => answers.length === 1);
  answers[0](ext.COPY.helpRetry);     // ‏(أ) «أعِد المحاولة»: جلبٌ جديدٌ يعلق
  await new Promise((r) => setTimeout(r, 50));
  // شرطُ التسلسل: النقرةُ التالية جاءت ومهلةُ (أ) لم تنتهِ.
  assert.strictEqual(seen.warnings.length, 1, "مهلةُ (أ) لم تنتهِ بعد");
  assert.strictEqual(open(), a, "نقرةٌ أثناء إعادة (أ) تنتظرها، لا تبدأ جلبًا آخرَ بجانبها");
  await until(() => answers.length === 2); // ‏(أ) انتهت مهلتُها فحذّرت ثانيةً
  assert.strictEqual(seen.warnings.length, 2);
  // والتحذيرُ لا يحبس النقرات [WEB-15]: التاليةُ محاولةٌ جديدة.
  const c = open();
  assert.notStrictEqual(c, a, "بعد التحذير تبدأ النقرةُ من جديد");
  await until(() => answers.length === 3);
  for (const r of answers) r(undefined);
  assert.deepStrictEqual(await Promise.all([a, c]), [false, false]);
});

test("‏[WEB-22] نقرةٌ والتحذيرُ مفتوح ثمّ «أعِد المحاولة»: انتظارٌ واحدٌ وتحذيرٌ واحد، لا اثنان", async () => {
  const answers = [];
  const { ext, open, seen } = activateWeb({
    rounds: [{ fail: true }, { fail: true, ms: 150 }],
    answer: () => new Promise((resolve) => answers.push(resolve)),
  }, { progressDelayMs: 10, notifyDelayMs: 1000 });
  const a = open();                   // ‏(أ) فشلت، وتحذيرُها مفتوح
  await until(() => answers.length === 1);
  const b = open();                   // ‏(ب) بدأت جلبًا والتحذيرُ مفتوح
  answers[0](ext.COPY.helpRetry);     // ‏(أ) «أعِد المحاولة»: تنضمّ إلى (ب)
  await until(() => answers.length === 2);
  await new Promise((r) => setTimeout(r, 100));
  assert.strictEqual(seen.warnings.length, 2, "تحذيرُ (أ) الأوّل وتحذيرُ (ب)، لا ثالثٌ من (أ)");
  assert.strictEqual(seen.loads, 2, "جلبُ التنشيط وجلبُ (ب) وحدَه");
  assert.strictEqual(seen.progressAt.length, 1, "مؤشّرٌ واحد");
  for (const r of answers) r(undefined);
  assert.deepStrictEqual(await Promise.all([a, b]), [false, false]);
});

// ── [WEB-26] الملفّان يُجلبان معًا، وكلٌّ يُحفَظ حالَ وصوله ──

test("‏[WEB-26] الملفّان يُطلبان معًا لا واحدًا بعد الآخر", async () => {
  const { open, seen } = activateWeb({ rounds: [{ ms: 30 }] });
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.inFlightMax, 2, "طُلب الثاني بعد وصول الأوّل: الجولةُ مجموعُ الزمنين لا أطولُهما");
});

for (const [stuck, arrived, tab] of [["keybindings.json", "glossary.json", glossaryTab], ["glossary.json", "keybindings.json", keysTab]]) {
  test(`‏[WEB-26] ${stuck} عالقٌ لا يُضيع ${arrived}: تُفتح اللوحةُ بما وصل بعد المهلة، بلا تحذير`, async () => {
    const { open, seen } = activateWeb({ rounds: [{ hangFiles: [stuck] }] }, { progressDelayMs: 10, notifyDelayMs: 1000, timeoutMs: 60 });
    assert.strictEqual(await open(), true, "ما وصل ضاع مع العالق: لم تُفتح اللوحة");
    assert.deepStrictEqual(seen.warnings, [], "ملفٌّ وصل وحُذِّر كأنّ الجلبَ فشل كلُّه");
    assert.ok(tab(seen.panels[0]), `${arrived} لم يصل إلى اللوحة`);
    // ونصفُ جلبٍ يُعاد مرّةً كما في ‏[WEB-21]، ثمّ تُفتح بما عندها.
    assert.strictEqual(seen.loads, 2);
  });
}

// نقرةٌ بين وصول الملفّين: إعادةُ ‏[WEB-21] تُطلب جولةً جديدة، لا تذهب في انتظار الجولة الجارية.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

test("‏[WEB-26] نقرةٌ بعد وصول ملفٍّ وقبل فشل الآخر: يُعاد جلبُه مرّةً فتُفتح اللوحةُ بالاثنين", async () => {
  const { open, seen } = activateWeb({ rounds: [{ failFiles: ["keybindings.json"], fileMs: { "keybindings.json": 120 } }, {}] });
  await sleep(40);
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.loads, 2, "إعادةُ الجلسة ذهبت في انتظار الجولة الجارية");
  assert.ok(glossaryTab(seen.panels[0]) && keysTab(seen.panels[0]), "النقرةُ بين الوصولين فتحت اللوحةَ بالنصف");
});

test("‏[WEB-26] نقرةٌ بعد وصول ملفٍّ والآخرُ عالق: المهلةُ تقطعه ثمّ يُعاد في جولةٍ جديدة", async () => {
  const { open, seen } = activateWeb({ rounds: [{ hangFiles: ["keybindings.json"] }, {}] },
    { progressDelayMs: 10, notifyDelayMs: 1000, timeoutMs: 80 });
  await sleep(30);
  assert.strictEqual(await open(), true);
  assert.strictEqual(seen.loads, 2, "إعادةُ الجلسة ذهبت في انتظار الجولة الجارية");
  assert.ok(glossaryTab(seen.panels[0]) && keysTab(seen.panels[0]), "النقرةُ بين الوصولين فتحت اللوحةَ بالنصف");
  assert.deepStrictEqual(seen.warnings, []);
});

// ── [WEB-27] التبويبُ المطلوب يعبر انتظارَ الويب ──

test("‏[WEB-27] نقرةٌ تطلب الاختصاراتِ أثناء التحميل تُفتح اللوحةُ عليها، وآخرُ نقرةٍ تغلب", async () => {
  const one = activateWeb({ rounds: [{ ms: 40 }] });
  assert.strictEqual(await one.open({ tab: "keys" }), true);
  assert.match(one.seen.panels[0].html, /const START_TAB = "keys";/, "طلبُ التبويب ضاع في انتظار البيانات");
  // نقرتان أثناء التحميل: الثانيةُ تنضمّ إلى الأولى ‏[WEB-15]، واللوحةُ على ما طلبته الأحدث.
  const two = activateWeb({ rounds: [{ ms: 40 }] });
  const a = two.open();
  const b = two.open({ tab: "keys" });
  assert.deepStrictEqual(await Promise.all([a, b]), [true, true]);
  assert.strictEqual(two.seen.panels.length, 1);
  assert.match(two.seen.panels[0].html, /const START_TAB = "keys";/, "النقرةُ المنضمّة فُتحت على طلب الأولى");
  // ونقرةٌ بلا طلبٍ تنضمّ بعد نقرةٍ طلبت (الجولةُ ثمّ لوحةُ الأوامر): لا تمحو الطلب.
  const three = activateWeb({ rounds: [{ ms: 40 }] });
  const c = three.open({ tab: "keys" });
  const d = three.open();
  assert.deepStrictEqual(await Promise.all([c, d]), [true, true]);
  assert.match(three.seen.panels[0].html, /const START_TAB = "keys";/, "نقرةٌ بلا طلبٍ محت طلبَ ما قبلها");
});
