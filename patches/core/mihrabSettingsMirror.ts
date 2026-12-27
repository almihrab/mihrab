/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — إعداداتُ المستخدم لا تضيع مع تخزين الصفحة (الطبقة 3) [PHN-01 · T781].
 *
 *  إعداداتُ نسخة المتصفّح في ‏IndexedDB. ومحرّكُ WebView يحذف القاعدةَ كلَّها إن وجدها تالفة، كما وقع على هاتفٍ بعد إغلاقٍ قسريّ. فتُنسخ
 *  في تطبيق أندرويد إلى مجلّد بيانات الخادم، وتُعاد إن فُقدت ويقال لصاحبها. والثقةُ بالمجلّد لا تُعاد: يبقى في الوضع المقيّد حتّى يثق به من جديد.
 *--------------------------------------------------------------------------------------------*/

import { RunOnceScheduler } from '../../../../base/common/async.js';
import { VSBuffer } from '../../../../base/common/buffer.js';
import { Disposable } from '../../../../base/common/lifecycle.js';
import { isMobile } from '../../../../base/common/platform.js';
import { dirname, joinPath } from '../../../../base/common/resources.js';
import { URI } from '../../../../base/common/uri.js';
import { FileOperationResult, IFileService, toFileOperationResult } from '../../../../platform/files/common/files.js';
import { ILogService } from '../../../../platform/log/common/log.js';
import { INotificationService, Severity } from '../../../../platform/notification/common/notification.js';
import { IStorageService, StorageScope, StorageTarget } from '../../../../platform/storage/common/storage.js';
import { IUserDataProfilesService } from '../../../../platform/userDataProfile/common/userDataProfile.js';
import { IWorkspaceContextService, WorkbenchState } from '../../../../platform/workspace/common/workspace.js';
import { IWorkspaceTrustManagementService } from '../../../../platform/workspace/common/workspaceTrust.js';
import { IMihrabShellService } from '../../../browser/mihrabPhoneShell.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { IRemoteAgentService } from '../../../services/remote/common/remoteAgentService.js';
import { IMirrorSide, lossMessage, openMirror } from './mihrabMirror.js';

/** في تخزين الصفحة. والإعداداتُ في قاعدةٍ أخرى منه، لكنّ WebView يحذف التخزينَ كلَّه: فإن غاب هذا غابت معه. */
const PAGE_KEY = 'mihrab.settingsMirror';

const FILES = ['settings.json', 'keybindings.json'], SNIPPETS = 'snippets', TMP = '.tmp'; // ‏TMP: ما بقي من كتابةٍ لم تتمّ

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
		return found;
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

	constructor(
		@IMihrabShellService shell: IMihrabShellService,
		@IFileService private readonly fileService: IFileService,
		@IUserDataProfilesService private readonly profilesService: IUserDataProfilesService,
		@IRemoteAgentService private readonly remoteAgentService: IRemoteAgentService,
		@IStorageService private readonly storageService: IStorageService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
		@IWorkspaceTrustManagementService private readonly trustService: IWorkspaceTrustManagementService,
		@INotificationService private readonly notificationService: INotificationService,
		@ILogService private readonly logService: ILogService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		let started = false;
		const start = () => {
			if (shell.app && !started) {
				started = true;
				this.start().catch(e => this.logService.error('[mihrab] settings mirror', e));
			}
		};
		this._register(shell.onDidConnect(start));
		start();
	}

	private async start(): Promise<void> {
		const server = await this.remoteAgentService.getEnvironment();
		if (!server || this._store.isDisposed) {
			return;
		}
		// ‏‎.mihrab-server/data/Machine/settings.json: بجانب بيانات الخادم، لا في المشاريع ولا في ما يُصدَّر منها
		const folder = joinPath(dirname(dirname(server.settingsPath)), 'mihrab-settings');
		const { settingsResource, keybindingsResource, snippetsHome } = this.profilesService.defaultProfile;
		const page = new Side(this.fileService, name => name === FILES[0] ? settingsResource : name === FILES[1] ? keybindingsResource : joinPath(dirname(snippetsHome), name), false);
		const mirror = new Side(this.fileService, name => joinPath(folder, name), true);

		const { copy, lost, settings } = await openMirror(page, mirror, {
			marked: () => this.storageService.getBoolean(PAGE_KEY, StorageScope.APPLICATION, false),
			mark: () => this.mark(),
			exists: () => has(this.fileService, folder),
			create: async () => { await this.fileService.createFolder(folder); },
		});
		if (this._store.isDisposed) {
			return;
		}

		let running = Promise.resolve();
		const later = this._register(new RunOnceScheduler(() => {
			running = running.then(() => copy.run()).catch(e => this.logService.error('[mihrab] settings mirror', e));
		}, 500));
		this._register(this.fileService.onDidFilesChange(e => {
			if (e.affects(settingsResource) || e.affects(keybindingsResource) || e.affects(snippetsHome)) {
				later.schedule();
			}
		}));
		later.schedule(); // وما تغيّر بين النسخة الأولى والاستماع

		if (lost) {
			this.notificationService.prompt(Severity.Warning, lossMessage(settings, await this.hasProjects(joinPath(server.userHome, 'projects')), await this.untrusted()),
				[{ label: 'حسنًا', run: () => { } }], { sticky: true });
		}
	}

	private mark(): Promise<void> {
		this.storageService.store(PAGE_KEY, true, StorageScope.APPLICATION, StorageTarget.MACHINE);
		return this.storageService.flush();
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
