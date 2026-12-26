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

/** افتراضاتُ الهاتف. افتراضاتٌ لا إعدادات: ما يكتبه المستخدمُ يغلبها، ولا تُزامَن إلى الحاسوب. */
export const PHONE_DEFAULTS: Readonly<Record<string, unknown>> = {
	// قرارُ التصميم: 13 لا 15، ليتّسع السطرُ لحروفٍ أكثر على الشاشة الضيّقة. والطرفيّةُ بحجم المحرّر كما في سطح المكتب [VA-04].
	'editor.fontSize': 13,
	'terminal.integrated.fontSize': 13,
	// شاشةُ المحرّر [T362]، قِيست في كروم بمحاكاة هاتفٍ بعرض 412: السطرُ يلتفّ وبقيّتُه مُزاحة، وملفٌّ واحدٌ في الأعلى
	// بلا شريط ألسنة، وعمودُ الأرقام 37 بدل 89 من عرض المحرّر 338 (بلا هامش الرموز ولا الطيّ)، ولا خريطةَ مصغّرة.
	// ولا يضيق أكثر بافتراض: editor.lineNumbersMinChars وeditor.lineDecorationsWidth خياران بلا schema في المنبع،
	// فلا يُطبَّق افتراضُهما (قِيس على بناء الطلب، والحارسُ في lint_checks/patches/core/mihrabPhone_ts.py).
	'editor.wordWrap': 'on',
	'editor.wrappingIndent': 'indent',
	'workbench.editor.showTabs': 'single',
	'editor.glyphMargin': false,
	'editor.folding': false,
	'editor.minimap.enabled': false,
	// وأزرارُ التخطيط الأربعة في شريط العنوان لا مكانَ لها على الهاتف.
	// ويبقى شريطُ النشاط وشريطُ الحالة ومركزُ الأوامر: لا يُحذف شيءٌ قبل أن يظهر بديلُه (التنقّلُ السفليّ T399).
	'workbench.layoutControl.enabled': false,
};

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

	private readonly entry: IPhoneDefaults = { overrides: { ...PHONE_DEFAULTS }, source: PHONE_SOURCE };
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

	keepLast(): void {
		if (this.active && this.registry.getRegisteredDefaultConfigurations().at(-1) !== this.entry) {
			this.registry.deltaConfiguration({ removedDefaults: [this.entry], addedDefaults: [this.entry] });
		}
	}
}
