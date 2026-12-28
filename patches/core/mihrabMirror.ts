/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — نسخةٌ من إعدادات المستخدم وممّا كتبه ولم يحفظه خارج الصفحة: ما يُستعاد وما يُنسخ (الطبقة 3) [PHN-01 · T781 · T805].
 *
 *  منطقٌ وحدَه بلا استيراد، يشغّله ‏tests/apply/phone_mirror.test.mjs. والوصلُ في ‏mihrabSettingsMirror.ts.
 *--------------------------------------------------------------------------------------------*/

/** ما كُتب ولم يُحفظ، بترتيب المنبع نفسِه: ‏unsaved/<المساحة>/<المخطّط>/<البصمة>. */
export const UNSAVED = 'unsaved/';

/** ملفّاتٌ في الصفحة، أو نسختُها على القرص. والاسمُ نسبيّ: ‏settings.json أو snippets/x.code-snippets. */
export interface IMirrorSide {
	list(): Promise<readonly string[]>;
	/** نصُّ الملفّ، أو لا شيءَ إن لم يوجد. وإن تعذّرت قراءتُه يُرمى: لا يُظنّ غائبًا. */
	read(name: string): Promise<string | undefined>;
	write(name: string, text: string): Promise<void>;
	delete(name: string): Promise<void>;
}

/** يعيد إلى الصفحة ما غاب عنها، ولا يمسّ ما فيها. ⇒ ما أُعيد. */
export async function restore(page: IMirrorSide, mirror: IMirrorSide): Promise<string[]> {
	const present = new Set(await page.list()), restored: string[] = [];
	for (const name of await mirror.list()) {
		const text = present.has(name) ? undefined : await mirror.read(name);
		if (text !== undefined) {
			await page.write(name, text);
			restored.push(name);
		}
	}
	return restored;
}

/** ينسخ ما تغيّر في الصفحة. ولا يحذف من النسخة إلّا ما رآه في الصفحة ثمّ غاب: ما غاب من أوّل الأمر قد يكون ضاع. */
export class MirrorCopy {

	private readonly seen = new Map<string, string>();
	private readonly page: IMirrorSide;
	private readonly mirror: IMirrorSide;

	constructor(page: IMirrorSide, mirror: IMirrorSide) {
		this.page = page;
		this.mirror = mirror;
	}

	async run(): Promise<void> {
		const now = new Set(await this.page.list());
		for (const name of now) {
			const text = await this.page.read(name);
			if (text === undefined) {
				now.delete(name); // حُذف بين العدّ والقراءة
			} else if (this.seen.get(name) !== text) {
				if (this.seen.has(name) || await this.mirror.read(name) !== text) {
					await this.mirror.write(name, text);
				}
				this.seen.set(name, text);
			}
		}
		for (const name of [...this.seen.keys()]) {
			if (!now.has(name)) {
				await this.mirror.delete(name);
				this.seen.delete(name);
			}
		}
	}
}

/**
 * علامةٌ في مخزن الصفحة نفسِه مع ما يُنسخ: إن غابت والنسخةُ موجودةٌ فالمخزنُ ضاع، أو فُتح غيرُه فارغًا. ‏restored: أُعيد إليه ما ضاع ولم يُقَل
 * لصاحبه بعد.
 */
export type MirrorMark = 'restored' | 'copied';

export interface IMirrorPlace {
	marked(): Promise<MirrorMark | undefined>;
	mark(mark: MirrorMark): Promise<void>;
	/** مجلّدُ النسخة. */
	exists(): Promise<boolean>;
	create(): Promise<void>;
	/** تُفتح الصفحةُ من جديد. و«لا» إن فُتحت مرّتين ولم يبقَ ما أُعيد: مخزنٌ في الذاكرة. */
	reopen(): boolean;
}

export interface IOpenedMirror {
	readonly copy: MirrorCopy;
	readonly lost: boolean;
	/** أفي الصفحة إعداداتٌ بعد الضياع؟ لا ما أُعيد الآن: قد يكون أُعيد في فتحٍ قبله أُغلق في وسطه. */
	readonly settings: boolean;
	/** ما عاد ولم يُحفظ، بأسمائه، وقد قرأه المحرّرُ عند الإقلاع. */
	readonly unsaved: readonly string[];
}

/**
 * يعيد ما ضاع ثمّ ينسخ. وقد يُغلق التطبيقُ عند أيّ خطوةٍ منها، فيكمل الفتحُ التالي ويقول ما وقع.
 * والمحرّرُ يقرأ ما لم يُحفظ عند الإقلاع وحدَه: فإن أُعيد شيءٌ منه فُتحت الصفحةُ من جديد. ⇒ لا شيءَ إن كانت ستُفتح.
 */
export async function openMirror(page: IMirrorSide, mirror: IMirrorSide, place: IMirrorPlace): Promise<IOpenedMirror | undefined> {
	const mark = await place.marked(), gone = !mark && await place.exists(), lost = gone || mark === 'restored';
	let seen = lost; // ما عاد في فتحٍ قبله قرأه المحرّرُ عند إقلاعه، وما عاد الآن لم يقرأه
	if (gone) {
		if ((await restore(page, mirror)).some(isUnsaved)) {
			await place.mark('restored'); // بعد أن تمّت الإعادة: من أُغلق تطبيقُه في وسطها تُعاد له من جديد
			if (place.reopen()) {
				return undefined;
			}
			seen = false;
		}
	} else if (!mark) {
		await place.mark('copied'); // قبل أن يوجد المجلّد: من أُغلق تطبيقُه في أوّل نسخةٍ لا يقال له إنّ بياناته تلفت
	}
	const here = await page.list();
	if (mark) { // المخزنُ هو الذي نُسخ منه، فما غاب عنه حُفظ أو تُرك قبل أن تلحق به النسخة: لو بقي لعاد نصٌّ قديمٌ فوق المحفوظ
		for (const name of (await mirror.list()).filter(isUnsaved)) {
			if (!here.includes(name)) {
				await mirror.delete(name);
			}
		}
	}
	const copy = new MirrorCopy(page, mirror);
	await place.create();
	await copy.run();
	if (lost) {
		await place.mark('copied');
	}
	return { copy, lost, settings: lost && !here.every(isUnsaved), unsaved: seen ? here.filter(isUnsaved) : [] };
}

function isUnsaved(name: string): boolean {
	return name.startsWith(UNSAVED);
}

export interface ILoss {
	readonly settings: boolean;
	/** ما عاد ولم يُحفظ في المجلّد المفتوح: عددُه. */
	readonly here: number;
	/** وفي مجلّدٍ غيره. */
	readonly elsewhere: boolean;
	readonly projects: boolean;
	/** مجلّدٌ مفتوحٌ ينتظر الثقة. */
	readonly untrusted: boolean;
}

/** ما يقال لمن ضاع تخزينُه. ولا يُذكر المشروعُ إلّا وقد وُجد في مجلّده. */
export function lossMessage({ settings, here, elsewhere, projects, untrusted }: ILoss): string {
	const unsaved = here > 0 || elsewhere;
	return [
		unsaved ? `تلفت بيانات محراب، فاستُعيد${settings ? 'ت' : ''} من نسخة محفوظة ${settings ? 'إعداداتك و' : ''}ما كتبته ولم تحفظه.`
			: settings ? 'تلفت بيانات محراب، فاستُعيدت إعداداتك من نسخة محفوظة.' : 'تلفت بيانات محراب، ولم توجد إعدادات محفوظة تُستعاد.',
		...here === 1 ? ['احفظه الآن.']
			: here === 2 ? ['عاد نصان لم يُحفظا، فاحفظهما الآن.']
				: here > 10 ? [`عاد ${here} نصًا لم يُحفظ، فاحفظها الآن.`]
					: here ? [`عادت ${here} نصوص لم تُحفظ، فاحفظها الآن.`] : [],
		...elsewhere ? ['وما كتبته في مجلد آخر تجده حين تفتحه.'] : [],
		...projects ? [unsaved ? 'مشاريعك في مكانها.' : 'مشاريعك في مكانها، لكن ما كتبته ولم تحفظه ربما ضاع.'] : unsaved ? [] : ['وما لم تحفظه ربما ضاع.'],
		...untrusted ? ['وعند التشغيل سيسألك محراب هل تثق بالمجلد.'] : [],
	].join(' ');
}
