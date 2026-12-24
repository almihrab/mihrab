# -*- coding: utf-8 -*-
"""‏`build/patch_policy_links.py` [BR-05]: رابطُ «الإضافات المسموحة» الذي يضعه المرقِّعُ في ملفّات السياسة ووصفِ الإعداد
يبدأ بعنوان الموقع من urls.json، وصفحتُه في `site/content/` وفي تنقّل الموقع، ومرساتُه عنوانٌ فيها، والترجمةُ العربيّة
تحمله لا رابطَ المنبع.

يقرأ صفحةَ الرابط (‏`site/content/<صفحة>.md`) باسمٍ يستخرجه من الرابط فلا يعلنها في `reads`.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_policy_links` (ثانية)، و`--where build/patch_policy_links.py` يسرده.
"""
import json
import os
import re
import sys

from lint_checks._framework import BUILD, ROOT, _read, _urls_mod, check


SHIPPED_ANCHOR = "الامتدادات-المسموحة"


# ── رابطُ «الإضافات المسموحة» يشير إلى صفحةٍ قائمةٍ في الموقع [BR-05] (من نقطة الدخول)
@check("رابطُ «الإضافات المسموحة» يشير إلى صفحةٍ قائمةٍ في الموقع [BR-05]",
       subject="build/patch_policy_links.py", reads=["urls.json", "site/sitegen/data.py", "site/sitegen/text.py", "extensions/language-pack-ar/translations/main.i18n.json"])
def _policy_link_points_to_site_page():
    """‏`patch_policy_links.py` يضع في ملفّات السياسة ووصفِ الإعداد رابطًا إلى موقع محراب بدل aka.ms.

    ورابطٌ إلى صفحةٍ لا توجد شرٌّ من غيابه: مديرُ التقنية ينقره من محرّر نُهُج المجموعة فيصل
    404. فيُقاس الرابطُ على مصدر الموقع نفسِه: يبدأ بعنوانه الأساسيّ (‏`site` في urls.json)،
    وصفحتُه في `site/content/` وفي تنقّل الموقع (`NAV`)، ومرساتُه عنوانٌ فيها بالدالّة التي
    يشتقّ بها المولِّدُ مراسيه. والترجمةُ العربيّة للوصفين — وهي ما تعرضه الواجهة — تحمل
    الرابطَ نفسَه لا رابطَ المنبع.

    ‏**والصفحةُ تُنشَر قبل الإصدار**: هذا الحارسُ يقيس المصدر، والنشرُ خطوةٌ منفصلة
    (`site/dev/deploy.md`). فإصدارٌ يُشحَن قبل نشر الموقع يحمل رابطًا إلى صفحةٍ لم تُرفَع بعد.
    """
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location("_policy_links", os.path.join(BUILD, "patch_policy_links.py"))
    pl = _ilu.module_from_spec(spec)
    spec.loader.exec_module(pl)
    link = pl.LINK

    canonical = _urls_mod().load()["site"]
    assert link.startswith(canonical), (
        "رابطُ الإضافات المسموحة (" + link + ") لا يبدأ بعنوان الموقع (" + canonical
        + ") — يشير إلى غير موقع محراب [BR-05]")
    m = re.fullmatch(r"([a-z0-9-]+)/#(.+)", link[len(canonical):])
    assert m, ("رابطُ الإضافات المسموحة ليس `" + canonical + "<صفحة>/#<مرساة>`: " + link)
    slug, anchor = m.group(1), m.group(2)

    site_dir = os.path.join(ROOT, "site")
    # بلا بايتكود: `__pycache__` في `site/sitegen` يُحمِّر [GEN-01] في حارس الموقع بعدنا (قِيس).
    # والتوكيدُ بعده **تشخيصٌ لا شاهد**: يسمّي الاستيرادَ كاتبًا إن ظهر المجلّدُ بعده، ومجلّدٌ تركه
    # غيرُنا قبلنا لـ[GEN-01] لا لنا. والشاهدُ في test_policy_links.py: الحارسُ في عمليّةٍ ببيئةٍ نظيفة.
    _pyc = os.path.join(site_dir, "sitegen", "__pycache__")
    _had_pyc = os.path.isdir(_pyc)
    sys.path.insert(0, site_dir)
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        from sitegen import data as _sd, text as _st
    finally:
        sys.dont_write_bytecode = _dwb
        sys.path.remove(site_dir)
    assert _had_pyc or not os.path.isdir(_pyc), (
        "استيرادُ sitegen هنا كتب site/sitegen/__pycache__ — حارسُ الموقع يرفضه بعدنا [GEN-01]")
    page = os.path.join(site_dir, "content", slug + ".md")
    assert os.path.isfile(page), "صفحةُ الرابط غائبة: site/content/" + slug + ".md [BR-05]"
    assert slug in _sd.SLUG_TITLE, (
        "صفحةُ الرابط `" + slug + "` ليست في تنقّل الموقع (NAV في site/sitegen/data.py) [BR-05]")
    _meta, body = _st.parse_front_matter(_read(page), page)
    page_html, heads = _st.render_md(body, page)
    ids = [h[1] for h in heads]
    assert anchor in ids, (
        "مرساةُ الرابط `#" + anchor + "` ليست عنوانًا في site/content/" + slug + ".md — العناوين: "
        + " · ".join(ids) + " [BR-05]")
    # الإصداراتُ المشحونة قبل [BR-15 · T245] تحمل المرساةَ السابقة، ولا يصل إليها تعديل.
    assert '<a id="' + SHIPPED_ANCHOR + '"></a>' in page_html, (
        "المرساةُ `#" + SHIPPED_ANCHOR + "` غابت من site/content/" + slug + ".md — إصداراتٌ مشحونةٌ تشير إليها؛ "
        "أعد `{قديم: " + SHIPPED_ANCHOR + "}` إلى عنوانها [BR-15]")

    # والترجمةُ العربيّة: ما تعرضه الواجهةُ فعلًا لوصف الإعداد ووصف السياسة.
    # مُصيَّرةً كما تُشحَن [URL-02]: الرابطُ في المصدر رمزٌ (‏`@@site@@policies/…`).
    ar_raw = _urls_mod().render(_read(os.path.join(
        ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))
    # ‏`json.loads` يطوي المفتاحَ المكرَّر إلى آخره، ومشيٌ يكتب فوق ما وجده كان يمرّر نسخةً برابط
    # المنبع قبل نسخة محراب (قِيس). فرابطُ المنبع ممنوعٌ في الملفّ كلِّه، وكلُّ وقوعٍ يُجمَع.
    assert pl.OLD not in ar_raw, (
        "رابطُ المنبع (" + pl.OLD + ") في language-pack-ar — الواجهةُ تعرضه [BR-05]")
    found = []

    def _pairs(pairs):
        found.extend((k, v) for k, v in pairs
                     if k in ("extensions.allowed", "extensions.allowed.policy") and isinstance(v, str))
        return dict(pairs)
    json.loads(ar_raw, object_pairs_hook=_pairs)
    keys = {k for k, _v in found}
    assert keys == {"extensions.allowed", "extensions.allowed.policy"}, (
        "ترجمتا وصف الإعداد ووصف السياسة غائبتان من language-pack-ar: " + ", ".join(sorted(keys)))
    for k, v in sorted(found):
        assert pl.OLD not in v and link in v, (
            "الترجمةُ العربيّة لـ`" + k + "` لا تحمل رابطَ صفحة محراب (" + link + ") — "
            "الواجهةُ تعرض رابطَ المنبع [BR-05]")
