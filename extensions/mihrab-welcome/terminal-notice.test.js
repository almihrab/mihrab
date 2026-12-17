"use strict";
/** اختباراتُ شارة الطرفيّة ورسالتها [DR-03] — ببديلِ vscode متحكَّمٍ فيه. */
const test = require("node:test");
const assert = require("node:assert");
const T = require("./terminal-notice.js");

/** محرّرٌ نشطٌ فيه عربيّة: شرطُ الرسالة حيث لا تكاملَ صدفة. */
const editorWith = (text) => ({ document: { getText: () => text } });
const ARABIC_EDITOR = editorWith('اطبع("مرحبا يا عالم")');
const noWait = async () => {};
/** الرسالةُ تُطلَق من sync بلا انتظار: نُفرغ طابورَ الوعود. */
const flush = () => new Promise((r) => setImmediate(r));

function fakeVscode(opts = {}) {
  const state = { shown: 0, hidden: 0, visible: false, info: [], executed: [], item: null };
  const listeners = {};
  const on = (name) => (cb) => { listeners[name] = cb; return { dispose() {} }; };
  const vscode = {
    StatusBarAlignment: { Right: 2 },
    window: {
      activeTextEditor: "activeEditor" in opts ? opts.activeEditor : ARABIC_EDITOR,
      activeTerminal: opts.activeTerminal,
      terminals: opts.terminals || [],
      createStatusBarItem: (...args) => {
        state.args = args;
        state.item = {
          show: () => { state.shown++; state.visible = true; },
          hide: () => { state.hidden++; state.visible = false; },
          dispose() {},
        };
        return state.item;
      },
      onDidOpenTerminal: on("open"),
      onDidCloseTerminal: on("close"),
      onDidChangeActiveTerminal: on("active"),
      showInformationMessage: async (m, ...items) => {
        state.info.push({ m, items });
        const a = typeof opts.answer === "function" ? opts.answer(m, items) : opts.answer;
        return a === undefined ? undefined : items[a];
      },
    },
    commands: { executeCommand: async (...a) => { state.executed.push(a); } },
  };
  if (opts.shellApi !== false) vscode.window.onDidStartTerminalShellExecution = on("exec");
  return { vscode, state, listeners };
}

/** ذاكرةُ حالةٍ زائفةٌ بسلوك `Memento`. */
function fakeMemento(initial = {}) {
  const store = { ...initial };
  return { get: (k) => store[k], update: async (k, v) => { store[k] = v; }, _store: store };
}

/** تنفيذُ أمرٍ في طرفيّةٍ يطبع هذه المقاطع. */
async function run(listeners, terminal, ...chunks) {
  const execution = { reads: 0, read: async function* () { execution.reads++; yield* chunks; } };
  await listeners.exec({ terminal, execution });
  await flush();
  return execution;
}

test("لا شارةَ بفتح طرفيّة ولا بأمرٍ لاتينيّ: الشارةُ لا تسبق ما تصفه", async () => {
  const t = { name: "pwsh" };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  t.shellIntegration = {};
  await listeners.open(t);
  await run(listeners, t, "\x1b[32mOn branch main\x1b[0m\r\n", "nothing to commit\r\n");
  assert.strictEqual(state.visible, false);
  assert.strictEqual(state.info.length, 0, "ولا رسالة");
  h.dispose();
});

test("أوّلُ عربيّةٍ في المخرجات: تظهر الشارةُ والرسالةُ مرّةً واحدة", async () => {
  const t = { name: "pwsh", shellIntegration: {} };
  const memento = fakeMemento();
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, memento, { wait: noWait });
  await run(listeners, t, "PS> ", "مرحبا يا عالم\r\n");
  assert.strictEqual(state.visible, true);
  assert.strictEqual(state.info.length, 1);
  assert.strictEqual(memento.get(T.STATE_KEY), true);
  await run(listeners, t, "مرحبا مرّةً أخرى\r\n");
  assert.strictEqual(state.info.length, 1, "لا رسالةَ ثانية");
  h.dispose();
});

test("الشارةُ تتبع الطرفيّةَ النشطة، وتختفي بإغلاق طرفيّتها", async () => {
  const ar = { name: "ar", shellIntegration: {} }, git = { name: "git", shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: ar, terminals: [ar, git] });
  const h = T.activateTerminalNotice(vscode, fakeMemento({ [T.STATE_KEY]: true }), { wait: noWait });
  await run(listeners, ar, "سطرٌ عربيّ\r\n");
  assert.strictEqual(state.visible, true);
  vscode.window.activeTerminal = git; listeners.active(git);
  assert.strictEqual(state.visible, false, "طرفيّةٌ لاتينيّة ⇒ لا شارة");
  vscode.window.activeTerminal = ar; listeners.active(ar);
  assert.strictEqual(state.visible, true, "العودةُ تعيدها");
  listeners.close(ar); vscode.window.activeTerminal = git; listeners.active(git);
  vscode.window.activeTerminal = undefined; listeners.active(undefined);
  assert.strictEqual(state.visible, false);
  h.dispose();
});

test("الشارةُ زرٌّ يشرح: نصُّها يسمّي الطرفيّة، والنقرُ أمرُ الشرح", () => {
  const { vscode, state } = fakeVscode();
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  assert.ok(state.item.text.includes("الطرفيّة"), "يقول أين");
  assert.ok(state.item.text.startsWith("$(info)"), "قيدٌ معروفٌ لا عطل");
  assert.strictEqual(state.item.command, T.SHOW_AGAIN_CMD);
  assert.strictEqual(state.args[0], "mihrab.terminalBidiBadge", "معرّفٌ ثابت");
  assert.ok(state.item.name, "لها اسمٌ في «إدارة عناصر شريط الحالة»");
  assert.ok(state.item.accessibilityInformation.label.length > 20);
  assert.strictEqual(state.item.backgroundColor, undefined, "لا خلفيّةَ تحذير");
  h.dispose();
});

test("الشرحُ يسمّي القيدَ منبعيًّا ويبرّئ البرنامج ويقول الحلّ، بزرّين", async () => {
  const { vscode, state } = fakeVscode();
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await h.showAgain();
  const { m, items } = state.info[0];
  assert.ok(m.includes("xterm") && m.includes("لا في برنامجك"));
  assert.ok(m.includes("وسّع اللوحة"), "الحلُّ مكتوب");
  assert.deepStrictEqual(items, [T.COPY.maximize, T.COPY.hideBadge]);
  h.dispose();
});

test("«كبّر الطرفيّة» يكبّرها فعلًا", async () => {
  const { vscode, state } = fakeVscode({ answer: 0 });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await h.showAgain();
  assert.deepStrictEqual(state.executed, [[T.MAXIMIZE_CMD]]);
  assert.strictEqual(state.info.length, 1, "الأمرُ لمستخدمٍ جديد رسالةٌ واحدة لا رسالتان");
  h.dispose();
});

test("«أخفِ الشارة» يُخفيها ويقول كيف تعود، والإخفاءُ يصمد، والأمرُ يعيدها", async () => {
  const t = { shellIntegration: {} };
  const memento = fakeMemento();
  const a = fakeVscode({ activeTerminal: t, terminals: [t], answer: 1 });
  const h = T.activateTerminalNotice(a.vscode, memento, { wait: noWait });
  await run(a.listeners, t, "عربيّ\r\n");
  await flush();
  assert.strictEqual(memento.get(T.BADGE_HIDDEN_KEY), true);
  assert.strictEqual(a.state.visible, false);
  assert.deepStrictEqual(a.state.executed, [], "الإخفاءُ لا يكبّر شيئًا");
  assert.ok(a.state.info.some(({ m }) => m.includes("لماذا ينكسر السطر العربي في الطرفية")), "مقبضُ العودة مسمًّى");
  h.dispose();

  // جلسةٌ جديدة: مخفيّةٌ رغم العربيّة، حتّى يُنفَّذ الأمر.
  const b = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h2 = T.activateTerminalNotice(b.vscode, memento, { wait: noWait });
  await run(b.listeners, t, "عربيّ\r\n");
  assert.strictEqual(b.state.visible, false);
  await h2.showAgain();
  assert.strictEqual(memento.get(T.BADGE_HIDDEN_KEY), undefined);
  assert.strictEqual(b.state.visible, true);
  h2.dispose();
});

test("بلا تكامل صدفة: لا شارة، والرسالةُ بشرطها القديم (محرّرٌ عربيّ)", async () => {
  const cmd = { name: "cmd" }; // لا shellIntegration بعد الانتظار
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: cmd, terminals: [cmd] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await listeners.open(cmd);
  assert.strictEqual(state.info.length, 1);
  assert.strictEqual(state.visible, false);
  h.dispose();
});

test("بتكامل صدفة: فتحُ الطرفيّة مع محرّرٍ عربيّ لا يحرق الرسالة — ننتظر المخرجات", async () => {
  const t = { name: "pwsh" };
  const memento = fakeMemento();
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, memento, { wait: async () => { t.shellIntegration = {}; } });
  await listeners.open(t);
  assert.strictEqual(state.info.length, 0);
  assert.strictEqual(memento.get(T.STATE_KEY), undefined);
  h.dispose();
});

test("واجهةٌ بلا قراءة المخرجات (أقدمُ من 1.93): الشرطُ القديمُ فورًا", async () => {
  const t = {};
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t], shellApi: false });
  let waited = false;
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: async () => { waited = true; } });
  await listeners.open(t);
  assert.strictEqual(waited, false);
  assert.strictEqual(state.info.length, 1);
  h.dispose();
});

test("لا رسالةَ بلا سياقٍ عربيّ ولا بلا محرّر — الفرصةُ واحدةٌ للأبد", async () => {
  for (const activeEditor of [editorWith("const x = 1;"), undefined]) {
    const memento = fakeMemento();
    const { vscode, state, listeners } = fakeVscode({ activeEditor });
    const h = T.activateTerminalNotice(vscode, memento, { wait: noWait });
    await listeners.open({});
    assert.strictEqual(state.info.length, 0);
    assert.strictEqual(memento.get(T.STATE_KEY), undefined);
    h.dispose();
  }
});

test("من رأى الرسالةَ قبلُ لا يراها ثانية، والشارةُ تظهر له عند العربيّة", async () => {
  const t = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento({ [T.STATE_KEY]: true }), { wait: noWait });
  await listeners.open(t);
  await run(listeners, t, "عربيّ\r\n");
  assert.strictEqual(state.info.length, 0);
  assert.strictEqual(state.visible, true);
  h.dispose();
});

test("سببان معًا ⇒ رسالةٌ واحدة", async () => {
  const a = { shellIntegration: {} }, b = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: a, terminals: [a, b] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await Promise.all([run(listeners, a, "عربيّ"), run(listeners, b, "عربيّ")]);
  assert.strictEqual(state.info.length, 1);
  h.dispose();
});

test("مخرجاتٌ تنقطع بخطأ لا تُفشل شيئًا", async () => {
  const t = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await listeners.exec({ terminal: t, execution: { read: async function* () { yield "a"; throw new Error("closed"); } } });
  assert.strictEqual(state.visible, false);
  h.dispose();
});

test("عنوانُ الأمر بلا شدّة: من يكتب «طرفية» في لوحة الأوامر يجده", () => {
  const pkg = require("./package.json");
  const cmd = pkg.contributes.commands.find((c) => c.command === T.SHOW_AGAIN_CMD);
  assert.ok(cmd.title.includes("طرفية") && !/[\u064B-\u0652]/.test(cmd.title), cmd.title);
  assert.ok(T.COPY.hidden.includes(cmd.title), "الرسالةُ تسمّي الأمرَ كما هو");
});

test("عربيّةٌ في طرفيّةٍ غير نشطة: لا رسالةَ حتّى تُعرَض، ثمّ تظهر مع الشارة", async () => {
  const shown = { shellIntegration: {} }, bg = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: shown, terminals: [shown, bg] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await run(listeners, bg, "عربيّ\r\n");
  assert.strictEqual(state.info.length, 0);
  assert.strictEqual(state.visible, false);
  vscode.window.activeTerminal = bg; listeners.active(bg); await flush();
  assert.strictEqual(state.visible, true);
  assert.strictEqual(state.info.length, 1);
  h.dispose();
});

test("إغلاقُ الطرفيّة النشطة يُخفي الشارةَ وحدَه، بلا حدثِ تبديل", async () => {
  const t = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento({ [T.STATE_KEY]: true }), { wait: noWait });
  await run(listeners, t, "عربيّ");
  assert.strictEqual(state.visible, true);
  listeners.close(t); // المحرّرُ قد يُبقي activeTerminal على الكائن نفسِه لحظةً
  assert.strictEqual(state.visible, false);
  h.dispose();
});

test("مسارُ مجلّدٍ عربيّ في سلاسل OSC ليس سطرًا عربيًّا", async () => {
  const t = { shellIntegration: {} };
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  await run(listeners, t, "\x1b]633;P;Cwd=D:\\مشاريع\x07On branch main\r\n", "\x1b]0;مشاريع\x1b\\done\r\n");
  assert.strictEqual(state.visible, false);
  assert.strictEqual(state.info.length, 0);
  h.dispose();
});

test("طرفيّةٌ عُلِّمت لا تُقرأ مخرجاتُها ثانية", async () => {
  const t = { shellIntegration: {} };
  const { vscode, listeners } = fakeVscode({ activeTerminal: t, terminals: [t] });
  const h = T.activateTerminalNotice(vscode, fakeMemento({ [T.STATE_KEY]: true }), { wait: noWait });
  await run(listeners, t, "عربيّ");
  const second = await run(listeners, t, "x");
  assert.strictEqual(second.reads, 0);
  h.dispose();
});

test("بعد dispose لا شيء: لا شارةَ ولا رسالة", async () => {
  const t = { shellIntegration: {} }, cmd = {};
  const { vscode, state, listeners } = fakeVscode({ activeTerminal: t, terminals: [t, cmd] });
  const h = T.activateTerminalNotice(vscode, fakeMemento(), { wait: noWait });
  h.dispose();
  await run(listeners, t, "عربيّ");
  await listeners.open(cmd);
  assert.strictEqual(state.shown, 0);
  assert.strictEqual(state.info.length, 0);
});
