/* محراب — توثيق. سلوكُ الصفحة: سمة، درج، بحث، اختصارات.
   بلا اعتماديّات: المضيفُ يخدم ملفًّا ساكنًا، فلا مسوّغَ لحزمة. */
(function () {
	'use strict';

	/* ── السمة: الداكن افتراضًا، والاختيارُ يُحفَظ ── */
	var root = document.documentElement;
	try {
		var saved = localStorage.getItem('mihrab-docs-theme');
		if (saved) { root.setAttribute('data-theme', saved); }
	} catch (e) { /* تخزينٌ محجوب — نبقى على الافتراضيّ */ }

	/* ── ‏`theme-color` يتبع **الاختيار الصريح** لا نظامَ التشغيل وحدَه ──
	   القالبُ يكتب وسيطَين مشروطَين بـ`prefers-color-scheme`، والمتصفّحُ يأخذ
	   **أوّلَ** ما يطابق. فمن نظامُه داكنٌ ثمّ اختار الفاتحَ يرى صفحةً فاتحةً
	   تحت شريطِ متصفّحٍ داكن — والشريطُ على الجوّال ثلثُ ما فوق الطيّة. فحين
	   يوجد اختيارٌ صريح نكتبه في الوسيطَين معًا: أيُّهما طابق أعطى اللونَ
	   نفسَه. وحين لا اختيار، لا نلمس شيئًا فيعود القرارُ للنظام كما يجب. */
	var THEME_BAR = { dark: '#0F1F23', light: '#F3F7F5' };
	function paintBrowserBar(mode) {
		var metas = document.querySelectorAll('meta[name="theme-color"]');
		if (!metas.length || !THEME_BAR[mode]) { return; }
		Array.prototype.forEach.call(metas, function (m) {
			m.setAttribute('content', THEME_BAR[mode]);
		});
	}
	if (root.getAttribute('data-theme')) { paintBrowserBar(root.getAttribute('data-theme')); }

	/* ── ارتفاعُ الترويسة يُقاس لا يُكتَب ──
	   ‏`.kbd-toolbar` لاصقٌ تحت الترويسة، والمراسي تحتاج هامشَ تمريرٍ بقدرها.
	   وكان `62px` مكتوبًا في CSS يدويًّا وارتفاعُها محسوبٌ من محتواها: أيُّ
	   تغييرٍ في الحشو أو حجم الخطّ يزحزحه صامتًا ويبقى الرقم. وهو
	   ‎68‎ بالفأرة و‎72‎ باللمس (قِيس في [DSN-01]).
	   فتُكتَب القيمةُ
	   المقيسةُ في `--header-h`، ويُعاد القياسُ كلَّما تغيّر مقاسُ الترويسة.
	   والرقمُ في CSS احتياطُ من عطّل السكربت. وصفرٌ (طباعة، ترويسةٌ مخفيّة)
	   لا يُكتَب.
	   ⚠️ **وشريطُ الاختصارات يُقاس معها.** `.kbd-toolbar` لاصقٌ تحت الترويسة،
	   والمراسي في صفحة الاختصارات تحتاج هامشَ الاثنين لا الترويسةِ وحدَها: كانت
	   العناوينُ تهبط **خلف الشريط بـ‎53‎ بكسلًا** (قِيس: ‎h2.top 77‎ والشريطُ
	   ينتهي عند ‎130‎). وارتفاعُه يتغيّر مع العرض (كان يلتفّ صفَّين على ‎360‎: ‎112‎،
	   وثلاثةً قبل إخفاء زرّ الطباعة: ‎156‎ — قبل أن يصير الحقلُ وحدَه لاصقًا هناك)
	   — رقمٌ لا يصحّ كتابتُه في CSS
	   مرّةً واحدة. وتحت ‎560px‎ الشريطُ `display: contents` وحقلُ الترشيح وحدَه
	   لاصق — فيُقاس هو (أدناه). */
	var header = document.querySelector('.site-header');
	var toolbar = document.querySelector('.kbd-toolbar');
	function measureHeader() {
		if (header && header.offsetHeight > 0) {
			root.style.setProperty('--header-h', header.offsetHeight + 'px');
		}
		if (toolbar) {
			/* ما يلتصق هو ما يُقاس: الشريطُ كلُّه فوق ‎560px‎، وحقلُ الترشيح `.grow`
			   وحدَه تحتها (الشريطُ `display: contents` هناك فلا صندوقَ له أصلًا،
			   و`offsetHeight` له صفر). وغيرُ اللاصق لا يغطّي شيئًا فهامشُه صفر —
			   وإلّا هبطت المرساةُ تحت العنوان بفراغٍ بقدر شريطٍ ليس فوقها. */
			/* ⚠️ **و`position` المحسوبُ للشريط يبقى `sticky` وهو `contents`** — فمن
			   اختبر `position` وحدَه اختار الشريطَ وكتب صفرًا (قِيس على ‎360‎ و‎320‎:
			   `--toolbar-h: 0` والمرساةُ تهبط عند ‎81‎ **خلف حقلٍ ينتهي عند ‎134‎**،
			   أي ‎53‎ بكسلًا محجوبةً — العطبُ عينُه الذي قِيس على ‎1280‎، عاد على
			   الجوّال). فاللاصقُ هو ما له صندوقٌ **و**يلتصق. */
			var grow = toolbar.querySelector('.grow');
			var tbCS = getComputedStyle(toolbar);
			var stickyEl = tbCS.position === 'sticky' && tbCS.display !== 'contents' ? toolbar
				: (grow && getComputedStyle(grow).position === 'sticky' ? grow : null);
			root.style.setProperty('--toolbar-h', (stickyEl ? stickyEl.offsetHeight : 0) + 'px');
		}
	}
	measureHeader();
	if (typeof ResizeObserver === 'function') {
		var ro = new ResizeObserver(measureHeader);
		if (header) { ro.observe(header); }
		if (toolbar) { ro.observe(toolbar); var g0 = toolbar.querySelector('.grow'); if (g0) { ro.observe(g0); } }
	} else {
		window.addEventListener('resize', measureHeader);
	}

	/* ── التمريرُ الناعم بعد التحميل لا قبله ──
	   ‏`html.loaded` تُفعّل `scroll-behavior: smooth` في CSS. تُكتَب بعد `load`
	   وإطارين: المتصفّح يعيد تطبيقَ مرساة الدخول حتّى `load` (خطوطٌ تُبدَّل وصورٌ
	   تُقاس)، فصنفٌ أبكرُ يجعل إعادةَ التطبيق تلك تمريرةً حيّة. وقبله: `html:focus-within`
	   قِيست فاشلةً — انظر تعليلَها في CSS.
	   ⚠️ **و`document.fonts.ready` قبل الإطارين.** الخطُّ المتأخّر (‏`swap`) يغيّر
	   الأطوالَ فيعيد المتصفّحُ تطبيقَ المرساة **بعد `load`**: قِيس بخطٍّ مؤخَّرٍ ‎6s‎ على
	   ‎360‎ (الجولة الحاديةَ عشرة): `load` عند ‎6164ms‎، وإعادةُ التطبيق ‎5280→5077‎ عند
	   ‎6192‎، والصنفُ عند ‎6197‎ — **خمسُ ملّي ثوانٍ** بين قفزةٍ صامتةٍ وتمريرةٍ حيّةٍ
	   بطول ‎203‎ بكسل، ومهمّةٌ واحدةٌ طويلةٌ على هاتفٍ بطيءٍ تقلب الترتيب. فالوعدُ
	   ينتظر تطبيقَ الخطّ لا تنزيلَه، والإطاران بعده يبقيان للصور. ومن لا `fonts`
	   عنده يمضي فورًا. */
	function markLoaded() {
		var fontsReady = (document.fonts && document.fonts.ready) ? document.fonts.ready : Promise.resolve();
		fontsReady.then(function () {
			requestAnimationFrame(function () { requestAnimationFrame(function () { root.classList.add('loaded'); }); });
		});
	}
	if (document.readyState === 'complete') { markLoaded(); } else { window.addEventListener('load', markLoaded); }

	/* زرُّ السمة في الترويسة أيقونة، وفي الدرج على الهاتف نصّ. واسمُ كليهما **الوجهة** لا الحالة. */
	var themeBtns = [];
	var lightSystem = window.matchMedia('(prefers-color-scheme: light)');
	function isDark() {
		return root.getAttribute('data-theme')
			? root.getAttribute('data-theme') === 'dark'
			: !lightSystem.matches;
	}
	function nameTheme() {
		var label = isDark() ? 'بدّل إلى الفاتح' : 'بدّل إلى الداكن';
		themeBtns.forEach(function (b) {
			if (b.id === 'theme-toggle') { b.setAttribute('aria-label', label); b.title = label; } else { b.textContent = label; }
		});
	}
	function addThemeBtn(btn) {
		themeBtns.push(btn);
		btn.addEventListener('click', function () {
			var next = isDark() ? 'light' : 'dark';
			root.setAttribute('data-theme', next);
			try { localStorage.setItem('mihrab-docs-theme', next); } catch (e) {}
			nameTheme();
			paintBrowserBar(next);
		});
		nameTheme();
	}
	var themeBtn = document.getElementById('theme-toggle');
	if (themeBtn) { addThemeBtn(themeBtn); }
	/* نظامٌ يبدّل سمتَه والصفحةُ مفتوحة: CSS يبدّل الأيقونةَ وحدَه، فيُتبعها الاسم. */
	if (lightSystem.addEventListener) { lightSystem.addEventListener('change', nameTheme); }

	/* ── درجُ التنقّل على الجوال ── */
	var nav = document.querySelector('.site-nav');
	var navBtn = document.getElementById('nav-toggle');
	var scrim = document.querySelector('.nav-scrim');
	/* القائمةُ لوحةٌ تحت الترويسة، فالزرُّ الذي يفتحها ظاهرٌ يُغلقها. و`html.nav-open` يقفل الصفحةَ خلفها مع CSS:
	   كانت تمرّ تحتها بالإصبع (‏285–412 بكسلًا) فيفقد الزائرُ موضعَه عند الإغلاق. */
	if (nav && navBtn) {
		var navTheme = document.createElement('button');
		navTheme.type = 'button';
		navTheme.className = 'icon-btn nav-theme';
		var menuSite = nav.querySelector('.menu-site');
		nav.insertBefore(navTheme, menuSite ? menuSite.nextSibling : nav.firstChild);
		addThemeBtn(navTheme);
	}
	/* ⚠️ **وما خلف الدرج خاملٌ (`inert`) ما دام مفتوحًا.** قِيس (الجولة ‎14‎، ‎360‎
	   و‎412‎ و‎768‎ بلوحة مفاتيح): بعد آخرِ رابطٍ في الدرج يمضي Tab إلى «محرابِ المتصفّح»
	   و«انسخ» خلف الحاجب — والجذرُ مقفولُ التمرير فلا تتبع الصفحةُ البؤرةَ: بؤرةٌ
	   لا تُرى. الحاجبُ خارج القائمة فيبقى قابلًا للنقر. */
	function setInert(on) {
		Array.prototype.forEach.call(
			document.querySelectorAll('.site-footer, .layout > :not(.site-nav), .drawer ~ main'),
			function (el) { el.inert = on; });
	}
	function closeNav() {
		if (!nav) { return; }
		nav.classList.remove('open');
		document.documentElement.classList.remove('nav-open');
		setInert(false);
		if (scrim) { scrim.hidden = true; }
		if (navBtn) { navBtn.setAttribute('aria-expanded', 'false'); }
		/* البؤرةُ تعود إلى الزرّ الذي فتح القائمة: على رابطٍ فيها بعد أن اختفت، تمضي التبويبةُ
		   التالية في قائمةٍ لا يراها أحد. */
		if (navBtn && nav.contains(document.activeElement)) { navBtn.focus(); }
	}
	if (navBtn && nav) {
		navBtn.addEventListener('click', function () {
			var open = nav.classList.toggle('open');
			document.documentElement.classList.toggle('nav-open', open);
			if (scrim) { scrim.hidden = !open; }
			navBtn.setAttribute('aria-expanded', String(open));
			setInert(open);
			/* والصفحةُ الحاليّةُ تُرى عند الفتح وإن كانت في آخر القائمة، والبؤرةُ تبقى على الزرّ. */
			var here = open && nav.querySelector('a[aria-current="page"]');
			if (here) { nav.scrollTop = Math.max(0, here.offsetTop + 2 * here.offsetHeight - nav.clientHeight); }
		});
	}
	if (scrim) { scrim.addEventListener('click', closeNav); }
	/* لوحيٌّ أُدير والدرجُ مفتوح: زرُّ «القائمة» يختفي فوق ‎900‎، والمتنُ يبقى خاملًا بلا ما يُغلقه. */
	window.addEventListener('resize', function () {
		if (nav && navBtn && nav.classList.contains('open') && !navBtn.offsetWidth) { closeNav(); }
	});
	document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { closeNav(); } });

	/* ── القسمُ المقروء في «في هذه الصفحة» ──
	   آخرُ عنوانٍ بلغ موضعَ وقوفه، وهو `scroll-margin-top` العنوان نفسِه: عناوينُ صفحة الاختصارات تقف تحت
	   شريطٍ لاصقٍ ثانٍ، وخطٌّ ثابتٌ من الترويسة كان يعلّم فيها القسمَ السابق لما نُقر. وما أخفاه الترشيحُ لا يُعلَّم.
	   وفي آخر الصفحة يُؤخذ الأخير، فقسمٌ قصيرٌ هناك لا يبلغ موضعَه أبدًا؛ إلّا أن يُنقر غيرُه وهو ظاهر. */
	var marks = [], picked = null;
	Array.prototype.forEach.call(document.querySelectorAll('.site-toc a'), function (a) {
		var to = document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
		if (!to) { return; }
		var mark = { a: a, to: to };
		marks.push(mark);
		a.addEventListener('click', function () { picked = mark; markToc(); });
	});
	function markToc() {
		var shown = marks.filter(function (m) { return m.to.getClientRects().length; });
		var end = window.innerHeight + window.scrollY >= root.scrollHeight - 2 && window.scrollY > 0;
		var on = end ? shown[shown.length - 1] : shown[0];
		if (end && shown.indexOf(picked) !== -1 && picked.to.getBoundingClientRect().top >= 0) { on = picked; }
		if (!end) {
			shown.forEach(function (m) {
				if (m.to.getBoundingClientRect().top <= parseFloat(getComputedStyle(m.to).scrollMarginTop) + 28) { on = m; }
			});
		}
		marks.forEach(function (m) {
			if (m === on) { m.a.setAttribute('aria-current', 'true'); } else { m.a.removeAttribute('aria-current'); }
		});
	}
	if (marks.length) {
		var tocWait = false;
		window.addEventListener('scroll', function () {
			if (tocWait) { return; }
			tocWait = true;
			requestAnimationFrame(function () { tocWait = false; markToc(); });
		}, { passive: true });
		window.addEventListener('resize', markToc);
		markToc();
	}

	/* ── زرّ النسخ في كتل الكود ── */
	Array.prototype.forEach.call(document.querySelectorAll('pre'), function (pre) {
		var btn = document.createElement('button');
		btn.className = 'copy-btn';
		btn.type = 'button';
		btn.textContent = 'انسخ';
		btn.addEventListener('click', function () {
			var code = pre.querySelector('code');
			navigator.clipboard.writeText(code ? code.textContent : pre.textContent).then(function () {
				btn.textContent = 'نُسخ';
				setTimeout(function () { btn.textContent = 'انسخ'; }, 1400);
			});
		});
		pre.appendChild(btn);
	});

	/* ── البحث: نافذةٌ واحدة، وفهرسٌ ساكنٌ يُحمَّل عند أوّل فتحٍ لا شبكةَ بعده ──
	   [DSN-04] كان في الترويسة حقلٌ وفي الفهرسين حقلٌ ثانٍ بقائمتين منسدلتين، ولا بحثَ تحت ‎560px‎ البتّة.
	   فصار الحقلُ واحدًا في `<dialog id="ask">` (يكتبه `ask_html` في `sitegen/templates.py`)، وكلُّ `.seek`
	   في الصفحة زرٌّ يفتحه: الترويسةُ على كلّ عرضٍ، والفهرسان، و«/». */
	var ask = document.getElementById('ask');
	var index = null;
	var indexPending = false;

	function base() { return document.body.getAttribute('data-base') || '.'; }

	/* ‏«نتيجة/نتيجتان/نتائج» — الإفرادُ والتثنيةُ والجمعُ في العربيّة ثلاثةٌ لا
	   اثنان، و«1 نتائج» لحنٌ يسمعه قارئُ الشاشة بوضوحٍ أشدَّ ممّا تراه العين. */
	function hitsWord(n) {
		if (n === 1) { return 'نتيجةٌ واحدة'; }
		if (n === 2) { return 'نتيجتان'; }
		if (n <= 10) { return n + ' نتائج'; }
		return n + ' نتيجة';
	}

	/* ⚠️ **بلا تشكيلٍ في الطرفين.** المتنُ مشكولٌ («قُصُّ السطر») والزائرُ لا يكتب حركةً واحدة، فتُنزَع
	   الحركاتُ والشدّةُ والتطويلُ من السؤال ومن المتن معًا. والهمزةُ على الألف تُوحَّد أيضًا: «الاضافة»
	   و«الإضافة» سؤالٌ واحدٌ عند من يكتب من هاتفٍ بلا مفتاح همزة. و«GIT» هي «git». */
	function plain(s) { return s.replace(/[ً-ْٰـ]/g, '').replace(/[أإآ]/g, 'ا').toLowerCase(); }

	/* كلماتُ السؤال: ‏`Ctrl + P` كما تُعرَض كلمةٌ واحدة، وواوُ العطف تسقط عمّا بعد الأولى: «بحث واستبدال» ليست
	   في «البحث والاستبدال» بحروفها. */
	function words(q) {
		return plain(q).replace(/(\w)\s*\+\s*(?=\S)/g, '$1+').split(/\s+/).filter(Boolean)
			.map(function (w, i) { return i ? w.replace(/^و(?=[ء-ي]{4,}$)/, '') : w; });
	}

	/* جزءُ الكلمة يكفي، إلّا اختصارًا تمّ: `Ctrl+S` ليس في `Ctrl+Shift+P`. */
	function has(hay, w) {
		if (!/\+(.|f\d+)$/.test(w)) { return hay.indexOf(w) !== -1; }
		for (var at = hay.indexOf(w); at !== -1; at = hay.indexOf(w, at + 1)) {
			if (!/[a-z0-9]/.test(hay.charAt(at + w.length))) { return true; }
		}
		return false;
	}
	function every(terms, hay) { return terms.every(function (w) { return has(hay, w); }); }

	/* نتائجُ صفحةٍ واحدة: ما طابق عنوانَها، ثمّ أقسامُها. `r` رتبةُ النتيجة: ‎0‎ عنوانُ الصفحة، و‎1‎ عنوانُ
	   القسم، و‎2‎ ثمّ ‎3‎ بديلاهما في المسرد (‏`aka`)، و‎4‎ نصُّه، و‎5‎ كلماتٌ بعضُها في عنوان الصفحة
	   وبعضُها في القسم، و‎6‎ كلماتٌ متفرّقةٌ في الصفحة. و`alt` بدائلُ ما في النصّ. والبدائلُ ما يقرؤه الزائرُ على شاشة
	   المحرِّر (انظر `_collect` في `build.py`): من كتب «الإضافات» يريد صفحةَ «الامتدادات» لا كلَّ ما يذكرها. */
	function pageHits(p, terms) {
		if (!p._title) {
			p._title = plain(p.title);
			p.parts.forEach(function (s) { s._h = plain(s.h); s._aka = plain(s.aka || ''); s._x = plain(s.h + ' ' + s.x + ' ' + (s.alt || '')); });
			p._hay = plain(p.title + ' ' + p.section + ' ') + p.parts.map(function (s) { return s._x; }).join(' ');
		}
		if (!every(terms, p._hay)) { return []; }
		var found = every(terms, p._title) ? [{ p: p, s: p.parts[0], r: 0 }] : [];
		p.parts.forEach(function (s, i) {
			var r = i && every(terms, s._h) ? 1 : every(terms, s._aka) ? (i ? 3 : 2) : every(terms, s._x) ? 4
				: every(terms, p._title + ' ' + s._x) && terms.some(function (w) { return has(s._x, w); }) ? 5 : 0;
			if (r && !(i === 0 && found.length)) { found.push({ p: p, s: s, r: r }); }
		});
		if (!found.length) { found.push({ p: p, s: p.parts[0], r: 6 }); }
		return found.sort(function (a, b) { return a.r - b.r; }).slice(0, 3);
	}

	/* ثلاثٌ من الصفحة على الأكثر، والأولى من كلّ صفحةٍ قبل ثانية غيرها: كلمةٌ شائعةٌ كانت تملأ القائمةَ
	   بأقسام أوّل صفحتين. */
	function find(terms) {
		var all = [];
		index.forEach(function (p, i) {
			pageHits(p, terms).forEach(function (h, n) { h.n = n; h.i = i; all.push(h); });
		});
		return all.sort(function (a, b) { return a.r - b.r || a.n - b.n || a.i - b.i; }).slice(0, 12);
	}

	/* ما كُتب باللاتينيّة يُعزَل من اليسار: ‏`Ctrl+`` في سطرٍ عربيّ كان يُقرأ «`+Ctrl»، وتنتقل نقطةُ
	   `.code-workspace` إلى آخره، وتنقلب أقواسُ `{ "a": true }`. والترقيمُ حوله من الجملة لا منه، ونقطةٌ تنهي
	   جملةً تقطعه. ومسارٌ فيه اسمٌ عربيٌّ (‏`.محراب/settings.json`) قطعةٌ واحدة: بعزل نصفه تقع الشرطةُ في آخره. */
	var PATH = '[.a-z][^\\s«»()،؛؟]*(?:[ء-ي]\\/[.a-z]|[a-z]\\/[ء-ي])[^\\s«»()،؛؟]*[a-z0-9ء-ي/]';
	var WORD = '[^\\s\\u200e\\u200f؀-ۿ«»·—–…]+';
	var LATIN = new RegExp('(' + PATH + ')|' + WORD + '(?: (?!' + PATH + ')' + WORD + ')*', 'gi');
	function isolate(s) {
		return s.replace(LATIN, function (run, path) {
			if (path) { return '\u2066' + path + '\u2069'; }
			return run.replace(/.+?(?:[.!?](?= )|$)/g, function (part) {
				if (!/[a-z]/i.test(part)) { return part; }
				var m = /^((?:[.,:;!?)]+ )?\(? ?)(.*?)([.,:;!?)]*(?: [()])?[.,:;!?)]*)$/.exec(part);
				/* ومفتاحٌ بعد `+` منه (‏`Ctrl+,`)، وقوسٌ يُغلق ما فُتح داخله (‏`f(x)`). */
				var own = /[^+]\+$/.test(m[2]) || (m[2].indexOf('(') !== -1 && m[3].charAt(0) === ')') ? 1 : 0;
				return m[1] + '\u2066' + m[2] + m[3].slice(0, own) + '\u2069' + m[3].slice(own);
			});
		});
	}

	/* مقتطفٌ حول أطول كلمةٍ من السؤال (لا أوّلِ ما طابق: «في» في كلّ سطر)، من النصّ الأصليّ
	   بتشكيله: الموضعُ يُحسب بالكلمات لأنّ `plain` يُسقط محارف. */
	function excerpt(text, terms) {
		var all = text.split(' '), at = 0;
		terms.slice().sort(function (a, b) { return b.length - a.length; }).some(function (t) {
			at = all.findIndex(function (w) { return has(plain(w), t); });
			return at !== -1;
		});
		var from = Math.max(0, at - 4), to = from + 16;
		return (from ? '…\u00a0' : '')
			+ isolate(all.slice(from, to).join(' ')) + (to < all.length ? '\u00a0…' : '');
	}

	if (ask) {
		var box = { input: ask.querySelector('.search-input'), results: ask.querySelector('.search-results') };
		var askStatus = ask.querySelector('.search-status');
		var seeks = Array.prototype.slice.call(document.querySelectorAll('.seek'));
		var kbdFilter = document.getElementById('kbd-filter');
		var opener = null, pressed = false;

		var addResult = function (href, cls) {
			var li = document.createElement('li'), a = document.createElement('a');
			a.href = href;
			if (cls) { a.className = cls; }
			li.appendChild(a);
			box.results.appendChild(li);
			return a;
		};
		var render = function () {
			if (!index) { return; }
			var terms = words(box.input.value);
			/* وقبل الكتابة أوائلُ الدليل: نافذةٌ فارغةٌ لا تقول ما الذي يُبحَث فيه. */
			var hits = terms.length ? find(terms) : index.slice(0, 5).map(function (p) { return { p: p, s: p.parts[0] }; });
			box.results.textContent = '';
			hits.forEach(function (h) {
				var a = addResult(base() + '/' + h.p.url + (h.s.id ? '#' + h.s.id : ''));
				var name = document.createElement('b'), where = document.createElement('i'), text = document.createElement('span');
				name.textContent = h.s.h || h.p.title;
				where.textContent = h.s.h ? h.p.title : h.p.section;
				text.textContent = excerpt(h.s.x, terms);
				name.appendChild(where);
				a.appendChild(name);
				a.appendChild(text);
			});
			if (!hits.length) {
				/* رسالةٌ لا رابط: `<a href="#">` عنصرٌ يقبل التركيز ويقفز بالقارئ إلى رأس الصفحة. */
				var none = document.createElement('li');
				none.className = 'no-hits';
				none.textContent = 'لا نتائج. جرّب كلمةً أقصر أو كلماتٍ أقلّ.';
				box.results.appendChild(none);
				/* والدليلُ الآخر بعدها: من بحث عن «الطرفيّة» في دليل المساهم كان يقف عند «لا نتائج» والصفحةُ
				   في التوثيق. ‏`data-other` يكتبه المولِّد (‏`GUIDES` في `sitegen/templates.py`). */
				var other = document.body.getAttribute('data-other');
				if (other) {
					addResult(base() + '/' + other, 'other-guide').textContent =
						'افتح ' + (document.body.getAttribute('data-other-name') || '');
				}
			}
			/* المنطوقُ سطرٌ قصيرٌ يصف العدد لا القائمةُ كلُّها. والكتابةُ مشروطةٌ بتغيّر النصّ: إعادةُ الإسناد
			   بالقيمة نفسِها تُعيد الإعلانَ في بعض القرّاء. */
			var msg = !terms.length ? '' : hits.length ? hitsWord(hits.length) : 'لا نتائج';
			if (askStatus.textContent !== msg) { askStatus.textContent = msg; }
		};
		var loadIndex = function () {
			if (index || indexPending) { return; }
			indexPending = true;
			/* لكلّ دليلٍ فهرسُه: ‏`data-index` يكتبه المولِّد (‏`GUIDES` في `sitegen/templates.py`).
			   ويُعاد الرسمُ بعد الجلب: قد يكون الزائرُ كتب أثناءه. */
			fetch(base() + '/' + (document.body.getAttribute('data-index') || 'search-index.json'))
				.then(function (r) { return r.json(); })
				.then(function (data) { index = data; render(); })
				.catch(function () { indexPending = false; });
		};

		/* القائمةُ تُغلَق أوّلًا: لوحتان فوق الصفحة معًا، والتي تحت النافذة خاملةٌ لا تُغلق. و`closeNav` قد تنقل
		   البؤرةَ إلى زرّها، فيُحفظ ما فتح النافذةَ بعدها. والسؤالُ السابقُ يبقى محدَّدًا: كتابةٌ جديدةٌ تمحوه. */
		var openAsk = function (from) {
			if (!ask.open) {
				closeNav();
				opener = from || document.activeElement;
				loadIndex();
				render();
				ask.showModal();
			}
			box.input.focus();
			box.input.select();
		};
		/* المتصفّحُ يعيد البؤرةَ إلى ما كانت عليه، إلّا أنّ سفاري لا يبئّر زرًّا نُقر: فتُعاد باليد. */
		ask.addEventListener('close', function () {
			if (opener) { opener.focus({ preventScroll: true }); }
			opener = null;
		});
		seeks.forEach(function (b) { b.addEventListener('click', function () { openAsk(b); }); });
		box.input.addEventListener('input', function () { loadIndex(); render(); });
		/* خارجُ النافذة يُغلقها (الهدفُ هو `dialog` نفسُه لأنّ ما فيه يملؤه)، إلّا تحديدًا بدأ في الحقل وانتهى خارجها. */
		ask.addEventListener('pointerdown', function (e) { pressed = e.target === ask; });
		ask.addEventListener('click', function (e) {
			var link = e.target.closest('a');
			if (e.target === ask ? pressed : e.target.closest('.shut')) { ask.close(); }
			/* والنتيجةُ قد تكون قسمًا في الصفحة نفسِها، فتُغلَق النافذةُ عنه ولا تعود البؤرةُ إلى الزرّ.
			   ومن فتحها في لسانٍ آخر باقٍ في بحثه. */
			if (link && !e.ctrlKey && !e.metaKey && !e.shiftKey) { opener = null; ask.close(); }
		});

		/* ⚠️ **والأسهمُ تسير في النتائج**: ↓ من الحقل يركّز أوّلَ نتيجة، و↓/↑ بينها، و↑ من الأولى يعود إلى
		   الحقل. وEnter في الحقل يفتح الأولى، وعلى رابطٍ مركَّزٍ يفتحه بلا شيفرة. وTab يبقى كما هو. */
		function moveIn(b, from, dir) {
			var links = b.results.querySelectorAll('a');
			if (!links.length) { return false; }
			var i = Array.prototype.indexOf.call(links, from);
			var next = i === -1 ? (dir > 0 ? 0 : links.length - 1) : i + dir;
			if (next < 0) { b.input.focus(); return true; }
			if (next >= links.length) { return true; }
			links[next].focus();
			return true;
		}
		ask.addEventListener('keydown', function (e) {
			var link = e.target.closest('a');
			if (e.key === 'Escape' && !e.isComposing) {
				/* حقلُ البحث يبتلع Escape الأولى ليُفرغ نفسَه (‏Chromium)، والمنتظَرُ أن تُغلق النافذةُ ويبقى السؤال. */
				e.preventDefault();
				ask.close();
			} else if (e.key === 'ArrowDown' && (link || e.target === box.input)) {
				if (moveIn(box, link, 1)) { e.preventDefault(); }
			} else if (e.key === 'ArrowUp' && link) {
				if (moveIn(box, link, -1)) { e.preventDefault(); }
			} else if (e.key === 'Enter' && e.target === box.input && !e.isComposing && plain(box.input.value).trim()) {
				/* وبلا سؤالٍ لا يفتح شيئًا: ما يظهر حينها أوائلُ الدليل لا نتائج. ولا الدليلَ الآخر: ليس نتيجةً اختارها. */
				var first = box.results.querySelector('a');
				if (first && first.className !== 'other-guide') { e.preventDefault(); first.click(); }
			}
		});

		/* ⚠️ **و«/» يُعلَن على ما يستقبله وحدَه.** الترميزُ يعلنه على كلّ `.seek` وعلى حقل ترشيح الاختصارات
		   (مفتاحٌ مرسومٌ `.search-key` للعين، و`aria-keyshortcuts` للأذن)، وهنا يُرفَع حيث لا يصدق: عن أزرار
		   البحث في صفحة الاختصارات (حقلُ الترشيح يأخذه)، وعن الجميع في جهازٍ لا مؤشّرَ دقيقًا فيه — لوحةُ
		   اللمس لا «/» فيها اختصارًا (والـCSS يخفي المفتاحَ هناك أيضًا؛ وهذا للأذن). */
		var unhint = function (el) {
			el.removeAttribute('aria-keyshortcuts');
			var key = el.querySelector('.search-key') || el.parentNode.querySelector('.search-key');
			if (key) { key.hidden = true; }
		};
		var fine = window.matchMedia('(any-pointer: fine)').matches;
		if (!fine || kbdFilter) { seeks.forEach(unhint); }
		if (!fine && kbdFilter) { unhint(kbdFilter); }

		/* ⚠️ **وبلوحةٍ على العربيّة.** موضعُ «/» يكتب «ظ» في تخطيط العربيّة (101) على ويندوز، فكان
		   `e.key` وحدَه يجعل الاختصارَ ميّتًا عند من لوحتُه على العربيّة — وهو قارئُ هذا التوثيق.
		   فموضعُ المفتاح (`e.code`) يكفي **إن كتب حرفًا غيرَ لاتينيّ**: في تخطيطاتٍ لاتينيّةٍ يكتب
		   الموضعُ نفسُه «-» أو «!» أو «.»، وأصحابُها يصلون إلى «/» بمفتاحٍ آخر يلتقطه `e.key`. وبلا
		   Shift (‏«؟») ولا Ctrl ولا Alt ولا AltGr ولا Meta.
		   ⚠️ **ولا يُخطف «/» مع Ctrl أو Meta** (‏Cmd+/ في Safari يُظهر شريطَ الحالة)، ويُقبل مع
		   AltGr (‏Ctrl+Alt على ويندوز) لأنّ تخطيطاتٍ تكتب «/» به. */
		function isSlash(e) {
			if (e.metaKey) { return false; }
			if (e.key === '/') { return !(e.ctrlKey && !e.altKey); }
			var altGr = !!(e.getModifierState && e.getModifierState('AltGraph'));
			return e.code === 'Slash' && /[^\x00-\x7f]/.test(e.key)
				&& !e.shiftKey && !e.ctrlKey && !e.altKey && !altGr;
		}
		/* وما يُكتب فيه لا يُخطف منه: حقلٌ أو قائمةُ اختيارٍ أو نصٌّ قابلٌ للتحرير. */
		function typing(el) {
			return /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable === true;
		}
		/* ⚠️ **وفي صفحة الاختصارات حقلُ الترشيح أوّلًا.** من يقرأ جدولَ الاختصارات ويضغط `/` يريد أن يرشّح
		   **هذا الجدول**، لا أن يبحث في الموقع كلِّه. إلّا والنافذةُ مفتوحة: ما خلفها خامل. */
		document.addEventListener('keydown', function (e) {
			if (!isSlash(e) || typing(document.activeElement)) { return; }
			e.preventDefault();
			if (kbdFilter && !ask.open) { closeNav(); kbdFilter.focus(); } else { openAsk(); }
		});
	}

	/* ════════ صفحة ‎404‎: أين أنا؟ ════════
	   الصفحةُ واحدةٌ تُقدَّم من أصلين. نصُّها الساكن يخاطب زائرَ الموقع
	   («محرابُ المتصفّح استقلّ بأصلٍ خاصّ»)، فمن ضلّ **على أصل المحرِّر
	   نفسِه** يقرأ أنّ ما يقف عليه انتقل إلى حيث يقف. فحين يطابق المضيفُ مضيفَ
	   المحرِّر تُبدَّل الفقرةُ بأخرى تقول له أين هو. وبلا سكربت يبقى النصُّ
	   العامّ — صحيحٌ من الأصل الأوّل ومحتملٌ من الثاني. */
	var notFound = document.querySelector('main.notfound[data-app-host]');
	if (notFound && location.host === notFound.getAttribute('data-app-host')) {
		var ledeSite = notFound.querySelector('.lede-site');
		var ledeApp = notFound.querySelector('.lede-app');
		if (ledeSite && ledeApp) { ledeSite.hidden = true; ledeApp.hidden = false; }
	}

	/* ════════ صفحة الاختصارات ════════ */
	var kbdTable = document.querySelector('[data-kbd-table]');
	if (!kbdTable) { return; }

	/* النظام: يُخمَّن ابتدائيًّا ثمّ يُحفَظ. عرضُ الجدولين معًا يضاعف طولَ الصفحة
	   ويجعل نصفَها ضجيجًا لكلّ قارئ. */
	var isMacDefault = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
	var platform;
	try { platform = localStorage.getItem('mihrab-docs-platform'); } catch (e) {}
	if (platform !== 'mac' && platform !== 'win') { platform = isMacDefault ? 'mac' : 'win'; }

	function applyPlatform(p) {
		platform = p;
		try { localStorage.setItem('mihrab-docs-platform', p); } catch (e) {}
		Array.prototype.forEach.call(document.querySelectorAll('.keys[data-platform]'), function (el) {
			el.hidden = el.getAttribute('data-platform') !== p;
		});
		Array.prototype.forEach.call(document.querySelectorAll('.seg button[data-platform]'), function (b) {
			b.setAttribute('aria-pressed', String(b.getAttribute('data-platform') === p));
		});
	}
	Array.prototype.forEach.call(document.querySelectorAll('.seg button[data-platform]'), function (b) {
		b.addEventListener('click', function () { applyPlatform(b.getAttribute('data-platform')); });
	});
	applyPlatform(platform);

	/* الترشيح: يُخفي الصفوف، ثمّ يُخفي عنوانَ أيّ قسمٍ خلا من الصفوف. */
	var filterInput = document.getElementById('kbd-filter');
	var emptyMsg = document.querySelector('.no-results');
	/* الترشيحُ كان صامتًا لقارئ الشاشة: الصفوفُ تُخفى و`.no-results` تُظهَر ولا
	   شيءَ يُنطَق (قِيس على الحيّ: لا `aria-live` في الصفحة إلّا حقلُ الترويسة
	   الفارغ). سطرٌ بالعدد، كصندوق البحث، ومشروطٌ بتغيّر النصّ. */
	var kbdStatus = document.querySelector('.kbd-status');
	function kbdWord(n) {
		if (n === 0) { return 'لا اختصارَ يطابق'; }
		if (n === 1) { return 'اختصارٌ واحد'; }
		if (n === 2) { return 'اختصاران'; }
		if (n <= 10) { return n + ' اختصارات'; }
		return n + ' اختصارًا';
	}

	/* ⚠️ **بلا تشكيلٍ هنا أيضًا.** أسماءُ الأوامر مشكولة («فتح مجلّد»، «حفظ الكلّ»)
	   والزائرُ لا يكتب شدّة: «مجلد» كانت تقرأ «لا اختصارَ يطابق» والصفُّ أمامها
	   (قِيس على الحيّ، الجولة ‎16‎). التطبيعُ نفسُه الذي يطبّقه بحثُ الموقع
	   (‏`plain` أعلاه)، على الطرفين، ومرّةً واحدةً لكلّ صفّ. */
	function filterRows(q) {
		q = plain((q || '').trim().toLowerCase());
		var total = 0;
		Array.prototype.forEach.call(document.querySelectorAll('.kbd-section'), function (sec) {
			var shown = 0;
			Array.prototype.forEach.call(sec.querySelectorAll('tbody tr'), function (tr) {
				if (!tr._hay) { tr._hay = plain((tr.getAttribute('data-search') || '').toLowerCase()); }
				var hay = tr._hay;
				var match = !q || hay.indexOf(q) !== -1;
				tr.hidden = !match;
				if (match) { shown++; }
			});
			sec.hidden = shown === 0;
			total += shown;
		});
		if (emptyMsg) { emptyMsg.hidden = total !== 0; }
		var msg = q ? kbdWord(total) : '';
		if (kbdStatus && kbdStatus.textContent !== msg) { kbdStatus.textContent = msg; }
		markToc();
	}
	/* الطباعةُ بمستمعٍ لا بـ`onclick` في الصفحة: سياسةُ الأمان تمنع المعالجاتِ المضمَّنة [HOST-01]. */
	var printBtn = document.querySelector('.print-btn');
	if (printBtn) { printBtn.addEventListener('click', function () { window.print(); }); }
	if (filterInput) {
		filterInput.addEventListener('input', function () { filterRows(this.value); });
	}

	/* «التقط اختصارًا» — نصفُ زيارات هذه الصفحة سؤالُها «ما هذا الاختصار الذي
	   ضغطتُه بالخطأ؟» لا العكس. */
	var captureBtn = document.getElementById('capture-btn');
	var captureBox = document.querySelector('.capture-box');
	var captureField = document.getElementById('capture-field');
	var captureOut = document.querySelector('.capture-box .result');

	var CODE_KEY = { Backquote: '`', Minus: '-', Equal: '=', BracketLeft: '[', BracketRight: ']',
		Backslash: '\\', Semicolon: ';', Quote: "'", Comma: ',', Period: '.', Slash: '/' };
	function chordFromEvent(e) {
		var parts = [];
		if (e.ctrlKey) { parts.push('Ctrl'); }
		if (e.metaKey) { parts.push('Cmd'); }
		if (e.shiftKey) { parts.push('Shift'); }
		if (e.altKey) { parts.push('Alt'); }
		var k = e.key;
		if (['Control', 'Shift', 'Alt', 'Meta'].indexOf(k) !== -1) { return null; }
		if (k === ' ') { k = 'Space'; }
		/* ‏المتصفّحُ يرسل `ArrowUp` والجدولُ يكتب `Up` كما يكتبه المحرّر — فكان «Alt+Up»
		   (نقلُ السطر) وكلُّ صفٍّ بسهمٍ لا يُلتقَط أبدًا. */
		if (/^Arrow(Up|Down|Left|Right)$/.test(k)) { k = k.slice(5); }
		/* ⚠️ **المحرفُ المطبوعُ ليس المفتاح.** على لوحةٍ عربيّة `Ctrl+S` تصل `key="س"`،
		   و`Shift` يقلب «`» إلى «~» و«[» إلى «{»، وOption على ماك يقلب C إلى «ç» — فكان
		   «Ctrl+س» و«Ctrl+Shift+~» يُردّان «لا أمرَ معروفًا» والصفُّ أمام الزائر. فإن لم
		   يكن المحرفُ حرفًا لاتينيًّا أو رقمًا يُقرأ موضعُ المفتاح (`e.code`) كما تكتبه
		   البيانات. والمفتاحُ الميّت (‏Option+E/U/N على ماك، و« ` » على لوحاتٍ دوليّة) يصل
		   `Dead` لا محرفًا — فيُقرأ موضعُه كذلك. */
		if ((k.length === 1 && !/^[A-Za-z0-9]$/.test(k)) || k === 'Dead' || k === 'Unidentified') {
			var c = e.code || '';
			if (/^Key[A-Z]$/.test(c)) { k = c.slice(3); }
			else if (/^Digit[0-9]$/.test(c)) { k = c.slice(5); }
			else if (CODE_KEY[c]) { k = CODE_KEY[c]; }
		}
		if (k.length === 1) { k = k.toUpperCase(); }
		parts.push(k);
		return parts.join('+');
	}

	var NO_SOFT_KEY = 'الالتقاطُ يحتاج لوحةَ مفاتيحَ خارجيّة (Bluetooth أو USB) — لوحةُ الشاشة لا تُرسل اختصارات.';
	/* ‏`chordStep` نقيّةٌ (بلا DOM) على مستوى الوحدة كي **تُنفَّذ** بـnode في [CAP-02] على
	   جدول الصفحة نفسِه، والصفوفُ تُقرأ مرّةً لا عند كلّ ضغطة (الجولة ‎17‎: كان
	   `lookup`/`isPrefix` يُعرَّفان داخل المعالج ويقسمان ‎79‎ صفًّا في كلّ ضغطة).
	   والمهلةُ باسمٍ لا رقمٍ مدفون — [CAP-02] يقيس مداها ومُصابُها يُصيب المفتاحَ لا القيمة. */
	var CHORD_WAIT_MS = 5000;
	var pendingChord = null, pendingTimer = null, chordTable = null;
	/* والتعليقُ يُلغى بأربعة: Escape، وضغطةُ IME، وفقدانُ البؤرة، والمهلة — من مكانٍ واحد. */
	function clearPending() {
		pendingChord = null;
		if (pendingTimer) { clearTimeout(pendingTimer); pendingTimer = null; }
	}
	function chordEntries() {
		return Array.prototype.map.call(document.querySelectorAll('tbody tr[data-chords]'), function (tr) {
			return { row: tr, chords: tr.getAttribute('data-chords').split('|') };
		});
	}
	/* ضغطةٌ (مع تعليقٍ سابقٍ أو بلاه) على جدولٍ ⇒ الاختصارُ الكامل، وصفُّه إن وُجد،
	   و`wait` حين لا صفَّ وهي بادئةُ تسلسلٍ ولا تعليقَ قبلها — فالتسلسلُ ضغطتان لا أكثر:
	   `Ctrl+K Ctrl+K` يُحسَم «لا أمرَ» ولا يُعلَّق ثانيةً. */
	function chordStep(chord, pending, entries) {
		if (pending) { chord = pending + ' ' + chord; }
		var row = null, prefix = false;
		entries.forEach(function (en) {
			if (!row && en.chords.indexOf(chord) !== -1) { row = en.row; }
			if (!pending && !prefix) {
				en.chords.forEach(function (x) { if (x.indexOf(chord + ' ') === 0) { prefix = true; } });
			}
		});
		return { chord: chord, row: row, wait: !pending && !row && prefix };
	}
	if (captureBtn && captureBox && captureField) {
		/* ⚠️ **على اللمس: لا لوحةَ شاشةٍ تنبثق، والتنبيهُ قبل الضغطة لا بعدها.**
		   كان النقرُ على «التقط» يستدعي لوحةَ الشاشة (‏type=text) فتأكل ‎40%‎ من
		   ‎640‎، والزائرُ يكتب فيقرأ بعدها أنّ ضغطتَه لم تُفهَم. `inputmode=none`
		   يمنع اللوحةَ الافتراضيّة (‏Chrome 66+، iOS 12.2+ بحسب MDN) ولا يمنع لوحةً ماديّةً:
		   مفاتيحُها تصل إلى الحقل المبأَّر كما هي. والجملةُ تُعرَض فورًا في
		   موضع النتيجة — فلوحيٌّ بلوحةٍ يضغط فتحلّ النتيجةُ محلَّها. */
		var coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
		if (coarse) {
			captureField.setAttribute('inputmode', 'none');
			if (captureOut) { captureOut.textContent = NO_SOFT_KEY; }
		}
		/* الحالةُ الأولى تُحفَظ لتُستعاد: الإغلاقُ بـEscape كان يترك النتيجةَ الأخيرة
		   («Ctrl+K ثمّ… — اضغط الضغطةَ الثانية») فيفتح الزائرُ الصندوقَ بعد دقيقةٍ ويقرأ
		   طلبًا لا ينتظره أحد (قِيس، الجولة ‎17‎). و`dim` للتلميح لا للنتيجة. */
		var initialOut = captureOut ? captureOut.textContent : '';
		function resetOut() {
			clearPending();
			if (captureOut) { captureOut.textContent = initialOut; captureOut.classList.add('dim'); }
		}
		/* انقضاءُ المهلة وفقدانُ البؤرة سواء: التعليقُ يسقط والسطرُ يقول ما حدث. المعالجُ
		   على الحقل وحدَه لكنّ التعليقَ على مستوى الوحدة — بلا `blur` من غادر الحقلَ بعد
		   Ctrl+K وعاد خلال المهلة دُمجت ضغطتُه في تسلسلٍ لم يقصده (الجولة ‎17‎). */
		function dropPending() {
			if (!pendingChord) { return; }
			var c = pendingChord;
			clearPending();
			captureOut.textContent = '';
			var c2 = document.createElement('code');
			c2.textContent = c;
			captureOut.appendChild(c2);
			var s2 = document.createElement('span');
			s2.textContent = ' — لم تصل الضغطةُ الثانية؛ اضغط التسلسلَ من أوّله';
			captureOut.appendChild(s2);
		}
		captureBtn.addEventListener('click', function () {
			captureBox.hidden = false;
			captureField.focus();
		});
		captureField.addEventListener('keydown', function (e) {
			e.preventDefault();
			/* Escape يُغلق صندوقَ الالتقاط ويعيد البؤرةَ إلى زرّه. كان يُلتقَط اختصارًا
			   («Escape — لا أمرَ معروفًا بهذا الاختصار») ويبقى الزائرُ حبيسَ الحقل بلا
			   مخرجٍ إلّا Tab (قِيس على ‎1280‎، الجولة ‎14‎). */
			/* ويُنسى التعليقُ معه: كان Escape أثناء «Ctrl+K ثمّ…» يُغلق الصندوقَ ويُبقي
			   البادئةَ حيّة، فمن أعاد الفتحَ وضغط S وحدَها قرأ «Ctrl+K S ← حفظ الكلّ». */
			if (e.key === 'Escape') { resetOut(); captureBox.hidden = true; captureBtn.focus(); return; }
			/* ⚠️ **لوحةُ الهاتف الافتراضيّة لا تُرسل مفتاحًا.** لوحةُ أندرويد المؤلِّفة
			   (‏IME — Gboard وأخواتها) تُطلق keydown بـ`key="Unidentified"` (‏keyCode 229)
			   لضغطات الحروف — قِيس على لوحة المحاكي الافتراضيّة وحدَها، ولوحاتٌ أخرى قد تُرسل Enter وBackspace
			   مفتاحين حقيقيّين — فكانت النتيجة
			   «Unidentified — لا أمرَ معروفًا بهذا الاختصار»: تدّعي أنّها قرأت
			   اختصارًا ولم تقرأ شيئًا. ولا يُخفى الالتقاطُ باللمس: لوحيٌّ بلوحةِ
			   Bluetooth يُرسل مفاتيحَ حقيقيّة. (قِيس على محاكي أندرويد ‎16‎.)
			   و`Process` معه: هو ما يضعه Chromium وفايرفوكس في `key` أثناء تركيب
			   IME (‏keyCode 229 أيضًا)، و`isComposing` اسمُه في المواصفة — لم يُقَس
			   على فايرفوكس أندرويد ولا iOS، فتُغطّى الصورُ الثلاث ولا يُعتمَد على
			   `keyCode` المهجور وحدَه. */
			if (e.isComposing || e.key === 'Unidentified' || e.key === 'Process' || e.keyCode === 229) {
				/* «خارجيّة» لا «ماديّة»: ما يوصله حاملُ الهاتف لوحةٌ خارجيّة، وهذا اسمُها عنده. */
				/* وضغطةٌ لا تُفهَم تُسقِط التعليقَ: لا تُدمَج المفهومةُ التالية في تسلسلٍ لم يُقصَد. */
				clearPending();
				captureOut.textContent = 'لم تصل ضغطةٌ مفهومة — ' + NO_SOFT_KEY;
				return;
			}
			var chord = chordFromEvent(e);
			if (!chord) { return; }
			/* ⚠️ **التسلسلُ ضغطتان والالتقاطُ كان ضغطةً.** `Ctrl+K` وحدَه ليس اختصارًا
			   لكنّه بادئةُ أربعةٍ (‏`Ctrl+K Ctrl+S`…) و`Cmd+K` بادئةُ اثنين — ستّةُ
			   تسلسلاتٍ في keybindings.json (عُدَّت، الجولة ‎17‎) — فكان يردّ «لا أمرَ
			   معروفًا» ولا يمكن التقاطُ تسلسلٍ أبدًا (قِيس، الجولة ‎16‎). فإن لم تطابق
			   الضغطةُ وحدَها وكانت بادئةَ تسلسلٍ عُلِّقت وانتظرت الثانية كما يفعل المحرّر —
			   إلّا أنّ المحرّرَ ينتظر بلا مهلةٍ حتّى تُفقَد البؤرة، وهنا مهلةُ `CHORD_WAIT_MS` (خمسُ ثوانٍ)
			   **اختيارٌ لا قياس**: حقلٌ في صفحةٍ لا يُبقي حالةً خفيّةً إلى الأبد. */
			if (!chordTable) { chordTable = chordEntries(); }
			var step = chordStep(chord, pendingChord, chordTable);
			clearPending();
			chord = step.chord;
			if (step.wait) {
				pendingChord = chord;
				captureOut.textContent = '';
				captureOut.classList.remove('dim');
				var c1 = document.createElement('code');
				c1.textContent = chord;
				captureOut.appendChild(c1);
				var s1 = document.createElement('span');
				s1.textContent = ' ثمّ… — بادئةُ تسلسل: اضغط الضغطةَ الثانية';
				captureOut.appendChild(s1);
				/* ⚠️ **المهلةُ تُقال لا تُضمَر.** كانت ثلاثَ ثوانٍ تنقضي والرسالةُ باقيةٌ تطلب
				   الضغطةَ الثانية، فيضغط الزائرُ S ويقرأ «S — لا أمرَ معروفًا» — الصفحةُ طلبت
				   ثمّ أنكرت (قِيس، الجولة ‎17‎). فعند الانقضاء تُبدَّل الرسالةُ وتقول ما
				   حدث. وخمسُ ثوانٍ لا ثلاث: قراءةُ الرسالة وحدَها ~‎2‎ ثانية لمن يراها أوّلَ
				   مرّة، ثمّ إيجادُ المفتاح — والمحرّرُ نفسُه لا يُمهل أصلًا. */
				pendingTimer = setTimeout(dropPending, CHORD_WAIT_MS);
				return;
			}
			var found = step.row;
			captureOut.textContent = '';
			captureOut.classList.remove('dim');
			var code = document.createElement('code');
			code.textContent = chord;
			captureOut.appendChild(code);
			var span = document.createElement('span');
			/* الاسمُ وحدَه لا الملاحظةُ التي تحته (‏`.kbd-note`) — النتيجةُ سطرٌ يُقرأ بعينٍ واحدة. */
			span.textContent = found
				? ' ← ' + (found.querySelector('td .cmd-name') || found.querySelector('td')).textContent
				: ' — لا أمرَ معروفًا بهذا الاختصار';
			captureOut.appendChild(span);
			/* الصفُّ المُلتقَط يُعلَّم (‏`.kbd-hit`) حتّى الالتقاطةِ التالية: التمريرُ
			   يضعه وسطَ خمسةِ صفوفٍ والنتيجةُ فوقُ خارجَ الشاشة (قِيس على ‎360‎). */
			var prev = document.querySelector('tr.kbd-hit');
			if (prev) { prev.classList.remove('kbd-hit'); }
			if (found) {
				found.classList.add('kbd-hit');
				if (filterInput) { filterInput.value = ''; filterRows(''); }
				found.scrollIntoView({ block: 'center' });
			}
		});
		captureField.addEventListener('blur', dropPending);
	}
}());
