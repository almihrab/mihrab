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
const { arrowEntrance, arrowTarget, capitalOf, choicesLeft, chordOf, codeDigits, codePages, controlOf, KEY_ROW_HEIGHT, MOVE_X, MOVE_Y, MovePad, padArrow, strokeOf, SWIPE_UP, swipesUp, tabLeavesPair, terminalPages, terminalText, withModifiers } = await load('mihrabKeys.ts');
const { PHONE_BAR_VARIABLE, phoneBarHeight, reservePhoneBar } = await load('mihrabPhoneBar.ts');
const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabKeyRow.css'), 'utf8');
const does = k => k.type ?? k.press ?? k.act;

/** نموُّ مفتاح الأسهم في الورقة: هو وحدَه أعرضُ من غيره. */
const PAD_GROWS = Number(css.match(/\.key\.pad \{\s*flex-grow: ([\d.]+);/)?.[1]);
/** أوساطُ مفاتيح الصفحة وعرضُ كلٍّ منها، كما ترسمها الورقة. */
const laidOut = (page, width) => {
	const side = Number(css.match(/\.page \{[^}]*padding: 0 (\d+)px;/)[1]), grows = page.map(k => k.act === 'move' ? PAD_GROWS : 1), unit = (width - 2 * side) / grows.reduce((a, b) => a + b);
	let at = side;
	return grows.map(grow => ({ wide: grow * unit, center: (at += grow * unit) - grow * unit / 2 }));
};

test('[T1172] الصفحةُ الأولى كما اختارها المالك، ومكانَ ‏shift في الطرفيّة إيقافُ الأمر', () => {
	const first = ['tab', 'escape', 'ctrl', 'alt', 'shift', 'move', '{'];
	for (const language of ['javascript', 'python', undefined]) {
		assert.deepEqual(codePages(language)[0].map(does), first, language);
	}
	assert.deepEqual(codePages('javascript')[0].map(k => k.label), ['tab', 'esc', 'ctrl', 'alt', 'shift', '', '{ }']);
	assert.deepEqual(terminalPages()[0].map(does), ['tab', 'escape', 'ctrl', 'alt', '\x03', 'move', '/']);
	assert.deepEqual(codePages('scminput', true)[0].map(does), ['tab', 'escape', '-', ':', '#', 'move', '{'], 'في رسالة الإيداع ما يغيّر المفتاحَ التالي: يكتب الحرفَ فوق المحدَّد');
});

test('[T1172] والثانيةُ الأقواسُ وعلاماتُ التنصيص، و`:` في بايثون وألف مكانَ `;`، والأخيرةُ الأسهمُ تتكرّر', () => {
	assert.deepEqual(codePages('javascript')[1].map(does), ['(', '[', '"', '\'', ';', '=', '`', '_']);
	for (const language of ['python', 'alif', 'yaml']) {
		assert.deepEqual([codePages(language)[1][4], codePages(language)[2][0]].map(does), [':', ';'], language);
	}
	assert.deepEqual([codePages(undefined)[1][4], codePages(undefined)[2][0]].map(does), [';', ':']);
	for (const pages of [codePages('javascript'), codePages('scminput', true), terminalPages()]) {
		assert.deepEqual(pages.at(-1).map(k => [k.press, k.repeat]), [['left', true], ['down', true], ['up', true], ['right', true]]);
		assert.ok(pages.slice(0, -1).flat().every(k => !k.repeat), 'سهمٌ مفردٌ خارج صفحته: شريطُ التحديد يظهر معها وحدَها');
	}
});

test('[T1172] كلُّ رمزٍ في صفحةٍ مرّةً واحدة، وكلُّ مفتاحٍ يسعه إصبعٌ على 320', () => {
	for (const [name, pages, symbols] of [
		...['javascript', 'python'].map(language => [language, codePages(language), '{}()[];:=_,.\'"`<>/\\|&!?+-*%#@$^~']),
		['رسالة الإيداع', codePages('scminput', true), '{}()[];:=_,.\'"`<>/\\|&!?+-*%#@$^~'],
		['الطرفيّة', terminalPages(), '~$"\'`/\\|-._*&<>=:;()[]{}!?#%@+^,']]) {
		const all = pages.flat();
		assert.equal(new Set(all.map(does)).size, all.length, `مكرَّرٌ في ${name}`);
		for (const symbol of symbols) {
			assert.ok(all.some(k => k.type === symbol), `${symbol} ليس في ${name}`);
		}
		assert.ok(all.some(k => k.press === 'shift+tab'), `لا إزاحةَ عكسيّةً في ${name}`);
		assert.ok(all.every(k => k.name && [k.type, k.press, k.act].filter(Boolean).length === 1), 'مفتاحٌ بلا اسمٍ يُنطق، أو بفعلين');
		for (const page of pages) {
			assert.ok(laidOut(page, 320).every(({ wide }) => wide >= 39), `صفحةٌ في ${name} مفاتيحُها أضيقُ من 39 على 320`);
			assert.ok(laidOut(page, 360).every(({ wide }) => wide >= 44), `صفحةٌ في ${name} مفاتيحُها أضيقُ من 44 على 360`);
		}
	}
	for (const operator of ['==', '===', '!=', '!==', '=>', '<=', '>=']) {
		assert.ok(codePages('javascript').flat().some(k => k.type === operator), `${operator} بالضغط المطوّل وحدَه`);
	}
});

test('[T1172] الصفحاتُ تُقلَّب بالسحب، ومفتاحُ الأسهم لا يقلبها، والسحبُ إلى أعلى يبقى لنا', () => {
	assert.match(css, /\.monaco-workbench > \.mihrab-key-row \{\s*position: absolute;[^}]*bottom: 0;[^}]*direction: ltr;/, 'الصفُّ في غير أسفل المنضدة، أو ينقلب مع الواجهة');
	assert.match(css, /\.pages \{[^}]*overflow-x: auto;[^}]*scroll-snap-type: x mandatory;[^}]*overscroll-behavior-x: contain;/, 'الصفُّ يقف بين صفحتين، أو يسحب الشاشةَ معه');
	assert.match(css, /\.page \{[^}]*flex: 0 0 100%;[^}]*scroll-snap-align: start;[^}]*scroll-snap-stop: always;/, 'سحبةٌ تقفز صفحات');
	assert.match(css, /\.mihrab-key-row \.key \{[^}]*touch-action: pan-x;/, 'السحبُ على المفتاح لا يقلب، أو يأخذ المتصفّحُ ما إلى أعلى');
	assert.match(css, /\.key\.pad \{[^}]*touch-action: none;/, 'سحبُ الأسهم يقلب الصفحة');
	assert.match(css, /@media \(prefers-reduced-motion: no-preference\) \{\s*\.mihrab-key-row \.pages \{\s*scroll-behavior: smooth;/, 'حركةٌ لمن طلب ألّا يراها');
	assert.ok(PAD_GROWS > 1.4 && PAD_GROWS < 2.2, 'مفتاحُ الأسهم لا يسع أربعَ جهات، أو يضيّق غيرَه');
});

test('[T1172] لمسةُ مفتاح الأسهم إلى جهتها، ووسطُه لا جهةَ له', () => {
	const at = (x, y) => padArrow(x, y, 80, 48);
	assert.deepEqual([at(-30, 0), at(30, 0), at(0, -16), at(0, 16)], ['left', 'right', 'up', 'down']);
	assert.deepEqual([at(-38, -20), at(38, 20)], ['left', 'right'], 'ركنُ المفتاح أقربُ إلى جنبه: هو أعرضُ من ارتفاعه');
	assert.deepEqual([at(14, -12), at(-14, 12)], ['up', 'down'], 'لمسةٌ قرب الأعلى أخذها الجنب');
	assert.deepEqual([at(0, 0), at(4, -4)], [undefined, undefined], 'وسطُه يحرّك المؤشّر');
	assert.deepEqual([at(0, -9), at(9, 0)], ['up', 'right'], 'وسطُه يأخذ جهاتِه');
});

test('[T397] لكلّ ما في السحب والضغط المطوّل مفتاحٌ ظاهر، والمعروضُ تسعه 360', () => {
	const ups = pages => pages.flat().filter(k => k.up).map(k => [does(k), does(k.up)]);
	assert.deepEqual(ups(codePages('javascript')), [['tab', 'shift+tab'], ['{', '}'], ['(', ')'], ['[', ']'], ['"', '\''], [';', ','], ['=', '=>']], 'السحبُ إلى أعلى غيرُ التصميم');
	assert.deepEqual(ups(terminalPages()), [['tab', 'shift+tab']]);
	for (const pages of [codePages('javascript'), codePages('python'), codePages('scminput', true), terminalPages()]) {
		const all = pages.flat(), shown = new Set(all.map(does));
		for (const gesture of all.flatMap(k => [k.up, ...(k.hold ?? [])]).filter(Boolean)) {
			assert.ok(shown.has(does(gesture)), `إيماءةٌ بلا مفتاحٍ ظاهر: ${does(gesture)}`);
		}
		assert.ok(all.every(k => (k.hold ?? []).length * 48 + 10 <= 360), 'المعروضُ أعرضُ من الشاشة');
		assert.ok(all.every(k => !k.hold || (!k.repeat && k.act !== 'move')), 'مفتاحٌ يتكرّر ويعرض معًا');
		// من سحب ببطءٍ فتح المعروض، وفوق إصبعه رمزُ السحب نفسُه لا غيرُه.
		for (const width of [320, 360, 393, 411, 480]) {
			for (const page of pages) {
				const places = laidOut(page, width);
				page.forEach((k, i) => {
					if (k.hold) {
						const count = k.hold.length, list = Math.min(count * 48 + 2, width - 8), { center } = places[i], left = choicesLeft(center, k.hold.indexOf(k.up), count, list, width);
						assert.ok(left >= 4 && left + list <= width - 4, `معروضُ ${k.type} يخرج من ${width}`);
						assert.equal(k.hold[Math.floor((center - left) * count / list)], k.up, `فوق ${k.type} على ${width} غيرُ رمز سحبه`);
					}
				});
			}
		}
	}
	const holds = language => Object.fromEntries(codePages(language).flat().filter(k => k.hold).map(k => [k.type, k.hold.map(does)]));
	assert.deepEqual(holds('javascript'), { '{': ['<', '>', '}'], '(': [')', '[', ']'], '"': ['\'', '`'], ';': [',', ':', '.'], '=': ['==', '===', '!=', '!==', '=>', '<=', '>='] });
	assert.deepEqual(holds('python')[':'], [',', ';', '.']);
	assert.match(css, /\.mihrab-key-choices \.key \{[^}]*\swidth: 48px;/, 'المعروضُ أضيقُ من إصبع');
	assert.ok(SWIPE_UP >= 10 && SWIPE_UP <= 30, 'رجفةٌ تُحسب سحبًا، أو لا يبلغه الإصبع');
	assert.equal(swipesUp(4, -SWIPE_UP), true);
	assert.equal(swipesUp(4, 1 - SWIPE_UP), false, 'رجفةُ اللمسة حُسبت سحبًا');
	assert.equal(swipesUp(-30, -25), false, 'سحبٌ إلى الجانب حُسب إلى أعلى');
	assert.equal(swipesUp(0, SWIPE_UP), false);
});

test('[T397] ‏Ctrl في المحرّر اختصار: العربيُّ بموضعه، والرمزُ باسمه، وما لا اختصارَ له يُكتب', () => {
	for (const [text, chord] of [['c', 'ctrl+c'], ['S', 'ctrl+s'], ['ؤ', 'ctrl+c'], ['ر', 'ctrl+v'], ['ئ', 'ctrl+z'], ['/', 'ctrl+/'], [' ', 'ctrl+space'], ['لا', 'ctrl+b']]) {
		assert.equal(chordOf(text, { ctrl: true }), chord, text);
	}
	for (const text of ['', '{', '===', 'سلام', '٣', '\n']) {
		assert.equal(chordOf(text, { ctrl: true }), undefined, text);
	}
});

test('[T1172] ‏Alt و‏Shift كـ‏Ctrl، وتجتمع. و‏Shift وحدَه حرفٌ كبيرٌ لا اختصار', () => {
	assert.equal(chordOf('z', { alt: true }), 'alt+z');
	assert.equal(chordOf('ح', { ctrl: true, shift: true }), 'ctrl+shift+p', 'العربيُّ بموضعه');
	assert.equal(chordOf('f', { ctrl: true, alt: true, shift: true }), 'ctrl+alt+shift+f');
	assert.equal(chordOf('a', { shift: true }), undefined);
	assert.equal(chordOf('a', {}), undefined);
	assert.deepEqual(['a', 'é', 'A', '1', 'س', 'ab', '{'].map(text => capitalOf(text, { shift: true })), ['A', 'É', undefined, undefined, undefined, undefined, undefined]);
	assert.deepEqual([{}, { ctrl: true, shift: true }, { alt: true, shift: true }].map(modifiers => capitalOf('a', modifiers)), [undefined, undefined, undefined], 'اختصارٌ يكتب حرفًا');
	assert.equal(withModifiers('left', { ctrl: true, shift: true }), 'ctrl+shift+left');
	assert.equal(withModifiers('down', { alt: true }), 'alt+down');
	assert.equal(withModifiers('tab', {}), 'tab');
	assert.equal(withModifiers('shift+tab', { shift: true }), 'shift+tab', '‏shift مرّتين لا يعرفه ملفُّ الاختصارات');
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

test('[T396] مفاتيحُ الطرفيّة: كلُّ رمزٍ حرفٌ واحد، ولكلّ مفتاحٍ حدث', () => {
	const all = terminalPages().flat();
	assert.ok(all.filter(k => k.type).every(k => k.type.length === 1), 'الطرفيّةُ لا تغلق القوس، فلا يُكتب زوجُه');
	assert.ok(all.filter(k => k.press).every(k => strokeOf(k.press, {}).keyCode), 'مفتاحٌ لا حدثَ له');
});

test('[T396] ‏Ctrl مع حرفٍ يصير ما ترسله لوحةٌ موصولة، والعربيُّ بموضعه، وما لا معنى له لا يصير شيئًا', () => {
	for (const [text, code] of [['c', 3], ['C', 3], ['d', 4], ['z', 26], ['[', 27], ['\\', 28], ['_', 31], ['/', 31], [' ', 0],
		['ؤ', 3], ['ي', 4], ['ق', 18], ['ش', 1], ['م', 12], ['لا', 2], ['ئ', 26], ['ء', 24], ['ر', 22], ['ى', 14], ['ة', 13], ['ص', 23], ['ح', 16]]) {
		assert.equal(controlOf(text), String.fromCharCode(code), text);
	}
	for (const text of ['', '1', '.', 'ls', 'سلام', '\n', 'é']) {
		assert.equal(controlOf(text), undefined, text);
	}
	assert.deepEqual(strokeOf('left', { ctrl: true }), { key: 'ArrowLeft', code: 'ArrowLeft', keyCode: 37, ctrlKey: true, altKey: false, shiftKey: false, bubbles: true, cancelable: true });
	for (const [name, key, keyCode] of [['tab', 'Tab', 9], ['escape', 'Escape', 27], ['left', 'ArrowLeft', 37], ['up', 'ArrowUp', 38], ['right', 'ArrowRight', 39], ['down', 'ArrowDown', 40]]) {
		const stroke = strokeOf(name, {});
		assert.deepEqual([stroke.key, stroke.code, stroke.keyCode, stroke.ctrlKey, stroke.altKey, stroke.shiftKey], [key, key, keyCode, false, false, false], name);
	}
	assert.deepEqual([strokeOf('up', { alt: true }).altKey, strokeOf('up', { shift: true }).shiftKey], [true, true]);
	const back = strokeOf('shift+tab', {});
	assert.deepEqual([back.key, back.keyCode, back.shiftKey], ['Tab', 9, true]);
});

test('[T1172] و‏Alt في الطرفيّة يسبق الحرفَ بـ‏Esc، وما لا معنى له يصل كما كُتب', () => {
	for (const [text, modifiers, sent] of [['b', { alt: true }, '\x1bb'], ['لا', { alt: true }, '\x1bb'], ['c', { ctrl: true }, '\x03'], ['ؤ', { ctrl: true, alt: true }, '\x1b\x03'], ['f', { alt: true, shift: true }, '\x1bF'],
		['a', { shift: true }, 'A'], ['س', { shift: true }, 'س'], ['1', { ctrl: true }, '1'], ['ls', { alt: true }, 'ls'], ['x', {}, 'x']]) {
		assert.equal(terminalText(text, modifiers), sent, `${text} ${JSON.stringify(modifiers)}`);
	}
});

test('[T1172] حذفٌ من لوحة الشاشة بلا نصٍّ يرفع ‏Ctrl في الطرفيّة، فلا يوقف ‏c بعده الأمر، ويبقى في المحرّر لحرفه', () => {
	const src = readFileSync(join(ROOT, 'patches', 'core', 'mihrabKeyRow.ts'), 'utf8').replaceAll('\r\n', '\n');
	const body = src.match(/\tprivate modify\(e: Event, text: string \| null\): void \{\n([\s\S]*?)\n\t\}\n/)?.[1];
	assert.ok(body, 'لا ‏modify في صفّ المفاتيح');
	const NONE = {}, terminal = { is: 'terminal' }, input = { is: 'editor' };
	const modify = new Function('NONE', 'terminalText', 'getActiveElement', `return function (e, text) {${body}}`)(NONE, terminalText, () => input);
	const typed = (where, ...texts) => {
		const row = {
			modifiers: { ctrl: true }, sent: [], taken: [], ...where, get modified() { return this.modifiers !== NONE; },
			setModifiers(modifiers) { this.modifiers = modifiers; }, takes: () => true, take(text) { this.taken.push(text); this.setModifiers(NONE); }, write(text) { this.sent.push(text); this.setModifiers(NONE); },
		};
		const stopped = texts.map(text => { let held = false; modify.call(row, { target: row.terminal ?? input, preventDefault() { held = true; }, stopPropagation() { } }, text); return held; });
		return { stopped, sent: row.sent, taken: row.taken, modified: row.modified };
	};
	assert.deepEqual(typed({ terminal }, 'c'), { stopped: [true], sent: ['\x03'], taken: [], modified: false }, '‏Ctrl ثمّ c يوقف الأمر');
	for (const nothing of [null, '']) {
		assert.deepEqual(typed({ terminal }, nothing, 'c'), { stopped: [false, false], sent: [], taken: [], modified: false }, 'الحذفُ يصل الطرفيّة، و‏c بعده حرف');
		assert.deepEqual(typed({ editor: {} }, nothing), { stopped: [false], sent: [], taken: [], modified: true }, 'وفي المحرّر ينتظر حرفَه');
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
	const height = selector => Number(css.match(new RegExp(`\\.mihrab-key-row \\.${selector} \\{[^}]*\\sheight: (\\d+)px;`))[1]);
	assert.match(css, /\.pages \{[^}]*border-top: 1px /);
	assert.equal(1 + height('pages') + height('dots'), KEY_ROW_HEIGHT, 'ارتفاعُ الصفّ في الورقة ليس ما يُحجز له');
	assert.equal(height('key'), height('pages'), 'مفتاحٌ لا يملأ صفَّه');
});

test('[T1172] شكلُ الصفّ وألوانُه: أزرارٌ بارزةٌ مدوّرة، والمضغوطُ والصفحةُ الحاليّةُ يُعرفان، وكلُّ لونٍ من السمة', () => {
	assert.match(css, /\.mihrab-key-row \.key::before \{[^}]*border-radius: [1-9]\d*px;[^}]*background: color-mix\(in srgb, var\(--vscode-foreground\) [1-9]\d+%, transparent\);[^}]*border: 1px solid var\(--vscode-contrastBorder, transparent\);/, 'المفتاحُ غيرُ بارزٍ أو غيرُ مدوّر');
	assert.match(css, /\.monaco-workbench > \.mihrab-key-row \{[^}]*--mihrab-key-on: var\(--vscode-button-background\);/, 'المضغوطُ بلا لونٍ في السمات العاديّة');
	assert.match(css, /\.monaco-workbench > \.mihrab-key-row \{[^}]*--mihrab-key-on-text: var\(--vscode-button-foreground\);/, 'حرفُ المضغوط بلا لونه في السمات العاديّة');
	assert.match(css, /\.key:is\(\[aria-pressed='true'\], \.swiped\),[^{}]*\{[^}]*color: var\(--mihrab-key-on-text\);/, 'حرفُ المضغوط بلون غيره');
	assert.match(css, /\.key\.down::before \{[^}]*background: color-mix\(in srgb, var\(--vscode-foreground\) [1-9]\d+%, transparent\);/, 'المفتاحُ يُلمس بلا أثر');
	assert.match(css, /\.key\[aria-pressed='true'\]::before,\s*\.mihrab-key-row \.key\.swiped::before \{[^}]*background: var\(--mihrab-key-on\);/, 'المضغوطُ كغير المضغوط');
	assert.match(css, /:is\(\.hc-black, \.hc-light\) > \.mihrab-key-row \{[^}]*--mihrab-key-on: var\(--vscode-foreground\);[^}]*--mihrab-key-on-text: var\(--vscode-editor-background\);/, 'لا ينقلب لونُ المضغوط في التباين العالي');
	assert.match(css, /\.modified \.pages \{[^}]*border-top-color: var\(--mihrab-key-on\);/, 'لا يُرى في الصفحات الأخرى أنّ مفتاحًا مضغوط');
	const dot = name => Number(css.match(new RegExp(`\\.dots ${name} \\{[^}]*\\swidth: (\\d+)px;`))?.[1]);
	assert.ok(dot('\\.now') >= 2 * dot('span') && /\.dots \.now \{[^}]*background: var\(--vscode-foreground\);/.test(css), 'الصفحةُ الحاليّةُ لا تُعرف من نقطتها');
	assert.ok(Number(css.match(/\.dots span \{[^}]*var\(--vscode-foreground\) (\d+)%/)?.[1]) >= 65, 'النقاطُ باهتةٌ في السمة الفاتحة');
	for (const [side, edge] of [['left', 'left'], ['right', 'right'], ['up', 'top'], ['down', 'bottom']]) {
		assert.match(css, new RegExp(`\\.pad \\.${side} \\{\\s*${edge}: `), 'سهمٌ مرسومٌ في غير جهته');
	}
	assert.doesNotMatch(css, /display: none/, 'شيءٌ في الصفّ لا يُرى');
	for (const [, name, value] of css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([\w-]+):\s*([^;{}]+);/g)) {
		assert.doesNotMatch(value, /#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?)\(|\b(?:white|black)\b/i, `لونٌ ثابتٌ لا من السمة: ${name}`);
	}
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
