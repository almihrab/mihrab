# -*- coding: utf-8 -*-
"""L0-2أ وL0-2ب (الجولات)، بترتيب فحوصهما: وسمُ إصدار رُقَع النواة مشتقٌّ من قالب الحقن وحاضرٌ فيه، و`build.sh`
يسأل الوحدةَ عنه لا يقرأ نصَّها؛ وقائمةُ جولات المنبع المُسقَطة مقصورةٌ على التعريفيّة الثلاث ولا تمسّ
‏`SetupAccessibility`.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import os

from lint_checks.core import BUILD, _read, check


@check("إصدار رُقَع النواة: VERSION_MARK حاضر في INJECT (لا حقنٌ بائت)",
       subject="build/patch_bundle_extensions.py", reads=["build/build.sh"])
def _core_patch_version_embedded():
    """رفعُ CORE_PATCH_VERSION دون تحديث التعليق داخل INJECT خطأٌ **حدث فعلًا**.

    ‏patch_bundle_extensions يتحقّق منه وقت التشغيل ويُجهض — لكنّ ذلك يقع داخل `build.sh`
    بعد دقائق من التجهيز. هنا يصير الفشلُ ثانيتين. (ولو غاب الحارسان معًا لبقي البناءُ
    يستعمل حقنًا بائتًا بلا الرُقَع الجديدة — نجاحٌ كاذب، أسوأ من إخفاق.)
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.VERSION_MARK in mod.INJECT, (
        f"«{mod.VERSION_MARK}» غير موجود في INJECT — حدّث التعليق داخل الكتلة مع رفع الإصدار.")

    # **والاتّجاهُ المعاكس — وهو الذي وقع.** الفحصُ أعلاه يمسك «رُفِع الإصدارُ ونُسِي
    # التعليق». أمّا «وُسِّعت الكتلةُ ونُسِي الإصدارُ» فكان يمرّ صامتًا: يرى المرقِّعُ
    # وسمَه الحاليَّ في `build.sh` المُرقَّع من بناءٍ سابق فيتخطّى، ولا يُستعاد الملفُّ
    # نظيفًا، ولا تُحقَن الرقعةُ الجديدة. البناءُ ينجح والرقعةُ غائبة.
    #
    # قِيس يوم 2026-09-04: أُضيفت رقعةُ بيانات نسخةِ ويندوز إلى INJECT بلا رفعِ الإصدار،
    # فبُني ‎1.126.05942‎ كاملًا والثنائيّاتُ ما زالت تقول «VSCodium» و«Microsoft
    # Corporation». وما كشفه إلّا حارسُ L2 الذي كُتب للرقعة نفسِها.
    # **لا بصمةَ مكتوبةً بيد بعد اليوم.** حُرِس هذا الموضعُ ببصمةٍ ثابتةٍ ثمّ بسجلٍّ
    # بالإصدارات، وكلاهما يسأل «هل حدّثتَ الثابت؟» لا «هل تغيّر المحتوى؟» — وجُرِّب
    # المسارُ الذي يُبطلهما (تغييرُ الحقن ثمّ نسخُ البصمة الجديدة من رسالة الخطأ)
    # فمرّ أخضرَ والوسمُ لم يتحرّك. فصار الوسمُ **مشتقًّا من المحتوى**، والخطوةُ
    # اليدويّةُ التي كانت تُنسى لم تعد موجودة.
    #
    # فما يبقى للحارس شيئان: أنّ الاشتقاق يعمل، وأنّ الوسمَ فعلًا داخلَ الحقن.
    import hashlib
    expect = mod._derive_mark(mod._INJECT_TEMPLATE)
    assert mod.VERSION_MARK == expect, (
        f"الوسمُ ليس مشتقًّا من القالب ({mod.VERSION_MARK} ≠ {expect}) — "
        f"أُعيد إلى الكتابة اليدويّة، فعاد بابُ «حقنٍ يُتخطّى صامتًا».")
    assert "{MARK}" not in mod.INJECT, "موضعُ الوسم لم يُستبدَل — سيُحقَن `{MARK}` حرفيًّا"
    assert mod._INJECT_TEMPLATE.count("{MARK}") == 1,         "موضعُ الوسم ليس واحدًا في القالب — الاشتقاقُ يفترض موضعًا واحدًا"
    # وحسّاسيّةٌ فعليّة: حرفٌ واحدٌ يغيّر الوسم.
    mutated = mod._INJECT_TEMPLATE.replace("محراب:", "محراب :", 1)
    assert mod._derive_mark(mutated) != mod.VERSION_MARK,         "الاشتقاقُ لا يتأثّر بتغيّر المحتوى — دالّةٌ ميّتة"
    del hashlib

    # **وما يقرؤه `build.sh` فعلًا.** الطبقةُ تستورد الوحدةَ، و`build.sh` كان يقرأ
    # نصَّها بـ`sed` بحثًا عن `CORE_PATCH_VERSION = "…"`. فلمّا صار الوسمُ مشتقًّا
    # اختفى الثابتُ من النصّ وسقط البناءُ بـ«تعذّر الاشتقاق» — والطبقاتُ الأربعُ
    # خضراء. صار `build.sh` **يسأل الوحدةَ** لا يقرأ نصَّها؛ وهذا يشترط بقاءَ ذلك.
    sh = _read(os.path.join(BUILD, "build.sh"))
    assert "sed -n 's/.*CORE_PATCH_VERSION" not in sh, (
        "‏build.sh يقرأ CORE_PATCH_VERSION من نصّ الملفّ — والثابتُ مشتقٌّ لا مكتوب. "
        "اسأل الوحدةَ باستيرادها.")
    assert "m.CORE_PATCH_VERSION" in sh, (
        "‏build.sh لا يشتقّ CORE_PATCH_VERSION من الوحدة — مصدرُ الحقيقة انفصل، "
        "فيحرس البناءُ وسمًا غيرَ الذي يُحقَن.")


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
