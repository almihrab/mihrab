# -*- coding: utf-8 -*-
"""L0-1: كلُّ ملفّ بايثون في build/ يُصرَّف — مرقِّعٌ بخطأٍ نحويّ يُسقط البناءَ في منتصفه لا هنا.

نُقل من lint_checks/syntax.py [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.build_py_compiles` (ثانية).
"""
import glob
import os
import py_compile

from lint_checks._framework import ROOT, check

PATTERN = "build/*.py"


@check("كلّ ملفّات بايثون في build/ تُصرَّف", pattern=PATTERN)
def _compile_all():
    pys = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(pys) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقل build/؟ حدِّث PATTERN في tests/static/lint_checks/rules/build_py_compiles.py، "
                          "وإلّا عمِيَ الفحص")
    bad = []
    for path in pys:
        try:
            py_compile.compile(path, doraise=True)
        except py_compile.PyCompileError as e:
            bad.append(f"{os.path.relpath(path, ROOT).replace(os.sep, '/')}: {e.exc_type_name}: {e.exc_value}")
    assert not bad, "ملفّاتُ بايثون في build/ لا تُصرَّف:\n    " + "\n    ".join(bad)
