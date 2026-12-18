# -*- coding: utf-8 -*-
"""مساعدُ فحوص مرقِّعات `build/` التي تُشغَّل على لقطة L1: يحمّل المرقِّعَ بلا `__pycache__`، ويعطي فرقَ الأسطر بين
النصّ قبل الترقيع وبعده. لا يسجّل فحصًا؛ تستورده مرايا patch_activitybar_card وpatch_titlebar_card
وpatch_glass_window_controls وpatch_menu_tokens. منقولٌ من card.py كما هو [TST-04].

وترتيبُ المرقِّعات بعد متطلَّباتها (‏PATCHER_PREREQUISITES) يقيسه `_apply_plan_shape` (‏patches/manifest.py) على
APPLY_STEPS — وهي ما يطبّقه البناءُ والتشغيلُ الحيّ وL1 معًا، فلا نسخةَ ثانيةً للترتيب تُقاس في هذه المرايا.
"""
import os
import sys

from lint_checks._framework import ROOT


def _load_build_module(fname, modname):
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(ROOT, "build", fname))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


def _diff_lines(before, after):
    import difflib
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=""))
    return ([d[1:] for d in diff if d.startswith("-") and not d.startswith("---")],
            [d[1:] for d in diff if d.startswith("+") and not d.startswith("+++")])
