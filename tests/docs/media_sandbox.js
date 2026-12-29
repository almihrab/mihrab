/* صندوقٌ سلوكيٌّ لصور المتن [DSN-07] وفيديوه [DSN-08]: ‏`media.js` **المنشور** على صفحةٍ مبنيّةٍ فيها صورٌ أو فيديو.
 *
 *   node tests/docs/media_sandbox.js <media.js> <شجرة الصفحة JSON>
 *   ⇒ JSON: اسمُ السيناريو ← ما رآه الزائر، ويقابله `s62_dsn07_images` و`s63_dsn08_video` في check_site.py.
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
const clock = { now: 0 };
function open(o) {
	dom.buildPage({ tree });
	const doc = dom.getDocument();
	const watch = [];
	const size = { of: o.of || 0.5, big: o.fits ? 300 : 1232, tall: o.tall ? 900 : 700 };
	doc.querySelectorAll('.pic img').forEach((i) => {
		i.hidden = i.classList.contains(o.light ? 'only-d' : 'only-l');
		Object.defineProperty(i, 'offsetWidth', { get: () => Math[size.of < 0.75 ? 'floor' : 'ceil'](i.attrs.width * size.of) });
	});
	/* الترويسةُ لاصقةٌ أسفلُها عند ‎68‎. */
	doc.querySelector('.site-header').getBoundingClientRect = () => ({ top: 12, bottom: 68 });
	doc.querySelectorAll('video').forEach((film) => {
		const ls = [];
		film.textTracks = Object.assign([{ mode: 'showing', cues: null }],
			{ addEventListener: (t, f) => { if (t === 'change') { ls.push(f); } }, fire: () => ls.forEach((f) => f()) });
		film.controls = 'controls' in film.attrs; film.currentTime = 0; film.plays = 0;
		film.play = () => { film.plays++; return o.oldPlay ? undefined : Promise.reject(new Error('AbortError')); };
	});
	const make = doc.createElement;
	doc.createElement = (t) => {
		const e = make.call(doc, t);
		e.clientWidth = 390; e.clientHeight = 700; e.scrollHeight = size.tall; e.scrollTop = 9; e.scrollLeft = 9;
		Object.defineProperty(e, 'scrollWidth', { get: () => size.big });
		return e;
	};
	const ctx = { document: doc, Date: { now: () => clock.now }, matchMedia: (q) => ({ matches: !o.mouse && q === '(hover: none)' }) };
	if (!o.noEye) { ctx.ResizeObserver = function (f) { this.observe = (n) => watch.push({ n, f }); }; }
	const moves = [];
	ctx.innerHeight = 700; doc.documentElement.clientWidth = 390; ctx.scrollBy = (x, y) => moves.push([x, y]);
	const wide = [], roll = []; ctx.addEventListener = (t, f) => { if (t === 'resize') { wide.push(f); } if (t === 'scroll') { roll.push(f); } };
	const fonts = []; if (!o.oldPlay) { doc.fonts = { ready: { then: (f) => fonts.push(f) } }; }
	const soon = []; ctx.setTimeout = (f, ms) => { if (ms >= 100) { soon.push(f); } else { f(); } };
	ctx.window = ctx;
	vm.runInNewContext(src, ctx, { filename: 'media.js' });
	const view = () => doc.querySelector('.view');
	const at = () => doc.activeElement;
	return {
		doc, size, watch, view, moves, wide, fonts, soon, roll, pics: doc.querySelectorAll('.pic'),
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
if (p.pics.length) {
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
}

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
	let at = 0;
	const fire = (el, t) => { el._fire(t === 'mouseenter' ? 'mousemove' : t, { target: el, screenX: ++at, screenY: 5 }); return look(); };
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
	top = 67;
	dom.click(nums[0]); shut(); out.moved = [moved]; dom.click(nums[0]); shut();
	const tap = { detail: 1 };
	dom.click(parts[0], tap); out.moved.push(moved); dom.click(parts[0], tap); out.moved.push(moved);
	out.list = $(map, '.parts').attrs['aria-label'];
	/* وبالفأرة لا تنتقل الصفحة تحت المؤشّر، ومن لوحة المفاتيح تنتقل. */
	p = open({ mouse: true });
	const still = p.doc.querySelector('.map .shot');
	let jumped = 0;
	still.getBoundingClientRect = () => ({ top: 67, bottom: 260 });
	still.scrollIntoView = () => { jumped++; };
	const first = p.doc.querySelectorAll('.part')[0];
	dom.click(first, tap); out.jumped = [jumped]; dom.click(first, tap);
	dom.click(first, { detail: 0 }); out.jumped.push(jumped);
	/* ومؤشّرٌ ساكنٌ وقع عليه بندٌ آخر بانتقالها لا يضيئه، وحين يتحرّك يضيء. */
	const other = p.doc.querySelectorAll('.part')[1], on = () => p.doc.querySelectorAll('.box').map((b, i) => (b.classList.contains('on') ? i : -1)).filter((i) => i >= 0).join();
	p.doc._ls.mousemove.forEach((f) => f({ screenX: 7, screenY: 8 }));
	other._fire('mousemove', { screenX: 7, screenY: 8 }); out.parked = [on()];
	other._fire('mousemove', { screenX: 7, screenY: 9 }); out.parked.push(on());
}

/* الفيديو: زرٌّ على الغلاف، ثمّ أزرارُ المتصفّح، ونصٌّ يتبع الصوتَ وينتقل إليه. كلُّ فيديو ونصُّه وحدَهما. */
out.video = open({}).doc.querySelectorAll('.video').map((_, k) => {
	const v = {};
	const run = (o) => {
		p = open(o);
		const films = p.doc.querySelectorAll('video'), fig = p.doc.querySelectorAll('.video')[k], text = p.doc.querySelectorAll('.transcript')[k];
		const r = { said: p.doc.querySelectorAll('.said')[k], film: films[k], rows: text.querySelectorAll('.lines button'), start: p.doc.querySelectorAll('.start')[k], box: text.querySelector('.lines'), text, screen: fig.querySelector('.screen'), order: fig.children.map((c) => c.className || c.tagName), moves: p.moves, calm: false };
		/* الفيديو وتحته شريطُه: أعلاه `top` وأسفلُ الشريط `low`. والمخفيُّ لا ارتفاعَ له. */
		r.at = (top, low) => { r.film.getBoundingClientRect = () => ({ top, bottom: low - 59 }); r.said.getBoundingClientRect = () => ({ top: low - 51, bottom: low }); };
		r.at(300, 600);
		Object.defineProperty(r.said, 'offsetHeight', { get: () => (r.said.hidden ? 0 : r.tall) });
		r.fit = (list, tall) => { r.tall = tall; list.forEach((f) => f()); return [r.screen.style.maxWidth, r.said.hidden]; };
		const focus = r.film.focus; r.film.focus = function (how) { r.calm = !!how && how.preventScroll === true; focus.call(this); };
		r.box.clientHeight = 100; r.box.scrollTop = 0;
		text.querySelectorAll('.lines li').forEach((li, i) => { li.offsetTop = 40 * i; li.offsetHeight = 40; });
		r.look = () => [!r.start.hidden, r.film.controls, r.film.plays];
		r.others = () => films.filter((f) => f !== r.film && f.plays).length;
		r.go = (t) => { r.film.currentTime = t; r.film._fire('timeupdate', {}); return r.rows.map((b, i) => (b.attrs['aria-current'] === 'true' ? i : -1)).filter((i) => i >= 0).join(); };
		return r;
	};
	let r = run({ mouse: true });
	const spans = r.text.querySelectorAll('.lines li').map((li) => [+li.attrs['data-a'], +li.attrs['data-b']]);
	const last = spans.length - 1, mid = (s) => (s[0] + s[1]) / 2;
	v.start = [r.start.attrs.type, r.start.attrs['aria-label'], r.start.parentNode.className];
	/* الترجمةُ تحت الفيديو من أوّل تشغيل، ويرسمها المتصفّحُ في ملء الشاشة وحدَه، ومن أطفأها تبقى مطفأة. */
	const track = r.film.textTracks[0], cc = () => [!r.said.hidden, track.mode, r.film.classList.contains('under')];
	/* قائمةُ المشغّل كما قيست في كروم وإيدج: المسارُ `hidden` عندها مطفأ، فلا يغيّره اختيارٌ منها. */
	const pick = (m) => { if (track.mode !== 'hidden') { track.mode = m; r.film.textTracks.fire(); } return cc(); };
	const late = () => { track.cues = [{ snapToLines: true, line: 'auto' }]; r.film.querySelector('track')._fire('load', {}); v.cue = [track.cues[0].snapToLines, track.cues[0].line]; return cc(); };
	const full = (on) => { p.doc.fullscreenElement = on ? r.film : null; p.doc._ls.fullscreenchange.forEach((f) => f({})); return cc(); };
	const ios = (on) => { r.film.webkitDisplayingFullscreen = on; r.film._fire(on ? 'webkitbeginfullscreen' : 'webkitendfullscreen', {}); return cc(); };
	v.cc = [cc()];
	v.first = r.said.children.filter((w) => w.classList.contains('on')).map((w) => w.textContent); v.order = r.order;
	v.fit = [r.fit(p.fonts, 51), r.fit(p.wide, 81)];
	v.before = r.look();
	dom.click(r.start); v.after = r.look(); v.calm = r.calm;
	v.fit.push(r.fit(p.wide, 51));
	v.cc.push(cc(), full(true), late(), full(false), ios(true), ios(false), pick('disabled'), full(true), full(false), pick('showing'));
	v.quiet = r.said.attrs['aria-hidden'];
	const words = () => r.said.children.filter((w) => w.classList.contains('on')).map((w) => w.textContent); v.focus = p.doc.activeElement === r.film;
	v.rows = r.rows.map((b) => [b.attrs.type, b.textContent, b.parentNode.tagName]);
	v.says = [r.box.attrs['aria-label'], r.text.querySelector('.tip').textContent];
	/* ومن مرّر بعيدًا عن الفيديو لا تعيده جملةٌ ولا تدويرُ الهاتف. */
	r.at(-400, -100); const was = r.moves.length;
	v.said = spans.map((s) => { r.go(mid(s)); return words(); }).concat([(r.go(spans[last][1]), words()), (r.go(0), words())]);
	v.follow = [r.go(0)].concat(spans.map((s) => r.go(mid(s))), r.go(spans[last][1]));
	/* القائمةُ تتبع الجملة، وما دامت الجملةُ نفسُها لا تعود إليها، ومن تصفّحها تُترك له خمسَ ثوان. */
	r.go(spans[last][0]); v.box = [r.box.scrollTop];
	r.box.scrollTop = 7; r.go(mid(spans[last])); v.box.push(r.box.scrollTop);
	const later = (ms) => { r.go(spans[last][1]); r.box.scrollTop = 7; clock.now += ms; r.go(mid(spans[last])); return r.box.scrollTop; };
	v.held = ['wheel', 'touchmove', 'pointerdown'].map((t) => { r.box._fire(t, { target: r.rows[last] }); return [later(4999), later(1)]; });
	/* وما دامت البؤرةُ فيها لا تُمرَّر وإن طال، ولا تقصّر العجلةُ ذلك، وبعد خروجها خمسُ ثوان. */
	v.focused = ['focusin', 'keydown'].map((t) => {
		r.box._fire(t, { target: r.rows[0] }); r.box._fire('wheel', {}); const long = later(60000);
		r.box._fire('focusout', {}); return [long, later(4999), later(1)];
	});
	r.fit(p.wide, 51); v.idle = r.moves.length - was;
	r.go(spans[last][1]); r.box.scrollTop = 7; r.box._fire('pointerdown', { target: r.rows[last] }); r.box._fire('focusin', { target: r.rows[last] }); dom.click(r.rows[last], { detail: 1 }); r.go(mid(spans[last])); v.box.push(r.box.scrollTop);
	/* وجملةٌ ضغطها لا توقف القائمةَ ببؤرتها: أُفلت الضغطُ خارجها، أو رجع إلى النافذة بعد نقرها أو بعد Enter. فإن مرّ بغيرها ثمّ وصل إليها فكغيرها. */
	const focus = (i) => r.box._fire('focusin', { target: r.rows[i] }), back = () => { r.box._fire('focusout', {}); focus(last); return [later(4999), later(1)]; };
	focus(0); r.box._fire('pointerdown', { target: r.rows[last].querySelector('span') || r.rows[last] }); focus(last); v.mine = [[later(4999), later(1)]];
	focus(0); focus(last); v.mine.push([later(60000)]);
	dom.bubble(r.rows[last], 'click', { detail: 0 }); v.mine.push(back());
	/* وسحبةٌ بدأت على جملةٍ أخرى قبل أن يغادر، ومفتاحٌ بعد النقر: لا يوقفانها كذلك. */
	r.box._fire('pointerdown', { target: r.rows[0] }); v.mine.push(back());
	r.box._fire('keydown', {}); v.mine.push([later(4999), later(1)]);
	v.others = r.others();
	r = run({ mouse: true, oldPlay: true });
	dom.click(r.rows[last], { detail: 1 }); v.jump = [r.film.currentTime, r.look(), words(), r.rows.map((b, i) => (b.attrs['aria-current'] === 'true' ? i : -1)).filter((i) => i >= 0)];
	/* كم تُمرَّر الصفحةُ من زرّ الغلاف ومن جملة، والنافذةُ ‎700‎ والترويسةُ إلى ‎68‎: لا شيء والشريطُ كلُّه ظاهر، وأقلُّ ما يُظهره
	   وتحته ‎8‎، وما فوق الترويسة ينزل، وما لا يتّسع يُقدَّم شريطُه، ومن أطفأ الترجمةَ فالفيديو وحدَه. باللمس ثمّ بالفأرة. */
	v.moves = [[300, 692], [300, 760], [-100, 330], [60, 690], [60, 790], [300, 760, 1]].map(([top, low, off]) => ['start', 'rows', 'start', 'rows'].map((from, i) => {
		r = run({ mouse: i > 1 }); r.at(top, low);
		if (off) { r.film.textTracks[0].mode = 'disabled'; r.film.textTracks.fire(); }
		dom.click(from === 'start' ? r.start : r.rows[0], { detail: 1 });
		return r.moves.map((m) => m.join()).join(';');
	}));
	/* أدار هاتفَه وهو يشاهد فخرج الفيديو من النافذة: يعود. ولا يعود من ابتعد إلى أسفل أو أعلى ولو قليلًا، ولا الموقوف، ولا بارتفاعٍ وحدَه (شريطُ العنوان)، ولو
	   سبقت الجملةُ خبرَ التدوير، أو لم يصل الفيديو بعد، فيُعرف من ابتعد بتمريره. */
	v.turn = [[300, 600, 844], [-400, -100, 844], [300, 600, 844, 1], [300, 600, 390], [300, 600, 844, 0, 1], [300, 600, 844, 0, 0, 1], [-400, -100, 844, 0, 0, 1, 1], [900, 1200, 844], [300, 742, 844]].map(([top, low, width, stop, early, fresh, rolled]) => {
		r = run({}); dom.click(r.start); r.film.paused = !!stop; r.at(top, low); if (!fresh) { r.go(mid(spans[0])); } if (rolled) { p.roll.forEach((f) => f()); }
		p.doc.documentElement.clientWidth = width; r.at(300, 720); if (early) { r.go(mid(spans[0])); }
		const was = r.moves.length; p.wide.forEach((f) => f()); p.wide.forEach((f) => f());
		/* وما فوق الفيديو يتغيّر بعد الخبر. */
		r.at(300, 760); p.soon.splice(0).forEach((f) => f());
		return r.moves.slice(was).map((m) => m.join()).join(';');
	});
	return v;
});
process.stdout.write(JSON.stringify(out));
