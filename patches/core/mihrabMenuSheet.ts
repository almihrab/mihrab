/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — القوائمُ لوحًا سفليًّا على الهاتف (الطبقة 3) [PHN-01 · T366].
 *
 *  اللوحُ لِما يمرّ بـ‏IContextMenuService من قوائم السياق والمنسدلات. ولا يمرّ بها الإصلاحُ السريع (‏ActionWidget) ولا شريطُ القوائم
 *  ولا منتقي الخيارات (‏SelectBox)، فتبقى كما هي.
 *  يرث هذا الصنفُ خدمةَ المنبع ويعدّل الطلبَ على الهاتف وحدَه قبل أن يمرّره إليها: القائمةُ وتركيزُها وقارئُ الشاشة وإغلاقُها من
 *  المنبع كما هي، والموضعُ من ‏mihrabMenuSheet.css، والفرعيّةُ صفحةٌ في اللوح نفسه (‏PhoneMenuPages في mihrabPhone.ts).
 *  وقائمةُ المستكشف وحدَها تُختصر (‏phoneExplorerMenu)، وفوقها اسمُ ملفّها. وغيرُها يأخذ رأسًا إن أعطى ‏phoneTitle.
 *  ولا تُغلقه لوحةُ المفاتيح حين تُفتح أو تُغلق: ‏contextview.ts يستثني الهاتفَ من إغلاق القائمة بتغيّر القياس [T394].
 *  يُسجَّل في ‏workbench.web.main.ts مكانَ خدمة المنبع (‏build/patch_phone_mode.py)، فلا يبلغ نسخةَ سطح المكتب.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabMenuSheet.css';
import { IContextMenuDelegate } from '../../base/browser/contextmenu.js';
import { $, addDisposableListener, append, EventType } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { ActionRunner, IAction, Separator, SubmenuAction, toAction } from '../../base/common/actions.js';
import { DisposableStore } from '../../base/common/lifecycle.js';
import { basename } from '../../base/common/resources.js';
import { URI } from '../../base/common/uri.js';
import { IMenuService, MenuId } from '../../platform/actions/common/actions.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { ContextMenuMenuDelegate, ContextMenuService } from '../../platform/contextview/browser/contextMenuService.js';
import { IContextMenuMenuDelegate, IContextViewService } from '../../platform/contextview/browser/contextView.js';
import { IKeybindingService } from '../../platform/keybinding/common/keybinding.js';
import { INotificationService } from '../../platform/notification/common/notification.js';
import { ITelemetryService } from '../../platform/telemetry/common/telemetry.js';
import { menuPeek, PHONE_CONTEXT, PHONE_EXPLORER_MENU, phoneExplorerMenu, PhoneMenuPages } from './mihrabPhone.js';
import { sheetAfterDrag } from './mihrabSheet.js';

/** صنفُ القائمة حين تكون لوحًا، وصنفا بندَي الانتقال: إلى الفرعيّة ومنها. */
const SHEET_CLASS = 'mihrab-menu-sheet';
const LINK_CLASS = 'mihrab-menu-link';
const BACK_CLASS = 'mihrab-menu-back';
/** بندٌ بأيقونة: صنفُه هذا وبعده صنفا ‏codicon. لِما نفتحه نحن وحدَه: المنبعُ يضع أيقوناتٍ على بنودٍ ولا يرسمها في القوائم. */
export const MENU_ICON_CLASS = 'mihrab-menu-icon';
/** بندٌ يُقرأ ولا يُلمس: لونُه للقراءة، لا لونُ زرٍّ معطَّل. */
export const MENU_READ_CLASS = 'mihrab-menu-read';

/** أقصى اللوح من ارتفاع الشاشة، وارتفاعُ مقبضه، ورأسِه حين يكون له اسم. والورقةُ تقرأ أقصى القائمة من المتغيّر. */
const SHEET_MAX = 0.75;
const GRIP_HEIGHT = 20;
const TITLE_HEIGHT = 28;
const MENU_HEIGHT = '--mihrab-menu-height';

let open: PhoneMenuPages<IAction> | undefined;

/** قائمةٌ نفتحها نحن ولها اسمٌ فوق بنودها (‏mihrabPhoneNav.ts). */
export interface IPhoneMenuDelegate extends IContextMenuDelegate {
	readonly phoneTitle?: string;
}

/** زرُّ الرجوع في الجهاز وقائمةٌ مفتوحة (‏mihrabPhoneShell.ts): ⇒ هل عاد اللوحُ إلى الصفحة السابقة. وإلّا فالقائمةُ تُغلق. */
export function phoneMenuBack(): boolean {
	return !!open?.back();
}

/**
 * رأسُ لوحٍ يُسحب إلى أسفل فيُغلق (وللوحة الأوامر: ‏mihrabQuickSheet.ts). المستمعاتُ على الرأس نفسه فتزول بزواله. ولمسُه لا يأخذ
 * التركيزَ ممّا في اللوح، وإلّا أغلقه المنبع.
 */
export function dragToClose(head: HTMLElement, close: () => void): void {
	let start: number | undefined;
	addDisposableListener(head, EventType.MOUSE_DOWN, e => e.preventDefault());
	addDisposableListener(head, EventType.POINTER_DOWN, e => { start = e.clientY; head.setPointerCapture(e.pointerId); });
	addDisposableListener(head, 'pointercancel', () => { start = undefined; });
	addDisposableListener(head, EventType.POINTER_UP, e => {
		const from = start;
		start = undefined;
		if (from !== undefined && sheetAfterDrag('half', e.clientY - from) === 'closed') {
			close();
		}
	});
}

export class MihrabContextMenuService extends ContextMenuService {

	constructor(
		@ITelemetryService telemetryService: ITelemetryService,
		@INotificationService notificationService: INotificationService,
		@IContextViewService private readonly views: IContextViewService,
		@IKeybindingService keybindingService: IKeybindingService,
		@IMenuService private readonly menus: IMenuService,
		@IContextKeyService private readonly keys: IContextKeyService,
	) {
		super(telemetryService, notificationService, views, keybindingService, menus, keys);
	}

	override showContextMenu(delegate: IPhoneMenuDelegate | IContextMenuMenuDelegate): void {
		if (!this.keys.getContextKeyValue(PHONE_CONTEXT)) {
			super.showContextMenu(delegate);
			return;
		}
		const menu = ContextMenuMenuDelegate.transform(delegate, this.menus, this.keys);
		const all = menu.getActions();
		if (!all.length) {
			return;
		}
		const explorer = 'menuId' in delegate && delegate.menuId === MenuId.ExplorerContext;
		const actions = explorer ? phoneExplorerMenu<IAction>(all, {
			separator: () => new Separator(),
			isSeparator: item => item instanceof Separator,
			more: items => new SubmenuAction('mihrab.phone.menuMore', PHONE_EXPLORER_MENU.more, items),
		}) : all;
		const title = explorer ? this.title(menu, delegate.menuActionOptions?.arg) : 'phoneTitle' in delegate ? delegate.phoneTitle : undefined;
		const store = new DisposableStore();
		const actionRunner = menu.actionRunner ?? store.add(new ActionRunner());
		const pages = new PhoneMenuPages<IAction>({
			children: item => item instanceof SubmenuAction ? item.actions : undefined,
			link: (item, run) => toAction({ id: item.id, label: item.label, enabled: item.enabled, class: item.class?.startsWith(MENU_ICON_CLASS) ? `${LINK_CLASS} ${item.class}` : LINK_CLASS, run }),
			back: (parent, run) => [toAction({ id: 'mihrab.phone.menuBack', label: `رجوع من «${parent.label.replace(/\.{3}$/, '')}»`, class: BACK_CLASS, run }), new Separator()],
			hide: () => this.views.hideContextView(false),
			show: rows => {
				open = pages;
				const max = Math.floor(mainWindow.innerHeight * SHEET_MAX) - GRIP_HEIGHT - (title ? TITLE_HEIGHT : 0);
				this.views.getContextViewElement().style.setProperty(MENU_HEIGHT, `${menuPeek(rows.map(row => row instanceof Separator), max) ?? max}px`);
				super.showContextMenu({
					...menu,
					// البنودُ جُمعت من قبل، ولو بقي المعرّفُ أضافها المنبعُ مرّةً ثانية.
					menuId: undefined,
					getActions: () => [...rows],
					actionRunner,
					// الموضعُ من الورقة. وبلا ‏shadow DOM (قائمةُ المحرّر) وإلّا لم تبلغه، وبلا حركة إغلاقٍ تُبقي الصفحةَ السابقة تحت التالية.
					getAnchor: () => ({ x: 0, y: 0 }),
					domForShadowRoot: undefined,
					useWindowContainerForShadowRoot: undefined,
					closeAnimation: undefined,
					getMenuClassName: () => `${menu.getMenuClassName?.() ?? ''} ${SHEET_CLASS}`.trim(),
					onHide: didCancel => {
						if (!pages.moving) {
							open = undefined;
							store.dispose();
							menu.onHide?.(didCancel);
						}
					},
				});
				// المنبعُ لا يضع صنفَ البند على سطره، فيُضاف هنا بترتيبه: لا يحذف المنبعُ من القائمة الأولى إلّا فواصلَ زائدة، والفاصلُ ليس ‏action-menu-item.
				const items = this.views.getContextViewElement().getElementsByClassName('action-menu-item');
				rows.filter(row => !(row instanceof Separator)).forEach((row, i) => {
					const item = items.item(i);
					const [kind] = row.class?.split(' ') ?? [];
					if (kind === LINK_CLASS || kind === BACK_CLASS || kind === MENU_READ_CLASS) {
						item?.classList.add(kind);
					}
					if (kind === LINK_CLASS) {
						item?.setAttribute('aria-haspopup', 'menu');
					}
					const icon = row.class?.match(/mihrab-menu-icon .*/)?.[0];
					if (icon) {
						item?.prepend($('span', { class: icon, 'aria-hidden': 'true' }));
					}
				});
				this.head(title);
			},
		});
		// يُسجَّل قبل أن تُعرض القائمة، فيسبق مستمعَ المنبع الذي يُخفيها حين يبدأ البند.
		store.add(actionRunner.onWillRun(e => pages.willRun(e.action)));
		pages.show(actions);
	}

	/** اسمُ ما فُتحت له القائمة: اللوحُ يغطّي صفَّه، وفي القائمة «حذف». */
	private title(menu: IContextMenuDelegate, resource: unknown): string | undefined {
		const selected = menu.getActionsContext?.();
		if (Array.isArray(selected) && selected.length > 1) {
			return `المحدد: ${selected.length}`;
		}
		return URI.isUri(resource) ? basename(resource) : undefined;
	}

	/** رأسُ اللوح: مقبضٌ يُسحب إلى أسفل فيُغلق، والاسمُ إن كان. ويُحذف مع الصفحة كما يحذفها المنبع. */
	private head(title: string | undefined): void {
		const view = this.views.getContextViewElement();
		const panel = view.querySelector('.monaco-scrollable-element');
		if (!panel) {
			return;
		}
		const head = $('.mihrab-menu-head', undefined, $('.grip', { 'aria-hidden': 'true' }));
		if (title) {
			// ‏bdi: اسمٌ لاتينيٌّ يُقرأ من اليسار ويبقى مع البنود في جهتها.
			append(append(head, $('.title', { 'aria-hidden': 'true' })), $('bdi')).textContent = title;
			view.querySelector('[role="menu"]')?.setAttribute('aria-label', title);
		}
		panel.prepend(head);
		dragToClose(head, () => this.views.hideContextView(true));
	}
}
