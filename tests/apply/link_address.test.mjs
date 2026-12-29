// [T969] عنوانُ الموقع في سؤال «هل تريد أن يفتح محراب الموقع الخارجي؟» يُقرأ كما كُتب: الدالّةُ من الملفّ المرقَّع بالرقعة 080.
//
// كان في الواجهة اليمينيّة يُعرض ‎/http://example.com‎، وشرطتُه الأخيرةُ في أوّله.
//
// الاستعمال: node --experimental-strip-types tests/apply/link_address.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const FILE = 'src/vs/workbench/contrib/url/browser/trustedDomainsValidator.ts';
const dir = mkdtempSync(join(tmpdir(), 'mihrab-link-address-'));
after(() => rmSync(dir, { recursive: true, force: true }));
mkdirSync(join(dir, dirname(FILE)), { recursive: true });
cpSync(join(HERE, 'snapshot', FILE), join(dir, FILE));
const git = (...args) => execFileSync('git', ['-c', 'core.autocrlf=false', ...args], { cwd: dir, stdio: ['ignore', 'pipe', 'pipe'] });
git('init', '-q');
git('apply', join(ROOT, 'patches', 'core', '080-external-link-address.patch'));

const source = readFileSync(join(dir, FILE), 'utf8').replaceAll('\r\n', '\n');
const start = source.indexOf('export function toDisplayLink('), end = source.indexOf('\n}\n', start);
assert.ok(start >= 0 && end > start, 'لا دالّةَ toDisplayLink في الملفّ المرقَّع');
const toDisplayLink = new Function(`${stripTypeScriptTypes(source.slice(start + 'export '.length, end + 3))}\nreturn toDisplayLink;`)();

// العلاماتُ مكتوبةً لتُقرأ: ⟨ و⟩ للعزل، و| علامةُ اليسار.
const show = link => toDisplayLink(link).replaceAll('\u2066', '⟨').replaceAll('\u2069', '⟩').replaceAll('\u200e', '|');

test('العنوانُ معزولٌ نصًّا يساريًّا، فتبقى شرطتُه في آخره', () => {
	assert.equal(show('http://example.com/'), '⟨http:|/|/|example.com/|⟩');
});

test('مقاطعُ عربيّةٌ متتاليةٌ بترتيبها: علامةٌ بعد كلّ فاصل', () => {
	assert.equal(show('https://a.b/كتب/شعر?باب=أ&فصل=ب#بيت'), '⟨https:|/|/|a.b/|كتب/|شعر?|باب=|أ&|فصل=|ب#|بيت⟩');
});

test('والمنفذُ بعد نطاقٍ عربيٍّ يبقى بعده', () => {
	assert.equal(show('http://موقع.عربي:8080/a'), '⟨http:|/|/|موقع.عربي:|8080/|a⟩');
});

test('محرفٌ خفيٌّ في العنوان نفسِه يُعرض مرمّزًا', () => {
	assert.equal(show('https://example.com/a\u2069b'), '⟨https:|/|/|example.com/|a%E2%81%A9b⟩');
	for (const hidden of ['\u061c', '\u200e', '\u200f', '\u202a', '\u202e', '\u2066', '\u2067', '\u2069', '\n', '\r', '\u0085', '\u2028', '\u2029', '\u200b']) {
		assert.equal(show(`a${hidden}b`), `⟨a${encodeURIComponent(hidden)}b⟩`);
	}
});

test('ولا يتغيّر حرفٌ يُرى من العنوان', () => {
	const link = 'https://a.b/كتب/$&/$1?x=1&y=$$#z';
	assert.equal(toDisplayLink(link).replace(/[\u2066\u2069\u200e]/g, ''), link);
});

test('والسؤالُ يعرضه بها، والنسخُ على العنوان الأصليّ', () => {
	assert.equal(source.split('toDisplayLink(').length, 3);
	assert.ok(source.includes("\t\t\t\tdetail: toDisplayLink(typeof originalResource === 'string' ? originalResource : formattedLink),\n"));
	assert.ok(source.includes("this._clipboardService.writeText(typeof originalResource === 'string' ? originalResource : resourceUri.toString(true));"));
});
