# -*- coding: utf-8 -*-
"""L0-2: كلُّ رُقعةِ منبعٍ موصولة — ملفُّها في patches/core/ خطوةٌ في `APPLY_STEPS` يطبّقها المنفِّذ فشلًا لا تخطّيًا،
وكلُّ خطوةِ diff لها ملفّ، وكلٌّ منها مذكورةٌ في patches/README.md. وشكلُ كلِّ رُقعةٍ قاعدةٌ في
lint_checks/rules/core_diff_shape.py، وشكلُ `FILES` في lint_checks/rules/patcher_files.py.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import os

from lint_checks.core import M, ROOT, _read, check


@check("كلُّ رُقعةِ منبعٍ موصولةٌ: ملفُّها في patches/core/ خطوةٌ في APPLY_STEPS، ومذكورةٌ في patches/README.md",
       subject="patches/manifest.py", reads=["patches/core", "patches/README.md"])
def _core_diffs_wired():
    """رُقعةٌ في `patches/core/` لا يطبّقها أحدٌ **تُقرأ كأنّها تعمل**.

    والتطبيقُ صفٌّ واحد: خطوةُ `diff` في APPLY_STEPS (‏patches/manifest.py) يطبّقها المنفِّذ في البناء والتشغيل
    الحيّ، وفشلُها قاتلٌ هناك (يقيسه `_apply_executor_behaviour`). فيُقاس هنا الاتّجاهُ الآخر: كلُّ ملفٍّ `.patch`
    على القرص له صفّ — ملفٌّ بلا صفٍّ يخرج المنتجُ ناقصَه ولا يفشل شيء. وصفٌّ بلا ملفٍّ يُقال هنا أيضًا، قبل أن
    يُسقط المنفِّذُ البناءَ بعد جلب المنبع.
    """
    diffs = list(getattr(M, "CORE_DIFFS", []))
    assert diffs, "لا رُقَعَ منبعٍ في المانيفست — عمِيَ الفحص"
    missing = [d for d in diffs if not os.path.isfile(os.path.join(ROOT, *d.split("/")))]
    assert not missing, f"رُقعةُ منبعٍ مفقودة: {missing} — خطوةٌ في APPLY_STEPS (patches/manifest.py) بلا ملفّ: أعِد الملفّ، أو احذف خطوتَه من APPLY_STEPS"
    core = os.path.join(ROOT, "patches", "core")
    on_disk = sorted("patches/core/" + n for n in os.listdir(core) if n.endswith(".patch"))
    orphan = [p for p in on_disk if p not in diffs]
    assert not orphan, (f"رُقَعٌ في patches/core/ بلا خطوةٍ في APPLY_STEPS — لا تُطبَّق: {orphan}. أضِف لكلٍّ منها خطوتَها "
                        f"(\"diff\", \"<المسار>\", None) في موضعها من الخطّة (patches/README.md «أضفتَ رقعةَ منبع؟»)")
    readme = _read(os.path.join(ROOT, "patches/README.md"))
    for diff in diffs:
        # ورقعةٌ بلا سطرٍ في جدول `patches/README.md` دَينٌ لا يعرفه أحدٌ بعد أشهر.
        assert os.path.basename(diff) in readme, (
            f"‏{diff} غيرُ مذكورٍ في patches/README.md — رقعةٌ تُشحَن بلا مبرَّرٍ مكتوب")
