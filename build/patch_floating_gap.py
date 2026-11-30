#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: الفجوةُ بين البطاقات العائمة في الواجهة الحديثة ‎10px‎ بدل ‎4px‎ — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل القشرةَ حيّةً — توهّجٌ وزخرفةٌ
نجميّة — ويريد أن تُرى بين البطاقات. والفجوةُ المنبعيّة ‎4px‎ خيطٌ لا يُرى فيه شيءٌ من ذلك،
والتصميمُ يفصل البطاقاتِ بـ‎10px‎.

## لماذا رُقعةُ نواة لا ورقةُ أنماط

المنبعُ لا يرسم الفجوةَ بالـCSS وحده: كلُّ بطاقةٍ **تُنقِص محتواها في الشيفرة** بمقدار
الهامش (‏`AbstractPaneCompositePart.getFloatingInset` و`EditorPart.layout` وشريطُ
الأنشطة)، ويقرأ الجميعُ الرقمَ من ثابتٍ واحد: `FLOATING_PANEL_MARGIN` في
`layoutService.ts`. وتعليقُ المنبع نفسُه يقول: «أبقِه متزامنًا مع `--vscode-spacing-size40`
في ‏floatingPanels.css». فلو كبّرنا الهامشَ في الورقة وحدها لفاض المحتوى عن حدود بطاقته
بستّة بكسلات. فنغيّر الطرفَين معًا هنا، ولا ثالثَ لهما: كلُّ مستهلكٍ في الشيفرة يمرّ من
`getFloatingPanelMargin`/`getFloatingPanelOuterMargin`، وكلُّ قاعدةٍ في الأوراق تقرأ
المتغيّرات الثلاثة أدناه (قِيس بالبحث في المنبع المثبَّت).

## الحدود

- الكثافةُ المضغوطة (‏`window.density.layout: compact`) **لا تُمسّ**: ثوابتُها ومتغيّراتُها
  صفرٌ مستقلّةٌ عن هذه.
- الهامشُ الداخليّ (‏`FLOATING_PANEL_INNER_MARGIN` = 0) لا يُمسّ: الفجوةُ هي الهامشُ
  الأماميّ للبطاقة التالية وحده، فتغييرُ الداخليّ كان سيضاعفها.
- يسري على كلّ السمات لا على سِمتَي محراب وحدهما: الثابتُ يُقرأ في الشيفرة قبل أن تُعرَف
  السمة، ولا يُشتقّ من ورقة أنماط.

idempotent عبر الوسم mihrab-floating-gap. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_floating_gap.py <جذر شجرة vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-floating-gap"
GAP_PX = 10

TS_REL = os.path.join("src", "vs", "workbench", "services", "layout", "browser", "layoutService.ts")
CSS_REL = os.path.join("src", "vs", "workbench", "browser", "media", "floatingPanels.css")

TS_ANCHOR = "export const FLOATING_PANEL_MARGIN = 4;"
TS_REPLACEMENT = (
    "// " + MARK + ": فجوةُ تصميم الزجاج السائل (‎4px‎ في المنبع). متزامنةٌ مع floatingPanels.css.\n"
    "export const FLOATING_PANEL_MARGIN = " + str(GAP_PX) + ";"
)

# الكتلةُ كاملةً لا سطرٌ منها: `var(--vscode-spacing-size40)` يتكرّر في المنبع مئاتِ المرّات.
CSS_ANCHOR = (
    ".monaco-workbench.floating-panels {\n"
    "\t--modern-ui-floating-card-margin: var(--vscode-spacing-size40);\n"
    "\t--modern-ui-floating-card-inner-margin: var(--vscode-spacing-sizeNone);\n"
    "\t--modern-ui-floating-card-outer-margin: var(--vscode-spacing-size40);\n"
    "\t--modern-ui-floating-card-statusbar-margin: var(--vscode-spacing-size40);\n"
    "}\n"
)
CSS_REPLACEMENT = (
    "/* " + MARK + ": فجوةُ تصميم الزجاج السائل (‎4px‎ في المنبع). متزامنةٌ مع FLOATING_PANEL_MARGIN. */\n"
    ".monaco-workbench.floating-panels {\n"
    "\t--modern-ui-floating-card-margin: " + str(GAP_PX) + "px;\n"
    "\t--modern-ui-floating-card-inner-margin: var(--vscode-spacing-sizeNone);\n"
    "\t--modern-ui-floating-card-outer-margin: " + str(GAP_PX) + "px;\n"
    "\t--modern-ui-floating-card-statusbar-margin: " + str(GAP_PX) + "px;\n"
    "}\n"
)

# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [
    (TS_REL.replace(os.sep, "/"), MARK, [(TS_ANCHOR, TS_REPLACEMENT, 1)]),
    (CSS_REL.replace(os.sep, "/"), MARK, [(CSS_ANCHOR, CSS_REPLACEMENT, 1)]),
]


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
        nl = "\r\n" if "\r\n" in text else "\n"
        for anchor, replacement, count in edits:
            a = anchor.replace("\n", nl)
            n = text.count(a)
            if n != count:
                return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا " + str(count) + " في "
                            + rel + " — تغيّر المنبع.")
            text = text.replace(a, replacement.replace("\n", nl), count)
        pending.append((path, text))

    # نتحقّق من المرساتين **قبل** أن نكتب أيًّا منهما: نصفُ رُقعةٍ هنا أسوأُ من لا رُقعة،
    # لأنّ الشيفرةَ والورقةَ تختلفان على الهامش فيفيض المحتوى عن بطاقته.
    for path, text in pending:
        tmp = path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            return fail("تعذّر كتابة " + path + ": " + str(e))

    if not pending:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    print("✅ فجوةُ البطاقات العائمة " + str(GAP_PX) + "px (‏layoutService.ts + floatingPanels.css).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_floating_gap.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
