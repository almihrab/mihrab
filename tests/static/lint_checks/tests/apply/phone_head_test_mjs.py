# -*- coding: utf-8 -*-
"""‏`tests/apply/phone_head.test.mjs`: الاختبارُ السلوكيّ لرأس الهاتف يجري في CI [PHN-01 · T623].
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module tests.apply.phone_head_test_mjs`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_TEST = "node --experimental-strip-types tests/apply/phone_head.test.mjs"


@check("رأسُ الهاتف: اختبارُه السلوكيّ خطوةٌ في CI تُفشِل السير [T623]، ويشغّله tests/run.sh محلّيًّا",
       subject="tests/apply/phone_head.test.mjs", reads=[".github/workflows/ci.yml", "tests/run.sh"])
def _phone_head_test_in_ci():
    yml = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    steps = [s for s in re.split(r"\n(?=      - )", yml) if _TEST in s]
    assert len(steps) == 1, f"الاختبارُ في {len(steps)} خطوةٍ من ci.yml لا واحدة"
    lines = [l.strip() for l in steps[0].splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(lines) == 2 and lines[0].startswith("- name:") and lines[1] == "run: " + _TEST, f"خطوةُ الاختبار ليست أمرًا واحدًا بلا شرط: {lines}"
    run = _read(os.path.join(ROOT, "tests", "run.sh"))
    assert re.search(r'^  node --experimental-strip-types "\$HERE/apply/phone_head\.test\.mjs" \|\| rc=1$', run, re.M), \
        "tests/run.sh لا يشغّل اختبارَ رأس الهاتف، أو لا يُفشِله، فلا يراه من يشغّل الاختبارات محلّيًّا [T665]"
