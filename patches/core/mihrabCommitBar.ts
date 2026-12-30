/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شريطُ الإيداع أسفلَ «التغييرات» على الهاتف (الطبقة 3) [PHN-01 · T367].
 *
 *  القائمةُ قائمةُ المنبع، وحقلُ الوصف والزرُّ لنا: في المنبع فوقها، فتبعد عن الإصبع وتغيب حين تُمرَّر. والشريطُ يقرأ وصفَ المستودع
 *  نفسَه (‏ISCMInput) ويكتب فيه، ويحجز مكانَه كما يحجزه صفُّ المفاتيح (‏mihrabPhoneBar.ts). ويستورده ‏workbench.web.main.ts
 *  وحدَه (‏build/patch_phone_mode.py). وما على الزرّ وما يقال في ‏mihrabCommit.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabCommitBar.css';
import { $, addDisposableListener, append, clearNode, EventType, getActiveElement, isHTMLElement, scheduleAtNextAnimationFrame } from '../../../../base/browser/dom.js';
import { status } from '../../../../base/browser/ui/aria/aria.js';
import { mainWindow } from '../../../../base/browser/window.js';
import { Codicon } from '../../../../base/common/codicons.js';
import { onUnexpectedError } from '../../../../base/common/errors.js';
import { Disposable, DisposableStore, MutableDisposable } from '../../../../base/common/lifecycle.js';
import { autorun } from '../../../../base/common/observable.js';
import { isMobile } from '../../../../base/common/platform.js';
import { basename } from '../../../../base/common/resources.js';
import { ThemeIcon } from '../../../../base/common/themables.js';
import { ICommandService } from '../../../../platform/commands/common/commands.js';
import { IContextKeyService } from '../../../../platform/contextkey/common/contextkey.js';
import { INotificationService } from '../../../../platform/notification/common/notification.js';
import { IWorkspaceContextService } from '../../../../platform/workspace/common/workspace.js';
import { messageName, PHONE_CLASS } from '../../../browser/mihrabPhone.js';
import { phoneBarHeight, reservePhoneBar } from '../../../browser/mihrabPhoneBar.js';
import { IMihrabShellService } from '../../../browser/mihrabPhoneShell.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { EditorResourceAccessor } from '../../../common/editor.js';
import { ViewContainerLocation } from '../../../common/views.js';
import { IEditorService } from '../../../services/editor/common/editorService.js';
import { IWorkbenchLayoutService, Parts } from '../../../services/layout/browser/layoutService.js';
import { IPaneCompositePartService } from '../../../services/panecomposite/browser/panecomposite.js';
import { IPathService } from '../../../services/path/common/pathService.js';
import { SettledTap } from '../../mihrabRun/browser/mihrabRun.js';
import { ISCMInput, ISCMRepository, ISCMService, ISCMViewService, VIEWLET_ID } from '../../scm/common/scm.js';
import { commandName, COMMITTED, IRepositoryNow, IStep, nextStep, noRepository, synced } from './mihrabCommit.js';

const OWNER = 'mihrabCommit';

/** ما بعده يُمرَّر الحقل: ثلاثةُ أسطر. */
const FIELD_MAX = 88;

export class MihrabCommitBar extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabCommitBar';

	private readonly bar = $('.mihrab-commit-bar', { role: 'region', 'aria-label': 'الإيداع' });
	private readonly note = append(this.bar, $('.note'));
	private readonly field = append(this.bar, $<HTMLTextAreaElement>('textarea.message', { rows: 1, dir: 'auto', enterkeyhint: 'enter' }));
	private readonly button = append(this.bar, $<HTMLButtonElement>('button.step'));
	private readonly more = append(this.bar, $<HTMLButtonElement>('button.step.second'));

	private readonly frame = this._register(new MutableDisposable());
	private readonly listening = this._register(new MutableDisposable<DisposableStore>());
	private readonly tap = new SettledTap();
	private repository: ISCMRepository | undefined;
	private now: IStep | undefined;
	/** ما بدأه الزرُّ ولم ينتهِ. */
	private doing: string | undefined;
	/** ما تمّ، حتّى يبدأ عملٌ جديد؛ وعددُ التغييرات حين تمّ. */
	private done: { readonly text: string; readonly detail: string; readonly changes: number } | undefined;
	/** ما ينقص، وقد قيل لمن لمس الزرّ. يبقى ما بقي ناقصًا. */
	private told: string | undefined;
	private home: string | undefined;
	/** حقولُ المنبع التي أخفيناها نحن. */
	private readonly hidden = new WeakSet<ISCMInput>();
	private drawn = '';
	/** أيُختار مستودعُ الملفّ المفتوح: نعم حين يُفتح الملفُّ أو يُكتشف مستودعُه، أو إن كان مخفيًّا فقط. */
	private choose: 'always' | 'hidden' | undefined = 'always';

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@ISCMService private readonly scmService: ISCMService,
		@ISCMViewService private readonly scmViewService: ISCMViewService,
		@IPaneCompositePartService private readonly panes: IPaneCompositePartService,
		@ICommandService private readonly commandService: ICommandService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@IWorkspaceContextService private readonly workspaceService: IWorkspaceContextService,
		@INotificationService private readonly notificationService: INotificationService,
		@IEditorService private readonly editorService: IEditorService,
		@IPathService pathService: IPathService,
	) {
		super();
		if (!isMobile) {
			return;
		}

		this._register(addDisposableListener(this.button, EventType.CLICK, () => this.pressed(0)));
		this._register(addDisposableListener(this.more, EventType.CLICK, () => this.pressed(1)));
		for (const node of [this.button, this.more]) { // لا يأخذ الزرُّ المؤشّرَ من الحقل
			for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
				this._register(addDisposableListener(node, type, e => e.preventDefault()));
			}
		}
		this._register(addDisposableListener(this.field, EventType.INPUT, () => {
			this.done = undefined;
			this.repository?.input.setValue(this.field.value, true);
			this.later();
		}));
		// اختصاراتُ المنضدة لا تعمل فيما يُكتب هنا.
		this._register(addDisposableListener(this.field, EventType.KEY_DOWN, e => e.stopPropagation()));

		const later = () => this.later();
		this._register(editorService.onDidActiveEditorChange(() => {
			this.choose = 'always';
			later();
		}));
		this._register(scmService.onDidAddRepository(added => {
			this.hideInput(added); // قبل أن يرسمه المنبع: يؤجّل رسمَه، وإن أُخفيت حقولٌ معًا لم يُعَد رسمُ أوسطِها
			// واكتشافُ غيره لا يغيّر ما اختاره المستخدم. لكنّ المنبعَ يستعيد أوّلَ الجلسة اختيارَ التي قبلها، فقد يُخفيه.
			if (added === this.opened) {
				this.choose = 'always';
			} else if (!scmViewService.didFinishLoadingRepositories.get()) {
				this.choose ??= 'hidden';
			}
			later();
		}));
		this._register(scmService.onDidRemoveRepository(later));
		this._register(scmViewService.onDidFocusRepository(later));
		this._register(autorun(reader => {
			scmViewService.activeRepository.read(reader);
			later();
		}));
		this._register(panes.onDidPaneCompositeOpen(later));
		this._register(panes.onDidPaneCompositeClose(later));
		this._register(layoutService.onDidLayoutMainContainer(later));
		this._register(layoutService.onDidChangePartVisibility(later));
		this._register(workspaceService.onDidChangeWorkspaceFolders(later));
		this._register(contextKeyService.onDidChangeContext(e => {
			if (e.affectsSome(new Set(['git.state']))) {
				later();
			}
		}));
		this._register(shell.onDidChangeKeyboard(later));
		for (const type of ['online', 'offline']) {
			this._register(addDisposableListener(mainWindow, type, later));
		}
		pathService.userHome().then(home => {
			this.home = home.path;
			later();
		}, onUnexpectedError);
		later();
	}

	private later(): void {
		this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update());
	}

	/** المستودعُ المختار. وما ليس من ‏Git فشريطُه شريطُ المنبع. */
	private get selected(): ISCMRepository | undefined {
		const git = [...this.scmService.repositories].filter(r => r.provider.providerId === 'git' && !r.provider.isHidden);
		const wanted = [this.scmViewService.activeRepository.get()?.repository, this.scmViewService.focusedRepository];
		// بالرقم: مستودعُ الملفّ المفتوح يعطيه المنبعُ مشتقًّا من الأصل لا الأصلَ نفسَه.
		return wanted.map(r => git.find(of => of.id === r?.id)).find(r => r) ?? git[0];
	}

	/** مستودعُ الملفّ المفتوح، ولو كان المختارُ غيرَه. */
	private get opened(): ISCMRepository | undefined {
		const file = EditorResourceAccessor.getOriginalUri(this.editorService.activeEditor), repository = file && this.scmService.getRepository(file);
		return repository?.provider.providerId === 'git' ? repository : undefined;
	}

	/** يُظهر مستودعَ الملفّ المفتوح في القائمة ويختاره: مشروعٌ أُنشئ بعد الجلسة السابقة يُخفيه المنبع، ولو كان الملفُّ المفتوحُ منه. */
	private chooseOpened(): void {
		const { opened, choose } = this;
		this.choose = undefined;
		if (opened && (choose === 'always' || choose === 'hidden' && !this.scmViewService.isVisible(opened))) {
			this.scmViewService.toggleVisibility(opened, true);
			this.scmViewService.focus(opened);
		}
	}

	private follow(repository: ISCMRepository | undefined): void {
		if (repository === this.repository) {
			return;
		}
		this.repository = repository;
		this.done = this.told = undefined;
		const store = this.listening.value = new DisposableStore();
		if (repository) {
			const later = () => this.later();
			store.add(repository.provider.onDidChangeResources(later));
			store.add(repository.provider.onDidChangeResourceGroups(later));
			store.add(repository.input.onDidChange(later));
			store.add(autorun(reader => {
				repository.provider.actionButton.read(reader);
				later();
			}));
		}
	}

	private read(repository: ISCMRepository): IRepositoryNow {
		const of = (...ids: string[]) => repository.provider.groups.reduce((sum, g) => sum + (ids.includes(g.id) ? g.resources.length : 0), 0);
		const button = repository.provider.actionButton.get(), command = button ? commandName(button.command.id, button.command.arguments) : '';
		return {
			conflicts: of('merge'), staged: of('index'), changed: of('workingTree', 'untracked'), message: repository.input.value,
			// ملفّاتٌ جديدةٌ وحدَها في مجموعةٍ لها (‏git.untrackedChanges): زرُّ المنبع معطَّلٌ وليس يعمل.
			button: button && { command, title: button.command.title, enabled: button.enabled || !of('index', 'workingTree') && command === 'git.commit' && of('untracked') > 0 },
		};
	}

	/** حقلُ المنبع في أعلى القائمة، وقيمتُه تبقى تصل إلى إضافة git. ومن أخفاه بإعدادٍ يبقى عنده مخفيًّا. */
	private hideInput({ provider, input }: ISCMRepository): void {
		const phone = this.layoutService.mainContainer.classList.contains(PHONE_CLASS);
		if (provider.providerId !== 'git') {
			return;
		}
		if (phone && input.visible) {
			input.visible = false;
			this.hidden.add(input);
		} else if (!phone && this.hidden.delete(input)) {
			input.visible = true;
		}
	}

	private update(): void {
		const { mainContainer } = this.layoutService, phone = mainContainer.classList.contains(PHONE_CLASS);
		for (const repository of this.scmService.repositories) {
			this.hideInput(repository);
		}
		if (phone) {
			this.chooseOpened();
		}
		const screen = phone && this.layoutService.isVisible(Parts.SIDEBAR_PART) && this.panes.getActivePaneComposite(ViewContainerLocation.Sidebar)?.getId() === VIEWLET_ID;
		this.follow(this.selected);
		const none = screen && !this.repository && this.scmService.repositoryCount === 0 && this.noRepositories;
		mainContainer.classList.toggle('mihrab-no-repository', none);
		if (!screen || !this.repository && !none) {
			this.bar.remove();
			reservePhoneBar(this.layoutService, OWNER, 0);
			return;
		}
		if (this.repository) {
			this.drawStep(this.repository);
		} else {
			this.drawNone();
		}
		if (!this.bar.isConnected) {
			append(mainContainer, this.bar);
		}
		this.field.style.height = 'auto';
		this.field.style.height = `${Math.min(this.field.scrollHeight + 2, FIELD_MAX)}px`;
		const others = phoneBarHeight(OWNER);
		this.bar.style.bottom = `${others}px`;
		reservePhoneBar(this.layoutService, OWNER, others + this.bar.offsetHeight);
	}

	/** بحثت إضافةُ git فلم تجد. ومجلّدٌ لا يوثَق به، ومستودعٌ في مجلّدٍ أعلى: يقولهما المنبع. */
	private get noRepositories(): boolean {
		const of = (key: string) => this.contextKeyService.getContextKeyValue(key);
		return of('git.state') === 'initialized' && !of('git.missing') && !['git.parentRepositoryCount', 'git.unsafeRepositoryCount', 'git.closedRepositoryCount'].some(of);
	}

	private get project(): boolean {
		const folder = this.workspaceService.getWorkspace().folders[0];
		return !!folder && (!this.home || ![this.home, `${this.home}/projects`].includes(folder.uri.path));
	}

	private drawStep(repository: ISCMRepository): void {
		const read = this.read(repository), now = this.now = nextStep(read, mainWindow.navigator.onLine), doing = this.doing ?? (now.busy ? now.doing : undefined);
		if (this.done) {
			// العددُ ينقص بعد الإيداع بلحظات، وما زاد عن أقلِّه تعديلٌ جديد.
			const changes = read.staged + read.changed;
			this.done = changes > this.done.changes ? undefined : { ...this.done, changes };
		}
		if (this.told !== now.missing) {
			this.told = undefined;
		}
		this.tap.means(now.step, performance.now());
		if (this.field.value !== repository.input.value) {
			this.field.value = repository.input.value;
		}
		const several = [...this.scmService.repositories].length > 1 && repository.provider.rootUri;
		this.field.placeholder = several ? `صف ما غيّرت في ${messageName(basename(several))}` : 'صف ما غيّرت';
		this.field.ariaLabel = this.field.placeholder;
		this.field.disabled = !!this.doing;

		const note: readonly [text: string, detail: string] = this.done ? [this.done.text, this.done.detail] : [this.told ?? (now.step === 'none' ? now.label : ''), ''];
		const drawn = JSON.stringify([note, now, doing]);
		if (drawn === this.drawn) {
			return; // لا يُعاد رسمُ زرٍّ تحت الإصبع
		}
		this.drawn = drawn;
		this.bar.classList.toggle('empty', false);
		this.field.classList.toggle('hidden', now.step !== 'commit');
		this.more.classList.toggle('hidden', true);
		this.drawNote(note[0], note[1], !!this.done);
		this.button.classList.toggle('hidden', now.step === 'none' && !doing);
		this.button.classList.toggle('dim', !doing && !!now.missing);
		this.button.disabled = !!doing;
		this.name(this.button, doing ?? now.label, doing ? ThemeIcon.modify(Codicon.loading, 'spin') : undefined);
		this.button.ariaDescription = !doing && now.missing || null;
	}

	private drawNone(): void {
		const none = noRepository(this.project), drawn = JSON.stringify([none, this.doing]);
		this.now = undefined;
		if (drawn === this.drawn) {
			return;
		}
		this.drawn = drawn;
		this.bar.classList.toggle('empty', true);
		this.field.classList.toggle('hidden', true);
		this.drawNote(none.text, '', false);
		[this.button, this.more].forEach((node, i) => {
			node.classList.remove('hidden', 'dim');
			node.disabled = !!this.doing;
			node.ariaDescription = null;
			this.name(node, none.buttons[i][0]);
		});
	}

	private drawNote(text: string, detail: string, done: boolean): void {
		clearNode(this.note);
		this.note.classList.toggle('hidden', !text);
		if (done) {
			append(this.note, $(ThemeIcon.asCSSSelector(Codicon.pass)));
		}
		append(this.note, $('span.text', undefined, text));
		if (detail) {
			append(this.note, $('bdi.detail', undefined, detail));
		}
	}

	private name(node: HTMLElement, text: string, icon?: ThemeIcon): void {
		clearNode(node);
		if (icon) {
			append(node, $(ThemeIcon.asCSSSelector(icon)));
		}
		append(node, $('span', undefined, text));
	}

	private async pressed(which: 0 | 1): Promise<void> {
		if (this.doing || !this.tap.allowed(performance.now())) {
			return; // لمستان على «إيداع» لا تدفعان
		}
		const { now, repository } = this;
		if (!repository || !now) {
			const [label, command] = noRepository(this.project).buttons[which];
			await this.run(label, async () => { await this.commandService.executeCommand(command); });
			return;
		}
		if (now.missing) {
			status(now.missing);
			this.done = undefined;
			this.told = now.missing;
			if (now.step === 'commit' && !repository.input.value.trim()) {
				this.field.focus();
			}
			this.later();
			return;
		}
		this.shell.tap();
		const { value } = repository.input, title = repository.provider.actionButton.get()?.command.title ?? '', root = repository.provider.rootUri?.path;
		await this.run(now.doing, async () => {
			this.done = undefined;
			if (!await this.commandService.executeCommand(now.step === 'commit' ? 'mihrab.phoneGit.commit' : 'mihrab.phoneGit.sync', root)) {
				return; // قالت الإضافةُ لماذا، أو ألغى صاحبُه
			}
			const text = now.step === 'commit' ? COMMITTED : synced(now.step, title), { staged, changed } = this.read(repository);
			this.done = { text, detail: now.step === 'commit' ? value.trim().split('\n')[0] : '', changes: staged + changed };
			status(text);
			this.closeKeyboard();
		});
	}

	private async run(doing: string, work: () => Promise<void>): Promise<void> {
		this.doing = doing;
		this.later();
		try {
			await work();
		} catch (error) {
			onUnexpectedError(error);
			this.notificationService.error('تعذّر ذلك. عملك كما هو.');
		} finally {
			this.doing = undefined;
			this.later();
		}
	}

	private closeKeyboard(): void {
		const active = getActiveElement();
		if (isHTMLElement(active) && this.bar.contains(active)) {
			active.blur();
		}
	}
}

registerWorkbenchContribution2(MihrabCommitBar.ID, MihrabCommitBar, WorkbenchPhase.AfterRestored);
