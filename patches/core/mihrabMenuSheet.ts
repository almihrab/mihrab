/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — القوائمُ لوحًا سفليًّا على الهاتف (الطبقة 3) [PHN-01 · T366].
 *
 *  لِما يمرّ بـ‏IContextMenuService من قوائم السياق والمنسدلات. ولا يمرّ بها الإصلاحُ السريع (‏ActionWidget) ولا شريطُ القوائم ولا
 *  منتقي الخيارات (‏SelectBox)، فتبقى كما هي. يرث هذا الصنفُ خدمةَ المنبع ويعدّل الطلبَ على الهاتف وحدَه قبل أن يمرّره إليها: القائمةُ وتركيزُها وقارئُ الشاشة وإغلاقُها من المنبع كما هي، والموضعُ من ‏mihrabMenuSheet.css، والفرعيّةُ
 *  صفحةٌ في اللوح نفسه (‏PhoneMenuPages في mihrabPhone.ts).
 *  يُسجَّل في ‏workbench.web.main.ts مكانَ خدمة المنبع (‏build/patch_phone_mode.py)، فلا يبلغ نسخةَ سطح المكتب.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabMenuSheet.css';
import { IContextMenuDelegate } from '../../base/browser/contextmenu.js';
import { ActionRunner, IAction, Separator, SubmenuAction, toAction } from '../../base/common/actions.js';
import { DisposableStore } from '../../base/common/lifecycle.js';
import { IMenuService } from '../../platform/actions/common/actions.js';
import { IContextKeyService } from '../../platform/contextkey/common/contextkey.js';
import { ContextMenuMenuDelegate, ContextMenuService } from '../../platform/contextview/browser/contextMenuService.js';
import { IContextMenuMenuDelegate, IContextViewService } from '../../platform/contextview/browser/contextView.js';
import { IKeybindingService } from '../../platform/keybinding/common/keybinding.js';
import { INotificationService } from '../../platform/notification/common/notification.js';
import { ITelemetryService } from '../../platform/telemetry/common/telemetry.js';
import { PHONE_CONTEXT, PhoneMenuPages } from './mihrabPhone.js';

/** صنفُ القائمة حين تكون لوحًا، وصنفا بندَي الانتقال: إلى الفرعيّة ومنها. */
const SHEET_CLASS = 'mihrab-menu-sheet';
const LINK_CLASS = 'mihrab-menu-link';
const BACK_CLASS = 'mihrab-menu-back';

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

	override showContextMenu(delegate: IContextMenuDelegate | IContextMenuMenuDelegate): void {
		if (!this.keys.getContextKeyValue(PHONE_CONTEXT)) {
			super.showContextMenu(delegate);
			return;
		}
		const menu = ContextMenuMenuDelegate.transform(delegate, this.menus, this.keys);
		const actions = menu.getActions();
		if (!actions.length) {
			return;
		}
		const store = new DisposableStore();
		const actionRunner = menu.actionRunner ?? store.add(new ActionRunner());
		const pages = new PhoneMenuPages<IAction>({
			children: item => item instanceof SubmenuAction ? item.actions : undefined,
			link: (item, run) => toAction({ id: item.id, label: item.label, enabled: item.enabled, class: LINK_CLASS, run }),
			back: (parent, run) => [toAction({ id: 'mihrab.phone.menuBack', label: `رجوع من «${parent.label}»`, class: BACK_CLASS, run }), new Separator()],
			show: rows => {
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
							store.dispose();
							menu.onHide?.(didCancel);
						}
					},
				});
				// المنبعُ لا يضع صنفَ البند على سطره، فيُضاف هنا بترتيبه: لا يحذف المنبعُ من القائمة الأولى إلّا فواصلَ زائدة، والفاصلُ ليس ‏action-menu-item.
				const items = this.views.getContextViewElement().getElementsByClassName('action-menu-item');
				rows.filter(row => !(row instanceof Separator)).forEach((row, i) => {
					if (row.class === LINK_CLASS || row.class === BACK_CLASS) {
						items.item(i)?.classList.add(row.class);
					}
					if (row.class === LINK_CLASS) {
						items.item(i)?.setAttribute('aria-haspopup', 'menu');
					}
				});
			},
		});
		// يُسجَّل قبل أن تُعرض القائمة، فيسبق مستمعَ المنبع الذي يُخفيها حين يبدأ البند.
		store.add(actionRunner.onWillRun(e => pages.willRun(e.action)));
		pages.show(actions);
	}
}
