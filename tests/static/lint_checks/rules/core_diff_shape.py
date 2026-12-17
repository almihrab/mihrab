# -*- coding: utf-8 -*-
"""L0-2: كلُّ رُقعةِ منبعٍ في patches/core/ سليمةُ الشكل: diff موحَّدةٌ تمسّ ملفّاتٍ تحت src/ وحدها، بلا «mihrab»
ولا «محراب» — فهي تُرفَع إلى المنبع كما هي.

وأنّ كلَّ صفِّ diff في المانيفست له ملفّ، وكلَّ ملفٍّ له صفّ، يقوله `_core_diffs_wired` في lint_checks/patches/manifest.py:
فالنمطُ هنا يطابق ما تطبّقه الخطّةُ بالضبط.

نُقل من lint_checks/patch_shape.py [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import glob
import os

from lint_checks._framework import M, ROOT, check

PATTERN = "patches/core/*.patch"


@check("رُقَعُ المنبع (patches/core/*.patch) سليمةُ الشكل ولا تمسّ غير src/", pattern=PATTERN,
       reads=["patches/manifest.py"])
def _core_diffs_shape():
    diffs = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(diffs) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت رُقَعُ المنبع؟ حدِّث PATTERN في هذا الملفّ، "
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
