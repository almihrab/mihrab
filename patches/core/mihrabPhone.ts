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
	// زرُّ التشغيل [T365] فوق ركن المحرّر: آخرُ سطرٍ يُسحب إلى ما فوقه، وسطرُ المؤشّر لا ينزل تحته لمن يكتب.
	'editor.padding.bottom': 80,
	'editor.cursorSurroundingLines': 3,
	// وأزرارُ التخطيط الأربعة في شريط العنوان لا مكانَ لها على الهاتف.
	// ويبقى شريطُ الحالة ومركزُ الأوامر: لا يُحذف شيءٌ قبل أن يظهر بديلُه. وشريطُ النشاط يحلّ محلَّه التنقّلُ السفليّ [T399].
	'workbench.layoutControl.enabled': false,
	// شاشةٌ واحدةٌ في كلّ مرّة [T364]: الإعداداتُ والاختصاراتُ في المحرّر لا في نافذةٍ عائمة، والعائمةُ قِيست تغطّي
	// الشاشةَ كلَّها (412×785). وصفحةُ الإضافة نثبّتها في المحرّر مع أنّ افتراضَ إعدادها false، لأنّه تجريبيٌّ قد تقلبه التجارب.
	// واللوحةُ تُفتح مكبَّرةً فتأخذ مكانَ المحرّر (338×689)، وبلا الإعداد 242 تحت محرّرٍ بـ437.
	'workbench.editor.useModal': 'off',
	'extensions.allowOpenInModalEditor': false,
	'workbench.panel.opensMaximized': 'always',
	// التنقّلُ السفليّ (‏mihrabPhoneNav.ts) يحلّ محلّ شريط النشاط [T399]، وما لا وجهةَ له فيه في لوحة الأوامر.
	'workbench.activityBar.location': 'hidden',
};

/** حدّا ما يُتبَع من خطّ النظام: فوق 1.3 لا يبقى للسطر ما يُقرأ، ودون 0.85 لا يُقرأ الحرف. */
const FONT_SCALE_MIN = 0.85, FONT_SCALE_MAX = 1.3;

/** افتراضاتُ الهاتف والخطُّ بنسبة خطّ النظام [T394]: من كبّره في إعدادات هاتفه كبّره في كلّ تطبيق. */
export function phoneDefaults(fontScale: number): Record<string, unknown> {
	const scale = Math.min(FONT_SCALE_MAX, Math.max(FONT_SCALE_MIN, fontScale));
	return Object.fromEntries(Object.entries(PHONE_DEFAULTS).map(([key, value]) =>
		[key, key.endsWith('.fontSize') ? Math.round(Number(value) * scale) : value]));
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

	setFontScale(fontScale: number): void {
		const old = this.entry, overrides = phoneDefaults(fontScale);
		if (JSON.stringify(overrides) === JSON.stringify(old.overrides)) {
			return;
		}
		this.entry = { ...old, overrides };
		if (this.active) {
			this.registry.deltaConfiguration({ removedDefaults: [old], addedDefaults: [this.entry] });
		}
	}

	keepLast(): void {
		if (this.active && this.registry.getRegisteredDefaultConfigurations().at(-1) !== this.entry) {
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
