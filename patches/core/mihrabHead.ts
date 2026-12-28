/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — منطقُ رأس الهاتف: ما يظهر فيه، والاسمُ المختصر، وبنودُ لوح النقاط (الطبقة 3) [PHN-01 · T623].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_head.test.mjs بـnode وحدَه. والرأسُ نفسُه في ‏mihrabPhoneHead.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الرأس وعرضُ كلّ زرٍّ فيه: 48 كما في المواصفة (‏ux/الهاتف). */
export const HEAD_HEIGHT = 48;

/** أقلُّ عرضٍ لزرّ الاسم: دونه تنتقل «إعادة» إلى لوح النقاط. */
export const NAME_MIN_WIDTH = 120;

/** ما تحته من المنضدة الآن. */
export interface IHeadState {
	readonly phone: boolean;
	/** الشريطُ الجانبيّ ظاهر، فالشاشةُ له وفيها عنوانُها. */
	readonly sidebar: boolean;
	/** المحرّرُ ظاهر: تخفيه اللوحةُ المكبَّرة، ولها عنوانُها. */
	readonly editor: boolean;
	/** يكتب والهاتفُ بالعرض: لا يبقى فوق لوحة المفاتيح إلّا الشيفرة [T409]. */
	readonly typingWide: boolean;
}

/** رأسٌ واحدٌ لكلّ شاشة: هذا للمحرّر، وللشريط الجانبيّ واللوحة عنوانُهما. */
export function headShown(state: IHeadState): boolean {
	return state.phone && state.editor && !state.sidebar && !state.typingWide;
}

export type HeadButton = 'errors' | 'undo' | 'redo' | 'more';

/** أزرارُ الرأس بعد الاسم. التراجعُ والإعادةُ لما يُكتب فيه: في صفحة الإعدادات وملفٍّ للقراءة لا معنى لهما فيُخفيان ولا يبهتان. */
export function headButtons(width: number, editable: boolean, errors: number): readonly HeadButton[] {
	const all: HeadButton[] = [...(errors > 0 ? ['errors' as const] : []), ...(editable ? ['undo' as const, 'redo' as const] : []), 'more'];
	return width - all.length * HEAD_HEIGHT < NAME_MIN_WIDTH ? all.filter(b => b !== 'redo') : all;
}

/** ينتهي بحرفٍ عربيٍّ يتّصل بما بعده: كلُّها إلّا الألفَ وأخواتِها والدالَ والذالَ والراءَ والزايَ والواوَ والتاءَ المربوطةَ والهمزة. */
const JOINS = /(?![اأإآٱدذرزژوؤةء])[\p{Script=Arabic}ـ]\p{M}*$/u;
const RTL = /[\p{Script=Arabic}\p{Script=Hebrew}]/u;
/** ما يُكتب من اليسار داخل الاسم: حرفٌ ليس عربيًّا ولا عبريًّا، أو رقم. */
const LTR = /(?![\p{Script=Arabic}\p{Script=Hebrew}])[\p{L}\p{N}]/u;
/** أطولُ ما يبقى من الجذع في النصف الثاني. */
const TAIL = 12;

/**
 * الاسمُ نصفين: الأوّلُ يُقصّ بنقاطٍ حين يضيق المكان، والثاني (آخرُ الجذع والامتداد) يبقى. بلا قياسِ نصّ: الورقةُ تقصّ.
 * وكلُّ نصفٍ يُرسم وحدَه، فلا يُقسم ما يتغيّر رسمُه بالقسمة: لا حركةٌ عن حرفها، ولا حرفٌ عربيٌّ عمّا يتّصل به، ولا اسمٌ فيه الاتّجاهان
 * («مشروع_main»)، فذاك يُقصّ من آخره. والامتدادُ ما كان قصيرًا بلا مسافة: عنوانُ الفرق «‏a.json (نسخة العمل)» ليس امتدادًا.
 */
export function splitName(name: string): readonly [string, string] {
	const extension = /(?<=.)\.[\w-]{1,10}$/.exec(name)?.[0] ?? '', whole = name.slice(0, name.length - extension.length), stem = [...whole];
	if (stem.length <= 6 || RTL.test(whole) && LTR.test(whole)) {
		return [name, ''];
	}
	let at = stem.length - 3;
	while (at > 0 && (/\p{M}/u.test(stem[at]) || JOINS.test(stem.slice(0, at).join('')))) {
		at--;
	}
	return at > 0 && stem.length - at <= TAIL ? [stem.slice(0, at).join(''), stem.slice(at).join('') + extension] : [whole, extension];
}

/** عددُ الأخطاء كما يُرى: شكلُه صغيرٌ لا يتّسع لثلاثة أرقام. */
export function errorsText(errors: number): string {
	return errors > 99 ? '+99' : String(errors);
}

/** ما يقوله قارئُ الشاشة لعدد الأخطاء. */
export function errorsLabel(errors: number): string {
	return errors === 1 ? 'خطأ واحد في الملف' : errors === 2 ? 'خطآن في الملف' : `${errors} ${errors % 100 >= 3 && errors % 100 <= 10 ? 'أخطاء' : 'خطأ'} في الملف`;
}

export interface IHeadItem {
	readonly id: string;
	readonly label: string;
	readonly command: string;
}

const REDO: IHeadItem = { id: 'redo', label: 'إعادة', command: 'redo' };
const TEXT: readonly IHeadItem[] = [
	{ id: 'find', label: 'بحث في الملف', command: 'actions.find' },
	{ id: 'symbol', label: 'الانتقال إلى رمز...', command: 'workbench.action.gotoSymbol' },
];
const PLACES: readonly IHeadItem[] = [
	{ id: 'back', label: 'الموضع السابق', command: 'workbench.action.navigateBack' },
	{ id: 'forward', label: 'الموضع التالي', command: 'workbench.action.navigateForward' },
];
const ALL: IHeadItem = { id: 'commands', label: 'كل الأوامر...', command: 'workbench.action.showCommands' };
const CLOSE: IHeadItem = { id: 'close', label: 'إغلاق', command: 'workbench.action.closeActiveEditor' };

/**
 * بنودُ لوح النقاط، مجموعاتٍ بينها فواصل [T623]. والبحثُ والرموزُ لكلّ نصّ، ولو كان للقراءة. ‏`icons` ما كان ظاهرًا أيقوناتٍ في رأس المحرّر (التقسيم، وما تضيفه الإضافات)، و‏`page`
 * قائمتُه صفحةً واحدة: كانت أحدَ عشر بندًا تدفع «إغلاق» تحت حافّة اللوح. والبحثُ والأوامرُ هنا لأنّ التنقّلَ السفليّ يختفي ولوحةُ
 * المفاتيح مفتوحة، والرمزُ بديلُ سطر المسار. و‏`first` ما يجب أن يُرى أوّلًا: المجلّدُ المقيّد، و«الحالة» إن كان فيها تنبيه.
 */
export function headMenu<A>(o: { readonly first: readonly A[]; readonly open: boolean; readonly text: boolean; readonly redoHidden: boolean; readonly icons: readonly A[]; readonly page: readonly A[] }, item: (item: IHeadItem) => A): readonly (readonly A[])[] {
	return [
		o.first,
		[...(o.redoHidden ? [REDO] : []), ...(o.text ? TEXT : [])].map(item),
		o.icons,
		PLACES.map(item),
		[...o.page, item(ALL)],
		o.open ? [item(CLOSE)] : [],
	].filter(group => group.length > 0);
}
