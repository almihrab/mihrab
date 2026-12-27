/* صورُ المتن [DSN-07]: تكبيرُها بحجمها، والنواحي المرقّمة. يُحمَّل في الصفحات التي فيها صورةٌ وحدَها.
   وبلاه تبقى الصورةُ وقائمتُها كما هما، ولا زرَّ لا يعمل. */
(function () {
	'use strict';
	var view = null, pan, sheet, big, hint, shut, opener;

	function each(list, f) { Array.prototype.forEach.call(list, f); }
	/* الصورةُ التي تُظهرها السمةُ من الزوج. */
	function shown(pic) {
		return Array.prototype.filter.call(pic.querySelectorAll('img'), function (i) { return i.getClientRects().length; })[0];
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

	each(document.querySelectorAll('.map'), function (map) {
		var boxes = map.querySelectorAll('.box'), shot = map.querySelector('.shot'), pin = -1;
		var touch = window.matchMedia('(hover: none)').matches;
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
				['mouseenter', 'focus'].forEach(function (t) { x.addEventListener(t, function () { light(i); }); });
				['mouseleave', 'blur'].forEach(function (t) { x.addEventListener(t, function () { light(pin); }); });
				x.addEventListener('click', function (e) {
					pin = pin === i ? -1 : i;
					light(pin);
					/* على الهاتف القائمةُ تحت الصورة بشاشة: ما أُضيء يُرى. وكذلك من لوحة المفاتيح (`detail` صفر).
					   وبالفأرة لا: الصفحةُ تنتقل تحت المؤشّر فيقع على بندٍ آخر ويضيء ناحيتَه. */
					if (set === parts && pin >= 0 && (touch || !e.detail) && shot.getBoundingClientRect().top < 0) { shot.scrollIntoView(); }
				});
			});
		});
	});
})();
