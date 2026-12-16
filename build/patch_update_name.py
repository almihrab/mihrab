#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""واجهةُ التحديث تسمّي المنتجَ «محراب» لا «Mihrab»: الاسمُ الطويلُ في نصوصها، والقصيرُ يبقى للبحث [BR-13] — الطبقة 3.

## العطب، مقيسًا

واجهةُ التحديث في المنبع تكتب الاسمَ القصير (‏`nameShort`)، وهو في محراب «Mihrab» بحروفٍ لاتينيّة (يلزم لاتينيًّا:
مساراتٌ وترويسةُ User-Agent [UA-01]). فيراه المستخدمُ العربيُّ لاتينيًّا وسط جملةٍ عربيّة، في ثلاثة مواضع:

  • فئةُ أوامر التحديث الخمسة في لوحة الأوامر: «Mihrab: البحث عن تحديثات...» (رُئيت في الاختبار الحيّ [UPD-04]).
  • شاراتُ التحديث على أيقونة الإعدادات: «تحديث جديد لـ Mihrab متاح.» وأخواتُها الأربع (من الشيفرة).
  • تلميحُ التحديث: «جارٍ إعادة تشغيل Mihrab»، ورسالةُ التشغيل كمسؤول (من الشيفرة).

وترجماتُ هذه النصوص في حزمة اللغة تُكتب لاسمٍ في موضع {0} («جارٍ تنزيل تحديث {0}...»)، وتحرسها test_update_name.py.

والاسمُ الطويل (‏`nameLong`، «محراب») هو ما يحمله عنوانُ النافذة ونافذةُ «حول» في كلّ لغة.

## ما يُرقَّع

‏`nameShort` في هذه المواضع وحدَها يصير `nameLong`. وفي الفئة يبقى `original` على `nameShort`: هو ما يطابقه البحثُ
بالإنجليزيّة في لوحة الأوامر («Mihrab: Check for Updates»)، فلا يضيع على من يكتبه.

لكلّ موضعٍ عددٌ منتظَر: أقلُّ أو أكثرُ يُفشِل — المنبعُ تغيّر، ولا يُرقَّع ما لم يُقرأ. ومُرقَّعٌ سلفًا (الوسمُ بعددِه،
ولا أثرَ للقديم) يُتخطّى، ونصفُ ترقيعٍ يُفشِل. ويتبع نهاياتِ الملفّ (LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.

الاستعمال: python patch_update_name.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "/* mihrab-update-name */ "

# ‏`FILES` مساراتٌ حرفيّة (يقرؤها المانيفست وL1 بالشجرة النحويّة).
FILES = [
    "src/vs/workbench/contrib/update/browser/update.contribution.ts",
    "src/vs/workbench/contrib/update/browser/update.ts",
    "src/vs/workbench/contrib/update/browser/updateTooltip.ts",
]
_CONTRIB, _UPDATE, _TOOLTIP = FILES

# {ملفّ: [(القديم، العدد المنتظَر، الجديد)]}
EDITS = {
    _CONTRIB: [("category: { value: product.nameShort, original: product.nameShort }", 5,
                "category: { value: " + MARK + "product.nameLong, original: product.nameShort }")],
    _UPDATE: [(", this.productService.nameShort));", 5, ", " + MARK + "this.productService.nameLong));")],
    _TOOLTIP: [("\t\t\t\t\t\tthis.productService.nameShort),", 1, "\t\t\t\t\t\t" + MARK + "this.productService.nameLong),"),
               ("\"Restarting {0}\", this.productService.nameShort), update);", 1,
                "\"Restarting {0}\", " + MARK + "this.productService.nameLong), update);")],
}


def apply_text(rel, text):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    plan = EDITS[rel]
    want = sum(n for _, n, _ in plan)
    olds = sum(text.count(old) for old, _, _ in plan)
    marks = text.count(MARK)
    if marks:
        news = sum(text.count(new) for _, _, new in plan)
        if olds or marks != want or news != want:
            return None, (f"الوسمُ {marks} مرّةً والقديمُ {olds} والجديدُ {news}، والمنتظَرُ الوسمُ والجديدُ {want} "
                          "مرّةً بلا قديم: نصفُ ترقيع. أعِده من المنبع ثمّ رقِّع من جديد")
        return text, "skip"
    for old, n, new in plan:
        got = text.count(old)
        if got != n:
            return None, (f"«{old.strip()}» وقع {got} مرّةً والمنتظَرُ {n}: تغيّر المنبع. اقرأ المواضعَ الجديدة "
                          "وحدِّث العددَ في EDITS")
        text = text.replace(old, new)
    return text, None


def _patch(root, rel):
    path = os.path.join(root, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {rel}: {e}", file=sys.stderr)
        return False
    new, why = apply_text(rel, text)
    if why == "skip":
        print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
        return True
    if new is None:
        print(f"❌ {rel}: {why} [BR-13]", file=sys.stderr)
        return False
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
        print(f"⚠️ تعذّر كتابة {rel}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {rel}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_update_name.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    ok = True
    for rel in FILES:
        ok = _patch(sys.argv[1], rel) and ok
    if not ok:
        print("❌ رقعةُ اسم المنتج في واجهة التحديث لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ واجهةُ التحديث تسمّي المنتجَ باسمه الطويل [BR-13]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
