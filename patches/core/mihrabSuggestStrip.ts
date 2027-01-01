/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الاقتراحاتُ في شريطٍ فوق صفّ المفاتيح على الهاتف (الطبقة 3) [PHN-01 · T408].
 *
 *  ما بقي من المحرّر فوق لوحة المفاتيح نحو خمسة عشر سطرًا، ونافذةُ الاقتراحات تغطّي أكثرَها وصفوفُها أصغرُ من الإصبع. فيُعرض ما فيها
 *  في شريط. يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py). والمنطقُ في ‏mihrabSuggest.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabSuggestStrip.css';
import { $, addDisposableListener, append, EventType, reset, scheduleAtNextAnimationFrame } from '../../base/browser/dom.js';
import { renderIcon } from '../../base/browser/ui/iconLabel/iconLabels.js';
import { mainWindow } from '../../base/browser/window.js';
import { Disposable, DisposableMap, DisposableStore, MutableDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { CompletionItemKinds } from '../../editor/common/languages.js';
import { CompletionItem } from '../../editor/contrib/suggest/browser/suggest.js';
import { SuggestController } from '../../editor/contrib/suggest/browser/suggestController.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { placeStrip } from './mihrabSelectionStrip.js';
import { reachSuggestion, suggestedLabel, SUGGEST_LIMIT } from './mihrabSuggest.js';

const SUGGESTING_CLASS = 'mihrab-suggesting';

export class MihrabSuggestStrip extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabSuggestStrip';

	private readonly element = $('.mihrab-suggest-strip', { role: 'toolbar', 'aria-label': 'الاقتراحات' });
	private readonly frame = this._register(new MutableDisposable());
	private readonly editors = this._register(new DisposableMap<ICodeEditor>());

	private editor: ICodeEditor | undefined;
	private items: readonly CompletionItem[] = [];
	private drawn: readonly CompletionItem[] = [];
	private focused: number | undefined;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@ICodeEditorService codeEditorService: ICodeEditorService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// كما في صفّ المفاتيح: لا يأخذ المؤشّرَ من المحرّر، باللمس ولا بالفأرة.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
		this._register(shell.onDidChangeKeyboard(this.later));
		this._register(codeEditorService.onCodeEditorAdd(editor => this.watch(editor)));
		this._register(codeEditorService.onCodeEditorRemove(editor => {
			this.editors.deleteAndDispose(editor);
			this.forget(editor);
		}));
		for (const editor of codeEditorService.listCodeEditors()) {
			this.watch(editor);
		}
	}

	private readonly later = () => { this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update()); };

	private watch(editor: ICodeEditor): void {
		const store = new DisposableStore();
		this.editors.set(editor, store);
		// بعد أوّل اقتراحٍ لا قبله: نافذةُ المنبع تُنشأ حين تلزم.
		let listening = false;
		const controller = SuggestController.get(editor);
		if (!controller || editor.isSimpleWidget) {
			return;
		}
		store.add(controller.model.onDidSuggest(e => {
			if (e.triggerOptions.shy) {
				return;
			}
			if (!listening) {
				listening = true;
				const widget = controller.widget.value;
				store.add(widget.onDidFocus(({ index }) => {
					if (this.editor === editor) {
						this.focused = index;
						this.later();
					}
				}));
				store.add(widget.onDidHide(() => this.forget(editor)));
			}
			this.editor = editor;
			this.items = e.completionModel.items.slice(0, SUGGEST_LIMIT);
			this.focused = controller.widget.value.getFocusedItem()?.index; // اختاره المنبعُ قبل أن يبلغنا الخبر
			this.later();
		}));
		store.add(controller.model.onDidCancel(({ retrigger }) => {
			if (!retrigger) { // وإلّا فنافذةُ المنبع باقيةٌ حتّى يصل الجواب، والشريطُ كذلك
				this.forget(editor);
			}
		}));
		store.add(editor.onDidLayoutChange(this.later));
	}

	private forget(editor: ICodeEditor): void {
		if (this.editor === editor) {
			this.editor = undefined;
			this.items = [];
			this.focused = undefined;
			this.later();
		}
	}

	private update(): void {
		const container = this.layoutService.mainContainer;
		// بلا لوحة شاشةٍ لا صفَّ مفاتيح ولا شريط، وتبقى نافذةُ المنبع لمن له لوحةُ مفاتيح.
		const shown = !!this.editor?.hasTextFocus() && this.items.length > 0 && this.shell.keyboard && container.classList.contains(PHONE_CLASS);
		container.classList.toggle(SUGGESTING_CLASS, shown);
		if (!shown) {
			this.element.remove();
			this.drawn = [];
			return;
		}
		if (this.drawn !== this.items) {
			this.drawn = this.items;
			reset(this.element, ...this.items.map((item, index) => this.button(item, index)));
			this.element.scrollLeft = 0;
		}
		if (container.lastElementChild !== this.element) { // آخرًا: فوق شريط التحديد. وإعادتُه إلى مكانه تعيد تمريرَه إلى أوّله
			append(container, this.element);
		}
		for (const [index, node] of [...this.element.children].entries()) {
			node.setAttribute('aria-current', String(index === this.focused));
		}
		if (this.focused) {
			this.element.children[this.focused]?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
		}
		if (!placeStrip(this.editor!, this.element, container)) {
			SuggestController.get(this.editor!)?.cancelSuggestWidget(); // لا مكانَ للشريط [T1194]: لا يبقى اقتراحٌ لا يُرى فيقبله Tab أو Enter
		}
	}

	private button(item: CompletionItem, index: number): HTMLElement {
		const { label, detail } = suggestedLabel(item.completion.label);
		const node = $<HTMLButtonElement>('button', { tabIndex: -1, 'aria-label': `${label}${detail}` }, renderIcon(CompletionItemKinds.toIcon(item.completion.kind)), label, $('span.detail', undefined, detail));
		node.addEventListener(EventType.CLICK, () => this.accept(item, index));
		return node;
	}

	private accept(item: CompletionItem, index: number): void {
		const controller = this.editor && SuggestController.get(this.editor);
		if (!controller) {
			return;
		}
		this.shell.tap();
		const widget = controller.widget.value;
		if (reachSuggestion(widget, index, () => widget.getFocusedItem()?.item === item ? index : undefined)) {
			controller.acceptSelectedSuggestion(false, false);
		}
	}
}

registerWorkbenchContribution2(MihrabSuggestStrip.ID, MihrabSuggestStrip, WorkbenchPhase.BlockRestore);
