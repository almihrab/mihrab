# -*- coding: utf-8 -*-
"""L0-اتّجاه: أيقوناتُ حقلَي بحث الإضافات والإعدادات، وسهمُ قوائم الإعدادات، في آخرها لا فوق نصّها [RTL-6]."""
import os
import re

from lint_checks._css import _css_decls, _css_rules_in_context, _split_selector_list, _strip_css_comments
from lint_checks.core import M, ROOT, _read, check

_RTL = 'html[dir="rtl"] .monaco-workbench '
_SETTINGS = _RTL + ".settings-editor > .settings-header > .search-container > .search-container-widgets"
# الجهةُ والهوامشُ معكوسُ ما في المنبع بقيمه: ‏`right: 0` و‏`margin-right: 1px` و‏`3px` و‏`right: 4px`.
_WANT = {
    _RTL + ".extensions-viewlet > .header > .extensions-search-container > .extensions-search-actions-container":
        {"right": "auto", "left": "0"},
    _SETTINGS: {"right": "auto", "left": "0", "margin-right": "0", "margin-left": "1px"},
    _SETTINGS + " > .settings-count-widget": {"margin-right": "0", "margin-left": "3px"},
    _RTL + ".settings-editor > .settings-body .select-container::after": {"right": "auto", "left": "4px"},
}
# الأيقوناتُ والسهمُ، وما يحويها وحقولُها: قلبُ اتّجاه الحقل يعيدها فوق أوّله ولو بقيت قيمُها. بالعنصر الذي تقع عليه
# القاعدةُ (آخرِ المحدِّد): ما بداخل الحقل، كعزل الكلمات في القسم 4، لا ينقل الأيقونات.
_TOUCHED = re.compile(r"\.(?:extensions-search-actions-container|search-container-widgets|settings-count-widget|select-container|monaco-select-box"
                      r"|suggest-input-container|extensions-search-container|search-container)(?![\w-])")
_SIDE = re.compile(r"(?:left|right|order|direction|unicode-bidi|flex-direction|transform|text-align|all)$|inset(?:$|-inline)"
                   r"|(?:margin|padding)(?:$|-left|-right|-inline)")
# القاعدةُ تصحّ ما دام المنبعُ يثبّت هذه يمينًا ويضيّق الحقلَ بقدرها. لكلِّ حقيقةٍ عقدُها: (الملفّ، جزءٌ من مرساته).
_UPSTREAM = [
    ("media/extensionsViewlet.css", ".extensions-search-actions-container {"),
    ("extensionsViewlet.ts", "this.searchBox?.layout("),
    ("media/settingsEditor2.css", ".search-container-widgets {"),
    ("media/settingsEditor2.css", ".settings-count-widget {"),
    ("settingsEditor2.ts", "this.controlsElement.clientWidth"),
    ("media/settingsEditor2.css", "padding: 2px 6px;"),
    ("browser/media/style.css", "right: 4px;")]


def _field_errors(css):
    rules = [(part, dict(_css_decls(d)), ctx) for sel, d, ctx in _css_rules_in_context(_strip_css_comments(css))
             for part in _split_selector_list(" ".join(sel.split()))]
    errs = []
    for sel, want in _WANT.items():
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        if got != [want]:
            errs.append(f"«{sel}» = {got} لا [{want}]")
    for s, d, _ctx in rules:
        side = sorted(k for k in d if _SIDE.match(k))
        if _TOUCHED.search(re.split(r"[\s>+~]+", s)[-1]) and s not in _WANT and side:
            errs.append(f"قاعدةٌ أخرى تمسّ الجهةَ ({', '.join(side)}): «{s}»")
    return errs


@check("أيقوناتُ بحث الإضافات والإعدادات وعدّادُه وسهمُ قوائم الإعدادات في آخر الحقل، ولا قاعدةَ أخرى تعيدها فوق النصّ [RTL-6]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _field_icons_at_end():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _field_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسمان 51 و52 [RTL-6]: " + " · ".join(errs)
    for what, rule in (("قاعدةً أعمَّ تعيد السهمَ فوق القيمة", ".settings-editor .select-container::after { right: 4px; }"),
                       ("حقلًا فُرض عليه اتّجاهُ اليسار", ".suggest-input-container { direction: ltr; }")):
        assert _field_errors(css + "\n" + _RTL + rule + "\n"), f"الفحصُ لا يرى {what} [RTL-6]"
    assert not _field_errors(css + "\n" + _RTL + ".settings-editor .select-container { border: 0; padding-bottom: 1px; }\n"), (
        "الفحصُ يرفض قاعدةً لا تمسّ الجهة [RTL-6]")
    pinned = [(rel, needle) for rel, needle, why in M.UPSTREAM_CONTRACTS if "[RTL-6]" in why]
    missing = [f"{f} «{part}»" for f, part in _UPSTREAM if not any(rel.endswith("/" + f) and part in n for rel, n in pinned)]
    assert not missing, (f"لا عقدَ [RTL-6] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — يغيّره المنبعُ والقاعدةُ باقيةٌ بلا معنى؛ "
                         "إن تغيّر المنبعُ فراجِع القسمين 51 و52 ثمّ أعِد تثبيته")
