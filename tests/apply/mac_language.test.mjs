// ‏[T313] لغةُ التطبيق على ماك: متى تُكتب، ومتى تُزال، ومتى يُترك اختيارُ صاحب الجهاز.
// يشغّل patches/core/mihrabMacLanguage.ts نفسَه (بلا استيراد، فلا يلزمه بناء) على تفضيلاتِ ماك وهميّة:
//   node --experimental-strip-types tests/apply/mac_language.test.mjs
import assert from 'node:assert/strict';
import { statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, 'upstream.json'), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();
const { APPLIED_KEY, APPLIED_SPELLING_KEY, DIRECTION_KEY, isArabicInterface, LANGUAGES_KEY, SPELLING_KEY, updateMacLanguage } = await import(pathToFileURL(join(ROOT, 'patches', 'core', 'mihrabMacLanguage.ts')).href);

/** تفضيلاتُ ماك: مجالُ التطبيق، ومن تحته لغاتُ النظام. */
class Mac {
	constructor(system, own = {}) { this.system = system; this.own = own; this.asked = 0; }
	get(key, type) { return this.own[key] ?? (key === LANGUAGES_KEY ? this.system : type === 'string' ? '' : []); }
	set(key, value) { this.own[key] = value; }
	remove(key) { delete this.own[key]; }
	async hasOwnLanguages() { this.asked++; return LANGUAGES_KEY in this.own; }
}
const on = () => true, off = () => false;

test('نظامٌ غيرُ عربيّ: تُكتب العربيّةُ أوّلًا ثمّ لغاتُه، ومرّةً واحدة', async () => {
	const mac = new Mac(['en-US', 'ar-SA', 'fr-FR']);
	await updateMacLanguage(mac, on);
	const written = { [APPLIED_KEY]: ['ar', 'en-US', 'fr-FR'], [LANGUAGES_KEY]: ['ar', 'en-US', 'fr-FR'], [SPELLING_KEY]: 'en-US', [APPLIED_SPELLING_KEY]: 'en-US' };
	assert.deepEqual(mac.own, written);
	await updateMacLanguage(mac, on);
	assert.deepEqual(mac.own, written);
	assert.equal(mac.asked, 1, 'يُشغَّل defaults في كلّ إقلاع');
});

test('نظامٌ عربيّ، أو إعدادٌ مطفأ: لا يُكتب شيء ولا يُشغَّل defaults', async () => {
	for (const [system, wanted] of [[['ar'], on], [['ar-EG', 'en-US'], on], [['en-US'], off]]) {
		const mac = new Mac(system);
		await updateMacLanguage(mac, wanted);
		assert.deepEqual([mac.own, mac.asked], [{}, 0], `${system}`);
	}
	const mac = new Mac(['arn-CL', 'es-CL']);
	await updateMacLanguage(mac, on);
	assert.deepEqual(mac.own[LANGUAGES_KEY], ['ar', 'arn-CL', 'es-CL'], 'لغةٌ يبدأ رمزُها بـar حُسبت عربيّة');
});

test('من اختار لغةً لمحراب قبلنا فاختيارُه باقٍ، وما تعذّرت قراءتُه لا يُكتب فوقه', async () => {
	const own = { [LANGUAGES_KEY]: ['en-US'] };
	await updateMacLanguage(new Mac(['fr-FR'], own), on);
	assert.deepEqual(own, { [LANGUAGES_KEY]: ['en-US'] });
	const mac = new Mac(['en-US']);
	mac.hasOwnLanguages = async () => undefined;
	await updateMacLanguage(mac, on);
	assert.deepEqual(mac.own, {}, 'كُتب بعد قراءةٍ فاشلة');
});

test('من غيّر اللغةَ بعدنا، أو أعادها إلى لغة النظام، فاختيارُه باقٍ', async () => {
	const applied = ['ar', 'en-US'];
	for (const own of [{ [APPLIED_KEY]: applied, [LANGUAGES_KEY]: ['fr', 'ar', 'en-US'] }, { [APPLIED_KEY]: applied }]) {
		const mac = new Mac(['en-US'], structuredClone(own));
		await updateMacLanguage(mac, on);
		assert.deepEqual(mac.own, own);
	}
});

test('الإطفاء يزيل ما كتبناه ومعه الاتّجاه، ولا يمسّ اختيارَ صاحب الجهاز', async () => {
	const mac = new Mac(['en-US'], { [APPLIED_KEY]: ['ar', 'en-US'], [LANGUAGES_KEY]: ['ar', 'en-US'], [DIRECTION_KEY]: true, [SPELLING_KEY]: 'en-US', [APPLIED_SPELLING_KEY]: 'en-US' });
	await updateMacLanguage(mac, off);
	assert.deepEqual(mac.own, {});
	const chosen = new Mac(['en-US'], { [APPLIED_KEY]: ['ar', 'en-US'], [LANGUAGES_KEY]: ['fr'], [DIRECTION_KEY]: false });
	await updateMacLanguage(chosen, off);
	assert.deepEqual(chosen.own, { [LANGUAGES_KEY]: ['fr'], [DIRECTION_KEY]: false });
	await updateMacLanguage(chosen, on);
	assert.deepEqual(chosen.own[LANGUAGES_KEY], ['fr'], 'اختيارُه ضاع بعد إطفاءٍ وتشغيل');
});

test('التدقيقُ الإملائيّ: يبقى بلغة النظام، ولا يُمسّ ما اختاره صاحبُ الجهاز', async () => {
	// واختيارُه قد يكون لغةَ نظامه نفسَها، فلا يُعرف ما كتبناه من القيمة
	for (const language of ['fr', 'en-US']) {
		const chosen = new Mac(['en-US'], { [SPELLING_KEY]: language });
		await updateMacLanguage(chosen, on);
		assert.equal(chosen.own[SPELLING_KEY], language, 'كُتب فوق اختياره');
		const changed = new Mac(['en-US'], { ...chosen.own, [LANGUAGES_KEY]: ['fr'] });
		await updateMacLanguage(changed, on);
		assert.equal(changed.own[SPELLING_KEY], language, 'تغييرُ لغة محراب أزال اختيارَه للتدقيق');
		await updateMacLanguage(chosen, off);
		assert.deepEqual(chosen.own, { [SPELLING_KEY]: language }, 'الإطفاءُ أزال اختيارَه');
	}
	const later = new Mac(['en-US']);
	await updateMacLanguage(later, on);
	later.own[SPELLING_KEY] = 'fr';
	await updateMacLanguage(later, off);
	assert.deepEqual(later.own, { [SPELLING_KEY]: 'fr' }, 'الإطفاءُ أزال ما اختاره بعدنا');
	const mac = new Mac(['en-US']);
	await updateMacLanguage(mac, on);
	mac.own[LANGUAGES_KEY] = ['fr', 'en-US'];
	await updateMacLanguage(mac, on);
	assert.deepEqual([mac.own[SPELLING_KEY], mac.own[APPLIED_SPELLING_KEY]], [undefined, undefined], 'اختار الفرنسيّةَ لمحراب وبقي تدقيقُنا بالإنجليزيّة');
});

test('إطفاءٌ أثناء القراءة لا يُكتب بعده', async () => {
	let wanted = true;
	const mac = new Mac(['en-US']);
	mac.hasOwnLanguages = async () => { wanted = false; return false; };
	await updateMacLanguage(mac, () => wanted);
	assert.deepEqual(mac.own, {});
});

test('استدعاءان معًا: الثاني لا يقرأ ما كتبه الأوّل لغاتٍ للنظام', async () => {
	const mac = new Mac(['en-US']);
	let writes = 0;
	mac.set = (key, value) => { writes++; mac.own[key] = value; };
	mac.hasOwnLanguages = async () => false;
	await Promise.all([updateMacLanguage(mac, on), updateMacLanguage(mac, on)]);
	assert.deepEqual([mac.own[LANGUAGES_KEY], writes], [['ar', 'en-US'], 4]);
});

test('لغةُ الواجهة من VSCODE_NLS_CONFIG، وما لا يُقرأ ليس عربيًّا', () => {
	for (const [locale, arabic] of [['ar', true], ['ar-SA', true], ['AR', true], ['en', false], ['fr', false], ['arn', false]]) {
		assert.equal(isArabicInterface(JSON.stringify({ userLocale: locale, osLocale: 'ar', resolvedLanguage: 'ar' })), arabic, locale);
	}
	for (const bad of [undefined, '', '{', 'null', '{}']) {
		assert.equal(isArabicInterface(bad), false, `${bad}`);
	}
});
