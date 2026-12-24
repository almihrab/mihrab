# -*- coding: utf-8 -*-
"""تشغيلاتُ bash المستقلّة داخل فحصٍ واحد على التوازي، بترتيب نداءاتها [TST-06] [TST-04].

مساعدٌ بلا فحوص: تستورده مرآةُ `build/patch_bundle_extensions.py` (يشغّل به الاختبارُ الذاتيّ حالاتِ الفحص السلوكيّ معًا).
منقولٌ من نقطة الدخول كما هو، وعقدُه (‏`_in_parallel_contract`) في tests/static/test_lint_framework.py.
"""
import os


# ── التوازي (من نقطة الدخول)
def _l0_jobs():
    """عددُ الخيوط لتشغيلات bash المستقلّة داخل فحصٍ واحد: أربعةٌ أو عددُ المعالجات إن قلّ. ‏`MIHRAB_L0_JOBS=1`
    يعيدها متتاليةً (لتشخيص فحصٍ متقلّب)، وقيمةٌ غيرُ عددٍ موجبٍ تحمرّ لا تُتجاهَل."""
    v = os.environ.get("MIHRAB_L0_JOBS", "").strip()
    if v:
        assert v.isdecimal() and int(v) >= 1, f"MIHRAB_L0_JOBS={v!r}: يُنتظَر عددٌ موجب (1 = متتالية)"
        return int(v)
    return min(4, os.cpu_count() or 1)


def _in_parallel(calls):
    """⇒ نتائجُ `calls` (دوالُّ بلا وسائط) **بترتيبها**، على `_l0_jobs()` خيطًا. لكلّ تشغيلٍ مجلّدُه المؤقّت ولا
    يكتب مشتركًا، فالتوازي لا يغيّر النتيجة؛ وعلى ويندوز يوفّر انتظارَ Git Bash (‏~7–14 ث للتشغيل). وشاهدُ التفعيل
    يرى الخيوطَ كلَّها (‏sys.monitoring)، فتوكيدٌ في نداءٍ عاملٍ يشهد لفحصه؛ وإبقاءُ التوكيدات عند المنادي أوضحُ لا شرط.
    واستثناءُ خيطٍ يصعد من `result()` كما هو."""
    import concurrent.futures
    jobs = _l0_jobs()
    if jobs == 1:
        out = [c() for c in calls]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
            out = [f.result() for f in [ex.submit(c) for c in calls]]
    assert len(out) == len(calls), f"_in_parallel أعاد {len(out)} نتيجةً لـ{len(calls)} نداءً — سقطت حالة"
    return out
