/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شريطُ التحديد على الهاتف: أزرارُه ومكانُه، وأماكنُ مقبضيه (الطبقة 3) [PHN-01 · T398 · T406].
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

/** أيبقى فوق الشريط سطر؟ في كروم والهاتفُ بالعرض ولوحةُ المفاتيح مفتوحة يغطّي الشريطُ السطرَ الوحيد [T1194]. */
export function stripFits(top: number, editorTop: number, editorBottom: number, line: number): boolean {
	return top >= editorBottom || top - editorTop >= line;
}

/** نصفُ مربّع اللمس حول طرف المحدَّد، وارتفاعُه تحت السطر كلُّه. */
export const HANDLE_REACH = 24, HANDLE_HEIGHT = 40;

/**
 * ⇒ كم يُرفع النصُّ ليظهر سطرُ المؤشّر ومقبضُه فوق الشريط. ‏`top` أعلى السطر و`room` أعلى الشريط، كلاهما من أعلى المحرّر.
 * والهاتفُ بالعرض ولوحةُ المفاتيح مفتوحة [T1194]: لا يسعهما ما بقي، فيقف السطرُ عند أعلى المحرّر ولا يُرفع فوقه.
 */
export function stripScroll(top: number, height: number, handle: number, room: number): number {
	return Math.max(0, Math.min(top + height + handle - room, STRIP_HEIGHT + handle, top));
}

export interface IEditorLayout {
	readonly contentLeft: number;
	readonly minimap: { readonly minimapWidth: number };
}

/** ⇒ بُعدُ الحرف عن يسار المحرّر. المنبعُ يحسبه وعمودُ الأرقام عن اليسار، وهو في محرّرٍ من اليمين عن يمينه. */
export function caretLeft(left: number, layout: IEditorLayout, rtl: boolean): number {
	return rtl ? left - layout.contentLeft + layout.minimap.minimapWidth : left;
}

/** ⇒ إلى أيّ جهةٍ يميل مقبضُ الأوّل ومقبضُ الآخر: إلى خارج المحدَّد، فلا يتراكبان على كلمةٍ قصيرة. */
export function handleSides(start: { top: number; left: number } | null, end: { top: number; left: number } | null, rtl: boolean): ['left' | 'right', 'left' | 'right'] {
	const startsRight = start && end && start.top === end.top && start.left !== end.left ? start.left > end.left : rtl; // كلمةٌ لاتينيّةٌ في سطرٍ من اليمين أوّلُها يسارُها
	return startsRight ? ['right', 'left'] : ['left', 'right'];
}

/**
 * ⇒ كم يبعد أوّلُ المحدَّد وآخرُه كما يُريان عن حيث يحسبهما المنبع في نقطةٍ واحدة: كلمةٌ بغير اتّجاه سطرها يحسب طرفيها عند يسارها، فيتطابق
 * المقبضان ولا يُبلغ أحدُهما. والعربيّةُ في محرّرٍ من اليسار أوّلُها يمينُها، واللاتينيّةُ في محرّرٍ من اليمين آخرُها يمينُها. و`left` و`right`
 * طرفا المرسوم.
 */
export function endShifts(caret: number, left: number, right: number, rtl: boolean): readonly [first: number, last: number] {
	return rtl ? [left - caret, right - caret] : [right - caret, left - caret];
}

/** كم يبتعد الإصبعُ عن حيث أمسك قبل أن يتغيّر المحدَّد: لا يثبت على بكسل، وعند حدّ العربيّة واللاتينيّة يصيب المنبعُ ما وراءه. */
export const HANDLE_SLOP = 8;

/**
 * ⇒ الموضعُ الذي يُرى عند الإصبع. وما بعد طرف النصّ يعدّه المنبعُ أوّلَ السطر أو آخرَه بحسب جهة المحرّر: فمن سحب آخرَ كلمةٍ لاتينيّةٍ
 * في سطرٍ من اليمين فجاوزها قليلًا بلغ أوّلَ السطر، وانقلب المحدَّد. فيُؤخذ أقربُ حرفٍ في الصفّ الذي أصابه المنبع. وعند طرف صفٍّ ملتفٍّ يصيب
 * المنبعُ أوّلَ الصفّ الذي بعده، وهو ما يراد: يُحدَّد الصفُّ كلُّه لا ما تحته.
 */
export function offsetBeside(hit: number, x: number, y: number, pointOf: (offset: number) => { readonly x: number; readonly y: number; readonly height: number } | undefined,
	next: (offset: number) => number | undefined, previous: (offset: number) => number | undefined): number {
	const at = pointOf(hit);
	if (!at || Math.abs(at.y - y) > at.height / 2) {
		return hit;
	}
	// والحرفُ له طرفان، وعند حدّ العربيّة واللاتينيّة لا يحسب المنبعُ إلّا أحدَهما: فما جاور الإصبعَ لم يُجاوَز به النصّ.
	for (const offset of [hit, next(hit), previous(hit)]) {
		const point = offset === undefined ? undefined : pointOf(offset);
		if (point?.y === at.y && Math.abs(point.x - x) < at.height * (offset === hit ? 0.5 : 1)) {
			return hit;
		}
	}
	let best = hit, distance = Math.abs(at.x - x);
	for (const step of [next, previous]) {
		for (let offset = step(hit); offset !== undefined; offset = step(offset)) {
			const point = pointOf(offset);
			if (point?.y !== at.y) { // والسطرُ الملتفُّ صفوف، فلا يُقاس غيرُ صفّه
				break;
			}
			if (Math.abs(point.x - x) < distance) {
				best = offset;
				distance = Math.abs(point.x - x);
			}
		}
	}
	return best;
}

/** ما دونه من الحافة يُمرَّر المحرّر، ولا يزيد على ربع ما يُرى: وإلّا مرّر سطرًا وحيدًا والإصبعُ في وسطه [T1194]. وأكثرُ ما يُمرَّر في الخطوة. */
const EDGE = 24, EDGE_STEP = 24;

/** ⇒ كم يُمرَّر المحرّرُ والإصبعُ هنا: كلّما قرب من الحافة أو جاوزها زاد. */
export function edgeScroll(y: number, top: number, bottom: number): number {
	const edge = Math.min(EDGE, (bottom - top) / 4);
	const over = y < top + edge ? y - (top + edge) : y > bottom - edge ? y - (bottom - edge) : 0;
	return Math.max(-EDGE_STEP, Math.min(EDGE_STEP, Math.round(over / 2)));
}
