# -*- coding: utf-8 -*-
"""L0-بطاقة: أزرارُ النافذة المرسومة بإطارٍ منقَّطٍ عند المرور في التباين العالي وحده — رقعةُ النواة 037 [HC-01].

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد. وفحوصُ مرقِّعات القسم 3 على
لقطة L1 (بطاقةُ شريط الأنشطة، وشريطا العنوان والحالة، وأزرارُ النافذة وأسماؤها، ومتغيّراتُ القوائم) انتقلت إلى
مراياها تحت build/ (‏patch_activitybar_card.py وpatch_titlebar_card.py وpatch_glass_window_controls.py
وpatch_menu_tokens.py) ومساعدِها `_patchers.py`، وقواعدُ الزجاج لحبّتَي الشريطين والأنشطة والصفوف ولوحة الأوامر
والإشعارات إلى patches/mihrab_glass_css.py. وهذا الفحصُ ينتقل إلى lint_checks/patches/core/ بعد إعادة تسمية
الإطار core.py، كي لا يلتبس lint_checks.core بـlint_checks.patches.core.
"""
import json
import os
import re

from lint_checks._css import _css_rules_any_depth, _glass_body, _strip_css_comments
from lint_checks.core import M, ROOT, _read, check


@check("أزرارُ النافذة المرسومة بإطارٍ منقَّطٍ عند المرور في التباين العالي وحده [HC-01]",
       subject="patches/core/037-window-controls-hover-outline.patch", reads=["patches/manifest.py", "extensions/mihrab-themes/package.json", "extensions/mihrab-themes/themes", "patches/mihrab-glass.css", "patches/mihrab-rtl.css", "patches/mihrab-identity.css"])
def _window_controls_hc_outline():
    """مرورُ المنبع على أزرار النافذة خلفيّةٌ ‎10%‎ (بيضاءُ، وسوداءُ في الفاتحة) لا تكاد تُرى في التباين العالي، وكلُّ شريط
    أدواتٍ غيرُها يُرسَم بإطارٍ منقَّط. فرقعةُ ‎037‎ تضيف الإطارَ نفسَه بلون ‏`toolbar.hoverOutline`: غيرُ معرَّفٍ في السمات العاديّة
    (عقدُ L1) فيبطل التصريحُ وقتَ الحساب ولا إطار، ولونُ حدّ التباين في العالية. يُقاس هنا:
    - الرقعةُ في الخطّة، ملفٌّ واحدٌ وكتلةٌ واحدة (كتلةٌ ثانيةٌ تلغي الإطارَ في قاعدةٍ أخرى كانت تمرّ — مراجعتا الشيفرة
      والاختبارات)، تضيف الإطارَ بذلك اللون إلى قاعدة المرور على أزرار النافذة وحدها ولا تحذف شيئًا؛
    - سمتا محراب العاديّتان لا تعطيان ‏`toolbar.hoverOutline` لونًا — وإلّا رُسم الإطارُ فوق حبّة الزجاج؛
    - سمتا التباين العالي (من ‏`uiTheme` في حزمة السمات): أوّلُ لونٍ معرَّفٍ في سلسلة الإطار (‏`toolbar.hoverOutline` ثمّ
      ‏`contrastActiveBorder` ثمّ ‏`focusBorder` كما يرث المنبع) غيرُ شفّاف — لونٌ شفّافٌ يخفي الإطارَ ولا يمسّه فحصٌ آخر؛
    - ولا قاعدةَ في أوراقنا الثلاث تمسّ ‏`outline` الأزرار (تُحمَّل بعد المنبع فتغلبه)."""
    rel = "patches/core/037-window-controls-hover-outline.patch"
    assert ("diff", rel, None) in M.APPLY_STEPS, f"{rel} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    patch = _read(os.path.join(ROOT, rel))
    assert patch.count("diff --git ") == 1 and len(re.findall(r"^@@ ", patch, re.M)) == 1, (
        f"{rel} ليست ملفًّا واحدًا بكتلةٍ واحدة — ما زاد عليها لا يقيسه هذا الفحص")
    body = patch[re.search(r"^@@[^\n]*\n", patch, re.M).end():]
    lines = body.splitlines()
    added = [l[1:].strip() for l in lines if l.startswith("+")]
    assert added == ["outline: 1px dashed var(--vscode-toolbar-hoverOutline);", "outline-offset: -1px;"], (
        f"{rel} لا تضيف الإطارَ المنقَّط بلون toolbar.hoverOutline وحده: {added}")
    assert not [l for l in lines if l.startswith("-")], f"{rel} تحذف من المنبع ما لا يلزم"
    first = next(i for i, l in enumerate(lines) if l.startswith("+"))
    sel = [l[1:].strip() for l in lines[:first] if l[1:].strip().endswith("{")]
    assert sel and sel[-1] == ".monaco-workbench .part.titlebar .window-controls-container > .window-icon:hover {", (
        f"{rel}: الإطارُ في قاعدة «{sel[-1] if sel else None}» لا قاعدةِ المرور على أزرار النافذة")
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    for fn in M.GLASS_THEME_FILES:
        td = json.load(open(os.path.join(ext, "themes", fn), encoding="utf-8"))
        assert "toolbar.hoverOutline" not in td.get("colors", {}), (
            f"{fn} تعطي toolbar.hoverOutline لونًا — يُرسَم إطارٌ منقَّطٌ فوق حبّة أزرار النافذة الزجاجيّة")
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    hc = [t["path"] for t in pkg["contributes"]["themes"] if t.get("uiTheme") in ("hc-black", "hc-light")]
    assert hc, "لا سمةَ تباينٍ عالٍ في حزمة سمات محراب"
    def clear(v):  # شفّافٌ: ‏transparent، أو ‏#rgba/#rrggbbaa بألفا صفر
        v = v.strip().lower()
        return v == "transparent" or (re.fullmatch(r"#[0-9a-f]{4}", v) and v[4] == "0") or (re.fullmatch(r"#[0-9a-f]{8}", v) and v[7:] == "00")
    for p in hc:
        c = json.load(open(os.path.join(ext, p), encoding="utf-8")).get("colors", {})
        key = next((k for k in ("toolbar.hoverOutline", "contrastActiveBorder", "focusBorder") if c.get(k)), None)
        assert key and not clear(c[key]), (
            f"{p}: لونُ إطار المرور ({key}={c.get(key) if key else None}) غائبٌ أو شفّاف — لا يُرى الإطارُ في التباين العالي")
    sheets = {M.GLASS_CSS: _glass_body(), M.CSS_PATCH: _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH))),
              M.IDENTITY_CSS: _strip_css_comments(_read(os.path.join(ROOT, M.IDENTITY_CSS)))}
    touch = [(n, sel[-60:]) for n, body in sheets.items() for sel, d in _css_rules_any_depth(body)
             if "window-icon" in sel and re.search(r"(^|;)\s*outline", d)]
    assert not touch, f"قاعدةٌ في أوراقنا تمسّ إطارَ أزرار النافذة (تُحمَّل بعد المنبع فتغلبه): {touch[:1]}"
