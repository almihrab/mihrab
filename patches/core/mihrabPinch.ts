/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — التكبيرُ بإصبعين: كم يكبر الخطّ (الطبقة 3) [PHN-01 · T407].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_mode.test.mjs).
 *  ووصلُه باللمس في ‏mihrabPinchZoom.ts، وحفظُه في ‏mihrabPhoneMode.ts.
 *--------------------------------------------------------------------------------------------*/

/** في تخزين الصفحة على هذا الجهاز، لا في إعداد: الإعداداتُ تُزامَن، فيكبر الخطُّ على الحاسوب. */
export const ZOOM_KEY = 'mihrab.codeZoom';

/** حدّا المستوى: خطُّ المحرّر 13 من 8 إلى 33 تقريبًا، وخطُّ الطرفيّة 11 من 8 إلى 28 [T1188]. وما دونهما لا يُقرأ، وما فوقهما كلمةٌ في السطر. */
export const ZOOM_MIN = -4, ZOOM_MAX = 15;

/** ما يتغيّره البعدُ بين الإصبعين قبل أن يُعدّ تكبيرًا: إصبعان يسحبان لا يثبت ما بينهما. */
export const PINCH_SLOP = 16;

/** نسبةُ الخطّ في مستوى المنبع (‏EditorZoom، وحسابُها في ‏fontInfo.ts). */
export function zoomScale(level: number): number {
	return 1 + level * 0.1;
}

function within(level: number): number {
	return Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, level));
}

/** المحفوظُ كما كُتب: ما لا يُفهم صفر. */
export function storedZoom(text: string | null): number {
	return within(Number(text) || 0);
}

/** تكبيرٌ واحدٌ من أن نزلت الإصبعُ الثانية. الخطُّ بنسبة ما بينهما، بأنصاف المستوى. */
export class Pinch {

	private readonly level: number;
	private readonly first: number;
	private from: number | undefined;

	constructor(level: number, distance: number) {
		this.level = level;
		this.first = distance;
	}

	/** ⇒ المستوى الآن، أو `undefined` ما لم يصر تكبيرًا. ويبدأ العدُّ حيث صار، فلا يقفز الخطّ. */
	move(distance: number): number | undefined {
		if (this.from === undefined && Math.abs(distance - this.first) >= PINCH_SLOP) {
			this.from = distance;
		}
		return this.from === undefined ? undefined : within(Math.round((zoomScale(this.level) * distance / this.from - 1) * 20) / 2);
	}
}
