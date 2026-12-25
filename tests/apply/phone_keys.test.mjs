// ‏[PHN-01 · T363] صفُّ مفاتيح الشيفرة فوق لوحة الشاشة سلوكيًّا: ما فيه، ومتى يخرج Tab من القوس، وكيف يصير السحبُ حركة، ومكانُ الشريط.
// يشغّل patches/core/mihrabKeys.ts وmihrabPhoneBar.ts أنفسَهما (بلا استيراد، فلا يلزمهما بناء):
//   node --experimental-strip-types tests/apply/phone_keys.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const load = name => import(pathToFileURL(join(ROOT, 'patches', 'core', name)).href);
const { controlOf, firstRow, KEY_ROW_HEIGHT, MOVE_X, MOVE_Y, MovePad, secondRow, strokeOf, tabLeavesPair, terminalFirstRow, terminalSecondRow } = await load('mihrabKeys.ts');
const { PHONE_BAR_VARIABLE, phoneBarHeight, reservePhoneBar } = await load('mihrabPhoneBar.ts');
const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabKeyRow.css'), 'utf8');
const does = k => k.type ?? k.press ?? k.act;

test('الصفُّ الأوّل كما في التصميم: ثمانيةٌ تسعها أضيقُ الهواتف، و`:` في بايثون وألف مكانَ `;`', () => {
	assert.deepEqual(firstRow('javascript').map(does), ['tab', '{', '(', '"', ';', '=', 'move', 'more']);
	for (const language of ['python', 'alif', 'yaml']) {
		assert.deepEqual(firstRow(language).map(does), ['tab', '{', '(', '"', ':', '=', 'move', 'more'], language);
	}
	assert.equal(does(firstRow(undefined)[4]), ';');
	assert.match(css, /\.monaco-workbench > \.mihrab-key-row \{\s*position: absolute;[^}]*bottom: 0;[^}]*direction: ltr;/, 'الصفُّ في غير أسفل المنضدة، أو ينقلب مع الواجهة');
	assert.match(css, /\.key \{[^}]*touch-action: none;/, 'السحبُ والتكرارُ يصيران تمريرًا');
	assert.match(css, /\.keys\.more \{\s*overflow-x: auto;[^]*\.keys\.more \.key \{[^}]*touch-action: pan-x;/, 'الصفُّ الثاني لا يُسحب');
	const [, shrinks, least] = css.match(/\.key \{\s*flex: 1 (\d) 48px;\s*min-width: (\d+)px;/);
	assert.ok(shrinks === '1' && firstRow().length * least <= 320, 'آخرُ المفاتيح يخرج من شاشةٍ ضيّقة');
	assert.ok(360 / firstRow().length >= 44, 'على عرض 360 مفتاحٌ أضيقُ من إصبع');
});

test('والثاني يكمله: الأسهمُ تتكرّر، والرمزُ الذي ليس في الأوّل فيه، ولا مفتاحَ في الصفّين مرّتين', () => {
	for (const language of ['javascript', 'python']) {
		const all = [...firstRow(language), ...secondRow(language)];
		assert.equal(new Set(all.map(does)).size, all.length, `مكرَّرٌ في ${language}`);
		for (const symbol of '{([;:=_,.\'"`<>/\\|&!?+-*%#@$^~') {
			assert.ok(all.some(k => k.type === symbol), `${symbol} ليس في ${language}`);
		}
		assert.ok(all.every(k => k.name && [k.type, k.press, k.act].filter(Boolean).length === 1), 'مفتاحٌ بلا اسمٍ يُنطق، أو بفعلين');
	}
	assert.deepEqual(secondRow().filter(k => k.repeat).map(k => k.press), ['left', 'down', 'up', 'right']);
	assert.equal(does(secondRow()[0]), 'escape');
});

test('[T396] صفُّ الطرفيّة: ‏Ctrl و^C والأنبوبُ في المتناول، وكلُّ رمزٍ في الصدفة في أحد الصفّين مرّةً واحدة', () => {
	assert.deepEqual(terminalFirstRow().map(does), ['ctrl', 'tab', '\x03', '/', '-', '|', 'move', 'more']);
	assert.equal(terminalFirstRow().length, firstRow().length, 'لا يسعها ما يسع صفَّ الشيفرة');
	const all = [...terminalFirstRow(), ...terminalSecondRow()];
	assert.equal(new Set(all.map(does)).size, all.length, 'مكرَّر');
	for (const symbol of '~$"\'`/\\|-._*&<>=:;()[]{}!?#%@+^,') {
		assert.ok(all.some(k => k.type === symbol), `${symbol} ليس في الصفّين`);
	}
	assert.ok(all.every(k => k.name && [k.type, k.press, k.act].filter(Boolean).length === 1), 'مفتاحٌ بلا اسمٍ يُنطق، أو بفعلين');
	assert.ok(all.filter(k => k.type).every(k => k.type.length === 1), 'الطرفيّةُ لا تغلق القوس، فلا يُكتب زوجُه');
	assert.deepEqual(all.filter(k => k.repeat).map(k => k.press), ['left', 'down', 'up', 'right']);
	assert.ok(all.filter(k => k.press).every(k => strokeOf(k.press, false).keyCode), 'مفتاحٌ لا حدثَ له');
});

test('[T396] ‏Ctrl مع حرفٍ يصير ما ترسله لوحةٌ موصولة، والعربيُّ بموضعه، وما لا معنى له لا يصير شيئًا', () => {
	for (const [text, code] of [['c', 3], ['C', 3], ['d', 4], ['z', 26], ['[', 27], ['\\', 28], ['_', 31], ['/', 31], [' ', 0],
		['ؤ', 3], ['ي', 4], ['ق', 18], ['ش', 1], ['م', 12], ['لا', 2], ['ئ', 26], ['ء', 24], ['ر', 22], ['ى', 14], ['ة', 13], ['ص', 23], ['ح', 16]]) {
		assert.equal(controlOf(text), String.fromCharCode(code), text);
	}
	for (const text of ['', '1', '.', 'ls', 'سلام', '\n', 'é']) {
		assert.equal(controlOf(text), undefined, text);
	}
	assert.deepEqual(strokeOf('left', true), { key: 'ArrowLeft', code: 'ArrowLeft', keyCode: 37, ctrlKey: true, bubbles: true, cancelable: true });
	for (const [name, key, keyCode] of [['tab', 'Tab', 9], ['escape', 'Escape', 27], ['left', 'ArrowLeft', 37], ['up', 'ArrowUp', 38], ['right', 'ArrowRight', 39], ['down', 'ArrowDown', 40]]) {
		const stroke = strokeOf(name, false);
		assert.deepEqual([stroke.key, stroke.code, stroke.keyCode, stroke.ctrlKey], [key, key, keyCode, false], name);
	}
});

test('Tab يخرج من القوس وعلامة التنصيص، ويُزيح فيما سواه', () => {
	for (const at of ['foo(|)', 'a[0|]', 'if (x) {|}', 's = "نصّ|"', '`${a}|`', 'f("a", \'b|\')']) {
		assert.equal(tabLeavesPair(...at.split('|')), true, at);
	}
	for (const at of ['|)', '    |}', 'foo|', 'foo(|a)', 's = |"نصّ"', '"a" + |"b"', 'x |= 1']) {
		assert.equal(tabLeavesPair(...at.split('|')), false, at);
	}
});

test('السحبُ حركة: حرفٌ لكلّ خطوة، والبطيءُ لا يضيع، والميلُ لا يقفز سطرًا', () => {
	const pad = new MovePad();
	assert.deepEqual(pad.drag(MOVE_X - 1, 0), []);
	assert.equal(pad.moved, false, 'رجفةُ الإصبع حُسبت سحبًا، فلا تُظهر اللمسةُ الأسهم');
	assert.deepEqual(pad.drag(1, 0), ['right'], 'ضاع ما سُحب ببطء');
	assert.equal(pad.moved, true);
	assert.deepEqual(pad.drag(-3 * MOVE_X, 0), ['left', 'left', 'left']);
	assert.deepEqual(new MovePad().drag(0, 2 * MOVE_Y), ['down', 'down']);
	assert.deepEqual(new MovePad().drag(0, -MOVE_Y), ['up']);
	const slanted = new MovePad(), steps = [];
	for (let i = 0; i < 20; i++) {
		steps.push(...slanted.drag(6, 3));
	}
	assert.deepEqual(new Set(steps), new Set(['right']), 'سحبٌ أفقيٌّ مائلٌ غيّر السطر');
});

test('مكانُ الشريط: يُخطَّط حين يتغيّر وحدَه، والأطولُ لا المجموع، ومتغيّرُ CSS معه', () => {
	const seen = [], host = { mainContainer: { style: { setProperty: (name, value) => seen.push([name, value]) } }, layout: () => seen.push(phoneBarHeight()) };
	reservePhoneBar(host, 'صفّ', 0);
	assert.deepEqual([seen, phoneBarHeight()], [[], 0], 'خُطِّطت المنضدةُ ولم يُحجز شيء');
	reservePhoneBar(host, 'صفّ', KEY_ROW_HEIGHT);
	reservePhoneBar(host, 'تنقّل', 40);
	assert.deepEqual([seen, phoneBarHeight()], [[[PHONE_BAR_VARIABLE, `${KEY_ROW_HEIGHT}px`], KEY_ROW_HEIGHT], KEY_ROW_HEIGHT]);
	reservePhoneBar(host, 'صفّ', 0);
	assert.equal(phoneBarHeight(), 40);
	reservePhoneBar(host, 'تنقّل', 0);
	assert.equal(phoneBarHeight(), 0, 'بقي مكانٌ لا يشغله أحد');
	assert.ok(css.includes(`margin-bottom: var(${PHONE_BAR_VARIABLE}, 0px);`), 'الإشعاراتُ تغطّي المفاتيح');
	assert.match(css, new RegExp(`\\.keys \\{[^}]*height: ${KEY_ROW_HEIGHT - 1}px;[^}]*border-top: 1px `), 'ارتفاعُ الصفّ في الورقة ليس ما يُحجز له');
});
