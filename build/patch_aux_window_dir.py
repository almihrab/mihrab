#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: النافذةُ المنفصلة تأخذ اتّجاهَ المنضدة `dir="rtl"` لا أصنافَها وحدها [T168] — الطبقة 3.

## المشكلة (قيست على بناء main في CI، لا استُنتِجت)

‏build/patch_workbench_rtl.py يضع `dir="rtl"` على حاوية المنضدة (‏`.monaco-workbench`) وعلى `<html>`. والنافذةُ
المنفصلة (محرّرٌ نُقل إلى نافذةٍ مستقلّة) تبني حاويتَها بنفسها، وتنسخ إليها من الرئيسيّة **الأصنافَ وحدها**:

    disposables.add(trackAttributes(this.layoutService.mainContainer, container, ['class'])); // only class attribute

فـ`<html>` فيها يمينيّ (يُنسخ كلُّه)، وحاويتُها بلا `dir`. وأكثرُ قواعد patches/mihrab-rtl.css محدِّدُها
`.monaco-workbench[dir="rtl"]` فلا تبلغها. قِسنا شريطَ عنوانها على ويندوز وmacOS 15.8.3 و26.7.3 (التشغيلة
50986786592، بناء main ‏54adadb4):

  | | الرئيسيّة | المنفصلة |
  | شريطُ الأدوات (التثبيت، ملءُ الشاشة) | بعد أزرار النافذة مباشرةً (ويندوز 138 والأزرارُ 0 إلى 138؛ ماك 86 على 15 و94 على 26 والإشاراتُ يسارًا) | عند 223 على ويندوز و230 على ماك، ملاصقًا لمركز الأوامر |
  | السبب | القاعدة 42: هامشُه التلقائيّ إلى اليمين | هامشُ المنبع التلقائيّ إلى اليسار (‏`margin-left: auto`، ونحو 85px على ويندوز) |

وجرّبنا محلّيًّا وضعَ `dir="rtl"` على حاوية النافذة المنفصلة وهي مفتوحة: انتقل الشريطُ إلى جوار الأزرار كالرئيسيّة.

## ما يتغيّر

يُنسخ `dir` مع `class`: `['class', 'dir']`. و`trackAttributes` تنسخه أوّلَ مرّةٍ ثمّ تتابع تغيّرَه، والرئيسيّةُ
تضعه قبل أن تُفتح أيُّ نافذةٍ منفصلة. فتبلغ النافذةَ المنفصلة قواعدُ القشرة اليمينيّة كلُّها لا شريطُ العنوان وحده.
وتبلغها أيضًا لأوّل مرّةٍ حماياتُ الورقة، وكانت غائبةً عنها، فكانت ترث اليمينَ من `<html dir="rtl">` بلا هذه الحمايات: الفرقُ جنبًا إلى جنب
يبقى LTR (القسم 3)، وحقولُ الإدخال `plaintext` (القسم 4)، والاختصاراتُ LTR (القسم 5)، وودجةُ البحث في المحرّر،
ومسافاتُ الشجرة وأسهمُها، والألسنةُ ومسارُ التنقّل. وهذا مقصود، ويُقاس في نافذةٍ منفصلة على بناء الطلب.
وما كان يبلغها قبل الرقعة باقٍ: قواعدُ `html[dir="rtl"]` (منها القسم 50 على ماك)، لأنّ `<html>` يُنسخ كاملًا.
وزجاجُ النافذة المنفصلة وحبّتُها خارج هذه الرقعة: `mihrab-titlebar-card` لا يوضع في النوافذ المساعدة (T244).

idempotent عبر الوسم mihrab-aux-dir. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_aux_window_dir.py <مسار auxiliaryWindowService.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-aux-dir"

# المرساةُ السطرُ كاملًا بتعليق المنبع: `['class']` وحده يرِد في مواضعَ أخرى.
ANCHOR = ("\t\tdisposables.add(trackAttributes(this.layoutService.mainContainer, container, ['class']));"
          " // only class attribute\n")

REPLACEMENT = (
    # تعليقُ الملفّ المنبعيّ ASCII كأخواته (‏patch_mac_traffic_lights.py): يبقى صالحًا إن رُفع الإصلاحُ إلى المنبع.
    "\t\t// Mihrab [T168]: copy dir too, so rules keyed on .monaco-workbench[dir=\"rtl\"] reach detached windows.\n"
    "\t\tdisposables.add(trackAttributes(this.layoutService.mainContainer, container, ['class', 'dir']));"
    " /* mihrab-aux-dir */\n"
)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_aux_window_dir.py <مسار auxiliaryWindowService.ts>", file=sys.stderr)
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
        print(f"⚠️ سطرُ نسخ أصناف المنضدة إلى النافذة المنفصلة وقع {n} مرّةً لا مرّةً واحدة في "
              "auxiliaryWindowService.ts — تغيّر المنبع.", file=sys.stderr)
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

    print("✅ رُقِّع auxiliaryWindowService.ts (النافذةُ المنفصلة تأخذ اتّجاهَ المنضدة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
