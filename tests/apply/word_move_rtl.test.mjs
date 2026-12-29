// [T497] ‏Ctrl مع السهم في السطر اليمينيّ (رقعة 077) — **تُشغَّل الأوامرُ من الشجرة المرقَّعة**، لا وصفٌ لها.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول إنّ المؤشّرَ يذهب إلى الجهة التي يسمّيها السهم، ولا إنّه لا يعلق بين سطرين. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على ملفّي الأوامر من لقطة L1 في مجلّدٍ مؤقّت.
//   ٢. يشغّلهما ومعهما خوارزميّةُ الكلمات من المنبع نفسِه؛ والبدائلُ لتسجيل الأوامر وحدَه.
//   ٣. يضغط الأمرَ مرّةً بعد مرّةٍ على محرّرٍ وهميّ، ويقابل كلَّ موقفٍ بجدول.
//
// الاستعمال (‏node ‏22.13 فما فوق): node --no-warnings tests/apply/word_move_rtl.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const SNAPSHOT = join(ROOT, 'tests', 'apply', 'snapshot');
const PATCH = join(ROOT, 'patches', 'core', '077-word-move-rtl.patch');
const EDITOR = 'src/vs/editor';
const WORDS = `${EDITOR}/contrib/wordOperations/browser/wordOperations`;
const PARTS = `${EDITOR}/contrib/wordPartOperations/browser/wordPartOperations`;
// ملفّاتُ المنبع التي تجري كما هي، بلا رقعة.
const REAL = ['src/vs/base/common/strings', 'src/vs/base/common/charCode', 'src/vs/base/common/uint', `${EDITOR}/common/cursor/cursorWordOperations`,
  ...['characterClassifier', 'position', 'range', 'selection', 'wordCharacterClassifier'].map(f => `${EDITOR}/common/core/${f}`)];

let failed = 0;
function ok(cond, what) {
  if (cond) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-word-move-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
try {
  git('init', '-q');
  for (const f of [WORDS, PARTS, `${EDITOR}/contrib/wordOperations/test/browser/wordOperations.test`, ...REAL].map(f => `${f}.ts`)) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  git('apply', PATCH);
} catch (e) {
  die(`رقعةُ 077 لا تنطبق على لقطة L1: ${e.stderr || e.message}`);
}

// بديلٌ لكلّ ملفٍّ لا نشغّله: ما يُطلَب منه بالاسم موجودٌ ولا يفعل شيئًا.
const RTL = 1;
const stub = {
  TextDirection: '{ LTR: 0, RTL: 1 }',
  EditorOption: '{ wordSeparators: "wordSeparators", wordSegmenterLocales: "wordSegmenterLocales" }',
  EditorOptions: '{ wordSeparators: { defaultValue: "." } }',
  EditorCommand: 'class { constructor(o) { this.id = o.id; } }',
  EditorAction: 'class { constructor(o) { this.id = o.id; } }',
  LRUCache: 'class extends Map { constructor() { super(); } }',
  CursorState: '{ fromModelSelection: s => s }',
};
const ANY = 'new Proxy(function () { }, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : k === "prototype" ? t.prototype : any, apply: () => any, construct: () => ({}) })';
let W, P, Position, Selection;
try {
  const real = new Set([WORDS, PARTS, ...REAL]);
  writeFileSync(join(dir, 'package.json'), '{"type":"module"}');
  for (const f of real) {
    // ‏transform لا strip: في المنبع `const enum`، ولا يكفي معه نزعُ الأنواع.
    const js = stripTypeScriptTypes(readFileSync(join(dir, `${f}.ts`), 'utf8'), { mode: 'transform' })
      .replace(/^import (?:\* as (\w+)|\{([^}]*)\}) from '(\.[^']+)\.js';$/gm, (line, all, names, from) => {
        const target = join(dirname(f), from).replace(/\\/g, '/');
        if (real.has(target) && all) { return line; }
        // الأنواعُ (‏IPosition وأخواتُه) مستوردةٌ بلا `type`، ولا وجودَ لها بعد نزع الأنواع.
        const isValue = n => new RegExp(`^export (?:abstract class|class|(?:const )?enum|const|function) ${n}\\b`, 'm').test(readFileSync(join(dir, `${target}.ts`), 'utf8'));
        if (real.has(target)) { return `import { ${names.split(',').map(n => n.trim()).filter(isValue).join(', ')} } from '${from}.js';`; }
        return all ? `const ${all} = any;` : names.split(',').map(n => n.trim()).filter(Boolean).map(n => `const ${n} = ${stub[n] ?? 'any'};`).join(' ');
      });
    writeFileSync(join(dir, `${f}.js`), `const any = ${ANY};\n${js}`);
  }
  const load = f => import(pathToFileURL(join(dir, `${f}.js`)).href);
  [W, P, { Position }, { Selection }] = await Promise.all([load(WORDS), load(PARTS), load(`${EDITOR}/common/core/position`), load(`${EDITOR}/common/core/selection`)]);
} catch (e) {
  die(`تعذّر تشغيلُ أوامر الكلمات (‏node ‏22.13 فما فوق): ${e.stack}`);
}

/** محرّرٌ أسطرُه `lines`، والاتّجاهُ لكلّ سطر. `wrapped`: كم سطرَ عرضٍ قبل كلّ سطر (الالتفاف). */
class Editor {
  constructor(lines, isRtl = () => true, wrapped = 0) {
    this.selections = [new Selection(1, 1, 1, 1)];
    const at = n => lines[n - 1];
    this.model = {
      getLineCount: () => lines.length, getLineContent: at, getLineMaxColumn: n => at(n).length + 1,
      // كالمنبع: المسافةُ والجدولةُ وحدَهما، و0 لسطرٍ ليس فيه غيرُهما.
      getLineFirstNonWhitespaceColumn: n => at(n).search(/[^ \t]/) + 1, getLineLastNonWhitespaceColumn: n => at(n).search(/[^ \t][ \t]*$/) + 1 && at(n).search(/[^ \t][ \t]*$/) + 2,
      pushStackElement() { },
    };
    this.viewModel = {
      coordinatesConverter: { convertModelPositionToViewPosition: p => new Position(p.lineNumber + wrapped, p.column) },
      getTextDirection: n => isRtl(n - wrapped) ? RTL : 0,
      setCursorStates: (_source, _reason, states) => { this.selections = states; },
    };
  }
  hasModel() { return true; }
  getModel() { return this.model; }
  _getViewModel() { return this.viewModel; }
  getOption(id) { return id === 'wordSeparators' ? '.,()-' : []; }
  getSelections() { return this.selections; }
  revealPosition() { }
  /** يضغط الأمرَ `times` مرّة، ويردّ المواقفَ «سطر:عمود». */
  press(Command, times, from) {
    if (from) { this.selections = [new Selection(...from, ...from)]; }
    const command = new Command();
    return Array.from({ length: times }, () => {
      command.runEditorCommand(null, this, null);
      return this.selections.map(s => `${s.positionLineNumber}:${s.positionColumn}`).join('+');
    }).join(' ');
  }
}
function eq(got, want, what) { ok(got === want, `${what}: ${got}` + (got === want ? '' : ` لا ${want}`)); }
const LEFT = W.CursorWordLeft, RIGHT = W.CursorWordEndRight; // أمرا Ctrl مع السهمين

const ARABIC = ['واحد اثنان ثلاثة'];
eq(new Editor(ARABIC).press(LEFT, 4), '1:5 1:11 1:17 1:17', 'سطرٌ عربيّ: الأيسرُ يتقدّم مع القراءة، ويقف آخرَ الملفّ');
eq(new Editor(ARABIC).press(RIGHT, 4, [1, 17]), '1:12 1:6 1:1 1:1', 'سطرٌ عربيّ: الأيمنُ يعود إلى أوّله');
eq(new Editor(ARABIC, n => n === 1, 7).press(LEFT, 1), '1:5', 'اتّجاهُ السطر يُسأل عنه بسطر العرض، لا بسطر الملفّ');

eq(new Editor(['one two'], () => false).press(RIGHT, 2), '1:4 1:8', 'سطرٌ يساريّ: الأيمنُ كما في المنبع');
eq(new Editor(['one two'], () => false).press(LEFT, 2, [1, 8]), '1:5 1:1', 'سطرٌ يساريّ: الأيسرُ كما في المنبع');
eq(new Editor(ARABIC, () => false).press(RIGHT, 1), '1:5', 'عربيٌّ في سطرٍ يساريّ: كما في المنبع، وكالسهم وحدَه');

const LATIN = ['one two three'];
eq(new Editor(LATIN).press(LEFT, 1, [1, 8]), '1:5', 'لاتينيٌّ في ملفٍّ يمينيّ: الأيسرُ إلى يسار الشاشة');
eq(new Editor(LATIN).press(RIGHT, 1, [1, 8]), '1:14', 'لاتينيٌّ في ملفٍّ يمينيّ: الأيمنُ إلى يمينها');
eq(new Editor(LATIN).press(LEFT, 2, [1, 4]), '1:1 1:1', 'لاتينيٌّ وحدَه: يقف عند طرفه الأيسر، ولا يقفز إلى الآخر');
eq(new Editor(LATIN).press(RIGHT, 2, [1, 8]), '1:14 1:14', 'لاتينيٌّ وحدَه: ويقف عند الأيمن');

const MIXED = ['واحد اثنان', '  one two ', 'ثلاثة'];
eq(new Editor(MIXED).press(LEFT, 7), '1:5 1:11 2:10 2:7 2:3 3:6 3:6', 'لاتينيٌّ بين عربيّين: الأيسرُ يدخله من يمينه ويخرج من يساره، ولا يعلق');
eq(new Editor(MIXED).press(RIGHT, 7), '1:1 1:1 1:1 1:1 1:1 1:1 1:1', 'الأيمنُ من أوّل الملفّ لا يبرحه');
eq(new Editor(MIXED).press(RIGHT, 6, [3, 6]), '3:1 2:3 2:6 2:10 1:6 1:1', 'والأيمنُ يعود من الطريق نفسِه');
eq(new Editor(MIXED).press(LEFT, 1, [2, 1]), '2:10', 'من المسافة البادئة، وهي يمينَ النصّ: الأيسرُ إلى طرفه الأيمن');
eq(new Editor(MIXED).press(RIGHT, 1, [2, 1]), '1:6', 'ومنها الأيمنُ إلى السطر السابق');
eq(new Editor(MIXED).press(RIGHT, 1, [2, 11]), '2:3', 'من المسافة الأخيرة، وهي يسارَ النصّ: الأيمنُ إلى طرفه الأيسر');
eq(new Editor(MIXED).press(LEFT, 1, [2, 11]), '3:6', 'ومنها الأيسرُ إلى السطر التالي');

eq(new Editor(['قال hello world ثم']).press(LEFT, 4), '1:4 1:10 1:16 1:19', 'كلمتان لاتينيّتان في سطرٍ عربيّ: يتبع السطرَ كالسهم وحدَه');
eq(new Editor(['123 456']).press(LEFT, 2), '1:4 1:8', 'أرقامٌ وحدَها: تُرسم من اليمين، فكالعربيّ');
eq(new Editor(['', 'واحد']).press(LEFT, 1), '2:5', 'سطرٌ فارغ: الأيسرُ إلى التالي');
eq(new Editor(['واحد', '   ', 'اثنان']).press(LEFT, 3), '1:5 2:4 3:6', 'سطرُ مسافاتٍ بين عربيّين: لا يعلق فيه');

const selected = new Editor(ARABIC); selected.press(W.CursorWordLeftSelect, 2);
ok(selected.selections[0].selectionStartColumn === 1 && selected.selections[0].positionColumn === 11, 'مع Shift: يبقى أوّلُ التحديد ويتبع آخرُه السهم');
const many = new Editor(['واحد اثنان', 'ثلاثة أربعة']); many.selections = [new Selection(1, 1, 1, 1), new Selection(2, 1, 2, 1)];
eq(many.press(LEFT, 1), '1:5+2:6', 'مؤشّران: كلٌّ في سطره');
const both = new Editor(['واحد اثنان', 'one two']); both.selections = [new Selection(1, 1, 1, 1), new Selection(2, 8, 2, 8)];
eq(both.press(LEFT, 1), '1:5+2:5', 'مؤشّران في عربيٍّ ولاتينيّ: كلٌّ يسارًا بحكم سطره');

for (const [name, back, want] of [['CursorWordStartLeft', 'CursorWordStartRight', '1:6 1:12'], ['CursorWordEndLeft', 'CursorWordEndRight', '1:5 1:11'], ['CursorWordAccessibilityLeft', 'CursorWordAccessibilityRight', '1:6 1:12']]) {
  eq(new Editor(ARABIC).press(W[name], 2), want, `${name}: يتقدّم في السطر العربيّ`);
  eq(new Editor(ARABIC).press(W[back], 3, [1, 17]).split(' ').at(-1), '1:1', `${back}: يعود إلى أوّله`);
}
eq(new Editor(['قال-نعم ثم']).press(W.CursorWordAccessibilityLeft, 1), '1:9', 'أمرُ قارئ الشاشة يحتفظ بفواصله هو');
eq(new Editor(['حرف_name نص']).press(P.CursorWordPartLeft, 1), '1:4', 'جزءُ الكلمة: الأيسرُ يتقدّم');
eq(new Editor(['حرف_name نص']).press(P.CursorWordPartRight, 1, [1, 6]), '1:5', 'جزءُ الكلمة: الأيمنُ يعود');

console.log(failed ? `─── ${failed} سقطت ───` : '─── ‏Ctrl مع السهم يتبع الشاشة: نجحت كلُّها ───');
process.exit(failed ? 1 : 0);
