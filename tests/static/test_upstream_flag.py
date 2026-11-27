# -*- coding: utf-8 -*-
"""[UP-01] ‏`_upstream()` في lint_patchers.py: الغيابُ يُعلَن، وتحت الراية يحمرّ.

حارسُ الحرّاس لا يبلغ هذا المنطقَ حيث يُشغَّل عادةً: مُصابُه يحتاج منبعًا حاضرًا ليخضرّ
حارسُه على الشجرة السليمة، فيُعلَن «لم يُزرَع» حيث يغيب. وبلا هذا الاختبار كان
`assert not REQUIRE_UPSTREAM` يصير `assert True` ولا يحمرّ شيء — قِيس.
فيُقاس هنا على جذرٍ مؤقّتٍ بالحالات الأربع، بلا منبعٍ حقيقيّ.

    python tests/static/test_upstream_flag.py
"""
import importlib.util
import os
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_lint_patchers", os.path.join(HERE, "lint_patchers.py"))
lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)


def run(present, require):
    """⇒ (القيمة أو None، رسالةُ الفشل أو None، عددُ ما سُجِّل تخطّيًا)."""
    with tempfile.TemporaryDirectory() as root:
        if present:
            os.makedirs(os.path.join(root, ".upstream", "patches"))
        lp.ROOT, lp.REQUIRE_UPSTREAM = root, require
        lp._upstream_skips.clear()
        try:
            got = lp._upstream("patches", "شيءٌ يُقاس")
            err = None
        except AssertionError as e:
            got, err = None, str(e)
        return got, err, len(lp._upstream_skips)


CASES = [
    # (حاضر، مطلوب، يُعيد مسارًا، يحمرّ، يُسجَّل تخطّيًا)
    (True, False, True, False, 0),
    (True, True, True, False, 0),
    (False, False, False, False, 1),
    (False, True, False, True, 0),
]
bad = 0
for present, require, want_path, want_err, want_skips in CASES:
    got, err, skips = run(present, require)
    ok = (bool(got) == want_path and (err is not None) == want_err and skips == want_skips
          and (not want_err or "‏.upstream/patches غائب والمنبعُ مطلوب" in err)
          and (not want_path or got.endswith(os.path.join(".upstream", "patches"))))
    label = f"حاضر={present} مطلوب={require}"
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else f" — أعاد {got!r}، فشل {err!r}، تخطّى {skips}"))
    bad += not ok
print(f"─── {len(CASES) - bad}/{len(CASES)} ───")
sys.exit(1 if bad else 0)
