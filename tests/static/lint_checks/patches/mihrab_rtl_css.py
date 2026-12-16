# -*- coding: utf-8 -*-
"""L0-اتّجاه: أيقوناتُ حقلَي بحث الإضافات والإعدادات، وسهمُ قوائم الإعدادات، في آخرها لا فوق نصّها [RTL-6]."""
import os
import re

from lint_checks._css import _css_decls, _css_rules_in_context, _split_selector_list, _strip_css_comments
from lint_checks.core import M, ROOT, _read, check

_RTL = '.monaco-workbench[dir="rtl"] '
_SETTINGS = _RTL + ".settings-editor > .settings-header > .search-container > .search-container-widgets"
# الجهةُ والهوامشُ معكوسُ ما في المنبع بقيمه: ‏`right: 0` و‏`margin-right: 1px` و‏`3px` و‏`right: 4px`.
_WANT = {
    _RTL + ".extensions-viewlet > .header > .extensions-search-container > .extensions-search-actions-container":
        {"right": "auto", "left": "0"},
    _SETTINGS: {"right": "auto", "left": "0", "margin-right": "0", "margin-left": "1px"},
    _SETTINGS + " > .settings-count-widget": {"margin-right": "0", "margin-left": "3px"},
    _RTL + ".settings-editor > .settings-body .select-container::after": {"right": "auto", "left": "4px"},
}
_TOUCHED = re.compile(r"extensions-search-actions-container|search-container-widgets|settings-count-widget|select-container")
_SIDE = re.compile(r"left$|right$|inset|margin|padding|direction|order$|transform")
# القاعدةُ تصحّ ما دام المنبعُ يثبّت الأيقونات يمينًا ويضيّق الحقلَ بقدرها. فإن غيّرهما فهي تُراجَع، لا تبقى بلا معنى.
_UPSTREAM = [
    "extensions/browser/media/extensionsViewlet.css", "extensions/browser/extensionsViewlet.ts",
    "preferences/browser/media/settingsEditor2.css", "preferences/browser/settingsEditor2.ts"]


def _field_errors(css):
    rules = [(part, dict(_css_decls(d)), ctx) for sel, d, ctx in _css_rules_in_context(_strip_css_comments(css))
             for part in _split_selector_list(" ".join(sel.split()))]
    errs = []
    for sel, want in _WANT.items():
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        if got != [want]:
            errs.append(f"«{sel}» = {got} لا [{want}]")
    for s, d, _ctx in rules:
        side = sorted(k for k in d if _SIDE.search(k))
        if _TOUCHED.search(s) and s not in _WANT and side:
            errs.append(f"قاعدةٌ أخرى تمسّ الجهةَ ({', '.join(side)}): «{s}»")
    return errs


@check("أيقوناتُ بحث الإضافات والإعدادات وعدّادُه وسهمُ قوائم الإعدادات في آخر الحقل، ولا قاعدةَ أخرى تعيدها فوق النصّ [RTL-6]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _field_icons_at_end():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _field_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسمان 51 و52 [RTL-6]: " + " · ".join(errs)
    late = css + "\n" + _RTL + ".settings-editor .select-container::after { right: 4px; }\n"
    assert _field_errors(late), "الفحصُ لا يرى قاعدةً أعمَّ تعيد السهمَ فوق القيمة [RTL-6]"
    pinned = {rel for rel, _n, why in M.UPSTREAM_CONTRACTS if "[RTL-6]" in why}
    missing = [f for f in _UPSTREAM + ["style.css"] if not any(rel.endswith("/" + f) for rel in pinned)]
    assert not missing, f"لا عقدَ [RTL-6] في UPSTREAM_CONTRACTS على {', '.join(missing)} — يغيّره المنبعُ والقاعدةُ باقيةٌ بلا معنى"
