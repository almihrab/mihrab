# -*- coding: utf-8 -*-
"""‏`tests/apply/markdown_preview_scroll.test.mjs`: الاختبارُ السلوكيّ لموضع القراءة في معاينة ماركداون يجري في CI [T907].
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module tests.apply.markdown_preview_scroll_test_mjs`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_TEST = "node --experimental-strip-types tests/apply/markdown_preview_scroll.test.mjs"


@check("معاينةُ ماركداون: اختبارُه السلوكيّ خطوةٌ في CI تُفشِل السير [T907]",
       subject="tests/apply/markdown_preview_scroll.test.mjs", reads=[".github/workflows/ci.yml"])
def _markdown_preview_scroll_test_in_ci():
    yml = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    steps = [s for s in re.split(r"\n(?=      - )", yml) if _TEST in s]
    assert len(steps) == 1, f"الاختبارُ في {len(steps)} خطوةٍ من ci.yml لا واحدة"
    lines = [l.strip() for l in steps[0].splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(lines) == 2 and lines[0].startswith("- name:") and lines[1] == "run: " + _TEST, f"خطوةُ الاختبار ليست أمرًا واحدًا بلا شرط: {lines}"
