/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — وضعُ الهاتف: متى يعمل، وما يفترضه (الطبقة 3) [PHN-01 · T391].
 *
 *  منطقٌ خالصٌ بلا استيراد، فيُشغَّل ويُقاس وحدَه (‏tests/apply/phone_mode.test.mjs).
 *  ووصلُه بالمنضدة في ‏mihrabPhoneMode.ts.
 *--------------------------------------------------------------------------------------------*/

/** الصنفُ على حاوية المنضدة: كلُّ قاعدةِ CSS للهاتف تبدأ به، فلا تبلغ الحاسوب. */
export const PHONE_CLASS = 'mihrab-phone';

/** مفتاحُ السياق: للشروط ‏`when` في القوائم والأوامر والاختصارات. */
export const PHONE_CONTEXT = 'mihrabPhone';

/** حدُّ أقصر ضلعٍ في شاشة الهاتف، بوحدة CSS: ما دونه هاتف. والرقمُ من المنبع (‏layoutPolicy.ts: PHONE_MAX_WIDTH)، وهو هناك لعرض النافذة. */
export const PHONE_MAX_SHORT_SIDE = 640;

/** ما تعرضه صفحةُ الإعدادات مصدرًا لهذه الافتراضات: يقرؤه المستخدم، فهو بالعربيّة لا اسمَ المفتاح. */
export const PHONE_SOURCE = 'وضع الهاتف';

/**
 * صفُّ الإشعار على الهاتف [T401][T734]: الإشعارُ ذو الزرّ صفّان، أي 100: سطرُ الرسالة 22 والزرُّ 48 (هدفُ اللمس في المواصفة)
 * و10 فوقهما وبينهما وتحتهما (‏mihrabPhone.css). والمنبعُ 42 فيه زرٌّ بارتفاع 24 قيس على «تراجع»، والصفُّ ثابتٌ في القائمة
 * الافتراضيّة فلا يكبر الزرُّ إلّا معه (‏setNotificationRowHeight). ولا يقلّ عن 48: زرُّ الإغلاق في إشعارٍ بصفٍّ واحد.
 */
export const PHONE_NOTIFICATION_ROW_HEIGHT = 50;

/** افتراضاتُ الهاتف. افتراضاتٌ لا إعدادات: ما يكتبه المستخدمُ يغلبها، ولا تُزامَن إلى الحاسوب. */
export const PHONE_DEFAULTS: Readonly<Record<string, unknown>> = {
	// قرارُ التصميم: 13 لا 15، ليتّسع السطرُ لحروفٍ أكثر على الشاشة الضيّقة.
	'editor.fontSize': 13,
	// والطرفيّةُ 11 لا بحجم المحرّر [T1188]: على Galaxy A06 ولوحةُ المفاتيح مفتوحة 43 حرفًا في 9 أسطر، وكانت 36 في 8 عند 13. والتشكيلُ واضحٌ ولا يزيد قصُّه.
	'terminal.integrated.fontSize': 11,
	// شاشةُ المحرّر [T362]، قِيست في كروم بمحاكاة هاتفٍ بعرض 412: السطرُ يلتفّ وبقيّتُه مُزاحة، وملفٌّ واحدٌ في الأعلى
	// بلا شريط ألسنة، وعمودُ الأرقام 37 بدل 89 من عرض المحرّر 338 (بلا هامش الرموز ولا الطيّ)، ولا خريطةَ مصغّرة.
	// ولا يضيق أكثر بافتراض: editor.lineNumbersMinChars وeditor.lineDecorationsWidth خياران بلا schema في المنبع،
	// فلا يُطبَّق افتراضُهما (قِيس على بناء الطلب، والحارسُ في lint_checks/patches/core/mihrabPhone_ts.py).
	'editor.wordWrap': 'on',
	'editor.wrappingIndent': 'indent',
	'workbench.editor.showTabs': 'none',
	'editor.glyphMargin': false,
	'editor.folding': false,
	'editor.minimap.enabled': false,
	// زرُّ التشغيل [T365] فوق ركن المحرّر: آخرُ سطرٍ يُسحب إلى ما فوقه، وسطرُ المؤشّر لا ينزل تحته لمن يكتب.
	'editor.padding.bottom': 80,
	'editor.cursorSurroundingLines': 3,
	// وأزرارُ التخطيط الأربعة في شريط العنوان لا مكانَ لها على الهاتف.
	// وشريطُ الحالة بدلَه «الحالة» في لوح النقاط، والإشعاراتُ في «المزيد» (‏mihrabPhoneStatus.ts) [T623]. وشريطُ النشاط يحلّ محلَّه التنقّلُ السفليّ [T399].
	'workbench.layoutControl.enabled': false,
	'workbench.statusBar.visible': false,
	// ورأسُ الهاتف (‏mihrabPhoneHead.ts) يحلّ محلّ شريط العنوان ورأس المحرّر [T623]. والمنبعُ يخفي شريطَ العنوان حين لا يبقى فيه شيء:
	// لا مركزُ الأوامر، ولا القائمة، ولا أفعالُ المحرّر (تنتقل إليه مع ‏showTabs ‏none إن بقي مكانُها الافتراضيّ).
	'window.commandCenter': false,
	'window.menuBarVisibility': 'hidden',
	'workbench.editor.editorActionsLocation': 'hidden',
	// وسطرُ المسار 22 تحته يكرّر الاسم: المسارُ في لوح النقاط، والرموزُ بندٌ فيه.
	'breadcrumbs.enabled': false,
	// شاشةُ التغييرات [T367]: الوصفُ والزرُّ في شريط الإيداع (‏mihrabCommitBar.ts)، وأزرارُ الصفّ ظاهرةٌ بلا تحويم، وفتحُ الملفّ من فرقه.
	// والوصفُ لا يُكتب في ملفّ، والمزامنةُ من القائمة لا تسأل: الزرُّ يقول ما يفعل. والفرقُ تُطوى فيه الأسطرُ البعيدةُ عن التغيير.
	'scm.showActionButton': false,
	'scm.alwaysShowActions': true,
	'git.showInlineOpenFileAction': false,
	'git.enableSmartCommit': true,
	'git.useEditorAsCommitInput': false,
	'git.confirmSync': false,
	'git.openAfterClone': 'always',
	'diffEditor.hideUnchangedRegions.enabled': true,
	// شاشةٌ واحدةٌ في كلّ مرّة [T364]: الإعداداتُ والاختصاراتُ في المحرّر لا في نافذةٍ عائمة، والعائمةُ قِيست تغطّي
	// الشاشةَ كلَّها (412×785). وصفحةُ الإضافة نثبّتها في المحرّر مع أنّ افتراضَ إعدادها false، لأنّه تجريبيٌّ قد تقلبه التجارب.
	// واللوحةُ تُفتح مكبَّرةً فتأخذ مكانَ المحرّر (338×689)، وبلا الإعداد 242 تحت محرّرٍ بـ437.
	'workbench.editor.useModal': 'off',
	'extensions.allowOpenInModalEditor': false,
	'workbench.panel.opensMaximized': 'always',
	// إدارةُ الملفّات [T401]: أزرارُ رأس القسم (ملف جديد، مجلد جديد) لا تظهر في المنبع إلّا بالتحويم، ولا تحويمَ على الهاتف،
	// فعرضُها 0 أغلبَ الوقت (قِيس على 412×785). والإفلاتُ في المستكشف يُعطَّل: الضغطُ المطوّل يبدأ سحبًا في كروم أندرويد
	// فيُنقل ملفٌّ بلا قصد، والنقلُ من القائمة.
	'workbench.view.alwaysShowHeaderActions': true,
	'explorer.enableDragAndDrop': false,
	// وإزاحةُ المستوى 12 لا 8 [T752]: الصفُّ 44 لا 22، فخطوطُ الأدلّة بـ8 تتقارب ولا يُعرف ما تحت كلّ مجلّد. وبـ16 يُقصّ الاسمُ
	// في المستوى الخامس على 360 بالخطّ الكبير قبل أن يُقرأ.
	'workbench.tree.indent': 12,
	// أحجامُ المنبع كما هي، ليكبّرها خطُّ النظام (‏phoneDefaults) [T410]: ومعها ترتفع صفوفُ الشريط الجانبيّ واللوحة.
	'workbench.sideBar.experimental.fontSize': 13,
	'workbench.bottomPane.experimental.fontSize': 13,
	'workbench.tabs.experimental.fontSize': 13,
	'workbench.statusBar.experimental.fontSize': 12,
	// وشاشةُ البداية (‏mihrabPhoneStart.ts) مكانَ صفحة الترحيب وجولتها [T404].
	'workbench.startupEditor': 'none',
	// والمحرّرُ الفارغ يعرض تحت شعاره اختصاراتِ لوحة مفاتيح الحاسوب، ولا لوحةَ مفاتيح للهاتف [T404].
	'workbench.tips.enabled': false,
	// التنقّلُ السفليّ (‏mihrabPhoneNav.ts) يحلّ محلّ شريط النشاط [T399]، وما لا وجهةَ له فيه في لوحة الأوامر.
	'workbench.activityBar.location': 'hidden',
};

/** أضيقُ منضدةٍ تتّسع للتنقّل عن يمينها وللشيفرة والناتج متجاورين. وأصغرُ الهواتف بالعرض 592. */
const SIDE_BY_SIDE_WIDTH = 560;

/**
 * الهاتفُ بالعرض [T409]؟ يُقاس مكانُ المنضدة لا وضعُ الجهاز: بالطول ولوحةُ المفاتيح مفتوحةٌ أو الشاشةُ مقسومةٌ يزيد العرضُ على
 * الارتفاع أيضًا، ولا مكانَ فيه لاثنين.
 */
export function isSideBySide(width: number, height: number): boolean {
	return width > height && width >= SIDE_BY_SIDE_WIDTH;
}

/** حدّا ما يُتبَع من خطّ النظام: فوق 1.3 لا يبقى للسطر ما يُقرأ، ودون 0.85 لا يُقرأ الحرف. */
const FONT_SCALE_MIN = 0.85, FONT_SCALE_MAX = 1.3;

/** أصغرُ خطٍّ للطرفيّة، مهما صغّر النظامُ والإصبعان معًا [T1188]: دونه لا يُقرأ الحرف. والمحرّرُ يصغّره المنبعُ بعدنا، فلا يبلغه هذا الحدّ. */
const FONT_MIN = 8;

/** نصُّ الواجهة كلِّها بهذه النسبة [T410]، متغيّرَ CSS على حاوية المنضدة: تضرب فيه أوراقُنا أحجامَها. */
export const TEXT_SCALE_VARIABLE = '--mihrab-text-scale';

/** من كبّر فوق الحدّ يحتاج أيقونةً أوضحَ من كلمةٍ مقصوصة: تختفي أسماءُ التنقّل، وتبقى لقارئ الشاشة. */
export const LARGE_TEXT_CLASS = 'mihrab-large-text';

export function textScale(fontScale: number): number {
	return Math.min(FONT_SCALE_MAX, Math.max(FONT_SCALE_MIN, fontScale));
}

export function isLargeText(fontScale: number): boolean {
	return fontScale > FONT_SCALE_MAX;
}

/**
 * افتراضاتُ الهاتف والخطُّ بنسبة خطّ النظام [T394]: من كبّره في إعدادات هاتفه كبّره في كلّ تطبيق. وما كُبِّر بإصبعين [T407]
 * يكبّره المنبعُ في المحرّر وحدَه، فخطُّ الطرفيّة هنا.
 */
export function phoneDefaults(fontScale: number, pinched = 1): Record<string, unknown> {
	const scale = textScale(fontScale);
	return Object.fromEntries(Object.entries(PHONE_DEFAULTS).map(([key, value]) =>
		[key, key.endsWith('.fontSize') ? Math.max(FONT_MIN, Math.round(Number(value) * scale * (key.startsWith('terminal.') ? pinched : 1))) : value]));
}

/**
 * هاتفٌ هو؟ جهازٌ محمول (‏`isMobile`: «Mobi» في ترويسة المتصفّح) أقصرُ ضلعٍ في **شاشته** دون الحدّ.
 *
 * الشاشةُ لا النافذة: عرضُ الهاتف مُدارًا نحو 914 وهو هاتفٌ ما زال، والنافذةُ تقصر حين تُفتح لوحةُ المفاتيح
 * أو تُقسم الشاشة. فلو قيست النافذةُ لحُسب الجهازُ اللوحيّ هاتفًا حين تُفتح لوحةُ مفاتيحه.
 * وأقصرُ ضلعٍ في الشاشة لا يغيّره التدوير، ويغيّره طيُّ الجهاز.
 * ونافذةُ الحاسوب الضيّقة ليست هاتفًا مهما ضاقت.
 */
export function isPhone(mobile: boolean, screen: { readonly width: number; readonly height: number }): boolean {
	const shortSide = Math.min(screen.width, screen.height);
	return mobile && shortSide > 0 && shortSide < PHONE_MAX_SHORT_SIDE;
}

export interface IPhoneDefaults {
	readonly overrides: Record<string, unknown>;
	readonly source: string;
}

/** ما يُستعمل من سجلّ الإعدادات في المنبع (‏IConfigurationRegistry). */
export interface IDefaultsRegistry {
	getRegisteredDefaultConfigurations(): readonly object[];
	deltaConfiguration(delta: { removedDefaults?: IPhoneDefaults[]; addedDefaults?: IPhoneDefaults[] }): void;
}

/**
 * يبقي افتراضاتِ الهاتف آخرَ ما في السجلّ ما دام الوضعُ يعمل.
 *
 * السجلُّ يعطي القيمةَ لآخر مسجِّل، وإضافةُ ‏mihrab-shell تسجّل ‏`editor.fontSize: 15` بعد الإقلاع: فمن سجّل مرّةً
 * واحدةً غُلب. ويُنادى ‏`keepLast` بعد كلّ تسجيل. والنقلُ بنداءٍ واحد (‏deltaConfiguration): نداءان يُطلقان حدثين،
 * وأوّلُهما يجدنا خارج السجلّ فيعيد التسجيل، وتدور الحلقة.
 */
export class PhoneDefaults {

	private entry: IPhoneDefaults = { overrides: phoneDefaults(1), source: PHONE_SOURCE };
	private readonly registry: IDefaultsRegistry;
	private active = false;

	// بلا «خاصّيّة معامل»: ‏node --experimental-strip-types لا يقرؤها، والاختبارُ يشغّل هذا الملفَّ كما هو.
	constructor(registry: IDefaultsRegistry) {
		this.registry = registry;
	}

	set(active: boolean): void {
		if (active === this.active) {
			return;
		}
		this.active = active;
		this.registry.deltaConfiguration(active ? { addedDefaults: [this.entry] } : { removedDefaults: [this.entry] });
	}

	setFontScale(fontScale: number, pinched = 1): void {
		const old = this.entry, overrides = phoneDefaults(fontScale, pinched);
		if (JSON.stringify(overrides) === JSON.stringify(old.overrides)) {
			return;
		}
		this.entry = { ...old, overrides };
		if (this.active) {
			this.registry.deltaConfiguration({ removedDefaults: [old], addedDefaults: [this.entry] });
		}
	}

	keepLast(): void {
		if (this.registry.getRegisteredDefaultConfigurations().at(-1) !== this.entry) {
			this.announce();
		}
	}

	/** يسجّلها من جديد: بتغيّرها تعيد أجزاءُ المنضدة قراءةَ حجم نصّها [T410]. */
	announce(): void {
		if (this.active) {
			this.registry.deltaConfiguration({ removedDefaults: [this.entry], addedDefaults: [this.entry] });
		}
	}
}

/** ما يُستعمل من خدمة التخطيط في المنبع (‏IWorkbenchLayoutService)؛ و‏P أسماءُ أجزائها (‏Parts) فلا تحويلَ في الوصل. */
export interface IPhoneLayout<P extends string> {
	readonly mainContainerDimension: { readonly width: number; readonly height: number };
	isVisible(part: P): boolean;
	setPartHidden(hidden: boolean, part: P): void;
	setSize(part: P, size: { width: number; height: number }): void;
}

/**
 * شاشةٌ واحدةٌ في كلّ مرّة [T364]: الشريطُ الجانبيّ (الملفّات، البحث…) بعرض الشاشة كلّه، واللوحةُ مكبَّرةٌ بإعدادها، ولا
 * يظهران معًا، وطلبُ فتحٍ يُغلقهما فيعود المحرّرُ بعرضه.
 *
 * بجوار المحرّر كان الشريطُ 160 والمحرّرُ 168. وأقلُّ عرض المحرّر في المنبع الأصغرُ من 220 ومن أقصى عرضٍ له، فلا يتّسع
 * الشريطُ وراءه إلّا وهو صفرٌ على الهاتف (‏MainEditorPart في editorPart.ts بمرقِّع ‏patch_phone_mode.py). ولا يُخفى المحرّرُ
 * للشريط (‏setEditorHidden): ذاك يفتح اللوحةَ في المنبع (‏layout.ts).
 *
 * والإغلاقُ عند طلب فتحٍ صار ملفُّه هو النشطَ آخرَ المهمّة (‏willOpen ثمّ settle)، لا عند تغيّر الملفّ النشط ولا عند لمس صفٍّ في
 * الشريط: نتيجةُ بحثٍ أو خطأٌ في الملفّ المفتوح نفسه لا يغيّر الملفَّ النشط، والصفُّ يُلمس ليُفتح مجلّدٌ أيضًا. وفتحٌ في الخلفية لا
 * يُغلقهما: إعادةُ تسمية ملفٍّ مفتوحٍ غيرِ ظاهر، أو مجلّدٍ فيه ملفّاتٌ مفتوحةٌ ليس منها الظاهر، تستبدل محرّراتِها ولا تغيّر النشط،
 * وكذلك إضافةٌ تفتح ملفًّا ولا تُظهره. ولا يُشترط التركيزُ في الشريط: من فتح ملفًّا من لوحة الأوامر والشريطُ مفتوحٌ فالتركيزُ ليس
 * فيه، والملفُّ تحته لا يُرى.
 *
 * وفتحٌ يصحبه في المهمّة نفسها إغلاقٌ عاديّ (‏closed؛ ‏EditorCloseContext.UNKNOWN، ومنه يدُ المستخدم) ليس طلبًا منه: إغلاقُ ملفٍّ
 * يُظهر الذي بعده، والمستخدمُ ما زال في المستكشف أو قائمة الملفّات المفتوحة. فيُحكم بعد المهمّة (‏settle). ولا يُعدّ إغلاقًا استبدالٌ
 * ولا نقلٌ ولا خروجُ معاينةٍ لغيرها: الملفُّ يُفتح من البحث أو المستكشف معاينةً تستبدل المعاينةَ السابقة، فلو عُدّ لما أغلق الشريطَ
 * إلّا أوّلُ ملفّ. وإعادةُ تسمية الملفّ الظاهر، أو مجلّدٍ هو فيه، استبدالٌ يصير به المحرّرُ الجديد هو النشط، فتُغلق الشريطَ واللوحة
 * الآن، وإبقاؤهما مؤجَّلٌ إلى ‏T600.
 */
export class PhonePanels<P extends string, E = unknown> {

	private readonly layout: IPhoneLayout<P>;
	private readonly sidebar: P;
	private readonly panel: P;
	private opened: E[] = [];
	private closing = false;

	constructor(layout: IPhoneLayout<P>, parts: { readonly sidebar: P; readonly panel: P }) {
		this.layout = layout;
		this.sidebar = parts.sidebar;
		this.panel = parts.panel;
	}

	/** ظهر جزء: الشريطُ يأخذ العرض، وأيُّهما ظهر أُغلق الآخر. */
	shown(part: string): void {
		if (part === this.sidebar) {
			this.hide(this.panel);
			this.fill();
		} else if (part === this.panel) {
			this.hide(this.sidebar);
		}
	}

	/** بعد كلّ تخطيط: تدويرٌ، ولوحةُ مفاتيح، وأوّلُ رسمٍ والشريطُ مفتوحٌ من الجلسة السابقة. */
	fill(): void {
		if (this.layout.isVisible(this.sidebar)) {
			const { width, height } = this.layout.mainContainerDimension;
			this.layout.setSize(this.sidebar, { width, height });
		}
	}

	/** بعد استعادة الجلسة: شريطٌ ولوحةٌ ظاهران منها معًا، ولم يُبلَّغ ظهورُهما، فيبقى الشريط. */
	restored(): void {
		if (this.layout.isVisible(this.sidebar)) {
			this.shown(this.sidebar);
		}
	}

	/** طُلب فتحُ ملفّ، أو الملفِّ المفتوح نفسِه بموضعٍ آخر. */
	willOpen(editor: E): void {
		this.opened.push(editor);
	}

	/** أُغلق ملفّ. */
	closed(): void {
		this.closing = true;
	}

	/** آخرَ المهمّة: فتحٌ صار ملفُّه النشطَ بلا إغلاقٍ معه يُغلق الشريطَ واللوحة. */
	settle(isActive: (editor: E) => boolean): void {
		const hide = this.opened.some(isActive) && !this.closing;
		this.opened = [];
		this.closing = false;
		if (hide) {
			this.hide(this.sidebar);
			this.hide(this.panel);
		}
	}

	private hide(part: P): void {
		if (this.layout.isVisible(part)) {
			this.layout.setPartHidden(true, part);
		}
	}
}

/** حدثٌ كما في المنبع (‏Event): يأخذ مستمعًا ويُرجع ما يُلغيه. */
export type PhoneEvent<T> = (listener: (e: T) => unknown) => { dispose(): void };

/** ما يصل به ‏wirePhonePanels: أحداثُ التخطيط والمحرّرات من المنبع، وسؤالُ «أهاتفٌ الآن؟»، وتأجيلٌ إلى آخر المهمّة. */
export interface IPhonePanelsWiring<P extends string, E> {
	readonly layout: IPhoneLayout<P> & {
		readonly onDidLayoutMainContainer: PhoneEvent<unknown>;
		readonly onDidChangePartVisibility: PhoneEvent<{ readonly partId: string; readonly visible: boolean }>;
		readonly whenRestored: Promise<void>;
	};
	readonly editors: {
		readonly onWillOpenEditor: PhoneEvent<{ readonly editor: E }>;
		readonly onDidCloseEditor: PhoneEvent<{ readonly context: number }>;
	};
	/** سببُ إغلاقٍ يمنع إغلاقَ الشريط (‏EditorCloseContext.UNKNOWN: يدُ المستخدم أو حذفُ الملفّ)، لا الاستبدال ولا النقل. */
	readonly userCloseContext: number;
	readonly parts: { readonly sidebar: P; readonly panel: P };
	isPhone(): boolean;
	/** أهو المحرّرُ النشطُ الآن، أو يطابقه (‏EditorInput.matches)؟ */
	isActive(editor: E): boolean;
	defer(run: () => void): void;
}

/**
 * يصل ‏PhonePanels بالمنضدة [T364]، وكلُّ مستمعٍ لا يفعل شيئًا إلّا والجهازُ هاتفٌ ساعةَ الحدث (فطيُّ الجهاز يغيّره).
 * ويُسجَّل بعد مستمع القياس في ‏mihrabPhoneMode.ts: أقلُّ عرض المحرّر يقرأ الصنفَ، فيوضع الصنفُ قبل الملء.
 * والفتحُ والإغلاقُ لا يُسمعان قبل استعادة الجلسة: ملفُّها يُفتح عند الإقلاع، ولا يُغلق شريطًا فتحته هي.
 */
export function wirePhonePanels<P extends string, E>(w: IPhonePanelsWiring<P, E>): { dispose(): void } {
	const panels = new PhonePanels<P, E>(w.layout, w.parts);
	const listeners: { dispose(): void }[] = [];
	let disposed = false;
	let deferred = false;
	const settleLater = () => {
		if (!deferred) {
			deferred = true;
			w.defer(() => {
				deferred = false;
				if (!disposed) {
					panels.settle(e => w.isActive(e));
				}
			});
		}
	};
	listeners.push(w.layout.onDidLayoutMainContainer(() => {
		if (w.isPhone()) {
			panels.fill();
		}
	}));
	listeners.push(w.layout.onDidChangePartVisibility(e => {
		if (w.isPhone() && e.visible) {
			panels.shown(e.partId);
		}
	}));
	w.layout.whenRestored.then(() => {
		if (disposed) {
			return;
		}
		if (w.isPhone()) {
			panels.restored();
		}
		listeners.push(w.editors.onWillOpenEditor(e => {
			if (w.isPhone()) {
				panels.willOpen(e.editor);
				settleLater();
			}
		}));
		listeners.push(w.editors.onDidCloseEditor(e => {
			if (w.isPhone() && e.context === w.userCloseContext) {
				panels.closed();
				settleLater();
			}
		}));
	});
	return {
		dispose: () => {
			disposed = true;
			listeners.splice(0).forEach(l => l.dispose());
		},
	};
}

/** ما يصل به ‏wirePhoneBack: التخطيطُ وأحداثُه، وسجلُّ الرجوع (‏BackActions في mihrabShell.ts) ورتبتا الجزأين. */
export interface IPhoneBackWiring<P extends string> {
	readonly layout: {
		isVisible(part: P): boolean;
		setPartHidden(hidden: boolean, part: P): void;
		readonly onDidLayoutMainContainer: PhoneEvent<unknown>;
		readonly onDidChangePartVisibility: PhoneEvent<{ readonly partId: string; readonly visible: boolean }>;
	};
	readonly back: { add(rank: number, close: () => void): { set(open: boolean): void; dispose(): void } };
	readonly parts: { readonly sidebar: P; readonly panel: P };
	readonly ranks: { readonly sidebar: number; readonly panel: number };
	isPhone(): boolean;
}

/**
 * زرُّ الرجوع يغلق الشريطَ الجانبيّ أو اللوحةَ على الهاتف [T400]، فيعود المحرّر، بدل أن يخرج من التطبيق. وما تفتحه
 * الأوامرُ في أحدهما (الإضافات، والتشغيل والتصحيح…) يغلقه الرجوعُ كذلك. ويُسأل «أهاتفٌ الآن؟» مع كلّ تخطيطٍ وكلّ ظهورٍ
 * أو اختفاء: فتحُ جهازٍ يُطوى يجعله شاشةً واسعةً يقف فيها الشريطُ بجانب المحرّر، فلا يُغلقه الرجوعُ ولا اللوحة.
 */
export function wirePhoneBack<P extends string>(w: IPhoneBackWiring<P>): { dispose(): void } {
	const sidebar = w.back.add(w.ranks.sidebar, () => w.layout.setPartHidden(true, w.parts.sidebar));
	const panel = w.back.add(w.ranks.panel, () => w.layout.setPartHidden(true, w.parts.panel));
	const update = () => {
		const phone = w.isPhone();
		sidebar.set(phone && w.layout.isVisible(w.parts.sidebar));
		panel.set(phone && w.layout.isVisible(w.parts.panel));
	};
	const listeners = [
		w.layout.onDidLayoutMainContainer(update),
		w.layout.onDidChangePartVisibility(update),
		sidebar,
		panel,
	];
	update();
	return { dispose: () => listeners.splice(0).forEach(l => l.dispose()) };
}

/**
 * صفُّ الإشعار على الهاتف [T401]: ‏PHONE_NOTIFICATION_ROW_HEIGHT ما دام هاتفًا، ثمّ ما وضعه غيرُه. ويضعه في المنبع مساهمةُ
 * الواجهة الحديثة (‏modernUI.contribution.ts: ‏34 أو 42 بإعدادها)، عند الإقلاع بعد وضع الهاتف وكلّما تغيّر إعدادُها؛ فيستمع
 * منذ إنشائه ليحفظ ما وضعه غيرُه ولو قبل أن يصير هاتفًا، ويعيد صفَّ الهاتف بعد كلّ تغييرٍ منه، ويعود إليه عند مغادرة الهاتف
 * (أو إلى ‏fallback إن لم يضع غيرُه شيئًا). ولا يكتب شيئًا ما لم يصر هاتفًا: الحاسوبُ واللوحيُّ صفُّهما لغيره.
 */
export class PhoneNotificationRow {
	private readonly setHeight: (height: number) => void;
	private readonly fallback: () => number;
	private readonly listener: { dispose(): void };
	private others: number | undefined;
	private phone = false;
	private ours = false;

	constructor(setHeight: (height: number) => void, onDidChange: PhoneEvent<number>, fallback: () => number) {
		this.setHeight = setHeight;
		this.fallback = fallback;
		this.listener = onDidChange(height => {
			if (this.ours) {
				return;
			}
			this.others = height;
			if (this.phone) {
				this.apply(PHONE_NOTIFICATION_ROW_HEIGHT);
			}
		});
	}

	set(phone: boolean): void {
		if (phone === this.phone) {
			return;
		}
		this.phone = phone;
		this.apply(phone ? PHONE_NOTIFICATION_ROW_HEIGHT : this.others ?? this.fallback());
	}

	dispose(): void {
		this.listener.dispose();
	}

	private apply(height: number): void {
		this.ours = true;
		try {
			this.setHeight(height);
		} finally {
			this.ours = false;
		}
	}
}

/**
 * أكبرُ ملفٍّ يعيده التراجعُ عن الحذف: المنبعُ يحفظ محتوى ما لا يزيد عليه قبل حذفه ليكتبه ثانيةً
 * (‏MAX_UNDO_FILE_SIZE في fileActions.ts، ‏`size > maxSize` في bulkFileEdits.ts). ويطابق L0 بين الرقمين.
 */
export const DELETE_UNDO_MAX_SIZE = 5000000;

/** ما يُستعمل من خدمات المنبع لإشعار التراجع بعد الحذف [T401]؛ و‏R عنوانُ الملفّ (‏URI)، فلا استيرادَ هنا. */
export interface IPhoneDeleteUndoWiring<R> {
	readonly files: {
		addFileOperationParticipant(participant: {
			participate(files: readonly { readonly target: R }[], operation: number, undoInfo: { readonly isUndoing?: boolean } | undefined): Promise<void>;
		}): { dispose(): void };
		readonly onDidRunWorkingCopyFileOperation: PhoneEvent<{ readonly operation: number; readonly files: readonly { readonly target: R }[] }>;
	};
	/** ‏FileOperation.DELETE في المنبع. */
	readonly deleteOperation: number;
	stat(resource: R): Promise<{ readonly isDirectory: boolean; readonly size?: number } | undefined>;
	name(resource: R): string;
	notify(message: string, action: { readonly label: string; run(): void }): { close(): void };
	/** آخرُ عنصرٍ في مكدّس التراجع لهذه الملفّات كلِّها عمليّةٌ واحدةٌ للمستكشف؟ */
	fromExplorer(resources: readonly R[]): boolean;
	undo(): unknown;
	/** يحدّد الملفَّ في المستكشف ويمرّر إليه. */
	reveal(resource: R): void;
	/** بعد المهمّة الجارية: يدفع المنبعُ عنصرَ التراجع بعد أن ينتهي الحذف، أي بعد الحدث. */
	defer(run: () => void): void;
	isPhone(): boolean;
}

/** محارفُ لا تُرسم في الأسماء [SEC-14]: كقائمة ‏validate-name.js في الإضافة، ما عدا ‏U+200C و‏U+200D، فهما من كتابة بعض اللغات. */
const NAME_MARKS = /[\u200B\u200E\u200F\u061C\u202A-\u202E\u2066-\u2069]/g;

/**
 * اسمُ ملفٍّ أو مجلّدٍ داخل رسالة، ولا يُكتب اسمٌ في رسائل الملفّات والتصدير وشريط الإيداع إلّا بهذه الدالّة. وما فيه من ‏NAME_MARKS يظهر ‏U+FFFD [SEC-14].
 * وهو معزولُ الاتّجاه: وإلّا قُرئت «a.js، b.js» من اليسار، فجاء آخرُها أوّلًا والفاصلةُ في غير موضعها.
 * ولا ينكسر السطرُ عند شرطةٍ فيه فيبدو اسمين [T1098]: ‏U+2060 حولها يمنع الكسرَ ولا يُرسم. واسمٌ أطولُ من السطر ينكسر حيث ينتهي.
 */
export function messageName(name: string): string {
	return `\u2068${name.replace(NAME_MARKS, '\uFFFD').replace(/-/g, '\u2060-\u2060')}\u2069`;
}

/** نصُّ الإشعار: العددُ [T734]، ثمّ ثلاثةُ أسماءٍ على الأكثر، وما زاد «…»، فلا يطول الإشعارُ على شاشةٍ ضيّقة. */
export function deletedMessage(names: readonly string[]): string {
	const count = names.length, tail = count % 100;
	const shown = names.slice(0, 3).map(messageName).join('، ') + (count > 3 ? '…' : '');
	if (count === 1) {
		return `حُذف ${shown}`;
	}
	const what = count === 2 ? 'حُذف ملفان' : tail >= 3 && tail <= 10 ? `حُذفت ${count} ملفات` : `حُذف ${count} ${tail >= 11 ? 'ملفًا' : 'ملف'}`;
	return `${what}: ${shown}`;
}

/**
 * إشعارٌ فيه «تراجع» بعد حذف ملفّاتٍ من المستكشف على الهاتف [T401]: الحوارُ يقول «يمكنك استعادة هذا الملف باستخدام أمر
 * التراجع»، والتراجعُ على الهاتف في لوحة الأوامر وحدها فلا يكاد يُوجد. ولا يُعرض إلّا لما يعيده التراجعُ فعلًا: ملفّاتٌ لا
 * مجلّد بينها، وكلٌّ منها حتى ‏DELETE_UNDO_MAX_SIZE. فالمنبعُ يدفع عمليّةَ تراجعٍ للحذف دائمًا، ولا يعيد بها ملفًّا أكبر،
 * ويعيد المجلّدَ فارغًا بلا ما فيه (‏bulkFileEdits.ts). ويُفحص ذلك قبل الحذف (المشارك) والملفّاتُ ما زالت موجودة، والحدثُ بعده
 * لهذه الملفّات نفسِها لا لعمليّةٍ أخرى جاءت بينهما.
 *
 * والتراجعُ بمصدر المستكشف كما يتراجع المستكشفُ نفسُه، لا بعنوان الملفّ: فالتراجعُ بالعنوان من مصدرٍ غير مصدر العمليّة يسأل
 * «هل تريد التراجع عن …؟» بعد لمس «تراجع» (قيس). والمصدرُ يتراجع عن آخر عمليّةٍ للمستكشف، فلا يُعرض الإشعارُ إلّا إن كان
 * الحذفُ نفسُه تلك العمليّة: حذفٌ من إضافةٍ أو من المحادثة يمرّ بالمشارك أيضًا، و«تراجع» عنه يعيد عمليّةً قديمةً للمستكشف.
 * ويُسأل عن ذلك بعد المهمّة (المنبعُ يدفع العنصرَ بعد الحدث)، وثانيةً عند اللمس.
 * ويُغلق الإشعارُ مع أيّ عمليّةٍ تالية على الملفّات (ومنها التراجعُ نفسُه، وهو إنشاء)، فلا يبقى «تراجع» عن حذفٍ قديم.
 * وبعد التراجع يُحدَّد أوّلُ ما عاد ويُمرَّر إليه [T734]: قد يعود إلى موضعٍ بعيدٍ عمّا على الشاشة. وأوّلُه وحدَه: المستكشفُ في
 * المنبع لا يحدّد من خارجه إلّا واحدًا.
 * ومن عطّل المشاركين (‏files.participants.timeout صفرًا) لا يرى الإشعار.
 */
export function wirePhoneDeleteUndo<R>(w: IPhoneDeleteUndoWiring<R>): { dispose(): void } {
	let eligible: readonly { readonly target: R }[] | undefined;
	let shown: { close(): void } | undefined;
	let latest = 0; // يزيد مع كلّ عمليّة: إشعارٌ مؤجَّلٌ لعمليّةٍ جاءت بعدها أخرى لا يُعرض
	const close = () => {
		shown?.close();
		shown = undefined;
	};
	const participant = w.files.addFileOperationParticipant({
		participate: async (files, operation, undoInfo) => {
			eligible = undefined;
			if (operation !== w.deleteOperation || undoInfo?.isUndoing || !files.length || !w.isPhone()) {
				return;
			}
			const stats = await Promise.all(files.map(f => w.stat(f.target).catch(() => undefined)));
			if (stats.every(s => s && !s.isDirectory && (s.size ?? 0) <= DELETE_UNDO_MAX_SIZE)) {
				eligible = files;
			}
		},
	});
	const ran = w.files.onDidRunWorkingCopyFileOperation(e => {
		close();
		const ours = eligible === e.files;
		eligible = undefined;
		const now = ++latest;
		if (e.operation !== w.deleteOperation || !ours) {
			return;
		}
		const deleted = e.files.map(f => f.target);
		w.defer(() => {
			if (now !== latest || !w.fromExplorer(deleted)) {
				return;
			}
			shown = w.notify(deletedMessage(deleted.map(r => w.name(r))), {
				label: 'تراجع',
				run: async () => {
					close();
					if (w.fromExplorer(deleted)) {
						await w.undo();
						w.reveal(deleted[0]);
					}
				},
			});
		});
	});
	return { dispose: () => { latest++; participant.dispose(); ran.dispose(); close(); } };
}

/**
 * صفوفُ المستكشف ورؤوسُ اللوحات على الهاتف [T401]: 44 (هدفُ اللمس في المواصفة) بدل 22. ويُقرَّر عند الإقلاع مرّةً لا عند كلّ قياس:
 * ارتفاعُ الصفّ في القائمة الافتراضيّة ثابتٌ لما رُسم، فلو تغيّر بعد الرسم اختلف ما يحسبه التمريرُ عمّا يُرى. وصنفُه على حاوية
 * المنضدة (‏PHONE_ROWS_CLASS) لا يُنزع، فتطابق الورقةُ ما حسبه المستكشف ولو صار الجهازُ غيرَ هاتفٍ بعدها (فتحُ جهازٍ يُطوى).
 */
export const PHONE_ROW_HEIGHT = 44;
export const PHONE_ROWS_CLASS = 'mihrab-phone-rows';

/** ارتفاعُ صفّ المستكشف ورأسِ اللوحة: ‏PHONE_ROW_HEIGHT على الهاتف، وإلّا ما يعطيه المنبع (‏phoneRowSize في mihrabPhoneRows.ts). */
export function rowSize(phone: boolean, upstream: number): number {
	return phone ? PHONE_ROW_HEIGHT : upstream;
}

/** جوابٌ واحدٌ يُحسب عند أوّل سؤال ثمّ يبقى (‏phoneAtStartup في mihrabPhoneRows.ts يسأله المستكشفُ ورؤوسُ اللوحات وحاويةُ المنضدة وزرُّ النقاط، فلا يختلفون). */
export function once(probe: () => boolean): () => boolean {
	let answer: boolean | undefined;
	return () => answer ??= probe();
}

/** ما يُبتلع على زرّ النقاط [T401]: لو بلغ القائمةَ فتح الملفَّ أو حدّده قبل أن تُفتح قائمتُه. */
export const ROW_MENU_SWALLOWED = ['pointerdown', 'mousedown', 'mouseup', 'click', 'dblclick'] as const;

/** ما فوقه سحبٌ لا لمسة، بالبكسل: يمرّر القائمةَ ولا يفتح قائمةَ الصفّ [T753]. */
export const ROW_MENU_SLOP = 10;

export interface IPhoneRowMenuWiring<E extends { readonly pageX: number; readonly pageY: number }> {
	readonly button: {
		addEventListener(type: string, listener: (e: E) => void): void;
		removeEventListener(type: string, listener: (e: E) => void): void;
	};
	/** يوقف الحدثَ عند الزرّ (‏stopPropagation و‏preventDefault). */
	stop(e: E): void;
	/** أسماءُ إيماءات المنبع (‏EventType في touch.ts). */
	readonly gestures: { readonly start: string; readonly move: string; readonly tap: string };
	/** يقول للقائمة إنّ اللمسةَ عولجت: تصلها الإيماءةُ بعد الزرّ، ولا يوقفها ‏stopPropagation. */
	handled(e: E): void;
	/** يفتح قائمةَ الصفّ: قائمةُ المنبع نفسُها التي يفتحها الضغطُ المطوّل. */
	open(): void;
}

/**
 * زرُّ النقاط في صفّ المستكشف [T401]: يفتح قائمةَ صفّه بلمسةٍ واحدة، والضغطُ المطوّل باقٍ. ويبتلع أحداثَ الفأرة على الزرّ فلا
 * تبلغ القائمةَ فتفتحَ الملفّ، ويفتح القائمةَ عند ‏click من فأرة، ولمسةُ الإصبع تصله إيماءةً. وسحبٌ بدأ على الزرّ يمرّر القائمةَ
 * كسائر الصفّ ولا يفتح شيئًا حين تُرفع الإصبع [T753]: المنبعُ يعدّ لمسةً ما انتهى على أقلَّ
 * من 30 بكسلًا من بدايته، فيُقاس هنا أبعدُ ما بلغته الإصبعُ لا آخرُ موضعها.
 * و‏touchstart يعبره عمدًا: القائمةُ تأخذه تركيزًا لا تحديدًا ولا فتحًا (‏onTouchStart إلى ‏onMouseDown)، ولو ابتُلع لما بلغ
 * إيماءاتِ المنبع فلا لمسةَ ولا سحب. فإن صار في المنبع يحدّد الملفّ أُضيف إلى ‏ROW_MENU_SWALLOWED.
 */
export function wirePhoneRowMenu<E extends { readonly pageX: number; readonly pageY: number }>(w: IPhoneRowMenuWiring<E>): { dispose(): void } {
	const on = (type: string, listener: (e: E) => void) => {
		w.button.addEventListener(type, listener);
		return () => w.button.removeEventListener(type, listener);
	};
	let from = { x: 0, y: 0 }, dragged = false;
	const listeners = [
		...ROW_MENU_SWALLOWED.map(type => on(type, e => {
			w.stop(e);
			if (type === 'click') {
				w.open();
			}
		})),
		on(w.gestures.start, e => { from = { x: e.pageX, y: e.pageY }; dragged = false; }),
		on(w.gestures.move, e => { dragged ||= Math.hypot(e.pageX - from.x, e.pageY - from.y) > ROW_MENU_SLOP; }),
		on(w.gestures.tap, e => {
			w.handled(e);
			if (!dragged) {
				w.open();
			}
		}),
	];
	return { dispose: () => listeners.splice(0).forEach(remove => remove()) };
}

/**
 * بنودُ قائمة الملفّ على الهاتف [T401]. «حذف» للملفّ وحدَه: يعيده إشعارُ «تراجع» (‏wirePhoneDeleteUndo) حتى
 * ‏DELETE_UNDO_MAX_SIZE، وحوارُه يقول «هذا الإجراء لا يمكن التراجع عنه!» لما فوقه (‏restorableBySize). والمجلّدُ يبقى على
 * «حذف نهائياً» من المنبع: لا يعيده التراجع. والقصُّ والنسخُ واللصق مخفيّةٌ على الهاتف: اللصقُ يطلب إذنَ الحافظة، وبلا إذنٍ قيس
 * يفشل («لم نتمكن من القراءة من حافظة المتصفح»، بناء #349)، و«نقل إلى...» بدلُها. والنقاطُ الثلاث كبنود المنبع حولها.
 * و«فتح» لأنّ المنبعَ لا يعطي إلّا «فتح على الجانب» و«فتح بواسطة...»، و«عرض التغييرات» لملفٍّ تغيّر في مستودعه وحدَه [T366].
 */
export const PHONE_FILE_MENU = {
	moveTo: 'نقل إلى...',
	versions: 'النسخ السابقة...',
	deleteFile: 'حذف',
	open: 'فتح',
	openChanges: 'عرض التغييرات',
} as const;

/** بندا المستكشف في قائمة نقاطه على الهاتف [T1094]، وكانا زرَّين في رأس المجلّد. وبجوارهما في القائمة «العروض»، فيُسمّى ما يُحدَّث وما يُطوى. */
export const PHONE_EXPLORER_TITLE_MENU = {
	refresh: 'تحديث قائمة الملفات',
	collapse: 'طي المجلدات',
} as const;

/** أكثرُ ما يُعرض من المجلّدات في «نقل إلى...»: الأقربُ إلى الجذر أوّلًا، فلا يطول البحثُ في مشروعٍ كبير. */
export const MOVE_FOLDERS_MAX = 500;

/**
 * مجلّداتُ مساحة العمل بالعرض (الأقربُ إلى الجذر أوّلًا) حتى ‏max. ‏children يعطي مجلّداتِ مجلّدٍ غيرَ المستبعدة (‏files.exclude).
 * وتُقرأ مجلّداتُ المستوى الواحد معًا: كلُّ قراءةٍ رحلةٌ إلى الخادم في نسخة الويب. ولا يُقرأ ما تحت مستوى بلغ به الحدّ.
 * وما لا يُقرأ (بلا إذن، أو حُذف أثناء القراءة) يُعرض هو ويُتخطّى ما تحته: ‏fetchChildren في المنبع يرمي الخطأ.
 */
export async function listFolders<T>(roots: readonly T[], children: (folder: T) => Promise<readonly T[]>, max = MOVE_FOLDERS_MAX): Promise<T[]> {
	const found: T[] = [];
	let level = [...roots];
	while (level.length && found.length < max) {
		level = level.slice(0, max - found.length);
		found.push(...level);
		if (found.length >= max) {
			break;
		}
		level = (await Promise.all(level.map(folder => children(folder).catch(() => [])))).flat();
	}
	return found;
}

export interface IPhoneMoveWiring<T> {
	/** الملفُّ أو المجلّدُ المنقول، ومجلّدُه الآن. */
	readonly source: T;
	readonly parent: T;
	folders(): Promise<readonly T[]>;
	/** ‏folder هو ‏item أو أحدُ آبائه. */
	contains(folder: T, item: T): boolean;
	/**
	 * يعرض القائمةَ تنتظر (‏busy) حتى تُقرأ المجلّدات، ويعيد ما اختير، أو ‏undefined إن أُغلقت
	 * ولو قبل أن تُقرأ. وتُغلق وحدَها إن لم يبقَ مجلّد.
	 */
	pick(folders: Promise<readonly T[]>): Promise<T | undefined>;
	/** لا مجلّدَ آخرَ يُنقل إليه. */
	none(): void;
	/** في المجلّد ملفٌّ بالاسم نفسه. */
	exists(folder: T): Promise<boolean>;
	/** يسأل: أيُستبدل ما في المجلّد؟ ويقول إنّ ذلك لا رجعة فيه: التراجعُ يعيد المنقولَ لا ما استُبدل. */
	confirmReplace(folder: T): Promise<boolean>;
	move(folder: T, overwrite: boolean): Promise<void>;
}

/**
 * «نقل إلى...» [T401]: بلا حافظةٍ ولا سحب، ولا يُفتح المنقول بعده. لا يُعرض المجلّدُ الذي هو فيه، ولا المنقولُ نفسُه ولا ما تحته.
 * وإن كان في المجلّد ما يحمل اسمَه سُئل قبل الاستبدال، كما يسأل المستكشفُ عند الإفلات.
 */
export async function phoneMoveTo<T>(w: IPhoneMoveWiring<T>): Promise<void> {
	const isParent = (folder: T) => w.contains(folder, w.parent) && w.contains(w.parent, folder);
	const targets = w.folders().then(folders => folders.filter(folder => !w.contains(w.source, folder) && !isParent(folder)));
	// يبقى ‏undefined إن أغلق المستخدمُ القائمةَ قبل أن تُقرأ: هو الذي ألغى، فلا يُقال «لا مجلد آخر».
	let loaded: readonly T[] | undefined;
	const target = await w.pick(targets.then(folders => loaded = folders));
	if (!target) {
		if (loaded?.length === 0) {
			w.none();
		}
		return;
	}
	const overwrite = await w.exists(target);
	if (overwrite && !await w.confirmReplace(target)) {
		return;
	}
	await w.move(target, overwrite);
}

export interface IPhoneVersionsWiring<E> {
	/** نسخُ الملفّ في السجلّ المحلّيّ، الأقدمُ أوّلًا كما يعطيها المنبع. */
	entries(): Promise<readonly E[]>;
	/** لا نسخةَ سابقةً بعد. */
	none(): void;
	pick(entries: readonly E[]): Promise<E | undefined>;
	/** يفتح المقارنةَ بين النسخة والملفّ. */
	open(entry: E): Promise<void>;
	/** إشعارٌ فيه «استعادة»: زرُّ المنبع في رأس المحرّر لا يظهر والملفُّ هو المفتوح في المقارنة. */
	offerRestore(entry: E): void;
}

/**
 * «النسخ السابقة...» [T401]: نسخُ ملفٍّ واحدٍ من السجلّ المحلّيّ، الأحدثُ أوّلًا، بلا سؤالٍ عن الملفّ كما يسأل أمرُ المنبع.
 * وتُفتح المختارةُ مقارنةً بالملفّ، ثمّ إشعارٌ فيه «استعادة».
 */
export async function phonePreviousVersions<E>(w: IPhoneVersionsWiring<E>): Promise<void> {
	const entries = await w.entries();
	if (!entries.length) {
		w.none();
		return;
	}
	const entry = await w.pick([...entries].reverse());
	if (entry) {
		await w.open(entry);
		w.offerRestore(entry);
	}
}

/**
 * أيعيد التراجعُ ما يُحذف؟ [T733] المنبعُ لا يحفظ للتراجع ملفًّا أكبرَ من حدّه (‏maxSize في bulkFileEdits.ts)، وحوارُه كان يَعِد
 * باستعادته. وحجمٌ لم يُعرف (‏undefined) يُترك على وعد المنبع.
 */
export function restorableBySize(sizes: readonly (number | undefined)[], max: number): boolean {
	return sizes.every(size => size === undefined || size <= max);
}

/** ما تحتاجه صفحاتُ قائمة الهاتف من المنضدة. */
export interface IPhoneMenuWiring<A> {
	/** بنودُ القائمة الفرعيّة، أو ‏undefined لما ليس قائمةً فرعيّة. */
	children(item: A): readonly A[] | undefined;
	/** بندٌ يفتح صفحةَ ‏item. */
	link(item: A, run: () => void): A;
	/** ما يسبق بنودَ صفحةِ ‏parent: الرجوعُ إلى ما قبلها. */
	back(parent: A, run: () => void): readonly A[];
	show(rows: readonly A[]): void;
	/** يُخفي الصفحةَ الظاهرة. */
	hide(): void;
}

/**
 * قائمةٌ في لوحٍ سفليّ [T366]: الفرعيّةُ صفحةٌ في اللوح نفسه، فلا يتّسع عرضُ الهاتف لقائمةٍ بجانبها. والمنبعُ يُخفي القائمةَ قبل أن
 * يشغّل البند، فيُسأل ‏moving عند الإخفاء: أإغلاقٌ هو أم انتقالٌ بين صفحتين؟ وصاحبُ القائمة لا يُخبَر إلّا بالإغلاق.
 */
export class PhoneMenuPages<A> {

	private readonly links = new Set<A>();
	private previous: (() => void) | undefined;
	private _moving = false;
	get moving(): boolean { return this._moving; }

	private readonly w: IPhoneMenuWiring<A>;

	constructor(w: IPhoneMenuWiring<A>) {
		this.w = w;
	}

	show(items: readonly A[], before: readonly A[] = [], previous?: () => void): void {
		this._moving = false;
		this.previous = previous;
		this.links.clear();
		const rows = [...before, ...items.map(item => {
			const children = this.w.children(item);
			const back = () => this.show(items, before, previous);
			return children?.length ? this.track(this.w.link(item, () => this.show(children, this.w.back(item, back), back))) : item;
		})];
		before.forEach(row => this.links.add(row));
		this.w.show(rows);
	}

	/** يُنادى قبل أن يُشغَّل البندُ وقبل أن تُخفى القائمة. */
	willRun(item: A): void {
		this._moving = this.links.has(item);
	}

	/** زرُّ الرجوع في الجهاز: من صفحةٍ فرعيّة إلى ما قبلها كبند «رجوع من». ⇒ هل رجع؛ وفي أوّل القائمة لا، فتُغلق. */
	back(): boolean {
		const previous = this.previous;
		if (!previous) {
			return false;
		}
		this._moving = true;
		this.w.hide();
		previous();
		return true;
	}

	private track(row: A): A {
		this.links.add(row);
		return row;
	}
}

/**
 * قائمةُ المستكشف على الهاتف [T366، T762]، وترتيبُها قرارُ المالك (2026-12-27): ما يكثر طلبُه للملفّ وللمجلّد، ثمّ «المزيد...» وفيه كلُّ ما لم
 * يُختر (وبنودُ الإضافات كلُّها فيه)، ثمّ الحذفُ بعد فاصل. والبنودُ بأوامرها، فما لا يعطيه المنبعُ هنا لا يظهر.
 * وفي «المزيد...» لا فاصلَ بين مجموعتين في كلٍّ منهما بندٌ واحد: أكثرُ مجموعات المنبع كذلك بعد الاختيار، فتتقطّع الصفحة.
 */
export const PHONE_EXPLORER_MENU = {
	file: ['vscode.open', 'renameFile', 'mihrab.phone.moveTo', 'copyFilePath', 'mihrab.phone.openChanges', 'mihrab.phone.previousVersions'],
	folder: ['explorer.newFile', 'explorer.newFolder', 'filesExplorer.findInFolder', 'renameFile', 'mihrab.phone.moveTo'],
	last: ['moveFileToTrash', 'deleteFile'],
	/** لا جانبَ على الهاتف. */
	hidden: ['explorer.openToSide'],
	more: 'المزيد...',
} as const;

export function phoneExplorerMenu<A extends { readonly id: string }>(items: readonly A[], w: { separator(): A; isSeparator(item: A): boolean; more(items: readonly A[]): A }): readonly A[] {
	const pick = (ids: readonly string[]) => ids.flatMap(id => items.filter(item => item.id === id));
	const first = pick(items.some(item => item.id === PHONE_EXPLORER_MENU.folder[0]) ? PHONE_EXPLORER_MENU.folder : PHONE_EXPLORER_MENU.file);
	const last = pick(PHONE_EXPLORER_MENU.last);
	const hidden = pick(PHONE_EXPLORER_MENU.hidden);
	if (!first.length) {
		return items;
	}
	const groups: A[][] = [[]];
	for (const item of items) {
		if (w.isSeparator(item)) {
			groups.push([]);
		} else if (![first, last, hidden].some(taken => taken.includes(item))) {
			groups[groups.length - 1].push(item);
		}
	}
	const rest = groups.filter(group => group.length).flatMap((group, i, all) =>
		i > 0 && Math.max(group.length, all[i - 1].length) > 1 ? [w.separator(), ...group] : group);
	return [...first, ...(rest.length ? [w.more(rest)] : []), ...(last.length ? [w.separator(), ...last] : [])];
}

/** ارتفاعُ البند في اللوح (‏mihrabPhone.css)، والفاصلِ مع هامشَيه وحشوةِ القائمة كما يرسمهما المنبع. */
const MENU_ROW = 48;
const MENU_SEPARATOR = 11;
const MENU_PADDING = 4;

/** أقصى ارتفاعٍ للقائمة حين لا تسع ‏max بنودَها: ينتهي في نصف بند، فيُعلم أنّ تحته غيرَه. و‏undefined حين تسعها كلَّها. */
export function menuPeek(separators: readonly boolean[], max: number): number | undefined {
	let top = MENU_PADDING;
	let peek: number | undefined;
	for (const separator of separators) {
		if (!separator && top + MENU_ROW / 2 <= max) {
			peek = top + MENU_ROW / 2;
		}
		top += separator ? MENU_SEPARATOR : MENU_ROW;
	}
	return top + MENU_PADDING <= max ? undefined : peek;
}
