# -*- coding: utf-8 -*-
"""‏`tests/apply/webview_resource_host.test.mjs`: الاختبارُ السلوكيّ لموارد صفحات الإضافات من المضيف يجري في CI [T450].
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module tests.apply.webview_resource_host_test_mjs`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_TEST = "node tests/apply/webview_resource_host.test.mjs"


@check("مواردُ صفحات الإضافات من المضيف: اختبارُها السلوكيّ خطوةٌ في CI تُفشِل السير [T450]",
       subject="tests/apply/webview_resource_host.test.mjs", reads=[".github/workflows/ci.yml"])
def _webview_resource_host_test_in_ci():
    yml = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    steps = [s for s in re.split(r"\n(?=      - )", yml) if _TEST in s]
    assert len(steps) == 1, f"الاختبارُ في {len(steps)} خطوةٍ من ci.yml لا واحدة"
    lines = [l.strip() for l in steps[0].splitlines() if l.strip() and not l.strip().startswith("#")]
    assert len(lines) == 2 and lines[0].startswith("- name:") and lines[1] == "run: " + _TEST, f"خطوةُ الاختبار ليست أمرًا واحدًا بلا شرط: {lines}"
