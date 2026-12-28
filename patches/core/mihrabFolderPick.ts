/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مجلّدٌ اختير وأُنهيت الصفحةُ قبل أن يُفتح (الطبقة 3) [WEB-03 · T776].
 *
 *  منتقي المجلّد يُخفي الصفحة، والهاتفُ القليلُ الذاكرة قد يُنهيها وهو مفتوح، فتبدأ من جديدٍ بلا مجلّد. فتُترك علامةٌ في
 *  تخزين علامة التبويب ما دام المنتقي مفتوحًا، وإن وُجدت عند الإقلاع فالمجلّدُ لم يُفتح.
 *
 *  بلا استيراد: يشغّله ‏tests/apply/folder_pick.test.mjs كما هو. والرسالةُ في ‏mihrabFolderPickLost.ts.
 *--------------------------------------------------------------------------------------------*/

const PICKING = 'mihrab.folderPick';

/** أطولُ ما يُعدّ قريبًا، من فتح المنتقي: علامةٌ أُعيد فتحُها في الغد لا تقاطع صاحبَها بحوار. */
const RECENT = 30 * 60 * 1000;

export interface IPickStorage {
	getItem(key: string): string | null;
	setItem(key: string, value: string): void;
	removeItem(key: string): void;
}

export class FolderPick {

	private readonly storage: () => IPickStorage;
	private readonly now: () => number;
	/** فُتح منتقٍ في هذه الصفحة. */
	private began = false;

	constructor(storage: () => IPickStorage, now: () => number) {
		this.storage = storage;
		this.now = now;
	}

	/** العلامةُ باقيةٌ ما دام المنتقي مفتوحًا، وتُمحى حين يعود بمجلّدٍ أو بإلغاء. */
	async during<T>(pick: () => Promise<T>): Promise<T> {
		this.began = true;
		try {
			this.storage().setItem(PICKING, String(this.now()));
		} catch { /* تخزينٌ محجوبٌ أو ممتلئ: يُفتح المنتقي بلا علامة */ }
		try {
			return await pick();
		} finally {
			this.forget();
		}
	}

	/** هل أُنهيت الصفحةُ السابقةُ والمنتقي مفتوح؟ تبقى العلامةُ حتّى يجيب صاحبُها: قد تُنهى الصفحةُ ثانيةً قبل ذلك. */
	isLost(): boolean {
		if (this.began) {
			return false; // عاد فاختار قبل أن نسأل: العلامةُ لمنتقٍ في هذه الصفحة
		}
		try {
			const began = this.storage().getItem(PICKING);
			const elapsed = this.now() - Number(began);
			return !!began && elapsed >= 0 && elapsed < RECENT;
		} catch {
			return false;
		}
	}

	forget(): void {
		try {
			this.storage().removeItem(PICKING);
		} catch { /* لم تُكتب */ }
	}
}

export const folderPick = new FolderPick(() => globalThis.sessionStorage, () => Date.now());
