#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: نافذةٌ **يُرى ما خلفها** [AC-05] — الطبقة 3.

## لماذا

نافذةُ المنبع مُصمَتةٌ في ثلاثة مواضعَ لا تبلغها ورقةُ CSS: (١) لونُ خلفيّة النافذة عند إنشائها
(‏`defaultBrowserWindowOptions`)، (٢) ثمّ يعيده المنبعُ مُصمَتًا كلّما حُفظت لقطةُ الألوان
(‏`themeMainServiceImpl.updateBackgroundColor`) — وهذا ما أطفأ أوّلَ تجربةٍ بصمت (قِيس: بقيت النافذةُ مُصمَتة)،
(٣) والقشرةُ نفسُها في الصفحة. فتُجعَل النافذةُ شفّافة، ويبقى لونُها شفّافًا، وتُعلَم الصفحةُ بمتغيّرٍ
(‏`--mihrab-window-backdrop: clear | blur`) فتجعل ورقةُ الزجاج القشرةَ وحدها شفّافةً بقدرٍ، وتحمي البطاقاتِ والقوائمَ
بكثافةٍ دنيا يُقرأ نصُّها معها فوق أيّ سطح مكتب (‏patches/mihrab-glass.css، ويقيسه L0). ‏insertCSS لا يمرّ بسياسة
أمان الصفحة، ويُعاد بعد كلّ تحميل (‏`dom-ready`).

## الأنواع — الإعداد ‏`mihrab.appearance.windowBackdrop`

- ‏`blur` (**الافتراض**، قرارُ المستخدم بعد القياس): زجاجُ النظام (‏Acrylic على ويندوز) يموّه ما خلفها — وعلى ويندوز يلزمه ‏١١ ‏22H2 فأحدث
  (البناء ‎22621‎): قبله لا مادّةَ، ولونٌ شفّافٌ بلا مادّة نافذةٌ سوداء، فيسقط إلى مُصمَتة. وتبقى النافذةُ بإطارها (‏thickFrame):
  تُحجَّم بالسحب، وتُكبَّر بالنقر المزدوج، ولها ظلّ، وF11 يدخل ويخرج (قِيس).
- ‏`clear` (اختيار): نافذةٌ ‏`transparent` يُرى ما خلفها صافيًا — على كلّ ويندوز. **وقيودُها هناك من Electron** (قِيست ووثّقها):
  بلا إطار ‏thickFrame، فلا تحجيمَ بسحب الحوافّ، ولا تكبيرَ بالنقر المزدوج أو قائمة النظام، ولا ظلّ؛ والشاشةُ الكاملةُ
  يحاكيها Electron بتغيير الحجم فيقول ‏`isFullScreen()` ‏false — فكان F11 يدخل ولا يخرج؛ فتحفظ الرقعةُ الحالَ بنفسها.
- ‏`none`: مُصمَتةٌ كالمنبع.

## على ماك [MAC-02]

النوعان يعملان بطريقٍ آخر، وقِيسا على macOS ‏15 و26 (arm64) بألوانٍ معلومةٍ خلف النافذة:
- ‏`blur`: مادّةُ النظام ‏`vibrancy`، وهي هنا ‏`fullscreen-ui`: يمرّ منها ‎6.3%‎ في الفجوة تحت شريط العنوان
  و‎7.8%‎ بين المحرّر وشريط النشاط، بالقدر نفسِه في السمتين؛ ومن ‏`under-window` ‏‎1.6–2.7%‎ — زجاجٌ لا يُلاحَظ. و‏`hud` مثلُها في
  الفاتحة وتزيد في الداكنة (‎7.1–9.4%‎)، وهي في ماك للألواح العائمة لا لخلفيّة نافذة. ولا شرطَ إصدار.
- ‏`clear`: ‏`transparent` كويندوز (لونٌ شفّافٌ بلا ‏`transparent` لا يُري شيئًا). و**لا قيودَ** كقيود ويندوز: التحجيمُ بالسحب،
  والتكبيرُ بالنقر المزدوج، والظلُّ، والشاشةُ الكاملةُ دخولًا وخروجًا، كلُّها تعمل. فحفظُ حال الشاشة الكاملة لويندوز وحده:
  ماك يعرف حالَه، وله حالٌ انتقاليّةٌ في المنبع (‏`transientIsNativeFullScreen`).
- و«تقليل الشفافية» في إعدادات النظام يعيد القشرةَ مُصمَتة، وذلك من ورقتنا لا من المنبع: كتلةُ الزجاج في mihrab-glass.css داخل
  ‏`@media (prefers-reduced-transparency: no-preference)`، والمنبعُ لا يتبع النظامَ افتراضًا (‏`workbench.reduceTransparency`).
- والنافذةُ غيرُ النشطة يسكن زجاجُها: سلوكُ ماك لكلّ تطبيق (‏`visualEffectState` الافتراضيّ ‏`followWindow`)، فيُترك.
- و‏`window.nativeTabs: true` أو ‏`window.nativeFullScreen: false` يفرضان الشريطَ الأصليَّ في المنبع، فلا زجاج.
- ووضعُ النظام (‏`nativeTheme`) واحدٌ للتطبيق كلِّه: نافذتان بسمتين مختلفتين لمساحتَي عملهما زجاجُهما بوضعٍ واحد (كويندوز).
- وتفعيلُ «زيادة التباين» والتطبيقُ مفتوح كان يبدّل السمةَ مرّتين حين يخالف وضعُ النظام السمةَ: المنبعُ يقرأ الداكنَ من
  ‏`shouldUseDarkColors`، و‏`auto` يفرضها ثمّ يقلبها إلى ‏`system` حين تُحفظ السمةُ العالية (قِيس في T171). ويُصلحه
  ‏build/patch_hc_system_theme.py: في ‏`auto` تأخذ السمةُ العاليةُ ‏`themeSource` عائلتِها
  (الداكنةُ ‏`dark` والفاتحةُ ‏`light`)، فلا يقلبه حفظُها إلى ‏`system`.
- والنافذةُ تُنشأ بلون السمة المحفوظ كالمنبع، وتشفّ بعد إعلان الواجهة جاهزيّتَها (‏`onDidSignalReady`) وإطارَي رسم: كانت تظهر
  عند الإقلاع لوحًا فارغًا يُرى خلفه سطحُ المكتب (العيبُ قِيس على 26، وفي ‏`clear` حتّى مع «تقليل الشفافية»). وتعود إليه مع كلّ تحميل،
  وعند انهيار الصفحة. ‏[T292] والمادّةُ في ‏`blur` تعود مع هذا الكشف (‏`setVibrancy`)، وتُنزَع قبل أوّل عرضٍ ومع كلّ تحميل: كانت
  تغطّي لونَ السمة، فتومض النافذةُ زجاجًا فارغًا ‎95–265‎ مللي ثانية قبل الواجهة، عند الإقلاع وعند إعادة الفتح (قِيس على 15 و26
  بالسمتين بـ‎60‎ لقطةً في الثانية؛ ولا وميضَ في ‏`clear`). والنافذةُ تُنشأ مع ذلك بمادّتها ثمّ تُنزَع حالًا: حين أُنشئت بلا
  مادّةٍ وأُضيفت مع الكشف وحدَه صار الزجاجُ مُصمَتًا بعد ظهوره بـ‎70–600‎ مللي ثانية، فلا يمرّ منه لونُ ما خلفه (قِيس على 15 و26
  بالسمتين، ولم يقع حين أُنشئت بها: النقطةُ بين المحرّر وشريط النشاط كما كانت قبل ‏[T292] إلى آخر التسجيل).
  ‏[MAC-03] وتُنزَع عند الانهيار (‏`setVibrancy(null)`) ثمّ يُكتب اللون: كانت رسالةُ الانهيار
  فوق زجاجٍ فارغٍ لا لونِ السمة (قِيس على 15 و26 في قياس MAC-02). ولا تعود المادّة: المنبعُ
  يهدم النافذةَ بعد الرسالة (‏`destroyWindow`)، وزرّا «إعادة فتح» و«نافذة جديدة» يفتحان نافذةً جديدةً بزجاجها.
  والإصلاحُ قِيس على 15.8.3 و26.7.3 (arm64): لونُ السمة الحاليّة خلف الرسالة كـ‏`clear`، و«نافذة جديدة» بزجاجها.
- وشريطُ العنوان المخصَّص على ماك لا يكتب ‏`frame: false` (‏`titleBarStyle: 'hidden'` وحده)، فشرطُه ‏`isMacintosh`؛
  والشريطُ الأصليُّ يردّه ‏`mihrabWindowBackdrop` نفسُه.

ويلزم تغييرَه إعادةُ تشغيل: النوعُ يُحدَّد عند إنشاء النافذة.

## أزرارُ النظام فوق الشريط

من اختار أزرارَ النظام (‏`window.controlsStyle: native`) يرسمها Electron طبقةً فوق الصفحة (‏`setTitleBarOverlay`) بلونٍ
ترسله الصفحة. والمنبعُ يجعله مُصمَتًا دائمًا (‏`titlebarPart.ts`: ‏`makeOpaque`)، ومسارُ التعتيم أثناء الحوار (‏`dimColor`)
يُسقط الشفافيّة — فكانت الأزرارُ كتلةً داكنةً فوق الزجاج (قِيست حيّةً: لا يمرّ منها شيء). فلنوافذ هذه الرقعة وحدها
لونُ الطبقة شفّافٌ (‏`MIHRAB_CLEAR_OVERLAY`) عند الإنشاء وفي كلّ تحديث، فيُرى تحتها ما في الصفحة: زجاجُ الشريط، وتعتيمُ
الحوار حين يُعتَّم، ولونُ الشريط المُصمَت بسمةٍ أخرى. ولونُ الرموز وتعتيمُه كالمنبع. وقِيس قبل الرقعة بإجبار اللون من
الصفحة: يمرّ من الأزرار ما يمرّ من فجوات الشريط مموَّهًا، ويبقى بعد المرور بالفأرة. ‏**وشكلُ التظليل** عند المرور
(مستطيلٌ بارتفاع الشريط، والإغلاقُ أحمر) يرسمه Electron ولا واجهةَ تغيّره: من أراد الحبّةَ فالأزرارُ المرسومة، وهي الافتراض.

‏[GP-04] **وبلا زجاج أيضًا** (‏`windowBackdrop: none`، أو ويندوز قبل ‎22H2‎): الطبقةُ شفّافةٌ على ويندوز لكلّ نافذة
(‏`mihrabClearOverlay`)، فيُرى تحت الأزرار شريطُ الصفحة نفسُه — تدرّجُ سمة محراب — لا مستطيلٌ مُصمَتٌ بلونٍ واحدٍ جنبَه.
وبمجموعةٍ لها (‏`mihrabOpaqueOverlayWindows`) لا بمجموعة الزجاج: تلك تُبقي خلفيّةَ النافذة شفّافةً أيضًا (حفظُ الألوان
يتخطّاها)، ونافذةٌ مُعتمةٌ فيها كانت تفقد لونَ خلفيّتها. ونافذةُ الوكلاء كالمنبع (تُسجَّل فيها)، ولينكس كالمنبع (لم يُقَس).
وتشمل النوافذَ المساعدة (المحرّرُ المنفصل): الشرطُ في ‏`updateWindowControls` نفسِه لا عند الإنشاء.

## الحدود (تُقال)

بشريط عنوانٍ مخصَّص وحده (الأصليُّ إطارٌ يرسمه النظام)، ولا لنافذة الوكلاء ولا للنوافذ المساعدة: الورقةُ لا تعرف
قشرتَها. وعلى لينكس والويب لا شيء — والمتغيّرُ غائبٌ فتبقى القشرةُ مُصمَتةً كما هي. وزجاجُ النظام يتبع وضعَ
النافذة لا السمة (قِيس على ويندوز وماك)، فافتراضُ ‏`window.systemColorTheme` عليهما ‏`auto`: وضعُ النافذة وضعُ السمة —
ويشمل حواراتِ النظام وقوائمَه في كلّ نوع (وعلى لينكس يبقى افتراضَ المنبع). وتغييرُ النوع يسأل أن يُعاد التشغيل
(‏relauncher)، كتغيير شريط العنوان.

والنافذةُ تُنشأ بلون السمة المحفوظة، ولا تصير شفّافةً إلّا بعد أن تُرسم الواجهة [T292 · T845]: فلا يُرى سطحُ المكتب من
خلالها في الإقلاع، ولا تبقى لوحًا رماديًّا (مادّةُ النظام بلا صفحةٍ فوقها) نحو ‎2.6‎ ثانية في أوّل تشغيل (التشغيلة 52459900997). وفي ‏blur يبقى منه ما قبل أوّل
إطارٍ يرسمه المتصفّح (قِيس ‎90–440‎ مللي ثانية في ثلاث تشغيلات، آخرُها 52480135750). وقِيس على Windows Server 2025 بـElectron 43.7.7 أنّ لونًا
مُصمَتًا يغطّي المادّةَ، وأنّ الشفافيّةَ تعود بعد نزعه في النوعين، وبعد التحجيم والتكبير وإعادة التحميل (التشغيلة 52454667501).
وتصير شفّافةً ولو بسمةٍ غير سمتَي محراب أو زجاجٍ مُطفأ: الصفحةُ عندئذٍ مُصمَتة (القشرةُ لا تشفّ إلّا بورقة الزجاج)، فلا يُرى ما خلف
النافذة إلّا في الحافّة المكشوفة أثناء التحجيم.

idempotent عبر الوسم mihrab-window-backdrop. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_window_backdrop.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-window-backdrop"

_W = "src/vs/platform/windows/electron-main/"

FILES = [
    (
        _W + "windows.ts",
        MARK,
        [
            (
                "import electron, { Display, Rectangle } from 'electron';\n",
                "import electron, { Display, Rectangle } from 'electron';\n"
                "import { release } from 'os'; // " + MARK + "\n",
                1,
            ),
            (
                "export function getAllWindowsExcludingOffscreen() {\n",
                "// " + MARK + ": نوافذُ محراب التي يُرى ما خلفها. يتخطّاها `updateBackgroundColor` كي لا يعيدها\n"
                "// مُصمَتة، وتُعلَم صفحتُها بمتغيّرٍ تقرؤه ورقةُ الزجاج (patches/mihrab-glass.css).\n"
                "export const mihrabBackdropWindows = new WeakSet<electron.BrowserWindow>();\n"
                "// The native window controls overlay of these windows: clear, so the glass title bar shows under it.\n"
                "export const MIHRAB_CLEAR_OVERLAY = '#00000000';\n"
                "// GP-04: on Windows the overlay is clear for every window, glass or not: the page draws the title bar under it\n"
                "// (Mihrab's gradient), and upstream's opaque colour (makeOpaque) was a solid block beside it. Its own set (not\n"
                "// mihrabBackdropWindows, which also keeps the window background transparent) holds the windows that stay upstream.\n"
                "export const mihrabOpaqueOverlayWindows = new WeakSet<electron.BrowserWindow>();\n"
                "export function mihrabClearOverlay(win: electron.BrowserWindow): boolean {\n"
                "	return mihrabBackdropWindows.has(win) || (isWindows && !mihrabOpaqueOverlayWindows.has(win));\n"
                "}\n"
                "export function mihrabBackdropCss(mode: 'blur' | 'clear'): string {\n"
                "	return `:root { --mihrab-window-backdrop: ${mode}; } html, body { background: transparent !important; }`;\n"
                "}\n"
                "\n"
                "/**\n"
                " * `mihrab.appearance.windowBackdrop`: `blur` (افتراضًا) زجاجُ النظام — على ويندوز Acrylic ‏(١١ 22H2+، وقبله مُصمَتة)؛\n"
                " * و`clear` نافذةٌ شفّافةٌ يُرى ما خلفها صافيًا — كلُّ ويندوز، بقيود Electron؛ و`none` مُصمَتة. وبشريط عنوانٍ مخصَّص وحده.\n"
                " * [MAC-02] وعلى ماك النوعان بلا شرط إصدار وبلا تلك القيود (‏blur مادّةُ vibrancy) — قِيس على 15 و26.\n"
                " */\n"
                "export function mihrabWindowBackdrop(configurationService: IConfigurationService): 'blur' | 'clear' | undefined {\n"
                "	if (!(isWindows || isMacintosh) || hasNativeTitlebar(configurationService)) {\n"
                "		return undefined;\n"
                "	}\n"
                "	const value = configurationService.getValue<unknown>('mihrab.appearance.windowBackdrop');\n"
                "	if (value === 'none') {\n"
                "		return undefined;\n"
                "	}\n"
                "	if (value === 'clear') {\n"
                "		return 'clear';\n"
                "	}\n"
                "	return isMacintosh || Number(release().split('.')[2]) >= 22621 ? 'blur' : undefined;\n"
                "}\n"
                "\n"
                "export function getAllWindowsExcludingOffscreen() {\n",
                1,
            ),
        ],
    ),
    (
        _W + "windowImpl.ts",
        MARK,
        [
            (
                "import { defaultBrowserWindowOptions, getAllWindowsExcludingOffscreen, IWindowsMainService, OpenContext, WindowStateValidator } from './windows.js';\n",
                "import { defaultBrowserWindowOptions, getAllWindowsExcludingOffscreen, IWindowsMainService, OpenContext, WindowStateValidator, mihrabBackdropCss, mihrabBackdropWindows, mihrabWindowBackdrop, MIHRAB_CLEAR_OVERLAY, mihrabClearOverlay, mihrabOpaqueOverlayWindows } from './windows.js'; // " + MARK + "\n",
                1,
            ),
            # أزرارُ النظام (‏`window.controlsStyle: native`): الصفحةُ ترسل لونَ الشريط مُصمَتًا دائمًا (‏titlebarPart.ts
            # يجعله ‏`makeOpaque`)، ومسارُ التعتيم (‏`dimColor`) يُسقط الشفافيّة — فكانت الأزرارُ كتلةً داكنةً فوق الزجاج
            # (قِيست: لا يمرّ منها شيء). ولونٌ شفّافٌ يُظهر ما تحت الطبقة من الصفحة: زجاجَ الشريط، وتعتيمَ الحوار حين
            # يُعتَّم. فلنوافذ الخلفيّة وحدها، في كلّ تحديث — ولونُ الرموز وتعتيمُه كالمنبع.
            (
                "				color: effectiveBackgroundColor?.trim() === '' ? undefined : effectiveBackgroundColor,\n",
                "				color: mihrabClearOverlay(win) ? MIHRAB_CLEAR_OVERLAY : effectiveBackgroundColor?.trim() === '' ? undefined : effectiveBackgroundColor, // " + MARK + "\n",
                1,
            ),
            (
                "			const options = instantiationService.invokeFunction(defaultBrowserWindowOptions, this.windowState, undefined, webPreferences);\n",
                "			const options = instantiationService.invokeFunction(defaultBrowserWindowOptions, this.windowState, undefined, webPreferences);\n"
                "			// " + MARK + ": نافذةٌ يُرى ما خلفها — صافيًا أو مموَّهًا بزجاج النظام (انظر windows.ts).\n"
                "			const mihrabBackdrop = !config.isSessionsWindow && (isMacintosh || options.frame === false) ? mihrabWindowBackdrop(configurationService) : undefined;\n"
                "			if (mihrabBackdrop === 'blur' && isMacintosh) {\n"
                "				options.vibrancy = 'fullscreen-ui'; // T292: وتُنزَع بعد الإنشاء حالًا حتّى الكشف (أدناه)؛ ومن غيرها هنا يصير الزجاجُ مُصمَتًا بعد ظهوره\n"
                "			} else if (mihrabBackdrop === 'blur') {\n"
                "				options.backgroundMaterial = 'acrylic';\n"
                "			} else if (mihrabBackdrop === 'clear') {\n"
                "				options.transparent = true;\n"
                "			}\n"
                "			if (mihrabBackdrop && typeof options.titleBarOverlay === 'object') {\n"
                "				options.titleBarOverlay.color = MIHRAB_CLEAR_OVERLAY; // " + MARK + ": native window controls on the glass, from creation\n"
                "			}\n",
                1,
            ),
            (
                "			this._win = new electron.BrowserWindow(options);\n"
                "			mark('code/didCreateCodeBrowserWindow');\n",
                "			this._win = new electron.BrowserWindow(options);\n"
                "			mark('code/didCreateCodeBrowserWindow');\n"
                "			if (mihrabBackdrop) {\n"
                "				const win = this._win;\n"
                "				mihrabBackdropWindows.add(win);\n"
                "				if (mihrabBackdrop === 'clear' && isWindows) {\n"
                "					this.mihrabEmulatedFullScreen = false;\n"
                "					// وما يدخلها أو يخرجها من غير طريقنا (ملءُ الشاشة لفيديو في صفحة، أو النظام) يُحفَظ أيضًا.\n"
                "					win.on('enter-full-screen', () => { this.mihrabEmulatedFullScreen = true; });\n"
                "					win.on('leave-full-screen', () => { this.mihrabEmulatedFullScreen = false; });\n"
                "				}\n"
                "				win.webContents.on('dom-ready', () => { void win.webContents.insertCSS(mihrabBackdropCss(mihrabBackdrop)); });\n"
                "				// MAC-02 · T845: بلون السمة حتّى تُرسم الواجهةُ ثمّ شفّافة — وإلّا ظهرت النافذةُ لحظةَ الإقلاع لوحًا فارغًا فوق سطح المكتب. وكذا إعادةُ التحميل.\n"
                "				const mihrabColour = (colour: string) => { if (!win.isDestroyed()) { win.setBackgroundColor(colour); } };\n"
                "				let mihrabLoads = 0; // ما وقع من تحميل: جاهزيّةُ صفحةٍ مضت لا تكشف التي بعدها (و‏isReady لا تفرّق بينهما)\n"
                "				const mihrabCover = () => {\n"
                "					mihrabLoads++;\n"
                "					// MAC-03: مادّةُ «مموَّهة» تغطّي اللون، فتُنزَع قبله (وعلى ويندوز يغطّيها اللون) — عند الانهيار ومع كلّ تحميل. ونزعُها قد يعيد لونًا قديمًا، فاللونُ بعده\n"
                "					if (mihrabBackdrop === 'blur' && isMacintosh && !win.isDestroyed()) { win.setVibrancy(null); }\n"
                "					mihrabColour(this.themeMainService.getBackgroundColor());\n"
                "				};\n"
                "				mihrabCover(); // T292: قبل أوّل عرض، وإلّا غطّت مادّةُ الإنشاء لونَ السمة فومضت زجاجًا فارغًا\n"
                "				win.webContents.on('did-navigate', mihrabCover); // لا ‏did-start-navigation: يقع لنقرةٍ على رابطٍ تُلغى أيضًا، فتبقى النافذةُ مُصمَتة\n"
                "				win.webContents.on('render-process-gone', mihrabCover); // ولا تعود المادّة: المنبعُ يهدم النافذةَ بعد رسالة الانهيار (destroyWindow)\n"
                "				this._register(this.onDidSignalReady(() => {\n"
                "					const load = mihrabLoads; // و‏executeJavaScript ينتظر أن يفرغ التحميل، فقد يتأخّر الزجاجُ ولا يسبق\n"
                "					win.webContents.executeJavaScript('new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(0))))').then(() => {\n"
                "						if (load === mihrabLoads) {\n"
                "							// T292: المادّةُ تعود هنا لا قبلُ: تغطّي اللونَ فيُرى زجاجٌ فارغٌ قبل الواجهة. وfullscreen-ui [MAC-02] لأنّ ما يمرّ من under-window لا يكاد يُرى\n"
                "							if (mihrabBackdrop === 'blur' && isMacintosh && !win.isDestroyed()) { win.setVibrancy('fullscreen-ui'); }\n"
                "							mihrabColour('#00000000');\n"
                "						}\n"
                "					}, () => { /* تعذّر تشغيلُه في الصفحة، فتبقى النافذةُ بلون السمة */ });\n"
                "				}));\n"
                "			}\n"
                "			if (config.isSessionsWindow) {\n"
                "				mihrabOpaqueOverlayWindows.add(this._win); // " + MARK + ": GP-04 — the Agents window keeps upstream's overlay\n"
                "			}\n",
                1,
            ),
            # الشاشةُ الكاملةُ لنافذةٍ شفّافة: Electron يحاكيها على ويندوز بتغيير الحجم (لا إطارَ ‏thickFrame) فيقول
            # ‏`isFullScreen()` ‏false وهي كاملة — فكان «تبديلُ الشاشة الكاملة» يطلب الدخولَ ثانيةً: F11 يدخل ولا يخرج (قِيس).
            # فالحالُ تُحفَظ عند طلبها وتُقرأ منها لهذه النوافذ وحدها؛ وغيرُها كما في المنبع.
            (
                "	private joinNativeFullScreenTransition: DeferredPromise<boolean> | undefined = undefined;\n",
                "	private joinNativeFullScreenTransition: DeferredPromise<boolean> | undefined = undefined;\n"
                "	// " + MARK + ": حالُ الشاشة الكاملة لنافذةٍ شفّافة (‏clear) على ويندوز — Electron يحاكيها فلا يعرفها.\n"
                "	protected mihrabEmulatedFullScreen: boolean | undefined = undefined;\n",
                1,
            ),
            (
                "		// Set fullscreen state\n",
                "		if (typeof this.mihrabEmulatedFullScreen === 'boolean') {\n"
                "			this.mihrabEmulatedFullScreen = fullscreen; // " + MARK + "\n"
                "		}\n"
                "\n"
                "		// Set fullscreen state\n",
                1,
            ),
            (
                "			return this.transientIsNativeFullScreen;\n"
                "		}\n",
                "			return this.transientIsNativeFullScreen;\n"
                "		}\n"
                "\n"
                "		if (typeof this.mihrabEmulatedFullScreen === 'boolean') {\n"
                "			return this.mihrabEmulatedFullScreen; // " + MARK + "\n"
                "		}\n",
                1,
            ),
        ],
    ),
    (
        "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts",
        MARK,
        [
            # زجاجُ النظام يتبع وضعَ النافذة (فاتحًا/داكنًا) لا السمة: قِيس خلف السمة الفاتحة والنظامُ داكن
            # فكان داكنًا (‎#363636–#929292‎) — نصٌّ داكنٌ فوق زجاجٍ داكن. و`auto` يجعل وضعَ النافذة وضعَ
            # السمة. ومن كتب غيرَه بقي له.
            (
                "('window.systemColorTheme', 'default');\n",
                "('window.systemColorTheme', isWindows || isMacintosh ? 'auto' : 'default'); // " + MARK + ": زجاجُ النظام بوضع السمة — ويندوز وماك\n",
                1,
            ),
            (
                "import { getAllWindowsExcludingOffscreen } from '../../windows/electron-main/windows.js';\n",
                "import { getAllWindowsExcludingOffscreen, mihrabBackdropWindows } from '../../windows/electron-main/windows.js'; // " + MARK + "\n",
                1,
            ),
            (
                "				window.setBackgroundColor(splash.colorInfo.background);\n",
                "				// " + MARK + ": نافذةٌ يُرى ما خلفها تبقى شفّافةَ اللون — وإلّا غطّى اللونُ ما خلفها بصمت.\n"
                "				if (!mihrabBackdropWindows.has(window)) {\n"
                "					window.setBackgroundColor(splash.colorInfo.background);\n"
                "				}\n",
                1,
            ),
        ],
    ),
    (
        "src/vs/workbench/services/themes/electron-browser/themes.contribution.ts",
        MARK,
        [
            (
                "import { isLinux } from '../../../../base/common/platform.js';\n",
                "import { isLinux, isMacintosh, isWindows } from '../../../../base/common/platform.js'; // " + MARK + "\n",
                1,
            ),
            (
                "\t\t\tdefault: 'default',\n\t\t\tincluded: !isLinux,\n",
                "\t\t\tdefault: isWindows || isMacintosh ? 'auto' : 'default', // " + MARK + ": يطابق افتراضَ themeMainServiceImpl (زجاجُ النظام بوضع السمة — ويندوز وماك)\n\t\t\tincluded: !isLinux,\n",
                1,
            ),
        ],
    ),
    # تغييرُ النوع يُسري عند إنشاء النافذة: فيُسأل المستخدمُ أن يعيد التشغيل كما يُسأل عن شريط العنوان —
    # وإلّا غيّر الخيارَ فلم يرَ شيئًا، ثمّ تغيّرت النافذةُ في تشغيلٍ لاحقٍ لا يربطه باختياره.
    (
        "src/vs/workbench/contrib/relauncher/browser/relauncher.contribution.ts",
        MARK,
        [
            (
                "\t\t'window.controlsStyle',\n",
                "\t\t'window.controlsStyle',\n"
                "\t\t'mihrab.appearance.windowBackdrop', // " + MARK + "\n",
                1,
            ),
            (
                "\tprivate readonly controlsStyle = new ChangeObserver('string');\n",
                "\tprivate readonly controlsStyle = new ChangeObserver('string');\n"
                "\tprivate readonly mihrabWindowBackdrop = new ChangeObserver('string'); // " + MARK + "\n",
                1,
            ),
            (
                "\t\t\tprocessChanged(!isMacintosh && this.controlsStyle.handleChange(config.window?.controlsStyle));\n",
                "\t\t\tprocessChanged(!isMacintosh && this.controlsStyle.handleChange(config.window?.controlsStyle));\n"
                "\n"
                "\t\t\t// " + MARK + ": Windows, macOS: نوعُ النافذة (يُحدَّد عند إنشائها). وغيابُه افتراضُه.\n"
                "\t\t\tprocessChanged(!isLinux && this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue<string>('mihrab.appearance.windowBackdrop') ?? 'blur'));\n",
                1,
            ),
        ],
    ),
]


def _read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def _write_atomic(path, text):
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _apply(root, relpath, mark, edits):
    """يطبّق تعديلات ملفٍّ واحد. يعيد True نجاحًا (أو تخطّيًا)، False إخفاقًا."""
    path = os.path.join(root, relpath.replace("/", os.sep))
    try:
        text = _read(path)
    except OSError as e:
        print(f"⚠️ تعذّر فتح {relpath}: {e}", file=sys.stderr)
        return False

    if mark in text:
        print(f"  ⏭️  {relpath} — مُرقَّع مسبقًا.")
        return True

    nl = "\r\n" if "\r\n" in text else "\n"
    for old, new, count in edits:
        old_nl = old.replace("\n", nl)
        found = text.count(old_nl)
        if found != count:
            print(f"⚠️ {relpath}: المرساة وُجدت {found} مرّة والمتوقَّع {count} — "
                  f"تغيّر المنبع؟\n   المرساة: {old.splitlines()[0][:100]}", file=sys.stderr)
            return False
        text = text.replace(old_nl, new.replace("\n", nl), count)

    try:
        _write_atomic(path, text)
    except OSError as e:
        print(f"⚠️ تعذّر كتابة {relpath}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {relpath}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_window_backdrop.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]
    ok = all([_apply(root, relpath, mark, edits) for relpath, mark, edits in FILES])
    if not ok:
        print("❌ رقعة شفافيّة النافذة لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رُقِّعت شفافيّةُ النافذة (زجاجُ النظام افتراضًا على ويندوز ١١ وماك).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
