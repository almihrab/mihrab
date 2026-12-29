/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — ارتفاعُ صفوف الاختيار السريع على الهاتف، ورسالةُ حقل الإدخال فيه (الطبقة 3) [PHN-01 · T366 · T977].
 *
 *  المنبعُ يكتب الارتفاعَ في الشيفرة (‏22، و44 لما تحت اسمه سطر، و30 للعنوان بين الصفوف)، فلا تغيّره ورقة. والقائمةُ في ‏platform لا
 *  تستورد من المنضدة، فتسأل هنا (‏build/patch_phone_mode.py)، وتضع المنضدةُ الجوابَ على الهاتف (‏mihrabQuickSheet.ts). ولا يضعه أحدٌ
 *  في نسخة سطح المكتب، فيبقى ما يعطيه المنبع.
 *  بلا استيراد، فيختبره ‏tests/apply/phone_sheet.test.mjs بـnode وحدَه.
 *--------------------------------------------------------------------------------------------*/

/** أقصرُ صفٍّ يُلمس. */
export const QUICK_ROW_HEIGHT = 48;

/** في المنبع: العنوانُ بين الصفوف، ولا يُلمس فيكبر مع الخطّ وحدَه. والصفُّ ذو السطرين، وهو خطوةُ أقصى القائمة. */
const SEPARATOR_HEIGHT = 30, TWO_LINE_HEIGHT = 44;

/** ما يظهر من الصفّ التالي في المنبع ليُعلم أنّ تحت القائمة غيرَها. */
const PEEK = 6;

/**
 * ارتفاعُ الصفّ على الهاتف وخطُّه بنسبة ‏`scale` (‏textScale في mihrabPhone.ts)، من ارتفاعه في المنبع. وللسطر والسطرين ارتفاعٌ واحد،
 * فتنتهي القائمةُ في نصف صفٍّ أيًّا كانت. وصفُّ الشجرة يأتي مكبَّرًا من ‏FONT، فلا يُضرب ثانية.
 */
export function phoneQuickRow(upstream: number, scale: number): number {
	return upstream === SEPARATOR_HEIGHT ? Math.round(upstream * scale) : Math.max(QUICK_ROW_HEIGHT, Math.round(TWO_LINE_HEIGHT * scale));
}

let size = (upstream: number) => upstream;

/** ما تسأله القائمةُ والشجرة عن كلّ صفّ. */
export function quickRowSize(upstream: number): number {
	return size(upstream);
}

/** وما يظهر من الصفّ التالي: نصفُه على الهاتف، كلوح القوائم. */
export function quickRowPeek(): number {
	const row = size(TWO_LINE_HEIGHT);
	return row === TWO_LINE_HEIGHT ? PEEK : Math.round(row / 2);
}

export function setQuickRowSize(answer: (upstream: number) => number): void {
	size = answer;
}

let keyboard = () => true;

/**
 * ما تحت حقل الإدخال [T977]. المنبعُ يزيد على الشرح «اضغط Enter للتأكيد أو Escape للإلغاء»، ولا مفتاحَ بهذين الاسمين في لوحة الهاتف:
 * فيبقى الشرحُ وحدَه. ونصٌّ فارغٌ لا ‏undefined: ذاك يُبقي رسالةَ الحقل الذي قبله.
 */
export function inputMessage(prompt: string | undefined, upstream: string): string {
	return keyboard() ? upstream : prompt ?? '';
}

/** أخارجَ وضع الهاتف نحن؟ فهناك لوحةُ مفاتيح حاسوب. ولا يضعه أحدٌ في نسخة سطح المكتب، فيبقى نصُّ المنبع. */
export function setInputKeyboard(answer: () => boolean): void {
	keyboard = answer;
}
