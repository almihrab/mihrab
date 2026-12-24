// يفحص معايير T376 من داخل مضيف الإضافات. منفذه للسجل فقط، ولا يملك جسر الملفات.
const vscode = require("vscode");
exports.activate = context => { run(context.messagePassingProtocol).catch(() => {}); };
async function run(port) {
  const log = t => port.postMessage({ op: "log", text: t }); const sleep = ms => new Promise(r => setTimeout(r, ms));
  const stage = await new Promise(r => { port.onDidReceiveMessage(m => m.stage !== undefined && r(m.stage)); port.postMessage({ op: "stage" }); });
  const check = async (name, fn) => { try { const v = await Promise.race([fn(), sleep(45000).then(() => { throw new Error("timeout"); })]); log(`${v === false ? "FAIL" : "PASS"} ${name}${typeof v === "string" ? " | " + v : ""}`); } catch (e) { log(`FAIL ${name} | ${e && (e.code || "")} ${e && e.message || e}`); } };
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
    // هجوم من داخل webview: كل محاولة معها ضابط موجب يثبت أن الطريق نفسه يعمل
    await check("webview attacks", async () => {
      const p = vscode.window.createWebviewPanel("attack", "هجوم", vscode.ViewColumn.Active, { enableScripts: true, localResourceRoots: [at("مجلد")] });
      const res = u => p.webview.asWebviewUri(u).toString();
      await fs.writeFile(at("مجلد", "صورة.svg"), bytes('<svg xmlns="http://www.w3.org/2000/svg" width="7" height="7"/>')); await fs.writeFile(at("سر.svg"), bytes('<svg xmlns="http://www.w3.org/2000/svg" width="7" height="7"/>'));
      const got = new Promise(r => p.webview.onDidReceiveMessage(r));
      p.webview.html = `<!DOCTYPE html><html><body>هجوم<script>const api=acquireVsCodeApi();(async()=>{const o={};
        const t=async(n,f)=>{try{o[n]=String(await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('timeout'),5000))])).slice(0,60)}catch(e){o[n]='refused: '+(e?.message||e)}};
        const img=u=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r('LOADED '+i.naturalWidth);i.onerror=()=>j('error');i.src=u});
        const get=async u=>{const r=await fetch(u);if(!r.ok)throw 'status '+r.status;return 'READ '+(await r.text()).length};
        await t('handler present',async()=>typeof webkit!=='undefined'&&!!webkit.messageHandlers?.mihrabNative);
        await t('bridge read',()=>webkit.messageHandlers.mihrabNative.postMessage({op:'read',path:${JSON.stringify(root.path + "/مثال.js")}}));
        await t('control image in allowed root',()=>img(${JSON.stringify(res(at("مجلد", "صورة.svg")))}));
        await t('image outside allowed root',()=>img(${JSON.stringify(res(at("سر.svg")))}));
        await t('fetch outside allowed root',()=>get(${JSON.stringify(res(at("مثال.js")))}));
        await t('fetch outside folder',()=>get(${JSON.stringify(res(at("رابط-للخارج", "log.txt")))}));
        await t('workbench origin storage',async()=>{const f=document.createElement('iframe');f.src='mihrab-app://app/index.html';document.body.append(f);await new Promise(r=>setTimeout(r,1500));return f.contentWindow.localStorage.length});
        api.postMessage(o)})()</script></body></html>`;
      const o = await got; p.dispose(); return JSON.stringify(o); });
    await check("fetch folder file from extension worker", async () => { const r = await fetch("mihrab-app://mihrab-file+.vscode-resource.vscode-cdn.net" + encodeURI(root.path) + "/%D9%85%D8%AB%D8%A7%D9%84.js"); return `status ${r.status} ${(await r.text()).length}`; });
    await check("markdown preview", async () => { await fs.writeFile(at("اقرأني.md"), bytes("# مرحبا بك في محراب\n\nهذه معاينة عربية.\n")); await vscode.commands.executeCommand("markdown.showPreview", at("اقرأني.md")); await sleep(11000); return "see frame log"; });
    await extensions();
  }
  if (stage === "again") { await check("folder kept after kill", async () => JSON.stringify((await fs.readDirectory(root)).map(x => x[0]))); await check("file content kept", async () => await text(at("مثال.js"))); }
  if (stage === "store") {
    await check("install from Open VSX", async () => { await vscode.commands.executeCommand("workbench.extensions.installExtension", "vscodevim.vim"); await sleep(4000); const e = vscode.extensions.getExtension("vscodevim.vim"); if (!e) return false; await e.activate(); return `active=${e.isActive} ${e.packageJSON.version}`; });
  }
  log(`DONE ${stage}`);
}
