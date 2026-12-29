/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — رأسُ الهاتف: اسمُ الملفّ وعددُ أخطائه والتراجعُ والإعادةُ والنقاط (الطبقة 3) [PHN-01 · T623].
 *
 *  صفٌّ واحدٌ بارتفاع 48 مكانَ شريط العنوان ورأس المحرّر (كانا 83)، ويخفيهما ما في ‏PHONE_DEFAULTS من افتراضات، فمن أظهر شيئًا منهما بقي له.
 *  يُحجز مكانُه من أعلى المنضدة (‏mihrabPhoneBar.ts)، ويُترك حين تظهر شاشةٌ لها عنوانُها. والمنطقُ في ‏mihrabHead.ts.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py).
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabPhoneHead.css';
import { $, addDisposableListener, append, clearNode, EventType } from '../../base/browser/dom.js';
import { IAction, Separator, SubmenuAction, toAction } from '../../base/common/actions.js';
import { RunOnceScheduler } from '../../base/common/async.js';
import { Disposable, DisposableStore, MutableDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { ICodeEditor, isCodeEditor, isDiffEditor } from '../../editor/browser/editorBrowser.js';
import { EditorOption } from '../../editor/common/config/editorOptions.js';
import { getIconClasses } from '../../editor/common/services/getIconClasses.js';
import { ILanguageService } from '../../editor/common/languages/language.js';
import { IModelService } from '../../editor/common/services/model.js';
import { ICommandService } from '../../platform/commands/common/commands.js';
import { IContextMenuService } from '../../platform/contextview/browser/contextView.js';
import { ILabelService } from '../../platform/label/common/label.js';
import { IMarkerService, MarkerSeverity } from '../../platform/markers/common/markers.js';
import { IWorkspaceContextService, WorkbenchState } from '../../platform/workspace/common/workspace.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { EditorResourceAccessor, SideBySideEditor } from '../common/editor.js';
import { IEditorGroupsService } from '../services/editor/common/editorGroupsService.js';
import { IEditorService } from '../services/editor/common/editorService.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { errorsLabel, errorsText, headButtons, HeadButton, HEAD_HEIGHT, headMenu, headShown, splitName } from './mihrabHead.js';
import { IPhoneMenuDelegate, MENU_ICON_CLASS } from './mihrabMenuSheet.js';
import { isSideBySide, PHONE_CLASS } from './mihrabPhone.js';
import { reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { IMihrabStatusService } from './mihrabPhoneStatus.js';
import { isProjectsRoot } from './mihrabStart.js';
import { mainWindow } from '../../base/browser/window.js';

const OWNER = 'mihrabPhoneHead';

export class MihrabPhoneHead extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneHead';

	private readonly element = $('header.mihrab-phone-head', { 'aria-label': 'رأس المحرر' });
	private readonly buttons = this._register(new DisposableStore());
	private readonly model = this._register(new MutableDisposable());
	private readonly soon = this._register(new RunOnceScheduler(() => this.update(), 0));
	private drawn = '';
	private shown = false;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IEditorService private readonly editorService: IEditorService,
		@IEditorGroupsService private readonly groupsService: IEditorGroupsService,
		@ICommandService private readonly commandService: ICommandService,
		@IContextMenuService private readonly contextMenuService: IContextMenuService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
		@ILabelService private readonly labelService: ILabelService,
		@IMarkerService private readonly markerService: IMarkerService,
		@IModelService private readonly modelService: IModelService,
		@ILanguageService private readonly languageService: ILanguageService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IMihrabStatusService private readonly status: IMihrabStatusService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// لمسةُ الرأس لا تأخذ المؤشّرَ من المحرّر: من يتراجع وهو يكتب تبقى لوحةُ مفاتيحه.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
		const place = () => this.place(), soon = () => this.soon.schedule();
		this._register(shell.onDidChangeKeyboard(place));
		this._register(layoutService.onDidChangePartVisibility(place));
		this._register(layoutService.onDidLayoutMainContainer(place)); // بعد ‏MihrabPhoneMode، كما في mihrabPhoneNav.ts
		this._register(editorService.onDidActiveEditorChange(() => { this.follow(); this.update(); }));
		this._register(groupsService.onDidChangeActiveGroup(() => { this.follow(); this.update(); }));
		this._register(markerService.onMarkerChanged(soon));
		this._register(status.onDidChange(soon));
		this._register(shell.onDidConnect(soon)); // ليعرف مجلّدَ المشاريع [T404]
		this._register(contextService.onDidChangeWorkbenchState(soon));
		this._register(contextService.onDidChangeWorkspaceName(soon));
		place();
		// لا مجموعةَ نشطةً قبل أن تجهز المجموعات، فقراءتُها هنا خطأٌ في سجلّ كلّ إقلاع [T968].
		groupsService.whenReady.then(() => {
			if (!this._store.isDisposed) {
				this.follow();
				this.update();
			}
		});
	}

	private get code(): ICodeEditor | undefined {
		const control = this.editorService.activeTextEditorControl;
		return isCodeEditor(control) ? control : isDiffEditor(control) ? control.getModifiedEditor() : undefined;
	}

	/** الاسمُ والحفظُ من المجموعة، والتراجعُ والإعادةُ ممّا في الملفّ. */
	private follow(): void {
		const store = this.model.value = new DisposableStore(), editor = this.code;
		store.add(this.groupsService.activeGroup.onDidModelChange(() => this.soon.schedule()));
		if (editor) {
			store.add(editor.onDidChangeModelContent(() => this.soon.schedule()));
			store.add(editor.onDidChangeModel(() => this.soon.schedule()));
		}
	}

	private place(): void {
		const { mainContainer } = this.layoutService, box = mainContainer.getBoundingClientRect();
		const shown = headShown({
			phone: mainContainer.classList.contains(PHONE_CLASS),
			sidebar: this.layoutService.isVisible(Parts.SIDEBAR_PART),
			editor: this.layoutService.isVisible(Parts.EDITOR_PART, mainWindow),
			typingWide: this.shell.keyboard && isSideBySide(box.width, box.height),
		});
		if (shown !== this.shown) {
			this.shown = shown;
			if (shown) {
				mainContainer.prepend(this.element); // أوّلَ ما يقرؤه قارئُ الشاشة
			} else {
				this.element.remove();
			}
			reservePhoneBar(this.layoutService, OWNER, shown ? HEAD_HEIGHT : 0, 'top');
		}
		this.update();
	}

	private update(): void {
		if (!this.shown) {
			return;
		}
		const editor = this.editorService.activeEditor, code = this.code, model = code?.getModel();
		const resource = EditorResourceAccessor.getOriginalUri(editor, { supportSideBySide: SideBySideEditor.PRIMARY });
		const { folders } = this.contextService.getWorkspace();
		const folder = this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY && !(folders.length === 1 && isProjectsRoot(this.shell.app, folders[0].uri.path));
		const name = editor?.getName() ?? (folder ? this.labelService.getWorkspaceLabel(this.contextService.getWorkspace()) : 'محراب');
		const dirty = !!editor?.isDirty() && !editor.isSaving();
		const errors = model ? this.markerService.read({ resource: model.uri, severities: MarkerSeverity.Error }).length : 0;
		const editable = !!model && !code!.getOption(EditorOption.readOnly);
		const width = this.element.clientWidth || mainWindow.innerWidth;
		const shown = headButtons(width, editable, errors), can = { undo: !!model?.canUndo(), redo: !!model?.canRedo() };
		const { alert, restricted } = this.status;
		this.element.classList.toggle('busy', this.status.busy); // خارجَ ما يُعاد رسمُه: يتغيّر كثيرًا
		const icons = resource ? getIconClasses(this.modelService, this.languageService, resource) : [];
		const drawn = JSON.stringify([name, resource?.toString(), dirty, errors, shown, can, icons, folder, alert, restricted, !!model]); // الملفُّ يُعلَن قبل أن يُحمَّل نصُّه
		if (drawn === this.drawn) {
			return;
		}
		this.drawn = drawn;
		this.buttons.clear();
		clearNode(this.element);
		const label = editor ? `الملفات المفتوحة، ${name}${dirty ? '، غير محفوظ' : ''}` : folder ? `الملفات، ${name}` : name;
		const file = this.button('name', restricted ? `${label}، الوضع المقيد` : label, () => this.commandService.executeCommand(editor ? 'workbench.action.showAllEditors' : folder ? 'workbench.view.explorer' : 'mihrab.phone.more'));
		if (icons.length) {
			file.classList.add('show-file-icons');
			append(file, $('span.file')).classList.add(...icons);
		}
		const [start, end] = splitName(name), bdi = append(file, $('bdi'));
		append(bdi, $('span.start')).textContent = start;
		append(bdi, $('span.end')).textContent = end;
		if (dirty) {
			append(file, $('span.dirty'));
		}
		if (restricted) {
			append(file, $('span.codicon.codicon-shield'));
		}
		const run: Record<HeadButton, [string, string | undefined, () => unknown]> = {
			errors: [errorsLabel(errors), undefined, () => this.commandService.executeCommand('workbench.actions.view.problems')],
			// من النموذج لا بالأمر: الأمرُ يضع المؤشّرَ في المحرّر فتنفتح لوحةُ المفاتيح لمن يقرأ.
			undo: ['تراجع', 'discard', () => this.code?.getModel()?.undo()],
			redo: ['إعادة', 'redo', () => this.code?.getModel()?.redo()],
			more: [alert ? 'المزيد من الإجراءات، وفي الحالة تنبيه' : 'المزيد من الإجراءات', 'ellipsis', () => this.more(!!model, editable && !shown.includes('redo'))],
		};
		for (const id of shown) {
			const [title, icon, action] = run[id], button = this.button(id, title, action);
			if (icon) {
				append(button, $(`span.codicon.codicon-${icon}`));
			} else {
				append(button, $('span.count')).textContent = errorsText(errors);
			}
			if ((id === 'undo' || id === 'redo') && !can[id]) {
				button.setAttribute('aria-disabled', 'true');
			}
		}
		const more = this.element.querySelector<HTMLElement>('.more'); // eslint-disable-line no-restricted-syntax
		more?.setAttribute('aria-haspopup', 'menu');
		more?.classList.toggle('alert', alert);
	}

	private button(id: string, label: string, run: () => unknown): HTMLElement {
		const button = append(this.element, $(`button.${id}`, { type: 'button', 'aria-label': label, tabIndex: -1 }));
		this.buttons.add(addDisposableListener(button, EventType.CLICK, () => {
			if (button.getAttribute('aria-disabled') !== 'true') {
				this.shell.tap();
				run();
			}
		}));
		return button;
	}

	/** لوحُ النقاط: ما كان في رأس المحرّر، ظاهرِه وقائمتِه، وما يلزم من يكتب والتنقّلُ السفليّ غائب. */
	private more(text: boolean, redoHidden: boolean): void {
		const editor = this.editorService.activeEditor, group = this.groupsService.activeGroup, store = new DisposableStore();
		const { primary, secondary } = group.createEditorActions(store).actions;
		const resource = EditorResourceAccessor.getOriginalUri(editor, { supportSideBySide: SideBySideEditor.PRIMARY });
		const rows = this.status.page(), first = this.status.alert;
		const state = rows.length ? [new SubmenuAction('mihrab.phone.status', 'الحالة', rows, first ? `${MENU_ICON_CLASS} mihrab-status-alert` : undefined)] : [];
		const groups = headMenu<IAction>({
			first: [
				...(first ? state : []),
				...(this.status.restricted ? [toAction({ id: 'mihrab.phone.trust', label: 'إدارة الوضع المقيد...', run: () => this.commandService.executeCommand('workbench.trust.manage') })] : []),
			],
			open: !!editor,
			text,
			redoHidden: redoHidden && !!this.code?.getModel()?.canRedo(),
			icons: primary.filter(action => action.id !== 'workbench.action.closeActiveEditor' && !(action instanceof Separator)),
			page: [...(secondary.length ? [new SubmenuAction('mihrab.phone.editorMenu', 'إجراءات المحرر', secondary)] : []), ...(first ? [] : state)],
		}, item => toAction({ id: item.command, label: item.label, run: () => item.id === 'redo' ? this.code?.getModel()?.redo() : this.commandService.executeCommand(item.command) }));
		const menu: IPhoneMenuDelegate = {
			phoneTitle: resource ? this.labelService.getUriLabel(resource, { relative: true }) : editor?.getName(),
			getAnchor: () => this.element,
			getActions: () => Separator.join(...groups.map(rows => [...rows])),
			getActionsContext: () => ({ groupId: group.id }),
			onHide: () => store.dispose(),
		};
		this.contextMenuService.showContextMenu(menu);
	}
}

registerWorkbenchContribution2(MihrabPhoneHead.ID, MihrabPhoneHead, WorkbenchPhase.BlockRestore);
