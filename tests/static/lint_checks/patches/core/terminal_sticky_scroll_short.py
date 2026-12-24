# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/046-terminal-sticky-scroll-short.patch` [T349]: التمريرُ اللاصق يُخفى حين لا تتّسع له الطرفيّة.
مِجَسُّ L2 يعدّ الخروجَ المبكّر في الحزمة بعد بناءٍ كامل، وهذا يحسب شرطَه من الرقعة قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.terminal_sticky_scroll_short`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/046-terminal-sticky-scroll-short.patch"
_SNAPSHOT = ("tests/apply/snapshot/src/vs/workbench/contrib/terminalContrib/stickyScroll/browser/"
             "terminalStickyScrollOverlay.ts")

_CAP_LINE = "const maxLineCount = Math.min(this._rawMaxLineCount, Math.floor(xterm.rows * Constants.StickyScrollPercentageCap));"


@check("التمريرُ اللاصق في الرقعة 046 يُخفى في طرفيّةٍ من سطرٍ أو سطرين، ويبقى من ثلاثةٍ فأكثر [T349]",
       subject=_REL, reads=["patches/manifest.py", _SNAPSHOT])
def _sticky_scroll_hidden_when_short():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    cap = re.findall(r"StickyScrollPercentageCap = (0\.\d+)", _read(os.path.join(ROOT, _SNAPSHOT)))
    assert len(cap) == 1, f"نسبةُ التمرير اللاصق في اللقطة {cap} لا قيمةٌ واحدة — تغيّر شكلُ المنبع"
    lines = _read(os.path.join(ROOT, _REL)).splitlines()
    code = [l[1:].strip() for l in lines if l.startswith("+") and not l.startswith("+++")]
    code = [l for l in code if l and not l.startswith("//")]
    cond = re.fullmatch(r"if \(maxLineCount < (\d+)\) \{", code[0]) if code else None
    assert cond and code[1:] == ["this._setVisible(false);", "return;", "}"], (
        f"{_REL} لا تُخفي التمريرَ اللاصق بشرطٍ على maxLineCount وحده: {code}")
    before = next(l for l in reversed(lines[:next(i for i, l in enumerate(lines) if re.match(r"\+\s*if", l))])
                  if l.startswith(" ") and l.strip())
    assert before.strip() == _CAP_LINE, f"{_REL}: الشرطُ لا يلي حسابَ maxLineCount كما يحسبه هذا الفحص بل «{before.strip()}»"
    # ‏5 افتراضُ الإعداد `maxLineCount`. وأيُّ قيمةٍ له من 1 فأكثر تعطي النتيجةَ نفسَها هنا.
    hidden = [rows for rows in range(1, 13) if min(5, int(rows * float(cap[0]))) < int(cond[1])]
    assert hidden == [1, 2], f"التمريرُ اللاصق يُخفى في طرفيّةٍ أسطرُها {hidden} لا [1, 2]"
