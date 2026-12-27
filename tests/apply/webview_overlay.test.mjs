// [T662] رقعة 062: المعاينةُ وصفحاتُ الإضافات فوق مكانها في محرّك WebKit، ولو لم يطبّق خاصّيّةَ CSS anchor.
//
// VS Code يضع كلَّ صفحةٍ منها طبقةً فوق المحرّر، ويترك مكانَها للمتصفّح: `top: anchor(top)`. وسفاري قبل 26 لا يعرف الخاصّيّة، و26 لا
// يطبّقها أحيانًا، فتظهر الصفحةُ فارغةً أو صغيرة. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها overlayLayoutElement.ts كما هو، والوارداتُ بدائلُ صغيرة.
//   ٣. يضع الطبقةَ في صفحةٍ وهميّةٍ لها محرّكان: يطبّق الخاصّيّةَ أو لا، ويسأل أين صارت.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/webview_overlay.test.mjs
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
const FILE = 'src/vs/base/browser/overlayLayoutElement.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-webview-overlay-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
mkdirSync(join(dir, dirname(FILE)), { recursive: true });
copyFileSync(join(ROOT, 'tests/apply/snapshot', FILE), join(dir, FILE));
git('apply', join(ROOT, 'patches/core/062-webview-overlay-webkit.patch'));

const EDGES = ['left', 'top', 'width', 'height'];
/** صفحةٌ وهميّة: مستطيلُ كلّ عنصرٍ من أنماطه، و`anchors` هل يطبّق المتصفّحُ خاصّيّةَ CSS anchor، و`rtl` هل الواجهةُ يمينيّة، و`isSafari`/`isWebkitWebView` ما يراه VS Code في اسمه. */
function page({ anchors = false, rtl = false, isSafari = false, isWebkitWebView = true } = {}) {
	const frames = new Map(), watchers = new Map();
	let ids = 0, writes = 0;
	const set = (values, k, v) => { if (EDGES.includes(k)) { writes++; } values[k] = String(v); };
	const style = () => {
		const values = {};
		const api = { getPropertyValue: k => values[k] ?? '', setProperty: (k, v) => set(values, k, v), removeProperty: k => { delete values[k]; } };
		return new Proxy(api, { get: (_, k) => api[k] ?? values[k] ?? '', set: (_, k, v) => { set(values, k, v); return true; } });
	};
	class Element {
		style = style(); parentElement = null; shown = true; origin = { left: 0, top: 0 };
		constructor(rect) { this.rect = rect; }
		appendChild(c) { c.parentElement = this; }
		remove() { this.removed = true; }
		get isConnected() { return !this.removed; }
		getClientRects() { return this.shown && this.isConnected ? [this.box()] : []; }
		/** القيمةُ بالنقاط، أو لا شيءَ حين لا تُكتب أو لا يطبّقها المتصفّح. */
		written(k) {
			const v = this.style.getPropertyValue(k);
			if (!v.startsWith('anchor')) { return v ? `${parseFloat(v)}px` : undefined; }
			const target = anchors && all.find(e => e.style.getPropertyValue('anchor-name') === this.style.getPropertyValue('position-anchor'));
			return target ? `${target.box()[k] - (this.origin[k] ?? 0)}px` : undefined;
		}
		computed(k) {
			const auto = !rtl ? 'auto' : { left: '93px', top: '0px', width: this.written('left') ? '442px' : '300px', height: '150px' }[k];
			return this.written(k) ?? auto; // في الواجهة اليمينيّة يتغيّر العرضُ التلقائيُّ حين يُكتب الموضع (قيس في WebKit)
		}
		// بلا مكانٍ محسوب: موضعُه الطبيعيّ، وحجمُ `iframe` حين لا يُقال له حجم (300×150)
		box() {
			if (this.rect) { return { ...this.rect }; }
			const n = (k, d) => { const v = parseFloat(this.computed(k)); return isNaN(v) ? d : v; };
			return { left: this.origin.left + n('left', 0), top: this.origin.top + n('top', 0), width: n('width', 300), height: n('height', 150) };
		}
		getBoundingClientRect() { return this.getClientRects()[0] ?? { left: 0, top: 0, width: 0, height: 0 }; }
	}
	const all = [], create = rect => { const e = new Element(rect); all.push(e); return e; };
	const window = { name: 'window' };
	const schedule = (win, runner) => { const id = ++ids; frames.set(id, Object.assign(() => runner(), { win })); return { dispose: () => frames.delete(id) }; };
	class DisposableStore { items = []; add(d) { this.items.push(d); return d; } clear() { this.items.splice(0).forEach(d => d.dispose()); } dispose() { this.clear(); } }
	class MutableDisposable { get value() { return this._v; } set value(v) { if (this.gone) { v?.dispose(); return; } this._v?.dispose(); this._v = v; } clear() { this.value = undefined; } dispose() { this.clear(); this.gone = true; } }
	const stubs = {
		isSafari, isWebkitWebView, DisposableStore, MutableDisposable, setParentFlowTo() { }, generateUuid: () => String(++ids), getWindow: e => e.win ?? window, scheduleAtNextAnimationFrame: schedule,
		// حيٌّ كما في المتصفّح: يُقرأ عند السؤال لا عند الطلب
		getComputedStyle: e => new Proxy({}, { get: (_, k) => EDGES.includes(k) ? e.computed(k) : e.style.getPropertyValue(k) || 'auto' }),
		sharedMutationObserver: { observe: (e, store, options) => (fn, _this, disposables) => {
			assert.deepEqual(options, { attributes: true, attributeFilter: ['style'] });
			watchers.set(e, fn); disposables.add({ dispose: () => watchers.delete(e) });
		} },
	};
	const js = stripTypeScriptTypes(readFileSync(join(dir, FILE), 'utf8').replace(/\r\n/g, '\n'), { mode: 'transform' })
		.replace(/^import \{(.*)\} from .*$/gm, (_, names) => `const {${names.replace(/\b(IDisposable),?/, '')}} = stubs;`).replace(/^export /gm, '');
	const { OverlayLayoutElement } = new Function('stubs', 'document', `${js}\nreturn { OverlayLayoutElement };`)(stubs, { createElement: () => create() });
	const rect = (left, top, width, height) => ({ left, top, width, height });
	return {
		OverlayLayoutElement, create, rect, frames, watchers, writes: () => writes,
		frame(times = 1) { while (times-- > 0) { const now = [...frames.values()]; frames.clear(); now.forEach(f => f()); } },
		show(overlay, visible) { overlay.content.style.visibility = visible ? 'visible' : 'hidden'; watchers.get(overlay.content)?.(); },
	};
}
const PLACE = [11, 81, 147, 629], SMALLER = [11, 81, 147, 386];

test('متصفّحٌ لا يطبّق الخاصّيّة: الصفحةُ تصير فوق مكانها في الإطار التالي، وتتبعه حين يصغر ويتحرّك', () => {
	for (const engine of [{ isWebkitWebView: true }, { isWebkitWebView: false, isSafari: true }]) {
		const p = page(engine), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
		overlay.setAnchorElement(anchor);
		assert.deepEqual(overlay.content.box(), p.rect(0, 0, 300, 150));
		p.frame();
		assert.deepEqual(overlay.content.box(), p.rect(...PLACE));
		for (const next of [SMALLER, [200, 40, 500, 300]]) {
			anchor.rect = p.rect(...next);
			p.frame();
			assert.deepEqual(overlay.content.box(), p.rect(...next));
		}
	}
});

test('متصفّحٌ يطبّقها: لا يُكتب شيءٌ على الصفحة، ولو تحرّك مكانُها', () => {
	const p = page({ anchors: true }), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(anchor);
	const before = p.writes();
	p.frame(3);
	anchor.rect = p.rect(...SMALLER);
	p.frame(3);
	assert.deepEqual([overlay.content.box(), p.writes()], [p.rect(...SMALLER), before]);
});

test('والصفحةُ في مكانها: الإطاراتُ التاليةُ لا تكتب شيئًا', () => {
	const p = page(), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(p.create(p.rect(...PLACE)));
	p.frame();
	const before = p.writes();
	p.frame(5);
	assert.equal(p.writes(), before);
});

test('حدُّ القصّ يُوضع كذلك فوق مكانه', () => {
	const p = page(), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(p.create(p.rect(...PLACE)), { clippingContainer: p.create(p.rect(0, 40, 390, 700)) });
	p.frame();
	assert.deepEqual([overlay.root.box(), overlay.content.box()], [p.rect(0, 40, 390, 700), p.rect(...PLACE)]);
});

test('طبقةٌ لا يبدأ عدُّ موضعها من أوّل النافذة: يُحسب الفرقُ وحدَه', () => {
	const p = page(), overlay = new p.OverlayLayoutElement();
	overlay.content.origin = { left: 7, top: 13 };
	overlay.setAnchorElement(p.create(p.rect(...PLACE)));
	p.frame();
	assert.deepEqual(overlay.content.box(), p.rect(...PLACE));
});

test('الواجهةُ اليمينيّة: الصفحةُ بعرض مكانها من أوّل إطار، ولو تغيّر عرضُها التلقائيُّ حين كُتب موضعُها', () => {
	const p = page({ rtl: true }), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(p.create(p.rect(...PLACE)), { clippingContainer: p.create(p.rect(0, 40, 390, 700)) });
	p.frame();
	assert.deepEqual([overlay.root.box(), overlay.content.box()], [p.rect(0, 40, 390, 700), p.rect(...PLACE)]);
});

test('الدفترُ يعيد كتابةَ الخاصّيّة مع كلّ تخطيط: يعود إلى مكانه في الإطار التالي', () => {
	const p = page(), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(p.create(p.rect(...PLACE)));
	for (let i = 0; i < 3; i++) {
		p.frame();
		assert.deepEqual(overlay.content.box(), p.rect(...PLACE));
		overlay.reapplyLayoutStyles();
	}
});

test('المخفيّةُ لا تعمل لها إطارات، وتعود إلى مكانها حين تظهر', () => {
	const p = page(), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(anchor);
	p.frame();
	p.show(overlay, false);
	assert.equal(p.frames.size, 0);
	anchor.rect = p.rect(...SMALLER);
	overlay.setAnchorElement(anchor);
	assert.equal(p.frames.size, 0);
	p.show(overlay, true);
	p.frame();
	assert.deepEqual(overlay.content.box(), p.rect(...SMALLER));
});

test('إطارٌ واحدٌ منتظَرٌ مهما تكرّر الطلب، ولا شيءَ بعد الإغلاق', () => {
	const p = page(), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	for (let i = 0; i < 3; i++) { overlay.setAnchorElement(anchor); p.frame(); }
	assert.deepEqual([p.frames.size, p.watchers.size], [1, 1]);
	overlay.dispose();
	assert.deepEqual([p.frames.size, p.watchers.size], [0, 0]);
});

test('مكانٌ لا يُرسم، كمحرّرٍ كبُرت اللوحةُ فوقه: الصفحةُ تُبعَد إلى أعلى ولا تُصغَّر فلا يضيع موضعُ التمرير، وتعود', () => {
	for (const engine of [{ anchors: true }, { anchors: false }, { anchors: false, rtl: true }]) {
		const p = page(engine), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
		overlay.setAnchorElement(anchor);
		p.frame();
		// محرّكٌ يطبّق الخاصّيّةَ يعيد الصفحةَ إلى حجمها التلقائيّ حين لا يُرسم المكان، ولا شأنَ للرقعة به
		const [left, , width, height] = PLACE, before = p.writes();
		anchor.shown = false;
		p.frame(3);
		if (!engine.anchors) { assert.deepEqual(overlay.content.box(), p.rect(left, -50000, width, height)); }
		assert.deepEqual([overlay.content.box().top, p.writes()], [-50000, before + 1]);
		anchor.shown = true;
		p.frame();
		assert.deepEqual(overlay.content.box(), p.rect(...PLACE));
	}
});

test('مكانٌ أُزيل، أو طبقةٌ لا تُرسم: لا يُكتب شيء', () => {
	const p = page(), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(anchor);
	p.frame();
	const before = p.writes();
	overlay.content.shown = false; anchor.rect = p.rect(...SMALLER);
	p.frame(3);
	overlay.content.shown = true; anchor.removed = true;
	p.frame(3);
	assert.equal(p.writes(), before);
});

test('كروم وفايرفوكس وسطحُ المكتب: لا إطاراتٍ ولا مراقبة', () => {
	const p = page({ anchors: true, isWebkitWebView: false }), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(p.create(p.rect(...PLACE)));
	assert.deepEqual([p.frames.size, p.watchers.size, overlay.content.box()], [0, 0, p.rect(...PLACE)]);
});

test('كلُّ حافّةٍ وحدَها ولو بأقلَّ من نقطة: الصفحةُ تتبعها', () => {
	const p = page(), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(anchor);
	p.frame();
	for (const edge of EDGES) {
		anchor.rect = { ...anchor.rect, [edge]: anchor.rect[edge] + 0.75 };
		p.frame();
		assert.deepEqual(overlay.content.box(), anchor.rect, edge);
	}
});

test('مكانٌ اختفى ثمّ عاد في غير موضعه: الصفحةُ تلحقه بلا طلب', () => {
	const p = page(), anchor = p.create(p.rect(...PLACE)), overlay = new p.OverlayLayoutElement();
	overlay.setAnchorElement(anchor);
	p.frame();
	anchor.shown = false;
	p.frame(3);
	anchor.shown = true; anchor.rect = p.rect(...SMALLER);
	p.frame();
	assert.deepEqual(overlay.content.box(), p.rect(...SMALLER));
});

test('انتقلت إلى نافذةٍ أخرى: إطارٌ واحدٌ في الجديدة، ولا شيءَ في القديمة', () => {
	const p = page(), overlay = new p.OverlayLayoutElement(), other = { name: 'other' };
	overlay.setAnchorElement(p.create(p.rect(...PLACE)));
	const next = Object.assign(p.create(p.rect(...SMALLER)), { win: other });
	overlay.setAnchorElement(next);
	assert.deepEqual([[...p.frames.values()].map(f => f.win), p.watchers.size], [[other], 1]);
	p.frame();
	assert.deepEqual(overlay.content.box(), p.rect(...SMALLER));
});
