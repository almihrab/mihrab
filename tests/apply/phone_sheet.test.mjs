// ‏[PHN-01 · T672] اللوحُ السفليّ على الهاتف سلوكيًّا: السحبُ إلى أعلى وإلى أسفل، واللمسة، وموضعُ لوح التلميح بين ما يغلقه الرجوع.
// يشغّل patches/core/mihrabSheet.ts وmihrabShell.ts وmihrabQuickRows.ts أنفسَها (بلا استيراد، فلا يلزمها بناء):
//   node --experimental-strip-types tests/apply/phone_sheet.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const core = name => join(ROOT, 'patches', 'core', name);
const { commandHint, dragSheet, dragToClose, QuickTyping, scrollAboveSheet, SHEET_DRAG, SHEET_HANDLE, SHEET_LINE_GAP, SHEET_SETTLES, SHEET_TAP, sheetAfterDrag, sheetAfterRelease, sheetAfterTap } = await import(pathToFileURL(core('mihrabSheet.ts')).href);
const { BackActions, BackRank } = await import(pathToFileURL(core('mihrabShell.ts')).href);
const { inputMessage, phoneQuickRow, QUICK_ROW_HEIGHT, quickRowPeek, quickRowSize, setInputKeyboard, setQuickRowSize } = await import(pathToFileURL(core('mihrabQuickRows.ts')).href);
const css = readFileSync(core('mihrabHoverSheet.css'), 'utf8');

test('السحبُ إلى أعلى يملأ الشاشة، وإلى أسفل ينزل من الكلّ إلى النصف ومن النصف يُغلق [T672]', () => {
	assert.equal(sheetAfterDrag('half', -SHEET_DRAG), 'full');
	assert.equal(sheetAfterDrag('full', -200), 'full');
	assert.equal(sheetAfterDrag('full', SHEET_DRAG), 'half', 'السحبُ من الكلّ يُغلق اللوح ولا يمرّ بالنصف');
	assert.equal(sheetAfterDrag('half', SHEET_DRAG), 'closed');
});

test('ما دون عتبة السحب لا يغيّر اللوح: رعشةُ إصبعٍ في لمسةٍ لا تُغلقه [T672]', () => {
	assert.equal(SHEET_DRAG, 48);
	for (const state of ['half', 'full']) {
		assert.equal(sheetAfterDrag(state, SHEET_DRAG - 1), state);
		assert.equal(sheetAfterDrag(state, -(SHEET_DRAG - 1)), state);
		assert.equal(sheetAfterDrag(state, 0), state);
	}
});

test('لمسةُ المقبض بلا سحبٍ تبدّل بين النصف والكلّ [T672]', () => {
	assert.equal(sheetAfterTap('half'), 'full');
	assert.equal(sheetAfterTap('full'), 'half');
});

test('رفعُ الإصبع: ما دون اللمسة يبدّل، وما بين اللمسة والسحب لا يغيّر شيئًا، والسحبُ يكبّر أو يصغّر أو يُغلق [T672]', () => {
	assert.equal(SHEET_TAP, 12);
	assert.ok(SHEET_TAP < SHEET_DRAG, 'عتبةُ اللمسة لا تقلّ عن عتبة السحب');
	for (const dy of [0, 11, -11]) {
		assert.equal(sheetAfterRelease('half', dy), 'full', `حركةُ ${dy} لا تُحسب لمسة`);
		assert.equal(sheetAfterRelease('full', dy), 'half', `حركةُ ${dy} لا تُحسب لمسة`);
	}
	for (const dy of [12, 47, -12, -47]) {
		assert.equal(sheetAfterRelease('half', dy), 'half', `حركةُ ${dy} تغيّر اللوح وليست لمسةً ولا سحبًا`);
		assert.equal(sheetAfterRelease('full', dy), 'full', `حركةُ ${dy} تغيّر اللوح وليست لمسةً ولا سحبًا`);
	}
	assert.equal(sheetAfterRelease('half', -48), 'full');
	assert.equal(sheetAfterRelease('full', 48), 'half');
	assert.equal(sheetAfterRelease('half', 48), 'closed');
});

test('ما اتّسع له النصفُ كلُّه لا يكبر، ويُغلق بالسحب كما كان [T687]', () => {
	for (const dy of [0, 11, -48, -300]) {
		assert.equal(sheetAfterRelease('half', dy, false), 'half', `حركةُ ${dy} تكبّر لوحًا لا يزيد فيه إلّا الفراغ`);
	}
	assert.equal(sheetAfterRelease('half', 48, false), 'closed');
	assert.equal(sheetAfterRelease('half', -48, true), 'full');
});

/** لوحٌ ورأسُه بلا متصفّح: ما يُكتب في موضعه، وحركتُه تنتهي حين نقول. */
function dragged(wire, reduced = false) {
	const seen = [], runs = [];
	const head = Object.assign(new EventTarget(), { setPointerCapture: id => seen.push(`يمسك ${id}`) });
	const sheet = { style: { translate: '' }, closest: () => reduced ? {} : null, animate: (frames, options) => { const run = { frames, options }; runs.push(run); return run; } };
	wire(head, sheet, () => seen.push(`أُغلق عند ${sheet.style.translate}`));
	const send = (type, clientY, isPrimary = true) => {
		const event = Object.assign(new Event(type, { cancelable: true }), { clientY, isPrimary, pointerId: isPrimary ? 1 : 2 });
		head.dispatchEvent(event);
		return event;
	};
	return { seen, runs, sheet, send };
}

test('اللوحُ يتبع الإصبعَ إلى أسفل وحدَه، وعند الرفع يعود أو ينزل فيُغلق أو يبقى حيث صار [T687]', () => {
	for (const [answer, to, closed] of [['same', '0 0', []], ['closed', '0 100%', ['أُغلق عند 0 100%']]]) {
		const asked = [];
		const { seen, runs, sheet, send } = dragged((head, sheet, close) => dragSheet(head, sheet, dy => { asked.push(dy); return answer; }, close));
		send('pointermove', 130);
		assert.equal(sheet.style.translate, '', 'يتحرّك بلا لمسٍ بدأ على رأسه');
		send('pointerdown', 100);
		assert.deepEqual(seen, ['يمسك 1'], 'الإصبعُ تخرج من الرأس فينقطع السحب');
		send('pointermove', 130);
		assert.equal(sheet.style.translate, '0 30px', 'اللوحُ لا يتبع الإصبع');
		send('pointermove', 60);
		assert.equal(sheet.style.translate, '', 'اللوحُ يرتفع عن أسفل الشاشة وتحته فراغ');
		send('pointermove', 170);
		send('pointerup', 170);
		assert.deepEqual(asked, [70], 'يقرّر بغير مسافة السحب');
		assert.deepEqual(runs.map(r => [r.frames, r.options.duration]), [[[{ translate: '0 70px' }, { translate: to }], SHEET_SETTLES]], 'يقفز ولا ينتقل من حيث تركته الإصبع');
		assert.equal(seen.length, 1, 'أُغلق قبل أن ينزل');
		send('pointerdown', 100);
		assert.equal(seen.length, 1, 'لمسةٌ أثناء حركته تبدأ سحبًا');
		runs[0].onfinish();
		assert.deepEqual(seen.slice(1), closed);
		assert.equal(sheet.style.translate, '', 'يُفتح ثانيةً نازلًا');
		send('pointerdown', 100);
		assert.equal(seen.at(-1), 'يمسك 1', 'لا يُسحب بعد أوّل مرّة');
	}
	assert.equal(SHEET_SETTLES, 150, 'العودةُ أبطأُ من أن تُرى جزءًا من السحب');
	const { runs, sheet, send } = dragged((head, sheet, close) => dragSheet(head, sheet, () => 'changed', close));
	send('pointerdown', 100); send('pointermove', 160); send('pointerup', 160);
	assert.deepEqual([runs.length, sheet.style.translate], [0, ''], 'لوحٌ تغيّر طولُه بقي نازلًا بمسافة السحب');
});

test('سحبٌ قطعه النظامُ يعيد اللوحَ ولا يُغلقه، والإصبعُ الثانيةُ لا شأنَ لها، ومن خفّف الحركةَ بلا انتقال [T687]', () => {
	const asked = [];
	const wire = answer => (head, sheet, close) => dragSheet(head, sheet, dy => { asked.push(dy); return answer; }, close);
	const cut = dragged(wire('closed'));
	cut.send('pointerdown', 100); cut.send('pointermove', 200); cut.send('pointercancel', 200);
	assert.deepEqual(cut.runs.map(r => r.frames[1].translate), ['0 0'], 'سحبٌ مقطوعٌ يترك اللوحَ نازلًا أو يُغلقه');
	assert.equal(typeof cut.runs[0].oncancel, 'function', 'لوحٌ أُخفي أثناء حركته يبقى نازلًا ولا يُسحب بعدها');
	cut.runs[0].oncancel();
	cut.send('pointerup', 300);
	assert.deepEqual([asked, cut.sheet.style.translate], [[], ''], 'بقيت بدايةُ سحبٍ قطعه النظام');
	const two = dragged(wire('same'));
	two.send('pointerdown', 100); two.send('pointerdown', 300, false); two.send('pointermove', 140); two.send('pointermove', 390, false);
	assert.equal(two.sheet.style.translate, '0 40px', 'الإصبعُ الثانيةُ تنقل اللوح');
	two.send('pointerup', 390, false); two.send('pointercancel', 390, false);
	assert.deepEqual([asked, two.runs.length], [[], 0], 'رفعُ الإصبع الثانية يُنهي سحبَ الأولى');
	const tapped = dragged(wire('same'));
	tapped.send('pointerdown', 100); tapped.send('pointerup', 100);
	assert.deepEqual([asked.splice(0), tapped.runs.length], [[0], 0], 'لمسةٌ بلا سحبٍ تحرّك اللوح');
	const still = dragged(wire('closed'), true);
	still.send('pointerdown', 100); still.send('pointermove', 200); still.send('pointerup', 200);
	assert.deepEqual([still.runs.length, still.seen.length, still.sheet.style.translate], [0, 2, ''], 'يتحرّك لمن خفّف الحركة، أو لا يُغلق');
});

test('رأسُ القوائم ولوحة الأوامر: سحبُه يُغلق وما دونه لا، ولمسُه لا يأخذ التركيزَ ممّا في اللوح [T366]', () => {
	for (const [dy, to] of [[SHEET_DRAG, '0 100%'], [SHEET_DRAG - 1, '0 0']]) {
		const { runs, send } = dragged(dragToClose);
		assert.ok(send('mousedown', 100).defaultPrevented, 'لمسُ الرأس يأخذ التركيزَ فيُغلق المنبعُ اللوح');
		send('pointerdown', 100); send('pointermove', 100 + dy); send('pointerup', 100 + dy);
		assert.equal(runs[0].frames[1].translate, to, `سحبُ ${dy} يُغلق أو لا يُغلق بخلاف العتبة`);
	}
});

test('سطرُ المؤشّر يبقى ظاهرًا فوق اللوح، ولا يتحرّك المحرّرُ إن كان ظاهرًا [T687]', () => {
	assert.equal(scrollAboveSheet(50, 400, 100, 26), 0, 'سطرٌ ظاهرٌ يقفز');
	assert.equal(scrollAboveSheet(50, 400, 50, 26), 0, 'أوّلُ سطرٍ ظاهرٍ يقفز');
	assert.equal(scrollAboveSheet(50, 400, 400 - SHEET_LINE_GAP - 26, 26), 0);
	assert.notEqual(scrollAboveSheet(50, 400, 400 - SHEET_LINE_GAP - 25, 26), 0, 'السطرُ يلاصق اللوح');
	const moved = scrollAboveSheet(50, 400, 600, 26);
	assert.equal(600 - moved, 212, 'السطرُ ليس في وسط ما بقي من المحرّر');
	assert.equal(20 - scrollAboveSheet(50, 400, 20, 26), 212, 'سطرٌ مُرِّر فوق المحرّر لا يعود');
	assert.equal(scrollAboveSheet(390, 400, 395, 26), 0, 'يُمرَّر محرّرٌ لم يبق منه ما يتّسع لسطر');
});

test('لوحُ التلميح يغلقه الرجوعُ قبل الشريط واللوحة، وبعد لوحة الأوامر والقوائم [T672]', () => {
	assert.ok(BackRank.Panel < BackRank.Hover && BackRank.Hover < BackRank.QuickInput, `رتبةُ التلميح ${BackRank.Hover} في غير موضعها`);
	assert.ok(BackRank.Selection < BackRank.Output && BackRank.Output < BackRank.Hover, 'الرجوعُ يغلق ما تحت لوح التلميح قبله [T700]');
	const back = new BackActions(() => { });
	const closed = [];
	const entries = {};
	for (const [name, rank] of [['sidebar', BackRank.Sidebar], ['hover', BackRank.Hover], ['quick', BackRank.QuickInput]]) {
		entries[name] = back.add(rank, () => { closed.push(name); entries[name].set(false); });
		entries[name].set(true);
	}
	back.run(); back.run(); back.run();
	assert.deepEqual(closed, ['quick', 'hover', 'sidebar']);
});

test('اللوحُ بين ربع الشاشة ونصفِها، وكلُّها إلّا رأسَها، فوق الشريط السفليّ، ورأسُه وأزرارُه بهدف لمسٍ 48 [T672]', () => {
	assert.equal(SHEET_HANDLE, 48);
	assert.match(css, /\.mihrab-hover-sheet \{[^}]*bottom: 0;[^}]*max-height: 50%;/, 'اللوحُ في غير أسفل المنضدة أو يتجاوز نصفَها');
	assert.match(css, /\.monaco-workbench > \.mihrab-hover-sheet \{[^}]*min-height: 25%;/, 'اللوحُ يقفز حين يحلّ التلميحُ محلَّ «جارٍ التحميل» [T687]');
	assert.doesNotMatch(css, /\.mihrab-hover-sheet \{[^}]*[^-]height: \d/, 'اللوحُ بارتفاعٍ ثابتٍ لا بأقصى، فتلميحٌ قصيرٌ في لوحٍ أغلبُه فارغ');
	assert.match(css, /\.mihrab-hover-sheet\.full \{\s*height: calc\(100% - 48px\);\s*max-height: calc\(100% - 48px\);/, 'اللوحُ المكبَّر يغطّي رأسَ المنضدة أو لا يكبر');
	assert.match(css, /\.mihrab-hover-sheet > \.body \{[^}]*position: relative;/, 'جسمُ اللوح مطلقُ الموضع كتلميح المنبع، فيخرج من اللوح ويبقى اللوحُ برأسه');
	assert.match(css, /> \.handle \{[^}]*touch-action: none;/, 'المتصفّحُ يأخذ سحبَ المقبض فلا يصل رفعُ الإصبع');
	assert.match(css, /> \.head \{[^}]*height: 48px;/, 'رأسُ اللوح أضيقُ من إصبع');
	assert.match(css, /> \.title \{\s*overflow: hidden;[^}]*line-height: 1\.6;[^}]*text-overflow: ellipsis;/, 'كلمةٌ طويلةٌ تخرج من الرأس، أو يُقصّ أسفلُ حروفها بالخطّ الكبير [T687]');
	assert.match(css, /> \.close \{[^}]*width: 48px;\s*height: 48px;/, 'زرُّ الإغلاق أصغرُ من إصبع');
	assert.match(css, /\.status-bar \.actions > \.action-container \{\s*min-height: 48px;/, 'أزرارُ الإصلاح السريع أصغرُ من إصبع');
	assert.match(css, /\.status-bar \.actions \{\s*align-items: center;[^}]*padding: 0 12px;/, 'أزرارُ التلميح على سطرين، أو ملتصقةٌ بالحافة [T700]');
	assert.match(css, /\.hover-contents:not\(\.html-hover-contents\) \{\s*padding: 4px 12px;/, 'نصُّ التلميح ملتصقٌ بالحافة [T700]');
	assert.match(css, /\.verbosity-actions-inner \{\s*display: flex;/, '«+» فوق «−» [T700]');
	assert.match(css, /\.verbosity-actions-inner > \.codicon\[class\] \{[^}]*width: 48px;\s*height: 48px;/, '«+» و«−» أصغرُ من إصبع [T700]');
	const z = (text, sel) => [...new RegExp(sel + ' \\{([^}]*)\\}').exec(text)[1].matchAll(/z-index: (\d+);/g)].map(m => Number(m[1])).at(-1);
	const nav = z(readFileSync(core('mihrabPhoneNav.css'), 'utf8'), '\\.mihrab-phone-nav');
	assert.ok(z(css, '\\.mihrab-hover-sheet') > nav, 'اللوحُ تحت الشريط السفليّ');
	assert.ok(z(css, '\\.mihrab-hover-sheet') > z(css, '\\.mihrab-sheet-scrim'), 'اللوحُ تحت ستاره، فلمسُه يُغلقه');
	assert.match(css, /pre,\s*[^{]*code \{\s*direction: ltr;/, 'الشيفرةُ في اللوح من اليمين');
	assert.match(css, /\.picked-color-presentation \{\s*direction: ltr;/, 'رمزُ اللون في المنتقي من اليمين');
	assert.match(css, /\.body a \{\s*color: var\(--vscode-textLink-foreground\);/, 'روابطُ اللوح بلون المتصفّح لا السمة: قاعدةُ المنبع معلّقةٌ بالمحرّر');
	assert.match(css, /\.body code \{\s*background-color: var\(--vscode-textCodeBlock-background\);/, 'الشيفرةُ المضمّنة في اللوح بلا خلفيّتها');
});

test('الاختيارُ السريع: لوحةُ المفاتيح لما يُكتب فيه، ولما يُختار منه بعد لمس حقله وحتّى يُغلق [T366]', () => {
	const typing = new QuickTyping();
	assert.equal(typing.shown(true), true, 'حقلُ الكتابة بلا لوحة مفاتيح');
	assert.equal(typing.shown(false), false, 'انفتحت لوحةُ المفاتيح لما يُختار منه ولم يُلمس حقلُه');
	typing.touched();
	assert.equal(typing.shown(false), true, 'أُغلقت لوحةُ المفاتيح وصاحبُها يكتب حين تبدّلت القائمة');
	typing.hidden();
	assert.equal(typing.shown(false), false, 'لمسةٌ في لوحٍ أُغلق فتحت لوحةَ المفاتيح للتالي');
});

test('حقلُ الأوامر يقول إنّه يُلمس ما دامت لوحةُ المفاتيح مغلقةً ولم يُكتب فيه شيء، ولا يقوله غيرُه [T917]', () => {
	assert.equal(commandHint('>', false), 'المس هنا لتبحث عن أمر');
	assert.equal(commandHint('>', true), undefined, 'النصُّ باقٍ ولوحةُ المفاتيح مفتوحة');
	for (const value of ['>git', '> ', '', '@', undefined]) {
		assert.equal(commandHint(value, false), undefined, `«${value}» ليس حقلَ أوامرَ فارغًا، والنصُّ فوقه`);
	}
});

test('حقلُ الإدخال على الهاتف لا يذكر مفتاحًا ليس في لوحته، وبلا جوابٍ نصُّ المنبع [T977]', () => {
	const upstream = "اسم الملف (اضغط 'Enter' للتأكيد)";
	assert.equal(inputMessage('اسم الملف', upstream), upstream, 'الحاسوبُ فقد نصَّ المنبع');
	setInputKeyboard(() => false);
	assert.equal(inputMessage('اسم الملف', upstream), 'اسم الملف', 'الهاتفُ يذكر Enter');
	assert.equal(inputMessage(undefined, upstream), '', 'حقلٌ بلا شرحٍ يعرض ما قبله');
	setInputKeyboard(() => true);
	assert.equal(inputMessage('اسم الملف', upstream), upstream, 'جهازٌ خرج من وضع الهاتف بقي بلا نصّ المنبع');
});

test('صفُّ الاختيار السريع 48 على الأقلّ ويكبر مع خطّ النظام، وتنتهي قائمتُه في نصف صفّ، وبلا جوابٍ ارتفاعُ المنبع [T366]', () => {
	assert.equal(QUICK_ROW_HEIGHT, 48, 'أقصرُ صفٍّ ليس هدفَ اللمس');
	assert.equal(phoneQuickRow(22 * 1.3, 1.3), phoneQuickRow(22, 1.3), 'صفُّ الشجرة ضُرب في الخطّ مرّتين');
	assert.deepEqual([22, 44].map(h => phoneQuickRow(h, 1)), [48, 48], 'صفٌّ أقصرُ من إصبع');
	assert.deepEqual([22, 44].map(h => phoneQuickRow(h, 1.3)), [57, 57], 'السطران لا يسعهما الصفُّ بالخطّ الكبير، أو اختلف ارتفاعُ الصفوف');
	assert.deepEqual([22, 44].map(h => phoneQuickRow(h, 0.85)), [48, 48], 'خطٌّ صغيرٌ صغّر هدفَ اللمس');
	assert.deepEqual([1, 1.3].map(s => phoneQuickRow(30, s)), [30, 39], 'عنوانٌ لا يُلمس بارتفاع صفٍّ يُلمس، أو لا يكبر');
	assert.deepEqual([...[22, 30, 44].map(quickRowSize), quickRowPeek()], [22, 30, 44, 6], 'ارتفاعُ المنبع تغيّر قبل أن يضع الهاتفُ جوابَه');
	setQuickRowSize(h => phoneQuickRow(h, 1));
	assert.equal(quickRowSize(22), 48, 'جوابُ الهاتف لا يبلغ القائمة');
	assert.equal(quickRowPeek(), 24, 'القائمةُ تنتهي عند حدّ صفّ، فلا يُعلم أنّ تحتها غيرَها');
	setQuickRowSize(h => phoneQuickRow(h, 1.3));
	assert.equal(quickRowPeek(), 29, 'ما يظهر من الصفّ التالي لا يكبر معه');
	setQuickRowSize(h => h);
	assert.deepEqual([quickRowSize(22), quickRowPeek()], [22, 6], 'صفٌّ بقي كبيرًا بعد أن خرج الجهازُ من وضع الهاتف');
});
