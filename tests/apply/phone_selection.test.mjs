// ‏[PHN-01 · T398 · T406] شريطُ التحديد على الهاتف سلوكيًّا: أزرارُه ومتى يعمل كلٌّ منها، وأقربُ كلمة، ومكانُه، ومقبضا التحديد.
// يشغّل patches/core/mihrabSelection.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_selection.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { caretLeft, edgeScroll, endShifts, HANDLE_HEIGHT, HANDLE_REACH, HANDLE_SLOP, handleSides, nearestWord, offsetBeside, STRIP_BUTTONS, STRIP_HEIGHT, stripButtonEnabled, stripFits, stripScroll, stripTop } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabSelection.ts')).href);
const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabSelectionStrip.css'), 'utf8');

test('الأزرارُ وترتيبُها من اليمين، وأوامرُها، وتسعها أضيقُ الشاشات', () => {
	assert.deepEqual(STRIP_BUTTONS.map(b => b.label), ['نسخ', 'قص', 'لصق', 'كلمة', 'سطر', 'وسّع', 'المزيد']);
	assert.deepEqual(STRIP_BUTTONS.map(b => b.command), ['editor.action.clipboardCopyAction', 'editor.action.clipboardCutAction', 'editor.action.clipboardPasteAction',
		undefined, 'expandLineSelection', 'editor.action.smartSelect.expand', 'editor.action.showContextMenu']);
	assert.deepEqual(STRIP_BUTTONS.filter(b => b.first).map(b => b.label), ['كلمة', 'المزيد']);
	assert.deepEqual(STRIP_BUTTONS.filter(b => b.done).map(b => b.done), ['نُسخ', 'قُصّ']);
	assert.deepEqual(STRIP_BUTTONS.filter(b => b.name).map(b => b.name), ['تحديد كلمة', 'تحديد سطر', 'وسّع التحديد'], 'اسمٌ مبهمٌ إن سُمع وحدَه');
	const least = Number(css.match(/button \{\s*flex: 1 0 auto;\s*min-width: (\d+)px;/)[1]);
	assert.ok(least >= 48 && STRIP_BUTTONS.length * least <= 360, 'على عرض 360 زرٌّ يخرج من الشاشة أو أضيقُ من إصبع');
	assert.ok(css.includes(`height: ${STRIP_HEIGHT}px;`) && css.includes('overflow-x: auto;'), 'ارتفاعُ الشريط في الورقة غيرُ ما في الشيفرة، أو تُقصّ كلمةٌ بخطٍّ كبير');
	assert.match(css, /\.mihrab-selection-strip \{[^}]*left: var\(--mihrab-phone-left, 0px\);\s*right: var\(--mihrab-phone-right, 0px\);/, 'الشريطُ يغطّي التنقّلَ أو الناتجَ والهاتفُ بالعرض [T409]');
	assert.ok(css.indexOf('> button.told {') > css.indexOf('> button:disabled {') && /> button\.told \{\s*background-color: var\(--vscode-button-background\);/.test(css), '«نُسخ» لا يُرى، أو «قُصّ» بلون المعطَّل');
});

test('بلا تحديدٍ لا نسخَ ولا قصّ، وفيما لا يُكتب فيه لا قصَّ ولا لصق، والتحديدُ يعمل دائمًا', () => {
	const works = (selected, writable) => STRIP_BUTTONS.filter(b => stripButtonEnabled(b, selected, writable)).map(b => b.label);
	assert.deepEqual(works(true, true), STRIP_BUTTONS.map(b => b.label));
	assert.deepEqual(works(false, true), ['لصق', 'كلمة', 'سطر', 'وسّع', 'المزيد']);
	assert.deepEqual(works(true, false), ['نسخ', 'كلمة', 'سطر', 'وسّع', 'المزيد']);
	assert.deepEqual(works(false, false), ['كلمة', 'سطر', 'وسّع', 'المزيد']);
});

test('أقربُ كلمةٍ إلى المؤشّر في سطره', () => {
	const line = '  let  sum;', words = [[3, 6], [8, 11]]; // أعمدةٌ من 1، والنهايةُ بعد آخر حرف كما في المنبع
	const at = column => words.find(([start, end]) => column >= start && column <= end) ?? null;
	const near = column => nearestWord(column, line.length + 1, at);
	assert.deepEqual(near(1), words[0], 'في أوّل السطر');
	assert.deepEqual(near(4), words[0], 'داخل الكلمة');
	assert.deepEqual(near(7), words[1], 'بين كلمتين: التاليةُ أوّلًا');
	assert.deepEqual(near(12), words[1], 'في آخر السطر');
	assert.equal(nearestWord(1, 1, () => null), null, 'سطرٌ فارغ');
	assert.equal(nearestWord(3, 5, column => { assert.ok(column >= 1 && column <= 5, `سُئل عن العمود ${column}`); return null; }), null, 'لا يسأل عمّا خارج السطر');
});

test('مكانُ الشريط: آخرُ المحرّر، وتحته إن كان قصيرًا ووسعه ما تحته، ولا يغطّي صفَّ المفاتيح', () => {
	assert.equal(stripTop(80, 700, 800), 700 - STRIP_HEIGHT, 'محرّرٌ طويل');
	assert.equal(stripTop(80, 140, 480), 140, 'محرّرٌ قصيرٌ فوق طرفيّة: ينزل إلى ما تحته');
	assert.equal(stripTop(80, 180, 480), 180 - STRIP_HEIGHT, 'وما يبقى فيه سطران يعلوه');
	assert.equal(stripTop(80, 140, 150), 140 - STRIP_HEIGHT, 'قصيرٌ ولا مكانَ تحته');
	assert.equal(stripTop(80, 900, 480), 480 - STRIP_HEIGHT, 'محرّرٌ ينزل تحت صفّ المفاتيح: يبقى الشريطُ فوقه');
});

test('[T1194] السطرُ المحدَّد يظهر، ومقبضُه فوق الشريط ما اتّسع المكان، ولا يُرفع فوق المحرّر حين يضيق', () => {
	assert.equal(stripScroll(100, 26, HANDLE_HEIGHT, 300), 0, 'ظاهرٌ فلا يُنقل');
	assert.equal(stripScroll(280, 26, 0, 300), 6, 'سطرٌ بلا تحديد');
	assert.equal(stripScroll(280, 26, HANDLE_HEIGHT, 300), 46, 'ومقبضُه');
	assert.equal(stripScroll(400, 26, HANDLE_HEIGHT, 300), STRIP_HEIGHT + HANDLE_HEIGHT, 'لا يُرفع أكثرَ ممّا يغطّيه الشريط');
	// Galaxy A06 بالعرض: المحرّرُ 88 فوق صفّ المفاتيح، وفوق الشريط 37. وكان السطران يُرفعان 29 و55.
	assert.deepEqual([0, 26].map(top => stripScroll(top, 26, HANDLE_HEIGHT, 88 - STRIP_HEIGHT)), [0, 26], 'اختفى السطرُ المحدَّد فوق الشاشة');
	assert.equal(stripScroll(-10, 26, HANDLE_HEIGHT, 30), 0, 'سطرٌ أوّلُه فوق المحرّر: لا يُنزَل ولا يُرفع');
});

test('[T1194] ولا يظهر الشريطُ حيث يغطّي السطرَ الوحيد', () => {
	assert.equal(stripFits(37, 0, 88, 26), true, 'يبقى فوقه سطر');
	assert.equal(stripFits(26, 0, 88, 26), true, 'سطرٌ بتمامه');
	assert.equal(stripFits(-19, 0, 70, 26), false, 'كروم على A06 بالعرض: 32 فوق صفّ المفاتيح');
	assert.equal(stripFits(100, 80, 100, 26), true, 'تحت محرّرٍ أقصرَ من سطر: لا يغطّي شيئًا');
	assert.equal(stripFits(95, 80, 200, 26), false, 'يُقاس من أعلى المحرّر لا من أعلى الشاشة');
});

test('مقبضُ التحديد: عند الحرف في محرّرٍ من اليمين ومن اليسار، ويسع الإصبع', () => {
	const layout = { contentLeft: 50, verticalScrollbarWidth: 14, minimap: { minimapWidth: 60 } };
	assert.equal(caretLeft(137, layout, false), 137, 'من اليسار كما حسبه المنبع');
	// قِيس على المحاكي: كان المقبضُ عند 331 والمؤشّرُ المرسومُ عند 317.
	assert.equal(caretLeft(354, { ...layout, minimap: { minimapWidth: 0 } }, true), 304, 'من اليمين: عمودُ الأرقام عن اليمين، وشريطُ التمرير فوقه لا يزيح الحرف');
	assert.equal(caretLeft(354, layout, true), 364, 'والخريطةُ عن اليسار تزيحه');
	assert.ok(css.includes(`width: ${2 * HANDLE_REACH}px;\n\theight: ${HANDLE_HEIGHT}px;`) && 2 * HANDLE_REACH >= 48, 'مربّعُ المقبض في الورقة غيرُ ما في الشيفرة، أو أضيقُ من إصبع');
	assert.ok(/\.monaco-editor \.mihrab-selection-handle \{[^}]*z-index: 12;/.test(css), 'شريطُ التمرير يغطّي مقبضَ أوّل السطر');
	assert.ok(/\.mihrab-selection-handle \{[^}]*touch-action: none;/.test(css), 'السحبُ يمرّر الصفحةَ ولا يحرّك المقبض');
	assert.ok(/\.mihrab-handling \.mihrab-selection-handle \{\s*pointer-events: none;/.test(css), 'يُسأل المحرّرُ عمّا تحت الإصبع فيجد المقبض');
});

test('مقبضا التحديد يميلان إلى خارج المحدَّد', () => {
	const at = (top, left) => ({ top, left });
	assert.deepEqual(handleSides(at(0, 50), at(0, 90), true), ['left', 'right'], 'كلمةٌ لاتينيّةٌ في محرّرٍ من اليمين');
	assert.deepEqual(handleSides(at(0, 90), at(0, 50), false), ['right', 'left'], 'كلمةٌ عربيّةٌ في محرّرٍ من اليسار');
	assert.deepEqual(handleSides(at(0, 50), at(19, 90), true), ['right', 'left'], 'سطران: جهةُ المحرّر');
	assert.deepEqual(handleSides(at(0, 90), at(19, 50), false), ['left', 'right'], 'سطران من اليسار');
	assert.deepEqual(handleSides(null, at(0, 50), true), ['right', 'left'], 'وأحدُهما خارج الشاشة');
});

// صفوفٌ كما يرسمها المحرّر: ‏xs لكلّ صفّ، و‏y وسطُه.
const beside = (rows, hit, x, y) => {
	const carets = rows.flatMap(({ y, xs }) => xs.map(x => ({ x, y, height: 20 })));
	return offsetBeside(hit, x, y, offset => carets[offset], offset => offset < carets.length - 1 ? offset + 1 : undefined, offset => offset > 0 ? offset - 1 : undefined);
};
test('ما بعد طرف النصّ: أقربُ حرفٍ يُرى، لا أوّلُ السطر', () => {
	const mixed = [{ y: 10, xs: [300, 290, 280, 240, 250, 260] }]; // عربيّةٌ ثمّ كلمةٌ لاتينيّةٌ أوّلُها يسارُها
	assert.deepEqual([beside(mixed, 0, 200, 10), beside(mixed, 5, 200, 10)], [3, 3], 'جاوز الكلمةَ إلى اليسار');
	assert.equal(beside(mixed, 3, 330, 10), 0, 'وإلى اليمين');
	assert.equal(beside(mixed, 1, 295, 10), 1, 'والإصبعُ على الحرف: ما أصابه المنبع');
});
test('كلمةٌ بغير اتّجاه سطرها يحسب المنبعُ طرفيها عند يسارها: مقبضُ آخرِ اللاتينيّة في يمينها، ومقبضُ أوّلِ العربيّة في يمينها', () => {
	// قيسا في كروم: ‏«دالة print تطبع» من اليمين، و‏«x مرحبا y» من اليسار.
	assert.deepEqual(endShifts(291, 291, 327, true), [0, 36], 'أُزيح الطرفُ الصحيحُ من print');
	assert.deepEqual(endShifts(76, 76, 101, false), [25, 0], 'أُزيح الطرفُ الصحيحُ من مرحبا');
	assert.ok(HANDLE_SLOP >= 8 && HANDLE_SLOP <= 12, 'رجفةُ الإصبع تغيّر المحدَّد، أو السحبُ يبدأ متأخّرًا');
});
test('وعند حدّ العربيّة واللاتينيّة ما أصابه المنبع، وإن حُسب مكانُه عند الطرف الآخر من الكلمة', () => {
	const rows = [{ y: 10, xs: [60, 68, 76, 84, 76, 100, 108] }]; // ‏«x قل y» من اليسار كما يحسبها المنبع
	assert.equal(beside(rows, 2, 92, 10), 2);
});
test('وفي سطرٍ ملتفّ: السحبُ إلى طرف الصفّ يحدّده وحدَه لا ما تحته', () => {
	const rows = [{ y: 10, xs: [10, 20, 30, 40] }, { y: 30, xs: [10, 20, 30, 40] }, { y: 50, xs: [10, 20, 90] }];
	assert.equal(beside(rows, 4, 95, 10), 4, 'أصاب المنبعُ أوّلَ الصفّ الثاني، والإصبعُ على الأوّل');
	assert.equal(beside(rows, 4, 95, 30), 7, 'والإصبعُ على الثاني: أقربُ ما فيه، لا ما في الثالث');
	assert.equal(beside(rows, 7, 0, 30), 4, 'ولا ما في الأوّل');
	assert.equal(offsetBeside(4, 95, 10, () => undefined, () => undefined, () => undefined), 4, 'وخارج الشاشة: ما أصابه المنبع');
});

test('السحبُ إلى حافة المحرّر يمرّره، وأسرعَ كلّما قرب', () => {
	assert.equal(edgeScroll(300, 100, 500), 0, 'في الوسط');
	assert.equal(edgeScroll(124, 100, 500), 0, 'دون الحافة');
	assert.equal(edgeScroll(110, 100, 500), -7, 'أعلى');
	assert.equal(edgeScroll(490, 100, 500), 7, 'أسفل');
	assert.equal(edgeScroll(-300, 100, 500), -24, 'لا يزيد على أكثر خطوة');
	assert.equal(edgeScroll(900, 100, 500), 24, 'ولا إلى أسفل');
	assert.equal(edgeScroll(13, 0, 37), 0, 'السطرُ الوحيدُ بالعرض يمرّ والإصبعُ في وسطه [T1194]');
	assert.equal(edgeScroll(4, 0, 37), -3, 'ويُمرَّر من حافته إلى أعلى');
	assert.equal(edgeScroll(33, 0, 37), 3, 'وإلى أسفل');
});
