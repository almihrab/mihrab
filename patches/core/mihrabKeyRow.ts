/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — صفُّ مفاتيح الشيفرة والطرفيّة فوق لوحة الشاشة (الطبقة 3) [PHN-01 · T363، T396].
 *
 *  لوحةُ مفاتيح الهاتف بلا ‏Tab ولا أسهم، وأقواسُها بعد صفحةٍ أو صفحتين. يستورده ‏workbench.web.main.ts وحدَه
 *  (‏build/patch_phone_mode.py). والمفاتيحُ ومنطقُها في ‏mihrabKeys.ts، والمكانُ في ‏mihrabPhoneBar.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabKeyRow.css';
import { $, addDisposableListener, append, clearNode, EventType, getActiveElement, isHTMLElement, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { disposableTimeout } from '../../base/common/async.js';
import { Disposable, DisposableStore, MutableDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { EditorOption } from '../../editor/common/config/editorOptions.js';
import { Selection } from '../../editor/common/core/selection.js';
import { Handler } from '../../editor/common/editorCommon.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { IKeybindingService } from '../../platform/keybinding/common/keybinding.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { ITerminalService } from '../contrib/terminal/browser/terminal.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { controlOf, firstRow, IPhoneKey, KEY_ROW_HEIGHT, MovePad, secondRow, strokeOf, tabLeavesPair, terminalFirstRow, terminalSecondRow } from './mihrabKeys.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';

const OWNER = 'mihrabKeyRow';

/** ما يمضي قبل أن يتكرّر المفتاحُ المضغوط، ثمّ ما بين التكرارين. */
const REPEAT_AFTER = 420, REPEAT_EVERY = 60;

/** ما يأخذ ‏Tab قبلنا: اقتراحٌ في قائمةٍ أو في السطر، وموضعُ القالب التالي. */
const TAB_TAKEN = ['suggestWidgetVisible', 'inlineSuggestionVisible', 'inlineEditIsVisible', 'hasNextTabstop'];

/** ما تكتب فيه الطرفيّة. وما نُطلقه عليه يعامله ‏xterm كما يعامل ما تطلقه لوحةُ المفاتيح. */
const TERMINAL_INPUT = '.xterm-helper-textarea';

/** ما ليس مفتاحًا بعدُ: تطلقه لوحةُ الشاشة قبل الحرف، أو يُضغط مع غيره. */
const KEEPS_CTRL = new Set(['Unidentified', 'Process', 'Dead', 'Shift', 'Control', 'Alt', 'AltGraph', 'Meta', 'CapsLock']);

export class MihrabKeyRow extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabKeyRow';

	private readonly element = $('.mihrab-key-row', { role: 'toolbar' });
	private readonly keys = this._register(new DisposableStore());
	private readonly frame = this._register(new MutableDisposable());
	private readonly repeat = this._register(new MutableDisposable<DisposableStore>());

	/** المحرّرُ الذي يُكتب فيه الآن، ومعه الصفُّ ظاهر. */
	private editor: ICodeEditor | undefined;
	/** أو الطرفيّة. */
	private terminal: HTMLElement | undefined;
	/** ما رُسم، ليُعاد الرسمُ إن تغيّر. */
	private drawn: string | undefined;
	private more = false;
	/** ضُغط ‏Ctrl وينتظر مفتاحَه. */
	private ctrl = false;
	private ctrlKey: HTMLElement | undefined;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@ICodeEditorService private readonly codeEditorService: ICodeEditorService,
		@IKeybindingService private readonly keybindingService: IKeybindingService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@ITerminalService private readonly terminalService: ITerminalService,
	) {
		super();
		if (!isMobile) {
			return;
		}

		// الانتقالُ من محرّرٍ إلى آخر يمرّ بلحظةٍ لا مؤشّرَ فيها: يُقرَّر بعدها، وإلّا أُخفي الصفُّ وأُظهر.
		const later = () => { this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update()); };
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_IN, later));
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_OUT, later));
		this._register(shell.onDidChangeKeyboard(later));
		// لوحةُ الشاشة تكتب الحرفَ بلا مفتاح، والموصولةُ تضغطه: أيُّهما جاء أخذه ‏Ctrl.
		this._register(addDisposableListener(mainWindow, 'beforeinput', (e: InputEvent) => this.withCtrl(e, e.data), true));
		this._register(addDisposableListener(mainWindow, EventType.KEY_DOWN, e => {
			if (e.key?.length === 1) {
				if (!e.ctrlKey && !e.altKey && !e.metaKey) {
					this.withCtrl(e, e.key);
				}
			} else if (!KEEPS_CTRL.has(e.key)) {
				this.setCtrl(false); // ‏Enter أو الحذف: ‏Ctrl لمفتاحٍ واحد، أيًّا كان
			}
		}, true));
		// لمسةٌ على مفتاحٍ لا تأخذ المؤشّرَ من المحرّر، وإلّا انغلقت لوحةُ الشاشة: الأوّلُ للضغط المطوّل، فأندرويد ينقل به المؤشّرَ
		// بلا ‏mousedown، والثاني للفأرة.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
	}

	private update(): void {
		const phone = this.shell.keyboard && this.layoutService.mainContainer.classList.contains(PHONE_CLASS), active = getActiveElement();
		const wasShown = this.shown;
		this.terminal = phone && isHTMLElement(active) && active.matches(TERMINAL_INPUT) ? active : undefined;
		this.editor = phone && !this.terminal ? this.focusedEditor() : undefined;
		if (!this.terminal) {
			this.setCtrl(false);
		}
		if (this.shown) {
			this.draw();
			if (!wasShown) {
				append(this.layoutService.mainContainer, this.element);
			}
		} else {
			this.repeat.clear(); // قد يختفي الصفُّ والإصبعُ على سهم، فلا يصل رفعُه
			this.element.remove();
		}
		this.reserve();
	}

	private get shown(): boolean {
		return !!this.editor || !!this.terminal;
	}

	private focusedEditor(): ICodeEditor | undefined {
		const editor = this.codeEditorService.getFocusedCodeEditor();
		return editor?.hasTextFocus() && !editor.getOption(EditorOption.readOnly) ? editor : undefined;
	}

	private reserve(): void {
		reservePhoneBar(this.layoutService, OWNER, this.shown ? KEY_ROW_HEIGHT * (this.more ? 2 : 1) : 0);
		// قصُر المحرّرُ باللوحة والصفّ، وقد يكون المؤشّرُ فيما غاب منه.
		const position = this.editor?.getPosition();
		if (position) {
			this.editor!.revealPositionInCenterIfOutsideViewport(position);
		}
	}

	private draw(): void {
		const languageId = this.editor?.getModel()?.getLanguageId();
		const key = `${!!this.terminal} ${languageId} ${this.more}`;
		if (key === this.drawn) {
			return;
		}
		this.drawn = key;
		this.keys.clear();
		this.repeat.clear();
		clearNode(this.element);
		this.element.ariaLabel = this.terminal ? 'مفاتيح الطرفيّة' : 'مفاتيح الشيفرة';
		if (this.more) {
			this.drawRow('.keys.more', this.terminal ? terminalSecondRow() : secondRow(languageId));
		}
		this.drawRow('.keys', this.terminal ? terminalFirstRow() : firstRow(languageId));
	}

	private drawRow(row: string, keys: readonly IPhoneKey[]): void {
		const container = append(this.element, $(row));
		for (const key of keys) {
			const button = append(container, $('button.key', { tabIndex: -1, 'aria-label': key.name }));
			if (key.act && !key.label) {
				append(button, $(key.act === 'move' ? 'span.codicon.codicon-move' : 'span.codicon.codicon-ellipsis'));
			} else {
				button.textContent = key.label;
				button.classList.toggle('word', key.label.length > 2 && !key.type);
			}
			if (key.act === 'more') {
				button.ariaPressed = String(this.more);
			} else if (key.act === 'ctrl') {
				button.ariaPressed = String(this.ctrl);
				this.ctrlKey = button;
			}
			this.listen(button, key);
		}
	}

	private listen(button: HTMLElement, key: IPhoneKey): void {
		let pad: MovePad | undefined, used = false, x = 0, y = 0;
		const up = () => {
			this.repeat.clear();
			button.classList.remove('down');
		};
		this.keys.add(addDisposableListener(button, EventType.POINTER_DOWN, e => {
			button.classList.add('down');
			used = false;
			this.shell.tap();
			if (key.act === 'move') {
				button.setPointerCapture(e.pointerId);
				pad = new MovePad();
				[x, y] = [e.clientX, e.clientY];
			} else if (key.repeat) {
				const store = this.repeat.value = new DisposableStore();
				const again = () => {
					used = true;
					store.add(disposableTimeout(again, REPEAT_EVERY)); // قبل الفعل: فإن أخفى الصفَّ أُلغي
					this.run(key);
				};
				store.add(disposableTimeout(again, REPEAT_AFTER));
			}
		}));
		this.keys.add(addDisposableListener(button, EventType.POINTER_MOVE, e => {
			if (!pad) {
				return;
			}
			for (const step of pad.drag(e.clientX - x, e.clientY - y)) {
				this.press(step);
				this.shell.tap();
			}
			[x, y] = [e.clientX, e.clientY];
		}));
		this.keys.add(addDisposableListener(button, 'pointercancel', () => {
			pad = undefined;
			up();
		}));
		this.keys.add(addDisposableListener(button, EventType.POINTER_LEAVE, up));
		this.keys.add(addDisposableListener(button, EventType.POINTER_UP, () => {
			used ||= !!pad?.moved;
			pad = undefined;
			up();
		}));
		// النقرةُ لا رفعُ الإصبع: يطلقها قارئُ الشاشة كذلك، ولا تأتي بعد تمرير الصفّ.
		this.keys.add(addDisposableListener(button, EventType.CLICK, () => {
			const skip = used;
			used = false; // قارئُ الشاشة قد يطلق النقرةَ التاليةَ وحدَها
			if (!skip) {
				this.run(key);
			}
		}));
	}

	private run(key: IPhoneKey): void {
		if (key.act === 'ctrl') {
			this.setCtrl(!this.ctrl);
		} else if (key.act) {
			// لمسةُ التحريك تُظهر الأسهم، وهي بديلُ السحب. ولا تُخفيها: من لمسه يريدها.
			this.more = key.act === 'move' || !this.more;
			this.draw();
			this.reserve();
		} else if (key.press) {
			this.press(key.press);
		} else if (key.type) {
			if (this.terminal) {
				this.write(this.ctrl ? controlOf(key.type) ?? key.type : key.type);
			} else {
				this.editor?.trigger('keyboard', Handler.Type, { text: key.type });
			}
		}
	}

	/** بلا إعادة رسم: يبقى الصفُّ الثاني حيث سُحب، وينطق قارئُ الشاشة أنّ المفتاحَ صار مضغوطًا. */
	private setCtrl(on: boolean): void {
		this.ctrl = on;
		if (this.ctrlKey) {
			this.ctrlKey.ariaPressed = String(on);
		}
	}

	/** يكتب في الطرفيّة، ويرفع ‏Ctrl: لمفتاحٍ واحد. */
	private write(text: string): void {
		// لا بحدث ‏input: يهمله ‏xterm في وضع قارئ الشاشة.
		this.terminalService.instances.find(terminal => terminal.xterm?.raw.textarea === this.terminal)?.sendText(text, false);
		this.setCtrl(false);
	}

	/** حرفٌ كُتب و‏Ctrl ينتظره. وما لا معنى له معه يُكتب كما هو. */
	private withCtrl(e: Event, text: string | null): void {
		if (!this.ctrl || e.target !== this.terminal) {
			return;
		}
		const control = controlOf(text ?? '');
		if (control === undefined) {
			this.setCtrl(false);
			return;
		}
		e.preventDefault();
		e.stopPropagation();
		this.write(control);
	}

	private press(name: string): void {
		if (this.terminal) {
			const stroke = strokeOf(name, this.ctrl);
			this.terminal.dispatchEvent(new KeyboardEvent('keydown', stroke));
			this.terminal.dispatchEvent(new KeyboardEvent('keyup', stroke));
			this.setCtrl(false);
			return;
		}
		const target = getActiveElement();
		if (!target) {
			return;
		}
		if (name === 'tab' && this.leavePair(target)) {
			// بترتيب النصّ لا بسهم: السهمُ الأيمنُ في سطرٍ من اليمين يرجع حرفًا.
			this.editor!.setSelections(this.editor!.getSelections()!.map(s => Selection.fromPositions(s.getPosition().delta(0, 1))));
			return;
		}
		this.keybindingService.dispatchByUserSettingsLabel(name, target);
	}

	private leavePair(target: Element): boolean {
		const context = this.contextKeyService.getContext(target);
		const selection = this.editor?.getSelection(), model = this.editor?.getModel();
		if (!selection?.isEmpty() || !model || TAB_TAKEN.some(key => context.getValue(key))) {
			return false;
		}
		const line = model.getLineContent(selection.positionLineNumber), at = selection.positionColumn - 1;
		return tabLeavesPair(line.slice(0, at), line.slice(at));
	}
}

registerWorkbenchContribution2(MihrabKeyRow.ID, MihrabKeyRow, WorkbenchPhase.BlockRestore);
