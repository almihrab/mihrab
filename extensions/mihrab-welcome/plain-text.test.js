"use strict";
// رسائلُ الإضافة تُعرض كما كُتبت [SEC-11]. يُقاس بما يقرأ به المنبعُ نصَّ الرسالة، من لقطته لا من نسخةٍ عندنا.
const { test, after } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { plain } = require("./plain-text.js");
const { activateNameGuard } = require("./name-guard.js");
const { exportForPrint } = require("./print-command.js");
const { fontPath, WOFF2_MAGIC } = require("./bundled-font.js");
const { PhoneGit } = require("./phone-git.js");

const ROOT = path.join(__dirname, "..", "..");
const upstream = fs.readFileSync(path.join(ROOT, "tests/apply/snapshot/src/vs/base/common/linkedText.ts"), "utf8");
const literal = /^const LINK_REGEX = \/(.+)\/(\w+);\r?$/m.exec(upstream);
assert.ok(literal, "تعبيرُ المنبع تغيّر موضعُه أو اسمُه في linkedText.ts");
const parts = (text) => [...text.matchAll(new RegExp(literal[1], literal[2]))].length;

const NAME = "[a](file:x.y)";
const event = () => ({ dispose() {} });

/** يجمع كلَّ رسالةٍ تُعرض. و`pick` ما يضغطه المستخدم. */
function host(pick) {
  const said = [];
  const show = async (text, ...rest) => { said.push(text); return pick && rest.find((r) => r === pick); };
  return {
    said,
    window: { showInformationMessage: show, showWarningMessage: show, showErrorMessage: show },
    workspace: { onDidCreateFiles: event, onDidRenameFiles: event },
  };
}
const allPlain = (said, count) => {
  assert.equal(said.length, count, "لم تُعرض الرسائلُ المنتظرة");
  for (const text of said) {
    assert.ok(text.includes("[a]"), `رسالةٌ لا تحمل الاسم، فلا يُقاس بها شيء: ${text}`);
    assert.equal(parts(text), 0, "الرسالةُ لا تُعرض كما كُتبت");
  }
};

test("المقياسُ نفسُه يعمل [SEC-11]", () => {
  assert.equal(parts(NAME), 1);
});

test("plain: النصُّ يبقى مقروءًا، وما لا يعني المنبعَ لا يتغيّر", () => {
  assert.equal(plain(NAME), "[a] (file:x.y)");
  assert.equal(plain("[a](b)[c](d)"), "[a] (b)[c] (d)", "كلُّ المواضع لا أوّلُها");
  for (const same of ["تقرير [2] (نهائيّ).txt", "a(b)[c]", ""]) assert.equal(plain(same), same);
  assert.equal(plain(new Error("x")), "Error: x");
});

test("أسماءُ الملفّات: التحذيرُ ورسالةُ إعادة التسمية ورسالةُ الفشل", async () => {
  for (const answer of [async () => true, async () => { throw new Error(NAME); }]) {
    const vs = host("نظِّف الاسم");
    vs.WorkspaceEdit = class { renameFile() {} };
    vs.workspace.applyEdit = answer;
    const uri = { path: "/p/x\u202E" + NAME + ".txt", with: (o) => o };
    await activateNameGuard(vs).inspect(uri);
    allPlain(vs.said, 2);
  }
});

test("التصديرُ للطباعة: رسالةُ النجاح ورسالةُ الفشل", async () => {
  // بلا خطٍّ محزومٍ لا يصل التصديرُ إلى رسالةٍ فيها اسم.
  const ext = fs.mkdtempSync(path.join(os.tmpdir(), "mihrab-plain-"));
  after(() => fs.rmSync(ext, { recursive: true, force: true }));
  fs.mkdirSync(path.dirname(fontPath(ext)));
  fs.writeFileSync(fontPath(ext), WOFF2_MAGIC);
  for (const fails of [false, true]) {
    const vs = host();
    Object.assign(vs.window, {
      activeTextEditor: { document: { getText: () => "س", fileName: "/p/" + NAME + ".txt" } },
      showSaveDialog: async () => ({}),
    });
    vs.Uri = { file: (f) => f };
    vs.workspace.fs = { writeFile: async () => { if (fails) throw new Error("/p/" + NAME); } };
    await exportForPrint(vs, { extensionPath: ext });
    allPlain(vs.said, 1);
  }
});

test("Git على الهاتف: اسمُ الفرع وأسماءُ الملفّات الكبيرة", async () => {
  const vs = host(), git = new PhoneGit(vs, { repositories: [] });
  const repo = { rootUri: { fsPath: "/p" }, state: {} };
  await git.say("لم يُدفع.", { text: `الفرع \u2068${NAME}\u2069 محمي.`, action: "branch" }, new Error("x"), repo);
  await git.askBig(repo, [NAME], [], false);
  await git.askBig(repo, [NAME, "b"], [], false);
  allPlain(vs.said, 3);
});

/** ⇒ ما بعد قوس plain المقابل: فاصلةٌ أو قوسٌ إن أحاطت بالوسيط الأوّل كلِّه. */
function afterPlain(source, at) {
  for (let i = at, depth = 0; i < source.length; i++) {
    if (source[i] === "(") depth++;
    else if (source[i] === ")" && --depth === 0) return source.slice(i + 1).trimStart()[0];
  }
}

test("كلُّ رسالةٍ في الإضافات ثابتةٌ من COPY أو تمرّ من plain", () => {
  const loose = [];
  let seen = 0;
  for (const ext of fs.readdirSync(path.join(ROOT, "extensions"))) {
    const dir = path.join(ROOT, "extensions", ext);
    if (!fs.statSync(dir).isDirectory()) continue;
    for (const file of fs.readdirSync(dir, { recursive: true }).map(String)) {
      if (!/\.[cm]?js$/.test(file) || /\.test\.[cm]?js$/.test(file) || /(^|[\\/])(node_modules|dist)[\\/]/.test(file)) continue;
      const source = fs.readFileSync(path.join(dir, file), "utf8");
      for (const m of source.matchAll(/show(?:Information|Warning|Error)Message\(\s*([^\n]*)/g)) {
        seen++;
        const at = m.index + m[0].length - m[1].length;
        const whole = m[1].startsWith("plain(") && /[,)]/.test(afterPlain(source, at));
        if (!whole && !/^[A-Z_]+\.\w+\s*[,)]/.test(m[1])) loose.push(`${ext}/${file}: ${m[1]}`);
      }
    }
  }
  assert.ok(seen > 40, `لم يُقرأ إلّا ${seen} موضعًا`);
  assert.deepEqual(loose, [], "رسالةٌ ليست ثابتةً ولا تمرّ من plain");
});
