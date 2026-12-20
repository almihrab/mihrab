# -*- coding: utf-8 -*-
"""فحصُ `build/patch_xterm_bidi.py` [DR-08]: ورقةُ الاتّجاه ورقعةُ xterm معًا لا واحدةَ بلا أختها — الورقةُ تقلب التخطيط
والمرقِّعُ يقلب حسابَ الأعمدة، موصولٌ لشجرتَي المكتبيّ والويب وقبل التحزيم في node_modules.asar. ورقةُ الاتّجاه
`patches/mihrab-rtl.css` و`build/build.sh` مرجعان يُعلنان في `reads`.

منقولٌ من نقطة الدخول، وزيد فيه شرطا الإصدار والعدّ في المرقِّع [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_xterm_bidi` (ثانية)،
و`--where build/patch_xterm_bidi.py` يسرده.
"""
import os

from lint_checks._framework import BUILD, M, ROOT, _read, check


# ── الورقةُ والمرقِّعُ معًا [DR-08] (من نقطة الدخول)
@check("اتّجاهُ الطرفيّة [DR-08]: الورقةُ ورقعةُ xterm **معًا** — لا واحدةَ بلا أختها",
       subject="build/patch_xterm_bidi.py", reads=["patches/manifest.py", "patches/mihrab-rtl.css", "build/build.sh"])
def _terminal_direction_sheet_and_patch_are_paired():
    """أخطرُ حالةٍ هنا ليست غيابَهما بل **وجودُ إحداهما وحدَها**.

    الورقةُ تقلب التخطيطَ، ورقعةُ `patch_xterm_bidi.py` تقلب حسابَ الأعمدة. فإن
    شُحنت الورقةُ بلا الرقعة رأى المستخدمُ نصًّا عربيًّا صحيحًا **وحدَّد غيرَه** عند
    النقر (قِيس قبل الرقعة: نقرةٌ عند x=975 ⇒ تحديدٌ عند x=166). وإن شُحنت الرقعةُ
    بلا الورقة فلا صفَّ يمينيًّا أصلًا، فتقيس شيئًا لا يقع.

    ولذلك الاقترانُ نفسُه هو المفحوص، لا كلٌّ على حدة.
    """
    sheet = _read(os.path.join(ROOT, M.CSS_PATCH))
    # شاهدُ تفعيلٍ موجَب: المِسطرةُ ترى الورقةَ أصلًا قبل أيّ تأكيدٍ عليها.
    assert sheet.count("monaco-workbench[dir=") >= 10, (
        "ورقةُ الاتّجاه لا تُقرأ كما يُتوقَّع — كلُّ توكيدٍ بعدها يمرّ على العمى.")

    parts = {
        "direction: rtl على الشاشة": ".monaco-workbench[dir=\"rtl\"] .xterm-screen,",
        "unicode-bidi: plaintext للصفّ": "unicode-bidi: plaintext;",
        "display: inline للعناصر": ".monaco-workbench[dir=\"rtl\"] .xterm-rows span {",
    }
    have_sheet = [k for k, v in parts.items() if v in sheet]
    assert "direction: ltr;" not in sheet.split(".xterm-screen,")[1][:200], (
        "ورقةُ الاتّجاه عادت تفرض `direction: ltr` على الطرفيّة — وهي الحجّةُ التي "
        "سقطت بعد ترقيع حساب الأعمدة [DR-08].")

    patcher = os.path.join(BUILD, "patch_xterm_bidi.py")
    have_patch = os.path.isfile(patcher)
    # موصولٌ لكلِّ شجرةِ خرجٍ تُشحَن — المكتبيُّ **والويب** — لا مرّةً واحدةً في أيِّهما.
    # ووجودُ الاسم في build.sh لم يعد يكفي: بعد أن صار النداءُ مرّتين، صار مُصابُ PF-03
    # (‏terminal-bidi-patch-unwired) يفصل نداءَ المكتبيّ والحارسُ يبقى أخضرَ على نداء
    # الويب — أي حارسٌ يقيس وجودَ اسمٍ لا وصلَ رقعة. فيُطلَب الوجهان بالاسم.
    _bsh = _read(os.path.join(BUILD, "build.sh"))
    _targets = ("$APP_DIR", "$WEB_DIR")
    _unwired = [t for t in _targets
                if 'patch_xterm_bidi.py" "' + t + '"' not in _bsh]
    wired = not _unwired

    if len(have_sheet) == 3 and have_patch and wired:
        # والرقعةُ مقيّدةٌ بإصدارٍ مثبَّت: المُصغِّرُ يبدّل الأسماءَ بين النسخ.
        body = _read(patcher)
        assert 'SUPPORTED_VERSION = "' in body, (
            "رقعةُ xterm بلا حارسِ إصدار — ترقيعُ نصٍّ مصغَّرٍ بلا تثبيتِ نسخةٍ مقامرة.")
        assert "لا مرّةً واحدة" in body, (
            "رقعةُ xterm لا تشترط وقوعَ كلّ مِرساةٍ مرّةً واحدة — قد تُرقّع موضعًا لم يُقرأ.")
        # ويُشترط الشرطان نفساهما لا نصُّ رسالتهما وحده: «if False:» أو «n < 1» يُبقيان الرسالةَ ويُسقطان الحارس.
        assert "if version != SUPPORTED_VERSION:" in body, (
            "رقعةُ xterm لا تقارن الإصدارَ بـSUPPORTED_VERSION (لا سطرَ `if version != SUPPORTED_VERSION:` "
            "في build/patch_xterm_bidi.py) — التثبيتُ معلَنٌ ولا يُطبَّق؛ وإن أُعيدت صياغةُ الشرط عمدًا فحدِّث النصَّ في tests/static/lint_checks/build/patch_xterm_bidi.py.")
        assert "if n != 1:" in body, (
            "رقعةُ xterm لا ترفض مِرساةً وقعت غيرَ مرّةٍ واحدة بالضبط (لا سطرَ `if n != 1:` "
            "في build/patch_xterm_bidi.py) — شرطُ العدّ أُرخي؛ وإن أُعيدت صياغتُه عمدًا فحدِّث النصَّ في tests/static/lint_checks/build/patch_xterm_bidi.py.")
        # ‏**ومنذ 1.143 يُحزَم xterm المكتبيُّ في node_modules.asar**، فلا يبلغه نداءُ
        # ‏"$APP_DIR" أعلاه (يبقى لشجرةٍ تشحنه مجلّدًا مفتوحًا). الطريقُ الحقيقيُّ قبل
        # التحزيم، وحلقتاه: خطوتُه في APPLY_STEPS (يطبّقها المنفِّذ من كتلة الحقن بعد npm ci، فينجو من reset)،
        # والشاهدُ داخل الأرشيف بعد البناء. سقوطُ الأولى يمرّ هنا أخضرَ ولا يحمرّ إلّا في (ط-0أ2) بعد بناءٍ
        # كامل — والحارسُ الرخيصُ يُمسكه قبل ذلك.
        def _code(txt):
            return "\n".join(ln for ln in txt.splitlines() if not ln.lstrip().startswith("#"))
        _bsh_code = _code(_bsh)
        _asar_missing = [what for what, ok in (
            ("خطوتُه («patcher»، «build/patch_xterm_bidi.py»، «.») في APPLY_STEPS قبل التحزيم",
             ("patcher", "build/patch_xterm_bidi.py", ".") in [tuple(x) for x in M.APPLY_STEPS]),
            ("الشاهدُ داخل الأرشيف (--verify-asar) في build.sh",
             'patch_xterm_bidi.py" --verify-asar "$APP_DIR"' in _bsh_code),
        ) if not ok]
        assert not _asar_missing, (
            "اقترانُ [DR-08] قبل التحزيم مكسور — xterm المكتبيُّ يُشحَن داخل node_modules.asar "
            "منذ 1.143، والناقص: " + " · ".join(_asar_missing))
        return

    missing = [k for k in parts if k not in have_sheet]
    raise AssertionError(
        "اقترانُ [DR-08] مكسور — والنصفُ أسوأُ من العدم: "
        + ("ناقصٌ من الورقة: " + " · ".join(missing) + ". " if missing else "")
        + ("والمُرقِّع `build/patch_xterm_bidi.py` مفقود. " if not have_patch else "")
        + ("وغيرُ موصولٍ بـbuild.sh لـ: " + " · ".join(_unwired) + ". " if _unwired else ""))
