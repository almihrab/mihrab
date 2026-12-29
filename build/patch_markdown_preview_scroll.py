#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""معاينةُ ماركداون تبقى عند موضع القراءة بعد إخفائها [T907] — المقترح م-١٠٤.

المعاينةُ التي تختفي (بعد «الملفّات» على الهاتف، أو خلف تبويبٍ آخر) تُحذف صفحتُها، ثمّ تُنشأ من النصّ نفسِه حين تعود. وتحفظ الصفحةُ
موضعَ القراءة، ثمّ تقابل السطرَ الذي مُرِّرت إليه بالسطر الذي فُتحت عليه، وهو مكتوبٌ في نصّها، فإن اختلفا تركت الموضعَ المحفوظ. فمن مرّر
المعاينةَ عاد إلى حيث فتحها.

والحلّ: تحفظ معه رقمَ صفحتها (‏`page`)، وهو الرقمُ العشوائيُّ (‏nonce) الذي تكتبه الإضافةُ في سكربتات كلِّ نصٍّ ترسمه. فإن عاد النصُّ نفسُه بقي الموضع،
وإن رُسم من جديدٍ فالحكمُ للمنبع كما كان. والسطرُ وحدَه لا يكفي: من عدّل الملفَّ عند سطر الفتح نفسِه والمعاينةُ مخفيّةٌ يريد أن تذهب إليه.
يشغّل السطورَ المرقَّعة `tests/apply/markdown_preview_scroll.test.mjs`.

كلُّ مرساةٍ مرّةً واحدة وإلّا فشل البناء. ومُرقَّعٌ سلفًا يُتخطّى، ويتبع نهاياتِ الملفّ [CRLF-01]، وكتابتُه ذرّيّة.
الاستعمال: python patch_markdown_preview_scroll.py <مسار extensions/markdown-language-features/preview-src/index.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "page?: string;"

EDITS = (
    ("	line?: number;\n	fragment?: string;\n",
     "	line?: number;\n"
     "	/** The nonce of the html this state was saved from. It is new each time the preview is rendered. */\n"
     "	page?: string;\n"
     "	fragment?: string;\n"),
    ("if (typeof originalState.scrollProgress !== 'undefined'\n"
     "	&& (originalState?.resource !== state.resource || (hasStartingLine && originalState.line !== settings.settings.line))) {\n"
     "	state.scrollProgress = hasStartingLine ? undefined : 0;\n"
     "}\n",
     "// A preview that was hidden is loaded again from the same html: its starting line is not a new one to go to.\n"
     "const page = document.querySelector<HTMLScriptElement>('script[nonce]')?.nonce;\n"
     "const isSamePage = !!page && originalState.page === page;\n"
     "const hasNewStartingLine = hasStartingLine && !isSamePage && originalState.line !== settings.settings.line;\n"
     "if (typeof originalState.scrollProgress !== 'undefined'\n"
     "	&& (originalState?.resource !== state.resource || hasNewStartingLine)) {\n"
     "	state.scrollProgress = hasStartingLine ? undefined : 0;\n"
     "}\n"
     "state.page = page;\n"),
)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_markdown_preview_scroll.py <مسار preview-src/index.ts>", file=sys.stderr)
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
    for old, new in EDITS:
        old, new = old.replace("\n", nl), new.replace("\n", nl)
        if text.count(old) != 1:
            print(f"⚠️ المرساةُ في {text.count(old)} موضعٍ لا واحد في {path} — ربّما تغيّر المنبع:\n{old}", file=sys.stderr)
            return 1
        text = text.replace(old, new)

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
        print(f"⚠️ تعذّرت كتابةُ {path}: {e}", file=sys.stderr)
        return 1

    print("✅ معاينةُ ماركداون تعود إلى موضع القراءة.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
