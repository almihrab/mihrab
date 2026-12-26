/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الاقتراحاتُ فوق صفّ المفاتيح على الهاتف: ما يُعرض منها وكيف يُختار (الطبقة 3) [PHN-01 · T408].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_suggest.test.mjs). ووصلُه بالمحرّر في ‏mihrabSuggestStrip.ts.
 *--------------------------------------------------------------------------------------------*/

/** أكثرُ ما يُعرض: ما بعده يُبلَغ بحرفٍ آخر أسرعَ من السحب إليه. */
export const SUGGEST_LIMIT = 20;

export interface ISuggestedLabel {
	/** ما يُكتب. */
	readonly label: string;
	/** وتتمّتُه كما في المنبع: ‏`(a, b)` لدالّة. تُقرأ ولا تُكتب. */
	readonly detail: string;
}

/** الاقتراحُ نصٌّ، أو نصٌّ وتتمّتُه. والسطرُ الواحدُ لا يحمل غيرَ سطر. */
export function suggestedLabel(label: string | { readonly label: string; readonly detail?: string }): ISuggestedLabel {
	const [name, detail] = typeof label === 'string' ? [label, ''] : [label.label, label.detail ?? ''];
	return { label: name.replace(/\s+/g, ' ').trim(), detail: detail.replace(/\s+/g, ' ').trim() };
}

/** قائمةُ المنبع: لا تُختار فيها إلّا خطوةً خطوةً من أوّلها. */
export interface ISuggestList {
	selectFirst(): boolean;
	selectNext(): boolean;
}

/** ⇒ هل بلغت القائمةُ هذا الاقتراح، فيُقبل المختارُ فيها. ولو لم تبلغه كُتب غيرُ ما لُمس. */
export function reachSuggestion(list: ISuggestList, index: number, focused: () => number | undefined): boolean {
	list.selectFirst();
	for (let i = 0; i < index; i++) {
		list.selectNext();
	}
	return focused() === index;
}
