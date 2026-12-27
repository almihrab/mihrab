// ‏[PHN-01 · T781] الإعداداتُ منسوخةٌ خارج الصفحة: ما يُستعاد حين يضيع تخزينُها، وما يُنسخ، وما يقال.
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
const device = (page, mirror, { marked = false, folder = true } = {}) => {
	const state = { page: side(page), mirror: side(mirror), marked, folder };
	const cut = (target, left) => new Proxy(target, {
		get: (t, key) => typeof t[key] !== 'function' ? t[key] : (...args) => {
			if (left.steps-- <= 0) { throw new Error('أُغلق التطبيق'); }
			return t[key](...args);
		},
		set: (t, key, value) => { t[key] = value; return true; },
	});
	state.open = (steps = Infinity) => {
		const left = { steps }, place = { marked: () => state.marked, async mark() { state.marked = true; }, async exists() { return state.folder; }, async create() { state.folder = true; } };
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

test('الرسالةُ تقول ما وقع، ولا تطمئن على مشاريعَ لم توجد، ولا تذكر ثقةً لا ينتظرها مجلّد', () => {
	assert.equal(lossMessage(true, true, true), 'تلفت بيانات محراب، فاستُعيدت إعداداتك من نسخة محفوظة. مشاريعك في مكانها، لكن ما كتبته ولم تحفظه ربما ضاع. وعند التشغيل سيسألك محراب هل تثق بالمجلد.');
	assert.equal(lossMessage(false, false, false), 'تلفت بيانات محراب، ولم توجد إعدادات محفوظة تُستعاد. وما لم تحفظه ربما ضاع.');
});
