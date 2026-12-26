/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — وضعُ الهاتف موصولًا بالمنضدة (الطبقة 3) [PHN-01 · T391].
 *
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py): فلا شيفرةَ منه في نسخة سطح المكتب.
 *  وافتراضاتُ الهاتف تُسجَّل عند استيراد الوحدة لا في المساهمة [T689]. وعلى متصفّح الحاسوب لا يسجّل افتراضًا (القياسُ عند الاستيراد: ليس هاتفًا) ولا مستمعًا، ومفتاحُ السياق ‏`false`. والقرارُ والافتراضاتُ في ‏mihrabPhone.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabPhone.css';
import { mainWindow } from '../../base/browser/window.js';
import { RunOnceScheduler } from '../../base/common/async.js';
import { FONT, getFontSize, updateDefaultSize } from '../../base/common/font.js';
import { Disposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { EditorZoom } from '../../editor/common/config/editorZoom.js';
import { IConfigurationService } from '../../platform/configuration/common/configuration.js';
import { Extensions, IConfigurationRegistry } from '../../platform/configuration/common/configurationRegistry.js';
import { IContextKey, IContextKeyService, RawContextKey } from '../../platform/contextkey/common/contextkey.js';
import { Registry } from '../../platform/registry/common/platform.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { EditorCloseContext } from '../common/editor.js';
import { EditorInput } from '../common/editor/editorInput.js';
import { IEditorService } from '../services/editor/common/editorService.js';
import { IWorkbenchLayoutService, Parts } from '../services/layout/browser/layoutService.js';
import { isLargeText, isPhone, LARGE_TEXT_CLASS, PHONE_CLASS, PHONE_CONTEXT, PHONE_ROWS_CLASS, PhoneDefaults, PhoneNotificationRow, TEXT_SCALE_VARIABLE, textScale, wirePhoneBack, wirePhonePanels } from './mihrabPhone.js';
import { phoneAtStartup } from './mihrabPhoneRows.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';
import { storedZoom, ZOOM_KEY, zoomScale } from './mihrabPinch.js';
import { BackRank } from './mihrabShell.js';
import { onDidChangeNotificationRowHeight, setNotificationRowHeight } from './parts/notifications/notificationsViewer.js';

/** حجمُ خطّ الواجهة في المنبع. لا يقرأ منه إلّا ما كتبه المستخدم، فلا ينفعه افتراضٌ في ‏PHONE_DEFAULTS. */
const TEXT_SIZE = 'workbench.experimental.fontSize', TEXT_SIZE_VARIABLE = '--vscode-workbench-font-size', TEXT_SIZE_DEFAULT = 13;

export const MihrabPhoneContext = new RawContextKey<boolean>(PHONE_CONTEXT, false, true);

// ‏افتراضاتُ الهاتف تُسجَّل عند الاستيراد، قبل أن تُنشأ خدمةُ الإعدادات والتخطيط [T689]. ولو سُجّلت في المساهمة لبلغ تغييرُها
// التخطيطَ قبل أن تُبنى شبكتُه، فأخفى شريطَ النشاط في شبكةٍ لم توجد («setViewVisible» في السجلّ).
const phoneDefaultsEntry = new PhoneDefaults(Registry.as<IConfigurationRegistry>(Extensions.Configuration));
phoneDefaultsEntry.set(isPhone(isMobile, mainWindow.screen));

export class MihrabPhoneMode extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneMode';

	private readonly context: IContextKey<boolean>;
	private readonly defaults: PhoneDefaults;
	private phone = false;
	private readonly relayout = this._register(new RunOnceScheduler(() => this.layoutService.layout(), 0));
	// زرُّ الإشعار 48 [T401]: الصفُّ يكبر معه على الهاتف (‏PhoneNotificationRow في mihrabPhone.ts). وما يعود إليه إن لم تضعه
	// الواجهةُ الحديثة قيمةُ المنبع مرقَّعًا بخطّ VSCodium (‏00-ui-custom-font: ‏FONT.sidebarSize42).
	private readonly notificationRow = this._register(new PhoneNotificationRow(setNotificationRowHeight, onDidChangeNotificationRowHeight, () => FONT.sidebarSize42));

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IContextKeyService contextKeyService: IContextKeyService,
		@IEditorService editorService: IEditorService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
		@IConfigurationService private readonly configurationService: IConfigurationService,
	) {
		super();
		const registry = Registry.as<IConfigurationRegistry>(Extensions.Configuration);
		this.context = MihrabPhoneContext.bindTo(contextKeyService);
		this.defaults = phoneDefaultsEntry;
		if (!isMobile) {
			return;
		}

		this._register(registry.onDidUpdateConfiguration(e => {
			if (e.defaultsOverrides) {
				this.defaults.keepLast();
			}
		}));
		// صفوفُ المستكشف ورؤوسُ اللوحات 44 [T401]: تُقرَّر عند الإقلاع ولا تُنزع (‏PHONE_ROW_HEIGHT في mihrabPhone.ts).
		layoutService.mainContainer.classList.toggle(PHONE_ROWS_CLASS, phoneAtStartup());
		this._register(configurationService.onDidChangeConfiguration(e => {
			if (e.affectsConfiguration(TEXT_SIZE)) {
				this.scaleText(); // ومن كتب حجمًا فهو كما كتبه
			}
		}));
		// ما كُبِّر بإصبعين [T407] يبقى بعد إعادة الفتح، على هذا الجهاز وحدَه. ومن أيّ بابٍ تغيّر: أوامرُ التكبير في المنبع كذلك.
		EditorZoom.setZoomLevel(storedZoom(mainWindow.localStorage.getItem(ZOOM_KEY)));
		// حجمُ النصّ قبل الافتراضات: بتغيّرها تعيد الأجزاءُ قراءةَ حجمها.
		const fonts = () => {
			this.scaleText();
			this.defaults.setFontScale(shell.fontScale, zoomScale(EditorZoom.getZoomLevel()));
		};
		fonts();
		this._register(shell.onDidChangeFontScale(fonts));
		const zoomed = this._register(new RunOnceScheduler(() => { mainWindow.localStorage.setItem(ZOOM_KEY, String(EditorZoom.getZoomLevel())); fonts(); }, 200));
		this._register(EditorZoom.onDidChangeZoomLevel(() => zoomed.schedule()));
		// الطيُّ والتدويرُ يغيّران النافذةَ مع الشاشة، فيبلغنا التغييرُ من التخطيط.
		this._register(layoutService.onDidLayoutMainContainer(() => this.set(isPhone(isMobile, mainWindow.screen))));
		this.set(isPhone(isMobile, mainWindow.screen));

		// شاشةٌ واحدةٌ في كلّ مرّة [T364]، بعد مستمع القياس (‏wirePhonePanels في mihrabPhone.ts).
		this._register(wirePhonePanels<Parts.SIDEBAR_PART | Parts.PANEL_PART, EditorInput>({
			layout: layoutService,
			editors: editorService,
			parts: { sidebar: Parts.SIDEBAR_PART, panel: Parts.PANEL_PART },
			userCloseContext: EditorCloseContext.UNKNOWN,
			isPhone: () => this.phone,
			isActive: editor => editorService.activeEditor?.matches(editor) === true,
			defer: run => mainWindow.setTimeout(run, 0),
		}));
		// وزرُّ الرجوع يغلق الشريطَ أو اللوحةَ فيعود المحرّر، بدل أن يخرج من التطبيق [T400].
		this._register(wirePhoneBack<Parts.SIDEBAR_PART | Parts.PANEL_PART>({
			layout: layoutService,
			back: shell.back,
			parts: { sidebar: Parts.SIDEBAR_PART, panel: Parts.PANEL_PART },
			ranks: { sidebar: BackRank.Sidebar, panel: BackRank.Panel },
			isPhone: () => this.phone,
		}));
		// ولا يُنزَع الوضعُ عند التخلّص: المنضدةُ تتخلّص من مساهماتها قبل إعادة التحميل والصفحةُ ما زالت ظاهرة، فيقفز شكلُها.
	}

	/** نصُّ الواجهة يتبع خطَّ النظام [T410]، على الهاتف وحدَه. */
	private scaleText(): void {
		const { mainContainer } = this.layoutService, scale = this.phone ? textScale(this.shell.fontScale) : 1;
		const size = getFontSize(this.configurationService, TEXT_SIZE, TEXT_SIZE_DEFAULT * scale), lost = FONT.defaultSize !== size;
		updateDefaultSize(size);
		mainContainer.style.setProperty(TEXT_SIZE_VARIABLE, `${size}px`);
		mainContainer.style.setProperty(TEXT_SCALE_VARIABLE, String(scale));
		mainContainer.classList.toggle(LARGE_TEXT_CLASS, this.phone && isLargeText(this.shell.fontScale));
		if (lost) {
			this.defaults.announce(); // المنبعُ يعيد الحجمَ إلى 13 بعدنا في الإقلاع (‏workbench.ts: updateFontSize)، والأجزاءُ قرأته
		}
	}

	private set(phone: boolean): void {
		// ‏من هاتفٍ إلى غيره (فتحُ جهازٍ يُطوى): الشبكةُ رُتّبت وأقلُّ عرض المحرّر صفر، فيُعاد ترتيبُها بعد نزع الصنف.
		const left = this.phone && !phone;
		this.phone = phone;
		this.layoutService.mainContainer.classList.toggle(PHONE_CLASS, phone);
		this.context.set(phone);
		this.scaleText();
		this.defaults.set(phone);
		this.notificationRow.set(phone);
		if (left) {
			// ‏واللوحةُ إن بقيت مكبَّرةً (والهاتفُ يفتحها كذلك) أخفت المحرّرَ على الشاشة الواسعة، فتعود إلى حجمها: قِيس المحرّرُ مخفيًّا على 720×840 والطرفيّةُ مكانَه.
			if (this.layoutService.isPanelMaximized()) {
				this.layoutService.toggleMaximizedPanel();
			}
			this.relayout.schedule();
		}
	}
}

registerWorkbenchContribution2(MihrabPhoneMode.ID, MihrabPhoneMode, WorkbenchPhase.BlockStartup);
