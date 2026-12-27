// إضافة بمعرف محجوز لا تأخذ مكان إضافة محراب (T451). يشغل دالة الورشة نفسها من الحزمة المجهزة: node reserved.mjs <شجرة الويب>
import fs from "node:fs"; import path from "node:path"; import assert from "node:assert";
const s = fs.readFileSync(path.join(process.argv[2], "out/vs/workbench/workbench.web.main.internal.js"), "utf8");
const at = s.indexOf("in favour of the builtin extension"), from = s.lastIndexOf("function ", at), head = s.slice(from, from + 40);
let end = s.indexOf("{", from), depth = 0; do { if (s[end] === "{") depth++; if (s[end] === "}") depth--; end++; } while (depth);
const body = s.slice(from, end), map = body.match(/new (\w+);/)[1], gte = body.match(/\|\|(\w+)\(\w+\.version,/)?.[1]; assert(gte, "the edit is missing: " + head);
const num = v => v.split(".").map(Number), names = new Set([...body.matchAll(/[ :(,&](\w+)\(\d{5},/g)].map(m => m[1]));
class Ids extends Map { get(k) { return super.get(k.value.toLowerCase()); } set(k, v) { return super.set(k.value.toLowerCase(), v); } }
const pick = new Function(map, gte, ...names, `return (${body})`)(Ids, (a, b) => { const x = num(a), y = num(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2] ? (x[0] - y[0] || x[1] - y[1] || x[2] - y[2]) > 0 : true; }, ...[...names].map(() => () => ""));
const ext = (value, version, isBuiltin) => ({ identifier: { value }, version, isBuiltin, extensionLocation: { path: value, fsPath: value } }), log = { warn() {}, info() {}, debug() {} };
const winner = (mine, theirs) => { const out = pick([mine], [theirs], [], [], log); return [...(out.values ? out.values() : out)].map(e => e.version).join(); };
assert.equal(winner(ext("mihrab.mihrab-ios", "0.1.0", true), ext("mihrab.mihrab-ios", "9.0.0", false)), "0.1.0", "a store extension took the reserved id");
assert.equal(winner(ext("mihrab.mihrab-ios", "0.1.0", true), ext("Mihrab.Mihrab-iOS", "9.0.0", false)), "0.1.0", "the case of the letters matters");
assert.equal(winner(ext("vscode.emmet", "0.1.0", true), ext("vscode.emmet", "9.0.0", false)), "9.0.0", "control: other built-in extensions can still be updated");
console.log("ok reserved ids");
