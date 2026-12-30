# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/083-settings-row-arabic-ltr.patch` [T905]: لا تمسّ إلّا صفَّ الإعداد العربيّ في نافذةٍ من اليسار.
مِجَسُّ L2 يرى القواعدَ في الورقة المشحونة بعد بناءٍ كامل، وهذا يقيس شرطَها من الرقعة قبله.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.settings_row_arabic_ltr`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/083-settings-row-arabic-ltr.patch"
_ROW = (".settings-editor > .settings-body .settings-tree-container .setting-item-contents .setting-item-title"
        ":lang(ar):dir(ltr)")
# ما بعد الشرط، وتصريحاتُه.
_RULES = {
    "": {"direction: rtl"},
    " > .setting-item-cat-label-container": {"float: right"},
    " .setting-item-label": {"margin-right: 0", "margin-left: 7px"},
    " > .setting-indicators-container": {"font-style: normal"},
    " > .setting-indicators-container .setting-indicator": {"font-style: normal", "unicode-bidi: isolate"},
    " > .setting-indicators-container .setting-indicator.setting-item-preview": {"margin-right: 0", "margin-left: 4px"},
}


@check("الرقعة 083 لا تغيّر إلّا صفَّ الإعداد العربيّ في نافذةٍ من اليسار، ولا تحذف من المنبع شيئًا [T905]",
       subject=_REL, reads=["patches/manifest.py"])
def _settings_row_arabic_ltr():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    # بلا لغة المستند تبقى نافذةُ الوكلاء ‎lang="en"‎ (العربيّةُ مخبوزة) فلا يطابق ‎:lang(ar)‎ شيئًا، والرقعةُ مطبَّقةٌ ولا أثرَ لها.
    lang = ("patcher", "build/patch_html_lang.py", "src/vs/sessions/electron-browser/sessions.ts")
    assert lang in M.APPLY_STEPS, "لغةُ مستند نافذة الوكلاء لا تُضبَط — ‎:lang(ar)‎ في الرقعة 083 لا يطابق شيئًا"
    patch = _read(os.path.join(ROOT, _REL))
    assert patch.count("diff --git ") == 1 and "/settingsEditor2.css" in patch, f"{_REL} تمسّ غيرَ settingsEditor2.css"
    body = patch[re.search(r"^@@", patch, re.M).start():].splitlines()
    assert not [l for l in body if l.startswith("-")], f"{_REL} تحذف من المنبع ما لا يلزم"
    css = re.sub(r"/\*.*?\*/", "", "\n".join(l[1:] for l in body if l.startswith("+")), flags=re.S)
    rules = {sel.strip(): {d.strip() for d in decl.split(";") if d.strip()} for sel, decl in re.findall(r"([^{}]+)\{([^{}]*)\}", css)}
    loose = [s for s in rules if not s.startswith(_ROW) or "," in s]
    assert not loose, f"قاعدةٌ بلا الشرط ‎:lang(ar):dir(ltr)‎ تغيّر الواجهةَ الإنجليزيّة أو اليمينيّة: {loose[:1]}"
    got = {s[len(_ROW):]: d for s, d in rules.items()}
    assert got == _RULES, f"قواعدُ الرقعة غيرُ المنتظَرة: {got}"
