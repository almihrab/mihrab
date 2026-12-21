# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/036-release-notes-source.patch` [RN-01]: العقدُ الخماسيّ لملاحظات الإصدار — الرقعةُ تقرأ
`releaseNotesBaseUrl` من الهويّة، والقاعدةُ `notes` تحت الموقع في urls.json، والمولِّدُ يبنيها، والمصدرُ في `release-notes/`
بالاسم الذي يطلبه المحرِّر، وللإصدار المثبَّت ملاحظاتُه. اسمُ الوحدة اسمُ الميزة لا رقمُها (انظر `__init__.py`).

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.release_notes_source` (ثانية)، و`--where patches/core/036-release-notes-source.patch` يسرده.
"""
import os

from lint_checks._framework import ROOT, _product, _read, _urls_mod, check


# ── العقدُ الخماسيّ لملاحظات الإصدار [RN-01] (من نقطة الدخول)
@check("ملاحظاتُ الإصدار: العقدُ الخماسيّ [RN-01]",
       subject="patches/core/036-release-notes-source.patch", reads=["product-overrides/product.json", "urls.json", "site/build.py", "release-notes", "upstream.json"])
def _release_notes_contract_holds():
    """عنوانٌ واحدٌ مكتوبٌ في خمسة ملفّاتٍ لا يعرف بعضُها بعضًا — ومن غيّر واحدًا صمت الباقي.

    المسارُ كاملًا: رقعةُ النواة ‎036‎ تجعل المحرِّرَ يطلب
    ‏`<releaseNotesBaseUrl>/v<كبير>_<صغير>.md`؛ والقاعدةُ في `product-overrides/product.json`؛
    و`release_notes` في urls.json تحتَ الموقع؛ ومولِّدُ الموقع (‏`site/sitegen/notes.py`) يكتب
    الملفَّ في `notes/` منه؛ والمصدرُ في `release-notes/`.

    **والفشلُ عند القارئ صامتٌ لا صاخب**: جلبٌ يعود ‎404‎ — أو نصٌّ لا يبدأ بـ«# » —
    يرتدّ بالقارئ إلى صفحةِ إصداراتٍ في المتصفّح، فيبدو كأنّ الميزةَ لم تُبنَ أصلًا.
    ولا طبقةَ أخرى تمسك هذا: البناءُ ينجح، والرقعةُ تُطبَّق، والاختبارُ الحيُّ لا يملك
    شبكة. فيُقاس الاتّساقُ هنا، والمخرَجُ في check_site.
    """
    import json as _json
    import re as _re

    prod = _product()
    base = prod.get("releaseNotesBaseUrl")
    assert base, ("لا `releaseNotesBaseUrl` في هوية محراب — بلا مفتاحٍ ترتدّ رقعةُ ‎036‎ إلى "
                  "المنبع ويقرأ المستخدمُ ملاحظاتِ إصدارِ Visual Studio Code")
    assert base.startswith("https://"), f"قاعدةُ الملاحظات ليست https: {base}"
    assert not base.endswith("/"), (
        f"قاعدةُ الملاحظات تنتهي بشرطة: {base} — والمحرِّرُ يضيف شرطةً بنفسه "
        "(`${baseUrl}/v…`) فيصير المسارُ مزدوجَ الشرطة")

    # والقاعدةُ مضيفٌ ومسار: الملاحظاتُ مجلّدٌ في الموقع لا جذرُه.
    assert _re.match(r"^https://[^/]+/.*$", base), (
        f"قاعدةُ الملاحظات بلا مسارٍ بعد النطاق: {base}")

    # **والرقعةُ داخل القياس لا خارجَه.** هي الضلعُ الوحيدُ الذي يقرأ المفتاح، فلو أُعيدت
    # تسميتُه فيها وحدَها لمرّ كلُّ شيء: الحارسُ أخضر، والرقعةُ تُطبَّق نظيفةً، والبناءُ
    # ينجح — ويقرأ المستخدِمُ ملاحظاتِ إصدارِ Visual Studio Code كما كان.
    patch = _read(os.path.join(ROOT, "patches", "core", "036-release-notes-source.patch"))
    assert patch.count("releaseNotesBaseUrl") >= 2, (
        "رقعةُ ‎036‎ لا تذكر `releaseNotesBaseUrl` في موضعَيه (حقلُ الهويّة وقراءتُه في المحرِّر) — "
        "المفتاحُ مكتوبٌ في الهويّة ولا أحدَ يقرؤه")
    assert "mainWindow" in patch or "ownerDocument" in patch, (
        "رقعةُ ‎036‎ لا تقرأ اتّجاهَ القشرة — مستندُ الـwebview مستقلٌّ ولا يرث `dir`، "
        "فالوثيقةُ العربيّةُ تُصيَّر يساريّة")

    site_root = _urls_mod().load()["site"]
    assert base == site_root + "notes", (
        f"قاعدةُ الملاحظات {base} ليست `notes` تحت الموقع {site_root} — المولِّدُ يكتبها هناك وحده")
    gen = _read(os.path.join(ROOT, "site", "build.py"))
    assert "build_notes()" in gen, "site/build.py لا يبني ملاحظاتِ الإصدار — لا طريقَ يضع الملفَّ في الموقع"

    # والمصدرُ نفسُه: اسمُ الملفّ هو ما يطلبه المحرِّر حرفًا بحرف، ومقدّمتُه هي ما
    # يتحقّق منه قبل العرض (`Invalid release notes` وإلّا).
    src = os.path.join(ROOT, "release-notes")
    assert os.path.isdir(src), "لا مجلّدَ `release-notes/` — لا مصدرَ للنصّ"
    # ‏`README.md` شرحُ المسار لا ملاحظاتُ إصدار — والتمييزُ بالبادئة `v` لا باستثناءِ
    # اسمٍ واحد: أيُّ ملفٍّ آخرَ يبدأ بـ`v` هو ادّعاءُ إصدارٍ ويجب أن يطابق الصيغة.
    notes = sorted(n for n in os.listdir(src) if n.endswith(".md") and n.startswith("v"))
    assert notes, "‏`release-notes/` فارغ — الرقعةُ مبنيّةٌ ولا نصَّ تعرضه"
    for name in notes:
        assert _re.match(r"^v\d+_\d+\.md$", name), (
            f"اسمُ ملفّ ملاحظاتٍ لا يطابق ما يطلبه المحرِّر: {name} (المتوقَّع v<كبير>_<صغير>.md)")
        text = _read(os.path.join(src, name))
        assert _re.match(r"^#\s", text), (
            f"{name} لا يبدأ بـ«# » — يرفضه المحرِّرُ بـInvalid release notes ويرتدّ بالقارئ "
            "إلى المتصفّح")

    # وإصدارُ المنبع المثبَّت لا بدّ أن يجد ملاحظاتِه: بلا هذا يُرقّى المنبعُ فيصمت
    # النظامُ كلُّه — الطلبُ يقصد نسخةً لم تُكتَب ملاحظاتُها بعد.
    pinned = _json.loads(_read(os.path.join(ROOT, "upstream.json")))["vscode"]["version"]
    # **بدلالة المحرِّر لا بدلالةٍ أخرى**: هو يشتقّ بـ`/^(\d+\.\d+)\./` فيأخذ الكبيرَ
    # والصغيرَ وحدَهما. ولو نُسِخ التثبيتُ «1.127.0» — وهي صيغةٌ مشروعةٌ في `upstream.json` —
    # لطلب اشتقاقٌ ساذجٌ ملفًّا اسمُه `v1_127_0.md` **ترفضه صيغةُ الاسم أعلاه**، فيحمرّ
    # الحارسُ بتشخيصٍ يقود إلى ملفٍّ يستحيل قبولُه.
    expected = "v%s.md" % "_".join(pinned.split(".")[:2])
    assert expected in notes, (
        f"لا ملاحظاتٍ للإصدار المثبَّت {pinned}: ينقص release-notes/{expected} — "
        f"الموجود: {', '.join(notes)}")
