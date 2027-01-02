"use strict";
// مُعينُ مِجَسّ الهاتف [T392]: خادمٌ على 127.0.0.1 يكتب منفذَه في مجلّد الحالة، وينفّذ طلباتِ phone_web.live.mjs في نافذته.
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const vscode = require("vscode");

let keys = 0, answer = null;
const ACTIONS = {
  open: async ({ file }) => {
    const uri = vscode.Uri.joinPath(vscode.workspace.workspaceFolders[0].uri, file);
    await vscode.window.showTextDocument(uri, { preview: false });
    return vscode.window.activeTextEditor.document.languageId;
  },
  terminal: async () => { vscode.window.createTerminal("probe").show(); return true; },
  install: async ({ vsix }) => { await vscode.commands.executeCommand("workbench.extensions.installExtension", vscode.Uri.file(vsix)); return true; },
  // كما تكتب صفحةُ الإعدادات: في مستوى المستخدم، لا في المجلّد.
  set: async ({ key, value }) => { await vscode.workspace.getConfiguration().update(key, value, vscode.ConfigurationTarget.Global); return true; },
  // الافتراضُ كما يراه السجلُّ بعد كلّ من سجّل فيه.
  defaultOf: async ({ key }) => vscode.workspace.getConfiguration().inspect(key)?.defaultValue ?? null,
  keys: async () => keys,
  // حقلُ إدخالٍ فيه اسم، ولا يُنتظر جوابُه: يقبله «تم» بعده [T1208].
  input: async ({ value }) => { answer = null; vscode.window.showInputBox({ value, ignoreFocusOut: true }).then(v => { answer = v ?? ""; }); return true; },
  answer: async () => answer,
  // التلميحُ عند حرفٍ من السطر الثاني في الملفّ المفتوح، بالأمر الذي في قائمة المحرّر [T686].
  hover: async ({ character }) => {
    const at = new vscode.Position(1, character);
    vscode.window.activeTextEditor.selection = new vscode.Selection(at, at);
    await vscode.commands.executeCommand("mihrab.phone.showHover");
    return true;
  },
};

exports.activate = context => {
  context.subscriptions.push(vscode.commands.registerCommand("phoneProbe.key", () => { keys++; }));
  // أطولُ من نصف الشاشة: القصيرُ لا يكبّره المقبض.
  context.subscriptions.push(vscode.languages.registerHoverProvider("javascript", { provideHover: () => new vscode.Hover(Array.from({ length: 40 }, (_, i) => `سطر ${i + 1}`).join("\n\n")) }));
  const folder = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
  if (!folder) return;
  const server = http.createServer((req, res) => {
    let body = "";
    req.on("data", d => { body += d; });
    req.on("end", async () => {
      const reply = o => { res.setHeader("content-type", "application/json"); res.end(JSON.stringify(o)); };
      try { const { action, ...args } = JSON.parse(body); reply({ value: await ACTIONS[action](args) }); }
      catch (e) { reply({ error: String(e && e.message || e) }); }
    });
  });
  // الاسمُ آخرًا: المِجَسّ ينتظر ظهورَ الملفّ، فلا يراه قبل أن يُكتب فيه المنفذ.
  const file = path.join(folder, ".phone-probe-port");
  server.listen(0, "127.0.0.1", () => { fs.writeFileSync(file + ".part", String(server.address().port)); fs.renameSync(file + ".part", file); });
  context.subscriptions.push({ dispose: () => server.close() });
};
