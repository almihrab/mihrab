/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — التنقّلُ السفليّ على الهاتف (الطبقة 3) [PHN-01 · T399 · T671].
 *
 *  شريطٌ واحدٌ في الأسفل: تنقّلٌ حين تقرأ، وصفُّ المفاتيح حين تكتب (‏mihrabKeyRow.ts). فيُحجز مكانُه ولوحةُ الشاشة مغلقة،
 *  ويُترك بصفرٍ حين تُفتح (‏mihrabPhoneBar.ts). وبالعرض عمودٌ عن اليمين بأيقوناتٍ بلا تسميات [T409]: الارتفاعُ أضيقُ من أن يُؤخذ منه. ويحلّ محلّ شريط النشاط، ويُخفيه افتراضٌ في ‏PHONE_DEFAULTS.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py). والوجهاتُ ومنطقُها في ‏mihrabNav.ts.
 *  والخامسةُ «المزيد» تفتح من هنا لوحًا سفليًّا ببنود ‏moreItems [T671، T681]: قائمةٌ بخدمة القوائم، فتأخذ لوحَها ورجوعَها (‏mihrabMenuSheet.ts).
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabPhoneNav.css';
import { $, addDisposableListener, append, clearNode, EventType } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { IAction, Separator, SubmenuAction, toAction } from '../../base/common/actions.js';
import { mnemonicMenuLabel } from '../../base/common/labels.js';
import { Disposable, DisposableStore } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { IMenuService, MenuId, SubmenuItemAction } from '../../platform/actions/common/actions.js';
import { CommandsRegistry, ICommandService } from '../../platform/commands/common/commands.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { IContextMenuService } from '../../platform/contextview/browser/contextView.js';
import { IWorkspaceContextService, WorkbenchState } from '../../platform/workspace/common/workspace.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { ViewContainerLocation } from '../common/views.js';
import { IAuthenticationService, INTERNAL_AUTH_PROVIDER_PREFIX } from '../services/authentication/common/authentication.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { IPaneCompositePartService } from '../services/panecomposite/browser/panecomposite.js';
import { ACCOUNT_COMMAND, ALL_MENUS, INavItem, INavState, MORE_COMMAND, moreItems, moreRows, NAV_HEIGHT, NAV_SIDE_WIDTH, navAction, navActive, navItems, phoneAccounts } from './mihrabNav.js';
import { IPhoneMenuDelegate, MENU_ICON_CLASS } from './mihrabMenuSheet.js';
import { isSideBySide, PHONE_CLASS } from './mihrabPhone.js';
import { reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { IMihrabStatusService } from './mihrabPhoneStatus.js';

const OWNER = 'mihrabPhoneNav';
/** لوحٌ فوق الشريط لا عليه: لو غطّى زرَّه لوقعت اللمسةُ الثانية على بندٍ فشغّلته [T682]. والورقةُ ‏mihrabMenuSheet.css. */
const ABOVE_NAV_CLASS = 'mihrab-menu-above-nav';

const SVG = 'http://www.w3.org/2000/svg';

/** قوسُ محراب، كما في النموذج المرئيّ (‏tracker/maps/android-phone-ui.html). بعناصرَ لا بنصّ: المنضدةُ تمنع ‏innerHTML. وهو في شاشة البداية كذلك [T404]. */
export function arch(): SVGElement {
	const make = (tag: string, attrs: Record<string, string>) => {
		const e = mainWindow.document.createElementNS(SVG, tag);
		for (const [k, v] of Object.entries(attrs)) {
			e.setAttribute(k, v);
		}
		return e;
	};
	const svg = make('svg', { viewBox: '0 0 100 128', fill: 'none', stroke: 'currentColor', 'stroke-linecap': 'round', 'aria-hidden': 'true' });
	svg.append(
		make('path', { d: 'M22 116 L22 58 A56 56 0 0 1 50 8 A56 56 0 0 1 78 58 L78 116', 'stroke-width': '8' }),
		make('path', { d: 'M36 116 L36 74 A28 28 0 0 1 50 50 A28 28 0 0 1 64 74 L64 116', 'stroke-width': '5', opacity: '.55' }),
		make('rect', { class: 'lamp', x: '46.5', y: '82', width: '7', height: '30', rx: '3.5' }),
	);
	return svg;
}

export class MihrabPhoneNav extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneNav';

	private readonly element = $('nav.mihrab-phone-nav', { 'aria-label': 'التنقّل' });
	private readonly buttons = this._register(new DisposableStore());
	private items: readonly INavItem[] = [];
	private shown = false;
	/** عمودٌ عن اليمين، لا شريطٌ في الأسفل. */
	private side = false;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IPaneCompositePartService private readonly paneCompositeService: IPaneCompositePartService,
		@ICommandService private readonly commandService: ICommandService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
		@IContextMenuService private readonly contextMenuService: IContextMenuService,
		@IContextKeyService private readonly contextKeyService: IContextKeyService,
		@IMenuService private readonly menuService: IMenuService,
		@IAuthenticationService private readonly authenticationService: IAuthenticationService,
		@IMihrabStatusService private readonly status: IMihrabStatusService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		// لمسةُ الشريط لا تأخذ المؤشّرَ من المحرّر، فلا تُفتح لوحةُ الشاشة ولا تُغلق بلا طلب.
		for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) {
			this._register(addDisposableListener(this.element, type, e => e.preventDefault()));
		}
		this._register(CommandsRegistry.registerCommand(MORE_COMMAND, () => this.more()));
		this._register(CommandsRegistry.registerCommand(ACCOUNT_COMMAND, () => this.account()));
		this.draw();
		const update = () => this.update();
		this._register(shell.onDidChangeKeyboard(update));
		this._register(shell.onDidConnect(() => { this.draw(); update(); }));
		this._register(layoutService.onDidChangePartVisibility(update));
		this._register(status.onDidChange(update));
		// يُضاف صنفُ الهاتف ويُزال عند القياس، في مستمعِ ‏MihrabPhoneMode. وهو في طور ‏BlockStartup، أسبقَ من هذا، فيُسجَّل قبله
		// ويُغيِّر الصنفَ قبل أن يُقرأ هنا في الحدث نفسه.
		this._register(layoutService.onDidLayoutMainContainer(update));
		this._register(paneCompositeService.onDidPaneCompositeOpen(update));
		this._register(paneCompositeService.onDidPaneCompositeClose(update));
		update();
	}

	private state(): INavState {
		const sidebar = this.layoutService.isVisible(Parts.SIDEBAR_PART)
			? this.paneCompositeService.getActivePaneComposite(ViewContainerLocation.Sidebar)?.getId()
			: undefined;
		return { sidebar, panel: this.layoutService.isVisible(Parts.PANEL_PART) };
	}

	private update(): void {
		const shown = !this.shell.keyboard && this.layoutService.mainContainer.classList.contains(PHONE_CLASS);
		const box = this.layoutService.mainContainer.getBoundingClientRect();
		// يُنشأ التنقّلُ قبل أن توضع المنضدةُ في الصفحة، ومقاسُها صفر: فمن فتح والهاتفُ بالعرض حُجز له من الأسفل، ولا يُصحَّح إلّا بعد الترميم (قيس: 5 إلى 8 ثوانٍ والمحرّرُ تحت العمود).
		const { width, height } = box.width ? box : { width: mainWindow.innerWidth, height: mainWindow.innerHeight }, side = isSideBySide(width, height);
		if (shown !== this.shown || side !== this.side) {
			this.shown = shown;
			this.side = side;
			this.element.classList.toggle('side', side);
			if (shown) {
				append(this.layoutService.mainContainer, this.element);
			} else {
				this.element.remove();
			}
			reservePhoneBar(this.layoutService, OWNER, shown ? side ? NAV_SIDE_WIDTH : NAV_HEIGHT : 0, side ? 'right' : 'bottom');
		}
		if (shown) {
			const more = this.element.querySelector<HTMLElement>('button[aria-haspopup]');
			more?.classList.toggle('unread', this.status.unread);
			more?.setAttribute('aria-label', this.status.unread ? 'المزيد، وفيه إشعارات جديدة' : 'المزيد');
			const active = navActive(this.items, this.state());
			for (const button of this.element.querySelectorAll<HTMLElement>('button[data-id]')) {
				const on = button.dataset.id === active;
				button.classList.toggle('on', on);
				if (on) {
					button.setAttribute('aria-current', 'page');
				} else {
					button.removeAttribute('aria-current');
				}
			}
		}
	}

	private draw(): void {
		this.items = navItems(this.shell.app);
		this.buttons.clear();
		clearNode(this.element);
		for (const item of this.items) {
			const button = append(this.element, $('button', { type: 'button', 'data-id': item.id, 'aria-label': item.label, tabIndex: -1 }));
			button.classList.toggle('cmd', item.icon === 'arch');
			const icon = append(button, $('span.icon'));
			if (item.icon === 'arch') {
				icon.append(arch());
			} else {
				append(icon, $(`span.codicon.codicon-${item.icon}`));
			}
			append(button, $('span.label')).textContent = item.label;
			if (item.command === MORE_COMMAND) {
				button.setAttribute('aria-haspopup', 'menu');
				button.setAttribute('aria-expanded', 'false');
			}
			this.buttons.add(addDisposableListener(button, EventType.CLICK, () => this.run(item)));
		}
	}

	/** لوحُ «المزيد» [T671، T681]. لمسةٌ ثانية على زرّه تقع على الستار فتغلقه، والأمرُ يُشغَّل بعد أن يعود المؤشّرُ إلى المحرّر. */
	private more(): void {
		const folder = this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY;
		const app = this.shell.app;
		const items = moreItems(app, folder, id => !!CommandsRegistry.getCommand(id), this.status.replaced ? this.status.notifications : undefined);
		this.sheet(moreRows<IAction>(items, ({ command, label, icon }) => {
			const cssClass = `${MENU_ICON_CLASS} codicon codicon-${icon}`;
			return command === ALL_MENUS
				? new SubmenuAction(command, label, this.menubar(), cssClass)
				: toAction({ id: command, label, class: cssClass, run: () => this.commandService.executeCommand(command) });
		}, () => new Separator()));
	}

	/** «الحساب» [T681]: الحساباتُ وما يُفعل بها، ثمّ ما يضعه المنبعُ والإضافاتُ في قائمة الحسابات (تسجيلُ الدخول، والمزامنة). */
	private async account(): Promise<void> {
		const auth = this.authenticationService;
		const accounts = await phoneAccounts(auth.getProviderIds(), INTERNAL_AUTH_PROVIDER_PREFIX, id => auth.getProvider(id).label, id => auth.getAccounts(id));
		const rows: IAction[] = accounts.map(({ provider: providerId, providerLabel, label: accountLabel }) => new SubmenuAction(`mihrab.phone.account.${providerId}.${accountLabel}`, `${accountLabel} (${providerLabel})`, [
			toAction({ id: 'mihrab.phone.account.extensions', label: 'الإضافات الموثوقة', run: () => this.commandService.executeCommand('_manageTrustedExtensionsForAccount', { providerId, accountLabel }) }),
			toAction({ id: 'mihrab.phone.account.signOut', label: 'تسجيل الخروج', run: () => this.commandService.executeCommand('_signOutOfAccount', { providerId, accountLabel }) }),
		]));
		const others = this.actions(MenuId.AccountsContext);
		const all = rows.length && others.length ? [...rows, new Separator(), ...others] : [...rows, ...others];
		this.sheet(all.length ? all : [toAction({ id: 'mihrab.phone.account.none', label: 'لا حساب بعد. يظهر هنا حين تطلب إضافة تسجيل الدخول.', enabled: false, run: () => { } })], 'الحساب');
	}

	private actions(menu: MenuId): readonly IAction[] {
		return this.menuService.getMenuActions(menu, this.contextKeyService, { renderShortTitle: true }).flatMap(([, actions], n) => n > 0 ? [new Separator(), ...actions] : actions);
	}

	/** قوائمُ المنضدة الكبرى. اسمُها المعرَّب في ‏mnemonicTitle: المنبعُ يكتب ‏title.value بالإنجليزيّة، وشريطُ القوائم يقرأ الأوّلَ (‏menubarControl.ts). */
	private menubar(): readonly IAction[] {
		return this.actions(MenuId.MenubarMainMenu).map(action => {
			const title = action instanceof SubmenuItemAction ? action.item.title : undefined;
			return action instanceof SubmenuItemAction && typeof title === 'object' && title.mnemonicTitle
				? new SubmenuAction(action.id, mnemonicMenuLabel(title.mnemonicTitle, true), action.actions)
				: action;
		});
	}

	private sheet(rows: readonly IAction[], phoneTitle?: string): void {
		const button = this.element.querySelector<HTMLElement>('button[aria-haspopup]') ?? this.element;
		button.setAttribute('aria-expanded', 'true');
		const menu: IPhoneMenuDelegate = {
			phoneTitle,
			getAnchor: () => button,
			getActions: () => rows,
			getMenuClassName: () => ABOVE_NAV_CLASS,
			onHide: () => button.setAttribute('aria-expanded', 'false'),
		};
		this.contextMenuService.showContextMenu(menu);
	}

	private run(item: INavItem): void {
		this.shell.tap();
		const action = navAction(item, this.state());
		if (action === 'closeSidebar') {
			this.layoutService.setPartHidden(true, Parts.SIDEBAR_PART);
		} else if (action === 'closePanel') {
			this.layoutService.setPartHidden(true, Parts.PANEL_PART);
		} else {
			this.commandService.executeCommand(item.command);
		}
	}
}

registerWorkbenchContribution2(MihrabPhoneNav.ID, MihrabPhoneNav, WorkbenchPhase.BlockRestore);
