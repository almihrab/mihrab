/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — تقول إنّ المجلّدَ لم يُفتح، وتعرض اختيارَه من جديد (الطبقة 3) [WEB-03 · T776].
 *
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_web_tabs.py). والعلامةُ في ‏mihrabFolderPick.ts.
 *  حوارٌ لا إشعار: صاحبُه عائدٌ من المنتقي ينتظر مجلّدَه، والإشعارُ على الهاتف يقطع زرَّه إن التفّ نصُّه.
 *--------------------------------------------------------------------------------------------*/

import { localize } from '../../nls.js';
import { ICommandService } from '../../platform/commands/common/commands.js';
import { IDialogService } from '../../platform/dialogs/common/dialogs.js';
import { ILogService } from '../../platform/log/common/log.js';
import { Severity } from '../../platform/notification/common/notification.js';
import { IWorkspaceContextService } from '../../platform/workspace/common/workspace.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { folderPick } from './mihrabFolderPick.js';
import { tabWindows } from './mihrabTabWindow.js';

export class MihrabFolderPickLost implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabFolderPickLost';

	constructor(
		@ICommandService private readonly commandService: ICommandService,
		@IDialogService private readonly dialogService: IDialogService,
		@ILogService private readonly logService: ILogService,
		@IWorkspaceContextService contextService: IWorkspaceContextService,
	) {
		if (!folderPick.isLost()) {
			return;
		}
		// علامةٌ مكرَّرةٌ تنسخ تخزينَ صاحبتها، والمنتقي مفتوحٌ عند صاحبتها لا عندها. ويسكت هذا أيضًا عن علامةٍ عادت وقد أخذت أخرى مكانَها
		if (tabWindows.isNew || contextService.getWorkspace().folders.length) {
			folderPick.forget();
			return;
		}
		this.tell().catch(error => this.logService.error(error));
	}

	private async tell(): Promise<void> {
		const { confirmed } = await this.dialogService.confirm({
			type: Severity.Info,
			message: localize('mihrabFolderPickLost', "The folder was not opened"),
			detail: localize('mihrabFolderPickLostDetail', "The page reloaded before the folder was opened. This can happen when the device is low on memory. Close some browser tabs or apps, then choose the folder again."),
			primaryButton: localize('mihrabFolderPickAgain', "Choose Folder"),
		});
		folderPick.forget();
		if (confirmed) {
			await this.commandService.executeCommand('workbench.action.files.openFolder');
		}
	}
}

registerWorkbenchContribution2(MihrabFolderPickLost.ID, MihrabFolderPickLost, WorkbenchPhase.AfterRestored);
