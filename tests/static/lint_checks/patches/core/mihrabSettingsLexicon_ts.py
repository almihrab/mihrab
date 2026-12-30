# -*- coding: utf-8 -*-
"""‏`patches/core/mihrabSettingsLexicon.ts`: معجمُ عناوين لوحة الإعدادات بلا مفاتيحَ مكرّرةٍ ولا نصفِ ترجمة، وقواعدُه
تكتب حرفَ الجرّ صحيحًا، ومرقِّعُه (‏`build/patch_settings_labels.py`) خطوةٌ في خطّة التطبيق ومراسيه في لقطة L1.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabSettingsLexicon_ts` (ثانية)، و`--where patches/core/mihrabSettingsLexicon.ts` يسرده.
"""
import os

from lint_checks._framework import BUILD, M, ROOT, _read, check


# ── المعجمُ سليمٌ وموصولٌ ومراسيه في لقطة L1 (من نقطة الدخول)
@check("معجم عناوين الإعدادات: موصول، بلا مفاتيح مكرّرة، وبلا نصفِ ترجمة",
       subject="patches/core/mihrabSettingsLexicon.ts", reads=["build/patch_settings_labels.py", "patches/manifest.py", "tests/apply/snapshot/src/vs/workbench/contrib/preferences/common/preferences.ts", "tests/apply/snapshot/src/vs/workbench/services/preferences/common/preferencesModels.ts"])
def _settings_lexicon_sound():
    """يحرس رقعةَ تعريب عناوين لوحة الإعدادات — وأخطرُ ما فيها يقع صامتًا.

    **المفاتيح المكرّرة** هي العطبُ الأوّل: خريطتان تُبنيان من `Object.entries`، فمفتاحٌ
    مكرّرٌ لا يُخطئ وقتَ التشغيل — الأخيرُ يفوز والأوّلُ يختفي. وقع هذا فعلًا (ثمانيةُ
    مفاتيح) ولم يكشفه إلّا التصريفُ بـ‏`tsc` (‏TS1117). لكنّ التصريفَ يجري في بناءٍ
    كاملٍ يستغرق عشراتِ الدقائق، فالحارسُ هنا يزيحه إلى ثانيةٍ واحدة.

    **الوصل** هو العطبُ الثاني، وهو صامتٌ أيضًا: معجمٌ سليمٌ لا يُستدعى = واجهةٌ
    إنجليزيّةٌ وكلُّ الفحوص خضراء.

    **إملاء حرف الجرّ** ثالثًا: «بـالدفع» و«لـالمحرّر» خطأٌ صريحٌ يراه المستخدم في كلّ
    بندٍ تولّده القاعدة، فنمنع كتابةَ التطويل قبل «ال» في القوالب.
    """
    import importlib.util
    import re as _re

    patcher = os.path.join(BUILD, "patch_settings_labels.py")
    if not os.path.isfile(patcher):
        return  # لا رقعة في هذا الفرع — تخطٍّ

    lex_path = os.path.join(ROOT, "patches", "core", "mihrabSettingsLexicon.ts")
    assert os.path.isfile(lex_path), (
        "patches/core/mihrabSettingsLexicon.ts مفقود — الرقعة تستورده ولا تنسخه.")
    lex = _read(lex_path)

    # ── مفاتيح مكرّرة داخل كلّ خريطة على حدة ──
    for map_name in ("PHRASES", "WORDS", "ADJECTIVES", "TITLES"):
        i = lex.find(f"const {map_name} = new Map")
        assert i >= 0, f"{map_name} غير معرَّفة في المعجم."
        j = lex.find("}))", i)
        assert j > i, f"لم أجد نهاية {map_name}."
        keys = _re.findall(r"^\t'([^']+)':", lex[i:j], _re.M)
        dupes = sorted({k for k in keys if keys.count(k) > 1})
        assert not dupes, (
            f"{map_name}: مفاتيح مكرّرة {dupes} — الأخير يفوز صامتًا وقتَ التشغيل "
            f"(‏tsc يرفضها بـTS1117، لكنّ ذلك بعد بناءٍ كامل).")
        assert keys, f"{map_name} فارغة."
        # لا مفتاحَ بحروفٍ كبيرة: البحثُ يجري بـtoLowerCase فمفتاحٌ كبيرٌ ميّتٌ أبدًا.
        upper = [k for k in keys if k != k.lower()]
        assert not upper, (
            f"{map_name}: مفاتيح بحروفٍ كبيرة {upper[:5]} — المطابقة تجري بعد "
            f"toLowerCase فهي شيفرةٌ ميّتة.")

    # ── القيم عربيّة فعلًا (قيمةٌ لاتينيّة = ترجمةٌ منسيّة تمرّ صامتة) ──
    vals = _re.findall(r"^\t'[^']+': '([^']*)',", lex, _re.M)
    assert vals, "لم أستخرج أيّ قيمة من المعجم — تغيّر شكلُ الملفّ؟"
    non_ar = [v for v in vals if not _re.search(r"[؀-ۿ]", v)]
    assert not non_ar, f"قيمٌ بلا حرفٍ عربيّ: {non_ar[:5]}"

    # ── إملاء حرف الجرّ: لا تطويلَ قبل «ال» في أيّ قالب ──
    # محصورٌ في كتلة القواعد وحدها: التوثيقُ أعلاه يقتبس الخطأَ ليشرحه، فبحثٌ في
    # الملفّ كلّه كان سيصطاد شرحَ العطب بدل العطب.
    _ri = lex.find("const RULES")
    _rj = lex.find("\n];", _ri)
    rules_block = lex[_ri:_rj] if _ri >= 0 else ""
    assert rules_block, "لم أجد كتلة RULES في المعجم."
    bad = _re.findall(r"[بل]ـال", rules_block)
    assert not bad, (
        "قالبٌ يكتب «بـال/لـال» — الصواب «بال» و«لل» عبر joinPreposition.")
    assert "function joinPreposition" in lex, (
        "joinPreposition مفقودة — قواعدُ Allow/For ستُنتج «بـالدفع».")

    # ── الوصل: خطوةٌ في خطّة التطبيق (يطبّقها المنفِّذ في البناء والتشغيل الحيّ) ──
    assert ("patcher", "build/patch_settings_labels.py", ".") in [tuple(x) for x in M.APPLY_STEPS], (
        "رقعةُ عناوين الإعدادات ليست خطوةً («patcher»، «build/patch_settings_labels.py»، «.») في APPLY_STEPS — "
        "لا يطبّقها أحد: كلّ الفحوص خضراء وعناوينُ الإعدادات تبقى إنجليزيّة.")

    src = _read(patcher)
    assert "arabizeSettingText" in src and "wordifyKey" in src, (
        "المرقِّع لا يشير إلى wordifyKey/arabizeSettingText — انجرفت الرقعة عن هدفها.")

    # ── المرساة موجودة في المنبع **فعلًا** ──
    # الصيغةُ الأولى من هذا الفحص كانت تقرأ نصَّ المرقِّع وتزعم أنّها تفحص المنبع —
    # فحصٌ يُطمئن ولا يكشف شيئًا (رصدته المراجعة الهندسيّة). هنا نقرأ ملفَّ المنبع
    # نفسَه، فينكشف انجرافُ `wordifyKey` عند ترقية المنبع لا بعد ساعةِ بناءٍ ضائعة.
    # **وكلُّ مرساةٍ تُقاس في ملفِّها هي.** كانت هذه الحلقةُ تقرأ `preferences.ts` وحدَه
    # ثمّ تفحص فيه مراسيَ **كلِّ** ملفّات المرقِّع — ومنها مرساةٌ تخصّ
    # ‏`preferencesModels.ts`. فبقيت خضراءَ على 1.121 بمصادفةِ ورودِ النصّ في الملفّين،
    # واحمرّت عند الترقية إلى 1.126 على انجرافٍ **لم يقع**: المرساةُ في مكانها من ملفّها،
    # والمرقِّعُ يطبّق (L1 أخضر). وحارسٌ يسمّي عطبًا غيرَ واقعٍ يُرسِل القارئَ إلى إصلاح
    # ما ليس مكسورًا — وهو أسوأُ من صمته.
    spec = importlib.util.spec_from_file_location("_mihrab_settings_labels", patcher)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # **وتُقاس على لقطة L1 لا على شجرة المنبع.** كانت تقرأ `.upstream/vscode`، فتتخطّى في
    # الفحص السريع (لا منبع)، وتتخطّى بعد البناء أيضًا: الملفّان مرقَّعان سلفًا فيحملان
    # الوسمَ والمراسي مستهلكة. فما قيست مرساةٌ واحدةٌ في أيّ موضعٍ من CI — قِيس: مرساةٌ
    # محرَّفةٌ في المرقِّع بقيت 88/88 تحت `MIHRAB_REQUIRE_UPSTREAM=1`. واللقطةُ نظيفةٌ مودَعة،
    # ووسمُها محروسٌ بالمثبَّت، فالقياسُ واحدٌ في كلّ مكان.
    for _rel, _mark, edits in mod.FILES:
        clean = os.path.join(ROOT, "tests", "apply", "snapshot", *_rel.split("/"))
        assert os.path.isfile(clean), (
            f"لا {_rel} في لقطة المنبع — شغّل: python tests/apply/refresh_snapshot.py")
        text = _read(clean)
        for old, _new, count in edits:
            found = text.count(old.replace("\n", "\r\n")) + text.count(old)
            assert found >= count, (
                f"مرساةٌ مفقودة من منبع {_rel} (وُجدت {found}/{count}): "
                f"{old.splitlines()[0][:80]} — انجرف المنبع؟")
