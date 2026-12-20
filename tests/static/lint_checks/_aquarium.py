# -*- coding: utf-8 -*-
"""ألوانُ «الحوض» في نافذة الوكلاء [BR-10]: لونٌ سداسيٌّ إلى ثلاثيّة (‏`_rgb3`)، وكلُّ لونٍ في نصٍّ بأيّ صيغة (‏`_aquarium_colours`).

مساعدٌ بلا فحوص: تستورده مرآةُ build/patch_aquarium_fish.py ومرآةُ tests/bundle/check_injected.py لاختبار مِجَسّ L2.
منقولٌ من نقطة الدخول كما هو [TST-04].
"""
import re


# ── ألوانُ الحوض (من نقطة الدخول)
def _rgb3(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _aquarium_colours(text):
    """كلُّ لونٍ في النصّ ثلاثيًّا: سداسيٌّ (بشفافيّةٍ أو بدونها) أو rgb/rgba بفواصل أو مسافات."""
    out = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
           for h in re.findall(r"#([0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?(?![0-9a-fA-F])", text)]
    out += [tuple(int(x) for x in m) for m in re.findall(r"rgba?\(\s*(\d+)\s*[,\s]\s*(\d+)\s*[,\s]\s*(\d+)", text)]
    return out
