/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — صفُّ مفاتيح الشيفرة والطرفيّة فوق لوحة الشاشة (الطبقة 3) [PHN-01 · T363، T396، T397].
 *
 *  لوحةُ مفاتيح الهاتف بلا ‏Tab ولا أسهم، وأقواسُها بعد صفحةٍ أو صفحتين. يستورده ‏workbench.web.main.ts وحدَه
 *  (‏build/patch_phone_mode.py). والمفاتيحُ ومنطقُها في ‏mihrabKeys.ts، والمكانُ في ‏mihrabPhoneBar.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabKeyRow.css';
import { $, addDisposableListener, append, clearNode, EventType, getActiveElement, isHTMLElement, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { disposableTimeout } from '../../base/common/async.js';
import { Disposable, DisposableStore, IDisposable, MutableDisposable, toDisposable } from '../../base/common/lifecycle.js';
import { observableValue } from '../../base/common/observable.js';
import { isMobile } from '../../base/common/platform.js';
import { containsRTL, nextCharLength } from '../../base/common/strings.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { EditorOption } from '../../editor/common/config/editorOptions.js';
import { Range } from '../../editor/common/core/range.js';
import { Selection } from '../../editor/common/core/selection.js';
import { CursorState } from '../../editor/common/cursorCommon.js';
import { CursorChangeReason } from '../../editor/common/cursorEvents.js';
import { StandardTokenType } from '../../editor/common/encodedTokenAttributes.js';
import { Handler } from '../../editor/common/editorCommon.js';
import { CommandsRegistry, ICommandService } from '../../platform/commands/common/commands.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { IKeybindingService } from '../../platform/keybinding/common/keybinding.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { ITerminalService } from '../contrib/terminal/browser/terminal.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { arrowEntrance, arrowTarget, choicesLeft, chordOf, codeDigits, controlOf, firstRow, ICaretStop, IPhoneKey, KEY_ROW_HEIGHT, MovePad, secondRow, strokeOf, swipesUp, tabLeavesPair, terminalFirstRow, terminalSecondRow } from './mihrabKeys.js';
import { isSideBySide, PHONE_CLASS } from './mihrabPhone.js';
import { cutPhoneEdges, reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';

const OWNER = 'mihrabKeyRow';

/** الصفُّ الثاني ظاهر: يقرؤه شريطُ التحديد [T398]. */
export const keyRowMore = observableValue<boolean>('mihrabKeyRowMore', false);

/** ما يمضي قبل أن يتكرّر المفتاحُ المضغوط أو يعرض ما وراءه، ثمّ ما بين التكرارين. */
const HOLD_AFTER = 420, REPEAT_EVERY = 60;

/** كم يُنتظر الحرفُ بعد أن تطوي لوحةُ الشاشة المحدَّدَ وتحذفه، وهي تفعل الثلاثةَ في لحظة. */
const LETTER_WITHIN = 100;

/** ما يأخذ ‏Tab قبلنا: اقتراحٌ في قائمةٍ أو في السطر، وموضعُ القالب التالي. */
const TAB_TAKEN = ['suggestWidgetVisible', 'inlineSuggestionVisible', 'inlineEditIsVisible', 'hasNextTabstop'];

/** ما تكتب فيه الطرفيّة. وما نُطلقه عليه يعامله ‏xterm كما يعامل ما تطلقه لوحةُ المفاتيح. */
const TERMINAL_INPUT = '.xterm-helper-textarea';

/** ما ليس مفتاحًا بعدُ: تطلقه لوحةُ الشاشة قبل الحرف، أو يُضغط مع غيره. */
const KEEPS_CTRL = new Set(['Unidentified', 'Process', 'Dead', 'Shift', 'Control', 'Alt', 'AltGraph', 'Meta', 'CapsLock']);

/** لا اختصارَ لها في المتصفّح: يتولّاها هو حين تُضغط على لوحةٍ موصولة. */
const CLIPBOARD: { readonly [chord: string]: string } = {
	'ctrl+c': 'editor.action.clipboardCopyAction', 'ctrl+x': 'editor.action.clipboardCutAction', 'ctrl+v': 'editor.action.clipboardPasteAction',
};

export class MihrabKeyRow extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabKeyRow';

	private readonly element = $('.mihrab-key-row', { role: 'toolbar' });
	private readonly keys = this._register(new DisposableStore());
	private readonly frame = this._register(new MutableDisposable());
	private readonly repeat = this._register(new MutableDisposable<DisposableStore>());
	/** ما يعرضه مفتاحٌ مضغوط، إلى أن يُختار منه. */
	private readonly choices = this._register(new MutableDisposable<DisposableStore>());
	/** يأخذ الحرفَ التالي لـ‏Ctrl قبل أن يكتبه المحرّر. */
	private readonly nextText = this._register(new MutableDisposable());
	private readonly digits = this._register(new MutableDisposable());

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
		@ICommandService private readonly commandService: ICommandService,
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
		this._register(layoutService.onDidLayoutMainContainer(later)); // أُدير الهاتفُ واللوحةُ مفتوحة
		this._register(layoutService.onDidChangePartVisibility(later)); // كُبِّرت اللوحةُ وفيها حقلٌ بلا صفّ مفاتيح، فلا يتغيّر بعدها حجمُ المنضدة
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
		this._register(addDisposableListener(mainWindow, EventType.POINTER_DOWN, e => {
			if (!isHTMLElement(e.target) || !e.target.closest('.mihrab-key-choices')) {
				this.choices.clear();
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
		const wasShown = this.shown, before = this.editor ?? this.terminal;
		this.terminal = phone && isHTMLElement(active) && active.matches(TERMINAL_INPUT) ? active : undefined;
		this.editor = phone && !this.terminal ? this.focusedEditor() : undefined;
		if (before !== (this.editor ?? this.terminal)) {
			this.choices.clear();
			this.setCtrl(false);
			this.digits.value = this.editor?.onDidType(text => {
				this.choices.clear(); // لمسةُ لوحة الشاشة لا تصل الصفحة، فلا يُغلق بها المعروض
				this.toCodeDigits(text);
			});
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
		this.cut(phone && isHTMLElement(active) ? active.closest<HTMLElement>('.part') : null);
		this.reserve();
	}

	/** بالعرض [T409]: لا يبقى فوق لوحة المفاتيح إلّا ما يُكتب فيه، وعنوانُه وشريطا العنوان والحالة خارج الشاشة. */
	private cut(part: HTMLElement | null): void {
		const { mainContainer } = this.layoutService, { width, height } = mainContainer.getBoundingClientRect();
		// eslint-disable-next-line no-restricted-syntax
		const grid = mainContainer.querySelector<HTMLElement>(':scope > .monaco-grid-view'), title = part?.querySelector<HTMLElement>(':scope > .title, .editor-group-container.active > .title');
		// لوحةٌ فوقها المحرّر: كلُّ قصٍّ يطيله فتنزل، فيكبر القصُّ بلا نهاية. فمن يكتب فيها تُكبَّر له. ومن يكتب في المحرّر لا يتحرّك أعلاه.
		const wide = !!part && isSideBySide(width, height), under = !!part?.classList.contains('panel') && this.layoutService.isVisible(Parts.EDITOR_PART, mainWindow);
		if (!grid || !part || !wide || under) {
			cutPhoneEdges(this.layoutService, 0, 0);
			if (wide && under) {
				this.layoutService.toggleMaximizedPanel();
			}
			return;
		}
		// ‏offsetTop لا ‏getBoundingClientRect: المتصفّحُ قد يمرّر جزءًا ليُظهر المؤشّر.
		const topOf = (node: HTMLElement) => {
			let top = 0;
			for (let at: Element | null = node; isHTMLElement(at) && at !== grid; at = at.offsetParent) {
				top += at.offsetTop;
			}
			return top;
		};
		// eslint-disable-next-line no-restricted-syntax
		const status = grid.querySelector<HTMLElement>('.part.statusbar'), end = topOf(part) + part.offsetHeight;
		// وشريطُ الحالة مخفيٌّ على الهاتف [T623]: فآخرُ المنضدة آخرُ خانة الجزء، وبينهما هامشُه.
		const last = status?.offsetHeight ? status : part.closest<HTMLElement>('.split-view-view') ?? part;
		cutPhoneEdges(this.layoutService, title ? topOf(title) + title.offsetHeight : topOf(part), topOf(last) + last.offsetHeight - end);
	}

	private get shown(): boolean {
		return !!this.editor || !!this.terminal;
	}

	private focusedEditor(): ICodeEditor | undefined {
		const editor = this.codeEditorService.getFocusedCodeEditor();
		return editor?.hasTextFocus() && !editor.getOption(EditorOption.readOnly) ? editor : undefined;
	}

	private reserve(): void {
		keyRowMore.set(this.shown && this.more, undefined);
		reservePhoneBar(this.layoutService, OWNER, this.shown ? KEY_ROW_HEIGHT * (this.more ? 2 : 1) : 0);
		// قصُر المحرّرُ باللوحة والصفّ، وقد يكون المؤشّرُ فيما غاب منه.
		const position = this.editor?.getPosition();
		if (position) {
			this.editor!.revealPositionInCenterIfOutsideViewport(position);
		}
	}

	private draw(): void {
		const languageId = this.editor?.getModel()?.getLanguageId();
		const key = `${!!this.terminal} ${languageId} ${this.more} ${this.editor?.isSimpleWidget}`;
		if (key === this.drawn) {
			return;
		}
		this.drawn = key;
		this.keys.clear();
		this.repeat.clear();
		this.choices.clear();
		clearNode(this.element);
		this.element.ariaLabel = this.terminal ? 'مفاتيح الطرفيّة' : 'مفاتيح الشيفرة';
		if (this.more) {
			this.drawRow('.keys.more', this.terminal ? terminalSecondRow() : secondRow(languageId, !!this.editor?.isSimpleWidget));
		}
		this.drawRow('.keys', this.terminal ? terminalFirstRow() : firstRow(languageId));
	}

	private drawRow(row: string, keys: readonly IPhoneKey[]): void {
		const container = append(this.element, $(row));
		for (const key of keys) {
			const button = append(container, $('button.key', { tabIndex: -1, 'aria-label': key.name }));
			if (key.up) {
				append(button, $('span.up', { 'aria-hidden': 'true' }, key.up.label));
			}
			if (key.act && !key.label) {
				append(button, $(key.act === 'move' ? 'span.codicon.codicon-move' : 'span.codicon.codicon-ellipsis'));
			} else {
				append(button, $('span', undefined, key.label));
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
		let pad: MovePad | undefined, used = false, x = 0, y = 0, at = 0;
		const up = () => {
			this.repeat.clear();
			button.classList.remove('down', 'swiped');
		};
		const swipes = (e: PointerEvent) => !!key.up && swipesUp(e.clientX - x, e.clientY - y);
		// بوقت اللمسة لا بوقت وصولها: على هاتفٍ مشغولٍ يسبقها مؤقّتُ الضغط المطوّل، فيُعرض ما لم يُطلب ويُختار منه.
		const tooEarly = (e: PointerEvent) => {
			if (used && key.hold && e.timeStamp - at < HOLD_AFTER) {
				used = false;
				this.choices.clear();
			}
		};
		this.keys.add(addDisposableListener(button, EventType.POINTER_DOWN, e => {
			button.classList.add('down');
			used = false;
			[x, y, at] = [e.clientX, e.clientY, e.timeStamp];
			this.shell.tap();
			if (key.act === 'move' || key.up || key.hold) {
				button.setPointerCapture(e.pointerId);
			}
			if (key.act === 'move') {
				pad = new MovePad();
			} else if (key.hold) {
				this.repeat.value = new DisposableStore();
				this.repeat.value.add(disposableTimeout(() => {
					used = true;
					this.offer(button, key);
				}, HOLD_AFTER));
			} else if (key.repeat) {
				const store = this.repeat.value = new DisposableStore();
				const again = () => {
					used = true;
					store.add(disposableTimeout(again, REPEAT_EVERY)); // قبل الفعل: فإن أخفى الصفَّ أُلغي
					this.run(key);
				};
				store.add(disposableTimeout(again, HOLD_AFTER));
			}
		}));
		this.keys.add(addDisposableListener(button, EventType.POINTER_MOVE, e => {
			if (!pad) {
				if (swipes(e)) {
					tooEarly(e);
				}
				if (used && key.hold) {
					this.point(e);
				} else if (key.up && button.classList.contains('down')) {
					const swiped = swipes(e);
					button.classList.toggle('swiped', swiped);
					if (swiped) {
						this.repeat.clear();
					}
				}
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
		this.keys.add(addDisposableListener(button, EventType.POINTER_UP, e => {
			used ||= !!pad?.moved;
			pad = undefined;
			up();
			tooEarly(e);
			if (used && key.hold) {
				this.point(e)?.click(); // رُفع الإصبعُ على ما اختاره. وإن رُفع على المفتاح بقي المعروضُ ليُلمس
			} else if (!used && swipes(e)) { // لا آخرَ حركة: النفضةُ السريعةُ قد تُرفع بلا حركة
				used = true;
				this.run(key.up!);
			}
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

	/** يعرض فوق المفتاح ما وراءه، ولا يخرج من عرض الشاشة. */
	private offer(button: HTMLElement, { up, hold = [] }: IPhoneKey): void {
		const store = this.choices.value = new DisposableStore();
		const list = append(this.element, $('.mihrab-key-choices', { role: 'group', 'aria-label': 'رموز أخرى' }));
		store.add(toDisposable(() => list.remove()));
		for (const key of hold) {
			const choice = append(list, $('button.key', { tabIndex: -1, 'aria-label': key.name }, key.label));
			store.add(addDisposableListener(choice, EventType.CLICK, () => {
				this.choices.clear();
				this.run(key);
			}));
		}
		const row = this.element.getBoundingClientRect(), at = button.getBoundingClientRect();
		list.style.left = `${choicesLeft(at.left - row.left + at.width / 2, hold.indexOf(up!), hold.length, list.offsetWidth, row.width)}px`;
		list.style.bottom = `${row.bottom - at.top + 4}px`;
		this.shell.tap();
	}

	/** ⇒ ما تحت الإصبع من المعروض، ويُضاء. */
	private point(e: PointerEvent): HTMLElement | undefined {
		let pointed: HTMLElement | undefined;
		for (const choice of this.element.querySelectorAll<HTMLElement>('.mihrab-key-choices .key')) {
			const { left, right, top, bottom } = choice.getBoundingClientRect();
			// والإصبعُ يغطّي ما يختاره، فيكفي أن يكون تحته أو فوقه بقليل.
			const on = e.clientX >= left && e.clientX < right && e.clientY >= top - 24 && e.clientY < bottom + 4;
			choice.classList.toggle('down', on);
			pointed = on ? choice : pointed;
		}
		return pointed;
	}

	private run(key: IPhoneKey): void {
		if (key.act === 'ctrl') {
			this.setCtrl(!this.ctrl);
		} else if (key.act) {
			// لمسةُ التحريك تُظهر الأسهم، وهي بديلُ السحب. ولا تُخفيها: من لمسه يريدها.
			this.more = key.act === 'move' || !this.more;
			if (!this.more && this.editor) {
				this.setCtrl(false); // اختفى مفتاحُه، فلا يُعرف أنّه مضغوط
			}
			this.draw();
			this.reserve();
		} else if (key.press) {
			this.press(key.press);
		} else if (key.type) {
			if (this.terminal) {
				this.write(this.ctrl ? controlOf(key.type) ?? key.type : key.type);
			} else if (!this.ctrl || !this.chord(key.type)) {
				this.editor?.trigger('keyboard', Handler.Type, { text: key.type });
			}
		}
	}

	/** بلا إعادة رسم: يبقى الصفُّ الثاني حيث سُحب، وينطق قارئُ الشاشة أنّ المفتاحَ صار مضغوطًا. */
	private setCtrl(on: boolean): void {
		this.ctrl = on;
		this.nextText.value = on && this.editor ? this.takeNextText() : undefined;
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

	/** ‏Ctrl مع هذا الحرف في المحرّر، كما لو ضُغطا على لوحةٍ موصولة. ⇒ أله معه معنى؟ */
	private chord(text: string): boolean {
		const chord = chordOf(text), target = getActiveElement();
		this.setCtrl(false);
		if (!chord || !target) {
			return false;
		}
		if (CLIPBOARD[chord] && !this.keybindingService.inChordMode) {
			this.commandService.executeCommand(CLIPBOARD[chord]);
		} else {
			this.keybindingService.dispatchByUserSettingsLabel(chord, target);
		}
		return true;
	}

	/**
	 * لوحةُ الشاشة تكتب في المحرّر بـ‏EditContext: لا مفتاحَ يُعرف، ولا حدثَ يُلغى، والمحرّرُ يسمعه قبلنا لأنّه سجّل قبلنا، ولا
	 * ينفع ‏capture. فنأخذ الأمرَ الذي يكتب به ولا ننفّذه، ثمّ نسمع الحدثَ بعده فنعرف الحرف، ونعيد النصَّ كما كان: فيه المحدَّدُ الذي سيُنسخ.
	 */
	private takeNextText(): IDisposable | undefined {
		const input = getActiveElement(), context = isHTMLElement(input) ? input.editContext : undefined;
		if (!context) {
			return undefined;
		}
		const store = new DisposableStore(), waiting = store.add(new MutableDisposable());
		const read = () => ({ text: context.text, start: context.selectionStart, end: context.selectionEnd });
		let was = read(), restoring = false, taken: (() => void)[] = [];
		const keep = () => { was = taken.length ? was : read(); };
		store.add(addDisposableListener(input!, EventType.KEY_DOWN, keep, true));
		store.add(this.editor!.onDidChangeCursorSelection(keep));
		for (const id of [Handler.Type, Handler.ReplacePreviousChar, Handler.CompositionType]) {
			store.add(CommandsRegistry.registerCommand(id, (_accessor, payload) => {
				if (!restoring) {
					taken.push(() => this.commandService.executeCommand(id, payload));
				}
			}));
		}
		const heard = (e: Event) => {
			const { text } = e as TextUpdateEvent;
			if (restoring) {
				return;
			}
			if (!text) {
				// فوق المحدَّد ترسل اللوحةُ طيَّه وحذفَه ثمّ الحرف. وإن لم يأتِ حرفٌ فهو الحذف.
				waiting.value = disposableTimeout(() => this.setCtrl(false), LETTER_WITHIN);
				return;
			}
			if (!chordOf(text)) {
				this.setCtrl(false);
				return;
			}
			taken = [];
			// ويحفظ المحرّرُ موضعَ آخرِ ما كُتب، فلو بقي عنده لمحا الحرفُ التالي ما قبله: نخبره أنّه عاد.
			restoring = true;
			context.dispatchEvent(Object.assign(new Event('textupdate'), { text: '', updateRangeStart: was.start, updateRangeEnd: was.start, selectionStart: was.start, selectionEnd: was.end }));
			restoring = false;
			context.updateText(0, context.text.length, was.text);
			context.updateSelection(was.start, was.end);
			this.chord(text);
		};
		context.addEventListener('textupdate', heard);
		store.add(toDisposable(() => {
			context.removeEventListener('textupdate', heard);
			if (getActiveElement() === input) {
				taken.forEach(write => write()); // ما ليس له يُكتب كما هو. وآخرًا، بعد أن تُترك الأوامرُ لأصحابها
			}
		}));
		return store;
	}

	/** أرقامُ اللوحة العربيّة تصير ‏0 إلى 9 في الشيفرة وحدَها. واللصقُ لا يمرّ من هنا. */
	private toCodeDigits(text: string): void {
		const editor = this.editor, model = editor?.getModel(), selections = editor?.getSelections();
		if (!model || !selections) {
			return;
		}
		const edits = [];
		for (const { positionLineNumber: line, positionColumn: column } of selections) {
			const range = new Range(line, column - text.length, line, column);
			if (range.startColumn < 1 || model.getValueInRange(range) !== text) {
				continue;
			}
			model.tokenization.forceTokenization(line);
			const tokens = model.tokenization.getLineTokens(line), index = tokens.findTokenIndexAtOffset(range.startColumn - 1);
			const digits = codeDigits(text, tokens.getLanguageId(index), tokens.getStandardTokenType(index) === StandardTokenType.Other,
				model.getLineContent(line).slice(0, range.startColumn - 1));
			if (digits) {
				edits.push({ range, text: digits });
			}
		}
		if (edits.length) {
			editor!.executeEdits(OWNER, edits); // بلا وقفةٍ في التراجع: خطوةٌ واحدةٌ مع ما كُتب
		}
	}

	/** حرفٌ كُتب و‏Ctrl ينتظره. وما لا معنى له معه يُكتب كما هو. */
	private withCtrl(e: Event, text: string | null): void {
		if (this.ctrl && this.editor && e.target === getActiveElement() && text && chordOf(text)) {
			e.preventDefault();
			e.stopPropagation();
			this.chord(text);
			return;
		}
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
		if (this.ctrl) {
			name = `ctrl+${name}`;
			this.setCtrl(false);
		} else if (name === 'tab' && this.leavePair(target)) {
			// بترتيب النصّ لا بسهم: السهمُ الأيمنُ في سطرٍ من اليمين يرجع حرفًا.
			this.editor!.setSelections(this.editor!.getSelections()!.map(s => Selection.fromPositions(s.getPosition().delta(0, 1))));
			return;
		} else if ((name === 'left' || name === 'right') && this.moveSeen(name === 'right')) {
			return;
		}
		this.keybindingService.dispatchByUserSettingsLabel(name, target);
	}

	/** ⇒ هل حُرّك المؤشّرُ كما يُرى. وما لا يُقاس (سطرٌ طويلٌ أو خارجَ الشاشة) وما كلُّه لاتينيٌّ من اليسار: سهمُ المنبع. */
	private moveSeen(right: boolean): boolean {
		const editor = this.editor, selections = editor?.getSelections(), from = editor?.getPosition();
		if (!editor || !from || selections?.length !== 1) {
			return false;
		}
		const rtl = editor.getOption(EditorOption.effectiveTextDirection) === 'rtl', stops = this.caretStops(from.lineNumber, rtl);
		if (!stops?.some(stop => stop.column === from.column)) {
			return false; // ومنه مؤشّرٌ بين حرفٍ وحركته: يضعه البحثُ لا الإصبع
		}
		const go = (lineNumber: number, column: number) => {
			// ‏`Explicit`: وبلا سببٍ يحسبها المنبعُ كتابةً فيفتح الاقتراحات.
			editor._getViewModel()?.setCursorStates('keyboard', CursorChangeReason.Explicit, [CursorState.fromModelSelection(Selection.fromPositions({ lineNumber, column }))]);
			editor.revealPosition({ lineNumber, column });
		};
		const range = selections[0];
		if (!range.isEmpty()) {
			// تحديدٌ في سطرٍ واحد: يُترك من الجهة التي يشير إليها السهم.
			const ends = stops.filter(stop => stop.column === range.startColumn || stop.column === range.endColumn);
			if (range.startLineNumber !== range.endLineNumber || ends.length !== 2 || ends[0].y !== ends[1].y) {
				return false;
			}
			go(from.lineNumber, ends[(ends[0].x > ends[1].x) === right ? 0 : 1].column);
			return true;
		}
		const column = arrowTarget(stops, from.column, right, rtl);
		if (column !== undefined) {
			go(from.lineNumber, column);
			return true;
		}
		// إلى السطر الجار من طرف السطر بأمر السطر التالي أو السابق: يعرف المطويَّ وحدودَ الملفّ. والسهمان يتبعان الشاشةَ في السطر اللاتينيّ، فقد لا يخرجان منه.
		const back = right === rtl, model = editor.getModel()!;
		go(from.lineNumber, back ? 1 : model.getLineMaxColumn(from.lineNumber));
		editor.trigger('keyboard', back ? 'cursorUp' : 'cursorDown', undefined);
		const { lineNumber } = editor.getPosition()!, there = lineNumber === from.lineNumber ? undefined : this.caretStops(lineNumber, true);
		if (lineNumber === from.lineNumber) {
			go(lineNumber, from.column);
		} else {
			go(lineNumber, there ? arrowEntrance(there, right, rtl) : back ? model.getLineMaxColumn(lineNumber) : 1);
		}
		return true;
	}

	/** مواضعُ المؤشّر في السطر: بين الحروف كما تُرى لا بين رموزها، فالحركةُ مع حرفها. */
	private caretStops(lineNumber: number, always: boolean): ICaretStop[] | undefined {
		const editor = this.editor!, text = editor.getModel()!.getLineContent(lineNumber), stops: ICaretStop[] = [];
		if (text.length > 1000 || !(always || containsRTL(text))) {
			return undefined;
		}
		for (let at = 0; ; at += nextCharLength(text, at)) {
			const x = editor.getOffsetForColumn(lineNumber, at + 1);
			if (x < 0) {
				return undefined;
			}
			stops.push({ column: at + 1, x, y: editor.getTopForPosition(lineNumber, at + 1) });
			if (at >= text.length) {
				return stops;
			}
		}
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
