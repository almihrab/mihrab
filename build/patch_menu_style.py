#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: افتراضُ `window.menuStyle` على ماك = `custom` [MAC-05] — الطبقة 3.

## المشكلة (قيست على لقطات CI لماك، لا استُنتِجت)

افتراضُ المنبع في النسخة المستقرّة:

    'default': product.quality !== 'stable' ? 'inherit' : (isMacintosh ? 'native' : 'inherit')

فعلى ماك وحده تكون قوائمُ السياق (قائمةُ الترس، والزرُّ الأيمن…) قوائمَ النظام الأصليّة،
يرسمها ماك لا محراب، فلا يبلغها شيءٌ من أوراقنا. قِسنا على macOS 26 بلغة نظامٍ إنجليزيّة
وسمةِ محراب الفاتحة:

  | | قائمةُ النظام (افتراضُ المنبع) | قائمةُ محراب |
  | الاتّجاه | LTR وسط واجهةٍ عربيّة، والأسهمُ إلى اليمين | rtl |
  | تباينُ الاختصار | ‎1.9:1‎ (رماديُّ النظام) | شفافيّةُ الاختصار ‎0.85‎ من لون التسمية (‏patches/mihrab-glass.css) |
  | الاختصارُ المركَّب | داخل التسمية بين قوسين «[⌘K ⌘S]» | في عموده |

وعلى ويندوز قِسنا قائمةَ الترس نفسَها في نسخة الإصدار: rtl، وشفافيّةُ الاختصار 0.85، والاختصارُ في
عموده — لأنّ الافتراضَ هناك `inherit` وشريطُ العنوان مخصَّص.

## ما يتغيّر وما لا يتغيّر

القيمةُ في فرع ماك وحدها: `'native'` ⇐ `'custom'`. فرعُ غير المستقرّة وفرعُ ويندوز ولينكس
(‏`inherit`) يبقيان كما هما: استبدالُ التعبير كلِّه بـ`'custom'` كان سيغيّر سلوكَ من يستعمل
شريطَ عنوانٍ أصليًّا على ويندوز ولينكس. وشريطُ القوائم العلويّ في ماك يبقى أصليًّا في كلّ حال
(‏`hasNativeMenu` يعيد true على ماك ولا يقرأ هذا الإعداد).

**ويتغيّر معها على ماك بعضُ القوائم المنسدلة**: ‏`hasNativeContextMenu` تقرّر أيضًا `useCustomDrawn` في
صناديق الاختيار، وافتراضُها على ماك أصليّ (‏selectBox.ts). فتصير مرسومةً من محراب، من اليمين: منتقي الطرفيّات
(‏terminalView.ts)، ومنتقي جلسة التنقيح (‏debugActionViewItems.ts)، ونقاطُ التوقّف الشرطيّة (‏breakpointWidget.ts)،
وأساسُ المقارنة السريعة (‏quickDiffWidget.ts)، وغيرُها ممّا يمرّر الشرطَ نفسَه وحده. أمّا صناديقُ الإعدادات
(‏settingsTree.ts وsettingsWidgets.ts) فمرسومةٌ على ماك من قبل: شرطُها يضيف `|| !(isIOS && …)`.

ونطاقُ الإعداد `ConfigurationScope.APPLICATION`، فلا تبلغه `configurationDefaults` من إضافة
(ثبت ذلك قياسًا على `window.dialogStyle` في build/patch_dialog_style.py، ولم يُقَس على menuStyle نفسه). وتفضيلُ المستخدم يبقى الأعلى:
من كتب `"window.menuStyle": "native"` يعود إلى قوائم النظام — نحن نغيّر الافتراضَ لا الخيار.

idempotent عبر الوسم mihrab-menu-style. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_menu_style.py <مسار desktop.contribution.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-menu-style"

# المرساةُ السطرُ كاملًا بتعليق المنبع: `isMacintosh ? 'native' : 'inherit'` وحده قد يرِد في
# إعدادٍ آخر، والسطرُ بفرع الجودة وتعليقِه لا يرِد إلّا في افتراض menuStyle.
ANCHOR = ("\t\t\t\t'default': product.quality !== 'stable' ? 'inherit' : (isMacintosh ? 'native' : 'inherit'),"
          " // TODO@bpasero figure out the default\n")

REPLACEMENT = (
    "\t\t\t\t// محراب [MAC-05]: قائمةُ النظام على ماك لا تبلغها أوراقُنا — LTR وسط واجهةٍ عربيّة، واختصارُها\n"
    "\t\t\t\t// 1.9:1. فرعُ ماك وحده يصير 'custom'؛ ويندوز ولينكس وغيرُ المستقرّة كما في المنبع.\n"
    "\t\t\t\t'default': product.quality !== 'stable' ? 'inherit' : (isMacintosh ? 'custom' : 'inherit'),"
    " /* mihrab-menu-style */ // TODO@bpasero figure out the default\n"
)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_menu_style.py <مسار desktop.contribution.ts>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1

    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0

    nl = "\r\n" if "\r\n" in text else "\n"
    anchor = ANCHOR.replace("\n", nl)
    n = text.count(anchor)
    if n != 1:
        print(f"⚠️ سطرُ افتراض window.menuStyle وقع {n} مرّةً لا مرّةً واحدة في desktop.contribution.ts — تغيّر المنبع.",
              file=sys.stderr)
        return 1

    text = text.replace(anchor, REPLACEMENT.replace("\n", nl), 1)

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
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1

    print("✅ رُقِّع desktop.contribution.ts (افتراضُ قوائم السياق على ماك = custom، يرسمها محراب).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
