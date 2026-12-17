# -*- coding: utf-8 -*-
"""L0-5: كلُّ صفحةٍ في توثيق الموقع تقول مصطلحَ المسرد لا بديلَه الممنوع، إلّا نصَّ الشاشة مقتبَسًا بحرفه.

نُقل من lint_checks/langpack.py [TST-04]: شرطٌ على كلّ صفحةٍ يطابقها النمط لا على ملفٍّ واحد، فهو قاعدة.
يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import glob
import json
import os
import re

from lint_checks._framework import ROOT, check

PATTERN = "site/content/*.md"


@check("موقع التوثيق: مصطلحاتُ الترجمة من المسرد (لا انفصال عن الواجهة)",
       pattern=PATTERN,
       reads=["site/data/glossary.json", "extensions/language-pack-ar/translations/main.i18n.json", "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"])
def _docs_glossary_respected():
    """
    الشرطُ الذي يُفشِل مشروعَ التعريب إن أُغفِل: توثيقٌ يقول «لوحة الأوامر» وواجهةٌ
    تقول «لوحة الأوامر السريعة» **أسوأُ من توثيقٍ إنجليزيّ** — لأنّه يُشكِّك المستخدمَ
    في فهمه هو. فالمسردُ مصدرُ حقيقةٍ واحد، وهذا الفحصُ يمسك البدائلَ الممنوعة.
    """
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    pages = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(pages) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت صفحاتُ الموقع؟ حدِّث PATTERN في هذا الملفّ، "
                            "وإلّا عمِيَ الفحص")
    assert os.path.isfile(gpath), ("site/data/glossary.json: المسرَدُ مفقود — مصدرُ المصطلحات، وبلا مسردٍ لا يُقاس شيء؛ "
                                  "أعِده (git checkout)")
    terms = json.load(open(gpath, encoding="utf-8"))["terms"]

    # ── ما يُقتبَس بحرف الشاشة بين «» يُعفى ──
    # المسردُ فصيحٌ والشاشةُ (حزمةُ اللغة المورَّدة) تقول غيرَه في مواضع؛ فحين يذكر
    # التوثيقُ **زرًّا أو لسانًا** بحرفه («وحدة تحكم التصحيح») يجب أن يقول ما يراه
    # القارئُ لا ما يفضّله المسرد — وإلّا لم يجد الزرّ. الإعفاءُ مشروطٌ بأنّ المقتبَسَ
    # قيمةٌ **حرفيّةٌ** في الحزمة أو الملحقين (ما تعرضه الشاشةُ فعلًا) — فلا يُعفى
    # لفظٌ ممنوعٌ لمجرّد أنّه بين قوسين. النثرُ خارج «» يبقى للمسرد (قرار (ج) عند
    # الكاتب التقنيّ).
    screen = set()
    def _walk(o):
        if isinstance(o, dict):
            for v in o.values():
                _walk(v)
        elif isinstance(o, list):
            for v in o:
                _walk(v)
        elif isinstance(o, str):
            screen.add(o.strip())
    for _sp in ("extensions/language-pack-ar/translations/main.i18n.json",
                "build/mihrab_ar_supplement.json", "build/mihrab_ext_nls_ar.json"):
        _spp = os.path.join(ROOT, *_sp.split("/"))
        assert os.path.isfile(_spp), (f"{_sp}: ملفُّ ترجمةٍ مفقود — المسرَدُ يُقاس على نصوص الشاشة فيه؛ أعِده (git checkout)، "
                                      "أو حدِّث قائمةَ الملفّات في هذا الفحص إن نُقل")
        try:
            _walk(json.load(open(_spp, encoding="utf-8")))
        except ValueError as e:
            raise AssertionError(f"{_sp}: ملفُّ ترجمةٍ ليس JSON صالحًا — {e}")

    bad = []
    for path in pages:
        fn = os.path.relpath(path, ROOT).replace(os.sep, "/")
        text = open(path, encoding="utf-8").read()
        text = re.sub(r"«([^»\n]{1,80})»",
                      lambda m: "«…»" if m.group(1).strip() in screen else m.group(0), text)
        for t in terms:
            for wrong in t.get("forbidden", []):
                if wrong in text:
                    bad.append(f"{fn}: «{wrong}» ⇐ المعتمد «{t['ar']}» (أو اقتبس نصَّ الشاشة بحرفه بين «»)")
    assert not bad, "مصطلحاتٌ خارج المسرد:\n    " + "\n    ".join(bad)
