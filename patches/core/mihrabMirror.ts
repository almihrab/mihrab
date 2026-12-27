/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — نسخةٌ من إعدادات المستخدم خارج الصفحة: ما يُستعاد وما يُنسخ (الطبقة 3) [PHN-01 · T781].
 *
 *  منطقٌ وحدَه بلا استيراد، يشغّله ‏tests/apply/phone_mirror.test.mjs. والوصلُ في ‏mihrabSettingsMirror.ts.
 *--------------------------------------------------------------------------------------------*/

/** ملفّاتُ الإعدادات في الصفحة، أو نسختُها على القرص. والاسمُ نسبيّ: ‏settings.json أو snippets/x.code-snippets. */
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

/** المجلّدُ الذي فيه النسخة، وعلامةٌ في قاعدة الصفحة نفسِها: إن وُجد المجلّدُ وغابت العلامةُ فالقاعدةُ ضاعت. */
export interface IMirrorPlace {
	marked(): boolean;
	mark(): Promise<void>;
	exists(): Promise<boolean>;
	create(): Promise<void>;
}

/** يعيد ما ضاع ثمّ ينسخ. وقد يُغلق التطبيقُ عند أيّ خطوةٍ منها، فيكمل الفتحُ التالي ويقول ما وقع. */
export async function openMirror(page: IMirrorSide, mirror: IMirrorSide, place: IMirrorPlace): Promise<{ copy: MirrorCopy; lost: boolean; settings: boolean }> {
	const lost = !place.marked() && await place.exists();
	if (lost) {
		await restore(page, mirror);
	} else {
		await place.mark(); // قبل أن يوجد المجلّد: من أُغلق تطبيقُه في أوّل نسخةٍ لا يقال له إنّ بياناته تلفت
	}
	const settings = lost && (await page.list()).length > 0; // ما في الصفحة، لا ما أُعيد الآن: قد يكون أُعيد في فتحٍ قبله أُغلق في وسطه
	const copy = new MirrorCopy(page, mirror);
	await place.create();
	await copy.run();
	if (lost) {
		await place.mark(); // بعد أن تمّت الإعادة: من أُغلق تطبيقُه في وسطها تُعاد له من جديد
	}
	return { copy, lost, settings };
}

/** ما يقال لمن ضاع تخزينُه. ولا يُذكر المشروعُ إلّا وقد وُجد في مجلّده، ولا الثقةُ إلّا ومجلّدٌ مفتوحٌ ينتظرها. */
export function lossMessage(settings: boolean, projects: boolean, untrusted: boolean): string {
	return [
		settings ? 'تلفت بيانات محراب، فاستُعيدت إعداداتك من نسخة محفوظة.' : 'تلفت بيانات محراب، ولم توجد إعدادات محفوظة تُستعاد.',
		projects ? 'مشاريعك في مكانها، لكن ما كتبته ولم تحفظه ربما ضاع.' : 'وما لم تحفظه ربما ضاع.',
		...untrusted ? ['وعند التشغيل سيسألك محراب هل تثق بالمجلد.'] : [],
	].join(' ');
}
