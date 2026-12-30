// [T332] رقعة 082: السطرُ المحذوف في محرّر الفروق داخل السطر، بترتيب كلماته واتّجاه ملفّه.
//
// علاماتُ التغيير تقطع الجملةَ قطعًا، وكلُّ قطعةٍ عربيّةٍ معزولةٌ وحدها، فكانت القطعُ تُرتَّب من اليسار. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها renderLines.ts كما هو، بصفحةٍ وهميّةٍ وراسمٍ يقطع السطرَ كما يقطعه المنبع: عند حدّ الرمز وعلامة التغيير ومحرف الاتّجاه الخفيّ.
//   ٣. يسأل عن الغلاف حول قطع الرمز الواحد، وصندوقِ السطر، والموضعِ الذي يُنسخ منه.
// ولا يقول كيف يرسم المتصفّحُ ذلك: قِيس حيًّا، وأرقامُه في المقترح م-١١٩.
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/diff_deleted_lines.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const DIFF = 'src/vs/editor/browser/widget/diffEditor/';
const RENDER = DIFF + 'components/diffEditorViewZones/renderLines.ts';
const ZONES = DIFF + 'components/diffEditorViewZones/diffEditorViewZones.ts';
const STYLE = DIFF + 'style.css';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-diff-lines-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
for (const file of [RENDER, ZONES, STYLE]) {
	mkdirSync(join(dir, dirname(file)), { recursive: true });
	copyFileSync(join(ROOT, 'tests/apply/snapshot', file), join(dir, file));
}
git('apply', join(ROOT, 'patches/core/082-diff-deleted-lines-bidi.patch'));
const read = f => readFileSync(join(dir, f), 'utf8').replace(/\r\n/g, '\n');

// ── صفحةٌ وهميّة: ما يستعمله الملفُّ من DOM لا غير ──
class El {
	constructor(tag) { this.tag = tag; this.attrs = {}; this.style = {}; this.childNodes = []; this.parentElement = null; this.className = ''; }
	get classList() { return { contains: c => this.className.split(' ').includes(c) }; }
	get children() { return this.childNodes.filter(n => n instanceof El); }
	get childElementCount() { return this.children.length; }
	get firstElementChild() { return this.children[0] ?? null; }
	get previousElementSibling() { const s = this.parentElement.children; return s[s.indexOf(this) - 1] ?? null; }
	get textContent() { return this.childNodes.map(n => n instanceof El ? n.textContent : n).join(''); }
	remove() { if (this.parentElement) { const s = this.parentElement.childNodes; s.splice(s.indexOf(this), 1); this.parentElement = null; } }
	append(...nodes) { for (const n of nodes) { if (n instanceof El) { n.remove(); n.parentElement = this; } this.childNodes.push(n); } }
	before(n) { const s = this.parentElement.childNodes; s.splice(s.indexOf(this), 0, n); n.parentElement = this.parentElement; }
	querySelectorAll(sel) { return this.children.flatMap(c => [...(c.classList.contains(sel.slice(1)) ? [c] : []), ...c.querySelectorAll(sel)]); }
	set innerHTML(html) {
		this.childNodes = [];
		let at = this;
		for (const [, close, tag, attrs, text] of html.matchAll(/<(\/?)(\w+)([^>]*)>|([^<]+)/g)) {
			if (text !== undefined) { at.append(text); continue; }
			if (close) { at = at.parentElement; continue; }
			const el = new El(tag);
			for (const [, k, v] of attrs.matchAll(/([\w-]+)="([^"]*)"/g)) {
				el.attrs[k] = v;
				if (k === 'class') { el.className = v; }
				if (k === 'style') { for (const p of v.split(';').filter(Boolean)) { const [n, x] = p.split(':'); el.style[n.replace(/-(\w)/g, (_, c) => c.toUpperCase())] = x; } }
			}
			at.append(el);
			at = el;
		}
	}
}

const RTL = /[\u0590-\u06ff]/;
/** محرفُ اتّجاهٍ خفيّ: يعرضه المنبعُ شارةً ‎[U+200F]‎ في قطعةٍ غيرِ معزولة (‏extractControlCharacters، مفعَّلٌ افتراضًا). */
const CONTROL = /[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/;
/** خريطةُ المنبع: لكلّ حرفٍ قطعتُه وموضعُه فيها، ومدخلةٌ أخيرةٌ لآخر السطر. */
class CharacterMapping {
	constructor(cells) { this.cells = cells; this.length = cells.length; }
	getDomPosition(column) { return this.cells[column - 1]; }
	/** وبعد آخر حرفٍ في القطعة (وطولُها معلوم) أوّلُ التي تليها. */
	getColumn(p, partLength) {
		if (p.charIndex >= partLength) { const next = this.cells.findIndex(c => c.partIndex > p.partIndex); return next < 0 ? this.length : next + 1; }
		return this.cells.findIndex(c => c.partIndex === p.partIndex && c.charIndex === p.charIndex) + 1;
	}
	getHorizontalOffset(column) { return column - 1; }
}
let lastInput;
function renderViewLine(input, sb) {
	lastInput = input;
	const { lineContent: text, lineTokens, lineDecorations } = input;
	const cells = [];
	let html = '', partIndex = -1, open = '';
	for (let i = 0, token = 0; i < text.length; i++) {
		const tokenStart = token ? lineTokens.getEndOffset(token - 1) : 0;
		if (i >= lineTokens.getEndOffset(token)) { token++; i--; continue; }
		const tokenEnd = lineTokens.getEndOffset(token);
		const deco = lineDecorations.find(d => i >= d.startColumn - 1 && i < d.endColumn - 1);
		// المسافةُ البادئة قبل نصٍّ عربيٍّ قطعةٌ غيرُ معزولة (‏splitLeadingWhitespaceFromRTL)
		const leading = token === 0 && !text.slice(0, i + 1).trim();
		const control = CONTROL.test(text[i]);
		const rtl = RTL.test(text.slice(tokenStart, tokenEnd)) && !leading && !control;
		const key = `${token}/${deco ? lineDecorations.indexOf(deco) : '-'}/${leading}/${control ? i : '-'}`;
		if (key !== open) {
			html += `${open ? '</span>' : ''}<span ${rtl ? 'style="unicode-bidi:isolate" ' : ''}class="mtk${token}${deco ? ' ' + deco.className : ''}">`;
			open = key; partIndex++;
		}
		cells.push({ partIndex, charIndex: cells.filter(c => c.partIndex === partIndex).length });
		html += control ? `[U+${text.charCodeAt(i).toString(16).toUpperCase()}]` : text[i];
	}
	cells.push({ partIndex: Math.max(partIndex, 0), charIndex: cells.filter(c => c.partIndex === partIndex).length });
	sb.appendString(`<span>${html}${open ? '</span>' : ''}</span>`);
	return { characterMapping: new CharacterMapping(cells), containsForeignElements: 0 };
}

const TextDirection = { LTR: 0, RTL: 1 };
const OPT = new Proxy({}, { get: (_, k) => k });
const stubs = {
	createTrustedTypesPolicy: () => undefined, applyFontInfo: () => { }, EditorFontLigatures: { OFF: '' }, EditorOption: OPT, TextDirection, CharacterMapping, renderViewLine,
	Position: class { constructor(lineNumber, column) { this.lineNumber = lineNumber; this.column = column; } },
	StringBuilder: class { s = ''; appendString(x) { this.s += x; } build() { return this.s; } },
	LineDecoration: {
		filter: (all, line) => all.filter(d => d.line === line),
		extractWrapped: (all, from, to) => all.filter(d => d.startColumn - 1 < to && d.endColumn - 1 > from).map(d => ({ ...d, startColumn: Math.max(1, d.startColumn - from), endColumn: Math.min(to - from, d.endColumn - 1 - from) + 1 })),
	},
	DomPosition: class { constructor(partIndex, charIndex) { this.partIndex = partIndex; this.charIndex = charIndex; } },
	RenderLineInput: class { constructor(...a) { this.lineContent = a[2]; this.containsRTL = a[5]; this.lineTokens = a[7]; this.lineDecorations = a[8]; this.textDirection = a[19]; } },
	RenderLineOutput: class { constructor(m, f) { this.characterMapping = m; this.containsForeignElements = f; } },
	ViewLineRenderingData: { isBasicASCII: t => /^[\x00-\x7f]*$/.test(t), containsRTL: t => RTL.test(t) },
	document: { createElement: t => new El(t) },
};
const js = stripTypeScriptTypes(read(RENDER), { mode: 'transform' })
	.replace(/^import \{(.*)\} from .*$/gm, (_, names) => `const {${names}} = stubs;`).replace(/^export /gm, '');
const { renderLines, LineSource, RenderOptions } = new Function('stubs', 'document', `${js}\nreturn { renderLines, LineSource, RenderOptions };`)(stubs, stubs.document);

/** رموزُ سطر: كلُّ نصٍّ رمز. */
function tokensOf(...texts) {
	const ends = texts.map((_, i) => texts.slice(0, i + 1).join('').length), content = texts.join('');
	return {
		getCount: () => ends.length, getEndOffset: i => ends[i], getLineContent: () => content,
		sliceAndInflate: (from, to) => tokensOf(...texts.map((t, i) => t.slice(Math.max(0, from - ends[i] + t.length), Math.max(0, to - ends[i] + t.length))).filter(Boolean)),
	};
}
const editor = dir => ({ getModel: () => undefined, getOptions: () => ({ get: k => ({ fontInfo: {}, layoutInfo: {}, effectiveTextDirection: dir, scrollbar: { verticalScrollbarSize: 14 } })[k] ?? 0 }) });
/** علامةُ تغييرٍ على `word` في السطر `line`. */
const mark = (tokens, word, line = 1) => { const at = tokens.getLineContent().indexOf(word); assert.ok(at >= 0, word); return { line, startColumn: at + 1, endColumn: at + 1 + word.length, className: 'char-delete' }; };
function render(lines, decorations, { dir = 'ltr', breaks, options = RenderOptions.fromEditor(editor(dir)) } = {}) {
	const node = new El('div');
	const result = renderLines(new LineSource(lines, breaks ?? lines.map(() => null)), options, decorations, node);
	return { node, result, line: i => node.children[i], shape: i => node.children[i].firstElementChild.children.map(p => p.classList.contains('rtl-token') ? p.children.map(c => c.textContent) : p.textContent) };
}

const COMMENT = tokensOf('x = 1; ', '// يحسب المجموع قبل الضريبة');

test('قطعُ الجملة الواحدة في غلافٍ واحدٍ معزول، والرمزُ الذي قبلها خارجه', () => {
	const { shape, line } = render([COMMENT], [mark(COMMENT, 'المجموع قبل')]);
	assert.deepEqual(shape(0), ['x = 1; ', ['// يحسب ', 'المجموع قبل', ' الضريبة']]);
	const wrapper = line(0).firstElementChild.children[1];
	assert.equal(wrapper.style.unicodeBidi, 'isolate', 'الغلافُ معزول');
	assert.ok(wrapper.children.every(c => !c.style.unicodeBidi), 'وقطعُه غيرُ معزولةٍ بعضُها عن بعض');
	assert.ok(wrapper.children[1].classList.contains('char-delete'), 'وعلامةُ التغيير على كلمتها');
});

test('نصّان متجاوران: لكلٍّ غلافُه، فلا يختلطان', () => {
	const t = tokensOf('f(', '"مرحبا بك"', ', ', '"سلام لك"', ')');
	assert.deepEqual(render([t], [mark(t, 'بك'), mark(t, 'لك')]).shape(0), ['f(', ['"مرحبا ', 'بك', '"'], ', ', ['"سلام ', 'لك', '"'], ')']);
});

test('ما لم ينقطع يبقى كما يرسمه المنبع', () => {
	const t = tokensOf('let ', '"نصّ"', ' + ', 'abc');
	const { shape, line } = render([t], [mark(t, 'b')]);
	assert.deepEqual(shape(0), ['let ', '"نصّ"', ' + ', 'a', 'b', 'c']);
	assert.equal(line(0).firstElementChild.children[1].style.unicodeBidi, 'isolate');
	assert.deepEqual(render([COMMENT], []).shape(0), ['x = 1; ', '// يحسب المجموع قبل الضريبة'], 'وبلا علاماتٍ لا غلاف');
});

test('المسافةُ البادئة خارج الغلاف: تبقى في أوّل السطر', () => {
	const t = tokensOf('  يحسب المجموع');
	assert.deepEqual(render([t], [mark(t, 'المجموع')]).shape(0), ['  ', ['يحسب ', 'المجموع']]);
});

test('محرفُ اتّجاهٍ وسط الجملة يبقى في موضعه، وعن جانبيه غلافان، والأعمدةُ صحيحة', () => {
	const t = tokensOf('x = 1; ', '// يحسب \u200fالمجموع قبل الضريبة');
	const { shape, result, line } = render([t], [mark(t, 'حسب'), mark(t, 'قبل')]);
	assert.deepEqual(shape(0), ['x = 1; ', ['// ي', 'حسب', ' '], '[U+200F]', ['المجموع ', 'قبل', ' الضريبة']], 'محرفُ الاتّجاه في موضعه كما في المحرّر');
	const last = line(0).firstElementChild.children[3].children[1];
	assert.equal(result.getModelPositionAt(last, 0).column, t.getLineContent().indexOf('قبل') + 1);
});

test('التغييرُ في السطر الثاني: الغلافُ فيه لا في الأوّل', () => {
	const { shape } = render([COMMENT, COMMENT], [mark(COMMENT, 'المجموع', 2)]);
	assert.deepEqual([shape(0), shape(1)], [['x = 1; ', '// يحسب المجموع قبل الضريبة'], ['x = 1; ', ['// يحسب ', 'المجموع', ' قبل الضريبة']]], 'الغلافُ في سطر التغيير');
});

test('سطرٌ ملفوف: لكلّ جزءٍ غلافُه برموزه هو', () => {
	const cut = 'x = 1; // يحسب المج'.length, len = COMMENT.getLineContent().length;
	const { shape } = render([COMMENT], [mark(COMMENT, 'المجموع')], { breaks: [{ breakOffsets: [cut, len] }] });
	assert.deepEqual([shape(0), shape(1)], [['x = 1; ', ['// يحسب ', 'المج']], [['موع', ' قبل الضريبة']]]);
	// جملتان في الجزء الثاني: رموزُ السطر كلِّه تضع الحدَّ في غير موضعه فتجمع آخرَ الأولى بالثانية.
	const two = tokensOf('ab ', 'نص أول ', 'نص ثان');
	const wrapped = render([two], [mark(two, 'أول')], { breaks: [{ breakOffsets: [3, two.getLineContent().length] }] });
	assert.deepEqual([wrapped.shape(0), wrapped.shape(1)], [['ab '], [['نص ', 'أول', ' '], 'نص ثان']]);
});

test('ملفٌّ يمينيّ: السطرُ من اليمين في صندوق سطر المحرّر، عربيًّا كان أو لاتينيًّا', () => {
	const ar = tokensOf('يحسب المجموع'), en = tokensOf('plain line');
	const { line } = render([ar, en], [mark(ar, 'المجموع')], { dir: 'rtl' });
	for (const l of [line(0), line(1)]) {
		assert.equal(l.attrs.dir, 'rtl');
		assert.equal(l.style.paddingRight, '14px', 'مسافةُ شريط التمرير كسطر المحرّر');
		assert.equal(l.style.width, undefined, 'العرضُ الهائل يرمي النصَّ خارج الشاشة');
	}
	assert.equal(lastInput.textDirection, TextDirection.RTL);
});

test('ملفٌّ يساريّ: العربيُّ معلَنٌ يساريًّا، واللاتينيُّ كما يكتبه المنبع', () => {
	const en = tokensOf('plain line');
	const { line } = render([COMMENT, en], [mark(COMMENT, 'قبل')]);
	assert.equal(line(0).attrs.dir, 'ltr');
	assert.equal(line(1).attrs.dir, undefined);
	assert.equal(line(1).attrs.style, 'top:0px;width:1000000px;');
	assert.equal(lastInput.textDirection, null);
});

test('اقتراحاتُ التعديل (بلا عرض) تضع سطرَها بنفسها: لا اتّجاهَ عليها، والغلافُ يعمل', () => {
	const options = RenderOptions.fromEditor(editor('rtl')).withSetWidth(false).withScrollBeyondLastColumn(0);
	assert.equal(options.textDirection, TextDirection.RTL, 'النسختان تحملان الاتّجاه');
	const { line, shape } = render([COMMENT], [mark(COMMENT, 'قبل')], { options });
	assert.equal(line(0).attrs.dir, undefined);
	assert.equal(shape(0)[1].length, 3);
});

test('النسخُ من السطر المحذوف: كلُّ حرفٍ بعموده، داخل الغلاف وبعده', () => {
	const t = tokensOf('f(', '"مرحبا بك"', ', ', '"سلام"', ')');
	const { result, line } = render([t], [mark(t, 'بك')]);
	const leaves = line(0).firstElementChild.children.flatMap(p => p.classList.contains('rtl-token') ? p.children : [p]);
	let column = 1;
	for (const part of leaves) {
		for (let i = 0; i < part.textContent.length; i++) {
			const p = result.getModelPositionAt(part, i);
			assert.deepEqual([p.lineNumber, p.column], [1, column++], `«${part.textContent}» ${i}`);
		}
		assert.equal(result.getModelPositionAt(part, part.textContent.length).column, column, `آخرُ «${part.textContent}»`);
	}
	assert.equal(column, t.getLineContent().length + 1);
});

test('أمرُ تغيير الاتّجاه يعيد رسمَ الأسطر المحذوفة', () => {
	assert.match(read(ZONES), /this\._editors\.modified\.onDidChangeConfiguration\(\(args\) => \{\n[^\n]*args\.hasChanged\(EditorOption\.effectiveTextDirection\)[^\n]*updateImmediately\.schedule\(\)/);
});

test('الأنماط: قطعُ السطر ذي الاتّجاه سطريّةٌ لا صناديق، وتظليلُها بارتفاع السطر', () => {
	const css = read(STYLE);
	const box = css.indexOf('.monaco-editor .view-zones .view-lines .view-line span {\n\tdisplay: inline-block;\n}');
	const flow = css.indexOf('.monaco-editor .view-zones .view-lines .view-line[dir] > span span:not(.mtkz, .mtkfullwidth) {\n\tdisplay: inline;\n\tpadding-block: 2em;\n}');
	assert.ok(box >= 0 && flow > box, 'القاعدةُ بعد قاعدة المنبع التي تجعلها صناديق');
	assert.ok(css.includes('.view-line[dir] > span {\n\tclip-path: inset(0 -1ch);\n}'), 'والتظليلُ مقصوصٌ على السطر');
	const inside = css.indexOf(['.monaco-editor.hc-black', '.monaco-editor.hc-light'].map(s => `${s} .view-zones .view-lines .view-line[dir] > span span:not(.mtkz, .mtkfullwidth),\n`).join('') + '.monaco-editor .view-zones .view-lines .view-line[dir] > span span.mtkcontrol {\n\tpadding-block: 0;\n}');
	assert.ok(inside > flow, 'إطارُ التباين العالي وشارةُ محرف الاتّجاه بارتفاع النصّ لا بارتفاع السطر');
	const unclipped = css.indexOf(['.monaco-editor.hc-black', '.monaco-editor.hc-light'].map(s => `${s} .view-zones .view-lines .view-line[dir] > span`).join(',\n') + ' {\n\tclip-path: none;\n}');
	assert.ok(unclipped > flow, 'ولا قصَّ في التباين العالي: يقصّ ضلعَ الإطار الأعلى');
});
