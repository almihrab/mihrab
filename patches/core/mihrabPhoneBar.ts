/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مكانُ ما يقف على حوافّ المنضدة على الهاتف (الطبقة 3) [PHN-01 · T363 · T409].
 *
 *  المنضدةُ تملأ النافذةَ كلَّها، فما وُضع في أسفلها غطّى آخرَ المحرّر. وتخطيطُها (‏layout.ts) يطرح من ارتفاعها ما يُحجز هنا،
 *  وهو صفرٌ في كلّ ما ليس هاتفًا. والمكانُ واحد: صفُّ المفاتيح ولوحةُ الشاشة مفتوحة، والتنقّلُ وهي مغلقة.
 *  وبالعرض لا يُؤخذ من الارتفاع شيء: التنقّلُ عن اليمين، والناتجُ عن اليسار، ويُطرحان من العرض.
 *  ومن يكتب والهاتفُ بالعرض لا يبقى له فوق لوحة المفاتيح إلّا نحو 126: فتُخطَّط المنضدةُ أطولَ من ذلك، ويقع خارج الشاشة ما فوق الشيفرة وما تحتها.
 *--------------------------------------------------------------------------------------------*/

/** المحجوزُ متغيّرَ CSS على حاوية المنضدة: يرتفع به ما يطفو فوق أسفلها، كالإشعارات. */
export const PHONE_BAR_VARIABLE = '--mihrab-phone-bar';

/** الحوافُّ ومتغيّراتُها. ويمينٌ ويسارٌ لا بدايةٌ ونهاية: مكانُ الأصابع لا يتبع اللغة. */
const EDGES = { top: '--mihrab-phone-top', bottom: PHONE_BAR_VARIABLE, right: '--mihrab-phone-right', left: '--mihrab-phone-left' } as const;

export type PhoneEdge = keyof typeof EDGES;

/** ما يلزم من ‏`IWorkbenchLayoutService`، مكتوبًا هنا ليبقى الملفُّ بلا استيراد. */
export interface IPhoneBarHost {
	readonly mainContainer: { readonly clientHeight: number; readonly style: { setProperty(name: string, value: string): void } };
	layout(): void;
	isRestored(): boolean;
	readonly whenRestored: Promise<void>;
}

const reserved = new Map<string, { readonly edge: PhoneEdge; readonly size: number }>();

/** المحجوزُ من حافّة. الأطولُ لا المجموع: المكانُ واحدٌ يتبادله أصحابُه. */
function reservedAt(edge: PhoneEdge, except?: string): number {
	return Math.max(0, ...[...reserved].filter(([owner, r]) => owner !== except && r.edge === edge).map(([, r]) => r.size));
}

let pending = false;

/** ‏يخطّط المنضدةَ الآن، أو بعد الترميم مرّةً واحدة إن لم تُبنَ شبكتُها. */
function relayout(host: IPhoneBarHost): void {
	// ‏التنقّلُ وصفُّ المفاتيح يُنشآن قبل شبكة المنضدة [T689]، و‏layout() قبلها يرمي فتفشل المساهمة («Unable to create workbench contribution»).
	// وأوّلُ تخطيطٍ يقرأ المتغيّرَ بنفسه (قيس: المحرّرُ فوق التنقّل من أوّل رسم)، وحجزٌ بينه وبين الترميم يُخطَّط له بعد الترميم مرّةً واحدة.
	if (host.isRestored()) {
		host.layout();
	} else if (!pending) {
		pending = true;
		host.whenRestored.then(() => { pending = false; host.layout(); });
	}
}

/** يحجز ‏`owner` هذا القدرَ من حافّة المنضدة، أو يتركه بصفر. وله حافّةٌ واحدة، فمن انتقل ترك الأولى. وتُخطَّط المنضدةُ إن تغيّر المحجوز. */
export function reservePhoneBar(host: IPhoneBarHost, owner: string, size: number, edge: PhoneEdge = 'bottom'): void {
	const edges = Object.keys(EDGES) as PhoneEdge[], before = edges.map(e => reservedAt(e));
	if (size > 0) {
		reserved.set(owner, { edge, size });
	} else {
		reserved.delete(owner);
	}
	const changed = edges.filter((e, i) => reservedAt(e) !== before[i]);
	for (const e of changed) {
		host.mainContainer.style.setProperty(EDGES[e], `${reservedAt(e)}px`);
	}
	if (changed.length) {
		relayout(host);
	}
}

/** كم رُفعت المنضدةُ فوق أعلى الشاشة. */
export const PHONE_CUT_VARIABLE = '--mihrab-phone-cut';

let cut = { top: 0, bottom: 0 };

/** منضدةُ من يكتب والهاتفُ بالعرض. */
let tight: IPhoneBarHost | undefined;

/** يُخرج هذا القدرَ من أعلى المنضدة ومن أسفلها عن الشاشة لمن يكتب والهاتفُ بالعرض، أو يعيده بصفرين. و‏`now`: يكتب الآن. */
export function cutPhoneEdges(host: IPhoneBarHost, top: number, bottom: number, now = false): void {
	if (top === cut.top && bottom === cut.bottom && now === !!tight) {
		return;
	}
	tight = now ? host : undefined;
	cut = { top, bottom };
	host.mainContainer.style.setProperty(PHONE_CUT_VARIABLE, `${top}px`);
	relayout(host);
}

/** ما يُطرح من ارتفاع المنضدة: المحجوزُ من أعلاها [T623] ومن أسفلها، إلّا ما خرج عن الشاشة. */
export function phoneTakenHeight(): number {
	return reservedAt('top') + reservedAt('bottom') - cut.top - cut.bottom;
}

/** أقلُّ ارتفاع المحرّر: كما في المنبع (70)، ولا يزيد على ما بقي لمن يكتب والهاتفُ بالعرض [T1195]: وإلّا دخل آخرُه تحت صفّ المفاتيح، ومعه سطرُ المؤشّر. ولا ينزل عنه: يحفظ المحرّرَ من محرّرٍ تحته. ويُحسب حين يُسأل: المحفوظُ يتأخّر عن ارتفاع النافذة. */
export function phoneEditorMinimum(height: number): number {
	return tight ? Math.min(height, Math.max(0, tight.mainContainer.clientHeight - reservedAt('bottom'))) : height;
}

/** المحجوزُ من أسفل الآن. و‏`except` لمن يقف فوق غيره فيسأل عمّا تحته. */
export function phoneBarHeight(except?: string): number {
	return reservedAt('bottom', except);
}

/** المحجوزُ من الجانبين معًا. */
export function phoneSideWidth(except?: string): number {
	return reservedAt('right', except) + reservedAt('left', except);
}
