/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مكانُ الشريط السفليّ على الهاتف (الطبقة 3) [PHN-01 · T363].
 *
 *  المنضدةُ تملأ النافذةَ كلَّها، فما وُضع في أسفلها غطّى آخرَ المحرّر. وتخطيطُها (‏layout.ts) يطرح من ارتفاعها ما يُحجز هنا،
 *  وهو صفرٌ في كلّ ما ليس هاتفًا. والمكانُ واحد: صفُّ المفاتيح ولوحةُ الشاشة مفتوحة، والتنقّلُ وهي مغلقة.
 *--------------------------------------------------------------------------------------------*/

/** المحجوزُ متغيّرَ CSS على حاوية المنضدة: يرتفع به ما يطفو فوق أسفلها، كالإشعارات. */
export const PHONE_BAR_VARIABLE = '--mihrab-phone-bar';

/** ما يلزم من ‏`IWorkbenchLayoutService`، مكتوبًا هنا ليبقى الملفُّ بلا استيراد. */
export interface IPhoneBarHost {
	readonly mainContainer: { readonly style: { setProperty(name: string, value: string): void } };
	layout(): void;
	isRestored(): boolean;
	readonly whenRestored: Promise<void>;
}

const reserved = new Map<string, number>();
let pending = false;

/** يحجز ‏`owner` هذا الارتفاعَ من أسفل المنضدة، أو يتركه بصفر. وتُخطَّط المنضدةُ إن تغيّر المحجوز. */
export function reservePhoneBar(host: IPhoneBarHost, owner: string, height: number): void {
	const before = phoneBarHeight();
	if (height > 0) {
		reserved.set(owner, height);
	} else {
		reserved.delete(owner);
	}
	const now = phoneBarHeight();
	if (now !== before) {
		host.mainContainer.style.setProperty(PHONE_BAR_VARIABLE, `${now}px`);
		// ‏التنقّلُ وصفُّ المفاتيح يُنشآن قبل شبكة المنضدة [T689]، و‏layout() قبلها يرمي فتفشل المساهمة («Unable to create workbench contribution»).
		// وأوّلُ تخطيطٍ يقرأ المتغيّرَ بنفسه (قيس: المحرّرُ فوق التنقّل من أوّل رسم)، وحجزٌ بينه وبين الترميم يُخطَّط له بعد الترميم مرّةً واحدة.
		if (host.isRestored()) {
			host.layout();
		} else if (!pending) {
			pending = true;
			host.whenRestored.then(() => { pending = false; host.layout(); });
		}
	}
}

/** المحجوزُ الآن. الأطولُ لا المجموع: المكانُ واحدٌ يتبادله أصحابُه. و‏`except` لمن يقف فوق غيره فيسأل عمّا تحته. */
export function phoneBarHeight(except?: string): number {
	return Math.max(0, ...[...reserved].filter(([owner]) => owner !== except).map(([, height]) => height));
}
