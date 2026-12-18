# -*- coding: utf-8 -*-
"""‏`extensions/language-pack-ar/translations/main.i18n.json`: الحزمةُ لا تنسب إلى Microsoft خدمةً لا يصلها محراب [BR-12].

أوصافُ خمسة إعداداتٍ كانت تقول إنّ التحديثاتِ وملاحظاتِ الإصدار والتجاربَ «تُجلب من خدمة Microsoft عبر الإنترنت»
(نصُّ المنبع مترجَمًا). ومحرابٌ لا يصل شيئًا من ذلك: الامتداداتُ من Open VSX، وملاحظاتُ الإصدار من موقعه، وتحديثُ
محرابٍ نفسِه في ويندوز وحده (يُسأل موقعُه ويُنزَّل من صفحة إصداراته على GitHub)، ولا خدمةَ تجارب. و«Browse
Marketplace» تُرجم «تصفح سوق Microsoft» وليس في الإنجليزيّة اسمٌ. فوصفٌ يقول للمستخدم إلى أين يتّصل محرابٌ يجب أن
يكون صادقًا، والفحصُ يقيس النصَّ وما يدّعيه معًا: كلُّ وصفٍ يسمّي مصدرَه الحقيقيّ، والمصدرُ نفسُه ما زال كذلك في
هويّة المنتج.

سكنت `language_pack_ar/translations/` حتى TST-04 6و-1: ‏`translations/` مجلّدُ بياناتٍ لا يُعكَس، ففحصُه في المجلّد
الأعلى. تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module extensions.language_pack_ar.main_i18n_json` (ثانية)،
و`--where main.i18n.json` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, _upstream, check

_PACK = "extensions/language-pack-ar/translations/main.i18n.json"
_PRODUCT = "product-overrides/product.json"
_PRODUCT_WIN = "product-overrides/product.win32.json"
_URLS = "urls.json"


def _tok(name):
    """رمزُ عنوانٍ من urls.json كما يُكتب في الهويّة. يُبنى ولا يُكتب: الملفُّ لا يصيّره البناء [URL-02]."""
    return "@" * 2 + name + "@" * 2

# كلُّ ما يُخبز عربيّةً في الواجهة: الحزمة، وترجماتُ امتداداتها، والملحقان.
_SCANNED = ("extensions/language-pack-ar/translations", "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json")

# خدمةٌ أو سوقٌ أو خادمٌ منسوبٌ إلى Microsoft، بحروفها اللاتينيّة أو العربيّة.
_MS_SERVICE = re.compile(r"(?:خدمة|خدمات|سوق|متجر|خادم|خوادم)\s*(?:عبر الإنترنت\s*)?(?:من|لـ|تابعة لـ|تابع لـ)?\s*"
                         r"(?:Microsoft|مايكروسوفت|ميكروسوفت)")

# (الوحدة، المفتاح، ما يجب أن يقوله الوصف) — المصدرُ الذي يصله محرابٌ فعلًا.
_UPD = "vs/platform/update/common/update.config.contribution"
_EXT = "vs/workbench/contrib/extensions/browser/extensions.contribution"
_SOURCES = (
    (_UPD, "showReleaseNotes", ("من موقع محراب",)),
    (_UPD, "updateMode", ("موقع محراب", "GitHub", "في ويندوز", "ماك ولينكس")),
    (_EXT, "extensions.autoUpdate", ("(Open VSX)",)),
    (_EXT, "extensionsCheckUpdates", ("(Open VSX)",)),
    ("vs/workbench/services/assignment/common/assignmentService", "workbench.enableExperiments",
     ("لا خدمة تجارب في محراب",)),
)
# وحدةٌ قديمةٌ للمفتاح نفسِه: لا تُشترط (قد تُحذف بتحديث الحزمة)، وإن بقيت فتقول ما تقوله أختُها.
_OPTIONAL = (("vs/workbench/contrib/experiments/browser/experiments.contribution", "workbench.enableExperiments",
              ("لا خدمة تجارب في محراب",)),)


def _strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str):
        yield o


def _json(rel):
    return json.loads(_read(os.path.join(ROOT, *rel.split("/"))))


@check("حزمةُ اللغة لا تنسب إلى Microsoft خدمةً لا يصلها محراب، وكلُّ وصف اتّصالٍ يسمّي مصدرَه الحقيقيّ [BR-12]",
       subject=_PACK, reads=[_PRODUCT, _PRODUCT_WIN, _URLS, *_SCANNED])
def _langpack_names_real_sources():
    files = [_SCANNED[1], _SCANNED[2]]
    for d, _dirs, names in os.walk(os.path.join(ROOT, *_SCANNED[0].split("/"))):
        files += [os.path.relpath(os.path.join(d, n), ROOT).replace("\\", "/") for n in names if n.endswith(".json")]
    bad = sorted(f"{f}: «{v[:80]}»" for f in files for v in _strings(_json(f)) if _MS_SERVICE.search(v))
    assert not bad, "نصٌّ ينسب إلى Microsoft خدمةً، ومحرابٌ لا يصلها [BR-12]:\n    " + "\n    ".join(bad)
    contents = _json(_PACK)["contents"]
    for mod, key, wants in _SOURCES + _OPTIONAL:
        v = contents.get(mod, {}).get(key)
        if v is None and (mod, key, wants) in _OPTIONAL:
            continue
        assert v is not None, f"‏{mod} · {key} غائبٌ من الحزمة — يظهر الوصفُ الإنجليزيّ بـ«Microsoft» [BR-12]"
        for want in wants:
            assert want in v, f"‏{mod} · {key}: «{v}» لا يقول «{want}» — إلى أين يتّصل محراب؟ [BR-12]"
    mk = contents.get("vs/workbench/contrib/chat/browser/aiCustomization/pluginListWidget", {}).get("browseMarketplace")
    assert mk and not re.search(r"[A-Za-z]|مايكروسوفت|ميكروسوفت", mk), (
        f"‏browseMarketplace: «{mk}» — الإنجليزيّةُ «Browse Marketplace» بلا اسمٍ، والسوقُ ما يضبطه المستخدم [BR-12]")

    # والأوصافُ صادقةٌ ما دامت الهويّةُ كذلك.
    product = _json(_PRODUCT)
    url = (product.get("extensionsGallery") or {}).get("serviceUrl", "")
    assert "open-vsx.org" in url, f"‏{_PRODUCT}: سوقُ الامتدادات «{url}» ليس Open VSX — والحزمةُ تقول Open VSX [BR-12]"
    assert product.get("releaseNotesBaseUrl") == _tok("release_notes"), (
        f"‏{_PRODUCT}: ‏releaseNotesBaseUrl ليس رمزَ release_notes — والحزمةُ تقول «من موقع محراب» [BR-12]")
    assert _json(_URLS).get("release_notes", "").startswith(_tok("site")), (
        f"‏{_URLS}: ‏release_notes ليس على موقع محراب — والحزمةُ تقول «من موقع محراب» [BR-12]")
    assert "updateUrl" in product and product["updateUrl"] is None, (
        f"‏{_PRODUCT}: ‏updateUrl غيرُ فارغٍ في المشترك — والحزمةُ تقول «لا أثرَ في ماك ولينكس» [BR-12]")
    assert _json(_PRODUCT_WIN).get("updateUrl") == _tok("update_feed"), (
        f"‏{_PRODUCT_WIN}: ‏updateUrl ليس تغذيةَ الموقع — والحزمةُ تقول «يُسأل موقعُ محراب» [BR-12]")
    # ولا خدمةَ تجارب: لا نضيفها نحن، ولا يحملها ما يُدمج تحتنا (‏product.json من VSCodium ومن المنبع).
    assert "tasConfig" not in product, f"‏{_PRODUCT} يعرّف tasConfig — والحزمةُ تقول لا خدمةَ تجارب [BR-12]"
    for rel in ("product.json", "vscode/product.json"):
        p = _upstream(rel, "لا tasConfig في هويّة المنبع [BR-12]")
        if p:
            assert "tasConfig" not in json.loads(_read(p)), (
                f"‏.upstream/{rel} يعرّف tasConfig، والدمجُ يُبقيه — والحزمةُ تقول لا خدمةَ تجارب [BR-12]")
