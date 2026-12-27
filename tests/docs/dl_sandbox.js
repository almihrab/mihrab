/* صندوقٌ سلوكيٌّ لروابط التنزيل في `site.js` **المنشور** (‏`site/public/assets/site.js`) [W404] — يُشغَّل من `check_site.py`.
 *
 * لماذا: الحارسُ يقيس روابطَ صفحة التنزيل المخبوزة، والسكربتُ يعيد كتابةَ `href` كلِّ زرٍّ بـ`assetUrl`
 * عند فتح الصفحة — وهو ما ينزّل منه أغلبُ الزوّار. فقاعدتُهما «واحدةٌ» بتعليقٍ لا يقيسه شيء: سكربتٌ
 * يُسقط `base` أو يتجاهل `origin` كان يمرّ أخضر (قِيس بالزرع). هنا يُنفَّذ الملفُّ المشحونُ نفسُه على
 * `download/index.html` المبنيّة (جزيرتا JSON: المنصّاتُ والمانيفستُ المخبوز)، و`fetch` يعيد
 * `dl/releases.json` الذي يخدمه الموقع، تحت وكلاءِ مستخدمٍ لكلّ نظام، وتُجمَع كلُّ `href` كتبها.
 *
 *   node tests/docs/dl_sandbox.js <site.js> <download/index.html> <dl/releases.json>
 *   ⇒ JSON: { "runs": N, "hrefs": […], "notes": [{label, href, text}, …], "visits": {…}, "errors": […] }
 *
 * و`notes` [TAR-01]: كلُّ رابطِ `dl-note` رسمه السكربتُ في خليّة ملفٍّ (‏`file`) مع اسم صفّه، فيُقاس ما يراه
 * الزائرُ بعد إعادة رسم القائمة لا نصُّ السكربت.
 * و`visits` [DSN-05]: لكلّ زائرٍ البطاقةُ الظاهرةُ بنصوصها وروابطها، والمطويّاتُ المفتوحة، وسطورُ القائمة كلُّها،
 * وما كُتب في الحافظة حين نُقر أوّلُ زرّ بصمة، وما يقوله الزرُّ إن مُنعت الحافظة، وهل يفتح الرابطُ مطويّتَه والصفحةُ مفتوحة.
 *
 * و`home` فيها [DSN-06]: أزرارُ الصفحة الأولى وسطرُها لذلك الزائر، فالسكربتُ واحدٌ للصفحتين.
 *
 * وصفحةٌ مزيّفةٌ صغيرة بلا اعتماديّات: ما يلمسه مسارُ التنزيل في السكربت وحده.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');

const [, , SITE_JS, PAGE, LIVE] = process.argv;
const src = fs.readFileSync(SITE_JS, 'utf8');
const page = fs.readFileSync(PAGE, 'utf8');
const live = JSON.parse(fs.readFileSync(LIVE, 'utf8'));

function island(id) {
	const m = page.match(new RegExp('<script type="application/json" id="' + id + '">([\\s\\S]*?)</script>'));
	return m ? m[1] : null;
}

const WIN = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36';
const MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Version/17 Safari/605.1.15';
// ‏`arch` ما يقوله userAgentData (كروم)، وبدونه لا يقول المتصفّحُ شيئًا (سفاري وفايرفوكس). و`deny` حافظةٌ ممنوعة،
// و`insecure` صفحةٌ بلا HTTPS فلا
// حافظةَ أصلًا، و`hash` عنوانٌ فيه رابطُ مطويّة، و`without` أصلٌ غائبٌ عن الإصدار أو أكثر، و`late` يحمله الإصدارُ الحيّ بعد أن غاب عن المخبوز، و`sizeless` أصولٌ بلا حجم.
const VISITS = {
	windows: { ua: WIN },
	'windows-arm64': { ua: WIN, arch: 'arm' },
	mac: { ua: MAC, hash: '#first-run-linux' },
	'mac-intel': { ua: MAC, arch: 'x86' },
	linux: { ua: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36', deny: true },
	'linux-arm64': { ua: 'Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 Chrome/120 Safari/537.36' },
	android: { ua: 'Mozilla/5.0 (Linux; Android 16; Pixel 8) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36' },
	ios: { ua: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1' },
	'no-rpm-asset': { ua: 'Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101 Firefox/140.0', without: 'linux-x64-rpm', insecure: true },
	'no-arm64-asset': { ua: WIN, without: 'win-arm64-setup', sizeless: true },
	'no-intel-asset': { ua: MAC, arch: 'x86', without: 'mac-x64' },
	'mac-intel-late': { ua: MAC, arch: 'x86', without: 'mac-x64', late: true },
	'linux-arm64-bare': { ua: 'Mozilla/5.0 (X11; Linux aarch64) Gecko/20100101 Firefox/140.0', without: ['linux-x64-deb', 'linux-x64-rpm', 'linux-x64-tar'] },
	'no-x64-asset': { ua: WIN, without: ['win-x64-setup', 'win-x64-zip'] },
	'no-mac-asset': { ua: MAC, without: ['mac-arm64', 'mac-x64'] },
};

async function run(v, all, notes) {
	const made = [];
	function el(tag) {
		const n = {
			tagName: tag, attrs: {}, children: [], on: {}, hidden: false, className: '', href: undefined,
			_text: '',
			setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'href') { this.href = String(v); } },
			getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
			removeAttribute(k) { delete this.attrs[k]; },
			appendChild(c) { this.children.push(c); return c; },
			addEventListener(t, f) { this.on[t] = f; },
			scrollIntoView() { this.scrolled = true; },
		};
		Object.defineProperty(n, 'textContent', {
			get() { return this._text + this.children.map((c) => c.textContent).join(''); },
			set(t) { this._text = String(t); this.children = []; },
		});
		made.push(n);
		return n;
	}
	const q = {};
	const QUERY = ['[data-dl-primary]', '[data-dl-meta]', '[data-dl-pick]', '[data-dl-table]', '[data-dl-empty]',
		'[data-dl-wrap]', '[data-dl-version]', '[data-dl-primary],[data-dl-table]',
		'[data-dl-phone]', '[data-dl-android]', '[data-dl-ios]', '[data-dl-none]', '[data-dl-app]', '[data-dl-none] h2', '[data-dl-none] p'];
	const folds = {};
	// كلُّ عنصرٍ يبدأ كما في الصفحة، ظاهرًا أو `hidden`: ما لا يلمسه السكربتُ يبقى على حاله، ويُقرأ كذلك.
	for (const sel of QUERY) {
		q[sel] = el('query');
		q[sel].hidden = sel.indexOf(',') < 0 && new RegExp('<[^>]* ' + sel.slice(1, -1) + '(?: [^>]*)? hidden[ >]').test(page);
	}
	// صفُّ الزرّين كما خُبز: التنزيلُ ثمّ محرابُ المتصفّح، والسكربتُ يبدّلهما.
	const pair = [q['[data-dl-primary]'], q['[data-dl-app]']];
	// والمنقولُ يفقد التركيز كما في المتصفّح.
	const row = { insertBefore(n, ref) {
		pair.splice(pair.indexOf(n), 1); pair.splice(pair.indexOf(ref), 0, n);
		if (document.activeElement === n) { document.activeElement = document.body; }
	} };
	for (const n of pair) {
		n.parentNode = row;
		n.focus = () => { document.activeElement = n; };
		Object.defineProperty(n, 'nextElementSibling', { get: () => pair[pair.indexOf(n) + 1] || null });
	}
	// المستمعان على الصفحة والنافذة، والمؤقّتاتُ: تُستدعى أدناه بعد قراءة ما قبلها.
	const heard = {};
	let timers = [];
	const ring = () => { const due = timers; timers = []; due.forEach((f) => f()); };
	const document = {
		body: { getAttribute: (k) => (k === 'data-base' ? '..' : null) },
		getElementById(id) {
			const t = island(id);
			if (t != null) { return { textContent: drop(t, v) }; }
			if (page.indexOf('<details class="dl-os" id="' + id + '">') < 0) { return null; }
			return folds[id] || (folds[id] = Object.assign(el('query'), { tagName: 'DETAILS', open: false }));
		},
		addEventListener(t, f) { heard[t] = f; },
		querySelector(sel) {
			return q[sel] || null;
		},
		createElement: el,
		createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }),
	};
	const written = [];
	const clipboard = { writeText: (t) => (v.deny ? Promise.reject(new Error('ممنوع')) : (written.push(t), Promise.resolve())) };
	const selected = [];
	const ctx = {
		document, navigator: { userAgent: v.ua, maxTouchPoints: 0, clipboard: v.insecure ? undefined : clipboard,
			userAgentData: v.arch && { getHighEntropyValues: () => Promise.resolve({ architecture: v.arch, bitness: '64' }) } },
		location: { hash: v.hash || '' }, addEventListener(t, f) { heard[t] = f; }, setTimeout(f) { timers.push(f); },
		getSelection: () => ({ selectAllChildren: (n) => selected.push(n.textContent) }),
		fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve((v.late ? live : JSON.parse(drop(JSON.stringify(live), v)))) }),
		Promise, Array, Object, String, Number, JSON, Math, Date, RegExp, Intl, isNaN, parseInt, parseFloat,
	};
	ctx.window = ctx;
	document.activeElement = document.body;
	vm.runInNewContext(src, ctx, { filename: 'site.js' });
	// الزائرُ على زرّ التنزيل حين يصل الإصدارُ الحيّ.
	if (v.late) { pair.find((n) => n === q['[data-dl-primary]']).focus(); }
	for (let i = 0; i < 5; i++) { await new Promise((r) => setImmediate(r)); }
	for (const n of made) {
		// ‏رابطٌ داخل الصفحة (‏`#…`، كروابط `dl-note`) ليس ملفًّا: يُجمع في `notes` لا في روابط التنزيل [TAR-01].
		// والفصلُ بنوع الرابط لا بصنفه: رابطُ ملفٍّ حقيقيٌّ يُعطى الصنفَ يومًا يبقى تحت فحص ‎404‎.
		if (typeof n.href === 'string' && n.href.charAt(0) !== '#') { all.add(n.href.split('#')[0]); }
		if (n.className === 'file') {
			for (const c of n.children) {
				if (c && c.className === 'dl-note') {
					notes.add(JSON.stringify({ label: n.children[0] ? n.children[0].textContent : '', href: c.href, text: c.textContent }));
				}
			}
		}
	}
	const attached = (n) => [n].concat(...(n.children || []).map(attached));
	const list = attached(q['[data-dl-table]']);
	const btns = list.filter((n) => n.className === 'copy-sha');
	const btn = btns[0];
	const out = { copy: null };
	if (btn) {
		// والمنعُ في سطرين: الثاني ثمّ الأوّل، فلا تبقى رسالةٌ عند بصمةٍ لم تعد المحدَّدة.
		for (const b of v.deny ? [btns[1], btn] : [btn]) {
			try { b.on.click(); } catch (e) { /* زرٌّ يرمي يسكت: لا رسالةَ أدناه */ }
			for (let i = 0; i < 3; i++) { await new Promise((r) => setImmediate(r)); }
		}
		const box = list.find((n) => (n.children || []).indexOf(btn) >= 0);
		out.copy = { label: btn.attrs['aria-label'], text: btn.textContent, written, selected, box: box.className,
			say: list.filter((n) => n.attrs && n.attrs.role === 'status' && n.textContent).map((n) => [n.className, n.textContent]) };
		ring();
		out.copy.later = btn.textContent;
	}
	const pick = q['[data-dl-pick]'];
	out.pick = pick.hidden ? null : attached(pick).filter((n) => /^(h2|p|a)$/.test(n.tagName)).map((n) => (n.href ? [n.textContent, n.href] : [n.textContent]));
	const [btn1, app, meta] = ['[data-dl-primary]', '[data-dl-app]', '[data-dl-meta]'].map((s) => q[s]);
	out.home = { text: btn1.textContent, href: btn1.href, direct: 'download' in btn1.attrs, first: [btn1, app].filter((n) => / btn-primary$/.test(n.className)).map((n) => (n === app ? 'app' : 'dl')).join(),
		order: pair.map((n) => (n === app ? 'app' : 'dl')).join(), kept: document.activeElement === btn1,
		meta: meta.textContent, links: meta.children.filter((n) => n.href).map((n) => [n.textContent, n.href]) };
	out.none = q['[data-dl-none]'].hidden ? null : [q['[data-dl-none] h2'].textContent, q['[data-dl-none] p'].textContent];
	out.phone = q['[data-dl-phone]'].hidden ? null : [q['[data-dl-android]'].hidden, q['[data-dl-ios]'].hidden];
	out.open = Object.keys(folds).filter((id) => folds[id].open).sort();
	out.scrolled = Object.keys(folds).filter((id) => folds[id].scrolled);
	// والصفحةُ مفتوحة: رابطٌ إلى مطويّة لينكس، ثمّ تُغلق ويُنقر الرابطُ نفسُه ثانيةً (لا يتغيّر العنوانُ فلا hashchange).
	const linux = document.getElementById('first-run-linux');
	out.follow = [];
	if (linux) {
		linux.open = false;
		ctx.location.hash = '#first-run-linux';
		if (heard.hashchange) { heard.hashchange(); }
		out.follow.push(linux.open);
		linux.open = false;
		if (heard.click) { heard.click({ target: anchor('#first-run-linux') }); }
		ring();
		out.follow.push(linux.open);
	}
	out.version = q['[data-dl-version]'].textContent;
	// سطورُ القائمة كما يقرؤها الحارسُ من المخبوز: نصُّ كلّ عنصرٍ مرئيٍّ وروابطُه وأسماؤها، بلا الزرّ وحالته.
	out.list = list.filter((n) => /^(h3|b|span|bdi|code|a)$/.test(n.tagName) && !n.attrs.role)
		.map((n) => [n.tagName, n.textContent, n.href || '', n.attrs['aria-label'] || '']);
	return out;
}

/** رابطٌ داخل الصفحة كما يراه مستمعُ النقر: ‏`closest` تُقيَّم بمحدِّدها لا بنعم. */
function anchor(href) {
	const a = { hash: href, closest(sel) {
		const m = sel.match(/^a\[href(\^?)="([^"]*)"\]$/);
		if (!m) { throw new Error('محدِّدٌ لا يفهمه الصندوق: ' + sel); }
		return (m[1] ? href.startsWith(m[2]) : href === m[2]) ? a : null;
	} };
	return a;
}

/** المانيفستُ كما يراه الزائر (نصًّا بنصّ): بلا أصلٍ لم يُبنَ، أو بلا أحجام. */
function drop(text, v) {
	const m = JSON.parse(text);
	if (m.assets) { m.assets = m.assets.filter((a) => ![].concat(v.without).includes(a.id)).map((a) => (v.sizeless ? Object.assign(a, { size: undefined }) : a)); }
	return JSON.stringify(m);
}

(async function main() {
	const hrefs = new Set();
	const notes = new Set();
	const errors = [];
	const visits = {};
	let runs = 0;
	if (island('baked-releases') == null || island('site-platforms') == null) {
		errors.push('جزيرةُ JSON غائبةٌ عن download/index.html (‏baked-releases أو site-platforms)');
	}
	for (const name of Object.keys(VISITS)) {
		try { visits[name] = await run(VISITS[name], hrefs, notes); runs++; } catch (e) { errors.push(String(e && e.stack || e).slice(0, 300)); }
	}
	process.stdout.write(JSON.stringify({ runs, hrefs: Array.from(hrefs).sort(), notes: Array.from(notes).sort().map((j) => JSON.parse(j)), visits, errors }));
}());
