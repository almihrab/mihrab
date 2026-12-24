# -*- coding: utf-8 -*-
"""L0-2: كلُّ رُقعةِ منبعٍ في patches/core/ سليمةُ الشكل: diff موحَّدةٌ تمسّ ملفّاتٍ تحت src/ وحدها، بلا «mihrab»
ولا «محراب» — فهي تُرفَع إلى المنبع كما هي.

وأنّ كلَّ صفِّ diff في المانيفست له ملفّ، وكلَّ ملفٍّ له صفّ، يقوله `_core_diffs_wired` في lint_checks/patches/manifest.py:
فالنمطُ هنا يطابق ما تطبّقه الخطّةُ بالضبط.

ويقيس الفحصُ الثاني (‏`_core_patch_hunk_headers_are_consistent`) أنّ رأسَ كلّ جزءٍ (‏`@@ -a,b +c,d @@`) يطابق عدَّ
أسطره، فلا يرفض `git apply` الرقعةَ كلَّها بعد دقائق من البناء؛ ويمشي ما يطابقه PATTERN كالفحص الأوّل.

نُقل من lint_checks/patch_shape.py، وفحصُ رؤوس الأجزاء من نقطة الدخول [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ
استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module rules.core_diff_shape` (ثانية).
"""
import glob
import os
import re

from lint_checks._framework import M, ROOT, _read, check

PATTERN = "patches/core/*.patch"


@check("رُقَعُ المنبع (patches/core/*.patch) سليمةُ الشكل ولا تمسّ غير src/", pattern=PATTERN,
       reads=["patches/manifest.py"])
def _core_diffs_shape():
    diffs = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(diffs) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت رُقَعُ المنبع؟ حدِّث PATTERN في tests/static/lint_checks/rules/core_diff_shape.py، "
                            "وإلّا عمِيَ الفحص")
    for path in diffs:
        diff = os.path.relpath(path, ROOT).replace(os.sep, "/")
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
        assert text.startswith("diff --git "), (f"{diff}: ليست diff موحَّدة — أوّلُ سطرٍ فيها يجب أن يبدأ بـ«diff --git»؛ أعِد توليدَها بأمر «أضفتَ "
                                                 "رقعةَ منبع؟» في patches/README.md (‏git diff لا git format-patch، "
                                                 "ولا سطرَ ولا BOM قبله)")
        files = M.core_diff_files(ROOT, diff)
        assert files, f"{diff}: رُقعةٌ بلا ملفّات — فرقٌ فارغ؛ أعِد توليدَها بأمر «أضفتَ رقعةَ منبع؟» في patches/README.md"
        for rel in files:
            assert rel.startswith("src/"), (f"{diff}: رُقعةُ منبعٍ تمسّ خارج src/: {rel} — رُقعةُ المنبع على مصدر المحرّر "
                                            "وحده؛ وتعديلُ ما سواه مرقِّعٌ في build/")
        # وسمُ محرابٍ في شيفرةٍ يُفترَض أنّها منبعيّةٌ صرفة = دَينٌ لا يُرفَع.
        for token in ("mihrab", "محراب"):
            assert token not in text.lower() if token == "mihrab" else token not in text, (
                f"{diff}: رُقعةُ المنبع تحوي «{token}» — تُرفَع إلى المنبع كما هي فلن تُقبَل؛ ما يخصّ محرابَ مكانُه "
                "مرقِّعٌ في build/")


# ── رؤوسُ الأجزاء تطابق عدَّ أسطرها (من نقطة الدخول، وصار يمشي PATTERN)
@check("رُقَعُ النواة: رأسُ كلّ جزءٍ يطابق عدَّ أسطره (‏@@‎ لا يُحسَب باليد)", pattern=PATTERN)
def _core_patch_hunk_headers_are_consistent():
    """‏`git apply` يرفض الرقعةَ كلَّها برسالة «corrupt patch at line N» إن كذب الرأس.

    وقد وقع: عُدِّل جزءٌ في `010-editor-text-direction.patch` وحُسِب الرأسُ باليد فزاد
    سطرًا، فمات البناءُ بعد ثلاث دقائق برسالةٍ تشير إلى **رقمِ سطرٍ في الرقعة** لا إلى
    الرأس الكاذب. والفحصُ هنا يمسكه في جزءٍ من ثانيةٍ ويسمّي الجزءَ والفرق.

    والعدُّ يتخطّى `\\ No newline at end of file` — سطرُ بيانٍ لا سطرُ محتوى.
    """
    paths = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert paths, f"لا رُقَعَ نواةٍ تطابق {PATTERN} — الفحصُ يحرس العدم."
    hunks_seen = 0
    bad = []
    for path in paths:
        name = os.path.basename(path)
        lines = _read(path).split("\n")
        i = 0
        while i < len(lines):
            m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", lines[i])
            if not m:
                i += 1
                continue
            hunks_seen += 1
            want_old = int(m.group(2) or 1)
            want_new = int(m.group(4) or 1)
            old = new = 0
            j = i + 1
            while j < len(lines):
                L = lines[j]
                if L[:2] == "@@" or L[:11] == "diff --git " or L[:6] == "index " \
                        or L[:4] == "--- " or L[:4] == "+++ ":
                    break
                if L[:1] == chr(92):        # ‏\ No newline at end of file
                    j += 1
                    continue
                if L[:1] == "-":
                    old += 1
                elif L[:1] == "+":
                    new += 1
                elif L[:1] == " ":
                    old += 1
                    new += 1
                else:
                    break               # سطرٌ فارغٌ في الذيل أو نصٌّ غريب: نهايةُ الجزء
                j += 1
            if (old, new) != (want_old, want_new):
                bad.append(name + " سطر " + str(i + 1) + ": الرأسُ يقول -"
                           + str(want_old) + " +" + str(want_new) + " والعدُّ -"
                           + str(old) + " +" + str(new))
            i = j
    assert hunks_seen >= 20, (
        str(hunks_seen) + " جزءًا فقط عُدَّ في " + str(len(paths)) + " رقعة — "
        "المِسطرةُ لا تقرأ الرُقَع، وكلُّ توكيدٍ بعدها يمرّ على العمى.")
    assert not bad, ("رؤوسُ أجزاءٍ لا تطابق عدَّ أسطرها ⇒ `git apply` يرفض الرقعةَ "
                     "كلَّها: " + " · ".join(bad))
