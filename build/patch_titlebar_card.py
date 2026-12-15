#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: شريطُ العنوان يتّسع لبطاقةٍ عائمةٍ بفجوة البطاقات فوقها وتحتها مع سمتَي محراب — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل كلَّ لوحةٍ بطاقةً عائمةً بينها وبين جارتها وحافّةِ النافذة
فجوةُ البطاقات (‎10px‎، ‏build/patch_floating_gap.py). وشريطُ العنوان (القسم 4) حبّةٌ زجاجيّةٌ ارتفاعُها كحبّة شريط
الحالة (‎28px‎). لكنّ ارتفاعَ الشريط مكتوبٌ في الشيفرة (‏`DEFAULT_CUSTOM_TITLEBAR_HEIGHT = 35`، ‏window.ts) والبطاقاتُ
تبدأ تحته مباشرةً: حبّةٌ داخلَ ‎35px‎ تترك تحتها ‎5px‎ فقط بينما كلُّ فجوةٍ سواها ‎10‎ — فتبدو ملتصقةً بالبطاقات لا
عائمة (مراجعةُ التجربة، القسم 2 ثمّ 4). فالشريطُ مع سمتَي محراب **فجوةٌ + ‎28‎ + فجوة = ‎48px‎**.

## لماذا رُقعةُ نواة لا ورقةُ أنماط

الارتفاعُ يقرّره `minimumHeight`/`maximumHeight` للجزء في الشبكة، لا CSS. ويتبعه تلقائيًّا ما يقرؤه من الشبكة:
‏`NativeTitlebarPart.layout` يُبلغ العمليّةَ الرئيسيّة بالارتفاع الجديد عند كلّ تغيّر (‏`useWindowControlsOverlay` صادقةٌ
على macOS مع الشريط المخصّص)، فتتبعه **أزرارُ النافذة على ويندوز ولينكس** (‏`setTitleBarOverlay`) و**إشاراتُ المرور
في macOS** (‏`setWindowButtonPosition` ← ‏`getMacOSWindowControlsPosition`، ‏windowImpl.ts). فلا رقعةَ هناك. (ومع ‏build/patch_glass_window_controls.py يرسم المحرّرُ أزرارَ ويندوز ولينكس افتراضًا، فلا طبقةَ
إلّا لمن اختار ‏`window.controlsStyle: native`.)

وكذلك **شريطُ الحالة** (‏`StatusbarPart.floatingBottomPadding`): حبّتُه بارتفاع حبّة العنوان وتحتها فجوةُ البطاقات إلى
حافّة النافذة — كان ارتفاعُه ‎22 + 6‎ فتلامس حبّتُه الحافّة.

**وصنفٌ تضعه الشيفرةُ على الجزأين** (‏`mihrab-titlebar-card`، ‏`mihrab-statusbar-card`) حين يكون الارتفاعُ ارتفاعَ
محراب، والورقةُ تتعلّق به: فلا تفترق الحبّةُ المرسومة عن الارتفاع المحجوز أبدًا — النوافذُ المساعدة تنسخ أصنافَ
القشرة (‏`auxiliaryWindowService`) لكنّ شريطَها بارتفاع المنبع، فبلا الصنف تُرسم فيها حبّةٌ ‎15px‎.

## كيف — على ما دمجه القسم 2ب

‏(١) ‏`layoutService.ts`: ‏`getMihrabTitlebarHeight()` — ‏`2 × MIHRAB_FLOATING_PANEL_MARGIN + 28` حين تكون الواجهةُ
    الحديثةُ مفعّلةً بغير الكثافة المضغوطة والسمةُ سمةَ محراب (‏`isMihrabFloatingGap`، رقعةُ الفجوة)، وإلّا `undefined`.
‏(٢) ‏`titlebarPart.ts` (المتصفّح): ‏`minimumHeight` يأخذ الأكبرَ منه ومن ارتفاع المنبع، للشريط الرئيسيّ وحده
    (النوافذُ المساعدة بلا بطاقات)؛ ويُبلغ الشبكةَ (‏`_onDidChange`) حين يتغيّر مع السمة أو الإعدادات — كما يفعل
    المنبعُ حين يُظهر مركزَ الأوامر أو يخفيه — ويضع الصنف.
‏(٣) ‏`titlebarPart.ts` (‏electron-browser): فرعُ macOS في `minimumHeight`.
‏(٤) ‏`statusbarPart.ts`: الحشوةُ السفلى ‏`(28 − 22) + فجوة` للشريط الرئيسيّ مع ارتفاع محراب، والصنف، وإبلاغُ الشبكة مع
    السمة (المنبعُ يُبلغها مع الإعدادات).

**تتطلّب رقعةَ الفجوة قبلها** (‏`PATCHER_PREREQUISITES`، وL1 يطبّقها قبلها)، ويُرفَض الترقيعُ بدونها.

## الحدود

- **الإشعاراتُ في الأعلى** (‏`workbench.notifications.position: top-right`، غيرُ الافتراض) تُزاح بارتفاع المنبع
  (‏notificationsCenter/Toasts: ‏`DEFAULT_CUSTOM_TITLEBAR_HEIGHT`) فتعلو حافّتُها الشريطَ الأطول بـ‎13px‎. ولا تُحسب إلّا
  عند تغيّر الإعداد أو ظهور الشريط، لا مع السمة — فإصلاحُها رقعةٌ ومستمعٌ آخران لإعدادٍ غير افتراضيّ.
- **ارتفاعُ أزرار النافذة المحفوظ** (‏`windowControlHeight`، ‏windowImpl.ts) مفتاحٌ واحدٌ لكلّ النوافذ: ‎48‎ للرئيسيّة و‎35‎
  للمساعدة. فإن رُسمت مساعدةٌ آخرًا ثمّ أُعيد التشغيل بدأت أزرارُ الرئيسيّة بارتفاع المساعدة ثمّ تتبع الشريطَ عند أوّل رسم.
- **شاشةُ البدء في مسارها الاحتياطيّ** (أوّلُ تشغيلٍ بلا حدودٍ محفوظة) ترسم الشريطَ بارتفاع المنبع، ثمّ يطول عند
  أوّل رسم — قفزةٌ مرّةً واحدة كفجوة القسم 2ب. وشريطُ الحالة كذلك: يُرسم فيها بارتفاع المنبع ثمّ يصير ‎38‎ (حبّةٌ وفجوة).
- **بلا زجاج** (شفافيّةٌ مخفَّضة، أو بلا ‏`backdrop-filter`) يبقى الشريطُ ‎48px‎ بلا حبّة: طبقتُها زجاجٌ فهي خلف بوّابته،
  أمّا حبّةُ شريط الحالة فشكلٌ لا زجاج فتبقى (ورقةُ الزجاج ٨ب). وتحت «الألوان المفروضة» شريطُ الحالة كتلةٌ ‎38px‎: يفرض
  النظامُ لونَ الحدّ الشفّاف.
- **إزاحةُ الإشعارات فوق حبّة الحالة ثابتة** (‎44/48px‎): متغيّرُ حجم خطّ الشريط على عنصره لا يبلغ أخاه — فبخطٍّ أكبر من
  الافتراض (‏`workbench.statusBar.experimental.fontSize`) تقترب منها. والحبّةُ نفسُها وحشوتُها تتبعانه. وتُقاس المنبثقاتُ
  في L3 بما تقرّره الأوراقُ لحاويتها (لا تُنشأ قبل أوّل إشعار)، لا بمنبثقةٍ مرسومة.
- **إطارُ تركيز شريط الحالة** (أمرُ «تركيز شريط الحالة»، ‏`[tabindex]:focus` العامّ) يُرسم حول صندوق العنصر كلِّه، أي حول
  الحدّ الشفّاف على ‎10px‎ خارج الحبّة — سابقٌ لهذا القسم.
- **‏`:has(.mihrab-statusbar-card)` على جذر المنضدة** (إزاحةُ الإشعارات ومحاذاتُها) يُعاد تقييمُه مع تغيّر أصناف ما تحته؛
  كلفةٌ صغيرةٌ مقبولة — صنفٌ على القشرة تضعه الشيفرة أرخص، ويُؤجَّل لرقعةٍ أخرى.
- **التصغير** (تكبيرٌ دون الصفر): الشريطُ «مضادُّ التكبير» يبقى ‎48‎ بكسلًا فعليًّا وشريطُ الحالة يصغر مع الصفحة، فحبّةُ
  العنوان أطولُ في الصفحة من حبّة الحالة (‎37.6‎ مقابل ‎28‎ بتصغيرٍ واحد) — سلوكُ المنبع لشريط العنوان، لا يُعالَج هنا.
- **لا واجهةَ يساريّة**: محاذاةُ الإشعارات بحافّة البطاقات (القاعدة 45) وحشوةُ عنوان المركز (القاعدة 46) في ورقة الاتّجاه
  وحدها — والمنضدةُ يمينيّةٌ دائمًا أيًّا كانت لغةُ الواجهة (‏`dir="rtl"` بلا شرط، ‏build/patch_workbench_rtl.py).
- **macOS** قِيس على 15.8 والشريطُ بارتفاع ‎48‎: إشاراتُ المرور ‎[16, 72]‎ من حافّة النافذة، يسارًا، ويمينًا حين تكون لغةُ
  النظام عربيّة؛ والحبّةُ بينها وبين الإشارات ‎8px‎ في الحالتين. وحجزُ مكان الإشارات في
  build/patch_mac_traffic_lights.py، وجهةُ الحبّة في القاعدة 50 من ورقة الاتّجاه.
- **لينكس لم يُقَس حيًّا**: الحجزُ بشروط المنبع (‎138‎ للأزرار المرسومة، و‏`env()` لطبقة النظام) مقروءٌ لا مقيس.
- الكثافةُ المضغوطةُ وسمتا التباين العالي والسماتُ الأخرى على ارتفاع المنبع.
- **التعليقاتُ المُدرَجة في ملفّات المنبع ASCII وحدَها** (فحصُ hygiene في المنبع).

idempotent عبر الوسم mihrab-titlebar-card. كتابةٌ تُسترجَع إن فشلت في المنتصف. Python 3.12-آمن.
الاستعمال: python patch_titlebar_card.py <جذر شجرة vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))

MARK = "mihrab-titlebar-card"
# ارتفاعُ الحبّة: ارتفاعُ شريط الحالة نفسُه (‎28px‎)، فيتقابل طرفا النافذة (مراجعةُ التجربة).
CARD_PX = 28

LAYOUT_REL = "src/vs/workbench/services/layout/browser/layoutService.ts"
BROWSER_REL = "src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"
NATIVE_REL = "src/vs/workbench/electron-browser/parts/titlebar/titlebarPart.ts"
STATUSBAR_REL = "src/vs/workbench/browser/parts/statusbar/statusbarPart.ts"

# الصنفان اللذان تتعلّق بهما الورقة (patches/mihrab-glass.css، القسمان ٧ و٨).
TITLEBAR_CLASS = "mihrab-titlebar-card"
STATUSBAR_CLASS = "mihrab-statusbar-card"

# مرساةُ دالّة الهامش **بعد** رقعة الفجوة (‏isMihrabFloatingGap فيها): بدونها لا تُصرَّف الشيفرة.
GAP_MARGIN_FN = (
    "export function getFloatingPanelMargin(layoutService: IWorkbenchLayoutService): number {\n"
    "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_MARGIN : isMihrabFloatingGap(layoutService) ? MIHRAB_FLOATING_PANEL_MARGIN : FLOATING_PANEL_MARGIN;\n"
    "}\n")


def _edits():
    C = str(CARD_PX)
    layout = [(GAP_MARGIN_FN, GAP_MARGIN_FN + "\n"
        "// " + MARK + ": with the Mihrab colour themes the title bar holds a " + C + "px pill card with the card gap\n"
        "// above and below it, so it is taller than upstream; undefined keeps the upstream height.\n"
        "export const MIHRAB_TITLEBAR_CARD_HEIGHT = " + C + ";\n"
        "export function getMihrabTitlebarHeight(layoutService: IWorkbenchLayoutService): number | undefined {\n"
        "\treturn layoutService.isFloatingPanelsEnabled() && !layoutService.isModernUICompact() && isMihrabFloatingGap(layoutService)\n"
        "\t\t? 2 * MIHRAB_FLOATING_PANEL_MARGIN + MIHRAB_TITLEBAR_CARD_HEIGHT\n"
        "\t\t: undefined;\n"
        "}\n", 1)]

    browser = [
        ("import { Parts, IWorkbenchLayoutService, ActivityBarPosition, LayoutSettings, EditorActionsLocation, EditorTabsMode } from '../../../services/layout/browser/layoutService.js';\n",
         "import { Parts, IWorkbenchLayoutService, ActivityBarPosition, LayoutSettings, EditorActionsLocation, EditorTabsMode, getMihrabTitlebarHeight } from '../../../services/layout/browser/layoutService.js'; // " + MARK + "\n", 1),
        ("\t\tif (wcoEnabled) {\n"
         "\t\t\tvalue = Math.max(value, getWCOTitlebarAreaRect(getWindow(this.element))?.height ?? 0);\n"
         "\t\t}\n"
         "\n"
         "\t\treturn value / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);\n"
         "\t}\n"
         "\n"
         "\tget maximumHeight(): number { return this.minimumHeight; }\n",
         "\t\tif (wcoEnabled) {\n"
         "\t\t\tvalue = Math.max(value, getWCOTitlebarAreaRect(getWindow(this.element))?.height ?? 0);\n"
         "\t\t}\n"
         "\t\tvalue = Math.max(value, this.mihrabTitlebarHeight ?? 0); // " + MARK + "\n"
         "\n"
         "\t\treturn value / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);\n"
         "\t}\n"
         "\n"
         "\tget maximumHeight(): number { return this.minimumHeight; }\n"
         "\n"
         "\t// " + MARK + ": the main title bar only (auxiliary windows have no floating cards).\n"
         "\tprotected get mihrabTitlebarHeight(): number | undefined {\n"
         "\t\treturn this.isAuxiliary ? undefined : getMihrabTitlebarHeight(this.layoutService);\n"
         "\t}\n", 1),
        ("\t\tthis._register(this.configurationService.onDidChangeConfiguration(e => this.onConfigurationChanged(e)));\n",
         "\t\tthis._register(this.configurationService.onDidChangeConfiguration(e => this.onConfigurationChanged(e)));\n"
         "\n"
         "\t\t// " + MARK + ": the title bar height follows the colour theme and the modern UI settings; tell the\n"
         "\t\t// grid when it changes, as upstream does when the command center is shown or hidden.\n"
         "\t\tif (!this.isAuxiliary) {\n"
         "\t\t\tlet mihrabTitlebarHeight = this.mihrabTitlebarHeight;\n"
         "\t\t\tconst onMihrabTitlebarHeight = () => {\n"
         "\t\t\t\tconst height = this.mihrabTitlebarHeight;\n"
         "\t\t\t\tthis.element?.classList.toggle('" + TITLEBAR_CLASS + "', height !== undefined);\n"
         "\t\t\t\tif (height !== mihrabTitlebarHeight) {\n"
         "\t\t\t\t\tmihrabTitlebarHeight = height;\n"
         "\t\t\t\t\tthis._onDidChange.fire(undefined);\n"
         "\t\t\t\t}\n"
         "\t\t\t};\n"
         "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabTitlebarHeight));\n"
         "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabTitlebarHeight));\n"
         "\t\t}\n", 1),
        ("\toverride updateStyles(): void {\n"
         "\t\tsuper.updateStyles();\n"
         "\n"
         "\t\t// Part container\n"
         "\t\tif (this.element) {\n",
         "\toverride updateStyles(): void {\n"
         "\t\tsuper.updateStyles();\n"
         "\n"
         "\t\t// Part container\n"
         "\t\tif (this.element) {\n"
         "\t\t\tthis.element.classList.toggle('" + TITLEBAR_CLASS + "', this.mihrabTitlebarHeight !== undefined); // " + MARK + "\n", 1),
    ]

    native = [
        ("\t\treturn (this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize) / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);\n",
         "\t\treturn Math.max(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize, this.mihrabTitlebarHeight ?? 0) / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1); // " + MARK + "\n", 1),
    ]

    statusbar = [
        ("import { Parts, IWorkbenchLayoutService, LayoutSettings } from '../../../services/layout/browser/layoutService.js';\n",
         "import { Parts, IWorkbenchLayoutService, LayoutSettings, getMihrabTitlebarHeight, MIHRAB_TITLEBAR_CARD_HEIGHT, MIHRAB_FLOATING_PANEL_MARGIN } from '../../../services/layout/browser/layoutService.js'; // " + MARK + "\n", 1),
        ("\tprivate get floatingBottomPadding(): number {\n"
         "\t\tif (this.getId() !== Parts.STATUSBAR_PART || !this.layoutService.isFloatingPanelsEnabled()) {\n"
         "\t\t\treturn 0;\n"
         "\t\t}\n",
         "\t// " + MARK + ": with the Mihrab colour themes the main status bar is a pill as tall as the title bar pill,\n"
         "\t// with the card gap below it to the window edge.\n"
         "\tprivate get mihrabStatusbarCard(): boolean {\n"
         "\t\treturn this.getId() === Parts.STATUSBAR_PART && getMihrabTitlebarHeight(this.layoutService) !== undefined;\n"
         "\t}\n"
         "\n"
         "\tprivate get floatingBottomPadding(): number {\n"
         "\t\tif (this.getId() !== Parts.STATUSBAR_PART || !this.layoutService.isFloatingPanelsEnabled()) {\n"
         "\t\t\treturn 0;\n"
         "\t\t}\n"
         "\t\tif (this.mihrabStatusbarCard) {\n"
         "\t\t\treturn Math.max(MIHRAB_TITLEBAR_CARD_HEIGHT - StatusbarPart.HEIGHT, 0) + MIHRAB_FLOATING_PANEL_MARGIN; // " + MARK + "\n"
         "\t\t}\n", 1),
        ("\t\t\t\tif (this.element) {\n"
         "\t\t\t\t\tthis.updateStyles();\n"
         "\t\t\t\t}\n"
         "\t\t\t}\n"
         "\t\t}));\n"
         "\t}\n",
         "\t\t\t\tif (this.element) {\n"
         "\t\t\t\t\tthis.updateStyles();\n"
         "\t\t\t\t}\n"
         "\t\t\t}\n"
         "\t\t}));\n"
         "\n"
         "\t\t// " + MARK + ": the pill follows the colour theme and the modern UI settings; tell the grid\n"
         "\t\t// when it changes. Both events update the remembered state, so no change is missed.\n"
         "\t\tif (this.getId() === Parts.STATUSBAR_PART) {\n"
         "\t\t\tlet mihrabStatusbarCard = this.mihrabStatusbarCard;\n"
         "\t\t\tconst onMihrabStatusbarCard = () => {\n"
         "\t\t\t\tconst card = this.mihrabStatusbarCard;\n"
         "\t\t\t\tthis.element?.classList.toggle('" + STATUSBAR_CLASS + "', card);\n"
         "\t\t\t\tif (card !== mihrabStatusbarCard) {\n"
         "\t\t\t\t\tmihrabStatusbarCard = card;\n"
         "\t\t\t\t\tthis._onDidChange.fire(undefined);\n"
         "\t\t\t\t}\n"
         "\t\t\t};\n"
         "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabStatusbarCard));\n"
         "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabStatusbarCard));\n"
         "\t\t}\n"
         "\t}\n", 1),
        ("\toverride updateStyles(): void {\n"
         "\t\tsuper.updateStyles();\n"
         "\n"
         "\t\tconst container = assertReturnsDefined(this.getContainer());\n",
         "\toverride updateStyles(): void {\n"
         "\t\tsuper.updateStyles();\n"
         "\n"
         "\t\tconst container = assertReturnsDefined(this.getContainer());\n"
         "\t\tcontainer.classList.toggle('" + STATUSBAR_CLASS + "', this.mihrabStatusbarCard); // " + MARK + "\n", 1),
    ]
    return [(LAYOUT_REL, layout), (BROWSER_REL, browser), (NATIVE_REL, native), (STATUSBAR_REL, statusbar)]


# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [(rel, MARK, edits) for rel, edits in _edits()]


def fail(msg):
    print("⚠️ " + msg, file=sys.stderr)
    return 1


def main(tree):
    pending = []
    for rel, mark, edits in FILES:
        path = os.path.join(tree, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return fail("تعذّر فتح " + path + ": " + str(e))
        if mark in text:
            continue
        # ‏isMihrabFloatingGap وMIHRAB_FLOATING_PANEL_MARGIN من رقعة الفجوة: بدونها لا تُصرَّف الشيفرة.
        if rel == LAYOUT_REL and "export function isMihrabFloatingGap(" not in text:
            return fail(rel + ": لا isMihrabFloatingGap — طبّق patch_floating_gap.py قبل هذه الرقعة.")
        nl = "\r\n" if "\r\n" in text else "\n"
        for anchor, replacement, count in edits:
            a = anchor.replace("\n", nl)
            n = text.count(a)
            if n != count:
                return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا " + str(count) + " في "
                            + rel + " — تغيّر المنبع.")
            text = text.replace(a, replacement.replace("\n", nl), count)
        pending.append((path, text))

    # المراسي كلُّها تحقّقت قبل أيّ كتابة؛ وكتابةٌ تفشل في المنتصف تُسترجَع معها ما كُتب: دالّةٌ تُستورَد ولا تُعرَّف
    # لا تُصرَّف.
    written = []
    for path, text in pending:
        tmp = path + ".tmp"
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                original = f.read()
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
            written.append((path, original))
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            for p, orig in written:
                try:
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(orig)
                except OSError:
                    pass
            return fail("تعذّر كتابة " + path + ": " + str(e) + " — استُرجع ما كُتب قبله.")

    if not pending:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    print("✅ شريطا العنوان والحالة يتّسعان لحبّتين بفجوة البطاقات مع سمتَي محراب (" + str(len(pending)) + " ملفّات).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_titlebar_card.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
