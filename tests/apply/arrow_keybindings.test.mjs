// رقعةُ 067 [T837]: سهما الاختصارات في شريط الحالة ومسار الملفّ والشجرة يتبعان اتّجاهَ المنضدة. يشغّل سجلَّ الاختصارات كما في اللقطة بعد
// الترقيع، على كلّ نظام، في نافذة المحرّر وفي نافذة الوكلاء (وهي من اليسار)، وفي شجرةٍ داخل محرّرٍ من اليسار (نظرةُ المراجع، وتلميحُ التصحيح).
//   node tests/apply/arrow_keybindings.test.mjs
import { stripTypeScriptTypes } from "node:module";
import { readFileSync, mkdtempSync, mkdirSync, rmSync, copyFileSync, statSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FILE = "src/vs/platform/keybinding/common/keybindingsRegistry.ts", LISTS = "src/vs/platform/list/browser/listService.ts", ACTIONS = "src/vs/platform/actionWidget/browser/actionWidget.ts";
const tmp = mkdtempSync(join(tmpdir(), "mihrab-arrows-"));
process.on("exit", () => rmSync(tmp, { recursive: true, force: true }));
for (const f of [FILE, LISTS, ACTIONS]) {
  mkdirSync(dirname(join(tmp, f)), { recursive: true });
  copyFileSync(join(ROOT, "tests/apply/snapshot", f), join(tmp, f));
}
const git = spawnSync("git", ["apply", "--unsafe-paths", `--directory=${tmp.replaceAll("\\", "/")}`, join(ROOT, "patches/core/067-shell-arrow-keybindings.patch")], { cwd: tmp, encoding: "utf8", env: { ...process.env, GIT_CEILING_DIRECTORIES: dirname(tmp) } });
assert.equal(git.status, 0, git.stderr);

const Key = { LeftArrow: 15, UpArrow: 16, RightArrow: 17, DownArrow: 18, Enter: 3 };
const Mod = { CtrlCmd: 1 << 11, Alt: 1 << 9 };
const Os = { Windows: 1, Macintosh: 2, Linux: 3 };
const NAMES = { [Os.Windows]: "ويندوز", [Os.Macintosh]: "ماك", [Os.Linux]: "لينكس" };

function registry(file, os, pathname) {
  const ts = readFileSync(file, "utf8").replace(/\r\n/g, "\n").replace(/^import .*\n/gm, "").replace(/^export (const enum|interface|const)/gm, "$1");
  const js = stripTypeScriptTypes(ts, { mode: "transform" });
  const noop = { add() { }, dispose() { } };
  const run = new Function("KeyCode", "decodeKeybinding", "OperatingSystem", "OS", "ContextKeyExpr", "RawContextKey", "CommandsRegistry", "Registry", "combinedDisposable", "DisposableStore", "toDisposable", "LinkedList", "globalThis",
    js + "\nreturn new KeybindingsRegistryImpl();");
  const impl = run(Key, k => k, Os, os, { and: (...a) => a.filter(Boolean) }, class { constructor(key) { this.key = key; } negate() { return { not: this.key }; } }, { registerCommand() { } }, { add() { } }, () => noop, class { add() { } }, () => noop,
    class { items = []; push(x) { this.items.push(x); return () => { }; } [Symbol.iterator]() { return this.items[Symbol.iterator](); } }, pathname === undefined ? {} : { location: { pathname } });
  // ما يعمل والتركيزُ في عنصرٍ من اليمين (الافتراض) أو في عنصرٍ من اليسار داخل محرّر.
  const works = (when, leftToRight) => !Array.isArray(when) || when.every(w => w.not ? !leftToRight : w.key ? leftToRight : true);
  const items = (rule, all) => { impl.registerKeybindingRule({ weight: 1, ...rule }); return all().filter(i => i.command === rule.id); };
  return {
    items: rule => items(rule, () => impl.getDefaultKeybindings()),
    keys: (rule, leftToRight = false) => items(rule, () => impl.getDefaultKeybindings()).filter(i => works(i.when, leftToRight)).map(i => i.keybinding),
    os: (rule, o) => items(rule, () => impl.getDefaultKeybindingsForOS(o)).map(i => i.keybinding),
  };
}

const EDITOR = "/C:/app/out/vs/code/electron-browser/workbench/workbench.html", AGENTS = "/C:/app/out/vs/sessions/electron-browser/sessions.html";
const { LeftArrow: L, RightArrow: R, UpArrow: U, DownArrow: D } = Key;
const patched = join(tmp, FILE), upstream = join(ROOT, "tests/apply/snapshot", FILE);
const sorted = a => [...a].sort((x, y) => x - y);

for (const os of Object.values(Os)) {
  const next = { id: "breadcrumbs.focusNext", primary: R, secondary: [Mod.CtrlCmd | R], mac: { primary: R, secondary: [Mod.Alt | R] } };
  const mod = os === Os.Macintosh ? Mod.Alt : Mod.CtrlCmd;
  const editor = registry(patched, os, EDITOR);
  assert.deepEqual(sorted(editor.keys(next)), sorted([L, mod | L]), `${NAMES[os]}: التالي في مسار الملفّ ليس بالسهم الأيسر، أو ضاع حرفُ التعديل`);
  const expand = { id: "list.expand", primary: R, when: "في شجرة" }, fresh = () => registry(patched, os, EDITOR);
  assert.deepEqual(fresh().keys(expand), [L], `${NAMES[os]}: فتحُ الشجرة ليس بالسهم الأيسر`);
  assert.deepEqual(fresh().keys(expand, true), [R], `${NAMES[os]}: شجرةٌ من اليسار داخل محرّر انعكس سهماها`);
  assert.equal(fresh().items(expand).at(-1).keybinding, L, `${NAMES[os]}: القوائمُ تعرض آخرَ اختصار، وليس سهمَ المنضدة`);
  assert.ok(fresh().items(expand).every(i => i.when[0] === "في شجرة"), `${NAMES[os]}: ضاع شرطُ الأمر الأصليّ`);
  assert.equal(fresh().items({ id: "breadcrumbs.focusNext", primary: R }).length, 1, `${NAMES[os]}: أمرٌ لا يعمل داخل محرّرٍ سُجّل مرّتين`);
  assert.deepEqual(fresh().keys({ id: "list.collapse", primary: U, win: { primary: L }, linux: { primary: L }, mac: { primary: L } }), [R], `${NAMES[os]}: اختصارُ النظام الخاصّ بقي بسهم المنبع`);
  assert.deepEqual(sorted(editor.keys({ id: "workbench.statusBar.focusPrevious", primary: L, secondary: [U] })), sorted([R, U]), `${NAMES[os]}: السابقُ في شريط الحالة ليس بالأيمن، أو تغيّر السهمُ الأعلى`);
  // ‏[T910] التنقّلُ بين المحرّرات: سهمُه على ماك وحدَه، ومفتاحُه الثاني بلا سهم.
  assert.deepEqual(sorted(editor.keys({ id: "workbench.action.nextEditor", primary: Mod.CtrlCmd | 12, mac: { primary: Mod.CtrlCmd | Mod.Alt | R, secondary: [Mod.CtrlCmd | 94] } })),
    sorted(os === Os.Macintosh ? [Mod.CtrlCmd | Mod.Alt | L, Mod.CtrlCmd | 94] : [Mod.CtrlCmd | 12]), `${NAMES[os]}: المحرّرُ التالي ليس بالسهم الأيسر على ماك، أو تغيّر مفتاحٌ بلا سهم`);
  assert.deepEqual(editor.keys({ id: "workbench.action.other", primary: L }), [L], `${NAMES[os]}: أمرٌ خارج القائمة تغيّر سهمُه`);
  assert.deepEqual(fresh().keys({ id: "list.collapse" }), [], `${NAMES[os]}: أمرٌ بلا اختصارٍ صار له اختصار`);
  assert.deepEqual(registry(patched, os, "/").keys({ id: "list.expand", primary: R }), [L], `${NAMES[os]}: صفحةُ الويب ليست كنافذة المحرّر`);
  assert.deepEqual(registry(patched, os).keys({ id: "list.expand", primary: R }), [L], `${NAMES[os]}: بلا صفحةٍ (العمليّة الرئيسة) يفشل السجلّ أو يخالف المحرّر`);
  for (const page of [AGENTS, AGENTS.replace("sessions.html", "sessions-dev.html")]) {
    assert.deepEqual(sorted(registry(patched, os, page).keys(next)), sorted([R, mod | R]), `${NAMES[os]}: نافذةُ الوكلاء من اليسار وانعكس سهماها`);
  }
  // وقائمةُ الاختصارات لنظامٍ آخر (‏getDefaultKeybindingsForOS) من القاعدة نفسِها.
  assert.deepEqual(sorted(registry(patched, Os.Windows, EDITOR).os(next, os)), sorted([L, mod | L]), `${NAMES[os]}: قائمةُ اختصاراته من نظامٍ آخر غيرُ معكوسة`);
  assert.deepEqual(registry(upstream, os, EDITOR).keys({ id: "list.expand", primary: R }), [R], "المنبعُ تغيّر: صار يعكس السهمَ بنفسه");
  console.log(`✅ ${NAMES[os]}: السهمان باتّجاه المنضدة، ونافذةُ الوكلاء كالمنبع`);
}

// والسياقُ يأخذ اتّجاهَ العنصر حين يقع عليه التركيز: دالّةُ القوائم والأشجار تُشغَّل، ونافذةُ إجراءات الكود تُقرأ.
const scope = readFileSync(join(tmp, LISTS), "utf8").replaceAll("\r\n", "\n").match(/\nfunction createScopedContextKeyService[\s\S]*?\n}\n/)[0];
for (const direction of ["ltr", "rtl"]) {
  let focus, value = false;
  const widget = { getHTMLElement: () => "el", onDidFocus: f => { focus = f; } }, key = { bindTo: () => ({ set: v => { value = v; } }) };
  new Function("RawWorkbenchListFocusContextKey", "FocusInLeftToRightWidgetContext", "getWindow", "service", "widget", stripTypeScriptTypes(scope, { mode: "transform" }) + "\ncreateScopedContextKeyService(service, widget);")(
    { bindTo() { } }, key, () => ({ getComputedStyle: () => ({ direction }) }), { createScoped: () => ({}) }, widget);
  focus();
  assert.equal(value, direction === "ltr", `قائمةٌ اتّجاهُها ${direction} والسياقُ ${value}`);
}
const actions = readFileSync(join(tmp, ACTIONS), "utf8").replaceAll("\r\n", "\n");
assert.ok(/leftToRightContext\.set\(.*getComputedStyle\(widget\)\.direction === 'ltr'\);\n.*leftToRightContext\.reset\(\)/.test(actions), "نافذةُ إجراءات الكود لا تُعلِم باتّجاهها، أو لا تمحوه حين تُغلق");
console.log("✅ الأشجارُ والقوائمُ داخل المحرّر تبقى بسهميها");

// كلُّ أمرٍ في قائمة الرقعة يسجّله المنبعُ بسهمٍ أفقيّ. فأمرٌ أُعيدت تسميتُه يبقى معكوسًا بلا خبر.
const ids = [...readFileSync(patched, "utf8").match(/arrowKeyCommandsInDirection = new Set\(\[([\s\S]*?)\]\)/)[1].matchAll(/'([^']+)'/g)].map(m => m[1]);
const SOURCES = ["browser/actions/listCommands.ts", "browser/parts/statusbar/statusbarActions.ts", "browser/parts/banner/bannerPart.ts", "browser/parts/editor/breadcrumbsControl.ts",
  "browser/parts/editor/editorActions.ts", "browser/parts/notifications/notificationsCommands.ts", "contrib/files/browser/fileCommands.ts", "contrib/files/browser/fileConstants.ts", "contrib/preferences/browser/preferences.contribution.ts"]
  .map(f => "src/vs/workbench/" + f).concat("src/vs/platform/actionWidget/browser/actionWidget.ts");
const text = SOURCES.map(f => readFileSync(join(ROOT, "tests/apply/snapshot", f), "utf8")).join("\n");
const names = new Map([...text.matchAll(/^(?:export )?const (\w+) = '([^']+)';/gm)].map(m => [m[1], m[2]]));
const found = new Map();
for (const block of text.split(/registerCommandAndKeybindingRule\(\{|registerAction2\(class|\n\t\tsuper\(\{(?=\n\t\t\tid:)/).slice(1)) {
  const id = block.match(/\bid: (?:'([^']+)'|(\w+)),/), arrow = block.match(/\bprimary: (?:KeyMod\.\w+ \| )*KeyCode\.(Left|Right)Arrow/);
  if (id) { found.set(id[1] ?? names.get(id[2]), arrow?.[1]); }
}
for (const id of ids) {
  const want = /(next|expand)/i.test(id) ? "Right" : "Left";
  assert.equal(found.get(id), want, `«${id}» في قائمة الرقعة 067 لا يسجّله المنبعُ بسهم ${want}: تغيّر اسمُه أو سهمُه`);
}
assert.equal(ids.length, 21, "تغيّر عددُ الأوامر في قائمة الرقعة 067");
console.log(`✅ أوامرُ القائمة ${ids.length} كلُّها في المنبع بسهمها`);
