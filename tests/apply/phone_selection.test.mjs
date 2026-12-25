// ‏[PHN-01 · T398] شريطُ التحديد على الهاتف سلوكيًّا: أزرارُه ومتى يعمل كلٌّ منها، وأقربُ كلمة، ومكانُه.
// يشغّل patches/core/mihrabSelection.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_selection.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { nearestWord, STRIP_BUTTONS, STRIP_HEIGHT, stripButtonEnabled, stripTop } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabSelection.ts')).href);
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
