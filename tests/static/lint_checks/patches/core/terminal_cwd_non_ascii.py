# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/068-terminal-cwd-non-ascii.patch` [T908]: مجلّدٌ باسمٍ عربيٍّ يصل إلى المحرّر من باش ماك كما هو.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.terminal_cwd_non_ascii`.
"""
import os

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/068-terminal-cwd-non-ascii.patch"


@check("الرقعةُ 068 تهرّب محارفَ التحكّم وحدَها، لا بايتاتِ الحروف التي يعدّها باش 3.2 سالبة [T908]", subject=_REL, reads=["patches/manifest.py"])
def _terminal_cwd_non_ascii():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    flat = " ".join(l[1:].strip() for l in _read(os.path.join(ROOT, _REL)).splitlines() if l.startswith("+") and not l.startswith("+++"))
    assert "if  (( val >= 0 && val < 31 )); then" in flat, f"{_REL} تهرّب البايتَ السالب، فيصير اسمُ المجلّد العربيّ رموزًا"
