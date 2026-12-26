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
const { NAV_HEIGHT, navAction, navActive, navItems } = await import(pathToFileURL(core('mihrabNav.ts')).href);
const { phoneBarHeight, reservePhoneBar } = await import(pathToFileURL(core('mihrabPhoneBar.ts')).href);
const css = readFileSync(core('mihrabPhoneNav.css'), 'utf8');
const ids = items => items.map(i => i?.id ?? null);

test('خمسُ وجهاتٍ من اليمين، والأوامرُ في الوسط: في التطبيق الطرفيّةُ والتغييرات، وفي المتصفّح الإضافاتُ وموضعُ الإعدادات فارغ', () => {
	assert.deepEqual(ids(navItems(true)), ['files', 'search', 'commands', 'terminal', 'changes']);
	assert.deepEqual(ids(navItems(false)), ['files', 'search', 'commands', 'extensions', null]);
	for (const app of [true, false]) {
		const items = navItems(app);
		assert.equal(items[2].icon, 'arch', 'الأوامرُ بلا قوس محراب');
		assert.deepEqual(items.slice(0, 3), navItems(!app).slice(0, 3), 'الثلاثُ الأولى تختلف بين التطبيق والمتصفّح');
	}
	const labels = navItems(true).map(i => i.label);
	assert.deepEqual(labels, ['الملفّات', 'البحث', 'الأوامر', 'الطرفيّة', 'التغييرات']);
});

test('كلُّ وجهةٍ تفتح ما يُرى فيها، وتُعرف ظاهرةً به', () => {
	const by = Object.fromEntries([...navItems(true), ...navItems(false)].filter(Boolean).map(i => [i.id, i]));
	assert.equal(by.files.view, 'workbench.view.explorer');
	assert.equal(by.search.view, 'workbench.view.search');
	assert.equal(by.extensions.view, 'workbench.view.extensions');
	assert.equal(by.changes.view, 'workbench.view.scm');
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
	assert.equal(navActive(app, { sidebar: 'workbench.view.scm', panel: true }), 'changes');
	assert.equal(navActive(web, { sidebar: undefined, panel: true }), undefined, 'لا طرفيّةَ في المتصفّح تُعلَّم');
	assert.equal(navActive(web, { sidebar: 'workbench.view.debug', panel: false }), undefined);
	assert.equal(navActive(app, { sidebar: 'workbench.view.debug', panel: true }), undefined, 'الطرفيّةُ تحت شريطٍ جانبيٍّ لا تُعلَّم');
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

test('مكانُ الشريط: 60 من أسفل المنضدة، يتبادله مع صفّ المفاتيح ولا يُجمع إليه', () => {
	assert.equal(NAV_HEIGHT, 60);
	assert.match(css, /\.monaco-workbench > \.mihrab-phone-nav \{\s*position: absolute;[^}]*bottom: 0;[^}]*height: 60px;/, 'الشريطُ في غير أسفل المنضدة أو بغير ارتفاعه');
	assert.match(css, /> button,\s*\.mihrab-phone-nav > \.slot \{\s*flex: 1 1 0;\s*min-width: 48px;/, 'الوجهاتُ غيرُ متساوية أو أضيقُ من إصبع');
	assert.ok(320 / navItems(true).length >= 48, 'خمسُ وجهاتٍ لا تسعها شاشةٌ بعرض 320');
	assert.match(css, /button\.cmd svg \{\s*width: 26px;\s*height: 33px;/, 'القوسُ بحجم أيقونةٍ عاديّة، لا يعلو على جيرانه');
	const host = { mainContainer: { style: { setProperty() { } } }, layout() { } };
	reservePhoneBar(host, 'mihrabPhoneNav', NAV_HEIGHT);
	assert.equal(phoneBarHeight(), 60);
	reservePhoneBar(host, 'mihrabKeyRow', 50);
	assert.equal(phoneBarHeight(), 60, 'المحجوزُ مجموعٌ لا الأطول');
	reservePhoneBar(host, 'mihrabPhoneNav', 0);
	assert.equal(phoneBarHeight(), 50);
	reservePhoneBar(host, 'mihrabKeyRow', 0);
	assert.equal(phoneBarHeight(), 0);
});
