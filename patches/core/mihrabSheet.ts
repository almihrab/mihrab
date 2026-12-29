/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — منطقُ الألواح السفليّة على الهاتف (الطبقة 3) [PHN-01 · T672، T366].
 *
 *  بلا استيرادٍ من المنبع، فيختبره ‏tests/apply/phone_sheet.test.mjs بـnode وحدَه. السحبُ للوح التلميح (‏mihrabHoverSheet.ts) ولوح
 *  القوائم (‏mihrabMenuSheet.ts) والاختيار السريع (‏mihrabQuickSheet.ts)، و‏QuickTyping لهذا وحدَه.
 *--------------------------------------------------------------------------------------------*/

/** حالا اللوح: نصفُ الشاشة حين يُفتح، وكلُّها حين يُسحب إلى أعلى (‏ux/الهاتف). */
export type SheetState = 'half' | 'full';

/** ما يُسحب به المقبضُ ليتغيّر اللوح: كهدف اللمس، فلا تغيّره رعشةُ إصبعٍ في لمسة. */
export const SHEET_DRAG = 48;

/** ارتفاعُ مقبض اللوح ورأسِه: هدفُ لمسٍ 48 على الأقلّ. */
export const SHEET_HANDLE = 48;

/** ما دونه من حركة الإصبع لمسةٌ لا سحب. وما بين اللمسة والسحب (‏SHEET_TAP إلى SHEET_DRAG) لا يغيّر شيئًا: لا يُدرى ما أراد. */
export const SHEET_TAP = 12;

/**
 * ما يصير إليه اللوح بعد سحب المقبض مسافةَ ‏`dy` (موجبةً إلى أسفل): إلى أعلى يملأ الشاشة، وإلى أسفل ينزل من الكلّ إلى النصف
 * ومن النصف يُغلق. وما دون ‏SHEET_DRAG لا يغيّر شيئًا.
 */
export function sheetAfterDrag(state: SheetState, dy: number): SheetState | 'closed' {
	if (dy <= -SHEET_DRAG) {
		return 'full';
	}
	if (dy >= SHEET_DRAG) {
		return state === 'full' ? 'half' : 'closed';
	}
	return state;
}

/** لمسةُ المقبض بلا سحب: تبدّل بين النصف والكلّ، فمن لا يسحب يصل إلى الشاشة كلّها. */
export function sheetAfterTap(state: SheetState): SheetState {
	return state === 'full' ? 'half' : 'full';
}

/** ما يصير إليه اللوحُ حين يُرفع الإصبعُ عن المقبض بعد حركةٍ ‏`dy`: لمسةٌ تبدّل، وسحبٌ يكبّر أو يصغّر أو يُغلق. */
export function sheetAfterRelease(state: SheetState, dy: number): SheetState | 'closed' {
	return Math.abs(dy) < SHEET_TAP ? sheetAfterTap(state) : sheetAfterDrag(state, dy);
}

/** أتنفتح لوحةُ المفاتيح للاختيار السريع (‏mihrabQuickSheet.ts): لما يُكتب فيه دائمًا، ولما يُختار منه بعد أن يُلمس حقلُه، حتّى يُغلق [T366]. */
export class QuickTyping {

	private typing = false;

	touched(): void {
		this.typing = true;
	}

	/** فُتح لوحٌ أو حلّ محلّ لوحٍ لم يُغلق: من كتب «>» في «الانتقال إلى ملفّ» تتبدّل قائمتُه وهو يكتب. ⇒ أتنفتح. */
	shown(input: boolean): boolean {
		return input || this.typing;
	}

	hidden(): void {
		this.typing = false;
	}
}

/** ما يُقرأ خافتًا في حقل لوحة الأوامر حتّى يُلمس: لوحةُ المفاتيح مغلقة، وفي الحقل «>» فلا يظهر فيه نصُّ المنبع الخافت [T917]. */
export const COMMAND_HINT = 'المس هنا لتبحث عن أمر';

/** ما يُكتب بعد «>» في حقلٍ فيه ‏`value`، أو لا شيء: لغير الأوامر نصُّه الخافت، ومن بدأ يكتب لا يحتاجه. */
export function commandHint(value: string | undefined, keyboard: boolean): string | undefined {
	return value === '>' && !keyboard ? COMMAND_HINT : undefined;
}
