// [T359] رقعة 054: الخطُّ المشحون يصل بعد أوّل قياس، فيُعاد قياسُه ويُنسى عرضُ الأسطر المحفوظ.
//
// كان قياسُ الخطّ البديل يبقى: خطوطُ المسافة البادئة في غير موضعها طوالَ الجلسة الأولى على سطح المكتب. وإن تأخّر الخطُّ عن أوّل سطرٍ بقي
// عرضُه كذلك: المؤشّرُ يُرسَم قبل آخر الكلام، ولا تلميحَ عند طرف الكلمة. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها fontMeasurements.ts وviewLine.ts كما هما، وما يضيفه المحرّرُ في view.ts؛ والوارداتُ بدائلُ صغيرة.
//   ٣. يوصل الخطَّ متأخّرًا إلى نافذةٍ وهميّة، ويسأل عمّا أُعيد قياسُه.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/late_fonts.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const MEASUREMENTS = 'src/vs/editor/browser/config/fontMeasurements.ts';
const VIEW = 'src/vs/editor/browser/view.ts';
const VIEW_LINE = 'src/vs/editor/browser/viewParts/viewLines/viewLine.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-late-fonts-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
for (const file of [MEASUREMENTS, VIEW, VIEW_LINE]) {
	mkdirSync(join(dir, dirname(file)), { recursive: true });
	copyFileSync(join(ROOT, 'tests/apply/snapshot', file), join(dir, file));
}
git('apply', join(ROOT, 'patches/core/054-late-font-measurements.patch'));
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

/** يشغّل نصَّ TypeScript بوارداتٍ من `stubs`، ويردّ ما يسمّيه `names`. */
function run(source, stubs, names) {
	const js = stripTypeScriptTypes(source, { mode: 'transform' })
		.replace(/^import \* as (\w+) from .*$/gm, 'const $1 = stubs.$1;')
		.replace(/^import \{(.*)\} from .*$/gm, 'const {$1} = stubs;')
		.replace(/^export /gm, '');
	return new Function('stubs', `${js}\nreturn { ${names.join(', ')} };`)(stubs);
}

class Emitter {
	listeners = new Set();
	event = listener => { this.listeners.add(listener); return { dispose: () => this.listeners.delete(listener) }; };
	fire(e) { this.listeners.forEach(l => l(e)); }
}
class Disposable { _register(d) { return d; } dispose() { } }
class BareFontInfo {
	constructor(o) { Object.assign(this, o); }
	getId() { return `${this.fontFamily}/${this.fontSize}`; }
	getMassagedFontFamily() { return `${this.fontFamily}, Consolas, monospace`; }
}
class FontInfo extends BareFontInfo { constructor(o, isTrusted) { super(o); this.version = 1; this.isTrusted = isTrusted; } }

const FALLBACK = 9, KAWKAB = 10.5, windowClosed = new Emitter();
/** نافذةٌ وهميّة: فيها ملفُّ خطٍّ واحدٌ، ‏`Kawkab Mono`، لم يصل بعد؛ وتجيب عن الخطوط كما تجيب Chromium وFirefox وWebKit. */
class Win {
	static ids = 0;
	id = ++Win.ids; loaded = false; reads = 0; requests = []; waiting = []; setTimeout = () => 1;
	check = font => {
		if (font.includes('var(')) { throw new SyntaxError(font); }
		return this.loaded || !/Kawkab Mono/.test(font);
	};
	load = font => { this.requests.push(font); return new Promise((resolve, reject) => this.waiting.push({ resolve, reject })); };
	document = { fonts: { check: this.check, load: this.load } };
	async arrive() { this.loaded = true; this.waiting.splice(0).forEach(w => w.resolve([])); await settled(); }
	async fail() { this.waiting.splice(0).forEach(w => w.reject(new Error('NetworkError'))); await settled(); }
}
const settled = () => new Promise(resolve => setImmediate(resolve));
const { FontMeasurementsImpl } = run(read(MEASUREMENTS), {
	Emitter, Disposable, BareFontInfo, FontInfo, SERIALIZED_FONT_INFO_VERSION: 1,
	getWindowId: win => win.id, onDidUnregisterWindow: windowClosed.event,
	PixelRatio: { getInstance: () => ({ value: 1 }) }, EditorFontLigatures: { OFF: 'off' },
	CharWidthRequestType: {}, CharWidthRequest: class { constructor(chr) { this.chr = chr; } },
	readCharWidths: (win, _font, requests) => { win.reads++; requests.forEach(r => { r.width = (win.loaded ? KAWKAB : FALLBACK) * r.chr.length; }); },
}, ['FontMeasurementsImpl']);

const font = (fontFamily, fontSize = 15) => new BareFontInfo({ fontFamily, fontSize, fontWeight: 'normal', fontFeatureSettings: 'off' });
const KAWKAB_FONT = font('"Kawkab Mono", "Cascadia Mono"'), BIGGER = font(KAWKAB_FONT.fontFamily, 20);
function measure(bare = KAWKAB_FONT, win = new Win()) {
	const fonts = new FontMeasurementsImpl();
	let changes = 0;
	fonts.onDidChange(() => changes++);
	const width = (of = bare) => fonts.readFontInfo(win, of).spaceWidth;
	const first = width();
	return { win, fonts, width, first, changes: () => changes };
}

test('خطٌّ يصل بعد أوّل قياسٍ يُعاد قياسُه، ويُخبَر المحرّرُ مرّةً واحدة، ولا يُطلب ثانيةً', async () => {
	const m = measure(), seen = [];
	m.fonts.onDidChange(() => seen.push(m.width())); // المحرّرُ يعيد القراءةَ داخل الإخبار نفسِه.
	assert.equal(m.first, FALLBACK);
	await settled();
	assert.deepEqual([m.changes(), m.width()], [0, FALLBACK]);
	await m.win.arrive();
	assert.deepEqual([seen, m.changes(), m.width(), m.win.reads, m.win.requests.length], [[KAWKAB], 1, KAWKAB, 2, 1]);
});

test('ويُطلب الخطُّ بوزن المحرّر ومقاسه وقائمته كلِّها، ومنها ما يزيده المحرّر', () => {
	assert.deepEqual(measure().win.requests, ['normal 15px "Kawkab Mono", "Cascadia Mono", Consolas, monospace']);
});

test('مقاسان في النافذة نفسها: يُعاد قياسُهما معًا', async () => {
	const m = measure();
	assert.equal(m.width(BIGGER), FALLBACK);
	await m.win.arrive();
	assert.deepEqual([m.changes(), m.width(), m.width(BIGGER), m.win.reads], [2, KAWKAB, KAWKAB, 4]);
});

test('خطٌّ من الجهاز، أو مشحونٌ وصل قبل القياس: لا طلبَ ولا إخبار', async () => {
	const ready = new Win();
	await ready.arrive();
	for (const m of [measure(font('Georgia')), measure(KAWKAB_FONT, ready)]) {
		await m.win.arrive();
		m.width();
		assert.deepEqual([m.changes(), m.win.reads, m.win.requests.length], [0, 1, 0]);
	}
});

test('خطٌّ لم يصل، أو اسمٌ لا يصحّ في CSS: يبقى البديلُ بلا خطأٍ ولا إخبار', async () => {
	const lost = measure(), invalid = measure(font('var(--mono)'));
	for (const m of [lost, invalid]) {
		await m.win.fail();
		assert.deepEqual([m.changes(), m.width(), m.win.reads], [0, FALLBACK, 1]);
	}
});

test('قياسٌ محفوظٌ من جلسةٍ سابقة: يُخبَر المحرّرُ ولو لم يتغيّر القياس، فالأسطرُ رُسمت بالبديل', async () => {
	const win = new Win(), fonts = new FontMeasurementsImpl();
	let changes = 0;
	fonts.onDidChange(() => changes++);
	fonts.restoreFontInfo(win, [{ ...KAWKAB_FONT, version: 1, spaceWidth: KAWKAB }]);
	assert.deepEqual([fonts.readFontInfo(win, KAWKAB_FONT).spaceWidth, win.reads], [KAWKAB, 0]);
	await win.arrive();
	assert.deepEqual([changes, fonts.readFontInfo(win, KAWKAB_FONT).spaceWidth, win.reads], [1, KAWKAB, 1]);
});

test('قياسٌ مُسح قبل أن يصل خطُّه: لا إخبارَ به، وما قيس بعده يُعاد مرّةً واحدة', async () => {
	const gone = measure(), again = measure();
	again.fonts.onDidChange(() => again.width()); // المحرّرُ يعيد القراءةَ داخل الإخبار نفسِه.
	gone.fonts.clearAllFontInfos();
	again.fonts.clearAllFontInfos();
	assert.equal(again.win.reads, 2);
	for (const [m, changes] of [[gone, 1], [again, 2]]) {
		await m.win.arrive();
		assert.deepEqual([m.changes(), m.width()], [changes, KAWKAB]);
	}
});

test('نافذةٌ ثانيةٌ يعيد قياسَها خطُّها وحدَه، ولا إخبارَ بعد إغلاقها', async () => {
	const m = measure(), second = new Win(), closed = new Win();
	const width = win => m.fonts.readFontInfo(win, KAWKAB_FONT).spaceWidth;
	assert.deepEqual([width(second), width(closed)], [FALLBACK, FALLBACK]);
	await m.win.arrive();
	assert.deepEqual([m.changes(), width(second), second.reads], [1, FALLBACK, 1]);
	await second.arrive();
	assert.deepEqual([m.changes(), width(second)], [2, KAWKAB]);
	windowClosed.fire({ vscodeWindowId: closed.id });
	await closed.arrive();
	assert.equal(m.changes(), 2);
});

test('المحرّرُ حين يُخبَر ينسى عرضَ الأسطر ثمّ يرسم كلَّ شيءٍ في الإطار التالي', () => {
	const hook = read(VIEW).match(/^\t\tthis\._register\(FontMeasurements\.onDidChange\([^]*?^\t\t\}\)\);$/m)?.[0];
	assert.ok(hook, 'لا يستمع view.ts لتغيّر القياس');
	const FontMeasurements = { change: new Emitter(), get onDidChange() { return this.change.event; } }, calls = [];
	new Function('FontMeasurements', hook).call({
		_register() { }, render: (...args) => calls.push(['render', ...args]),
		_viewLines: { resetLineWidthCaches: () => calls.push(['reset']) },
	}, FontMeasurements);
	assert.deepEqual(calls, []);
	FontMeasurements.change.fire();
	assert.deepEqual(calls, [['reset'], ['render', false, true]]);
});

test('سطرٌ لاتينيٌّ من 300 حرفٍ فأكثر: موضعُ آخره يُقرأ من جديد بعد النسيان', () => {
	let charWidth = FALLBACK;
	const { FastRenderedViewLine } = run(read(VIEW_LINE), {
		platform: { isNative: true }, browser: {},
		RangeUtil: { readHorizontalRanges: (_node, _part, column) => [{ left: column * charWidth }] },
		FloatHorizontalRange: class { constructor(left, width) { Object.assign(this, { left, width }); } },
	}, ['FastRenderedViewLine']);
	const mapping = { length: 700, getHorizontalOffset: column => column - 1, getDomPosition: column => ({ partIndex: 0, charIndex: column - 1 }) };
	const node = { domNode: { firstChild: { get offsetWidth() { return 700 * charWidth; } } } };
	const line = new FastRenderedViewLine(node, { lineContent: 'x'.repeat(700), spaceWidth: KAWKAB }, mapping);
	const end = () => line.getVisibleRangesForRange(1, 701, 701, {})[0].left;
	const before = 600 * FALLBACK + 100 * KAWKAB;
	assert.deepEqual([line.getWidth(null), end()], [700 * FALLBACK, before]);
	charWidth = KAWKAB;
	assert.deepEqual([line.getWidth(null), end()], [700 * FALLBACK, before]);
	line.resetCachedWidth();
	assert.deepEqual([line.getWidth(null), end()], [700 * KAWKAB, 700 * KAWKAB]);
});
