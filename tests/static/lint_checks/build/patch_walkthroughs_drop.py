# -*- coding: utf-8 -*-
"""فحصُ `build/patch_walkthroughs_drop.py` (L0-2ب): قائمةُ جولات المنبع المُسقَطة مقصورةٌ على التعريفيّة الثلاث
ولا تمسّ ‏`SetupAccessibility`.

منقولٌ من inject.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_walkthroughs_drop` (ثانية)،
و`--where build/patch_walkthroughs_drop.py` يسرده.
"""
import os

from lint_checks._framework import BUILD, check


# ───────── L0-2ب: قائمة الجولات المُسقَطة (لا تبتلع محتوى الوصول) ─────────
@check("إسقاط جولات المنبع: القائمة مقصورة على التعريفيّة ولا تمسّ SetupAccessibility",
       subject="build/patch_walkthroughs_drop.py")
def _walkthroughs_drop_scope():
    """الخطر الحقيقيّ هنا ليس فشلَ المرساة (يمسكه L1) بل **توسُّع القائمة**.

    `SetupAccessibility` هي الجولة الوحيدة التي تشرح أدوات الوصول، ومحراب لا يوفّر بديلًا
    عنها؛ إسقاطها يحذف محتوًى لا يُعوَّض. و`notebooks` وظيفيّة لا تعريفيّة ومحكومة بسياق.
    فنُثبّت القائمة على الثلاثة التعريفيّة بالضبط، ونمنع انجرافها بصمت.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_wd", os.path.join(BUILD, "patch_walkthroughs_drop.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dropped = set(mod.DROPPED_IDS)
    assert dropped == {"Setup", "SetupWeb", "Beginner"}, (
        f"قائمة الجولات المُسقَطة انجرفت: {sorted(dropped)} — "
        "التوسيع قرارٌ يحتاج تبريرًا (خاصّةً SetupAccessibility: محتوى وصول بلا بديل).")
    # الاستبدال يجب ألّا يُبقي مرجعًا للمصفوفة الأصليّة في حساب الترتيب (وإلّا انزاح الترتيب).
    assert "order: mihrabWalkthroughs.length - index" in mod.REPLACEMENT, (
        "حساب الترتيب لا يستعمل المصفوفة المُرشَّحة — سينزاح ترتيب الجولات الباقية.")
    assert "order: walkthroughs.length" not in mod.REPLACEMENT, (
        "بقي مرجعٌ للمصفوفة غير المُرشَّحة في حساب الترتيب.")
    assert mod.MARK in mod.REPLACEMENT, "الوسم غائب عن الاستبدال — يسقط idempotency."
