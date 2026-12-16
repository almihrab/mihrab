// [RTL-8] تسميةُ الاختصار في رقعة 039 — **تُشغَّل الدالّةُ من الشجرة المرقَّعة**، ويُقابَل ناتجُها بجدول.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول إنّ «⇧⌘X» تخرج معزولة، ولا إنّ غيرَ تسمية الواجهة لم يتغيّر. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على ملفّاتها من لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل keybindingLabels.ts بـnode (‏24 ينزع الأنواع؛ و22 بعلامة ‎--experimental-strip-types‎)، ووارداتُه الثلاث
//      بدائلُ صغيرة: نوعٌ، وأرقامُ الأنظمة (تُقابَل بالمنبع)، و‏localize تعيد النصَّ الإنجليزيّ.
//   ٣. يقرأ المواضعَ الثلاثة التي تقارن التسميةَ بنصٍّ آخر: كلٌّ منها ينزع العزلَ قبل المقارنة.
//
// الاستعمال: node --experimental-strip-types tests/apply/keybinding_labels.test.mjs

import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCH = join(ROOT, 'patches', 'core', '039-keybinding-label-isolate.patch');
const SNAPSHOT = join(ROOT, 'tests', 'apply', 'snapshot');
const LABELS = 'src/vs/base/common/keybindingLabels.ts';
const PLATFORM = 'src/vs/base/common/platform.ts';
const MODEL = 'src/vs/workbench/services/preferences/browser/keybindingsEditorModel.ts';
const CONTRIBUTION = 'src/vs/workbench/contrib/preferences/browser/keybindingsEditorContribution.ts';
const COMMANDS = 'src/vs/workbench/contrib/preferences/browser/preferencesActions.ts';
const SCREENCAST = 'src/vs/workbench/browser/actions/developerActions.ts';

let failed = 0;
function ok(cond, what) {
  if (cond) { console.log(`  ✅ ${what}`); } else { failed++; console.log(`  ❌ ${what}`); }
}
function die(what) {
  console.log(`  ❌ ${what}`);
  process.exit(1);
}

const dir = mkdtempSync(join(tmpdir(), 'mihrab-kb-labels-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
try {
  git('init', '-q');
  for (const f of [LABELS, MODEL, CONTRIBUTION, COMMANDS, SCREENCAST]) {
    mkdirSync(join(dir, dirname(f)), { recursive: true });
    copyFileSync(join(SNAPSHOT, f), join(dir, f));
  }
  git('apply', PATCH);
} catch (e) {
  die(`رقعةُ 039 لا تنطبق على لقطة L1: ${e.stderr || e.message}`);
}
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

// أرقامُ الأنظمة مفاتيحُ جدول التسميات: لو غيّرها المنبعُ لقِسنا لينكس باسم ماك.
const OS = { Windows: 1, Macintosh: 2, Linux: 3 };
const platform = readFileSync(join(SNAPSHOT, PLATFORM), 'utf8');
for (const [name, value] of Object.entries(OS)) {
  ok(new RegExp(`const enum OperatingSystem \\{[^}]*\\b${name} = ${value}\\b`).test(platform), `المنبع: OperatingSystem.${name} = ${value}`);
}

let labels;
try {
  writeFileSync(join(dir, 'package.json'), '{"type":"module"}');
  writeFileSync(join(dir, 'src/vs/base/common/keybindings.js'), 'export class Modifiers { }\n');
  writeFileSync(join(dir, 'src/vs/base/common/platform.js'), `export const OperatingSystem = ${JSON.stringify(OS)};\n`);
  writeFileSync(join(dir, 'src/vs/nls.js'), 'export const localize = (_key, text) => text;\n');
  labels = await import(pathToFileURL(join(dir, LABELS)).href);
} catch (e) {
  die(`تعذّر تشغيلُ ${LABELS} (‏node ‏24، أو 22 بـ‎--experimental-strip-types‎): ${e.message}`);
}

const LRI = '\u2066', PDI = '\u2069';
const show = s => s === null ? 'null' : `«${s.replace(LRI, '<LRI>').replace(PDI, '<PDI>')}»`;
const chord = (mods, key) => ({ ctrlKey: mods.includes('c'), shiftKey: mods.includes('s'), altKey: mods.includes('a'), metaKey: mods.includes('m'), key });
const label = (provider, os, ...chords) => labels[provider].toLabel(os, chords, c => c.key);
function eq(got, want, what) { ok(got === want, `${what}: ${show(got)}${got === want ? '' : ` لا ${show(want)}`}`); }

const ui = (os, ...chords) => label('UILabelProvider', os, ...chords);
eq(ui(OS.Macintosh, chord('sm', 'X')), `${LRI}⇧⌘X${PDI}`, 'ماك: الرموزُ معزولة');
eq(ui(OS.Windows, chord('cs', 'X')), `${LRI}Ctrl+Shift+X${PDI}`, 'ويندوز');
eq(ui(OS.Linux, chord('ca', '-')), `${LRI}Ctrl+Alt+-${PDI}`, 'لينكس: آخرُه رمز');
eq(ui(OS.Windows, chord('c', 'ش')), `${LRI}Ctrl+ش${PDI}`, 'مفتاحٌ عربيّ: من اليسار لا من أوّل حرف');
eq(ui(OS.Windows, chord('', 'ش')), `${LRI}ش${PDI}`, 'مفتاحٌ عربيٌّ وحدَه');
eq(ui(OS.Macintosh, chord('m', 'K'), chord('m', 'S')), `${LRI}⌘K ⌘S${PDI}`, 'ضغطتان: عزلٌ واحدٌ حولهما');
eq(ui(OS.Windows, chord('', 'F5')), 'F5', 'مفتاحٌ لاتينيٌّ وحدَه كما هو');
eq(ui(OS.Windows, chord('', 'Tab')), 'Tab', 'وTab كذلك (يقارنه المنبعُ بنصّه)');
eq(ui(OS.Windows, chord('', '-')), `${LRI}-${PDI}`, 'رمزٌ وحدَه');
eq(ui(OS.Windows, chord('c', null)), null, 'ما لا يُصاغ يبقى null');
eq(ui(OS.Windows), null, 'بلا ضغطات: null');
eq(ui(OS.Windows, chord('', '')), '', 'تسميةٌ فارغةٌ تبقى فارغة');
eq(labels.UILabelProvider.modifierLabels[OS.Macintosh].metaKey, '⌘', 'أسماءُ المفاتيح بلا عزل (لوحُ الاختصار يرسم كلَّ مفتاحٍ وحدَه)');

// الدوالُّ الأخرى كما هي: ما يُكتب في ملفٍّ أو يُرسَل إلى النظام بلا محرفٍ خفيّ.
eq(label('UserSettingsLabelProvider', OS.Macintosh, chord('sm', 'x')), 'shift+cmd+x', 'نصُّ keybindings.json');
eq(label('ElectronAcceleratorLabelProvider', OS.Macintosh, chord('sm', 'X')), 'Shift+Cmd+X', 'مسرِّعُ قوائم النظام');
eq(label('AriaLabelProvider', OS.Windows, chord('cs', 'X')), 'Control+Shift+X', 'الأسماءُ الطويلةُ لقارئ الشاشة');

eq(labels.stripKeybindingLabelIsolates(ui(OS.Macintosh, chord('sm', 'X'))), '⇧⌘X', 'النزعُ يعيد النصَّ كما كان');

// المواضعُ التي تقارن التسميةَ بنصٍّ آخر: كلٌّ بسطره، ولا مقارنةَ بلا نزع.
const COMPARES = [
  [MODEL, '(label && strings.compareIgnoreCase(stripKeybindingLabelIsolates(searchValue), stripKeybindingLabelIsolates(label)) === 0)', 'البحثُ في محرّر الاختصارات بنصّ التسمية'],
  [CONTRIBUTION, 'value.value.toLowerCase() === stripKeybindingLabelIsolates(uiLabel).toLowerCase()', 'تنبيهُ keybindings.json حين تختلف التسمية'],
  [SCREENCAST, ".filter(k => stripKeybindingLabelIsolates(k.getLabel() ?? '').endsWith(stripKeybindingLabelIsolates(keyLabel ?? '')));", 'وضعُ عرض المفاتيح: الضغطةُ الأخيرةُ من اختصارٍ بضغطتين'],
];
for (const [file, line, what] of COMPARES) {
  const s = read(file);
  ok(s.split(line).length === 2 && /import \{[^}]*\bstripKeybindingLabelIsolates\b[^}]*\} from '[^']*\/base\/common\/keybindingLabels\.js';/.test(s), `ينزع العزلَ قبل المقارنة: ${what}`);
}

ok(read(COMMANDS).split("keybinding: stripKeybindingLabelIsolates(keybinding?.getLabel() ?? 'Not set')").length === 3 && !/keybinding: keybinding\?\.getLabel/.test(read(COMMANDS)), 'ما يُسلَّم للامتدادات (‏_getAllCommands) بلا عزل');

console.log(failed ? `─── ${failed} سقطت ───` : '─── تسميةُ الاختصار: نجحت كلُّها ───');
process.exit(failed ? 1 : 0);
