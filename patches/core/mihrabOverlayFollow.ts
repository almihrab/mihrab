/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — موضعُ الطبقة على الهاتف بالحساب (الطبقة 3) [PHN-01 · T888].
 *
 *  صفحةُ الإضافة (المعاينةُ ونحوُها) طبقةٌ فوق المحرّر لا داخله، ويربطها المنبعُ بمكانها بـCSS ‏(‏anchor). ومحرّكُ WebView 134 يسقط
 *  حين تختفي منطقةُ المحرّر وهي مربوطةٌ بها: من فتح معاينةً ثمّ «الملفّات» أُعيد تحميلُ صفحته. فعلى الهاتف يُحسب المكانُ هنا
 *  (‏build/patch_phone_mode.py في overlayLayoutElement.ts). وعلى الحاسوب يبقى ربطُ المنبع.
 *  بلا استيراد، فيختبره ‏tests/apply/phone_mode.test.mjs بـnode وحدَه.
 *--------------------------------------------------------------------------------------------*/

/** صنفُ وضع الهاتف على حاوية المنضدة: ‏PHONE_CLASS في mihrabPhone.ts، وbase لا تستورد منه. */
const PHONE = '.mihrab-phone';

export function followsOnPhone(anchor: HTMLElement): boolean {
	return !!anchor.closest(PHONE);
}

type Box = { readonly left: number; readonly top: number; readonly width: number; readonly height: number };

function place(element: HTMLElement, box: Box): void {
	const style = element.style;
	style.position = 'fixed';
	style.left = `${box.left}px`;
	style.top = `${box.top}px`;
	style.width = `${box.width}px`;
	style.height = `${box.height}px`;
	// ‏WebKit والصفحةُ مكبَّرةٌ بإصبعين: صفرُ ‏fixed ليس صفرَ القياس، فيُضاف الفرق.
	const at = element.getBoundingClientRect(), left = box.left - at.left, top = box.top - at.top;
	if (at.width && (Math.abs(left) >= 0.5 || Math.abs(top) >= 0.5)) {
		style.left = `${box.left + left}px`;
		style.top = `${box.top + top}px`;
	}
}

export class OverlayFollow {

	private readonly root: HTMLElement;
	private readonly content: HTMLElement;
	private anchor: HTMLElement | undefined;
	private clip: HTMLElement | undefined;
	/** آخرُ مكانٍ كان له قياس. */
	private last: Box | undefined;
	private readonly window: Window & typeof globalThis;
	private readonly sizes: ResizeObserver;
	private readonly moved = () => this.update();

	constructor(root: HTMLElement, content: HTMLElement) {
		this.root = root;
		this.content = content;
		this.window = root.ownerDocument.defaultView!;
		this.sizes = new this.window.ResizeObserver(this.moved);
		// ما يتحرّك ولا يتغيّر قياسُه: لوحةٌ في قائمةٍ تُمرَّر، وما انزلق إلى مكانه.
		this.window.addEventListener('scroll', this.moved, true);
		this.window.addEventListener('transitionend', this.moved, true);
	}

	follow(anchor: HTMLElement, clip: HTMLElement | undefined): void {
		if (this.anchor !== anchor || this.clip !== clip) {
			this.anchor = anchor;
			this.clip = clip;
			this.sizes.disconnect();
			this.sizes.observe(anchor);
			if (clip) {
				this.sizes.observe(clip);
			}
		}
		this.update();
	}

	update(): void {
		if (!this.anchor) {
			return;
		}
		const box = this.anchor.getBoundingClientRect();
		// ما اختفى مكانُه يُخفى ولا يُصغَّر: صفحةٌ تُصغَّر إلى لا شيءٍ يضيع موضعُ تمريرها. ولا يبلغها قارئُ الشاشة ولا اللمس.
		const gone = !box.width || !box.height;
		this.root.inert = gone;
		if (!gone) {
			this.last = box;
		}
		if (this.last) {
			place(this.content, this.last); // وللمختفية أيضًا: ‏reapplyLayoutStyles في المنبع تعيد ربطَ CSS
		}
		if (gone) {
			this.root.style.clipPath = 'inset(50%)';
			return;
		}
		if (this.clip) {
			place(this.root, this.clip.getBoundingClientRect());
		} else {
			// بلا قصٍّ لا يكون الجذرُ fixed: لو كان لحبس z-index الصفحة فيه، فتختفي خلف نافذةٍ هي فوقها.
			Object.assign(this.root.style, { position: 'absolute', left: '0px', top: '0px', width: '', height: '' });
		}
		this.root.style.clipPath = this.clip ? 'content-box' : '';
	}

	dispose(): void {
		this.sizes.disconnect();
		this.window.removeEventListener('scroll', this.moved, true);
		this.window.removeEventListener('transitionend', this.moved, true);
	}
}
