# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/044-generated-focus-outline.patch` [THM-01j]: إطارُ التركيز بلون السمة في قاعدتين أضافتهما
رقعةُ VSCodium ‏`00-ui-custom-font`. اسمُ الوحدة اسمُ الميزة لا رقمُها (انظر `__init__.py`).

تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.generated_focus_outline` (ثانية)،
و`--where patches/core/044-generated-focus-outline.patch` يسرده.
"""
import json
import os
import re

from lint_checks._contrast import _contrast
from lint_checks._css import _css_rules_any_depth, _glass_body, _strip_css_comments
from lint_checks._framework import M, ROOT, _read, check

_FIND = ".monaco-workbench .part .monaco-editor .find-widget .monaco-inputbox.synthetic-focus {"
_LIST = (".monaco-workbench .part.sidebar .monaco-list:not(.element-focused):not(:active):focus:before, "
         ".monaco-workbench .part.auxiliarybar .monaco-list:not(.element-focused):not(:active):focus:before {")
_W = "calc(var(--vscode-workbench-sidebar-font-size) * 0.076923)"


@check("إطارُ التركيز بلون السمة حول حقل البحث والقائمة الفارغة، لا بلون المتصفّح [THM-01j]",
       subject="patches/core/044-generated-focus-outline.patch", reads=["patches/manifest.py", "extensions/mihrab-themes/package.json", "extensions/mihrab-themes/themes", "patches/mihrab-glass.css", "patches/mihrab-rtl.css", "patches/mihrab-identity.css"])
def _generated_focus_outline():
    """مولّدُ أحجام الخطّ في VSCodium ينسخ ‏`outline` ويترك ‏`outline-color` بعده، فصار إطارُ حقل البحث برتقاليَّ المتصفّح. يُقاس هنا:
    - الرقعةُ في الخطّة، وتبديلاتُها اثنان لا غير: القاعدةُ والسطرُ المحذوفُ والسطرُ المضافُ بحرفه (الأصلُ عقدٌ في L1)؛
    - ‏`focusBorder` في سمات محراب الأربع معرَّفٌ غيرُ شفّاف، وتباينُه مع الحقل 3 فأكثر — وإلّا صحّت الرقعةُ ولم يُرَ الإطار؛
    - ولا قاعدةَ في أوراقنا الثلاث تمسّ إطارَ الحقلين أو القائمة (تُحمَّل بعد المنبع فتغلبه)، ولو بلا ‏`synthetic-focus` في محدِّدها."""
    rel = "patches/core/044-generated-focus-outline.patch"
    assert ("diff", rel, None) in M.APPLY_STEPS, f"{rel} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    swaps, sel = [], None
    for l in _read(os.path.join(ROOT, rel)).splitlines():
        if l.startswith(("diff ", "index ", "--- ", "+++ ")):
            sel = None
        elif l[1:].rstrip().endswith("{"):
            sel = l[1:].strip()
        elif l[:1] in "+-" and l:
            swaps.append((l[0], sel, l[1:].strip()))
    want = [("-", _FIND, "outline: 1px solid -webkit-focus-ring-color;"), ("+", _FIND, "outline: 1px solid var(--vscode-focusBorder);"),
            ("-", _LIST, f"outline: {_W} solid;"), ("+", _LIST, f"outline: {_W} solid var(--vscode-focusBorder);")]
    assert swaps == want, f"{rel} ليست التبديلين المنتظرين بلون focusBorder: {[s for s in swaps if s not in want] or 'سطرٌ ناقصٌ أو بترتيبٍ آخر'}"
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    themes = [t["path"] for t in json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))["contributes"]["themes"]]
    assert len(themes) >= 4, f"سماتُ محراب أقلُّ من أربع: {themes}"
    for p in themes:
        c = json.load(open(os.path.join(ext, p), encoding="utf-8")).get("colors", {})
        fb, field = c.get("focusBorder", ""), c.get("input.background", "")
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", fb) and re.fullmatch(r"#[0-9A-Fa-f]{6}", field), (
            f"{p}: ‏focusBorder «{fb}» أو ‏input.background «{field}» غائبٌ أو شفّاف — لا يُقاس إطارُ الحقل")
        assert _contrast(fb, field) >= 3, f"{p}: إطارُ التركيز {fb} على الحقل {field} تباينُه {_contrast(fb, field):.2f} < 3"
    sheets = {M.GLASS_CSS: _glass_body(), M.CSS_PATCH: _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH))),
              M.IDENTITY_CSS: _strip_css_comments(_read(os.path.join(ROOT, M.IDENTITY_CSS)))}
    touch = [(n, s[-70:]) for n, body in sheets.items() for s, d in _css_rules_any_depth(body)
             if re.search(r"synthetic-focus|find-widget[^,]*monaco-inputbox|monaco-list(?![\w-])[^,]*:focus", s)
             and re.search(r"(^|;)\s*outline", d)]
    assert not touch, f"قاعدةٌ في أوراقنا تمسّ إطارَ التركيز (تُحمَّل بعد المنبع فتغلبه): {touch[:1]}"
