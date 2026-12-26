// ‏[PHN-01 · T363] صفُّ مفاتيح الشيفرة فوق لوحة الشاشة سلوكيًّا: ما فيه، ومتى يخرج Tab من القوس، وكيف يصير السحبُ حركة، وأين يذهب السهم، ومكانُ الشريط.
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
const { arrowEntrance, arrowTarget, choicesLeft, chordOf, codeDigits, controlOf, firstRow, KEY_ROW_HEIGHT, MOVE_X, MOVE_Y, MovePad, secondRow, strokeOf, SWIPE_UP, swipesUp, tabLeavesPair, terminalFirstRow, terminalSecondRow } = await load('mihrabKeys.ts');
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
		for (const symbol of '{}()[];:=_,.\'"`<>/\\|&!?+-*%#@$^~') {
			assert.ok(all.some(k => k.type === symbol), `${symbol} ليس في ${language}`);
		}
		assert.ok(all.every(k => k.name && [k.type, k.press, k.act].filter(Boolean).length === 1), 'مفتاحٌ بلا اسمٍ يُنطق، أو بفعلين');
	}
	assert.deepEqual(secondRow().filter(k => k.repeat).map(k => k.press), ['left', 'down', 'up', 'right']);
	assert.deepEqual(secondRow('javascript').slice(0, 8).map(does), ['escape', 'ctrl', '[', ':', 'left', 'down', 'up', 'right'], 'ما يظهر بلا سحبٍ غيرُ التصميم');
	assert.deepEqual(secondRow('scminput', true).map(does), secondRow('scminput').map(does).filter(k => k !== 'ctrl'), '‏Ctrl في رسالة الإيداع يكتب الحرفَ فوق المحدَّد');
	const second = secondRow('python').map(does), gestures = new Set(firstRow('python').flatMap(k => [k.up, ...(k.hold ?? [])]).filter(Boolean).map(does));
	assert.ok(second.findLastIndex(k => !gestures.has(k)) < second.findIndex((k, i) => i > 8 && gestures.has(k)), 'ما لا بابَ له غيرُ هذا الصفّ بعيدٌ في آخره');
});

test('[T397] لكلّ ما في السحب والضغط المطوّل مفتاحٌ ظاهر، والمعروضُ تسعه 360', () => {
	assert.deepEqual(firstRow('javascript').map(k => k.up && does(k.up)), ['shift+tab', '}', ')', '\'', ',', '=>', undefined, undefined], 'السحبُ إلى أعلى غيرُ التصميم');
	for (const language of ['javascript', 'python']) {
		const row = firstRow(language), shown = new Set([...row, ...secondRow(language)].map(does));
		for (const gesture of row.flatMap(k => [k.up, ...(k.hold ?? [])]).filter(Boolean)) {
			assert.ok(shown.has(does(gesture)), `إيماءةٌ بلا مفتاحٍ ظاهر: ${does(gesture)}`);
		}
		assert.ok(row.every(k => (k.hold ?? []).length * 48 + 10 <= 360), 'المعروضُ أعرضُ من الشاشة');
		assert.match(css, /\.mihrab-key-choices \.key \{[^}]*\swidth: 48px;/, 'المعروضُ أضيقُ من إصبع');
		assert.ok(row.every(k => !k.hold || !k.repeat), 'مفتاحٌ يتكرّر ويعرض معًا');
		assert.deepEqual(row.find(k => k.type === '=').hold.map(does), ['==', '===', '!=', '!==', '=>', '<=', '>=']);
		// من سحب ببطءٍ فتح المعروض، وفوق إصبعه رمزُ السحب نفسُه لا غيرُه.
		for (const width of [320, 360, 393, 411, 480]) {
			row.forEach((k, i) => {
				if (k.hold) {
					const count = k.hold.length, list = Math.min(count * 48 + 2, width - 8), center = (i + 0.5) * width / row.length, left = choicesLeft(center, k.hold.indexOf(k.up), count, list, width);
					assert.ok(left >= 4 && left + list <= width - 4, `معروضُ ${k.type} يخرج من ${width}`);
					assert.equal(k.hold[Math.floor((center - left) * count / list)], k.up, `فوق ${k.type} على ${width} غيرُ رمز سحبه`);
				}
			});
		}
	}
	assert.ok(SWIPE_UP >= 10 && SWIPE_UP <= 30, 'رجفةٌ تُحسب سحبًا، أو لا يبلغه الإصبع');
	assert.equal(swipesUp(4, -SWIPE_UP), true);
	assert.equal(swipesUp(4, 1 - SWIPE_UP), false, 'رجفةُ اللمسة حُسبت سحبًا');
	assert.equal(swipesUp(-30, -25), false, 'سحبٌ إلى الجانب حُسب إلى أعلى');
	assert.equal(swipesUp(0, SWIPE_UP), false);
});

test('[T397] ‏Ctrl في المحرّر اختصار: العربيُّ بموضعه، والرمزُ باسمه، وما لا اختصارَ له يُكتب', () => {
	for (const [text, chord] of [['c', 'ctrl+c'], ['S', 'ctrl+s'], ['ؤ', 'ctrl+c'], ['ر', 'ctrl+v'], ['ئ', 'ctrl+z'], ['/', 'ctrl+/'], [' ', 'ctrl+space'], ['لا', 'ctrl+b']]) {
		assert.equal(chordOf(text), chord, text);
	}
	for (const text of ['', '{', '===', 'سلام', '٣', '\n']) {
		assert.equal(chordOf(text), undefined, text);
	}
});

test('[T397] أرقامُ اللوحة العربيّة تصير 0 إلى 9 في الشيفرة، وتبقى في النصّ والتعليق والكلام', () => {
	assert.equal(codeDigits('٠', 'javascript', true, 'x = '), '0');
	assert.equal(codeDigits('١٢٣٤٥٦٧٨٩', 'python', true, ''), '123456789');
	assert.equal(codeDigits('۰۹', 'alif', true, 'س = '), '09', 'الفارسيّةُ من لوحتها');
	assert.equal(codeDigits('٣', 'typescriptreact', true, 'const x = '), '3');
	for (const [language, plain, before] of [['javascript', false, '"'], ['markdown', true, ''], ['plaintext', true, ''], ['html', true, '<p>'], ['git-commit', true, ''],
		['typescriptreact', true, '<p>لديك '], ['javascriptreact', true, '<p>'], ['typescriptreact', true, '{n}']]) {
		assert.equal(codeDigits('٣', language, plain, before), undefined, `${language}: ${before}`);
	}
	for (const text of ['3', 'س', '٣س', '', '٫']) {
		assert.equal(codeDigits(text, 'javascript', true, ''), undefined, text);
	}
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

/** سطرٌ مرسومٌ من اليسار: أعمدتُه كما تُرى، صفًّا صفًّا. والعمودان بين قوسين في مكانٍ واحد. */
const drawn = (...rows) => rows.flatMap((row, y) => row.flatMap((at, x) => [at].flat().map(column => ({ column, x: x * 8, y: y * 20 })))).sort((a, b) => a.column - b.column);
const walk = (stops, column, right, rtl) => { const path = []; for (let at = column; at !== undefined && path.length <= stops.length; at = arrowTarget(stops, at, right, rtl)) { path.push(at); } return path; };

test('[T368] السهمُ إلى حيث يشير في السطر المختلط، ويزور كلَّ موضعٍ مرّة', () => {
	const comment = drawn([1, 2, 3, [4, 7], 6, 5, 8, 9]); // شيفرةٌ من اليسار فيها كلمةٌ عربيّة: أعمدتُها 4–7 معكوسة
	const prose = drawn([10, 9, 8, [4, 7], 5, 6, 3, 2, 1]); // كلامٌ عربيٌّ فيه كلمةٌ لاتينيّة
	const code = drawn([1, 2, 3, 4]); // شيفرةٌ كلُّها لاتينيّةٌ في محرّرٍ من اليمين
	for (const [name, stops, rtl, first, last] of [['شيفرة', comment, false, 1, 9], ['كلام', prose, true, 10, 1], ['لاتينيّ', code, true, 1, 4]]) {
		const x = column => stops.find(stop => stop.column === column).x, right = walk(stops, first, true, rtl);
		assert.equal(right.at(-1), last, `${name}: لم يبلغ يمينَ السطر`);
		assert.equal(new Set(right).size, stops.length, `${name}: موضعٌ لا يُبلَغ أو يُزار مرّتين`);
		assert.ok(right.every((at, i) => !i || x(at) >= x(right[i - 1])), `${name}: سهمُ اليمين رجع إلى اليسار`);
		assert.deepEqual(walk(stops, last, false, rtl), right.toReversed(), `${name}: اليسارُ لا يعود من حيث جاء اليمين`);
	}
	assert.equal(arrowTarget(comment, 99, true, false), undefined, 'مؤشّرٌ في غير موضع');
});

test('[T368] ومن طرف الصفّ إلى الصفّ التالي في السطر الملتفّ، ومن طرف السطر إلى جاره', () => {
	const code = drawn([1, 2, 3], [4, 5, 6]), prose = drawn([3, 2, 1], [6, 5, 4]);
	assert.deepEqual([arrowTarget(code, 3, true, false), arrowTarget(code, 4, false, false)], [4, 3]);
	assert.deepEqual([arrowTarget(prose, 3, false, true), arrowTarget(prose, 4, true, true)], [4, 3], 'في العربيّة ينزل السهمُ الأيسر');
	assert.deepEqual([arrowTarget(code, 6, true, false), arrowTarget(code, 1, false, false), arrowTarget(prose, 1, true, true), arrowTarget(prose, 6, false, true)], [undefined, undefined, undefined, undefined], 'خرج من السطر في داخله');
	assert.deepEqual([arrowEntrance(code, true, false), arrowEntrance(code, false, false)], [1, 6], 'ينزل إلى أوّل الجار، ويصعد إلى آخره');
	assert.deepEqual([arrowEntrance(prose, false, true), arrowEntrance(prose, true, true)], [1, 6]);
	assert.equal(arrowEntrance(drawn([1, 2, 3, 4]), true, true), 1, 'جارٌ لاتينيٌّ في محرّرٍ من اليمين يُدخل من يساره');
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
	const seen = [], host = { mainContainer: { style: { setProperty: (name, value) => seen.push([name, value]) } }, layout: () => seen.push(phoneBarHeight()), isRestored: () => true, whenRestored: Promise.resolve() };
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

test('مكانُ الشريط قبل شبكة المنضدة [T689]: يُكتب المتغيّرُ فورًا، والتخطيطُ بعد الترميم مرّةً واحدة', async () => {
	let restored = false, done;
	const seen = [], whenRestored = new Promise(resolve => { done = resolve; });
	const host = { mainContainer: { style: { setProperty: (name, value) => seen.push([name, value]) } }, layout: () => seen.push('layout'), isRestored: () => restored, whenRestored };
	assert.equal(phoneBarHeight(), 0, 'بقي حجزٌ من اختبارٍ سابق');
	reservePhoneBar(host, 'تنقّل', 40);
	reservePhoneBar(host, 'صفّ', 50);
	assert.deepEqual(seen, [[PHONE_BAR_VARIABLE, '40px'], [PHONE_BAR_VARIABLE, '50px']], 'خُطِّطت المنضدةُ قبل أن تُبنى شبكتُها');
	restored = true;
	done();
	await whenRestored;
	await Promise.resolve();
	assert.deepEqual(seen.slice(2), ['layout'], 'لم تُخطَّط بعد الترميم، أو خُطِّطت لكلّ حجز');
	reservePhoneBar(host, 'صفّ', 0);
	reservePhoneBar(host, 'تنقّل', 0);
	assert.deepEqual(seen.slice(3), [[PHONE_BAR_VARIABLE, '40px'], 'layout', [PHONE_BAR_VARIABLE, '0px'], 'layout'], 'بعد الترميم لا يُخطَّط فورًا');
});
