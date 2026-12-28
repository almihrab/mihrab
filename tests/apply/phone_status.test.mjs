// ‏[PHN-01 · T623] «الحالة» على الهاتف سلوكيًّا: أين يذهب كلُّ بندٍ من شريط الحالة، وبأيّ اسم.
// يشغّل patches/core/mihrabStatus.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_status.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { notificationsLabel, statusEnabled, statusGroups, statusItems, statusLabel } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabStatus.ts')).href);
const item = (id, text, more) => ({ id, text, aria: text, alert: false, busy: false, enabled: true, ...more });
const ids = items => statusGroups(items).map(group => group.map(i => i.id));

test('كلُّ بندٍ يُقرأ وحدَه: ما لا يُعرف من نصّه يسبقه اسمُه، وغيرُه كما يقوله قارئُ الشاشة', () => {
	assert.equal(statusLabel(item('status.editor.eol', 'LF')), 'نهاية السطر: LF');
	assert.equal(statusLabel(item('status.editor.encoding', 'UTF-8')), 'الترميز: UTF-8');
	assert.equal(statusLabel(item('status.editor.mode', 'Python')), 'لغة الملف: Python');
	assert.equal(statusLabel(item('status.editor.selection', 'س 1، ع 12')), 'المؤشر: س 1، ع 12');
	assert.equal(statusLabel(item('status.editor.indentation', 'مسافات: 4', { aria: 'Select Indentation' })), 'مسافات: 4');
	assert.equal(statusLabel(item('status.problems', '20', { aria: 'أخطاء: 2' })), 'أخطاء: 2', 'العددان ملتصقان بلا أيقونتيهما');
	assert.equal(statusLabel(item('status.workbench.keyboardLayout', 'التخطيط: us')), 'تخطيط لوحة المفاتيح: us');
	assert.equal(statusLabel(item('status.scm.0', 'main*', { aria: 'repo (Git) - main*, التبديل إلى فرع' })), 'الفرع: main*');
	assert.equal(statusLabel(item('status.scm.1', '', { aria: 'repo (Git) - النشر إلى GitHub' })), 'النشر إلى GitHub', 'اسمُ المستودع يقلب اتّجاه السطر');
	assert.equal(statusLabel(item('ext.lint', 'ESLint', { alert: true })), 'تنبيه: ESLint', 'تحذيرٌ لا يقول إنّه تحذير');
	assert.equal(statusLabel(item('vscode.git', 'أحمد (قبل 3 أيام)', { aria: 'git-commit  أحمد (قبل 3 أيام), [عرض](command:git.show)' })), 'أحمد (قبل 3 أيام)', 'وصفُ بند الإضافة أسماءُ أيقوناتٍ وتلميحٌ خامّ');
	assert.equal(statusLabel(item('ext.sync', '0 1', { aria: 'مزامنة التغييرات' })), 'مزامنة التغييرات', 'أرقامٌ بلا أيقوناتها لا تقول ما هي');
	assert.equal(statusLabel(item('status.editor.eol', '', { aria: 'وصف' })), 'وصف', 'اسمٌ بلا قيمة');
});

test('البندُ يُقرأ من عنصره، ولمسُه لمسٌ لعنصره هو ولو شاركه غيرُه المعرّف', () => {
	const tapped = [];
	const entry = (id, text, { classes = [], spin = false, display = '' } = {}) => ({
		id, style: { display }, classList: { contains: name => classes.includes(name) }, getAttribute: () => `وصف ${text}`,
		querySelector: selector => selector === '.statusbar-item-label' ? { textContent: ` ${text} `, click: () => tapped.push(text) } : selector === '.codicon-modifier-spin' && spin ? {} : null,
	});
	const items = statusItems([entry('ext', 'Build', { classes: ['has-command'] }), entry('ext', 'Upload', { classes: ['warning-kind'], spin: true }), entry('status.editor.eol', 'LF', { display: 'none' })]);
	assert.deepEqual(items.map(({ tap, ...rest }) => rest), [
		{ id: 'ext', text: 'Build', aria: 'وصف Build', alert: false, busy: false, enabled: true },
		{ id: 'ext', text: 'Upload', aria: 'وصف Upload', alert: true, busy: true, enabled: false },
	], 'بندٌ أخفاه صاحبُه في الصفحة، أو قُرئ البندُ خطأ');
	items[1].tap();
	assert.deepEqual(tapped, ['Upload'], 'لمسُ «Upload» شغّل غيرَه');
	assert.deepEqual(['error-kind', 'offline-kind', 'prominent-kind'].map(kind => statusItems([entry('x', 'x', { classes: [kind] })])[0].alert), [true, true, false]);
});

test('الصفحة: ما يحتاج انتباهًا أوّلًا، ثمّ الملفّ، ثمّ الباقي بترتيب الشريط', () => {
	assert.deepEqual(ids([item('status.host', 'خادم'), item('ext.lint', 'خطأ', { alert: true }), item('status.editor.eol', 'LF'), item('status.problems', '0'), item('status.editor.mode', 'Python')]),
		[['ext.lint'], ['status.editor.eol', 'status.editor.mode'], ['status.host', 'status.problems']]);
	assert.deepEqual(ids([item('status.host', 'خادم')]), [['status.host']], 'مجموعةٌ فارغةٌ تصير فاصلًا في أوّل الصفحة');
});

test('ما له مكانٌ غيرُها لا يتكرّر فيها، ولا سطرَ فارغ، ولا يُفقد غيرُ ذلك شيء', () => {
	const rest = ['status.host', 'status.progress', 'ext.any'];
	assert.deepEqual(ids([item('status.workspaceTrust', 'الوضع المقيد'), item('status.notifications', '', { aria: 'الإشعارات' }), item('ext.empty', ' '), ...rest.map(id => item(id, id))]), [rest]);
	assert.deepEqual(ids([]), []);
	const host = more => ids([item('status.host', '', { aria: 'remote', ...more })]);
	assert.deepEqual(host({}), [], '«remote» وحدَها لا تعني شيئًا');
	assert.deepEqual(host({ alert: true }), [['status.host']], 'انقطع الخادمُ ولا يُقال'); // ولو كان أيقونةً بلا نصّ
});

test('ما لا أمرَ له، وما أمرُه تلميحٌ على الشريط المخفيّ، يُقرأ ولا يُلمس', () => {
	const on = (id, enabled) => statusEnabled(item(id, 'x', { enabled }));
	assert.deepEqual([on('status.editor.eol', true), on('status.editor.eol', false), on('status.languageStatus', true)], [true, false, false]);
});

test('عددُ الإشعارات في اسم بندها، ولا يُكتب «0»', () => {
	assert.equal(notificationsLabel(3), 'الإشعارات (3)');
	assert.equal(notificationsLabel(0), 'الإشعارات');
});
