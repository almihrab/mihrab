#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أسهمُ منتقي الأيقونات تتبع اتّجاهَ شبكته [RTL-4] — الطبقة 3.

## المشكلة

شبكةُ منتقي الأيقونات (‏`IconSelectBox`: أيقونةُ الطرفيّة والملفّ الشخصيّ) تتدفّق باتّجاه الواجهة: في القشرة
اليمينيّة يقع الرمزُ الأوّل يمينًا والتالي إلى يساره (‏`patches/mihrab-rtl.css` القسم 49). لكنّ أسهمَ لوحة المفاتيح
مربوطةٌ فيزيائيًّا (‏`src/vs/workbench/services/userDataProfile/browser/iconSelectBox.ts`): ‏→ للتالي و← للسابق. فبعد
قلب الشبكة يقفز ‏→ يسارًا، عكسَ السهم.

## الحلّ

دالّةٌ صغيرةٌ تقرأ الاتّجاهَ **المحسوب** لعقدة المنتقي، وفي معالجَي السهمين الأفقيّين: في RTL يصير ‏→ للسابق و←
للتالي. الاتّجاهُ من العقدة نفسِها لا من إعداد: منتقي شريط المشاريع في نافذة الوكلاء (وهي من اليسار بعد) يبقى كما
هو، وأيُّ منتقٍ يبلغه الاتّجاهُ يتبعه. والسهمان العموديّان لا يتغيّران.

كلُّ موضعٍ يقع **مرّةً واحدة** بنصّه في المنبع، وإلّا يفشل البناء. ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليق). يتبع نهاياتِ
الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_icon_select_rtl_keys.py <مسار iconSelectBox.ts في workbench/services/userDataProfile/browser>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "/* mihrab-rtl-icon-keys */"
ANCHOR = "export class WorkbenchIconSelectBox extends IconSelectBox {"
HELPER = (
    MARK,
    "// محراب [RTL-4]: شبكةُ المنتقي تتدفّق باتّجاه الواجهة (mihrab-rtl.css القسم 49)، فالسهمان الأفقيّان يتبعانها.",
    "// يُقرأ اتّجاهُ عقدة المنتقي لا حاويةِ الشبكة: لا قاعدةَ بينهما تغيّر direction (يقيسه L0).",
    "function mihrabIsRtl(box: IconSelectBox): boolean {",
    "\treturn dom.getWindow(box.domNode).getComputedStyle(box.domNode).direction === 'rtl';",
    "}",
    "",
)
# (موضعُ المنبع، بديلُه): جسمُ معالج ‏→ (التالي) ثمّ ← (السابق). السطرُ بمسافاته البادئة، فلا يطابق إلّا هو.
REPLACE = (
    ("\t\t\tselectBox.focusNext();",
     ("\t\t\tif (mihrabIsRtl(selectBox)) {", "\t\t\t\tselectBox.focusPrevious();", "\t\t\t} else {",
      "\t\t\t\tselectBox.focusNext();", "\t\t\t}")),
    ("\t\t\tselectBox.focusPrevious();",
     ("\t\t\tif (mihrabIsRtl(selectBox)) {", "\t\t\t\tselectBox.focusNext();", "\t\t\t} else {",
      "\t\t\t\tselectBox.focusPrevious();", "\t\t\t}")),
)
# ما يجب أن يكون في الملفّ ليصحّ الحقن: `dom` مستورَدٌ بهذا الاسم، والمعالجان على السهمين اللذين نقلبهما.
REQUIRED = (
    "import * as dom from '../../../../base/browser/dom.js';",
    "\tprimary: KeyCode.RightArrow,",
    "\tprimary: KeyCode.LeftArrow,",
)


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    for need in (ANCHOR, *REQUIRED):
        if text.count(need) != 1:
            return text, f"«{need.strip()}» وقع {text.count(need)} مرّةً لا مرّةً واحدة — تغيّر ملفُّ المنبع [RTL-4]"
    for old, _new in REPLACE:
        if text.count(old + "\n") + text.count(old + "\r\n") != 1:
            return text, (f"«{old.strip()}» وقع {text.count(old)} مرّةً لا مرّةً واحدة — تغيّرت معالجاتُ الأسهم في "
                          "المنبع، ولا يُرقَّع موضعٌ لم يُقرأ [RTL-4]")
    # المعالجُ الذي فيه focusNext هو معالجُ ‏→: لو تبادل المنبعُ السهمين لقلبنا ما لا يحتاج قلبًا.
    # ‏`find` لا `index`: موضعٌ غائبٌ يصير رسالةً لا استثناءً، ولو سقط فحصُ العدد أعلاه.
    right, left = text.find("\tprimary: KeyCode.RightArrow,"), text.find("\tprimary: KeyCode.LeftArrow,")
    nxt, prv = text.find(REPLACE[0][0]), text.find(REPLACE[1][0])
    if -1 in (right, left, nxt, prv) or not (right < nxt < left < prv):
        return text, "ترتيبُ معالجَي ‏→ و← أو جسماهما تغيّر في المنبع — فراجِعه قبل الترقيع [RTL-4]"
    nl = "\r\n" if "\r\n" in text else "\n"
    # الاستبدالُ من الآخر إلى الأوّل كي لا يزيح الأوّلُ موضعَ الثاني، وكلٌّ في موضعه المقيس.
    for (old, new), at in sorted(zip(REPLACE, (nxt, prv)), key=lambda p: -p[1]):
        text = text[:at] + nl.join(new) + text[at + len(old):]
    text = text.replace(ANCHOR, nl.join(HELPER) + nl + ANCHOR, 1)
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_icon_select_rtl_keys.py <مسار iconSelectBox.ts>", file=sys.stderr)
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
    new, err = patch(text)
    if err:
        print(f"⚠️ {err}", file=sys.stderr)
        return 1
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1
    print("✅ رُقِّع iconSelectBox.ts (السهمان الأفقيّان في منتقي الأيقونات يتبعان اتّجاهَ الشبكة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
