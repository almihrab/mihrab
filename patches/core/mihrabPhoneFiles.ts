/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الملفّاتُ على الهاتف (الطبقة 3) [PHN-01 · T401].
 *
 *  زرُّ نقاطٍ في كلّ صفٍّ من المستكشف يفتح قائمتَه، والسلوكُ في ‏wirePhoneRowMenu (‏mihrabPhone.ts)، ويُسجَّل عند الإقلاع
 *  على الهاتف وحدَه (‏phoneAtStartup في mihrabPhoneRows.ts) كما تُقرَّر صفوفُه.
 *  وإشعارٌ فيه «تراجع» بعد حذف ملفّات، والسلوكُ في ‏wirePhoneDeleteUndo (‏mihrabPhone.ts). وهو في contrib لا في browser:
 *  فالتراجعُ بمصدر المستكشف (‏UNDO_REDO_SOURCE)، ولا تستورد طبقةُ browser من contrib. ويستورده ‏workbench.web.main.ts
 *  وحدَه (‏build/patch_phone_mode.py)، وعلى متصفّح الحاسوب لا يسجّل مشاركًا ولا مستمعًا.
 *--------------------------------------------------------------------------------------------*/

import { $, append, getWindow } from '../../../../base/browser/dom.js';
import { mainWindow } from '../../../../base/browser/window.js';
import { Gesture } from '../../../../base/browser/touch.js';
import { Codicon } from '../../../../base/common/codicons.js';
import { Disposable, IDisposable } from '../../../../base/common/lifecycle.js';
import { ThemeIcon } from '../../../../base/common/themables.js';
import { isMobile } from '../../../../base/common/platform.js';
import { basename } from '../../../../base/common/resources.js';
import Severity from '../../../../base/common/severity.js';
import { IContextKeyService } from '../../../../platform/contextkey/common/contextkey.js';
import { FileOperation, IFileService } from '../../../../platform/files/common/files.js';
import { INotificationService } from '../../../../platform/notification/common/notification.js';
import { IUndoRedoService } from '../../../../platform/undoRedo/common/undoRedo.js';
import { PHONE_CONTEXT, wirePhoneDeleteUndo, wirePhoneRowMenu } from '../../../browser/mihrabPhone.js';
import { phoneAtStartup } from '../../../browser/mihrabPhoneRows.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { IWorkingCopyFileService } from '../../../services/workingCopy/common/workingCopyFileService.js';
import { explorerFileContribRegistry, IExplorerFileContribution } from '../../files/browser/explorerFileContrib.js';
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

/** صنفُ زرّ النقاط؛ تقرؤه ورقةُ الهاتف (‏mihrabPhone.css) ويطابق L0 بينهما. */
const ROW_MENU_CLASS = 'mihrab-row-menu';

/**
 * زرُّ النقاط في صفّ المستكشف [T401]: يفتح قائمةَ المنبع التي يفتحها الضغطُ المطوّل، بحدث ‏contextmenu على الزرّ نفسه
 * فتعرف القائمةُ صفَّه منه. والإيماءاتُ لا تأخذه (‏Gesture.ignoreTarget)، فتصله اللمسةُ ‏click؛
 * ولو أخذته لبلغت القائمةَ مباشرةً ففتحت الملفَّ باللمسة. ولا يُقرأ للقارئ: الصفُّ عنصرُ شجرة، وقائمتُه بالضغط المطوّل أو ‏Shift+F10.
 */
class PhoneRowMenu implements IExplorerFileContribution {
	private readonly button: HTMLElement;
	private readonly listeners: IDisposable[];

	constructor(container: HTMLElement) {
		this.button = append(container, $(`a.${ROW_MENU_CLASS}${ThemeIcon.asCSSSelector(Codicon.kebabVertical)}`));
		this.button.setAttribute('aria-hidden', 'true');
		this.listeners = [
			Gesture.ignoreTarget(this.button),
			wirePhoneRowMenu<MouseEvent>({
				button: this.button,
				stop: e => { e.stopPropagation(); e.preventDefault(); },
				open: () => {
					const rect = this.button.getBoundingClientRect();
					this.button.dispatchEvent(new (getWindow(this.button).MouseEvent)('contextmenu', {
						bubbles: true, cancelable: true, button: 2, clientX: rect.left + rect.width / 2, clientY: rect.top + rect.height / 2,
					}));
				},
			}),
		];
	}

	setResource(resource: unknown): void {
		this.button.hidden = !resource;
	}

	dispose(): void {
		this.listeners.splice(0).forEach(l => l.dispose());
		this.button.remove();
	}
}

if (phoneAtStartup()) {
	explorerFileContribRegistry.register({ create: (_insta, container) => new PhoneRowMenu(container) });
}
