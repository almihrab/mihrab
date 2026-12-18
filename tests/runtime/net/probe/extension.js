// مِجَسُّ الشبكة الحيّ داخلَ محراب [NET-PROBE]: يفعل ما يفعله مستخدمٌ يفتح مشروعًا، ولا ينقر شيئًا على الشاشة.
// ‏schema.json بـ$schema من schemastore (‏json-schemas)، وindex.js يستورد حزمةً غيرَ مثبَّتة (‏ts-types)، وpackage.json
// مع إكمالٍ ومرورٍ على اسم حزمة (‏npm-package-info). يكتب كلَّ خطوةٍ في PROBE_OUT، وPROBE-END في آخرها.
// وأوّلَ شيءٍ يطلب الشاهدَ (‏PROBE_CANARY) عبر https: مضيفُ الامتدادات يمرّره بالوكيل إن احترم http.proxy.
const vscode = require("vscode");
const https = require("https");
const fs = require("fs");
const path = require("path");
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

exports.activate = async () => {
  const out = process.env.PROBE_OUT, t0 = Date.now();
  if (!out) return;
  const log = (m) => fs.appendFileSync(out, ((Date.now() - t0) / 1000).toFixed(1) + "\t" + m + "\n");
  const wait = Number(process.env.PROBE_WAIT || 20) * 1000;
  try {
    const root = vscode.workspace.workspaceFolders[0].uri.fsPath;
    const cfg = vscode.workspace.getConfiguration();
    for (const k of (process.env.PROBE_KEYS || "").split(",").filter(Boolean)) {
      log("cfg " + k + " = " + JSON.stringify(cfg.get(k)));
      // ‏get يُرجع قيمةَ settings.json ولو لم يسجّل المفتاحَ أحد؛ التسجيلُ يقول إنّه حيّ.
      const i = cfg.inspect(k);
      log("reg " + k + " = " + String(!!i && i.defaultValue !== undefined));
    }
    if (process.env.PROBE_CANARY) {
      await new Promise(r => {
        const q = https.get("https://" + process.env.PROBE_CANARY + "/", { timeout: 5000 }, res => { res.resume(); r(); });
        q.on("error", () => r()); q.on("timeout", () => { q.destroy(); r(); });
      });
      log("canary");
    }
    const open = async (name) => {
      const doc = await vscode.workspace.openTextDocument(path.join(root, name));
      await vscode.window.showTextDocument(doc, { preview: false });
      log("opened " + name);
      return doc;
    };
    await open("schema.json");
    await sleep(wait);
    await open("index.js");
    await sleep(wait);
    const pj = await open("package.json");
    await sleep(5000);
    const text = pj.getText();
    const at = (needle, delta) => pj.positionAt(text.indexOf(needle) + delta);
    for (const [name, cmd, pos] of [
      ["complete-name", "vscode.executeCompletionItemProvider", at('"expr"', 5)],
      ["hover-pkg", "vscode.executeHoverProvider", at('"lodash"', 3)],
    ]) {
      const r = await vscode.commands.executeCommand(cmd, pj.uri, pos);
      const n = cmd.includes("Hover") ? (r || []).length : ((r && r.items) || []).length;
      log("done " + name + " n=" + n);
      await sleep(5000);
    }
    log("PROBE-END");
  } catch (e) {
    log("ERR " + ((e && e.stack) || e));
    log("PROBE-END");
  }
};
