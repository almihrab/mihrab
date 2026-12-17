# -*- coding: utf-8 -*-
"""فحوصُ ورقة الاتّجاه `patches/mihrab-rtl.css`: كلُّ قاعدةٍ مقصورةٌ على `[dir="rtl"]` ولا صنفَ هويّةٍ فيها [VA-05]،
وانعكاسُ محرّر الدمج لا يُردّ بيد [SC-02]، وقواعدُ شريط ماك حول إشارات المرور [MAC-01]، وأيقوناتُ حقلَي بحث الإضافات
والإعدادات وسهمُ قوائم الإعدادات في آخرها لا فوق نصّها [RTL-6]، وقيمُ قوائم الإعدادات والشيفرةُ في أوصافها باتّجاه
محتواها [RTL-7].

‏`_css_lint` و`_merge_editor_not_flipped_back` (من css_layer.py) و`_mac_traffic_lights_css` (من mac_lights.py)
منقولةٌ كما هي [TST-04]، في آخر الملفّ.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module patches.mihrab_rtl_css` (ثانية)،
و`--where patches/mihrab-rtl.css` يسردها.
"""
import json
import os
import re

from lint_checks._css import IDENTITY_CLASSES, _css_decls, _css_rules_in_context, _split_selector_list, _strip_css_comments
from lint_checks._framework import M, ROOT, _read, check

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


# ── [RTL-12] عنوانُ بطاقة الجولة يلتفّ ولا يُقصّ (القسم 55).
_WT_SEL = ('.monaco-workbench[dir="rtl"] .part.editor > .content .gettingStartedContainer'
           ' .gettingStartedSlideCategories .category-title')
_WT_WANT = {"white-space": "normal", "text-overflow": "clip", "overflow-wrap": "anywhere", "display": "-webkit-box",
            "-webkit-box-orient": "vertical", "-webkit-line-clamp": "3", "line-clamp": "3"}
_WT_UPSTREAM = [("media/gettingStarted.css", "\ttext-align: left;\n\tdisplay: inline-block;\n\toverflow: hidden;\n\ttext-overflow: ellipsis;\n\twhite-space: nowrap;"),
                ("gettingStarted.ts", "h3.category-title.max-lines-3")]
# ما يعيد السطرَ الواحدَ أو النقاط، بأيّ اسمٍ للخاصّيّة.
_WT_BACK = {"white-space": ("nowrap", "pre"), "text-wrap": ("nowrap",), "text-wrap-mode": ("nowrap",), "text-overflow": ("ellipsis",)}


def _welcome_title_errors(css):
    rules, errs = _rules(css), []
    # قاعدةُ المحاذاة (القسم الذي يحاذيه) تشترك في المحدِّد: لا تمسّ القصّ.
    got = [d for s, d, ctx in rules if s == _WT_SEL and not ctx and set(d) - {"text-align", "unicode-bidi"}]
    if got != [_WT_WANT]:
        errs.append(f"«{_WT_SEL}» = {got} لا [{_WT_WANT}] (وقاعدةٌ ثانيةٌ بالمحدِّد نفسِه تُعَدّ)")
    for s, d, ctx in rules:
        back = sorted(k for k, bad in _WT_BACK.items() if d.get(k, "").split(" ")[0] in bad)
        if re.search(r"\.category-title(?![\w-])", s) and back:
            errs.append(f"قاعدةٌ تعيد القصَّ ({', '.join(back)}): «{s}»")
    return errs


@check("عنوانُ بطاقة الجولة يلتفّ ولا يُقصّ من وسطه [RTL-12]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _welcome_title_wraps():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _welcome_title_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 55 [RTL-12]: " + " · ".join(errs)
    for what, extra in (("تعيد السطرَ الواحد", _WT_SEL + " { white-space: nowrap; }"),
                        ("تعيدها داخل @media", f"@media print {{ {_WT_SEL} {{ white-space: nowrap; }} }}"),
                        ("ثانيةً بالمحدِّد نفسِه", _WT_SEL + " { display: block; }"),
                        ("تعيد السطرَ الواحد بـtext-wrap-mode", _RTL + ".category-title { text-wrap-mode: nowrap; }"),
                        ("تعيد النقاط", _RTL + ".category-title { text-overflow: ellipsis; }")):
        assert _welcome_title_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [RTL-12]"
    missing = _unpinned("[RTL-12]", _WT_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-12] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو كفّ المنبعُ عن القصّ بقيت القاعدةُ بلا معنى"


# ‏منقولان من css_layer.py [TST-04]: قصرُ الورقة على RTL، وانعكاسُ محرّر الدمج المقبول.
@check("mihrab-rtl.css: أقواس متوازنة وكلّ قاعدة مقصورة على [dir=rtl]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _css_lint():
    css_path = os.path.join(ROOT, M.CSS_PATCH)
    text = _read(css_path)
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة"
    body = _strip_css_comments(text)
    # استخرج المحدّدات على المستوى الأعلى (قبل كلّ '{' بعمق 0)
    selectors, depth, buf = [], 0, []
    for ch in body:
        if ch == "{":
            if depth == 0:
                selectors.append("".join(buf).strip())
                buf = []
            depth += 1
        elif ch == "}":
            depth -= 1
            buf = []
        elif depth == 0:
            buf.append(ch)
    selectors = [s for s in selectors if s]
    assert len(selectors) >= 15, f"عدد قواعد CSS منخفض بشكل مريب: {len(selectors)}"
    for sel in selectors:
        # تخطَّ القواعد الشرطيّة (@media/@supports…) — محدّداتها الداخليّة تُفحَص بذاتها.
        if sel.lstrip().startswith("@"):
            continue
        # افحص **كلّ جزء بفاصلة** لا السلسلة كاملةً: «.foo, [dir=rtl] .bar» يحوي [dir=rtl]
        # لكنّ .foo عالميّ متسرّب — الفحص على المجموع يمرّره خطأً (نجاح كاذب).
        for part in sel.split(","):
            part = part.strip()
            if not part:
                continue
            # **لا استثناءَ بعد اليوم** [VA-05]: كان هنا إعفاءٌ لأصناف الهويّة، وقد نُقِلت
            # قواعدُها إلى `patches/mihrab-identity.css`. فصارت هذه الورقةُ **اتّجاهًا خالصًا**
            # وصار الشرطُ مطلقًا. وقاعدةُ هويّةٍ تُكتَب هنا سهوًا تسقط هنا صراحةً.
            assert '[dir="rtl"]' in part, (
                f"جزء محدّد غير مقصور على RTL (تسرّب عالميّ): «{part[:60]}» ضمن «{sel[:40]}…» — "
                f"إن كانت قاعدةَ هويّةٍ لا اتّجاه فمكانُها {M.IDENTITY_CSS} [VA-05]")
    # وحارسٌ معاكس: الأصنافُ نفسُها لا تعود إلى هنا من الباب الآخر.
    for idc in IDENTITY_CLASSES:
        assert idc not in body, (
            f"صنفُ هويّةٍ «{idc}» عاد إلى {M.CSS_PATCH} — مكانُه {M.IDENTITY_CSS} [VA-05]")


@check("محرّرُ الدمج [SC-02]: انعكاسُ اللوحات مقبولٌ عن قياس — فلا قاعدةَ تردُّه بيدٍ",
       subject="patches/mihrab-rtl.css")
def _merge_editor_not_flipped_back():
    """يحرس القرارَ التاسع في `docs/rtl/typography-decisions.md` **ساكنًا**.

    القرارُ بالقبول قرارُ **إبقاءٍ**، وأخطرُ ما يصيبه أن يُنقَض ضمنًا بيدٍ حسنةِ النيّة:
    يقرأ أحدُهم القاعدةَ 3 (لوحا الفرق يُثبَّتان LTR) فيقيس عليها محرّرَ الدمج ويضيف
    قاعدةً «تُصلِح» الانعكاس — فيُلغى قرارٌ مبنيٌّ على قياسٍ حيٍّ بسطرٍ لا قياسَ خلفه.

    والقلبُ هنا **مشتقٌّ من `dir=rtl` على الجذر وحدَه**؛ فما يُمنَع هو **ردُّه يدويًّا**:
    ‏`direction` أو `flex-direction: row-reverse` أو `order` على حاويات اللوحات.
    والمنعُ على `mihrab-rtl.css` — الورقةُ الوحيدةُ التي تملك سطحَ العناصر المنبعيّة.
    """
    body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    import re as _re
    # ‏**شاهدُ تفعيلٍ موجَبٌ قبل التأكيد السالب.** حكمُ هذا الفحص كلُّه «لا قاعدةَ تفعل
    # كذا»، والصوابُ **ألّا توجد** كتلةُ `.merge-editor` أصلًا — فالقرارُ قرارُ إبقاء.
    # فلا يصلح وجودُ الكتلة شاهدًا، ويصلح **أنّ المِسطرة ترى الورقة**: بلا كتلةٍ واحدةٍ
    # مُحلَّلةٍ يمرّ الفحصُ أخضرَ سواءٌ أكانت الورقةُ نظيفةً أم كان المحلِّلُ أعمى (انتقلت
    # الورقةُ، أو كُتبت بصياغةٍ متداخلةٍ لا يفهمها التعبيرُ النمطيّ). وهما حالان لا
    # يفرّق بينهما إلّا هذا التوكيد.
    blocks = [(m.group(1), m.group(2)) for m in _re.finditer(r"([^{}]*)\{([^{}]*)\}", body)]
    assert len(blocks) >= 20, (
        f"‏{len(blocks)} كتلةً فقط حُلِّلت من {M.CSS_PATCH} — المِسطرةُ لا ترى الورقة، "
        "وكلُّ تأكيدات هذا الفحص السالبةِ بعدها تمرّ على العمى لا على النظافة [SC-02].")
    touching = [b for b in blocks if "merge-editor" in b[0]]
    # كلُّ كتلةٍ محدِّدُها يمسّ `.merge-editor`: يُفحَص متنُها لا اسمُها.
    for sel, decls in touching:
        for prop, bad in (("direction", None),
                          ("flex-direction", "row-reverse"),
                          ("order", None)):
            hit = _re.search(r"(?<![\w-])" + prop + r"\s*:\s*([^;]+)", decls)
            if not hit:
                continue
            val = hit.group(1).strip()
            if bad is not None and bad not in val:
                continue
            raise AssertionError(
                f"قاعدةٌ تردُّ انعكاسَ محرّر الدمج يدويًّا: «{sel.strip()[:60]}» ⇐ {prop}: {val} — "
                "القرارُ التاسع [SC-02] قبِل الانعكاسَ عن قياسٍ حيّ (كلُّ لوحةٍ تحمل اسمَها ظاهرًا، "
                "فالموضعُ زائدٌ عن الاسم). إن كان معك قياسٌ ينقضه فانقض القرارَ في الوثيقة أوّلًا.")


# ‏منقولٌ من mac_lights.py [TST-04]: قواعدُ شريط ماك في ورقة الاتّجاه [MAC-01].
@check("ورقةُ الاتّجاه على ماك: شريطُ الأدوات داخل النافذة بعد إشارات المرور، والحبّةُ تنقلب حين تكون يمينًا",
       subject="patches/mihrab-rtl.css", reads=["patches/mihrab-glass.css"])
def _mac_traffic_lights_css():
    flat = lambda x: " ".join(x.split())
    bar = " .part.titlebar > .titlebar-container"
    # ‏`html[dir]` لا اتّجاهُ المنضدة: النافذةُ المساعدة لا تحمله (مراجعةُ الشيفرة).
    plain = 'html[dir="rtl"] .monaco-workbench.mac:not(.web)' + bar + " > .titlebar-right > "
    glass = ('html[dir="rtl"] .monaco-workbench[dir="rtl"].mac:not(.web)@.floating-panels.modern-ui-frosted-glass'
             ":not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card > .titlebar-container")
    card, shown = glass.replace("@", ""), glass.replace("@", ":not(.fullscreen)") + ":has(> .titlebar-left > .window-controls-container)"
    gap = "var(--modern-ui-floating-card-{}) * var(--mihrab-titlebar-unit, 1)"
    want = {}
    for c in (".action-toolbar-container", ".update-toolbar-container"):
        want[plain + c] = {"right": "auto", "left": "8px"}
        want[card + " > .titlebar-right > " + c] = {"left": "0"}
    want[plain + ".window-controls-container"] = {"margin-right": "6px"}
    want['html[dir="rtl"] .monaco-workbench.mac:not(.web)' + bar + " .window-controls-container"] = {"-webkit-app-region": "drag"}
    want[shown + "::before"] = {
        "left": "calc(" + gap.format("outer-margin") + ")",
        "right": "calc(var(--mihrab-titlebar-controls, 0px) + " + gap.format("margin") + ")"}
    want[shown + " > .titlebar-right"] = {
        "padding-left": "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"}
    got = {}
    css = _strip_css_comments(_read(os.path.join(ROOT, "patches", "mihrab-rtl.css")))
    for sel, decls, at in _css_rules_in_context(css):
        for part in map(flat, _split_selector_list(sel)):
            if ".mac" in part and re.search(r"\.titlebar|window-controls-container|-toolbar-container", part):
                assert not at, f"قاعدةُ شريط ماك داخل {at} لا في أعلى الورقة: «{part[-80:]}»"
                assert part not in got, f"قاعدةُ شريط ماك مكرَّرةٌ بمحدِّدها: «{part[-80:]}»"
                got[part] = {k: flat(v) for k, v in _css_decls(decls)}
    assert got == want, ("قواعدُ شريط ماك في ورقة الاتّجاه (القاعدة 50): "
                         f"زائدٌ {[(k[-80:], v) for k, v in got.items() if want.get(k) != v][:2]} · "
                         f"ناقصٌ {[(k[-80:], v) for k, v in want.items() if got.get(k) != v][:2]}")
    # الحاويةُ فارغةٌ على ماك وحدَه: قاعدةٌ تُخفيها أو تصفّر عرضَها (‏`:empty` مثلًا، ولو بلا ‏.mac) تعيد العطبَ نفسَه. والمستثنى
    # حاويةُ الأزرار المرسومة (‏`:has(> .window-icon…)` لا نفيُه) وقواعدُ ويندوز ولينكس.
    for name in ("mihrab-rtl.css", "mihrab-glass.css"):
        for sel, decls, _at in _css_rules_in_context(_strip_css_comments(_read(os.path.join(ROOT, "patches", name)))):
            for part in map(flat, _split_selector_list(sel)):
                last = re.split(r"[ >+~](?![^(]*\))", part)[-1]
                drawn = (re.search(r"(?<!:not\():has\(> \.window-icon", last)
                         or re.search(r"(?<!:not\()\.(windows|linux)\b", part))
                if ".window-controls-container" in last and "::" not in last and not drawn:
                    hides = [k for k, _v in _css_decls(decls) if re.search(r"^(min-|max-)?(width|inline-size)$|^display$|^zoom$", k)]
                    assert not hides, f"قاعدةُ شريط ماك: {name} تغيّر عرضَ حاوية الإشارات أو ظهورَها ({hides}): «{part[-80:]}»"
