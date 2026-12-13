# -*- coding: utf-8 -*-
"""L0-9: سمةُ أيقونات محراب — الحزمةُ تعلنها وتجعلها الافتراضيّة، وكلُّ مرجعٍ في السمة له تعريفٌ ولكلّ تعريفٍ
ملفُّ SVG صالح، وتغطيتُها لا تنحسر عن حدّها [AR-06]، وكلُّ ما يشتقّه gen_icons.py يحمل رأسَه.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ تستورده نقطةُ الدخول في موضع قسمه فيبقى ترتيبُ الفحوص.
"""
import json
import os

from lint_checks.core import ROOT, _read, check


@check("سمة أيقونات محراب: JSON صالح، خرائط مجلّد/عامّ، SVG موجود، مُعرّف افتراضيّ",
       subject="extensions/mihrab-icons/mihrab-icon-theme.json",
       reads=["extensions/mihrab-icons/package.json", "extensions/mihrab-icons/icons",
              "extensions/mihrab-icons/gen_icons.py"])
def _icon_theme():
    ext = os.path.join(ROOT, "extensions", "mihrab-icons")
    if not os.path.isdir(ext):
        return  # لا إضافة أيقونات في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    contrib = pkg.get("contributes", {})
    icons = contrib.get("iconThemes", [])
    assert icons, "لا iconThemes في الحزمة"
    ids = {i.get("id") for i in icons}
    # الافتراضيّة (سمات الأيقونات تُفتَّح بالـid لا الـlabel):
    default = contrib.get("configurationDefaults", {}).get("workbench.iconTheme")
    assert default in ids, f"سمة الأيقونات الافتراضيّة «{default}» ليست من ids {ids}"
    for it in icons:
        assert it.get("id") and it.get("label") and it.get("path"), f"عقد سمة أيقونات ناقص: {it}"
        tp = os.path.join(ext, *it["path"].lstrip("./").split("/"))
        assert os.path.isfile(tp), f"ملفّ سمة الأيقونات مفقود: {it['path']}"
        td = json.load(open(tp, encoding="utf-8"))
        defs = td.get("iconDefinitions", {})
        assert defs, "لا iconDefinitions"
        # الافتراضات الأساسيّة موجودة (ملفّ + مجلّد) وإلّا فالملفّات غير المعرّفة بلا أيقونة:
        assert td.get("file") in defs, "لا أيقونة ملفّ افتراضيّة (file)"
        assert td.get("folder") in defs, "لا أيقونة مجلّد افتراضيّة (folder)"

        # **كلّ** مرجع أيقونة (base + light + highContrast، بما فيه folderExpanded) له تعريف —
        # يمنع مرجعًا مكسورًا يمرّ صامتًا (يرتدّ لأيقونة أخرى/يختفي).
        def _refs(block):
            r = set()
            for k in ("file", "folder", "folderExpanded", "rootFolder", "rootFolderExpanded"):
                if block.get(k):
                    r.add(block[k])
            for m in ("fileExtensions", "fileNames", "folderNames",
                      "folderNamesExpanded", "languageIds"):
                r.update((block.get(m) or {}).values())
            return r
        refs = _refs(td)
        for variant in ("light", "highContrast"):
            if isinstance(td.get(variant), dict):
                refs |= _refs(td[variant])
        for r in refs:
            assert r in defs, f"مرجع أيقونة «{r}» بلا تعريف في iconDefinitions ({it['path']})"
        # كلّ iconPath يشير لملفّ SVG موجود وصالح الترويسة:
        for name, d in defs.items():
            ip = d.get("iconPath")
            assert ip, f"iconDefinition «{name}» بلا iconPath"
            svg = os.path.join(ext, *ip.lstrip("./").split("/"))
            assert os.path.isfile(svg), f"أيقونة SVG مفقودة: {ip}"
            head = _read(svg).lstrip()
            assert head.startswith("<?xml") or head.startswith("<svg"), f"ليس SVG صالحًا: {ip}"

        # ── [AR-06] اتّساع التغطية: السمة **افتراضيّة**، فتغطيتها الضيّقة تجعل مستكشف محراب
        # أقلّ إفادةً من المحرّر القياسيّ (‏seti). كانت تُخرِّط نوعًا واحدًا فتصير الشجرة
        # صفًّا من صفحاتٍ متطابقة. هذا الحدّ الأدنى يمنع الارتداد إلى تلك الحال.
        MIN_EXTENSIONS = 30
        MUST_COVER = ("json", "md", "py", "svg", "log")   # عائلة واحدة على الأقلّ من كلٍّ
        fe = td.get("fileExtensions", {})
        assert len(fe) >= MIN_EXTENSIONS, (
            f"سمة الأيقونات تُخرِّط {len(fe)} امتدادًا فقط (الحدّ {MIN_EXTENSIONS}) — الشجرة "
            f"تصير صفحاتٍ متطابقة وتضيع أسرع إشارة بصريّة في المستكشف [AR-06]")
        for e in MUST_COVER:
            assert e in fe, f"امتداد «{e}» غير مخرَّط — عائلة كاملة بلا أيقونة [AR-06]"
        # تكافؤ الأرضيّتين: كلّ ما تخرّطه الداكنة تخرّطه الفاتحة (وإلّا سقطت الفاتحة للعامّ).
        lfe = (td.get("light") or {}).get("fileExtensions", {})
        if lfe:
            missing_light = set(fe) - set(lfe)
            assert not missing_light, \
                f"امتدادات مخرَّطة في الداكنة وحدها: {sorted(missing_light)[:6]} [AR-06]"

    # ── المولّد مصدر الحقيقة: الملفّات المشتقّة تحمل رأسه، ولا تُحرَّر يدويًّا.
    gen = os.path.join(ext, "gen_icons.py")
    assert os.path.isfile(gen), "‏gen_icons.py مفقود — الملفّاتُ المشتقّةُ بلا مولِّدٍ يُقاس رأسُه [AR-06]"
    BANNER = "مولَّد بـgen_icons.py"
    assert BANNER in _read(gen), "رأس المولَّد غير معرَّف في gen_icons.py [AR-06]"
    for fn in sorted(os.listdir(os.path.join(ext, "icons"))):
        if fn.startswith("file") or fn.startswith("folder"):
            continue  # أصولٌ يدويّة سابقة للمولّد (الافتراضيّان)
        assert BANNER in _read(os.path.join(ext, "icons", fn)), \
            f"‏{fn} بلا رأس المولَّد — حُرِّر يدويًّا فسيُدهَس عند أوّل توليد [AR-06]"
