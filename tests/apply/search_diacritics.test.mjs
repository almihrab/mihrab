// [T325 · T454 · T894] البحثُ يتجاهل التشكيلَ العربيّ، والهمزةَ ونقطتَي التاء المربوطة، ويعامل «ى» ياءً (رقعة 051) — **تُشغَّل الدالّتان من الشجرة المرقَّعة**، لا وصفٌ لهما.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول إنّ «اتجاه» تجد «اتّجاه» و«اضافه» تجد «إضافة»، ولا إنّ الإبرازَ يقع على حروفها. فهذا الاختبار:
//   ١. يطبّق 020 ثمّ 051 (كلتاهما على filters.ts) على ملفّاتهما من لقطة L1 في مجلّدٍ مؤقّت.
//   ٢. يشغّل اختبارَ المنبع كلَّه (‏filters.test.ts، ومعه ما أضافته الرقعتان): ما كان يُطابَق ما زال يُطابَق.
//   ٣. يبحث بمرشِّح لوحة الأوامر ومرشِّح أوصاف الإعدادات عن نصوصٍ من محراب، ويقابل ما يُبرَز بحروفه.
//
// ‏charCode.ts وnormalization.ts وstrings.ts من المنبع نفسِه (اللقطة)، والبدائلُ لما لا يمسّ المطابقة: ذاكرةٌ مؤقّتة، ولوحةُ المفاتيح الكوريّة.
//
// الاستعمال: node tests/apply/search_diacritics.test.mjs   (‏node ‏22.13 فما فوق)

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import * as nodeModule from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const SNAPSHOT = join(ROOT, 'tests', 'apply', 'snapshot');
const PATCHES = ['020-nonlatin-word-start.patch', '051-search-arabic-diacritics.patch'].map(p => join(ROOT, 'patches', 'core', p));
const COMMON = 'src/vs/base/common';
const TESTS = 'src/vs/base/test/common';

let failed = 0;
function ok(cond, what) {
  if (cond) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-search-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
try {
  git('init', '-q');
  for (const f of [...['filters.ts', 'charCode.ts', 'normalization.ts', 'strings.ts'].map(f => COMMON + '/' + f), TESTS + '/filters.test.ts']) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  for (const p of PATCHES) { git('apply', p); }
} catch (e) {
  die(`الرقعتان 020 و051 لا تنطبقان على لقطة L1: ${e.stderr || e.message}`);
}

const put = (f, s) => { mkdirSync(join(dir, dirname(f)), { recursive: true }); writeFileSync(join(dir, f), s); };
const tests = [];
let filters;
try {
  // ‏transform لا strip: في المنبع `const enum`، ولا يكفي معه نزعُ الأنواع.
  const compile = (f, edit = s => s) => put(f.replace(/\.ts$/, '.js'), nodeModule.stripTypeScriptTypes(edit(readFileSync(join(dir, f), 'utf8')), { mode: 'transform' }));
  put('package.json', '{"type":"module"}');
  for (const f of ['filters', 'charCode', 'normalization', 'strings']) { compile(`${COMMON}/${f}.ts`); }
  // أنواعٌ يستوردها الاختبارُ بلا `type`، ولا وجودَ لها بعد نزع الأنواع.
  compile(TESTS + '/filters.test.ts', s => s.replace(/^import \{ anyScore.*$/m, line => line.replace(/\b(FuzzyScorer|IFilter|IMatch), /g, 'type $1, ')));
  put(`${COMMON}/map.js`, 'export class LRUCache extends Map { constructor() { super(); } }\n');
  put(`${COMMON}/naturalLanguage/korean.js`, 'export const getKoreanAltChars = () => undefined;\n');
  put(`${COMMON}/cache.js`, 'export class LRUCachedFunction { }\n');
  put(`${COMMON}/lazy.js`, 'export class Lazy { }\n');
  put(`${COMMON}/uint.js`, 'export const Constants = {};\n');
  put(`${TESTS}/utils.js`, 'export const ensureNoDisposablesAreLeakedInTestSuite = () => { };\n');
  filters = await import(pathToFileURL(join(dir, COMMON, 'filters.js')).href);
  globalThis.suite = (_name, body) => body();
  globalThis.test = (name, body) => tests.push([name, body]);
  globalThis.test.skip = () => { }; // ما يتخطّاه المنبعُ نتخطّاه
  await import(pathToFileURL(join(dir, TESTS, 'filters.test.js')).href);
} catch (e) {
  die(`تعذّر تشغيلُ filters.ts (‏node ‏22.13 فما فوق): ${e.message}`);
}

const broken = tests.filter(([, body]) => { try { body(); return false; } catch (e) { console.log(`     ${String(e.message).split('\n')[0]}`); return true; } }).map(([name]) => name);
ok(tests.length > 20 && !broken.length, `اختبارُ المنبع filters.test.ts: ${tests.length} حالة` + (broken.length ? `، سقط منها: ${broken.join(' · ')}` : ''));
const OURS = ['matchesBaseContiguousSubString, Arabic diacritics', 'matchesBaseContiguousSubString, Arabic hamza, teh marbuta and alef maksura'];
ok(OURS.every(ours => tests.some(([name]) => name === ours)), 'ومنها حالتا الرقعة');

// المرشِّحان كما في المنبع: عقدان في patches/manifest.py يقيس بهما L1 أنّ اللوحةَ والأوصافَ ما زالا يستعملانهما.
const palette = filters.or(filters.matchesBaseContiguousSubString, filters.matchesWords);
const description = filters.matchesBaseContiguousSubString;
const marked = (filter, word, text) => filter(word, text)?.map(m => text.slice(m.start, m.end)).join('|') ?? null;
const quoted = s => s === null ? 'لا نتيجة' : `«${s}»`;
function eq(got, want, what) { ok(got === want, `${what}: ${quoted(got)}` + (got === want ? '' : ` لا ${quoted(want)}`)); }

const COMMAND = 'محراب: تغيير اتّجاه نصّ المحرِّر';
eq(marked(palette, 'اتجاه', COMMAND), 'اتّجاه', 'اللوحة: بلا تشكيلٍ يجد المشكول');
eq(marked(palette, 'تغيير اتجاه نص المحرر', COMMAND), 'تغيير اتّجاه نصّ المحرِّر', 'اللوحة: العبارةُ كلُّها، والإبرازُ على حروفها');
eq(marked(palette, 'تغيير نص', COMMAND), 'تغيير |نصّ', 'اللوحة: كلمتان متباعدتان، والشدّةُ الأخيرةُ في الإبراز');
eq(marked(palette, 'اتّجاه', 'تغيير التجاه'), null, 'اللوحة: لا يُختلَق حرف');
eq(marked(palette, 'اتِّجاهُ', COMMAND), 'اتّجاه', 'اللوحة: تشكيلٌ غيرُ تشكيل النصّ');
eq(marked(palette, '', COMMAND), '', 'اللوحة: بلا بحثٍ يظهر الأمرُ المشكول');
eq(marked(palette, 'open file', 'File: Open File...'), 'Open File', 'اللوحة: اللاتينيُّ كما كان');
eq(marked(description, 'المضمنة', 'يتحكّم في الاقتراحات المضمّنة.'), 'المضمّنة', 'الأوصاف: «المضمنة» تجد «المضمّنة»');
eq(marked(description, 'يتحكم', 'يتحكّم في الاقتراحات المضمّنة.'), 'يتحكّم', 'الأوصاف: من أوّل السطر');
eq(marked(description, 'رحمن', 'الرحمٰن'), 'رحمٰن', 'الأوصاف: الألفُ الخنجريّة');

// ‏[T454] الهمزةُ ونقطتا التاء المربوطة. والحروفُ الستّةُ واحدًا واحدًا: كلٌّ في جدول الرقعة وفي صنفها، ولا شيءَ
// غيرُه في نصّ حالته يُدخله طريقَ التوحيد (لا حركةَ ولا تاءَ مربوطة)، فسقوطُه من أحدهما يُحمِّرها.
eq(marked(palette, 'اضافه', 'الإضافات: تثبيت إضافة من ملفّ'), 'إضافة', 'اللوحة: «اضافه» تجد «إضافة»');
eq(marked(palette, 'ادارة الاضافات', 'إدارة كلّ الإضافات'), 'إدارة |الإضافات', 'اللوحة: كلمتان بلا همزة');
eq(marked(description, 'إضافة', 'اضافه'), 'اضافه', 'الأوصاف: من يكتب الهمزةَ يجد ما كُتب بلاها');
for (const [typed, text] of [['امر', 'أمر'], ['اظهار', 'إظهار'], ['الان', 'الآن'], ['موشر', 'مؤشر'], ['نتايج', 'نتائج'], ['نافذه', 'نافذة']]) {
  eq(marked(description, typed, text), text, `الأوصاف: «${typed}»`);
}
// ‏[T894] «ى» و«ي» حرفٌ واحد، من الجهتين: تُكتب إحداهما مكان الأخرى في آخر الكلمة.
eq(marked(description, 'محتوي', 'عرض المحتوى'), 'محتوى', 'الأوصاف: «محتوي» تجد «محتوى»');
eq(marked(description, 'فى', 'بحث في'), 'في', 'الأوصاف: «فى» تجد «في»');
eq(marked(palette, 'اعلي', 'نقل إلى أعلى'), 'أعلى', 'اللوحة: «اعلي» تجد «أعلى»');
eq(marked(description, 'بدا', 'بدء'), null, 'الهمزةُ المفردةُ حرف');

console.log(failed ? `─── ${failed} سقطت ───` : '─── البحثُ يتجاهل التشكيلَ والهمزةَ ونقطتَي التاء المربوطة والياء: نجحت كلُّها ───');
process.exit(failed ? 1 : 0);
