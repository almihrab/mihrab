/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — منطقُ «الحالة» على الهاتف: أين يذهب كلُّ بندٍ من شريط الحالة، وباسمٍ يُقرأ (الطبقة 3) [PHN-01 · T623].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_status.test.mjs بـnode وحدَه. والقراءةُ من الشريط في ‏mihrabPhoneStatus.ts.
 *--------------------------------------------------------------------------------------------*/

/** بندٌ في شريط الحالة كما هو مرسوم. */
export interface IStatusItem {
	readonly id: string;
	/** نصُّه الظاهر بلا أيقوناته. */
	readonly text: string;
	/** ما يقوله قارئُ الشاشة. */
	readonly aria: string;
	/** خطأٌ أو تحذيرٌ أو انقطاع: لونُ خلفيّته في المنبع. */
	readonly alert: boolean;
	/** فيه أيقونةٌ تدور: عملٌ جارٍ. */
	readonly busy: boolean;
	/** له أمر. */
	readonly enabled: boolean;
	/** يفعل ما يفعله لمسُه في الشريط. */
	readonly tap: () => void;
}

export const TRUST_ENTRY = 'status.workspaceTrust';
const HOST_ENTRY = 'status.host';
export const NOTIFICATIONS_ENTRY = 'status.notifications';

/**
 * أسماءُ ما لا يُعرف من نصّه وحدَه: «LF» و«UTF-8» على الشريط يعرفها من اعتاد مكانَها، وفي قائمةٍ لا مكانَ لها.
 * وما لا اسمَ له هنا يُكتب كما يقوله لقارئ الشاشة، ومنه ما تضيفه الإضافات.
 */
const NAMES: Readonly<Record<string, string>> = {
	'status.editor.mode': 'لغة الملف',
	'status.editor.encoding': 'الترميز',
	'status.editor.eol': 'نهاية السطر',
	'status.editor.selection': 'المؤشر',
	'status.scm.0': 'الفرع',
	// نصُّه «التخطيط: us»، فيحلّ الاسمُ محلَّ أوّله.
	'status.workbench.keyboardLayout': 'تخطيط لوحة المفاتيح',
};

/** اسمُ المستودع قبل وصف البند في ‏activity.ts: «repo (Git) - النشر إلى GitHub» يختلط فيه الاتّجاهان. */
const SCM = /^\S.*? \([^)]+\) - /;

/** ما يُقرأ من نصّه لا من وصفه: وصفُه إنجليزيّ. وكذلك بنودُ الإضافات: وصفُها أسماءُ الأيقونات ثمّ التلميحُ كلُّه بروابطه. */
const BY_TEXT: ReadonlySet<string> = new Set(['status.editor.indentation']);

/**
 * بنودُ الشريط من عناصرها كما يكتبها المنبع. وكلُّ بندٍ يحمل عنصرَه لا معرّفَه: بندان لإضافةٍ واحدةٍ لهما المعرّفُ نفسه.
 * وما أخفاه صاحبُه من قائمة الشريط يبقى في الصفحة مخفيًّا، فلا يُقرأ.
 */
export function statusItems(elements: Iterable<HTMLElement>): readonly IStatusItem[] {
	return [...elements].filter(e => e.style.display !== 'none').map(e => {
		const label = e.querySelector<HTMLElement>('.statusbar-item-label'); // eslint-disable-line no-restricted-syntax
		return {
			id: e.id,
			text: (label?.textContent ?? '').trim(),
			aria: e.getAttribute('aria-label') ?? '',
			alert: ['error-kind', 'warning-kind', 'offline-kind'].some(kind => e.classList.contains(kind)),
			busy: !!e.querySelector('.codicon-modifier-spin'), // eslint-disable-line no-restricted-syntax
			enabled: e.classList.contains('has-command'),
			tap: () => label?.click(),
		};
	});
}

/** ما فعلُه تلميحٌ مثبَّتٌ على البند نفسِه، ولا يظهر والشريطُ مخفيّ: يُقرأ في الصفحة ولا يُلمس. */
const TOOLTIP_ONLY: ReadonlySet<string> = new Set(['status.languageStatus', 'chat.statusBarEntry', 'codex.statusBarEntry']);

export function statusEnabled(item: IStatusItem): boolean {
	return item.enabled && !TOOLTIP_ONLY.has(item.id);
}

/** و«تنبيه» قبل ما لونُه في الشريط أحمرُ أو أصفر: في القائمة لا لونَ له، ونصُّه قد يكون اسمَ الإضافة وحدَه. */
export function statusLabel(item: IStatusItem): string {
	const name = NAMES[item.id];
	const label = name && item.text ? `${name}: ${item.text.replace(/^[^:]+: /, '')}` : ((BY_TEXT.has(item.id) || !item.id.startsWith('status.') && /\p{L}/u.test(item.text)) && item.text) || item.aria.replace(SCM, '') || item.text;
	return item.alert && label.trim() ? `تنبيه: ${label}` : label;
}

/** ما في صفحة «الحالة»، مجموعاتٍ بينها فواصل: ما يحتاج انتباهًا، فالملفّ، فالباقي. */
export function statusGroups(items: readonly IStatusItem[]): readonly (readonly IStatusItem[])[] {
	// المقيّدُ له درعٌ وبندٌ في لوح النقاط، والإشعاراتُ في «المزيد».
	// و«><» بلا نصٍّ قائمةُ خوادمَ لا يُذهب إليها من هنا، ووصفُه «remote». فإن انقطع الاتّصالُ صار له نصٌّ ولون.
	const page = items.filter(i => i.id !== TRUST_ENTRY && i.id !== NOTIFICATIONS_ENTRY && statusLabel(i).trim() && (i.id !== HOST_ENTRY || i.text || i.alert));
	const alert = page.filter(i => i.alert), calm = page.filter(i => !i.alert);
	const file = (i: IStatusItem) => i.id.startsWith('status.editor.');
	return [alert, calm.filter(file), calm.filter(i => !file(i))].filter(group => group.length > 0);
}

/** عددُ الإشعارات في بندها، بالعربيّة وبلا «0». */
export function notificationsLabel(count: number): string {
	return count > 0 ? `الإشعارات (${count})` : 'الإشعارات';
}
