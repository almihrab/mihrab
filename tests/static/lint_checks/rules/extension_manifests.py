# -*- coding: utf-8 -*-
"""L0-4: كلُّ حزمة امتدادٍ (‏`extensions/*/package.json`) JSON صالح — يقرؤها البناءُ والمحرّرُ عند التحميل، وخطأٌ
نحويٌّ فيها يُسقط الامتدادَ كلَّه بلا كلمةٍ في الواجهة.

نُقل من `_json_valid` في lint_checks/product.py [TST-04]: شرطٌ على كلّ ملفٍّ يطابق النمط، فهو قاعدة.
يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import glob
import json
import os

from lint_checks._framework import ROOT, check

PATTERN = "extensions/*/package.json"


@check("حزمُ الامتدادات (extensions/*/package.json) صالحةٌ JSON", pattern=PATTERN)
def _extension_manifests_json():
    paths = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(paths) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت الامتدادات؟ حدِّث PATTERN في هذا الملفّ، "
                            "وإلّا عمِيَ الفحص")
    bad = []
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                json.load(f)
        except ValueError as e:
            bad.append(f"{os.path.relpath(path, ROOT).replace(os.sep, '/')}: {e}")
    assert not bad, "حزمُ امتداداتٍ ليست JSON صالحًا:\n    " + "\n    ".join(bad)
