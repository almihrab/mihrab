# -*- coding: utf-8 -*-
"""‏`extensions/mihrab-welcome/extension.js` وأخوه `extension.web.js` [UX-02]: رابطُ التنزيل يُقرأ من `download_page` في
urls.json في مدخلَي الامتداد وفي هويّة المنتج، وكلُّ مفتاحٍ يقرؤه الامتدادُ من `URLS` موجود، و`data/urls.json` يكتبه
البناءُ ونسخةُ التطوير.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_welcome.extension_js` (ثانية)،
و`--where extensions/mihrab-welcome/extension.js` يسرده.
"""
import os

from lint_checks._framework import ROOT, _read, _urls_mod, check


# ── رابطُ التنزيل واحدٌ في كلّ مواضعه [UX-02] (من نقطة الدخول)
@check("رابطُ التنزيل واحدٌ في كلّ مواضعه [UX-02]",
       subject="extensions/mihrab-welcome/extension.js", reads=["extensions/mihrab-welcome/extension.web.js", "product-overrides/product.json", "urls.json", "build/build.sh", "build/dev_sync.py"])
def _download_url_single_value():
    """‏[UX-02] رابطُ التنزيل في ثلاثة مواضعَ لا يستورد أحدُها الآخر: مدخلا امتداد الترحيب
    (المكتب والمتصفّح، يُحزَم كلٌّ منهما وحدَه) وهويّةُ المنتَج. كان مكتوبًا حرفيًّا في كلٍّ منها
    ويُحرَس تطابقُ القيم؛ وصار مصدرُه واحدًا (‏`download_page` في `urls.json`) [URL-02]، فيُحرَس
    أنّ كلَّ موضعٍ **يقرأ** المصدرَ لا يكتب قيمةً تنجرف عنه يومَ يتغيّر النطاق.
    """
    import re as _re
    # ⚠️ **ويُقاس كلُّ موضعٍ يحمل العنوان.** حارسٌ يمنح طمأنينةً أوسعَ ممّا يقيس أسوأُ من
    #    غيابه، لأنّه يُقنع القارئَ بأنّ الفئةَ مغلقة. والغيابُ عطبٌ كالاختلاف: حذفُ الثابت
    #    أو إعادةُ تسميته أثناء إعادة صياغةٍ هو الفرعُ الأرجح.
    _from_urls = r'const URLS = require\("\./data/urls\.json"\);[\s\S]*?' \
                 r'const DOWNLOAD_URL = URLS\.download_page;'
    _url_sites = [
        ("extensions/mihrab-welcome/extension.web.js", _from_urls),
        ("extensions/mihrab-welcome/extension.js", _from_urls),
        ("product-overrides/product.json", r'"downloadUrl"\s*:\s*"@@download_page@@"'),
    ]
    for rel, pat in _url_sites:
        f = os.path.join(ROOT, *rel.split("/"))
        assert os.path.isfile(f), (
            "‏[UX-02] موضعُ رابطِ تنزيلٍ زال: " + rel + " — إن كان الحذفُ مقصودًا "
            "فأزِله من `_url_sites` بسببٍ مكتوب، وإلّا فالفحصُ صار يقيس أقلَّ ممّا يدّعي.")
        assert _re.search(pat, _read(f)), (
            "‏[UX-02] رابطُ التنزيل في " + rel + " لا يُقرأ من `download_page` في urls.json "
            "— قيمةٌ مكتوبةٌ هنا تنجرف عن البقيّة يومَ يتغيّر العنوان، أو زال المخرجُ الذي نعرضه.")
    # وكلُّ مفتاحٍ يقرؤه الامتدادُ موجود: ‏`URLS.release_manifest` يصير `undefined` صامتًا، و
    # ‏`fetch(undefined)` يُخفق داخل `try` فلا يرى أحدٌ شيئًا.
    keys = set()
    for rel in ("extensions/mihrab-welcome/extension.js", "extensions/mihrab-welcome/extension.web.js"):
        keys |= set(_re.findall(r"\bURLS\.([A-Za-z_]+)", _read(os.path.join(ROOT, *rel.split("/")))))
    unknown = sorted(keys - set(_urls_mod().load()))
    assert keys and not unknown, (
        "‏[UX-02] امتدادُ الترحيب يقرأ مفاتيحَ ليست في urls.json: " + " · ".join(unknown))
    # والمصدرُ نفسُه يصل الامتدادَ: ‏`data/urls.json` يكتبه البناءُ ونسخةُ التطوير.
    for rel, needle in (("build/build.sh", 'urls.py" write-ext "$STAGE_EXT/mihrab-welcome"'),
                        ("build/dev_sync.py", "urls.ext_data()")):
        assert needle in _read(os.path.join(ROOT, *rel.split("/"))), (
            "‏[UX-02] " + rel + " لا يكتب `data/urls.json` لامتداد الترحيب — فيسقط `require` "
            "ويسقط الامتدادُ كلُّه عند التفعيل.")
