# -*- coding: utf-8 -*-
"""كلُّ طفرةٍ في mutants.json تجد وسمَها (‏`old`) مرّةً واحدةً في ملفّها (‏`file`) [TST-04].

‏`mutation.mjs` يُسقط الطفرةَ التي لا يجد وسمَها مرّةً واحدة — لكن حين يُشغَّل وحده. وشيفرةٌ تُنقل
(تقسيمُ lint_patchers.py إلى lint_checks/) أو تُعدَّل يتبعها الحقلان، فإن لم يتبعاها بقيت الطفرةُ في
السجلّ لا تُصيب شيئًا والحارسُ بلا مُصاب. فيُقاس هنا ساكنًا في CI.

**ولا يكون فحصًا في L0**: ‏`mutation.mjs` يزرع الطفرةَ ثمّ يشغّل حارسَها، وحارسُ مئتي طفرةٍ هو L0 —
فالوسمُ المزروعُ غائبٌ لحظتَها، ولو قاسه L0 لحمِرت كلُّ طفرةٍ به ولو لم يرَها حارسُها: ‏«قُتلت» زورًا.

ما تحت `.upstream/` يُقاس حين يحضر المنبع، ويُعلَن تخطّيه حين يغيب.

    python tests/meta/mutant_anchors.py
"""
import json
import os
import pathlib
import sys

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات


def problems(root):
    """⇒ (طفراتٌ لا تجد وسمَها مرّةً واحدة، عددُ ما قيس، عددُ ما تُخطّي لغياب المنبع)."""
    with open(os.path.join(root, "tests", "meta", "mutants.json"), encoding="utf-8") as f:
        muts = json.load(f)["mutants"]
    have_up = os.path.isdir(os.path.join(root, ".upstream"))
    bad, seen, skipped = [], 0, 0
    for m in muts:
        f = m["file"]
        if f.startswith(".upstream/") and not have_up:
            skipped += 1
            continue
        p = os.path.join(root, *f.split("/"))
        if os.path.isfile(p):
            with open(p, encoding="utf-8", newline="") as fh:
                n = fh.read().count(m["old"])
        else:
            n = -1
        seen += 1
        if n != 1:
            bad.append(f"{m['id']} ({f}: " + ("الملفُّ غائب" if n < 0 else f"الوسمُ {n} مرّة") + ")")
    return bad, seen, skipped


def main():
    bad, seen, skipped = problems(ROOT)
    for b in bad:
        print(f"  ❌ طفرةٌ لا تجد وسمَها مرّةً واحدة: {b} — نُقلت الشيفرةُ أو عُدِّلت ولم يتبعها `file`/`old`")
    if not seen:
        print("  ❌ لا طفرةَ قيس وسمُها — السجلُّ لا يُقرأ كما يُظنّ")
    if skipped:
        print(f"  ⏭️  لم يُقَس لغياب `.upstream`: {skipped} طفرة")
    print(f"─── {seen - len(bad)}/{seen} وسمًا في موضعه ───")
    return 1 if (bad or not seen) else 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8")
    sys.exit(main())
