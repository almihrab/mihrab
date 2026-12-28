/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — صفوفُ الهاتف (الطبقة 3) [PHN-01 · T401].
 *
 *  يستورده ‏part.ts (عنوانُ الشريط الجانبيّ واللوحة) و‏explorerViewer.ts (صفُّ المستكشف) و‏modernUI.contribution.ts (رأسُ اللوحة) و‏mihrabPhoneMode.ts (صنفُ الحاوية)
 *  و‏mihrabPhoneFiles.ts (زرُّ النقاط)، فيسألون سؤالًا واحدًا يُجاب عند الإقلاع (‏once في mihrabPhone.ts). والثلاثةُ الأولى في
 *  نسخة سطح المكتب كذلك، وعليها ليس هاتفًا (‏isMobile)، فيبقى ما يعطيه المنبع.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../base/browser/window.js';
import { isMobile } from '../../base/common/platform.js';
import { HEAD_HEIGHT } from './mihrabHead.js';
import { isPhone, once, rowSize } from './mihrabPhone.js';

/**
 * أهاتفٌ هذا عند الإقلاع؟ يُحسب مرّةً ثمّ يبقى، ولو صار الجهازُ غيرَ هاتفٍ بعدها. وأوّلُ من يسأل في نسخة الويب استيرادُ
 * mihrabPhoneFiles.ts قبل أن تُبنى المنضدة (ولا يُستورد في نسخة سطح المكتب، و‏isMobile فيها false)، و‏isPhone لا يقرأ
 * إلّا ‏isMobile والشاشة. وشاشةٌ بلا مقاسٍ ساعتَها (صفحةٌ تُحمَّل في الخلفيّة) «ليست هاتفًا» طوال الجلسة: صفوفٌ 22 لا خلل.
 */
export const phoneAtStartup = once(() => isPhone(isMobile, mainWindow.screen));

/** ارتفاعُ صفّ المستكشف ورأسِ اللوحة من جواب الإقلاع (‏rowSize في mihrabPhone.ts، يقيسه phone_mode.test.mjs). */
export function phoneRowSize(upstream: number): number {
	return rowSize(phoneAtStartup(), upstream);
}

/** عنوانُ الشريط الجانبيّ واللوحة بارتفاع رأس المحرّر [T623]: رأسٌ واحدٌ 48 في كلّ شاشة. والورقةُ ‏mihrabPhoneHead.css. */
export function phoneTitleSize(upstream: number): number {
	return phoneAtStartup() ? HEAD_HEIGHT : upstream;
}
