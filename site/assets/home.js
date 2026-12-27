/* محراب — نافذةُ المحرّر في الصفحة الأولى [DSN-06]: الملفُّ نفسُه في محراب وفي محرّرٍ إنجليزيّ الاتّجاه.
   بلا هذا الملفّ تبقى النافذةُ كما خُبزت: محراب، بنصّها، بلا زرّين. ولا نصَّ هنا: الجملُ في سمات `.say`. */
(function () {
	'use strict';

	var win = document.querySelector('.win');
	if (!win) { return; }
	var say = document.querySelector('.say');
	var picks = document.querySelectorAll('.flip-pick input');
	var tabs = win.querySelectorAll('.win-side button');
	var codes = win.querySelectorAll('.win-code');
	var dir = 'rtl', file = 'md', later;

	function each(list, f) { Array.prototype.forEach.call(list, f); }

	/* الزرّان وجهةُ النافذة. وجهتُها تُحرّك الأشرطةَ وحدَها، والنصُّ يتبدّل في `put`. */
	function lean() {
		win.classList.toggle('ltr', dir === 'ltr');
		each(picks, function (i) { i.checked = i.value === dir; });
	}

	function put() {
		lean();
		win.classList.remove('swap');
		say.textContent = say.getAttribute('data-' + file + '-' + dir);
		each(tabs, function (b) {
			var on = b.getAttribute('data-file') === file;
			b.setAttribute('aria-pressed', String(on));
			if (!on) { return; }
			win.querySelector('.win-tab bdi').textContent = b.textContent;
			win.querySelector('.win-bar .lang').textContent = b.getAttribute('data-lang');
		});
		/* والكودُ من اليسار في المحرّرين: الذي ينقلب ملفُّ النصّ وما حول الكود. */
		each(codes, function (c) {
			var name = c.getAttribute('data-file');
			c.hidden = name !== file;
			c.setAttribute('dir', name === 'py' ? 'ltr' : dir);
		});
		each(['.win-tab', '.win-side', '.win-bar'], function (s) { win.querySelector(s).setAttribute('dir', dir); });
	}

	/* النصُّ يخفت والأشرطةُ تعبر ثمّ يظهر باتّجاهه الجديد. وبلا حركةٍ يتبدّل في الحال. */
	var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
	function turn(d) {
		if (d === dir) { return; }
		dir = d;
		clearTimeout(later);
		if (still) { put(); return; }
		win.classList.add('swap');
		lean();
		later = setTimeout(put, 330);
	}

	/* ── عرضٌ واحد ──
	   تبدأ النافذةُ بالسطر المكسور، ثمّ تنقلب إلى محراب مرّةً حين يراه الزائر. وأوّلُ نقرٍ أو تركيزٍ أو مفتاحٍ يقلبها
	   في الحال (`touch`): لا تستقرّ على السطر المكسور إلّا إن اختار الزائرُ زرَّه. و`click` لا `pointerdown`: سحبةُ
	   التمرير على الهاتف تبدأ به، وليست اختيارًا. ومن طلب تقليلَ الحركة يبقى على المخبوز. و`aria-live` بعد القلب
	   إن انقلبت وحدَها، فلا يُقاطَع قارئُ الشاشة بما لم يطلبه، وقبله إن قلبها الزائر، فيسمع النصَّ الجديد. */
	var tick, eye, down, done = false;
	function stop() {
		if (done) { return; }
		done = true;
		clearTimeout(tick);
		if (eye) { eye.disconnect(); }
		say.setAttribute('aria-live', 'polite');
	}
	function touch(e) {
		/* الفأرةُ تركّز الزرَّ قبل أن تنقره: يُنتظَر النقر، وإلّا عبر زرُّ الملفّ من تحتها قبل أن تُفلته فضاعت النقرة. و`contains`: الضغطُ يقع على الاسم داخل الزرّ. */
		if (done || (e.type === 'focusin' && e.target.contains(down))) { return; }
		stop();
		if (e.target.value !== 'ltr' || e.type !== 'click') { turn('rtl'); }
	}

	each(picks, function (i) { i.addEventListener('change', function () { stop(); turn(i.value); }); });
	each(tabs, function (b) {
		b.addEventListener('click', function (e) { touch(e); clearTimeout(later); file = b.getAttribute('data-file'); put(); });
	});

	if (still || !window.IntersectionObserver) { stop(); return; }

	/* والبدايةُ بلا حركة: الصفحةُ رُسمت محرابًا، فلا تنزلق أشرطتُها عند التحميل. */
	win.classList.add('start');
	dir = 'ltr';
	put();
	void win.offsetWidth;
	win.classList.remove('start');
	each([document.querySelector('.flip'), win], function (box) {
		box.addEventListener('pointerdown', function (e) { down = e.target; });
		each(['click', 'focusin', 'keydown'], function (e) { box.addEventListener(e, touch); });
	});
	eye = new IntersectionObserver(function (seen) {
		clearTimeout(tick);
		if (!seen[seen.length - 1].isIntersecting) { return; }
		tick = setTimeout(function () {
			turn('rtl');
			setTimeout(stop, 600);
		}, 5000);
	}, { threshold: 1 });
	eye.observe(win.querySelector('.hit'));
}());
