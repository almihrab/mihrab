// [T465] ترتيبُ مجلّدات المسار في رقعة 061 — **تُشغَّل الدالّةُ من الشجرة المرقَّعة**، ويُقابَل ناتجُها بجدول.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول أين تقع العلامات، ولا إنّ الجملةَ العربيّةَ ذاتَ الشرطة تبقى كما هي. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على ملفّاتها من لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل `toDisplayPath` بـnode، ومعها `containsRTL` من المنبع نفسِه.
//   ٣. يقرأ المواضعَ التي تعرض المسار: كلٌّ منها ينادي الدالّة.
//
// الاستعمال: node --experimental-strip-types tests/apply/display_path.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCH = join(ROOT, 'patches', 'core', '061-display-path-order.patch');
const SNAPSHOT = join(ROOT, 'tests', 'apply', 'snapshot');
const LABELS = 'src/vs/base/common/labels.ts';
const STRINGS = 'src/vs/base/common/strings.ts';
const ICON_LABEL = 'src/vs/base/browser/ui/iconLabel/iconLabel.ts';
const PICKER = 'src/vs/platform/quickinput/browser/quickInputList.ts';
const MENU = 'src/vs/workbench/browser/parts/titlebar/menubarControl.ts';
const WELCOME = 'src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts';
const UNIT = 'src/vs/base/test/common/labels.test.ts';

let failed = 0;
function ok(cond, what) {
  if (cond) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-display-path-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
try {
  git('init', '-q');
  for (const f of [LABELS, ICON_LABEL, PICKER, MENU, WELCOME, UNIT]) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  git('apply', PATCH);
} catch (e) {
  die(`رقعةُ 061 لا تنطبق على لقطة L1: ${e.stderr || e.message}`);
}
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');
// دالّةٌ من أوّل اسمها إلى القوس الذي يغلقها في أوّل السطر.
function cut(source, from, name) {
  const start = source.indexOf(from), body = source.indexOf(`export function ${name}(`), end = source.indexOf('\n}\n', body);
  if (start < 0 || body < 0 || end < 0) die(`لا دالّةَ ${name} في المنبع`);
  return source.slice(start, end + 3);
}

let toDisplayPath;
try {
  const strings = readFileSync(join(SNAPSHOT, STRINGS), 'utf8').replace(/\r\n/g, '\n');
  const file = join(dir, 'display.ts');
  writeFileSync(join(dir, 'package.json'), '{"type":"module"}');
  writeFileSync(file, cut(strings, 'let CONTAINS_RTL', 'containsRTL') + cut(read(LABELS), 'export function toDisplayPath(', 'toDisplayPath'));
  ({ toDisplayPath } = await import(pathToFileURL(file).href));
} catch (e) {
  die(`تعذّر تشغيلُ toDisplayPath (‏node ‏24، أو 22 بـ‎--experimental-strip-types‎): ${e.message}`);
}

// العلامةُ مكتوبةً «|» ليُقرأ الجدول.
const show = s => s.replaceAll('\u200e', '|');
function eq(got, want, what) { ok(show(got) === want, `${what}: ${show(got)}${show(got) === want ? '' : ` لا ${want}`}`); }

eq(toDisplayPath('C:\\Users\\u\\مشاريع\\محراب\\رسالة.txt'), '|C:\\|Users\\|u\\|مشاريع\\|محراب\\|رسالة.txt', 'ويندوز: علامةٌ بعد كلّ فاصل');
eq(toDisplayPath('/home/u/مشاريع/محراب'), '|/|home/|u/|مشاريع/|محراب', 'لينكس وماك');
eq(toDisplayPath('~/مشاريع/رسالة.txt'), '|~/|مشاريع/|رسالة.txt', 'مجلّدُ المستخدم: يبدأ من اليسار وأوّلُ حرفٍ فيه عربيّ');
eq(toDisplayPath('\\\\خادم\\مشاريع'), '|\\|\\|خادم\\|مشاريع', 'مجلّدٌ على الشبكة');
eq(toDisplayPath('C:\\Users\\u\\a.txt'), 'C:\\Users\\u\\a.txt', 'مسارٌ لاتينيٌّ كما هو');
eq(toDisplayPath('c:\\مشاريع\\محراب'), '|c:\\|مشاريع\\|محراب', 'حرفُ القرص صغيرًا');
eq(toDisplayPath('~5 دقائق'), '~5 دقائق', 'نصٌّ يبدأ بعلامة ~ وليس مسارًا');
eq(toDisplayPath('قراءة/كتابة'), 'قراءة/كتابة', 'جملةٌ فيها شرطةٌ كما هي');
eq(toDisplayPath('src/مشاريع/محراب'), 'src/مشاريع/محراب', 'المسارُ النسبيُّ خارج الرقعة');
eq(toDisplayPath(''), '', 'الفارغُ فارغ');

const path = '/u/أ/ب', marks = [{ start: 0, end: 0 }, { start: 1, end: 2 }, { start: 3, end: 6 }];
const shown = toDisplayPath(path, marks);
ok(marks.slice(1).map(m => shown.slice(m.start, m.end).replaceAll('\u200e', '')).join(' ') === 'u أ/ب' && marks[0].start === marks[0].end,
  'تظليلُ نتيجة البحث على الحروف نفسِها');
const plain = [{ start: 1, end: 2 }];
toDisplayPath('/u/a', plain);
ok(plain[0].start === 1 && plain[0].end === 2, 'ولا ينزاح في مسارٍ بلا علامات');

// المواضعُ التي تعرض المسار. والنصُّ الذي يُبحث فيه ويُفتح به بلا علامات.
const USES = [
  [MENU, 'label: unmnemonicLabel(toDisplayPath(truncateMiddle(label, MenubarControl.MAX_MENU_RECENT_LABEL_LENGTH)))', 'قائمةُ «فتح العناصر الأخيرة»'],
  [WELCOME, 'span.innerText = toDisplayPath(parentPath);\n\t\t\tspan.title = toDisplayPath(fullPath);', 'المسارُ في صفحة الترحيب وتلميحُه'],
  [WELCOME, 'link.title = toDisplayPath(fullPath);', 'تلميحُ الاسم في صفحة الترحيب'],
  [ICON_LABEL, 'const descriptionMatches = options?.descriptionMatches?.map(match => ({ ...match }));\n\t\t\t\tdescriptionNode.set(toDisplayPath(description || \'\', descriptionMatches), descriptionMatches,', 'المسارُ بجانب الاسم في لوحة «المزيد»، والتظليلُ على نسخة'],
  [PICKER, "value: escape(toDisplayPath(element.saneDescription)),\n\t\t\t\t\tsupportThemeIcons: true\n\t\t\t\t},\n\t\t\t\tmarkdownNotSupportedFallback: toDisplayPath(element.saneDescription)\n", 'تلميحُ المسار في لوحة «المزيد»، في الصفّ والفاصل', 2],
  [ICON_LABEL, ": toDisplayPath(description || '');", 'والوصفُ بلا تظليل'],
];
for (const [file, line, what, times = 1] of USES) {
  const s = read(file);
  ok(s.split(line).length === times + 1 && /import \{[^}]*\btoDisplayPath\b[^}]*\} from '[^']*\/common\/labels\.js';/.test(s), `يعرض المسارَ مرتّبًا: ${what}`);
}

console.log(failed ? `─── ${failed} سقطت ───` : '─── ترتيبُ المسار: نجحت كلُّها ───');
process.exit(failed ? 1 : 0);
