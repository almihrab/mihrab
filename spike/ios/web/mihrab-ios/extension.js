// مزود ملفات لمخطط mihrab-file فوق الجسر الأصلي.
const vscode = require("vscode");
exports.activate = context => {
  const port = context.messagePassingProtocol;
  if (!port) throw new Error("no native port");
  let last = 0; const waiting = new Map();
  port.onDidReceiveMessage(({ id, ok, value }) => { const w = waiting.get(id); waiting.delete(id); ok ? w.resolve(value) : w.reject(value); });
  const call = (op, args = {}) => new Promise((resolve, reject) => { const id = ++last; waiting.set(id, { resolve, reject }); port.postMessage({ id, op, ...args }); });
  const E = vscode.FileSystemError;
  const file = async (op, uri, more) => { try { return await call(op, { folder: uri.authority, path: uri.path, ...more }); } catch (code) { throw code in E && typeof E[code] === "function" ? E[code](uri) : E.Unavailable(String(code)); } };
  const changed = new vscode.EventEmitter(), T = vscode.FileType, C = vscode.FileChangeType;
  const fire = (type, ...uris) => changed.fire(uris.map(uri => ({ type, uri })));
  const enc = b => { let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
  const kind = (dir, link) => (dir ? T.Directory : T.File) | (link ? T.SymbolicLink : 0);
  const provider = {
    onDidChangeFile: changed.event, watch: () => new vscode.Disposable(() => {}),
    async stat(u) { const s = await file("stat", u); return { type: kind(s.dir, s.link), size: s.size, mtime: s.mtime, ctime: s.ctime, permissions: s.readonly ? vscode.FilePermission.Readonly : undefined }; },
    async readDirectory(u) { return (await file("list", u)).map(([n, d, l]) => [n, kind(d, l)]); },
    async readFile(u) { return Uint8Array.from(atob(await file("read", u)), c => c.charCodeAt(0)); },
    async writeFile(u, data, { create, overwrite }) {
      const there = await provider.stat(u).then(() => true, () => false);
      if (!there && !create) throw E.FileNotFound(u); if (there && create && !overwrite) throw E.FileExists(u);
      await file("write", u, { data: enc(data) }); fire(there ? C.Changed : C.Created, u); },
    async createDirectory(u) { await file("mkdir", u); fire(C.Created, u); },
    async delete(u, { recursive }) { await file("delete", u, { recursive }); fire(C.Deleted, u); },
    async rename(a, b, { overwrite }) { if (a.authority !== b.authority) throw E.NoPermissions(b); await file("rename", a, { to: b.path, overwrite }); fire(C.Deleted, a); fire(C.Created, b); }
  };
  context.subscriptions.push(vscode.workspace.registerFileSystemProvider("mihrab-file", provider, { isCaseSensitive: true }),
    vscode.commands.registerCommand("mihrab.ios.openFolder", async () => {
      const f = await call("pick"); if (f) await vscode.commands.executeCommand("vscode.openFolder", vscode.Uri.from({ scheme: "mihrab-file", authority: f.id, path: "/" + f.name }), { forceReuseWindow: true });
    }));
};
