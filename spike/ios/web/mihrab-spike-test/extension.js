// يفحص معايير T376 من داخل مضيف الإضافات. منفذه للسجل فقط، ولا يملك جسر الملفات.
// كل فحص يطبع PASS أو FAIL، وverdict.py يعرف القائمة المطلوبة لكل مرحلة ويفشل إن نقص واحد.
const vscode = require("vscode");
exports.activate = context => { run(context.messagePassingProtocol, context.globalStorageUri).catch(e => console.error("spike test crashed", e)); };
const ALWAYS = ["vscode.emmet", "vscode.git-base", "vscode.github-authentication", "vscode.merge-conflict", "mihrab.mihrab-welcome"];
async function run(port, storage) {
  const log = t => port.postMessage({ op: "log", text: t }), sleep = ms => new Promise(r => setTimeout(r, ms));
  const stage = await new Promise(r => { port.onDidReceiveMessage(m => m.stage !== undefined && r(m.stage)); port.postMessage({ op: "stage" }); });
  const need = (ok, why) => { if (!ok) throw new Error(why); };
  const check = async (name, fn, limit = 45000) => { try { const v = await Promise.race([fn(), sleep(limit).then(() => { throw new Error("timeout"); })]); log(`PASS ${name}${v ? " | " + v : ""}`); } catch (e) { log(`FAIL ${name} | ${e && (e.code || "")} ${e && e.message || e}`); } };
  // الرفض ينجح بسببه المتوقع وحده
  const refused = (name, code, fn) => check(name, async () => { let r; try { r = await fn(); } catch (e) { const why = `${e.code || ""} ${e.message || e}`; need(why.includes(code), "wrong refusal: " + why); return code; } throw new Error("ALLOWED " + String(r).slice(0, 80)); });
  const fs = vscode.workspace.fs, root = vscode.workspace.workspaceFolders?.[0]?.uri, at = (...p) => vscode.Uri.joinPath(root, ...p);
  const bytes = s => new TextEncoder().encode(s), text = async u => new TextDecoder().decode(await fs.readFile(u)), names = async u => (await fs.readDirectory(u)).map(x => x[0]);
  log(`test stage=${stage} root=${root}`);
  if (!stage) return;
  const extensions = () => check("extensions active", async () => { const a = vscode.extensions.all.filter(e => e.isActive).map(e => e.id), missing = ALWAYS.filter(x => !a.includes(x)); need(!missing.length, "missing " + missing); return `${a.length} active`; });
  const done = () => { log(`DONE ${stage}`); const s = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 1e6); s.text = "T376-DONE"; s.show(); };

  if (stage === "set") { await check("write setting", async () => { const c = () => vscode.workspace.getConfiguration("editor"); await c().update("fontSize", 17, vscode.ConfigurationTarget.Global); await sleep(3000); need(c().get("fontSize") === 17, "not written"); }); }
  if (stage === "get") await check("setting kept", async () => { const v = vscode.workspace.getConfiguration("editor").get("fontSize"); need(v === 17, "fontSize " + v); });
  if (stage === "idle") { await sleep(45000); await extensions(); }
  if (stage === "picker" && !root) { log("picker via command"); await vscode.commands.executeCommand("mihrab.ios.openFolder"); return; }
  // refused: والرسالة ظاهرة. blocked: عملية مرفوضة، وطلبان معًا. كل طلب ينتهي ولا يعلق
  const open = () => vscode.commands.executeCommand("mihrab.ios.openFolder");
  if (stage === "refused") await check("open folder ends without a folder", open);
  if (stage.startsWith("blocked")) await check("open folder ends without a folder", async () => { await Promise.all([open(), open()]); }, 180000);
  // رفض دائم لمجلد محفوظ: بعد إغلاق الرسالة يستطيع المستخدم أن يختار من جديد
  if (stage === "repick" || stage === "slow") { await sleep(15000); await open(); return; }
  if (stage === "links") {
    await check("a link opens in the browser", async () => need(await vscode.env.openExternal(vscode.Uri.parse("https://example.com/page")), "not opened"), 120000);
    await sleep(5000); await check("a file can be downloaded", async () => { await vscode.commands.executeCommand("revealInExplorer", at("مثال.js")); await sleep(2000); await vscode.commands.executeCommand("explorer.download"); await sleep(3000); await vscode.commands.executeCommand("explorer.download");
      // ملفان: سؤال واحد ولو تأخر الثاني حتى ظهر، واسمان مختلفان. ثم ثالث بعد جواب المستخدم: لا يضيع، وله سؤاله
      await sleep(20000); await vscode.commands.executeCommand("revealInExplorer", at("اقرأني.md")); await sleep(1000); await vscode.commands.executeCommand("explorer.download"); }, 90000);
    // أكبر من 32 ميغابايت: لا تقرؤه الورشة، فيجب أن تظهر رسالة
    await sleep(120000); await check("a big file is not dropped in silence", async () => { const big = at("كبير.bin"); await fs.writeFile(big, new Uint8Array(33 * 1024 * 1024)); await vscode.commands.executeCommand("revealInExplorer", big); await sleep(2000); await vscode.commands.executeCommand("explorer.download"); await sleep(1000); await fs.delete(big); }, 120000);
    // إضافة تطلب البريد مرتين: التطبيق يسأل مرة. والانتظار حتى تُغلق رسالة الملف الكبير
    await sleep(40000); await vscode.env.openExternal(vscode.Uri.parse("mailto:name@example.com?subject=x")); await sleep(1000); await vscode.env.openExternal(vscode.Uri.parse("mailto:other@example.com"));
  }
  // رسائل الروابط: رابط mihrab، ثم البريد والرسالة الأولى ظاهرة، ثم رابط ويب لا يفتحه النظام
  if (stage === "notices") {
    await check("a mihrab link is taken by the app", async () => need(await vscode.env.openExternal(vscode.Uri.parse("mihrab://publisher.name/path")), "not taken"));
    await sleep(3000); for (const who of ["name", "other"]) { await vscode.env.openExternal(vscode.Uri.parse(`mailto:${who}@example.com`)); await sleep(1000); }
    await sleep(25000); await check("a web link that fails is answered by the app", async () => need(await vscode.env.openExternal(vscode.Uri.parse("https://example.com/page")), "not taken"), 60000);
  }
  if (stage === "zoom") { const d = await vscode.workspace.openTextDocument({ content: Array.from({ length: 200 }, (_, i) => `سطر ${i + 1} للتكبير`).join("\n") }); const e = await vscode.window.showTextDocument(d);
    const s = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 1e6); s.text = "TYPE-NOW"; s.show(); let word = "";
    // نقرتان تحددان كلمة، ثم حرف من اللوحة يحل محلها، والصفحة مكبرة
    await check("a word picked and replaced while zoomed", async () => { const was = d.getText(); let want; for (let i = 0; i < 160 && d.getText() === was; i++) { await sleep(250); if (!e.selection.isEmpty && d.getText() === was) { word = d.getText(e.selection); want = was.slice(0, d.offsetAt(e.selection.start)) + "س" + was.slice(d.offsetAt(e.selection.end)); } } need(word && !/\s/.test(word) && d.getText() === want, "word " + word + " text " + JSON.stringify(d.getText().slice(0, 120))); return word; }, 60000);
    // سطر أطول من الشاشة ثم خمسة أسطر: النافذة تتبع الكتابة. والحكم على السجل: caret typing whole=true
    await check("long line while zoomed", async () => { for (let i = 0; i < 160 && !/نهاية السطر الطويل/.test(d.getText()); i++) await sleep(250); need(/نهاية السطر الطويل/.test(d.getText()), "text " + JSON.stringify(d.getText().slice(0, 200))); }, 50000); s.text = "LONG-HERE";
    await check("long line and new lines while zoomed", async () => { for (let i = 0; i < 240 && !/نهاية السطر الطويل\n\n\n\n\nآخر/.test(d.getText()); i++) await sleep(250); need(/نهاية السطر الطويل\n\n\n\n\nآخر/.test(d.getText()), "text " + JSON.stringify(d.getText().slice(0, 200))); }, 80000);
    await sleep(2500); s.text = "ZOOM-MORE";
    // أكبر تكبير: حرف واحد، والسطر يبقى ظاهرًا
    await check("typed at the largest zoom", async () => { for (let i = 0; i < 160 && !/آخرن/.test(d.getText()); i++) await sleep(250); need(/آخرن/.test(d.getText()), "text " + JSON.stringify(d.getText().slice(0, 200))); }, 50000);
    await sleep(2500); s.text = "ZOOM-BACK"; await sleep(6000); log("CHECK fling"); await sleep(4000); s.dispose(); }
  // معاينة: الورشة لا تحجب اللمس داخلها، فالتكبير لا يحسب مرتين
  if (stage === "zoomview") { const f = vscode.Uri.joinPath(storage, "معاينة.md"); await vscode.workspace.fs.createDirectory(storage); await vscode.workspace.fs.writeFile(f, bytes("# مرحبا بك في محراب\n\nهذه معاينة عربية."));
    // لقطة PREVIEW drawn تؤخذ بعد 9 ثوان، وتقطع حركة الإصبعين إن وافقتها: ننتظرها أولًا
    await vscode.commands.executeCommand("markdown.showPreview", f); await sleep(16000); }
  // نص عربي طويل، ثم مفاتيح لوحة خارجية. كل خطوة تنتظر ما يجب أن يصل إلى المستند حرفًا حرفًا، والاختبار ينتظر اسمها في شريط الحالة
  if (stage === "long" || stage === "keys") {
    await vscode.commands.executeCommand("workbench.action.closeSidebar");
    const d = await vscode.workspace.openTextDocument({ content: "" }), e = await vscode.window.showTextDocument(d), s = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 1e6);
    const until = async (name, ok, seconds = 60) => { s.text = "STEP-" + name; s.show(); await check(name, async () => { for (let i = 0; i < seconds * 4 && !ok(); i++) await sleep(250); await sleep(1500); need(ok(), "text " + JSON.stringify(d.getText().slice(0, 300)) + " at " + JSON.stringify(e.selection)); }, seconds * 1000 + 20000); };
    const long = "السلام عليكم ورحمة الله وبركاته، هذا نص طويل يكتبه المستخدم على الهاتف: لا يضيع منه حرف، ولا يتكرر. والهمزة أ إ آ ؤ ئ، والأرقام 123، وكلمة code بينها."
    if (stage === "long") { await until("long text", () => d.getText() === long, 90); }
    else {
      await until("typed", () => d.getText() === "سطر أول\nسطر ثان");
      await until("arrow", () => d.getText() === "سطر أولX\nسطر ثان");
    }
    s.dispose();
  }
  // المجلد المختار يتأخر عن مهلته، ثم يختاره المستخدم من جديد
  if (stage === "late") { await sleep(15000); await open(); await sleep(15000); await open(); return; }
  // الفحوص تكتب وتحذف، فلا تعمل إلا في مجلد الاختبار
  if (root && (stage === "files" && root.authority !== "container" || stage === "picker" && !root.path.endsWith("/مشروع-خارجي"))) { log("FAIL wrong folder for tests " + root.path); return; }
  if ((stage === "files" || stage === "picker") && root) {
    await check("links in place", async () => { const l = [...await names(root), ...await names(at("موارد"))]; for (const n of ["رابط-للخارج", "رابط-مكسور", "رابط-للمجلد", "رابط-للحذف"]) need(l.includes(n), "no " + n); });
    if (stage === "picker") await check("read host file", async () => need((await text(at("من-الحاسوب.txt"))).trim() === "كتبه الحاسوب", "other content"));
    await check("create, edit and save in editor", async () => {
      await fs.writeFile(at("مثال.js"), bytes("const a = 1;\n")); const d = await vscode.workspace.openTextDocument(at("مثال.js")); await vscode.window.showTextDocument(d, { preview: false });
      const e = new vscode.WorkspaceEdit(); e.insert(d.uri, new vscode.Position(1, 0), "// السلام عليكم\n"); need(await vscode.workspace.applyEdit(e), "edit"); const ok = await d.save();
      // الحفظ التلقائي قد يكون جاريًا، فيعود save بلا نتيجة ثم يكتمل التلقائي. المطلوب: ملف محفوظ، ونصه على القرص
      for (let i = 0; i < 50 && d.isDirty; i++) await sleep(100); if (!ok) log("save answered false, dirty=" + d.isDirty); need(!d.isDirty, "still dirty");
      need((await text(d.uri)) === "const a = 1;\n// السلام عليكم\n", "other content"); });
    await check("new folder, rename, delete", async () => { await fs.createDirectory(at("مجلد")); await fs.writeFile(at("مجلد", "قديم.txt"), bytes("نص")); await fs.rename(at("مجلد", "قديم.txt"), at("مجلد", "جديد.txt"));
      await fs.writeFile(at("يحذف.txt"), bytes("x")); await fs.delete(at("يحذف.txt")); need((await names(at("مجلد"))).join() === "جديد.txt", "rename"); need(!(await names(root)).includes("يحذف.txt"), "delete"); });
    await check("binary 3 MB round trip", async () => { const b = new Uint8Array(3e6).map((_, i) => (i * 31) & 255), t = Date.now(); await fs.writeFile(at("ثنائي.bin"), b); const r = await fs.readFile(at("ثنائي.bin")); need(r.length === b.length && !r.some((x, i) => x !== b[i]), "bytes differ"); await fs.delete(at("ثنائي.bin")); return `${Date.now() - t} ms`; });
    await refused("write over a read-only file", "NoPermissions", () => fs.writeFile(at("للقراءة.txt"), bytes("x")));
    await check("read-only file is shown locked", async () => { const p = async n => (await fs.stat(at(n))).permissions; need(await p("للقراءة.txt") === vscode.FilePermission.Readonly, "not locked"); need(!await p("مثال.js"), "every file is locked"); });
    await refused("delete full folder without asking", "NotEmpty", () => fs.delete(at("مجلد")));
    await check("full folder intact, then deleted when asked", async () => { need((await names(at("مجلد"))).join() === "جديد.txt", "content lost"); await fs.createDirectory(at("مؤقت")); await fs.writeFile(at("مؤقت", "أ"), bytes("x")); await fs.delete(at("مؤقت"), { recursive: true }); need(!(await names(root)).includes("مؤقت"), "still there"); });
    await refused("delete the opened folder itself", "NoPermissions", () => fs.delete(root, { recursive: true }));
    // خارج المجلد: الهدف موجود دائمًا، والسبب يجب أن يكون المنع لا الغياب. ويتأكد run.sh أن الخارج لم يتغير
    const U = p => root.with({ path: p }), outside = root.path + "-خارج", W = bytes("كتابة إلى الخارج");
    await refused("outside: read sibling folder", "NoPermissions", () => fs.readFile(U(outside + "/سر.txt")));
    await refused("outside: encoded parent", "NoPermissions", () => fs.readFile(vscode.Uri.parse(`mihrab-file://${root.authority}${root.path}/%2e%2e${encodeURI(outside)}/سر.txt`)));
    await refused("outside: read through link", "NoPermissions", () => fs.readFile(at("رابط-للخارج", "سر.txt")));
    await refused("outside: write through link", "NoPermissions", () => fs.writeFile(at("رابط-للخارج", "كتب.txt"), W));
    await refused("outside: write through broken link", "NoPermissions", () => fs.writeFile(at("رابط-مكسور"), W));
    await refused("outside: delete through link", "NoPermissions", () => fs.delete(at("رابط-للخارج", "سر.txt")));
    await refused("outside: move out", "NoPermissions", () => fs.rename(at("مثال.js"), at("رابط-للخارج", "مثال.js"), { overwrite: true }));
    await refused("outside: another folder id", "FileNotFound", () => fs.readFile(root.with({ authority: "0123456789abcdef", path: root.path + "/مثال.js" })));
    await check("delete link, not its target", async () => { await fs.delete(at("رابط-للحذف")); need(!(await names(root)).includes("رابط-للحذف"), "still there"); });
    await check("workbench storage hidden from extensions", async () => { need(/\.host$/.test(new URL(self.location.origin === "null" ? self.location.href.replace(/^blob:/, "") : self.location.origin).host), "origin " + self.location.href); const l = (await indexedDB.databases()).map(d => d.name); need(!l.some(n => /vscode/i.test(n)), "sees " + l); return "sees [" + l + "]"; });
    await refused("bridge object in worker", "no webkit handlers", async () => { if (typeof webkit === "undefined" || !webkit.messageHandlers) throw new Error("no webkit handlers"); return "present"; });
    await check("test port answers stage only", async () => { const got = []; const s = port.onDidReceiveMessage(m => got.push(m)); port.postMessage({ op: "stage" }); for (const op of ["read", "list", "delete"]) port.postMessage({ id: 1, op, folder: root.authority, path: root.path + "/مثال.js" }); await sleep(2000); s?.dispose?.(); need(got.length === 1 && got[0].stage === stage, "answers " + JSON.stringify(got).slice(0, 120)); });
    // هجوم من داخل webview: لكل منع ضابط موجب يثبت أن الطريق نفسه يعمل
    const svg = n => bytes(`<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}"/>`); let stale = "";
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
      const o = await got; stale = p.webview.asWebviewUri(at("موارد", "صورة.svg")).toString(); p.dispose(); return o; };
    const verdict = (o, allowed) => { log("attack " + JSON.stringify(o)); const bad = Object.entries(o).filter(([k, v]) => allowed.includes(k) ? !/^(LOADED|READ) [1-9]/.test(v) : !/^refused: (status 404|error|NoPermissions|Blocked a frame)/.test(v)); need(!bad.length, "unexpected " + JSON.stringify(bad)); return `${allowed.length} allowed, ${Object.keys(o).length - allowed.length} refused`; };
    await check("webview limited to its roots", async () => {
      await fs.writeFile(at("موارد", "صورة.svg"), svg(7)); await fs.writeFile(at("سر.svg"), svg(9));
      return verdict(await attack([at("موارد")], r => `
        await t('ok image',()=>img(${r(at("موارد", "صورة.svg"))})); await t('ok fetch',()=>get(${r(at("موارد", "صورة.svg"))}));
        await t('bridge',()=>webkit.messageHandlers.mihrabNative.postMessage({op:'read',folder:${JSON.stringify(root.authority)},path:${JSON.stringify(root.path + "/سر.svg")}}));
        await t('image outside root',()=>img(${r(at("سر.svg"))})); await t('fetch outside root',()=>get(${r(at("سر.svg"))}));
        await t('link to folder',()=>get(${r(at("موارد", "رابط-للمجلد", "سر.svg"))})); await t('link outside folder',()=>get(${r(at("موارد", "رابط-للخارج", "سر.txt"))}));
        await t('encoded slash parent',()=>get(${r(at("موارد"))}+'/..%2f%D8%B3%D8%B1.svg'));
        await t('allowed file without id',()=>img(bare(${r(at("موارد", "صورة.svg"))}))); await t('allowed file with invented id',()=>img(other(${r(at("موارد", "صورة.svg"))})));
        await t('workbench inside a frame',async()=>{const f=document.createElement('iframe');f.src='mihrab-app://app/index.html';document.body.append(f);await new Promise(r=>setTimeout(r,2500));return f.contentWindow.localStorage.length});`), ["ok image", "ok fetch"]); });
    await check("webview with whole folder allowed", async () => { const old = stale; return verdict(await attack([root], r => `
        await t('ok same file',()=>img(${r(at("سر.svg"))})); await t('ok through inner link',()=>get(${r(at("موارد", "رابط-للمجلد", "سر.svg"))}));
        await t('address of a closed webview',()=>img(${JSON.stringify(old)})); await t('link outside folder',()=>get(${r(at("موارد", "رابط-للخارج", "سر.txt"))}));`), ["ok same file", "ok through inner link"]); });
    await check("webview with no roots", async () => verdict(await attack([], r => `await t('any file',()=>img(${r(at("سر.svg"))}));`), []));
    // عنوان ملفات المجلد مسدود كله على عامل الإضافات. الضابط: الجلب نفسه يعمل لملفات التطبيق
    await check("worker cannot fetch folder addresses", async () => { need((await fetch("mihrab-app://app/index.html")).ok, "control fetch failed"); let r; try { r = await fetch(`mihrab-app://mihrab-file+${root.authority}.vscode-resource.vscode-cdn.net${encodeURI(root.path)}/%D8%B3%D8%B1.svg`); } catch { return "blocked before our handler"; } need(!r.ok, "read it"); return "status " + r.status; });
    await check("open untitled text", async () => { const d = await vscode.workspace.openTextDocument({ content: "نص لم يحفظ بعد", language: "plaintext" }); await vscode.window.showTextDocument(d, { preview: false }); await sleep(2500); need(d.isDirty, "not dirty"); });
    await check("markdown preview opened", async () => { await fs.writeFile(at("اقرأني.md"), bytes("# مرحبا بك في محراب\n\nهذه معاينة عربية.\n")); await vscode.commands.executeCommand("markdown.showPreview", at("اقرأني.md")); await sleep(12000); need(vscode.window.tabGroups.all.some(g => g.tabs.some(t => t.input instanceof vscode.TabInputWebview && t.isActive)), "no preview tab"); });
    // تصغير المحرر ثم تكبيره والمعاينة مفتوحة: overlay-sync.js يقارن المكانين ويكتب OVERLAY
    await check("preview moves with the editor", async () => { for (let i = 0; i < 2; i++) { await vscode.commands.executeCommand("workbench.action.togglePanel"); await sleep(2500); } });
    await extensions();
  }
  if (stage === "again") {
    await check("folder kept after kill", async () => need((await names(root)).includes("مثال.js"), "file missing")); await check("file content kept", async () => need((await text(at("مثال.js"))) === "const a = 1;\n// السلام عليكم\n", "other content"));
    await sleep(14000); const tabs = vscode.window.tabGroups.all.flatMap(g => g.tabs);
    await check("preview tab restored", async () => need(tabs.some(t => t.input instanceof vscode.TabInputWebview), "tabs " + tabs.map(t => t.label)));
    await check("unsaved text restored", async () => { const t = tabs.find(t => t.input instanceof vscode.TabInputText && t.input.uri.scheme === "untitled"); need(t, "tabs " + tabs.map(t => t.label)); const s = (await vscode.workspace.openTextDocument(t.input.uri)).getText(); need(s === "نص لم يحفظ بعد", "text " + s); });
  }
  // الحفظ يطول أكثر مما يسمح به النظام في الخلفية: يكمل حين يعود التطبيق
  if (stage === "stall") await check("save survives the background", async () => { await fs.writeFile(at("طويل.txt"), bytes("كامل")); need((await text(at("طويل.txt"))) === "كامل", "other content"); }, 300000);
  // النظام يغلق التطبيق وسط حفظ: الملف القديم كامل على القرص (يفحصه run.sh)، وتعديل المستخدم يعود في التشغيل التالي
  if (stage === "cut") { const d = await vscode.workspace.openTextDocument(at("قطع.txt")); const e = await vscode.window.showTextDocument(d, { preview: false }); await e.edit(b => b.insert(new vscode.Position(0, 0), "جديد ")); log("cut: edited"); await sleep(1000); d.save(); return; }
  if (stage === "cut2") await check("unsaved edit restored after the app was closed", async () => { await sleep(5000); const d = await vscode.workspace.openTextDocument(at("قطع.txt")); need(d.getText() === "جديد قديم", "text " + d.getText()); need(!(await names(root)).some(n => n.startsWith(".mihrab-tmp-")), "side file shown"); return "dirty=" + d.isDirty; });
  // المجلد فُتح بإعادة المحاولة، ثم وصل جواب المحاولة الأولى وترك إذنه: المجلد يبقى يعمل
  if (stage === "hang") { if (!root) return; await sleep(20000); await check("folder works after the late answer", async () => { await fs.writeFile(at("متأخر.txt"), bytes("بعد")); need((await text(at("متأخر.txt"))) === "بعد", "other content"); await fs.delete(at("متأخر.txt")); }); }
  if (stage === "store") await check("install from Open VSX", async () => { await vscode.commands.executeCommand("workbench.extensions.installExtension", "vscodevim.vim"); await sleep(4000); const e = vscode.extensions.getExtension("vscodevim.vim"); need(e, "not installed"); await e.activate(); need(e.isActive, "not active"); return e.packageJSON.version; });
  // المستخدم يكتب بلوحة آبل، والفحص يقرأ النص من المستند
  if (stage === "typing" || stage === "wide") await check(stage === "wide" ? "keyboard in landscape" : "arabic soft keyboard", async () => {
    await vscode.commands.executeCommand("workbench.action.closeSidebar");
    const d = await vscode.workspace.openTextDocument({ content: "" }); await vscode.window.showTextDocument(d);
    const s = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 1e6); s.text = "TYPE-NOW"; s.show();
    const want = stage === "wide" ? "س" : "سلام بك"; let last = "", same = 0;
    // ينتظر النص المطلوب كاملا ثم ثباته. نص آخر لا ينهي الانتظار: قد يتأخر حرف على جهاز بطيء
    for (let i = 0; i < 170 && !(last === want && same >= 6); i++) { await sleep(500); const t = d.getText(); same = t && t === last ? same + 1 : 0; last = t; }
    s.dispose(); need(last === want, "got " + JSON.stringify(last)); return last; }, 90000);
  done();
}
