/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — نصوصُ علامات التبويب المغلقة تعود عند الفتح (الطبقة 3) [WEB-03 · T658].
 *
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_web_tabs.py). ومعرّفُ كلّ علامةٍ في ‏mihrabTabWindow.ts.
 *  الترتيبُ ثابت: تُكتب النسخةُ في علامتنا أوّلًا، ثمّ يُحذف الأصل. فأسوأُ ما ينتج عن انقطاعٍ نصٌّ مكرّر، ولا يُفتح المكرّرُ مرّتين.
 *--------------------------------------------------------------------------------------------*/

import { timeout } from '../../base/common/async.js';
import { bufferToReadable, streamToBuffer, VSBuffer } from '../../base/common/buffer.js';
import { addDisposableListener } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { Disposable } from '../../base/common/lifecycle.js';
import { Schemas } from '../../base/common/network.js';
import { basename, joinPath, toLocalResource } from '../../base/common/resources.js';
import { URI } from '../../base/common/uri.js';
import { localize } from '../../nls.js';
import { FileSystemProviderErrorCode, hasReadWriteCapability, IFileService, toFileSystemProviderErrorCode } from '../../platform/files/common/files.js';
import { ILogService } from '../../platform/log/common/log.js';
import { INotificationService, Severity } from '../../platform/notification/common/notification.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { EditorsOrder } from '../common/editor.js';
import { IEditorService } from '../services/editor/common/editorService.js';
import { IWorkbenchEnvironmentService } from '../services/environment/common/environmentService.js';
import { ILifecycleService, LifecyclePhase } from '../services/lifecycle/common/lifecycle.js';
import { IPathService } from '../services/path/common/pathService.js';
import { ITextEditorService } from '../services/textfile/common/textEditorService.js';
import { IUntitledTextEditorService } from '../services/untitled/common/untitledTextEditorService.js';
import { IWorkingCopyIdentifier, NO_TYPE_ID } from '../services/workingCopy/common/workingCopy.js';
import { IWorkingCopyBackupService } from '../services/workingCopy/common/workingCopyBackup.js';
import { WorkingCopyBackupService } from '../services/workingCopy/common/workingCopyBackupService.js';
import { IWorkingCopyService } from '../services/workingCopy/common/workingCopyService.js';
import { FIRST_TAB, isTabId, shortName, tabWindows } from './mihrabTabWindow.js';

/** حين يعيد المتصفّحُ علاماتٍ معًا تحجز كلٌّ معرّفَها أوّلًا، فلا تأخذ إحداها نصَّ أختها. */
const SETTLE = 3000;
/** علامةٌ قد تعود يُسأل عنها ثانيةً بعد هذا. */
const ASK_AGAIN = 5000;

/** صفحةُ الترحيب (‏gettingStartedInputTypeId في المنبع): يحلّ النصُّ المستعادُ محلَّها. */
const WELCOME = 'workbench.editors.gettingStartedInput';

/** أضيقُ من هذا تضيق الرسالةُ عن عرضها في المنبع (450)، وهو يحسب ارتفاعَها به: فالتفافُها يقطع زرَّها. */
const NARROW = 480;

/** نسخُ علامةٍ أخرى، بقارئ المنبع نفسِه. */
class OtherTabBackups extends WorkingCopyBackupService { }

export class MihrabTabRecovery extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabTabRecovery';

	private readonly home: URI;
	private failed = false;
	private saidElsewhere = false;
	private saidKept = false;
	/** أوّلُ نصٍّ عاد خلف ما أمام صاحبه: الهاتفُ بلا شريط ألسنة، فلا يُرى إلّا بزرّ. */
	private hidden: URI | undefined;
	private anyOpened = false;

	constructor(
		@IWorkbenchEnvironmentService private readonly environmentService: IWorkbenchEnvironmentService,
		@IFileService private readonly fileService: IFileService,
		@ILogService private readonly logService: ILogService,
		@ILifecycleService private readonly lifecycleService: ILifecycleService,
		@IWorkingCopyBackupService private readonly backupService: IWorkingCopyBackupService,
		@IWorkingCopyService private readonly workingCopyService: IWorkingCopyService,
		@IUntitledTextEditorService private readonly untitledService: IUntitledTextEditorService,
		@ITextEditorService private readonly textEditorService: ITextEditorService,
		@IEditorService private readonly editorService: IEditorService,
		@IPathService private readonly pathService: IPathService,
		@INotificationService private readonly notificationService: INotificationService,
	) {
		super();
		this.home = joinPath(environmentService.userRoamingDataHome, 'Backups');
		if (!tabWindows.id) {
			return;
		}

		this._register(addDisposableListener(mainWindow.document, 'visibilitychange', () => tabWindows.touch()));
		this._register(addDisposableListener(mainWindow, 'pagehide', () => tabWindows.touch()));
		this.run().catch(error => this.logService.error(error));
	}

	private async run(): Promise<void> {
		await this.lifecycleService.when(LifecyclePhase.Eventually);
		await timeout(SETTLE);
		if (this._store.isDisposed) {
			return;
		}
		await this.showMine();
		if (!await this.fileService.exists(this.home)) {
			return;
		}

		const others = ((await this.fileService.resolve(this.home)).children ?? [])
			.map(({ name }) => name).filter(name => isTabId(name) && name !== tabWindows.id)
			.filter(name => name !== FIRST_TAB || tabWindows.opener !== '') // صاحبةٌ بلا معرّفٍ تعمل على الأوّل بلا قفل، فتبدو مغلقة
			.sort((a, b) => tabWindows.lastUsed(b) - tabWindows.lastUsed(a)); // آخرُ ما استُعمل أوّلًا، فهو الذي يظهر

		for (let waiting = others, isFirst = true; waiting.length; isFirst = false) {
			if (!isFirst) {
				await timeout(ASK_AGAIN);
				if (this._store.isDisposed) {
					return;
				}
			}
			waiting = await this.visit(waiting);
		}
	}

	private isWelcome(): boolean {
		return !this.editorService.activeEditor || this.editorService.activeEditor.typeId === WELCOME;
	}

	/**
	 * علامةٌ جديدةٌ أخذت معرّفَ آخر ما أُغلق، ونصُّه خلف الترحيب: أُغلقت قبل أن تُكتب حالةُ الشاشة، فيفتحه المنبعُ في الخلفيّة.
	 * وهو الأحدث، فيُظهَر قبل نصوص غيرها.
	 */
	private async showMine(): Promise<void> {
		if (!tabWindows.isNew || tabWindows.opener !== undefined || !this.isWelcome()) {
			return;
		}
		const mine = this.editorService.getEditors(EditorsOrder.MOST_RECENTLY_ACTIVE).find(({ editor }) => editor.isDirty());
		if (mine) {
			this.anyOpened = true;
			await this.editorService.openEditor(mine.editor, { pinned: true, preserveFocus: true }, mine.groupId);
		}
	}

	/** يمرّ على العلامات الأخرى مرّةً ويقول ما وجد، ويعيد ما قد يعود صاحبُه. */
	private async visit(names: string[]): Promise<string[]> {
		const waiting: string[] = [];
		let restored = 0;
		let elsewhere = false;
		this.failed = false;
		this.hidden = undefined;
		for (const name of names) {
			const backups = new OtherTabBackups(joinPath(this.home, name), this.fileService, this.logService);
			try {
				const closed = await tabWindows.withClosedTab(name, async () => {
					if (tabWindows.mayReturn(name)) {
						waiting.push(name);
						return;
					}
					try {
						restored += await this.restoreAll(name, backups);
					} catch (error) {
						if (await this.hasText(name)) {
							this.fail(error);
						}
					}
				});
				elsewhere ||= !closed && name !== tabWindows.opener && await this.hasText(name); // وصاحبةُ «نافذة جديدة» كانت أمامه الآن [T746]
			} catch (error) {
				this.logService.error(error);
			} finally {
				backups.dispose();
			}
		}

		if (restored) {
			this.tell(localize('mihrabTabsRestored', "Unsaved text from closed browser tabs was restored."), this.hidden);
		}
		if (this.failed) {
			this.notificationService.warn(localize('mihrabTabsFailed', "Some unsaved text was not restored. Reload the page."));
		}
		if (elsewhere && tabWindows.isNew && !this.saidElsewhere) {
			this.saidElsewhere = true;
			this.notificationService.info(localize('mihrabTabsElsewhere', "You have unsaved text in another browser tab."));
		}
		return waiting;
	}

	private async restoreAll(name: string, backups: OtherTabBackups): Promise<number> {
		let restored = 0;
		for (const backup of await backups.getBackups()) {
			try {
				if (await this.restore(name, backups, backup)) {
					restored++;
				}
			} catch (error) {
				this.fail(error); // والبقيّةُ تعود
			}
		}
		return restored;
	}

	/** «نافذة جديدة» لا تأخذ معرّفَ علامةٍ مغلقة، فلا يعود فيها ما لا يُنقل: يُقال أين يعود [T746]. */
	private sayKept(): void {
		if (tabWindows.opener !== undefined && !this.saidKept) {
			this.saidKept = true;
			this.notificationService.info(localize('mihrabTabsKept', "You have an unsaved file. Open Mihrab from its link to get it back."));
		}
	}

	/** الأصلُ باقٍ مكانَه، ويُجرَّب ثانيةً في الفتح التالي. */
	private fail(error: Error): void {
		this.failed = true;
		this.logService.error(error);
	}

	/** رسالةٌ معها زرٌّ يُظهر النصَّ إن عاد خلف ما أمام صاحبه. */
	private tell(message: string, hidden: URI | undefined): void {
		this.notificationService.prompt(Severity.Info, message, hidden ? [{
			label: localize('mihrabTabsShow', "Show Text"),
			run: () => this.open(hidden, true),
		}] : []);
	}

	/** يعيد ‏`true` إن عاد النصُّ إلى مكانه. وما فُتح في ملفٍّ جديدٍ له رسالتُه. */
	private async restore(name: string, backups: OtherTabBackups, backup: IWorkingCopyIdentifier): Promise<boolean> {
		if (backup.typeId !== NO_TYPE_ID) {
			tabWindows.keep(name); // ليس نصًّا (دفترٌ مثلًا): يبقى مكانَه، ويعود حين تُفتح علامتُه
			this.sayKept();
			return false;
		}
		const content = await backups.resolve(backup);
		if (!content) {
			return false;
		}

		const text = await streamToBuffer(content.value);
		const isUntitled = backup.resource.scheme === Schemas.untitled;
		const isTaken = this.workingCopyService.has(backup) || await this.isStored(backup);
		if ((isUntitled && !text.byteLength) || await this.isHere(backup, text, isUntitled || isTaken)) {
			await backups.discardBackup(backup);
			return false;
		}

		const target = isTaken ? { resource: await this.freeUntitled(), typeId: NO_TYPE_ID } : backup;
		await this.backupService.backup(target, bufferToReadable(text), undefined, isTaken ? undefined : content.meta);
		tabWindows.markMoved(name);
		await backups.discardBackup(backup);

		// «نافذة جديدة» تبدأ فارغة: ما يعود فيها يعود خلف الترحيب، ويُظهره زرُّ الرسالة. وبلا ترحيبٍ لا شيءَ يعود خلفه [T746]
		const isShown = !this.anyOpened && (tabWindows.opener === undefined ? this.isWelcome() : !this.editorService.activeEditor);
		this.anyOpened = true;
		await this.open(target.resource, isShown);
		if (isTaken && !isUntitled) {
			const fileName = basename(backup.resource);
			this.tell(localize('mihrabTabsConflict', "Unsaved changes to '{0}' were opened in a new file.", mainWindow.innerWidth < NARROW ? shortName(fileName) : fileName), isShown ? undefined : target.resource);
			return false;
		}
		if (!isShown) {
			this.hidden ??= target.resource;
		}
		return true;
	}

	/**
	 * النصُّ نفسُه عندنا: انقطع استرجاعٌ سابقٌ بين الكتابة والحذف. وتعديلاتُ ملفٍّ لا تُقارَن بملفٍّ جديدٍ إلّا إن كان اسمُها مأخوذًا،
	 * وإلّا ضاع ارتباطُها بملفّها لتطابقٍ عارض.
	 */
	private async isHere(backup: IWorkingCopyIdentifier, text: VSBuffer, orUntitled: boolean): Promise<boolean> {
		for (const mine of await this.backupService.getBackups()) {
			if (mine.typeId === NO_TYPE_ID && ((orUntitled && mine.resource.scheme === Schemas.untitled) || mine.resource.toString() === backup.resource.toString())) {
				const content = await this.backupService.resolve(mine);
				if (content && (await streamToBuffer(content.value)).equals(text)) {
					return true;
				}
			}
		}
		return false;
	}

	/**
	 * في مخزن علامتنا نسخةٌ بهذا الاسم. والقائمةُ قُرئت مرّةً عند الإقلاع، وقد يصل بعدها ما كتبته علامةٌ وهي تُغلق ثمّ أُخذ معرّفُها،
	 * فيُسأل المخزنُ نفسُه: لولا ذلك لكُتب فوقه وضاع.
	 */
	private async isStored(copy: IWorkingCopyIdentifier): Promise<boolean> {
		if (this.backupService.hasBackupSync(copy) || !(this.backupService instanceof WorkingCopyBackupService)) {
			return this.backupService.hasBackupSync(copy);
		}
		return this.isInStore(this.backupService.toBackupResource(copy));
	}

	private async isInStore(file: URI): Promise<boolean> {
		const provider = this.fileService.getProvider(file.scheme);
		if (!provider || !hasReadWriteCapability(provider)) {
			return false;
		}
		try {
			await provider.readFile(file);
			return true;
		} catch (error) {
			if (toFileSystemProviderErrorCode(error) === FileSystemProviderErrorCode.FileNotFound) {
				return false;
			}
			throw error; // لا يُعرف، فلا يُكتب
		}
	}

	/** هل بقي لعلامةٍ نصٌّ في المخزن؟ القائمةُ قد تذكر ما حُذف بعد الإقلاع: تجاهله صاحبُه، أو استعادته علامةٌ أخرى. */
	private async hasText(name: string): Promise<boolean> {
		for (const folder of (await this.fileService.resolve(joinPath(this.home, name))).children ?? []) {
			for (const file of (await this.fileService.resolve(folder.resource)).children ?? []) {
				if (await this.isInStore(file.resource)) {
					return true;
				}
			}
		}
		return false;
	}

	private async freeUntitled(): Promise<URI> {
		for (let n = 1; ; n++) {
			const resource = URI.from({ scheme: Schemas.untitled, path: `Untitled-${n}` });
			if (!this.untitledService.get(resource) && !await this.isStored({ resource, typeId: NO_TYPE_ID })) {
				return resource;
			}
		}
	}

	/** كما يفتح المنبعُ نسخَ النافذة نفسِها، ثمّ يُقرأ النصُّ من النسخة (‏WorkingCopyBackupTracker). ولا يأخذ التركيزَ فتقفزَ لوحةُ المفاتيح. */
	private async open(resource: URI, isShown: boolean): Promise<void> {
		const isUntitled = resource.scheme === Schemas.untitled;
		const editor = this.textEditorService.createTextEditor({
			resource: this.untitledService.isUntitledWithAssociatedResource(resource)
				? toLocalResource(resource, this.environmentService.remoteAuthority, this.pathService.defaultUriScheme) : resource,
			...(isUntitled ? { forceUntitled: true } : {}),
		});
		await this.editorService.openEditor(editor, { pinned: true, preserveFocus: true, inactive: !isShown });
		if (!this.editorService.isVisible(editor)) {
			await editor.resolve();
		}
	}
}

registerWorkbenchContribution2(MihrabTabRecovery.ID, MihrabTabRecovery, WorkbenchPhase.AfterRestored);
