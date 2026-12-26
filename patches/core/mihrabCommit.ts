/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شريطُ الإيداع على الهاتف: ما يفعله زرُّه، وما يقال (الطبقة 3) [PHN-01 · T367].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_commit.test.mjs). والشريطُ في ‏mihrabCommitBar.ts، وما يحتاج
 *  ‏Git في ‏extensions/mihrab-welcome/phone-git.js.
 *--------------------------------------------------------------------------------------------*/

/** المستودعُ الآن كما يعرفه المنبع. */
export interface IRepositoryNow {
	/** ملفّاتٌ فيها تعارض، وملفّاتٌ جُهّزت، وما سواهما من التغييرات. */
	readonly conflicts: number;
	readonly staged: number;
	readonly changed: number;
	readonly message: string;
	/** زرُّ إضافة git: إيداعٌ أو نشرٌ أو مزامنة. وعددُ الإيداعات في الطرفين في عنوانه، ولا يقولهما المنبعُ في موضعٍ غيره. */
	readonly button: { readonly command: string; readonly title: string; readonly enabled: boolean } | undefined;
}

/**
 * اسمُ أمر الإضافة. ما معه معاملاتٌ (وأزرارُ git كلُّها كذلك) يصل باسمٍ مستعارٍ واحدٍ لكلّ الأوامر، واسمُه في أوّل معاملاته: «git.publish /12»
 * (‏extHostCommands.ts: toInternal).
 */
export function commandName(id: string, args: readonly unknown[] | undefined): string {
	const [first] = args ?? [];
	return id.startsWith('__vsc') && typeof first === 'string' ? first.replace(/ \/\d+$/, '') : id;
}

export type Step = 'commit' | 'sync' | 'publish' | 'none';

export interface IStep {
	readonly step: Step;
	/** ما على الزرّ. وبلا خطوةٍ ما يقال مكانَه. */
	readonly label: string;
	/** ما يقال على الزرّ وهو يعمل. */
	readonly doing: string;
	/** ما يمنعها، ويقال حين يُلمس الزرّ. */
	readonly missing?: string;
	/** يعمل الآن بطلبٍ من غير زرّنا، كقائمة المنبع. */
	readonly busy?: boolean;
}

export const NO_MESSAGE = 'اكتب وصفًا قصيرًا أولًا.';
export const CONFLICTS = 'افتح كل ملف فيه تعارض واختر، ثم جهّزه.';
export const OFFLINE = 'لا اتصال. الإيداع يعمل، والدفع ينتظر الشبكة.';
export const CLEAN = 'لا تغييرات. كل عملك مودع.';
export const COMMITTED = 'أُودع على الهاتف';
export const PUSHED = 'وصل عملك إلى GitHub.';
export const PULLED = 'وصل الجديد إلى هاتفك.';

/** «إيداع واحد»، «إيداعين»، «3 إيداعات»، «11 إيداعا»، «100 إيداع». */
function count(n: number, one: string, two: string, few: string, many: string, hundred: string): string {
	const rest = n % 100;
	return n === 1 ? one : n === 2 ? two : `${n} ${rest >= 3 && rest <= 10 ? few : rest >= 11 ? many : hundred}`;
}

const commits = (n: number) => count(n, 'إيداع واحد', 'إيداعين', 'إيداعات', 'إيداعًا', 'إيداع');
const files = (n: number) => count(n, 'ملف واحد', 'ملفان', 'ملفات', 'ملفًا', 'ملف');

const arrow = (title: string, side: 'up' | 'down') => Number(new RegExp(`(\\d+)\\$\\(arrow-${side}\\)`).exec(title)?.[1] ?? 0);

/** زرٌّ واحد: يودع ما دام في المشروع تغيير، ثمّ يدفع أو يسحب أو ينشر. */
export function nextStep(now: IRepositoryNow, online: boolean): IStep {
	const { button } = now, busy = !!button && !button.enabled, offline = online ? undefined : OFFLINE;
	if (now.conflicts) {
		return { step: 'commit', label: 'إيداع', doing: 'يودع…', missing: CONFLICTS };
	}
	// دمجٌ حُلَّ بما كان عندك لا يغيّر ملفًّا، وإيداعُه يُنهيه: يقوله زرُّ المنبع وحدَه.
	if (now.staged || now.changed || button?.command === 'git.commit' && button.enabled) {
		const some = now.staged > 0 && now.changed > 0;
		return { step: 'commit', label: some ? `إيداع المجهز: ${files(now.staged)}` : 'إيداع', doing: 'يودع…', missing: now.message.trim() ? undefined : NO_MESSAGE, busy };
	}
	if (button?.command === 'git.publish') {
		return { step: 'publish', label: 'انشر على GitHub', doing: 'ينشر…', missing: offline, busy };
	}
	if (button?.command === 'git.sync') {
		const push = arrow(button.title, 'up'), pull = arrow(button.title, 'down');
		if (push && pull) {
			return { step: 'sync', label: 'سحب ودفع', doing: 'يسحب ثم يدفع…', missing: offline, busy };
		}
		return push ? { step: 'sync', label: `دفع ${commits(push)}`, doing: 'يدفع…', missing: offline, busy }
			: { step: 'sync', label: `سحب ${commits(pull)}`, doing: 'يسحب…', missing: offline, busy };
	}
	return { step: 'none', label: CLEAN, doing: '' };
}

/** ما يقال حين تتمّ المزامنة: من دفع يهمّه أنّ عملَه وصل، ولو سحب معه. وفرعٌ يُنشر أوّلَ مرّةٍ دفعٌ، ولا سهمَ في عنوانه. */
export function synced(step: IStep['step'], title: string): string {
	return step === 'publish' || arrow(title, 'up') ? PUSHED : PULLED;
}

/** ‏git في مشروعٍ بلا سجلّ. */
export interface INoRepository {
	readonly text: string;
	readonly buttons: readonly (readonly [label: string, command: string])[];
}

const CLONE = ['استنسخ من GitHub', 'mihrab.phoneGit.clone'] as const;

/** ‏`project` مجلّدٌ مفتوحٌ هو مشروع، لا مجلّدُ المشاريع كلِّها ولا لا شيء. */
export function noRepository(project: boolean): INoRepository {
	return project
		? { text: 'هذا المشروع بلا سجل تغييرات. ابدأ السجل لتحفظ مراحل عملك وتعود إليها.', buttons: [['ابدأ السجل', 'mihrab.phoneGit.init'], CLONE] }
		: { text: 'افتح مشروعًا أولًا. لكل مشروع سجله.', buttons: [['افتح مشروعًا', 'workbench.action.files.openFolder'], CLONE] };
}
