/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — التنقّلُ السفليّ على الهاتف (الطبقة 3) [PHN-01 · T399 · T671].
 *
 *  شريطٌ واحدٌ في الأسفل: تنقّلٌ حين تقرأ، وصفُّ المفاتيح حين تكتب (‏mihrabKeyRow.ts). فيُحجز مكانُه ولوحةُ الشاشة مغلقة،
 *  ويُترك بصفرٍ حين تُفتح (‏mihrabPhoneBar.ts). وبالعرض عمودٌ عن اليمين بأيقوناتٍ بلا تسميات [T409]: الارتفاعُ أضيقُ من أن يُؤخذ منه. ويحلّ محلّ شريط النشاط، ويُخفيه افتراضٌ في ‏PHONE_DEFAULTS.
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py). والوجهاتُ ومنطقُها في ‏mihrabNav.ts.
 *  والخامسةُ «المزيد» تفتح من هنا اختيارًا سريعًا ببنود ‏moreItems [T671].
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabPhoneNav.css';
import { $, addDisposableListener, append, clearNode, EventType } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { Disposable, DisposableStore } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { CommandsRegistry, ICommandService } from '../../platform/commands/common/commands.js';
import { IQuickInputService } from '../../platform/quickinput/common/quickInput.js';
import { IWorkspaceContextService, WorkbenchState } from '../../platform/workspace/common/workspace.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { ViewContainerLocation } from '../common/views.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { IPaneCompositePartService } from '../services/panecomposite/browser/panecomposite.js';
import { IMorePick, INavItem, INavState, MORE_COMMAND, MORE_PLACEHOLDER, moreItems, morePicks, NAV_HEIGHT, NAV_SIDE_WIDTH, navAction, navActive, navItems } from './mihrabNav.js';
import { isSideBySide, PHONE_CLASS } from './mihrabPhone.js';
import { reservePhoneBar } from './mihrabPhoneBar.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';

const OWNER = 'mihrabPhoneNav';

const SVG = 'http://www.w3.org/2000/svg';

/** قوسُ محراب، كما في النموذج المرئيّ (‏tracker/maps/android-phone-ui.html). بعناصرَ لا بنصّ: المنضدةُ تمنع ‏innerHTML. */
function arch(): SVGElement {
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
		@IQuickInputService private readonly quickInputService: IQuickInputService,
		@IWorkspaceContextService private readonly contextService: IWorkspaceContextService,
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
		this.draw();
		const update = () => this.update();
		this._register(shell.onDidChangeKeyboard(update));
		this._register(shell.onDidConnect(() => { this.draw(); update(); }));
		this._register(layoutService.onDidChangePartVisibility(update));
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
			this.buttons.add(addDisposableListener(button, EventType.CLICK, () => this.run(item)));
		}
	}

	/** قائمةُ «المزيد» [T671]: اختيارٌ سريعٌ في موضع لوحة الأوامر، ويُغلقه زرُّ الرجوع في التطبيق كما يُغلق كلَّ إدخالٍ سريع (‏BackRank.QuickInput). */
	private async more(): Promise<void> {
		const folder = this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY;
		const app = this.shell.app;
		const items = moreItems(app, folder, id => !!CommandsRegistry.getCommand(id));
		const picked = await this.quickInputService.pick<IMorePick>([...morePicks(items)], { placeHolder: MORE_PLACEHOLDER });
		if (picked?.id) {
			await this.commandService.executeCommand(picked.id);
		}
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
