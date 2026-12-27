/* صندوقٌ سلوكيٌّ لنافذة المحرّر في الصفحة الأولى [DSN-06]: ‏`home.js` **المنشور** على `index.html` المبنيّة.
 *
 *   node tests/docs/home_sandbox.js <home.js> <شجرة الصفحة JSON>
 *   ⇒ JSON: اسمُ السيناريو ← حالاتُ النافذة بترتيبها (‏`state`)، ويقابلها `s61_dsn06_home` في check_site.py.
 *
 * الصفحةُ من `fake_dom.js` كصندوق docs.js، والشجرةُ من `_page_tree`. والمراقبُ والمؤقّتاتُ باليد.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');
const dom = require('./fake_dom.js');

const src = fs.readFileSync(process.argv[2], 'utf8');
const tree = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

function open(o) {
	while (dom.pendingTimers().length) { dom.fireTimers(); }
	dom.buildPage({ tree });
	const doc = dom.getDocument();
	const picks = doc.querySelectorAll('.flip-pick input');
	picks.forEach((i) => { i.value = i.attrs.value; i.checked = 'checked' in i.attrs; });
	const eye = { on: null, off: 0 };
	const ctx = {
		document: doc, setTimeout: dom.setTimeout_, clearTimeout: dom.clearTimeout_,
		matchMedia: (q) => ({ matches: !!o.still && q === '(prefers-reduced-motion: reduce)' }),
	};
	if (!o.noEye) {
		ctx.IntersectionObserver = function (f) {
			this.observe = (n) => { eye.on = n; };
			this.disconnect = () => { eye.off++; };
			eye.see = (v) => f([{ isIntersecting: !v }, { isIntersecting: v }]);
		};
	}
	// أوّلُ وضعٍ بلا حركة: ما يراه المتصفّحُ حين يُسأل عن العرض، ثمّ ما بقي بعد التحميل.
	const box = doc.querySelector('.win');
	const first = [];
	const marks = () => ['start', 'ltr'].map((c) => box.classList.contains(c));
	Object.defineProperty(box, 'offsetWidth', { configurable: true, get: () => { first.push(marks()); return 0; } });
	ctx.window = ctx;
	vm.runInNewContext(src, ctx, { filename: 'home.js' });
	const $ = (s) => doc.querySelector(s);
	return {
		eye, picks, tabs: doc.querySelectorAll('.win-side button'), flip: $('.flip'), win: $('.win'),
		started: () => first.concat([marks()]),
		waits: () => dom.pendingTimers().map((t) => t.ms),
		state: () => ({
			ltr: $('.win').classList.contains('ltr'), swap: $('.win').classList.contains('swap'),
			pick: picks.filter((i) => i.checked).map((i) => i.value).join(), say: $('.say').textContent,
			live: $('.say').getAttribute('aria-live'), tab: $('.win-tab bdi').textContent, lang: $('.win-bar .lang').textContent,
			pressed: doc.querySelectorAll('.win-side button').map((b) => b.getAttribute('aria-pressed')).join(),
			codes: doc.querySelectorAll('.win-code').map((c) => (c.hidden ? '-' : c.getAttribute('dir'))).join(),
			around: ['.win-tab', '.win-side', '.win-bar'].map((s) => $(s).getAttribute('dir')).join(),
		}),
	};
}
/* بترتيب المتصفّح: الضغطُ فالتركيزُ فالنقر، و`change` بعدها إن لم يكن الزرُّ مختارًا. و`keys`: مفتاحُ المسافة على زرٍّ في البؤرة. */
function choose(p, value, keys) {
	const i = p.picks.find((x) => x.value === value);
	if (!keys) { dom.bubble(i, 'pointerdown'); dom.bubble(i, 'focusin'); }
	const was = i.checked;
	p.picks.forEach((x) => { x.checked = x === i; });
	dom.bubble(i, 'click');
	if (!was) { i._fire('change', { target: i }); }
}
const settle = (p) => { while (p.waits().length) { dom.fireTimers(); } return p.state(); };

const out = {};
/* العرضُ الواحد: لا يبدأ قبل أن يُرى السطر، ثمّ ينقلب مرّة. */
let p = open({});
out.show = [p.state()];
out.started = p.started();
out.watched = p.eye.on && p.eye.on.classList.contains('hit');
p.eye.see(false); out.unseen = p.waits();
p.eye.see(true); p.eye.see(true); out.wait = p.waits();
dom.fireTimers(); out.show.push(p.state());
dom.fireTimers(); out.show.push(p.state());
out.gone = p.eye.off > 0;
/* وسحبةُ التمرير على النافذة ليست اختيارًا: لا نقرَ في آخرها. */
p = open({}); p.eye.see(true); ['pointerdown', 'touchstart', 'pointermove', 'touchmove', 'pointercancel', 'touchend'].forEach((t) => dom.bubble(p.win, t));
out.swiped = [p.waits().length, p.state().live];
/* وأوّلُ نقرٍ أو تركيزٍ أو مفتاحٍ على الزرّين أو النافذة أو ملفٍّ فيها يقلبها في الحال: لا تبقى على السطر المكسور.
   ومنه زرُّ الإنجليزيّ نفسُه إن وصل إليه الزائرُ بلوحة المفاتيح ولم يختره. */
out.touched = {};
for (const where of ['flip', 'win', 'english', 'file']) {
	for (const type of ['click', 'focusin', 'keydown']) {
		if (where === 'english' && type === 'click') { continue; }
		p = open({}); p.eye.see(true);
		dom.bubble({ flip: p.flip, win: p.win, english: p.picks.find((i) => i.value === 'ltr'), file: p.tabs[1] }[where], type);
		out.touched[where + ' ' + type] = [p.state().pick, p.waits().indexOf(5000), p.eye.off > 0, settle(p)];
	}
}
/* ومن نقر الإنجليزيَّ بنفسه قبل الانقلاب يبقى عليه، ولا تنقلب تحت إصبعه. */
p = open({}); p.eye.see(true); choose(p, 'ltr'); out.english = [p.waits().length, settle(p)];
/* وضغطٌ لم يُفلَت بعدُ لا يحرّك شيئًا: زرُّ الملفّ يعبر مع شريطه فتضيع النقرة. وإن أفلت خارجَه فالعرضُ كما كان. */
out.slipped = ['english', 'file'].map((where) => {
	p = open({}); p.eye.see(true);
	const at = where === 'file' ? p.tabs[1] : p.picks.find((i) => i.value === 'ltr');
	dom.bubble(at.querySelector('bdi') || at, 'pointerdown'); dom.bubble(at, 'focusin');
	return [p.state().pick, p.waits(), settle(p)];
});
/* وبمفتاح المسافة بعد أن انقلبت عند وصوله إليه. */
p = open({}); p.eye.see(true); dom.bubble(p.picks.find((i) => i.value === 'ltr'), 'focusin'); choose(p, 'ltr', true); out.english.push(settle(p));
/* الزائرُ يختار: محراب، ثمّ ملفَّ الكود، ثمّ الاتّجاهَ الآخر وهو عليه. */
p = open({}); choose(p, 'rtl'); out.chosen = [p.state()]; dom.fireTimers(); out.chosen.push(p.state());
dom.click(p.tabs[1]); out.chosen.push(p.state());
choose(p, 'ltr'); dom.fireTimers(); out.chosen.push(p.state());
/* ومن نقر «محراب» والعرضُ يجري. */
p = open({}); p.eye.see(true); choose(p, 'rtl'); dom.fireTimers(); out.during = [p.state()];
/* وملفٌّ يُفتح والاتّجاهُ يتبدّل: لا يعود مؤقّتُه بعده. */
p = open({}); choose(p, 'rtl'); dom.click(p.tabs[1]); out.quick = [p.state(), p.waits().length];
/* وتقليلُ الحركة، ومتصفّحٌ بلا مراقب: محراب من أوّلها، والأوّلُ يتبدّل في الحال. */
p = open({ still: true }); out.still = [p.state()]; choose(p, 'ltr'); out.still.push(p.state(), p.waits().length);
p = open({ noEye: true }); out.noEye = p.state();

process.stdout.write(JSON.stringify(out));
