/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — التكبيرُ بإصبعين موصولًا باللمس (الطبقة 3) [PHN-01 · T407].
 *
 *  يغيّر مستوى التكبير في المنبع (‏EditorZoom)، وهو فوق كلّ إعدادٍ لحجم الخطّ ولا يُكتب فيه. و‏mihrabPhoneMode.ts يحفظه على
 *  الجهاز ويتبعه بخطّ الطرفيّة. والمحمولُ كلُّه لا الهاتفُ وحدَه: الجهازُ اللوحيُّ يُكبَّر بإصبعين كذلك. وعلى الحاسوب لا مستمع.
 *
 *  ما دامت الإصبعان على الشاشة يُكبَّر ما رُسم كما هو، ويتغيّر الخطُّ مرّةً حين ترتفعان. تغييرُه يستبدل عناصرَ الأسطر، ومنها ما بدأ عليه
 *  اللمس، فلا يبلغنا بعده تحريكٌ ولا رفع.
 *--------------------------------------------------------------------------------------------*/

import { addDisposableListener } from '../../base/browser/dom.js';
import { Gesture } from '../../base/browser/touch.js';
import { mainWindow } from '../../base/browser/window.js';
import { Disposable, DisposableStore, MutableDisposable, toDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { EditorZoom } from '../../editor/common/config/editorZoom.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { Pinch, zoomScale } from './mihrabPinch.js';

/** حيث تُقرأ الشيفرة. لا حقولُ الكتابة الصغيرة: المنبعُ لا يكبّرها. */
const SURFACES = '.editor-instance .monaco-editor, .xterm';

export class MihrabPinchZoom extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPinchZoom';

	private pinch: Pinch | undefined;
	private surface: HTMLElement | undefined;
	private level = 0;
	private readonly until = this._register(new MutableDisposable<DisposableStore>());

	constructor(
		@IWorkbenchLayoutService layoutService: IWorkbenchLayoutService,
		@ICodeEditorService private readonly codeEditorService: ICodeEditorService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// قبل المحرّر والطرفيّة: يسمعان على ما تحت الحاوية وعلى الصفحة.
		const root = layoutService.mainContainer, first = { capture: true, passive: false };
		this._register(addDisposableListener(root, 'touchstart', (e: TouchEvent) => this.start(e), first));
		this._register(addDisposableListener(root, 'touchmove', (e: TouchEvent) => this.move(e), first));
		this._register(addDisposableListener(root, 'touchend', (e: TouchEvent) => this.end(e), first));
		this._register(addDisposableListener(root, 'touchcancel', (e: TouchEvent) => this.end(e), first));
	}

	private start(e: TouchEvent): void {
		if (e.touches.length === 1) {
			this.until.clear(); // أُزيل ما كان تحت الإصبعين فلم يبلغنا رفعُهما
		}
		if (this.surface) {
			e.preventDefault();
			return;
		}
		const surface = e.touches.length === 2 && (e.touches[0].target as Element).closest<HTMLElement>(SURFACES);
		if (!surface || !surface.contains(e.touches[1].target as Element)) {
			return;
		}
		e.preventDefault();
		this.level = EditorZoom.getZoomLevel();
		this.pinch = new Pinch(this.level, this.distance(e));
		this.surface = surface;
		const x = (e.touches[0].clientX + e.touches[1].clientX) / 2, y = (e.touches[0].clientY + e.touches[1].clientY) / 2;
		const { left, top } = surface.getBoundingClientRect(), frame = surface.parentElement!, keepPlace = this.placeOf(surface, x, y);
		surface.style.transformOrigin = `${x - left}px ${y - top}px`;
		frame.style.overflow = 'clip'; // لا يغطّي ما حوله وهو يكبر
		const store = this.until.value = new DisposableStore();
		store.add(toDisposable(() => {
			this.surface = this.pinch = undefined;
			surface.style.transform = surface.style.transformOrigin = frame.style.overflow = '';
			if (this.level !== EditorZoom.getZoomLevel()) {
				EditorZoom.setZoomLevel(this.level);
				keepPlace?.();
			}
			// من مرّر بإصبعٍ ثمّ أنزل الثانية: لا ينزلق النصُّ بعد الرفع بسرعة ما قبلها. ولمسةٌ بلا إصبعٍ توقف الانزلاق ولا تفعل غيرَه.
			surface.ownerDocument.dispatchEvent(new TouchEvent('touchstart', { cancelable: true }));
		}));
		// رفعُ الإصبعين ليس لمسةً ولا ضغطًا مطوّلًا: لا يُنقل المؤشّرُ ولا تُفتح لوحةُ المفاتيح.
		store.add(Gesture.ignoreTarget(surface));
	}

	private move(e: TouchEvent): void {
		if (!this.surface) {
			return;
		}
		// حتّى ترتفع الأصابعُ كلُّها: ما بقي منها لا يمرّر.
		e.preventDefault();
		e.stopPropagation();
		const level = e.touches.length === 2 ? this.pinch?.move(this.distance(e)) : undefined;
		if (level !== undefined && level !== this.level) {
			this.level = level;
			this.surface.style.transform = `scale(${zoomScale(level) / zoomScale(EditorZoom.getZoomLevel())})`;
		}
	}

	private end(e: TouchEvent): void {
		if (!this.surface) {
			return;
		}
		e.preventDefault();
		this.pinch = undefined;
		if (!e.touches.length) {
			// بعد أن تعرف الصفحةُ (‏Gesture) برفع آخرِها.
			mainWindow.setTimeout(() => this.until.clear(), 0);
		}
	}

	private distance(e: TouchEvent): number {
		return Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
	}

	/** ⇒ ما يعيد السطرَ الذي بين الإصبعين إلى مكانه بعد أن يتغيّر ارتفاعُ ما فوقه. */
	private placeOf(surface: HTMLElement, x: number, y: number): (() => void) | undefined {
		const editor = this.codeEditorService.listCodeEditors().find(editor => editor.getDomNode() === surface), at = editor?.getTargetAtClientPoint(x, y)?.position;
		if (!editor || !at) {
			return undefined;
		}
		const top = editor.getTopForPosition(at.lineNumber, at.column) - editor.getScrollTop();
		return () => editor.setScrollTop(editor.getTopForPosition(at.lineNumber, at.column) - top);
	}
}

registerWorkbenchContribution2(MihrabPinchZoom.ID, MihrabPinchZoom, WorkbenchPhase.BlockRestore);
