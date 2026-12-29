#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: أمرٌ في عنوانه عربيّةٌ يُرى في لوحة الأوامر يمينيًّا، وفئتُه اللاتينيّةُ في أوّله يمينًا [T170]؛
والأوامرُ العربيّةُ قبل اللاتينيّة أيًّا كانت لغةُ الجهاز [T916] — الطبقة 3.

## المشكلة (قيست، لا استُنتِجت)

‏mihrab-rtl.css (القسم 21) يضع `unicode-bidi: plaintext` على `.monaco-icon-label .label-name`، فيأخذ اسمُ الملفّ اتّجاهَه
من أوّل حرفٍ قويٍّ فيه. وتسميةُ الأمر في اللوحة «الفئة: العنوان» (‏`commandWithCategory` في
`workbench/contrib/quickaccess/browser/commandsQuickAccess.ts`)، والرقعةُ في `toCommandPick` من
`platform/quickinput/browser/commandsQuickAccess.ts`. فإن كانت الفئةُ لاتينيّة
(‏Git، Calls، Types، وأوامرُ الإضافات بلا ترجمة) صار الصفُّ كلُّه فقرةً يساريّة. قِسنا أجزاءَ التسمية بـRange في
1.143.18245 على ويندوز:

  | | الفئة | العنوان |
  | «تصحيح: إضافة إلى نافذة المراقبة» | يمينًا (975 إلى 1012) | يسارها |
  | «Calls: إظهار الاستدعاءات الصادرة» | يسارًا (835 إلى 863) | يمينها (870 إلى 1012) |

فعمودُ الفئات ينكسر: العربيّةُ في أوّل الصفّ واللاتينيّةُ في آخره.

## ما يتغيّر

أمرٌ في تسميته حرفٌ عربيّ يأخذ صنفًا على عنصر التسمية (‏`iconClasses` في عنصر اللوحة، تضعه القائمةُ على
`.monaco-icon-label`)، والقسمُ 57 في الورقة يجعل اسمَه معزولًا بالاتّجاه اليمينيّ لا `plaintext`. فالفئةُ اللاتينيّة
في أوّل الصفّ يمينًا كأخواتها العربيّة، والنقطتان على يسارها. ونصُّ التسمية لا يتغيّر: التظليلُ والفرزُ وما يقرؤه
قارئُ الشاشة كما في المنبع. والأمرُ الإنجليزيُّ كلُّه بلا صنف، فيبقى يساريًّا. وصفوفُ الفتح السريع للملفّات لا يمسّها
شيء: الصنفُ من قائمة الأوامر وحدها.

## الترتيب [T916]

ما لم يُستعمل من الأوامر يُرتَّب باسمه: ‏`label.localeCompare(...)` بلا لغة، أي بلغة الجهاز. وقِسنا على هاتفٍ لغتُه
الإنجليزيّة: كلُّ اسمٍ لاتينيّ قبل كلّ عربيّ، فتبدأ لوحةُ محرابٍ العربيّ بـ«Calls» و«Docker». فالترتيبُ بالعربيّة
صراحةً: العربيّةُ أوّلًا، وترتيبُ اللاتينيّة فيما بينها كما كان.

idempotent عبر الوسم mihrab-palette-rtl. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_command_palette_rtl.py <مسار commandsQuickAccess.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-palette-rtl"
# الصنفُ الذي يقرؤه القسمُ 57 في mihrab-rtl.css.
CLASS = "mihrab-rtl-title"

# المرساةُ في ‏toCommandPick: سطرُ ‏ariaLabel ثمّ ‏detail، وكلاهما مرّةً واحدةً في الملفّ معًا.
ANCHOR = (
    "\t\t\tariaLabel,\n"
    "\t\t\tdetail: this.options.showAlias && commandPick.commandAlias !== commandPick.label ? commandPick.commandAlias : undefined,\n"
)

# حروفُ العربيّة في كتلها الخمس (الأساس، والملحق، والممتدّ-أ، وأشكالُ العرض أ وب). وأشكالُ العرض-ب تنتهي بـFEFC:
# ‏FEFF علامةُ BOM لا حرف.
_ARABIC = "\\u0600-\\u06FF\\u0750-\\u077F\\u08A0-\\u08FF\\uFB50-\\uFDFF\\uFE70-\\uFEFC"

# تعليقُ الملفّ المنبعيّ ASCII كأخواته: يبقى صالحًا إن رُفع الإصلاحُ إلى المنبع.
REPLACEMENT = (
    "\t\t\tariaLabel,\n"
    "\t\t\t// Mihrab [T170]: a label with Arabic text reads right-to-left as a whole, so a Latin category sits at its start.\n"
    "\t\t\ticonClasses: /[" + _ARABIC + "]/.test(commandPick.label) ? [...(commandPick.iconClasses ?? []), '" + CLASS + "']"
    " : commandPick.iconClasses, /* " + MARK + " */\n"
    "\t\t\tdetail: this.options.showAlias && commandPick.commandAlias !== commandPick.label ? commandPick.commandAlias : undefined,\n"
)

# الموضعان: ترتيبُ الأسماء، وترتيبُ ما تساوت درجتُه في البحث التقريبيّ [T916].
SORT = "commandPickA.label.localeCompare(commandPickB.label)"
SORT_AR = "commandPickA.label.localeCompare(commandPickB.label, 'ar')"
SORT_COUNT = 2


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_command_palette_rtl.py <مسار commandsQuickAccess.ts>", file=sys.stderr)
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
        print(f"⚠️ سطرا ariaLabel وdetail في toCommandPick وقعا {n} مرّةً لا مرّةً واحدة في commandsQuickAccess.ts"
              " — تغيّر المنبع.", file=sys.stderr)
        return 1

    n = text.count(SORT)
    if n != SORT_COUNT:
        print(f"⚠️ ترتيبُ الأوامر باسمها وقع {n} مرّةً لا {SORT_COUNT} في commandsQuickAccess.ts — تغيّر المنبع.",
              file=sys.stderr)
        return 1

    text = text.replace(anchor, REPLACEMENT.replace("\n", nl), 1).replace(SORT, SORT_AR)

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

    print("✅ رُقِّع commandsQuickAccess.ts (أمرٌ في عنوانه عربيّةٌ يُرى يمينيًّا، والعربيّةُ أوّلًا في الترتيب).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
