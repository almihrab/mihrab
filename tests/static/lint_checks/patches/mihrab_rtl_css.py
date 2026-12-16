# -*- coding: utf-8 -*-
"""L0-اتّجاه: أيقوناتُ حقلَي بحث الإضافات والإعدادات، وسهمُ قوائم الإعدادات، في آخرها لا فوق نصّها [RTL-6]؛ وقيمُ قوائم
الإعدادات والشيفرةُ في أوصافها باتّجاه محتواها [RTL-7]."""
import json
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
_TOUCHED = re.compile(r"\.(?:extensions-search-actions-container|search-container-widgets|settings-count-widget|extensions-search-container)(?![\w-])")
# وهذه أصنافٌ يستعملها المنبعُ في أسطحٍ أخرى: تُعَدّ أيًّا كان سلفُها، إلّا أن يحصرها المحدِّدُ في سطحٍ مسمًّى في _ELSEWHERE.
_SHARED = re.compile(r"\.(?:select-container|monaco-select-box|suggest-input-container|search-container)(?![\w-])")
_ELSEWHERE = re.compile(r"\.(?:chat-debug|keybindings)-[\w-]+")
# وأسلافُ الحقول: لا يعيد الأيقوناتِ منها إلّا قلبُ الاتّجاه.
_ANCESTOR = re.compile(r"\.(?:settings-editor|settings-header|settings-body|extensions-viewlet)(?![\w-])")
_HEADER = re.compile(r"\.extensions-viewlet[\s>]+\.header$")
_SIDE = re.compile(r"(?:position|left|right|order|direction|unicode-bidi|flex-direction|transform|text-align|all)$|inset(?:$|-inline)"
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


def _unpinned(tag, parts):
    pinned = [(rel, needle) for rel, needle, why in M.UPSTREAM_CONTRACTS if tag in why]
    return [f"{f} «{part}»" for f, part in parts if not any(rel.endswith("/" + f) and part in n for rel, n in pinned)]


def _rules(css):
    return [(part, dict(_css_decls(d)), ctx) for sel, d, ctx in _css_rules_in_context(_strip_css_comments(css))
            for part in _split_selector_list(" ".join(sel.split()))]


def _moves_field(sel, decls):
    """خصائصُ القاعدة التي تنقل أيقوناتِ الحقلين أو السهمَ، إن وقعت على واحدٍ منها أو على حقله أو سلفه."""
    # ما في ‎:has()‎ شرطٌ، وما في ‎:not()‎ استثناء: لا العنصرُ الذي تقع عليه القاعدة ولا سطحُه.
    sel = re.sub(r":(?:has|not)\([^()]*(?:\([^()]*\)[^()]*)*\)", "", sel)
    last = re.split(r"[\s>+~]+", sel)[-1]
    if _TOUCHED.search(last) or (_SHARED.search(last) and not _ELSEWHERE.search(sel)):
        return sorted(k for k in decls if _SIDE.match(k))
    return sorted(k for k in decls if k in ("direction", "all")) if _ANCESTOR.search(last) or _HEADER.search(sel) else []


def _field_errors(css):
    rules = _rules(css)
    errs = []
    for sel, want in _WANT.items():
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        if got != [want]:
            errs.append(f"«{sel}» = {got} لا [{want}]")
    for s, d, ctx in rules:
        side = _moves_field(s, d) if s not in _WANT or ctx else []
        if side:
            errs.append(f"قاعدةٌ أخرى تمسّ الجهةَ ({', '.join(side)}): «{s}» (إن كانت لسطحٍ آخر فسمِّه في _ELSEWHERE)")
    return errs


@check("أيقوناتُ بحث الإضافات والإعدادات وعدّادُه وسهمُ قوائم الإعدادات في آخر الحقل، ولا قاعدةَ أخرى تعيدها فوق النصّ [RTL-6]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _field_icons_at_end():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _field_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسمان 51 و52 [RTL-6]: " + " · ".join(errs)
    for what, rule in (("قاعدةً أعمَّ تعيد السهمَ فوق القيمة", ".settings-editor .select-container::after { right: 4px; }"),
                       ("حقلًا فُرض عليه اتّجاهُ اليسار", ".suggest-input-container { direction: ltr; }"),
                       ("رأسَ الإعدادات وقد قُلب اتّجاهُه", ".settings-editor > .settings-header { direction: ltr; }"),
                       ("رأسَ الإضافات وقد قُلب اتّجاهُه", ".extensions-viewlet > .header { direction: ltr; }"),
                       ("قاعدةً بشرط ‎:has()‎", ".settings-editor .select-container:has(> .monaco-select-box) { direction: ltr; }"),
                       ("رأسَ الإضافات بمحدِّدٍ منحدر", ".extensions-viewlet .header { direction: ltr; }"),
                       ("السهمَ تحت صنف سمة", ".part.editor .select-container::after { right: 4px; }"),
                       ("السهمَ باستثناء قائمةٍ أخرى", ".select-container:not(.chat-debug-wirelog-select)::after { right: 4px; }"),
                       ("حقلَ الإضافات من الشريط الجانبيّ", ".part.sidebar .suggest-input-container { direction: ltr; }"),
                       ("حاويةً لم تعد مثبَّتة", ".extensions-search-actions-container { position: static; }")):
        assert _field_errors(css + "\n" + _RTL + rule + "\n"), f"الفحصُ لا يرى {what} [RTL-6]"
    again = list(_WANT)[-1]
    assert _field_errors(f"{css}\n@media (forced-colors: active) {{ {again} {{ right: 4px; left: auto; }} }}\n"), (
        "الفحصُ لا يرى المحدِّدَ نفسَه معادًا داخل @media [RTL-6]")
    for what, rule in (("لا تمسّ الجهة", ".settings-editor .select-container { border: 0; padding-bottom: 1px; }"),
                       ("على قوائم سجلّ المحادثة (م-٥٩)", ".chat-debug-wirelog-select.select-container::after { left: 4px; }"),
                       ("على بحث الاختصارات", ".keybindings-header > .search-container { padding-left: 4px; }"),
                       ("على حشوة جسم الإعدادات", ".settings-editor > .settings-body { padding-left: 4px; }")):
        assert not _field_errors(css + "\n" + _RTL + rule + "\n"), f"الفحصُ يرفض قاعدةً {what} [RTL-6]"
    missing = _unpinned("[RTL-6]", _UPSTREAM)
    assert not missing, (f"لا عقدَ [RTL-6] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — يغيّره المنبعُ والقاعدةُ باقيةٌ بلا معنى؛ "
                         "إن تغيّر المنبعُ فراجِع القسمين 51 و52 ثمّ أعِد تثبيته")


# قيمُ قوائم الإعدادات والشيفرةُ في وصفها [RTL-7]، القسم 53.
_LIST = _RTL + ".settings-editor .setting-item-list ."
_CONTENT = {
    **{_LIST + c: {"unicode-bidi": "plaintext", "text-align": "right"}
       for c in ("setting-list-value", "setting-list-sibling", "setting-list-object-key",
                 "setting-list-object-row:not(.setting-item-bool) > .setting-list-object-value")},
    _RTL + ".settings-editor .setting-item-markdown code": {"unicode-bidi": "plaintext"},
    _RTL + ".select-box-description-markdown code": {"unicode-bidi": "plaintext"},
}
# ما تقع عليه القاعدةُ في المنبع، وحشوةُ السطر التي تلغيها رقعةُ 040: (الملفّ، جزءٌ من مرساته).
_ELEMENTS = [("settingsWidgets.ts", ".setting-list-sibling"), ("settingsWidgets.ts", ".setting-list-object-key"),
             ("settingsTree.ts", "setting-item-markdown"), ("media/settingsEditor2.css", ".select-box-description-markdown code"),
             ("viewLine.ts", "padding-right:"), ("suggestEnabledInput.ts", "cursorWidth: 1,")]
_INSET = "patches/core/040-search-field-rtl-inset.patch"
_BIDI = ("unicode-bidi", "direction", "text-align", "all")
_VALUE = re.compile(r"\.setting-list-(?:value|sibling|object-key|object-value)(?![\w-])")
_DESCRIPTION = re.compile(r"\.(?:settings-editor|setting-item|select-box-description)-?[\w-]*")
# تلميحُ الصفّ جملةٌ عربيّةٌ فيها النمط: لا عنصرَ حوله، فعزلُه في الترجمة (‏FSI…PDI).
_PACK = "extensions/language-pack-ar/translations/main.i18n.json"
_HINTS = {"excludePatternHintLabel": 1, "excludeSiblingHintLabel": 2, "includePatternHintLabel": 1, "includeSiblingHintLabel": 2,
          "listValueHintLabel": 1, "listSiblingHintLabel": 2, "objectPairHintLabel": 2, "objectPairHintLabelWithSource": 3, "excludeIncludeSource": 1}


def _content_errors(css):
    rules, errs = _rules(css), []
    for sel, want in _CONTENT.items():
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        if got != [want]:
            errs.append(f"«{sel}» = {got} لا [{want}]")
    for s, d, ctx in rules:
        bidi = sorted(k for k in d if k in _BIDI)
        last = re.split(r"[\s>+~]+", s)[-1]
        ours = _VALUE.search(last) or (re.match(r"code(?![\w-])", last) and _DESCRIPTION.search(s))
        if ours and (s not in _CONTENT or ctx) and bidi:
            errs.append(f"قاعدةٌ أخرى تمسّ اتّجاهَ القيمة أو الشيفرة ({', '.join(bidi)}): «{s}»")
    return errs


def _hint_errors(strings):
    errs = []
    for key, n in _HINTS.items():
        text = strings.get(key, "")
        bare = [i for i in range(n) if f"\u2068{{{i}}}\u2069" not in text]
        if bare or text.count("\u2068") != n or text.count("\u2069") != n:
            errs.append(f"{key}: «{text}» — كلُّ قيمةٍ من {n} بين FSI وPDI")
    return errs


@check("قيمُ قوائم الإعدادات (أنماطُ الاستثناء) وتلميحُها والشيفرةُ في الوصف تُقرأ باتّجاه محتواها [RTL-7]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", _PACK, _INSET])
def _settings_values_by_content():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _content_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 53 [RTL-7]: " + " · ".join(errs)
    for what, extra in (("تعيد اتّجاهَ القيمة", _RTL + ".setting-list-row .setting-list-value { direction: rtl; }"),
                        ("تعيد عزلَ الشيفرة في الوصف", _RTL + ".settings-editor .setting-item-description code { unicode-bidi: isolate !important; }"),
                        ("تعيد المحدِّدَ نفسَه داخل @media", f"@media print {{ {_LIST}setting-list-value {{ unicode-bidi: normal; }} }}")):
        assert _content_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [RTL-7]"
    pack = json.loads(_read(os.path.join(ROOT, *_PACK.split("/"))))["contents"]["vs/workbench/contrib/preferences/browser/settingsWidgets"]
    errs = _hint_errors(pack)
    assert not errs, f"{_PACK} [RTL-7]: " + " · ".join(errs)
    assert "+\t\tscrollbar: { vertical: 'hidden', verticalScrollbarSize: 1 }," in _read(os.path.join(ROOT, *_INSET.split("/"))), (
        f"{_INSET}: عرضُ الشريط المخفيّ ليس 1 — الصفرُ يخفي المؤشّرَ في أوّل السطر اليمينيّ، والأكبرُ يعيد الفراغَ قبل ما يُكتب [RTL-7]")
    missing = _unpinned("[RTL-7]", _ELEMENTS)
    assert not missing, f"لا عقدَ [RTL-7] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو أعاد المنبعُ تسميتَه عاد النصُّ معكوسًا بصمت"


# ── [RTL-9] إغلاقُ الحوار في آخره، وحشوةُ رسالته معكوسة (القسم 54).
_DLG = 'html[dir="rtl"] .modern-ui-notifications-dialogs .monaco-dialog-box'
_DIALOG = {
    _DLG + " .dialog-toolbar-row": {"right": "auto", "left": "var(--vscode-spacing-size80)"},
    _DLG + ":not(.align-vertical) .dialog-message-row .dialog-message-container":
        {"padding-left": "var(--vscode-spacing-size200)", "padding-right": "var(--vscode-spacing-size80)"},
    'html[dir="rtl"] .monaco-dialog-box .dialog-message-row .dialog-message-container .dialog-checkbox-row > .monaco-custom-toggle.monaco-checkbox':
        {"margin-right": "0", "margin-left": "9px"},
    'html[dir="rtl"] .monaco-dialog-box:not(.align-vertical) > .dialog-buttons-row > .dialog-buttons': {"margin-left": "0", "margin-right": "67px"},
}
_DIALOG_PARTS = re.compile(r"\.(?:dialog-toolbar-row|dialog-message-container|dialog-buttons|monaco-checkbox)(?![\w-])")
# ‏monaco-checkbox مشترك: يُعَدّ في الحوار وحدَه (في السلف ‏dialog-checkbox-row).
_DIALOG_SCOPE = re.compile(r"\.dialog-checkbox-row(?![\w-])")
_DIALOG_UPSTREAM = [
    ("media/notificationsDialogs.css", "\tposition: absolute;\n\ttop: var(--vscode-spacing-size80);\n\tright: var(--vscode-spacing-size80);"),
    ("media/notificationsDialogs.css", "\tpadding-left: var(--vscode-spacing-size80);\n\tpadding-right: var(--vscode-spacing-size200);"),
    ("toggle/toggle.css", "\tmargin-right: 9px;\n\tmargin-left: 0px;"),
    ("dialog/dialog.css", "\tjustify-content: flex-end;\n\tmargin-left: 67px;")]


def _dialog_errors(css):
    rules, errs = _rules(css), []
    for sel, want in _DIALOG.items():
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        if got != [want]:
            errs.append(f"«{sel}» = {got} لا [{want}]")
    for s, d, ctx in rules:
        last = re.split(r"[\s>+~]+", re.sub(r":(?:has|not)\([^()]*\)", "", s))[-1]
        side = sorted(k for k in d if _SIDE.match(k))
        shared = "monaco-checkbox" in last and not _DIALOG_SCOPE.search(s)
        if _DIALOG_PARTS.search(last) and not shared and (s not in _DIALOG or ctx) and side:
            errs.append(f"قاعدةٌ أخرى تنقل إغلاقَ الحوار أو رسالتَه ({', '.join(side)}): «{s}»")
    return errs


@check("زرُّ إغلاق الحوار في آخره لا فوق أيقونته، وحشوةُ رسالته معكوسة [RTL-9]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _dialog_close_at_end():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _dialog_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 54 [RTL-9]: " + " · ".join(errs)
    for what, extra in (("تعيد الإغلاقَ يمينًا", _RTL + ".monaco-dialog-box .dialog-toolbar-row { right: 8px; }"),
                        ("تعيد حشوةَ الرسالة", ".monaco-dialog-box .dialog-message-row .dialog-message-container { padding: 0 20px 0 8px; }"),
                        ("تعيد المحدِّدَ داخل @media", f"@media print {{ {_DLG} .dialog-toolbar-row {{ right: 0; }} }}"),
                        ("تعيد فراغَ خانة الحوار", ".monaco-dialog-box .dialog-checkbox-row .monaco-checkbox { margin: 0 9px 0 0; }"),
                        ("تعيد هامشَ الأزرار", _RTL + ".monaco-dialog-box > .dialog-buttons-row > .dialog-buttons { margin-left: 67px; }")):
        assert _dialog_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [RTL-9]"
    assert not _dialog_errors(css + "\n.quick-input-widget .monaco-checkbox { margin-left: 0; }\n"), (
        "الفحصُ يعدّ خانةَ الاختيار السريع خانةَ الحوار [RTL-9]")
    missing = _unpinned("[RTL-9]", _DIALOG_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-9] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّره المنبعُ بقيت القاعدةُ بلا معنى"
