/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شريطُ التحديد على الهاتف: أزرارُه ومكانُه (الطبقة 3) [PHN-01 · T398].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_selection.test.mjs). ووصلُه بالمحرّر في ‏mihrabSelectionStrip.ts.
 *--------------------------------------------------------------------------------------------*/

/** ارتفاعُ الشريط: خمسون للمس، وحدٌّ فوقه. */
export const STRIP_HEIGHT = 51;

export interface IStripButton {
	readonly label: string;
	/** اسمُه لقارئ الشاشة، إن أبهم وحدَه. */
	readonly name?: string;
	/** وما يصير إليه لحظةً بعد فعله: لا أثرَ آخرَ يقول إنّ النسخ نجح. */
	readonly done?: string;
	/** أمرُ المحرّر. وبلا أمرٍ يحدّد الكلمة. */
	readonly command?: string;
	/** لا يعمل بلا محدَّد: المنبعُ ينسخ السطرَ كلَّه إن لم يُحدَّد شيء، ولا يُرى ما نُسخ. */
	readonly selected?: true;
	/** ولا فيما لا يُكتب فيه. */
	readonly writes?: true;
	/** أوّلُ مجموعة: قبله خطٌّ يفصله. */
	readonly first?: true;
}

export const COPY = 'editor.action.clipboardCopyAction', CUT = 'editor.action.clipboardCutAction', PASTE = 'editor.action.clipboardPasteAction';

/** الأزرارُ من اليمين. أماكنُها لا تتبدّل بما حُدِّد: «سطر» يُلمس مرّاتٍ متتابعة، فلا يتحرّك تحت الإصبع. */
export const STRIP_BUTTONS: readonly IStripButton[] = [
	{ label: 'نسخ', done: 'نُسخ', command: COPY, selected: true },
	{ label: 'قص', done: 'قُصّ', command: CUT, selected: true, writes: true },
	{ label: 'لصق', command: PASTE, writes: true },
	{ label: 'كلمة', name: 'تحديد كلمة', first: true },
	{ label: 'سطر', name: 'تحديد سطر', command: 'expandLineSelection' },
	{ label: 'وسّع', name: 'وسّع التحديد', command: 'editor.action.smartSelect.expand' },
	{ label: 'المزيد', command: 'editor.action.showContextMenu', first: true },
];

export function stripButtonEnabled(button: IStripButton, selected: boolean, writable: boolean): boolean {
	return (selected || !button.selected) && (writable || !button.writes);
}

/** ⇒ الكلمةُ عند هذا العمود، أو أقربُ كلمةٍ إليه في سطره: من لمس فراغًا بين كلمتين يريد إحداهما. */
export function nearestWord<T>(column: number, maxColumn: number, wordAt: (column: number) => T | null): T | null {
	for (let away = 0; away < maxColumn; away++) {
		for (const at of [column + away, column - away]) {
			const word = at >= 1 && at <= maxColumn ? wordAt(at) : null;
			if (word) {
				return word;
			}
		}
	}
	return null;
}

/** أقصرُ محرّرٍ يعلوه الشريط: يبقى فيه سطران. */
export const COVERED_MIN_HEIGHT = 100;

/**
 * ⇒ أعلى الشريط. يعلو آخرَ المحرّر ولا يدفعه، وإلّا قفز النصُّ تحت الإصبع مع كلّ تحديد. ومحرّرٌ قصيرٌ (فوق طرفيّةٍ ولوحةِ مفاتيح)
 * يغطّيه كلَّه: فينزل إلى ما تحته إن وسعه. و`floor` آخرُ ما فوق صفّ المفاتيح.
 */
export function stripTop(editorTop: number, editorBottom: number, floor: number): number {
	const inside = Math.min(editorBottom, floor) - STRIP_HEIGHT;
	return inside - editorTop < COVERED_MIN_HEIGHT - STRIP_HEIGHT && editorBottom + STRIP_HEIGHT <= floor ? editorBottom : inside;
}
