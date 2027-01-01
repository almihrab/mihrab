/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شريطُ التحديد على الهاتف (الطبقة 3) [PHN-01 · T398].
 *
 *  النسخُ والقصُّ واللصقُ والتحديدُ بأزرار: لا فأرةَ على الهاتف تسحب، ولا ‏Shift مع سهم. يستورده ‏workbench.web.main.ts وحدَه
 *  (‏build/patch_phone_mode.py). والأزرارُ ومنطقُها في ‏mihrabSelection.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabSelectionStrip.css';
import { $, addDisposableListener, append, EventType, getActiveElement, isHTMLElement, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
import { EventType as TouchEventType } from '../../base/browser/touch.js';
import { status } from '../../base/browser/ui/aria/aria.js';
import { mainWindow } from '../../base/browser/window.js';
import { disposableTimeout } from '../../base/common/async.js';
import { Disposable, DisposableStore, MutableDisposable } from '../../base/common/lifecycle.js';
import { autorun } from '../../base/common/observable.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { EditorOption } from '../../editor/common/config/editorOptions.js';
import { IPosition } from '../../editor/common/core/position.js';
import { Selection } from '../../editor/common/core/selection.js';
import { getMapForWordSeparators } from '../../editor/common/core/wordCharacterClassifier.js';
import { WordNavigationType, WordOperations } from '../../editor/common/cursor/cursorWordOperations.js';
import { EditorContextKeys } from '../../editor/common/editorContextKeys.js';
import { MenuId, MenuRegistry } from '../../platform/actions/common/actions.js';
import { IClipboardService } from '../../platform/clipboard/common/clipboardService.js';
import { ICommandService } from '../../platform/commands/common/commands.js';
import { ContextKeyExpr } from '../../platform/contextkey/common/contextkey.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { HANDLING_CLASS, SelectionHandles } from './mihrabHandles.js';
import { keyRowArrows } from './mihrabKeyRow.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { phoneBarHeight } from './mihrabPhoneBar.js';
import { MihrabPhoneContext } from './mihrabPhoneMode.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { BackRank, IBackEntry } from './mihrabShell.js';
import { COPY, CUT, HANDLE_HEIGHT, IStripButton, nearestWord, PASTE, STRIP_BUTTONS, stripButtonEnabled, stripFits, stripScroll, stripTop } from './mihrabSelection.js';

/** كم يبقى «نُسخ» مكان «نسخ». */
const DONE_FOR = 2000;

/** متى يصير الضغطُ مطوّلًا، وكم يتحرّك الإصبعُ قبل أن يصير تمريرًا. قريبٌ من أندرويد (400 و8)، ودون مهلة المنبع (700). */
const HOLD_AFTER = 500, HOLD_MOVE = 10;

/** نصُّ المحرّر: لا هامشُه ولا شريطُ البحث فوقه. */
const LINES = '.monaco-editor .lines-content';

/** يضع شريطًا في آخر محرّره. ولشريط الاقتراحات [T408] المكانُ نفسُه. ولا يظهر حيث لا يبقى فوقه سطر [T1194]: رؤيةُ النصّ أولى منه. ⇒ هل ظهر. */
export function placeStrip(editor: ICodeEditor, element: HTMLElement, within: HTMLElement): boolean {
	const container = within.getBoundingClientRect(), at = editor.getContainerDomNode().getBoundingClientRect();
	const floor = container.bottom - phoneBarHeight(), top = stripTop(at.top, at.bottom, floor);
	const fits = stripFits(top, at.top, at.bottom, editor.getOption(EditorOption.lineHeight));
	if (fits) {
		element.style.top = `${top - container.top}px`;
	} else {
		element.remove();
	}
	if (within.classList.contains(HANDLING_CLASS)) {
		return fits; // المقبضُ يمرّر وحدَه، ولا يُنقل النصُّ تحت الإصبع
	}
	// الشريطُ يغطّي آخرَ المحرّر: لا يقع تحته ما يحدّده صاحبُه أو يكتبه، ولا مقبضُ ما حدّد.
	const selection = editor.getSelection()!, cursor = editor.getScrolledVisiblePosition(selection.getPosition()), handle = fits && !selection.isEmpty() ? HANDLE_HEIGHT : 0;
	const edge = fits ? top : floor;
	const by = cursor && edge < at.bottom && cursor.top < at.height ? stripScroll(cursor.top, cursor.height, handle, edge - at.top) : 0;
	if (by > 0) {
		editor.setScrollTop(editor.getScrollTop() + by);
	}
	return fits;
}

export class MihrabSelectionStrip extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabSelectionStrip';

	private readonly element = $('.mihrab-selection-strip', { role: 'toolbar', 'aria-label': 'التحديد' });
	private readonly buttons = new Map<IStripButton, HTMLButtonElement>();
	private readonly frame = this._register(new MutableDisposable());
	private readonly listening = this._register(new MutableDisposable<DisposableStore>());
	private readonly told = this._register(new MutableDisposable());
	private readonly handles: SelectionHandles;
	private back: IBackEntry | undefined;

	private editor: ICodeEditor | undefined;
	/** نُسخ شيءٌ ولم يُلصق بعد، أو ضُغط مطوّلًا حيث لا كلمة: يبقى الشريطُ لـ«لصق» بعد أن يزول التحديد. */
	private waiting = false;
	/** ضغطٌ مطوّلٌ أجبناه، ولم تأتِ بعده لمسة. */
	private held = false;
	private readonly press = this._register(new MutableDisposable());
	private pressed: PointerEvent | undefined;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@ICodeEditorService private readonly codeEditorService: ICodeEditorService,
		@ICommandService private readonly commandService: ICommandService,
		@IClipboardService private readonly clipboardService: IClipboardService,
	) {
		super();
		this.handles = this._register(new SelectionHandles(layoutService.mainContainer, () => this.element.isConnected ? this.element.getBoundingClientRect().top : layoutService.mainContainer.getBoundingClientRect().bottom - phoneBarHeight()));
		if (!isMobile) {
			return;
		}

		for (const button of STRIP_BUTTONS) {
			const node = append(this.element, $<HTMLButtonElement>('button', { tabIndex: -1, 'aria-label': button.name }, button.label));
			node.classList.toggle('first', !!button.first);
			this.buttons.set(button, node);
			this._register(addDisposableListener(node, EventType.CLICK, () => this.run(button)));
		}
		// كما في صفّ المفاتيح: لا يأخذ المؤشّرَ من المحرّر، باللمس ولا بالفأرة.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_IN, this.later));
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_OUT, this.later));
		this._register(shell.onDidChangeKeyboard(this.later));
		this._register(autorun(reader => {
			keyRowArrows.read(reader);
			this.later();
		}));
		this.back = this._register(shell.back.add(BackRank.Selection, () => this.leave()));
		// ضغطٌ مطوّلٌ على نصّ محرّر: يُجاب والإصبعُ على الشاشة كما في غيره من التطبيقات. والمنبعُ يجيبه بعد رفعه، بقائمةٍ أو بنقرةٍ تمحو
		// التحديد، فلا يبلغه.
		this._register(addDisposableListener(mainWindow, EventType.POINTER_DOWN, e => {
			this.held = false;
			this.press.value = e.pointerType === 'touch' && e.isPrimary && isHTMLElement(e.target) && this.phone && e.target.closest(LINES) ? disposableTimeout(() => this.hold(e), HOLD_AFTER) : undefined;
			this.pressed = e;
		}, true));
		this._register(addDisposableListener(mainWindow, EventType.POINTER_MOVE, e => {
			if (this.pressed && Math.hypot(e.clientX - this.pressed.clientX, e.clientY - this.pressed.clientY) > HOLD_MOVE) {
				this.press.clear();
			}
		}, true));
		for (const type of [EventType.POINTER_UP, 'pointercancel']) {
			this._register(addDisposableListener(mainWindow, type, () => this.press.clear(), true));
		}
		for (const type of [EventType.CONTEXT_MENU, TouchEventType.Contextmenu, TouchEventType.Tap]) {
			this._register(addDisposableListener(mainWindow, type, e => {
				if (this.held) {
					e.preventDefault();
					e.stopPropagation();
				}
			}, true));
		}
	}

	private readonly later = () => { this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update()); };

	private get phone(): boolean {
		return this.layoutService.mainContainer.classList.contains(PHONE_CLASS);
	}

	/** يحدّد الكلمةَ مكان قائمةٍ تغطّي الشيفرة. والقائمةُ في «المزيد». */
	private hold({ target, clientX, clientY }: PointerEvent): void {
		const editor = this.editorOf(target as HTMLElement), position = editor?.getTargetAtClientPoint(clientX, clientY)?.position;
		if (!editor || !position) {
			return;
		}
		this.held = true;
		this.shell.held();
		this.shell.tap();
		editor.focus();
		if (!editor.getSelections()?.some(s => !s.isEmpty() && s.containsPosition(position))) {
			editor.setPosition(position);
			this.selectWord(editor, position, false);
		}
		this.waiting ||= !!editor.getSelection()?.isEmpty();
		this.update();
	}

	/** أقربُ محرّر: محرّرُ المعاينة داخل المحرّر الذي فُتحت منه. */
	private editorOf(node: Element): ICodeEditor | undefined {
		const nearest = node.closest('.monaco-editor');
		return this.codeEditorService.listCodeEditors().find(e => !e.isSimpleWidget && e.getDomNode() === nearest);
	}

	private update(): void {
		const active = getActiveElement(), editor = this.phone && active ? this.editorOf(active) : undefined;
		this.listen(editor?.hasTextFocus() ? editor : undefined);
		const selected = !!this.editor && !this.editor.getSelection()?.isEmpty();
		const shown = !!this.editor?.hasModel() && (selected || this.waiting || keyRowArrows.get());
		if (!shown) {
			this.back?.set(false);
			this.handles.show(undefined);
			this.element.remove();
			return;
		}
		const writable = !this.editor!.getOption(EditorOption.readOnly);
		for (const [button, node] of this.buttons) {
			node.disabled = !stripButtonEnabled(button, selected, writable);
		}
		if (!this.element.isConnected) {
			append(this.layoutService.mainContainer, this.element);
		}
		const fits = placeStrip(this.editor!, this.element, this.layoutService.mainContainer);
		this.back?.set(selected || fits && this.waiting); // ما لا يُرى لا يأخذ ضغطةَ الرجوع
		this.handles.show(selected && this.editor!.getSelections()!.length === 1 ? this.editor : undefined);
	}

	private listen(editor: ICodeEditor | undefined): void {
		// من فقد المؤشّرَ لحظةً (قائمةٌ فُتحت) يعود إليه وما ينتظره باقٍ.
		if (editor === this.editor) {
			return;
		}
		this.editor = editor;
		const store = this.listening.value = new DisposableStore();
		if (!editor) {
			return;
		}
		const done = () => {
			this.waiting = false;
			this.later();
		};
		store.add(editor.onDidChangeCursorSelection(this.later));
		store.add(editor.onDidLayoutChange(this.later));
		store.add(editor.onDidChangeModel(this.later)); // من نسخ وفتح ملفًّا آخر يريد «لصق» فيه
		store.add(editor.onDidType(done));
		store.add(editor.onDidPaste(done));
	}

	/** زرُّ الرجوع: يزول التحديدُ والشريط. */
	private leave(): void {
		this.waiting = false;
		const position = this.editor?.getPosition();
		if (position) {
			this.editor!.setPosition(position);
		}
		this.update();
	}

	private async run(button: IStripButton): Promise<void> {
		const editor = this.editor;
		if (!editor) {
			return;
		}
		this.shell.tap();
		if (!button.command) {
			this.selectWord(editor, editor.getPosition()!, true);
			return;
		}
		if (button.command === PASTE && this.shell.app && !await this.clipboardService.readText()) {
			this.tell(button, 'لا نصّ', 'لا نصّ في الحافظة'); // على الزرّ نفسِه: الإشعارُ يغطّي الشريط
			return;
		}
		await this.commandService.executeCommand(button.command);
		if (button.command === COPY || button.command === CUT) {
			this.waiting = true;
			this.tell(button, button.done!, `${button.done} المحدَّد`);
		} else if (button.command === PASTE) {
			this.waiting = false;
		}
		this.update();
	}

	/** «نُسخ» مكان «نسخ» لحظة، ويسمعه قارئُ الشاشة. */
	private tell(button: IStripButton, label: string, said = label): void {
		const node = this.buttons.get(button)!;
		this.told.clear(); // قبل الجديد: وإلّا بقي «نُسخ» على الأوّل
		node.textContent = label;
		node.classList.add('told');
		status(said);
		const store = new DisposableStore();
		store.add({
			dispose: () => {
				node.textContent = button.label;
				node.classList.remove('told');
			}
		});
		store.add(disposableTimeout(() => this.told.clear(), DONE_FOR));
		this.told.value = store;
	}

	/** الكلمةُ عند المؤشّر، أو أقربُ كلمةٍ في سطره إن أُذن. ومن حدّد من قبل زِيد كلمةً. */
	private selectWord(editor: ICodeEditor, { lineNumber, column }: IPosition, near: boolean): void {
		const model = editor.getModel()!;
		if (!editor.getSelection()?.isEmpty()) {
			// التاليةُ في القراءة لا في الشاشة: أمرُ السهم يتبع اتّجاهَ السطر (رقعة 077)، والزرُّ يزيد دائمًا.
			const separators = getMapForWordSeparators(editor.getOption(EditorOption.wordSeparators), editor.getOption(EditorOption.wordSegmenterLocales));
			editor.setSelections(editor.getSelections()!.map(s => Selection.fromPositions(s.getSelectionStart(), WordOperations.moveWordRight(separators, model, s.getPosition(), WordNavigationType.WordEnd))));
			editor.revealPosition(editor.getPosition()!);
			return;
		}
		const wordAt = (at: number) => model.getWordAtPosition({ lineNumber, column: at });
		const word = near ? nearestWord(column, model.getLineMaxColumn(lineNumber), wordAt) : wordAt(column);
		if (word) {
			editor.setSelection({ startLineNumber: lineNumber, startColumn: word.startColumn, endLineNumber: lineNumber, endColumn: word.endColumn });
		}
	}
}

registerWorkbenchContribution2(MihrabSelectionStrip.ID, MihrabSelectionStrip, WorkbenchPhase.BlockRestore);

// في «المزيد»، على الهاتف وحدَه: لا اختصارَ لهما يُضغط فيه.
MenuRegistry.appendMenuItem(MenuId.EditorContext, { group: '9_cutcopypaste', order: 9, when: MihrabPhoneContext, command: { id: 'editor.action.selectAll', title: 'تحديد الكلّ' } });
MenuRegistry.appendMenuItem(MenuId.EditorContext, { group: '1_modification', order: 9, when: ContextKeyExpr.and(MihrabPhoneContext, EditorContextKeys.writable), command: { id: 'editor.action.commentLine', title: 'تعليق السطر أو إلغاؤه' } });
