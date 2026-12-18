# -*- coding: utf-8 -*-
"""مساعدٌ مشترك بلا فحوص: مِجَسُّ L2 محمَّلًا، وكتابةُ شجرة الخَبز الصغيرة — يستعملهما فحصُ الخَبز في
build/mihrab_ar_supplement_json.py واختبارُه الذاتيّ في tests/bundle/check_injected.py.
"""
import json
import os

from lint_checks._framework import ROOT


def _progress_l2():
    """وحدةُ L2 محمَّلةً هنا: فحصُ الخَبز والاختبارُ الذاتيّ يقيسان بمِجَسّ الحزمة نفسِه، لا بنسخةٍ منه."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_nls02", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    return L2


def _progress_write_out(out, rows, extra=0, english=False):
    """‏(وحدة، مفتاح، نصّ[، إنجليزيّة]) ← ‏out/nls.keys.json وout/nls.messages.json بترتيب الوحدات، ومع ‏`english`
    ‏out/nls.messages.en.json كما يحفظه الخَبز (الإنجليزيّةُ «x» لصفٍّ بلا رابع)."""
    groups = {}
    for row in rows:
        groups.setdefault(row[0], []).append((row[1], row[2], row[3] if len(row) > 3 else "x"))
    with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
        json.dump([[m, [k for k, _t, _e in items]] for m, items in groups.items()], f, ensure_ascii=False)
    with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
        json.dump([t for items in groups.values() for _k, t, _e in items] + ["x"] * extra, f, ensure_ascii=False)
    if english:
        with open(os.path.join(out, "nls.messages.en.json"), "w", encoding="utf-8") as f:
            json.dump([e for items in groups.values() for _k, _t, e in items] + ["x"] * extra, f, ensure_ascii=False)
