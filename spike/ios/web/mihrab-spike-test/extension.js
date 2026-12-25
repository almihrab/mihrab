// يفحص معايير T376 من داخل مضيف الإضافات. منفذه للسجل فقط، ولا يملك جسر الملفات.
const vscode = require("vscode");
exports.activate = context => { run(context.messagePassingProtocol).catch(() => {}); };
async function run(port) {
  const log = t => port.postMessage({ op: "log", text: t }); const sleep = ms => new Promise(r => setTimeout(r, ms));
  const stage = await new Promise(r => { port.onDidReceiveMessage(m => m.stage !== undefined && r(m.stage)); port.postMessage({ op: "stage" }); });
  const check = async (name, fn) => { try { const v = await Promise.race([fn(), sleep(45000).then(() => { throw new Error("timeout"); })]); log(`${v === false ? "FAIL" : "PASS"} ${name}${typeof v === "string" ? " | " + v : ""}`); } catch (e) { log(`FAIL ${name} | ${e && (e.code || "")} ${e && e.message || e}`); } };
  const refused = (name, fn, code) => check(name, async () => { let r; try { r = await fn(); } catch (e) { const why = String(e.code || e.message); if (code && !why.includes(code)) throw new Error("wrong refusal " + why); return "refused: " + why; } throw new Error("ALLOWED " + String(r).slice(0, 80)); });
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
    await refused("outside: symlink", () => fs.readFile(at("رابط-للخارج", "log.txt")), "NoPermissions");
    await refused("outside: resource host", async () => { const r = await fetch("mihrab-app://mihrab-file+.vscode-resource.vscode-cdn.net" + encodeURI(root.path) + "/%2e%2e/log.txt"); if (!r.ok) throw new Error("status " + r.status); return r.text(); });
    await refused("bridge object in worker", async () => { if (typeof webkit === "undefined" || !webkit.messageHandlers) throw new Error("no webkit handlers"); return "present"; });
    await refused("bridge through test port", async () => { const r = new Promise((ok, no) => { port.onDidReceiveMessage(m => m.leak && ok(m.leak)); setTimeout(() => no(new Error("no answer")), 2000); }); port.postMessage({ op: "read", path: root.path + "/مثال.js" }); return r; });
    // هجوم من داخل webview: لكل منع ضابط موجب يثبت أن الطريق نفسه يعمل، والنتيجة تقارن بالمتوقع
    const svg = n => bytes(`<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}"/>`), log7 = "log.txt";
    const attack = async (roots, script) => {
      const p = vscode.window.createWebviewPanel("attack", "هجوم", vscode.ViewColumn.Active, { enableScripts: true, localResourceRoots: roots });
      const got = new Promise(r => p.webview.onDidReceiveMessage(r));
      p.webview.html = `<!DOCTYPE html><html><body>هجوم<script>const api=acquireVsCodeApi();(async()=>{const o={};
        const t=async(n,f)=>{try{o[n]=String(await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('timeout'),5000))])).slice(0,60)}catch(e){o[n]='refused: '+(e?.message||e)}};
        const img=u=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r('LOADED '+i.naturalWidth);i.onerror=()=>j('error');i.src=u});
        const get=async u=>{const r=await fetch(u);if(!r.ok)throw 'status '+r.status;return 'READ '+(await r.text()).length};
        const bare=u=>u.replace(/\\/\\/[^.]+\\./,'//'), other=u=>u.replace(/\\/\\/[^.]+\\./,'//'+crypto.randomUUID()+'.');
        ${script(u => JSON.stringify(p.webview.asWebviewUri(u).toString()))}
        api.postMessage(o)})()</script></body></html>`;
      const o = await got; p.dispose(); return o; };
    const verdict = (o, allowed) => { log("attack " + JSON.stringify(o)); const bad = Object.entries(o).filter(([k, v]) => allowed.includes(k) ? !/^(LOADED|READ) [1-9]/.test(v) : !/^refused: (status 404|error|NoPermissions)/.test(v)); if (bad.length) throw new Error("unexpected " + JSON.stringify(bad)); return `${allowed.length} allowed, ${Object.keys(o).length - allowed.length} refused`; };
    await check("webview limited to its roots", async () => {
      await fs.writeFile(at("موارد", "صورة.svg"), svg(7)); await fs.writeFile(at("سر.svg"), svg(9));
      const links = (await fs.readDirectory(at("موارد"))).map(x => x[0]); if (!links.includes("رابط-للمجلد") || !links.includes("رابط-للخارج")) throw new Error("links missing " + links);
      return verdict(await attack([at("موارد")], r => `
        await t('ok image',()=>img(${r(at("موارد", "صورة.svg"))})); await t('ok fetch',()=>get(${r(at("موارد", "صورة.svg"))}));
        await t('bridge',()=>webkit.messageHandlers.mihrabNative.postMessage({op:'read',path:${JSON.stringify(root.path + "/سر.svg")}}));
        await t('image outside root',()=>img(${r(at("سر.svg"))})); await t('fetch outside root',()=>get(${r(at("سر.svg"))}));
        await t('link to folder',()=>get(${r(at("موارد", "رابط-للمجلد", "سر.svg"))})); await t('link outside folder',()=>get(${r(at("موارد", "رابط-للخارج", log7))}));
        await t('encoded parent',()=>get(${r(at("موارد"))}+'/%2e%2e/%D8%B3%D8%B1.svg')); await t('encoded slash parent',()=>get(${r(at("موارد"))}+'/..%2f%D8%B3%D8%B1.svg'));
        await t('allowed file without id',()=>img(bare(${r(at("موارد", "صورة.svg"))}))); await t('allowed file with invented id',()=>img(other(${r(at("موارد", "صورة.svg"))})));`), ["ok image", "ok fetch"]); });
    await check("webview with whole folder allowed", async () => verdict(await attack([root], r => `
        await t('ok same file',()=>img(${r(at("سر.svg"))})); await t('ok through inner link',()=>get(${r(at("موارد", "رابط-للمجلد", "سر.svg"))}));
        await t('link outside folder',()=>get(${r(at("موارد", "رابط-للخارج", log7))}));`), ["ok same file", "ok through inner link"]));
    await check("webview with no roots", async () => verdict(await attack([], r => `await t('any file',()=>img(${r(at("سر.svg"))}));`), []));
    await check("fetch folder file from extension worker", async () => { const r = await fetch("mihrab-app://mihrab-file+.vscode-resource.vscode-cdn.net" + encodeURI(root.path) + "/%D9%85%D8%AB%D8%A7%D9%84.js"); return `status ${r.status} ${(await r.text()).length}`; });
    await check("markdown preview", async () => { await fs.writeFile(at("اقرأني.md"), bytes("# مرحبا بك في محراب\n\nهذه معاينة عربية.\n\n![صورة](موارد/صورة.svg)\n")); await vscode.commands.executeCommand("markdown.showPreview", at("اقرأني.md")); await sleep(11000); return "see frame log"; });
    await extensions();
  }
  if (stage === "again") { await check("folder kept after kill", async () => JSON.stringify((await fs.readDirectory(root)).map(x => x[0]))); await check("file content kept", async () => await text(at("مثال.js"))); await sleep(17000); }
  if (stage === "store") {
    await check("install from Open VSX", async () => { await vscode.commands.executeCommand("workbench.extensions.installExtension", "vscodevim.vim"); await sleep(4000); const e = vscode.extensions.getExtension("vscodevim.vim"); if (!e) return false; await e.activate(); return `active=${e.isActive} ${e.packageJSON.version}`; });
  }
  log(`DONE ${stage}`);
}
