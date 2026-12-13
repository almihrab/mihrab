# -*- coding: utf-8 -*-
"""هويّةُ المنتج (L0-4، L0-4ب): ‏product.json وحزمُ الامتدادات JSON صالح، والمُحدِّث معطَّل،
ولا رابطَ يشير إلى المنبع، ومفاتيحُ التوثيق مُصرَّحةٌ لا موروثة."""
import json
import os

from lint_checks.core import ROOT, _product, check


# ───────────────────── L0-4: صحّة JSON ─────────────────────
@check("product.json و package.json صالحة JSON")
def _json_valid():
    paths = [os.path.join(ROOT, "product-overrides", "product.json")]
    ext = os.path.join(ROOT, "extensions")
    if os.path.isdir(ext):
        for d in os.listdir(ext):
            pj = os.path.join(ext, d, "package.json")
            if os.path.isfile(pj):
                paths.append(pj)
    for p in paths:
        with open(p, "r", encoding="utf-8") as f:
            json.load(f)
    # product.json: عربيّ افتراضيّ (انحدار تعريب)
    prod = _product()
    assert prod.get("defaultLocale") == "ar", "defaultLocale ليس 'ar' (انحدار تعريب)"


# ───────── L0-4ب: هويّةُ التحديث والروابط — «حدِّث» يجب ألّا يجلب المنبع ─────────
@check("هويّة المنتج: المُحدِّث معطَّل ولا رابطَ يشير إلى المنبع")
def _product_identity_not_upstream():
    """
    ⚠️ عطبٌ حقيقيّ أبلغه المستخدم: زرُّ «تحديث التطبيق» كان يُنزِّل **المنبع** لا محرابًا.

    السبب: `updateUrl` يُورَث من VSCodium إلى تغذيةِ إصداراته، و`commit` موجود — فالمُحدِّث
    **يعمل** ويستبدل محرابًا بـVSCodium بلا أن يسأل. ولم تكن لمحرابٍ تغذيةٌ يومئذٍ، فالصوابُ كان
    تعطيلَه صراحةً (‏`updateUrl: null` ⇒ `State.Disabled(MissingConfiguration)`) لا توجيهَه
    إلى عنوانٍ لا وجود له — وعنوانٌ ميّت يعطي «فشل التحديث» بدل «لا تحديث»، وهما ليسا سواء.
    والتغذيةُ تُنشَر الآن مع الموقع [UPD-01]، وبقاءُ `null` قرارٌ حتّى [UPD-02b]؛ وشروطُه في رقعة النواة 038 [UPD-02a].

    وروابطُ الهويّة (تنزيل/إبلاغ/رخصة/ملاحظات) من الصنف نفسه: رابطٌ يقود المستخدمَ إلى
    منتجٍ آخر عطبُ هويّة، لا تجميل.
    """
    prod = _product()
    assert "updateUrl" in prod and prod["updateUrl"] is None, \
        "updateUrl ليس null — المُحدِّث سيعمل على تغذية المنبع ويستبدل محرابًا"
    assert prod.get("serverDownloadUrlTemplate", "x") is None, \
        "serverDownloadUrlTemplate ليس null — لا بناءَ خادمٍ لمحراب"
    upstream = ("vscodium", "microsoft", "visualstudio")
    for k, v in prod.items():
        if k.startswith("_comment") or not isinstance(v, str):
            continue
        if k.endswith(("Url", "UrlTemplate")) or k.endswith(("UrlLinux", "UrlMac", "UrlWin")):
            low = v.lower()
            assert not any(u in low for u in upstream), f"{k} يشير إلى المنبع: {v}"


# مفاتيحُ توثيقٍ **يجب** أن تكون مُصرَّحةً في التجاوزات — لا يكفي أن تكون سليمةً إن وُجدت.
# القيمةُ: None ⇒ يجب تصفيرُها، "url" ⇒ يجب أن تكون سلسلةً غيرَ فارغة.
MUST_DECLARE_URLS = {
    "documentationUrl": "url",
    "keyboardShortcutsUrlWin": "url",
    "keyboardShortcutsUrlLinux": "url",
    "keyboardShortcutsUrlMac": "url",
    "tipsAndTricksUrl": None,
    "introductoryVideosUrl": None,
}


@check("هويّة المنتج: مفاتيح التوثيق مُصرَّحة (لا وراثةَ صامتة من المنبع)")
def _product_docs_urls_declared():
    """
    الفحصُ السابق يمنع أن **يشير** مفتاحٌ *موجود* إلى المنبع — لكنّه أعمى عن المفاتيح
    **الموروثة**: مفتاحٌ لا نُصرّح به أصلًا لا يمرّ على الحلقة، فيبقى على قيمة المنبع
    ويقود المستخدمَ إلى code.visualstudio.com. وهذا بالضبط موضعُ العطب الذي أُبلغ عنه:
    «مرجع اختصارات لوحة المفاتيح» كان يفتح ملفَّ PDF إنجليزيًّا وLTR معًا.

    فالحارسُ هنا معكوسُ ذاك: يُلزم **الحضور** لا يفحص القيمة وحدها. وما يُصفَّر يُصفَّر
    عمدًا: `helpActions.ts` يشتقّ `AVAILABLE = !!product.X`، فالتصفيرُ يحذف بندَ القائمة
    كلَّه — أشرفُ من وعدٍ بالعربيّة يُسلَّم إنجليزيّة.
    """
    prod = _product()
    for key, want in MUST_DECLARE_URLS.items():
        assert key in prod, (
            f"{key} غير مُصرَّح في product-overrides — سيُورَث من المنبع ويقود إلى مايكروسوفت.")
        if want is None:
            assert prod[key] is None, (
                f"{key} يجب أن يكون null حتّى يوجد بديلٌ عربيّ (التصفير يحذف بندَ القائمة).")
        else:
            assert isinstance(prod[key], str) and prod[key].strip(), f"{key} ليس عنوانًا صالحًا."
