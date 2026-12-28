/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — ما كان في شريط الحالة، يُقرأ منه وهو مخفيّ (الطبقة 3) [PHN-01 · T623].
 *
 *  الشريطُ مخفيٌّ على الهاتف (‏PHONE_DEFAULTS) وبنودُه باقيةٌ في الصفحة، يحدّثها المنبعُ والإضافات. فتُقرأ من عناصرها ولا تُحفظ نسخةٌ
 *  ثانية، ولمسُ البند في الصفحة لمسٌ لعنصره. والرأسُ (‏mihrabPhoneHead.ts) و«المزيد» (‏mihrabPhoneNav.ts) يسألان من هنا.
 *  يستورده ‏mihrabPhoneHead.ts وmihrabPhoneNav.ts، وهما في نسخة المتصفّح وحدَها، فلا يبلغ سطحَ المكتب. والمنطقُ في ‏mihrabStatus.ts.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../base/browser/window.js';
import { IAction, Separator, toAction } from '../../base/common/actions.js';
import { RunOnceScheduler } from '../../base/common/async.js';
import { Emitter, Event } from '../../base/common/event.js';
import { Disposable, toDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { InstantiationType, registerSingleton } from '../../platform/instantiation/common/extensions.js';
import { createDecorator } from '../../platform/instantiation/common/instantiation.js';
import { INotificationService } from '../../platform/notification/common/notification.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { NotificationService } from '../services/notification/common/notificationService.js';
import { MENU_READ_CLASS } from './mihrabMenuSheet.js';
import { IStatusItem, NOTIFICATIONS_ENTRY, notificationsLabel, statusEnabled, statusGroups, statusItems, statusLabel, TRUST_ENTRY } from './mihrabStatus.js';

export const IMihrabStatusService = createDecorator<IMihrabStatusService>('mihrabStatusService');

export interface IMihrabStatusService {
	readonly _serviceBrand: undefined;
	readonly onDidChange: Event<void>;
	/** الشريطُ مخفيّ: من أظهره بنفسه يراه، فلا يُكرَّر له. */
	readonly replaced: boolean;
	/** عملٌ جارٍ. */
	readonly busy: boolean;
	/** خطأٌ أو تحذيرٌ أو انقطاع. */
	readonly alert: boolean;
	/** المجلّدُ مقيّدٌ وأُغلق شريطُ تنبيهه. */
	readonly restricted: boolean;
	/** إشعارٌ لم يُقرأ، أو جارٍ. */
	readonly unread: boolean;
	/** بنودُ صفحة «الحالة»، أو لا شيء. */
	page(): readonly IAction[];
	/** اسمُ بند الإشعارات في «المزيد»، بعددها. */
	readonly notifications: string;
}

export class MihrabStatusService extends Disposable implements IMihrabStatusService {

	declare readonly _serviceBrand: undefined;

	private readonly _onDidChange = this._register(new Emitter<void>());
	readonly onDidChange = this._onDidChange.event;

	private readonly soon = this._register(new RunOnceScheduler(() => this.read(), 50));
	/** لا يُؤجَّل ما جُدول: تغيّرٌ متواصلٌ لا يؤخّر القراءة. */
	private readonly later = () => { if (!this.soon.isScheduled()) { this.soon.schedule(); } };
	private observed: HTMLElement | undefined;
	private items: readonly IStatusItem[] = [];
	private drawn = '';

	replaced = false;
	restricted = false;
	unread = false;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@INotificationService private readonly notificationService: INotificationService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		this._register(layoutService.onDidChangePartVisibility(this.later));
		this._register(layoutService.onDidLayoutMainContainer(this.later)); // الشريطُ يُنشأ بعد هذه الخدمة
		this.read();
	}

	get busy(): boolean { return this.replaced && this.items.some(i => i.busy); }
	get alert(): boolean { return this.replaced && this.items.some(i => i.alert); }

	page(): readonly IAction[] {
		return this.replaced ? Separator.join(...statusGroups(this.items).map((group, g) => group.map((item, i) => toAction({
			id: `mihrab.phone.status.${item.id}.${g}.${i}`,
			label: statusLabel(item),
			enabled: statusEnabled(item),
			class: statusEnabled(item) ? undefined : MENU_READ_CLASS,
			run: item.tap,
		})))) : [];
	}

	get notifications(): string {
		return notificationsLabel(this.notificationService instanceof NotificationService ? this.notificationService.model.notifications.length : 0);
	}

	private get bar(): HTMLElement | undefined {
		return this.layoutService.getContainer(mainWindow, Parts.STATUSBAR_PART);
	}

	private observe(): void {
		const bar = this.bar;
		if (bar && bar !== this.observed) {
			this.observed = bar;
			const observer = new mainWindow.MutationObserver(this.later);
			observer.observe(bar, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'aria-label', 'style'] });
			this._register(toDisposable(() => observer.disconnect()));
		}
	}

	private read(): void {
		this.observe();
		const items = statusItems(this.bar?.querySelectorAll<HTMLElement>('.statusbar-item') ?? []); // eslint-disable-line no-restricted-syntax
		this.items = items; // ولو لم يتغيّر نصٌّ: قد يُبدل المنبعُ العنصرَ نفسَه
		const replaced = !this.layoutService.isVisible(Parts.STATUSBAR_PART, mainWindow);
		const restricted = replaced && items.some(i => i.id === TRUST_ENTRY) && !this.layoutService.isVisible(Parts.BANNER_PART, mainWindow);
		const unread = replaced && !!this.bar?.querySelector(`[id="${NOTIFICATIONS_ENTRY}"] :is(.codicon-bell-dot, .codicon-bell-slash-dot)`); // eslint-disable-line no-restricted-syntax
		const drawn = JSON.stringify([items, replaced, restricted, unread]);
		if (drawn !== this.drawn) {
			this.drawn = drawn;
			this.replaced = replaced;
			this.restricted = restricted;
			this.unread = unread;
			this._onDidChange.fire();
		}
	}
}

registerSingleton(IMihrabStatusService, MihrabStatusService, InstantiationType.Delayed);
