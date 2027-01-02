// [T1208] ‏Enter من لوحة مفاتيح الشاشة في كروم أندرويد يصل بلا ‏`code`: الدالّةُ من الملفّ بعد الرقعة 098، لا نسخةٌ منها.
//
// الاستعمال: node --no-warnings tests/apply/enter_without_code.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FILE = 'src/vs/workbench/services/keybinding/common/macLinuxKeyboardMapper.ts';
const dir = mkdtempSync(join(tmpdir(), 'mihrab-enter-'));
after(() => rmSync(dir, { recursive: true, force: true }));
mkdirSync(join(dir, dirname(FILE)), { recursive: true });
cpSync(join(HERE, 'snapshot', FILE), join(dir, FILE));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
git('apply', join(ROOT, 'patches', 'core', '098-enter-without-code.patch'));
const source = readFileSync(join(dir, FILE), 'utf8').replaceAll('\r\n', '\n');

const from = source.indexOf('\tpublic resolveKeyboardEvent('), to = source.indexOf('\n\t}\n', from);
assert.ok(from >= 0 && to > from, 'لا resolveKeyboardEvent في الملفّ');
/** مفاتيحُ المنبع بأسمائها. واسمٌ غائبٌ خطأٌ لا ‏undefined يساوي مثلَه. */
const names = (...all) => new Proxy(Object.fromEntries(all.map((n, i) => [n, i])), { get: (o, n) => { if (typeof n === 'string' && !(n in o)) throw new Error(`مفتاحٌ لا يعرفه الاختبار: ${n}`); return o[n]; } });
const NUMPAD = ['Numpad0', 'Numpad1', 'Numpad2', 'Numpad3', 'Numpad4', 'Numpad5', 'Numpad6', 'Numpad7', 'Numpad8', 'Numpad9', 'NumpadDecimal'];
const SAME = ['LeftArrow', 'UpArrow', 'RightArrow', 'DownArrow', 'Delete', 'Insert', 'Home', 'End', 'PageDown', 'PageUp', 'Backspace', 'Enter', 'Tab'];
const KeyCode = names('Unknown', ...SAME, 'KeyM');
const ScanCode = names('None', 'DependsOnKbLayout', ...SAME, 'NumpadEnter', 'KeyM', ...NUMPAD);
const imports = {
	KeyCode, ScanCode,
	ScanCodeUtils: { toEnum: code => code ? ScanCode[code] : ScanCode.None },
	IMMUTABLE_KEY_CODE_TO_CODE: { [KeyCode.Unknown]: ScanCode.DependsOnKbLayout, [KeyCode.KeyM]: ScanCode.DependsOnKbLayout, ...Object.fromEntries(SAME.map(n => [KeyCode[n], ScanCode[n]])) },
	ScanCodeChord: class { constructor(ctrl, shift, alt, meta, code) { Object.assign(this, { ctrl, shift, alt, meta, code }); } },
	NativeResolvedKeybinding: class { constructor(_mapper, _os, chords) { this.chords = chords; } },
};
const method = stripTypeScriptTypes(`class M {\n${source.slice(from, to + 4)}\n}`);
const mapper = new (new Function(...Object.keys(imports), `${method}\nreturn M;`)(...Object.values(imports)))();
mapper._mapAltGrToCtrlAlt = false;
const press = (key, code, mods = {}) => mapper.resolveKeyboardEvent({ ctrlKey: false, shiftKey: false, altKey: false, metaKey: false, altGraphKey: false, keyCode: KeyCode[key], code, ...mods }).chords[0];

test('‏Enter بلا code هو Enter: «تم» في لوحة مفاتيح الشاشة [T1208]', () => {
	assert.equal(press('Enter', '').code, ScanCode.Enter);
	assert.deepEqual({ ...press('Enter', '', { shiftKey: true }) }, { ctrl: false, shift: true, alt: false, meta: false, code: ScanCode.Enter });
});

test('وما له code يبقى كما كان: موضعُ المفتاح يغلب', () => {
	assert.equal(press('Enter', 'Enter').code, ScanCode.Enter);
	assert.equal(press('Enter', 'NumpadEnter').code, ScanCode.Enter);
	assert.equal(press('Enter', 'KeyM').code, ScanCode.KeyM, 'مفتاحٌ له موضعٌ عُدّ Enter');
});

test('وغيرُ ‏Enter بلا code يبقى كما في المنبع', () => {
	assert.equal(press('Tab', '').code, ScanCode.None, 'مفتاحٌ غيرُ Enter عُرف بلا code');
	assert.equal(press('KeyM', '').code, ScanCode.None);
	assert.equal(press('Unknown', '').code, ScanCode.None, 'ما ترسله لوحةُ المفاتيح وهي تكتب (229) صار اختصارًا');
});
