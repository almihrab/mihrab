# -*- coding: utf-8 -*-
"""سجلُّ المُصابات: محمِّلُ مواصفته (‏`tests/meta/mutants_spec.py`) ومجلّدُه واستثناؤه من الكنس [TST-05] [TST-04].

مساعدٌ بلا فحوص: تستورده نقطةُ الدخول (عقدُ السجلّ وحرّاسُ الوحدات) ومرآةُ لوح الحالة (‏`docs/milestones_md.py`)،
ومرآةُ urls.json تستورد منه مجلّدَ السجلّ واستثناءَه (‏`_MUTANTS_DIR` و`_in_mutants`).
منقولٌ من نقطة الدخول كما هو.
"""
import functools
import os

from lint_checks._framework import ROOT

# سجلُّ المُصابات مجلّدٌ لا ملفّ [TST-05]: ملفٌّ لكلّ حارس، فيُستثنى ويُعَدّ **بالبادئة** وحدةً واحدة —
# مُصابٌ ينتقل بين ملفّاته لا يمسّ استثناءً ولا عددًا. والمحمِّلُ وحده يقرؤه (‏`tests/meta/mutants_spec.py`).
_MUTANTS_DIR = "tests/meta/mutants"


def _in_mutants(rel):
    return rel.startswith(_MUTANTS_DIR + "/")


# ‏المسارُ يُثبَّت عند الاستيراد كـ`_POLICY_LINKS_PY`: الاختباراتُ تبدّل `ROOT`.
_MUTANTS_SPEC_PY = os.path.join(ROOT, "tests", "meta", "mutants_spec.py")


@functools.lru_cache(maxsize=None)
def _mutants_spec():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_mutants_spec", _MUTANTS_SPEC_PY)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m
