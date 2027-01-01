/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — مقبضا التحديد على الهاتف (الطبقة 3) [PHN-01 · T406].
 *
 *  لا فأرةَ تسحب ولا ‏Shift مع سهم: يُسحب أوّلُ المحدَّد وآخرُه بالإصبع. يُظهرهما ‏mihrabSelectionStrip.ts ما دام شيءٌ محدَّدًا، ولو لم
 *  يبقَ للشريط مكان [T1194]. وحسابُ أماكنهما في ‏mihrabSelection.ts.
 *--------------------------------------------------------------------------------------------*/

import { $, addDisposableListener, EventType, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { IntervalTimer } from '../../base/common/async.js';
import { Disposable, DisposableStore, MutableDisposable, toDisposable } from '../../base/common/lifecycle.js';
import { nextCharLength, prevCharLength } from '../../base/common/strings.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { EditorOption } from '../../editor/common/config/editorOptions.js';
import { Position } from '../../editor/common/core/position.js';
import { Selection, SelectionDirection } from '../../editor/common/core/selection.js';
import { caretLeft, edgeScroll, endShifts, HANDLE_REACH, HANDLE_SLOP, handleSides, offsetBeside } from './mihrabSelection.js';

/** على حاوية المنضدة ما دام مقبضٌ يُسحب. */
export const HANDLING_CLASS = 'mihrab-handling';

/** كم يُنتظر بين خطوتين من التمرير والإصبعُ واقفٌ عند الحافة. */
const EDGE_EVERY = 50;

/** أحدُ طرفي المحدَّد. */
type End = 0 | 1;

interface IDrag {
	readonly pointer: number;
	/** الطرفُ الآخر: لا يتحرّك. */
	readonly fixed: Position;
	/** ما بين الإصبع والحرف: الإصبعُ على المقبض تحت السطر، والمقصودُ ما فوقه. */
	readonly dx: number;
	readonly dy: number;
	/** حيث أمسك، وما كان الطرفُ عنده: من لم يبتعد عنه، أو عاد إليه، بقي محدَّدُه. */
	readonly from: { readonly x: number; readonly y: number };
	readonly origin: Position;
	x: number;
	y: number;
}

export class SelectionHandles extends Disposable {

	private readonly nodes = [this.handle(0), this.handle(1)] as const;
	private readonly listening = this._register(new MutableDisposable<DisposableStore>());
	private readonly frame = this._register(new MutableDisposable());
	private readonly edge = this._register(new IntervalTimer());
	private scrolling = false;
	private step = 0;
	private editor: ICodeEditor | undefined;
	/** أيُّهما عند المؤشّر. من سُحب صار المؤشّرُ عنده، ولو جاوز الآخر: فلا يتبدّلان تحت الإصبع. */
	private active: End = 1;
	private drag: IDrag | undefined;

	/** @param floor آخرُ ما يُرى من المحرّر: ما بعده تحت الشريط، أو تحت صفّ المفاتيح حيث لا شريط. */
	constructor(private readonly container: HTMLElement, private readonly floor: () => number) {
		super();
	}

	show(editor: ICodeEditor | undefined): void {
		if (editor === this.editor) {
			this.place();
			return;
		}
		this.release();
		this.editor = editor;
		const store = this.listening.value = new DisposableStore();
		if (!editor) {
			return;
		}
		for (const [end, node] of this.nodes.entries()) {
			const widget = { getId: () => `mihrab.selectionHandle.${end}`, getDomNode: () => node, getPosition: () => null };
			editor.addOverlayWidget(widget);
			store.add(toDisposable(() => editor.removeOverlayWidget(widget)));
		}
		// مقبضٌ أُزيل من الصفحة وهو يُسحب لا يبلغه الرفع.
		store.add(editor.onDidChangeModel(() => this.release()));
		store.add(editor.onDidDispose(() => this.release()));
		store.add(editor.onDidScrollChange(this.later));
		store.add(editor.onDidChangeConfiguration(this.later));
		store.add(editor.onDidContentSizeChange(this.later)); // خطٌّ وصل، أو سطرٌ التفّ
		this.place();
	}

	private readonly later = () => { this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.place()); };

	private handle(end: End): HTMLElement {
		const node = $('.mihrab-selection-handle', { 'aria-hidden': 'true' }); // لقارئ الشاشة أزرارُ الشريط
		// كما في الشريط: لا يأخذ المؤشّرَ من المحرّر.
		this._register(addDisposableListener(node, EventType.MOUSE_DOWN, e => e.preventDefault()));
		this._register(addDisposableListener(node, EventType.POINTER_DOWN, e => {
			e.preventDefault();
			this.grab(end, node, e);
		}));
		this._register(addDisposableListener(node, EventType.POINTER_MOVE, e => {
			if (e.pointerId === this.drag?.pointer) {
				this.drag.x = e.clientX;
				this.drag.y = e.clientY;
				this.follow();
			}
		}));
		for (const type of [EventType.POINTER_UP, 'pointercancel', 'lostpointercapture']) {
			this._register(addDisposableListener(node, type, (e: PointerEvent) => {
				if (e.pointerId === this.drag?.pointer) {
					this.release();
				}
			}));
		}
		return node;
	}

	private grab(end: End, node: HTMLElement, e: PointerEvent): void {
		const editor = this.editor, selection = editor?.getSelection(), at = selection && this.pointOf(editor!, this.positionOf(selection, end));
		if (this.drag || !at) {
			return;
		}
		const origin = this.positionOf(selection, end), x = at.x + this.shifts(editor!, selection)[origin.equals(selection.getStartPosition()) ? 0 : 1];
		const fixed = this.positionOf(selection, end ? 0 : 1);
		if (end !== this.active) {
			editor!.setSelection(Selection.fromPositions(selection.getPosition(), selection.getSelectionStart()));
			this.active = end;
		}
		node.setPointerCapture(e.pointerId);
		this.drag = { pointer: e.pointerId, fixed, dx: x - e.clientX, dy: at.y - e.clientY, from: { x: e.clientX, y: e.clientY }, origin, x: e.clientX, y: e.clientY };
		this.container.classList.add(HANDLING_CLASS);
	}

	/** المحدَّدُ إلى ما فوق الإصبع. وعند الحافة يُمرَّر المحرّرُ والإصبعُ واقف. */
	private follow(): void {
		const editor = this.editor, drag = this.drag;
		if (!editor || !drag) {
			return;
		}
		const { top, bottom, left, right } = editor.getContainerDomNode().getBoundingClientRect(), floor = Math.min(bottom, this.floor());
		const held = Math.hypot(drag.x - drag.from.x, drag.y - drag.from.y) < HANDLE_SLOP;
		const y = drag.y + drag.dy, step = held ? 0 : edgeScroll(y, top, floor);
		if (!step) {
			this.rest();
		} else if (!this.scrolling) { // ومن يحرّك إصبعَه عند الحافة لا يعيد العدَّ من أوّله
			this.scrolling = true;
			this.edge.cancelAndSet(() => {
				editor.setScrollTop(editor.getScrollTop() + this.step);
				this.follow();
			}, EDGE_EVERY);
		}
		this.step = step;
		const x = Math.min(Math.max(drag.x + drag.dx, left + 1), right - 1), row = Math.min(Math.max(y, top + 1), floor - 1);
		const hit = held ? undefined : editor.getTargetAtClientPoint(x, row)?.position, position = held ? drag.origin : hit && this.beside(editor, hit, x, row);
		// لا يفرغ المحدَّد: لو فرغ لاختفى المقبضُ من تحت الإصبع.
		if (position && !position.equals(drag.fixed) && !position.equals(editor.getPosition()!)) {
			editor.setSelection(Selection.fromPositions(drag.fixed, position));
		}
	}

	/** ⇒ الموضعُ الذي يُرى عند الإصبع: ما أصابه المنبع، أو أقربُ حرفٍ إليه في صفّه. */
	private beside(editor: ICodeEditor, hit: Position, x: number, y: number): Position {
		const text = editor.getModel()!.getLineContent(hit.lineNumber);
		if (text.length > 1000) {
			return hit;
		}
		return hit.with(undefined, 1 + offsetBeside(hit.column - 1, x, y, offset => this.pointOf(editor, new Position(hit.lineNumber, offset + 1)),
			offset => offset < text.length ? offset + nextCharLength(text, offset) : undefined,
			offset => offset > 0 ? offset - prevCharLength(text, offset) : undefined));
	}

	private rest(): void {
		this.edge.cancel();
		this.scrolling = false;
	}

	private release(): void {
		this.rest();
		this.drag = undefined;
		this.container.classList.remove(HANDLING_CLASS);
	}

	private positionOf(selection: Selection, end: End): Position {
		return end === this.active ? selection.getPosition() : selection.getSelectionStart();
	}

	private place(): void {
		const editor = this.editor, selection = editor?.getSelection();
		if (!editor || !selection) {
			return;
		}
		const rtl = editor.getOption(EditorOption.effectiveTextDirection) === 'rtl', layout = editor.getLayoutInfo();
		const at: ({ readonly top: number; readonly left: number; readonly height: number } | null)[] = ([0, 1] as const).map(end => editor.getScrolledVisiblePosition(this.positionOf(selection, end)));
		const first: End = (selection.getDirection() === SelectionDirection.LTR) === (this.active === 1) ? 0 : 1, last: End = first ? 0 : 1;
		const shifts = this.shifts(editor, selection);
		for (const [i, end] of [first, last].entries()) {
			const caret = at[end];
			at[end] = caret && { ...caret, left: caret.left + shifts[i] };
		}
		const [start, finish] = handleSides(at[first], at[last], rtl);
		for (const [end, side] of [[first, start], [last, finish]] as const) {
			const node = this.nodes[end], caret = at[end], bottom = caret ? caret.top + caret.height : -1;
			// سطرٌ مُرِّر خارج المحرّر: لا مقبضَ له.
			node.style.display = bottom > 0 && bottom <= layout.height ? '' : 'none';
			node.style.top = `${bottom}px`;
			node.style.left = `${(caret ? caretLeft(caret.left, layout, rtl) : 0) - HANDLE_REACH}px`;
			node.classList.toggle('left', side === 'left');
		}
	}

	/** ⇒ ما يُزاح به مقبضا أوّل المحدَّد وآخرِه إن حُسبا في نقطةٍ واحدة. والمرسومُ يعرف طرفيه. */
	private shifts(editor: ICodeEditor, selection: Selection): readonly [first: number, last: number] {
		const start = this.pointOf(editor, selection.getStartPosition()), end = this.pointOf(editor, selection.getEndPosition());
		if (!start || !end || start.y !== end.y || Math.abs(start.x - end.x) >= 1) {
			return [0, 0];
		}
		// eslint-disable-next-line no-restricted-syntax
		const boxes = [...editor.getContainerDomNode().querySelectorAll('.selected-text')].map(node => node.getBoundingClientRect()).filter(box => box.top < start.y && box.bottom > start.y);
		return boxes.length ? endShifts(start.x, Math.min(...boxes.map(box => box.left)), Math.max(...boxes.map(box => box.right)), editor.getOption(EditorOption.effectiveTextDirection) === 'rtl') : [0, 0];
	}

	private pointOf(editor: ICodeEditor, position: Position): { x: number; y: number; height: number } | undefined {
		const caret = editor.getScrolledVisiblePosition(position);
		if (!caret) {
			return undefined;
		}
		const { left, top } = editor.getContainerDomNode().getBoundingClientRect();
		return { x: left + caretLeft(caret.left, editor.getLayoutInfo(), editor.getOption(EditorOption.effectiveTextDirection) === 'rtl'), y: top + caret.top + caret.height / 2, height: caret.height };
	}
}
