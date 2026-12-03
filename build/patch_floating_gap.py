#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: الفجوةُ بين البطاقات العائمة في الواجهة الحديثة ‎10px‎ بدل ‎4px‎ — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل القشرةَ حيّةً — توهّجاتٌ من ألوان
السمة — ويريد أن تُرى بين البطاقات. والفجوةُ المنبعيّة ‎4px‎ خيطٌ لا يُرى فيه شيءٌ من ذلك،
والتصميمُ يفصل البطاقاتِ بـ‎10px‎.

## لماذا رُقعةُ نواة لا ورقةُ أنماط

المنبعُ لا يرسم الفجوةَ بالـCSS وحده: كلُّ بطاقةٍ **تُنقِص محتواها في الشيفرة** بمقدار
الهامش (‏`AbstractPaneCompositePart.getFloatingInset` و`EditorPart.layout` وشريطُ
الأنشطة)، ويقرأ الجميعُ الرقمَ من ثابتٍ واحد: `FLOATING_PANEL_MARGIN` في
`layoutService.ts`. وتعليقُ المنبع نفسُه يقول: «أبقِه متزامنًا مع `--vscode-spacing-size40`
في ‏floatingPanels.css». فلو كبّرنا الهامشَ في الورقة وحدها لفاض المحتوى عن حدود بطاقته
بستّة بكسلات. فنغيّر المواضعَ **الثلاثة** معًا: كلُّ مستهلكٍ في الشيفرة يمرّ من
`getFloatingPanelMargin`/`getFloatingPanelOuterMargin`، وكلُّ قاعدةٍ في الأوراق تقرأ
المتغيّرات الثلاثة أدناه — **وشاشةُ البدء** (‏`partsSplash.ts`) تكتب الرقمَ بيدها لمسارها
الاحتياطيّ (أوّلُ تشغيلٍ، وكلّما تغيّر عرضُ الأشرطة ولا حدودَ محفوظة)، فكانت ترسم ‎4px‎ ثمّ
تقفز إلى ‎10px‎ عند أوّل رسم (مراجعةُ أميليا: كان هذا التعليقُ يقول «لا ثالثَ لهما»).
واختبارا المنبع ‏`partsSplash.test.ts` و`layoutService.test.ts` يكتبان ‎4‎ حرفيًّا فيفشلان على الشجرة
المُرقَّعة — ولا يُشغَّلان في بنائنا (مراجعةُ مراد).

## الحدود

- الكثافةُ المضغوطة (‏`window.density.layout: compact`) **لا تُمسّ**: ثوابتُها ومتغيّراتُها
  صفرٌ مستقلّةٌ عن هذه.
- الهامشُ الداخليّ (‏`FLOATING_PANEL_INNER_MARGIN` = 0) لا يُمسّ: الفجوةُ هي الهامشُ
  الأماميّ للبطاقة التالية وحده، فتغييرُ الداخليّ كان سيضاعفها.
- يسري على كلّ السمات لا على سِمتَي محراب وحدهما: الثابتُ يُقرأ في الشيفرة قبل أن تُعرَف
  السمة، ولا يُشتقّ من ورقة أنماط. فمن اختار سمةً لا قشرةَ حيّةً فيها يخسر ‎24–30px‎ عرضًا بلا
  سبب (مراجعةُ سالي) — والعلاجُ رمزُ حجمٍ في السمة (م-٣٦)، وإلى ذلك `window.density.layout:
  compact` يعيد المساحةَ كلَّها (بلا فجوةٍ ولا حدود).
- والرقمُ يصل حشوتين داخليّتين تقرآنه من المنبع، لا فجوةً بين بطاقات: الفراغُ أسفل آخر قسمٍ
  في الشريط الجانبيّ (‏`getFloatingPanelMargin()+1` في viewPaneContainer.ts: ‎11px‎ بدل ‎5px‎)،
  وإزاحةُ أوّل بندٍ في شريط الحالة (‏`card-margin`: ‎10px‎ بدل ‎4px‎). مقبولتان: تتبعان الفجوةَ
  فيتّسق الإطار.
- نافذةُ الوكلاء (‏Agents) لها ثابتُها المستقلّ (‏`AGENTS_FLOATING_PANEL_GAP = 4` في
  agentsSizes.ts) فتبقى ‎4px‎ — اختلافٌ مقصودٌ بين النافذتين، لا تفوتنا.
- وزوايا البطاقات في شاشة البدء ‎8px‎ (‏partsSplash.ts) وورقةُ الزجاج تجعلها ‎18px‎: قفزةٌ في
  الزوايا عند أوّل رسم، من القسم 1 لا من هذه الرقعة. مسجّلةٌ في «ما يُقال صراحةً» في طلب دمج
  هذا القسم، وتُعالَج حين تُمسّ شاشةُ البدء أو زوايا الزجاج.
- **التعليقاتُ المُدرَجة في ملفّات المنبع ASCII وحدَها**: فحصُ hygiene في المنبع يرفض محارفَ
  يونيكود غيرَ مسموحة (علامةُ اتّجاهٍ خفيّة في تعليقٍ عربيٍّ تكفي لإسقاطه — مراجعةُ أميليا).
  وما قاله المنبعُ فوق الثابت عن «4px» صار ‎10px‎، ويقوله تعليقُنا.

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
    "// " + MARK + ": liquid-glass card gap is " + str(GAP_PX) + "px (upstream: 4px; the upstream comments\n"
    "// above that say 4px now mean " + str(GAP_PX) + "px). Kept in sync with floatingPanels.css and partsSplash.ts.\n"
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
    "/* " + MARK + ": liquid-glass card gap " + str(GAP_PX) + "px (upstream 4px). Kept in sync with FLOATING_PANEL_MARGIN. */\n"
    ".monaco-workbench.floating-panels {\n"
    "\t--modern-ui-floating-card-margin: " + str(GAP_PX) + "px;\n"
    "\t--modern-ui-floating-card-inner-margin: var(--vscode-spacing-sizeNone);\n"
    "\t--modern-ui-floating-card-outer-margin: " + str(GAP_PX) + "px;\n"
    "\t--modern-ui-floating-card-statusbar-margin: " + str(GAP_PX) + "px;\n"
    "}\n"
)

# شاشةُ البدء: الرقمُ مكتوبٌ بيده للمسار الاحتياطيّ — والكثافةُ المضغوطةُ (‏0) لا تُمسّ.
SPLASH_REL = os.path.join("src", "vs", "code", "electron-browser", "workbench", "partsSplash.ts")
SPLASH_ANCHOR = (
    "\t\tfloatingMargin: compact ? 0 : 4,\n"
    "\t\tfloatingOuterMargin: compact ? 0 : 4,\n"
)
SPLASH_REPLACEMENT = (
    "\t\t// " + MARK + ": same " + str(GAP_PX) + "px gap as FLOATING_PANEL_MARGIN (upstream: 4).\n"
    "\t\tfloatingMargin: compact ? 0 : " + str(GAP_PX) + ",\n"
    "\t\tfloatingOuterMargin: compact ? 0 : " + str(GAP_PX) + ",\n"
)

# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [
    (TS_REL.replace(os.sep, "/"), MARK, [(TS_ANCHOR, TS_REPLACEMENT, 1)]),
    (CSS_REL.replace(os.sep, "/"), MARK, [(CSS_ANCHOR, CSS_REPLACEMENT, 1)]),
    (SPLASH_REL.replace(os.sep, "/"), MARK, [(SPLASH_ANCHOR, SPLASH_REPLACEMENT, 1)]),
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

    # نتحقّق من المراسي كلّها **قبل** أن نكتب أيًّا منها: نصفُ رُقعةٍ هنا أسوأُ من لا رُقعة،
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
    print("✅ فجوةُ البطاقات العائمة " + str(GAP_PX) + "px (‏layoutService.ts + floatingPanels.css + partsSplash.ts).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_floating_gap.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
