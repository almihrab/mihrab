#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: الفجوةُ بين البطاقات العائمة ‎10px‎ مع سمتَي محراب، و‎4px‎ (المنبع) مع غيرهما — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل القشرةَ حيّةً — توهّجاتٌ من ألوان
السمة — ويريد أن تُرى بين البطاقات. والفجوةُ المنبعيّة ‎4px‎ خيطٌ لا يُرى فيه شيءٌ من ذلك،
والتصميمُ يفصل البطاقاتِ بـ‎10px‎. **وهو تصميمُ سمتَي محراب لا تصميمُ المحرّر**: من اختار سمةً
أخرى لا قشرةَ حيّةً فيها، فلا يخسر ‎24–30px‎ عرضًا بلا مقابل (القسم 2ب — كانت الفجوةُ في
القسم 2 ثابتًا ‎10‎ في كلّ السمات).

## لماذا رُقعةُ نواة لا ورقةُ أنماط

المنبعُ لا يرسم الفجوةَ بالـCSS وحده: كلُّ بطاقةٍ **تُنقِص محتواها في الشيفرة** بمقدار الهامش،
ويقرأ الجميعُ الرقمَ من دالّتين في `layoutService.ts`: ‏`getFloatingPanelMargin` و
`getFloatingPanelOuterMargin` (قِيس: كلُّ المستهلكين يمرّون بهما — مراجعة الشيفرة). فلو كبّرنا الهامشَ
في الورقة وحدها لفاض المحتوى عن بطاقته.

## كيف — على سابقة الكثافة المضغوطة

الدالّتان تقرآن حالةً وقتَ التشغيل أصلًا (‏`isModernUICompact()`). فنضيف شرطًا ثالثًا بالطريقة
نفسها: **الحاويةُ الرئيسة تحمل صنفَ إحدى سمتَي محراب**. وهي الأصنافُ التي يضعها المنبعُ
(‏`workbenchThemeService.applyTheme`) على `mainContainer` **قبل** أن يطلق `onDidColorThemeChange`،
والتي تبوّب بها ورقةُ الزجاج نفسُها. فلا صنفَ نضعه نحن، ولا ترتيبَ بين المستمعين.

المواضعُ السبعة، تُغيَّر معًا أو لا تُغيَّر (يُتحقَّق من مراسيها كلِّها قبل كتابة أيٍّ منها):
1. ‏`layoutService.ts`: ‏`MIHRAB_FLOATING_PANEL_MARGIN` و`isMihrabFloatingGap()`، والدالّتان
   ‏`compact ? 0 : (mihrab ? 10 : 4)`. والثابتُ `FLOATING_PANEL_MARGIN = 4` لا يُمسّ.
2. ‏`floatingPanels.css`: كتلةُ المنبع (‏4px) لا تُمسّ؛ تليها كتلةٌ بالأصناف نفسها ‎10px‎.
3. ‏`layout.ts`: عند تبديل السمة، إن تغيّرت الفجوةُ أُعيد رسمُ المنضدة (بعد أوّل رسمٍ فقط).
4. ‏`activitybarPart.ts`: عرضُه الثابت يحوي الفجوة، فيُبلغ الشبكةَ حين تتغيّر (كما يفعل عند
   تبديل الكثافة) — في `onThemeChange` الذي يُستدعى أصلًا لكلّ سمة.
5–7. شاشةُ البدء: ‏`IPartsSplash.layoutInfo.floatingGap` (اختياريّ)، يحفظه
   ‏`contrib/splash/browser/partsSplash.ts` = الفجوةُ الفعليّة، ويقرؤه
   ‏`code/electron-browser/workbench/partsSplash.ts` (‏4 إن غاب: بياناتٌ محفوظةٌ قديمة).

وأصنافُ السمتين **تُشتقّ** من `extensions/mihrab-themes/package.json` بخوارزميّة المنبع
‏`toCSSSelector` (‏colorThemeData.ts)، لا تُكتَب باليد؛ وحارسُ L0 يقابلها بما تشتقّه الاختبارات.

## الحدود

- الكثافةُ المضغوطة لا تُمسّ: ‏0 في كلّ السمات.
- لا تتبع بوّابةَ الزجاج (‏`modern-ui-frosted-glass`): الفجوةُ تصميمُ السمة، والبوّابةُ تتبدّل
  لاحقًا بلا حدثٍ يُسمَع (تقليلُ الشفافيّة، بلا معالج) — قرارُ المالك ومراجعة الشيفرة.
- أوّلُ تشغيلٍ بسمة محراب يُرسَم ‎10‎ من أوّله (‏`patch_first_launch_look.py` [T915]). ومن كانت له سمةٌ أخرى وغيّرها إلى سمة محراب
  والتطبيقُ مغلق فقد يُرسَم له ‎4px‎ أوّلًا ثمّ يُصحَّح: قفزةٌ مرّةً واحدة. **ومعاينةُ السمات** في منتقيها تبدّل
  الفجوةَ مع كلّ سمةٍ تُعايَن.
- الرقمُ يصل حشوتين داخليّتين تقرآنه: الفراغُ أسفل آخر قسمٍ في الشريط الجانبيّ وإزاحةُ أوّل بندٍ
  في شريط الحالة — تتبعان الفجوةَ في كلّ سمة.
- نافذةُ الوكلاء: ثابتُها مستقلّ (‏`AGENTS_FLOATING_PANEL_GAP`) والوضعُ العائم مطفأٌ فيها.
- اختبارا المنبع (‏`layoutService.test.ts` و`partsSplash.test.ts`) يتوقّعان ‎4‎ — وهو ما يجدانه:
  خدمةُ الاختبار بلا صنف سمة، والبياناتُ بلا `floatingGap`.
- **التعليقاتُ المُدرَجة في ملفّات المنبع ASCII وحدَها** (فحصُ hygiene في المنبع).

## لقطةُ L1

ملفّاتُ اللقطة من HEAD المنبع (بلا رُقَع). والبناءُ الحقيقيّ يرقّع `activitybarPart.ts` **بعد** رقعة VSCodium
‏`00-ui-custom-font.patch` التي تمسّه أيضًا — ومرساتُنا (‏`override updateStyles(): void {`) لا تمسّها تلك؛ يشهد بذلك
البناءُ و L2 لا L1 وحده.

## الوسم

‏`mihrab-theme-gap`. والوسمُ القديم (‏`mihrab-floating-gap`، القسم 2: ثابتٌ ‎10‎ لكلّ السمات) إن وُجد
بلا الجديد فالشجرةُ مُرقَّعةٌ بالصيغة القديمة: **يُرفَض** بدل أن يُتخطّى، وإلّا بقيت ‎10‎ في كلّ
السمات صامتةً تحت رقعتنا (مراجعةُ الشيفرة). وكتابةٌ تفشل في منتصف الملفّات تُسترجَع معها ما كُتب.

Python 3.12-آمن. الاستعمال: python patch_floating_gap.py <جذر شجرة vscode>
"""
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-theme-gap"
OLD_MARK = "mihrab-floating-gap"
GAP_PX = 10
UPSTREAM_GAP_PX = 4

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES_PKG = os.path.join(os.path.dirname(HERE), "extensions", "mihrab-themes", "package.json")
# سمتا الزجاج وحدهما — لا سمتا التباين العالي من الإضافة نفسها: الزجاجُ مطفأٌ فيهما، والحدودُ
# الواضحةُ أنسبُ لهما من فجوةٍ واسعة. (قِيس: اشتقاقُ «كلّ سمات الإضافة» أدخلهما؛ أمسكه حارسُ L0.)
# وهي قائمةُ `GLASS_THEME_FILES` في `patches/manifest.py`، وحارسُ L0 يقابل الأصنافَ الناتجة بها.
GLASS_THEME_FILES = ("mihrab-dark-color-theme.json", "mihrab-light-color-theme.json")


def theme_classes(pkg_path=THEMES_PKG):
    """أصنافُ سمتَي الزجاج كما يضعها VS Code على القشرة (‏colorThemeData.ts: toCSSSelector):
    مُعرِّفُ الإضافة ثمّ مسارُ ملفّ السمة بلا `./`، وكلُّ محرفٍ خارج `[_a-zA-Z0-9-]` يصير `-`،
    ويُسبَق بـ`_` ما يبدأ برقمٍ أو `-`."""
    with open(pkg_path, encoding="utf-8") as f:
        pkg = json.load(f)
    ext_id = pkg["publisher"] + "." + pkg["name"]
    out = []
    for t in pkg["contributes"]["themes"]:
        path = t["path"][2:] if t["path"].startswith("./") else t["path"]
        if os.path.basename(path) not in GLASS_THEME_FILES:
            continue
        cls = re.sub(r"[^_a-zA-Z0-9-]", "-", ext_id + "-" + path)
        out.append("_" + cls if re.match(r"[0-9-]", cls) else cls)
    if len(out) != len(GLASS_THEME_FILES):
        raise ValueError("سمتا الزجاج " + str(GLASS_THEME_FILES) + " ليستا كلتاهما في " + pkg_path)
    return out


def _edits(classes):
    ts_list = ", ".join("'" + c + "'" for c in classes)
    css_is = ", ".join("." + c for c in classes)
    G, U = str(GAP_PX), str(UPSTREAM_GAP_PX)

    layout_service = [(
        "export function getFloatingPanelMargin(layoutService: IWorkbenchLayoutService): number {\n"
        "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_MARGIN : FLOATING_PANEL_MARGIN;\n"
        "}\n",
        "// " + MARK + ": the Mihrab colour themes space the floating cards " + G + "px apart (upstream: " + U + "px).\n"
        "// The theme service puts the theme's classes on the main container before it fires\n"
        "// onDidColorThemeChange, so every reader sees the new value; floatingPanels.css keys on the same classes.\n"
        "export const MIHRAB_FLOATING_PANEL_MARGIN = " + G + ";\n"
        "export const MIHRAB_FLOATING_GAP_THEME_CLASSES: readonly string[] = [" + ts_list + "];\n"
        "export function isMihrabFloatingGap(layoutService: IWorkbenchLayoutService): boolean {\n"
        "\tconst classList = layoutService.mainContainer.classList;\n"
        "\treturn MIHRAB_FLOATING_GAP_THEME_CLASSES.some(c => classList.contains(c));\n"
        "}\n"
        "\n"
        "export function getFloatingPanelMargin(layoutService: IWorkbenchLayoutService): number {\n"
        "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_MARGIN : isMihrabFloatingGap(layoutService) ? MIHRAB_FLOATING_PANEL_MARGIN : FLOATING_PANEL_MARGIN;\n"
        "}\n", 1), (
        "export function getFloatingPanelOuterMargin(layoutService: IWorkbenchLayoutService): number {\n"
        "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_OUTER_MARGIN : FLOATING_PANEL_MARGIN;\n"
        "}\n",
        "export function getFloatingPanelOuterMargin(layoutService: IWorkbenchLayoutService): number {\n"
        "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_OUTER_MARGIN : isMihrabFloatingGap(layoutService) ? MIHRAB_FLOATING_PANEL_MARGIN : FLOATING_PANEL_MARGIN; // " + MARK + "\n"
        "}\n", 1)]

    css_block = (
        ".monaco-workbench.floating-panels {\n"
        "\t--modern-ui-floating-card-margin: var(--vscode-spacing-size40);\n"
        "\t--modern-ui-floating-card-inner-margin: var(--vscode-spacing-sizeNone);\n"
        "\t--modern-ui-floating-card-outer-margin: var(--vscode-spacing-size40);\n"
        "\t--modern-ui-floating-card-statusbar-margin: var(--vscode-spacing-size40);\n"
        "}\n")
    floating_css = [(css_block, css_block + "\n"
        "/* " + MARK + ": the Mihrab colour themes space the cards " + G + "px apart; same classes as isMihrabFloatingGap() in layoutService.ts, which shrinks the card contents by the same amount. */\n"
        ".monaco-workbench.floating-panels:is(" + css_is + "):not(.modern-ui-compact) {\n"
        "\t--modern-ui-floating-card-margin: " + G + "px;\n"
        "\t--modern-ui-floating-card-outer-margin: " + G + "px;\n"
        "\t--modern-ui-floating-card-statusbar-margin: " + G + "px;\n"
        "}\n", 1)]

    layout_ts = [(
        "isFloatingTopEdgeExposed, ModernUIDensity } from '../services/layout/browser/layoutService.js';\n",
        "isFloatingTopEdgeExposed, ModernUIDensity, getFloatingPanelMargin } from '../services/layout/browser/layoutService.js'; // " + MARK + "\n", 1), (
        "\t\t// Theme changes\n"
        "\t\tthis._register(this.themeService.onDidColorThemeChange(() => this.updateWindowBorder()));\n",
        "\t\t// Theme changes\n"
        "\t\tthis._register(this.themeService.onDidColorThemeChange(() => this.updateWindowBorder()));\n"
        "\n"
        "\t\t// " + MARK + ": the card gap follows the colour theme; re-layout when it changes.\n"
        "\t\tlet floatingGap = getFloatingPanelMargin(this);\n"
        "\t\tthis._register(this.themeService.onDidColorThemeChange(() => {\n"
        "\t\t\tconst gap = getFloatingPanelMargin(this);\n"
        "\t\t\tif (gap !== floatingGap) {\n"
        "\t\t\t\tfloatingGap = gap;\n"
        "\t\t\t\tif (this.initialized && this.isFloatingPanelsEnabled()) {\n"
        "\t\t\t\t\t// After every theme listener (the activity bar updates its fixed width). The grid caches\n"
        "\t\t\t\t\t// each part's size and position and skips parts where neither changed, so they would keep\n"
        "\t\t\t\t\t// the old margins: lay out once at a one pixel offset (same sizes, so nothing is\n"
        "\t\t\t\t\t// redistributed), then normally, so every part recomputes its margins.\n"
        "\t\t\t\t\tqueueMicrotask(() => {\n"
        "\t\t\t\t\t\tif (!this.disposed) {\n"
        "\t\t\t\t\t\t\tthis.workbenchGrid.layout(this._mainContainerDimension.width, this._mainContainerDimension.height, 1, 1);\n"
        "\t\t\t\t\t\t\tthis.layout();\n"
        "\t\t\t\t\t\t}\n"
        "\t\t\t\t\t});\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t}));\n", 1)]

    activitybar = [(
        "\toverride updateStyles(): void {\n",
        "\t// " + MARK + ": the fixed width of this part includes the card gap, which follows the colour\n"
        "\t// theme; tell the grid when it changes (as for a density change).\n"
        "\tprivate floatingGap = getFloatingPanelMargin(this.layoutService);\n"
        "\tprotected override onThemeChange(theme: IColorTheme): void {\n"
        "\t\tsuper.onThemeChange(theme);\n"
        "\t\tconst gap = getFloatingPanelMargin(this.layoutService);\n"
        "\t\tif (gap !== this.floatingGap) {\n"
        "\t\t\tthis.floatingGap = gap;\n"
        "\t\t\tif (this.layoutService.isFloatingPanelsEnabled()) {\n"
        "\t\t\t\tthis._onDidChange.fire(undefined);\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t}\n"
        "\n"
        "\toverride updateStyles(): void {\n", 1)]

    splash_iface = [(
        "\t\tmodernUICompact: boolean;\n",
        "\t\tmodernUICompact: boolean;\n"
        "\t\tfloatingGap?: number; // " + MARK + ": card gap in px (follows the colour theme)\n", 1)]

    splash_save = [(
        "\t\t\t\tmodernUICompact: this._layoutService.isModernUICompact(),\n",
        "\t\t\t\tmodernUICompact: this._layoutService.isModernUICompact(),\n"
        "\t\t\t\tfloatingGap: getFloatingPanelMargin(this._layoutService), // " + MARK + "\n", 1), (
        "import { IWorkbenchLayoutService, Parts, Position } from '../../../services/layout/browser/layoutService.js';\n",
        "import { getFloatingPanelMargin, IWorkbenchLayoutService, Parts, Position } from '../../../services/layout/browser/layoutService.js'; // " + MARK + "\n", 1)]

    splash_read = [(
        "\tconst compact = layoutInfo.modernUICompact === true;\n"
        "\treturn {\n"
        "\t\tfloatingMargin: compact ? 0 : 4,\n"
        "\t\tfloatingOuterMargin: compact ? 0 : 4,\n",
        "\tconst compact = layoutInfo.modernUICompact === true;\n"
        "\t// " + MARK + ": the saved card gap (follows the colour theme); " + U + " for data saved before it existed.\n"
        "\tconst gap = typeof layoutInfo.floatingGap === 'number' ? layoutInfo.floatingGap : " + U + ";\n"
        "\treturn {\n"
        "\t\tfloatingMargin: compact ? 0 : gap,\n"
        "\t\tfloatingOuterMargin: compact ? 0 : gap,\n", 1)]

    return [
        ("src/vs/workbench/services/layout/browser/layoutService.ts", layout_service),
        ("src/vs/workbench/browser/media/floatingPanels.css", floating_css),
        ("src/vs/workbench/browser/layout.ts", layout_ts),
        ("src/vs/workbench/browser/parts/activitybar/activitybarPart.ts", activitybar),
        ("src/vs/platform/theme/common/themeService.ts", splash_iface),
        ("src/vs/workbench/contrib/splash/browser/partsSplash.ts", splash_save),
        ("src/vs/code/electron-browser/workbench/partsSplash.ts", splash_read),
    ]


# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [(rel, MARK, edits) for rel, edits in _edits(theme_classes())]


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
            # ‏يُطبَع ولا يُتخطّى صامتًا: وسمٌ أدرجته خطوةٌ قبله في الخطّة يُرى في سلسلة L1 لا في الحزمة.
            print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
            continue
        # ‏`mihrab-floating-gap` ليس جزءًا من `mihrab-theme-gap`، فلا التباسَ بين الوسمين.
        if OLD_MARK in text:
            return fail(rel + " مُرقَّعٌ بالصيغة القديمة (" + OLD_MARK + ": ثابتٌ " + str(GAP_PX)
                        + " لكلّ السمات) — أعِد الشجرةَ إلى المنبع قبل الترقيع.")
        nl = "\r\n" if "\r\n" in text else "\n"
        for anchor, replacement, count in edits:
            a = anchor.replace("\n", nl)
            n = text.count(a)
            if n != count:
                return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا " + str(count) + " في "
                            + rel + " — تغيّر المنبع.")
            text = text.replace(a, replacement.replace("\n", nl), count)
        pending.append((path, text))

    # المراسي كلُّها تحقّقت **قبل** أيّ كتابة. وإن فشلت كتابةٌ في المنتصف استُرجع ما كُتب:
    # نصفُ رُقعةٍ (الشيفرةُ ‎10‎ والورقةُ ‎4‎) يفيض بالمحتوى عن بطاقته.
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
    print("✅ فجوةُ البطاقات " + str(GAP_PX) + "px مع سمتَي محراب و" + str(UPSTREAM_GAP_PX)
          + "px مع غيرهما (" + str(len(pending)) + " ملفّات).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_floating_gap.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
