// [T497 · T955] ‏Ctrl مع السهم (رقعة 077) والسهمُ وحدَه (رقعة 079) في السطر اليمينيّ — **تُشغَّل الأوامرُ من الشجرة المرقَّعة**، لا وصفٌ لها.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول إنّ المؤشّرَ يذهب إلى الجهة التي يسمّيها السهم، ولا إنّه لا يعلق بين سطرين. فهذا الاختبار:
//   ١. يطبّق الرقعتين على ملفّات الأوامر الثلاثة من لقطة L1 في مجلّدٍ مؤقّت.
//   ٢. يشغّلها ومعها خوارزميّةُ الكلمات وحركةُ الحرف من المنبع نفسِه؛ والبدائلُ لتسجيل الأوامر وللمحرّر ونموذج العرض.
//   ٣. يضغط الأمرَ مرّةً بعد مرّة، ويقابل كلَّ موقفٍ بجدول.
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
const PATCHES = ['077-word-move-rtl.patch', '079-arrow-latin-rtl.patch'].map(f => join(ROOT, 'patches', 'core', f));
const EDITOR = 'src/vs/editor';
const WORDS = `${EDITOR}/contrib/wordOperations/browser/wordOperations`;
const PARTS = `${EDITOR}/contrib/wordPartOperations/browser/wordPartOperations`;
const ARROWS = `${EDITOR}/common/cursor/cursorMoveCommands`;
// ملفّاتُ المنبع التي تجري كما هي، بلا رقعة.
const REAL = ['src/vs/base/common/strings', 'src/vs/base/common/charCode', 'src/vs/base/common/uint', `${EDITOR}/common/cursor/cursorWordOperations`,
  ...['cursor/cursorMoveOperations', 'cursor/cursorAtomicMoveOperations', 'core/cursorColumns', 'cursorCommon'].map(f => `${EDITOR}/common/${f}`),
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
  for (const f of [WORDS, PARTS, ARROWS, `${EDITOR}/contrib/wordOperations/test/browser/wordOperations.test`, `${EDITOR}/test/browser/controller/cursor.test`, ...REAL].map(f => `${f}.ts`)) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  for (const patch of PATCHES) { git('apply', patch); }
} catch (e) {
  die(`الرقعتان 077 و079 لا تنطبقان على لقطة L1: ${e.stderr || e.message}`);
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
};
const ANY = 'new Proxy(function () { }, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : k === "prototype" ? t.prototype : any, apply: () => any, construct: () => ({}) })';
let W, P, A, C, Position, Selection;
try {
  const real = new Set([WORDS, PARTS, ARROWS, ...REAL]);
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
  [W, P, A, C, { Position }, { Selection }] = await Promise.all([load(WORDS), load(PARTS), load(ARROWS), load(`${EDITOR}/common/cursorCommon`), load(`${EDITOR}/common/core/position`), load(`${EDITOR}/common/core/selection`)]);
} catch (e) {
  die(`تعذّر تشغيلُ أوامر الحركة (‏node ‏22.13 فما فوق): ${e.stack}`);
}

/** نموذجُ عرضٍ صفوفُه `rows`. و`indent`: مسافاتُ الإزاحة في أوّل صفٍّ ملتفّ، ولا يقف فيها المؤشّر. */
const view = (rows, indent = () => 0) => ({
  getLineCount: () => rows.length, getLineContent: n => rows[n - 1], getLineMinColumn: n => indent(n) + 1, getLineMaxColumn: n => rows[n - 1].length + 1,
  normalizePosition: p => p,
});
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
      ...view([...Array(wrapped).fill(''), ...lines]),
      coordinatesConverter: {
        convertModelPositionToViewPosition: p => new Position(p.lineNumber + wrapped, p.column),
        convertViewPositionToModelPosition: p => new Position(p.lineNumber - wrapped, p.column),
      },
      getTextDirection: n => isRtl(n - wrapped) ? RTL : 0,
      setCursorStates: (_source, _reason, states) => { this.selections = states.map(s => s.modelState.selection); },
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
eq(new Editor(MIXED).press(LEFT, 7), '1:5 1:11 2:9 2:7 2:3 2:11 3:6', 'لاتينيٌّ بين عربيّين: الأيسرُ يدخله من يمينه ويخرج من يساره، ولا يعلق');
eq(new Editor(MIXED).press(RIGHT, 7), '1:1 1:1 1:1 1:1 1:1 1:1 1:1', 'الأيمنُ من أوّل الملفّ لا يبرحه');
eq(new Editor(MIXED).press(RIGHT, 6, [3, 6]), '3:1 2:3 2:6 2:9 2:1 1:6', 'والأيمنُ يعود من الطريق نفسِه');
eq(new Editor(MIXED).press(LEFT, 1, [2, 1]), '2:9', 'من المسافة البادئة، وهي يمينَ النصّ: الأيسرُ إلى طرفه الأيمن');
eq(new Editor(MIXED).press(RIGHT, 1, [2, 1]), '1:6', 'ومنها الأيمنُ إلى السطر السابق');
eq(new Editor(MIXED).press(RIGHT, 1, [2, 11]), '2:3', 'من المسافة الأخيرة، وهي يسارَ النصّ: الأيمنُ إلى طرفه الأيسر');
eq(new Editor(MIXED).press(LEFT, 1, [2, 11]), '3:6', 'ومنها الأيسرُ إلى السطر التالي');

eq(new Editor(['قال hello world ثم']).press(LEFT, 4), '1:4 1:10 1:16 1:19', 'كلمتان لاتينيّتان في سطرٍ عربيّ: يتبع السطرَ كالسهم وحدَه');
eq(new Editor(['واحد', 'foo(bar);', 'اثنان']).press(LEFT, 5), '1:5 2:8 2:5 2:1 2:10', 'سطرُ شيفرةٍ بين عربيّين: الأيسرُ يدخله من يمينه');
eq(new Editor(['واحد', 'foo(bar);', 'اثنان']).press(RIGHT, 5, [3, 1]), '2:1 2:4 2:8 1:1 1:1', 'سطرُ شيفرةٍ بين عربيّين: والأيمنُ من يساره');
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

// ── السهمُ وحدَه (079) ──
/** يضغط السهمَ `times` مرّةً على صفوف العرض `rows`، ويردّ المواقفَ «صفّ:عمود». `from`: موقفٌ، أو تحديدٌ من أربعة أرقام. */
function arrow(rows, side, times, from = [1, 1], { select = false, isRtl = () => true, by = 1, indent } = {}) {
  const viewModel = { ...view(rows, indent), cursorConfig: { stickyTabStops: false }, getTextDirection: n => isRtl(n) ? RTL : 0 };
  const [line, column, endLine = line, endColumn = column] = from;
  let cursor = { viewState: new C.SingleCursorState(new Selection(line, column, line, column), 0, 0, new Position(endLine, endColumn), 0) };
  const { Direction, Unit } = A.CursorMove;
  return Array.from({ length: times }, () => {
    [cursor] = A.CursorMoveCommands.simpleMove(viewModel, [cursor], Direction[side], select, by, Unit.Character);
    const { selection: s, position: p } = cursor.viewState;
    return s.isEmpty() ? `${p.lineNumber}:${p.column}` : `[${s.selectionStartLineNumber}:${s.selectionStartColumn} ${p.lineNumber}:${p.column}]`;
  }).join(' ');
}
eq(arrow(['واحد'], 'Left', 2), '1:2 1:3', 'السهمُ وحدَه في سطرٍ عربيّ: كما في المنبع');
eq(arrow(['abc'], 'Right', 2, [1, 1], { isRtl: () => false }), '1:2 1:3', 'السهمُ وحدَه في سطرٍ يساريّ: كما في المنبع');
eq(arrow(['abc'], 'Left', 4, [1, 4]), '1:3 1:2 1:1 1:1', 'السهمُ وحدَه في سطرٍ لاتينيٍّ يمينيّ: الأيسرُ إلى يسار الشاشة، ويقف عنده');
eq(arrow(['abc'], 'Right', 4), '1:2 1:3 1:4 1:4', 'السهمُ وحدَه في سطرٍ لاتينيٍّ يمينيّ: الأيمنُ إلى يمينها، ويقف عنده');
const ROWS = ['اب', 'cd', 'هو'];
eq(arrow(ROWS, 'Left', 8), '1:2 1:3 2:3 2:2 2:1 3:1 3:2 3:3', 'السهمُ وحدَه بين عربيٍّ ولاتينيّ: يدخله من يمينه ويخرج من يساره');
eq(arrow(ROWS, 'Right', 8, [3, 3]), '3:2 3:1 2:1 2:2 2:3 1:3 1:2 1:1', 'السهمُ وحدَه: والأيمنُ يعود من الطريق نفسِه');
// موضعُ آخر النصّ قبل مسافةٍ يُرسم عند يساره، فيُزار بعد أوّله لا قبله. وكلُّ صفٍّ ملتفٍّ ينتهي بمسافة.
const SPACED = ['  abc ', 'de'];
eq(arrow(SPACED, 'Left', 10), '1:2 1:5 1:4 1:3 1:6 1:7 2:3 2:2 2:1 2:1', 'السهمُ وحدَه مع مسافتين حول النصّ: كلُّ موضعٍ مرّةً بترتيب رسمه');
eq(arrow(SPACED, 'Right', 10, [2, 1]), '2:2 2:3 1:7 1:6 1:3 1:4 1:5 1:2 1:1 1:1', 'السهمُ وحدَه مع مسافتين: والعودةُ عكسُها تمامًا');
eq(arrow(['اب', 'a𝐚 '], 'Left', 4, [1, 3]), '2:2 2:1 2:4 2:5', 'السهمُ وحدَه: آخرُ النصّ قبل مسافةٍ لا يقع في وسط حرفٍ من وحدتين');
eq(arrow(['abc'], 'Left', 1, [1, 2, 1, 4]), '1:2', 'السهمُ وحدَه يُنهي تحديدًا في صفٍّ لاتينيّ: الأيسرُ إلى يساره');
eq(arrow(['abc'], 'Right', 1, [1, 2, 1, 4]), '1:4', 'السهمُ وحدَه يُنهي تحديدًا في صفٍّ لاتينيّ: والأيمنُ إلى يمينه');
eq(arrow(['واحد'], 'Left', 1, [1, 2, 1, 4]), '1:4', 'السهمُ وحدَه يُنهي تحديدًا في سطرٍ عربيّ: كما في المنبع');
eq(arrow(['abc', 'def'], 'Left', 1, [1, 2, 2, 3]), '2:3', 'السهمُ وحدَه يُنهي تحديدًا في صفّين: الأيسرُ إلى آخره كسائر الأسطر اليمينيّة');
eq(arrow(['abc'], 'Left', 2, [1, 4], { select: true }), '[1:4 1:3] [1:4 1:2]', 'مع Shift: السهمُ وحدَه يحدّد إلى جهته');
eq(arrow(ROWS, 'Left', 2, [1, 3], { select: true }), '[1:3 2:3] [1:3 2:2]', 'مع Shift: ويبقى أوّلُ التحديد حين يدخل السطرَ اللاتينيّ');
eq(arrow(['abcdef'], 'Left', 1, [1, 6], { by: 3 }), '1:3', 'أمرُ cursorMove بثلاثة أحرف: يتبع الجهةَ نفسَها');
eq(arrow(ROWS, 'Left', 4, [1, 1], { by: 2 }), '1:3 2:3 2:1 3:1', 'أمرُ cursorMove بحرفين: يقف عند طرف النصّ حين يدخله');
eq(arrow(['  abc ', '  de', 'هو'], 'Left', 4, [1, 6], { indent: n => n === 2 ? 2 : 0 }), '1:7 2:5 2:4 2:3', 'صفٌّ ملتفٌّ مُزاح: يُدخَل من يمينه');
eq(arrow(['  abc ', '  de', 'هو'], 'Right', 3, [3, 1], { indent: n => n === 2 ? 2 : 0 }), '2:3 2:4 2:5', 'صفٌّ ملتفٌّ مُزاح: والأيمنُ يدخله من يساره');
// ما قبل أوّل حرفٍ وما بعد آخره يُرسم بترتيب السطر: العلاماتُ كالمسافات. والقوسُ المغلقُ حول حرفٍ من النصّ.
eq(arrow(['foo();', 'هو'], 'Left', 8, [1, 3]), '1:2 1:1 1:4 1:5 1:6 1:7 2:1 2:2', 'علاماتٌ بعد آخر حرف: تُزار بعد النصّ');
eq(arrow(['اب', '// hi'], 'Left', 7, [1, 3]), '2:1 2:2 2:3 2:6 2:5 2:4 2:4', 'علاماتٌ قبل أوّل حرف: تُزار قبل النصّ');
eq(arrow(['اب', 'f(1);'], 'Left', 7, [1, 3]), '2:4 2:3 2:2 2:1 2:5 2:6 2:6', 'قوسٌ مغلقٌ حول رقمٍ من النصّ، وما بعده ليس منه');
eq(arrow(['اب', 'f(a, [b])'], 'Left', 2, [1, 3]), '2:10 2:9', 'أقواسٌ متداخلة: كلُّها من النصّ');
eq(arrow(['اب', 'a) b)'], 'Left', 2, [1, 3]), '2:4 2:3', 'قوسٌ مغلقٌ بلا فاتح: ليس من النصّ');
{
  // بحثٌ في كلّ الأقواس المفتوحة عند كلّ مغلقٍ يأخذ هنا سبعَ ثوانٍ، والمحرّرُ جامد.
  const start = performance.now(), got = arrow([`a${'('.repeat(10000)}${']'.repeat(10000)}`], 'Left', 1);
  const took = performance.now() - start;
  ok(got === '1:2' && took < 1500, `سطرٌ طويلٌ من أقواسٍ لا تتطابق لا يُجمّد المحرّر: ${got}، ${took < 1500 ? 'في أقلَّ من ثانيةٍ ونصف' : `في ${Math.round(took)} مث`}`);
}
{
  // حدودُ السطر تُحسب مرّةً في الأمر الواحد لا مرّةً لكلّ مؤشّر [T1057]: كان هذا يأخذ نحوَ سبع ثوانٍ لكلّ أمر.
  const line = 'ab(c) '.repeat(2000), columns = Array.from({ length: 4000 }, (_, i) => i + 2);
  const quick = (what, run) => {
    const start = performance.now(), got = run(), took = performance.now() - start;
    ok(got === '1:1' && took < 1500, `${what} بأربعة آلاف مؤشّرٍ في سطرٍ طويلٍ لا يُجمّد المحرّر: ${got}، ${took < 1500 ? 'في أقلَّ من ثانيةٍ ونصف' : `في ${Math.round(took)} مث`}`);
  };
  quick('السهمُ وحدَه', () => {
    const viewModel = { ...view([line]), cursorConfig: { stickyTabStops: false }, getTextDirection: () => RTL };
    const cursors = columns.map(c => ({ viewState: new C.SingleCursorState(new Selection(1, c, 1, c), 0, 0, new Position(1, c), 0) }));
    const { position } = A.CursorMoveCommands.simpleMove(viewModel, cursors, A.CursorMove.Direction.Left, false, 1, A.CursorMove.Unit.Character)[0].viewState;
    return `${position.lineNumber}:${position.column}`;
  });
  quick('‏Ctrl مع السهم', () => {
    const editor = new Editor([line]); editor.selections = columns.map(c => new Selection(1, c, 1, c));
    return editor.press(LEFT, 1).split('+')[0];
  });
}
eq(arrow(['اب', 'w: 5%;'], 'Left', 2, [1, 3]), '2:5 2:4', 'علامةُ النسبة بعد الرقم من النصّ');
eq(arrow(['اب', ' ab;', 'cd'], 'Left', 11), '1:2 1:3 2:1 2:3 2:2 2:4 2:5 3:3 3:2 3:1 3:1', 'جدولُ اختبار المنبع (cursor.test.ts) يسارًا');
eq(arrow(['اب', ' ab;', 'cd'], 'Right', 11, [3, 1]), '3:2 3:3 2:5 2:4 2:2 2:3 2:1 1:3 1:2 1:1 1:1', 'جدولُ اختبار المنبع (cursor.test.ts) يمينًا');
eq(arrow(['اب', '1.5'], 'Left', 5, [1, 3]), '2:4 2:3 2:2 2:1 2:1', 'عددٌ وحدَه: يُرسم من اليسار، فكالنصّ اللاتينيّ');
eq(arrow(['اب', '12 34'], 'Left', 2, [1, 3]), '2:1 2:2', 'عددان: كما في المنبع');
{
  const at = (line, column) => ({ viewState: new C.SingleCursorState(new Selection(line, column, line, column), 0, 0, new Position(line, column), 0) });
  const viewModel = { ...view(ROWS), cursorConfig: { stickyTabStops: false }, getTextDirection: () => RTL };
  const got = A.CursorMoveCommands.simpleMove(viewModel, [at(1, 1), at(2, 3)], A.CursorMove.Direction.Left, false, 1, A.CursorMove.Unit.Character);
  eq(got.map(s => `${s.viewState.position.lineNumber}:${s.viewState.position.column}`).join('+'), '1:2+2:2', 'السهمُ وحدَه بمؤشّرين: كلٌّ بحكم صفّه');
}

console.log(failed ? `─── ${failed} سقطت ───` : '─── ‏Ctrl مع السهم والسهمُ وحدَه يتبعان الشاشة: نجحت كلُّها ───');
process.exit(failed ? 1 : 0);
