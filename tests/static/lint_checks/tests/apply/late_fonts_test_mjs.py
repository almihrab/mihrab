# -*- coding: utf-8 -*-
"""‏`tests/apply/late_fonts.test.mjs`: الاختبارُ السلوكيّ للخطّ الذي يصل بعد أوّل رسمٍ يجري في CI [T359].
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module tests.apply.late_fonts_test_mjs`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_TEST = "node tests/apply/late_fonts.test.mjs"


@check("الخطُّ المتأخّر: اختبارُه السلوكيّ خطوةٌ في CI تُفشِل السير [T359]",
       subject="tests/apply/late_fonts.test.mjs", reads=[".github/workflows/ci.yml"])
def _late_fonts_test_in_ci():
    yml = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    steps = [s for s in re.split(r"\n(?=      - )", yml) if _TEST in s]
    assert len(steps) == 1, f"الاختبارُ في {len(steps)} خطوةٍ من ci.yml لا واحدة"
    lines = [l.strip() for l in steps[0].splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(lines) == 2 and lines[0].startswith("- name:") and lines[1] == "run: " + _TEST, f"خطوةُ الاختبار ليست أمرًا واحدًا بلا شرط: {lines}"
