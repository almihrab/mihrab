// ‏[PHN-01 · T781 · T805] الإعداداتُ وما كُتب ولم يُحفظ منسوخةٌ خارج الصفحة: ما يُستعاد حين يضيع تخزينُها، وما يُنسخ، وما يقال.
// يشغّل patches/core/mihrabMirror.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_mirror.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { lossMessage, MirrorCopy, openMirror, restore } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabMirror.ts')).href);

const side = (files = {}) => ({
	files, writes: [], broken: undefined,
	async list() { return Object.keys(this.files); },
	async read(name) { if (this.broken === name) throw new Error('لا يُقرأ'); return this.files[name]; },
	async write(name, text) { this.writes.push(name); this.files[name] = text; },
	async delete(name) { delete this.files[name]; },
});

test('ضاع تخزينُ الصفحة: يعود كلُّ ما في النسخة', async () => {
	const page = side(), saved = { 'settings.json': '{"a":1}', 'keybindings.json': '[]', 'snippets/js.json': '{}' };
	assert.deepEqual((await restore(page, side({ ...saved }))).sort(), Object.keys(saved).sort());
	assert.deepEqual(page.files, saved);
});

test('ولا يُكتب فوق ما في الصفحة', async () => {
	const page = side({ 'settings.json': 'جديد' });
	assert.deepEqual(await restore(page, side({ 'settings.json': 'قديم', 'keybindings.json': '[]' })), ['keybindings.json']);
	assert.equal(page.files['settings.json'], 'جديد');
});

test('وملفٌّ فارغٌ في النسخة ملفّ', async () => {
	const page = side();
	assert.deepEqual(await restore(page, side({ 'settings.json': '' })), ['settings.json']);
	assert.equal(page.files['settings.json'], '');
});

test('يُنسخ ما تغيّر وحدَه', async () => {
	const page = side({ 'settings.json': '1', 'keybindings.json': '[]' }), mirror = side({ 'keybindings.json': '[]' }), copy = new MirrorCopy(page, mirror);
	await copy.run();
	assert.deepEqual(mirror.writes, ['settings.json']);
	await copy.run();
	page.files['settings.json'] = '2';
	await copy.run();
	assert.deepEqual(mirror.writes, ['settings.json', 'settings.json']);
	assert.equal(mirror.files['settings.json'], '2');
});

test('وما حذفه صاحبُه يُحذف من النسخة، وما غاب من أوّل الأمر يبقى فيها', async () => {
	const page = side({ 'snippets/a.json': '{}' }), mirror = side({ 'settings.json': 'محفوظ' }), copy = new MirrorCopy(page, mirror);
	await copy.run();
	delete page.files['snippets/a.json'];
	await copy.run();
	assert.deepEqual(mirror.files, { 'settings.json': 'محفوظ' });
});

test('وما تعذّرت قراءتُه لا يُظنّ محذوفًا', async () => {
	const page = side({ 'settings.json': '1' }), mirror = side(), copy = new MirrorCopy(page, mirror);
	await copy.run();
	page.broken = 'settings.json';
	await assert.rejects(copy.run());
	assert.equal(mirror.files['settings.json'], '1');
});

// قرصٌ وصفحةٌ يبقيان بين فتحٍ وفتح. و«بقي» عددُ ما يتمّ من الخطوات قبل أن يُغلق التطبيق.
const device = (page, mirror, { marked, folder = true, reopens = 2 } = {}) => {
	const state = { page: side(page), mirror: side(mirror), marked, folder, reopened: 0 };
	const cut = (target, left) => new Proxy(target, {
		get: (t, key) => typeof t[key] !== 'function' ? t[key] : (...args) => {
			if (left.steps-- <= 0) { throw new Error('أُغلق التطبيق'); }
			return t[key](...args);
		},
		set: (t, key, value) => { t[key] = value; return true; },
	});
	state.open = (steps = Infinity) => {
		const left = { steps }, place = { async marked() { return state.marked; }, async mark(mark) { state.marked = mark; }, async exists() { return state.folder; }, async create() { state.folder = true; }, reopen() { return state.reopened < reopens && !!++state.reopened; } };
		return openMirror(cut(state.page, left), cut(state.mirror, left), cut(place, left));
	};
	return state;
};

// يُغلق عند كلّ خطوةٍ بدورها ثمّ يُفتح من جديد. ⇒ عددُ الخطوات التي جُرّبت.
const cutEverywhere = async (make, check) => {
	for (let steps = 0; ; steps++) {
		const it = make();
		try { await it.open(steps); return steps; } catch (e) { assert.equal(e.message, 'أُغلق التطبيق'); }
		await check(it, await it.open(), `أُغلق بعد ${steps}`);
	}
};

test('أُغلق التطبيقُ في وسط الإعادة: يُكملها الفتحُ التالي ويقول إنّ الإعدادات عادت', async () => {
	const saved = { 'settings.json': '{"a":1}', 'keybindings.json': '[]' };
	const tried = await cutEverywhere(() => device({}, { ...saved }), async (it, { lost, settings }, at) => {
		assert.deepEqual({ lost, settings }, { lost: true, settings: true }, at);
		assert.deepEqual(it.page.files, saved, at);
		assert.deepEqual(it.mirror.files, saved, at);
		assert.equal((await it.open()).lost, false, `${at}: ويقال مرّةً واحدة`);
	});
	assert.ok(tried > 8, `جُرّبت ${tried} خطوات`);
});

test('أُغلق التطبيقُ في أوّل نسخة: لا يقال إنّ شيئًا تلف', async () => {
	const mine = { 'settings.json': '{"a":1}', 'keybindings.json': '[]' };
	const tried = await cutEverywhere(() => device({ ...mine }, {}, { folder: false }), async (it, { lost }, at) => {
		assert.equal(lost, false, at);
		assert.deepEqual(it.mirror.files, mine, at);
	});
	assert.ok(tried > 6, `جُرّبت ${tried} خطوات`);
});

test('ضاع التخزينُ والنسخةُ فارغة: يقال إنّه تلف، ولا يقال إنّ الإعدادات عادت', async () => {
	const { lost, settings } = await device({}, {}).open();
	assert.deepEqual({ lost, settings }, { lost: true, settings: false });
});

const TEXT = 'unsaved/empty-window/untitled/-1a2b', OTHER = 'unsaved/1f/vscode-remote/2';

test('عاد ما كُتب ولم يُحفظ: تُفتح الصفحةُ من جديدٍ بعد أن تمّت إعادتُه، ثمّ يقال إنّه عاد', async () => {
	const saved = { 'settings.json': '{}', [TEXT]: 'نصّ' }, it = device({}, { ...saved });
	assert.equal(await it.open(), undefined);
	assert.deepEqual({ page: it.page.files, marked: it.marked, reopened: it.reopened }, { page: saved, marked: 'restored', reopened: 1 });
	const { lost, settings, unsaved } = await it.open();
	assert.deepEqual({ lost, settings, unsaved, reopened: it.reopened }, { lost: true, settings: true, unsaved: [TEXT], reopened: 1 });
	assert.deepEqual(it.mirror.files, saved);
	assert.equal((await it.open()).lost, false);
});

test('ولا تُفتح من جديدٍ لإعداداتٍ وحدَها', async () => {
	const it = device({}, { 'settings.json': '{}' }), { settings, unsaved } = await it.open();
	assert.deepEqual({ settings, unsaved, reopened: it.reopened }, { settings: true, unsaved: [], reopened: 0 });
});

test('ومن حفظ النصَّ بعد إعادة الفتح وقبل أن تعمل النسخةُ لا يعود له القديم', async () => {
	const it = device({}, { [TEXT]: 'قديم', [OTHER]: 'آخر' });
	await it.open();
	delete it.page.files[TEXT];
	assert.deepEqual((await it.open()).unsaved, [OTHER]);
	assert.deepEqual([it.page.files, it.mirror.files], [{ [OTHER]: 'آخر' }, { [OTHER]: 'آخر' }]);
});

test('ومخزنٌ في الذاكرة لا يبقى فيه شيء: لا تُفتح الصفحةُ بلا نهاية، ولا يقال إنّ النصَّ عاد، ولا تُمحى نسختُه', async () => {
	const it = device({}, { [TEXT]: 'نصّ' });
	for (let n = 0; n < 2; n++) {
		assert.equal(await it.open(), undefined);
		it.page.files = {}; it.marked = undefined;
	}
	const { lost, settings, unsaved } = await it.open();
	assert.deepEqual({ lost, settings, unsaved, mirror: it.mirror.files }, { lost: true, settings: false, unsaved: [], mirror: { [TEXT]: 'نصّ' } });
});

test('أُغلق التطبيقُ في وسط إعادة ما لم يُحفظ: لا يضيع منه شيء، ويقال إنّه عاد', async () => {
	const saved = { 'settings.json': '{}', [TEXT]: 'نصّ', [OTHER]: 'آخر' };
	for (let steps = 0; ; steps++) {
		const it = device({}, { ...saved });
		try { await it.open(steps); assert.ok(steps > 6, `جُرّبت ${steps} خطوات`); return; } catch (e) { assert.equal(e.message, 'أُغلق التطبيق'); }
		assert.deepEqual((await it.open() ?? await it.open()).unsaved, [TEXT, OTHER], `أُغلق بعد ${steps}`);
		assert.deepEqual([it.page.files, it.mirror.files], [saved, saved], `أُغلق بعد ${steps}`);
	}
});

test('وما حُفظ أو تُرك قبل أن تلحق به النسخةُ يُحذف منها عند الفتح، وتبقى الإعدادات', async () => {
	const it = device({ [TEXT]: 'نصّ' }, { 'settings.json': 'محفوظ', [TEXT]: 'نصّ', [OTHER]: 'قديم' }, { marked: 'copied' });
	assert.deepEqual((await it.open()).unsaved, []);
	assert.deepEqual(it.mirror.files, { 'settings.json': 'محفوظ', [TEXT]: 'نصّ' });
});

test('الرسالةُ تقول ما وقع، ولا تطمئن على مشاريعَ لم توجد، ولا تذكر ثقةً لا ينتظرها مجلّد', () => {
	const say = loss => lossMessage({ settings: false, here: 0, elsewhere: false, projects: false, untrusted: false, ...loss });
	assert.equal(say({ settings: true, projects: true, untrusted: true }), 'تلفت بيانات محراب، فاستُعيدت إعداداتك من نسخة محفوظة. مشاريعك في مكانها، لكن ما كتبته ولم تحفظه ربما ضاع. وعند التشغيل سيسألك محراب هل تثق بالمجلد.');
	assert.equal(say({}), 'تلفت بيانات محراب، ولم توجد إعدادات محفوظة تُستعاد. وما لم تحفظه ربما ضاع.');
	assert.equal(say({ settings: true, here: 1, projects: true }), 'تلفت بيانات محراب، فاستُعيدت من نسخة محفوظة إعداداتك وما كتبته ولم تحفظه. احفظه الآن. مشاريعك في مكانها.');
	assert.equal(say({ here: 2 }), 'تلفت بيانات محراب، فاستُعيد من نسخة محفوظة ما كتبته ولم تحفظه. عاد نصان لم يُحفظا، فاحفظهما الآن.');
	assert.equal(say({ elsewhere: true }), 'تلفت بيانات محراب، فاستُعيد من نسخة محفوظة ما كتبته ولم تحفظه. وما كتبته في مجلد آخر تجده حين تفتحه.');
	for (const [here, text] of [[3, 'عادت 3 نصوص لم تُحفظ، فاحفظها الآن.'], [10, 'عادت 10 نصوص لم تُحفظ، فاحفظها الآن.'], [11, 'عاد 11 نصًا لم يُحفظ، فاحفظها الآن.']]) {
		assert.ok(say({ here }).endsWith(text), String(here));
	}
});
