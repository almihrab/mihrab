/* صندوقٌ سلوكيٌّ لـ`docs.js` **المنشور** (‏`site/public/assets/docs.js`) [CAP-04] — يُشغَّل من `check_site.py`.
 *
 * لماذا: كانت فحوصُ الالتقاط والترشيح والأسهم تقرأ **نصَّ** الشيفرة (`"…blur…" in docs_js`)،
 * فتحويلُ السطر إلى تعليقٍ يُبطل الميزةَ والحارسُ أخضر (قِيس بالزرع). هنا يُنفَّذ الملفُّ
 * المشحونُ نفسُه — كما هو، بلا اقتطاع — على شجرة `keyboard/index.html` المبنيّة (يحلّلها
 * `_page_tree` في `site_guard/core.py`)، وتُرسَل إليه أحداثٌ كما يرسلها المتصفّح، وتُقاس النتيجةُ
 * التي يراها الزائر.
 *
 *   node tests/docs/docs_sandbox.js <docs.js> <fixture.json>
 *   ⇒ JSON: { "ran": N, "fails": ["…", …] }
 *
 * والصفحةُ المزيّفةُ والمؤقّتاتُ وأدواتُ الأحداث في `fake_dom.js` (بلا اعتماديّات: لا jsdom ولا شبكة).
 */
'use strict';
const fs = require('fs');
const vm = require('vm');
const { setTimeout_, clearTimeout_, fireTimers, pendingTimers, buildPage, getDocument, key, input, bubble, click }
	= require('./fake_dom.js');

const [, , DOCS_JS, FIXTURE] = process.argv;
const src = fs.readFileSync(DOCS_JS, 'utf8');
const fx = JSON.parse(fs.readFileSync(FIXTURE, 'utf8'));

async function main() {
	const built = buildPage(fx);
	const P = built.P;
	if (built.missing.length) {
		// العقدُ بين `sitegen/pages.py` و`docs.js` انكسر: ما تبحث عنه الشيفرةُ غائبٌ عن الصفحة المبنيّة
		process.stdout.write(JSON.stringify({ ran: 1, fails: ['عقدُ الصفحة: ' + built.missing.join('، ')
			+ ' غائبٌ عن keyboard/index.html المبنيّة وdocs.js يبحث عنه — الميزةُ ميّتةٌ في الموقع [CAP-04]'] }));
		return;
	}
	// ‏[DEV-01] ما يُجلَب يُسجَّل: الفهرسُ يُختار من `data-index` على `<body>`، فيُكتب فيه هنا فهرسٌ غيرُ
	// المعتاد — شيفرةٌ تتجاهل السمةَ وتجلب `search-index.json` الثابتَ كانت تمرّ، والمصدرُ يُعيد الـfixture أيًّا كان.
	const fetched = [];
	const fetch_ = (u) => { fetched.push(u); return Promise.resolve({ json: () => Promise.resolve(fx.index) }); };
	getDocument().body.setAttribute('data-index', fx.index_attr);
	const ctx = {
		document: getDocument(), window: null, navigator: { platform: 'Win32', userAgent: 'sandbox', clipboard: { writeText: () => Promise.resolve() } },
		// مضيفُ الزائر أيُّ مضيفٍ غيرُ مضيف المحرِّر: صفحةُ ‎404‎ تبدّل فقرتَها على مضيف المحرِّر وحده.
		location: { host: 'site.example' }, localStorage: { getItem: () => null, setItem() {} },
		getComputedStyle: () => ({ position: 'static', display: 'block', scrollMarginTop: '80px', getPropertyValue: () => '' }),
		requestAnimationFrame() {}, setTimeout: setTimeout_, clearTimeout: clearTimeout_, fetch: fetch_,
		Promise, Array, Object, String, Number, JSON, Set, RegExp, Math, parseFloat,
	};
	// مؤشّرٌ دقيق (فأرة) ولا شيءَ غيرُه: لا سمةً فاتحة، ولا لمسًا أوّلَ.
	ctx.window = { matchMedia: q => ({ matches: q === '(any-pointer: fine)' }), addEventListener() {}, innerHeight: 800, scrollBy() {} };
	vm.runInNewContext(src, ctx, { filename: 'docs.js' });

	const fails = [];
	let ran = 0;
	const expect = (cond, msg) => { ran++; if (!cond) fails.push(msg + ' [CAP-04]'); };
	const say = () => P.out.textContent;
	const C = (k, code, mods) => Object.assign({ code }, mods || {});
	const open = () => { P.btn._fire('click', {}); };
	const ctrlK = () => key(P.field, 'k', C('k', 'KeyK', { ctrlKey: true }));
	const S = () => key(P.field, 's', { code: 'KeyS' });
	const ALL = fx.save_all, ONE = fx.save_one, INITIAL = P.out.textContent;
	const settle = async () => { await new Promise(r => setImmediate(r)); await new Promise(r => setImmediate(r)); };
	const links = () => P.sResults.querySelectorAll('a');
	const url = (p, part) => getDocument().body.getAttribute('data-base') + '/' + p.url + (part && part.id ? '#' + part.id : '');
	const hitsRef = n => (n === 1 ? 'نتيجةٌ واحدة' : n === 2 ? 'نتيجتان' : n <= 10 ? n + ' نتائج' : n + ' نتيجة');
	// الحدثُ الأخير — يعبر السيناريوهات كما كان يعبر مقاطعَ الدالّة الواحدة.
	let ev;

	// السيناريوهاتُ بترتيبها — كلٌّ يبني على حالة سابقه (الصندوقُ مفتوحٌ أو مغلق، والتعليقُ قائمٌ
	// أو ساقط)، فالترتيبُ جزءٌ من القياس لا تفصيل.
	const SCENARIOS = [
		['التسلسلُ يُعلَّق ثمّ يُحسَم', function () {
			open();
			expect(getDocument().activeElement === P.field && !P.box.hidden, 'النقرُ على «التقط» لا يفتح الصندوقَ ولا يبئّر الحقل');
			ev = ctrlK();
			expect(ev.defaultPrevented, 'ضغطةُ الالتقاط لا تُمنَع حركتُها الأصليّة');
			expect(/ثمّ…/.test(say()), 'Ctrl+K لا يُعلَّق بادئةً — قال «' + say() + '»');
			S();
			expect(say().indexOf(ALL) !== -1, 'Ctrl+K ثمّ S لا يُحسَم «' + ALL + '» — قال «' + say() + '»');
		}],
		['Escape يُغلق ويُلغي التعليق', function () {
			ctrlK();
			key(P.field, 'Escape', { code: 'Escape' });
			expect(P.box.hidden && getDocument().activeElement === P.btn, 'Escape لا يُغلق الصندوقَ ولا يعيد البؤرةَ إلى الزرّ');
			open();
			// وإعادةُ الفتح تُري التلميحَ الأوّل لا بقيّةَ ما قبل الإغلاق (فقدانُ البؤرة وحدَه يُسقِط
			// التعليقَ لكنّه يكتب «لم تصل الضغطةُ الثانية» — طلبًا لا ينتظره أحد)
			expect(say() === INITIAL && P.out.classList.contains('dim'),
				'Escape لا يعيد سطرَ النتيجة إلى تلميحه الأوّل — بعد إعادة الفتح «' + say() + '»');
			S();
			expect(say().indexOf(ALL) === -1, 'Escape أغلق الالتقاطَ ولم يُلغِ التعليق: S بعده قرأت «' + say() + '»');
		}],
		['فقدانُ البؤرة يُسقِط التعليقَ ويقول ذلك', function () {
			ctrlK();
			P.btn.focus();
			expect(/لم تصل الضغطةُ الثانية/.test(say()), 'فقدانُ البؤرة بعد Ctrl+K لا يُسقِط التعليقَ ولا يقوله — قال «' + say() + '»');
			P.field.focus(); S();
			expect(say().indexOf(ALL) === -1, 'فقدانُ البؤرة لم يُسقِط التعليق: S بعد العودة قرأت «' + say() + '»');
		}],
		['المهلةُ تُسقِط التعليقَ بمداها المعلَن', function () {
			ctrlK();
			const t = fireTimers();
			expect(t.length === 1 && t[0].ms >= 1000 && t[0].ms <= 8000,
				'مهلةُ التعليق ليست مؤقّتًا واحدًا بين ثانيةٍ وثمانٍ — ' + JSON.stringify(t.map(x => x.ms)));
			expect(/لم تصل الضغطةُ الثانية/.test(say()), 'انقضاءُ المهلة لا يُسقِط التعليقَ ولا يقوله — قال «' + say() + '»');
			S();
			expect(say().indexOf(ALL) === -1, 'انقضت المهلةُ ولم يسقط التعليق: S بعدها قرأت «' + say() + '»');
		}],
		['ضغطةُ IME تُسقِط التعليق — بصورها الأربع **كلٌّ وحدَها**: الشرطُ أربعةُ أضلاعٍ', function () {
			// (‏isComposing، ‏Unidentified، ‏Process، ‏keyCode 229)، وضغطةٌ تحملها معًا لا ترى ضلعًا محذوفًا.
			[['Unidentified', {}], ['Process', {}], ['a', { code: 'KeyA', isComposing: true }], ['a', { code: 'KeyA', keyCode: 229 }]]
				.forEach(([k, extra]) => {
					const shape = k + ' ' + JSON.stringify(extra);
					ctrlK();
					key(P.field, k, extra);
					expect(/لم تصل ضغطةٌ مفهومة/.test(say()), 'ضغطةُ IME لا تقول إنّها لم تُفهَم (' + shape + ') — قالت «' + say() + '»');
					S();
					expect(say().indexOf(ALL) === -1, 'ضغطةُ IME لم تُسقِط التعليق (' + shape + '): S بعدها قرأت «' + say() + '»');
				});
		}],
		['ضغطةٌ واحدةٌ تُحسَم وتُعلِّم صفَّها، وCtrl+K مرّتين لا يُعلَّق ثانيةً', function () {
			key(P.field, 's', C('s', 'KeyS', { ctrlKey: true }));
			expect(say().indexOf(ONE) !== -1, 'Ctrl+S لا يُحسَم «' + ONE + '» — قال «' + say() + '»');
			expect(P.rowsByName[ONE] && P.rowsByName[ONE].classList.contains('kbd-hit'), 'صفُّ «' + ONE + '» لم يُعلَّم `kbd-hit`');
			ctrlK(); ctrlK();
			expect(!/ثمّ…/.test(say()) && pendingTimers().length === 0, 'Ctrl+K Ctrl+K عُلِّق ثانيةً — التسلسلُ ضغطتان لا أكثر');
		}],
		['الترشيح: بلا تشكيل، ومن وسط الاسم، ومنطوقٌ بالعدد', function () {
			input(P.filter, fx.filter_query);
			const hitRow = P.rowsByName[fx.filter_row];
			expect(hitRow && !hitRow.hidden, 'الترشيحُ بـ«' + fx.filter_query + '» (بلا شدّةٍ ومن وسط الاسم) يُخفي «' + fx.filter_row + '»');
			expect(P.status.textContent !== '' && P.empty.hidden, 'الترشيحُ لا يُنطَق بالعدد أو يُظهر «لا اختصار» وفي الجدول مطابق — «' + P.status.textContent + '»');
			// والسؤالُ يُطبَّع كالمتن: من كتب الكلمةَ بهمزتها أو شدّتها يجد الصفَّ كذلك
			input(P.filter, fx.filter_query_raw);
			expect(hitRow && !hitRow.hidden, 'الترشيحُ بـ«' + fx.filter_query_raw + '» كما كُتبت (بهمزتها أو شدّتها) يُخفي «' + fx.filter_row + '» — السؤالُ لا يُطبَّع');
			// والترشيحُ يُخفي ما لا يطابق، والعددُ المنطوقُ عددُ الظاهر بقواعد العدد العربيّ — كان
			// السيناريو يسأل عن ظهور المطابق وحدَه: `tr.hidden = false` وعددٌ خاطئٌ كانا يمرّان.
			const plainRef = t => t.replace(/[ً-ْٰـ]/g, '').replace(/[أإآ]/g, 'ا').toLowerCase();
			// سؤالان: أحدُهما يطابق صفًّا واحدًا، والآخرُ صفّين فأكثر **في قسمٍ واحد** — بالأوّل وحدَه
			// يتساوى عددُ الصفوف وعددُ الأقسام فيمرّ عدٌّ يجمع الأقسامَ لا الصفوف (قِيس بالزرع).
			[fx.filter_query, fx.count_query].forEach(q => {
				input(P.filter, q);
				const qRef = plainRef(q);
				const want = P.rows.filter(tr => plainRef(tr.getAttribute('data-search') || '').indexOf(qRef) !== -1);
				const shown = P.rows.filter(tr => !tr.hidden && !(tr.closest('.kbd-section') || {}).hidden);
				const other = P.rows.find(tr => want.indexOf(tr) === -1);
				expect(other && other.hidden, 'الترشيحُ بـ«' + q + '» لا يُخفي صفًّا لا يطابقه');
				expect(shown.length === want.length, 'الترشيحُ بـ«' + q + '» يُظهر ' + shown.length + ' صفًّا والمطابقُ ' + want.length);
				const n = shown.length;
				const word = n === 0 ? 'لا اختصارَ يطابق' : n === 1 ? 'اختصارٌ واحد' : n === 2 ? 'اختصاران'
					: n <= 10 ? n + ' اختصارات' : n + ' اختصارًا';
				expect(P.status.textContent === word, 'العددُ المنطوقُ «' + P.status.textContent + '» لا «' + word + '» — ' + n + ' صفًّا ظاهرًا لـ«' + q + '»');
			});
			const allSec = P.rowsByName[fx.save_all] && P.rowsByName[fx.save_all].closest('.kbd-section');
			expect(P.rows.filter(tr => tr.closest('.kbd-section') === allSec
				&& plainRef(tr.getAttribute('data-search') || '').indexOf(plainRef(fx.count_query)) !== -1).length >= 2,
				'سؤالُ العدّ «' + fx.count_query + '» لا يطابق صفّين في قسمٍ واحد — شاهدُ العدّ زال');
			input(P.filter, 'لاشيءيطابقهذاقطعا');
			expect(!P.empty.hidden && P.status.textContent === 'لا اختصارَ يطابق', 'سؤالٌ بلا مطابقٍ لا يُظهر «لا اختصار» ولا يُنطَق');
			input(P.filter, '');
		}],
		['البحث: زرُّ الترويسة يفتح النافذة، والفهرسُ يُجلَب مرّةً', async function () {
			click(P.seek);
			expect(P.ask.open === true && getDocument().activeElement === P.sInput, 'زرُّ البحث في الترويسة لا يفتح النافذةَ أو لا يبئّر حقلَها [DSN-04]');
			await settle();
			const want = getDocument().body.getAttribute('data-base') + '/' + fx.index_attr;
			expect(fetched.length === 1 && fetched[0] === want,
				'البحثُ لا يجلب الفهرسَ الذي يسمّيه `data-index` — جلب ' + JSON.stringify(fetched) + ' والمنتظَر ' + want + ' [DEV-01]');
			expect(links().length === 5 && links()[0].href === url(fx.index[0]) && P.sStatus.textContent === '',
				'النافذةُ قبل الكتابة لا تعرض أوائلَ الدليل، أو تنطق عددًا لم يُسأل عنه [DSN-04]');
			ev = key(P.sInput, 'Enter');
			expect(!ev.defaultPrevented && P.ask.open, 'Enter والحقلُ فارغٌ يفتح صفحةً لم يخترها أحد [DSN-04]');
		}],
		['البحث: الأسهمُ تسير، وEscape يغلق ولا يمسح', async function () {
			input(P.sInput, fx.search_query);
			const at = links();
			expect(at.length >= 2 && P.sStatus.textContent === hitsRef(at.length), 'البحثُ عن «' + fx.search_query
				+ '» لا يعرض نتيجتين على الأقلّ (' + at.length + ')، أو لا يُنطَق عددُها — «' + P.sStatus.textContent + '»');
			if (at.length < 2) return;
			ev = key(P.sInput, 'ArrowDown');
			expect(ev.defaultPrevented && getDocument().activeElement === at[0], '↓ من الحقل لا يركّز أوّلَ نتيجة');
			key(at[0], 'ArrowDown');
			expect(getDocument().activeElement === at[1], '↓ بين النتائج لا يسير إلى الثانية');
			key(at[1], 'ArrowUp');
			expect(getDocument().activeElement === at[0], '↑ بين النتائج لا يعود إلى الأولى');
			key(at[0], 'ArrowUp');
			expect(getDocument().activeElement === P.sInput, '↑ من أوّل نتيجةٍ لا يعود إلى الحقل');
			ev = key(P.sInput, 'ArrowUp');
			expect(!ev.defaultPrevented && getDocument().activeElement === P.sInput, '↑ في الحقل يُخطَف: لا ينتقل المؤشّرُ إلى أوّل ما كُتب [DSN-04]');
			// ‏«/» والبؤرةُ على نتيجة: يعود إلى حقل النافذة لا إلى حقل الترشيح الخامل خلفها.
			key(P.sInput, 'ArrowDown'); key(at[0], '/', { code: 'Slash' });
			expect(getDocument().activeElement === P.sInput, '«/» والنافذةُ مفتوحةٌ لا يعود إلى حقلها [DSN-04]');
			for (const [from, what] of [[() => { key(P.sInput, 'ArrowDown'); return at[0]; }, 'نتيجةٍ مركَّزة'], [() => P.sInput, 'الحقل']]) {
				if (!P.ask.open) click(P.seek);
				ev = key(from(), 'Escape');
				expect(ev.defaultPrevented && !P.ask.open && P.sInput.value === fx.search_query && getDocument().activeElement === P.seek,
					'Escape من ' + what + ' لا يغلق النافذة، أو يمسح السؤال، أو لا يعيد البؤرةَ إلى ما فتحها — القيمةُ «' + P.sInput.value + '»');
			}
			P.sInput.selected = false;
			click(P.seek);
			expect(P.sInput.selected && P.sInput.value === fx.search_query && links().length === at.length,
				'النافذةُ تُفتح ثانيةً بلا سؤالها محدَّدًا ونتائجِه [DSN-04]');
		}],
		['البحث: ما يغلق النافذةَ وما لا يغلقها', async function () {
			const d = getDocument();
			click(P.shut);
			expect(!P.ask.open && d.activeElement === P.seek, '«أغلق» لا يغلق نافذةَ البحث أو لا يعيد البؤرة [DSN-04]');
			click(P.seek); click(P.ask);
			expect(!P.ask.open, 'النقرُ خارج نافذة البحث لا يغلقها [DSN-04]');
			click(P.seek); click(P.sInput);
			expect(P.ask.open, 'النقرُ داخل نافذة البحث يغلقها [DSN-04]');
			bubble(P.sInput, 'pointerdown'); bubble(P.ask, 'click');
			expect(P.ask.open, 'تحديدُ نصِّ السؤال بالفأرة إلى خارج النافذة يغلقها [DSN-04]');
			click(links()[0], { ctrlKey: true });
			expect(P.ask.open, 'فتحُ نتيجةٍ في لسانٍ آخر يغلق النافذة [DSN-04]');
			// ‏Enter في الحقل يفتح الأولى؛ وضغطةُ لوحةٍ تركّب الحروف ليست طلبًا.
			let went = 0;
			links()[0].addEventListener('click', () => { went++; });
			ev = key(P.sInput, 'Enter', { isComposing: true });
			expect(!ev.defaultPrevented && !went, 'Enter وهو يُتمّ حرفًا مركَّبًا يفتح نتيجة [DSN-04]');
			ev = key(P.sInput, 'Enter');
			expect(ev.defaultPrevented && went === 1 && !P.ask.open, 'Enter في الحقل لا يفتح أولى النتائج [DSN-04]');
			expect(d.activeElement !== P.seek, 'اختيارُ نتيجةٍ يعيد البؤرةَ إلى زرّ البحث: والنتيجةُ قد تكون قسمًا في الصفحة نفسِها [DSN-04]');
		}],
		['البحث: النتيجةُ قسمٌ بمرساته ومقتطفه، وما طابق العنوانَ أوّلًا', async function () {
			click(P.seek);
			const P0 = t => t.replace(/[ً-ْٰـ]/g, '').replace(/[أإآ]/g, 'ا').toLowerCase();
			// ورابطُ الدليل الآخر مع «لا نتائج» ليس نتيجة.
			const ask = q => { input(P.sInput, q); return links().filter(a => a.className !== 'other-guide'); };
			const parts = [].concat(...fx.index.map(p => p.parts.map(s => ({ p, s }))));
			const all = parts.map(({ p, s }) => P0(p.title + ' ' + p.section + ' ' + s.h + ' ' + s.x + ' ' + (s.alt || '')));
			// كلمةٌ مشكولةٌ في نصّ قسمٍ واحدٍ لا في عنوانه: البحثُ بها بلا تشكيلٍ يقود إلى مرساته، والمقتطفُ يريها كما كُتبت.
			let one = null;
			parts.some(({ p, s }, i) => s.id && s.x.split(' ').some(w => {
				const q = P0(w);
				if (q === w.toLowerCase() || !/^[ء-ي]{5,}$/.test(q) || all.filter(h => h.indexOf(q) !== -1).length !== 1) return false;
				one = { p, s, w, q, lead: P0(s.x.split(' ')[0]), late: s.x.split(' ').indexOf(w) > 20 && s.x.split(' ')[0].length > 1 && P0(s.x.split(' ')[0]).length < q.length }; return one.late;
			}));
			expect(one && one.late, 'لا قسمَ في الفهرس يصلح شاهدًا لبحث النصّ [DSN-04]');
			let got = ask(one.q);
			expect(got.length === 1 && got[0].href === url(one.p, one.s), 'البحثُ عن «' + one.q + '» يقود إلى '
				+ JSON.stringify(got.map(a => a.href)) + ' لا إلى قسمها ' + url(one.p, one.s) + ' [DSN-04]');
			const bit = got[0] ? got[0].querySelector('span').textContent : '';
			expect(bit.indexOf(one.w) !== -1 && /^…/.test(bit) && bit.length < 220, 'المقتطفُ لا يري ما طابق في موضعه: «' + bit + '» وليس فيه «' + one.w + '» [DSN-04]');
			expect(got[0] && got[0].querySelector('b').textContent === one.s.h + one.p.title, 'نتيجةُ القسم بلا اسمه واسمِ صفحته [DSN-04]');
			// وكلمةٌ من عنوان الصفحة مع كلمةٍ من نصّ القسم، وكلمةٌ أقصرُ في أوّله لا تجرّ المقتطفَ إليها.
			got = ask(P0(one.p.title).split(' ')[0] + ' ' + one.q);
			expect(got.length && got[0].href === url(one.p, one.s), 'كلمةٌ من عنوان الصفحة وأخرى من نصّ قسمها لا تقودان إلى القسم [DSN-04]');
			got = ask(one.lead + ' ' + one.q);
			expect(got.length && got[0].querySelector('span').textContent.indexOf(one.w) !== -1, 'المقتطفُ حول «' + one.lead + '» لا حول الكلمة المقصودة «' + one.w + '» [DSN-04]');
			// عنوانُ كلّ صفحةٍ يقود إليها أوّلًا، وعنوانُ القسم قبل ما يذكره.
			const twice = [], unnamed = [];
			const lost = fx.index.filter(p => {
				const l = ask(P0(p.title));
				if (new Set(l.map(a => a.href)).size !== l.length) twice.push(p.title);
				if (l.length && l[0].querySelector('b').textContent !== p.title + p.section) unnamed.push(p.title);
				return !l.length || l[0].href !== url(p);
			}).map(p => p.title);
			expect(!twice.length, 'الصفحةُ مكرَّرةٌ في نتائج عنوانها: ' + JSON.stringify(twice) + ' [DSN-04]');
			expect(!unnamed.length, 'نتيجةُ الصفحة بلا اسمها واسمِ قسمها في الدليل: ' + JSON.stringify(unnamed) + ' [DSN-04]');
			expect(!lost.length, 'البحثُ بعنوان الصفحة لا يضعها أولى: ' + JSON.stringify(lost));
			const deep = parts.filter(({ s }) => s.id && all.filter(h => h.indexOf(P0(s.h)) !== -1).length > 1
				&& !fx.index.some(p => P0(p.title).indexOf(P0(s.h)) !== -1) && parts.filter(o => P0(o.s.h).indexOf(P0(s.h)) !== -1).length === 1);
			const under = deep.filter(({ p, s }) => ask(P0(s.h))[0].href !== url(p, s)).map(({ s }) => s.h);
			expect(deep.length > 0 && !under.length, 'البحثُ بعنوان القسم لا يضعه أوّلًا: ' + JSON.stringify(under) + ' من ' + deep.length + ' [DSN-04]');
			// وكلمةٌ شائعةٌ لا تملأ القائمةَ بأقسام صفحةٍ واحدة.
			const perPage = q => ask(q).reduce((o, a) => { const u = a.href.split('#')[0]; o[u] = (o[u] || 0) + 1; return o; }, {});
			let per = perPage(fx.search_query);
			expect(links().length === 12 && Object.keys(per).length >= 6, '«' + fx.search_query + '» تملأ القائمةَ بأقسام صفحاتٍ قليلة: ' + JSON.stringify(per) + ' [DSN-04]');
			const flood = [].concat(...fx.index.map(p => P0(p.title).split(' '))).filter(w => Math.max(...Object.values(perPage(w))) > 3);
			expect(!flood.length, 'أكثرُ من ثلاث نتائجَ من صفحةٍ واحدة: ' + JSON.stringify(flood) + ' [DSN-04]');
			// وبدائلُ المسرد تُبحَث ولا تُعرَض، والاختصارُ يُكتب متّصلًا ويُعزَل اتّجاهُه، ومعرّفُ الأمر يوجد.
			const shown = P0(fx.index.map(p => p.title + ' ' + p.parts.map(s => s.h + ' ' + s.x).join(' ')).join(' '));
			const alias = [].concat(...parts.map(({ s }) => (s.alt || '').split(' '))).find(w => /^[ء-ي]{5,}$/.test(P0(w)) && shown.indexOf(P0(w)) === -1);
			expect(alias && ask(alias).length > 0, 'بديلُ المسرد «' + alias + '» لا نتيجةَ له');
			// واسمُ الصفحة على شاشة المحرِّر يقود إليها قبل ما يذكره، وواوُ العطف لا تُضيع العنوان.
			for (const [q, to] of [['الاضافات', 'extensions/'], ['الامتدادات', 'extensions/'], ['تصحيح الأخطاء', 'debug/'], ['بحث واستبدال', 'search/']]) {
				got = ask(q);
				expect(got.length && got[0].href === url({ url: to }), '«' + q + '» تقود أوّلًا إلى ' + (got[0] || {}).href + ' لا إلى ' + to + ' [DSN-04]');
			}
			// وكلمتان كلٌّ منهما في قسمٍ من صفحةٍ واحدة: الصفحةُ لا «لا نتائج».
			const only = parts.map((o, i) => all[i].split(' ').find(w => /^[ء-ي]{5,}$/.test(w) && all.filter(h => h.indexOf(w) !== -1).length === 1));
			const a1 = parts.findIndex((o, i) => only[i] && parts.some((b, j) => j > i && b.p === o.p && only[j]));
			const b1 = parts.findIndex((o, j) => j > a1 && o.p === parts[a1].p && only[j]);
			got = ask(only[a1] + ' ' + only[b1]);
			expect(got.length === 1 && got[0].href === url(parts[a1].p), 'كلمتان في قسمين من صفحةٍ واحدةٍ لا تقودان إليها: «' + only[a1] + ' ' + only[b1] + '» [DSN-04]');
			// والاختصارُ التامُّ لا يطابق أطولَ منه، وبمسافاته كما يُعرَض، واختصارُ ماك يوجد.
			const chord = ask('Ctrl+S').map(a => a.href);
			const wrong = parts.filter(({ p, s }, i) => chord.indexOf(url(p, s)) !== -1 && !/ctrl\+s(?![a-z0-9])/.test(all[i])).map(({ s }) => s.h);
			expect(chord.length && !wrong.length, '‏`Ctrl+S` يطابق اختصارًا أطولَ في ' + JSON.stringify(wrong) + ' [DSN-04]');
			expect(['Ctrl + S', 'ctrl +s', 'ctrl+ s'].every(q => ask(q).map(a => a.href).join() === chord.join()), '‏`Ctrl + S` بمسافاته ليس `Ctrl+S` [DSN-04]');
			expect(ask('cmd+s').some(a => a.href.indexOf('keyboard/') !== -1), 'اختصارُ ماك لا يوجد بالبحث [DSN-04]');
			got = ask('code-workspace');
			expect(got.length && /\u2066\.code-workspace\u2069/.test(got.map(a => a.querySelector('span').textContent).join(' ')), 'نقطةُ `.code-workspace` في المقتطف تنتقل إلى آخره [DSN-04]');
			got = ask('formatonsave');
			expect(got.length && /واحدة: \u2066\{ "editor\.formatOnSave": true \}\u2069/.test(got.map(a => a.querySelector('span').textContent).join(' ')),
				'الشيفرةُ في المقتطف تنقلب أقواسُها أو تجرّ ترقيمَ الجملة: ' + JSON.stringify(got.map(a => a.querySelector('span').textContent)) + ' [DSN-04]');
			const bits = q => ask(q).map(a => a.querySelector('span').textContent).join('\n');
			expect(/\u2066\.محراب\/settings\.json\u2069/.test(bits('settings.json')) && /\u2066\.محراب\/tasks\.json\u2069،/.test(bits('tasks.json')),
				'مسارٌ فيه اسمٌ عربيٌّ ينشقّ في المقتطف: ' + bits('tasks.json') + ' [DSN-04]');
			expect(/\u2066Ctrl\+Space\u2069\. \u2066Tab\u2069/.test(bits('ctrl+space')), 'جملتان في المقتطف تُعزلان قطعةً واحدة، فتُقرأ الثانيةُ قبل الأولى: ' + bits('ctrl+space') + ' [DSN-04]');
			expect(/\u2066Ctrl\+,\u2069/.test(bits('ctrl+,')) && !/[^+]\+\u2069/.test(bits('ctrl+,')), 'مفتاحُ `Ctrl+,` يقع خارج العزل فيُقرأ مقلوبًا: ' + bits('ctrl+,') + ' [DSN-04]');
			// والمقتطفاتُ كلُّها: لا عزلَ يبدأ بفراغٍ أو ينتهي به، ولا بقوسٍ فُتح لما بعده.
			const torn = [].concat(...['ctrl', 'json', 'git', 'محراب'].map(q => ask(q).map(a => a.querySelector('span').textContent)))
				.filter(t => /\u2066\s|\s\u2069|\(\u2069/.test(t));
			expect(!torn.length, 'عزلُ الشيفرة في المقتطف يجرّ فراغَ الجملة أو قوسَها: ' + JSON.stringify(torn) + ' [DSN-04]');
			got = ask('ctrl+');
			expect(got.length && got.some(a => /\u2066Ctrl\+[^\s.،:]+\u2069/.test(a.querySelector('span').textContent)), 'الاختصارُ في المقتطف بلا عزل: يُقرأ مقلوبًا [DSN-04]');
			got = ask('workbench.action.quickopen');
			expect(got.length === 1 && got[0].href.indexOf('keyboard/#') !== -1, 'معرّفُ الأمر لا يوجد بالبحث [DSN-04]');
			input(P.sInput, ''); P.ask.close();
		}],
		['البحث: يغلق القائمةَ المفتوحة', async function () {
			const d = getDocument(), nav = d.querySelector('.site-nav'), btn = d.getElementById('nav-toggle');
			btn._fire('click', {});
			click(P.seek);
			expect(P.ask.open && !nav.classList.contains('open') && !d.documentElement.classList.contains('nav-open'),
				'نافذةُ البحث تُفتح والقائمةُ مفتوحةٌ تحتها [DSN-04]');
			P.ask.close();
		}],
		['«/» يركّز حقلَ الترشيح بأيّ لغةٍ للوحة، ولا يخطف ما معه معدِّل', async function () {
			const d = getDocument();
			// وهو وحدَه يعلن «/» فيها: زرُّ البحث لا يستقبله هنا، فلا يعلنه.
			expect(says(P.filter), 'حقلُ الترشيح يستقبل «/» في صفحة الاختصارات ولا يعلنه: ' + JSON.stringify(P.filter.attrs));
			expect(silent(P.seek), 'زرُّ البحث في صفحة الاختصارات يعلن «/» وهو لا يستقبله: ' + JSON.stringify(P.seek.attrs));
			const from = (k, mods) => { d._focus(d.body); const e = key(d.body, k, Object.assign({ code: 'Slash' }, mods || {})); return e; };
			ev = from('/');
			expect(ev.defaultPrevented && d.activeElement === P.filter, '«/» لا يركّز حقلَ الترشيح في صفحة الاختصارات');
			const nav = d.querySelector('.site-nav');
			d.getElementById('nav-toggle')._fire('click', {});
			const wasOpen = nav.classList.contains('open');
			from('/');
			expect(wasOpen && !nav.classList.contains('open') && d.activeElement === P.filter, '«/» يركّز حقلَ الترشيح والقائمةُ مفتوحةٌ فوقه [DSN-04]');
			ev = from('ظ');
			expect(ev.defaultPrevented && d.activeElement === P.filter,
				'«/» على لوحةٍ عربيّة (يكتب «ظ»، وموضعُه Slash) لا يركّز البحث — الاختصارُ ميّتٌ عند قارئ هذا التوثيق');
			for (const [k, mods, what] of [['ظ', { ctrlKey: true }, 'Ctrl'], ['؟', { shiftKey: true }, 'Shift'],
				['ظ', { altKey: true }, 'Alt'], ['ظ', { metaKey: true }, 'Meta']]) {
				ev = from(k, mods);
				expect(!ev.defaultPrevented && d.activeElement === d.body, 'موضعُ «/» مع ' + what + ' يُخطَف إلى البحث');
			}
			ev = from('ظ', { code: 'KeyA' });
			expect(!ev.defaultPrevented && d.activeElement === d.body, 'حرفٌ في غير موضع «/» يُخطَف إلى البحث');
			// «/» من موضعٍ آخر: ‏Shift+7 في QWERTZ والشماليّة، وShift+Period في AZERTY — يلتقطه `e.key`.
			for (const [code, what] of [['Digit7', 'QWERTZ'], ['Period', 'AZERTY']]) {
				ev = from('/', { code, shiftKey: true });
				expect(ev.defaultPrevented && d.activeElement === P.filter, '«/» في ' + what + ' (موضعُه ' + code + ') لا يركّز البحث');
			}
			// وموضعُ «/» في تخطيطٍ لاتينيٍّ آخر يكتب رمزًا لا يُخطف: «-» في QWERTZ و«!» في AZERTY.
			for (const k of ['-', '!']) {
				ev = from(k);
				expect(!ev.defaultPrevented && d.activeElement === d.body, '«' + k + '» في موضع «/» من تخطيطٍ لاتينيٍّ يُخطَف إلى البحث');
			}
			// «/» مع Ctrl أو Meta لا يُخطف، ومع AltGr (‏Ctrl+Alt على ويندوز) يُقبل؛ وAltGr على لينكس لا يُعلن Ctrl ولا Alt.
			for (const [mods, what] of [[{ ctrlKey: true }, 'Ctrl'], [{ metaKey: true }, 'Meta']]) {
				ev = from('/', mods);
				expect(!ev.defaultPrevented && d.activeElement === d.body, '«/» مع ' + what + ' يُخطَف إلى البحث');
			}
			ev = from('/', { ctrlKey: true, altKey: true, code: 'KeyQ' });
			expect(ev.defaultPrevented && d.activeElement === P.filter, '«/» بـAltGr (‏Ctrl+Alt) لا يركّز البحث');
			ev = from('ظ', { getModifierState: m => m === 'AltGraph' });
			expect(!ev.defaultPrevented && d.activeElement === d.body, 'موضعُ «/» مع AltGr على لينكس يُخطَف إلى البحث');
			// وما يُكتب فيه لا يُخطف منه.
			const sel = d.createElement('select');
			d.body.appendChild(sel);
			d._focus(sel);
			ev = key(sel, '/', { code: 'Slash' });
			expect(!ev.defaultPrevented && d.activeElement === sel, '«/» في قائمة اختيارٍ يُخطَف إلى البحث');
			const ed = d.createElement('div');
			ed.isContentEditable = true;
			d.body.appendChild(ed);
			d._focus(ed);
			ev = key(ed, '/', { code: 'Slash' });
			expect(!ev.defaultPrevented && d.activeElement === ed, '«/» في نصٍّ قابلٍ للتحرير يُخطَف إلى البحث');
			d._focus(d.body);
		}],
		['البحث: «لا نتائج» تدلّ على الدليل الآخر', async function () {
			click(P.seek);
			input(P.sInput, 'لاشيءيطابقهذاقطعا');
			const body = getDocument().body;
			const away = P.sResults.querySelectorAll('a.other-guide');
			const want = body.getAttribute('data-base') + '/' + body.getAttribute('data-other');
			expect(P.sStatus.textContent === 'لا نتائج' && P.sResults.querySelectorAll('.no-hits').length === 1 && away.length === 1 && away[0].href === want
				&& away[0].textContent.indexOf(body.getAttribute('data-other-name')) !== -1,
				'«لا نتائج» بلا رابطٍ إلى الدليل الآخر (' + want + ') — من بحث في الدليل الخطأ يقف عندها [DEV-01]');
			let left = 0;
			away[0].addEventListener('click', () => { left++; });
			ev = key(P.sInput, 'Enter');
			expect(!ev.defaultPrevented && !left && P.ask.open, 'Enter بلا نتائجَ ينقل الزائرَ إلى الدليل الآخر [DSN-04]');
			key(P.sInput, 'Escape', { isComposing: true });
			expect(P.ask.open, 'Escape الذي يُلغي حرفًا مركَّبًا يغلق النافذة [DSN-04]');
			input(P.sInput, ''); P.ask.close();
		}],
	];
	// سيناريو ينهار يُسمّى: «انهار الصندوق» وحدَها لا تقول أيَّها.
	for (const [name, run] of SCENARIOS) {
		try { await run(); } catch (e) { fails.push('انهار سيناريو «' + name + '»: ' + (e && e.stack || e) + ' [CAP-04]'); }
	}
	try { homeCases(fx, ctx, src, expect); } catch (e) {
		fails.push('انهار سيناريو «الصفحة الرئيسيّة»: ' + (e && e.stack || e) + ' [CAP-04]');
	}
	try { touchCases(fx, ctx, src, expect); } catch (e) {
		fails.push('انهار سيناريو «جهاز اللمس»: ' + (e && e.stack || e) + ' [CAP-04]');
	}
	try { themeCases(fx, ctx, src, expect); } catch (e) {
		fails.push('انهار سيناريو «زرّ السمة والقائمة»: ' + (e && e.stack || e) + ' [DSN-01]');
	}
	try { tocCases(fx, ctx, src, expect); } catch (e) {
		fails.push('انهار سيناريو «في هذه الصفحة»: ' + (e && e.stack || e) + ' [DSN-02]');
	}
	process.stdout.write(JSON.stringify({ ran, fails }));
}

// القسمُ المقروءُ يُعلَّم في عمود «في هذه الصفحة»، واحدٌ لا أكثر، وفي آخر الصفحة آخرُها.
function tocCases(fx, ctx, src, expect) {
	buildPage(Object.assign({}, fx, { tree: JSON.parse(JSON.stringify(fx.tree)) }));
	const d = getDocument(), links = d.querySelectorAll('.site-toc a'), scroll = [];
	const heads = links.map(a => d.getElementById(decodeURIComponent(a.getAttribute('href').slice(1))));
	expect(links.length > 2 && heads.every(Boolean), 'عمودُ «في هذه الصفحة» بلا أقسام [DSN-02]');
	let margin = '80px';
	const win = Object.assign({}, ctx.window, { scrollY: 0, addEventListener: (t, f) => { if (t === 'scroll') scroll.push(f); } });
	d.documentElement.scrollHeight = 5000;
	const at = y => { win.scrollY = y; heads.forEach((h, i) => { h.getBoundingClientRect = () => ({ top: 400 + i * 600 - y, bottom: 0 }); }); };
	at(0);
	vm.runInNewContext(src, Object.assign({}, ctx, { document: d, window: win, requestAnimationFrame: f => f(),
		getComputedStyle: el => Object.assign(ctx.getComputedStyle(el), { scrollMarginTop: margin }) }), { filename: 'docs.js' });
	const on = (want, when) => {
		const got = links.map((a, i) => (a.getAttribute('aria-current') ? i : -1)).filter(i => i >= 0);
		expect(got.length === 1 && got[0] === want, when + ': المعلَّمُ ' + JSON.stringify(got) + ' لا ' + want + ' [DSN-02]');
	};
	const go = y => { at(y); scroll.forEach(f => f({ type: 'scroll' })); };
	on(0, 'عند الفتح');
	go(1000); on(1, 'بعد بلوغ القسم الثاني');
	// ما يقف تحت شريطٍ لاصقٍ ثانٍ (هامشُه أكبر) يُعلَّم حيث يقف: القسمُ الثاني عند ‎145‎.
	go(855); on(0, 'والقسمُ الثاني عند ‎145‎ وهامشُه ‎80‎');
	margin = '145px'; go(855); on(1, 'والقسمُ الثاني عند ‎145‎ وهامشُه ‎145‎'); margin = '80px';
	go(4200); on(links.length - 1, 'في آخر الصفحة');
	// وما أخفاه الترشيحُ لا يُعلَّم، ولا يُنتظر تمريرٌ بعد الكتابة.
	const kept = heads.findIndex((h, i) => i > 1 && h.parentNode.classList.contains('kbd-section'));
	const box = d.getElementById('kbd-filter'), word = heads[kept].parentNode.querySelector('tbody tr').getAttribute('data-search');
	box.value = word; box._fire('input', {});
	const visible = heads.map((h, i) => (h.getClientRects().length ? i : -1)).filter(i => i >= 0);
	expect(visible.length < heads.length, 'الترشيحُ لم يُخفِ قسمًا [DSN-02]');
	on(visible[visible.length - 1], 'بعد الترشيح بلا تمرير');
	box.value = ''; box._fire('input', {}); on(heads.length - 1, 'بعد مسح الترشيح بلا تمرير');
	// وفي آخرها قسمان ظاهران: ما نُقر منهما لا الأخيرُ دائمًا، حتّى يخرج من الشاشة.
	const last = links.length - 1;
	heads[last - 1].getBoundingClientRect = () => ({ top: 80, bottom: 0 });
	links[last - 1]._fire('click', {}); on(last - 1, 'في آخر الصفحة بعد نقر ما قبل الأخير');
	go(4200); heads[last - 1].getBoundingClientRect = () => ({ top: -5, bottom: 0 });
	scroll.forEach(f => f({ type: 'scroll' })); on(last, 'في آخر الصفحة وما نُقر فوق الشاشة');
	go(0); on(0, 'بعد العودة إلى أوّلها');
	// واختصارُ المتن بلا منصّةٍ يبقى ظاهرًا: كان مبدِّلُ ويندوز وماك يخفيه فتنقص الجملة.
	const bare = d.querySelectorAll('.keys').filter(k => k.getAttribute('data-platform') === null);
	expect(bare.length > 0 && bare.every(k => !k.hidden), 'اختصارٌ في متن صفحة الاختصارات أخفاه مبدِّلُ المنصّة [DSN-02]');
	const shown = p => d.querySelectorAll('.keys').filter(k => k.getAttribute('data-platform') === p && !k.hidden).length;
	// اختصاراتُ ماك مخفيّةٌ في الصفحة من البناء، فلا يقيس المبدِّلَ إلّا ضغطُه.
	expect(shown('win') > 0 && shown('mac') === 0, 'اختصاراتُ ويندوز وماك معًا في الجدول [DSN-02]');
	d.querySelector('.seg button[data-platform="mac"]')._fire('click', {});
	expect(shown('mac') > 0 && shown('win') === 0, 'زرُّ macOS لا يبدّل اختصاراتِ الجدول [DSN-02]');
}

// زرّا السمة (الترويسةُ والدرج) اسمُهما **الوجهة**، ويتبعان النظامَ حتّى يختار الزائر، والاختيارُ يُحفظ
// ويصبغ شريطَ المتصفّح. ثمّ القائمةُ تُغلَق حين تتّسع النافذةُ فيختفي زرُّها.
function themeCases(fx, ctx, src, expect) {
	const TO_LIGHT = 'بدّل إلى الفاتح', TO_DARK = 'بدّل إلى الداكن';
	const run = light => {
		buildPage(Object.assign({}, fx, { tree: JSON.parse(JSON.stringify(fx.tree)) }));
		const d = getDocument(), system = { matches: light, addEventListener: (t, f) => { system.changed = f; } };
		const saved = [], resize = [];
		vm.runInNewContext(src, Object.assign({}, ctx, { document: d,
			localStorage: { getItem: () => null, setItem: (k, v) => saved.push(v) },
			window: Object.assign({}, ctx.window, {
				matchMedia: q => (q === '(prefers-color-scheme: light)' ? system : { matches: false }),
				addEventListener: (t, f) => { if (t === 'resize') resize.push(f); } }) }), { filename: 'docs.js' });
		const top = d.getElementById('theme-toggle'), inNav = d.querySelector('.nav-theme');
		const bars = () => d.querySelectorAll('meta[name="theme-color"]').map(m => m.getAttribute('content'));
		const named = (want, when) => {
			const got = [top && top.getAttribute('aria-label'), top && top.title, inNav && inNav.textContent];
			expect(got.every(n => n === want), 'زرّا السمة ' + when + ': ' + JSON.stringify(got) + ' لا «' + want + '» [DSN-01]');
		};
		return { d, system, saved, resize, top, inNav, bars, named };
	};
	const dark = run(false);
	dark.named(TO_LIGHT, 'والنظامُ داكن');
	const [lightBar, darkBar] = dark.bars();
	expect(lightBar && darkBar && lightBar !== darkBar, 'وسما `theme-color` ليسا اثنين مختلفين: ' + JSON.stringify(dark.bars()) + ' [DSN-01]');
	dark.system.matches = true;
	expect(!!dark.system.changed, 'لا مستمعَ لتبدّل سمة النظام: الأيقونةُ تتبدّل والاسمُ لا [DSN-01]');
	if (dark.system.changed) { dark.system.changed(); dark.named(TO_DARK, 'وقد بدّل النظامُ سمتَه'); }

	const p = run(true);
	p.named(TO_DARK, 'والنظامُ فاتح');
	if (!p.top || !p.inNav) return;
	const chose = (btn, mode, bar, next, where) => {
		btn._fire('click', {});
		p.named(next, 'بعد التبديل من ' + where);
		expect(p.d.documentElement.getAttribute('data-theme') === mode && p.saved[p.saved.length - 1] === mode,
			'التبديلُ من ' + where + ' لا يضع «' + mode + '» أو لا يحفظه: ' + JSON.stringify(p.saved) + ' [DSN-01]');
		expect(p.bars().every(c => c === bar), 'شريطُ المتصفّح بعد التبديل من ' + where + ' '
			+ JSON.stringify(p.bars()) + ' لا ' + bar + ' [DSN-01]');
	};
	chose(p.top, 'dark', darkBar, TO_LIGHT, 'الترويسة');
	chose(p.inNav, 'light', lightBar, TO_DARK, 'القائمة');

	const nav = p.d.querySelector('.site-nav'), btn = p.d.getElementById('nav-toggle');
	const isOpen = () => nav.classList.contains('open');
	btn.offsetWidth = 60;
	btn._fire('click', {});
	expect(isOpen(), 'زرُّ «القائمة» لا يفتح الدرج [DSN-01]');
	btn._fire('click', {});
	expect(!isOpen() && btn.getAttribute('aria-expanded') === 'false', 'زرُّ «القائمة» يفتحها ولا يُغلقها [DSN-01]');
	// والصفحةُ الحاليّةُ في آخر القائمة تُرى عند الفتح: أسفلُها عند ‎940‎ واللوحةُ ‎700‎.
	const here = nav.querySelector('a[aria-current="page"]');
	Object.assign(nav, { clientHeight: 700, scrollTop: 0 }); Object.assign(here, { offsetTop: 900, offsetHeight: 40 });
	btn._fire('click', {});
	expect(isOpen() && nav.scrollTop >= 240, 'الصفحةُ الحاليّةُ خارجَ ما يُرى من القائمة عند فتحها [DSN-01]');
	p.resize.forEach(f => f({ type: 'resize' }));
	expect(isOpen(), 'تغيُّرُ الحجم أغلق القائمةَ وزرُّها ظاهر: لوحةُ مفاتيح الهاتف تغيّر الحجم [DSN-01]');
	btn.offsetWidth = 0;
	p.resize.forEach(f => f({ type: 'resize' }));
	expect(!isOpen(), 'اتّسعت النافذةُ واختفى زرُّ «القائمة» وبقي الدرجُ مفتوحًا: المتنُ خاملٌ بلا ما يُغلقه [DSN-01]');
}

// ما يستقبل «/» يعلنه: مفتاحُه المرسومُ ظاهرٌ (في الزرّ، أو بجوار الحقل)، و`aria-keyshortcuts`. وما لا يستقبله: لا هذا ولا ذاك.
const keyOf = el => el && (el.querySelector('.search-key') || el.parentNode.querySelector('.search-key'));
const says = el => !!el && el.getAttribute('aria-keyshortcuts') === '/' && !!keyOf(el) && !keyOf(el).hidden;
const silent = el => !!el && el.getAttribute('aria-keyshortcuts') === null && !!keyOf(el) && keyOf(el).hidden === true;

// صفحةُ فهرس: الصفحةُ نفسُها بلا حقل الترشيح، ومعها زرُّ البحث الكبير كما في `/docs/`.
function homeTree(fx) {
	const tree = JSON.parse(JSON.stringify(fx.tree));
	(function strip(n) {
		if (typeof n === 'string') return;
		if (n[1].id === 'kbd-filter') delete n[1].id;
		if (n[0] === 'body') {
			n[2].push(['button', { class: 'seek seek-big', type: 'button', 'aria-keyshortcuts': '/' }, [
				['kbd', { class: 'search-key', 'aria-hidden': 'true' }, ['/']]]]);
		}
		n[2].forEach(strip);
	})(tree);
	return tree;
}

// الزرّان و«/» يفتحون النافذةَ نفسَها، وكلٌّ يستعيد بؤرتَه.
function homeCases(fx, ctx, src, expect) {
	buildPage(Object.assign({}, fx, { tree: homeTree(fx) }));
	const d = getDocument(), ask = d.getElementById('ask'), field = d.getElementById('site-search');
	const big = d.querySelector('.seek-big'), top = d.querySelector('.site-header .seek');
	vm.runInNewContext(src, Object.assign({}, ctx, { document: d }), { filename: 'docs.js' });
	expect(says(big) && says(top), 'في الفهرس زرُّ بحثٍ لا يعلن «/»: الكبيرُ ' + JSON.stringify(big && big.attrs)
		+ ' والترويسةُ ' + JSON.stringify(top && top.attrs));
	for (const [btn, name] of [[big, 'الكبير'], [top, 'الترويسة']]) {
		click(btn);
		expect(ask.open && d.activeElement === field, 'زرُّ البحث (' + name + ') في الفهرس لا يفتح النافذة [DSN-04]');
		key(field, 'Escape');
		expect(!ask.open && d.activeElement === btn, 'إغلاقُ البحث لا يعيد البؤرةَ إلى زرّه (' + name + ') [DSN-04]');
	}
	d._focus(d.body);
	const ev = key(d.body, '/', { code: 'Slash' });
	expect(ev.defaultPrevented && ask.open && d.activeElement === field, '«/» لا يفتح نافذةَ البحث في الفهرس');
	key(field, 'Escape');
	// ومن رابطٍ في القائمة المفتوحة: تُغلَق فتعود البؤرةُ إلى زرّها لا إلى رابطٍ اختفى.
	const nav = d.querySelector('.site-nav'), btn = d.getElementById('nav-toggle');
	btn._fire('click', {}); d._focus(nav.querySelector('a'));
	key(d.activeElement, '/', { code: 'Slash' });
	expect(ask.open && !nav.classList.contains('open'), '«/» والقائمةُ مفتوحةٌ لا يفتح البحثَ أو لا يغلقها [DSN-04]');
	key(field, 'Escape');
	expect(d.activeElement === btn, 'إغلاقُ البحث الذي فُتح من القائمة يعيد البؤرةَ إلى رابطٍ اختفى [DSN-04]');
}

// جهازٌ بلا مؤشّرٍ دقيق (هاتفٌ أو لوحيٌّ باللمس): لا مفتاحَ «/» يُضغط، فلا شيءَ يعلنه — لا في صفحة
// الاختصارات (زرُّ الترويسة وحقلُ الترشيح) ولا في الفهرس (الزرّان).
function touchCases(fx, ctx, src, expect) {
	const touch = Object.assign({}, ctx, { window: Object.assign({}, ctx.window, { matchMedia: () => ({ matches: false }) }) });
	for (const [tree, where, sel] of [[JSON.parse(JSON.stringify(fx.tree)), 'صفحة الاختصارات', '#kbd-filter'],
		[homeTree(fx), 'الفهرس', '.seek-big']]) {
		buildPage(Object.assign({}, fx, { tree }));
		const d = getDocument();
		vm.runInNewContext(src, Object.assign({}, touch, { document: d }), { filename: 'docs.js' });
		const fields = [d.querySelector('.site-header .seek'), d.querySelector(sel)];
		expect(fields.every(silent), 'على جهاز لمسٍ في ' + where + ' ما يعلن «/» ولا مفتاحَ يضغطه: '
			+ JSON.stringify(fields.map(f => f && f.attrs)));
	}
}
main().catch(e => { process.stdout.write(JSON.stringify({ ran: 0, fails: ['انهار الصندوق: ' + (e && e.stack || e) + ' [CAP-04]'] })); });
