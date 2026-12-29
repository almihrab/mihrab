/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — لكلّ علامة تبويبٍ في المتصفّح نافذتُها (الطبقة 3) [WEB-03 · T658].
 *
 *  المنبعُ يعطي كلَّ نافذةٍ بلا مجلّدٍ المعرّفَ نفسَه، والنصوصُ غيرُ المحفوظة تُخزَّن باسمه: فعلامتان تكتبان في ‏Untitled-1
 *  الواحد، وتجاهلُ النصّ في إحداهما يحذف نصَّ الأخرى. فلكلّ علامةٍ حيّةٍ معرّفٌ يحجزه قفلُ المتصفّح (‏Web Locks) ما دامت حيّة.
 *
 *  بلا استيراد: يشغّله ‏tests/apply/tab_window.test.mjs كما هو. والاسترجاعُ في ‏mihrabTabRecovery.ts.
 *--------------------------------------------------------------------------------------------*/

/** معرّفُ المنبع نفسُه (‏UNKNOWN_EMPTY_WINDOW_WORKSPACE): فالعلامةُ الأولى تقرأ ما كُتب قبل هذه الرقعة بلا ترحيل. */
export const FIRST_TAB = 'empty-window';
const TAB_ID = /^empty-window(-\d+)?$/;
const LOCK = 'mihrab.tab.';
const MINE = 'mihrab.tabWindow';
const USED = 'mihrab.tabWindow.used.';
/** تكتبه ‏web/boot.js أوّلَ ما تبدأ الصفحة، قبل تحميل الحزمة: علامةٌ يُعاد تحميلُها، وقفلُها خالٍ إلى أن تعمل. */
const BACK = 'mihrab.tabWindow.back.';
/** نُقلت نصوصُها إلى علامةٍ أخرى. */
const MOVED = 'mihrab.tabWindow.moved.';
/** تكتبه ‏web/boot.js في علامةٍ فتحها أمرُ «نافذة جديدة»: معرّفُ العلامة التي فتحتها [T746]. */
const OPENER = 'mihrab.tabWindow.opener';
/** علامةٌ مغلقةٌ فيها ما لا يُنقل (دفترٌ مثلًا): لا يعود إلّا بمعرّفها، فتأخذه أوّلُ علامةٍ يفتحها صاحبُه [T746]. */
const KEEPS = 'mihrab.tabWindow.keeps.';

/**
 * إعادةُ التحميل تحرّر القفلَ مع الصفحة القديمة، فيُسأل عنه مرّات. والعلامةُ المكرَّرة تحمل المعرّفَ نفسَه وصاحبُه حيّ، فلا يطول ذلك.
 * والعبرةُ بجواب المتصفّح لا بالوقت: على جهازٍ مشغولٍ قد يتأخّر الجوابُ ثانية، ولا يعني ذلك أنّ القفلَ مأخوذ.
 */
const RELOAD_TRIES = 6;
const RELOAD_WAIT = 100;
/** إن لم يُجب المتصفّحُ عن الأقفال أقلع المحرّرُ كما كان. */
const GIVE_UP = 3000;
/** أطولُ ما يُنتظر تحميلُ علامةٍ قالت إنّها عائدة. */
const LOADING = 60000;
/** بين مغادرة الصفحة وأوّلِ ما تقول إنّها عائدة. */
const LEAVING = 5000;

type Lock = object | null;
export interface ITabLocks {
	request(name: string, options: { ifAvailable?: boolean }, callback: (lock: Lock) => Promise<unknown> | undefined): Promise<unknown>;
}
export interface ITabStorage {
	readonly length: number;
	key(index: number): string | null;
	getItem(key: string): string | null;
	setItem(key: string, value: string): void;
	removeItem(key: string): void;
}
export interface ITabEnvironment {
	readonly locks: ITabLocks | undefined;
	/** ما يخصّ العلامةَ ويبقى بعد إعادة تحميلها. */
	readonly session: ITabStorage;
	/** ما تشترك فيه العلامات. */
	readonly shared: ITabStorage;
	now(): number;
}

/** مضى أقلُّ من ‏`limit`. وساعةٌ رجعت إلى الوراء تعطي فرقًا سالبًا: لا يُعدّ قريبًا، وإلّا حُبست النصوصُ حتّى تلحق. */
function isWithin(elapsed: number, limit: number): boolean {
	return elapsed >= 0 && elapsed < limit;
}

/** اسمُ ملفٍّ يسعه سطرٌ من رسالةٍ على هاتفٍ عرضُه 360، وامتدادُه باقٍ. قِيس: 14 حرفًا لاتينيًّا، ولو كبيرة، أو 17 عربيًّا. */
export function shortName(name: string): string {
	const letters = [...name];
	const dot = letters.lastIndexOf('.');
	const extension = dot > 0 && letters.length - dot <= 6 ? letters.slice(dot) : [];
	const stem = letters.slice(0, letters.length - extension.length).join('');
	const limit = /[\u0600-\u06ff]/.test(stem) && !/[a-z]/i.test(stem) ? 17 : 14;
	return letters.length <= limit ? name : letters.slice(0, limit - 1 - extension.length).join('').trimEnd() + '…' + extension.join('');
}

export function isTabId(id: string): boolean {
	return TAB_ID.test(id);
}

export class TabWindows {

	private readonly environment: () => ITabEnvironment;
	private _id: string | undefined;
	private _isNew = false;
	private _opener: string | undefined;

	constructor(environment: () => ITabEnvironment) {
		this.environment = environment;
	}

	/** معرّفُ هذه العلامة، أو ‏`undefined` حيث لا عزل: متصفّحٌ بلا أقفال، أو نافذةٌ على مجلّد. */
	get id(): string | undefined { return this._id; }

	/** علامةٌ فُتحت الآن أو كُرّرت، أو عادت وقد نُقلت نصوصُها. لا كلُّ علامةٍ أُعيد تحميلُها. */
	get isNew(): boolean { return this._isNew; }

	/** فتحها أمرُ «نافذة جديدة» الآن: معرّفُ صاحبتها، أو نصٌّ فارغٌ إن لم يُعرف. و‏`undefined` لغيرها، ولها بعد إعادة تحميلها [T746]. */
	get opener(): string | undefined { return this._opener; }

	/** يحجز معرّفَ العلامة قبل أن يُقرأ أيُّ تخزين. لا يرمي ولا يوقف الإقلاع: عند أيّ عطبٍ يبقى المعرّفُ المشترك. */
	async claim(): Promise<string> {
		let gaveUp = false;
		const claimed = this.doClaim(() => gaveUp).catch(() => undefined);
		const id = await Promise.race([claimed, new Promise<undefined>(resolve => setTimeout(resolve, GIVE_UP))]);
		gaveUp = true;
		this._id = id;
		return id ?? FIRST_TAB;
	}

	private async doClaim(gaveUp: () => boolean): Promise<string | undefined> {
		const { locks, session, shared } = this.environment();
		if (!locks) {
			return undefined;
		}

		const mine = session.getItem(MINE);
		if (mine && isTabId(mine)) {
			for (let n = 0; n < RELOAD_TRIES && !gaveUp(); n++) {
				if (n) {
					await new Promise(resolve => setTimeout(resolve, RELOAD_WAIT));
				}
				if (await this.hold(locks, mine, gaveUp)) {
					this._isNew = shared.getItem(MOVED + mine) !== null;
					this.settle(mine);
					return mine;
				}
			}
			shared.removeItem(BACK + mine); // كتبناه نحن في ‏web/boot.js، ولن نعود إليه
		}

		const opener = session.getItem(OPENER);
		for (const id of opener === null ? this.candidates() : this.unused()) {
			if (gaveUp()) {
				return undefined;
			}
			if (id !== mine && await this.hold(locks, id, gaveUp)) {
				session.setItem(MINE, id);
				session.removeItem(OPENER);
				this._opener = opener ?? undefined;
				this._isNew = true;
				this.settle(id);
				return id;
			}
		}

		return undefined;
	}

	private settle(id: string): void {
		const { shared } = this.environment();
		shared.removeItem(BACK + id);
		shared.removeItem(MOVED + id);
		shared.removeItem(KEEPS + id);
		this.touch(id);
	}

	private isLoading(id: string): boolean {
		const { shared, now } = this.environment();
		return isWithin(now() - (Number(shared.getItem(BACK + id)) || 0), LOADING);
	}

	/** قفلُها خالٍ، لكنّها غادرت الآن أو تُحمَّل: قد يكون صاحبُها أعاد تحميلَها، فلا تُعدّ مغلقة. */
	mayReturn(id: string): boolean {
		return this.isLoading(id) || isWithin(this.environment().now() - this.lastUsed(id), LEAVING);
	}

	/** تقوله العلامةُ إن عادت: نصُّها في علامةٍ أخرى. */
	markMoved(id: string): void {
		this.environment().shared.setItem(MOVED + id, '1');
	}

	/** بقي فيها ما لا يُنقل. ولولا هذا لدفنته معرّفاتُ «نافذة جديدة»، وكلٌّ منها أحدثُ منه. */
	keep(id: string): void {
		try {
			this.environment().shared.setItem(KEEPS + id, '1');
		} catch {
			// تخزينٌ ممتلئ: يبقى ترتيبُ الاستعمال
		}
	}

	/** ما فيها ما لا يُنقل، ثمّ آخرُ علامةٍ استُعملت، فيعود محتواها كاملًا. ثمّ الأولى، ثمّ أوّلُ رقمٍ خالٍ. ولا يؤخذ معرّفُ علامةٍ تُحمَّل. */
	private *candidates(): Iterable<string> {
		const { shared } = this.environment();
		const seen = new Set<string>();
		for (let i = 0; i < shared.length; i++) {
			const key = shared.key(i);
			for (const prefix of [USED, KEEPS]) { // وقتُ الاستعمال قد يضيع في تخزينٍ ممتلئ
				if (key?.startsWith(prefix) && isTabId(key.substring(prefix.length))) {
					seen.add(key.substring(prefix.length));
				}
			}
		}
		const used = [...seen].map(id => ({ id, time: this.lastUsed(id), keeps: shared.getItem(KEEPS + id) !== null }));
		for (const { id } of used.sort((a, b) => Number(b.keeps) - Number(a.keeps) || b.time - a.time)) {
			if (!this.isLoading(id)) {
				yield id;
			}
		}
		for (let n = 1; ; n++) {
			const id = n === 1 ? FIRST_TAB : `${FIRST_TAB}-${n}`;
			if (!seen.has(id) && !this.isLoading(id)) {
				yield id;
			}
		}
	}

	/**
	 * لأمر «نافذة جديدة» [T746]: معرّفٌ لم يُستعمل قطّ، فلا يعود فيها ما كان في علامةٍ أُغلقت. ولا يؤخذ الأوّل: قد يكون فيه ما كُتب
	 * قبل هذه الرقعة، ولا وقتَ استعمالٍ له.
	 */
	private *unused(): Iterable<string> {
		const { shared } = this.environment();
		for (let n = 2; ; n++) {
			const id = `${FIRST_TAB}-${n}`;
			if (!this.lastUsed(id) && shared.getItem(KEEPS + id) === null && !this.isLoading(id)) {
				yield id;
			}
		}
	}

	/**
	 * يحجز القفلَ إلى أن تُغلق الصفحة: الوعدُ المُعاد لا يُحَلّ أبدًا. وما وصل بعد اليأس يُترَك.
	 * ومتصفّحٌ يرفض الأقفالَ نفسَها ليس قفلًا مأخوذًا: لو عُدّ كذلك لجُرّبت الأرقامُ بلا نهايةٍ وتجمّدت الصفحة.
	 */
	private hold(locks: ITabLocks, id: string, gaveUp: () => boolean): Promise<boolean> {
		return new Promise<boolean>((resolve, reject) => {
			locks.request(LOCK + id, { ifAvailable: true }, lock => {
				const held = !!lock && !gaveUp();
				resolve(held);
				return held ? new Promise(() => { }) : undefined;
			}).catch(reject);
		});
	}

	/** وقتُ آخر استعمال، لترتيب العلامات المغلقة: التخزينُ نفسُه لا يحفظ وقتًا بعد إعادة التحميل. */
	touch(id = this._id): void {
		if (id) {
			try {
				const { shared, now } = this.environment();
				shared.setItem(USED + id, String(now()));
			} catch {
				// تخزينٌ ممتلئٌ أو محجوب: يضيع الترتيبُ وحدَه
			}
		}
	}

	/** متى استُعملت علامةٌ آخرَ مرّة، أو صفرٌ إن لم يُعرف. */
	lastUsed(id: string): number {
		return Number(this.environment().shared.getItem(USED + id)) || 0;
	}

	/** يشغّل العملَ وقفلُ علامةٍ مغلقةٍ معه، فلا تأخذها علامةٌ أخرى أثناءه. ويعيد ‏`false` إن كانت حيّة، ومنها علامتُه هو. */
	async withClosedTab(id: string, run: () => Promise<void>): Promise<boolean> {
		const { locks } = this.environment();
		if (!locks || !this._id) {
			return false;
		}
		let closed = false;
		await locks.request(LOCK + id, { ifAvailable: true }, async lock => {
			if (lock) {
				closed = true;
				await run();
			}
		});
		return closed;
	}
}

export const tabWindows = new TabWindows(() => ({
	locks: globalThis.navigator?.locks as ITabLocks | undefined,
	session: globalThis.sessionStorage,
	shared: globalThis.localStorage,
	now: () => Date.now(),
}));

/** يبدّل معرّفَ النافذة الفارغة وحدَه: ما فُتح على مجلّدٍ أو ملفّ مساحةٍ يبقى معرّفُه. */
export async function claimTabWindow<T extends { readonly id: string }>(workspace: T): Promise<T> {
	return workspace.id === FIRST_TAB ? { ...workspace, id: await tabWindows.claim() } : workspace;
}
