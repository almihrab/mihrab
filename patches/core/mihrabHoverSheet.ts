/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — التلميحُ في لوحٍ سفليٍّ على الهاتف (الطبقة 3) [PHN-01 · T672].
 *
 *  لا فأرةَ على الهاتف تقف على الكلمة، واللمسةُ تضع المؤشّرَ وتفتح لوحةَ الشاشة. فالتلميحُ بندٌ «إظهار التلميح» في قائمة المحرّر
 *  (من «المزيد» في شريط التحديد) وفي لوحة الأوامر، يعمل على الكلمة التي عليها المؤشّر، ويُعرض في لوحٍ سفليٍّ أقصاه نصفُ الشاشة
 *  يُسحب إلى كلّها (قرارُ المالك 2026-12-26). ومحتواه من مشاركي تلميح المنبع أنفسِهم، بلا عائمِه: الشرحُ والتشخيصُ
 *  وأزرارُ الإصلاح السريع ومنتقي الألوان كما يرسمها المنبع.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py). ومنطقُ السحب في ‏mihrabSheet.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabHoverSheet.css';
import { $, addDisposableListener, append, clearNode, DisposableResizeObserver, EventType, getActiveElement } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { CancellationTokenSource } from '../../base/common/cancellation.js';
import { onUnexpectedError } from '../../base/common/errors.js';
import { Disposable, DisposableStore, IDisposable, isDisposable, toDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditor } from '../../editor/browser/editorBrowser.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { Range } from '../../editor/common/core/range.js';
import { HoverVerbosityAction } from '../../editor/common/languages.js';
import { ContentHoverComputer } from '../../editor/contrib/hover/browser/contentHoverComputer.js';
import { EditorHoverStatusBar } from '../../editor/contrib/hover/browser/contentHoverStatusBar.js';
import { DECREASE_HOVER_VERBOSITY_ACTION_ID, INCREASE_HOVER_VERBOSITY_ACTION_ID } from '../../editor/contrib/hover/browser/hoverActionIds.js';
import { HoverStartSource } from '../../editor/contrib/hover/browser/hoverOperation.js';
import { HoverParticipantRegistry, HoverRangeAnchor, IEditorHoverParticipant, IEditorHoverRenderContext, IHoverPart, IRenderedHoverParts } from '../../editor/contrib/hover/browser/hoverTypes.js';
import { MarkdownHoverParticipant } from '../../editor/contrib/hover/browser/markdownHoverParticipant.js';
import { MenuId, MenuRegistry } from '../../platform/actions/common/actions.js';
import { CommandsRegistry, ICommandService } from '../../platform/commands/common/commands.js';
import { ContextKeyExpr, IContextKey, IContextKeyService, RawContextKey } from '../../platform/contextkey/common/contextkey.js';
import { IInstantiationService } from '../../platform/instantiation/common/instantiation.js';
import { ServiceCollection } from '../../platform/instantiation/common/serviceCollection.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { PHONE_CONTEXT } from './mihrabPhone.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { BackRank } from './mihrabShell.js';
import { dragSheet, scrollAboveSheet, SheetState, sheetAfterRelease } from './mihrabSheet.js';

/** أمرُ «إظهار التلميح» على الهاتف: لا يشغّل ‏editor.action.showHover، فلا يظهر العائمُ فوق الكلمة. */
export const HOVER_SHEET_COMMAND = 'mihrab.phone.showHover';

/** اللوحُ مفتوح: للاختصارات وما يُشترط به، والرجوعُ يغلقه بسجلّه لا بهذا المفتاح. */
export const MihrabHoverSheetVisible = new RawContextKey<boolean>('mihrabHoverSheetVisible', false, true);

export class MihrabHoverSheet extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabHoverSheet';

	private readonly scrim = $('div.mihrab-sheet-scrim', { 'aria-hidden': 'true' });
	private readonly sheet = $('div.mihrab-hover-sheet', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'التلميح', tabIndex: -1 });
	private readonly handle: HTMLElement;
	/** الكلمةُ التي يُعرض تلميحُها: إن ملأ اللوحُ الشاشةَ غطّى سطرَها. */
	private readonly title: HTMLElement;
	private readonly body: HTMLElement;
	private readonly shown = this._register(new DisposableStore());
	private readonly visible: IContextKey<boolean>;
	private readonly back: { set(open: boolean): void } & IDisposable;
	private participants: readonly IEditorHoverParticipant[] = [];
	/** ما رُسم من تلميح اللغة، ومن رسمه: لزرَّي «+» و«−». */
	private details: { participant: MarkdownHoverParticipant; rendered: IRenderedHoverParts<IHoverPart> }[] = [];
	private state: SheetState = 'half';
	/** لا يتّسع النصفُ لما في اللوح: يكبّره المقبض. */
	private grows = false;
	private request = 0;
	/** المحرّرُ الذي يُعرض تلميحُه. */
	private editor: ICodeEditor | undefined;

	constructor(
		@ICodeEditorService private readonly editorService: ICodeEditorService,
		@IInstantiationService private readonly instantiationService: IInstantiationService,
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@ICommandService private readonly commandService: ICommandService,
		@IContextKeyService contextKeyService: IContextKeyService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
	) {
		super();
		this.visible = MihrabHoverSheetVisible.bindTo(contextKeyService);
		this.back = this._register(shell.back.add(BackRank.Hover, () => this.hide()));
		const head = append(this.sheet, $('div.head'));
		this.handle = append(head, $('div.handle'));
		append(this.handle, $('span.grip'));
		this.title = append(this.handle, $('span.title', { dir: 'auto' }));
		const close = append(head, $('button.close', { type: 'button', 'aria-label': 'إغلاق التلميح' }));
		append(close, $('span.codicon.codicon-close'));
		this.body = append(this.sheet, $('div.body.monaco-hover'));
		if (!isMobile) {
			return;
		}
		this._register(CommandsRegistry.registerCommand(HOVER_SHEET_COMMAND, () => this.show()));
		// بلا شرط مزوّد التلميح: التشخيصُ تلميحٌ وإن لم يكن للّغة مزوّد.
		const when = ContextKeyExpr.has(PHONE_CONTEXT);
		this._register(MenuRegistry.appendMenuItem(MenuId.EditorContext, { command: { id: HOVER_SHEET_COMMAND, title: 'إظهار التلميح' }, group: 'navigation', order: 0, when }));
		this._register(MenuRegistry.appendMenuItem(MenuId.CommandPalette, { command: { id: HOVER_SHEET_COMMAND, title: 'إظهار التلميح' }, when }));
		// النقرةُ تقع بعد رفع الإصبع حيث كان، فإن صغر اللوحُ من تحته وقعت على الستار: لا يُغلقه إلّا لمسٌ بدأ عليه.
		let scrimDown = false;
		this._register(addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { scrimDown = true; }));
		// [T700] لمسُ الستار لا يأخذ التركيزَ من اللوح قبل أن يُغلق: وإلّا لم يعد المؤشّرُ إلى المحرّر.
		this._register(addDisposableListener(this.scrim, EventType.MOUSE_DOWN, e => e.preventDefault()));
		this._register(addDisposableListener(this.scrim, EventType.CLICK, () => { if (scrimDown) { this.hide(); } scrimDown = false; }));
		this._register(addDisposableListener(close, EventType.CLICK, () => this.hide()));
		const size = this._register(new DisposableResizeObserver('mihrabHoverSheet', () => {
			if (this.sheet.isConnected) {
				this.fit();
			}
		}));
		this._register(size.observe(this.body));
		// النقرةُ بعد لمس المقبض قد تقع على الستار.
		this._register(addDisposableListener(this.handle, EventType.POINTER_DOWN, () => { scrimDown = false; }));
		dragSheet(this.handle, this.sheet, dy => {
			const before = this.state, next = sheetAfterRelease(before, dy, this.grows);
			if (next === 'closed') {
				return next;
			}
			this.setState(next);
			// المقبضُ لا يأخذ التركيز، فيذهب إلى الصفحة: يعود إلى الحوار ولا يضيع موضعُ قارئ الشاشة.
			this.sheet.focus();
			return next === before ? 'same' : 'changed';
		}, () => this.hide());
	}

	private setState(state: SheetState): void {
		this.state = state;
		this.sheet.classList.toggle('full', state === 'full');
		this.fit();
		this.resized();
	}

	/** [T687] بعد كلّ تغيّرٍ في طول اللوح: هل يكبّره المقبض، وهل غطّى السطرَ الذي يُعرض تلميحُه. */
	private fit(): void {
		const full = this.state === 'full';
		this.grows = full || this.body.scrollHeight > this.body.clientHeight + 1;
		if (this.grows) {
			this.handle.setAttribute('role', 'button');
			this.handle.setAttribute('aria-expanded', String(full));
			this.handle.setAttribute('aria-label', full ? 'تصغير التلميح' : 'تكبير التلميح');
			this.handle.removeAttribute('aria-hidden');
		} else {
			// يبقى ظاهرًا ليُسحب إلى أسفل. ولقارئ الشاشة زرُّ الإغلاق.
			this.handle.setAttribute('role', 'presentation');
			this.handle.setAttribute('aria-hidden', 'true');
			this.handle.removeAttribute('aria-expanded');
			this.handle.removeAttribute('aria-label');
		}
		const position = this.editor?.getPosition(), line = position && this.editor!.getScrolledVisiblePosition(position);
		if (!full && line) {
			const { top, bottom } = this.editor!.getContainerDomNode().getBoundingClientRect();
			// محرّرٌ قصيرٌ داخل محرّر (المعاينة) ينتهي قبل اللوح.
			const hidden = scrollAboveSheet(top, Math.min(bottom, this.sheet.getBoundingClientRect().top), top + line.top, line.height);
			if (hidden) {
				this.editor!.setScrollTop(this.editor!.getScrollTop() + hidden);
			}
		}
	}

	/** منتقي الألوان يقيس نفسَه حين يُنشأ، وهو في جزءٍ غيرِ معلَّق، فقد يخرج صفرًا. فيُعاد قياسُه كما يفعل العائمُ بعد عرضه. */
	private resized(): void {
		for (const participant of this.participants) {
			participant.handleResize?.();
		}
	}

	/**
	 * يُفتح اللوحُ فورًا بـ«جارٍ تحميل التلميح…»، ثمّ يُملأ بما يحسبه مشاركو المنبع عند المؤشّر: المتزامنُ ثمّ ما يأتي من مزوّدي اللغة.
	 * وطلبٌ أحدثُ يُلغي ما قبله ويُبطله، فلا يُرسم تلميحُ موضعٍ سابق.
	 */
	private async show(): Promise<void> {
		const editor = this.editorService.getFocusedCodeEditor() ?? this.editorService.getActiveCodeEditor();
		const position = editor?.getPosition();
		if (!editor?.hasModel() || !position) {
			return;
		}
		this.hide();
		const request = this.request;
		this.editor = editor;
		const word = editor.getModel().getWordAtPosition(position)?.word;
		this.title.textContent = word ?? 'التلميح';
		this.sheet.setAttribute('aria-label', word ? `تلميح ${word}` : 'التلميح');
		const store = this.shown;
		// [T700] أمرُ «+» و«−» عند المنبع يطلب العائم، ولا عائمَ هنا: يُوجَّه إلى ما في اللوح.
		const commands = this.commandService;
		const instantiation = store.add(this.instantiationService.createChild(new ServiceCollection([ICommandService, {
			_serviceBrand: undefined,
			onWillExecuteCommand: commands.onWillExecuteCommand,
			onDidExecuteCommand: commands.onDidExecuteCommand,
			executeCommand: (id, ...args) => id === INCREASE_HOVER_VERBOSITY_ACTION_ID ? this.detail(HoverVerbosityAction.Increase)
				: id === DECREASE_HOVER_VERBOSITY_ACTION_ID ? this.detail(HoverVerbosityAction.Decrease)
					: commands.executeCommand(id, ...args),
		} satisfies ICommandService])));
		const participants = HoverParticipantRegistry.getAll()
			.map(ctor => instantiation.createInstance(ctor, editor))
			.sort((a, b) => a.hoverOrdinal - b.hoverOrdinal);
		for (const participant of participants) {
			if (isDisposable(participant)) {
				store.add(participant);
			}
		}
		this.participants = participants;
		store.add(toDisposable(() => { this.participants = []; this.details = []; }));
		const tokens = new CancellationTokenSource();
		store.add(toDisposable(() => tokens.dispose(true)));
		this.open(store);
		const computer = new ContentHoverComputer(editor, participants);
		const options = {
			anchor: new HoverRangeAnchor(0, Range.fromPositions(position), undefined, undefined),
			source: HoverStartSource.Keyboard,
			shouldFocus: false,
			insistOnKeepingHoverVisible: false,
		};
		const parts: IHoverPart[] = [...computer.computeSync(options)];
		try {
			for await (const part of computer.computeAsync(options, tokens.token)) {
				parts.push(part);
			}
		} catch (error) {
			// مزوّدٌ يرمي لا يُسقط ما جاء من غيره.
			onUnexpectedError(error);
		}
		if (request !== this.request) {
			return;
		}
		this.render(store, participants, parts);
	}

	/** يعلّق اللوحَ وستارَه في المنضدة وفيه «جارٍ تحميل التلميح…»، ويُعلم الرجوعَ أنّه مفتوح. */
	private open(store: DisposableStore): void {
		this.sheet.style.translate = ''; // أُغلق والإصبعُ تسحبه، فلم يصله رفعُها
		clearNode(this.body);
		append(this.body, $('div.hover-row.empty')).textContent = 'جارٍ تحميل التلميح…';
		this.layoutService.mainContainer.append(this.scrim, this.sheet);
		this.setState('half');
		store.add(toDisposable(() => { this.scrim.remove(); this.sheet.remove(); }));
		this.visible.set(true);
		this.back.set(true);
		// يأخذ اللوحُ التركيزَ لتُغلق لوحةُ الشاشة فلا تغطّي نصفَه الأسفل.
		this.sheet.focus();
	}

	/** يرسم كلُّ مشاركٍ أجزاءَه هو، بترتيب المنبع، ثمّ أزرارَ الإصلاح السريع، في اللوح المعلَّق. */
	private render(store: DisposableStore, participants: readonly IEditorHoverParticipant[], parts: readonly IHoverPart[]): void {
		const fragment = mainWindow.document.createDocumentFragment();
		const statusBar = store.add(this.instantiationService.createInstance(EditorHoverStatusBar));
		const context: IEditorHoverRenderContext = {
			fragment,
			// [T700] بلا اختصارِ الزرّ بعد اسمه: لا مفاتيحَ على الهاتف تضغطه.
			statusBar: {
				addAction: options => {
					const action = statusBar.addAction(options);
					const label = statusBar.actions.at(-1)?.actionContainer.querySelector('.action > span:last-child');
					if (label) {
						label.textContent = options.label;
					}
					return action;
				},
				append: element => statusBar.append(element),
			},
			onContentsChanged: () => participants.forEach(p => p.handleContentsChanged?.()),
			setMinimumDimensions: () => { },
			hide: () => this.hide(),
			focus: () => this.sheet.focus(),
		};
		for (const participant of participants) {
			const own = parts.filter(part => part.owner === participant);
			if (own.length) {
				const rendered = store.add(participant.renderHoverParts(context, own));
				if (participant instanceof MarkdownHoverParticipant) {
					this.details.push({ participant, rendered });
				}
			}
		}
		if (statusBar.hasContent) {
			fragment.append(statusBar.hoverElement);
		}
		clearNode(this.body);
		if (fragment.childNodes.length) {
			this.body.append(fragment);
		} else {
			append(this.body, $('div.hover-row.empty')).textContent = 'لا تلميحَ عند المؤشّر.';
		}
		this.resized();
	}

	/** [T700] «+» أو «−»: يوسّع المنبعُ النوعَ أو يطويه في الجزء الذي فيه الزرُّ الملموس، ويبقى التركيزُ في اللوح وقد ذهب الزرّ. */
	private async detail(action: HoverVerbosityAction): Promise<undefined> {
		const request = this.request;
		const button = getActiveElement();
		for (const { participant, rendered } of this.details) {
			const index = rendered.renderedHoverParts.findIndex(part => part.hoverElement.contains(button));
			if (index >= 0) {
				await participant.updateMarkdownHoverVerbosityLevel(action, index);
			}
		}
		if (request === this.request) {
			this.sheet.focus();
		}
	}

	private hide(): void {
		// كلُّ إغلاقٍ يُبطل الطلبَ الجاري، فلا يُرسم بعده على مشاركين أُزيلوا.
		this.request++;
		const inside = this.sheet.contains(getActiveElement());
		this.shown.clear();
		this.visible.set(false);
		this.back.set(false);
		// [T700] يعود المؤشّرُ إلى المحرّر ومعه شريطُ التحديد: وإلّا بقيت الكلمةُ محدَّدةً وخرج الرجوعُ التالي من التطبيق. وبلا لوحة
		// مفاتيح، ولا يُضمن ذلك إلّا في التطبيق.
		if (inside && this.shell.app) {
			this.shell.read();
			this.editor?.focus();
		}
		this.editor = undefined;
	}
}

registerWorkbenchContribution2(MihrabHoverSheet.ID, MihrabHoverSheet, WorkbenchPhase.AfterRestored);
