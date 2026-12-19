# -*- coding: utf-8 -*-
"""فحصا بلاطة قائمة ابدأ `assets/branding/windows/VisualElementsManifest.xml`: اسمُ محراب تحتها، وأرضيّتُها،
ومسارا البلاطتين بمجلّد الإصدار؛ ومساعدُها يعضّ على كلّ عطبٍ بخطئه [L0-7].

الأوّلُ منقولٌ من نقطة الدخول كما هو [TST-04]، والثاني جزءُ اختبارها الذاتيّ الذي يختبر مساعدَ البلاطة.
يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module assets.branding.windows.VisualElementsManifest_xml`
(ثانية)، و`--where assets/branding/windows/VisualElementsManifest.xml` يسردهما.
"""
import json
import os

from lint_checks._framework import B, ROOT, _read, check


# ── بلاطةُ قائمة ابدأ [L0-7] (من نقطة الدخول)
def _tile_errors(xml_text, name_long):
    """أخطاءُ بلاطة قائمة ابدأ (‏VisualElementsManifest.xml). نصٌّ لا ملفّ، فتُختبر ذاتيًّا.
    اسمُ محراب تحت البلاطة، وأرضيّةٌ غيرُ رماديّ VSCodium (البلاطتان شفّافتان في نحو 80% منهما، فالأرضيّةُ أكثرُ ما
    يُرى)، ومسارا البلاطتين بـ‎`@@VERSIONFOLDER@@`‎ كما في المنبع (يصيّره gulpfile؛ نسخةُ VSCodium أسقطته)."""
    import re
    import xml.dom.minidom
    try:
        doc = xml.dom.minidom.parseString(xml_text.encode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"البلاطة ليست XML سليمًا: {e}"]
    els = doc.getElementsByTagName("VisualElements")
    if len(els) != 1:
        return [f"البلاطة فيها {len(els)} عنصر VisualElements والمطلوب واحد"]
    v = els[0]
    errs = []
    if v.getAttribute("ShortDisplayName") != name_long:
        errs.append(f"اسمُ البلاطة {v.getAttribute('ShortDisplayName')!r} لا {name_long!r} (‏nameLong في product-overrides)")
    bg = v.getAttribute("BackgroundColor")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", bg):
        errs.append(f"أرضيّةُ البلاطة {bg!r} ليست بصيغة ‎#RRGGBB‎")
    elif bg.upper() == "#2D2D30":
        errs.append("أرضيّةُ البلاطة رماديُّ VSCodium (‏#2D2D30) — ضع لونَ محراب (تباينُ القوس عليها يقيسه check_icons.py)")
    else:
        # ‏ForegroundText لونُ الاسم تحت البلاطة: يوافق الأرضيّة (‏≥4.5:1 للنصّ).
        def lum(h):
            def ch(c):
                c /= 255
                return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        fg = {"light": 1.0, "dark": 0.0}.get(v.getAttribute("ForegroundText"))
        if fg is not None:
            hi, lo = sorted((fg, lum(bg)), reverse=True)
            if (hi + 0.05) / (lo + 0.05) < 4.5:
                errs.append(f"ForegroundText={v.getAttribute('ForegroundText')!r} على {bg}: تباينُ الاسم "
                            f"{(hi + 0.05) / (lo + 0.05):.1f}:1 دون 4.5:1 — اسمُ محراب تحت البلاطة لا يُقرأ")
    for attr, png in (("Square150x150Logo", "code_150x150.png"), ("Square70x70Logo", "code_70x70.png")):
        want = "@@VERSIONFOLDER@@resources\\app\\resources\\win32\\" + png
        if v.getAttribute(attr) != want:
            errs.append(f"{attr} = {v.getAttribute(attr)!r} لا {want!r}")
    if v.getAttribute("ShowNameOnSquare150x150Logo") != "on":
        errs.append("ShowNameOnSquare150x150Logo ليس on: لا يظهر اسمُ محراب تحت البلاطة")
    if v.getAttribute("ForegroundText") not in ("light", "dark"):
        errs.append(f"ForegroundText = {v.getAttribute('ForegroundText')!r} لا light/dark")
    return errs


@check("بلاطةُ قائمة ابدأ (‏VisualElementsManifest.xml): اسمُ محراب، وأرضيّتُه، ومسارا البلاطتين بمجلّد الإصدار",
       subject="assets/branding/windows/VisualElementsManifest.xml", reads=["product-overrides/product.json", "assets/branding/manifest.py"])
def _branding_tile():
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        name = json.load(f)["nameLong"]
    src = next(s_ for s_, t in B.BRANDING_WIN32_TREE if t == "VisualElementsManifest.xml")
    errs = _tile_errors(_read(os.path.join(ROOT, src)), name)
    assert not errs, " · ".join(errs) + f" ({src})"


@check("مساعدُ البلاطة يعضّ على بلاطةٍ فاسدة، كلُّ عطبٍ بخطئه (اختبارٌ ذاتيّ)",
       subject="assets/branding/windows/VisualElementsManifest.xml", reads=["product-overrides/product.json", "assets/branding/manifest.py"])
def _tile_helper_selftest():
    import re
    # البلاطة: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر بخطئها.
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        name_long = json.load(f)["nameLong"]
    tile = _read(os.path.join(ROOT, next(s_ for s_, t in B.BRANDING_WIN32_TREE if t == "VisualElementsManifest.xml")))
    assert not _tile_errors(tile, name_long), "_tile_errors يرفض البلاطةَ السليمة"
    for label, bad, want in (
            ("اسمُ VSCodium", tile.replace(f'ShortDisplayName="{name_long}"', 'ShortDisplayName="VSCodium"'), "اسمُ البلاطة"),
            ("أرضيّةُ VSCodium", re.sub(r'BackgroundColor="#[0-9A-Fa-f]{6}"', 'BackgroundColor="#2D2D30"', tile),
             "رماديُّ VSCodium"),
            ("أرضيّةٌ بغير صيغة", re.sub(r'BackgroundColor="#[0-9A-Fa-f]{6}"', 'BackgroundColor="teal"', tile),
             "ليست بصيغة"),
            ("اسمٌ داكن على أرضيّةٍ داكنة", tile.replace('ForegroundText="light"', 'ForegroundText="dark"'),
             "لا يُقرأ"),
            ("بلا مجلّد الإصدار", tile.replace("@@VERSIONFOLDER@@", "", 1), "Square150x150Logo"),
            ("بلا اسم تحتها", tile.replace('ShowNameOnSquare150x150Logo="on"', 'ShowNameOnSquare150x150Logo="off"'),
             "ShowNameOnSquare150x150Logo"),
            ("XML مكسور", tile.replace("</Application>", ""), "XML"),
            ("ForegroundText مجهول", tile.replace('ForegroundText="light"', 'ForegroundText="x"'), "ForegroundText"),
            ("70×70 بلا مجلّد الإصدار", tile.replace('Square70x70Logo="@@VERSIONFOLDER@@', 'Square70x70Logo="', 1),
             "Square70x70Logo")):
        assert bad != tile, f"طفرةُ البلاطة «{label}» لم تغيّر شيئًا"
        e = _tile_errors(bad, name_long)
        assert any(want in x for x in e), f"_tile_errors لا يعضّ على «{label}» بخطئه «{want}» ({e[:1]})"
