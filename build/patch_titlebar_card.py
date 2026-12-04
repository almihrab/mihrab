#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: شريطُ العنوان يتّسع لبطاقةٍ عائمةٍ بفجوة البطاقات فوقها وتحتها مع سمتَي محراب — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل كلَّ لوحةٍ بطاقةً عائمةً بينها وبين جارتها وحافّةِ النافذة
فجوةُ البطاقات (‎10px‎، ‏build/patch_floating_gap.py). وشريطُ العنوان (القسم 4) حبّةٌ زجاجيّةٌ ارتفاعُها كحبّة شريط
الحالة (‎28px‎). لكنّ ارتفاعَ الشريط مكتوبٌ في الشيفرة (‏`DEFAULT_CUSTOM_TITLEBAR_HEIGHT = 35`، ‏window.ts) والبطاقاتُ
تبدأ تحته مباشرةً: حبّةٌ داخلَ ‎35px‎ تترك تحتها ‎5px‎ فقط بينما كلُّ فجوةٍ سواها ‎10‎ — فتبدو ملتصقةً بالبطاقات لا
عائمة (مراجعةُ سالي، القسم 2 ثمّ 4). فالشريطُ مع سمتَي محراب **فجوةٌ + ‎28‎ + فجوة = ‎48px‎**.

## لماذا رُقعةُ نواة لا ورقةُ أنماط

الارتفاعُ يقرّره `minimumHeight`/`maximumHeight` للجزء في الشبكة، لا CSS. ويتبعه تلقائيًّا ما يقرؤه من الشبكة:
  - **أزرارُ النافذة الأصليّة على ويندوز ولينكس** (‏Window Controls Overlay): ‏`NativeTitlebarPart.layout` يُبلغ العمليّةَ
    الرئيسيّة بالارتفاع الجديد عند كلّ تغيّر، وهي تحفظه لبدء التشغيل التالي (‏windowImpl.ts). فلا رقعةَ هناك.
  - **macOS**: المنبعُ لا يحرّك إشاراتِ المرور في المنضدة (تبقى في موضع النظام). فالرقعةُ تُبلغ العمليّةَ الرئيسيّة
    بالارتفاع حين يكون شريطُ محراب الأطول قائمًا، فتتوسّطه الإشاراتُ (‏`getMacOSWindowControlsPosition`)؛ وحين يعود
    الارتفاعُ إلى المنبع تُبلغها به مرّةً فتتوسّط الشريطَ المنبعيّ، ثمّ تكفّ.

## كيف — على ما دمجه القسم 2ب

‏(١) ‏`layoutService.ts`: ‏`getMihrabTitlebarHeight()` — ‏`2 × MIHRAB_FLOATING_PANEL_MARGIN + 28` حين تكون الواجهةُ
    الحديثةُ مفعّلةً بغير الكثافة المضغوطة والسمةُ سمةَ محراب (‏`isMihrabFloatingGap`، رقعةُ الفجوة)، وإلّا `undefined`.
‏(٢) ‏`titlebarPart.ts` (المتصفّح): ‏`minimumHeight` يأخذ الأكبرَ منه ومن ارتفاع المنبع، للشريط الرئيسيّ وحده
    (النوافذُ المساعدة بلا بطاقات)؛ ويُبلغ الشبكةَ (‏`_onDidChange`) حين يتغيّر مع السمة أو الإعدادات — كما يفعل
    المنبعُ حين يُظهر مركزَ الأوامر أو يخفيه.
‏(٣) ‏`titlebarPart.ts` (‏electron-browser): فرعُ macOS في `minimumHeight`، وإشاراتُ المرور في `layout`.

**تتطلّب رقعةَ الفجوة قبلها** (‏`PATCHER_PREREQUISITES`، وL1 يطبّقها قبلها)، ويُرفَض الترقيعُ بدونها.

## الحدود

- **الإشعاراتُ في الأعلى** (‏`workbench.notifications.position: top-right`، غيرُ الافتراض) تُزاح بارتفاع المنبع
  (‏notificationsCenter/Toasts: ‏`DEFAULT_CUSTOM_TITLEBAR_HEIGHT`) فتعلو حافّتُها الشريطَ الأطول بـ‎13px‎.
- **شاشةُ البدء في مسارها الاحتياطيّ** (أوّلُ تشغيلٍ بلا حدودٍ محفوظة) ترسم الشريطَ بارتفاع المنبع، ثمّ يطول عند
  أوّل رسم — قفزةٌ مرّةً واحدة كفجوة القسم 2ب.
- **macOS بعد العودة إلى سمةٍ أخرى**: تتوسّط الإشاراتُ الشريطَ المنبعيّ (‏`getMacOSWindowControlsPosition`) لا موضعَ
  النظام بعينه، إلى إعادة التشغيل. ولم يُقَس macOS حيًّا.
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
# ارتفاعُ الحبّة: ارتفاعُ شريط الحالة نفسُه (‎28px‎)، فيتقابل طرفا النافذة (مراجعةُ سالي).
CARD_PX = 28

LAYOUT_REL = "src/vs/workbench/services/layout/browser/layoutService.ts"
BROWSER_REL = "src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"
NATIVE_REL = "src/vs/workbench/electron-browser/parts/titlebar/titlebarPart.ts"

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
         "\t\tlet mihrabTitlebarHeight = this.mihrabTitlebarHeight;\n"
         "\t\tconst onMihrabTitlebarHeight = () => {\n"
         "\t\t\tconst height = this.mihrabTitlebarHeight;\n"
         "\t\t\tif (height !== mihrabTitlebarHeight) {\n"
         "\t\t\t\tmihrabTitlebarHeight = height;\n"
         "\t\t\t\tthis._onDidChange.fire(undefined);\n"
         "\t\t\t}\n"
         "\t\t};\n"
         "\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabTitlebarHeight));\n"
         "\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabTitlebarHeight));\n", 1),
    ]

    native = [
        ("\t\treturn (this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize) / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);\n",
         "\t\treturn Math.max(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize, this.mihrabTitlebarHeight ?? 0) / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1); // " + MARK + "\n", 1),
        ("\tprivate tahoeOrNewer: boolean;\n",
         "\tprivate tahoeOrNewer: boolean;\n"
         "\tprivate mihrabTrafficLightsHeight: number | undefined; // " + MARK + "\n", 1),
        ("\toverride layout(width: number, height: number): void {\n"
         "\t\tsuper.layout(width, height);\n"
         "\n",
         "\toverride layout(width: number, height: number): void {\n"
         "\t\tsuper.layout(width, height);\n"
         "\n"
         "\t\t// " + MARK + ": macOS keeps the traffic lights at the native position; centre them in the taller\n"
         "\t\t// Mihrab title bar (custom title bar only), and once back on the upstream height centre them in it and stop.\n"
         "\t\tif (isMacintosh && !hasNativeTitlebar(this.configurationService)) {\n"
         "\t\t\tconst mihrab = this.mihrabTitlebarHeight !== undefined;\n"
         "\t\t\tconst newHeight = Math.round(height * getZoomFactor(getWindow(this.element)));\n"
         "\t\t\tif ((mihrab || this.mihrabTrafficLightsHeight !== undefined) && newHeight !== this.mihrabTrafficLightsHeight) {\n"
         "\t\t\t\tthis.mihrabTrafficLightsHeight = mihrab ? newHeight : undefined;\n"
         "\t\t\t\tthis.nativeHostService.updateWindowControls({ targetWindowId: getWindowId(getWindow(this.element)), height: newHeight });\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\n", 1),
    ]
    return [(LAYOUT_REL, layout), (BROWSER_REL, browser), (NATIVE_REL, native)]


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
    print("✅ شريطُ العنوان يتّسع لبطاقةٍ بفجوة البطاقات مع سمتَي محراب (" + str(len(pending)) + " ملفّات).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_titlebar_card.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
