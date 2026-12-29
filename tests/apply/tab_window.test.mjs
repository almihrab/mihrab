// ‏[WEB-03 · T658] لكلّ علامة تبويبٍ معرّفُها: من يأخذ أيَّ معرّف، ومتى يعود إليه.
// يشغّل patches/core/mihrabTabWindow.ts نفسَه (بلا استيراد، فلا يلزمه بناء)، بأقفالٍ لها دلالةُ ‏Web Locks:
//   node --experimental-strip-types tests/apply/tab_window.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { FIRST_TAB, TabWindows, claimTabWindow, isTabId, shortName, tabWindows } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabTabWindow.ts')).href);

class Store {
	map = new Map();
	constructor(from) { if (from) this.map = new Map(from.map); }
	get length() { return this.map.size; }
	key(i) { return [...this.map.keys()][i] ?? null; }
	getItem(k) { return this.map.get(k) ?? null; }
	setItem(k, v) { this.map.set(k, String(v)); }
	removeItem(k) { this.map.delete(k); }
}

/** متصفّحٌ بأقفالٍ مشتركة: القفلُ لصاحبه حتّى يُحَلَّ وعدُه أو تُغلق علامتُه، ومن سأل عن مأخوذٍ أُجيب فورًا بـ‏`null`. */
class Browser {
	held = new Map(); shared = new Store(); time = 1e6;
	open(session = new Store(), over = {}) {
		const tab = {}, locks = {
			request: (name, options, callback) => new Promise((resolve, reject) => {
				const grant = async () => {
					this.held.set(name, tab);
					try { resolve(await callback({ name })); } catch (e) { reject(e); } finally { if (this.held.get(name) === tab) this.release(name); }
				};
				if (!this.held.has(name)) { grant(); return; }
				Promise.resolve(callback(null)).then(resolve, reject);
			}),
		};
		tab.session = session;
		tab.windows = new TabWindows(() => ({ locks, session, shared: this.shared, now: () => ++this.time, ...over }));
		return tab;
	}
	release(name) { this.held.delete(name); }
	close(tab) { for (const [name, owner] of [...this.held]) if (owner === tab) this.release(name); }
}
const claimed = async tab => { const id = await tab.windows.claim(); return id; };

test('الأولى تأخذ معرّفَ المنبع، فتقرأ ما كُتب قبل الرقعة؛ والثانية معرّفًا آخر', async () => {
	const b = new Browser(), A = b.open(), B = b.open(), C = b.open();
	assert.deepEqual([await claimed(A), await claimed(B), await claimed(C)], ['empty-window', 'empty-window-2', 'empty-window-3']);
	assert.equal(FIRST_TAB, 'empty-window');
	assert.ok(A.windows.isNew && B.windows.isNew);
});

test('علامتان تُفتحان في اللحظة نفسها لا تأخذان معرّفًا واحدًا', async () => {
	const b = new Browser(), ids = await Promise.all([1, 2, 3, 4].map(() => claimed(b.open())));
	assert.equal(new Set(ids).size, 4);
});

test('إعادةُ التحميل تعيد المعرّفَ نفسَه، ولو تأخّر تحرّرُ القفل قليلًا، ولا تُعدّ علامةً جديدة', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	await claimed(A); await claimed(B);
	b.close(B);
	const again = b.open(B.session);
	assert.equal(await claimed(again), 'empty-window-2');
	assert.equal(again.windows.isNew, false);
	const late = b.open(again.session);
	setTimeout(() => b.close(again), 400);
	assert.equal(await claimed(late), 'empty-window-2');
	assert.equal(late.windows.isNew, false);
});

test('متصفّحٌ مشغولٌ يتأخّر جوابُه لا يُفقد العلامةَ معرّفَها', async () => {
	const b = new Browser(), A = b.open();
	await claimed(A); b.close(A);
	const { locks } = b.open().windows.environment();
	const slow = b.open(A.session, { locks: { request: async (...args) => { await new Promise(r => setTimeout(r, 1200)); return locks.request(...args); } } });
	assert.equal(await claimed(slow), 'empty-window');
	assert.equal(slow.windows.isNew, false);
});

test('العلامةُ المكرَّرة تأخذ معرّفًا جديدًا في أقلّ من ثانية، ويبقى معها بعد إعادة تحميلها', async () => {
	const b = new Browser(), A = b.open();
	await claimed(A);
	const copy = b.open(new Store(A.session)), start = Date.now();
	assert.equal(await claimed(copy), 'empty-window-2');
	assert.ok(Date.now() - start < 1000, `انتظرت ${Date.now() - start}ms`);
	assert.equal(copy.windows.isNew, true);
	b.close(copy);
	assert.equal(await claimed(b.open(copy.session)), 'empty-window-2');
});

test('بعد إغلاق الكلّ تعود آخرُ علامةٍ استُعملت، لا أوّلُ رقم', async () => {
	const b = new Browser(), A = b.open(), B = b.open(), C = b.open();
	for (const t of [A, B, C]) await claimed(t);
	B.windows.touch();
	for (const t of [A, B, C]) b.close(t);
	assert.deepEqual([await claimed(b.open()), await claimed(b.open()), await claimed(b.open()), await claimed(b.open())],
		['empty-window-2', 'empty-window-3', 'empty-window', 'empty-window-4']);
});

test('«نافذة جديدة» تأخذ معرّفًا لم يُستعمل، ولو أُغلقت علامةٌ قبلها، وتعرف صاحبتَها إلى أن يُعاد تحميلُها [T746]', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	await claimed(A); await claimed(B);
	b.close(B);
	const asked = new Store(); asked.setItem('mihrab.tabWindow.opener', 'empty-window');
	const N = b.open(asked);
	assert.equal(await claimed(N), 'empty-window-3');
	assert.equal(N.windows.opener, 'empty-window');
	assert.ok(N.windows.isNew);
	b.close(N);
	const again = b.open(N.session);
	assert.equal(await claimed(again), 'empty-window-3');
	assert.equal(again.windows.opener, undefined);
	const copy = b.open(new Store(again.session));
	assert.equal(await claimed(copy), 'empty-window-2', 'ومن كرّرها لم يطلب «نافذة جديدة»');
	assert.equal(copy.windows.opener, undefined);
	b.close(copy);
	const plain = b.open();
	assert.equal(await claimed(plain), 'empty-window-2', 'من فتح المتصفّحَ بنفسه يعود إليه ما أُغلق');
	assert.equal(plain.windows.opener, undefined);
});

test('ما لا يُنقل من علامةٍ أُغلقت (دفترٌ مثلًا) تأخذ معرّفَه أوّلُ علامةٍ يفتحها صاحبُه، ولو فُتحت بعدها نوافذُ جديدة [T746]', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	await claimed(A); await claimed(B);
	b.close(B);
	for (let n = 0; n < 5; n++) {
		const asked = new Store(); asked.setItem('mihrab.tabWindow.opener', 'empty-window');
		const N = b.open(asked);
		assert.equal(await claimed(N), `empty-window-${n + 3}`);
		N.windows.keep('empty-window-2');
		b.close(N);
	}
	const plain = b.open();
	assert.equal(await claimed(plain), 'empty-window-2');
	b.close(plain);
	const first = b.open(), later = b.open();
	assert.deepEqual([await claimed(first), await claimed(later)], ['empty-window-2', 'empty-window-7']);
	b.close(first); b.close(later);
	assert.equal(await claimed(b.open()), 'empty-window-7', 'أُخذ معرّفُ الدفتر، فلم يعد مقدَّمًا على الأحدث');
	const lost = new Browser(), only = lost.open();
	only.windows.keep('empty-window-5');
	assert.equal(await claimed(only), 'empty-window-5', 'ضاع وقتُ استعماله في تخزينٍ ممتلئ');
	const full = b.open(new Store(), { shared: { length: 0, key: () => null, getItem: () => null, removeItem() { }, setItem() { throw new Error('ممتلئ'); } } });
	full.windows.keep('empty-window-2');
});

test('نافذةٌ جديدةٌ من نافذةٍ جديدة صاحبتُها الأقرب [T746]', async () => {
	const b = new Browser(), A = b.open(), ask = from => { const s = new Store(from); s.removeItem('mihrab.tabWindow'); s.setItem('mihrab.tabWindow.opener', from.getItem('mihrab.tabWindow')); return s; };
	await claimed(A);
	const N = b.open(ask(A.session)); await claimed(N);
	const M = b.open(ask(N.session));
	assert.equal(await claimed(M), 'empty-window-3');
	assert.equal(M.windows.opener, 'empty-window-2');
});

test('و«نافذة جديدة» لا تأخذ المعرّفَ الأوّل ولو لم يُعرف له استعمال، ولا معرّفَ علامةٍ حيّةٍ أو تُحمَّل [T746]', async () => {
	const b = new Browser(), asked = () => { const s = new Store(); s.setItem('mihrab.tabWindow.opener', ''); return s; };
	b.shared.setItem('mihrab.tabWindow.back.empty-window-2', String(b.time));
	const N = b.open(asked()), M = b.open(asked());
	assert.deepEqual(await Promise.all([claimed(N), claimed(M)]).then(ids => ids.sort()), ['empty-window-3', 'empty-window-4']);
	assert.equal(N.windows.opener, '');
	const lost = new Browser();
	lost.shared.setItem('mihrab.tabWindow.keeps.empty-window-2', '1');
	assert.equal(await claimed(lost.open(asked())), 'empty-window-3', 'فيه دفترٌ ضاع وقتُ استعماله');
});

test('مفتاحٌ غريبٌ في التخزين لا يصير معرّفًا', async () => {
	const b = new Browser();
	b.shared.setItem('mihrab.tabWindow.used.../../x', '9999999');
	const A = b.open(); A.session.setItem('mihrab.tabWindow', '../User');
	assert.equal(await claimed(A), 'empty-window');
	assert.deepEqual(['empty-window', 'empty-window-12', 'empty-window-', 'empty-window-2/x', '1735689600'].map(isTabId), [true, true, false, false, false]);
});

test('حيث لا عزل يُقلع المحرّرُ بالمعرّف المشترك كما كان: بلا أقفال، أو تخزينٌ يرمي', async () => {
	const b = new Browser(), refuse = () => { throw new Error('SecurityError'); };
	for (const over of [{ locks: undefined }, { get session() { return refuse(); } }, { session: { getItem: refuse } }]) {
		const tab = b.open(undefined, over);
		if (Object.getOwnPropertyDescriptor(over, 'session')?.get) tab.windows = new TabWindows(() => refuse());
		assert.equal(await claimed(tab), 'empty-window');
		assert.equal(tab.windows.id, undefined);
		assert.equal(tab.windows.isNew, false);
	}
});

test('متصفّحٌ لا يجيب عن الأقفال لا يوقف الإقلاع، وما يصل بعد اليأس لا يُحجَز', { timeout: 10000 }, async () => {
	let answer;
	const b = new Browser(), tab = b.open(undefined, { locks: { request: (_n, _o, cb) => new Promise(() => { answer ??= cb; }) } });
	const from = Date.now();
	assert.equal(await claimed(tab), 'empty-window');
	assert.ok(Date.now() - from < 5000, 'طال الانتظار');
	assert.equal(tab.windows.id, undefined);
	assert.equal(answer({}), undefined, 'قفلٌ وصل متأخّرًا بقي محجوزًا لعلامةٍ لا تعرفه');
});

test('متصفّحٌ يرفض الأقفالَ نفسَها يُقلع فورًا بالمعرّف المشترك، ولا تُجرَّب الأرقامُ بلا نهاية', async () => {
	let asked = 0;
	// بعد خمسين طلبًا لا يجيب: لولا ذلك لدارت الحلقةُ بلا نهايةٍ ولم يقل الاختبارُ ما فشل
	const refuse = () => ++asked > 50 ? new Promise(() => { }) : Promise.reject(new Error('SecurityError'));
	const tab = new Browser().open(undefined, { locks: { request: refuse } }), from = Date.now();
	assert.equal(await claimed(tab), 'empty-window');
	assert.equal(tab.windows.id, undefined);
	assert.ok(asked === 1 && Date.now() - from < 1000);
});

// ما تفعله ‏web/boot.js أوّلَ ما تبدأ الصفحة
const boot = (b, tab) => b.shared.setItem('mihrab.tabWindow.back.' + tab.session.getItem('mihrab.tabWindow'), String(b.time));

test('علامةٌ يُعاد تحميلُها وقفلُها خالٍ: لا يؤخذ معرّفُها ولا تُعدّ مغلقة، ثمّ تعود إليه', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	for (const t of [A, B]) await claimed(t);
	b.close(B);
	assert.equal(A.windows.mayReturn('empty-window-2'), true, 'غادرت الآن');
	b.time += 4000;
	assert.equal(A.windows.mayReturn('empty-window-2'), true, 'غادرت منذ أربع ثوان');
	b.time += 1500;
	assert.equal(A.windows.mayReturn('empty-window-2'), false, 'مغلقةٌ لا تعود نصوصُها');
	boot(b, B);
	b.time += 54000;
	assert.equal(A.windows.mayReturn('empty-window-2'), true, 'تُحمَّل');
	assert.equal(await claimed(b.open()), 'empty-window-3', 'أُخذ معرّفُ علامةٍ تُحمَّل');
	const again = b.open(B.session);
	assert.equal(await claimed(again), 'empty-window-2');
	b.close(again); b.time += 5500;
	assert.equal(A.windows.mayReturn('empty-window-2'), false, 'بقي أثرُ التحميل بعد انتهائه');
	boot(b, B); b.time += 61000;
	assert.equal(A.windows.mayReturn('empty-window-2'), false, 'تحميلٌ لم يتمّ يحبس نصوصَها');
});

test('علامةٌ مكرَّرةٌ قالت إنّها عائدةٌ إلى معرّف أختها لا تحبس نصوصَه', async () => {
	const b = new Browser(), A = b.open();
	await claimed(A);
	const copy = b.open(new Store(A.session));
	boot(b, copy);
	assert.equal(await claimed(copy), 'empty-window-2');
	b.close(A); b.time += 5500;
	assert.equal(copy.windows.mayReturn('empty-window'), false);
});

test('ساعةٌ رجعت إلى الوراء لا تحبس نصوصَ المغلقة', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	for (const t of [A, B]) await claimed(t);
	b.close(B); boot(b, B); b.time -= 90000;
	assert.equal(A.windows.mayReturn('empty-window-2'), false);
});

test('المعرّفُ الأوّلُ لا يؤخذ وعلامتُه تُحمَّل', async () => {
	const b = new Browser(), A = b.open();
	A.session.setItem('mihrab.tabWindow', 'empty-window');
	boot(b, A);
	assert.equal(await claimed(b.open()), 'empty-window-2');
});

test('علامةٌ عادت وقد نُقلت نصوصُها تُعدّ جديدة، مرّةً واحدة', async () => {
	const b = new Browser(), A = b.open(), B = b.open();
	for (const t of [A, B]) await claimed(t);
	b.close(B);
	A.windows.markMoved('empty-window-2');
	const again = b.open(B.session);
	assert.equal(await claimed(again), 'empty-window-2');
	assert.equal(again.windows.isNew, true);
	b.close(again);
	const third = b.open(B.session);
	await claimed(third);
	assert.equal(third.windows.isNew, false);
});

test('آخرُ استعمالٍ يتجدّد عند إعادة التحميل', async () => {
	const b = new Browser(), A = b.open();
	await claimed(A);
	const before = A.windows.lastUsed('empty-window');
	b.close(A); b.time += 100;
	await claimed(b.open(A.session));
	assert.ok(before > 0 && A.windows.lastUsed('empty-window') > before + 99);
	assert.equal(A.windows.lastUsed('empty-window-9'), 0);
});

test('الاسترجاعُ لا يمسّ علامةً حيّةً ولا علامتَه، ويحجز المغلقةَ حتّى ينتهي ثمّ يتركها', async () => {
	const b = new Browser(), A = b.open(), B = b.open(), C = b.open();
	for (const t of [A, B, C]) await claimed(t);
	b.close(C);
	const never = () => assert.fail('شُغّل على علامةٍ حيّة');
	assert.equal(await A.windows.withClosedTab('empty-window-2', never), false);
	assert.equal(await A.windows.withClosedTab('empty-window', never), false);
	let during;
	assert.equal(await A.windows.withClosedTab('empty-window-3', async () => { during = await claimed(b.open()); }), true);
	assert.equal(during, 'empty-window-4');
	assert.equal(b.held.has('mihrab.tab.empty-window-3'), false);
	await assert.rejects(A.windows.withClosedTab('empty-window-3', async () => { throw new Error('x'); }));
	assert.equal(b.held.has('mihrab.tab.empty-window-3'), false);
});

test('اسمُ الملفّ الطويل يُختصر ويبقى امتدادُه، والقصيرُ كما هو', () => {
	for (const [name, want] of [
		['تقرير المبيعات.md', 'تقرير المبيعات.md'],
		['تقرير المبيعات السنوي.md', 'تقرير المبيعا….md'],
		['quarterly-1.md', 'quarterly-1.md'],
		['quarterly-report.md', 'quarterly-….md'],
		['تقرير quarterly.md', 'تقرير quar….md'],
		['تقرير المب يعات السنوي.md', 'تقرير المب يع….md'],
		['تقرير المبيع السنوي.md', 'تقرير المبيع….md'],
		['my.code-workspace', 'my.code-works…'],
		['.gitignore-of-mine', '.gitignore-of…'],
		['.abcd', '.abcd'],
		['😀'.repeat(20), '😀'.repeat(13) + '…'],
	]) assert.equal(shortName(name), want);
});

test('تخزينٌ ممتلئٌ لا يمنع حجزَ المعرّف: يضيع وقتُ الاستعمال وحدَه', async () => {
	const b = new Browser(), shared = new Store();
	shared.setItem = () => { throw new Error('QuotaExceededError'); };
	const tab = b.open(undefined, { shared });
	assert.equal(await claimed(tab), 'empty-window');
	assert.equal(tab.windows.id, 'empty-window');
	assert.equal(tab.windows.lastUsed('empty-window'), 0);
});

test('ما فُتح على مجلّدٍ يبقى معرّفُه', async () => {
	const folder = { id: 'a1b2c3', uri: 'file:///x' };
	assert.equal(await claimTabWindow(folder), folder);
});

test('المحرّرُ يصل إلى أقفال المتصفّح وتخزينَيه بأسمائها', async () => {
	const b = new Browser(), tab = b.open(), session = new Store();
	const { locks } = tab.windows.environment();
	const put = (name, value) => Object.defineProperty(globalThis, name, { value, configurable: true });
	put('navigator', { locks }); put('sessionStorage', session); put('localStorage', b.shared);
	const kept = { id: 'empty-window', x: 1 };
	assert.deepEqual(await claimTabWindow(kept), kept);
	assert.equal(tabWindows.id, 'empty-window');
	assert.ok(b.held.has('mihrab.tab.empty-window'));
	assert.equal(session.getItem('mihrab.tabWindow'), 'empty-window');
	assert.ok(Math.abs(tabWindows.lastUsed('empty-window') - Date.now()) < 5000);
});
