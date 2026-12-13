#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""لوحُ الترحيب بلا طلبِ إعلاناتٍ من الشبكة، ولا قسمِ إعلاناتٍ فارغ [SIGN-04] — الطبقة 3.

## العطب، مقيسًا على المشحون

رقعةُ VSCodium ‏`00-community-add-announcements` تجعل لوحَ الترحيب يجلب في كلّ فتحٍ له
    https://raw.githubusercontent.com/<GH_REPO_PATH>/<branch>/announcements-extra.json
بلا اختيارٍ من المستخدم (الإعدادُ `workbench.welcomePage.extraAnnouncements` افتراضُه true). وقِيس
على بناء CI ‏1.143.18311 بوكيلٍ وسجلِّ شبكة Chromium ومراقبةِ TCP: هو أحدُ اتّصالَين اثنين فقط
بلا اختيار المستخدم. والملفُّ غيرُ موجودٍ في مستودعنا (‏404)، والقائمةُ المدمجةُ فارغة، فاللوحُ
يعرض عنوانَ «إعلانات المنبع» فوق «لا إعلانات حاليّة» — قسمًا لا يقول شيئًا.

وSignPath Foundation تشترط سردَ كلِّ اتّصالٍ بلا اختيار المستخدم مع طريقٍ لإيقافه. اتّصالٌ لا
يحمل شيئًا لا يُسرَد ولا يُوقَف: يُحذَف.

## ما يُرقَّع

  • `gettingStarted.ts`: كتلةُ الجلب تصير `this.announcementData ??= BUILTIN_ANNOUNCEMENTS;`،
    وقائمةُ الإعلانات لا تُوضَع في العمود حين تكون فارغة (‏`itemCount` صفر).
  • `gettingStarted.contribution.ts`: يُحذف الإعداد — إعدادٌ لا يفعل شيئًا كذبٌ في محرّر الإعدادات.

ولماذا مرقِّعٌ لا رقعةُ `patches/core/`: الشيفرةُ كلُّها من رقعة VSCodium، وسطرُ الجلب يحمل
`!!GH_REPO_PATH!!` بعد استبداله، أي اسمَ مستودعنا. فرقعةٌ نصّيّةٌ تحذفه يجب أن تكتبه — ورُقَعُ
`patches/core/` للاقتراح على المنبع ولا تحمل اسمَنا ولا نطاقَنا [URL-01]. والمرقِّعُ يعرف الكتلةَ
ببنيتها (أوّلُها وآخرُها، وفيها `announcements-extra.json` مرّةً واحدة) لا بالمستودع.

لكلّ موضعٍ عددٌ منتظَر (واحد): أقلُّ أو أكثرُ يُفشِل — رقعةُ VSCodium تغيّرت، ولا يُرقَّع ما لم
يُقرأ. ومُرقَّعٌ سلفًا (الوسمُ موجود، ولا أثرَ للجلب ولا للإعداد) يُتخطّى. ويتبع نهاياتِ الملفّ
(LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.

والأثرُ يُقاس في الحزمة لا هنا: بوّابة (ي-4) في build/build.sh ترفض الطلبَ والإعدادَ في حزم سطح
المكتب والويب، وتشترط أن تكون كلُّ حزمةٍ موجودةً وفيها لوحُ الترحيب.

الاستعمال: python patch_welcome_announcements.py <جذر مصدر vscode>
"""
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-no-announcements"

# ‏`FILES` مساراتٌ حرفيّة (يقرؤها المانيفست وL1 بالشجرة النحويّة).
FILES = [
    "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
    "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.contribution.ts",
]
_TS, _CONTRIB = FILES

# ما لا يبقى بعد الترقيع في أيّ ملفّ: أثرُ الجلب والإعداد.
GONE = ("announcements-extra", "extraAnnouncements")
# ‏وما لا يبقى في ملفٍّ بعينه: سطرُ reset القديم يضع القائمةَ الفارغة. ملفٌّ فيه الوسمُ ومعه أحدُها نصفُ ترقيع.
STALE = {
    _TS: GONE + ("announcementList.getDomElement());",),
    _CONTRIB: GONE,
}

# ‏(اسم، نمط، بديل). النمطُ بـ\n ويُكيَّف لنهايات الملفّ وقت التشغيل؛ يجب أن يطابق مرّةً واحدة.
_FETCH = (
    "كتلةُ الجلب",
    re.compile(
        r"\t\tif \(!this\.announcementData\) \{\n"
        r"\t\t\tconst showExtras = this\.configurationService\.getValue<boolean>\('workbench\.welcomePage\.extraAnnouncements'\);\n"
        r"(?:(?!\t\t\}\n).*\n)*?"
        r"\t\t\}\n"
        r"(?=\n\t\tannouncementList\.setEntries\(this\.announcementData\);\n)"),
    "\t\t// " + MARK + ": no network request; only the built-in list, and the section is hidden while it is empty.\n"
    "\t\tthis.announcementData ??= BUILTIN_ANNOUNCEMENTS;\n",
)
_LIST = (
    "قائمةُ الإعلانات الفارغة",
    re.compile(r"(\t\tconst announcementList = await this\.buildAnnouncementList\(\);\n)"),
    "\\1\t\t// " + MARK + ": an empty announcements list is not shown (no heading over \"no announcements\").\n"
    "\t\tconst announcementElements = announcementList.itemCount ? [announcementList.getDomElement()] : [];\n",
)
_RESET_BOTH = (
    "عمودُ الجولات والإعلانات",
    re.compile(r"reset\(rightColumn, gettingStartedList\.getDomElement\(\), announcementList\.getDomElement\(\)\);"),
    "reset(rightColumn, gettingStartedList.getDomElement(), ...announcementElements);",
)
# ‏بلا أثرٍ مرئيّ: حين لا جولات يكتب `layoutRecentList()` فوق العمود. لكنّه آخرُ موضعٍ يضع القائمةَ بلا شرط،
# فيُرقَّع اتّساقًا — وبه لا يبقى `announcementList.getDomElement())` في الملفّ (يقيسه فحصُ نصف الترقيع).
_RESET_ONE = (
    "عمودُ الإعلانات وحدها",
    re.compile(r"reset\(rightColumn, announcementList\.getDomElement\(\)\);"),
    "reset(rightColumn, ...announcementElements);",
)
_SETTING = (
    "الإعداد",
    re.compile(
        r"\t\t'workbench\.welcomePage\.extraAnnouncements': \{\n"
        r"(?:(?!\t\t\},?\n).*\n)*?"
        r"\t\t\},\n"),
    # والوسمُ مكانَ الإعداد: ملفٌّ بلا الإعداد ولا الوسم ليس «مُرقَّعًا سلفًا» بل رقعةُ VSCodium تغيّرت.
    "\t\t// " + MARK + ": the extra-announcements setting is removed with the request it controlled.\n",
)

EDITS = {
    _TS: [_FETCH, _LIST, _RESET_BOTH, _RESET_ONE],
    _CONTRIB: [_SETTING],
}


def _nl(pattern, nl):
    if nl == "\n":
        return pattern
    return re.compile(pattern.pattern.replace(r"\n", r"\r\n"))


def apply_text(rel, text):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    nl = "\r\n" if "\r\n" in text else "\n"
    left = [g for g in STALE[rel] if g in text]
    if MARK in text:
        if left:
            # ‏نصفُ ترقيع: الوسمُ ومعه أثرُ الجلب أو الإعداد أو سطرُ reset القديم. إعادةُ الترقيع تُكرّر
            # ‏`announcementElements` فلا يُصرَّف الملفّ.
            return None, "الوسمُ موجودٌ وبقي معه: " + "، ".join(left) + " — نصفُ ترقيع، لا يُرقَّع فوقه"
        return text, "skip"
    if not any(g in text for g in GONE):
        # ‏لا طلبَ ولا إعدادَ ولا وسم: ليست شجرةَ VSCodium (VS Code النقيّ مثلًا)، أو أسقط VSCodium الميزة.
        return None, ("لا طلبَ ولا إعدادَ ولا وسم — إن كانت VSCodium أسقطت الميزة فاحذف هذه الخطوةَ من "
                      "patches/manifest.py؛ وإلّا فالشجرةُ ليست شجرةَ VSCodium")
    for name, pat, repl in EDITS[rel]:
        pat = _nl(pat, nl)
        hits = pat.findall(text)
        if len(hits) != 1:
            return None, f"{name}: وقع {len(hits)} مرّةً والمنتظَرُ 1 — تغيّرت رقعةُ VSCodium، ولا يُرقَّع ما لم يُقرأ"
        if name == _FETCH[0] and text.count("announcements-extra.json") != 1:
            return None, f"{name}: ‏announcements-extra.json ليس في الملفّ مرّةً واحدة"
        text = pat.sub(lambda m: m.expand(repl.replace("\n", nl)), text, count=1)
    # ‏وما بقي خارج الكتل: قارئٌ ثانٍ للإعداد، أو سطرُ reset ثالثٌ يضع القائمة — رقعةُ VSCodium زادت ما لم يُقرأ.
    left = [g for g in STALE[rel] if g in text]
    if left:
        return None, "بقي بعد الترقيع: " + "، ".join(left)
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
        print(f"⚠️ {rel}: {why} [SIGN-04]", file=sys.stderr)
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
        print("الاستعمال: python patch_welcome_announcements.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]
    ok = True
    for rel in FILES:
        ok = _patch(root, rel) and ok
    if not ok:
        print("❌ رقعةُ إعلانات لوح الترحيب لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ لوحُ الترحيب بلا طلبِ إعلاناتٍ ولا قسمٍ فارغ [SIGN-04]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
