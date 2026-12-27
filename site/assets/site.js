/* محراب — واجهةُ المنتج: تخمينُ النظام، وجلبُ مانيفست الإصدار الحيّ.
   بلا اعتماديّات، وبلا شبكةٍ إلزاميّة: الصفحةُ كاملةٌ قبل أن يعمل هذا الملفّ.

   ⚠️ القاعدةُ الحاكمة هنا: **لا نَعِد بملفٍّ لا نعرف وجودَه.** كلُّ رقمٍ معروض
   (إصدار، حجم، بصمة) يأتي من المانيفست؛ وحين لا مانيفستَ تظهر حالةُ الفراغ
   صراحةً. زرُّ تنزيلٍ يقود إلى 404 أسوأُ من غياب الزرّ. */
(function () {
	'use strict';

	function base() { return document.body.getAttribute('data-base') || '.'; }

	/* ════════════════════════════════════════════════════════════════════
	   §١ — تخمينُ النظام
	   userAgentData أوّلًا: هو المصدرُ الوحيد الذي يميّز ARM64 عن x64 على ويندوز.
	   وuserAgent يكذب هناك عمدًا (كلُّ ويندوز يقول WOW64/x64)، فالتخمينُ يُعرَض
	   للمستخدم ليُنقَض لا ليُفرَض.
	   ════════════════════════════════════════════════════════════════════ */
	var ua = navigator.userAgent || '';
	var guess = { os: 'unknown', arch: 'x64' };

	/* ⚠️ **الهاتفُ أوّلًا، وإلّا قُرئ لينكس أو ماك.** أندرويد يقول `Linux` في
	   userAgent وiPhone يقول `Mac OS X` — فكانت البطاقةُ تقول لحامل الهاتف
	   «يبدو أنّك على لينكس x64» وتعرض أرشيفًا بـ‎183‎ ميغابايت لا يعمل على
	   جهازه، وزرُّ الصفحة الأولى يصير «نزِّل لـلينكس x64» (قِيس بـUA بكسل 8
	   وiPhone في الجولة التاسعة). وiPadOS منذ ‎13‎ يقول `Macintosh` حرفيًّا،
	   فيُميَّز باللمس. ولا بناءَ للهاتف، فالتخمينُ «هاتف» يُبقي الزرَّ
	   العامَّ هنا، وله في صفحة التنزيل بطاقةٌ إلى محراب المتصفّح. */
	/* وiOS يُميَّز مرّةً واحدةً هنا: يدخل في «هاتف» ويختار نصَّ البطاقة أدناه —
	   كان التعبيرُ مكرَّرًا في موضعين فيصلح أحدُهما ويبقى الآخر. */
	var IS_IOS = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
	if (IS_IOS || /Android|Mobile/i.test(ua)) { guess.os = 'mobile'; }
	else if (/Windows/i.test(ua)) { guess.os = 'windows'; }
	else if (/Mac OS X|Macintosh/i.test(ua)) { guess.os = 'mac'; }
	else if (/Linux|X11|CrOS/i.test(ua)) { guess.os = 'linux'; }

	if (/arm64|aarch64/i.test(ua)) { guess.arch = 'arm64'; }
	/* macOS لا يفصح عن Apple Silicon في userAgent إطلاقًا — يقول Intel دائمًا.
	   والأغلبيّةُ الساحقة من أجهزة macOS العاملة اليوم Apple Silicon، فالافتراضُ
	   الأنفعُ arm64، والبديلُ زرٌّ بجانبه في البطاقة.

	   ⚠️ وهذا **تخمينٌ لا كشف** — ولذلك تُصاغ البطاقةُ أدناه سؤالًا لا إعلانًا:
	   كانت تقول «يبدو أنّك على macOS (Apple Silicon)» بثقّةٍ تامّة، فمستخدمُ
	   إنتل إمّا ينزّل ما لا يعمل، أو يفهم أنّ جهازَه غيرُ مدعوم،
	   و«المتطلّبات» أسفلَ الصفحة تَعِده بالدعم. */
	if (guess.os === 'mac') { guess.arch = 'arm64'; guess.uncertain = true; }

	/* «ماك» لا «macOS»: الاسمُ يُركَّب في جملةٍ عربيّة («لا بناءَ جاهزٌ لـ…»)،
	   فاللاتينيُّ يلتصق بحرف الجرّ بلا فاصلٍ ويتعثّر عنده القارئ. */
	var OS_AR = { windows: 'ويندوز', mac: 'ماك', linux: 'لينكس', unknown: 'نظامك' };
	/* وعنوانُ بطاقة التنزيل: اللامُ موصولةٌ كما تُكتب، فلا تُركَّب من `OS_AR`. */
	var PICK_TITLE = { windows: 'لويندوز 10 و11', mac: 'لماك', linux: 'للينكس' };
	var MAC_ASK = 'لا يخبرنا متصفّحُك بمعالج جهازك. تجده في قائمة التفّاحة أعلى الشاشة، ثمّ «حول هذا الماك».';
	/* الهاتف: لا «لا بناءَ جاهزٌ لـ…» — ليس نقصًا في الإصدار بل ليس جهازًا
	   نبني له. الجملةُ تقول ما يعمل عنده وأين يجد نسخةَ حاسوبه. */
	/* والجملةُ بقدر القياس: «يعمل على جهازك الآن» قِيست على أندرويد (محاكي ‎16‎،
	   Chrome — الإقلاعُ والترحيب) ولم تُقَس على iPhone/iPad بعد، فهناك تقول
	   «مجرَّبٌ على أندرويد» لا «يعمل على جهازك» — و«لم نجرّبه» لا «لم يُقَس»:
	   القياسُ لفظُ الفريق، والزائرُ يفهم التجربة. وiPad مذكورٌ لأنّ `IS_IOS`
	   يلتقطه (بما فيه ماكنتوش اللمسيّ) فالجملةُ تسمّي ما تُعرَض له. */
	var MOBILE_META = 'لا نسخةَ للهاتف — محرابُ المتصفّح يعمل على جهازك الآن، والتنزيلُ لحاسوبك.';
	/* ⚠️ **والجملةُ للزائر لا للمختبِر** (مراجعة التجربة، الجولة ‎13‎): «لم نجرّبه» وحدَها
	   سجلُّ حالٍ لا يقول له ماذا يفعل — والزرُّ فوقها يدعوه إلى التجربة. فتُختَم
	   بدعوةٍ: جرّبه فأخبرنا — و«أخبرنا» رابطُ الإبلاغ من التذييل إن وُجد. */
	var MOBILE_META_IOS = 'لا نسخةَ للهاتف — محرابُ المتصفّح مجرَّبٌ على أندرويد، ولم نجرّبه على iPhone وiPad بعد؛ فإن جرّبتَه ';
	var IOS_TELL_TAIL = '. والتنزيلُ لحاسوبك.';

	/* تاريخُ ISO إلى عربيٍّ مقروء. والارتدادُ إلى النصّ كما هو مقصود: تاريخٌ
	   بصيغةٍ غيرِ متوقّعةٍ يُعرَض خامًا ولا يختفي — إخفاءُ المعلومة أسوأُ من
	   عرضِها بصيغةٍ ركيكة. */
	function fmtDate(iso) {
		var d = new Date(iso + 'T00:00:00Z');
		if (isNaN(d.getTime())) { return iso; }
		try {
			return d.toLocaleDateString('ar', {
				year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC'
			});
		} catch (e) { return iso; }
	}

	/* التنقيحُ الدقيق يصل متأخّرًا (وعدٌ غيرُ متزامن). حين يصل نُعيد الرسم. */
	function refineArch(done) {
		var d = navigator.userAgentData;
		if (!d || !d.getHighEntropyValues) { done(); return; }
		d.getHighEntropyValues(['architecture', 'bitness']).then(function (v) {
			if (v && v.architecture === 'arm') { guess.arch = 'arm64'; }
			else if (v && v.architecture === 'x86' && v.bitness === '64') { guess.arch = 'x64'; }
			/* وماك في كروم يقول معالجَه هنا: لا نسأل الزائرَ عمّا أخبرنا به متصفّحُه. */
			if (v && v.architecture) { guess.uncertain = false; }
			done();
		}).catch(done);
	}

	/* ════════════════════════════════════════════════════════════════════
	   §٢ — المانيفست
	   ════════════════════════════════════════════════════════════════════ */
	var PLATFORMS = readJson('site-platforms') || [];
	var manifest = readJson('baked-releases') || { version: null, assets: [] };

	function readJson(id) {
		var el = document.getElementById(id);
		if (!el) { return null; }
		try { return JSON.parse(el.textContent); } catch (e) { return null; }
	}

	function platformOf(id) {
		for (var i = 0; i < PLATFORMS.length; i++) {
			if (PLATFORMS[i].id === id) { return PLATFORMS[i]; }
		}
		return null;
	}

	function assetOf(id) {
		return manifest.assets.filter(function (a) { return a.id === id; })[0] || null;
	}

	/* عنوانُ الأصل: `origin` في المانيفست يشير إلى مخزن الثنائيّات (إصدارات GitHub)،
	   فالموقعُ لا يعِد بملفٍّ لا يحمله. والرابطُ المخبوزُ في pages.py يُبنى بالقاعدة نفسِها. */
	function assetUrl(a) {
		var root = manifest.origin
			? manifest.origin.replace(/\/+$/, '') + '/'
			: base().replace(/\/+$/, '') + '/';
		return root + (manifest.base || 'dl/').replace(/^\/+/, '') + a.file;
	}

	/* ⚠️ **الوحدةُ عشريّةٌ لا ثنائيّة.** كان القسمُ على ‎1048576‎ والاسمُ «ميغابايت»:
	   أرشيفُ ويندوز (‏203,053,894 بايت) يُعرَض ‎194‎ هنا و‎203‎ في README ووثيقة
	   المتصفّح — رقمان لشيءٍ واحد، والقارئُ يظنّهما إصدارين. الأرقامُ المقيسةُ في
	   الوثائق كلُّها عشريّة (‏curl وdu -sb وCDP)، فالصفحةُ تتبعها. */
	function fmtSize(bytes) {
		if (!bytes || bytes < 0) { return ''; }
		var mb = bytes / 1e6;
		return mb >= 1000
			? (mb / 1000).toFixed(2) + ' غيغابايت'
			: Math.round(mb) + ' ميغابايت';
	}

	/* أفضلُ أصلٍ لنظامٍ ومعماريّة. الأولويّة: تطابقٌ تامّ ← نفسُ النظام بمعماريّةٍ
	   أخرى ← لا شيء. و«المثبِّت» يسبق «المحمول» لأنّه ترتيبُ `platforms` في
	   البيانات — والترتيبُ هناك قرارُ محتوى لا قرارُ كود. */
	function bestFor(os, arch) {
		var exact = null, sameOs = null;
		for (var i = 0; i < PLATFORMS.length; i++) {
			var p = PLATFORMS[i], a = assetOf(p.id);
			if (!a || p.os !== os) { continue; }
			if (p.arch === arch) { if (!exact) { exact = a; } }
			else if (!sameOs) { sameOs = a; }
		}
		return exact || sameOs;
	}

	/* ════════════════════════════════════════════════════════════════════
	   §٣ — الرسم
	   ════════════════════════════════════════════════════════════════════ */
	function el(tag, cls, text) {
		var n = document.createElement(tag);
		if (cls) { n.className = cls; }
		if (text != null) { n.textContent = text; }
		return n;
	}

	function renderPrimary() {
		var btn = document.querySelector('[data-dl-primary]');
		var meta = document.querySelector('[data-dl-meta]');
		if (!btn) { return; }

		var a = manifest.version ? bestFor(guess.os, guess.arch) : null;

		if (guess.os === 'mobile' && manifest.version) {
			/* الزرُّ المخبوز («نزِّل محراب» ← صفحة التنزيل) يبقى كما هو: صادقٌ لمن
			   جاء ينزّل لحاسوبه من هاتفه. والسطرُ تحته يقول لماذا لا اسمَ نظام. */
			if (meta) { meta.textContent = IS_IOS ? MOBILE_META_IOS : MOBILE_META; }
			if (meta && IS_IOS) {
				/* الدعوةُ تُلحَق بعد النصّ: «فأخبرنا» رابطُ الإبلاغ من التذييل (إن وُجد)
				   ثمّ الخاتمة — والحارسُ [AND-03] يقرأ السطرَ أعلاه كما هو. */
				var issues = document.querySelector('.site-footer a[href*="/issues"]');
				var tell = issues ? el('a', null, 'فأخبرنا') : el('span', null, 'فأخبرنا');
				if (issues) { tell.href = issues.href; }
				meta.appendChild(tell);
				meta.appendChild(document.createTextNode(IOS_TELL_TAIL));
			}
			return;
		}
		if (!a) {
			/* لا بناءَ لهذا النظام (أو لا إصدارَ أصلًا): الزرُّ يقود إلى القائمة
			   الكاملة — وجهةٌ صادقة — لا إلى ملفٍّ مفقود. */
			btn.setAttribute('href', base() + '/download/');
			btn.textContent = manifest.version ? 'كلُّ المنصّات' : 'حالةُ الإصدار';
			if (meta) {
				meta.textContent = manifest.version
					? 'لا بناءَ جاهزٌ لـ' + OS_AR[guess.os] + ' في الإصدار ' + manifest.version + '.'
					: 'لا إصدارَ منشورًا بعد — يمكنك البناءُ من المصدر.';
			}
			return;
		}

		var p = platformOf(a.id);
		btn.setAttribute('href', assetUrl(a));
		btn.setAttribute('download', '');
		btn.textContent = '';
		btn.appendChild(document.createTextNode('نزِّل لـ' + p.label));
		var sz = el('span', 'sz', fmtSize(a.size));
		if (sz.textContent) { btn.appendChild(sz); }

		if (meta) {
			meta.textContent = '';
			/* ‏`fmtDate` هنا كما في صفحة التنزيل. كان التاريخُ يُلصَق خامًا
			   ‏(`2026-08-30`) بجوار رقم الإصدار (`1.121.05803`): رقمان
			   لاتينيّان متجاوران بنقاطٍ وشُرَط في سطرٍ عربيّ، يُقرأ ثانيهما
			   رقمَ نسخةٍ آخرَ لا تاريخًا. وهي العلّةُ نفسُها التي عولجت في
			   `renderTable` بـ«صدر في» وبقيت هنا — **على الصفحة الأولى**،
			   أوّلِ سطرٍ يقرؤه الزائرُ تحت الزرّ الذي جاء له. */
			meta.appendChild(document.createTextNode(
				'الإصدار ' + manifest.version
				+ (manifest.date ? ' · ' + fmtDate(manifest.date) : '')
				+ ' · ' + p.kind + ' · '));
			var all = el('a', null, 'منصّاتٌ أخرى');
			all.href = base() + '/download/';
			meta.appendChild(all);
		}
	}

	/* رابطُ تنزيلٍ لأصلٍ منشور. */
	function getLink(a, cls, text) {
		var link = el('a', cls, text);
		link.href = assetUrl(a);
		link.setAttribute('download', '');
		return link;
	}

	/* بطاقةُ نظام الزائر [DSN-05]: زرٌّ أوّليٌّ وبديلُه في النظام نفسِه، والنصوصُ في `platforms`
	   (‏site.json). ولا بديلَ لا أصلَ له، ولا بطاقةَ بحزمةٍ لا يشغّلها معالجُ الزائر: حزمةُ x64 يشغّلها
	   ويندوز ARM ومعالجُ Apple لا لينكس ARM، وحزمةُ ARM64 لا يشغّلها x64. */
	function renderPick() {
		var box = document.querySelector('[data-dl-pick]');
		var phone = document.querySelector('[data-dl-phone]');
		if (!box) { return; }
		if (phone) {
			phone.hidden = guess.os !== 'mobile';
			document.querySelector('[data-dl-android]').hidden = IS_IOS;
			document.querySelector('[data-dl-ios]').hidden = !IS_IOS;
		}
		var a = manifest.version ? bestFor(guess.os, guess.arch) : null;
		var p = a && platformOf(a.id);
		if (!a || (p.arch !== guess.arch && (p.os === 'linux' || p.arch !== 'x64'))) { box.hidden = true; return; }
		box.hidden = false;
		box.textContent = '';

		var other = p.other && assetOf(p.other), po = other && platformOf(p.other);
		var text = el('div');
		text.appendChild(el('h2', null, PICK_TITLE[p.os]));
		var say = guess.uncertain ? MAC_ASK : (p.say || '') + (po && po.say_other ? ' ' + po.say_other : '');
		if (say) { text.appendChild(el('p', null, say)); }
		box.appendChild(text);

		var acts = el('div', 'acts');
		acts.appendChild(getLink(a, 'btn btn-primary', p.act || 'نزِّل ' + nameOf(p)));
		if (po) { acts.appendChild(getLink(other, 'btn btn-ghost', po.as_other)); }
		var size = fmtSize(a.size), fine = el('p', 'fine', size && size + '. ');
		var first = el('a', null, 'ما تراه في أوّل تشغيل');
		first.href = '#first-run-' + p.os;
		fine.appendChild(first);
		acts.appendChild(fine);
		box.appendChild(acts);
	}

	/* الاسمُ ونوعُه كما يسمعهما قارئُ الشاشة على زرَّي السطر: ثمانيةُ أزرارٍ باسمٍ واحد لا تُفرَّق. */
	function nameOf(p) {
		return (p.name || p.label) + '، ' + p.kind + (p.ext ? ' ' + p.ext : '');
	}

	/* البصمةُ تُقصّ في العرض وحدَه، والزرُّ ينسخها كاملة. وإن تعذّر النسخ (إذنٌ محجوب، أو صفحةٌ بلا
	   HTTPS) تُبسَط وتُحدَّد: يبقى للزائر اختصارُ النسخ. والمحدَّدةُ واحدة، فلا تبقى رسالةٌ عند
	   سطرٍ قبلها. و`status` لأنّ اسمَ الزرّ ثابتٌ في سمته. */
	var failed = null;
	function hashBox(a, p) {
		var box = el('div', 'hash cut');
		var code = el('code', 'sha', a.sha256);
		var btn = el('button', 'copy-sha', 'انسخ البصمة');
		var say = el('span', 'sr-only');
		btn.type = 'button';
		btn.setAttribute('aria-label', 'انسخ البصمة: ' + nameOf(p));
		say.setAttribute('role', 'status');
		btn.addEventListener('click', function () {
			if (failed) { failed.textContent = ''; failed = null; }
			var write = navigator.clipboard ? navigator.clipboard.writeText(a.sha256) : Promise.reject();
			write.then(function () {
				btn.textContent = 'نُسخت';
				say.className = 'sr-only';
				say.textContent = 'نُسخت البصمة';
				setTimeout(function () { btn.textContent = 'انسخ البصمة'; say.textContent = ''; }, 1600);
			}, function () {
				box.className = 'hash';
				say.className = 'fail';
				failed = say;
				say.textContent = 'تعذّر النسخ. البصمةُ محدَّدة، فانسخها بيدك.';
				window.getSelection().selectAllChildren(code);
			});
		});
		box.appendChild(code);
		box.appendChild(btn);
		box.appendChild(say);
		return box;
	}

	function renderTable() {
		var list = document.querySelector('[data-dl-table]');
		var empty = document.querySelector('[data-dl-empty]');
		var wrap = document.querySelector('[data-dl-wrap]');
		var stamp = document.querySelector('[data-dl-version]');
		if (!list) { return; }

		var has = manifest.version && manifest.assets.length;
		if (wrap) { wrap.hidden = !has; }
		if (empty) { empty.hidden = !!has; }

		/* ── وسطرُ «ثلاثٌ من ثماني منصّاتٍ» يتبع القائمةَ التي يصفها ──
		   هو مخبوزٌ في HTML، والقائمةُ يُعاد رسمُها من المانيفست **الحيّ** بلا
		   إعادةِ بناءِ موقع — وذلك كلُّ غرض المانيفست الحيّ. فبناءٌ يرفع حزمتَي
		   deb وrpm ويحدّث `dl/releases.json` وحدَه يترك سطرًا يَعِد بما امتلأ
		   فعلًا، أو — إن خلا الإصدارُ — يعد بمنصّاتٍ «جاهزة» فوق لافتةٍ تقول
		   «لا إصدارَ منشورًا بعد». والعلاجُ إخفاؤه لا إعادةُ صياغته: الرقمُ
		   بالحروف قرارُ تحرير، ومعنى السطر كلُّه «القائمةُ ناقصةٌ مؤقّتًا» —
		   فمتى اكتملت سقطت حاجتُه. */
		var pending = document.querySelector('.dl-pending');
		if (pending) {
			var ready = 0;
			for (var pi = 0; pi < PLATFORMS.length; pi++) {
				for (var ai = 0; ai < manifest.assets.length; ai++) {
					if (manifest.assets[ai].id === PLATFORMS[pi].id) { ready++; break; }
				}
			}
			var baked = parseInt(pending.getAttribute('data-ready'), 10);
			pending.hidden = !has || ready >= PLATFORMS.length || ready !== baked;
		}

		if (!has) { return; }

		if (stamp) {
			/* ‏«صدر في» تفصل رقمَ الإصدار عن التاريخ: رقمان متجاوران يُقرأ ثانيهما رقمَ نسخةٍ آخر. */
			stamp.textContent = 'الإصدار ' + manifest.version
				+ (manifest.date ? '، صدر في ' + fmtDate(manifest.date) : '');
		}

		/* مجموعةٌ لكلّ نظام، والترتيبُ ترتيبُ `platforms` لا المانيفست: ترتيبُ القائمة قرارُ تحرير.
		   وكلُّ سطرٍ كما يخبزه pages.py، وصندوقُ التنزيل يقابلهما. */
		var groups = {};
		list.textContent = '';
		function add(p, a) {
			var title = OS_AR[p.os] || 'ملفّاتٌ أخرى';
			if (!groups[title]) {
				list.appendChild(el('h3', null, title));
				groups[title] = list.appendChild(el('ul'));
			}
			var li = el('li', a ? '' : 'absent');
			var file = el('div', 'file');
			file.appendChild(el('b', null, p.name || p.label));
			file.appendChild(document.createTextNode(' '));
			var kind = el('span', 'kind', p.kind + (p.ext ? ' ' : ''));
			if (p.ext) { kind.appendChild(el('bdi', null, p.ext)); }
			file.appendChild(kind);
			li.appendChild(file);
			groups[title].appendChild(li);
			/* والمنصّةُ التي لا أصلَ لها تُعرَض ولا تُحذَف: صاحبُها قرأ في «المتطلّبات» أنّها مدعومة،
			   فالسطرُ الغائبُ يُقرأ «موجودٌ ولا أجده»، والخافتُ يقول الحقيقة. */
			if (!a) { li.appendChild(el('span', 'size', 'لم يُبنَ بعد لهذا الإصدار')); return; }
			/* ‏`note` [TAR-01]: سطرٌ يدلّ على خطوةٍ في «أوّل تشغيل» — كما يخبزه pages.py حرفًا بحرف. */
			if (p.note && p.note_href) {
				var note = el('a', 'dl-note', p.note);
				note.href = p.note_href;
				file.appendChild(note);
			}
			li.appendChild(el('span', 'size', fmtSize(a.size)));
			if (a.sha256) { li.appendChild(hashBox(a, p)); }
			var link = getLink(a, 'btn-sm', 'نزِّل');
			link.setAttribute('aria-label', 'نزِّل ' + nameOf(p));
			li.appendChild(link);
		}
		PLATFORMS.forEach(function (p) {
			var mine = manifest.assets.filter(function (a) { return a.id === p.id; });
			(mine.length ? mine : [null]).forEach(function (a) { add(p, a); });
		});
		manifest.assets.forEach(function (a) {
			if (!platformOf(a.id)) { add({ label: a.id, kind: '' }, a); }
		});
	}

	/* «أوّلُ تشغيل» مطويٌّ لكلّ نظام: مطويّةُ الزائر تُفتح، والتي يشير إليها الرابطُ كذلك
	   (‏`#first-run-linux` من طرفيّة من فكّ الأرشيف). والمتصفّحُ لا يفتح مطويّةً يقصدها الرابط. */
	function reveal() {
		var d = document.getElementById(location.hash.slice(1));
		if (d && d.tagName === 'DETAILS') { d.open = true; d.scrollIntoView(); }
	}

	function renderAll() { renderPrimary(); renderPick(); renderTable(); }

	/* ════════════════════════════════════════════════════════════════════
	   §٤ — التشغيل
	   ارسم من المخبوز فورًا (لا وميضَ ولا انتظار)، ثمّ حدِّث من الحيّ إن وصل.
	   والفشلُ صامتٌ عمدًا: المخبوزُ صحيحٌ حتّى آخر نشرة، وإظهارُ خطأِ شبكةٍ للزائر
	   ضجيجٌ لا يملك حياله شيئًا.
	   ════════════════════════════════════════════════════════════════════ */
	refineArch(renderAll);

	var firstRun = document.getElementById('first-run-' + guess.os);
	if (firstRun) {
		firstRun.open = true;
	}
	reveal();
	window.addEventListener('hashchange', reveal);
	/* والنقرُ على رابطٍ هو العنوانُ الحاليّ لا يُطلق hashchange، ومطويّتُه قد تكون أُغلقت. */
	document.addEventListener('click', function (e) {
		var link = e.target.closest('a[href^="#"]');
		if (link && link.hash === location.hash) { setTimeout(reveal, 0); }
	});

	if (document.querySelector('[data-dl-primary],[data-dl-table]')) {
		fetch(base() + '/dl/releases.json', { cache: 'no-cache' })
			.then(function (r) { return r.ok ? r.json() : null; })
			.then(function (live) {
				if (live && live.version && Array.isArray(live.assets)) {
					manifest = live;
					renderAll();
				}
			})
			.catch(function () { /* المخبوزُ يكفي */ });
	}
}());
