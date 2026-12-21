# -*- coding: utf-8 -*-
"""سجلُّ الطفرات (‏`tests/meta/mutants/**/*.json`): ملفٌّ لكلّ حارس، مرتَّبٌ بلا تكرار، ولا ملفَّ قديمًا؛ يقرؤه
`tests/meta/mutants_spec.py` ويحكم عليه، والفحصُ يحمرّ برسالته [TST-05].

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.mutants_registry` (ثوانٍ).
"""
from lint_checks._framework import ROOT, check
from lint_checks._mutants import _mutants_spec

PATTERN = "tests/meta/mutants/**/*.json"


# ── عقدُ سجلّ الطفرات [TST-05] (من نقطة الدخول)
@check("سجلُّ المُصابات ملفٌّ لكلّ حارس، مرتَّبٌ بلا تكرار، ولا ملفَّ قديمًا [TST-05]",
       pattern=PATTERN, reads=["tests/meta/mutants_spec.py"])
def _mutants_registry_contract():
    """‏`tests/meta/mutants/`: عقدُه كاملًا في `tests/meta/mutants_spec.py`. يُقاس هنا باسمه لا في فحصٍ
    آخرَ يقرأ السجلّ: ملفٌّ غيرُ مرتَّبٍ كان يحمرّ تحت «صدق لوح الحالة» فيُضلّ من يقرأ الخرج."""
    try:
        spec = _mutants_spec().load(ROOT)
    except _mutants_spec().SpecError as e:
        raise AssertionError(str(e)) from None
    assert len(spec["mutants"]) >= 1000, (
        f"سجلُّ المُصابات {len(spec['mutants'])} مُصابًا وحسب — يُقرأ غيرُ ما يُظنّ [TST-05]")
