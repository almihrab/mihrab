/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — ما بين الصفحة وتطبيق أندرويد، ولوحةُ المفاتيح والرجوع (الطبقة 3) [PHN-01 · T394].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_shell.test.mjs). ووصلُه بالمنضدة في ‏mihrabPhoneShell.ts،
 *  والطرفُ الآخر ‏android/src/dev/mihrab/android/Shell.java.
 *--------------------------------------------------------------------------------------------*/

/** أوّلُ رسالةٍ من التطبيق إلى الصفحة، ومعها المنفذُ الذي تجري عليه بقيّةُ الرسائل. */
export const SHELL_HELLO = 'mihrab-shell';

/** مفتاحُ السياق: لوحةُ مفاتيح الشاشة مفتوحة. */
export const KEYBOARD_CONTEXT = 'mihrabKeyboardOpen';

/** والصنفُ على حاوية المنضدة. */
export const KEYBOARD_CLASS = 'mihrab-keyboard';

/** ما يرسله التطبيق. */
export type ShellMessage = { readonly type: 'state'; readonly keyboard: boolean; readonly fontScale: number } | { readonly type: 'back' }
	| { readonly type: 'clipboard'; readonly id: number; readonly text: string } | ({ readonly type: 'exported'; readonly id: number } & IExported);

/** كيف انتهى التصدير [T402]. و‏`skipped` ما لا يُنسخ: رابطٌ إلى خارج المشاريع أو إلى مجلّد، وما لا يُقرأ. */
export interface IExported {
	readonly result: 'done' | 'cancelled' | 'failed';
	/** اسمُ الملفّ كما اختاره صاحبُه. */
	readonly name: string;
	readonly files: number;
	readonly skipped: number;
}

/** ⇒ رسالةُ التطبيق، أو ‏undefined لما لا يُعرف: التطبيقُ والصفحةُ يُحدَّثان معًا، فلا يُخمَّن الناقص. */
export function parseShellMessage(data: unknown): ShellMessage | undefined {
	let m: { type?: unknown; keyboard?: unknown; fontScale?: unknown; id?: unknown; text?: unknown; result?: unknown; name?: unknown; files?: unknown; skipped?: unknown } | null;
	try {
		m = JSON.parse(String(data));
	} catch {
		return undefined;
	}
	if (m?.type === 'back') {
		return { type: 'back' };
	}
	if (m?.type === 'state' && typeof m.keyboard === 'boolean' && typeof m.fontScale === 'number' && m.fontScale > 0) {
		return { type: 'state', keyboard: m.keyboard, fontScale: m.fontScale };
	}
	if (m?.type === 'clipboard' && typeof m.id === 'number' && typeof m.text === 'string') {
		return { type: 'clipboard', id: m.id, text: m.text };
	}
	if (m?.type === 'exported' && typeof m.id === 'number' && (m.result === 'done' || m.result === 'cancelled' || m.result === 'failed') && typeof m.name === 'string' && typeof m.files === 'number' && typeof m.skipped === 'number') {
		return { type: 'exported', id: m.id, result: m.result, name: m.name, files: m.files, skipped: m.skipped };
	}
	return undefined;
}

/** أقلُّ ما تقتطعه لوحةُ مفاتيحٍ من الارتفاع. ما دونه شريطُ عنوان المتصفّح حين يظهر (نحو 56). */
export const KEYBOARD_MIN_HEIGHT = 120;

/**
 * لوحةُ المفاتيح في المتصفّح: لا حدثَ لها فيه، فتُعرف من قِصَر النافذة عن أطول ما كانت بعرضها هذا، وفي حقلٍ يُكتب فيه.
 *
 * العرضُ شرطٌ لأنّ التدويرَ يقصّرها. والحقلُ شرطٌ لأنّ قسمةَ الشاشة تقصّرها كذلك، وفيها يبقى الخطأ: من قسم الشاشةَ
 * والمؤشّرُ في حقلٍ حُسبت لوحتُه مفتوحةً حتّى يغادره.
 */
export class KeyboardGuess {

	private width = 0;
	private tallest = 0;

	update(width: number, height: number, editing: boolean): boolean {
		if (width !== this.width) {
			this.width = width;
			this.tallest = 0;
		}
		this.tallest = Math.max(this.tallest, height);
		return editing && this.tallest - height >= KEYBOARD_MIN_HEIGHT;
	}
}

/** أطولُ لمسةٍ وأبعدُها، بوحدة CSS. ما فوقهما ضغطٌ مطوّلٌ أو تمرير. والحدّان من المنبع (‏touch.ts): ما ينقل فيه المؤشّرَ يُكتب عنده. */
export const TAP_MAX_MS = 700, TAP_MAX_MOVE = 30;

/**
 * أيكتب المستخدمُ الآن في محرّرٍ أو طرفيّة؟ أندرويد يفتح اللوحةَ لكلّ حقلٍ يصله المؤشّر، والمنضدةُ تعيد المؤشّرَ إلى المحرّر بعد كلّ
 * أمرٍ وفتحِ ملفّ وقائمة: فيُغطّى نصفُ ما أراد صاحبُه أن يقرأه. فلا يكتب إلّا من لمس النصّ، وحتّى يغلق لوحتَه.
 */
export class TypingIntent {

	typing = false;

	/** ⇒ أهي لمسةٌ يُراد بها الكتابة؟ لا ضغطٌ مطوّلٌ يفتح قائمة، ولا تمرير. */
	touched(ms: number, dx: number, dy: number): boolean {
		const tap = ms <= TAP_MAX_MS && Math.hypot(dx, dy) <= TAP_MAX_MOVE;
		this.typing ||= tap;
		return tap;
	}

	/** لُمس غيرُ النصّ واللوحةُ مغلقة: لمسةٌ سابقةٌ على نصٍّ لا يُكتب فيه لا تفتحها لما يُفتح الآن. */
	elsewhere(): void {
		this.typing = false;
	}

	/** تغيّرت لوحةُ الشاشة، والمؤشّرُ في النصّ أو في قائمةٍ أو غيرهما. والقائمةُ تغلقها ثمّ تعيد المؤشّر، فمن كان يكتب يكمل. */
	keyboard(open: boolean, focus: 'text' | 'menu' | 'other'): void {
		if (open || focus !== 'menu') {
			this.typing = open && focus === 'text';
		}
	}
}

export interface IBackEntry {
	/** مفتوحٌ الآن، فالرجوعُ يغلقه؟ */
	set(open: boolean): void;
	dispose(): void;
}

/**
 * ما يغلقه زرُّ الرجوع. كلُّ شيءٍ يُفتح يسجّل نفسَه برتبته، والرجوعُ يغلق أعلى المفتوح رتبةً. وإن لم يكن مفتوحًا شيءٌ
 * خرج الهاتفُ من التطبيق كما يخرج من غيره.
 */
export class BackActions {

	private readonly entries: { readonly rank: number; readonly close: () => void; open: boolean }[] = [];
	/** أمفتوحٌ شيءٌ الآن؟ */
	any = false;
	private readonly onChange: (any: boolean) => void;

	constructor(onChange: (any: boolean) => void) {
		this.onChange = onChange;
	}

	add(rank: number, close: () => void): IBackEntry {
		const entry = { rank, close, open: false };
		this.entries.push(entry);
		return {
			set: open => {
				entry.open = open;
				this.update();
			},
			dispose: () => {
				const at = this.entries.indexOf(entry);
				if (at >= 0) {
					this.entries.splice(at, 1);
					this.update();
				}
			}
		};
	}

	/** ⇒ هل أُغلق شيء. */
	run(): boolean {
		const top = this.entries.filter(e => e.open).sort((a, b) => b.rank - a.rank)[0];
		top?.close();
		return !!top;
	}

	private update(): void {
		const any = this.entries.some(e => e.open);
		if (any !== this.any) {
			this.any = any;
			this.onChange(any);
		}
	}
}

/** ما يعطيه المتصفّحُ لمن يريد أن يسمع الرجوع: ‏`CloseWatcher`. ولا نوعَ له في المنبع، وليس في كلّ متصفّح. */
export interface ICloseWatcher {
	onclose: (() => void) | null;
	destroy(): void;
}

/**
 * زرُّ الرجوع في متصفّح الهاتف [T424]: بلا هذا يغادر الصفحةَ والقائمةُ مفتوحة. نطلبه ما دام شيءٌ مفتوحًا، ونتركه حين لا يبقى شيء،
 * فيغادر الرجوعُ كما في كلّ صفحة. ويُسمع به رجوعٌ واحد، فيُطلب غيرُه لما بقي تحته.
 */
export class BrowserBack {

	private readonly create: () => ICloseWatcher | undefined;
	private readonly run: () => void;
	private watcher: ICloseWatcher | undefined;
	private any = false;

	constructor(create: () => ICloseWatcher | undefined, run: () => void) {
		this.create = create;
		this.run = run;
	}

	set(any: boolean): void {
		this.any = any;
		if (!any) {
			this.watcher?.destroy();
			this.watcher = undefined;
		} else if (!this.watcher) {
			this.watcher = this.create();
			if (this.watcher) {
				this.watcher.onclose = () => {
					this.watcher = undefined;
					try {
						this.run();
					} finally {
						this.set(this.any);
					}
				};
			}
		}
	}
}

/**
 * رُتَبُ ما يغلقه الرجوع: الأعلى يُغلق أوّلًا. ولوحةُ المفاتيح ليست منها: يغلقها النظامُ قبل أن يبلغنا الرجوع.
 * والشريطُ الجانبيّ واللوحةُ أدناها [T400]: شاشتان تملآن الهاتف (‏T364) لا تظهران معًا إلّا من جلسةٍ سابقةٍ قبل أن يُخفي T364
 * إحداهما، فتُغلق اللوحةُ أوّلًا، وما يُفتح فوقهما يُغلق قبلهما.
 * ولوحُ التلميح [T672] فوقهما ودون لوحة الأوامر والقوائم: عابرٌ يُغلق قبل ما تحته، ولوحةُ الأوامر قد تُفتح فوقه.
 */
export const BackRank = { Sidebar: 20, Panel: 30, Selection: 50, Output: 60, Hover: 70, QuickInput: 90, Menu: 100, Dialog: 110 } as const;

/**
 * أيُفتح هذا نافذةً مستقلّةً يملؤها المحرّر [T982]؟ يفتحها المنبعُ فارغةً ثمّ ينقل إليها المحرّرَ أو الطرفيّة. والتطبيقُ نافذةٌ واحدة:
 * النافذةُ الثانيةُ فيه لا تظهر، فيختفي معها ما نُقل ونصُّه غيرُ المحفوظ. والرابطُ ليس منها: يأتي عنوانُه بعد نافذةٍ بلا خصائص.
 */
export function opensDetachedWindow(url: string | undefined, features: string | undefined): boolean {
	return (!url || url === 'about:blank') && /\bpopup\b/.test(features ?? '');
}

/** اسمُ ما يُصدَّر: الملفُّ باسمه، والمجلّدُ ‏ZIP باسمه ويومِه، فلا تختلط نسختان. ولا يقبل النظامُ في الاسم ما يقبله لينكس. */
export function exportName(names: readonly string[], zip: boolean, day: string): string {
	const name = (names.length === 1 ? names[0] : 'mihrab').replace(/[\\/:*?"<>|]/g, '_');
	return zip ? `${name}-${day}.zip` : name;
}

/** عددُ الملفّات كما يُقال. */
export function filesCount(n: number): string {
	const tail = n % 100;
	return n === 1 ? 'ملفّ واحد' : n === 2 ? 'ملفّان' : tail >= 3 && tail <= 10 ? `${n} ملفّات` : tail >= 11 ? `${n} ملفًّا` : `${n} ملفّ`;
}
