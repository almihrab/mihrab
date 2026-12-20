# -*- coding: utf-8 -*-
"""‏`build/mihrab_brand.py`: وحدةُ تطبيع الهويّة موصولةٌ بمسارَي النصّ المُصيَّر (الخَبز والحقن)، والحقنُ يكتب في الملفّ
المقروء فعلًا، و`build/build.sh` يستدعي بوّابتَه ويحرس تسرّبَ اسم التوزيعة الأمّ بنمطِ grep يعمل على macOS.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.mihrab_brand` (ثانية)، و`--where build/mihrab_brand.py` يسرده.
"""
import os

from lint_checks._framework import BUILD, _read, check


# ── تطبيعُ الهويّة موصولٌ بمسارَي النصّ المُصيَّر (من نقطة الدخول)
@check("تطبيع الهويّة: الوحدة موصولةٌ بكلّ مسارٍ يُكتَب فيه نصٌّ مُصيَّر، والمسارُ المقروء مقصود",
       subject="build/mihrab_brand.py", reads=["build/bake_nls_arabic.py", "build/patch_extension_nls.py", "build/build.sh"])
def _brand_wiring():
    assert os.path.isfile(os.path.join(BUILD, "mihrab_brand.py")), \
        "وحدة تطبيع الهويّة مفقودة: build/mihrab_brand.py"
    # النصُّ المُصيَّر يُكتَب في مسارين اثنين لا غير؛ كلاهما يجب أن يمرّ بالتطبيع، وإلّا
    # تسرّب اسمُ التوزيعة الأمّ من المسار المنسيّ — وهو بعينه ما وقع قبل [م1].
    for f in ("bake_nls_arabic.py", "patch_extension_nls.py"):
        src = _read(os.path.join(BUILD, f))
        assert "mihrab_brand" in src, f"{f} لا يستدعي تطبيع الهويّة (تسرّبُ اسمِ المنبع)"
        assert "rebrand" in src, f"{f} يستورد التطبيع ولا يستعمله"
    # **الملفّ المقروء**: حين لا حزمةَ لغةٍ مسجَّلة يقرأ المنبعُ package.nls.json وحدَه
    # (‏extensionsScannerService.ts). كتابةٌ في غيره وحدَه = صفرُ تعريبٍ بمقياسٍ يقول 100%.
    inj = _read(os.path.join(BUILD, "patch_extension_nls.py"))
    assert '_write_json_atomic(pnls, ar_map)' in inj, \
        "الحقن لا يكتب في package.nls.json — وهو الملفّ الوحيد الذي يُقرأ بلا حزمة لغة"
    # بوّابةٌ واحدةٌ يستدعيها البناءُ والاختبار: لا عتبتان تفترقان ولا grep يشهد لبايت.
    assert "def verify(" in inj, "المرقِّع بلا بوّابةِ حكمٍ على المشحون (verify)"
    sh = _read(os.path.join(BUILD, "build.sh"))
    assert "patch_extension_nls.py\" --verify" in sh, \
        "build.sh لا يستدعي بوّابةَ تعريب بيانات الامتدادات على المشحون"
    assert "vscodium" in sh and "تسرّبُ هويّة" in sh, \
        "build.sh بلا حرسٍ على تسرّب اسم التوزيعة الأمّ في المخبوز"
    # ‏`\|` امتدادُ GNU: grep البِسْديّ (macOS) يقرؤه حرفيًّا فيُفشِل بناءً سليمًا. مرّةً
    # وقعنا فيه في الحرس نفسِه الذي حذّر تعليقُه من فخّ PCRE — فليمسكه حارسٌ لا ذاكرة.
    for _ln in sh.splitlines():
        _code = _ln.split("#", 1)[0]           # التعليقاتُ تشرح الفخَّ ولا تقع فيه
        assert not ("grep" in _code and "\\|" in _code), \
            f"نمطُ grep يستعمل \\| (امتدادُ GNU) — يفشل على macOS: {_ln.strip()[:70]}"
