/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — زرُّ التشغيل على الهاتف، والناتجُ تحت المحرّر أو بجانبه (الطبقة 3) [PHN-01 · T365 · T403 · T409].
 *
 *  الناتجُ سطحٌ لنا لا لوحةُ المنبع: عنوانٌ واحدٌ فيه الحالةُ و«أوقف»، وتحته طرفيّةُ البرنامج، ويحجز مكانَه كما يحجزه صفُّ
 *  المفاتيح (‏mihrabPhoneBar.ts). فلا تُخفى ألسنةُ اللوحة ولا أدواتُها، ولا تُصغَّر وصاحبُها يريدها كاملة. ويستورده
 *  ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py). وما يُشغَّل وما يقال في ‏mihrabRun.ts، والعمليّةُ في ‏mihrabRunner.ts،
 *  والخطأُ من الناتج في ‏mihrabTrace.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabRunView.css';
import { $, addDisposableListener, append, clearNode, EventType, getActiveElement, isHTMLElement, scheduleAtNextAnimationFrame } from '../../../../base/browser/dom.js';
import { status } from '../../../../base/browser/ui/aria/aria.js';
import { mainWindow } from '../../../../base/browser/window.js';
import { disposableTimeout } from '../../../../base/common/async.js';
import { Codicon } from '../../../../base/common/codicons.js';
import { onUnexpectedError } from '../../../../base/common/errors.js';
import { Event } from '../../../../base/common/event.js';
import { Disposable, DisposableStore, MutableDisposable, toDisposable } from '../../../../base/common/lifecycle.js';
import { isMobile } from '../../../../base/common/platform.js';
import { basename } from '../../../../base/common/resources.js';
import { ThemeIcon } from '../../../../base/common/themables.js';
import { URI } from '../../../../base/common/uri.js';
import { isCodeEditor } from '../../../../editor/browser/editorBrowser.js';
import { ServicesAccessor } from '../../../../editor/browser/editorExtensions.js';
import { Range } from '../../../../editor/common/core/range.js';
import { Action2, IMenu, IMenuService, MenuId, MenuItemAction, registerAction2 } from '../../../../platform/actions/common/actions.js';
import { IClipboardService } from '../../../../platform/clipboard/common/clipboardService.js';
import { ContextKeyExpr, IContextKeyService, RawContextKey } from '../../../../platform/contextkey/common/contextkey.js';
import { INotificationService } from '../../../../platform/notification/common/notification.js';
import { IWorkspaceContextService } from '../../../../platform/workspace/common/workspace.js';
import { IWorkspaceTrustRequestService } from '../../../../platform/workspace/common/workspaceTrust.js';
import { isSideBySide, PHONE_CLASS } from '../../../browser/mihrabPhone.js';
import { phoneBarHeight, phoneSideWidth, reservePhoneBar } from '../../../browser/mihrabPhoneBar.js';
import { MihrabPhoneContext } from '../../../browser/mihrabPhoneMode.js';
import { IMihrabShellService } from '../../../browser/mihrabPhoneShell.js';
import { BackRank, IBackEntry } from '../../../browser/mihrabShell.js';
import { getWorkbenchContribution, IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { EditorInputCapabilities, EditorResourceAccessor, SideBySideEditor } from '../../../common/editor.js';
import { IEditorService } from '../../../services/editor/common/editorService.js';
import { IWorkbenchLayoutService, Parts } from '../../../services/layout/browser/layoutService.js';
import { canRun, commandFor, isCancelled, isRunning, outputHeight, outputWidth, RUN_TITLE_HEIGHT, runAction, RunState, SETTLE, SettledTap, spokenStatus, statusText, stripLabel } from './mihrabRun.js';
import { IMihrabRun, IMihrabRunner } from './mihrabRunner.js';
import { errorIn, fileName, IRunError } from './mihrabTrace.js';

const OWNER = 'mihrabRun';

/** كم تبقى علامةُ «نُسخ» مكان الزرّ. */
const COPIED = 1500;

const HasRunContext = new RawContextKey<boolean>('mihrabHasRun', false, true);
const RunningContext = new RawContextKey<boolean>('mihrabRunning', false, true);
const CanRunContext = new RawContextKey<boolean>('mihrabCanRun', false, true);

const ICONS: { readonly [state in RunState]: ThemeIcon } = {
	running: Codicon.loading, stopping: Codicon.loading, ok: Codicon.pass, failed: Codicon.error, stopped: Codicon.circleSlash, lost: Codicon.debugDisconnect,
};

export class MihrabRunView extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabRunView';

	private readonly button = $<HTMLButtonElement>('button.mihrab-run-button', { tabIndex: -1 });
	private readonly output = $('.mihrab-run-output', { role: 'region', 'aria-label': 'ناتج التشغيل' });
	private readonly title = append(this.output, $<HTMLButtonElement>('button.status'));
	private readonly write = this.action(Codicon.edit, 'اكتب للبرنامج', () => this.type());
	private readonly stopping = this.action(Codicon.debugStop, 'أوقف', () => this.stop());
	private readonly again = this.action(Codicon.debugRerun, 'أعد التشغيل', () => this.restart());
	private readonly copying = this.action(Codicon.copy, 'انسخ الناتج', () => this.copy());
	private readonly closing = this.action(Codicon.chevronDown, 'أخفِ الناتج', () => this.hide());
	/** الخطأُ الذي أوقف البرنامج: رسالتُه وموضعُه، ولمسةٌ إليه. */
	private readonly card = append(this.output, $('.card'));
	private readonly host = append(this.output, $('.pane-body.integrated-terminal'));
	private readonly strip = $<HTMLButtonElement>('button.mihrab-run-strip', { tabIndex: -1 });

	private readonly frame = this._register(new MutableDisposable());
	private readonly writing = this._register(new MutableDisposable());
	private readonly listening = this._register(new MutableDisposable<DisposableStore>());
	private readonly tap = new SettledTap();
	private readonly copied = this._register(new MutableDisposable());
	private readonly settling = this._register(new MutableDisposable());
	/** السطرُ الملوَّن في الملفّ، حتّى يُعدَّل أو يُشغَّل. */
	private readonly marked = this._register(new MutableDisposable<DisposableStore>());
	private back: IBackEntry | undefined;
	/** ما تضيفه الإضافاتُ إلى زرّ التشغيل أعلى المحرّر على الحاسوب، وهو لا يُرى هنا إلّا في «…». */
	private readonly menu = this._register(new MutableDisposable<IMenu>());
	private readonly changes = this._register(new MutableDisposable());

	private run: IMihrabRun | undefined;
	private error: IRunError | undefined;
	/** ملفٌّ ممّا شُغّل: ومنه يُعرف أين يُفتح ملفُّ الخطأ. */
	private origin: URI | undefined;
	private open = false;
	/** كبّره صاحبُه. */
	private tall = false;
	/** يملأ مكانَ المحرّر من غير أن يكبّره أحد، كما في نصف الشاشة: لا يُكبَّر ولا يُصغَّر. */
	private whole = false;
	/** لوحةُ المفاتيح مفتوحةٌ للبرنامج: يأخذ الناتجُ مكانَ المحرّر حتّى تُغلق. */
	private typing = false;
	private busy = false;
	private told: RunState | undefined;
	private drawn = '';
	private readonly line = $('bdi.line');

	private readonly hasRun = HasRunContext.bindTo(this.contextKeyService);
	private readonly running = RunningContext.bindTo(this.contextKeyService);
	private readonly runnable = CanRunContext.bindTo(this.contextKeyService);

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IMihrabRunner private readonly runner: IMihrabRunner,
		@IEditorService private readonly editorService: IEditorService,
		@IWorkspaceContextService private readonly workspaceService: IWorkspaceContextService,
		@IWorkspaceTrustRequestService private readonly trustService: IWorkspaceTrustRequestService,
		@INotificationService private readonly notificationService: INotificationService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@IClipboardService private readonly clipboardService: IClipboardService,
		@IMenuService private readonly menuService: IMenuService,
	) {
		super();
		if (!isMobile) {
			return;
		}

		this._register(addDisposableListener(this.button, EventType.CLICK, () => this.pressed()));
		this._register(addDisposableListener(this.title, EventType.CLICK, () => {
			this.tall = !this.tall;
			this.later();
		}));
		this._register(addDisposableListener(this.strip, EventType.CLICK, () => this.show()));
		this._register(addDisposableListener(this.card, EventType.CLICK, () => this.goToError()));
		// الأزرارُ لا تأخذ المؤشّرَ ممّا يُكتب فيه، كما في صفّ المفاتيح.
		for (const node of [this.button, this.strip, this.title, this.write, this.stopping, this.again, this.copying, this.closing, this.card]) {
			for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
				this._register(addDisposableListener(node, type, e => e.preventDefault()));
			}
		}
		const later = () => this.later();
		this._register(editorService.onDidActiveEditorChange(() => {
			this.makeRoom(); // فتحُ ملفٍّ يُراد به الملفّ
			this.follow();
			later();
		}));
		this._register(runner.onDidChangeAvailable(later));
		this.follow();
		this._register(layoutService.onDidLayoutMainContainer(later));
		this._register(layoutService.onDidChangePartVisibility(later));
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_IN, later));
		this._register(shell.onDidChangeKeyboard(keyboard => {
			this.typing = keyboard && this.output.contains(getActiveElement());
			this.open &&= !keyboard || this.typing || this.wide; // من يكتب في الملفّ يحتاج مكانَه. وبالعرض يعود حين تُغلق
			later();
		}));
		// ما يُفتح ولوحةُ المفاتيح مفتوحةٌ يسبقها إلى زرّ الرجوع، والنظامُ يغلقها أوّلًا.
		this.back = this._register(shell.back.add(BackRank.Output, () => this.shell.keyboard ? this.closeKeyboard() : this.hide()));
		if (runner.available) {
			runner.endLeftover();
		} else {
			this._register(Event.once(runner.onDidChangeAvailable)(() => runner.endLeftover()));
		}
		later();
	}

	/** الهاتفُ بالعرض: الشيفرةُ والناتجُ متجاوران، ولا يغطّي أحدُهما الآخر. */
	private get wide(): boolean {
		const { width, height } = this.layoutService.mainContainer.getBoundingClientRect();
		return isSideBySide(width, height);
	}

	private get beside(): boolean {
		return this.wide && !this.tall && !this.typing;
	}

	/** يُظهر الملفّ: يخفي الناتجَ، وبالعرض يعيده إلى جانبه. */
	private makeRoom(): void {
		this.tall = false;
		this.open &&= this.wide;
	}

	private action(icon: ThemeIcon, name: string, run: () => void): HTMLButtonElement {
		const node = append(this.output, $<HTMLButtonElement>('button.action', { 'aria-label': name }));
		append(node, $(ThemeIcon.asCSSSelector(icon)));
		this._register(addDisposableListener(node, EventType.CLICK, run));
		return node;
	}

	private later(): void {
		this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update());
	}

	private follow(): void {
		const control = this.editorService.activeTextEditorControl; // لا ‏activeEditorPane: المقسومُ في مجموعته لا سياقَ له
		const context = isCodeEditor(control) ? control.invokeWithinContext(accessor => accessor.get(IContextKeyService)) : undefined;
		this.menu.value = context && this.menuService.createMenu(MenuId.EditorTitleRun, context);
		this.changes.value = this.menu.value?.onDidChange(() => this.later());
	}

	/** أمرُ إضافةٍ يشغّل الملفَّ الظاهر، لما لا برنامجَ له في التطبيق. وما له برنامجٌ ينتظره، ولو لم يتّصل الخادمُ بعد. */
	private get contributed(): MenuItemAction | undefined {
		const shown = this.shown;
		if (!shown || shown.ours) {
			return undefined;
		}
		const actions = this.menu.value?.getActions({ arg: shown.resource }).flatMap(([, actions]) => actions).filter(action => action instanceof MenuItemAction);
		return runAction(actions ?? [], ({ item: { icon } }) => ThemeIcon.isThemeIcon(icon) ? icon.id : undefined);
	}

	/** الملفُّ الظاهر، وهل له برنامجٌ في التطبيق. لا مقارنةَ ملفّين ولا معاينة. */
	private get shown(): { readonly resource: URI; readonly ours: boolean } | undefined {
		const control = this.editorService.activeTextEditorControl, model = isCodeEditor(control) ? control.getModel() : undefined;
		const resource = EditorResourceAccessor.getOriginalUri(this.editorService.activeEditor, { supportSideBySide: SideBySideEditor.PRIMARY });
		return model && resource ? { resource, ours: canRun(resource.path, model.getLanguageId(), !!this.editorService.activeEditor?.hasCapability(EditorInputCapabilities.Untitled)) } : undefined;
	}

	/** الملفُّ الظاهرُ إن كان له برنامجٌ في التطبيق يمكن تشغيلُه الآن. */
	private get file(): URI | undefined {
		const shown = this.runner.available ? this.shown : undefined;
		return shown?.ours ? shown.resource : undefined;
	}

	private update(): void {
		const phone = this.layoutService.mainContainer.classList.contains(PHONE_CLASS), file = this.file ?? (this.contributed && this.shown?.resource), run = this.run;
		const running = !!run && isRunning(run.state);
		this.hasRun.set(!!run);
		this.running.set(running);
		this.runnable.set(!!file);
		// الملفّاتُ والبحثُ والطرفيّةُ شاشاتٌ غيرُ المحرّر.
		const covered = !phone || this.layoutService.isVisible(Parts.SIDEBAR_PART) || this.layoutService.isVisible(Parts.PANEL_PART);
		const open = this.open && !!run && !covered && !(this.beside && this.shell.keyboard);

		this.tap.means(running ? 'stop' : 'run', performance.now());
		// وبجانب الناتج زرٌّ لملفٍّ غيرِ الذي شُغّل: «أعد التشغيل» لا يشغّله.
		const other = this.beside && !running && !!file && file.path !== run?.command.path;
		// ومن يكتب بالعرض لا يبقى له إلّا ثلاثةُ أسطر، فلا يغطّيها الزرّ.
		this.place(this.button, !covered && !(this.wide && this.shell.keyboard) && (open ? other : running || !!file));
		this.button.classList.toggle('stop', running);
		const name = running ? `أوقف ${run.name}` : file ? `شغّل ${basename(file)}` : '';
		if (this.button.ariaLabel !== name) {
			this.button.ariaLabel = name;
			clearNode(this.button);
			append(this.button, $(ThemeIcon.asCSSSelector(running ? Codicon.debugStop : Codicon.play)));
		}

		this.place(this.strip, !!run && !covered && !open && !this.shell.keyboard);
		this.place(this.output, open);
		this.back?.set(open);
		this.layout(open);
		if (run) {
			const card = this.card.offsetHeight;
			this.draw(run, running);
			if (this.card.offsetHeight !== card) {
				this.layout(open); // البطاقةُ من ارتفاع الطرفيّة، ولا يُعرف ارتفاعُها إلّا وقد رُسمت
			}
		}
		// ظهر الناتجُ تحت إصبعٍ على الزرّ: اللمسةُ الثانيةُ لا تفتح لوحةَ المفاتيح.
		if (open && !this.host.classList.contains('settled') && !this.settling.value) {
			this.settling.value = disposableTimeout(() => this.host.classList.add('settled'), SETTLE);
		} else if (!open) {
			this.settling.clear();
			this.host.classList.remove('settled');
		}
	}

	private place(node: HTMLElement, shown: boolean): void {
		if (!shown) {
			node.remove();
		} else if (!node.isConnected) {
			append(this.layoutService.mainContainer, node);
		}
	}

	private draw(run: IMihrabRun, running: boolean): void {
		const shown = EditorResourceAccessor.getOriginalUri(this.editorService.activeEditor, { supportSideBySide: SideBySideEditor.PRIMARY });
		const other = shown?.path !== run.command.path; // برنامجُ ملفٍّ غيرِ الظاهر: يقول الشريطُ اسمَه
		const drawn = `${run.name} ${run.state} ${this.tall} ${this.whole} ${other}`, same = drawn === this.drawn;
		if (!same) {
			this.drawn = drawn;
			this.error = run.state === 'failed' ? errorIn(run.output, run.command.cwd) : undefined;
		}
		if (this.strip.isConnected) {
			this.line.textContent = this.error?.message ?? run.last;
		}
		if (same) {
			return; // لم يتغيّر ما يُعرض: لا يُعاد رسمُ زرٍّ تحت الإصبع
		}
		this.drawError();
		const result = { name: run.name, state: run.state, exitCode: run.exitCode, ms: run.ms, silent: !running && !run.output.trim(), line: this.error?.line, file: fileName(this.error) };
		const [label, detail] = statusText(result), icon = ICONS[run.state];
		for (const node of [this.title, this.strip]) {
			clearNode(node);
			append(node, $(ThemeIcon.asCSSSelector(running ? ThemeIcon.modify(icon, 'spin') : icon) + `.${run.state}`));
			append(node, $('span.state', undefined, label));
		}
		if (detail) {
			append(this.title, $('span.detail', undefined, detail));
		}
		this.title.disabled = this.whole;
		this.title.ariaLabel = spokenStatus(result);
		if (!this.whole) {
			append(this.title, $(ThemeIcon.asCSSSelector(this.tall ? Codicon.screenNormal : Codicon.screenFull)));
			this.title.ariaLabel += `. ${this.tall ? 'صغّر الناتج' : 'كبّر الناتج'}`;
		}
		if (other) {
			append(this.strip, $('span.owner', undefined, $('bdi', undefined, run.name)));
		}
		append(this.strip, this.line);
		append(this.strip, $(ThemeIcon.asCSSSelector(Codicon.chevronUp)));
		this.strip.ariaLabel = stripLabel(result, other);
		for (const [node, shown] of [[this.write, run.state === 'running'], [this.stopping, running], [this.again, !running], [this.copying, !running && !result.silent]] as const) {
			node.classList.toggle('hidden', !shown);
		}
		if (run.state !== this.told) {
			this.told = run.state;
			status(spokenStatus(result));
		}
	}

	private drawError(): void {
		clearNode(this.card);
		if (!this.error) {
			return;
		}
		const { message, path, line } = this.error, name = fileName(this.error), at = line === undefined ? '' : `، السطر ${line}`;
		const node = append(this.card, path ? $<HTMLButtonElement>('button.error', { 'aria-label': `اذهب إلى الخطأ: ${message}، ${name}${at}` }) : $('.error'));
		append(node, $(ThemeIcon.asCSSSelector(Codicon.error) + '.failed'));
		append(node, $('span.message', { dir: /[a-z]/i.test(message) ? 'ltr' : 'rtl' }, message));
		if (path) {
			append(node, $('span.place', undefined, $('bdi', undefined, name!), at));
			append(node, $('span.go', undefined, 'اذهب إليه'));
		}
	}

	/** يفتح ملفَّ الخطأ عند سطره. ولا يأخذ المؤشّرَ، فلا تُفتح لوحةُ المفاتيح: يُقرأ أوّلًا، ثمّ تُلمس مواضعُ الكتابة. */
	private async goToError(): Promise<void> {
		if (!this.error?.path || !this.origin) {
			return;
		}
		const { path, line, column } = this.error;
		this.makeRoom();
		this.update(); // المحرّرُ بارتفاعه كلِّه قبل أن يُطلب السطرُ في وسطه
		const selection = line === undefined ? undefined : { startLineNumber: line, startColumn: column ?? 1 };
		const control = (await this.editorService.openEditor({ resource: this.origin.with({ path }), options: { selection, preserveFocus: true } }))?.getControl();
		const model = isCodeEditor(control) ? control.getModel() : undefined;
		if (!isCodeEditor(control) || !model || line === undefined) {
			return;
		}
		const at = Math.min(line, model.getLineCount()); // قصُر بعد أن شُغّل
		control.revealLineInCenter(at);
		const marks = model.deltaDecorations([], [{ range: new Range(at, 1, at, 1), options: { description: OWNER, isWholeLine: true, className: 'mihrab-run-error-line', lineNumberClassName: 'mihrab-run-error-number' } }]);
		const store = this.marked.value = new DisposableStore();
		store.add(model.onDidChangeContent(() => this.marked.clear()));
		store.add(toDisposable(() => {
			if (!model.isDisposed()) {
				model.deltaDecorations(marks, []);
			}
		}));
	}

	/** نصفُه تحت المحرّر ويقصر له، وكلُّه فوقه فلا يُحجز شيء. وبالعرض عن يساره بارتفاع الشاشة، ويضيق له المحرّر. */
	private layout(open: boolean): void {
		const { mainContainer } = this.layoutService, container = mainContainer.getBoundingClientRect(), others = phoneBarHeight(OWNER);
		const editor = this.layoutService.getContainer(mainWindow, Parts.EDITOR_PART)?.getBoundingClientRect();
		if (editor && this.button.isConnected) {
			mainContainer.style.setProperty('--mihrab-editor-right', `${container.right - editor.right}px`);
			mainContainer.style.setProperty('--mihrab-editor-bottom', `${container.bottom - editor.bottom}px`);
		}
		if (!open || !editor) {
			reservePhoneBar(this.layoutService, OWNER, 0);
			this.run?.hide();
			return;
		}
		const beside = this.beside;
		this.output.classList.toggle('beside', beside);
		if (beside) {
			this.whole = false;
			this.size(others, container.height - others);
			reservePhoneBar(this.layoutService, OWNER, outputWidth(container.width - phoneSideWidth(OWNER)), 'left');
			this.run!.show(this.host);
			return;
		}
		const room = container.bottom - others - editor.top;
		const half = outputHeight(room, container.width, container.height), height = this.tall || this.typing ? room : half;
		this.whole = this.typing || !this.wide && half >= room; // وبالعرض يُصغَّر إلى جانب الشيفرة
		this.size(others, height);
		reservePhoneBar(this.layoutService, OWNER, height < room ? others + height : 0);
		this.run!.show(this.host);
	}

	private size(bottom: number, height: number): void {
		this.output.style.bottom = `${bottom}px`;
		this.output.style.height = `${height}px`;
		this.host.style.height = `${height - RUN_TITLE_HEIGHT - this.card.offsetHeight}px`;
	}

	/** الزرُّ الدائريّ: يشغّل أو يوقف، بحسب ما يعرضه. */
	private pressed(): void {
		if (!this.tap.allowed(performance.now())) {
			return;
		}
		if (this.button.classList.contains('stop')) {
			this.stop(); // ما يُرى لا ما صار: برنامجٌ انتهى تحت الإصبع لا تشغّله لمسةُ «أوقف»
		} else {
			this.shell.tap();
			this.start();
		}
	}

	stop(): void {
		if (this.run && isRunning(this.run.state)) {
			this.shell.tap();
			this.run.stop();
		}
	}

	restart(): void {
		if (this.run && this.tap.allowed(performance.now())) {
			this.start(this.run.command.path);
		}
	}

	show(): void {
		this.open = !!this.run;
		this.uncover();
		this.later();
	}

	/** من لوحة الأوامر يُطلب والملفّاتُ أو الطرفيّةُ فوق المحرّر، وتحتهما لا يُرى. */
	private uncover(): void {
		for (const part of [Parts.SIDEBAR_PART, Parts.PANEL_PART] as const) {
			if (this.open && this.layoutService.isVisible(part)) {
				this.layoutService.setPartHidden(true, part);
			}
		}
	}

	hide(): void {
		this.open = this.tall = false;
		if (this.typing) {
			this.closeKeyboard();
		}
		this.later();
	}

	private closeKeyboard(): void {
		const active = getActiveElement();
		if (isHTMLElement(active)) {
			active.blur();
		}
	}

	async copy(): Promise<void> {
		if (this.run) {
			await this.clipboardService.writeText(this.run.output);
			status('نُسخ الناتج');
			const icon = this.copying.firstElementChild!;
			icon.classList.replace('codicon-copy', 'codicon-check');
			this.copied.value = disposableTimeout(() => icon.classList.replace('codicon-check', 'codicon-copy'), COPIED);
		}
	}

	private type(): void {
		this.shell.type();
		this.run?.type();
	}

	/** يحفظ ثمّ يشغّل، أو ينادي أمرَ الإضافة. و‏`path` لما شُغّل من قبل، ولو لم يعد ظاهرًا. */
	async start(path?: string): Promise<void> {
		if (this.busy) {
			return;
		}
		this.busy = true;
		try {
			await this.startNow(path);
		} catch (error) {
			this.failed(error);
		} finally {
			this.busy = false;
			this.later();
		}
	}

	private failed(error: unknown): void {
		if (isCancelled(error)) {
			return;
		}
		onUnexpectedError(error);
		this.notificationService.error('تعذّر التشغيل.');
	}

	/** لا يُنتظر: قد يعمل برنامجُها دقائق، والزرُّ لغيرها من الملفّات. والحفظُ وعرضُ الناتج عليها، كما على الحاسوب. */
	private startContributed(): boolean {
		const action = this.contributed;
		if (action) {
			if (this.shell.keyboard) {
				this.closeKeyboard();
			}
			action.run().catch(error => this.failed(error));
		}
		return !!action;
	}

	private async startNow(path: string | undefined): Promise<void> {
		if (!await this.trustService.requestWorkspaceTrust()) {
			return;
		}
		if (!path && this.startContributed()) {
			return;
		}
		const untitled = !path && this.editorService.activeEditor?.hasCapability(EditorInputCapabilities.Untitled), group = this.editorService.activeEditorPane?.group.id;
		if (untitled && !(await this.editorService.save({ groupId: group!, editor: this.editorService.activeEditor! })).success) {
			return; // ألغى صاحبُه تسميتَه
		}
		if (!(await this.editorService.saveAll()).success) {
			const dirty = this.editorService.editors.find(e => e.isDirty() && !e.hasCapability(EditorInputCapabilities.Untitled));
			this.notificationService.error(`لم يُحفظ ${dirty?.getName() ?? 'الملف'}، فلم يُشغَّل.`);
			return;
		}
		const file = path ? undefined : this.file, at = path ?? file?.path;
		const folder = file ? this.workspaceService.getWorkspaceFolder(file)?.uri.path : this.run?.command.cwd;
		const command = at && commandFor(at, folder);
		if (!command) {
			if (!this.startContributed()) { // سُمّي الآن بامتدادٍ لا نعرفه، وقد تعرفه إضافة
				this.notificationService.error('هذا النوع لا يُشغَّل هنا. جرّب js أو ts أو py أو sh.');
			}
			return;
		}
		this.origin = file ?? this.origin;
		this.marked.clear();
		this.listening.clear(); // السابقُ قبل الجديد: خادمان لا يجتمعان على منفذ
		this.run = undefined;
		const run = this.run = await this.runner.start(command);
		this.open = true;
		this.uncover();
		if (this.shell.keyboard) {
			this.closeKeyboard(); // شغّله ليرى ناتجَه، ومكانُه معها أربعةُ أسطر
		}
		this.told = undefined;
		this.drawn = '';
		const store = this.listening.value = new DisposableStore();
		store.add(run);
		store.add(run.onDidChange(() => this.changed(run)));
		store.add(run.onDidWrite(() => this.wrote()));
		this.update();
	}

	private changed(run: IMihrabRun): void {
		if (run.notStarted) {
			this.notificationService.error(run.command.missing);
			this.run = undefined;
			this.listening.clear();
		} else if (!isRunning(run.state) && this.typing) {
			this.closeKeyboard(); // انتهى وصاحبُه يكتب له: يرى النتيجة
		}
		this.later();
	}

	/** لا ‏update: تخطيطُ الشاشة مع كلّ سطرٍ يشغلها، فيتأخّر الناتجُ وتنتظر خلفَه «أوقف». والطرفيّةُ تعرض ناتجَها بنفسها. */
	private wrote(): void {
		if (this.strip.isConnected && !this.writing.value) {
			this.writing.value = scheduleAtNextAnimationFrame(mainWindow, () => {
				this.writing.clear();
				this.line.textContent = this.error?.message ?? this.run?.last ?? '';
			});
		}
	}
}

// مع صفّ المفاتيح: ‏AfterRestored تنتظر فراغَ المتصفّح، فيظهر الزرُّ بعد الملفّ بثلاث ثوانٍ إلى عشر.
registerWorkbenchContribution2(MihrabRunView.ID, MihrabRunView, WorkbenchPhase.BlockRestore);

/** وما يُكتب بدل الزرّ، في لوحة الأوامر: التشغيلُ والإيقافُ والإعادةُ والنسخُ والإظهار. */
for (const [id, value, original, precondition, run] of [
	['mihrab.run.file', 'تشغيل الملف الحالي', 'Run Current File', CanRunContext, view => view.start()],
	['mihrab.run.stop', 'إيقاف البرنامج', 'Stop Program', RunningContext, view => view.stop()],
	['mihrab.run.again', 'إعادة تشغيل البرنامج', 'Run Again', HasRunContext, view => view.restart()],
	['mihrab.run.copy', 'نسخ ناتج التشغيل', 'Copy Program Output', HasRunContext, view => view.copy()],
	['mihrab.run.show', 'إظهار ناتج التشغيل', 'Show Program Output', HasRunContext, view => view.show()],
] as readonly (readonly [string, string, string, RawContextKey<boolean>, (view: MihrabRunView) => void])[]) {
	registerAction2(class extends Action2 {
		constructor() {
			super({ id, title: { value, original }, f1: true, precondition: ContextKeyExpr.and(MihrabPhoneContext, precondition) });
		}
		run(_accessor: ServicesAccessor): void {
			run(getWorkbenchContribution<MihrabRunView>(MihrabRunView.ID));
		}
	});
}
