"use strict";
/**
 * نصوصُ امتداد الترحيب كما يراها المستخدم [T641]: الإشعارُ نصٌّ عاديٌّ لا يفهم تنسيق ماركداون، فالنجمتان فيه تظهران
 * كما هما. ظهرتا في إشعارين في ملفّين، فيقرأ الفحصُ ملفّاتِ ‎.js‎ في جذر الامتداد كلَّها.
 *
 * المرفوض: ‏`**` في سطرٍ من نصٍّ مقتبسٍ فيه حرفٌ عربيّ. والمستثنى: أنماطُ الملفّات (‏`**\/*.js`)، والتعليقاتُ داخل قوالب
 * الصفحات. ولا يقرأ ‏package.json (حقولُه منها ما هو ماركداون)، ولا نجمتين في نصٍّ وحدَهما موصولٍ بـ`+`. ومن احتاج
 * ‏MarkdownString يومًا فليستثنه هنا صراحةً.
 */
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

/** النصوصُ المقتبسة في شيفرة: ‏`[{ line, text }]`، بلا التعليقات والتعابير النمطيّة. وما في ‎${…}‎ يبقى جزءًا من القالب. */
function quotedTexts(src) {
  const out = [];
  let i = 0, line = 1, last = "";
  const step = () => { if (src[i] === "\n") line++; return src[i++]; };
  const text = (quote) => {
    let s = "", depth = 0;
    while (i < src.length) {
      const c = step();
      if (c === "\\") { s += c + (i < src.length ? step() : ""); continue; }
      if (quote === "`" && c === "$" && src[i] === "{") { depth++; s += c + step(); continue; }
      if (depth && c === "{") depth++;
      if (depth && c === "}") depth--;
      if (depth && (c === '"' || c === "'" || c === "`")) { s += c + text(c) + c; continue; }
      if (!depth && c === quote) break;
      s += c;
    }
    return s;
  };
  while (i < src.length) {
    const two = src.slice(i, i + 2);
    if (two === "//") { while (i < src.length && src[i] !== "\n") i++; continue; }
    if (two === "/*") { const end = src.indexOf("*/", i + 2); while (i < (end < 0 ? src.length : end + 2)) step(); continue; }
    const at = line;
    const c = step();
    if (c === '"' || c === "'" || c === "`") { out.push({ line: at, text: text(c) }); last = c; continue; }
    if (c === "/" && (/[(,=:[!&|?{};>]/.test(last) || last === "" || /\breturn\s*$/.test(src.slice(Math.max(0, i - 12), i - 1)))) {
      for (let set = false; i < src.length;) {
        const r = step();
        if (r === "\\") step();
        else if (r === "[") set = true;
        else if (r === "]") set = false;
        else if (r === "/" && !set) break;
      }
      last = "/";
      continue;
    }
    if (!/\s/.test(c)) last = c;
  }
  return out;
}

/** أسطرُ النصوص التي فيها نجمتان وحرفٌ عربيّ: ‏`["سطر: نصّ"]`. */
function starred(src) {
  const found = [];
  for (const { line, text } of quotedTexts(src)) {
    const shown = text.replace(/\/\*[^]*?\*\/|<!--[^]*?-->/g, (c) => (/^\/\*\*?\//.test(c) ? c : c.replace(/[^\n]/g, "")));
    shown.split("\n").forEach((l, n) => {
      const plain = l.replace(/(^|\s)\/\/.*/, "").replace(/\*\*\/|\/\*\*/g, "");
      if (plain.includes("**") && /[\u0621-\u064a]/.test(plain)) found.push(`${line + n}: ${l.trim()}`);
    });
  }
  return found;
}

test("لا نجمتين حرفيّتين في نصٍّ عربيٍّ يعرضه امتدادُ الترحيب", () => {
  const files = fs.readdirSync(__dirname).filter((n) => n.endsWith(".js") && !n.endsWith(".test.js"));
  let arabic = 0;
  const found = [];
  for (const name of files) {
    const src = fs.readFileSync(path.join(__dirname, name), "utf8");
    arabic += quotedTexts(src).filter((t) => /[\u0621-\u064a]/.test(t.text)).length;
    for (const f of starred(src)) found.push(`${name}:${f}`);
    // قارئٌ ضاع في وسط ملفٍّ (علامةٌ في تعبيرٍ نمطيّ) يسكت عمّا بعدها: نصٌّ يُزرع في آخره يجب أن يُرى وحدَه.
    const planted = starred(`${src}\nx("نصٌّ **مزروع**");`).filter((f) => f.endsWith(": نصٌّ **مزروع**"));
    assert.strictEqual(planted.length, 1, `الفحصُ لا يقرأ ${name} إلى آخره`);
  }
  assert.ok(arabic > 100, `قُرئ ${arabic} نصًّا عربيًّا فقط: الفحصُ لا يرى نصوص الامتداد`);
  assert.deepStrictEqual(found, [], "نجمتان تظهران للمستخدم كما هما");
});

test("الفحصُ يرى النجمتين في كلّ شكلٍ تُكتبان به", () => {
  const seen = {
    "كلمة عربيّة": 'x("المربّعُ **الفارغ** فليس");',
    "كلمة لاتينيّة": 'x("افتح **VS Code** ثمّ عُد");',
    "قيمة في قالب": "x(`صدر **${v}** اليوم`);",
    "بعد رابط": 'x("انظر https://example.com ثمّ **أعِد** الفتح");',
    "علامة مفردة": "x('نصٌّ **مهمّ** هنا');",
    "السطر الثاني من قالب": "x(`سطرٌ\nوثانٍ **مهمّ**`);",
    "بعد تعبيرٍ نمطيٍّ فيه علامة": 'const r = /["`]/g; x("نصٌّ **مهمّ**");',
  };
  for (const [name, src] of Object.entries(seen)) assert.strictEqual(starred(src).length, 1, `فاتته: ${name}`);
});

test("الفحصُ لا يرفض ما ليس نصًّا للمستخدم", () => {
  const clean = {
    "نمط ملفّات": 'x("استثنِ **/*.js و src/** من البحث");',
    "تعليق سطر": '// **مهمّ**\nx("نصّ"); // و**هذا**',
    "تعليق كتلة": '/* **مهمّ** "نصّ" */ x("نصّ");',
    "عمليّة أُسّ": 'x("نصّ", 2 ** 3);',
    "تعليق في صفحة": "x(`<p>نصّ</p>\n/* **مهمّ** */\n// **مهمّ**\n<!-- **مهمّ** -->`);",
  };
  for (const [name, src] of Object.entries(clean)) assert.deepStrictEqual(starred(src), [], `رفض: ${name}`);
});
