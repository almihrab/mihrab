/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — الملفّاتُ على الهاتف (الطبقة 3) [PHN-01 · T401].
 *
 *  زرُّ نقاطٍ في كلّ صفٍّ من المستكشف يفتح قائمتَه، والسلوكُ في ‏wirePhoneRowMenu (‏mihrabPhone.ts)، ويُسجَّل عند الإقلاع
 *  على الهاتف وحدَه (‏phoneAtStartup في mihrabPhoneRows.ts) كما تُقرَّر صفوفُه.
 *  وبنودُ قائمة الملفّ على الهاتف (‏PHONE_FILE_MENU): «نقل إلى...» و«النسخ السابقة...» و«حذف» للملفّ، وسلوكُها في ‏phoneMoveTo
 *  و‏phonePreviousVersions؛ وبنودُ المنبع التي تحلّ محلَّها مخفيّةٌ على الهاتف (‏build/patch_phone_mode.py).
 *  وإشعارٌ فيه «تراجع» بعد حذف ملفّات، والسلوكُ في ‏wirePhoneDeleteUndo (‏mihrabPhone.ts). وهو في contrib لا في browser:
 *  فالتراجعُ بمصدر المستكشف (‏UNDO_REDO_SOURCE)، ولا تستورد طبقةُ browser من contrib. ويستورده ‏workbench.web.main.ts
 *  وحدَه (‏build/patch_phone_mode.py)، وعلى متصفّح الحاسوب لا يسجّل مشاركًا ولا مستمعًا. وأوامرُ البنود وبنودُها مسجّلةٌ في كلّ
 *  متصفّح، وشرطُها سياقُ الهاتف فلا تظهر على الحاسوب.
 *  و«تحديث قائمة الملفات» و«طي المجلدات» في قائمة نقاط المستكشف [T1094].
 *--------------------------------------------------------------------------------------------*/

import { $, append, getWindow } from '../../../../base/browser/dom.js';
import { mainWindow } from '../../../../base/browser/window.js';
import { EventType as GestureType, Gesture } from '../../../../base/browser/touch.js';
import { IListBrowserMouseEvent } from '../../../../base/browser/ui/list/list.js';
import { CancellationToken } from '../../../../base/common/cancellation.js';
import { Codicon } from '../../../../base/common/codicons.js';
import { Disposable, DisposableMap, DisposableStore, IDisposable } from '../../../../base/common/lifecycle.js';
import { ThemeIcon } from '../../../../base/common/themables.js';
import { isMobile } from '../../../../base/common/platform.js';
import { IExpression, parse, ParsedExpression } from '../../../../base/common/glob.js';
import { basename, dirname, isEqual, isEqualOrParent, joinPath, relativePath } from '../../../../base/common/resources.js';
import { URI } from '../../../../base/common/uri.js';
import Severity from '../../../../base/common/severity.js';
import { ResourceFileEdit } from '../../../../editor/browser/services/bulkEditService.js';
import { MenuId, MenuRegistry } from '../../../../platform/actions/common/actions.js';
import { CommandsRegistry, ICommandService } from '../../../../platform/commands/common/commands.js';
import { IConfigurationService } from '../../../../platform/configuration/common/configuration.js';
import { ContextKeyExpr, IContextKeyService, RawContextKey } from '../../../../platform/contextkey/common/contextkey.js';
import { IDialogService } from '../../../../platform/dialogs/common/dialogs.js';
import { ILabelService } from '../../../../platform/label/common/label.js';
import { IQuickInputService, IQuickPickItem } from '../../../../platform/quickinput/common/quickInput.js';
import { ServicesAccessor } from '../../../../platform/instantiation/common/instantiation.js';
import { FileOperation, IFileService } from '../../../../platform/files/common/files.js';
import { INotificationService } from '../../../../platform/notification/common/notification.js';
import { IUndoRedoService } from '../../../../platform/undoRedo/common/undoRedo.js';
import { listFolders, messageName, PHONE_CONTEXT, PHONE_EXPLORER_TITLE_MENU, PHONE_FILE_MENU, phoneMoveTo, phonePreviousVersions, wirePhoneDeleteUndo, wirePhoneRowMenu } from '../../../browser/mihrabPhone.js';
import { API_OPEN_DIFF_EDITOR_COMMAND_ID } from '../../../browser/parts/editor/editorCommands.js';
import { phoneAtStartup } from '../../../browser/mihrabPhoneRows.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../../../common/contributions.js';
import { ResourceContextKey, WorkbenchStateContext } from '../../../common/contextkeys.js';
import { SaveSourceRegistry } from '../../../common/editor.js';
import { IWorkingCopyFileService } from '../../../services/workingCopy/common/workingCopyFileService.js';
import { IWorkingCopyHistoryEntry, IWorkingCopyHistoryService } from '../../../services/workingCopy/common/workingCopyHistory.js';
import { IExplorerService } from '../../files/browser/files.js';
import { ExplorerFolderContext, ExplorerResourceMoveableToTrash, ExplorerResourceWritableContext, ExplorerRootContext, IFilesConfiguration, UndoConfirmLevel, VIEWLET_ID } from '../../files/common/files.js';
import { ExplorerItem } from '../../files/common/explorerModel.js';
import { getFileOverwriteConfirm } from '../../files/browser/fileImportExport.js';
import { getLocalHistoryDateFormatter } from '../../localHistory/browser/localHistory.js';
import { ISCMRepository, ISCMResource, ISCMService } from '../../scm/common/scm.js';
import { ITimelineCommandArgument, toDiffEditorArguments } from '../../localHistory/browser/localHistoryCommands.js';
import { explorerFileContribRegistry, IExplorerFileContribution } from '../../files/browser/explorerFileContrib.js';
import { UNDO_REDO_SOURCE } from '../../files/browser/explorerService.js';

/** رمزُ عمليّات المستكشف في مكدّس التراجع (‏applyBulkEdit في explorerService.ts)؛ ويطابقه L0 باللقطة. */
const EXPLORER_UNDO_CODE = 'undoredo.explorerOperation';

/** ما تغيّر من الملفّات في إدارة المصدر، بعناوينها: شرطُ «عرض التغييرات» [T366]. */
const CHANGED_CONTEXT = new RawContextKey<Record<string, true>>('mihrabPhoneChanged', {}, true);

function* changedResources(scm: ISCMService): Iterable<ISCMResource> {
	for (const { provider } of scm.repositories) {
		for (const group of provider.groups) {
			yield* group.resources;
		}
	}
}

class MihrabPhoneFiles extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneFiles';

	constructor(
		@IContextKeyService contextKeyService: IContextKeyService,
		@IWorkingCopyFileService workingCopyFileService: IWorkingCopyFileService,
		@IFileService fileService: IFileService,
		@INotificationService notificationService: INotificationService,
		@IUndoRedoService undoRedoService: IUndoRedoService,
		@ISCMService scmService: ISCMService,
		@IExplorerService explorerService: IExplorerService,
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
			reveal: resource => { explorerService.select(resource, 'force'); }, // ولو كان ممّا لا يُحدَّد وحدَه (‏explorer.autoRevealExclude)
			defer: run => mainWindow.setTimeout(run, 0),
			isPhone: () => contextKeyService.getContextKeyValue<boolean>(PHONE_CONTEXT) === true,
		}));
		const changed = CHANGED_CONTEXT.bindTo(contextKeyService);
		const update = () => changed.set(Object.fromEntries(Array.from(changedResources(scmService), r => [r.sourceUri.toString(), true])));
		const watched = this._register(new DisposableMap<ISCMRepository>());
		const watch = (repository: ISCMRepository) => { watched.set(repository, repository.provider.onDidChangeResources(update)); update(); };
		this._register(scmService.onDidAddRepository(watch));
		this._register(scmService.onDidRemoveRepository(repository => { watched.deleteAndDispose(repository); update(); }));
		for (const repository of scmService.repositories) {
			watch(repository);
		}
	}
}

registerWorkbenchContribution2(MihrabPhoneFiles.ID, MihrabPhoneFiles, WorkbenchPhase.AfterRestored);

/** صنفُ زرّ النقاط؛ تقرؤه ورقةُ الهاتف (‏mihrabPhone.css) ويطابق L0 بينهما. */
const ROW_MENU_CLASS = 'mihrab-row-menu';

/**
 * زرُّ النقاط في صفّ المستكشف [T401]: يفتح قائمةَ المنبع التي يفتحها الضغطُ المطوّل، بحدث ‏contextmenu على الزرّ نفسه
 * فتعرف القائمةُ صفَّه منه. وهو هدفُ إيماءاتٍ أقربُ من القائمة فتصله اللمسةُ قبلها، ويعلّمها معالَجةً (‏isHandledByList) فلا تفتح
 * القائمةُ الملفَّ؛ والسحبُ والضغطُ المطوّل يبلغانها كما يبلغانها من سائر الصفّ [T753] (و‏Gesture.ignoreTarget كان يُسقط كلَّ
 * إيماءةٍ بدأت عليه، فلا يمرّ السحبُ منه). ولا يُقرأ للقارئ: الصفُّ عنصرُ شجرة، وقائمتُه بالضغط المطوّل أو ‏Shift+F10.
 */
class PhoneRowMenu implements IExplorerFileContribution {
	private readonly button: HTMLElement;
	private readonly listeners: IDisposable[];

	constructor(container: HTMLElement) {
		this.button = append(container, $(`a.${ROW_MENU_CLASS}${ThemeIcon.asCSSSelector(Codicon.kebabVertical)}`));
		this.button.setAttribute('aria-hidden', 'true');
		this.listeners = [
			Gesture.addTarget(this.button),
			wirePhoneRowMenu<IListBrowserMouseEvent>({
				button: this.button,
				gestures: { start: GestureType.Start, move: GestureType.Change, tap: GestureType.Tap },
				handled: e => { e.isHandledByList = true; },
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

/** أوامرُ بنود الهاتف في قائمة الملفّ؛ ويقرأ ‏L0 وصلَها بالبنود. */
const MOVE_TO_ID = 'mihrab.phone.moveTo';
const VERSIONS_ID = 'mihrab.phone.previousVersions';
const OPEN_CHANGES_ID = 'mihrab.phone.openChanges';
/** أمرُ الفتح في المنبع (‏editorCommands.ts). */
const OPEN_ID = 'vscode.open';
/** أمرُ الحذف في المنبع (‏DELETE_FILE_ID في fileActions.contribution.ts): «حذف» على الهاتف هو هو باسمٍ آخر. */
const DELETE_FILE_ID = 'deleteFile';
/** أمرا رأس المجلّد في المنبع (‏explorerView.ts)، ويخفيهما المرقِّعُ منه على الهاتف [T1094]؛ ويطابقهما ‏L0 باللقطة. */
const REFRESH_ID = 'workbench.files.action.refreshFilesExplorer';
const COLLAPSE_ID = 'workbench.files.action.collapseExplorerFolders';
/** أمرُ «استعادة» في المنبع (‏localHistoryCommands.ts): يجد النسخةَ بمعرّفها (‏handle)؛ ويطابقه ‏L0 باللقطة. */
const RESTORE_ID = 'workbench.action.localHistory.restore';

const onPhone = ContextKeyExpr.equals(PHONE_CONTEXT, true);

/**
 * «نقل إلى...» [T401]: المجلّداتُ بلا ما يستبعده ‏files.exclude: يُطابَق صراحةً، فالمستكشفُ لا يضع ‏isExcluded إلّا لما عرضه،
 * ومجلّداتُ ما طُوي لم تُعرض. والنقلُ بتعديل المستكشف فيعيد التراجعُ المنقولَ، ولا يعيد ما استُبدل: يقول ذلك حوارُ المنبع.
 */
CommandsRegistry.registerCommand(MOVE_TO_ID, async (accessor: ServicesAccessor, resource?: URI) => {
	const explorer = accessor.get(IExplorerService);
	const quickInput = accessor.get(IQuickInputService);
	const labels = accessor.get(ILabelService);
	const dialogs = accessor.get(IDialogService);
	const files = accessor.get(IFileService);
	const notifications = accessor.get(INotificationService);
	const configuration = accessor.get(IConfigurationService);
	const source = resource && explorer.findClosest(resource);
	if (!source?.parent || source.isRoot) {
		return;
	}
	const name = source.name;
	const sortOrder = explorer.sortOrderConfiguration.sortOrder;
	const excludes = new Map<ExplorerItem, ParsedExpression>();
	const excluded = (child: ExplorerItem) => {
		const root = explorer.findClosestRoot(child.resource);
		if (!root) {
			return false;
		}
		let parsed = excludes.get(root);
		if (!parsed) {
			parsed = parse(configuration.getValue<IExpression>('files.exclude', { resource: root.resource }) ?? {});
			excludes.set(root, parsed);
		}
		return !!parsed(relativePath(root.resource, child.resource) ?? child.name, child.name);
	};
	await phoneMoveTo<ExplorerItem>({
		source,
		parent: source.parent,
		folders: () => listFolders(explorer.roots, async folder => (await folder.fetchChildren(sortOrder)).filter(child => child.isDirectory && !child.isExcluded && !excluded(child))),
		contains: (folder, item) => isEqualOrParent(item.resource, folder.resource),
		pick: async load => {
			const store = new DisposableStore();
			const picker = store.add(quickInput.createQuickPick<IQuickPickItem & { folder: ExplorerItem }>());
			picker.placeholder = `نقل «${messageName(name)}» إلى...`;
			picker.matchOnDescription = true;
			picker.busy = true;
			picker.show();
			const chosen = new Promise<ExplorerItem | undefined>(resolve => {
				store.add(picker.onDidAccept(() => resolve(picker.selectedItems.at(0)?.folder)));
				store.add(picker.onDidHide(() => resolve(undefined)));
			});
			try {
				const folders = await Promise.race([load, chosen.then(() => undefined)]);
				if (!folders?.length) {
					return undefined;
				}
				picker.items = folders.map(folder => ({
					label: `$(folder) ${folder.isRoot ? folder.name : basename(folder.resource)}`,
					description: folder.isRoot ? undefined : labels.getUriLabel(dirname(folder.resource), { relative: true }),
					folder,
				}));
				picker.busy = false;
				return await chosen;
			} finally {
				store.dispose();
			}
		},
		none: () => notifications.info(`لا مجلد آخر يمكن نقل «${messageName(name)}» إليه.`),
		exists: folder => files.exists(joinPath(folder.resource, name)),
		confirmReplace: async () => (await dialogs.confirm(getFileOverwriteConfirm(name))).confirmed,
		move: (folder, overwrite) => explorer.applyBulkEdit([new ResourceFileEdit(source.resource, joinPath(folder.resource, name), { overwrite })], {
			confirmBeforeUndo: configuration.getValue<IFilesConfiguration>().explorer.confirmUndo === UndoConfirmLevel.Verbose,
			undoLabel: `نقل ${messageName(name)}`,
			progressLabel: `نقل ${messageName(name)}`,
		}),
	});
});

/**
 * «النسخ السابقة...» [T401]: نسخُ الملفّ في السجلّ المحلّيّ، وتُفتح النسخةُ مقارنةً بالملفّ. و«استعادة» في إشعارٍ بعدها بأمر المنبع
 * (‏RESTORE_ID): يسأل قبل أن يكتب، ثمّ يفتح الملفّ.
 */
CommandsRegistry.registerCommand(VERSIONS_ID, async (accessor: ServicesAccessor, resource?: URI) => {
	const history = accessor.get(IWorkingCopyHistoryService);
	const quickInput = accessor.get(IQuickInputService);
	const notifications = accessor.get(INotificationService);
	const commands = accessor.get(ICommandService);
	if (!resource) {
		return;
	}
	const date = getLocalHistoryDateFormatter();
	await phonePreviousVersions<IWorkingCopyHistoryEntry>({
		entries: () => history.getEntries(resource, CancellationToken.None),
		none: () => notifications.info(`لا نسخ سابقة لـ«${messageName(basename(resource))}» بعد. تحفظ نسخة في كل مرة يحفظ فيها الملف.`),
		pick: async entries => (await quickInput.pick(entries.map(entry => ({
			label: date.format(entry.timestamp),
			description: SaveSourceRegistry.getSourceLabel(entry.source),
			entry,
		} satisfies IQuickPickItem & { entry: IWorkingCopyHistoryEntry })), { placeHolder: `النسخ السابقة لـ«${messageName(basename(resource))}»` }))?.entry,
		open: async entry => { await commands.executeCommand(API_OPEN_DIFF_EDITOR_COMMAND_ID, ...toDiffEditorArguments(entry, resource)); },
		// يبقى حتى يُغلق: إشعارُ المعلومات في المنبع يختفي بعد عشر ثوانٍ، وقراءةُ المقارنة على الهاتف أطول.
		offerRestore: entry => notifications.prompt(Severity.Info, `نسخة ${date.format(entry.timestamp)} مفتوحة للمقارنة.`, [{
			label: 'استعادة',
			run: () => commands.executeCommand(RESTORE_ID, { uri: resource, handle: entry.id } satisfies ITimelineCommandArgument),
		}], { sticky: true }),
	});
});

/** «عرض التغييرات» [T366]: كما تفتحها لوحةُ إدارة المصدر، أيًّا كان مزوّدُها. */
CommandsRegistry.registerCommand(OPEN_CHANGES_ID, async (accessor: ServicesAccessor, resource?: URI) => {
	for (const changed of changedResources(accessor.get(ISCMService))) {
		if (resource && isEqual(changed.sourceUri, resource)) {
			return changed.open(false);
		}
	}
});

// «فتح» و«عرض التغييرات» [T366]، ومكانُهما من ترتيب ‏PHONE_EXPLORER_MENU.
MenuRegistry.appendMenuItem(MenuId.ExplorerContext, {
	group: 'navigation',
	order: 1,
	command: { id: OPEN_ID, title: PHONE_FILE_MENU.open },
	when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), ResourceContextKey.HasResource),
});
MenuRegistry.appendMenuItem(MenuId.ExplorerContext, {
	group: 'navigation',
	order: 2,
	command: { id: OPEN_CHANGES_ID, title: PHONE_FILE_MENU.openChanges },
	when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), ContextKeyExpr.in(ResourceContextKey.Resource.key, CHANGED_CONTEXT.key)),
});

// بنودُ الهاتف في قائمة الملفّ [T401]. ترتيبُ المنبع في ‏7_modification: إعادةُ التسمية 10، والحذفُ 20.
MenuRegistry.appendMenuItem(MenuId.ExplorerContext, {
	group: '7_modification',
	order: 15,
	command: { id: MOVE_TO_ID, title: PHONE_FILE_MENU.moveTo },
	when: ContextKeyExpr.and(onPhone, ExplorerRootContext.toNegated(), ExplorerResourceWritableContext),
});
MenuRegistry.appendMenuItem(MenuId.ExplorerContext, {
	group: '7_modification',
	order: 18,
	command: { id: VERSIONS_ID, title: PHONE_FILE_MENU.versions },
	when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), ContextKeyExpr.has('config.workbench.localHistory.enabled')),
});
MenuRegistry.appendMenuItem(MenuId.ExplorerContext, {
	group: '7_modification',
	order: 20,
	command: { id: DELETE_FILE_ID, title: PHONE_FILE_MENU.deleteFile },
	when: ContextKeyExpr.and(onPhone, ExplorerRootContext.toNegated(), ExplorerFolderContext.toNegated(), ExplorerResourceMoveableToTrash.toNegated()),
});

// قائمةُ نقاط المستكشف [T1094]: ولا مجلّدَ مفتوحًا فلا يظهران، كما لا يظهر رأسُه في المنبع. والمنبعُ يعطّل التحديثَ والبحثُ في الشجرة مفتوح
// (‏ExplorerFindProviderActive)، ومفتاحُه في سياق اللوحة لا يبلغ قائمةَ عنوانها، فلا يُكتب هنا شرطٌ لا يعمل.
const explorerWithFolder = ContextKeyExpr.and(onPhone, ContextKeyExpr.equals('viewContainer', VIEWLET_ID), WorkbenchStateContext.notEqualsTo('empty'));
MenuRegistry.appendMenuItem(MenuId.ViewContainerTitle, {
	group: '0_mihrab',
	order: 10,
	command: { id: REFRESH_ID, title: PHONE_EXPLORER_TITLE_MENU.refresh },
	when: explorerWithFolder,
});
MenuRegistry.appendMenuItem(MenuId.ViewContainerTitle, {
	group: '0_mihrab',
	order: 20,
	command: { id: COLLAPSE_ID, title: PHONE_EXPLORER_TITLE_MENU.collapse },
	when: explorerWithFolder,
});
