#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تباعدُ شبكة منتقي الأيقونات منطقيٌّ لا فيزيائيّ [RTL-5] — الطبقة 3.

## المشكلة

شبكةُ منتقي الأيقونات تتدفّق باتّجاه الواجهة (‏`patches/mihrab-rtl.css` القسم 49 [RTL-4]). لكنّ `layout()` في
‏`src/vs/base/browser/ui/icons/iconSelectBox.ts` يوزّع العرضَ الزائد بخصائص **فيزيائيّة** من JS: هامشٌ أيمن
(‏`marginRight`) على كلّ رمز، وحشوٌ أيسرُ وأيمن (‏`paddingLeft`/`paddingRight`) على الحاوية. في LTR يقع الهامشُ بعد
الرمز فيلتصق الصفُّ بحافّته الأولى. وفي RTL يقع **قبله**: يبتعد الصفُّ عن الحافّة اليمنى بمقدار الهامش ويلتصق
باليسرى، فتبدو الشبكةُ مزاحةً عن بدايتها.

## الحلّ

الخصائصُ نفسُها بأسمائها المنطقيّة: ‏`marginInlineEnd` و`paddingInlineStart`/`paddingInlineEnd`. في LTR هي
‏`marginRight`/`paddingLeft`/`paddingRight` بعينها، فلا يتغيّر شيءٌ في واجهةٍ من اليسار. وفي RTL تنقلب مع الاتّجاه،
فيبقى الصفُّ على حافّته الأولى في الاتّجاهين. والقيمُ كما يحسبها المنبع.

كلُّ سطرٍ يقع **مرّةً واحدة** بنصّه في المنبع، وإلّا يفشل البناء. ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليق). يتبع نهاياتِ
الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_icon_select_rtl_layout.py <مسار iconSelectBox.ts في base/browser/ui/icons>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "/* mihrab-rtl-icon-layout */"
# موضعُ الوسم: أوّلُ سطرٍ في توزيع العرض الزائد.
ANCHOR = "\t\tconst extraSpace = iconsContainerWidth % this.iconContainerWidth;"
NOTE = ("\t\t" + MARK + " // محراب [RTL-5]: التباعدُ بالخصائص المنطقيّة، فيبقى الصفُّ على حافّته الأولى في RTL "
        "(mihrab-rtl.css القسم 49).")
# (سطرُ المنبع، بديلُه): الخاصّيّةُ الفيزيائيّة ⇐ المنطقيّة، والقيمةُ كما هي.
REPLACE = (
    ("\t\t\telement.style.marginRight = `${iconElementMargin}px`;",
     "\t\t\telement.style.marginInlineEnd = `${iconElementMargin}px`;"),
    ("\t\t\tthis.iconsContainer.style.paddingLeft = `${Math.floor(containerPadding / 2)}px`;",
     "\t\t\tthis.iconsContainer.style.paddingInlineStart = `${Math.floor(containerPadding / 2)}px`;"),
    ("\t\t\tthis.iconsContainer.style.paddingRight = `${Math.ceil(containerPadding / 2)}px`;",
     "\t\t\tthis.iconsContainer.style.paddingInlineEnd = `${Math.ceil(containerPadding / 2)}px`;"),
)


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    for line in (ANCHOR, *(old for old, _new in REPLACE)):
        n = text.count(line + "\n") + text.count(line + "\r\n")
        if n != 1:
            return text, (f"«{line.strip()}» وقع {n} مرّةً لا مرّةً واحدة — تغيّر توزيعُ العرض في layout() "
                          "في المنبع، ولا يُرقَّع موضعٌ لم يُقرأ [RTL-5]")
    nl = "\r\n" if "\r\n" in text else "\n"
    for old, new in REPLACE:
        text = text.replace(old + nl, new + nl, 1)
    text = text.replace(ANCHOR + nl, NOTE + nl + ANCHOR + nl, 1)
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_icon_select_rtl_layout.py <مسار iconSelectBox.ts>", file=sys.stderr)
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
    print("✅ رُقِّع iconSelectBox.ts (تباعدُ شبكة المنتقي بالخصائص المنطقيّة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
