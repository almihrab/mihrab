# -*- coding: utf-8 -*-
"""[RTL-9] إطارُ خانة الاختيار يُرى في سمات محراب الأربع: على الحوار وعلى خلفيّة الخانة نفسها.

الخانةُ («تذكّر قراري» في سؤال الثقة، وخاناتُ الإعدادات) لا يرسم حدَّها إلّا ‏`checkbox.border`، وافتراضُه في المنبع
إطارُ القائمة المنسدلة، وافتراضُ هذا في السمة الداكنة خلفيّةُ القائمة. وسمةُ محراب الداكنة تجعل خلفيّةَ القائمة
لونَ الحوار، فغابت الخانةُ عن صورة رحلة فتح الحديث. فالحارسُ يتبع سلسلةَ الافتراض كما في المنبع (عقودٌ في L1)،
ويقيس اللونَ الفعليَّ على خلفيّة الحوار (‏editorWidget.background) وعلى خلفيّة الخانة (‏checkbox.background ⇐ القائمة).
"""
import json
import os

from lint_checks._contrast import _contrast
from lint_checks._framework import ROOT, check

EXT = "extensions/mihrab-themes"
NON_TEXT = 3.0  # ‏WCAG 1.4.11: حدُّ عنصر تحكّم
# افتراضاتُ المنبع (‏inputColors.ts، ‏editorColors.ts، ‏baseColors.ts) بنوع السمة: لونٌ أو مفتاحٌ آخر يُتبَع.
DEFAULTS = {
    "checkbox.border": dict.fromkeys(("dark", "light", "hcDark", "hcLight"), "dropdown.border"),
    "dropdown.border": {"dark": "dropdown.background", "light": "#CECECE", "hcDark": "contrastBorder", "hcLight": "contrastBorder"},
    "checkbox.background": dict.fromkeys(("dark", "light", "hcDark", "hcLight"), "dropdown.background"),
    "dropdown.background": {"dark": "#3C3C3C", "light": "#FFFFFF", "hcDark": "#000000", "hcLight": "#FFFFFF"},
    "editorWidget.background": {"dark": "#252526", "light": "#F3F3F3", "hcDark": "#0C141F", "hcLight": "#FFFFFF"},
    "contrastBorder": {"hcDark": "#6FC3DF", "hcLight": "#0F4A85"},
}


def _kind(ui):
    return {"vs-dark": "dark", "vs": "light", "hc-black": "hcDark", "hc-light": "hcLight"}[ui]


def _resolve(colors, key, kind, seen=()):
    if key in colors:
        return colors[key][:7]
    nxt = DEFAULTS.get(key, {}).get(kind)
    assert nxt and key not in seen, f"لا لونَ ولا افتراضَ معروفًا لـ{key} في سمة {kind}"
    return nxt if nxt.startswith("#") else _resolve(colors, nxt, kind, seen + (key,))


def _weak(colors, kind):
    """ما يقلّ تباينُه عن ‎3:1‎: [(الخلفيّة، التباين)]."""
    border = _resolve(colors, "checkbox.border", kind)
    out = []
    for ground in ("editorWidget.background", "checkbox.background"):
        c = round(_contrast(border, _resolve(colors, ground, kind)), 2)
        if c < NON_TEXT:
            out.append((ground, c))
    return out


@check("سماتُ محراب: إطارُ خانة الاختيار يُرى على الحوار وعلى خلفيّتها [RTL-9]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json"])
def _checkbox_border_visible():
    ext = os.path.join(ROOT, *EXT.split("/"))
    themes = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))["contributes"]["themes"]
    assert len(themes) == 4, f"{EXT}/package.json يعلن {len(themes)} سمات لا أربعًا — حدِّث الحارس"
    errs = []
    for t in themes:
        colors = json.load(open(os.path.join(ext, *t["path"].lstrip("./").split("/")), encoding="utf-8"))["colors"]
        kind = _kind(t["uiTheme"])
        errs += [f"{t['path']}: إطارُ الخانة على {g} {c}:1" for g, c in _weak(colors, kind)]
        # شاهد: بلا مفتاح السمة يرجع الافتراضُ، وفي الداكنة هو لونُ الحوار نفسه — الحارسُ يراه.
        if kind == "dark":
            bare = {k: v for k, v in colors.items() if k != "checkbox.border"}
            assert _weak(bare, kind), f"{t['path']}: الحارسُ لا يرى غيابَ الخانة بلا ‏checkbox.border"
    assert not errs, " · ".join(errs) + f" — الحدُّ {NON_TEXT}:1؛ عيِّن checkbox.border في gen_themes.py"
