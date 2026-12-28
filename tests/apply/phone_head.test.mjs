// ‏[PHN-01 · T623] رأسُ الهاتف سلوكيًّا: متى يظهر، وأزرارُه، والاسمُ المختصر، وبنودُ لوح النقاط، ومكانُه من أعلى المنضدة.
// يشغّل patches/core/mihrabHead.ts وmihrabPhoneBar.ts أنفسَهما (بلا استيراد، فلا يلزمهما بناء):
//   node --experimental-strip-types tests/apply/phone_head.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const core = name => join(ROOT, 'patches', 'core', name);
const { errorsLabel, errorsText, HEAD_HEIGHT, headButtons, headMenu, headShown, NAME_MIN_WIDTH, splitName } = await import(pathToFileURL(core('mihrabHead.ts')).href);
const { phoneBarHeight, phoneTakenHeight, reservePhoneBar } = await import(pathToFileURL(core('mihrabPhoneBar.ts')).href);
const css = readFileSync(core('mihrabPhoneHead.css'), 'utf8');

test('يظهر فوق المحرّر وحدَه: للشريط الجانبيّ واللوحة عنوانُهما، ومن يكتب بالعرض لا يرى إلّا الشيفرة', () => {
	const editor = { phone: true, sidebar: false, editor: true, typingWide: false };
	assert.equal(headShown(editor), true);
	for (const [what, change] of [['على الحاسوب', { phone: false }], ['فوق الشريط الجانبيّ', { sidebar: true }], ['فوق اللوحة المكبَّرة', { editor: false }], ['ومن يكتب بالعرض', { typingWide: true }]]) {
		assert.equal(headShown({ ...editor, ...change }), false, `الرأسُ يظهر ${what}`);
	}
});

test('الأزرار: التراجعُ والإعادةُ للنصّ، والعددُ حين توجد أخطاء، والنقاطُ دائمًا', () => {
	assert.deepEqual(headButtons(411, true, 0), ['undo', 'redo', 'more']);
	assert.deepEqual(headButtons(411, true, 2), ['errors', 'undo', 'redo', 'more']);
	assert.deepEqual(headButtons(411, false, 0), ['more'], 'صفحةُ الإعدادات فيها تراجعٌ لا معنى له');
});

test('زرُّ الاسم لا يضيق عن 120: «إعادة» وحدَها تنتقل إلى اللوح', () => {
	const edge = NAME_MIN_WIDTH + 4 * HEAD_HEIGHT;
	assert.deepEqual(headButtons(edge, true, 1), ['errors', 'undo', 'redo', 'more']);
	assert.deepEqual(headButtons(edge - 1, true, 1), ['errors', 'undo', 'more']);
	assert.deepEqual(headButtons(360, true, 3), ['errors', 'undo', 'redo', 'more'], 'أضيقُ هاتفٍ شائعٍ يفقد «إعادة»');
});

test('الاسمُ يُقصّ من وسطه ويبقى امتدادُه، ولا يضيع منه حرف', () => {
	for (const [name, parts] of [
		['main.ts', ['main.ts', '']],
		['calculator.test.ts', ['calculator.t', 'est.ts']],
		['Dockerfile', ['Dockerf', 'ile']],
		['.gitignore', ['.gitign', 'ore']],
		['الحاسبة_الكبرى.py', ['الحاسبة_ا', 'لكبرى.py']], // لا بين الكاف والباء
		['دليل_المستخدم.md', ['دليل_ا', 'لمستخدم.md']],
		['مستكشف.py', ['مستكشف.py', '']],
		['مستكشفمستقبلي.py', ['مستكشفمستقبلي', '.py']], // كلُّه متّصل
		// فيها الاتّجاهان: كلُّ نصفٍ يُرسم وحدَه، فيظهر «ain.pym» و«0262»
		['مشروع_main.py', ['مشروع_main.py', '']],
		['تقرير_2026.md', ['تقرير_2026.md', '']],
		['my_الحاسبة.py', ['my_الحاسبة.py', '']],
		['settings.json (نسخة العمل)', ['settings.json (نسخة العمل)', '']],
		['دليل_مستكشفمستقبلي.py', ['دليل_مستكشفمستقبلي', '.py']], // آخرُه أطولُ من أن يبقى
		// وليس امتدادًا ما طال أو فيه مسافة
		['notes.configuration', ['notes.configurat', 'ion']],
		['Extension: ASP.NET Core Snippets', ['Extension: ASP.NET Core Snipp', 'ets']],
	]) {
		assert.deepEqual(splitName(name), parts, name);
		assert.equal(splitName(name).join(''), name);
	}
	assert.deepEqual(splitName('كتاب_الدَرس.py'), ['كتاب_ا', 'لدَرس.py'], 'حركةٌ فُصلت عن حرفها');
	assert.equal(splitName('ملفّات👩‍💻جديدة.md').join(''), 'ملفّات👩‍💻جديدة.md');
});

test('نقطةُ التنبيه تُرى في السمة الفاتحة، على الزرّ وعلى «الحالة»', () => {
	assert.ok(css.includes("--mihrab-alert-dot: color-mix(in srgb, var(--vscode-editorWarning-foreground) 70%, var(--vscode-foreground));"), 'لونُ التحذير وحدَه 2.5:1');
	assert.equal(css.split('background: var(--mihrab-alert-dot);').length, 3);
});

test('عددُ الأخطاء: شكلُه لا يتّسع لثلاثة أرقام، وقارئُ الشاشة يقوله بالعربيّة', () => {
	assert.deepEqual([1, 99, 100].map(errorsText), ['1', '99', '+99']);
	assert.deepEqual([1, 2, 3, 10, 11, 101, 103].map(errorsLabel), ['خطأ واحد في الملف', 'خطآن في الملف', '3 أخطاء في الملف', '10 أخطاء في الملف', '11 خطأ في الملف', '101 خطأ في الملف', '103 أخطاء في الملف']);
});

test('لوحُ النقاط: ما كان في الرأس الذي حُذف، وما يلزم من يكتب، و«إغلاق» آخرًا', () => {
	const ids = o => headMenu({ first: [], open: true, text: true, redoHidden: false, icons: ['معاينة'], page: ['أفعال'], ...o }, i => i.id);
	assert.deepEqual(ids({}), [['find', 'symbol'], ['معاينة'], ['back', 'forward'], ['أفعال', 'commands'], ['close']], 'فاصلٌ لمجموعةٍ فارغة، أو ترتيبٌ آخر');
	assert.deepEqual(ids({ redoHidden: true })[0], ['redo', 'find', 'symbol'], '«إعادة» غابت من الرأس ومن اللوح');
	assert.deepEqual(ids({ text: false, icons: [] }), [['back', 'forward'], ['أفعال', 'commands'], ['close']], 'فاصلٌ لمجموعةٍ فارغة، أو بحثٌ في غير نصّ');
	assert.deepEqual(ids({ open: false, text: false, icons: [], page: [] }), [['back', 'forward'], ['commands']], '«إغلاق» ولا ملفَّ مفتوح');
	assert.deepEqual(ids({ first: ['الحالة'] })[0], ['الحالة'], 'التنبيهُ ليس أوّلَ اللوح');
	const commands = Object.fromEntries(headMenu({ first: [], open: true, text: true, redoHidden: true, icons: [], page: [] }, i => [i.id, i.command]).flat());
	assert.deepEqual(commands, { redo: 'redo', find: 'actions.find', symbol: 'workbench.action.gotoSymbol', back: 'workbench.action.navigateBack', forward: 'workbench.action.navigateForward', commands: 'workbench.action.showCommands', close: 'workbench.action.closeActiveEditor' });
});

test('مكانُه من أعلى المنضدة: يُطرح من ارتفاعها ولا يرفع ما يقف على أسفلها، ويعود حين يغيب', () => {
	const vars = {}, host = { mainContainer: { style: { setProperty: (name, value) => vars[name] = value } }, layout() { }, isRestored: () => true, whenRestored: Promise.resolve() };
	reservePhoneBar(host, 'mihrabPhoneNav', 60);
	reservePhoneBar(host, 'mihrabPhoneHead', HEAD_HEIGHT, 'top');
	assert.deepEqual([phoneTakenHeight(), phoneBarHeight(), vars['--mihrab-phone-top']], [108, 60, '48px']);
	reservePhoneBar(host, 'mihrabPhoneHead', 0, 'top');
	assert.deepEqual([phoneTakenHeight(), vars['--mihrab-phone-top']], [60, '0px']);
	reservePhoneBar(host, 'mihrabPhoneNav', 0);
});

test('الورقةُ بمقاسات المنطق: الرأسُ وأزرارُه وعنوانُ الشاشات الأخرى، والاسمُ يتبع خطَّ النظام', () => {
	const rule = selector => css.slice(css.indexOf(`${selector} {`)).split('}')[0];
	assert.match(rule('.monaco-workbench > .mihrab-phone-head'), new RegExp(`\\theight: ${HEAD_HEIGHT}px;`));
	assert.match(rule('.mihrab-phone-head > button'), new RegExp(`flex: 0 0 ${HEAD_HEIGHT}px;[^}]*height: ${HEAD_HEIGHT}px;`));
	assert.match(rule('.monaco-workbench.mihrab-phone-rows .part:is(.sidebar, .panel, .auxiliarybar) > .title'), new RegExp(`\\theight: ${HEAD_HEIGHT}px;`));
	assert.match(rule('.mihrab-phone-head > .name'), /font-size: calc\(13px \* var\(--mihrab-text-scale, 1\)\);/);
	assert.match(rule('.mihrab-phone-head .start'), /text-overflow: ellipsis;/);
	assert.match(rule('.mihrab-phone-head .end'), /flex: none;/);
	assert.match(rule('.mihrab-phone-head > .name'), /overflow: hidden;/, 'الاسمُ يُرسم فوق الأزرار');
	assert.deepEqual([...css.matchAll(/([^\n]*quick-input[^\n]*)\{\s*display: flex;/g)].map(m => m[1].trim()), ['.monaco-workbench.mihrab-phone .quick-input-list .quick-input-list-entry .quick-input-list-entry-action-bar .action-label.codicon-close'], 'زرُّ الإغلاق وحدَه يظهر في كلّ صفّ، لا ترسُ الاختصار في لوحة الأوامر');
	const panel = '.monaco-workbench.mihrab-phone-rows .part.panel > .title >';
	assert.match(rule(`${panel} .composite-bar-container .action-item.icon`), new RegExp(`max-width: ${HEAD_HEIGHT}px !important;[^}]*max-height: ${HEAD_HEIGHT}px !important;`));
	assert.ok(css.includes(`${panel} .global-actions .action-item:has(> .action-label.checked),\n${panel} .title-actions .action-item:has(.codicon-split-horizontal) {\n\tdisplay: none;`), 'أزرارُ الطرفيّة تغطّي اسمَها');
	assert.match(rule('.monaco-workbench.mihrab-phone-rows .monaco-sash.horizontal.minimum:not(.part *)'), /display: none;/, 'مقبضُ التكبير يأخذ لمسَ عنوان اللوحة');
});
