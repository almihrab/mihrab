# -*- coding: utf-8 -*-
"""‏`tests/apply/phone_shell.test.mjs`: الاختبارُ السلوكيّ لما بين الصفحة وتطبيق أندرويد يجري في CI [PHN-01 · T394].
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module tests.apply.phone_shell_test_mjs`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_TEST = "node --experimental-strip-types tests/apply/phone_shell.test.mjs"


@check("ما بين الصفحة وتطبيق أندرويد: اختبارُه السلوكيّ خطوةٌ في CI تُفشِل السير [T394]",
       subject="tests/apply/phone_shell.test.mjs", reads=[".github/workflows/ci.yml"])
def _phone_shell_test_in_ci():
    yml = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    steps = [s for s in re.split(r"\n(?=      - )", yml) if _TEST in s]
    assert len(steps) == 1, f"الاختبارُ في {len(steps)} خطوةٍ من ci.yml لا واحدة"
    lines = [l.strip() for l in steps[0].splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(lines) == 2 and lines[0].startswith("- name:") and lines[1] == "run: " + _TEST, f"خطوةُ الاختبار ليست أمرًا واحدًا بلا شرط: {lines}"
