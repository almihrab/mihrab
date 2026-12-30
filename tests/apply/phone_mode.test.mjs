// ‏[PHN-01 · T391] وضعُ الهاتف سلوكيًّا: متى يعمل، وأيُّ افتراضٍ يغلب، وكم يكبر الخطُّ بإصبعين.
// يشغّل patches/core/mihrabPhone.ts وmihrabPinch.ts وmihrabNames.ts أنفسَها (بلا استيراد، فلا يلزمها بناء):
//   node --experimental-strip-types tests/apply/phone_mode.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { isLargeText, isPhone, isSideBySide, LARGE_TEXT_CLASS, phoneDefaults, PHONE_CLASS, PHONE_CONTEXT, PHONE_DEFAULTS, PHONE_SOURCE, PhoneDefaults, PhonePanels, TEXT_SCALE_VARIABLE, textScale, wirePhoneBack, wirePhonePanels, wirePhoneDeleteUndo, deletedMessage, messageName, DELETE_UNDO_MAX_SIZE, PHONE_NOTIFICATION_ROW_HEIGHT, PhoneNotificationRow, PHONE_ROW_HEIGHT, PHONE_ROWS_CLASS, once, rowSize, wirePhoneRowMenu, ROW_MENU_SWALLOWED, ROW_MENU_SLOP, PHONE_FILE_MENU, PHONE_EXPLORER_TITLE_MENU, MOVE_FOLDERS_MAX, listFolders, phoneMoveTo, phonePreviousVersions, restorableBySize, PhoneMenuPages, PHONE_EXPLORER_MENU, phoneExplorerMenu, menuPeek } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabPhone.ts')).href);
const { BackActions, BackRank } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabShell.ts')).href);
const { Pinch, PINCH_SLOP, storedZoom, ZOOM_MAX, ZOOM_MIN, zoomScale } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabPinch.ts')).href);
const { buttonName, NAME_EDGE, NAME_GAP, namePlace } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabNames.ts')).href);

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

test('بالعرض يتجاوران: بمكان المنضدة لا بوضع الجهاز [T409]', () => {
	for (const [name, width, height, expected] of [
		['مُدارًا', 914, 387, true], ['مُدارًا ولوحةُ المفاتيح مفتوحة', 914, 150, true], ['أصغرُ هاتفٍ مُدارًا', 592, 336, true],
		['بالطول', 411, 890, false], ['بالطول ولوحةُ المفاتيح مفتوحة', 411, 380, false], ['نصفُ الشاشة بالطول', 411, 400, false], ['مربّع', 700, 700, false],
	]) {
		assert.equal(isSideBySide(width, height), expected, name);
	}
});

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
	phone.announce();
	assert.equal(registry.events, 0);
});

test('من أعاد المنبعُ حجمَ نصّه: تُسجَّل الافتراضاتُ ثانيةً مرّةً واحدة، وتبقى الأخيرة [T410]', () => {
	const { registry, phone, extension } = setup();
	phone.set(true);
	registry.deltaConfiguration({ addedDefaults: [extension(20)] });
	const { events } = registry, { length } = registry.list;
	phone.announce();
	assert.deepEqual([registry.events - events, registry.list.length, registry.value('editor.fontSize')], [1, length, 13]);
});

test('الافتراضاتُ المعتمدة وحدَها: خطُّ المحرّر 13 والطرفيّةُ 11 [T1188]، وشاشةُ المحرّر [T362]، وشريطُ النشاط مخفيٌّ للتنقّل السفليّ [T399]، وآخرُ سطرٍ وسطرُ المؤشّر فوق زرّ التشغيل [T365]، وشاشةُ التغييرات [T367]', () =>
	assert.deepEqual(PHONE_DEFAULTS, {
		'editor.fontSize': 13, 'terminal.integrated.fontSize': 11,
		'editor.wordWrap': 'on', 'editor.wrappingIndent': 'indent', 'workbench.editor.showTabs': 'none', 'editor.glyphMargin': false, 'editor.folding': false,
		'editor.minimap.enabled': false,
		'workbench.layoutControl.enabled': false, 'workbench.statusBar.visible': false, 'window.commandCenter': false, 'window.menuBarVisibility': 'hidden', 'workbench.editor.editorActionsLocation': 'hidden', 'breadcrumbs.enabled': false,
		'scm.showActionButton': false, 'scm.alwaysShowActions': true, 'git.showInlineOpenFileAction': false, 'git.enableSmartCommit': true,
		'git.useEditorAsCommitInput': false, 'git.confirmSync': false, 'git.openAfterClone': 'always', 'diffEditor.hideUnchangedRegions.enabled': true,
		'workbench.editor.useModal': 'off', 'extensions.allowOpenInModalEditor': false, 'workbench.panel.opensMaximized': 'always',
		'workbench.activityBar.location': 'hidden',
		'editor.padding.bottom': 80, 'editor.cursorSurroundingLines': 3,
		'workbench.view.alwaysShowHeaderActions': true, 'explorer.enableDragAndDrop': false, // إدارةُ الملفّات [T401]
		'workbench.tree.indent': 12, // إزاحةُ المستوى [T752]
		'workbench.startupEditor': 'none', 'workbench.tips.enabled': false, // شاشةُ البداية [T404]
		'workbench.sideBar.experimental.fontSize': 13, 'workbench.bottomPane.experimental.fontSize': 13, 'workbench.tabs.experimental.fontSize': 13, 'workbench.statusBar.experimental.fontSize': 12,
	}));

test('ولا يُخفي الوضعُ إلّا ما ظهر بديلُه: شريطُ النشاط للتنقّل السفليّ [T399]، وشريطُ الحالة لصفحة «الحالة» في لوح النقاط [T623]', () => {
	const hidden = part => Object.entries(PHONE_DEFAULTS).filter(([k]) => k.startsWith(`workbench.${part}.`) && !k.endsWith('.fontSize'));
	assert.deepEqual(hidden('statusBar'), [['workbench.statusBar.visible', false]]);
	assert.deepEqual(hidden('activityBar'), [['workbench.activityBar.location', 'hidden']], 'شريطُ النشاط يُغيَّر بغير إخفائه للتنقّل السفليّ');
});

test('نصُّ الواجهة يتبع خطَّ النظام بين 0.85 و1.3، وفوقه تغيب أسماءُ التنقّل [T410]', () => {
	assert.deepEqual([0.5, 1, 1.15, 1.3, 2].map(textScale), [0.85, 1, 1.15, 1.3, 1.3]);
	assert.deepEqual([1, 1.3, 1.31, 2].map(isLargeText), [false, false, true, true]);
	const big = phoneDefaults(2);
	assert.deepEqual(['sideBar', 'bottomPane', 'tabs', 'statusBar'].map(part => big[`workbench.${part}.experimental.fontSize`]), [17, 17, 17, 16], 'أجزاءُ المنضدة لا تعيد قراءةَ حجمها');
	const css = name => readFileSync(join(ROOT, 'patches', 'core', name), 'utf8');
	// كلُّ نصٍّ في أوراقنا يُضرب، وما بقي بمقاسٍ ثابتٍ أيقونات.
	for (const name of ['mihrabPhoneNav.css', 'mihrabKeyRow.css', 'mihrabSelectionStrip.css', 'mihrabSuggestStrip.css', 'mihrabRunView.css', 'mihrabCommitBar.css']) {
		for (const [rule, selector] of css(name).matchAll(/([^{}]*)\{[^{}]*font-size: \d+px;/g)) {
			assert.match(selector, /codicon|action-label/, `نصٌّ بحجمٍ ثابتٍ في ${name}: ${rule.trim().slice(0, 90)}`);
		}
	}
	assert.ok(css('mihrabRunView.css').includes(`* var(${TEXT_SCALE_VARIABLE}, 1))`));
	assert.match(css('mihrabPhoneNav.css'), new RegExp(`\\.${LARGE_TEXT_CLASS} \\.mihrab-phone-nav \\.label \\{\\s*display: none;`), 'اسمٌ مقصوصٌ تحت أيقونته');
	for (const [px, parts] of [[12, ['.part.banner', '.title-label h2', '.dialog-buttons .monaco-button']], [13, ['.search-label', '.label-container', '.context-view.fixed', '.notification-list-item', '.monaco-dialog-box', '.dialog-message']]]) {
		const [, selectors] = css('mihrabPhoneNav.css').match(new RegExp(`((?:\\.mihrab-phone [^{},]*,\\s*)*\\.mihrab-phone [^{},]*)\\{\\s*font-size: calc\\(${px}px \\* var\\(${TEXT_SCALE_VARIABLE}, 1\\)\\) !important;`)) ?? [];
		assert.deepEqual(parts.filter(part => !selectors?.split(',').some(selector => selector.trim().endsWith(part))), [], 'نصٌّ في المنبع لا يتبع خطَّ النظام');
	}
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

// ‏[T401] إشعارُ «تراجع» بعد الحذف: يُعرض لما يعيده التراجعُ وحده من حذف المستكشف، ويُغلق مع أيّ عمليّةٍ تالية.
const DELETE = 1, CREATE = 0;
function undoWired({ phone = true, stats = {} } = {}) {
	const state = { phone, explorer: true, shown: [], closed: 0, undone: 0, revealed: [], deferred: [], participant: undefined, listeners: [], warnings: 0 };
	const w = {
		files: {
			addFileOperationParticipant: p => { state.participant = p; return { dispose: () => { state.participant = undefined; } }; },
			onDidRunWorkingCopyFileOperation: l => { state.listeners.push(l); return { dispose: () => { state.listeners = state.listeners.filter(x => x !== l); } }; },
		},
		deleteOperation: DELETE,
		stat: async r => { if (stats[r] === 'gone') { throw new Error('لا ملف'); } return stats[r] ?? { isDirectory: false, size: 10 }; },
		name: r => r.split('/').pop(),
		notify: (message, action) => { const n = { message, action, open: true, close: () => { if (n.open) { n.open = false; state.closed++; } } }; state.shown.push(n); return n; },
		fromExplorer: () => state.explorer,
		undo: async () => { await null; state.undone++; },
		reveal: r => { state.revealed.push([r, state.undone]); },
		defer: run => { state.deferred.push(run); },
		isPhone: () => state.phone,
	};
	const handle = wirePhoneDeleteUndo(w);
	// كما في المنبع: مصفوفةٌ واحدةٌ للمشارك والحدث، وخطأُ المشارك يُسجَّل ولا يوقف العمليّة (‏workingCopyFileOperationParticipant.ts).
	const participate = async (files, operation, undoInfo) => {
		try { await state.participant?.participate(files, operation, undoInfo); } catch { state.warnings++; }
	};
	const announce = (operation, files) => state.listeners.forEach(l => l({ operation, files }));
	const flush = () => state.deferred.splice(0).forEach(run => run());
	const run = async (operation, targets, undoInfo) => {
		const files = targets.map(target => ({ target }));
		await participate(files, operation, undoInfo);
		announce(operation, files);
		flush();
	};
	return { state, handle, run, participate, announce, flush };
}

test('حذفُ ملفٍّ على الهاتف ⇐ إشعارٌ باسمه فيه «تراجع»، ولمسُه يتراجع عن الحذف ويُغلق الإشعار [T401]', async () => {
	const { state, run } = undoWired();
	await run(DELETE, ['/ws/b.txt']);
	assert.deepEqual(state.shown.map(n => [n.message, n.action.label]), [['حُذف \u2068b.txt\u2069', 'تراجع']]);
	await state.shown[0].action.run();
	assert.deepEqual([state.undone, state.shown[0].open], [1, false]);
	assert.deepEqual(state.revealed, [['/ws/b.txt', 1]], 'الملفُّ العائد لا يُحدَّد، أو يُحدَّد قبل أن يعود [T734]');
});

test('لا «تراجع» لما لا يعيده التراجع: مجلّدٌ بين المحذوفات، أو ملفٌّ أكبر من الحدّ، أو ملفٌّ لا يُقرأ [T401]', async () => {
	for (const stats of [{ '/ws/lib': { isDirectory: true } }, { '/ws/big': { isDirectory: false, size: DELETE_UNDO_MAX_SIZE + 1 } }, { '/ws/big': 'gone' }]) {
		const { state, run } = undoWired({ stats });
		await run(DELETE, ['/ws/a.js', Object.keys(stats)[0]]);
		assert.deepEqual([state.shown, state.warnings], [[], 0], JSON.stringify(stats));
	}
	const { state, run } = undoWired({ stats: { '/ws/edge': { isDirectory: false, size: DELETE_UNDO_MAX_SIZE } } });
	await run(DELETE, ['/ws/edge']);
	assert.equal(state.shown.length, 1, 'ملفٌّ بالحدّ تمامًا يعيده التراجع');
});

test('لا إشعار على غير الهاتف، ولا للتراجع نفسِه، ولا لغير الحذف، ولا لحذفٍ بلا ملفّات [T401]', async () => {
	const desk = undoWired({ phone: false });
	await desk.run(DELETE, ['/ws/b.txt']);
	assert.equal(desk.state.shown.length, 0, 'إشعارٌ على الحاسوب');
	const undoing = undoWired();
	await undoing.run(DELETE, ['/ws/b.txt'], { isUndoing: true });
	assert.equal(undoing.state.shown.length, 0, 'إشعارٌ للتراجع نفسِه');
	const create = undoWired();
	await create.run(CREATE, ['/ws/c.txt']);
	assert.equal(create.state.shown.length, 0, 'إشعارٌ لغير الحذف');
	const empty = undoWired();
	await empty.run(DELETE, []);
	assert.equal(empty.state.shown.length, 0, 'إشعارٌ لحذفٍ بلا ملفّات');
});

test('حذفٌ من غير المستكشف (إضافة أو محادثة) لا إشعارَ له، ولا يتراجع اللمسُ إن تغيّر آخرُ عناصر المستكشف [T401]', async () => {
	const other = undoWired();
	other.state.explorer = false;
	await other.run(DELETE, ['/ws/x.py']);
	assert.equal(other.state.shown.length, 0, '«تراجع» عن حذفٍ لا يعيده مصدرُ المستكشف: يعيد عمليّةً قديمةً للمستكشف');
	const late = undoWired();
	await late.run(DELETE, ['/ws/b.txt']);
	late.state.explorer = false;
	await late.state.shown[0].action.run();
	assert.deepEqual([late.state.undone, late.state.shown[0].open], [0, false], 'اللمسُ يتراجع عن غير هذا الحذف');
	assert.deepEqual(late.state.revealed, [], 'يُحدَّد ملفٌّ لم يعد [T734]');
});

test('الإشعارُ لحذف هذه الملفّات نفسِها: حدثُ عمليّةٍ أخرى لا يعرض أسماءَها، وعمليّةٌ قبل التأجيل تُلغيه [T401]', async () => {
	const mixed = undoWired();
	const mine = [{ target: '/ws/a.js' }];
	await mixed.participate(mine, DELETE);
	mixed.announce(DELETE, [{ target: '/ws/b.txt' }]);
	mixed.flush();
	assert.equal(mixed.state.shown.length, 0, 'حدثُ حذفٍ آخر يأخذ أهليّةَ هذا الحذف وأسماءَه');
	const raced = undoWired();
	const files = [{ target: '/ws/a.js' }];
	await raced.participate(files, DELETE);
	raced.announce(DELETE, files);
	raced.announce(CREATE, [{ target: '/ws/c.txt' }]);
	raced.flush();
	assert.equal(raced.state.shown.length, 0, 'إشعارٌ عن حذفٍ جاءت بعده عمليّةٌ قبل أن يُعرض');
});

test('عمليّةٌ تالية تُغلق الإشعار، فلا يبقى «تراجع» عن حذفٍ قديم؛ وحذفٌ جديدٌ يحلّ محلَّه [T401]', async () => {
	const { state, run } = undoWired();
	await run(DELETE, ['/ws/a.js']);
	await run(CREATE, ['/ws/d.md']);
	assert.deepEqual([state.shown[0].open, state.closed], [false, 1]);
	await run(DELETE, ['/ws/b.txt', '/ws/c.txt', '/ws/d.md', '/ws/e.md']);
	assert.deepEqual([state.shown.length, state.shown[1].message], [2, 'حُذفت 4 ملفات: \u2068b.txt\u2069، \u2068c.txt\u2069، \u2068d.md\u2069…']);
});

test('نصُّ الإشعار: اسمٌ واحد، أو العددُ وثلاثةُ أسماءٍ على الأكثر ثمّ «…» [T401][T734]', () => {
	assert.equal(deletedMessage(['a.js']), 'حُذف \u2068a.js\u2069', 'اسمٌ غيرُ معزول الاتّجاه [T1098][T734]');
	assert.equal(deletedMessage(['a.js', 'b.js']), 'حُذف ملفان: \u2068a.js\u2069، \u2068b.js\u2069', 'الاثنان لا يُقالان «ملفان» [T734]');
	assert.equal(deletedMessage(['a', 'b', 'c']), 'حُذفت 3 ملفات: \u2068a\u2069، \u2068b\u2069، \u2068c\u2069');
	assert.equal(deletedMessage(['a', 'b', 'c', 'd']), 'حُذفت 4 ملفات: \u2068a\u2069، \u2068b\u2069، \u2068c\u2069…');
	assert.equal(deletedMessage(['my-file.test.js']), 'حُذف \u2068my\u2060-\u2060file.test.js\u2069', 'الاسمُ ينكسر عند شرطته في إشعار الحذف [T1098]');
	assert.equal(messageName('ملف-أ-ب.md'), '\u2068ملف\u2060-\u2060أ\u2060-\u2060ب.md\u2069', 'شرطةٌ بلا وصلٍ ينكسر عندها الاسم [T1098]');
	assert.equal(messageName('a\u2069\u202Eb.md'), '\u2068a\uFFFD\uFFFDb.md\u2069', 'محرفُ اتّجاهٍ في الاسم بقي [SEC-14]');
	const spoof = /^const BIDI_SPOOF_RE = \/(\[.*\])\/;$/m.exec(readFileSync(join(ROOT, 'extensions', 'mihrab-welcome', 'validate-name.js'), 'utf8'));
	assert.ok(spoof, 'قائمةُ الإضافة ليست حيث يقرؤها الاختبار [SEC-14]');
	const listed = new RegExp(spoof[1]), chars = Array.from({ length: 0x10000 }, (_, i) => String.fromCharCode(i));
	assert.deepEqual(chars.filter(c => messageName(c) === '\u2068\uFFFD\u2069' && c !== '\uFFFD').map(c => c.charCodeAt(0).toString(16)),
		chars.filter(c => listed.test(c) && !'\u200C\u200D'.includes(c)).map(c => c.charCodeAt(0).toString(16)), 'القائمتان افترقتا [SEC-14]');
	const many = n => deletedMessage(Array.from({ length: n }, () => 'a')).split(':')[0];
	assert.deepEqual([10, 11, 12, 99, 100, 102, 103, 111].map(many), ['حُذفت 10 ملفات', 'حُذف 11 ملفًا', 'حُذف 12 ملفًا', 'حُذف 99 ملفًا', 'حُذف 100 ملف', 'حُذف 102 ملف', 'حُذفت 103 ملفات', 'حُذف 111 ملفًا'], 'العددُ ومعدودُه لا يتّفقان [T734]');
});

test('التخلّصُ يُسقط المشاركَ والمستمعَ ويُغلق الإشعار، ولا يعرض إشعارًا مؤجَّلًا [T401]', async () => {
	const { state, handle, run } = undoWired();
	await run(DELETE, ['/ws/a.js']);
	const pending = undoWired();
	const files = [{ target: '/ws/b.txt' }];
	await pending.participate(files, DELETE);
	pending.announce(DELETE, files);
	pending.handle.dispose();
	pending.flush();
	handle.dispose();
	assert.deepEqual([state.participant, state.listeners.length, state.shown[0].open, pending.state.shown.length], [undefined, 0, false, 0]);
});

test('ورقةُ الهاتف: بنودُ القوائم 48 بلا اختصارات، وزرّا الإشعار 48، تحت صنف الهاتف وحدَه، ويغلب متغيّرَ الزجاج [T401]', () => {
	const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhone.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	const rule = /^\.monaco-workbench\.mihrab-phone \{([^}]*)\}/m.exec(css);
	assert.ok(rule, 'لا قاعدةَ على المنضدة تحت صنف الهاتف');
	assert.match(rule[1], /--mihrab-menu-item-height: 48px;/, 'بندٌ أقصرُ من إصبع');
	assert.match(rule[1], /--mihrab-glass-menu-item-height: 48px !important;/, 'الزجاجُ يعيد البندَ إلى ارتفاعه (قيمتُه بمحدِّدٍ أقوى)');
	assert.match(rule[1], /--mihrab-menu-keybinding-display: none;/, 'اختصاراتُ لوحة المفاتيح في قوائم الهاتف');
	const body = sel => new RegExp('^' + sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ' \\{([^}]*)\\}', 'm').exec(css)?.[1] ?? '';
	const item = '.monaco-workbench.mihrab-phone .notifications-list-container .notification-list-item';
	assert.match(body(item + ' .notification-list-item-buttons-container .monaco-button'), /\bheight: 48px;/, '«تراجع» أقصرُ من إصبع');
	const close = body(item + ' .notification-list-item-toolbar-container .action-label');
	assert.match(close, /\bwidth: 48px;[\s\S]*\bheight: 48px;/, 'زرُّ الإغلاق أصغرُ من إصبع');
	assert.match(close, /margin: -13px 0;/, 'زرُّ الإغلاق ينزل عن سطر الرسالة أو يمدّ صفَّها');
	const helper = '.monaco-workbench.mihrab-phone .notifications-list-container .notification-offset-helper', measure = body(helper);
	assert.match(measure, /box-sizing: border-box;/, 'حشوُ صندوق القياس لا يُضيّقه [T804]');
	for (const actions of [1, 2, 3]) { // الإغلاقُ وحدَه، ومعه الترسُ أو الطيّ، والثلاثة
		const upstream = 450 - (10 + 30 + actions * 30 - Math.max(actions - 1, 0) * 4); // كما في notificationsViewer.ts، وعقدُه في patches/manifest.py
		const extra = 26 + (actions - 1) * (48 + 6 + 4 - (30 - 4)); // زرُّ الهاتف 48 وحشوُه 6 وهامشُه 4، والمنبعُ يحسبه 26
		const rule = actions === 1 ? measure : body(`${helper}[style*="width: ${upstream}px"]`);
		assert.ok(rule.includes(`padding-inline-end: calc(450px - min(450px, 100vw - 16px) + ${extra}px);`), `إشعارٌ أزرارُ شريطه ${actions} يُقاس على عرض الحاسوب فيُقصّ زرُّه [T804]`);
	}
	assert.match(measure, /font-size: calc\(13px \* var\(--mihrab-text-scale, 1\)\);/, 'الإشعارُ يُقاس بخطٍّ أصغرَ من خطّه فيُقصّ زرُّه [T804]');
	assert.match(measure, /padding-bottom: max\(0px, \(var\(--mihrab-text-scale, 1\) - 1\) \* 22px\);/, 'بالخطّ الكبير ينقص ارتفاعُ الإشعار عن أسطره [T734]');
	assert.ok(PHONE_NOTIFICATION_ROW_HEIGHT >= 48, 'صفُّ الإشعار أقصرُ من زرّ إغلاقه');
	const pad = sel => Number(/padding-block: (\d+)px;/.exec(body(sel))?.[1]), row = item.replace(' .notification-list-item', ' .monaco-list-row .notification-list-item'), gap = pad(row + ':has(.notification-list-item-buttons-container > *)');
	assert.equal(2 * PHONE_NOTIFICATION_ROW_HEIGHT - 22 - 48, 3 * gap, 'ما فوق الرسالة وما بينها وبين الزرّ وما تحته لا يتساوى [T734]');
	assert.equal(PHONE_NOTIFICATION_ROW_HEIGHT - 22, 2 * pad(row), 'رسالةٌ بلا زرٍّ ليست في وسط صفّها [T734]');
	assert.match(body(item + ' .notification-list-item-buttons-container .monaco-button'), /margin-block: 0;/, 'هامشُ المنبع يزيد ما تحت الزرّ [T734]');
	assert.doesNotMatch(css, /^@/m, 'قاعدةٌ في ورقة الهاتف داخل @: لا يقرأ هذا الفحصُ محدِّداتها');
	// كلُّ محدِّدٍ في القائمة، والفاصلةُ داخل الأقواس (‏:is(a, b)) ليست فاصلةَ قائمة.
	for (const selector of css.match(/^[^\s{}][^{]*(?=\{)/gm).flatMap(s => s.split(/,(?![^(]*\))/)).map(s => s.trim())) {
		assert.ok(['mihrab-phone', PHONE_ROWS_CLASS].some(name => new RegExp(`^\\.monaco-workbench\\.${name}(\\[dir="rtl"\\]|:has\\([^()]*\\))?(?: |$)`).test(selector)),
			`قاعدةٌ في ورقة الهاتف بلا صنف الهاتف ولا صنف صفوفه تبلغ الحاسوب: ${selector}`);
	}
});

test('قائمةُ الاختيار في الإعدادات لا تخرج عن بطاقتها، ولا تدفع «موافق» و«إلغاء» خارج الصفّ [T959]', () => {
	const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhone.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	const S = '.monaco-workbench.mihrab-phone .settings-editor';
	// الحاويةُ والقائمةُ معًا: القائمةُ وحدَها تُحسب نسبتُها من حاويةٍ اتّسعت لها، فتبقى 320.
	assert.ok(css.includes(`${S} .setting-item-control,\n${S} .setting-item-control select {\n\tmax-width: 100%;\n}`), 'قائمةُ الاختيار تبقى 320 فتخرج عن بطاقةٍ أضيق');
	assert.ok(css.includes(`${S} .setting-list-object-list-row.select-container {\n\tmin-width: 0;\n}`), 'قائمةُ الصفّ لا تضيق فيخرج زرّا «موافق» و«إلغاء»');
});

test('متغيّراتُ ورقة الهاتف يقرؤها من يُنتظر: ورقةُ الزجاج وورقةُ القائمة، فلا تصير القاعدةُ بلا أثر [T401]', () => {
	const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhone.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	// ما يقرؤه الزجاجُ في قواعده (بلا تعليقاته)، وما تكتبه ورقةُ القائمة في ثوابتها (بلا توثيقها).
	const glass = readFileSync(join(ROOT, 'patches', 'mihrab-glass.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	const menu = [...readFileSync(join(ROOT, 'build', 'patch_menu_tokens.py'), 'utf8').matchAll(/^[A-Z_]+ = "(var\([^"]*)"$/gm)].map(m => m[1]);
	const readers = glass + menu.join('\n');
	const vars = [...css.matchAll(/(--mihrab-[\w-]+):/g)].map(m => m[1]);
	assert.deepEqual(vars, ['--mihrab-menu-item-height', '--mihrab-glass-menu-item-height', '--mihrab-menu-keybinding-display']);
	for (const name of vars) {
		assert.ok(readers.includes(`var(${name}`), `لا يقرأ ${name} أحد`);
	}
});

// ‏[T401] صفُّ الإشعار: الهاتفُ يضعه، والواجهةُ الحديثة تضعه في المنبع (عند الإقلاع بعده، وكلّما تغيّر إعدادُها).
function rowWired() {
	const state = { height: undefined, sets: [], listeners: [] };
	const setHeight = h => { if (h !== state.height) { state.height = h; state.sets.push(h); state.listeners.slice().forEach(l => l(h)); } }; // كضابط المنبع: لا حدثَ بلا تغيير
	const onDidChange = l => { state.listeners.push(l); return { dispose: () => { state.listeners = state.listeners.filter(x => x !== l); } }; };
	return { state, row: new PhoneNotificationRow(setHeight, onDidChange, () => 42), modernUI: setHeight };
}

test('صفُّ الإشعار بارتفاع الهاتف ولو وضعت الواجهةُ الحديثة ارتفاعَها بعده، وعند المغادرة ما وضعته هي [T401]', () => {
	const { state, row, modernUI } = rowWired();
	row.set(true);
	assert.equal(state.height, PHONE_NOTIFICATION_ROW_HEIGHT, 'صفُّ الهاتف لا يُوضع');
	modernUI(34); // مساهمةُ الواجهة الحديثة بعد وضع الهاتف، أو تغييرُ إعدادها
	assert.equal(state.height, PHONE_NOTIFICATION_ROW_HEIGHT, 'الواجهةُ الحديثة تعيد الصفَّ 34 فيُقصّ «تراجع»');
	row.set(false);
	assert.equal(state.height, 34, 'مغادرةُ الهاتف لا تعيد ما وضعته الواجهةُ الحديثة');
	modernUI(42);
	assert.equal(state.height, 42, 'الصفُّ يُعاد إلى 56 بعد مغادرة الهاتف');
});

test('صفُّ الإشعار: لا يُكتب ما لم يكن هاتفًا، ويحفظ ما وُضع قبل الهاتف، وبلا قيمةٍ من غيره يعود إلى الاحتياط، ويتخلّص من مستمعه [T401]', () => {
	const tablet = rowWired();
	tablet.row.set(false);
	tablet.modernUI(34);
	assert.deepEqual(tablet.state.sets, [34], 'لوحيٌّ لم يكن هاتفًا يُكتب صفُّه');
	tablet.row.set(true);
	tablet.row.set(false);
	assert.equal(tablet.state.height, 34, 'ما وضعته الواجهةُ الحديثة قبل الهاتف يضيع عند مغادرته');
	const alone = rowWired();
	alone.row.set(true);
	alone.row.set(true);
	alone.row.set(false);
	assert.deepEqual(alone.state.sets, [PHONE_NOTIFICATION_ROW_HEIGHT, 42], 'تكرارُ القياس يعيد الكتابة، أو لا يعود إلى الاحتياط');
	alone.row.dispose();
	assert.equal(alone.state.listeners.length, 0, 'المستمعُ يبقى بعد التخلّص');
});

test('صفوفُ الهاتف: جوابُ الإقلاع يُحسب مرّةً ويبقى، ولو تغيّر القياسُ بعده [T401]', () => {
	let calls = 0, phone = true;
	const atStartup = once(() => { calls++; return phone; });
	assert.equal(atStartup(), true);
	phone = false;
	assert.deepEqual([atStartup(), atStartup(), calls], [true, true, 1], 'الجوابُ يتبع القياسَ بعد الإقلاع، فيختلف المستكشفُ عن ورقته');
	const desktop = once(() => { calls++; return false; });
	assert.deepEqual([desktop(), desktop(), calls], [false, false, 2], '«ليس هاتفًا» يُعاد حسابُه في كلّ سؤال');
	assert.equal(PHONE_ROW_HEIGHT, 44, 'صفُّ المستكشف أقصرُ من هدف اللمس في المواصفة');
	assert.deepEqual([rowSize(true, 22), rowSize(true, 28)], [PHONE_ROW_HEIGHT, PHONE_ROW_HEIGHT], 'صفُّ المستكشف أو رأسُ اللوحة على الهاتف يبقى على قيمة المنبع لا 44');
	assert.deepEqual([rowSize(false, 22), rowSize(false, 28)], [22, 28], 'صفوفُ الحاسوب ورؤوسُ لوحاته تتغيّر');
});

// ‏[T401] زرُّ النقاط: زرٌّ مزيّفٌ يحفظ مستمعيه، وحدثٌ يُحصى إيقافُه.
function rowMenuWired() {
	const listeners = new Map(), state = { opened: 0, stopped: [], handled: 0 };
	const button = {
		addEventListener: (type, l) => listeners.set(type, [...(listeners.get(type) ?? []), l]),
		removeEventListener: (type, l) => listeners.set(type, (listeners.get(type) ?? []).filter(x => x !== l)),
	};
	const fire = (type, pageX = 0, pageY = 0) => (listeners.get(type) ?? []).forEach(l => l({ type, pageX, pageY }));
	const gestures = { start: 'gstart', move: 'gmove', tap: 'gtap' };
	const wiring = wirePhoneRowMenu({ button, gestures, stop: e => state.stopped.push(e.type), handled: () => state.handled++, open: () => state.opened++ });
	return { state, fire, wiring, count: () => [...listeners.values()].reduce((n, ls) => n + ls.length, 0) };
}

test('زرُّ النقاط: لمسةٌ تفتح قائمةَ الصفّ مرّةً، ولا يبلغ القائمةَ حدثٌ من الفأرة فيفتحَ الملفّ [T401]', () => {
	const { state, fire } = rowMenuWired();
	for (const type of ['pointerdown', 'mousedown', 'mouseup', 'click']) {
		fire(type);
	}
	assert.equal(state.opened, 1, 'اللمسةُ لا تفتح القائمة، أو تفتحها أكثرَ من مرّة');
	fire('dblclick');
	assert.deepEqual(state.stopped, ['pointerdown', 'mousedown', 'mouseup', 'click', 'dblclick'], 'حدثٌ يعبر الزرَّ إلى القائمة فيحدّد الملفَّ أو يفتحه');
	assert.deepEqual([...ROW_MENU_SWALLOWED], state.stopped);
});

test('زرُّ النقاط: لمسةُ الإصبع تفتح قائمةَ الصفّ، وسحبٌ بدأ عليه لا يفتح شيئًا حين تُرفع الإصبع [T753]', () => {
	const { state, fire } = rowMenuWired();
	const touch = (...points) => { fire('gstart', 100, 100); points.forEach(([x, y]) => fire('gmove', x, y)); fire('gtap', ...(points.at(-1) ?? [100, 100])); };
	touch();
	assert.deepEqual([state.opened, state.handled], [1, 1], 'لمسةُ الإصبع لا تفتح قائمةَ الصفّ، أو تتركها للقائمة فتفتح الملفّ');
	touch([106, 108]);
	assert.equal(state.opened, 2, 'رعشةُ الإصبع تُحسب سحبًا فلا تُفتح القائمة');
	touch([100, 100 + ROW_MENU_SLOP + 1]);
	touch([111, 100]);
	touch([100, 125], [100, 101]);
	assert.equal(state.opened, 2, 'سحبٌ بدأ على الزرّ يفتح القائمةَ حين تُرفع الإصبع');
	assert.equal(state.handled, 5, 'سحبٌ قصيرٌ على الزرّ يُترك للقائمة فتفتح الملفّ');
	touch();
	assert.equal(state.opened, 3, 'سحبٌ سابقٌ يُبطل اللمسةَ بعده');
});

test('زرُّ النقاط: يتخلّص من مستمعيه كلّها [T401]', () => {
	const { wiring, count, fire, state } = rowMenuWired();
	assert.equal(count(), ROW_MENU_SWALLOWED.length + 3);
	wiring.dispose();
	fire('click');
	fire('gtap');
	assert.deepEqual([count(), state.opened], [0, 0], 'مستمعُ الزرّ يبقى بعد أن يُعاد استعمالُ الصفّ أو يُتخلّص منه');
});

test('ورقةُ صفوف الهاتف: الصفُّ والرأسُ 44 كما يحسب التخطيط، والأيقونةُ وسطَ الصفّ، وزرُّ النقاط 44، وأزرارُ الرأس 48 [T401]', () => {
	const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhone.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	const R = `.monaco-workbench.${PHONE_ROWS_CLASS}`;
	const body = sel => new RegExp('^' + sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ' \\{([^}]*)\\}', 'm').exec(css)?.[1] ?? '';
	const px = PHONE_ROW_HEIGHT + 'px';
	const item = body(`${R} .part.sidebar .explorer-folders-view .monaco-list-row .explorer-item,\n${R} .part.auxiliarybar .explorer-folders-view .monaco-list-row .explorer-item`);
	assert.match(item, new RegExp(`(?<![\\w-])height: ${px};[\\s\\S]*line-height: ${px};`), 'بندُ المستكشف غيرُ ما يحسبه التخطيط (‏phoneRowSize)');
	assert.match(item, /align-items: center;/, 'الأيقونةُ وحقلُ التسمية في أعلى الصفّ');
	assert.match(body(`${R} .monaco-pane-view`), new RegExp(`--pane-header-size: ${px};`), 'متغيّرُ رأس اللوحة غيرُ ما يحسبه التخطيط');
	assert.match(body(`${R} .part.sidebar .monaco-pane-view .pane > .pane-header,\n${R} .part.auxiliarybar .monaco-pane-view .pane > .pane-header`),
		new RegExp(`(?<![\\w-])height: ${px};`), 'رأسُ اللوحة يُرسم بخطّ الشريط لا بما يحسبه التخطيط');
	assert.match(body(`${R} .explorer-folders-view .mihrab-row-menu`), new RegExp(`width: ${px};[\\s\\S]*height: ${px};`), 'زرُّ النقاط أصغرُ من إصبع');
	assert.match(body(`${R} .explorer-folders-view .monaco-tl-contents`), /display: flex;/, 'زرُّ النقاط ينزل تحت الاسم: محتوى الصفّ ليس صفًّا مرنًا');
	assert.match(body(`${R} .explorer-folders-view .monaco-tl-contents > .explorer-item`), /flex: 1;[\s\S]*min-width: 0;/, 'الاسمُ الطويل يدفع زرَّ النقاط خارج الصفّ');
	assert.match(body(`${R} .explorer-folders-view .mihrab-row-menu[hidden]`), /display: none;/, 'زرُّ النقاط ظاهرٌ في صفٍّ بلا ملفّ');
	assert.match(body(`${R} .part .monaco-pane-view .pane > .pane-header > .actions .action-label`), new RegExp(`width: 48px;[\\s\\S]*height: ${px};`), 'زرُّ الرأس أصغرُ من إصبع');
});

test('ورقةُ حقل التسمية على الهاتف: 36 كلُّه هدفُ لمس، وخطُّه 16 على الأقلّ، والاسمُ عند أيقونته، والتلميحُ مخفيّ [T751]', () => {
	const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabPhone.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
	const R = `.monaco-workbench.${PHONE_ROWS_CLASS}`, field = '.part .explorer-folders-view .explorer-item-edited .monaco-inputbox > .ibwrapper > .input';
	const body = sel => new RegExp('^' + sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ' \\{([^}]*)\\}', 'm').exec(css)?.[1] ?? '';
	const box = body(`${R} .part .explorer-folders-view .monaco-list-row .explorer-item-edited .monaco-inputbox`), input = body(`${R} ${field}`);
	const px = (text, name) => Number(new RegExp(`(?<![\\w-])${name}: (\\d+)px;`).exec(text)?.[1]);
	assert.equal(px(box, 'height'), 36, 'حقلُ التسمية أصغرُ من إصبع أو أكبرُ من الصفّ');
	assert.equal(px(input, 'height'), px(box, 'height') - 2, 'في إطار الحقل ما ليس حقلًا: لمسُه يُنهي التسمية');
	assert.match(box, /font-size: max\(16px, var\(--vscode-workbench-sidebar-font-size\)\);/, 'خطٌّ دون 16 يكبّر به سفاري الصفحةَ، أو لا يتبع خطَّ النظام');
	assert.match(input, /padding: 0 8px;/, 'التحديدُ يلاصق حافّةَ الحقل');
	assert.match(body(`${R}[dir="rtl"] ${field}`), /text-align: right;/, 'الاسمُ اللاتينيّ يقفز بعيدًا عن أيقونته');
	assert.match(body(`${R}:has(.explorer-item-edited) .workbench-hover-container`), /display: none;/, 'تلميحُ المسار فوق رسالة الاسم الخطأ');
});


// ‏[T401] «نقل إلى...»: مساراتٌ نصّيّة بدل عناصر المستكشف، ومجلّدٌ يحوي ما تحته بالبادئة.
const TREE = { '/w': ['/w/src', '/w/docs'], '/w/src': ['/w/src/lib'], '/w/src/lib': [], '/w/docs': [] };
const under = (folder, item) => item === folder || item.startsWith(`${folder}/`);
function moveWiring(source, parent, { pick = folders => folders.at(-1), exists = false, replace = true } = {}) {
	const log = { offered: undefined, none: 0, asked: 0, moved: [] };
	const wiring = {
		source, parent,
		folders: () => listFolders(['/w'], async folder => TREE[folder] ?? []),
		contains: under,
		pick: async folders => { log.offered = await folders; return pick(log.offered); },
		none: () => log.none++,
		exists: async () => exists,
		confirmReplace: async () => { log.asked++; return replace; },
		move: async (folder, overwrite) => { log.moved.push([folder, overwrite]); },
	};
	return { wiring, log };
}

test('[T401] قائمةُ الملفّ على الهاتف: أسماءُ البنود', () => {
	assert.deepEqual(PHONE_FILE_MENU, { moveTo: 'نقل إلى...', versions: 'النسخ السابقة...', deleteFile: 'حذف', open: 'فتح', openChanges: 'عرض التغييرات' }, 'اسمُ بندٍ في قائمة الهاتف غيرُ ما اعتمده المالك');
	assert.deepEqual(PHONE_EXPLORER_TITLE_MENU, { refresh: 'تحديث قائمة الملفات', collapse: 'طي المجلدات' }, 'اسما البندين في قائمة نقاط المستكشف [T1094]');
});

test('[T401] listFolders: الأقربُ إلى الجذر أوّلًا، طبقةً طبقة، ولا يتجاوز الحدّ', async () => {
	assert.deepEqual(await listFolders(['/w'], async folder => TREE[folder] ?? []), ['/w', '/w/src', '/w/docs', '/w/src/lib'], 'المجلّداتُ ليست بالعرض: البعيدُ قبل القريب');
	const locked = await listFolders(['/w'], async folder => { if (folder === '/w/src') { throw new Error('EACCES'); } return TREE[folder] ?? []; }).catch(e => e.message);
	assert.deepEqual(locked, ['/w', '/w/src', '/w/docs'], 'مجلّدٌ لا يُقرأ يُسقط القائمةَ كلَّها');
	let asked = 0;
	const deep = await listFolders(['/r'], async folder => { asked++; return [`${folder}/a`, `${folder}/b`]; }, 5);
	assert.deepEqual([deep.length, asked], [5, 3], 'مشروعٌ كبيرٌ يُقرأ كلُّه قبل أن تظهر القائمة، أو تُقرأ مجلّداتُ الطبقة الأخيرة ولا مكانَ لأبنائها');
	assert.equal(MOVE_FOLDERS_MAX, 500, 'حدُّ مجلّدات «نقل إلى...» غيرُ 500');
});

test('[T401] «نقل إلى...»: لا المجلّدُ الحاليّ ولا المنقولُ وما تحته، والنقلُ بلا استبدال', async () => {
	const { wiring, log } = moveWiring('/w/src', '/w');
	await phoneMoveTo(wiring);
	assert.deepEqual(log.offered, ['/w/docs'], 'يُعرض المجلّدُ الذي هو فيه، أو المنقولُ نفسُه أو ما تحته');
	assert.deepEqual(log.moved, [['/w/docs', false]], 'لم يُنقل إلى ما اختير، أو نُقل باستبدال');
	assert.equal(log.asked, 0, 'يُسأل عن الاستبدال ولا ملفَّ بالاسم نفسه');
	const file = moveWiring('/w/src/lib/a.ts', '/w/src/lib');
	await phoneMoveTo(file.wiring);
	assert.deepEqual(file.log.offered, ['/w', '/w/src', '/w/docs'], 'الملفُّ لا يُعرض عليه إلّا مجلّدُه');
});

test('[T401] «نقل إلى...»: الاستبدالُ بسؤال، والإغلاقُ لا ينقل، ولا مجلّدَ آخرَ يُقال', async () => {
	const yes = moveWiring('/w/docs/a.md', '/w/docs', { exists: true });
	await phoneMoveTo(yes.wiring);
	assert.deepEqual([yes.log.asked, yes.log.moved], [1, [['/w/src/lib', true]]], 'ملفٌّ بالاسم نفسه يُستبدل بلا سؤال، أو يُنقل بلا استبدال بعد الموافقة');
	const no = moveWiring('/w/docs/a.md', '/w/docs', { exists: true, replace: false });
	await phoneMoveTo(no.wiring);
	assert.deepEqual(no.log.moved, [], 'رُفض الاستبدالُ فنُقل');
	const closed = moveWiring('/w/docs/a.md', '/w/docs', { pick: () => undefined });
	await phoneMoveTo(closed.wiring);
	assert.deepEqual([closed.log.moved, closed.log.none], [[], 0], 'أُغلقت القائمةُ فنُقل، أو قيل «لا مجلد آخر» وفيها مجلّدات');
	const early = moveWiring('/w/docs', '/w');
	let finish, timer;
	early.wiring.folders = () => new Promise(resolve => { finish = () => resolve(['/w', '/w/docs']); });
	early.wiring.pick = async () => undefined;
	await Promise.race([phoneMoveTo(early.wiring), new Promise((_, reject) => { timer = setTimeout(reject, 1000, new Error('الإغلاقُ قبل القراءة ينتظرها')); })]).finally(() => clearTimeout(timer));
	finish();
	await new Promise(resolve => setImmediate(resolve));
	assert.equal(early.log.none, 0, 'أغلقها المستخدمُ قبل أن تُقرأ فقيل «لا مجلد آخر»');
	const only = moveWiring('/w/docs', '/w');
	only.wiring.folders = async () => ['/w', '/w/docs'];
	await phoneMoveTo(only.wiring);
	assert.deepEqual([only.log.none, only.log.offered, only.log.moved], [1, [], []], 'لا مجلّدَ آخر فلا يُقال ذلك، أو يُنقل شيء');
});

test('[T401] «النسخ السابقة...»: الأحدثُ أوّلًا، وتُفتح المختارة، ولا نسخةَ يُقال', async () => {
	const log = { offered: undefined, opened: [], restore: [], none: 0 };
	const wiring = (entries, choose) => ({
		entries: async () => entries,
		none: () => log.none++,
		pick: async offered => { log.offered = offered; return choose(offered); },
		open: async entry => { log.opened.push(entry); },
		offerRestore: entry => { log.restore.push([entry, log.opened.at(-1)]); },
	});
	const entries = ['أقدم', 'وسط', 'أحدث'];
	await phonePreviousVersions(wiring(entries, offered => offered[1]));
	assert.deepEqual(log.offered, ['أحدث', 'وسط', 'أقدم'], 'النسخُ ليست الأحدثَ أوّلًا');
	assert.deepEqual(log.opened, ['وسط'], 'لم تُفتح النسخةُ المختارة');
	assert.deepEqual(log.restore, [['وسط', 'وسط']], 'لا «استعادة» للنسخة المختارة بعد فتحها، أو قبل فتحها');
	assert.deepEqual(entries, ['أقدم', 'وسط', 'أحدث'], 'قلبُ القائمة غيّر ما أعطاه المنبع');
	await phonePreviousVersions(wiring(entries, () => undefined));
	assert.deepEqual([log.opened, log.restore.length], [['وسط'], 1], 'أُغلقت القائمةُ ففُتح شيء أو عُرضت «استعادة»');
	log.offered = undefined;
	await phonePreviousVersions(wiring([], offered => offered[0]));
	assert.deepEqual([log.none, log.offered], [1, undefined], 'ملفٌّ بلا نسخٍ تُعرض له قائمةٌ فارغة');
});

test('[T733] restorableBySize: فوق الحدّ لا يعود، وعنده وما لم يُعرف حجمُه يعود', () => {
	const max = DELETE_UNDO_MAX_SIZE;
	assert.equal(restorableBySize([max], max), true, 'ملفٌّ عند الحدّ يُقال إنّه لا يعود');
	assert.equal(restorableBySize([max + 1], max), false, 'الحوارُ يَعِد باستعادة ملفٍّ أكبر من الحدّ');
	assert.equal(restorableBySize([10, max + 1], max), false, 'ملفٌّ كبيرٌ بين صغارٍ يُوعد باستعادته');
	assert.equal(restorableBySize([undefined, 10], max), true, 'حجمٌ لم يُعرف يُقال إنّه لا يعود');
	assert.equal(restorableBySize([], max), true, 'حذفُ مجلّداتٍ وحدَها يُقال إنّه لا يعود');
});

test('[T407] الخطُّ بنسبة ما بين الإصبعين، ولا يقفز حين يبدأ، ولا يخرج من حدّيه', () => {
	const pinch = new Pinch(0, 200);
	assert.equal(pinch.move(200 + PINCH_SLOP - 1), undefined, 'إصبعان يسحبان صارا تكبيرًا');
	assert.equal(pinch.move(200 + PINCH_SLOP), 0, 'قفز الخطُّ حين بدأ');
	assert.equal(pinch.move(1.5 * (200 + PINCH_SLOP)), 5, 'ليس بنسبة ما بينهما');
	assert.equal(pinch.move(205), -0.5, 'لا يعود من حيث جاء');
	assert.equal(new Pinch(5, 100).move(100 - PINCH_SLOP), 5, 'لا يُحسّ التصغير، أو لا يبدأ من الحجم الحاليّ');
	const wide = new Pinch(5, 100);
	wide.move(120);
	assert.deepEqual([wide.move(240), wide.move(1e4), wide.move(1)], [ZOOM_MAX, ZOOM_MAX, ZOOM_MIN]);
	assert.ok(13 * zoomScale(ZOOM_MIN) >= 7.5 && 13 * zoomScale(ZOOM_MAX) <= 33, 'حدٌّ لا يُقرأ عنده الخطّ');
	assert.deepEqual([storedZoom('2.5'), storedZoom(null), storedZoom('كبير'), storedZoom('99'), storedZoom('-99')], [2.5, 0, 0, ZOOM_MAX, ZOOM_MIN], 'المحفوظُ يكسر الخطّ');
});

test('[T679] اسمُ الزرّ بلا اختصارٍ يُضغط، ويبقى ما بين قوسين منه', () => {
	for (const [label, name] of [
		['ملف جديد', 'ملف جديد'],
		['حفظ (Ctrl+S)', 'حفظ'],
		['فتح (Ctrl+K Ctrl+O)', 'فتح'],
		['إعادة تسمية (F2)', 'إعادة تسمية'],
		['حذف (Delete)', 'حذف'],
		['إغلاق (Escape)', 'إغلاق'],
		['فتح الملفّ (Enter)', 'فتح الملفّ'],
		['تقسيم المحرر (Ctrl+\\)\n[Alt] تقسيم المحرر لأسفل (Ctrl+K Ctrl+\\)', 'تقسيم المحرر'],
		['التغييرات (3)', 'التغييرات (3)'],
		['تشغيل (بلا تنقيح)', 'تشغيل (بلا تنقيح)'],
		[' ', ''],
		[null, ''],
	]) {
		assert.equal(buttonName(label), name);
	}
});

test('[T679] اسمُ الزرّ فوقه في وسطه، وتحته حيث لا مكانَ فوقه، ولا يخرج من الشاشة', () => {
	const screen = { width: 360, height: 740 }, name = { width: 120, height: 34 };
	const button = (left, top) => ({ left, top, width: 48, height: 44 });
	assert.deepEqual(namePlace(button(150, 300), name, screen), { left: 114, top: 300 - NAME_GAP - 34 });
	assert.deepEqual(namePlace(button(150, 0), name, screen), { left: 114, top: 44 + NAME_GAP }, 'يخرج من أعلى الشاشة');
	const tight = NAME_EDGE + 34 + NAME_EDGE;
	assert.equal(namePlace(button(150, tight), name, screen).top, NAME_EDGE, 'يتّسع ما فوقه ويُكتب تحت اليد');
	assert.equal(namePlace(button(150, tight - 1), name, screen).top, tight - 1 + 44 + NAME_GAP, 'يلاصق الزرّ، أو يُكتب عليه');
	assert.equal(namePlace(button(0, 300), name, screen).left, NAME_EDGE, 'يخرج من يسار الشاشة');
	assert.equal(namePlace(button(312, 300), name, screen).left, 360 - NAME_EDGE - 120, 'يخرج من يمين الشاشة');
	assert.equal(namePlace(button(312, 300), { width: 360 - 2 * NAME_EDGE, height: 58 }, screen).left, NAME_EDGE, 'اسمٌ في سطرين يخرج من الشاشة');
});

test('[T407] والطرفيّةُ تتبعه، ولا يُضرب خطُّ المحرّر مرّتين، ومعه خطُّ النظام', () => {
	const { registry, phone } = setup(), sizes = () => ['editor.fontSize', 'terminal.integrated.fontSize'].map(key => registry.value(key));
	phone.setFontScale(1, 1.5);
	phone.set(true);
	assert.deepEqual(sizes(), [13, 17]);
	phone.setFontScale(1.3, 2);
	assert.deepEqual(sizes(), [17, 29]);
	phone.setFontScale(1);
	assert.deepEqual(sizes(), [13, 11]);
});

test('[T1188] والطرفيّةُ لا تنزل عن 8 مهما صغّر الإصبعان وخطُّ النظام', () => {
	const size = (scale, level) => phoneDefaults(scale, zoomScale(level))['terminal.integrated.fontSize'];
	assert.deepEqual([size(1, ZOOM_MIN), size(0.85, ZOOM_MIN), size(1, -2)], [8, 8, 9]);
});

/** قائمةٌ بدلاليّة المنبع: حين يُلمس بندٌ يُعلَم به، ثمّ تُخفى القائمة، ثمّ يُشغَّل. */
function menuPages(items) {
	const log = { rows: [], hidden: [], ran: [] };
	const pages = new PhoneMenuPages({
		children: item => item.children,
		link: (item, run) => ({ name: `${item.name} ›`, run }),
		back: (parent, run) => [{ name: `‹ ${parent.name}`, run }, { name: '—' }],
		show: rows => { log.rows = rows; },
		hide: () => { log.hidden.push(pages.moving ? 'انتقال' : 'إغلاق'); },
	});
	pages.show(items);
	const names = () => log.rows.map(row => row.name);
	const touch = name => {
		const row = log.rows.find(r => r.name === name);
		assert.ok(row, `لا بندَ باسم «${name}» في: ${names().join('، ')}`);
		pages.willRun(row);
		log.hidden.push(pages.moving ? 'انتقال' : 'إغلاق');
		row.run ? row.run() : log.ran.push(row.name);
	};
	return { log, names, touch, pages };
}

test('[T366] صفحاتُ القائمة: الفرعيّةُ تُفتح في اللوح نفسه ويُرجَع منها، ولا يُحسب الانتقالُ إغلاقًا', () => {
	const deep = { name: 'أعمق', children: [{ name: 'د' }] };
	const menu = menuPages([{ name: 'أ' }, { name: 'فرعيّة', children: [{ name: 'ب' }, deep] }, { name: 'خالية', children: [] }]);
	assert.deepEqual(menu.names(), ['أ', 'فرعيّة ›', 'خالية'], 'الفرعيّةُ ليست بندًا يفتح صفحة، أو فُتحت لما لا بنودَ فيه');
	menu.touch('فرعيّة ›');
	assert.deepEqual(menu.names(), ['‹ فرعيّة', '—', 'ب', 'أعمق ›'], 'صفحةُ الفرعيّة بلا رجوعٍ أو بلا بنودها');
	assert.equal(menu.pages.moving, false, 'بقي الانتقالُ بعد أن عُرضت الصفحة: إغلاقُها بعد ذلك لا يبلغ صاحبَ القائمة');
	menu.touch('أعمق ›');
	assert.deepEqual(menu.names(), ['‹ أعمق', '—', 'د'], 'الفرعيّةُ في الفرعيّة لا تُفتح');
	menu.touch('‹ أعمق');
	assert.deepEqual(menu.names(), ['‹ فرعيّة', '—', 'ب', 'أعمق ›'], 'الرجوعُ من العميقة لا يعود إلى صفحتها، أو يُسقط رجوعَها');
	menu.touch('‹ فرعيّة');
	assert.deepEqual(menu.names(), ['أ', 'فرعيّة ›', 'خالية'], 'الرجوعُ لا يعود إلى أوّل القائمة');
	assert.deepEqual(menu.log.hidden, ['انتقال', 'انتقال', 'انتقال', 'انتقال'], 'الانتقالُ بين صفحتين يُحسب إغلاقًا فيُخبَر به صاحبُ القائمة');
	menu.touch('أ');
	assert.deepEqual([menu.log.ran, menu.log.hidden.at(-1)], [['أ'], 'إغلاق'], 'تشغيلُ بندٍ عاديّ لا يُحسب إغلاقًا، أو لا يُشغَّل');
});

test('[T366] رجوعُ الجهاز في القائمة: يعود صفحةً صفحة، وفي أوّلها يترك الإغلاقَ للمنضدة', () => {
	const menu = menuPages([{ name: 'أ' }, { name: 'فرعيّة', children: [{ name: 'أعمق', children: [{ name: 'د' }] }] }]);
	assert.equal(menu.pages.back(), false, 'الرجوعُ في أوّل القائمة لا يغلقها');
	menu.touch('فرعيّة ›');
	menu.touch('أعمق ›');
	menu.log.hidden.length = 0;
	assert.equal(menu.pages.back(), true, 'الرجوعُ من الفرعيّة يغلق القائمةَ كلَّها');
	assert.deepEqual(menu.names(), ['‹ فرعيّة', '—', 'أعمق ›'], 'الرجوعُ من العميقة لا يعود إلى ما قبلها');
	assert.equal(menu.pages.back(), true, 'الرجوعُ الثاني يغلق القائمةَ قبل أوّلها');
	assert.deepEqual(menu.names(), ['أ', 'فرعيّة ›'], 'الرجوعُ الثاني لا يعود إلى أوّل القائمة');
	assert.deepEqual(menu.log.hidden, ['انتقال', 'انتقال'], 'الرجوعُ بين صفحتين يُحسب إغلاقًا، أو لا يُخفي الصفحةَ التي يتركها');
	assert.equal(menu.pages.back(), false, 'الرجوعُ بعد العودة إلى أوّل القائمة لا يغلقها');
	menu.touch('فرعيّة ›');
	menu.touch('‹ فرعيّة');
	assert.equal(menu.pages.back(), false, 'بندُ «رجوع» يترك وراءه صفحةً يعود إليها زرُّ الجهاز');
});

test('[T366] قائمةُ المستكشف: ما اختير بترتيبه، والباقي في «المزيد...»، والحذفُ آخرًا بعد فاصل', () => {
	const ids = items => items.map(item => item.id);
	const run = list => {
		let more;
		const rows = phoneExplorerMenu(list.map(id => ({ id })), { separator: () => ({ id: '|' }), isSeparator: item => item.id === '|', more: items => { more = ids(items); return { id: 'المزيد' }; } });
		return { rows: ids(rows), more };
	};
	const file = run(['mihrab.phone.openChanges', 'vscode.open', 'explorer.openToSide', 'explorer.openWith', '|', 'ext.a', '|', 'copyFilePath', '|', 'renameFile', 'mihrab.phone.moveTo', 'mihrab.phone.previousVersions', 'deleteFile', '|', 'ext.b']);
	assert.deepEqual(run(['vscode.open', '|', 'ext.a', 'ext.b', '|', 'renameFile']).more, ['ext.a', 'ext.b'], '«المزيد...» تبدأ بفاصلٍ أو تنتهي به: مجموعةٌ أُخذت بنودُها كلُّها');
	assert.deepEqual(file.rows, ['vscode.open', 'renameFile', 'mihrab.phone.moveTo', 'copyFilePath', 'mihrab.phone.openChanges', 'mihrab.phone.previousVersions', 'المزيد', '|', 'deleteFile'], 'قائمةُ الملفّ ليست بترتيب القرار');
	assert.deepEqual(file.more, ['explorer.openWith', 'ext.a', 'ext.b'], 'بندُ إضافةٍ يضيع، أو «فتح على الجانب» يبقى، أو فاصلٌ بين بندٍ وبند');
	assert.deepEqual(run(['vscode.open', '|', 'ext.a', '|', '|', 'ext.b', 'ext.c', '|', 'ext.d', '|', 'ext.e', '|']).more, ['ext.a', '|', 'ext.b', 'ext.c', '|', 'ext.d', 'ext.e'], 'مجموعةٌ من بندين بلا فاصلٍ يميّزها');
	const folder = run(['explorer.newFile', 'explorer.newFolder', '|', 'filesExplorer.findInFolder', '|', 'copyFilePath', '|', 'renameFile', 'mihrab.phone.moveTo', 'deleteFile']);
	assert.deepEqual(folder.rows, ['explorer.newFile', 'explorer.newFolder', 'filesExplorer.findInFolder', 'renameFile', 'mihrab.phone.moveTo', 'المزيد', '|', 'deleteFile'], 'قائمةُ المجلّد ليست بترتيب القرار');
	assert.deepEqual(folder.more, ['copyFilePath'], '«المزيد...» في المجلّد ليس فيها ما لم يُختر وحدَه');
	assert.deepEqual(run(['explorer.newFile', 'explorer.newFolder']).rows, ['explorer.newFile', 'explorer.newFolder'], '«المزيد...» فارغة، أو فاصلٌ بلا حذفٍ بعده');
	assert.deepEqual(run(['ext.a', '|', 'ext.b']).rows, ['ext.a', '|', 'ext.b'], 'قائمةٌ ليس فيها ما اختير تُخفى كلُّها في «المزيد...»');
});

test('[T366] menuPeek: قائمةٌ لا تسعها الشاشةُ تنتهي في نصف بند، وما تسعه لا يُقصّ', () => {
	const rows = n => Array(n).fill(false);
	assert.equal(menuPeek(rows(5), 248), undefined, 'قائمةٌ تسعها الشاشةُ تُقصّ');
	assert.equal(menuPeek(rows(5), 247), 4 + 4 * 48 + 24, 'ما لا تسعه الشاشةُ لا ينتهي في نصف بند');
	assert.equal(menuPeek(rows(9), 200), 4 + 3 * 48 + 24, 'النصفُ الظاهرُ ليس آخرَ ما تسعه الشاشة');
	assert.equal(menuPeek([false, true, ...rows(8)], 200), 4 + 3 * 48 + 11 + 24, 'الفاصلُ لا يُحسب بارتفاعه');
});

// ‏[T888] صفحةُ المعاينة على الهاتف: موضعُها أرقامٌ من مكانها، بلا ربط CSS يُسقط WebView 134.
const { followsOnPhone, OverlayFollow } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabOverlayFollow.ts')).href);

function overlay() {
	const heard = new Map(), watched = new Set();
	let resized;
	const defaultView = {
		innerWidth: 360, innerHeight: 700,
		ResizeObserver: class { constructor(f) { resized = f; } observe(e) { watched.add(e); } disconnect() { watched.clear(); } },
		addEventListener: (type, f, capture) => heard.set(`${type} ${capture}`, f),
		removeEventListener: (type, f, capture) => heard.get(`${type} ${capture}`) === f && heard.delete(`${type} ${capture}`),
	};
	const element = (left, top, width, height) => ({ style: {}, box: { left, top, width, height }, getBoundingClientRect() { return this.box; }, ownerDocument: { defaultView } });
	// موضعُ الطبقة المرسومُ من أنماطها، ومعه إزاحةُ ‏fixed حين تُكبَّر الصفحةُ على WebKit.
	const zero = { left: 0, top: 0 }, px = v => parseFloat(v) || 0;
	const layer = () => Object.defineProperty(element(), 'box', { get() { const s = this.style; return s.display === 'none' ? { left: 0, top: 0, width: 0, height: 0 } : { left: px(s.left) + zero.left, top: px(s.top) + zero.top, width: px(s.width), height: px(s.height) }; } });
	const root = layer(), content = layer();
	return { root, content, element, heard, watched, zero, resize: () => resized(), follow: new OverlayFollow(root, content) };
}
const placed = ({ style: s }) => [s.position, s.left, s.top, s.width, s.height].join(' ');

test('الصفحةُ على الهاتف فوق مكانها بالأرقام، وتتبعه حين يتغيّر قياسُه أو يُمرَّر [T888]', () => {
	const o = overlay(), editor = o.element(10, 60, 340, 500);
	o.follow.follow(editor, undefined);
	assert.equal(placed(o.content), 'fixed 10px 60px 340px 500px');
	assert.equal(o.root.style.position, 'absolute', 'جذرٌ ثابتٌ بلا قصٍّ يحبس الصفحةَ خلف النافذة العائمة');
	assert.equal(o.root.style.clipPath, '');
	assert.deepEqual([...o.watched], [editor]);
	editor.box = { left: 10, top: 60, width: 340, height: 220 };
	o.resize();
	assert.equal(placed(o.content), 'fixed 10px 60px 340px 220px', 'لوحةُ المفاتيح فُتحت والصفحةُ على طولها');
	for (const type of ['scroll', 'transitionend']) {
		editor.box = { ...editor.box, top: editor.box.top - 5 };
		o.heard.get(`${type} true`)();
		assert.equal(o.content.style.top, `${editor.box.top}px`, `لا تتبع مكانَها عند ${type}`);
	}
});

test('الصفحةُ مكبَّرةٌ بإصبعين على آيفون: صفحةُ الإضافة وحدُّ قصّها فوق مكانهما لا بعيدًا عنه [T888]', () => {
	const o = overlay(), view = o.element(12, 74, 380, 585), pane = o.element(12, 100, 380, 200), at = e => { const { left, top } = e.getBoundingClientRect(); return [left, top]; };
	o.follow.follow(view, pane);
	assert.deepEqual([o.content.style.left, o.content.style.top], ['12px', '74px'], 'بلا تكبيرٍ لا يتغيّر المكتوب');
	// ما قِيس على محاكي آيفون: المكانُ والصفرُ يتحرّكان معًا
	Object.assign(o.zero, { left: -96, top: -184 }); view.box = { ...view.box, left: -84, top: -110 }; pane.box = { ...pane.box, left: -84, top: -84 };
	o.heard.get('scroll true')();
	assert.deepEqual(at(o.content), [-84, -110], 'حُسبت إزاحةُ التكبير مرّتين');
	assert.deepEqual(at(o.root), [-84, -84], 'حدُّ القصّ بعيدٌ عن مكانه');
	Object.assign(o.zero, { left: 0, top: 0 }); view.box = { ...view.box, left: 12, top: 74 }; pane.box = { ...pane.box, left: 12, top: 100 };
	o.resize();
	assert.deepEqual([at(o.content), at(o.root)], [[12, 74], [12, 100]], 'عاد الحجمُ ولم تعد الصفحة');
	for (const [left, top] of [[-96, 0], [0, -184], [-3, 0], [0, -3]]) {
		Object.assign(o.zero, { left, top }); view.box = { ...view.box, left: 12 + left, top: 74 + top };
		o.follow.update();
		assert.deepEqual(at(o.content), [12 + left, 74 + top], `إزاحةٌ في محورٍ واحد (${left}, ${top}) بلا تصحيح`);
	}
	// صفحةٌ لا تُرسم لا قياسَ لها: لا يُحسب لها فرق
	o.content.style.display = 'none';
	o.follow.update();
	assert.equal(o.content.style.top, '71px', 'حُسب فرقٌ من صفحةٍ بلا قياس');
});

test('مكانٌ اختفى: الصفحةُ تُخفى وتُعطَّل ولا تُصغَّر، وتعود حين يعود [T888]', () => {
	const o = overlay(), editor = o.element(10, 60, 340, 500);
	o.follow.follow(editor, undefined);
	editor.box = { left: 0, top: 0, width: 0, height: 0 };
	o.resize();
	assert.equal(o.root.style.clipPath, 'inset(50%)');
	assert.equal(o.root.inert, true, 'قارئُ الشاشة يبلغ صفحةً لا تُرى');
	assert.equal(placed(o.content), 'fixed 10px 60px 340px 500px', 'صُغّرت الصفحةُ فضاع موضعُ تمريرها');
	Object.assign(o.content.style, { left: 'anchor(left)', width: 'anchor-size(width)' });
	o.follow.update();
	assert.equal(placed(o.content), 'fixed 10px 60px 340px 500px', 'أُعيد ربطُ المنبع وهي مخفيّةٌ فبقي');
	editor.box = { left: 10, top: 60, width: 340, height: 500 };
	o.resize();
	assert.equal(o.root.style.clipPath, '');
	assert.equal(o.root.inert, false);
});

test('صفحةٌ في لوحةٍ تُمرَّر تُقصّ عند حدّها، وتتبع مكانًا جديدًا، ولا يبقى منها شيءٌ بعد إغلاقها [T888]', () => {
	const o = overlay(), view = o.element(0, 40, 360, 300), pane = o.element(0, 100, 360, 200), next = o.element(0, 0, 360, 100);
	o.follow.follow(view, pane);
	assert.equal(placed(o.root), 'fixed 0px 100px 360px 200px');
	assert.equal(o.root.style.clipPath, 'content-box');
	assert.deepEqual([...o.watched], [view, pane]);
	o.follow.follow(next, undefined);
	assert.deepEqual([...o.watched], [next], 'يراقب مكانًا تركه');
	assert.equal(placed(o.content), 'fixed 0px 0px 360px 100px');
	assert.equal(placed(o.root), 'absolute 0px 0px  ', 'بقي على الجذر مقاسُ لوحةٍ تركها');
	o.follow.dispose();
	assert.equal(o.watched.size + o.heard.size, 0);
});

test('الحسابُ على الهاتف وحدَه: على الحاسوب ربطُ المنبع [T888]', () => {
	const asked = [];
	const anchor = found => ({ closest: selector => (asked.push(selector), found) });
	assert.equal(followsOnPhone(anchor({})), true);
	assert.equal(followsOnPhone(anchor(null)), false);
	assert.deepEqual([...new Set(asked)], [`.${PHONE_CLASS}`]);
});
