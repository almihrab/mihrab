/* صورُ المتن [DSN-07]: تكبيرُها بحجمها، والنواحي المرقّمة. والفيديو [DSN-08]: زرُّ تشغيله، ونصُّه الذي يتبعه.
   يُحمَّل في الصفحات التي فيها صورةٌ أو فيديو وحدَها. وبلاه تبقى الصورةُ وقائمتُها ومشغّلُ المتصفّح كما هي، ولا زرَّ لا يعمل. */
(function () {
	'use strict';
	var view = null, pan, sheet, big, hint, shut, opener;

	function each(list, f) { Array.prototype.forEach.call(list, f); }
	/* الصورةُ التي تُظهرها السمةُ من الزوج. */
	function shown(pic) {
		return Array.prototype.filter.call(pic.querySelectorAll('img'), function (i) { return i.getClientRects().length; })[0];
	}
	var touch = window.matchMedia('(hover: none)').matches;
	/* ما يتغيّر باختيار بندٍ تحته يُرى: باللمس القائمةُ تحته بشاشة، وكذلك من لوحة المفاتيح (`detail` صفر). وبالفأرة
	   لا: الصفحةُ تنتقل تحت المؤشّر فيقع على بندٍ آخر. وما خلف الترويسة لا يُرى. */
	function reveal(el, e) {
		var top = document.querySelector('.site-header').getBoundingClientRect().bottom;
		if ((touch || !e.detail) && el.getBoundingClientRect().top < top) { el.scrollIntoView(); }
	}
	function add(to, tag, cls) {
		var el = document.createElement(tag);
		el.className = cls;
		to.appendChild(el);
		return el;
	}
	function build() {
		view = add(document.body, 'dialog', 'view');
		view.setAttribute('aria-label', 'الصورة مكبَّرة');
		pan = add(view, 'div', 'pan');
		/* يُمرَّر بالأسهم كذلك. */
		pan.setAttribute('tabindex', '0');
		pan.setAttribute('role', 'group');
		pan.setAttribute('aria-label', 'الصورة بحجمها');
		sheet = add(pan, 'div', 'sheet');
		big = add(sheet, 'img', '');
		var foot = add(view, 'div', 'foot');
		hint = add(foot, 'span', '');
		hint.textContent = 'مرِّر لترى بقيّةَ الصورة.';
		shut = add(foot, 'button', 'shut');
		shut.setAttribute('type', 'button');
		shut.textContent = 'أغلق';
		view.addEventListener('click', function (e) { if (!sheet.contains(e.target)) { view.close(); } });
		/* سفاري لا يبئّر زرًّا نُقر، فلا يعيد البؤرةَ إليه. */
		view.addEventListener('close', function () { opener.focus({ preventScroll: true }); });
	}
	function open(pic, from) {
		var img = shown(pic);
		if (!view) { build(); }
		opener = from;
		big.setAttribute('src', img.getAttribute('src'));
		big.setAttribute('alt', img.getAttribute('alt'));
		big.setAttribute('width', img.getAttribute('width'));
		big.setAttribute('height', img.getAttribute('height'));
		/* وأرقامُها فوقها: القائمةُ محجوبةٌ خلف النافذة، ومن كبّر يبحث عن رقمٍ قرأه فيها. */
		each(sheet.querySelectorAll('.n'), function (n) { sheet.removeChild(n); });
		each(pic.querySelectorAll('.n'), function (n) {
			var copy = add(sheet, 'span', 'n');
			copy.setAttribute('style', n.getAttribute('style'));
			copy.setAttribute('aria-hidden', 'true');
			copy.textContent = n.textContent;
		});
		view.showModal();
		/* في صفحةٍ من اليمين صفرُ التمرير يمينُها، واليسارُ سالب. */
		pan.scrollTop = 0;
		pan.scrollLeft = pic.getAttribute('data-start') === 'left' ? -pan.scrollWidth : 0;
		hint.hidden = pan.scrollWidth <= pan.clientWidth && pan.scrollHeight <= pan.clientHeight;
		shut.focus();
	}

	each(document.querySelectorAll('.pic'), function (pic) {
		var zoom = pic.querySelector('.zoom'), shot = pic.querySelector('.shot');
		/* الزرُّ يظهر حين تكون الصورةُ معروضةً بأقلّ من ثلاثة أرباع حجمها (فوقها تُقرأ كما هي، والتكبيرُ شاشةٌ كاملةٌ
		   لفرقٍ لا يُرى)، والصورةُ نفسُها تُنقر كذلك. */
		function fit() {
			var img = shown(pic);
			if (img) { zoom.hidden = img.offsetWidth >= img.getAttribute('width') * 0.75; }
			shot.classList.toggle('can', !zoom.hidden);
		}
		fit();
		if (window.ResizeObserver) { new ResizeObserver(fit).observe(shot); }
		zoom.addEventListener('click', function () { open(pic, zoom); });
		shot.addEventListener('click', function (e) { if (!zoom.hidden && !e.target.closest('.n')) { open(pic, zoom); } });
	});

	/* مؤشّرٌ ساكنٌ انتقلت الصفحةُ تحته لم يختر ما وقع عليه. */
	var mouse = '';
	function spot(e) { return e.screenX + ',' + e.screenY; }
	document.addEventListener('mousemove', function (e) { mouse = spot(e); });

	each(document.querySelectorAll('.map'), function (map) {
		var boxes = map.querySelectorAll('.box'), shot = map.querySelector('.shot'), pin = -1;
		var parts = Array.prototype.map.call(map.querySelectorAll('.part'), function (div) {
			var b = document.createElement('button');
			b.className = 'part';
			b.setAttribute('type', 'button');
			while (div.firstChild) { b.appendChild(div.firstChild); }
			div.parentNode.insertBefore(b, div);
			div.parentNode.removeChild(div);
			return b;
		});
		function light(k) {
			each(boxes, function (x, i) { x.classList.toggle('on', i === k); });
			parts.forEach(function (x, i) { x.setAttribute('aria-pressed', String(i === pin)); });
		}
		light(pin);
		map.querySelector('.parts').setAttribute('aria-label', 'نواحي الصورة، والضغط يضيء الناحية');
		[parts, map.querySelectorAll('.n')].forEach(function (set) {
			each(set, function (x, i) {
				x.addEventListener('focus', function () { light(i); });
				x.addEventListener('mousemove', function (e) { if (spot(e) !== mouse) { light(i); } });
				['mouseleave', 'blur'].forEach(function (t) { x.addEventListener(t, function () { light(pin); }); });
				x.addEventListener('click', function (e) {
					pin = pin === i ? -1 : i;
					light(pin);
					if (set === parts && pin >= 0) { reveal(shot, e); }
				});
			});
		});
	});

	each(document.querySelectorAll('.video'), function (fig, k) {
		var film = fig.querySelector('video'), start = add(fig.querySelector('.screen'), 'button', 'start');
		var box = document.querySelectorAll('.transcript')[k].querySelector('.lines'), rows = box.querySelectorAll('li'), now = null, held = 0, down = null, mine = null;
		/* زرٌّ واحدٌ كبيرٌ على الغلاف، ثمّ أزرارُ المتصفّح من أوّل تشغيل. */
		start.setAttribute('type', 'button');
		start.setAttribute('aria-label', 'شغّل الفيديو');
		film.controls = false;
		/* الترجمةُ في شريطٍ تحت الفيديو: فوقه تغطّي زرَّ المفتاح المرسومَ أسفلَه. وصنفُ `under` يُخفي ما
		   يرسمه المتصفّح، والمسارُ يبقى `showing`: لو صار `hidden` لعدّته قائمةُ المشغّل مطفأً، فلا يُطفأ منها.
		   وفي ملء الشاشة لا شريط، فيرسمها المتصفّحُ في السطر الخامس من أسفل، فوق الزرّ. وبالنسبة المئويّة (`snapToLines`) تُقصّ الجملةُ الطويلةُ على هاتفٍ قائم. */
		var said = add(start.parentNode, 'p', 'said'), track = film.textTracks[0];
		said.setAttribute('aria-hidden', 'true');
		var words = Array.prototype.map.call(rows, function (li) {
			var all = li.querySelectorAll('span'), w = add(said, 'span', '');
			w.textContent = all[all.length - 1].textContent;
			return w;
		});
		function settle() {
			var full = document.fullscreenElement === film || !!film.webkitDisplayingFullscreen, on = track.mode === 'showing';
			film.classList.toggle('under', !full);
			each(track.cues || [], function (c) { c.line = -5; });
			said.hidden = !on || full || !start.hidden;
		}
		track.mode = 'showing';
		settle();
		/* والجملُ قد تصل بعد أن يملأ الشاشة. */
		film.querySelector('track').addEventListener('load', settle);
		film.textTracks.addEventListener('change', settle);
		document.addEventListener('fullscreenchange', settle);
		['webkitbeginfullscreen', 'webkitendfullscreen'].forEach(function (t) { film.addEventListener(t, settle); });
		var tip = document.createElement('p');
		tip.className = 'tip';
		tip.textContent = 'اضغط جملةً لتشغّل منها.';
		box.parentNode.insertBefore(tip, box);
		box.setAttribute('aria-label', 'جملُ الفيديو، والضغط يشغّل من الجملة');
		/* من يتصفّح القائمةَ لا تُشدّ من يده: خمسُ ثوانٍ بعد آخر ما فعل فيها، وما دامت البؤرةُ على جملةٍ
		   وصل إليها. أمّا التي ضغطها (mine) فالبؤرةُ عليها من ضغطه، وتعود إليها حين يرجع إلى النافذة، فلا توقف القائمة. */
		function hold(until) { return function () { held = until(); }; }
		function soon() { return Date.now() + 5000; }
		['wheel', 'touchmove', 'pointerdown'].forEach(function (t) {
			box.addEventListener(t, hold(function () { return Math.max(held, soon()); }), { passive: true });
		});
		function stay() { return mine ? soon() : Infinity; }
		/* والضغطُ وحدَه لا يكفي: سحبةُ القائمة على الهاتف تبدأ به على جملةٍ أخرى. */
		box.addEventListener('pointerdown', function (e) { down = e.target.closest('button'); });
		box.addEventListener('keydown', hold(stay));
		box.addEventListener('focusin', function (e) {
			if (e.target === down) { mine = down; }
			if (e.target !== mine) { mine = null; }
			down = null;
			held = stay();
		});
		box.addEventListener('focusout', hold(soon));
		function play() {
			start.hidden = true;
			film.controls = true;
			settle();
			/* ما لا يُشغَّل يقوله مشغّلُ المتصفّح مكانَه. */
			var going = film.play();
			if (going) { going.catch(function () {}); }
		}
		start.addEventListener('click', function () { play(); film.focus(); });
		each(rows, function (li) {
			var b = document.createElement('button');
			b.setAttribute('type', 'button');
			while (li.firstChild) { b.appendChild(li.firstChild); }
			li.appendChild(b);
			b.addEventListener('click', function (e) {
				/* بعد البداية بشعرة: المتصفّحُ يقرّب الوقتَ فيقع في آخر الجملة السابقة. */
				film.currentTime = +li.getAttribute('data-a') + 0.01;
				held = 0;
				mine = b;
				play();
				reveal(fig, e);
			});
		});
		film.addEventListener('timeupdate', function () {
			var t = film.currentTime, li = null;
			each(rows, function (x) { if (t >= +x.getAttribute('data-a') && t < +x.getAttribute('data-b')) { li = x; } });
			if (li === now) { return; }
			words.forEach(function (w, i) { w.classList.toggle('on', rows[i] === li); });
			if (now) { now.querySelector('button').removeAttribute('aria-current'); }
			now = li;
			if (!li) { return; }
			li.querySelector('button').setAttribute('aria-current', 'true');
			/* القائمةُ وحدَها تُمرَّر، لا الصفحة. */
			if (Date.now() < held) { return; }
			box.scrollTop = li.offsetTop - (box.clientHeight - li.offsetHeight) / 2;
		});
	});
})();
