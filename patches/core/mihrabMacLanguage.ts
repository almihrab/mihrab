/*---------------------------------------------------------------------------------------------
 *  محراب — لغةُ التطبيق على ماك [T313]: متى تُكتب العربيّة، ومتى تُزال، ومتى يُترك اختيارُ صاحب الجهاز.
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/mac_language.test.mjs). ووصلُه بماك في
 *  ‏mihrabMacLanguageMain.ts.
 *--------------------------------------------------------------------------------------------*/

/** لغاتُ التطبيق عند ماك، بالترتيب. تُقرأ من مجال التطبيق، وإن غابت فمن لغات النظام. */
export const LANGUAGES_KEY = 'AppleLanguages';

/** ما كتبه محرابٌ بنفسه، في مجال التطبيق نفسِه. به يُعرف ما كتبناه ممّا اختاره صاحبُ الجهاز في إعدادات ماك. */
export const APPLIED_KEY = 'MihrabAppliedLanguages';

/** يكتبه Electron عند الإقلاع بحسب لغة التطبيق، وتقرؤه الرسائلُ قبل أن يُحدَّث، فتتأخّر تشغيلًا إن لم يُزل مع اللغة. */
export const DIRECTION_KEY = 'NSForceRightToLeftWritingDirection';

/**
 * لغةُ التدقيق الإملائيّ. تتبع لغةَ التطبيق إن لم تُكتب، فتغيب اقتراحاتُ التصحيح بلغة النظام (في المتصفّح المدمج، ونوافذُ محراب
 * بلا تدقيق). والكشفُ عن الخطأ يتعرّف اللغةَ وحدَه في الحالين.
 */
export const SPELLING_KEY = 'NSPreferredSpellServerLanguage';

/** لغةُ التدقيق إن كان محرابٌ هو من كتبها. قيمتُها لغةُ النظام، وقد يختارها صاحبُ الجهاز نفسُه، فلا يُحكم بالقيمة وحدَها. */
export const APPLIED_SPELLING_KEY = 'MihrabAppliedSpelling';

export interface IMacDefaults {
	get(key: string, type: 'array' | 'string'): unknown;
	set(key: string, value: string[] | string): void;
	remove(key: string): void;
	/** في مجال التطبيق نفسِه (لا النظام) لغاتٌ مكتوبة؟ ‏`undefined` إن تعذّرت القراءة. */
	hasOwnLanguages(): Promise<boolean | undefined>;
}

function list(value: unknown): string[] {
	return Array.isArray(value) ? value.filter(v => typeof v === 'string') : [];
}

function isArabic(language: string | undefined): boolean {
	return /^ar(-|$)/i.test(language ?? '');
}

/** لغةُ واجهة محراب عربيّة؟ من ‏`VSCODE_NLS_CONFIG`: ‏`userLocale` هي ما اختاره المستخدم، وإلّا افتراضُ محراب. */
export function isArabicInterface(nlsConfig: string | undefined): boolean {
	try {
		return isArabic(JSON.parse(nlsConfig ?? '').userLocale);
	} catch {
		return false;
	}
}

/**
 * يوافق لغةَ التطبيق عند ماك مع المطلوب، ويسري من التشغيل التالي.
 *
 * اختيارُ صاحب الجهاز لغةً لمحراب في إعدادات ماك لا يُمسّ: قبل أوّل كتابةٍ لنا، وبعدها إن غيّرها. وإطفاءُ الإعداد
 * يزيل ما كتبناه وحدَه، وينسى أنّه غُيّر، فتشغيلُه بعد ذلك بدايةٌ جديدة.
 */
export async function updateMacLanguage(defaults: IMacDefaults, isWanted: () => boolean): Promise<void> {
	const applied = list(defaults.get(APPLIED_KEY, 'array'));
	const current = list(defaults.get(LANGUAGES_KEY, 'array'));
	if (applied.length) {
		const ours = applied.join() === current.join();
		if (ours && isWanted()) {
			return;
		}
		const spelling = defaults.get(APPLIED_SPELLING_KEY, 'string');
		if (spelling) {
			if (defaults.get(SPELLING_KEY, 'string') === spelling) {
				defaults.remove(SPELLING_KEY);
			}
			defaults.remove(APPLIED_SPELLING_KEY);
		}
		if (isWanted()) {
			return;
		}
		if (ours) {
			defaults.remove(LANGUAGES_KEY);
			defaults.remove(DIRECTION_KEY);
		}
		defaults.remove(APPLIED_KEY);
		return;
	}
	if (!isWanted() || isArabic(current[0])) {
		return;
	}
	// قد يُطفأ الإعدادُ أو يسبق استدعاءٌ آخر أثناء القراءة
	if (await defaults.hasOwnLanguages() !== false || !isWanted() || list(defaults.get(APPLIED_KEY, 'array')).length) {
		return;
	}
	const languages = ['ar', ...current.filter(language => !isArabic(language))];
	defaults.set(APPLIED_KEY, languages);
	defaults.set(LANGUAGES_KEY, languages);
	if (languages[1] && !defaults.get(SPELLING_KEY, 'string')) {
		defaults.set(APPLIED_SPELLING_KEY, languages[1]);
		defaults.set(SPELLING_KEY, languages[1]);
	}
}
