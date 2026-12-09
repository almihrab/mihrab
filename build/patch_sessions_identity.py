#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: ورقةُ الهويّة في نافذة الوكلاء (Agents) — الطبقة 3 [VA-05 · BR-07].

## المشكلة

نافذةُ الوكلاء حزمةٌ مستقلّة: مدخلُها `src/vs/sessions/browser/workbench.ts`، ومنه يُبنى
`sessions.desktop.main.css`. وهي **لا تستورد** `src/vs/workbench/browser/workbench.ts` الذي يحقن فيه
`patch_workbench_rtl.py` استيرادَ الأوراق. فقواعدُ `patches/mihrab-identity.css` لا تصلها، وما تستبدله
الورقةُ في المحرّر يبقى فيها بهويّة VS Code: رمزُ VS Code في خطّ الرموز (القسم 35) وعلامةُ «يعمل…»
في المحادثة (القسم 34).

## الحلّ

سطرُ استيرادٍ واحد بعد أوراق workbench.ts النافذة نفسِها. وقواعدُ الورقة تفوز بخصوصيّتها، لا بترتيبها في الحزمة.
والورقةُ لا تُنسَخ هنا: خطوةُ `shell_assets` تنسخها إلى `src/vs/workbench/browser/media/` قبل هذه
الخطوة، والاستيرادُ يشير إليها هناك، فلا نسخةَ ثانيةً تنجرف عن الأولى.

ورقتا الاتّجاه والزجاج **لا** تُستوردان هنا: نافذةُ الوكلاء ليست معرَّبةَ الاتّجاه بعد، والزجاجُ يفترض
بطاقاتِ المحرّر. هذا قرارُ نطاق لا سهو.

idempotent عبر الوسم mihrab-identity. كتابةٌ ذرّيّة تحفظ نهاياتِ أسطر الملفّ [CRLF-01]. Python 3.12-آمن.
الاستعمال: python patch_sessions_identity.py <مسار src/vs/sessions/browser/workbench.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-identity"

# مرساةُ الاستيراد: آخرُ أوراق workbench.ts النافذة. الاستيرادُ بعدها فتأتي ورقةُ الهويّة بعد أوراقه هو، لا أخيرةً في
# الحزمة (‏esbuild يرتّب CSS بترتيب استيراد JS، وأوراقُ الإسهامات كالمحادثة تُستورد بعده). والفوزُ بالخصوصيّة لا بالترتيب.
ANCHOR = "import './media/phoneLayout.css';"
IMPORT = "\nimport '../../workbench/browser/media/mihrab-identity.css'; /* mihrab-identity */"


def _write(path: str, text: str) -> bool:
    """كتابةٌ ذرّيّة (‏tmp ثمّ `os.replace`)، والمُدرَجُ يتبع نهاياتِ الملفّ [CRLF-01]: شجرةُ ويندوز تُستنسَخ
    بـ`core.autocrlf`، وسطرٌ بـ`\\n` في ملفٍّ أغلبُه CRLF يُنتج ملفًّا مختلطَ النهايات."""
    _crlf = text.count("\r\n")
    if _crlf > text.count("\n") - _crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
        return True
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return False


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_sessions_identity.py <مسار src/vs/sessions/browser/workbench.ts>",
              file=sys.stderr)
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
    if text.count(ANCHOR) != 1:
        print(f"⚠️ مرساةُ الاستيراد «{ANCHOR}» وقعت {text.count(ANCHOR)} مرّةً لا مرّةً واحدة في "
              "workbench.ts لنافذة الوكلاء — ربّما تغيّر المنبع.", file=sys.stderr)
        return 1

    text = text.replace(ANCHOR, ANCHOR + IMPORT, 1)
    if not _write(path, text):
        return 1
    print("✅ رُقِّع workbench.ts لنافذة الوكلاء (استيرادُ ورقة الهويّة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
