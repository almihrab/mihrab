# -*- coding: utf-8 -*-
"""فحصُ `patches/README.md`: شجرتُه تطابق المانيفست في الاتّجاهين (مرقِّعات · وحدات TS · أوراق).

منقولٌ من manifest.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.README_md` (ثانية)،
و`--where patches/README.md` يسرده.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check


@check("شجرةُ patches/README.md تطابق المانيفست في الاتّجاهين (مرقِّعات · وحدات TS · أوراق)",
       subject="patches/README.md", reads=["patches/manifest.py", "patches/core"])
def _l3_tree_matches_manifest():
    """شجرةُ `patches/README.md` خريطةُ المطوّر إلى الطبقة الثالثة: منها يعرف أين يسكن المرقِّع.

    وجدولُها السابق تجمّد على «سبعِ رُقَع» والمرقِّعاتُ أكثرُ منها بكثير — خريطةٌ ناقصةٌ تُرسِل
    القارئَ إلى البحث في المستودع، وهو ما وُضعت لتمنعه؛ وخريطةٌ باليةٌ (اسمٌ حُذف مرقِّعُه أو
    أُعيدت تسميتُه) تُرسِله إلى ملفٍّ غير موجود. فيُقاس الاتّجاهان معًا.

    ويُقرأ **ما بين سورَي الكتلة تحت عنوان الشجرة وحدَه**، وتُطابَق الأسماءُ كاملةً: البحثُ في
    الملفّ كلِّه كان يُبقي الفحصَ أخضرَ لاسمٍ حُذف من الشجرة وبقي في النثر تحتها.
    """
    readme = _read(os.path.join(ROOT, "patches/README.md"))
    m = re.search(r"^## الشجرة المعتمدة\r?\n.*?^```\r?\n(.*?)^```", readme, re.S | re.M)
    assert m, "لا كتلةَ شجرةٍ تحت «## الشجرة المعتمدة» في patches/README.md — عمِيَ الفحص"
    # ما بعد «←» تعليقٌ للقارئ لا اسمُ ملفّ: «← يمسّ workbench.ts» لا يُعدّ مدخلًا في الشجرة.
    names = "\n".join(ln.split("←")[0] for ln in m.group(1).splitlines())
    in_tree = set(re.findall(r"(?<![\w.-])([\w-]+\.(?:py|ts|css))(?![\w.-])", names))
    l3_build = set(M.L3_BUILD_PATCHERS)
    assert l3_build <= set(M.BUILD_PATCHERS), (
        f"L3_BUILD_PATCHERS خارج BUILD_PATCHERS: {sorted(l3_build - set(M.BUILD_PATCHERS))}")
    core_dir = os.path.join(ROOT, "patches", "core")  # موضعُ وحدات TS وأوراقِها اليوم — يُحدَّث مع النقل
    expected = ({n for n, _m, _t in M.PATCHERS} | l3_build
                | {f for f in os.listdir(core_dir) if f.endswith((".ts", ".css"))}
                | {os.path.basename(p) for p in (M.CSS_PATCH, M.IDENTITY_CSS, M.GLASS_CSS)}
                | {"manifest.py", "apply.py"})  # المانيفست ومنفِّذُه، في جذر الشجرة
    assert len(expected) > 20, f"المتوقَّعُ في الشجرة {len(expected)} اسمًا فقط — عمِيَ الفحص"
    missing, extra = sorted(expected - in_tree), sorted(in_tree - expected)
    # مرقِّعُ بناءٍ في الشجرة لم يُعلَن من الطبقة الثالثة: الأرجحُ نسيانُ L3_BUILD_PATCHERS لا إعادةُ تسمية.
    unlisted = sorted(set(extra) & set(M.BUILD_PATCHERS))
    assert not unlisted, (
        f"في الشجرة وفي BUILD_PATCHERS لا في L3_BUILD_PATCHERS: {unlisted} — أضِفها إلى L3_BUILD_PATCHERS")
    assert not missing and not extra, (
        (f"غائبةٌ عن شجرة patches/README.md: {missing} — أضِفها في مجلّد موضوعها. " if missing else "")
        + (f"في الشجرة بلا مقابلٍ في المانيفست: {extra} — حُذف أو أُعيدت تسميتُه؟" if extra else ""))
