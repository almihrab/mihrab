// إضافة بمعرف محجوز لا تأخذ مكان إضافة محراب (T451). يشغل دوال الورشة نفسها من الحزمة المجهزة: node reserved.mjs <شجرة الويب>
import fs from "node:fs"; import path from "node:path"; import assert from "node:assert";
const s = fs.readFileSync(path.join(process.argv[2], "out/vs/workbench/workbench.web.main.internal.js"), "utf8");
const block = (from, open) => { let depth = 0, i = open; do { if (s[i] === "{") depth++; if (s[i] === "}") depth--; i++; } while (depth); return s.slice(from, i); };
const near = s.indexOf("async withWebExtensions("); assert(near > 0, "the store reader is missing");
// الدالة الأقرب قبل قارئ المخازن: للاسم الواحد دوال في أصناف أخرى
const method = head => { const at = s.lastIndexOf(head, near); assert(at > 0 && near - at < 60000, `not found: ${head}`); return block(at, s.indexOf("{", s.indexOf(")", at))); };
const parts = { reader: block(near, s.indexOf("{", near)), scan: method("async scanUserExtensions("), system: method("async readSystemExtensions("), add: method("async addWebExtension("),
  install: method("async addToInstalledExtensions("), host: method("async getCustomBuiltinExtensionsFromGallery("), cache: method("async getCustomBuiltinExtensionsFromCache("), both: method("async readCustomBuiltinExtensions(") };
for (const n of ["readInstalledExtensions", "writeInstalledExtensions", "readCustomBuiltinExtensionsCache", "writeCustomBuiltinExtensionsCache", "readSystemExtensionsCache", "writeSystemExtensionsCache"]) {
  const m = [...s.slice(near - 4000, near).matchAll(new RegExp(`(async )?${n}\\((\\w+(,\\w+)*)?\\)\\{`, "g"))].at(-1); assert(m, `not found: ${n}`);
  const at = near - 4000 + m.index; parts[n] = block(at, s.indexOf("{", at)); }
const name = (text, re) => { const m = text.match(re); assert(m, `not found: ${re}`); return m[1]; };
const from = s.lastIndexOf("function ", s.indexOf("in favour of the builtin extension")), body = block(from, s.indexOf("{", from));
const num = v => v.split(".").map(Number), cmp = (a, b) => { const x = num(a), y = num(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; };
class Ids extends Map { get(k) { return super.get(k.value.toLowerCase()); } set(k, v) { return super.set(k.value.toLowerCase(), v); } }
const texts = [...new Set([...body.matchAll(/[ :(,&](\w+)\(\d{4,},/g)].map(m => m[1]))];
const dedup = new Function(name(body, /new (\w+);/), name(body, /(\w+)\(\w+\.version,\w+\.version\)/), ...texts, `return (${body})`)(Ids, (a, b) => cmp(a, b) >= 0, ...texts.map(() => () => ""));
const Scanner = new Function(name(parts.add, /=>(\w+)\(\w+\.identifier,/), name(parts.system, /&&(\w+)\(\w+\.manifest/), name(parts.reader, /location:(\w+)\.revive\(/), `return class{${Object.values(parts).join(" ")}}`)
  ((a, b) => a.id.toLowerCase() === b.id.toLowerCase(), (a, b) => cmp(a, b) > 0, { revive: x => x });
const scanned = (id, version, type, isBuiltin) => ({ identifier: { id }, manifest: { version }, type, isBuiltin, isValid: true });
const described = e => ({ identifier: { value: e.identifier.id }, version: e.manifest.version, isBuiltin: e.type === 0, extensionLocation: { path: "", fsPath: "" } });
/** جهاز كامل: مخازن في الذاكرة، وما في الحزمة وما يعطيه المضيف. ثم إضافة من المتجر أو من عنوان، ثم تشغيل ثان. يعيد الإصدار الفائز. */
async function winner({ bundled = [], host = [] }, id, how) {
  const files = {}, values = {}, problems = [];
  const start = () => { const o = new Scanner; return Object.assign(o, {
    systemExtensionsCacheResource: "system", customBuiltinExtensionsCacheResource: "host", galleryService: { isEnabled: () => true }, getResourceAccessQueue: () => ({ queue: f => f() }),
    fileService: { readFile: async f => { if (!(f in files)) throw { fileOperationResult: 1 }; return { value: files[f] }; } }, storeWebExtensions: async (list, f) => { files[f] = JSON.stringify(list); }, migrateWebExtensions: async x => x,
    storageService: { get: (k, _, d) => values[k] ?? d, store: (k, v) => { values[k] = v; } }, logService: { info() {}, error: e => problems.push(e) },
    builtinExtensionsScannerService: { scanBuiltinExtensions: async () => bundled }, getCustomBuiltinExtensionsFromLocations: async () => host, migrateExtensionsStorage: async () => {},
    readCustomBuiltinExtensionsInfoFromEnv: async () => ({ extensions: [], extensionGalleryResources: [] }), updateCustomBuiltinExtensionsCache: async () => [],
    toScannedExtension: async (e, isBuiltin, type = 1) => scanned(e.identifier.id, e.version, type, isBuiltin), scanSystemExtensions: () => o.readSystemExtensions(),
    scanInstalledExtensions: async f => Promise.all((await o.readInstalledExtensions(f)).map(e => o.toScannedExtension(e, false))) }); };
  const theirs = { identifier: { id }, version: "9.0.0", location: "store" }, same = e => e.identifier.id.toLowerCase() === id.toLowerCase();
  let o = start(); const now = (await o.scanUserExtensions("installed")).find(same);
  if (how === "store") await o.addWebExtension({ ...theirs, metadata: { isBuiltin: now?.isBuiltin } }, "installed"); else await o.addToInstalledExtensions([theirs], "installed");
  assert(Object.values(files).some(t => t.includes("9.0.0")), "the test did not install anything");
  o = start(); const out = dedup((await o.scanSystemExtensions()).map(described), (await o.scanUserExtensions("installed")).map(described), [], [], { warn() {}, info() {}, debug() {} });
  assert.deepEqual(problems, []); return [...(out.values ? out.values() : out)].map(e => e.version).join();
}
const inBundle = id => ({ bundled: [scanned(id, "1.0.0", 0, true)] }), fromHost = id => ({ host: [scanned(id, "1.0.0", 1, true)] });
const bad = []; const expect = async (want, what, ...a) => { const got = await winner(...a); if (got !== want) bad.push(`${what}: ${got || "none"}, wanted ${want || "none"}`); };
for (const how of ["store", "list"]) {
  for (const [letters, change] of [["", x => x], [" (capitals)", x => x.toUpperCase()]]) {
    await expect("1.0.0", `bundled, ${how}${letters}`, inBundle("mihrab.mihrab-welcome"), change("mihrab.mihrab-welcome"), how);
    await expect("1.0.0", `from the host, ${how}${letters}`, fromHost("mihrab.mihrab-ios"), change("mihrab.mihrab-ios"), how);
    await expect("", `ours did not load, ${how}${letters}`, {}, change("mihrab.mihrab-ios"), how); // جسر الملفات يعطى بالمعرف، فلا يأخذه غيرنا ولو غابت إضافتنا
  }
  await expect("9.0.0", `control: another built-in is updated, ${how}`, inBundle("vscode.emmet"), "vscode.emmet", how);
  await expect("9.0.0", `control: another host extension is updated, ${how}`, fromHost("someone.tool"), "someone.tool", how);
  await expect("9.0.0", `control: an ordinary extension, ${how}`, {}, "someone.mihrab-theme", how);
}
if (bad.length) { console.error("RESERVED IDS\n" + bad.join("\n")); process.exit(1); }
console.log("ok reserved ids");
