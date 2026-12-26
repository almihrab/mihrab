// ‏[PHN-01 · T408] الاقتراحاتُ فوق صفّ المفاتيح على الهاتف سلوكيًّا: ما يُكتب على الزرّ، وما يُقبل حين يُلمس.
// يشغّل patches/core/mihrabSuggest.ts نفسَه (بلا استيراد، فلا يلزمه بناء):
//   node --experimental-strip-types tests/apply/phone_suggest.test.mjs
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { reachSuggestion, suggestedLabel, SUGGEST_LIMIT } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabSuggest.ts')).href);
const css = readFileSync(join(ROOT, 'patches', 'core', 'mihrabSuggestStrip.css'), 'utf8');

test('على الزرّ ما يُكتب، وتتمّتُه وحدَها، في سطرٍ واحد', () => {
	assert.deepEqual(suggestedLabel('total'), { label: 'total', detail: '' });
	assert.deepEqual(suggestedLabel({ label: 'price', detail: '(item,\n\tcount)' }), { label: 'price', detail: '(item, count)' });
	assert.deepEqual(suggestedLabel({ label: ' for\n loop ' }), { label: 'for loop', detail: '' });
});

/** قائمةٌ كقائمة المنبع: تبدأ حيث كان المختار، والخطوةُ من آخرها تعود إلى أوّلها. */
const list = (length, at) => ({
	at,
	selectFirst() { this.at = 0; return true; },
	selectNext() { this.at = (this.at + 1) % length; return true; },
});

test('يُقبل ما لُمس لا ما كان مختارًا', () => {
	for (const index of [0, 1, 3]) {
		const l = list(4, 2);
		assert.equal(reachSuggestion(l, index, () => l.at), true);
		assert.equal(l.at, index);
	}
});

test('وإن تغيّرت القائمةُ تحت الإصبع فلم تبلغه، لا يُكتب غيرُه', () => {
	const l = list(2, 0);
	assert.equal(reachSuggestion(l, 3, () => l.at), false);
	assert.equal(reachSuggestion(l, 0, () => undefined), false, 'والقائمةُ أُغلقت');
});

test('زرٌّ بقدر الإصبع، ونافذةُ المنبع تختفي ولا تُغلق', () => {
	assert.ok(SUGGEST_LIMIT >= 10);
	const least = Number(css.match(/button \{\s*flex: 0 0 auto;\s*min-width: (\d+)px;/)[1]);
	assert.ok(least >= 48 && css.includes('height: 50px;') && css.includes('overflow-x: auto;'));
	assert.ok(!css.includes('--monaco-monospace-font'), 'خطُّ آلةٍ كاتبةٍ على أندرويد');
	const hidden = css.match(/\.mihrab-suggesting \.monaco-editor \.suggest-widget,\n\.mihrab-suggesting \.suggest-details-container \{([^}]*)\}/)?.[1] ?? '';
	assert.ok(hidden.includes('visibility: hidden !important;') && hidden.includes('pointer-events: none !important;') && !hidden.includes('display'), 'بلا مكانٍ لا تُقاس، ولمسةٌ على ما لا يُرى تقبل اقتراحًا');
});
