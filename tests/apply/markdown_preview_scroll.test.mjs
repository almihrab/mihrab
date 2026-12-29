// [T907] موضعُ القراءة في معاينة ماركداون — **تُشغَّل السطورُ كما يكتبها المرقِّع**.
//
// L1 يقول إنّ المرقِّعَ يجد مراسيَه؛ ولا يقول متى يبقى الموضعُ ومتى يُترك. فهذا الاختبار يرقّع نسخةً من ملفّ المعاينة في لقطة L1، ثمّ
// يشغّل السطورَ التي تقرأ الحالةَ المحفوظة كما تشغّلها الصفحةُ حين تُنشأ.
//
// الاستعمال: node --experimental-strip-types tests/apply/markdown_preview_scroll.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCHER = join(ROOT, 'build', 'patch_markdown_preview_scroll.py');
const PREVIEW = 'extensions/markdown-language-features/preview-src/index.ts';

let failed = 0, ran = 0;
function ok(got, want, what) {
  ran++;
  if (Object.is(got, want)) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}: ‏${got} لا ${want}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-preview-scroll-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const FILE = join(dir, 'index.ts');
try {
  copyFileSync(join(ROOT, 'tests', 'apply', 'snapshot', PREVIEW), FILE);
  execFileSync(process.env.PYTHON || 'python', ['-B', PATCHER, FILE], { stdio: ['ignore', 'pipe', 'pipe'], encoding: 'utf8' });
} catch (e) {
  die(`المرقِّعُ لا ينطبق على لقطة L1: ${e.stderr || e.message}`);
}

const source = readFileSync(FILE, 'utf8').replace(/\r\n/g, '\n');
const from = source.indexOf('const originalState: State'), last = 'vscode.setState(state);\n', to = source.indexOf(last, from);
if (from < 0 || to < 0) die('سطورُ قراءة الحالة ليست في المنبع كما كانت');
const load = new Function('vscode', 'settings', 'getData', 'document', stripTypeScriptTypes(source.slice(from, to + last.length)));

/** الصفحةُ تُنشأ بحالةٍ محفوظة، وبرقم النصّ وسطر البداية والملفّ المكتوبة فيه. */
function open(saved, page, line, resource = 'a.md') {
  let state = saved;
  const script = page && { nonce: page };
  load({ getState: () => state, setState: s => { state = { ...s }; } }, { settings: { line } }, () => ({ resource, line }),
    { querySelector: what => what === 'script[nonce]' ? script ?? null : die(`المرقِّعُ يسأل الصفحةَ عن ${what}`) });
  return state;
}
/** ما تكتبه الصفحةُ في حالتها حين يمرّرها المستخدم. */
const scroll = (state, line, scrollProgress) => ({ ...state, line, scrollProgress });

const read = scroll(open(undefined, 'p1', 0), 12, 0.1);
ok(open(read, 'p1', 0).scrollProgress, 0.1, 'اختفت ثمّ عادت: تبقى عند موضع القراءة');
ok(open(open(read, 'p1', 0), 'p1', 0).scrollProgress, 0.1, 'اختفت مرّتين بلا تمريرٍ بينهما: تبقى');
ok(open(scroll(open(read, 'p1', 0), 40, 0.4), 'p1', 0).scrollProgress, 0.4, 'مُرِّرت بعد العودة ثمّ اختفت: الموضعُ الأخير');
ok(open(read, 'p2', 12).scrollProgress, 0.1, 'رُسمت من جديدٍ وسطرُها حيث مُرِّرت: تبقى');
ok(open(read, 'p2', 30).scrollProgress, undefined, 'رُسمت من جديدٍ على سطرٍ آخر: تذهب إليه');
ok(open(read, 'p2', 0).scrollProgress, undefined, 'رُسمت من جديدٍ على سطر الفتح نفسِه: تذهب إليه');
ok(open(scroll(open(read, 'p2', 30), 50, 0.5), 'p2', 30).scrollProgress, 0.5, 'ثمّ اختفت الجديدةُ وعادت: تبقى عند موضعها');
ok(open(read, 'p2', 0, 'b.md').scrollProgress, undefined, 'ملفٌّ آخر: لا تحمل موضعَ الأوّل');
ok(open(read, 'p2', undefined, 'b.md').scrollProgress, 0, 'ملفٌّ آخر بلا سطر بداية: من أوّله');
ok(open(scroll(open(undefined, 'p1', undefined), 12, 0.1), 'p2', undefined).scrollProgress, 0.1, 'بلا سطر بداية: تبقى');
ok(open(scroll(open(undefined, undefined, 0), 12, 0.1), undefined, 0).scrollProgress, undefined, 'نصٌّ بلا رقم: كما في المنبع');

console.log(`─── ${ran - failed}/${ran} ───`);
process.exit(failed ? 1 : 0);
