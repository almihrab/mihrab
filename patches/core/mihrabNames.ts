/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — اسمُ الزرّ بالضغط المطوّل: ما يُكتب وأين (الطبقة 3) [PHN-01 · T679].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_mode.test.mjs).
 *  ووصلُه باللمس في ‏mihrabButtonNames.ts.
 *--------------------------------------------------------------------------------------------*/

/** بين الزرّ واسمه: لا يغطّيه الإصبع. */
export const NAME_GAP = 16;

/** أقلُّ ما بين الاسم وحافة الشاشة، وما بينه وبين الزرّ حيث يضيق ما فوقه. */
export const NAME_EDGE = 8;

/** اختصارُ لوحة المفاتيح في آخر الاسم، كما يزيده المنبع: «حفظ (Ctrl+S)». */
const SHORTCUT = /\s*\((?:[^()+]*\+[^()]+|F\d{1,2}|Escape|Delete|Enter)\)$/;

/** الاسمُ بلا اختصاره، وبلا ما يزيده المنبع في سطرٍ ثانٍ عن Alt: لا تُضغط المفاتيحُ على الهاتف. */
export function buttonName(label: string | null): string {
	return (label ?? '').split('\n')[0].replace(SHORTCUT, '').trim();
}

/** مكانُ الاسم على الشاشة: فوق الزرّ في وسطه، ولا يخرج من حافة. وتحته، حيث تغطّيه اليد، إن لم يتّسع ما فوقه. */
export function namePlace(button: { left: number; top: number; width: number; height: number }, name: { width: number; height: number }, screen: { width: number; height: number }): { left: number; top: number } {
	const above = Math.max(NAME_EDGE, button.top - NAME_GAP - name.height);
	const left = button.left + (button.width - name.width) / 2;
	return {
		left: Math.max(NAME_EDGE, Math.min(left, screen.width - NAME_EDGE - name.width)),
		top: above + name.height + NAME_EDGE <= button.top ? above : button.top + button.height + NAME_GAP,
	};
}
