// ‏[PHN-01 · T399] التنقّلُ السفليّ على الهاتف سلوكيًّا: الوجهاتُ وترتيبُها في التطبيق والمتصفّح، والظاهرةُ منها، وما تفعله اللمسة، ومكانُ الشريط.
// يشغّل patches/core/mihrabNav.ts وmihrabPhoneBar.ts أنفسَهما (بلا استيراد، فلا يلزمهما بناء):
//   node --experimental-strip-types tests/apply/phone_nav.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const core = name => join(ROOT, 'patches', 'core', name);
const { ACCOUNT_COMMAND, ALL_MENUS, MORE_COMMAND, NAV_HEIGHT, NAV_SIDE_WIDTH, moreItems, moreRows, phoneAccounts, navAction, navActive, navItems } = await import(pathToFileURL(core('mihrabNav.ts')).href);
const { cutPhoneEdges, phoneBarHeight, phoneEditorMinimum, phoneSideWidth, phoneTakenHeight, reservePhoneBar } = await import(pathToFileURL(core('mihrabPhoneBar.ts')).href);
const css = readFileSync(core('mihrabPhoneNav.css'), 'utf8');
const ids = items => items.map(i => i?.id ?? null);

test('خمسُ وجهاتٍ من اليمين، والأوامرُ في الوسط و«المزيد» خامسةٌ: في التطبيق الطرفيّة، وفي المتصفّح الإضافات [T671]', () => {
	assert.deepEqual(ids(navItems(true)), ['files', 'search', 'commands', 'terminal', 'more']);
	assert.deepEqual(ids(navItems(false)), ['files', 'search', 'commands', 'extensions', 'more']);
	for (const app of [true, false]) {
		const items = navItems(app);
		assert.equal(items[2].icon, 'arch', 'الأوامرُ بلا قوس محراب');
		assert.deepEqual(items.slice(0, 3), navItems(!app).slice(0, 3), 'الثلاثُ الأولى تختلف بين التطبيق والمتصفّح');
		assert.equal(items[4], navItems(!app)[4], '«المزيد» يختلف بين التطبيق والمتصفّح');
	}
	const labels = navItems(true).map(i => i.label);
	assert.deepEqual(labels, ['الملفّات', 'البحث', 'الأوامر', 'الطرفيّة', 'المزيد']);
	const last = navItems(false)[4];
	assert.equal(last.icon, 'menu', '«المزيد» بغير أيقونة الخطوط الثلاثة');
	assert.equal(last.command, MORE_COMMAND);
	assert.equal(last.view, undefined, '«المزيد» يُعرف ظاهرًا بشريطٍ جانبيّ، فيُعلَّم أو تُغلق لمستُه شريطًا لم يفتحه');
	assert.equal(last.panel, undefined);
});

test('كلُّ وجهةٍ تفتح ما يُرى فيها، وتُعرف ظاهرةً به', () => {
	const by = Object.fromEntries([...navItems(true), ...navItems(false)].filter(Boolean).map(i => [i.id, i]));
	assert.equal(by.files.view, 'workbench.view.explorer');
	assert.equal(by.search.view, 'workbench.view.search');
	assert.equal(by.extensions.view, 'workbench.view.extensions');
	assert.equal(by.commands.command, 'workbench.action.showCommands');
	assert.equal(by.commands.view, undefined);
	assert.equal(by.terminal.panel, true);
	for (const item of Object.values(by)) {
		assert.ok(!item.view || item.command === item.view, `${item.id}: الأمرُ لا يفتح الوجهةَ التي تُعرف بها`);
	}
});

test('الظاهرة: الشريطُ الجانبيّ أوّلًا ثمّ اللوحة، وغيرُ الخمس لا يُعلَّم', () => {
	const app = navItems(true), web = navItems(false);
	assert.equal(navActive(app, { sidebar: 'workbench.view.search', panel: false }), 'search');
	assert.equal(navActive(app, { sidebar: undefined, panel: true }), 'terminal');
	assert.equal(navActive(web, { sidebar: 'workbench.view.extensions', panel: true }), 'extensions');
	assert.equal(navActive(web, { sidebar: undefined, panel: true }), undefined, 'لا طرفيّةَ في المتصفّح تُعلَّم');
	assert.equal(navActive(web, { sidebar: 'workbench.view.debug', panel: false }), undefined);
	assert.equal(navActive(app, { sidebar: 'workbench.view.debug', panel: true }), undefined, 'الطرفيّةُ تحت شريطٍ جانبيٍّ لا تُعلَّم');
	assert.equal(navActive(app, { sidebar: 'workbench.view.scm', panel: true }), undefined, 'التغييراتُ في «المزيد» لا في الشريط، فلا تُعلَّم، ولا الطرفيّةُ تحتها [T671]');
	assert.equal(navActive(web, { sidebar: undefined, panel: false }), undefined);
});

test('اللمسة: الظاهرةُ تُغلَق فيعود المحرّر، وغيرُها يُفتح', () => {
	const [files, search, commands, terminal] = navItems(true);
	const none = { sidebar: undefined, panel: false };
	assert.equal(navAction(files, none), 'run');
	assert.equal(navAction(files, { sidebar: 'workbench.view.explorer', panel: false }), 'closeSidebar');
	assert.equal(navAction(search, { sidebar: 'workbench.view.explorer', panel: false }), 'run');
	assert.equal(navAction(terminal, { sidebar: undefined, panel: true }), 'closePanel');
	assert.equal(navAction(terminal, { sidebar: 'workbench.view.explorer', panel: true }), 'run', 'الطرفيّةُ تحت الشريط فتُظهَر لا تُغلَق');
	assert.equal(navAction(commands, { sidebar: 'workbench.view.explorer', panel: true }), 'run');
});

const all = () => true;
const cmds = items => items.map(i => i.command);

test('«المزيد» في المتصفّح: الملفُّ الجديد أوّلًا ومجلّدٌ مفتوح، وكلُّ الأوامر آخرًا، وكلُّ بندٍ بأمر المنبع [T671]', () => {
	const items = moreItems(false, true, all);
	assert.deepEqual(ids(items), ['newFile', 'openFile', 'openFolder', 'save', 'saveAs', 'undo', 'redo', 'theme', 'settings', 'keybindings', 'account', 'menus', 'commands']);
	assert.deepEqual(cmds(items), [
		'workbench.action.files.newUntitledFile', 'workbench.action.files.openFile', 'workbench.action.files.openFolder',
		'workbench.action.files.save', 'workbench.action.files.saveAs', 'undo', 'redo', 'workbench.action.selectTheme',
		'workbench.action.openSettings', 'workbench.action.openGlobalKeybindings', 'mihrab.phone.account', 'mihrab.phone.allMenus', 'workbench.action.showCommands',
	]);
	assert.deepEqual(items.map(i => i.label), ['ملف نصي جديد', 'فتح ملف...', 'فتح مجلد...', 'حفظ', 'حفظ باسم...', 'تراجع', 'إعادة', 'السمة...', 'الإعدادات', 'اختصارات لوحة المفاتيح', 'الحساب', 'كل القوائم', 'كل الأوامر...']);
	assert.equal(new Set(items.map(i => i.icon)).size, items.length, 'بندان بأيقونةٍ واحدة');
	assert.ok(!items.some(i => i.command === MORE_COMMAND), '«المزيد» يفتح نفسَه');
});

test('«المزيد» بلا مجلّدٍ مفتوح: «فتح مجلد» أوّلُ بند، ولا يتكرّر [T671]', () => {
	const items = moreItems(false, false, all);
	assert.equal(items[0].id, 'openFolder');
	assert.equal(items.filter(i => i.id === 'openFolder').length, 1);
	assert.deepEqual(ids(items).slice(1), ids(moreItems(false, true, all)).filter(id => id !== 'openFolder'), 'بلا مجلّدٍ يتغيّر غيرُ موضع «فتح مجلد»');
});

test('«المزيد» في التطبيق: التغييراتُ فالإضافاتُ أوّلًا، ولا مكانَ لهما في الشريط، ثمّ ما في المتصفّح [T671، T978]', () => {
	for (const folder of [true, false]) {
		const items = moreItems(true, folder, all);
		assert.deepEqual(items.slice(0, 2).map(i => [i.id, i.label, i.command]), [['changes', 'التغييرات', 'workbench.view.scm'], ['extensions', 'الإضافات', 'workbench.view.extensions']]);
		assert.deepEqual(ids(items).slice(2), ids(moreItems(false, folder, all)));
		assert.equal(new Set(items.map(i => i.icon)).size, items.length, 'بندان بأيقونةٍ واحدة');
	}
	for (const app of [true, false]) {
		const bar = ids(navItems(app)), items = ids(moreItems(app, true, all));
		for (const id of ['extensions', ...(app ? ['changes'] : [])]) {
			assert.equal([...bar, ...items].filter(i => i === id).length, 1, `«${id}» مرّةً واحدة: في الشريط أو في «المزيد»`);
		}
	}
});

test('«المزيد» لا يعرض أمرًا لا يسجّله المنبع، ويبقى ترتيبُ الباقي [T671]', () => {
	const missing = new Set(['workbench.action.files.openFolder', 'redo']);
	const items = moreItems(false, false, c => !missing.has(c));
	assert.deepEqual(ids(items), ids(moreItems(false, false, all)).filter(id => id !== 'openFolder' && id !== 'redo'));
	assert.deepEqual(ids(moreItems(true, true, () => false)), ['menus'], '«كل القوائم» قائمةٌ لا أمر، فلا يسجّلها أحد: تُعرض دائمًا، ولا يُعرض غيرُها بلا أمره');
});

test('الإشعاراتُ في «المزيد» باسمها وعددها حين يُخفى شريطُ الحالة، ولا تُكرَّر وهو ظاهر [T623]', () => {
	const items = moreItems(true, true, all, 'الإشعارات (2)');
	assert.deepEqual(ids(items).slice(0, 3), ['changes', 'extensions', 'notifications']);
	assert.deepEqual([items[2].label, items[2].command], ['الإشعارات (2)', 'notifications.showList']);
	assert.ok(!ids(moreItems(true, true, all)).includes('notifications'));
});

test('«المزيد» بفواصلَ بين مجموعاته: التغييراتُ والإضافات، فالملفّ، فالتحرير، فالضبطُ والحساب، فالقوائمُ والأوامر [T671، T681]', () => {
	const shape = items => moreRows(items, i => i.label, () => '|').join(' ');
	assert.equal(shape(moreItems(true, false, all)),
		'التغييرات الإضافات | فتح مجلد... ملف نصي جديد فتح ملف... حفظ حفظ باسم... | تراجع إعادة | السمة... الإعدادات اختصارات لوحة المفاتيح الحساب | كل القوائم كل الأوامر...');
	assert.equal(shape(moreItems(false, true, all)),
		'ملف نصي جديد فتح ملف... فتح مجلد... حفظ حفظ باسم... | تراجع إعادة | السمة... الإعدادات اختصارات لوحة المفاتيح الحساب | كل القوائم كل الأوامر...');
	const lone = moreItems(false, true, c => c === 'undo' || c === 'workbench.action.showCommands');
	assert.equal(shape(lone), 'تراجع | كل القوائم كل الأوامر...', 'فاصلٌ في أوّل القائمة، أو فاصلان متتاليان');
	assert.deepEqual(moreRows([], i => i, () => '|'), []);
	assert.deepEqual([ACCOUNT_COMMAND, ALL_MENUS], ['mihrab.phone.account', 'mihrab.phone.allMenus']);
});

test('«الحساب»: حساباتُ المزوّدات بلا الداخليّة ولا تكرار، ومزوّدٌ يفشل أو أُزيل لا يُخفي غيرَه [T681]', async () => {
	const asked = [];
	const accounts = async id => { asked.push(id); if (id === 'broken') { throw new Error('لا يجيب'); } return { github: [{ label: 'سارة' }, { label: 'سارة' }, { label: 'عمل' }], microsoft: [] }[id] ?? []; };
	const found = await phoneAccounts(['__internal', 'broken', 'gone', 'github', 'microsoft'], '__', id => { if (id === 'gone') { throw new Error('أُزيل'); } return id.toUpperCase(); }, accounts).catch(e => e.message);
	assert.deepEqual(found, [{ provider: 'github', providerLabel: 'GITHUB', label: 'سارة' }, { provider: 'github', providerLabel: 'GITHUB', label: 'عمل' }], 'حسابٌ مكرّر، أو مزوّدٌ يفشل يُسقط «الحساب» كلَّه');
	assert.deepEqual(asked, ['broken', 'gone', 'github', 'microsoft'], 'يُسأل مزوّدٌ داخليّ');
});

test('مكانُ الشريط: 60 من أسفل المنضدة، يتبادله مع صفّ المفاتيح ولا يُجمع إليه', () => {
	assert.equal(NAV_HEIGHT, 60);
	assert.match(css, /\.monaco-workbench > \.mihrab-phone-nav \{\s*position: absolute;[^}]*bottom: 0;[^}]*height: 60px;/, 'الشريطُ في غير أسفل المنضدة أو بغير ارتفاعه');
	assert.match(css, /\.mihrab-phone-nav > button \{\s*flex: 1 1 0;\s*min-width: 48px;/, 'الوجهاتُ غيرُ متساوية أو أضيقُ من إصبع');
	assert.ok(320 / navItems(true).length >= 48, 'خمسُ وجهاتٍ لا تسعها شاشةٌ بعرض 320');
	assert.match(css, /button\.cmd svg \{\s*width: 26px;\s*height: 33px;/, 'القوسُ بحجم أيقونةٍ عاديّة، لا يعلو على جيرانه');
	const host = { mainContainer: { style: { setProperty() { } } }, layout() { }, isRestored: () => true, whenRestored: Promise.resolve() };
	reservePhoneBar(host, 'mihrabPhoneNav', NAV_HEIGHT);
	assert.equal(phoneBarHeight(), 60);
	reservePhoneBar(host, 'mihrabKeyRow', 50);
	assert.equal(phoneBarHeight(), 60, 'المحجوزُ مجموعٌ لا الأطول');
	reservePhoneBar(host, 'mihrabPhoneNav', 0);
	assert.equal(phoneBarHeight(), 50);
	reservePhoneBar(host, 'mihrabKeyRow', 0);
	assert.equal(phoneBarHeight(), 0);
});

test('بالعرض: عمودٌ عن اليمين وناتجٌ عن اليسار يُطرحان من العرض وحدَه، ومن أُدير ترك مكانَه الأوّل [T409]', () => {
	const vars = {}, seen = [], host = { mainContainer: { style: { setProperty: (name, value) => vars[name] = value } }, layout: () => seen.push([phoneBarHeight(), phoneSideWidth()]), isRestored: () => true, whenRestored: Promise.resolve() };
	reservePhoneBar(host, 'mihrabPhoneNav', NAV_HEIGHT);
	reservePhoneBar(host, 'mihrabPhoneNav', NAV_SIDE_WIDTH, 'right');
	assert.deepEqual([phoneBarHeight(), phoneSideWidth()], [0, 64], 'بقي مكانُ الشريط السفليّ محجوزًا بعد الإدارة');
	reservePhoneBar(host, 'mihrabRun', 395, 'left');
	assert.deepEqual([phoneBarHeight(), phoneSideWidth(), phoneSideWidth('mihrabRun')], [0, 459, 64], 'الجانبان لا يُجمعان، أو يُحسب الناتجُ من عرض نفسِه');
	assert.deepEqual(vars, { '--mihrab-phone-bar': '0px', '--mihrab-phone-right': '64px', '--mihrab-phone-left': '395px' });
	assert.deepEqual(seen, [[60, 0], [0, 64], [0, 459]], 'خُطِّطت المنضدةُ أكثرَ من مرّةٍ للتغيير الواحد، أو قبل أن يتمّ');
	reservePhoneBar(host, 'mihrabRun', 395, 'left');
	assert.equal(seen.length, 3, 'خُطِّطت ولم يتغيّر شيء');
	reservePhoneBar(host, 'mihrabRun', 0);
	reservePhoneBar(host, 'mihrabPhoneNav', 0);
	assert.deepEqual([phoneBarHeight(), phoneSideWidth()], [0, 0]);
});

test('من يكتب بالعرض: ما فوق الشيفرة وما تحتها خارج الشاشة والمنضدةُ أطولُ بقدرهما، ومن أغلق اللوحةَ عاد له كلُّ شيء [T409]', () => {
	const vars = {}, seen = [], host = { mainContainer: { style: { setProperty: (name, value) => vars[name] = value } }, layout: () => seen.push(phoneTakenHeight()), isRestored: () => true, whenRestored: Promise.resolve() };
	reservePhoneBar(host, 'mihrabKeyRow', 44);
	cutPhoneEdges(host, 109, 38);
	assert.deepEqual([phoneTakenHeight(), phoneBarHeight()], [44 - 109 - 38, 44], 'المنضدةُ لا تطول بقدر ما خرج، أو يُحسب خارجًا ما يقف فوقه صفُّ المفاتيح');
	assert.equal(vars['--mihrab-phone-cut'], '109px', 'الورقةُ لا ترفع المنضدة');
	cutPhoneEdges(host, 109, 38);
	assert.equal(seen.length, 2, 'خُطِّطت ولم يتغيّر شيء، فلا ينتهي التخطيط');
	cutPhoneEdges(host, 0, 0);
	reservePhoneBar(host, 'mihrabKeyRow', 0);
	assert.deepEqual([seen, vars['--mihrab-phone-cut']], [[44, -103, 44, 0], '0px']);
	assert.match(css, /\.mihrab-phone > \.monaco-grid-view \{\s*height: calc\(100% - var\(--mihrab-phone-top, 0px\) \+ var\(--mihrab-phone-cut, 0px\)\);\s*margin-top: calc\(var\(--mihrab-phone-top, 0px\) - var\(--mihrab-phone-cut, 0px\)\);/, 'الورقةُ لا ترفع المنضدة');
});

test('[T1195] أقلُّ ارتفاع المحرّر لا يزيد على ما بقي لمن يكتب بالعرض ولا ينزل عنه، ولو لم يكن فوق الشيفرة شيءٌ يُخرج، ويعود بإغلاق اللوحة', () => {
	const seen = [], mainContainer = { clientHeight: 122, style: { setProperty() { } } }, minimum = () => phoneEditorMinimum(70);
	const host = { mainContainer, layout: () => seen.push(minimum()), isRestored: () => true, whenRestored: Promise.resolve() };
	assert.equal(minimum(), 70, 'في المنبع وعلى سطح المكتب وبالطول كما هو');
	reservePhoneBar(host, 'mihrabKeyRow', 57);
	cutPhoneEdges(host, 0, 0, true);
	cutPhoneEdges(host, 0, 0, true);
	assert.deepEqual(seen, [70, 65], 'لم يُخطَّط بأقلَّ جديد');
	cutPhoneEdges(host, 11, 67, true);
	assert.equal(minimum(), 65, 'طُرح ما خرج عن الشاشة ممّا حُجز');
	mainContainer.clientHeight = 89;
	assert.equal(minimum(), 32, 'تأخّر عن ارتفاع النافذة');
	mainContainer.clientHeight = 40;
	assert.equal(minimum(), 0, 'سالبٌ في نافذةٍ أقصرَ من الصفّ');
	mainContainer.clientHeight = 145;
	assert.equal(minimum(), 70, 'زاد على ما في المنبع');
	cutPhoneEdges(host, 0, 0);
	mainContainer.clientHeight = 89;
	assert.equal(minimum(), 70, 'بقي بعد إغلاق اللوحة');
	reservePhoneBar(host, 'mihrabKeyRow', 0);
});

test('والمنضدةُ لم تُبنَ شبكتُها: لا عمودَ ولا رفعَ يخطّطها، وبعد الترميم مرّةً واحدة [T409]', async () => {
	let layouts = 0, restored = false;
	const whenRestored = Promise.resolve(), host = { mainContainer: { style: { setProperty() { } } }, layout: () => layouts++, isRestored: () => restored, whenRestored };
	reservePhoneBar(host, 'mihrabPhoneNav', NAV_SIDE_WIDTH, 'right');
	cutPhoneEdges(host, 109, 38);
	assert.equal(layouts, 0, 'خُطِّطت المنضدةُ قبل أن تُبنى شبكتُها');
	restored = true;
	await whenRestored;
	assert.equal(layouts, 1, 'لم تُخطَّط بعد الترميم مرّةً واحدة');
	cutPhoneEdges(host, 0, 0);
	reservePhoneBar(host, 'mihrabPhoneNav', 0);
});

test('ورقةُ العمود: عرضُه ما يُحجز له، وأزرارُه بارتفاع إصبعٍ في أقصر هاتف، والمنضدةُ بين العمودين في الاتّجاهين [T409]', () => {
	assert.match(css, new RegExp(`\\.mihrab-phone-nav\\.side \\{\\s*top: 0;\\s*left: auto;[^}]*flex-direction: column;[^}]*width: ${NAV_SIDE_WIDTH}px;\\s*height: auto;`));
	assert.match(css, /\.side > button \{\s*flex: 0 1 52px;\s*min-height: 48px;/);
	assert.ok(navItems(true).length * 48 <= 288, 'الوجهاتُ لا يسعها أقصرُ هاتفٍ بالعرض');
	assert.match(css, /\.mihrab-phone-nav\.side \.label \{\s*display: none;/);
	assert.match(css, /\.mihrab-phone > \.monaco-grid-view \{\s*width: auto;\s*margin-right: var\(--mihrab-phone-right, 0px\);\s*margin-left: var\(--mihrab-phone-left, 0px\);/, 'المنضدةُ تحت أحد العمودين');
	assert.match(css, /\.notifications-center\) \{\s*margin-right: var\(--mihrab-phone-right, 0px\);/, 'الإشعارُ يغطّي العمود');
});
