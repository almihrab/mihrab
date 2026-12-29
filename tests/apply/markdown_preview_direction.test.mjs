// [T923] اتّجاهُ القوائم والجداول والاقتباس في معاينة ماركداون — **تُشغَّل الإضافةُ كما يكتبها المرقِّع**.
//
// L1 يقول إنّ المرقِّعَ يجد مراسيَه؛ ولا يقول أيُّ قائمةٍ تبدأ من اليمين. فهذا الاختبار يرقّع نسخةً من ملفّ المحرّك في لقطة L1، ثمّ يمرّر عليها رموزًا
// بالشكل الذي يخرجه markdown-it، ويقرأ `dir` الذي كُتب. وليس في المستودع markdown-it، فالرموزُ تُبنى هنا.
//
// الاستعمال: node --experimental-strip-types tests/apply/markdown_preview_direction.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCHER = join(ROOT, 'build', 'patch_markdown_preview_direction.py');
const EXT = 'extensions/markdown-language-features';
const ENGINE = `${EXT}/src/markdownEngine.ts`, CSS = `${EXT}/media/markdown.css`;

let failed = 0, ran = 0;
function ok(got, want, what) {
  ran++;
  if (Object.is(got, want)) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}: ‏${got} لا ${want}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-preview-direction-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
try {
  for (const file of [ENGINE, CSS]) {
    mkdirSync(dirname(join(dir, file)), { recursive: true });
    copyFileSync(join(ROOT, 'tests', 'apply', 'snapshot', file), join(dir, file));
  }
  execFileSync(process.env.PYTHON || 'python', ['-B', PATCHER, dir], { stdio: ['ignore', 'pipe', 'pipe'], encoding: 'utf8' });
} catch (e) {
  die(`المرقِّعُ لا ينطبق على لقطة L1: ${e.stderr || e.message}`);
}

const source = readFileSync(join(dir, ENGINE), 'utf8').replace(/\r\n/g, '\n');
const from = source.indexOf('/**\n * Blocks whose text'), to = source.indexOf("	// The 'html_block' renderer", from);
if (from < 0 || to < 0) die('إضافةُ المصدر ليست في المنبع كما كانت');
const plugin = new Function(`${stripTypeScriptTypes(source.slice(from, to) + '};\n')}; return pluginSourceMap;`)();

// ── الرموز ──
const token = (type, nesting, more) => ({
  type, nesting, map: nesting === 1 ? [0, 1] : null, attrs: {}, ...more,
  attrSet(k, v) { this.attrs[k] = v; }, attrJoin(k, v) { this.attrs[k] = this.attrs[k] ? `${this.attrs[k]} ${v}` : v; },
});
const block = (name, ...inner) => [token(`${name}_open`, 1), ...inner.flat(), token(`${name}_close`, -1)];
/** سطرٌ من نصّ. وما بين علامتَي ` شيفرة. */
const line = text => [token('inline', 0, { map: [0, 1], children: text.split('`').map((content, i) => ({ type: i % 2 ? 'code_inline' : 'text', content })) })];
const p = text => block('paragraph', line(text));
const item = (...inner) => block('list_item', ...inner.map(x => typeof x === 'string' ? p(x) : x));
const ul = (...items) => block('bullet_list', ...items.map(x => typeof x === 'string' ? item(x) : x));
const row = (name, ...cells) => block('tr', ...cells.map(c => block(name, line(c)).map(t => ({ ...t, map: t.type === 'inline' ? t.map : null }))));
const table = (head, ...rows) => block('table', block('thead', row('th', ...head)), block('tbody', ...rows.map(r => row('td', ...r))));

/** يشغّل الإضافةَ على الرموز، ويعيد ما كُتب على كلِّ كتلةٍ من نوعٍ بعينه. */
function render(tokens) {
  let level = 0;
  for (const t of tokens) { if (t.nesting < 0) { level--; } t.level = level; if (t.nesting > 0) { level++; } }
  let rule;
  plugin({ core: { ruler: { push: (_name, fn) => { rule = fn; } } }, renderer: { rules: {} } });
  rule({ tokens });
  return (type, key = 'dir') => tokens.filter(t => t.type === `${type}_open`).map(t => t.attrs[key] ?? '-').join(' ');
}

ok(render(ul('الأوّل', 'الثاني'))('bullet_list'), 'rtl', 'قائمةٌ عربيّة: من اليمين');
ok(render(ul('one', 'two'))('bullet_list'), 'ltr', 'قائمةٌ إنجليزيّة: من اليسار');
ok(render(block('ordered_list', item('الأوّل')))('ordered_list'), 'rtl', 'والمرقّمةُ مثلُها');
ok(render(ul('Git: نظام إدارة الإصدارات', 'npm: مدير الحزم'))('bullet_list'), 'rtl', 'بنودٌ عربيّةٌ أوّلُها اسمٌ لاتينيّ: من اليمين');
ok(render(ul('[x] قراءة', '[ ] حفظ'))('bullet_list'), 'rtl', 'مربّعُ المهمّة ليس حرفًا');
ok(render(ul('`npm run build` يبني'))('bullet_list'), 'rtl', 'والشيفرةُ لا تدلّ على لغة البند');
ok(render(ul('`a`', '1'))('bullet_list'), 'auto', 'بلا حرفٍ: كما في المنبع');
ok(render(ul(item('الأوامر', ul('install it', 'test it', 'run it'))))('bullet_list'), 'rtl ltr', 'قائمةٌ إنجليزيّةٌ داخل عربيّة: لكلٍّ اتّجاهُها');
ok(render(ul('عربيّ', 'English', 'عربيّ'))('list_item'), '- - -', 'والبنودُ ترث قائمتَها');
ok(render(ul('عربيّ', 'English', 'عربيّ'))('list_item', 'class'), 'code-line other-direction code-line code-line', 'والمخالفُ منها يُرتَّب نصُّه من أوّل حرفٍ فيه');
ok(render(ul(item('الأوّل', 'فقرةٌ ثانية')))('paragraph'), 'auto auto', 'والفقرةُ كما في المنبع');
ok(render(table(['الأمر', 'الوصف'], ['Git', 'one'], ['npm', 'two']))('table'), 'rtl', 'جدولٌ رأسُه عربيّ: من اليمين ولو كانت خلاياه لاتينيّة');
ok(render(table(['Name', 'Value'], ['اسم', 'قيمة'], ['اسم', 'قيمة']))('table'), 'ltr', 'وجدولٌ رأسُه إنجليزيٌّ: من اليسار');
ok(render(table(['الأمر'], ['Git']))('tr'), '- -', 'والصفوفُ ترث جدولَها');
ok(render(block('blockquote', p('قال'), ul('one', 'two', 'three')))('blockquote'), 'rtl', 'اقتباسٌ عربيٌّ فيه قائمةٌ إنجليزيّة: من اليمين');
ok(render(block('blockquote', ul('بند')))('blockquote'), 'rtl', 'واقتباسٌ كلُّه قائمةٌ: باتّجاهها');
ok(render([...ul('عربيّ'), ...ul('one')])('bullet_list'), 'rtl ltr', 'قائمتان متتاليتان: لكلٍّ اتّجاهُها');

const css = readFileSync(join(dir, CSS), 'utf8').replace(/\r\n/g, '\n');
for (const rule of ['[dir="rtl"] > li', 'table[dir="rtl"] th', 'blockquote[dir="rtl"]', 'li.other-direction', 'pre,\npre code {\n\tdirection: ltr;\n\ttext-align: left;']) { ok(css.includes(rule), true, `والسمةُ فيها «${rule.replace(/\s+/g, ' ')}»`); }

console.log(`─── ${ran - failed}/${ran} ───`);
process.exit(failed ? 1 : 0);
