# -*- coding: utf-8 -*-
"""‏`product-overrides/product.json` (‏L0-4، L0-4ب، L0-5): صالحٌ JSON ولغتُه العربيّة، والمُحدِّثُ معطَّل، ولا رابطَ
يشير إلى المنبع، ومفاتيحُ التوثيق مُصرَّحةٌ لا موروثة، وكلُّ رابطٍ إلى الموقع يقابل صفحةً مولَّدة، وكلُّ عنوانٍ نعرضه في نطاقٍ موثوق [LNK-01].

جُمع من product.py وlangpack.py [TST-04]: موضوعُ فحوصه كلِّها هذا الملفّ. وآخرُها من نقطة الدخول: كلُّ عنوانٍ نعرضه
للمستخدم في `linkProtectionTrustedDomains` [LNK-01].
"""
import glob
import json
import os
import re

from lint_checks._framework import ROOT, _product, _read, _urls_mod, check


# ───────────────────── L0-4: صحّة JSON ─────────────────────
@check("product.json صالحٌ JSON ولغتُه الافتراضيّة العربيّة",
       subject="product-overrides/product.json", reads=["urls.json", "build/lib/urls.py"])
def _json_valid():
    """وحزمُ الامتدادات (‏`extensions/*/package.json`) قاعدةٌ في lint_checks/rules/extension_manifests.py."""
    with open(os.path.join(ROOT, "product-overrides", "product.json"), "r", encoding="utf-8") as f:
        json.load(f)
    # product.json: عربيّ افتراضيّ (انحدار تعريب)
    prod = _product()
    assert prod.get("defaultLocale") == "ar", "defaultLocale ليس 'ar' (انحدار تعريب)"


# ───────── L0-4ب: هويّةُ التحديث والروابط — «حدِّث» يجب ألّا يجلب المنبع ─────────
@check("هويّة المنتج: المُحدِّث معطَّل ولا رابطَ يشير إلى المنبع",
       subject="product-overrides/product.json", reads=["urls.json", "build/lib/urls.py"])
def _product_identity_not_upstream():
    """
    ⚠️ عطبٌ حقيقيّ أبلغه المستخدم: زرُّ «تحديث التطبيق» كان يُنزِّل **المنبع** لا محرابًا.

    السبب: `updateUrl` يُورَث من VSCodium إلى تغذيةِ إصداراته، و`commit` موجود — فالمُحدِّث
    **يعمل** ويستبدل محرابًا بـVSCodium بلا أن يسأل. ولم تكن لمحرابٍ تغذيةٌ يومئذٍ، فالصوابُ كان
    تعطيلَه صراحةً (‏`updateUrl: null` ⇒ `State.Disabled(MissingConfiguration)`) لا توجيهَه
    إلى عنوانٍ لا وجود له — وعنوانٌ ميّت يعطي «فشل التحديث» بدل «لا تحديث»، وهما ليسا سواء.
    والتغذيةُ تُنشَر الآن مع الموقع [UPD-01]، ويبقى `null` هنا في الملفّ المشترك (ماك ولينكس والويب)؛
    ونسخةُ ويندوز المكتبيّة وحدها تأخذ تغذيةَ محرابٍ من `product.win32.json` [UPD-02b] بشروط رقعة 038 [UPD-02a].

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
    "privacyStatementUrl": "url",
    "keyboardShortcutsUrlWin": "url",
    "keyboardShortcutsUrlLinux": "url",
    "keyboardShortcutsUrlMac": "url",
    "tipsAndTricksUrl": None,
    "introductoryVideosUrl": None,
}


@check("هويّة المنتج: مفاتيح التوثيق مُصرَّحة (لا وراثةَ صامتة من المنبع)",
       subject="product-overrides/product.json", reads=["urls.json", "build/lib/urls.py"])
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


@check("موقع التوثيق: كلّ رابطٍ في product.json يقابل صفحةً مولَّدة (لا 404)",
       subject="product-overrides/product.json",
       reads=["site/content", "site/build.py", "site/sitegen", "urls.json", "build/lib/urls.py"])
def _docs_urls_resolve_to_pages():
    """
    وعدُنا في خطّة التعريب: «كلُّ صفحةٍ تُفتَح من داخل محرابٍ تصل إلى صفحةٍ عربيّة،
    لا إلى 404 ولا إلى إنجليزيّة». والوعدُ بلا حارسٍ ينكسر عند أوّل إعادة تسمية:
    نعيد تسميةَ ملفٍّ في `site/content` فيصير بندُ «مرجع الاختصارات» في القائمة
    رابطًا ميّتًا — ولا شيءَ يصرخ حتّى يشتكي مستخدم.
    """
    prod = _product()
    content = os.path.join(ROOT, "site", "content")
    if not os.path.isdir(content):
        return  # لا موقع في هذا الفرع — تخطٍّ
    # ‏**الأصلُ يُقرأ ولا يُكتَب هنا.** كان مكتوبًا بيدٍ على مضيفٍ سابق،
    # ثمّ انتقل الأصلُ وصار ذاك مرآةً — فتوقّف الفحصُ عن
    # مطابقة رابطٍ واحد وبقي **أخضرَ يقيس صفرًا**. مصدرُ الحقيقة `site` في urls.json،
    # وهو ما يبنى منه `rel=canonical` في كلّ صفحة.
    site_root = _urls_mod().load()["site"]
    if not site_root.endswith("/"):
        site_root += "/"
    slugs = {fn[:-3] for fn in os.listdir(content) if fn.endswith(".md")}
    # وصفحاتٌ تُولَّد بلا ملفِّ محتوى (‏`docs/` و`download/`) — تُقرأ من المولِّد نفسِه
    # لا من قائمةٍ ثانيةٍ تنجرف.
    # والمولِّدُ مقسَّم: `build.py` نقطةُ الدخول ووحداتُه في `site/sitegen/` — فيُمسَح الكلّ،
    # ويُشترَط أن يُرى ما يُعرَف وجودُه (‏`docs` و`download`) كي لا يقيس التعبيرُ الهواءَ
    # إن نُقلت الكتابةُ إلى وحدةٍ أو تغيّرت صيغتُها.
    _gen_src = "".join(_read(p) for p in [os.path.join(ROOT, "site", "build.py")]
                       + sorted(glob.glob(os.path.join(ROOT, "site", "sitegen", "*.py"))))
    _gen_slugs = set(re.findall(r'write\(os\.path\.join\(OUT,\s*"([^"]+)",\s*"index\.html"', _gen_src))
    assert {"docs", "download"} <= _gen_slugs, (
        "قراءةُ الصفحات المولَّدة بلا ملفّ محتوى من site/build.py وsite/sitegen/ لم تجد "
        f"docs وdownload (وجدت: {sorted(_gen_slugs) or 'لا شيء'}) — تغيّرت صيغةُ `write(...)`؛ يُحدَّث الفحص")
    # وصفحةٌ لها وحدةٌ تكتب اسمَها مرّةً في `SLUG` (‏`privacy` و`code-signing-policy`).
    slugs |= _gen_slugs | set(re.findall(r'^SLUG = "([^"]+)"', _gen_src, re.M))
    # ‏`notes/` ملفّاتُ Markdown يكتبها المولِّد (‏`sitegen/notes.py`) لا صفحة، ويحرسها [RN-01].
    NOT_PAGES = {"notes", "out"}
    seen = 0
    for k, v in prod.items():
        if not isinstance(v, str) or not v.startswith(site_root):
            continue
        seen += 1
        rest = v[len(site_root):].strip("/")
        if not rest:
            continue  # الجذر: الصفحة الأولى، تُولَّد دائمًا
        if rest.split("/")[0] in NOT_PAGES:
            continue
        assert rest in slugs, (
            f"{k} يشير إلى /{rest}/ ولا ملفَّ site/content/{rest}.md — رابطٌ ميّت في القائمة.")
    # شاهدُ تفعيلٍ موجَب: بلا رابطٍ واحدٍ مطابقٍ للأصل، الفحصُ أعلاه أخضرُ على العدم.
    assert seen >= 3, (
        f"‏{seen} روابطَ فقط في product.json تبدأ بأصل الموقع «{site_root}» — "
        "إمّا انتقل الأصلُ ولم يُنقَل معه، وإمّا حُذفت روابطُ القائمة. "
        "وفحصُ «لا 404» بلا روابطَ يفحصها أخضرُ على العدم.")


# ── كلُّ عنوانٍ نعرضه للمستخدم في نطاقٍ موثوق [LNK-01] (من نقطة الدخول)
@check("كلُّ عنوانٍ نعرضه للمستخدم في نطاقٍ موثوق [LNK-01]",
       subject="product-overrides/product.json")
def _shown_urls_are_trusted_domains():
    """حوارُ حماية الروابط يستجوب المستخدمَ عن حدٍّ ليس ذنبَه.

    ‏`linkProtectionTrustedDomains` هي ما يمنع ذلك. وصفحةُ التنزيل موضعُ **كلّ**
    مخرجٍ نعرضه في نسخة المتصفّح: تسعةُ أوامرَ معطّلةٍ تنتهي بزرّ «افتح صفحةَ
    التنزيل». وبلا النطاق يعترض الحوارُ كلَّ نقرةٍ منها بعنوانٍ لاتينيٍّ عارٍ —
    ثلاثُ خطواتٍ ونافذتان.

    **والعطبُ أُعيد إنتاجُه فعلًا**: نُقِلت خمسةُ مفاتيحَ إلى النطاق الجديد في إيداعٍ
    واحد، وبقيت القائمةُ على القديم. والتعليقُ الذي يشرح خطورةَ ذلك كان في الملفّ
    نفسِه على بُعد عشرين سطرًا. فيُقاس الاتّساقُ هنا: كلُّ مضيفٍ في عنوانٍ نعرضه
    يجب أن يكون في القائمة.
    """
    from urllib.parse import urlparse as _urlparse

    prod = _product()
    trusted = prod.get("linkProtectionTrustedDomains") or []
    assert trusted, "لا `linkProtectionTrustedDomains` في الهويّة [LNK-01]"
    hosts = {(_urlparse(t).hostname or "").lower() for t in trusted}

    # المفاتيحُ التي **نعرضها نحن** زرًّا أو عنصرَ قائمة. وروابطُ GitHub مستثناةٌ
    # عمدًا: المستخدمُ يعلم أنّه يغادر إلى موقعٍ آخر، والحوارُ في محلّه هناك.
    SHOWN = ("downloadUrl", "documentationUrl", "privacyStatementUrl",
             "keyboardShortcutsUrlWin", "keyboardShortcutsUrlLinux",
             "keyboardShortcutsUrlMac", "releaseNotesBaseUrl")
    missing, seen = [], 0
    for k in SHOWN:
        v = prod.get(k)
        if not isinstance(v, str):
            continue
        # كان يتخطّى ما لا يبدأ بـ`http` صامتًا: رمزٌ غيرُ مُصيَّر كان يمرّ هكذا [URL-02].
        assert v.startswith("https://"), f"{k} معروضٌ وليس عنوانَ https: {v!r} [LNK-01]"
        seen += 1
        h = (_urlparse(v).hostname or "").lower()
        if h and h not in hosts:
            missing.append(f"{k} → {h}")
    assert seen >= 4, (
        f"لم يُرَ إلّا {seen} عنوانًا معروضًا — إمّا زالت المفاتيح (فيُحدَّث الحارس) "
        "أو تغيّرت أسماؤها. لا يُترَك أخضرَ فارغًا [LNK-01]")
    assert not missing, (
        "عنوانٌ نعرضه للمستخدم ومضيفُه خارج `linkProtectionTrustedDomains`:\n       "
        + "\n       ".join(missing)
        + "\n       الأثر: حوارُ «أتريد فتحَ هذا الموقع الخارجيّ؟» على كلّ نقرةٍ، "
        "بعنوانٍ لاتينيٍّ عارٍ.")
