// [T582] رقعة 063: السهمان بين شارات الإعداد يتبعان اتّجاهَ العنصر — **تُشغَّل الدالّتان من الشجرة المرقَّعة**، لا وصفٌ لهما.
//
// L1 يقول إنّ الرقعةَ تنطبق؛ ولا يقول إنّ السهمَ الأيسر ينقل إلى ما على اليسار. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يأخذ منها ‎arrowKeyInDirection‎ (‏dom.ts) و‎resetIndicatorNavigationKeyBindings‎ وما تناديه (‏settingsEditorSettingIndicators.ts) كما هما.
//   ٣. يضغط السهمين على ثلاث شاراتٍ في حاويةٍ يمينيّة ثمّ يساريّة، ويسأل أيُّها أخذت التركيز.
//
// الاستعمال (‏node ‏22.13 أو أحدث): node --no-warnings tests/apply/arrow_direction.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCH = join(ROOT, 'patches/core/063-arrow-keys-in-direction.patch');
const DOM = 'src/vs/base/browser/dom.ts';
const INDICATORS = 'src/vs/workbench/contrib/preferences/browser/settingsEditorSettingIndicators.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-arrows-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
for (const file of [DOM, INDICATORS]) {
	mkdirSync(join(dir, dirname(file)), { recursive: true });
	copyFileSync(join(ROOT, 'tests/apply/snapshot', file), join(dir, file));
}
git('apply', `--include=${DOM}`, `--include=${INDICATORS}`, PATCH);
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

/** نصُّ تصريحٍ يبدأ بـ`head` وينتهي بقوسه في الإزاحة نفسِها. */
function declaration(source, head) {
	const start = source.indexOf(head);
	assert.ok(start >= 0 && source.indexOf(head, start + 1) < 0, `«${head}» ليس مرّةً واحدةً في المنبع`);
	const indent = /[\t ]*$/.exec(source.slice(0, start))[0];
	return source.slice(start, source.indexOf(`\n${indent}}\n`, start) + indent.length + 2);
}

const KeyCode = { End: 13, Home: 14, LeftArrow: 15, RightArrow: 17 };
const getComputedStyle = el => ({ direction: el.direction });
const arrowKeyInDirection = new Function('KeyCode', 'getComputedStyle',
	stripTypeScriptTypes(declaration(read(DOM), 'export function arrowKeyInDirection(')).replace('export ', '') + '\nreturn arrowKeyInDirection;')(KeyCode, getComputedStyle);

const source = read(INDICATORS);
const Label = new Function('KeyCode', 'DOM', 'StandardKeyboardEvent', stripTypeScriptTypes('class Label {\n'
	+ declaration(source, 'private resetIndicatorNavigationKeyBindings(') + '\n' + declaration(source, 'private focusIndicatorAt(') + '\n}') + '\nreturn Label;')(
	KeyCode,
	{ arrowKeyInDirection, addDisposableListener: (el, _type, listener) => { el.press = listener; } },
	class { constructor(e) { this.keyCode = e.keyCode; } equals(k) { return this.keyCode === k; } });

/** ثلاثُ شاراتٍ بترتيب ظهورها، والتركيزُ على أولاها. وما تعيده `press` رقمُ التي أخذت التركيز. */
function badges(direction) {
	const label = new Label();
	let focused = 0;
	label.focusedIndex = 0;
	label.keybindingListeners = { clear() { }, add() { } };
	label.indicatorsContainerElement = { direction };
	label.resetIndicatorNavigationKeyBindings([0, 1, 2].map(i => ({ element: { focus() { focused = i; } } })));
	return key => { label.indicatorsContainerElement.press({ keyCode: key, preventDefault() { }, stopPropagation() { } }); return focused; };
}

test('من اليمين: الأيسرُ إلى الشارة التالية على اليسار، والأيمنُ إلى السابقة', () => {
	const press = badges('rtl');
	assert.deepEqual([press(KeyCode.LeftArrow), press(KeyCode.LeftArrow), press(KeyCode.RightArrow)], [1, 2, 1]);
});

test('من اليسار: كما كان في المنبع', () => {
	const press = badges('ltr');
	assert.deepEqual([press(KeyCode.RightArrow), press(KeyCode.RightArrow), press(KeyCode.LeftArrow)], [1, 2, 1]);
});

test('يدور عند الطرفين، وHome وEnd لا يتبعان الاتّجاه', () => {
	const press = badges('rtl');
	assert.deepEqual([press(KeyCode.RightArrow), press(KeyCode.LeftArrow), press(KeyCode.End), press(KeyCode.Home)], [2, 0, 2, 0]);
});
