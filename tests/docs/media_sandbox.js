/* صندوقٌ سلوكيٌّ لصور المتن [DSN-07]: ‏`media.js` **المنشور** على صفحةٍ مبنيّةٍ فيها صور.
 *
 *   node tests/docs/media_sandbox.js <media.js> <شجرة الصفحة JSON>
 *   ⇒ JSON: اسمُ السيناريو ← ما رآه الزائر، ويقابله `s62_dsn07_images` في check_site.py.
 *
 * الصفحةُ من `fake_dom.js` كصندوق docs.js، والشجرةُ من `_page_tree`. وما يحسبه المتصفّحُ من الأنماط (السمةُ
 * والعرضُ والتمرير) يُعطى هنا باليد.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');
const dom = require('./fake_dom.js');

const src = fs.readFileSync(process.argv[2], 'utf8');
const tree = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

/* ‏`of`: كم من حجمها تُعرَض. و`noEye`: متصفّحٌ بلا ResizeObserver. و`mouse`: جهازٌ بفأرة. */
function open(o) {
	dom.buildPage({ tree });
	const doc = dom.getDocument();
	const watch = [];
	const size = { of: o.of || 0.5, big: o.fits ? 300 : 1232, tall: o.tall ? 900 : 700 };
	doc.querySelectorAll('.pic img').forEach((i) => {
		i.hidden = i.classList.contains(o.light ? 'only-d' : 'only-l');
		Object.defineProperty(i, 'offsetWidth', { get: () => Math[size.of < 0.75 ? 'floor' : 'ceil'](i.attrs.width * size.of) });
	});
	const make = doc.createElement;
	doc.createElement = (t) => {
		const e = make.call(doc, t);
		e.clientWidth = 390; e.clientHeight = 700; e.scrollHeight = size.tall; e.scrollTop = 9; e.scrollLeft = 9;
		Object.defineProperty(e, 'scrollWidth', { get: () => size.big });
		return e;
	};
	const ctx = { document: doc, matchMedia: (q) => ({ matches: !o.mouse && q === '(hover: none)' }) };
	if (!o.noEye) { ctx.ResizeObserver = function (f) { this.observe = (n) => watch.push({ n, f }); }; }
	ctx.window = ctx;
	vm.runInNewContext(src, ctx, { filename: 'media.js' });
	const view = () => doc.querySelector('.view');
	const at = () => doc.activeElement;
	return {
		doc, size, watch, view, pics: doc.querySelectorAll('.pic'),
		zooms: () => doc.querySelectorAll('.zoom').map((z) => !z.hidden),
		seen: () => {
			const v = view();
			if (!v || !v.open) { return null; }
			const i = v.querySelector('img'), pan = v.querySelector('.pan');
			return { src: i.attrs.src, alt: i.attrs.alt, size: [i.attrs.width, i.attrs.height], left: pan.scrollLeft, top: pan.scrollTop,
				hint: !v.querySelector('.foot span').hidden, at: at().className, name: v.attrs['aria-label'],
				nums: v.querySelectorAll('.n').map((n) => [n.textContent, n.attrs.style, n.attrs['aria-hidden']]), keys: pan.attrs.tabindex };
		},
	};
}
const $ = (el, s) => el.querySelector(s);
const out = {};

/* كلُّ صورةٍ بكلّ سمة: ما يُفتح، ومن أين يبدأ، وأين تعود البؤرة. */
out.zoom = {};
for (const light of [false, true]) {
	const p = open({ light });
	out.zoom[light ? 'light' : 'dark'] = p.pics.map((pic) => {
		dom.click($(pic, '.zoom'));
		const seen = p.seen();
		dom.click($(p.view(), '.shut'));
		return Object.assign(seen, { shut: !p.view().open, back: p.doc.activeElement === $(pic, '.zoom') });
	});
}
/* ونقرُ الصورة يفتح كذلك، ونقرُ ما حول المكبَّرة يغلقها، ونقرُها لا. */
let p = open({});
dom.click($(p.pics[0], 'img')); out.byImage = !!p.seen();
dom.click($(p.view(), 'img')); if (p.pics[0].querySelector('.n')) { dom.click($(p.view(), '.n')); } out.stays = !!p.seen();
dom.click($(p.view(), '.pan')); out.outside = !!p.seen();
p = open({ fits: true }); dom.click($(p.pics[0], '.zoom')); out.noHint = p.seen().hint;
p = open({ fits: true, tall: true }); dom.click($(p.pics[0], '.zoom')); out.tall = p.seen().hint;
/* والزرُّ حيث تصغر الصورةُ وحدَها، ويتبع تغيّرَ العرض. */
p = open({ of: 0.75 }); out.wide = [p.zooms()];
dom.click($(p.pics[0], 'img')); out.wide.push(p.seen());
out.cursor = [$(p.pics[0], '.shot').classList.contains('can')];
p.size.of = 0.74; p.watch.forEach((w) => w.f()); out.wide.push(p.zooms());
out.cursor.push($(p.pics[0], '.shot').classList.contains('can'));
out.noEye = open({ noEye: true }).zooms();

/* النواحي المرقّمة. */
p = open({});
const map = p.doc.querySelector('.map');
if (map) {
	const parts = map.querySelectorAll('.part'), nums = map.querySelectorAll('.n'), boxes = map.querySelectorAll('.box'), shot = $(map, '.shot');
	let top = 200, moved = 0;
	const shut = () => { if (p.view() && p.view().open) { p.view().close(); } };
	shot.getBoundingClientRect = () => ({ top, bottom: top + 200 });
	shot.scrollIntoView = () => { moved++; };
	const last = parts.length - 1;   // ناحيتان فأكثر
	const lit = () => boxes.map((b, i) => (b.classList.contains('on') ? i : -1)).filter((i) => i >= 0).join();
	const held = () => parts.map((b, i) => (b.attrs['aria-pressed'] === 'true' ? i : -1)).filter((i) => i >= 0).join();
	const look = () => [lit(), held()];
	const fire = (el, t) => { el._fire(t, { target: el }); return look(); };
	out.tags = parts.map((b) => b.tagName + ' ' + b.attrs.type);
	out.words = parts.map((b) => b.textContent);
	out.pressed = parts.map((b) => b.attrs['aria-pressed']);
	out.hover = [parts, nums].map((set) => [fire(set[0], 'mouseenter'), fire(set[0], 'mouseleave'), fire(set[last], 'focus'), fire(set[last], 'blur')]);
	out.pin = [];
	dom.click(parts[0]); out.pin.push(look());
	out.pin.push(fire(parts[last], 'mouseenter'), fire(parts[last], 'mouseleave'));
	dom.click(nums[last]); out.pin.push(look());
	out.quiet = [!!p.seen(), moved]; shut();
	dom.click(nums[last]); shut(); out.pin.push(look());
	top = -50;
	dom.click(nums[0]); shut(); out.moved = [moved]; dom.click(nums[0]); shut();
	const tap = { detail: 1 };
	dom.click(parts[0], tap); out.moved.push(moved); dom.click(parts[0], tap); out.moved.push(moved);
	out.list = $(map, '.parts').attrs['aria-label'];
	/* وبالفأرة لا تنتقل الصفحة تحت المؤشّر، ومن لوحة المفاتيح تنتقل. */
	p = open({ mouse: true });
	const still = p.doc.querySelector('.map .shot');
	let jumped = 0;
	still.getBoundingClientRect = () => ({ top: -50, bottom: 150 });
	still.scrollIntoView = () => { jumped++; };
	const first = p.doc.querySelectorAll('.part')[0];
	dom.click(first, tap); out.jumped = [jumped]; dom.click(first, tap);
	dom.click(first, { detail: 0 }); out.jumped.push(jumped);
}
process.stdout.write(JSON.stringify(out));
