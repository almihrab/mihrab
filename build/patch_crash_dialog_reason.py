#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: رسالةُ انهيار الصفحة عنوانُها جملةٌ واحدة، وسببُها بالعربيّة في سطر التفاصيل [T169] — الطبقة 3.

## المشكلة (قيست، لا استُنتِجت)

حين تنهار صفحةُ النافذة يعرض ‏windowImpl.ts مربّعَ النظام، ونصُّه الرئيسيّ (‏`message`، يظهر بخطٍّ كبير) قالبٌ يحمل كلمةَ Electron والرمز:

    message = localize('appGoneDetails', "The window terminated unexpectedly (reason: '{0}', code: '{1}')", details.reason, details.exitCode ?? '<unknown>');

وترجمتُه «انتهت النافذة بشكل غير متوقع (السبب: '{0}'، الرمز: '{1}')». أسقطنا الصفحةَ (‏CDP ‏Page.crash) في
1.143.18245 على ويندوز وقرأنا المربّعَ بـUI Automation وبلقطة:

  | | المعروض |
  | العنوان | «… (السبب: 'crashed'، الرمز: '-2147483645')» على سطرين |
  | السبب | الكلمةُ الإنجليزيّة crashed، وعلامتا الاقتباس تنقسمان حولها |
  | الرمز | يقفز السالبُ إلى آخره في السياق اليمينيّ: «'2147483645-'» |

## ما يتغيّر

- العنوانُ جملةُ `appGone` وحدها، بلا معاملات، في كلّ لغة: «توقّفت النافذة عن العمل فجأةً».
- السببُ والرمز سطرٌ ثانٍ في التفاصيل بعد سطرٍ فارغ: `mihrab.appGoneReason` ‏«Reason: {0} (code: {1})».
  يبقى للدعم (صورةُ المربّع هي ما يرسله المستخدم) ولا يزاحم الخبر.
- كلماتُ Electron الثماني (‏RenderProcessGoneDetails.reason) يترجم كلًّا منها مفتاحٌ في حزمة اللغة؛ والنصُّ
  الإنجليزيّ هو الكلمةُ نفسُها، فالإنجليزيّةُ كالمنبع معنًى،
  ويتغيّر الموضعُ والصياغة: `Reason: crashed (code: -2147483645)`. وكلمةٌ لا نعرفها تمرّ كما هي.
- الرمزُ وكلمةٌ لا نعرفها بين علامتي LRM ‏(U+200E): يبقى السالبُ في أوّل الرمز. لا عزلَ FSI/LRI: مربّعاتُ
  النظام (‏TaskDialog على ويندوز، ‏NSAlert على ماك) لا يُضمن دعمُها له.
- أسطرُ التفاصيل الثلاثة (سطرُ السبب، وجملتا «نعتذر…») بين RLE وPDF ‏(U+202B…U+202C) في حزمة اللغة لا هنا، فلا تمسّ
  الإنجليزيّة. قِيس على ويندوز 2025: TaskDialog يرسم الفقرةَ من اليسار (وElectron لا يطلب له اتّجاهًا)، فكان الرمزُ يقع
  يمينَ «السبب: انهيار» والنقطةُ في أوّل الجملة. وجُرّبت العلامتان هناك في الرسائل المخبوزة فاستقام الترتيب. والعنوانُ بلا ترقيمٍ فلا يحتاجهما،
  والمحاذاةُ تبقى يسارًا.

ومربّعُ «النافذة لا تستجيب» بلا سبب ولا رمز، فلا يمسّه شيء. وقوالبُ «exit code» الأخرى في المنبع (الطرفيّة،
والمحادثة، وSSH) نصوصٌ داخل الواجهة لا مربّعُ انهيار، خارج هذه المهمّة.

idempotent عبر الوسم mihrab-gone-reason. المرساتان تُعدّان قبل أيّ كتابة. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_crash_dialog_reason.py <مسار windowImpl.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-gone-reason"

# كلماتُ ‏RenderProcessGoneDetails.reason في Electron، بترتيب توثيقه. نصُّ كلٍّ منها الإنجليزيُّ هو الكلمةُ نفسُها.
REASONS = ("clean-exit", "abnormal-exit", "killed", "crashed", "oom", "launch-failed", "integrity-failure",
           "memory-eviction")


def reason_key(reason: str) -> str:
    """مفتاحُ ترجمة الكلمة في حزمة اللغة: ‏mihrab.goneReason.<الكلمة>."""
    return "mihrab.goneReason." + reason


# المرساةُ الأولى: العنوانُ كلُّه بفرعيه.
MESSAGE_ANCHOR = (
    "\t\t\t\t\tlet message: string;\n"
    "\t\t\t\t\tif (!details) {\n"
    "\t\t\t\t\t\tmessage = localize('appGone', \"The window terminated unexpectedly\");\n"
    "\t\t\t\t\t} else {\n"
    "\t\t\t\t\t\tmessage = localize('appGoneDetails', \"The window terminated unexpectedly (reason: '{0}', code: '{1}')\","
    " details.reason, details.exitCode ?? '<unknown>');\n"
    "\t\t\t\t\t}\n"
)

_CASES = "".join(
    f"\t\t\t\t\t\t\tcase '{r}': return localize('{reason_key(r)}', \"{r}\");\n" for r in REASONS
)

# تعليقُ الملفّ المنبعيّ ASCII كأخواته: يبقى صالحًا إن رُفع الإصلاحُ إلى المنبع.
MESSAGE_REPLACEMENT = (
    "\t\t\t\t\t// Mihrab [T169]: the title is one short sentence in every language; reason and code move to the detail,\n"
    "\t\t\t\t\t// the reason as a localized noun, and the code between LRM marks so its minus sign stays in front in RTL text.\n"
    "\t\t\t\t\tconst message = localize('appGone', \"The window terminated unexpectedly\");\n"
    "\t\t\t\t\tconst mihrabLtr = (text: string) => '\\u200e' + text + '\\u200e';\n"
    "\t\t\t\t\tconst mihrabGoneReason = (reason: string | undefined): string => {\n"
    "\t\t\t\t\t\tswitch (reason) {\n"
    + _CASES +
    "\t\t\t\t\t\t\tdefault: return mihrabLtr(reason ?? '<unknown>');\n"
    "\t\t\t\t\t\t}\n"
    "\t\t\t\t\t};\n"
    "\t\t\t\t\tconst mihrabGone = details ? '\\n\\n' + localize('mihrab.appGoneReason', \"Reason: {0} (code: {1})\","
    " mihrabGoneReason(details.reason), mihrabLtr(String(details.exitCode ?? '<unknown>'))) : ''; /* " + MARK + " */\n"
)

# المرساةُ الثانية: التفاصيلُ بفرعيها، ويُلحق بها سطرُ السبب.
DETAIL_ANCHOR = (
    "\t\t\t\t\t\tdetail: this._config?.workspace ?\n"
    "\t\t\t\t\t\t\tlocalize('appGoneDetailWorkspace', \"We are sorry for the inconvenience. You can reopen the window to continue where you left off.\") :\n"
    "\t\t\t\t\t\t\tlocalize('appGoneDetailEmptyWindow', \"We are sorry for the inconvenience. You can open a new empty window to start again.\"),\n"
)

DETAIL_REPLACEMENT = (
    "\t\t\t\t\t\tdetail: (this._config?.workspace ?\n"
    "\t\t\t\t\t\t\tlocalize('appGoneDetailWorkspace', \"We are sorry for the inconvenience. You can reopen the window to continue where you left off.\") :\n"
    "\t\t\t\t\t\t\tlocalize('appGoneDetailEmptyWindow', \"We are sorry for the inconvenience. You can open a new empty window to start again.\")) + mihrabGone,\n"
)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_crash_dialog_reason.py <مسار windowImpl.ts>", file=sys.stderr)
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
    pairs = [(MESSAGE_ANCHOR, MESSAGE_REPLACEMENT, "عنوانُ رسالة الانهيار"),
             (DETAIL_ANCHOR, DETAIL_REPLACEMENT, "تفاصيلُ رسالة الانهيار")]
    # المرساتان تُعدّان قبل أيّ تبديل: لا نصفُ رقعة.
    for anchor, _, name in pairs:
        n = text.count(anchor.replace("\n", nl))
        if n != 1:
            print(f"⚠️ {name} وقع {n} مرّةً لا مرّةً واحدة في windowImpl.ts — تغيّر المنبع.", file=sys.stderr)
            return 1
    for anchor, replacement, _ in pairs:
        text = text.replace(anchor.replace("\n", nl), replacement.replace("\n", nl), 1)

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

    print("✅ رُقِّع windowImpl.ts (رسالةُ الانهيار: العنوانُ جملة، والسببُ بالعربيّة في التفاصيل).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
