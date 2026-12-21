#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: ترتيبُ أزرار التخطيط في شريط العنوان للقشرة اليمينيّة [LAY-01] — الطبقة 3.

## المشكلة (قيست على نسخة الإصدار 1.143.18259، ويندوز، بالعربيّة)

الشريطُ الجانبيّ الرئيسيّ يمينًا (`workbench.sideBar.location: right` افتراضُ محراب) والثانويُّ يسارًا. وأزرارُ
التخطيط من اليسار إلى اليمين:

  | x | الزرّ |
  | 138 | تبديلُ الشريط الرئيسيّ (panel-right: الشريطُ الأيمن) |
  | 164 | تبديلُ اللوحة |
  | 190 | تخصيصُ التخطيط |
  | 216 | تبديلُ الشريط الثانويّ (auxiliarybar-left: الشريطُ الأيسر) |

فزرُّ الشريط الأيمن في الطرف الأيسر، وزرُّ الأيسر في الطرف الأيمن: كلٌّ في جهة الآخر [T166]. السببُ أنّ
المنبع يرتّب الزرّين لصفٍّ يبدأ من اليسار: زرُّ الشريط الذي على اليسار `order: 0` (أوّلًا)، والذي على اليمين
`order: 2` (آخرًا)، واللوحةُ 1 بينهما (layoutActions.ts، وauxiliaryBarActions.ts، وpanelActions.ts). والقشرةُ
اليمينيّة تبدأ صفَّ الأزرار من اليمين، فينقلب التناظر.

وليس لـ«تخصيص التخطيط» `order` (أي 0)، فيتعادل مع زرّ الرتبة 0، ويفصل بينهما العنوان
(`MenuInfo.compareMenuItems` ثمّ `_compareTitles` في menuService.ts). وعنوانُه `localize2` فيُقارَن نصُّه الإنجليزيُّ
الأصليّ (`original`، «Customize Layout...»)، وعنوانُ الزرّ `localize` فيُقارَن مترجَمًا («تبديل…»). فالمقارنةُ بين
نصٍّ لاتينيٍّ ونصٍّ بلغة الواجهة، ويحسمها `localeCompare` بلغة الواجهة (وعلى ماك بلغة النظام)، فيتبدّل الموضعُ
باللغة [T165].

## ما يتغيّر

- زرّا الشريطين: الرتبتان 0 و2 تتبادلان في الملفّين، فزرُّ الشريط الذي على **اليمين** أوّلًا، والأوّلُ في
  القشرة اليمينيّة هو الأيمن. فكلُّ زرٍّ في جهة شريطه، أيًّا كان موضعُ الشريط الرئيسيّ.
- «تخصيصُ التخطيط» `order: -1` في تسجيله في مجموعة `navigation` وحده (الذي فيه `EditorActionsInTitleBar.negate()`):
  أوّلًا دائمًا بلا مقارنة عناوين، أي في أوّل القراءة، كما يضعه المنبعُ بالإنجليزيّة في أوّلها من اليسار.
  أمّا تسجيلُه في `1_layout` وفي القائمة الفرعيّة (`z_end`) فكما هما. فحين تكون أوامرُ المحرّر في شريط العنوان، أو
  تُخفى الألسنةُ وموضعُ أوامر المحرّر افتراضيّ، ينتقل «تخصيصُ التخطيط» إلى قائمة الفائض كما في المنبع.

فمن اليمين، والشريطُ الرئيسيّ يمينًا: تخصيصُ التخطيط، الرئيسيّ، اللوحة، الثانويّ. وترتيبُ DOM (وهو ما يقرؤه
قارئُ الشاشة) هو ترتيبُ القراءة من اليمين. أمّا أسهمُ لوحة المفاتيح في أشرطة الأدوات فمعكوسةٌ في القشرة اليمينيّة
كلِّها (actionbar.ts)، ولا تمسّها هذه الرقعة (T248).

ولماذا لا CSS: `direction: ltr` أو `order` على العنصر يجعل ترتيبَ DOM عكسَ القراءة العربيّة، و`.action-toolbar-container`
صفٌّ واحدٌ فيه أوامرُ المحرّر والحساباتُ والإعداداتُ أيضًا.

لا يستهلك `MenuId.LayoutControlMenu` غيرُ شريط العنوان (titlebarPart.ts)، وعناصرُها الأخرى للنافذة المساعدة وحدها
(IsAuxiliaryWindowContext)، فلا تتشابك الرتبُ الجديدة بغيرها. والجردُ عقدٌ في فحص L0.

الاستعمال: python patch_layout_control_order.py <جذر شجرة المنبع>
idempotent عبر الوسم mihrab-layout-order في كلّ ملفّ. تُعدّ المراسي في الملفّين قبل أن يُكتب أيٌّ منهما، فمرساةٌ
غائبةٌ أو مكرَّرةٌ لا تترك ملفًّا مرقَّعًا والآخرَ لا. والمواضعُ تُؤخذ من الأصل قبل أيّ استبدال، فلا يطابق ناتجُ
استبدالٍ مرساةً تالية. كتابةٌ ذرّيّةٌ لكلّ ملفّ. Python 3.12-آمن.
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-layout-order"
TAG = " /* " + MARK + " */"


def _toggle(side: str, old: str, new: str):
    head = "\t\t\t\tContextKeyExpr.equals('config.workbench.sideBar.location', '" + side + "')\n\t\t\t),\n\t\t\torder: "
    return head + old + "\n", head + new + TAG + "\n"


LAYOUT = "src/vs/workbench/browser/actions/layoutActions.ts"
AUX = "src/vs/workbench/browser/parts/auxiliarybar/auxiliaryBarActions.ts"
# ما يمسّه المرقِّع، ويقرؤه L1 ليبلغ الملفّين.
FILES = [LAYOUT, AUX]

EDITS = {
    LAYOUT: [
        # زرُّ الشريط الرئيسيّ: على اليسار آخرًا، وعلى اليمين أوّلًا.
        ("زرُّ الشريط الرئيسيّ يسارًا", *_toggle("left", "0", "2")),
        ("زرُّ الشريط الرئيسيّ يمينًا", *_toggle("right", "2", "0")),
        # تخصيصُ التخطيط أوّلًا، في تسجيل navigation وحده.
        ("تخصيصُ التخطيط في navigation",
         "\t\t\t\t\t\tEditorActionsInTitleBar.negate()\n\t\t\t\t\t),\n\t\t\t\t\tgroup: 'navigation'\n\t\t\t\t},\n",
         "\t\t\t\t\t\tEditorActionsInTitleBar.negate()\n\t\t\t\t\t),\n\t\t\t\t\tgroup: 'navigation',\n"
         "\t\t\t\t\torder: -1" + TAG + "\n\t\t\t\t},\n"),
    ],
    AUX: [
        # زرُّ الشريط الثانويّ: يسارًا (والرئيسيّ يمينًا) آخرًا، ويمينًا أوّلًا.
        ("زرُّ الشريط الثانويّ والرئيسيُّ يسارًا", *_toggle("left", "2", "0")),
        ("زرُّ الشريط الثانويّ والرئيسيُّ يمينًا", *_toggle("right", "0", "2")),
    ],
}


def _patch(path: str, edits) -> int:
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1
    if MARK in text:
        print(f"مُرقَّع مسبقًا — تخطٍّ: {os.path.basename(path)}")
        return 0
    nl = "\r\n" if "\r\n" in text else "\n"
    # عددُ المراسي فحصه main على الملفّين قبل أن يُكتب أيٌّ منهما. والمواضعُ كلُّها من الأصل ثمّ الاستبدالُ مرّةً
    # واحدة: لا يُبحث في ناتج استبدالٍ سابق.
    spots = []
    for label, old, new in edits:
        old, new = old.replace("\n", nl), new.replace("\n", nl)
        pos = text.find(old)
        if pos < 0:
            print(f"⚠️ «{label}» غائبةٌ من {os.path.basename(path)} — تغيّر المنبع.", file=sys.stderr)
            return 1
        spots.append((pos, old, new))
    out, at = [], 0
    for pos, old, new in sorted(spots):
        out += [text[at:pos], new]
        at = pos + len(old)
    out.append(text[at:])
    text = "".join(out)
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
    print(f"✅ رُقِّع {os.path.basename(path)} (ترتيبُ أزرار التخطيط للقشرة اليمينيّة).")
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_layout_control_order.py <جذر شجرة المنبع>", file=sys.stderr)
        return 2
    root = sys.argv[1]
    # الملفّان يُفحصان قبل أن يُكتب أيٌّ منهما: لا يبقى أحدُهما مرقَّعًا والآخرُ لا.
    for rel, edits in EDITS.items():
        path = os.path.join(root, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
            return 1
        if MARK in text:
            continue
        nl = "\r\n" if "\r\n" in text else "\n"
        for label, old, _new in edits:
            n = text.count(old.replace("\n", nl))
            if n != 1:
                print(f"⚠️ «{label}» وقعت {n} مرّةً لا مرّةً واحدة في {os.path.basename(path)} — تغيّر المنبع.",
                      file=sys.stderr)
                return 1
    for rel, edits in EDITS.items():
        rc = _patch(os.path.join(root, *rel.split("/")), edits)
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
