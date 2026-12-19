# -*- coding: utf-8 -*-
"""فحوصُ ‏`upstream.json`، ملفِّ تثبيت المنبع: VSCodium مثبَّتٌ بإيداعٍ كامل لا بوسمٍ يمكن نقلُه [PIN-01].

مرآةُ upstream.json في الجذر، منقولةٌ من نقطة الدخول كما هي [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module upstream_json` (ثانية)،
و`--where upstream.json` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("upstream.json يثبّت VSCodium بإيداعٍ كامل [PIN-01]",
       subject="upstream.json")
def _upstream_pins_commit():
    """الوسمُ وحدَه اسمٌ يمكن نقلُه. والسكربتان يرفضان تثبيتًا مختصَرًا، فهذا يمسكه قبل أيّ بناء."""
    pin = json.loads(_read(os.path.join(ROOT, "upstream.json")))["vscodium"]
    c = pin.get("commit") or ""
    assert re.fullmatch(r"[0-9a-f]{40}", c), (
        "upstream.json: vscodium.commit=%r ليس إيداعًا كاملًا (40 حرفًا من 0-9 وa-f) [PIN-01]" % c)
