// [T957] دفترُ Jupyter يُمرَّر بالإصبع: السحبُ على خليّةٍ معروضةٍ أو على ناتجٍ يحرّك الدفتر.
//
// إطارُ الخلايا المعروضة والنواتج يغطّي قائمةَ الدفتر ولا يُمرَّر بنفسه، والمنبعُ يرسل منه إلى القائمة عجلةَ الفأرة وحدَها.
// فهذا الاختبار يطبّق الرقعةَ 078 على ملفّات اللقطة، ويستخرج مستمعي اللمس من webviewPreloads.ts المرقَّع، ويشغّلهم بلمسٍ مزيَّف.
//
// الاستعمال: node --experimental-strip-types tests/apply/notebook_touch.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const NOTEBOOK = 'src/vs/workbench/contrib/notebook/browser';
const PRELOADS = `${NOTEBOOK}/view/renderers/webviewPreloads.ts`, HOST = `${NOTEBOOK}/view/renderers/backLayerWebView.ts`, WIDGET = `${NOTEBOOK}/notebookEditorWidget.ts`;
const DIFF = `${NOTEBOOK}/diff/notebookDiffEditor.ts`, OUTPUT = `${NOTEBOOK}/outputEditor/notebookOutputEditor.ts`;
const dir = mkdtempSync(join(tmpdir(), 'mihrab-notebook-touch-'));
after(() => rmSync(dir, { recursive: true, force: true }));

const before = readFileSync(join(HERE, 'snapshot', PRELOADS), 'utf8').replaceAll('\r\n', '\n');
for (const file of [PRELOADS, HOST, WIDGET, DIFF, OUTPUT, `${NOTEBOOK}/view/renderers/webviewMessages.ts`]) {
	mkdirSync(join(dir, dirname(file)), { recursive: true });
	cpSync(join(HERE, 'snapshot', file), join(dir, file));
}
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
git('apply', join(ROOT, 'patches', 'core', '078-notebook-touch-scroll.patch'));
const patched = file => readFileSync(join(dir, file), 'utf8').replaceAll('\r\n', '\n');

const source = patched(PRELOADS);
function cut(from, to) {
	const start = source.indexOf(from), end = source.indexOf(to, start);
	assert.ok(start >= 0 && end > start, `لم يُعثر في webviewPreloads.ts على ما بين «${from.trim()}» و«${to.trim()}»`);
	return source.slice(start, end);
}
const CODE = stripTypeScriptTypes([
	cut('\tlet previousDelta', '\tconst handleWheel = '),
	cut('\tconst touchSlop', '\tfunction focusFirstFocusableOrContainerInOutput('),
	cut("\twindow.addEventListener('touchstart'", '\n\n'),
].join('\n'));

class Element {
	constructor(names = [], sizes = {}, parentNode = null) {
		Object.assign(this, { id: '', scrollTop: 0, clientHeight: 100, scrollHeight: 100, overflowY: 'visible', parentNode, attributes: new Set() }, sizes);
		this.classList = { contains: name => names.includes(name) };
	}
	setAttribute(name) { this.attributes.add(name); }
	hasAttribute(name) { return this.attributes.has(name); }
	removeAttribute(name) { this.attributes.delete(name); }
}
const cell = () => new Element(['cell_container']);

/** إطارٌ فيه مستمعو الرقعة: `at` يلمس الشاشةَ في وقتٍ معلوم، و`frames` يمرّر إطاراتِ الرسم. */
function frame(target = cell()) {
	const listeners = new Map(), options = new Map(), sent = [], pending = new Map();
	let clock = 1000, ids = 0;
	const window = {
		addEventListener: (type, listener, how) => { listeners.set(type, listener); options.set(type, how); },
		getComputedStyle: node => node,
		requestAnimationFrame: callback => { pending.set(++ids, callback); return ids; },
		cancelAnimationFrame: id => pending.delete(id),
	};
	new Function('window', 'Element', 'Date', 'postNotebookMessage', 'setTimeout', 'clearTimeout', CODE)(
		window, Element, { now: () => clock }, (type, message) => sent.push({ type, ...message }), () => 0, () => { });
	return {
		sent, pending, options,
		moved: () => sent.reduce((sum, { deltaY }) => sum + deltaY, 0),
		at(type, points, wait = 16, defaultPrevented = false) {
			clock += wait;
			// ‏clientY ثابتٌ: الإطارُ يتحرّك مع القائمة تحت الإصبع، فلا يدلّ على شيء.
			const event = { target, defaultPrevented, preventDefault() { this.defaultPrevented = true; }, timeStamp: clock, touches: points.map(([screenX, screenY]) => ({ screenX, screenY, clientX: 0, clientY: 0, pageX: 0, pageY: 0 })) };
			listeners.get(type)(event);
			return event;
		},
		frames(count) {
			for (let i = 0; i < count; i++) { clock += 16; const now = [...pending.values()]; pending.clear(); now.forEach(callback => callback(clock)); }
		},
	};
}
function drag(f, dx, dy, { steps = 10, rest = 100, lift = true } = {}) {
	f.at('touchstart', [[100, 500]]);
	for (let i = 1; i <= steps; i++) { f.at('touchmove', [[100 + dx * i / steps, 500 + dy * i / steps]]); }
	if (lift) { f.at('touchend', [], rest); }
}

test('السحبُ يحرّك الدفترَ بقدر ما تحرّكت الإصبع، إلى أعلى وإلى أسفل', () => {
	for (const dy of [-300, 120]) {
		const f = frame();
		drag(f, 0, dy);
		assert.equal(Math.round(f.moved()), -dy);
		assert.ok(f.sent.every(({ type }) => type === 'did-scroll-touch'));
	}
});

test('القائمةُ لا تأخذ إلّا بكسلًا صحيحًا: سحبٌ بطيءٌ بأجزاء البكسل لا يضيع منه شيءٌ ولا يزيد', () => {
	for (const dy of [-60, 60]) {
		const f = frame();
		drag(f, 0, dy, { steps: 40 });
		assert.ok(f.sent.every(({ deltaY }) => Number.isInteger(deltaY) && deltaY !== 0), 'وصل القائمةَ جزءُ بكسل');
		assert.equal(f.moved(), -dy);
	}
	const f = frame();
	drag(f, 0, -20.75, { steps: 1 });
	drag(f, 0, -20.75, { steps: 1 });
	assert.equal(f.moved(), 40, 'بقيّةُ سحبةٍ دخلت في التي بعدها');
});

test('إصبعٌ سكنت طويلًا قبل أن تتحرّك تحدّد النصَّ، والدفترُ ثابت', () => {
	const held = frame(), brief = frame();
	for (const [f, wait] of [[held, 600], [brief, 300]]) {
		f.at('touchstart', [[100, 500]]);
		f.at('touchmove', [[100, 480]], wait);
		f.at('touchmove', [[100, 400]]);
	}
	assert.deepEqual([held.moved(), brief.moved()], [0, 100]);
});

test('النقرةُ والسحبُ الأفقيُّ وإصبعان وما أخذه الناتجُ لنفسه: الدفترُ ثابت', () => {
	const tap = frame(), across = frame(), two = frame(), taken = frame();
	drag(tap, 2, -5);
	drag(across, -200, -40);
	two.at('touchstart', [[100, 500], [200, 500]]);
	two.at('touchmove', [[100, 400], [200, 600]]);
	taken.at('touchstart', [[100, 500]]);
	taken.at('touchmove', [[100, 400]], 16, true);
	taken.at('touchmove', [[100, 300]]);
	assert.deepEqual([tap, across, two, taken].map(f => f.sent.length), [0, 0, 0, 0]);
});

test('ناتجٌ يُمرَّر في نفسه يأخذ السحبَ حتّى آخره، ثمّ يأخذه الدفتر', () => {
	const output = new Element([], { scrollHeight: 400, overflowY: 'auto' }, cell());
	const inside = frame(output);
	drag(inside, 0, -100);
	assert.equal(inside.sent.length, 0);
	const end = frame(new Element([], { scrollHeight: 400, scrollTop: 300, overflowY: 'auto' }, cell()));
	drag(end, 0, -100);
	assert.equal(Math.round(end.moved()), 100);
});

test('الدفترُ ينزلق بعد رفع الإصبع ثمّ يقف، وتوقفه لمسةٌ جديدة، ولا ينزلق إن سكنت الإصبعُ قبل رفعها', () => {
	const f = frame();
	drag(f, 0, -160, { rest: 10 });
	const lifted = f.moved();
	f.frames(5);
	assert.ok(f.moved() > lifted + 20, 'لا انزلاقَ بعد الرفع');
	f.frames(300);
	assert.equal(f.pending.size, 0, 'الانزلاقُ لا يقف');
	assert.ok(f.moved() < lifted + 200, 'ينزلق بعيدًا');

	const stopped = frame();
	drag(stopped, 0, -160, { rest: 10 });
	stopped.frames(2);
	stopped.at('touchstart', [[100, 300]]);
	assert.equal(stopped.pending.size, 0, 'اللمسةُ لا توقف الانزلاق');
	assert.ok(stopped.at('touchend', []).defaultPrevented, 'اللمسةُ التي أوقفت الانزلاقَ تفتح الرابطَ الذي تحتها');
	stopped.at('touchstart', [[100, 300]]);
	assert.ok(!stopped.at('touchend', []).defaultPrevented, 'النقرةُ بعد الوقوف لا تعمل');
	assert.equal(stopped.options.get('touchend').passive, false, 'المتصفّحُ لا يقبل منعَ النقرة من مستمعٍ passive');

	const rested = frame();
	drag(rested, 0, -160, { rest: 200 });
	assert.equal(rested.pending.size, 0);

	const cancelled = frame();
	drag(cancelled, 0, -160, { lift: false });
	cancelled.at('touchcancel', []);
	cancelled.at('touchend', [], 5);
	assert.equal(cancelled.pending.size, 0, 'لمسةٌ ألغاها النظامُ تنزلق');
});

test('والمحرّرُ يحرّك قائمتَه بما وصله، والمنبعُ لا يستمع إلى اللمس', () => {
	assert.match(patched(HOST), /case 'did-scroll-touch': \{\n\t+this\.notebookEditor\.scrollBy\(data\.deltaY\);\n\t+break;/);
	assert.match(patched(WIDGET), /scrollBy\(deltaY: number\) \{ that\._list\.scrollTop \+= deltaY; \},/);
	assert.match(patched(DIFF), /scrollBy\(deltaY: number\): void \{\n\t+this\._list\.scrollTop \+= deltaY;/);
	// المنبعُ يمرّر إلى هذا الإطار ثلاثةَ محرّرات: من نُسي منها يرمي خطأً في كلّ سحبة.
	for (const file of [DIFF, OUTPUT]) {
		assert.match(patched(file), /implements [^{]*INotebookDelegateForWebview/);
		assert.match(patched(file), /\tscrollBy\(deltaY: number\): void \{/, `${file} بلا scrollBy`);
	}
	assert.doesNotMatch(before, /'touch(start|move|end)'/, 'صار المنبعُ يستمع إلى اللمس في إطار الدفتر: راجع حاجةَ الرقعة 078');
});
