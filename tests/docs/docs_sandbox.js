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
const { setTimeout_, clearTimeout_, fireTimers, pendingTimers, buildPage, getDocument, key, input }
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
		['البحث: الأسهمُ تسير، وEscape يطوي ولا يمسح', async function () {
			P.sInput.focus();
			input(P.sInput, fx.search_query);
			await new Promise(r => setImmediate(r));
			await new Promise(r => setImmediate(r));
			const links = P.sResults.querySelectorAll('a');
			const want = getDocument().body.getAttribute('data-base') + '/' + fx.index_attr;
			expect(fetched.length === 1 && fetched[0] === want,
				'البحثُ لا يجلب الفهرسَ الذي يسمّيه `data-index` — جلب ' + JSON.stringify(fetched) + ' والمنتظَر ' + want + ' [DEV-01]');
			expect(!P.sResults.hidden && links.length >= 2, 'البحثُ عن «' + fx.search_query + '» لا يعرض نتيجتين على الأقلّ (' + links.length + ')');
			if (links.length >= 2) {
				ev = key(P.sInput, 'ArrowDown');
				expect(ev.defaultPrevented && getDocument().activeElement === links[0], '↓ من الحقل لا يركّز أوّلَ نتيجة');
				key(links[0], 'ArrowDown');
				expect(getDocument().activeElement === links[1], '↓ بين النتائج لا يسير إلى الثانية');
				key(links[1], 'ArrowUp');
				expect(getDocument().activeElement === links[0], '↑ بين النتائج لا يعود إلى الأولى');
				key(links[0], 'ArrowUp');
				expect(getDocument().activeElement === P.sInput, '↑ من أوّل نتيجةٍ لا يعود إلى الحقل');
				// ‏Escape والبؤرةُ على نتيجة: تُطوى القائمةُ وتعود البؤرةُ إلى الحقل لا إلى body
				key(P.sInput, 'ArrowDown');
				ev = key(links[0], 'Escape');
				expect(ev.defaultPrevented && P.sResults.hidden && getDocument().activeElement === P.sInput,
					'Escape على نتيجةٍ مركَّزة لا يطوي القائمةَ أو لا يعيد البؤرةَ إلى الحقل');
				input(P.sInput, fx.search_query);
				ev = key(P.sInput, 'Escape');
				expect(ev.defaultPrevented && P.sResults.hidden && P.sInput.value === fx.search_query,
					'Escape والنتائجُ ظاهرةٌ لا يمنع الحركةَ الأصليّة (مسحَ السؤال) أو لا يطوي القائمة');
				ev = key(P.sInput, 'Escape');
				expect(!ev.defaultPrevented, 'Escape الثانية والقائمةُ مطويّةٌ تُمنَع — الحقلُ لا يُمسَح كما اعتاد الزائر');
			}
		}],
		['«/» يركّز حقلَ الترشيح بأيّ لغةٍ للوحة، ولا يخطف ما معه معدِّل', async function () {
			const d = getDocument();
			// وهو وحدَه يعلن «/» فيها: حقلُ الترويسة لا يستقبله هنا، فلا يعلنه.
			expect(says(P.filter), 'حقلُ الترشيح يستقبل «/» في صفحة الاختصارات ولا يعلنه: ' + JSON.stringify(P.filter.attrs));
			expect(silent(d.getElementById('site-search')), 'حقلُ الترويسة في صفحة الاختصارات يعلن «/» وهو لا يستقبله: '
				+ JSON.stringify(d.getElementById('site-search') && d.getElementById('site-search').attrs));
			const from = (k, mods) => { d._focus(d.body); const e = key(d.body, k, Object.assign({ code: 'Slash' }, mods || {})); return e; };
			ev = from('/');
			expect(ev.defaultPrevented && d.activeElement === P.filter, '«/» لا يركّز حقلَ الترشيح في صفحة الاختصارات');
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
			input(P.sInput, 'لاشيءيطابقهذاقطعا');
			await new Promise(r => setImmediate(r));
			const body = getDocument().body;
			const away = P.sResults.querySelectorAll('a.other-guide');
			const want = body.getAttribute('data-base') + '/' + body.getAttribute('data-other');
			expect(!P.sResults.hidden && away.length === 1 && (away[0].href || away[0].getAttribute('href')) === want,
				'«لا نتائج» بلا رابطٍ إلى الدليل الآخر (' + want + ') — من بحث في الدليل الخطأ يقف عندها [DEV-01]');
			input(P.sInput, '');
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
	try { narrowCases(fx, ctx, src, expect); } catch (e) {
		fails.push('انهار سيناريو «الشاشة الضيّقة»: ' + (e && e.stack || e) + ' [AND-08]');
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

// حقلٌ يعلن «/»: مفتاحُه المرسومُ ظاهرٌ بجواره، و`aria-keyshortcuts`. وحقلٌ لا يعلنه: لا هذا ولا ذاك.
const keyOf = el => el && el.parentNode ? el.parentNode.querySelector('.search-key') : null;
const says = el => !!el && el.getAttribute('aria-keyshortcuts') === '/' && !!keyOf(el) && !keyOf(el).hidden;
const silent = el => !!el && el.getAttribute('aria-keyshortcuts') === null && !!keyOf(el) && keyOf(el).hidden === true;

// صفحةٌ رئيسيّة: الصفحةُ نفسُها بلا حقل الترشيح، ومعها صندوقُ `.home-search` كما في `/docs/`.
function homeTree(fx) {
	const tree = JSON.parse(JSON.stringify(fx.tree));
	(function strip(n) {
		if (typeof n === 'string') return;
		if (n[1].id === 'kbd-filter') delete n[1].id;
		if (n[0] === 'body') {
			n[2].push(['div', { class: 'home-search search-box' }, [['input', { class: 'search-input', type: 'search',
				placeholder: 'ابحث في التوثيق…', 'aria-keyshortcuts': '/' }, []],
				['kbd', { class: 'search-key', 'aria-hidden': 'true' }, ['/']],
				['div', { class: 'search-results', hidden: '' }, []], ['div', { class: 'search-status' }, []]]]);
		}
		n[2].forEach(strip);
	})(tree);
	return tree;
}

// «/» يركّز الصندوقَ الكبير ما دام في الشاشة، وحقلَ الترويسة إن مُرِّر عنه.
function homeCases(fx, ctx, src, expect) {
	buildPage(Object.assign({}, fx, { tree: homeTree(fx) }));
	const d = getDocument();
	const home = d.querySelector('.home-search .search-input');
	const header = d.getElementById('site-search');
	const bar = d.querySelector('.site-header');
	vm.runInNewContext(src, Object.assign({}, ctx, { document: d }), { filename: 'docs.js' });
	// وكلاهما يعلن «/»: كلٌّ يستقبله بحسب موضع التمرير.
	expect(says(home) && says(header), 'في الصفحة الرئيسيّة حقلٌ يستقبل «/» ولا يعلنه: الصندوقُ '
		+ JSON.stringify(home && home.attrs) + ' والترويسةُ ' + JSON.stringify(header && header.attrs));
	// المنظارُ ‎800‎ (‏`innerHeight` في الصندوق)، والترويسةُ اللاصقةُ إلى ‎65‎.
	if (bar) { bar.getBoundingClientRect = () => ({ top: 0, bottom: 65 }); }
	const at = (rect, want, msg) => {
		home.getBoundingClientRect = () => rect;
		d._focus(d.body);
		key(d.body, '/', { code: 'Slash' });
		expect(d.activeElement === want, msg);
	};
	at({ top: 200, bottom: 250 }, home, '«/» في الصفحة الرئيسيّة لا يركّز صندوقَها الكبيرَ وهو أمام العين');
	at({ top: -80, bottom: -20 }, header, '«/» وقد مُرِّر عن صندوق الصفحة الرئيسيّة لا يركّز حقلَ الترويسة');
	at({ top: 30, bottom: 80 }, header, '«/» والصندوقُ تحت الترويسة اللاصقة يركّزه مغطًّى لا حقلَ الترويسة');
	at({ top: 820, bottom: 870 }, header, '«/» والصندوقُ تحت أسفل الشاشة يركّزه فتقفز الصفحة، لا حقلَ الترويسة');
	at({ top: 780, bottom: 830 }, header, '«/» والصندوقُ نصفُه تحت أسفل الشاشة يركّزه، لا حقلَ الترويسة');
}

// جهازٌ بلا مؤشّرٍ دقيق (هاتفٌ أو لوحيٌّ باللمس): لا مفتاحَ «/» يُضغط، فلا حقلَ يعلنه — في صفحة
// الاختصارات (الترويسةُ وحقلُ الترشيح) ولا في الصفحة الرئيسيّة (الترويسةُ والصندوق).
function touchCases(fx, ctx, src, expect) {
	const touch = Object.assign({}, ctx, { window: Object.assign({}, ctx.window, { matchMedia: () => ({ matches: false }) }) });
	for (const [tree, where, sel] of [[JSON.parse(JSON.stringify(fx.tree)), 'صفحة الاختصارات', '#kbd-filter'],
		[homeTree(fx), 'الصفحة الرئيسيّة', '.home-search .search-input']]) {
		buildPage(Object.assign({}, fx, { tree }));
		const d = getDocument();
		vm.runInNewContext(src, Object.assign({}, touch, { document: d }), { filename: 'docs.js' });
		const fields = [d.getElementById('site-search'), d.querySelector(sel)];
		expect(fields.every(silent), 'على جهاز لمسٍ في ' + where + ' حقلٌ يعلن «/» ولا مفتاحَ يضغطه: '
			+ JSON.stringify(fields.map(f => f && f.attrs)));
	}
}
// حقلُ ترويسةٍ ضيّق: لا يتّسع للتلميح الكامل فيأخذ القصير، ويعود الكاملُ إن اتّسع (تغيُّرُ الحجم).
// القلمُ يقيس ‎7px‎ للحرف بخطّ الحقل (‏‎1px‎ بغيره: قلمٌ لم يُعطَ الخطَّ يرى كلَّ تلميحٍ متّسعًا)، والحقلُ
// بفسحتَي ‎12px‎ وهامشِ ‎2px‎؛ فالكاملُ يتّسع له حقلٌ لا يقلّ عن طوله ‎×7+26‎. ومركَّزًا لا يتبدّل تلميحُه.
function narrowCases(fx, ctx, src, expect) {
	const resize = [];
	const env = Object.assign({}, ctx, {
		getComputedStyle: el => Object.assign(ctx.getComputedStyle(el), { paddingLeft: '12px', paddingRight: '12px',
			fontStyle: 'normal', fontWeight: '400', fontSize: '15px', fontFamily: 'Plex' }),
		window: Object.assign({}, ctx.window, { addEventListener: (t, f) => { if (t === 'resize') resize.push(f); } }),
	});
	const run = width => {
		buildPage(Object.assign({}, fx, { tree: JSON.parse(JSON.stringify(fx.tree)) }));
		const d = getDocument();
		const mk = d.createElement.bind(d);
		d.createElement = t => (t === 'canvas'
			? { getContext: () => { const pen = { font: '', measureText: x => ({ width: (/Plex/.test(pen.font) ? 7 : 1) * x.length }) };
				return pen; } } : mk(t));
		const header = d.getElementById('site-search');
		header.clientWidth = width;
		resize.length = 0;
		vm.runInNewContext(src, Object.assign({}, env, { document: d }), { filename: 'docs.js' });
		return header;
	};
	// التلميحان كما كتبهما المولِّد، قبل أن يمسّهما `docs.js`.
	buildPage(Object.assign({}, fx, { tree: JSON.parse(JSON.stringify(fx.tree)) }));
	const page = getDocument().getElementById('site-search');
	const full = page && page.getAttribute('placeholder');
	const short = page && page.getAttribute('data-placeholder-short');
	expect(full && short && short.length < full.length, 'حقلُ الترويسة بلا تلميحٍ قصيرٍ أقصرَ من الكامل: '
		+ JSON.stringify(page && page.attrs) + ' [AND-08]');
	if (!(full && short && short.length < full.length)) return;
	const probe = run(1000);
	expect(probe.getAttribute('placeholder') === full, 'حقلٌ يتّسع للتلميح الكامل قُصِّر تلميحُه: '
		+ JSON.stringify(probe.getAttribute('placeholder')) + ' [AND-08]');
	const tight = run(7 * full.length + 26 - 1);
	expect(tight.getAttribute('placeholder') === short, 'حقلُ الترويسة لا يتّسع للتلميح الكامل ويبقى به فيُقصّ وسطَ كلمة: '
		+ JSON.stringify(tight.getAttribute('placeholder')) + ' [AND-08]');
	// مركَّزًا يبقى ما قِيس وإن اتّسع (فسحةُ المفتاح تختفي بالتركيز)، ويُعاد القياسُ حين يفقده.
	tight.clientWidth = 7 * full.length + 26;
	const d = getDocument();
	d._focus(tight);
	resize.forEach(f => f({ type: 'resize' }));
	expect(tight.getAttribute('placeholder') === short, 'تلميحُ الترويسة يتبدّل والحقلُ مركَّز: '
		+ JSON.stringify(tight.getAttribute('placeholder')) + ' [AND-08]');
	d._focus(d.body);
	(tight._ls.blur || []).forEach(f => f({ type: 'blur' }));
	expect(tight.getAttribute('placeholder') === full, 'فقد الحقلُ التركيزَ وقد اتّسع ولم يعد تلميحُ الترويسة الكامل: '
		+ JSON.stringify(tight.getAttribute('placeholder')) + ' [AND-08]');
	// وتغيُّرُ الحجم وحدَه (لا تركيزَ ولا فقدَه) يُعيد القياس.
	tight.clientWidth = 7 * full.length + 26 - 1;
	resize.forEach(f => f({ type: 'resize' }));
	expect(tight.getAttribute('placeholder') === short, 'ضاق الحقلُ ولم يقصر تلميحُ الترويسة: '
		+ JSON.stringify(tight.getAttribute('placeholder')) + ' [AND-08]');
	const hidden = run(0);
	expect(hidden.getAttribute('placeholder') === full, 'حقلٌ مخفيٌّ (عرضُه ‎0‎) قُصِّر تلميحُه: '
		+ JSON.stringify(hidden.getAttribute('placeholder')) + ' [AND-08]');
}
main().catch(e => { process.stdout.write(JSON.stringify({ ran: 0, fails: ['انهار الصندوق: ' + (e && e.stack || e) + ' [CAP-04]'] })); });
