/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — إعداداتُ المستخدم وما كتبه ولم يحفظه لا تضيع مع تخزين الصفحة (الطبقة 3) [PHN-01 · T781 · T805].
 *
 *  هي في نسخة المتصفّح في ‏IndexedDB. ومحرّكُ WebView يحذف قواعدَه كلَّها إن وجدها تالفة، كما وقع على هاتفٍ بعد إغلاقٍ قسريّ. فتُنسخ
 *  في تطبيق أندرويد إلى مجلّد بيانات الخادم، وتُعاد إن فُقدت ويقال لصاحبها. والثقةُ بالمجلّد لا تُعاد: يبقى في الوضع المقيّد حتّى يثق به من جديد.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../../../base/browser/window.js';
import { RunOnceScheduler } from '../../../../base/common/async.js';
import { VSBuffer } from '../../../../base/common/buffer.js';
import { Disposable, DisposableStore, toDisposable } from '../../../../base/common/lifecycle.js';
import { isMobile } from '../../../../base/common/platform.js';
import { dirname, joinPath } from '../../../../base/common/resources.js';
import { URI } from '../../../../base/common/uri.js';
import { CommandsRegistry, ICommandService } from '../../../../platform/commands/common/commands.js';
import { FileOperationResult, IFileService, toFileOperationResult } from '../../../../platform/files/common/files.js';
import { ILogService } from '../../../../platform/log/common/log.js';
import { INotificationService, Severity } from '../../../../platform/notification/common/notification.js';
import { IUserDataProfilesService } from '../../../../platform/userDataProfile/common/userDataProfile.js';
import { IWorkspaceContextService, WorkbenchState } from '../../../../platform/workspace/common/workspace.js';
import { IWorkspaceTrustManagementService } from '../../../../platform/workspace/common/workspaceTrust.js';
import { IMihrabShellService } from '../../../browser/mihrabPhoneShell.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { EditorsOrder } from '../../../common/editor.js';
import { IEditorService } from '../../../services/editor/common/editorService.js';
import { IWorkbenchEnvironmentService } from '../../../services/environment/common/environmentService.js';
import { IHostService } from '../../../services/host/browser/host.js';
import { ILifecycleService, LifecyclePhase } from '../../../services/lifecycle/common/lifecycle.js';
import { IRemoteAgentService } from '../../../services/remote/common/remoteAgentService.js';
import { IMirrorSide, lossMessage, MirrorMark, openMirror, UNSAVED } from './mihrabMirror.js';

/** بجانب الإعدادات و‏Backups في المخزن نفسِه (‏MirrorMark): فإن غاب غابت معه. */
const MARK_FILE = 'mihrabMirror';

/** في ‏sessionStorage، ولا يحذفه WebView معها: كم فُتحت الصفحةُ من جديد. ومرّتان تكفيان: مخزنٌ فُتح في الذاكرة ثمّ عاد فارغًا. */
const REOPENED_KEY = 'mihrab.settingsMirror.reopened';

/** صفحةُ الترحيب (‏gettingStartedInputTypeId في المنبع). */
const WELCOME = 'workbench.editors.gettingStartedInput';

const FILES = ['settings.json', 'keybindings.json'], SNIPPETS = 'snippets', TMP = '.tmp'; // ‏TMP: ما بقي من كتابةٍ لم تتمّ

/** ينادَى قبل «إعادة تعيين بيانات المستخدم» (‏build/patch_phone_mode.py): لو بقيت النسخةُ لأعادت ما أراد صاحبُه محوَه [T806]. */
const FORGET_COMMAND = '_mihrab.forgetSettingsMirror';
let forget: (() => Promise<void>) | undefined;
CommandsRegistry.registerCommand(FORGET_COMMAND, () => forget?.()); // في المتصفّح لا نسخةَ فلا شيء

/** ‏exists في المحرّر تقول «لا» عن كلّ خطأ. وهنا يُرمى الخطأ: ما تعذّر النظرُ إليه لا يُظنّ غائبًا. */
async function has(files: IFileService, resource: URI): Promise<boolean> {
	try {
		await files.stat(resource);
		return true;
	} catch (e) {
		if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) {
			return false;
		}
		throw e;
	}
}

/** ‏‎.mihrab-server/data/Machine/settings.json: بجانب بيانات الخادم، لا في المشاريع ولا في ما يُصدَّر منها. */
function mirrorFolder(machineSettings: URI): URI {
	return joinPath(dirname(dirname(machineSettings)), 'mihrab-settings');
}

class Side implements IMirrorSide {

	constructor(
		private readonly files: IFileService,
		private readonly at: (name: string) => URI,
		private readonly atomic: boolean,
	) { }

	async list(): Promise<string[]> {
		const found: string[] = [];
		for (const name of FILES) {
			if (await has(this.files, this.at(name))) {
				found.push(name);
			}
		}
		if (await has(this.files, this.at(SNIPPETS))) {
			const { children } = await this.files.resolve(this.at(SNIPPETS));
			found.push(...(children ?? []).filter(c => c.isFile && !c.name.endsWith(TMP)).map(c => `${SNIPPETS}/${c.name}`));
		}
		await this.walk(UNSAVED.slice(0, -1), found);
		return found;
	}

	private async walk(folder: string, found: string[]): Promise<void> {
		if (await has(this.files, this.at(folder))) {
			for (const { name, isDirectory } of (await this.files.resolve(this.at(folder))).children ?? []) {
				if (isDirectory) {
					await this.walk(`${folder}/${name}`, found);
				} else if (!name.endsWith(TMP)) {
					found.push(`${folder}/${name}`);
				}
			}
		}
	}

	async read(name: string): Promise<string | undefined> {
		try {
			return (await this.files.readFile(this.at(name))).value.toString();
		} catch (e) {
			if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) {
				return undefined;
			}
			throw e;
		}
	}

	async write(name: string, text: string): Promise<void> {
		await this.files.writeFile(this.at(name), VSBuffer.fromString(text), this.atomic ? { atomic: { postfix: TMP } } : undefined);
	}

	async delete(name: string): Promise<void> {
		if (await has(this.files, this.at(name))) {
			await this.files.del(this.at(name));
		}
	}
}

export class MihrabSettingsMirror extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabSettingsMirror';

	private readonly watching = this._register(new DisposableStore());
	private started: Promise<void> | undefined;
	private running = Promise.resolve();
	private forgotten = false;

	constructor(
		@IMihrabShellService shell: IMihrabShellService,
		@IFileService private readonly fileService: IFileService,
		@IUserDataProfilesService private readonly profilesService: IUserDataProfilesService,
		@IRemoteAgentService private readonly remoteAgentService: IRemoteAgentService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
		@IWorkspaceTrustManagementService private readonly trustService: IWorkspaceTrustManagementService,
		@INotificationService private readonly notificationService: INotificationService,
		@IWorkbenchEnvironmentService private readonly environmentService: IWorkbenchEnvironmentService,
		@IEditorService private readonly editorService: IEditorService,
		@ILifecycleService private readonly lifecycleService: ILifecycleService,
		@ICommandService private readonly commandService: ICommandService,
		@IHostService private readonly hostService: IHostService,
		@ILogService private readonly logService: ILogService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		const start = () => {
			if (shell.app && !this.started) {
				this.begin();
				forget = () => this.forget(); // قبل أن تتمّ: قد يُطلب المحوُ وهي تعمل، أو بعد أن فشلت
				this._register(toDisposable(() => forget = undefined));
			}
		};
		this._register(shell.onDidConnect(start));
		start();
	}

	private begin(): void {
		this.started = this.start().catch(e => this.logService.error('[mihrab] settings mirror', e));
	}

	private async start(): Promise<void> {
		const server = await this.remoteAgentService.getEnvironment();
		if (!server || this.forgotten || this._store.isDisposed) {
			return;
		}
		const folder = mirrorFolder(server.settingsPath);
		const { settingsResource, keybindingsResource, snippetsHome } = this.profilesService.defaultProfile;
		const backups = joinPath(this.environmentService.userRoamingDataHome, 'Backups'); // كما في ‏BrowserWorkingCopyBackupService
		const page = new Side(this.fileService, name => name === FILES[0] ? settingsResource : name === FILES[1] ? keybindingsResource
			: `${name}/`.startsWith(UNSAVED) ? joinPath(backups, name.slice(UNSAVED.length)) : joinPath(dirname(snippetsHome), name), false);
		const mirror = new Side(this.fileService, name => joinPath(folder, name), true);

		const mark = joinPath(this.environmentService.userRoamingDataHome, MARK_FILE);
		const opened = await openMirror(page, mirror, {
			marked: async () => await has(this.fileService, mark) ? (await this.fileService.readFile(mark)).value.toString() as MirrorMark : undefined,
			mark: async text => { await this.fileService.writeFile(mark, VSBuffer.fromString(text)); },
			exists: () => has(this.fileService, folder),
			create: async () => { await this.fileService.createFolder(folder); },
			reopen: () => this.reopen(),
		});
		if (!opened || this.forgotten || this._store.isDisposed) {
			return;
		}
		mainWindow.sessionStorage.removeItem(REOPENED_KEY);
		const { copy, lost, settings, unsaved } = opened;

		const later = this.watching.add(new RunOnceScheduler(() => {
			this.running = this.running.then(() => copy.run()).catch(e => this.logService.error('[mihrab] settings mirror', e));
		}, 500));
		this.watching.add(this.fileService.onDidFilesChange(e => {
			if (e.affects(settingsResource) || e.affects(keybindingsResource) || e.affects(snippetsHome) || e.affects(backups)) {
				later.schedule();
			}
		}));
		later.schedule(); // وما تغيّر بين النسخة الأولى والاستماع

		if (lost) {
			const mine = `${UNSAVED}${this.contextService.getWorkspace().id}/`, here = unsaved.filter(name => name.startsWith(mine)).length;
			this.notificationService.prompt(Severity.Warning, lossMessage({
				settings, here, elsewhere: here < unsaved.length,
				projects: await this.hasProjects(joinPath(server.userHome, 'projects')), untrusted: await this.untrusted(),
			}), [
				...here > 1 ? [{ label: 'اعرضها', run: () => { this.commandService.executeCommand('workbench.action.showAllEditors'); } }] : [],
				{ label: 'حسنًا', run: () => { } },
			], { sticky: true });
			if (here) {
				await this.show();
			}
		}
	}

	private async forget(): Promise<void> {
		this.forgotten = true;
		this.watching.clear(); // لئلّا تُكتب من جديدٍ بعد حذفها
		await this.started;
		await this.running;
		try {
			const server = await this.remoteAgentService.getEnvironment();
			if (!server) {
				throw new Error('no remote environment');
			}
			const folder = mirrorFolder(server.settingsPath);
			if (await has(this.fileService, folder)) {
				await this.fileService.del(folder, { recursive: true });
			}
		} catch (e) {
			this.logService.error('[mihrab] settings mirror', e);
			this.forgotten = false;
			this.begin(); // لم يُمحَ شيء، فتبقى للبيانات نسخة
			throw new Error('تعذّر محو بياناتك، فلم يُمحَ شيء. أعد فتح التطبيق ثم حاول من جديد.');
		}
	}

	private reopen(): boolean {
		const times = Number(mainWindow.sessionStorage.getItem(REOPENED_KEY));
		if (times >= 2) {
			return false;
		}
		mainWindow.sessionStorage.setItem(REOPENED_KEY, String(times + 1));
		this.hostService.reload().catch(e => this.logService.error('[mihrab] settings mirror', e));
		return true;
	}

	/** المنبعُ يفتح ما لم يُحفظ خلف صفحة الترحيب، ولا شريطَ ألسنةٍ على الهاتف يدلّ عليه: فيُؤتى به إلى الأمام. ولا يُؤخذ التركيزُ فتقفزَ لوحةُ المفاتيح. */
	private async show(): Promise<void> {
		await this.lifecycleService.when(LifecyclePhase.Eventually);
		const { activeEditor } = this.editorService;
		const text = this.editorService.getEditors(EditorsOrder.MOST_RECENTLY_ACTIVE).find(({ editor }) => editor.isDirty());
		if (text && (!activeEditor || activeEditor.typeId === WELCOME)) {
			await this.editorService.openEditor(text.editor, { pinned: true, preserveFocus: true }, text.groupId);
		}
	}

	private async untrusted(): Promise<boolean> {
		await this.trustService.workspaceTrustInitialized;
		return this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY && !this.trustService.isWorkspaceTrusted();
	}

	private async hasProjects(folder: URI): Promise<boolean> {
		try {
			return !!(await this.fileService.resolve(folder)).children?.length;
		} catch {
			return false;
		}
	}
}

registerWorkbenchContribution2(MihrabSettingsMirror.ID, MihrabSettingsMirror, WorkbenchPhase.AfterRestored);
