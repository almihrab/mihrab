/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — شاشةُ البداية على الهاتف (الطبقة 3) [PHN-01 · T404].
 *
 *  مكانَ صفحة الترحيب، ويمنعها افتراضٌ في ‏PHONE_DEFAULTS (‏workbench.startupEditor): تلك جولةٌ بُنيت لشاشةٍ واسعة. وتقف في
 *  مكان المحرّر لا فيه، فلا تُغلق ولا تُعدّ ملفًّا مفتوحًا، وتغيب حين يغطّيه الشريطُ الجانبيّ، ومع المحرّر حين تأخذ اللوحةُ مكانَه. والمنطقُ والنصوصُ في ‏mihrabStart.ts.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py).
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabPhoneStart.css';
import { $, addDisposableListener, append, clearNode, EventType } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { RunOnceScheduler } from '../../base/common/async.js';
import { onUnexpectedError } from '../../base/common/errors.js';
import { escapeIcons } from '../../base/common/iconLabels.js';
import { Disposable, DisposableStore } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { basename, dirname, isEqual, joinPath } from '../../base/common/resources.js';
import { URI } from '../../base/common/uri.js';
import { ICommandService } from '../../platform/commands/common/commands.js';
import { ContextKeyExpr, IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { FileChangeType, IFileService } from '../../platform/files/common/files.js';
import { INotificationService } from '../../platform/notification/common/notification.js';
import { IQuickInputService } from '../../platform/quickinput/common/quickInput.js';
import { IStorageService } from '../../platform/storage/common/storage.js';
import { IWorkspaceContextService, WorkbenchState } from '../../platform/workspace/common/workspace.js';
import { IWorkspaceTrustManagementService } from '../../platform/workspace/common/workspaceTrust.js';
import { isRecentFolder, IWorkspacesService } from '../../platform/workspaces/common/workspaces.js';
import { HasWebFileSystemAccess } from '../common/contextkeys.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IEditorGroupsService } from '../services/editor/common/editorGroupsService.js';
import { IEditorService } from '../services/editor/common/editorService.js';
import { IWorkbenchEnvironmentService } from '../services/environment/common/environmentService.js';
import { IHostService } from '../services/host/browser/host.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { IPathService } from '../services/path/common/pathService.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { arch } from './mihrabPhoneNav.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { EMPTY_PROMISE, EMPTY_TITLE, FILE_TAKEN, fileNameProblem, FIRST_FILE, isProjectsRoot, latestProjects, LIMITS, NAME_TAKEN, projectNameProblem, PROJECTS_FOLDER, PROJECTS_SHOWN, StartFolder, StartId, startPromise, startRows, startShown, TITLE, WARNING } from './mihrabStart.js';

/** كما في صفحة الترحيب (‏topLevelGitClone): ‏git مفعَّلٌ ووجدته إضافتُه. */
const GIT_READY = ContextKeyExpr.and(ContextKeyExpr.has('config.git.enabled'), ContextKeyExpr.not('git.missing'));
const GIT_KEYS = new Set(['config.git.enabled', 'git.missing']);

export class MihrabPhoneStart extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneStart';

	private readonly element = $('section.mihrab-phone-start', { 'aria-label': 'البداية' });
	private readonly buttons = this._register(new DisposableStore());
	private readonly soon = this._register(new RunOnceScheduler(() => this.update(), 0));
	/** جذرُ المشاريع في التطبيق، بعد أن يخبر به الخادم. */
	private root: URI | undefined;
	private projects: readonly string[] = [];
	/** المشروعُ المفتوح لا شيءَ فيه [T975]. */
	private empty = false;
	/** رقمُ آخر سؤالٍ عن الفراغ: لا تغلبه قراءةٌ أقدم. */
	private asked = 0;
	/** فُتح مجلّدٌ ولم يُقرأ بعد. */
	private opened = true;
	private drawn = '';

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IEditorGroupsService private readonly groupsService: IEditorGroupsService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@ICommandService private readonly commandService: ICommandService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IWorkbenchEnvironmentService private readonly environmentService: IWorkbenchEnvironmentService,
		@IPathService private readonly pathService: IPathService,
		@IFileService private readonly fileService: IFileService,
		@IWorkspacesService private readonly workspacesService: IWorkspacesService,
		@IQuickInputService private readonly quickInputService: IQuickInputService,
		@IHostService private readonly hostService: IHostService,
		@IWorkspaceTrustManagementService private readonly trustService: IWorkspaceTrustManagementService,
		@IStorageService private readonly storageService: IStorageService,
		@INotificationService private readonly notificationService: INotificationService,
		@IEditorService private readonly editorService: IEditorService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		const soon = () => this.soon.schedule();
		this._register(layoutService.onDidLayoutMainContainer(soon)); // بعد ‏MihrabPhoneMode، كما في mihrabPhoneNav.ts
		this._register(contextService.onDidChangeWorkbenchState(soon));
		this._register(contextService.onDidChangeWorkspaceFolders(() => { this.opened = true; this.checkEmpty().catch(onUnexpectedError); soon(); }));
		this._register(contextKeyService.onDidChangeContext(e => {
			if (e.affectsSome(GIT_KEYS)) {
				soon();
			}
		}));
		this._register(shell.onDidConnect(() => { this.findProjects(); soon(); }));
		this._register(layoutService.onDidChangePartVisibility(() => { this.checkEmpty().catch(onUnexpectedError); soon(); }));
		// قبل أن تعود ملفّاتُ آخر مرّةٍ يُظنّ المحرّرُ فارغًا، فتظهر الشاشةُ لحظةً ثمّ تختفي.
		groupsService.whenReady.then(() => {
			if (this._store.isDisposed) {
				return;
			}
			for (const event of [groupsService.mainPart.onDidAddGroup, groupsService.mainPart.onDidRemoveGroup]) {
				this._register(event(() => { this.follow(); soon(); }));
			}
			this.follow();
			this.findProjects();
			this.checkEmpty().catch(onUnexpectedError);
			soon();
		});
	}

	private readonly groups = this._register(new DisposableStore());
	private ready = false;

	private follow(): void {
		this.ready = true;
		this.groups.clear();
		for (const group of this.groupsService.mainPart.groups) {
			this.groups.add(group.onDidModelChange(() => { this.soon.schedule(); if (group.isEmpty) { this.checkEmpty().catch(onUnexpectedError); } }));
		}
	}

	/** أُنشئ فيه شيءٌ أو حُذف كلُّ ما فيه، من «الملفّات» أو من الطرفيّة: يُسأل حين يعود مكانُ المحرّر. وبعد أوّل قراءةٍ لمجلّدٍ فُتح تُخفى «الملفّات» إن كان فارغًا. */
	private async checkEmpty(): Promise<void> {
		const asked = ++this.asked, { folders } = this.contextService.getWorkspace();
		const files = folders.length === 1 ? (await this.fileService.resolve(folders[0].uri).catch(() => undefined))?.children : undefined;
		if (asked !== this.asked) {
			return; // سُئل بعدها: كُتب ملفّ، أو فُتح مجلّدٌ آخر.
		}
		if (this.empty !== (files?.length === 0)) {
			this.empty = !this.empty;
			this.soon.schedule();
		}
		if (this.opened) {
			this.opened = false;
			this.uncover();
		}
	}

	/** المشروعُ يُفتح أوّلَ مرّةٍ على «الملفّات»، ولا شيءَ فيها. ويُسأل حين يتغيّر المجلّد أيضًا، فالمتصفّحُ يفتحه بلا إعادة الصفحة. */
	private uncover(): void {
		if (this.folder() === 'empty' && !this._store.isDisposed && this.layoutService.mainContainer.classList.contains(PHONE_CLASS)) {
			this.layoutService.setPartHidden(true, Parts.SIDEBAR_PART);
		}
	}

	private folder(): StartFolder {
		if (this.contextService.getWorkbenchState() === WorkbenchState.EMPTY) {
			return 'none';
		}
		const { folders } = this.contextService.getWorkspace();
		return folders.length === 1 && isProjectsRoot(this.shell.app, folders[0].uri.path) ? 'projects' : this.empty ? 'empty' : 'other';
	}

	private async projectsRoot(): Promise<URI> {
		return this.root ??= joinPath(await this.pathService.userHome(), PROJECTS_FOLDER);
	}

	/** بدأت مراقبةُ مجلّد المشاريع، مرّةً واحدة. */
	private watched = false;

	private findProjects(): void {
		if (this.shell.app && !this.watched) {
			this.watched = true;
			this.projectsRoot().then(root => { this.watchProjects(root); return this.readProjects(); }).catch(err => { this.watched = !!this.root; onUnexpectedError(err); });
		}
	}

	/** ‏undefined حين لا يُقرأ الجذر: لا يعني أنّه خالٍ. */
	private async existing(root: URI): Promise<string[] | undefined> {
		const folder = await this.fileService.resolve(root).catch(() => undefined);
		return folder?.children?.filter(child => child.isDirectory).map(child => child.name);
	}

	/**
	 * الثقةُ على المسار لا على المجلّد، و«مشروع جديد» يمنحها بلا سؤال: فمن حذف مشروعَه يُسأل عمّا يأتي مكانَه، من أيّ طريقٍ جاء.
	 * و‏UPDATED حذفٌ وإنشاءٌ متلاحقان (‏rm ثمّ ‏git clone في الطرفيّة)؛ والكتابةُ داخل المشروع لا تبلغ هذا المراقب. ولا يصلح وقتُ الإنشاء هويّةً: يتغيّر على أندرويد بكلّ كتابة.
	 */
	private watchProjects(root: URI): void {
		if (this._store.isDisposed) {
			return;
		}
		this._register(this.fileService.onDidFilesChange(e => {
			const replaced = this.trustService.getTrustedUris().filter(uri => isEqual(dirname(uri), root) && e.contains(uri, FileChangeType.DELETED, FileChangeType.UPDATED));
			if (replaced.length) {
				this.trustService.setUrisTrust(replaced, false).catch(onUnexpectedError);
			}
		}));
		this._register(this.fileService.watch(root, { recursive: false, excludes: [] }));
	}

	/** وما حُذف والتطبيقُ مغلق، فلم يره المراقب: يُنسى عند قراءة المشاريع. */
	private async forgetDeleted(root: URI, existing: readonly string[] | undefined): Promise<void> {
		const deleted = existing && this.trustService.getTrustedUris().filter(uri => isEqual(dirname(uri), root) && !existing.includes(basename(uri)));
		if (deleted?.length) {
			await this.trustService.setUrisTrust(deleted, false);
		}
	}

	private async readProjects(): Promise<void> {
		const root = this.root;
		if (!root) {
			return;
		}
		const [existing, { workspaces }] = await Promise.all([this.existing(root), this.workspacesService.getRecentlyOpened()]);
		await this.forgetDeleted(root, existing);
		this.projects = latestProjects(existing ?? [], workspaces.filter(isRecentFolder).map(recent => recent.folderUri).filter(uri => isEqual(dirname(uri), root)).map(uri => basename(uri)));
		this.soon.schedule();
	}

	private get shown(): boolean {
		return this.ready && startShown({
			phone: this.layoutService.mainContainer.classList.contains(PHONE_CLASS),
			sidebar: this.layoutService.isVisible(Parts.SIDEBAR_PART),
			server: !!this.environmentService.remoteAuthority && !this.shell.app,
			editors: this.groupsService.mainPart.groups.some(group => !group.isEmpty),
			folder: this.folder(),
		});
	}

	private update(): void {
		if (!this.shown) {
			this.element.remove();
			return;
		}
		const { app } = this.shell, empty = this.folder() === 'empty';
		const rows = empty ? [FIRST_FILE] : startRows({ app, folders: !!HasWebFileSystemAccess.getValue(this.contextKeyService), git: this.contextKeyService.contextMatchesRules(GIT_READY) });
		const drawn = JSON.stringify([app, rows, this.projects]);
		if (drawn !== this.drawn) {
			this.drawn = drawn;
			this.element.classList.toggle('empty', empty);
			this.draw(app, rows, empty);
		}
		const editor = this.layoutService.getContainer(mainWindow, Parts.EDITOR_PART);
		if (editor && this.element.parentElement !== editor) {
			append(editor, this.element);
			this.readProjects().catch(onUnexpectedError); // وقد حذف مشروعًا أو أضافه من «الملفّات» ثمّ عاد
		}
	}

	private draw(app: boolean, rows: ReturnType<typeof startRows>, empty: boolean): void {
		this.buttons.clear();
		clearNode(this.element);
		append(this.element, $('.mark')).append(arch());
		append(this.element, $('h2')).textContent = empty ? EMPTY_TITLE : TITLE;
		append(this.element, $('p')).textContent = empty ? EMPTY_PROMISE : startPromise(app);
		if (app && !empty) {
			const note = append(this.element, $('p.note'));
			append(note, $('span.codicon.codicon-warning', { 'aria-hidden': 'true' }));
			append(note, $('span')).textContent = WARNING;
		}
		rows.forEach(({ id, label, hint, icon }, at) => this.row(at === 0 ? 'start primary' : 'start', icon, label, hint, () => this.start(id)));
		if (empty) {
			return;
		}
		if (app) {
			if (this.projects.length) {
				append(this.element, $('h3')).textContent = 'مشاريعك';
				for (const name of this.projects.slice(0, PROJECTS_SHOWN)) {
					this.row('project', 'folder', name, undefined, () => this.open(joinPath(this.root!, name)));
				}
				if (this.projects.length > PROJECTS_SHOWN) {
					this.row('project', 'folder-library', 'كل المشاريع', undefined, () => this.pickProject());
				}
			}
		} else {
			const limits = append(this.element, $('button.limits', { type: 'button' }));
			limits.textContent = LIMITS;
			this.buttons.add(addDisposableListener(limits, EventType.CLICK, () => this.commandService.executeCommand('workbench.action.openWalkthrough', { category: 'mihrab.mihrab-welcome#mihrab.web', step: 'mihrab.step.webLimits' })));
		}
	}

	private row(kind: string, icon: string, label: string, hint: string | undefined, run: () => unknown): void {
		const button = append(this.element, $('button', { type: 'button' }));
		button.className = kind;
		append(button, $(`span.codicon.codicon-${icon}`, { 'aria-hidden': 'true' }));
		const text = append(button, $('span.text'));
		append(text, $('bdi')).textContent = label;
		if (hint) {
			append(text, $('small')).textContent = hint;
		}
		append(button, $('span.codicon.codicon-chevron-left', { 'aria-hidden': 'true' }));
		this.buttons.add(addDisposableListener(button, EventType.CLICK, () => {
			this.shell.tap();
			Promise.resolve(run()).catch(onUnexpectedError);
		}));
	}

	private start(id: StartId): unknown {
		switch (id) {
			case 'firstFile': return this.firstFile();
			case 'newProject': return this.newProject();
			case 'clone': return this.clone();
			case 'openFolder': return this.commandService.executeCommand('workbench.action.files.openFolder');
			case 'newFile': return this.commandService.executeCommand('workbench.action.files.newUntitledFile');
			case 'openFile': return this.commandService.executeCommand('workbench.action.files.openFile');
		}
	}

	private open(folderUri: URI): Promise<void> {
		return this.hostService.openWindow([{ folderUri }], { forceReuseWindow: true });
	}

	private async pickProject(): Promise<void> {
		const picked = await this.quickInputService.pick(this.projects.map(name => ({ label: escapeIcons(name), name })), { title: 'مشاريعك', placeHolder: 'ابحث عن مشروع' });
		if (picked) {
			await this.open(joinPath(this.root!, picked.name));
		}
	}

	/** إلى مجلّد المشاريع، لا يُسأل أين (‏phone-git.js). وتُنسى قبله ثقةُ ما حُذف: فإن تعذّر لم يبدأ. */
	private async clone(): Promise<void> {
		try {
			await this.readProjects();
		} catch {
			this.notificationService.error('تعذّرت قراءة مشاريعك، فلم يبدأ الاستنساخ. أعد المحاولة.');
			return;
		}
		await this.commandService.executeCommand('mihrab.phoneGit.clone');
	}

	private async firstFile(): Promise<void> {
		const [{ uri }] = this.contextService.getWorkspace().folders;
		const name = (await this.quickInputService.input({
			title: 'ملف جديد', prompt: 'اسم الملف مع لاحقته.', placeHolder: 'main.py', ignoreFocusLost: true,
			validateInput: async value => fileNameProblem(value, []),
		}))?.trim();
		if (!name) {
			return;
		}
		const resource = joinPath(uri, name);
		try {
			if (await this.fileService.exists(resource)) {
				this.notificationService.error(FILE_TAKEN);
				return;
			}
			await this.fileService.createFile(resource);
			this.empty = false;
			this.asked++;
		} catch {
			// في المتصفّح يضيع إذنُ المجلّد، لا المساحة.
			this.notificationService.error(this.shell.app ? 'تعذّر إنشاء الملف. تحقق من المساحة الخالية في الهاتف.' : 'تعذّر إنشاء الملف. افتح المجلد من جديد.');
			return;
		}
		await this.editorService.openEditor({ resource, options: { pinned: true } });
	}

	private async newProject(): Promise<void> {
		const root = await this.projectsRoot(), existing = await this.existing(root) ?? [];
		const name = (await this.quickInputService.input({
			title: 'مشروع جديد', prompt: 'اسم المشروع. وهو اسم مجلده.', placeHolder: 'مشروعي', ignoreFocusLost: true,
			validateInput: async value => projectNameProblem(value, existing),
		}))?.trim();
		if (!name) {
			return;
		}
		const folder = joinPath(root, name);
		try {
			// ‏createFolder لا يفشل على مجلّدٍ قائم، فتُمنح الثقةُ لما لم يُنشأ الآن.
			if (await this.fileService.exists(folder)) {
				this.notificationService.error(NAME_TAKEN);
				return;
			}
			await this.fileService.createFolder(folder);
			// وقد يسبقه إليه استنساخٌ جارٍ: لا يُوثق إلّا بمجلّدٍ خالٍ.
			if ((await this.fileService.resolve(folder)).children?.length !== 0) {
				this.notificationService.error(NAME_TAKEN);
				return;
			}
		} catch {
			this.notificationService.error('تعذّر إنشاء المشروع. تحقق من المساحة الخالية في الهاتف.');
			return;
		}
		// أنشأه صاحبُه الآن وهو فارغ: لا يُسأل أيثق به. ويُحفظ قبل أن تنتقل الصفحةُ إليه.
		await this.trustService.setUrisTrust([folder], true);
		await this.storageService.flush();
		await this.open(folder);
	}
}

registerWorkbenchContribution2(MihrabPhoneStart.ID, MihrabPhoneStart, WorkbenchPhase.BlockRestore);
