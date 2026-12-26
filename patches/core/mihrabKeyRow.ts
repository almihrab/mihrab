/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — صفُّ مفاتيح الشيفرة فوق لوحة الشاشة (الطبقة 3) [PHN-01 · T363].
 *
 *  لوحةُ مفاتيح الهاتف بلا ‏Tab ولا أسهم، وأقواسُها بعد صفحةٍ أو صفحتين. يستورده ‏workbench.web.main.ts وحدَه
 *  (‏build/patch_phone_mode.py). والمفاتيحُ ومنطقُها في ‏mihrabKeys.ts، والمكانُ في ‏mihrabPhoneBar.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabKeyRow.css';
import { $, addDisposableListener, append, clearNode, EventType, getActiveElement, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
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
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { firstRow, IPhoneKey, KEY_ROW_HEIGHT, MovePad, secondRow, tabLeavesPair } from './mihrabKeys.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';

const OWNER = 'mihrabKeyRow';

/** ما يمضي قبل أن يتكرّر المفتاحُ المضغوط، ثمّ ما بين التكرارين. */
const REPEAT_AFTER = 420, REPEAT_EVERY = 60;

/** ما يأخذ ‏Tab قبلنا: اقتراحٌ في قائمةٍ أو في السطر، وموضعُ القالب التالي. */
const TAB_TAKEN = ['suggestWidgetVisible', 'inlineSuggestionVisible', 'inlineEditIsVisible', 'hasNextTabstop'];

export class MihrabKeyRow extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabKeyRow';

	private readonly element = $('.mihrab-key-row', { role: 'toolbar', 'aria-label': 'مفاتيح الشيفرة' });
	private readonly keys = this._register(new DisposableStore());
	private readonly frame = this._register(new MutableDisposable());
	private readonly repeat = this._register(new MutableDisposable<DisposableStore>());

	/** المحرّرُ الذي يُكتب فيه الآن، ومعه الصفُّ ظاهر. */
	private editor: ICodeEditor | undefined;
	/** لغةُ ما رُسم، ليُعاد الرسمُ إن تغيّرت. */
	private drawn: string | undefined;
	private more = false;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@ICodeEditorService private readonly codeEditorService: ICodeEditorService,
		@IKeybindingService private readonly keybindingService: IKeybindingService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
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
		// لمسةٌ على مفتاحٍ لا تأخذ المؤشّرَ من المحرّر، وإلّا انغلقت لوحةُ الشاشة: الأوّلُ للضغط المطوّل، فأندرويد ينقل به المؤشّرَ
		// بلا ‏mousedown، والثاني للفأرة.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
	}

	private update(): void {
		const editor = this.shell.keyboard && this.layoutService.mainContainer.classList.contains(PHONE_CLASS) ? this.focusedEditor() : undefined;
		const shown = !!editor, wasShown = !!this.editor;
		this.editor = editor;
		if (editor) {
			this.draw(editor.getModel()?.getLanguageId());
			if (!wasShown) {
				append(this.layoutService.mainContainer, this.element);
			}
		} else {
			this.repeat.clear(); // قد يختفي الصفُّ والإصبعُ على سهم، فلا يصل رفعُه
			this.element.remove();
		}
		this.reserve(shown);
	}

	private focusedEditor(): ICodeEditor | undefined {
		const editor = this.codeEditorService.getFocusedCodeEditor();
		return editor?.hasTextFocus() && !editor.getOption(EditorOption.readOnly) ? editor : undefined;
	}

	private reserve(shown: boolean): void {
		reservePhoneBar(this.layoutService, OWNER, shown ? KEY_ROW_HEIGHT * (this.more ? 2 : 1) : 0);
		// قصُر المحرّرُ باللوحة والصفّ، وقد يكون المؤشّرُ فيما غاب منه.
		const position = this.editor?.getPosition();
		if (position) {
			this.editor!.revealPositionInCenterIfOutsideViewport(position);
		}
	}

	private draw(languageId: string | undefined): void {
		const key = `${languageId} ${this.more}`;
		if (key === this.drawn) {
			return;
		}
		this.drawn = key;
		this.keys.clear();
		this.repeat.clear();
		clearNode(this.element);
		if (this.more) {
			this.drawRow('.keys.more', secondRow(languageId));
		}
		this.drawRow('.keys', firstRow(languageId));
	}

	private drawRow(row: string, keys: readonly IPhoneKey[]): void {
		const container = append(this.element, $(row));
		for (const key of keys) {
			const button = append(container, $('button.key', { tabIndex: -1, 'aria-label': key.name }));
			if (key.act) {
				append(button, $(key.act === 'move' ? 'span.codicon.codicon-move' : 'span.codicon.codicon-ellipsis'));
			} else {
				button.textContent = key.label;
				button.classList.toggle('word', key.label.length > 2 && !!key.press);
			}
			if (key.act === 'more') {
				button.setAttribute('aria-pressed', String(this.more));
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
		if (key.act) {
			// لمسةُ التحريك تُظهر الأسهم، وهي بديلُ السحب. ولا تُخفيها: من لمسه يريدها.
			this.more = key.act === 'move' || !this.more;
			this.draw(this.editor?.getModel()?.getLanguageId());
			this.reserve(!!this.editor);
		} else if (key.press) {
			this.press(key.press);
		} else if (key.type) {
			this.editor?.trigger('keyboard', Handler.Type, { text: key.type });
		}
	}

	private press(name: string): void {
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
