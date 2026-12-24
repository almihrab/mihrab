# -*- coding: utf-8 -*-
"""جردُ الاتّجاه (‏`docs/rtl/rtl-inventory.md`) يذكر كلَّ مرقِّعِ اتّجاهٍ `build/patch_*_rtl.py` بين شولتين مائلتين: لا مرقِّعَ
بلا سطرٍ يبرّره. اتّجاهٌ واحدٌ عمدًا: للجرد أن يذكر ما أُزيل أيضًا.

منقولٌ من نقطة الدخول [TST-04]، ويمشي PATTERN: شرطٌ على كلّ ملفٍّ يطابق النمط، فهو قاعدة.
يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.rtl_patchers_in_inventory` (ثانية).
"""
import glob
import os

from lint_checks._framework import ROOT, _read, check

PATTERN = "build/patch_*_rtl.py"


# ── كلُّ مرقِّعِ اتّجاهٍ مذكورٌ في الجرد (من نقطة الدخول، وصار يمشي PATTERN)
@check("جردُ الاتّجاه: كلُّ مرقِّع `patch_*_rtl.py` مذكورٌ فيه — لا مرقِّعَ بلا سطرٍ يبرّره", pattern=PATTERN,
       reads=["docs/rtl/rtl-inventory.md"])
def _rtl_inventory_names_every_patcher():
    """‏**اتّجاهٌ واحدٌ عمدًا**: مرقِّعٌ موجودٌ وغيرُ مذكور ⇒ فشل.

    والعكسُ لا يُفرَض: الجردُ **يذكر ما زال** أيضًا (‏`editor_rtl` صار رقعةَ نواةٍ
    `.patch`)، وذكرُ التاريخِ صدقٌ لا انجراف. فما يُمسَك هنا هو الصمتُ لا الزيادة.

    والعطبُ المقيسُ الذي وُلد منه هذا الفحص: جدولُ المقاييس كان يسرد سبعةَ أسماءٍ فيها
    `editor_rtl` (‏**غيرُ موجود**) وليس فيها `welcome_rtl` (‏**موجود**) — فالمجموعُ يصادف
    أن يبقى ‎7‎ والقائمةُ خاطئةٌ في عنصرين. مجموعٌ صحيحٌ فوق قائمةٍ كاذبة.
    """
    inv = os.path.join(ROOT, "docs", "rtl", "rtl-inventory.md")
    if not os.path.isfile(inv):
        return
    text = _read(inv)
    names = sorted(os.path.basename(f)[len("patch_"):-len(".py")]
                   for f in glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert names, "لا مرقِّعَ اتّجاهٍ واحدًا في build/ — الفحصُ يحرس العدم."
    # الاستشهادُ بالشولتين المائلتين لا بالورود الحرّ: «welcome_rtl_شيء» يحوي الاسمَ
    # حرفيًّا ولا يستشهد به، فمطابقةُ المتنِ الحرّ تمرّ على تسميةٍ منجرفة.
    missing = [n for n in names if ("`" + n + "`") not in text]
    assert not missing, (
        "مرقِّعاتُ اتّجاهٍ مشحونةٌ ولا يذكرها جردُ الاتّجاه: " + " · ".join(missing)
        + " — والجردُ هو دليلُ إغلاق م٣، فما لا يُذكَر فيه لا يُراجَع عند الدمج.")
