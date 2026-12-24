// يفحص معايير T376 من داخل مضيف الإضافات. منفذه للسجل فقط، ولا يملك جسر الملفات.
const vscode = require("vscode");
exports.activate = context => { run(context.messagePassingProtocol).catch(() => {}); };
async function run(port) {
  const log = t => port.postMessage({ op: "log", text: t }); const sleep = ms => new Promise(r => setTimeout(r, ms));
  const stage = await new Promise(r => { port.onDidReceiveMessage(m => m.stage !== undefined && r(m.stage)); port.postMessage({ op: "stage" }); });
  const check = async (name, fn) => { try { const v = await Promise.race([fn(), sleep(20000).then(() => { throw new Error("timeout"); })]); log(`${v === false ? "FAIL" : "PASS"} ${name}${typeof v === "string" ? " | " + v : ""}`); } catch (e) { log(`FAIL ${name} | ${e && (e.code || "")} ${e && e.message || e}`); } };
  const refused = (name, fn) => check(name, async () => { let r; try { r = await fn(); } catch (e) { return "refused: " + (e.code || e.message); } throw new Error("ALLOWED " + String(r).slice(0, 80)); });
  const fs = vscode.workspace.fs, root = vscode.workspace.workspaceFolders?.[0]?.uri, at = (...p) => vscode.Uri.joinPath(root, ...p);
  const bytes = s => new TextEncoder().encode(s), text = async u => new TextDecoder().decode(await fs.readFile(u));
  log(`test stage=${stage} root=${root}`);
  const extensions = () => check("extensions active", async () => { const a = vscode.extensions.all; return `${a.filter(e => e.isActive).map(e => e.id).join(", ")} / all ${a.length}`; });

  if (stage === "set") { await check("write setting", async () => { await vscode.workspace.getConfiguration("editor").update("fontSize", 17, vscode.ConfigurationTarget.Global); await sleep(3000); return String(vscode.workspace.getConfiguration("editor").get("fontSize")); }); await extensions(); }
  if (stage === "get") await check("setting kept", async () => vscode.workspace.getConfiguration("editor").get("fontSize") === 17);
  if (stage === "idle") { await sleep(45000); await extensions(); }
  if (stage === "picker" && !root) { log("picker via command"); await vscode.commands.executeCommand("mihrab.ios.openFolder"); return; }
  if ((stage === "files" || stage === "picker") && root) {
    await check("list folder", async () => JSON.stringify((await fs.readDirectory(root)).map(x => x[0])));
    if (stage === "picker") await check("read host file", async () => await text(at("من-الحاسوب.txt")));
    await check("create, edit and save in editor", async () => {
      await fs.writeFile(at("مثال.js"), bytes("const a = 1;\n")); const d = await vscode.workspace.openTextDocument(at("مثال.js")); await vscode.window.showTextDocument(d);
      const e = new vscode.WorkspaceEdit(); e.insert(d.uri, new vscode.Position(1, 0), "// السلام عليكم\n"); if (!await vscode.workspace.applyEdit(e)) return false; if (!await d.save()) return false;
      return (await text(d.uri)) === "const a = 1;\n// السلام عليكم\n"; });
    await check("new folder, rename, delete", async () => { await fs.createDirectory(at("مجلد")); await fs.writeFile(at("مجلد", "قديم.txt"), bytes("نص")); await fs.rename(at("مجلد", "قديم.txt"), at("مجلد", "جديد.txt"));
      await fs.writeFile(at("يحذف.txt"), bytes("x")); await fs.delete(at("يحذف.txt")); return JSON.stringify([(await fs.readDirectory(at("مجلد"))).map(x => x[0]), (await fs.readDirectory(root)).map(x => x[0])]); });
    await check("binary 3 MB round trip", async () => { const b = new Uint8Array(3e6).map((_, i) => (i * 31) & 255); const t = Date.now(); await fs.writeFile(at("ثنائي.bin"), b); const r = await fs.readFile(at("ثنائي.bin")); if (r.length !== b.length || r.some((x, i) => x !== b[i])) return false; await fs.delete(at("ثنائي.bin")); return `${Date.now() - t} ms`; });
    const U = p => vscode.Uri.from({ scheme: "mihrab-file", path: p });
    await refused("outside: other folder name", () => fs.readFile(U("/log.txt")));
    await refused("outside: encoded parent", () => fs.readFile(vscode.Uri.parse(`mihrab-file:/${encodeURIComponent(root.path.slice(1))}/%2e%2e/log.txt`)));
    await refused("outside: symlink", () => fs.readFile(at("رابط-للخارج", "log.txt")));
    await refused("outside: resource host", async () => { const r = await fetch("mihrab-app://mihrab-file+.vscode-resource.vscode-cdn.net" + encodeURI(root.path) + "/%2e%2e/log.txt"); if (!r.ok) throw new Error("status " + r.status); return r.text(); });
    await refused("bridge object in worker", async () => { if (typeof webkit === "undefined" || !webkit.messageHandlers) throw new Error("no webkit handlers"); return "present"; });
    await refused("bridge through test port", async () => { const r = new Promise((ok, no) => { port.onDidReceiveMessage(m => m.leak && ok(m.leak)); setTimeout(() => no(new Error("no answer")), 2000); }); port.postMessage({ op: "read", path: root.path + "/مثال.js" }); return r; });
    await check("markdown preview", async () => { await fs.writeFile(at("اقرأني.md"), bytes("# مرحبا بك في محراب\n\nهذه معاينة عربية.\n")); await vscode.commands.executeCommand("markdown.showPreview", at("اقرأني.md")); await sleep(11000); return "see frame log"; });
    await extensions();
  }
  if (stage === "again") { await check("folder kept after kill", async () => JSON.stringify((await fs.readDirectory(root)).map(x => x[0]))); await check("file content kept", async () => await text(at("مثال.js"))); }
  if (stage === "store") {
    await check("install from Open VSX", async () => { await vscode.commands.executeCommand("workbench.extensions.installExtension", "vscodevim.vim"); await sleep(4000); const e = vscode.extensions.getExtension("vscodevim.vim"); if (!e) return false; await e.activate(); return `active=${e.isActive} ${e.packageJSON.version}`; });
  }
  log(`DONE ${stage}`);
}
