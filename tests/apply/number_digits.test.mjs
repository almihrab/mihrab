// رقعةُ 071 [T912]: حقولُ الأعداد لا يُفرغها حرفٌ ولا علامة، وتقبل على لينكس الأرقامَ العربيّة والفارسيّة. يشغّل ما أضافته الرقعةُ إلى inputBox.ts على حقلٍ يعمل كما قِيس في
// كروم على لينكس: يرفض ما ليس رقمًا لاتينيًّا بعد أن يحذف المحدَّد، ويُطلق beforeinput قبل ذلك.
//   node tests/apply/number_digits.test.mjs
import { stripTypeScriptTypes } from "node:module";
import { readFileSync, mkdtempSync, mkdirSync, rmSync, copyFileSync, statSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FILE = "src/vs/base/browser/ui/inputbox/inputBox.ts";
const tmp = mkdtempSync(join(tmpdir(), "mihrab-digits-"));
process.on("exit", () => rmSync(tmp, { recursive: true, force: true }));
mkdirSync(dirname(join(tmp, FILE)), { recursive: true });
copyFileSync(join(ROOT, "tests/apply/snapshot", FILE), join(tmp, FILE));
for (const p of ["035-inputbox-content-direction", "071-number-field-value"]) {
  const git = spawnSync("git", ["apply", "--unsafe-paths", `--directory=${tmp.replaceAll("\\", "/")}`, join(ROOT, `patches/core/${p}.patch`)], { cwd: tmp, encoding: "utf8", env: { ...process.env, GIT_CEILING_DIRECTORIES: dirname(tmp) } });
  assert.equal(git.status, 0, git.stderr);
}
const ts = readFileSync(join(tmp, FILE), "utf8").replace(/\r\n/g, "\n");
const body = ts.match(/^function keepNumberInputValue[\s\S]*?^}\n/m)?.[0];
assert.ok(body, "الرقعةُ بلا keepNumberInputValue");
const accept = (isLinux, isAndroid) => new Function("dom", "DisposableStore", "isLinux", "isAndroid", stripTypeScriptTypes(body, { mode: "transform" }) + "\nreturn keepNumberInputValue;")(
  { addDisposableListener: (t, type, f) => t.on(type, f) }, class { add() { } }, isLinux, isAndroid);

// الحقلُ: نصٌّ ومحدَّد. `browser` ما يفعله كروم على لينكس بنصٍّ لم يُلغَ إدخالُه.
function field(value, start = 0, end = value.length, isLinux = true, isAndroid = false) {
  const on = {};
  const f = {
    value, start, end, ownerDocument: { execCommand: (command, ui, text) => { assert.equal(command, "insertText"); f.type(text); } },
    on: (type, h) => { (on[type] ??= []).push(h); },
    fire: (type, e) => { for (const h of on[type] ?? []) h(e); },
    browser: text => { const kept = text.replace(/[^0-9.eE+-]/g, ""); f.value = f.value.slice(0, f.start) + kept + f.value.slice(f.end); f.start = f.end = f.start + kept.length; },
    type: (data, cancelable = true) => { let stopped = false; f.fire("beforeinput", { data, cancelable, preventDefault: () => { stopped = cancelable; } }); if (!stopped) f.browser(data ?? ""); },
    compose: data => { f.type(data, false); f.fire("compositionend", { data }); },
  };
  accept(isLinux, isAndroid)(f);
  return f;
}
const typed = (f, text) => { for (const c of text) f.type(c); return f.value; };

assert.equal(typed(field("1500"), "٢٥٠٠"), "2500", "أرقامٌ عربيّة");
assert.equal(typed(field("1500"), "۲۵۹۰"), "2590", "أرقامٌ فارسيّة");
assert.equal(typed(field("1500"), "2500"), "2500", "أرقامٌ لاتينيّة");
assert.equal(typed(field("1500"), "١٫٥"), "1.5", "الفاصلةُ العشريّة نقطة");
assert.equal(typed(field("1500"), "-1.5e3"), "-1.5e3", "إشارةٌ وأسّ");
assert.equal(typed(field("15", 0, 0), "٢٣"), "2315", "في أوّل الرقم: المؤشّرُ يبقى مكانه");
{ const f = field("1500"); f.type("٢٬٥٠٠"); assert.equal(f.value, "2500", "لصقٌ بفاصل الآلاف"); }
for (const t of ["م", "،", "؟", "/", "٪", "٬", "seven"]) { const f = field("1500"); f.type(t); assert.equal(f.value, "1500", `«${t}» لا يُفرغ الحقل`); }
{ const f = field("1500"); f.type("٢٥ ثانية"); assert.equal(f.value, "25", "العددُ من نصٍّ مختلط"); }
{ const f = field("1500"); f.compose("٢٥"); assert.equal(f.value, "25", "تأليفُ لوحة الإدخال"); f.compose("٣"); assert.equal(f.value, "253", "تأليفٌ بعد تأليف"); }
{ const f = field("1500"); f.compose("25"); assert.equal(f.value, "25", "تأليفٌ لاتينيٌّ لا يتكرّر"); }
{ const f = field("1500", 3, 4); f.type(null); assert.equal(f.value, "150", "الحذفُ كما هو"); }

// الأرقامُ على لينكس وحده: ويندوز وماك قد يعرضان العددَ بها، والتحويلُ هناك يُفسد ما يُكتب في وسطه. والحروفُ على كلّ نظام.
for (const [os, android] of [["ويندوز وماك", false], ["أندرويد", true]]) {
  const f = field("1500", 0, 4, android, android), sent = [];
  f.browser = text => sent.push(text);
  f.type("٢"); f.type("٫"); assert.deepEqual(sent, ["٢", "٫"], `${os}: الأرقامُ تُترك للمتصفّح`);
  f.type("م"); assert.equal(sent.length, 2, `${os}: «م» لا يُفرغ الحقل`);
}
const gate = ts.match(/if \((.*)\) \{\n\t+this\._register\(keepNumberInputValue\(/)?.[1];
assert.equal(gate, "this.input.type === 'number'", "في حقل العدد وحده");
console.log("✅ حقولُ الأعداد (الرقعة 071): 24 حالة");
