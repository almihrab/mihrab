// ‏[WEB-03 · T776] مجلّدٌ اختير وأُنهيت الصفحةُ والمنتقي مفتوح: متى تقول الصفحةُ التالية إنّه لم يُفتح، ومتى تسكت.
// يشغّل patches/core/mihrabFolderPick.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/folder_pick.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { FolderPick, folderPick } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabFolderPick.ts')).href);

const MINUTE = 60 * 1000;
/** علامةُ تبويبٍ: تخزينُها يبقى بعد إعادة تحميل الصفحة. */
function tab() {
	const map = new Map(), clock = { time: 1e9 };
	const storage = { getItem: k => map.get(k) ?? null, setItem: (k, v) => { map.set(k, String(v)); }, removeItem: k => { map.delete(k); } };
	return { map, clock, page: () => new FolderPick(() => storage, () => clock.time) };
}
/** منتقٍ لا يعود: أُنهيت الصفحةُ وهو مفتوح. */
const never = () => new Promise(() => {});

test('أُنهيت الصفحةُ والمنتقي مفتوح: تقولها التاليةُ حتّى يجيب صاحبُها، ثمّ تنساها', () => {
	const t = tab();
	t.page().during(never);
	t.clock.time += MINUTE;
	assert.equal(t.page().isLost(), true);
	const again = t.page(); // أُنهيت ثانيةً قبل أن يجيب
	assert.equal(again.isLost(), true);
	again.forget();
	assert.equal(t.page().isLost(), false);
});

test('عاد فاختار قبل أن تسأل الصفحة: لا رسالةَ والمنتقي مفتوح، وعلامتُه باقيةٌ إن أُنهيت ثانية', () => {
	const t = tab();
	t.page().during(never);
	const back = t.page();
	back.during(never);
	assert.equal(back.isLost(), false);
	assert.equal(t.page().isLost(), true);
});

test('في المتصفّح: العلامةُ في تخزين علامة التبويب، وبساعةٍ لا تبدأ من الصفر مع كلّ صفحة', async () => {
	const t = tab(), had = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
	Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: { setItem: (k, v) => t.map.set(k, v), removeItem: k => t.map.delete(k) } });
	try {
		await folderPick.during(async () => {
			assert.equal(t.map.size, 1);
			assert.ok(Math.abs(Date.now() - Number([...t.map.values()][0])) < MINUTE, 'ليست ساعةَ النظام');
		});
	} finally {
		if (had) { Object.defineProperty(globalThis, 'sessionStorage', had); } else { delete globalThis.sessionStorage; }
	}
});

test('عاد المنتقي بمجلّد: يصل صاحبَه، ولا رسالةَ بعد إعادة التحميل', async () => {
	const t = tab(), folder = {};
	assert.equal(await t.page().during(async () => folder), folder);
	assert.equal(t.page().isLost(), false);
});

test('أُلغي المنتقي: يصل الخطأُ كما هو، ولا رسالة', async () => {
	const t = tab(), abort = new Error('AbortError');
	await assert.rejects(t.page().during(async () => { throw abort; }), e => e === abort);
	assert.equal(t.page().isLost(), false);
});

test('العلامةُ مكتوبةٌ قبل أن يُفتح المنتقي', async () => {
	const t = tab();
	await t.page().during(async () => assert.equal(t.map.size, 1));
	assert.equal(t.map.size, 0);
});

test('صفحةٌ لم يُفتح فيها منتقٍ تسكت', () => {
	assert.equal(tab().page().isLost(), false);
});

test('عاد بعد نصف ساعةٍ أو أكثر، أو رجعت الساعة: تسكت', () => {
	for (const [passed, want] of [[29 * MINUTE, true], [30 * MINUTE, false], [-MINUTE, false]]) {
		const t = tab();
		t.page().during(never);
		t.clock.time += passed;
		assert.equal(t.page().isLost(), want, `${passed / MINUTE} دقيقة`);
	}
});

test('تخزينٌ محجوبٌ لا يمنع فتحَ المجلّد ولا الإقلاع', async () => {
	const page = () => new FolderPick(() => { throw new Error('SecurityError'); }, () => 1e9);
	assert.equal(await page().during(async () => 'folder'), 'folder');
	assert.equal(page().isLost(), false);
});
