// ‏[PHN-01 · T391] وضعُ الهاتف سلوكيًّا: متى يعمل، وأيُّ افتراضٍ يغلب.
// يشغّل patches/core/mihrabPhone.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_mode.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { isPhone, PHONE_CLASS, PHONE_CONTEXT, PHONE_DEFAULTS, PHONE_SOURCE, PhoneDefaults, PhonePanels, wirePhoneBack, wirePhonePanels } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabPhone.ts')).href);
const { BackActions, BackRank } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabShell.ts')).href);

const SCREENS = [
	['هاتف التجربة طولًا', true, 411, 914, true],
	['هاتف التجربة مُدارًا', true, 914, 411, true],
	['أصغر من الحدّ بواحد', true, 639, 1000, true],
	['عند الحدّ', true, 640, 1000, false],
	['جهاز لوحيّ', true, 800, 1280, false],
	['جهاز لوحيّ مُدارًا', true, 1280, 800, false],
	['هاتف مطويّ مفتوح', true, 720, 840, false],
	['نافذة حاسوب ضيّقة', false, 411, 914, false],
	['شاشة بلا مقاس', true, 0, 0, false],
];
for (const [name, mobile, width, height, expected] of SCREENS) {
	test(`${name} (${width}×${height}${mobile ? '، محمول' : ''}) ⇒ ${expected ? 'هاتف' : 'ليس هاتفًا'}`,
		() => assert.equal(isPhone(mobile, { width, height }), expected));
}

/** سجلٌّ بدلاليّة المنبع: القيمةُ لآخر مسجِّل، وحدثٌ واحدٌ لكلّ نداء، ومستمعُه ينادي keepLast كما في mihrabPhoneMode.ts.
 *  ولا يمثّل: الإزالةَ بالمصدر، ورايةَ defaultsOverrides، وذاكرةَ الافتراضات بين الجلسات. */
class FakeRegistry {
	list = []; events = 0; listener = () => { };
	getRegisteredDefaultConfigurations() { return this.list; }
	deltaConfiguration({ removedDefaults = [], addedDefaults = [] }) {
		this.list = this.list.filter(d => !removedDefaults.includes(d)).concat(addedDefaults);
		if (++this.events > 50) { throw new Error('حلقةٌ لا تنتهي'); }
		this.listener();
	}
	value(key) { return this.list.findLast(d => key in d.overrides)?.overrides[key]; }
}
function setup() {
	const registry = new FakeRegistry(), phone = new PhoneDefaults(registry);
	registry.listener = () => phone.keepLast();
	const extension = size => ({ overrides: { 'editor.fontSize': size } });
	return { registry, phone, extension };
}

test('افتراضُ الهاتف يغلب إضافةً سجّلت قبله', () => {
	const { registry, phone, extension } = setup();
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(true);
	assert.equal(registry.value('editor.fontSize'), 13);
});

test('ويغلب إضافةً سجّلت بعده، بتسجيلٍ واحدٍ له لا يتكرّر', () => {
	const { registry, phone, extension } = setup();
	phone.set(true);
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	assert.equal(registry.value('editor.fontSize'), 13);
	assert.equal(registry.list.length, 2);
	assert.equal(registry.events, 3);
});

test('ويعود افتراضُ الإضافة حين يُغادَر الوضع، ولا يرجع بعدها وحدَه', () => {
	const { registry, phone, extension } = setup();
	phone.set(true);
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(false);
	assert.equal(registry.value('editor.fontSize'), 15);
	registry.deltaConfiguration({ addedDefaults: [extension(16)] });
	assert.equal(registry.value('editor.fontSize'), 16);
});

test('والقياسُ يتكرّر مع كلّ تخطيط: تسجيلٌ واحد، ومغادرةٌ واحدةٌ تكفي', () => {
	const { registry, phone, extension } = setup();
	registry.deltaConfiguration({ addedDefaults: [extension(15)] });
	phone.set(true);
	phone.set(true);
	assert.equal(registry.events, 2);
	assert.equal(registry.list.length, 2);
	phone.set(false);
	assert.equal(registry.value('editor.fontSize'), 15);
});

test('خارجَ الوضع لا يمسّ السجلَّ', () => {
	const { registry, phone } = setup();
	phone.set(false);
	phone.keepLast();
	assert.equal(registry.events, 0);
});

test('الافتراضاتُ المعتمدة وحدَها: خطُّ المحرّر 13 والطرفيّةُ بحجمه، وشاشةُ المحرّر [T362]، وشريطُ النشاط مخفيٌّ للتنقّل السفليّ [T399]، وآخرُ سطرٍ وسطرُ المؤشّر فوق زرّ التشغيل [T365]', () =>
	assert.deepEqual(PHONE_DEFAULTS, {
		'editor.fontSize': 13, 'terminal.integrated.fontSize': 13,
		'editor.wordWrap': 'on', 'editor.wrappingIndent': 'indent', 'workbench.editor.showTabs': 'single', 'editor.glyphMargin': false, 'editor.folding': false,
		'editor.minimap.enabled': false,
		'workbench.layoutControl.enabled': false,
		'workbench.editor.useModal': 'off', 'extensions.allowOpenInModalEditor': false, 'workbench.panel.opensMaximized': 'always',
		'workbench.activityBar.location': 'hidden',
		'editor.padding.bottom': 80, 'editor.cursorSurroundingLines': 3,
	}));

test('ولا يُخفي الوضعُ ما لم يظهر بديلُه بعد: شريطُ الحالة ومركزُ الأوامر [T362]، وشريطُ النشاط يُخفى وحدَه لأنّ التنقّلَ السفليّ بديلُه [T399]', () => {
	const hiding = Object.keys(PHONE_DEFAULTS).filter(k => /^(workbench\.statusBar\.|window\.commandCenter)/.test(k));
	assert.deepEqual(hiding, [], 'مفتاحٌ يخفي جزءًا قبل بديله');
	const activity = Object.entries(PHONE_DEFAULTS).filter(([k]) => /^workbench\.activityBar\./.test(k));
	assert.deepEqual(activity, [['workbench.activityBar.location', 'hidden']], 'شريطُ النشاط يُغيَّر بغير إخفائه للتنقّل السفليّ');
});

test('ومصدرُها في صفحة الإعدادات «وضع الهاتف»', () => {
	const { registry, phone } = setup();
	phone.set(true);
	assert.equal(registry.list[0].source, 'وضع الهاتف');
	assert.equal(PHONE_SOURCE, 'وضع الهاتف');
});

test('والاسمان اللذان تبني عليهما الأوراقُ والشروط ثابتان', () =>
	assert.deepEqual([PHONE_CLASS, PHONE_CONTEXT], ['mihrab-phone', 'mihrabPhone']));

// ‏T364: شاشةٌ واحدةٌ في كلّ مرّة، على تخطيطٍ مزيّف يسجّل ما طُلب منه. والبعدُ يتغيّر كما يتغيّر بالتدوير.
function fakeLayout(visible = []) {
	const shown = new Set(visible), calls = [];
	const layout = {
		mainContainerDimension: { width: 412, height: 785 },
		isVisible: part => shown.has(part),
		setPartHidden: (hidden, part) => { calls.push(['hide', part]); if (hidden) { shown.delete(part); } else { shown.add(part); } },
		setSize: (part, size) => calls.push(['size', part, size.width, size.height]),
	};
	return { shown, calls, layout };
}
const PARTS = { sidebar: 'sidebar', panel: 'panel' };
function panels(visible = []) {
	const f = fakeLayout(visible);
	return { ...f, p: new PhonePanels(f.layout, PARTS) };
}

test('الشريطُ الجانبيّ حين يظهر يأخذ الشاشةَ كلَّها، ويُغلق اللوحة [T364]', () => {
	const { shown, calls, p } = panels(['sidebar', 'panel']);
	p.shown('sidebar');
	assert.deepEqual(calls, [['hide', 'panel'], ['size', 'sidebar', 412, 785]]);
	assert.deepEqual([...shown], ['sidebar']);
});

test('واللوحةُ حين تظهر تُغلق الشريط، ولا تُمَسّ أبعادُها: تُكبَّر بإعدادها [T364]', () => {
	const { shown, calls, p } = panels(['sidebar', 'panel']);
	p.shown('panel');
	assert.deepEqual(calls, [['hide', 'sidebar']]);
	assert.deepEqual([...shown], ['panel']);
});

test('وغيرُهما إذا ظهر لا يُغيّر شيئًا [T364]', () => {
	const { calls, p } = panels(['sidebar', 'panel']);
	p.shown('auxiliarybar');
	assert.deepEqual(calls, []);
});

test('ومع كلّ تخطيط يملأ الشريطُ الشاشةَ بأبعادها ساعتئذٍ، ولا يُفتح إن كان مغلقًا [T364]', () => {
	const open = panels(['sidebar']);
	open.p.fill();
	open.layout.mainContainerDimension = { width: 785, height: 412 };
	open.p.fill();
	assert.deepEqual(open.calls, [['size', 'sidebar', 412, 785], ['size', 'sidebar', 785, 412]]);
	const closed = panels([]);
	closed.p.fill();
	assert.deepEqual(closed.calls, []);
});

test('وبعد الاستعادة: شريطٌ ولوحةٌ ظاهران معًا يبقى منهما الشريطُ بعرض الشاشة [T364]', () => {
	const both = panels(['sidebar', 'panel']);
	both.p.restored();
	assert.deepEqual(both.calls, [['hide', 'panel'], ['size', 'sidebar', 412, 785]]);
	const panelOnly = panels(['panel']);
	panelOnly.p.restored();
	assert.deepEqual(panelOnly.calls, []);
});

// الملفّاتُ أسماءٌ، والنشطُ ما تُرجعه ‏active.
const active = name => e => e === name;

test('وطلبُ فتحٍ صار ملفُّه النشطَ يُغلق الشريطَ واللوحةَ معًا آخرَ المهمّة، ولو كان الملفَّ المفتوحَ نفسَه [T364]', () => {
	const both = panels(['sidebar', 'panel']);
	both.p.willOpen('a');
	assert.deepEqual(both.calls, [], 'أُغلق قبل آخر المهمّة');
	both.p.settle(active('a'));
	assert.deepEqual(both.calls, [['hide', 'sidebar'], ['hide', 'panel']]);
	const many = panels(['sidebar']);
	many.p.willOpen('old');
	many.p.willOpen('a');
	many.p.settle(active('a'));
	assert.deepEqual(many.calls, [['hide', 'sidebar']], 'لم يُغلق وأحدُ المطلوبين صار النشط');
	const rev = panels(['sidebar']);
	rev.p.willOpen('a');
	rev.p.willOpen('hidden');
	rev.p.settle(active('a'));
	assert.deepEqual(rev.calls, [['hide', 'sidebar']], 'لم يُغلق والظاهرُ طُلب قبل فتحٍ في الخلفية');
	const none = panels([]);
	none.p.willOpen('a');
	none.p.settle(active('a'));
	assert.deepEqual(none.calls, []);
});

test('وفتحٌ في الخلفية لا يغيّر النشطَ لا يُغلق شيئًا: إعادةُ تسمية ملفٍّ مفتوحٍ غيرِ ظاهر [T364]', () => {
	const { calls, p } = panels(['sidebar', 'panel']);
	p.willOpen('hidden');
	p.settle(active('a'));
	assert.deepEqual(calls, []);
});

test('وفتحٌ يصحبه إغلاقٌ قبله أو بعده لا يُغلق شيئًا: إغلاقُ ملفٍّ يُظهر الذي بعده [T364]', () => {
	for (const order of [['closed', 'willOpen'], ['willOpen', 'closed'], ['closed']]) {
		const { calls, p } = panels(['sidebar']);
		order.forEach(m => p[m]('a'));
		p.settle(active('a'));
		assert.deepEqual(calls, [], order.join('، '));
	}
	const { calls, p } = panels(['sidebar']);
	p.closed();
	p.settle(active('a'));
	p.willOpen('a');
	p.settle(active('a'));
	assert.deepEqual(calls, [['hide', 'sidebar']], 'الإغلاقُ في مهمّةٍ سابقة يمنع فتحَ المهمّة التالية');
	const kept = panels(['sidebar']);
	kept.p.closed();
	kept.p.willOpen('a');
	kept.p.settle(active('a'));
	kept.p.willOpen('hidden');
	kept.p.settle(active('a'));
	assert.deepEqual(kept.calls, [], 'فتحٌ صحبه إغلاقٌ بقي للمهمّة التالية فأغلق مع فتحٍ في الخلفية');
	const stale = panels(['sidebar']);
	stale.p.willOpen('hidden');
	stale.p.settle(active('a'));
	stale.p.willOpen('b');
	stale.p.settle(active('hidden'));
	assert.deepEqual(stale.calls, [], 'فتحُ مهمّةٍ سابقة يبقى في الحساب');
});

// الوصل: أحداثٌ مزيّفة تُطلَق باليد، والتأجيلُ طابورٌ يُفرَّغ باليد. وأسبابُ الإغلاق كما في المنبع (‏EditorCloseContext).
const USER_CLOSE = 0, REPLACE = 1, MOVE = 2, UNPIN = 3;
function emitter() {
	const ls = new Set();
	const event = l => { ls.add(l); return { dispose: () => ls.delete(l) }; };
	return { event, fire: e => [...ls].forEach(l => l(e)), get count() { return ls.size; } };
}
async function wired({ phone = true, visible = [] } = {}) {
	const f = fakeLayout(visible);
	const layoutE = emitter(), partE = emitter(), openE = emitter(), closeE = emitter();
	let restore;
	const queue = [];
	const state = { phone, active: 'a' };
	const layout = Object.assign(f.layout, { onDidLayoutMainContainer: layoutE.event, onDidChangePartVisibility: partE.event, whenRestored: new Promise(r => { restore = r; }) });
	const handle = wirePhonePanels({
		layout, editors: { onWillOpenEditor: openE.event, onDidCloseEditor: closeE.event }, parts: PARTS, userCloseContext: USER_CLOSE,
		isPhone: () => state.phone, isActive: e => e === state.active, defer: run => queue.push(run),
	});
	const restored = async () => { restore(); await new Promise(r => setTimeout(r, 0)); };
	const flush = () => queue.splice(0).forEach(run => run());
	return { ...f, state, handle, restored, flush, queue, layoutE, partE, openE, closeE };
}

test('الوصل: ظهورُ الشريط والتخطيطُ يملآن الشاشة، والاختفاءُ لا يُحرّك شيئًا [T364]', async () => {
	const w = await wired({ visible: ['sidebar', 'panel'] });
	w.partE.fire({ partId: 'sidebar', visible: false });
	assert.deepEqual(w.calls, []);
	w.partE.fire({ partId: 'sidebar', visible: true });
	w.layoutE.fire();
	assert.deepEqual(w.calls, [['hide', 'panel'], ['size', 'sidebar', 412, 785], ['size', 'sidebar', 412, 785]]);
});

test('الوصل: لا فتحَ يُسمع قبل الاستعادة، وبعدها يُغلق الشريطَ آخرَ المهمّة [T364]', async () => {
	const w = await wired({ visible: ['sidebar'] });
	assert.equal(w.openE.count + w.closeE.count, 0, 'يسمع الفتحَ قبل الاستعادة');
	await w.restored();
	assert.deepEqual(w.calls, [['size', 'sidebar', 412, 785]], 'الاستعادةُ لا تملأ الشريطَ الظاهر');
	w.openE.fire({ editor: 'a' });
	w.openE.fire({ editor: 'a' });
	assert.equal(w.queue.length, 1, 'تأجيلٌ لكلّ حدث لا لكلّ مهمّة');
	w.flush();
	assert.deepEqual(w.calls.at(-1), ['hide', 'sidebar']);
});

test('الوصل: إغلاقُ ملفٍّ يُظهر الذي بعده لا يُغلق الشريط [T364]', async () => {
	const w = await wired({ visible: ['sidebar'] });
	await w.restored();
	w.closeE.fire({ context: USER_CLOSE });
	w.openE.fire({ editor: 'a' });
	w.flush();
	assert.deepEqual(w.calls.filter(c => c[0] === 'hide'), []);
});

test('الوصل: ملفٌّ ثانٍ يُفتح معاينةً مكانَ الأولى يُغلق الشريط، وكذلك النقلُ وصيرورةُ غيرها معاينةً [T364]', async () => {
	for (const context of [REPLACE, MOVE, UNPIN]) {
		const w = await wired({ visible: ['sidebar'] });
		await w.restored();
		w.openE.fire({ editor: 'a' });
		w.closeE.fire({ context });
		w.flush();
		assert.deepEqual(w.calls.filter(c => c[0] === 'hide'), [['hide', 'sidebar']], `سببُ الإغلاق ${context}`);
	}
});

test('الوصل: فتحٌ في الخلفية لا يُغلق الشريط، والنشطُ يُسأل آخرَ المهمّة لا ساعةَ الطلب [T364]', async () => {
	const w = await wired({ visible: ['sidebar'] });
	await w.restored();
	w.openE.fire({ editor: 'hidden' });
	w.flush();
	assert.deepEqual(w.calls.filter(c => c[0] === 'hide'), [], 'فتحٌ في الخلفية أغلق الشريط');
	w.state.active = 'old';
	w.openE.fire({ editor: 'b' });
	w.state.active = 'b';
	w.flush();
	assert.deepEqual(w.calls.filter(c => c[0] === 'hide'), [['hide', 'sidebar']]);
});

test('الوصل: على غير الهاتف لا أثرَ لحدث، ولو كان الجهازُ هاتفًا حين وُصل [T364]', async () => {
	const w = await wired({ visible: ['sidebar', 'panel'] });
	w.state.phone = false;
	await w.restored();
	w.partE.fire({ partId: 'sidebar', visible: true });
	w.layoutE.fire();
	w.openE.fire({ editor: 'a' });
	w.flush();
	assert.deepEqual(w.calls, []);
	assert.equal(w.queue.length, 0);
});

test('الوصل: بعد التخلّص لا يُسمع شيء، ولا يُنفَّذ المؤجَّل، ولا يُسجَّل بعد الاستعادة [T364]', async () => {
	const late = await wired({ visible: ['sidebar'] });
	late.handle.dispose();
	await late.restored();
	assert.equal(late.openE.count + late.closeE.count + late.layoutE.count + late.partE.count, 0);
	const pending = await wired({ visible: ['sidebar'] });
	await pending.restored();
	pending.openE.fire({ editor: 'a' });
	pending.handle.dispose();
	pending.flush();
	assert.deepEqual(pending.calls.filter(c => c[0] === 'hide'), []);
});

// ‏T400: زرُّ الرجوع على التخطيط المزيّف نفسِه، وسجلُّ الرجوع الحقيقيّ (‏BackActions). والمنبعُ يُطلق تغيّرَ الظهور من داخل
// ‏setPartHidden (‏layout.ts)، أي من داخل ‏BackActions.run، فكذلك هنا.
function backWired({ phone = true, visible = [] } = {}) {
	const f = fakeLayout(visible);
	const layoutE = emitter(), partE = emitter(), told = [];
	const state = { phone };
	const back = new BackActions(any => told.push(any));
	const hide = f.layout.setPartHidden;
	const layout = Object.assign(f.layout, {
		onDidLayoutMainContainer: layoutE.event, onDidChangePartVisibility: partE.event,
		setPartHidden: (hidden, part) => { hide(hidden, part); partE.fire({ partId: part, visible: !hidden }); },
	});
	const handle = wirePhoneBack({ layout, back, parts: PARTS, ranks: { sidebar: BackRank.Sidebar, panel: BackRank.Panel }, isPhone: () => state.phone });
	const press = () => back.run();
	return { ...f, state, back, told, handle, press, layoutE, partE };
}

test('الرجوعُ والشريطُ الجانبيّ مفتوحٌ يغلقه فيعود المحرّر، ثمّ يخرج من التطبيق [T400]', () => {
	const w = backWired({ visible: ['sidebar'] });
	assert.deepEqual(w.told, [true], 'لم يُخبَر التطبيقُ أنّ للرجوع ما يغلقه');
	assert.equal(w.press(), true);
	assert.deepEqual(w.calls, [['hide', 'sidebar']]);
	assert.deepEqual(w.told, [true, false], 'بعد الإغلاق يبقى التطبيقُ يظنّ أنّ للرجوع ما يغلقه');
	assert.equal(w.press(), false, 'الرجوعُ الثاني لا يخرج من التطبيق');
});

test('لوحةُ الأوامر فوق الشريط الجانبيّ تُغلق قبله [T400]', () => {
	const w = backWired({ visible: ['sidebar'] });
	let quick = 0;
	const palette = w.back.add(BackRank.QuickInput, () => { quick++; palette.set(false); });
	palette.set(true);
	w.press();
	assert.deepEqual([quick, w.calls], [1, []], 'الشريطُ أُغلق قبل لوحة الأوامر');
	w.press();
	assert.deepEqual(w.calls, [['hide', 'sidebar']]);
});

test('الجزآن ظاهران معًا (من الجلسة السابقة قبل أن يُخفي T364 أحدهما): الرجوعُ يغلق اللوحةَ ثمّ الشريط [T400]', () => {
	const w = backWired({ visible: ['sidebar', 'panel'] });
	w.press();
	w.press();
	assert.deepEqual([w.calls, w.press()], [[['hide', 'panel'], ['hide', 'sidebar']], false]);
});

test('الرجوعُ يغلق اللوحة، ولوحةُ الأوامر فوقها تُغلق قبلها [T400]', () => {
	const w = backWired({ visible: ['panel'] });
	let quick = 0;
	const palette = w.back.add(BackRank.QuickInput, () => { quick++; palette.set(false); });
	palette.set(true);
	w.press();
	assert.deepEqual([quick, w.calls], [1, []], 'اللوحةُ أُغلقت قبل لوحة الأوامر');
	w.press();
	assert.deepEqual(w.calls, [['hide', 'panel']]);
	assert.equal(w.back.any, false);
});

test('ما يظهر بعد البدء يُسجَّل للرجوع: الشريطُ (من أوامر كالإضافات والتشغيل) واللوحة [T400]', () => {
	const w = backWired();
	assert.deepEqual(w.told, []);
	w.shown.add('sidebar');
	w.partE.fire({ partId: 'sidebar', visible: true });
	assert.equal(w.back.any, true);
	w.shown.delete('sidebar');
	w.shown.add('panel');
	w.partE.fire({ partId: 'panel', visible: true });
	w.press();
	assert.deepEqual(w.calls, [['hide', 'panel']]);
});

test('على الشاشة الواسعة (جهازٌ يُطوى فُتح) لا يُغلق الرجوعُ الشريط، ويعود يغلقه حين يُطوى [T400]', () => {
	const w = backWired({ visible: ['sidebar'] });
	w.state.phone = false;
	w.layoutE.fire();
	assert.equal(w.back.any, false);
	assert.equal(w.press(), false);
	assert.deepEqual(w.calls, []);
	w.state.phone = true;
	w.layoutE.fire();
	assert.equal(w.press(), true);
	assert.deepEqual(w.calls, [['hide', 'sidebar']]);
});

test('التخلّصُ يُسقط المدخلين والمستمعين [T400]', () => {
	const w = backWired({ visible: ['sidebar', 'panel'] });
	w.handle.dispose();
	assert.deepEqual([w.back.any, w.layoutE.count, w.partE.count, w.back.run()], [false, 0, 0, false]);
});
