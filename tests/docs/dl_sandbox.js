/* صندوقٌ سلوكيٌّ لروابط التنزيل في `site.js` **المنشور** (‏`site/public/assets/site.js`) [W404] — يُشغَّل من `check_site.py`.
 *
 * لماذا: الحارسُ يقيس روابطَ صفحة التنزيل المخبوزة، والسكربتُ يعيد كتابةَ `href` كلِّ زرٍّ بـ`assetUrl`
 * عند فتح الصفحة — وهو ما ينزّل منه أغلبُ الزوّار. فقاعدتُهما «واحدةٌ» بتعليقٍ لا يقيسه شيء: سكربتٌ
 * يُسقط `base` أو يتجاهل `origin` كان يمرّ أخضر (قِيس بالزرع). هنا يُنفَّذ الملفُّ المشحونُ نفسُه على
 * `download/index.html` المبنيّة (جزيرتا JSON: المنصّاتُ والمانيفستُ المخبوز)، و`fetch` يعيد
 * `dl/releases.json` الذي يخدمه الموقع، تحت وكلاءِ مستخدمٍ لكلّ نظام، وتُجمَع كلُّ `href` كتبها.
 *
 *   node tests/docs/dl_sandbox.js <site.js> <download/index.html> <dl/releases.json>
 *   ⇒ JSON: { "runs": N, "hrefs": ["…", …], "notes": [{label, href, text}, …], "errors": ["…", …] }
 *
 * و`notes` [TAR-01]: كلُّ رابطِ `dl-note` رسمه السكربتُ في خليّة ملفٍّ (‏`td.file`) مع اسم صفّه، فيُقاس ما يراه
 * الزائرُ بعد إعادة رسم الجدول لا نصُّ السكربت.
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

const UAS = [
	'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
	'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Version/17 Safari/605.1.15',
	'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
];

async function run(ua, all, notes) {
	const made = [];
	function el(tag) {
		const n = {
			tagName: tag, attrs: {}, children: [], hidden: false, className: '', href: undefined,
			_text: '',
			setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'href') { this.href = String(v); } },
			getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
			appendChild(c) { this.children.push(c); return c; },
			addEventListener() {},
		};
		Object.defineProperty(n, 'textContent', {
			get() { return this._text; },
			set(v) { this._text = String(v); if (v === '') { this.children = []; } },
		});
		made.push(n);
		return n;
	}
	const q = {};
	const QUERY = ['[data-dl-primary]', '[data-dl-meta]', '[data-dl-pick]', '[data-dl-table]', '[data-dl-empty]',
		'[data-dl-wrap]', '[data-dl-version]', '[data-dl-primary],[data-dl-table]'];
	const document = {
		body: { getAttribute: (k) => (k === 'data-base' ? '..' : null) },
		getElementById(id) { const t = island(id); return t == null ? null : { textContent: t }; },
		querySelector(sel) {
			if (QUERY.indexOf(sel) < 0) { return null; }
			return q[sel] || (q[sel] = el('query'));
		},
		createElement: el,
		createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }),
	};
	const ctx = {
		document, navigator: { userAgent: ua, maxTouchPoints: 0 },
		fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve(live) }),
		Promise, Array, Object, String, Number, JSON, Math, Date, RegExp, Intl, isNaN, parseInt, parseFloat,
	};
	ctx.window = ctx;
	vm.runInNewContext(src, ctx, { filename: 'site.js' });
	for (let i = 0; i < 5; i++) { await new Promise((r) => setImmediate(r)); }
	for (const n of made) {
		// ‏رابطٌ داخل الصفحة (‏`#…`، كروابط `dl-note`) ليس ملفًّا: يُجمع في `notes` لا في روابط التنزيل [TAR-01].
		// والفصلُ بنوع الرابط لا بصنفه: رابطُ ملفٍّ حقيقيٌّ يُعطى الصنفَ يومًا يبقى تحت فحص ‎404‎.
		if (typeof n.href === 'string' && n.href.charAt(0) !== '#') { all.add(n.href); }
		if (n.className === 'file') {
			for (const c of n.children) {
				if (c && c.className === 'dl-note') {
					notes.add(JSON.stringify({ label: n.children[0] ? n.children[0].textContent : '', href: c.href, text: c.textContent }));
				}
			}
		}
	}
}

(async function main() {
	const hrefs = new Set();
	const notes = new Set();
	const errors = [];
	let runs = 0;
	if (island('baked-releases') == null || island('site-platforms') == null) {
		errors.push('جزيرةُ JSON غائبةٌ عن download/index.html (‏baked-releases أو site-platforms)');
	}
	for (const ua of UAS) {
		try { await run(ua, hrefs, notes); runs++; } catch (e) { errors.push(String(e && e.stack || e).slice(0, 300)); }
	}
	process.stdout.write(JSON.stringify({ runs, hrefs: Array.from(hrefs).sort(), notes: Array.from(notes).sort().map((j) => JSON.parse(j)), errors }));
}());
