// [RTL-15 · T674] خطوطُ المسافة البادئة في السطر اليمينيّ (رقعة 010): على حافّة الحرف الخارجيّة، مرآةً لليسار.
//
// كان الخطُّ يُرسَم على الجانب الآخر من الحرف: داخلَ النصّ بعرض حرف، والخطُّ الأفقيّ للقوس أقصرَ بحرف. فهذا الاختبار:
//   ١. يطبّق الرقعةَ على لقطة L1 في مستودعٍ مؤقّت.
//   ٢. يشغّل منها ملفَّ الخطوط كلَّه، ووارداتُه بدائلُ صغيرة، وعرضُ الحرف 10 نقاط.
//   ٣. يقرأ مواضعَ ما يرسمه. والخطُّ العموديُّ نقطةٌ عند حافّة صندوقه اليسرى (‏box-shadow: 1px في الملفّ نفسِه).
//
// الاستعمال (‏node ‏22.13 أو أحدث، وCI على ‏24): node tests/apply/indent_guides.test.mjs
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
const GUIDES = 'src/vs/editor/browser/viewParts/indentGuides/indentGuides.ts';

const dir = mkdtempSync(join(tmpdir(), 'mihrab-indent-guides-'));
process.on('exit', () => rmSync(dir, { recursive: true, force: true }));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
mkdirSync(join(dir, dirname(GUIDES)), { recursive: true });
copyFileSync(join(ROOT, 'tests/apply/snapshot', GUIDES), join(dir, GUIDES));
git('apply', `--include=${GUIDES}`, join(ROOT, 'patches/core/010-editor-text-direction.patch'));
const source = readFileSync(join(dir, GUIDES), 'utf8').replace(/\r\n/g, '\n');

const CHAR = 10, RIGHT = 1000;
const TextDirection = { LTR: 0, RTL: 1 };
const HorizontalGuidesState = { Disabled: 0, EnabledForActive: 1, Enabled: 2 };
const rules = [];
const stubs = {
	TextDirection, HorizontalGuidesState,
	EditorOption: { wrappingInfo: 'wrappingInfo', fontInfo: 'fontInfo', guides: 'guides', effectiveTextDirection: 'effectiveTextDirection' },
	DynamicViewOverlay: class { dispose() { } },
	Position: class { constructor(lineNumber, column) { Object.assign(this, { lineNumber, column }); } },
	IndentGuide: class { constructor(visibleColumn, column, className, horizontalLine) { Object.assign(this, { visibleColumn, column, className, horizontalLine }); } },
	ArrayQueue: class { constructor(items) { this.items = [...items]; } peek() { return this.items[0]; } takeWhile(f) { const n = this.items.findIndex(x => !f(x)); return this.items.splice(0, n < 0 ? this.items.length : n); } },
	BracketPairGuidesClassNames: class { activeClassName = 'active'; getInlineClassNameOfLevel(level) { return `level-${level}`; } },
	registerThemingParticipant: participant => participant({ getColor: () => ({ isTransparent: () => false, transparent: () => 'c', toString: () => 'c' }) }, { addRule: rule => rules.push(rule) }),
	isDefined: x => x !== undefined && x !== null,
};
const js = stripTypeScriptTypes(source, { mode: 'transform' })
	.replace(/^import '.*$/gm, '')
	.replace(/^import \* as (\w+) from .*$/gm, 'const $1 = stubs.$1;')
	.replace(/^import \{(.*)\} from .*$/gm, 'const {$1} = stubs;')
	.replace(/^export /gm, '');
const { IndentGuidesOverlay } = new Function('stubs', `${js}\nreturn { IndentGuidesOverlay };`)(stubs);

/** طبقةُ الخطوط على سطرين متعاكسَي الاتّجاه: الأوّلُ باتّجاه `direction`. */
function create(direction, { levels = 0, brackets = [], wrappingColumn = -1, layout = direction } = {}) {
	const options = {
		wrappingInfo: { wrappingColumn }, fontInfo: { spaceWidth: CHAR, typicalHalfwidthCharacterWidth: CHAR },
		guides: { indentation: true, bracketPairs: true, bracketPairsHorizontal: true, highlightActiveBracketPair: true, highlightActiveIndentation: false },
		effectiveTextDirection: layout,
	};
	return new IndentGuidesOverlay({
		configuration: { options: { get: id => options[id] } }, addEventHandler() { }, removeEventHandler() { },
		viewModel: {
			getLineCount: () => 2, getTextDirection: line => isRtlLine(direction, line) ? TextDirection.RTL : TextDirection.LTR,
			getLinesIndentGuides: () => [levels, levels], getBracketGuidesInRangeByLine: () => [brackets, brackets], model: { getOptions: () => ({ indentSize: 4 }) },
		},
	});
}
const isRtlLine = (direction, line) => (direction === 'rtl') === (line === 1);

/** يرسم السطرين، ويردّ ما رُسم في `line`: صنفُه وحافّتاه وعرضُ صندوقه. */
function draw(direction, { line = 1, scrollWidth = RIGHT, unmeasured = [], ...guides }) {
	const overlay = create(direction, guides);
	overlay.prepareRender({
		visibleRange: { startLineNumber: 1, endLineNumber: 2 }, scrollWidth,
		// بدايةُ السطر اليمينيّ عند RIGHT، والأعمدةُ تمضي إلى اليسار
		visibleRangeForPosition: ({ lineNumber, column }) => unmeasured.includes(column) ? null : { left: isRtlLine(direction, lineNumber) ? RIGHT - (column - 1) * CHAR : (column - 1) * CHAR },
	});
	return [...overlay.render(1, line).matchAll(/class="([^"]*)" style="left:(-?[\d.]+)px;width:(-?[\d.]+)px"/g)].map(([, name, left, width]) => {
		const vertical = !name.includes('horizontal');
		return { name, width: +width, from: +left, to: +left + (vertical ? 1 : +width) };
	});
}
const bracket = (visibleColumn, column, horizontalLine = null) => new stubs.IndentGuide(visibleColumn, column, 'level-0', horizontalLine);
const edges = guides => guides.map(({ from, to }) => [from, to]);
/** مرآةُ ما رُسم من اليسار: البعدُ نفسُه عن بداية السطر. */
const mirror = guides => guides.map(({ from, to }) => [RIGHT - to, RIGHT - from]);

test('الخطُّ العموديُّ نقطةٌ عند الحافّة اليسرى من صندوقه', () => {
	const vertical = rules.filter(r => /box-shadow/.test(r));
	assert.ok(vertical.length >= 4 && vertical.every(r => /box-shadow: 1px 0 0 0 [^;]* inset/.test(r)), `قواعدُ الخطّ العموديّ تغيّرت: ${vertical.join(' ')}`);
});

test('خطوطُ المسافة البادئة في السطر اليمينيّ تنتهي عند بداية العمود، لا بعده بحرف', () => {
	assert.deepEqual(edges(draw('rtl', { levels: 3 })), [[999, 1000], [959, 960], [919, 920]]);
});

test('السطرُ اليساريّ كما كان في المنبع', () => {
	assert.deepEqual(edges(draw('ltr', { levels: 3 })), [[0, 1], [40, 41], [80, 81]]);
});

test('قوسان في سطرٍ واحد: الخطُّ من عمود الأوّل المقيس إلى الثاني', () => {
	const guide = { brackets: [bracket(-1, 9, { top: false, endColumn: 14 })] };
	assert.deepEqual(edges(draw('ltr', guide)), [[80, 130]]);
	assert.deepEqual(edges(draw('rtl', guide)), [[870, 920]]);
});

test('نصٌّ يخالف اتّجاهَ سطره: القوسُ الثاني في الجهة الأخرى، والعرضُ لا يصير سالبًا', () => {
	const guide = { brackets: [bracket(-1, 14, { top: false, endColumn: 9 })] };
	assert.deepEqual(edges(draw('ltr', guide)), [[80, 130]]);
	assert.deepEqual(edges(draw('rtl', guide)), [[870, 920]]);
});

test('الخطُّ الأفقيّ يمتدّ من الخطّ العموديّ إلى القوس، بلا نقصِ حرف', () => {
	for (const top of [true, false]) {
		const guide = { brackets: [bracket(9, -1, { top, endColumn: 14 })] };
		assert.deepEqual(edges(draw('ltr', guide)), [[80, 130]]);
		assert.deepEqual(edges(draw('rtl', guide)), [[870, 920]]);
		assert.match(draw('rtl', guide)[0].name, top ? /horizontal-top/ : /horizontal-bottom/);
	}
});

test('نهايةٌ أفقيّةٌ لا تُقاس: عرضُ حرفٍ واحد إلى جهة السطر', () => {
	const guide = { brackets: [bracket(9, -1, { top: true, endColumn: 14 })], unmeasured: [14] };
	assert.deepEqual(edges(draw('ltr', guide)), [[80, 90]]);
	assert.deepEqual(edges(draw('rtl', guide)), [[910, 920]]);
});

test('الاتّجاهُ اتّجاهُ السطر لا المحرّر', () => {
	assert.deepEqual(edges(draw('rtl', { levels: 1, layout: 'ltr' })), [[999, 1000]]);
	assert.deepEqual(edges(draw('ltr', { levels: 1, layout: 'rtl' })), [[0, 1]]);
});

test('سطرٌ يخالف اتّجاهَ أوّل سطرٍ ظاهر: خطوطُه من بدايته هو', () => {
	assert.deepEqual(edges(draw('ltr', { levels: 2, line: 2 })), [[999, 1000], [959, 960]]);
	assert.deepEqual(edges(draw('rtl', { levels: 2, line: 2 })), [[0, 1], [40, 41]]);
});

test('صندوقُ الخطّ العموديّ بعرض حرفٍ في الاتّجاهين', () => {
	for (const direction of ['ltr', 'rtl']) {
		assert.deepEqual(draw(direction, { levels: 2 }).map(g => g.width), [CHAR, CHAR], direction);
	}
});

test('عرضُ المحتوى يقطع الخطوطَ عند البعد نفسِه في الاتّجاهين', () => {
	for (const direction of ['ltr', 'rtl']) {
		assert.equal(draw(direction, { levels: 3, scrollWidth: 50 }).length, 2, direction);
	}
});

test('المحتوى يتّسع: تُرسم الخطوطُ من جديدٍ في المحرّر اليمينيّ وحدَه', () => {
	const wider = { scrollTopChanged: false, scrollWidthChanged: true };
	assert.equal(create('rtl').onScrollChanged(wider), true);
	assert.equal(create('ltr').onScrollChanged(wider), false);
	assert.equal(create('rtl').onScrollChanged({ scrollTopChanged: false, scrollWidthChanged: false }), false);
});

test('حدُّ الالتفاف يقطع الخطوطَ عند العمود نفسِه في الاتّجاهين', () => {
	for (const [wrappingColumn, count] of [[7, 2], [8, 3], [9, 3]]) {
		const guides = { levels: 3, wrappingColumn };
		assert.equal(draw('ltr', guides).length, count, `يسار، حدٌّ ${wrappingColumn}`);
		assert.equal(draw('rtl', guides).length, count, `يمين، حدٌّ ${wrappingColumn}`);
	}
});

test('كلُّ ما يُرسَم من اليمين مرآةُ ما يُرسَم من اليسار', () => {
	const mixed = { levels: 4, brackets: [bracket(5, -1), bracket(9, -1), bracket(9, -1, { top: false, endColumn: 20 })] };
	assert.ok(draw('ltr', mixed).length >= 5);
	assert.deepEqual(edges(draw('rtl', mixed)), mirror(draw('ltr', mixed)));
});
