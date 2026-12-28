// [T317] العلامةُ على كلمةٍ في الطرفيّة تقع على الكلمة المرسومة في السطر العربيّ، لا في عمودها محسوبًا من اليسار.
//
// كان إطارُ نتيجة البحث بعيدًا عن الكلمة 462px. و‏build/patch_xterm_bidi.py يقيس مكانَ الحروف نفسِها في الصفّ المرسوم. فهذا الاختبار:
//   ١. يأخذ من المرقِّع المُساعِدَ والمرساتين كما يكتبها في xterm، ويبني منهما `_refreshStyle` و`_refreshXPosition`.
//   ٢. يشغّلهما على صفوفٍ وهميّة: الخليّةُ عشرُ نقاط والحرفُ المرسومُ اثنتا عشرة، والتشكيلُ بلا عرض، والصفُّ العربيُّ من اليمين.
// والقياسُ على xterm نفسِه في متصفّحٍ خارج المستودع: لا `node_modules` في CI هنا.
//
// الاستعمال: node tests/apply/terminal_marks.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const PATCH = JSON.parse(execFileSync(process.env.PYTHON || 'python', ['-B', '-c',
	'import json,sys;sys.path.insert(0,"build");import patch_xterm_bidi as p;print(json.dumps([p.HELPER,p.MARK_STYLE_NEW,p.MARK_X_NEW]))'], { cwd: ROOT, encoding: 'utf8' }));
const [HELPER, STYLE, POSITION] = PATCH;
new Function(HELPER)();
// ما حول المرساتين في xterm 6.1.0-beta.304: العرضُ بالأعمدة قبل الأولى، واختيارُ الجهة قبل الثانية.
const Renderer = new Function(`return class{constructor(o){Object.assign(this,o)}
	_refreshStyle(e){{let i=e.element;this._altBufferIsActive||(i.style.width=(e.options.width||1)*this._renderService.dimensions.css.cell.width+"px",${STYLE}
	_refreshXPosition(e,t=e.element){if(!t)return;const i=e.options.x??0;"right"===(e.options.anchor||"left")?t.style.right=i?i*this._renderService.dimensions.css.cell.width+"px":"":${POSITION}}}`)();

const CELL = 10, DRAWN = 12, WIDTH = 800, SCREEN_LEFT = 100, MARKS = /\p{M}/u;
const arabic = t => /[\u0600-\u06ff]/.test(t.match(/\p{L}/u)?.[0] ?? '');
/** صفٌّ مرسوم: نصُّه موزَّعٌ على عناصرَ، ومكانُ كلّ حرفٍ من يسار النافذة. */
function row(...parts) {
	const text = parts.join(''), rtl = arabic(text), spots = []; let x = 0;
	for (const c of text) { const w = MARKS.test(c) ? 0 : DRAWN; spots.push(rtl ? [WIDTH - x - w, WIDTH - x] : [x, x + w]); x += w; }
	const nodes = parts.map((data, k) => ({ data, at: parts.slice(0, k).join('').length }));
	return {
		textContent: text, ownerDocument: {
			createTreeWalker: () => { const left = [...nodes]; return { nextNode: () => left.shift() ?? null }; },
			createRange: () => ({
				setStart(n, o) { this.from = n.at + o; assert.ok(o >= 0 && o < n.data.length, 'بدايةٌ خارج العقدة'); },
				setEnd(n, o) { this.to = n.at + o; assert.ok(o > 0 && o <= n.data.length, 'نهايةٌ خارج العقدة'); },
				getBoundingClientRect() {
					const s = spots.slice(this.from, this.to), left = Math.min(...s.map(p => p[0])), right = Math.max(...s.map(p => p[1]));
					return { left: SCREEN_LEFT + left, width: right - left };
				}
			})
		}
	};
}
/** سطرُ المخزن: خليّةٌ لكلّ حرف، والتشكيلُ في خليّة حرفه كما في xterm. */
const line = text => ({ translateToString: (_trim, a, b) => (text.match(/\P{M}\p{M}*/gu) ?? []).slice(a, b).join('') });

/** يرسم علامةً على الصفّ `y` ويردّ موضعَها وعرضَها. */
function mark(rows, y, options, { ydisp = 0, element = { style: {} } } = {}) {
	const container = { parentElement: { querySelector: s => s === '.xterm-rows' ? { children: rows } : null }, getBoundingClientRect: () => ({ left: SCREEN_LEFT }) };
	const lines = [...Array(ydisp).fill(line('')), ...rows.map(r => line(r.textContent))];
	const fired = [];
	new Renderer({ _container: container, _renderService: { dimensions: { css: { cell: { width: CELL, height: 20 } } } }, _bufferService: { buffers: { active: { ydisp, lines: { get: k => lines[k] } } } } })
		._refreshStyle({ options, element, marker: { line: ydisp + y }, onRenderEmitter: { fire: e => fired.push({ ...e.style }) } });
	assert.equal(fired.length, 1);
	return [fired[0].left, fired[0].width];
}
const at = (text, word) => ({ x: [...text.slice(0, text.indexOf(word))].filter(c => !MARKS.test(c)).length, width: [...word].filter(c => !MARKS.test(c)).length });

const ARABIC = 'هذا سطر فيه كلمة قمر ثم نص';
/** مكانُ كلمةٍ من ثلاثة أحرفٍ مرسومة تبدأ عند العمود `x` في صفٍّ عربيّ. */
const drawnAt = x => [`${WIDTH - (x + 3) * DRAWN}px`, `${3 * DRAWN}px`];
test('الكلمةُ في السطر العربيّ: الإطارُ عليها من اليمين، أيًّا كان موضعُها', () => {
	assert.deepEqual(mark([row(ARABIC)], 0, at(ARABIC, 'قمر')), drawnAt(17));
	assert.deepEqual(mark([row('قمر أولا')], 0, { x: 0, width: 3 }), drawnAt(0));
	assert.deepEqual(mark([row('آخره قمر')], 0, at('آخره قمر', 'قمر')), drawnAt(5));
});
test('كلمةٌ على أكثر من عنصرٍ في الصفّ: الإطارُ عليها كلِّها', () => {
	assert.deepEqual(mark([row('هذا سطر فيه كلمة ق', 'م', 'ر ثم نص')], 0, at(ARABIC, 'قمر')), drawnAt(17));
	assert.deepEqual(mark([row('هذا سطر فيه كلمة ', 'قمر', ' ثم نص')], 0, at(ARABIC, 'قمر')), drawnAt(17));
});
test('التشكيلُ لا خليّةَ له، فلا يزيح الإطار', () => {
	const text = 'مُشَكَّلٌ ثمّ قمر';
	assert.deepEqual(mark([row(text)], 0, at(text, 'قمر')), drawnAt(at(text, 'قمر').x));
});
test('السطرُ اللاتينيّ كما في المنبع', () => {
	assert.deepEqual(mark([row('in the middle alpha')], 0, { x: 14, width: 5 }), ['140px', '50px']);
});
test('الصفُّ من مكان العرض لا من أوّل المخزن', () => {
	assert.deepEqual(mark([row('latin'), row(ARABIC)], 1, at(ARABIC, 'قمر'), { ydisp: 40 }), drawnAt(17));
});
test('علامةٌ بلا عمودٍ أو بلا عرض، أو من اليمين، لا تُنقل: حالةُ الأمر والتلميحُ والإصلاحُ السريع', () => {
	assert.deepEqual(mark([row(ARABIC)], 0, {}), ['', '10px']);
	assert.deepEqual(mark([row(ARABIC)], 0, { width: 2 }), ['', '20px']);
	assert.deepEqual(mark([row(ARABIC)], 0, { x: 4 }), ['40px', '10px']);
	assert.deepEqual(mark([row(ARABIC)], 0, { x: 4, width: 2, anchor: 'right' }), [undefined, '20px']);
});
test('صفٌّ لم يُرسم بعد: موضعُ المنبع بلا خطأ', () => {
	assert.deepEqual(mark([], 0, { x: 3, width: 2 }), ['30px', '20px']);
});
test('كلُّ رسمٍ يعيد الموضع: سطرٌ صار لاتينيًّا يعود إطارُه إلى عمودِه', () => {
	const element = { style: {} };
	assert.deepEqual(mark([row(ARABIC)], 0, { x: 4, width: 3 }, { element }), drawnAt(4));
	assert.deepEqual(mark([row('now latin text')], 0, { x: 4, width: 3 }, { element }), ['40px', '30px']);
});
