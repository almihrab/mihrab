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
import { $, addDisposableListener, append, clearNode, EventType } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { CancellationTokenSource } from '../../base/common/cancellation.js';
import { onUnexpectedError } from '../../base/common/errors.js';
import { Disposable, DisposableStore, IDisposable, isDisposable, toDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditorService } from '../../editor/browser/services/codeEditorService.js';
import { Range } from '../../editor/common/core/range.js';
import { ContentHoverComputer } from '../../editor/contrib/hover/browser/contentHoverComputer.js';
import { EditorHoverStatusBar } from '../../editor/contrib/hover/browser/contentHoverStatusBar.js';
import { HoverStartSource } from '../../editor/contrib/hover/browser/hoverOperation.js';
import { HoverParticipantRegistry, HoverRangeAnchor, IEditorHoverParticipant, IEditorHoverRenderContext, IHoverPart } from '../../editor/contrib/hover/browser/hoverTypes.js';
import { MenuId, MenuRegistry } from '../../platform/actions/common/actions.js';
import { CommandsRegistry } from '../../platform/commands/common/commands.js';
import { ContextKeyExpr, IContextKey, IContextKeyService, RawContextKey } from '../../platform/contextkey/common/contextkey.js';
import { IInstantiationService } from '../../platform/instantiation/common/instantiation.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { PHONE_CONTEXT } from './mihrabPhone.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { BackRank } from './mihrabShell.js';
import { SheetState, sheetAfterRelease } from './mihrabSheet.js';

/** أمرُ «إظهار التلميح» على الهاتف: لا يشغّل ‏editor.action.showHover، فلا يظهر العائمُ فوق الكلمة. */
export const HOVER_SHEET_COMMAND = 'mihrab.phone.showHover';

/** اللوحُ مفتوح: للاختصارات وما يُشترط به، والرجوعُ يغلقه بسجلّه لا بهذا المفتاح. */
export const MihrabHoverSheetVisible = new RawContextKey<boolean>('mihrabHoverSheetVisible', false, true);

export class MihrabHoverSheet extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabHoverSheet';

	private readonly scrim = $('div.mihrab-sheet-scrim', { 'aria-hidden': 'true' });
	private readonly sheet = $('div.mihrab-hover-sheet', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'التلميح', tabIndex: -1 });
	private readonly handle: HTMLElement;
	private readonly body: HTMLElement;
	private readonly shown = this._register(new DisposableStore());
	private readonly visible: IContextKey<boolean>;
	private readonly back: { set(open: boolean): void } & IDisposable;
	private participants: readonly IEditorHoverParticipant[] = [];
	private state: SheetState = 'half';
	private request = 0;

	constructor(
		@ICodeEditorService private readonly editorService: ICodeEditorService,
		@IInstantiationService private readonly instantiationService: IInstantiationService,
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IContextKeyService contextKeyService: IContextKeyService,
		@IMihrabShellService shell: IMihrabShellService,
	) {
		super();
		this.visible = MihrabHoverSheetVisible.bindTo(contextKeyService);
		this.back = this._register(shell.back.add(BackRank.Hover, () => this.hide()));
		const head = append(this.sheet, $('div.head'));
		this.handle = append(head, $('div.handle', { role: 'button', 'aria-label': 'تكبير التلميح', 'aria-expanded': 'false' }));
		append(this.handle, $('span.grip'));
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
		this._register(addDisposableListener(this.scrim, EventType.CLICK, () => { if (scrimDown) { this.hide(); } scrimDown = false; }));
		this._register(addDisposableListener(close, EventType.CLICK, () => this.hide()));
		let start: number | undefined;
		this._register(addDisposableListener(this.handle, EventType.POINTER_DOWN, e => { start = e.clientY; scrimDown = false; this.handle.setPointerCapture(e.pointerId); }));
		// سحبٌ يقطعه النظامُ لا يُحسب، ولا تبقى بدايتُه لما بعده.
		this._register(addDisposableListener(this.handle, 'pointercancel', () => { start = undefined; }));
		this._register(addDisposableListener(this.handle, EventType.POINTER_UP, e => {
			if (start === undefined) {
				return;
			}
			const next = sheetAfterRelease(this.state, e.clientY - start);
			start = undefined;
			if (next === 'closed') {
				this.hide();
			} else {
				this.setState(next);
				// المقبضُ لا يأخذ التركيز، فيذهب إلى الصفحة: يعود إلى الحوار ولا يضيع موضعُ قارئ الشاشة.
				this.sheet.focus();
			}
		}));
	}

	private setState(state: SheetState): void {
		this.state = state;
		this.sheet.classList.toggle('full', state === 'full');
		this.handle.setAttribute('aria-expanded', String(state === 'full'));
		this.handle.setAttribute('aria-label', state === 'full' ? 'تصغير التلميح' : 'تكبير التلميح');
		this.resized();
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
		const store = this.shown;
		const participants = HoverParticipantRegistry.getAll()
			.map(ctor => this.instantiationService.createInstance(ctor, editor))
			.sort((a, b) => a.hoverOrdinal - b.hoverOrdinal);
		for (const participant of participants) {
			if (isDisposable(participant)) {
				store.add(participant);
			}
		}
		this.participants = participants;
		store.add(toDisposable(() => { this.participants = []; }));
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
		clearNode(this.body);
		append(this.body, $('div.hover-row.empty')).textContent = 'جارٍ تحميل التلميح…';
		this.setState('half');
		this.layoutService.mainContainer.append(this.scrim, this.sheet);
		store.add(toDisposable(() => { this.scrim.remove(); this.sheet.remove(); }));
		this.visible.set(true);
		this.back.set(true);
		// يأخذ اللوحُ التركيزَ لتُغلق لوحةُ الشاشة فلا تغطّي نصفَه الأسفل، ولا يعيده إلى المحرّر بعد إغلاقه فلا تُفتح بلا طلب.
		this.sheet.focus();
	}

	/** يرسم كلُّ مشاركٍ أجزاءَه هو، بترتيب المنبع، ثمّ أزرارَ الإصلاح السريع، في اللوح المعلَّق. */
	private render(store: DisposableStore, participants: readonly IEditorHoverParticipant[], parts: readonly IHoverPart[]): void {
		const fragment = mainWindow.document.createDocumentFragment();
		const statusBar = store.add(this.instantiationService.createInstance(EditorHoverStatusBar));
		const context: IEditorHoverRenderContext = {
			fragment,
			statusBar,
			onContentsChanged: () => participants.forEach(p => p.handleContentsChanged?.()),
			setMinimumDimensions: () => { },
			hide: () => this.hide(),
			focus: () => this.sheet.focus(),
		};
		for (const participant of participants) {
			const own = parts.filter(part => part.owner === participant);
			if (own.length) {
				store.add(participant.renderHoverParts(context, own));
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

	private hide(): void {
		// كلُّ إغلاقٍ يُبطل الطلبَ الجاري، فلا يُرسم بعده على مشاركين أُزيلوا.
		this.request++;
		this.shown.clear();
		this.visible.set(false);
		this.back.set(false);
	}
}

registerWorkbenchContribution2(MihrabHoverSheet.ID, MihrabHoverSheet, WorkbenchPhase.AfterRestored);
