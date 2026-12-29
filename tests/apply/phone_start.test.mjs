// ‏[PHN-01 · T404] شاشةُ البداية على الهاتف سلوكيًّا: متى تظهر، وبأيّ شيءٍ يُبدأ في التطبيق والمتصفّح، وآخرُ المشاريع، واسمُ المشروع الجديد.
// يشغّل patches/core/mihrabStart.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_start.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { fileNameProblem, FIRST_FILE, isProjectsRoot, latestProjects, projectNameProblem, startPromise, startRows, startShown } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabStart.ts')).href);
const ids = state => startRows({ app: false, folders: false, git: false, ...state }).map(row => row.id);

test('تظهر حين لا شيءَ مفتوحًا، وفي مجلّد المشاريع الذي يفتحه التطبيق، لا في مشروع', () => {
	const shown = state => startShown({ phone: true, sidebar: false, server: false, editors: false, folder: 'none', ...state });
	assert.equal(shown({}), true);
	assert.equal(shown({ folder: 'projects' }), true, 'أوّلُ فتحٍ للتطبيق بلا شاشة بداية');
	assert.equal(shown({ folder: 'other' }), false, 'فوق مشروعٍ مفتوح');
	assert.equal(shown({ folder: 'empty' }), true, 'مشروعٌ جديدٌ بلا إرشادٍ إلى أوّل ملفّ [T975]');
	assert.equal(shown({ editors: true }), false, 'فوق ملفٍّ مفتوح');
	assert.equal(shown({ sidebar: true }), false, 'يقرؤها قارئُ الشاشة تحت «الملفّات»');
	assert.equal(shown({ phone: false }), false, 'على جهازٍ لوحيّ، وصفحةُ الترحيب فيه باقية');
	assert.equal(shown({ server: true }), false, 'وعدُ المتصفّح يظهر لحظةً في التطبيق، أو لمن ملفّاتُه على خادم');
});

test('لا يُعرض ما لا يعمل: لا مشروعَ ولا استنساخَ بلا خادم، ولا مجلّدَ حيث لا يختاره المتصفّح', () => {
	assert.deepEqual(ids({ app: true, git: true, folders: true }), ['newProject', 'clone', 'openFolder']);
	assert.deepEqual(ids({ app: true, folders: true }), ['newProject', 'openFolder'], 'استنساخٌ بلا Git');
	assert.deepEqual(ids({ folders: true, git: true }), ['openFolder', 'newFile', 'openFile']);
	assert.deepEqual(ids({}), ['newFile', 'openFile'], 'سفاري لا يختار مجلّدًا');
	const hint = app => startRows({ app, folders: true, git: true }).find(row => row.id === 'openFolder').hint;
	assert.notEqual(hint(true), hint(false), 'التطبيقُ يفتح ما فيه، لا ملفّاتِ الهاتف');
});

test('الوعدُ يصحّ حيث يُقال: الخادمُ يُذكر في المتصفّح، والشبكةُ في التطبيق', () => {
	assert.match(startPromise(true), /لا يحتاج إلى الشبكة/);
	assert.match(startPromise(false), /لا ترفع إلى خادم/);
});

test('مشاريعُك: ما فُتح أخيرًا أوّلًا، وما حُذف لا يُعرض، والمخفيُّ لا يُعدّ', () => {
	assert.deepEqual(latestProjects(['أ', 'ب', 'ج'], ['ج', 'محذوف', 'أ']), ['ج', 'أ', 'ب']);
	assert.deepEqual(latestProjects(['أ', 'ب', 'ج', 'د'], ['د', 'د']), ['د', 'أ', 'ب', 'ج'], 'مكرَّرٌ في السجلّ، أو ناقصٌ من «كل المشاريع»');
	assert.deepEqual(latestProjects(['.git', 'أ'], ['.git']), ['أ']);
	assert.deepEqual(latestProjects([], ['أ']), []);
});

test('جذرُ المشاريع في التطبيق وحدَه: مجلّدٌ باسم projects في غيره مشروعُ صاحبه', () => {
	const root = '/data/user/0/dev.mihrab.ide/files/home/projects';
	assert.equal(isProjectsRoot(true, root), true);
	assert.equal(isProjectsRoot(false, root), false);
	assert.equal(isProjectsRoot(true, `${root}/مشروعي`), false);
	assert.equal(isProjectsRoot(true, `${root}/projects`), false);
});

test('اسمُ المشروع: ما يصلح مجلّدًا، ولا يكرّر غيرَه', () => {
	const problem = (value, existing = []) => projectNameProblem(value, existing);
	for (const good of ['مشروعي', 'لعبة الحروف', 'app-2', ' أ ', 'a.b', 'ا'.repeat(127), `a${'ا'.repeat(127)}`]) {
		assert.equal(problem(good), undefined, good);
	}
	for (const bad of ['', '   ', 'a/b', 'a\\b', 'a\nb', '.', '.'.repeat(2), '.مخفي', ' .مخفي', 'ا'.repeat(128)]) {
		assert.ok(problem(bad), JSON.stringify(bad));
	}
	assert.match(problem(' أ ', ['أ']), /بهذا الاسم/, 'المسافةُ حول الاسم تُزال قبل الإنشاء، فيُفتح مشروعٌ قائمٌ على أنّه جديد');
	assert.notEqual(problem(''), problem('a/b'), 'رسالةٌ واحدةٌ لسببين');
	assert.doesNotMatch(problem('a\nb'), /\//, 'يقول «لا تستعمل /» لمن لم يكتبها');
});

test('أوّلُ ملفٍّ في مشروعٍ فارغ: مثالُه اسمٌ مقبول، ورسائلُه عن الملفّ لا المشروع [T975]', () => {
	assert.equal(fileNameProblem(FIRST_FILE.hint.split(' ').at(-1), []), undefined);
	for (const [value, existing] of [['', []], ['a.py', ['a.py']]]) {
		assert.match(fileNameProblem(value, existing), /ملف/, JSON.stringify(value));
		assert.notEqual(fileNameProblem(value, existing), projectNameProblem(value, existing), 'يقول «مشروع» لمن ينشئ ملفًّا');
	}
	assert.equal(fileNameProblem('.gitignore', []), undefined);
	for (const outside of ['.', '.'.repeat(2), `${'.'.repeat(2)}/a.py`, 'a\\b', 'a\nb']) {
		assert.ok(fileNameProblem(outside, []), `يخرج من المشروع: ${JSON.stringify(outside)}`);
	}
});
