/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — تصديرُ المشروع من تطبيق أندرويد (الطبقة 3) [PHN-01 · T402].
 *
 *  المشاريعُ داخل التطبيق فتُحذف معه، ولا يبلغها تطبيقٌ آخر. و«تنزيل» المنبع لا يعمل في WebView. فينسخها التطبيقُ نفسُه
 *  (‏android/src/dev/mihrab/android/Export.java) إلى حيث يختار صاحبُها. ولا يظهر منه شيءٌ في متصفّح.
 *--------------------------------------------------------------------------------------------*/

import { basename, isEqualOrParent } from '../../../../base/common/resources.js';
import { Disposable, MutableDisposable } from '../../../../base/common/lifecycle.js';
import { isMobile } from '../../../../base/common/platform.js';
import { URI } from '../../../../base/common/uri.js';
import { ServicesAccessor } from '../../../../editor/browser/editorExtensions.js';
import { Action2, MenuId, registerAction2 } from '../../../../platform/actions/common/actions.js';
import { CommandsRegistry } from '../../../../platform/commands/common/commands.js';
import { ContextKeyExpr } from '../../../../platform/contextkey/common/contextkey.js';
import { IInstantiationService } from '../../../../platform/instantiation/common/instantiation.js';
import { INotificationService, Severity } from '../../../../platform/notification/common/notification.js';
import { IProgressService, ProgressLocation } from '../../../../platform/progress/common/progress.js';
import { IStorageService, StorageScope, StorageTarget } from '../../../../platform/storage/common/storage.js';
import { IWorkspaceContextService } from '../../../../platform/workspace/common/workspace.js';
import { messageName } from '../../../browser/mihrabPhone.js';
import { IMihrabShellService, MihrabAppContext } from '../../../browser/mihrabPhoneShell.js';
import { exportName, filesCount } from '../../../browser/mihrabShell.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { IEditorService } from '../../../services/editor/common/editorService.js';
import { IWorkingCopyService } from '../../../services/workingCopy/common/workingCopyService.js';
import { IExplorerService } from '../../files/browser/files.js';
import { ExplorerFolderContext, ExplorerRootContext } from '../../files/common/files.js';

const EXPORT_PROJECT = 'mihrab.project.export';

/** قيل له إنّ مشاريعَه تُحذف مع التطبيق، أو صدّرها فعرف. */
const TOLD_KEY = 'mihrab.export.told';

interface IExportItem {
	readonly resource: URI;
	readonly isDirectory: boolean;
}

async function exportItems(accessor: ServicesAccessor, items: readonly IExportItem[]): Promise<void> {
	const shell = accessor.get(IMihrabShellService), notifications = accessor.get(INotificationService), storage = accessor.get(IStorageService);
	const instantiation = accessor.get(IInstantiationService), progress = accessor.get(IProgressService), editors = accessor.get(IEditorService);
	if (!items.length) {
		notifications.info('لا مشروع مفتوح. افتح مجلدًا أولًا.');
		return;
	}
	const all = projects(accessor).every(p => items.some(i => isEqualOrParent(p.resource, i.resource)));
	if (!(await editors.saveAll()).success) {
		notifications.error('لم تُحفظ كل الملفات، فلم يُصدَّر شيء.');
		return;
	}
	const zip = items.length > 1 || items[0].isDirectory, now = new Date();
	const day = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-');
	const done = await progress.withProgress({ location: ProgressLocation.Notification, title: 'يجري التصدير…' },
		() => shell.export(items.map(i => i.resource.path), zip, exportName(items.map(i => basename(i.resource)), zip, day)));
	if (done.result === 'failed') {
		notifications.prompt(Severity.Error, 'تعذّر التصدير. تحقق من المساحة الخالية في الهاتف، ولا تعتمد على الملف إن وجدته.', [
			{ label: 'أعد المحاولة', run: () => instantiation.invokeFunction(exportItems, items) }]);
	} else if (done.result === 'done') {
		if (all) { // ملفٌّ واحدٌ خرج لا يعني أنّه عرف أنّ مشروعَه يُحذف
			storage.store(TOLD_KEY, true, StorageScope.APPLICATION, StorageTarget.MACHINE);
		}
		if (done.skipped) {
			notifications.prompt(Severity.Warning, `النسخة ناقصة: لم يُنسخ منها ${done.skipped} (روابط أو ملفات لا تُقرأ). والباقي في ${messageName(done.name)}.`, [{ label: 'حسنًا', run: () => { } }], { sticky: true });
		} else {
			notifications.info(`صُدّر إلى ${messageName(done.name)}: ${filesCount(done.files)}.`);
		}
	}
}

const projects = (accessor: ServicesAccessor): IExportItem[] => accessor.get(IWorkspaceContextService).getWorkspace().folders.map(f => ({ resource: f.uri, isDirectory: true }));

/** ما اختير في الملفّات، أو المشروعُ كلُّه إن لم يُختر شيء. */
function chosen(accessor: ServicesAccessor): IExportItem[] {
	const items = accessor.get(IExplorerService).getContext(true, true);
	return items.length ? items.map(i => ({ resource: i.resource, isDirectory: i.isDirectory })) : projects(accessor);
}

registerAction2(class extends Action2 {
	constructor() {
		super({ id: EXPORT_PROJECT, title: { value: 'تصدير المشروع (ZIP)…', original: 'Export Project (ZIP)...' }, f1: true, precondition: MihrabAppContext });
	}
	run(accessor: ServicesAccessor): Promise<void> {
		return exportItems(accessor, projects(accessor));
	}
});

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'mihrab.explorer.export', title: { value: 'تصدير ZIP…', original: 'Export ZIP...' },
			menu: { id: MenuId.ExplorerContext, group: '5b_importexport', order: 10, when: ContextKeyExpr.and(MihrabAppContext, ContextKeyExpr.or(ExplorerFolderContext, ExplorerRootContext)) },
		});
	}
	run(accessor: ServicesAccessor): Promise<void> {
		return exportItems(accessor, chosen(accessor));
	}
});

export class MihrabExport extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabExport';

	private readonly saving = this._register(new MutableDisposable());

	constructor(
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IWorkingCopyService private readonly workingCopyService: IWorkingCopyService,
		@IStorageService private readonly storageService: IStorageService,
		@INotificationService private readonly notificationService: INotificationService,
		@IInstantiationService private readonly instantiationService: IInstantiationService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		let started = false;
		const start = () => {
			if (shell.app && !started) {
				started = true;
				this.start();
			}
		};
		this._register(shell.onDidConnect(start));
		start();
	}

	private start(): void {
		// «تنزيل» في قائمة الملفّ يصير نسخًا إلى الهاتف: المنبعُ ينزّل كما ينزّل المتصفّح، وWebView لا ينزّل.
		this._register(CommandsRegistry.registerCommand('explorer.download', accessor => exportItems(accessor, chosen(accessor))));
		if (!this.told) {
			this.saving.value = this.workingCopyService.onDidSave(() => this.tell());
		}
		this._register(this.shell.onDidChangeKeyboard(() => {
			if (this.due) {
				this.tell();
			}
		}));
	}

	private due = false;

	private get told(): boolean {
		return this.storageService.getBoolean(TOLD_KEY, StorageScope.APPLICATION, false);
	}

	/** مرّةً واحدة، بعد أوّل حفظ: صار عنده ما يضيع. ولا يقطع كتابتَه: الحفظُ تلقائيّ. */
	private tell(): void {
		this.due = this.shell.keyboard && !this.told;
		if (this.due || this.told) {
			return;
		}
		this.saving.clear();
		this.storageService.store(TOLD_KEY, true, StorageScope.APPLICATION, StorageTarget.MACHINE);
		this.notificationService.prompt(Severity.Info, 'مشاريعك محفوظة داخل التطبيق، وتُحذف إن حذفته. انسخها إلى ملفات الهاتف بالأمر «تصدير المشروع» من لوحة الأوامر.', [
			{ label: 'صدّر المفتوح الآن', run: () => this.instantiationService.invokeFunction(accessor => exportItems(accessor, projects(accessor))) },
			{ label: 'لاحقًا', run: () => { } },
		], { sticky: true });
	}
}

registerWorkbenchContribution2(MihrabExport.ID, MihrabExport, WorkbenchPhase.AfterRestored);
