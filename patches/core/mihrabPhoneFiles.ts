/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الملفّاتُ على الهاتف (الطبقة 3) [PHN-01 · T401].
 *
 *  إشعارٌ فيه «تراجع» بعد حذف ملفّات، والسلوكُ في ‏wirePhoneDeleteUndo (‏mihrabPhone.ts). وهو في contrib لا في browser:
 *  فالتراجعُ بمصدر المستكشف (‏UNDO_REDO_SOURCE)، ولا تستورد طبقةُ browser من contrib. ويستورده ‏workbench.web.main.ts
 *  وحدَه (‏build/patch_phone_mode.py)، وعلى متصفّح الحاسوب لا يسجّل مشاركًا ولا مستمعًا.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../../../base/browser/window.js';
import { Disposable } from '../../../../base/common/lifecycle.js';
import { isMobile } from '../../../../base/common/platform.js';
import { basename } from '../../../../base/common/resources.js';
import Severity from '../../../../base/common/severity.js';
import { IContextKeyService } from '../../../../platform/contextkey/common/contextkey.js';
import { FileOperation, IFileService } from '../../../../platform/files/common/files.js';
import { INotificationService } from '../../../../platform/notification/common/notification.js';
import { IUndoRedoService } from '../../../../platform/undoRedo/common/undoRedo.js';
import { PHONE_CONTEXT, wirePhoneDeleteUndo } from '../../../browser/mihrabPhone.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { IWorkingCopyFileService } from '../../../services/workingCopy/common/workingCopyFileService.js';
import { UNDO_REDO_SOURCE } from '../../files/browser/explorerService.js';

/** رمزُ عمليّات المستكشف في مكدّس التراجع (‏applyBulkEdit في explorerService.ts)؛ ويطابقه L0 باللقطة. */
const EXPLORER_UNDO_CODE = 'undoredo.explorerOperation';

class MihrabPhoneFiles extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneFiles';

	constructor(
		@IContextKeyService contextKeyService: IContextKeyService,
		@IWorkingCopyFileService workingCopyFileService: IWorkingCopyFileService,
		@IFileService fileService: IFileService,
		@INotificationService notificationService: INotificationService,
		@IUndoRedoService undoRedoService: IUndoRedoService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// التراجعُ على الهاتف في لوحة الأوامر وحدها، والحوارُ يَعِد به. والهاتفُ يُسأل عنه ساعةَ الحذف: يتغيّر بالطيّ.
		this._register(wirePhoneDeleteUndo({
			files: workingCopyFileService,
			deleteOperation: FileOperation.DELETE,
			stat: resource => fileService.stat(resource),
			name: resource => basename(resource),
			notify: (message, action) => notificationService.prompt(Severity.Info, message, [action]),
			fromExplorer: resources => {
				const last = undoRedoService.getLastElement(resources[0]);
				return last?.code === EXPLORER_UNDO_CODE && resources.every(resource => undoRedoService.getLastElement(resource) === last);
			},
			undo: () => undoRedoService.undo(UNDO_REDO_SOURCE),
			defer: run => mainWindow.setTimeout(run, 0),
			isPhone: () => contextKeyService.getContextKeyValue<boolean>(PHONE_CONTEXT) === true,
		}));
	}
}

registerWorkbenchContribution2(MihrabPhoneFiles.ID, MihrabPhoneFiles, WorkbenchPhase.AfterRestored);
