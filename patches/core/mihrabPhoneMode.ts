/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — وضعُ الهاتف موصولًا بالمنضدة (الطبقة 3) [PHN-01 · T391].
 *
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py): فلا شيفرةَ منه في نسخة سطح المكتب.
 *  وعلى متصفّح الحاسوب لا يسجّل افتراضًا ولا مستمعًا، ومفتاحُ السياق ‏`false`. والقرارُ والافتراضاتُ في ‏mihrabPhone.ts.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../base/browser/window.js';
import { Disposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { Extensions, IConfigurationRegistry } from '../../platform/configuration/common/configurationRegistry.js';
import { IContextKey, IContextKeyService, RawContextKey } from '../../platform/contextkey/common/contextkey.js';
import { Registry } from '../../platform/registry/common/platform.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { isPhone, PHONE_CLASS, PHONE_CONTEXT, PhoneDefaults } from './mihrabPhone.js';

export const MihrabPhoneContext = new RawContextKey<boolean>(PHONE_CONTEXT, false, true);

export class MihrabPhoneMode extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneMode';

	private readonly context: IContextKey<boolean>;
	private readonly defaults: PhoneDefaults;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IContextKeyService contextKeyService: IContextKeyService,
	) {
		super();
		const registry = Registry.as<IConfigurationRegistry>(Extensions.Configuration);
		this.context = MihrabPhoneContext.bindTo(contextKeyService);
		this.defaults = new PhoneDefaults(registry);
		if (!isMobile) {
			return;
		}

		this._register(registry.onDidUpdateConfiguration(e => {
			if (e.defaultsOverrides) {
				this.defaults.keepLast();
			}
		}));
		// الطيُّ والتدويرُ يغيّران النافذةَ مع الشاشة، فيبلغنا التغييرُ من التخطيط.
		this._register(layoutService.onDidLayoutMainContainer(() => this.set(isPhone(isMobile, mainWindow.screen))));
		this.set(isPhone(isMobile, mainWindow.screen));
		// ولا يُنزَع الوضعُ عند التخلّص: المنضدةُ تتخلّص من مساهماتها قبل إعادة التحميل والصفحةُ ما زالت ظاهرة، فيقفز شكلُها.
	}

	private set(phone: boolean): void {
		this.layoutService.mainContainer.classList.toggle(PHONE_CLASS, phone);
		this.context.set(phone);
		this.defaults.set(phone);
	}
}

registerWorkbenchContribution2(MihrabPhoneMode.ID, MihrabPhoneMode, WorkbenchPhase.BlockStartup);
