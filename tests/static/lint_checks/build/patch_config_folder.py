# -*- coding: utf-8 -*-
"""‏`build/patch_config_folder.py`: رقعةُ مجلّد الإعدادات موصولةٌ فعلًا — خطوةٌ في الخطّة، ووحدتا TS حيث يجدهما
المرقِّع.

نُقل من langpack.py [TST-04].
"""
import os
import re
import sys

from lint_checks._framework import BUILD, M, ROOT, _read, check


@check("مجلّد الإعدادات: الرقعة موصولة فعلًا (خطوةٌ في الخطّة + وحدتا TS حيث يجدهما المرقِّع)",
       # ‏ويقرأ كذلك كلَّ مرقِّعٍ في build/ يعرّف CORE: تُجمَع مسحًا، فلا يُصرَّح إلّا بالاثنين اللذين يلزمان.
       subject="build/patch_config_folder.py",
       reads=["patches/core/mihrabConfigFolder.ts", "patches/core/mihrabConfigFolderResolve.ts", "build/patch_settings_labels.py", "patches/manifest.py"])
def _config_folder_patch_wired():
    """
    ثغرةٌ صامتة بامتياز: الرقعةُ نفسُها قد تكون سليمةً تمامًا — تجتاز L1 بستّةَ عشرَ
    ملفًّا وidempotent — ثمّ **لا تعمل أبدًا** لأنّ صفَّها ناقصٌ من خطّة التطبيق.
    حينئذٍ يبقى كلُّ شيءٍ أخضر ويظلّ البناءُ المشحون على `.vscode`، ولا شيءَ يشتكي.

    وشرطٌ ثانٍ: وحدتا TS الجديدتان في patches/core/، حيث يقرؤهما المرقِّعُ من المستودع (المنفِّذُ يشغّله
    في مكانه). لو غابتا لفشل البناءُ بصوتٍ عالٍ (استيرادٌ لملفٍّ غير موجود) — وهذا مقبول؛ لكنّ الفحصَ هنا
    أرخصُ من اكتشافه بعد أربعين دقيقةَ بناء.
    """
    patcher = os.path.join(BUILD, "patch_config_folder.py")
    if not os.path.isfile(patcher):
        return  # لا رقعة في هذا الفرع — تخطٍّ
    core = os.path.join(ROOT, "patches", "core")
    for name in ("mihrabConfigFolder.ts", "mihrabConfigFolderResolve.ts"):
        assert os.path.isfile(os.path.join(core, name)), (
            f"patches/core/{name} مفقود — الرقعة تستورده ولا تنسخه.")
    # والمرقِّعان اللذان ينسخان وحداتِ TS يقرآنها من هذا المجلّد نفسِه (‏CORE): مجلّدٌ آخر — نسخةٌ قديمةٌ بجوار
    # شجرة المنبع — لا يوجد بعد المنفِّذ، فيسقط البناءُ بعد جلب المنبع لا هنا [L3-03].
    import importlib.util
    # يُجمَعون من build/: كلُّ مرقِّعٍ يعرّف CORE (‏مصدرَ وحداتِ TS)؛ والاثنان المعروفان بينهم لزامًا.
    readers = sorted(f for f in os.listdir(BUILD) if f.startswith("patch_") and f.endswith(".py")
                     and re.search(r"^CORE\s*=", _read(os.path.join(BUILD, f)), re.M))
    lost = {"patch_config_folder.py", "patch_settings_labels.py"} - set(readers)
    assert not lost, f"لم يُجمَع من build/ قارئُ CORE: {sorted(lost)} — تغيّر تعريفُه؟"
    for fname in readers:
        dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = importlib.util.spec_from_file_location("_l0_" + fname[:-3], os.path.join(BUILD, fname))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = dwb
        assert os.path.normcase(os.path.normpath(mod.CORE)) == os.path.normcase(os.path.normpath(core)), (
            f"{fname} يقرأ وحداتِ TS من {mod.CORE} لا من patches/core — المنفِّذُ يشغّله من مكانه في المستودع")
        gone = [s for s, _d in mod.NEW_FILES if not os.path.isfile(os.path.join(core, s))]
        assert not gone, f"{fname}: وحداتُ NEW_FILES غائبةٌ عن patches/core: {gone}"
    # ‏`.` وسيطُه: يرقّع ملفّاتِ قائمته FILES من جذر الشجرة. وسيطٌ آخر يمرّره المنفِّذُ فيرقّع غيرَ ما يُظَنّ.
    assert ("patcher", "build/patch_config_folder.py", ".") in [tuple(x) for x in M.APPLY_STEPS], (
        "رقعةُ مجلّد الإعدادات ليست خطوةً («patcher»، «build/patch_config_folder.py»، «.») في APPLY_STEPS — "
        "لا يطبّقها أحد: كلُّ الفحوص خضراء والبناءُ المشحون يبقى على .vscode.")
