# -*- coding: utf-8 -*-
"""فحوصُ ورقة الاتّجاه `patches/mihrab-rtl.css`: كلُّ قاعدةٍ مقصورةٌ على `[dir="rtl"]` ولا صنفَ هويّةٍ فيها [VA-05]،
وانعكاسُ محرّر الدمج لا يُردّ بيد [SC-02]، وقواعدُ شريط ماك حول إشارات المرور [MAC-01] وعرضُها على macOS 26 [MAC-04]،
وأيقوناتُ حقلَي بحث الإضافات والإعدادات وسهمُ قوائم الإعدادات في آخرها لا فوق نصّها [RTL-6]، وقيمُ قوائم الإعدادات
والشيفرةُ في أوصافها باتّجاه محتواها [RTL-7]، وزرُّ إغلاق الحوار في آخره [RTL-9]،
وعرضُه على الشاشة الضيّقة [T602]، وعنوانُ بطاقة الجولة يلتفّ [RTL-12]،
وبطاقةُ خطوتها لا تُقصّ [T461]،
وتسميةُ مركز الأوامر بعيدةٌ عن حافّته [RTL-14]، وشاراتُ الإعداد بعد عنوانه [RTL-17]، وشاشةُ الطرفيّة قبل شريط التمرير [RTL-16]، وعدّادُ مربّع بحث الطرفيّة بعيدٌ عن حقله [THM-01l]، ومكدّسُ الخطّ العربيّ للمنصّات الثلاث (القاعدة 20) [AR-03]، والقواعدُ 21
إلى 31 (المحايداتُ في القشرة واللوحات والقوائم والإشعارات والتلميحات وشريط العنوان وودجات المحرّر، والأسهمُ الاتّجاهيّة،
وحشواتُ تسمية الأيقونة)، وكتالوجُ الأيقونات الاتّجاهيّة ‏`patches/directional-icons.json` بالاتّجاهين [DR-06].

‏`_css_lint` و`_merge_editor_not_flipped_back` (من css_layer.py) و`_mac_traffic_lights_css` (من mac_lights.py)
منقولةٌ كما هي [TST-04]؛ وفي آخر الملفّ ستّةُ فحوصٍ من نقطة الدخول، من `_arabic_chrome_typography` إلى
‏`_bidi_panels`، ومعها المساعدُ `_all_positions`، منقولةً كما هي أيضًا، إلّا أنّ حدَّ دليل التشجير [22]
وفجوةَ الوصف الخافت [23] صارا يُطلبان في قاعدتيهما، وعنوانَ `_bidi_panels` صار يسمّي القواعدَ 24–31.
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
    # ‏[T847] الحشوةُ المحجوزةُ للسهم تنتقل معه خارج الإعدادات (هناك متماثلة).
    _RTL + ".select-container.select-container:not(.setting-item-control):not(.setting-list-object-list-row):dir(rtl) > .monaco-select-box":
        {"padding-right": "8px", "padding-left": "23px"},
    _RTL + ".select-container:dir(rtl)::after": {"right": "auto", "left": "4px"},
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
# نصُّ القائمة المنسدلة عند أوّل الحقل، بعيدًا عن سهمها [T241]: بنصّه وحده، وما عداه من الجهات يُعَدّ.
_FIELD_START = ('html[dir="rtl"] .monaco-workbench .monaco-select-box', {"text-align": "right"})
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
        side = _moves_field(s, d) if (s not in _WANT and (s, d) != _FIELD_START) or ctx else []
        if side:
            errs.append(f"قاعدةٌ أخرى تمسّ الجهةَ ({', '.join(side)}): «{s}» (إن كانت لسطحٍ آخر فسمِّه في _ELSEWHERE)")
    return errs


@check("أيقوناتُ بحث الإضافات والإعدادات وعدّادُه وسهمُ القوائم المنسدلة في آخر الحقل، ولا قاعدةَ أخرى تعيدها فوق النصّ [RTL-6 · T847]",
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
                       ("نصَّ القائمة عند السهم", ".monaco-select-box { text-align: left; }"),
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
        # فراغُ الأزرار على الشاشة الضيّقة (القسم 60) يحكم فحصُ [T602] على قيمته.
        if _DIALOG_PARTS.search(last) and not shared and (s not in _DIALOG or ctx) and side and not (ctx == _NARROW_CTX and s in _NARROW):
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
                        ("تعيد المحدِّدَ على الشاشة الضيّقة", f"{_NARROW_CTX[0]} {{ {_DLG} .dialog-toolbar-row {{ right: 0; }} }}"),
                        ("تعيد فراغَ خانة الحوار", ".monaco-dialog-box .dialog-checkbox-row .monaco-checkbox { margin: 0 9px 0 0; }"),
                        ("تعيد هامشَ الأزرار", _RTL + ".monaco-dialog-box > .dialog-buttons-row > .dialog-buttons { margin-left: 67px; }")):
        assert _dialog_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [RTL-9]"
    assert not _dialog_errors(css + "\n.quick-input-widget .monaco-checkbox { margin-left: 0; }\n"), (
        "الفحصُ يعدّ خانةَ الاختيار السريع خانةَ الحوار [RTL-9]")
    missing = _unpinned("[RTL-9]", _DIALOG_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-9] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّره المنبعُ بقيت القاعدةُ بلا معنى"


# ── [T602] الحوارُ بعرض شاشة الهاتف لا أعرضَ منها، وأزرارُه لا تُقصّ (القسم 60).
_NARROW_AT = 500
_NARROW_CTX = [f"@media (max-width: {_NARROW_AT}px)"]
_NARROW_BUTTONS = 'html[dir="rtl"] .monaco-dialog-box:not(.align-vertical) > .dialog-buttons-row > .dialog-buttons'
_NARROW = {
    'html[dir="rtl"] .monaco-dialog-box': {"width": "90vw", "min-width": "0"},
    _NARROW_BUTTONS: {"flex-wrap": "wrap", "margin-right": "0"},
}
_ANY_WIDTH = {'html[dir="rtl"] .monaco-dialog-box > .dialog-buttons-row': {"flex-shrink": "0"}}
_NARROW_PARTS = re.compile(r"\.(?:monaco-dialog-box|dialog-buttons-row|dialog-buttons)(?![\w-])")
_NARROW_SIZE = re.compile(r"(?:min-|max-)?(?:width|inline-size)$|flex(?:$|-)|overflow|white-space$|display$|all$")
_NARROW_UPSTREAM = [
    ("dialog/dialog.css", "\tmin-width: 480px;\n\tmax-width: 90vw;"),
    ("media/notificationsDialogs.css", "\tmin-width: 440px;"),
    ("dialog/dialog.css", ".monaco-dialog-box > .dialog-buttons-row {")]


def _narrow_errors(sheets):
    errs = []
    for name, css in sheets.items():
        rules = _rules(css)
        if name == M.CSS_PATCH:
            for wanted, where in ((_NARROW, _NARROW_CTX), (_ANY_WIDTH, [])):
                for sel, want in wanted.items():
                    got = [d for s, d, ctx in rules if s == sel and ctx == where]
                    if got != [want]:
                        errs.append(f"«{sel}» في {where[0] if where else 'كلّ عرض'} = {got} لا [{want}]")
            # المحدِّدُ واحدٌ في القسمين 54 و60، فالأخيرُ يغلب.
            at = [ctx for s, d, ctx in rules if s == _NARROW_BUTTONS]
            if at != [[], _NARROW_CTX]:
                errs.append(f"فراغُ الأزرار على الشاشة الضيّقة ليس بعد أصله في القسم 54: {at}")
        for s, d, ctx in rules:
            last = re.split(r"[\s>+~]+", re.sub(r":(?:has|not)\([^()]*(?:\([^()]*\)[^()]*)*\)", "", s))[-1]
            size = sorted(k for k in d if _NARROW_SIZE.match(k))
            ours = name == M.CSS_PATCH and ((s in _NARROW and ctx == _NARROW_CTX) or (s in _ANY_WIDTH and not ctx))
            if _NARROW_PARTS.search(last) and size and not ours:
                errs.append(f"{name}: قاعدةٌ أخرى تمسّ عرضَ الحوار أو صفَّ أزراره ({', '.join(size)}): «{s}»")
    return errs


@check("الحوارُ لا يتجاوز شاشةَ الهاتف، وأزرارُه تلتفّ ولا تُقصّ [T602]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/mihrab-glass.css", "patches/mihrab-identity.css"])
def _dialog_fits_narrow_screen():
    sheets = {p: _read(os.path.join(ROOT, p)) for p in (M.CSS_PATCH, "patches/mihrab-glass.css", "patches/mihrab-identity.css")}
    errs = _narrow_errors(sheets)
    assert not errs, "القسم 60 [T602]: " + " · ".join(errs)
    for what, extra in (("تعيد الحدَّ الأدنى", ".modern-ui-notifications-dialogs .monaco-dialog-box { min-width: 440px; }"),
                        ("تعيده في الشاشة الضيّقة", _NARROW_CTX[0] + ' { html[dir="rtl"] .monaco-dialog-box { min-width: 440px; } }'),
                        ("تعمّ كلَّ عرض", 'html[dir="rtl"] .monaco-dialog-box { width: 90vw; min-width: 0; }'),
                        ("بشرطٍ متداخل", ".monaco-dialog-box:has(> .a:not(.b)) { width: 480px; }"),
                        ("تعيد انكماشَ الصفّ", _NARROW_CTX[0] + ' { html[dir="rtl"] .monaco-dialog-box > .dialog-buttons-row { flex-shrink: 1; } }'),
                        ("تمنع الالتفاف", _RTL + ".monaco-dialog-box .dialog-buttons { flex-flow: row nowrap; }")):
        for name in sheets:
            assert _narrow_errors({**sheets, name: sheets[name] + "\n" + extra + "\n"}), f"الفحصُ لا يرى قاعدةً {what} في {name} [T602]"
    last = sheets[M.CSS_PATCH] + "\n" + _NARROW_BUTTONS + " { margin-right: 67px; }\n"
    assert _narrow_errors({**sheets, M.CSS_PATCH: last}), "الفحصُ لا يرى فراغَ الأزرار يعود بعد القسم 60 فيغلبه [T602]"
    missing = _unpinned("[T602]", _NARROW_UPSTREAM)
    assert not missing, f"لا عقدَ [T602] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّره المنبعُ عاد الحوارُ أعرضَ من الشاشة أو قُصّت أزرارُه"
    # أكبرُ حدٍّ أدنى في المنبع مع الحشوة من الجانبين: فوقه لا يتجاوز الحوارُ الشاشة، فالحدُّ عنده أو بعده.
    pinned = "\n".join(n for _, n, why in M.UPSTREAM_CONTRACTS if "[T602]" in why)
    need = max(map(int, re.findall(r"min-width: (\d+)px", pinned))) + 2 * int(re.search(r"\tpadding: (\d+)px", pinned)[1])
    assert _NARROW_AT >= need, f"حدُّ الشاشة الضيّقة {_NARROW_AT} دون {need}: بينهما يبقى الحوارُ أعرضَ من الشاشة [T602]"


# ── [T629] أقصى ارتفاع الحوار من الظاهر، لا من الشاشة وشريطُ عنوان المتصفّح مخفيّ (القسم 60).
_NESTED = re.compile(r":(?:has|not)\([^()]*(?:\([^()]*\)[^()]*)*\)")  # شرطٌ فيه محدِّد: الصندوقُ قبله هو المقصود
_TALL_SEL = 'html[dir="rtl"] .monaco-dialog-modal-block .monaco-dialog-box'


def _tall_errors(sheets):
    got = [(name, s, ctx, {k: v for k, v in d.items() if re.match(r"(?:min-|max-)?(?:height|block-size)$|all$", k)})
           for name, css in sheets.items() for s, d, ctx in _rules(css) if re.search(r"\.monaco-dialog-box(?![\w-])[^\s>+~]*$", _NESTED.sub("", s))]
    got = [g for g in got if g[3]]
    want = [(M.CSS_PATCH, _TALL_SEL, [], {"max-height": "90dvh"})]
    return [] if got == want else [f"قواعدُ ارتفاع الحوار {got} لا {want}"]


@check("الحوارُ الطويل لا يتجاوز الظاهرَ على هاتفٍ مُدار [T629]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/mihrab-glass.css", "patches/mihrab-identity.css"])
def _dialog_fits_short_screen():
    sheets = {p: _read(os.path.join(ROOT, p)) for p in (M.CSS_PATCH, "patches/mihrab-glass.css", "patches/mihrab-identity.css")}
    errs = _tall_errors(sheets)
    assert not errs, "القسم 60 [T629]: " + " · ".join(errs)
    for name in sheets:
        for cond in (":not(.a)", ":has(> .dialog-buttons-row)"):
            extra = f"\n.modern-ui .monaco-dialog-box{cond} {{ max-height: 90vh; }}\n"
            assert _tall_errors({**sheets, name: sheets[name] + extra}), f"الفحصُ لا يرى ارتفاعًا آخرَ في {name} بشرط {cond} [T629]"
    missing = _unpinned("[T629]", [("dialog/dialog.css", "\tmax-height: 90vh;")])
    assert not missing, f"لا عقدَ [T629] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّره المنبعُ بقيت القاعدةُ بلا معنى"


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


# ── [T461] بطاقةُ خطوة الجولة لا تُقصّ من يسارها (القسم 61).
_STEP = ('.monaco-workbench[dir="rtl"] .part.editor > .content .gettingStartedContainer'
         ' .gettingStartedSlideDetails .getting-started-step ')
_STEP_WANT = {_STEP + ".step-container": {"min-width": "0"},
              _STEP + ".shortcut-message": {"flex-wrap": "wrap", "row-gap": "6px", "white-space": "pre-wrap"}}
_STEP_UPSTREAM = [("media/gettingStarted.css", "\tmargin-top: 12px;\n\twhite-space: pre;"),
                  ("media/gettingStarted.css", ".getting-started-step {\n\tdisplay: flex;\n\twidth: 100%;\n\toverflow: hidden;"),
                  ("gettingStarted.ts", "$('.step-container'"),
                  ("gettingStarted.ts", "'.getting-started-detail-container', {"),
                  ("gettingStarted.ts", "new DomScrollableElement(stepsContainer,"),
                  ("gettingStarted.ts", "$('.done-next-container', {")]
_STEP_PARTS = re.compile(r"\.(?:step-container|shortcut-message)(?![\w-])")
_STEP_SIZE = re.compile(r"(?:min-)?(?:width|inline-size)$|flex(?:$|-)|white-space|text-wrap|display$|all$")


def _step_card_errors(css):
    rules = _rules(css)
    errs = [f"«{sel}» = {got} لا [{want}]" for sel, want in _STEP_WANT.items()
            if (got := [d for s, d, ctx in rules if s == sel and not ctx]) != [want]]
    for s, d, ctx in rules:
        last = re.split(r"[\s>+~]+", re.sub(r":(?:has|not)\([^()]*\)", "", s))[-1]
        size = sorted(k for k in d if _STEP_SIZE.match(k))
        if _STEP_PARTS.search(last) and size and (s not in _STEP_WANT or ctx):
            errs.append(f"قاعدةٌ أخرى تمسّ عرضَ البطاقة أو التفافَ سطرها ({', '.join(size)}): «{s}»")
    return errs


@check("بطاقةُ خطوة الجولة لا تُقصّ من يسارها، واختصارُها ينزل إلى سطرٍ ثانٍ [T461]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _step_card_fits():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _step_card_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 61 [T461]: " + " · ".join(errs)
    for what, extra in (("تعيد السطرَ الواحد", _RTL + ".shortcut-message { white-space: pre; }"),
                        ("تعيدها داخل @media", f"@media print {{ {_STEP}.shortcut-message {{ flex-wrap: nowrap; }} }}"),
                        ("تعيد أدنى العرض", _RTL + ".getting-started-step > .step-container { min-width: max-content; }")):
        assert _step_card_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [T461]"
    missing = _unpinned("[T461]", _STEP_UPSTREAM)
    assert not missing, f"لا عقدَ [T461] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو كفّ المنبعُ عن المنع بقيت القاعدةُ بلا معنى"


# ── الأقسام 67 إلى 69 [T892 · T846 · T848]: قواعدُ قليلةٌ بأعيانها، وما في المنبع يلزمها.
_CONTENTS = '.monaco-workbench[dir="rtl"] .settings-editor > .settings-body .settings-tree-container '
_WELCOME = '.monaco-workbench[dir="rtl"] .part.editor > .content .gettingStartedContainer'
_CARD = _WELCOME + ".width-semi-constrained .gettingStartedSlideCategories .getting-started-category .main-content"
_LOOKS = {
    "علامةُ الإعداد المعدَّل وترسُه في أوّل بطاقته (القسم 67) [T892]": ({
        _CONTENTS + ".setting-item-contents.is-configured .setting-item-modified-indicator":
            {"left": "auto", "right": "5px", "border-left-width": "0", "border-right-width": "2px", "border-right-style": "solid"},
        _CONTENTS + ".setting-toolbar-container": {"left": "auto", "right": "-22px"},
        _CONTENTS + ".monaco-list-row .monaco-tl-contents": {"padding-right": "33px"},  # وإلّا وقع الترسُ تحت شريط التمرير
        _CONTENTS.replace(".settings-editor", ".settings-editor.narrow-width") + ".monaco-list-row .monaco-tl-contents": {"padding-left": "24px"},  # [T913]
    }, r"\.(?:setting-item-modified-indicator|setting-toolbar-container|settings-tree-container \.monaco-list-row \.monaco-tl-contents)$",
        [("media/settingsEditor2.css", "\tborder-left-width: 2px;\n\tborder-left-style: solid;\n\tleft: 5px;"),
         ("media/settingsEditor2.css", ".setting-toolbar-container {\n\tposition: absolute;\n\tleft: -22px;"),
         ("media/settingsEditor2.css", ".monaco-list-row .monaco-tl-contents {\n\tpadding-left: 33px;")]),
    "الاسمُ الطويل في مركز الأوامر الضيّق ينتهي بنقطٍ (القسم 68) [T846]": ({
        '.monaco-workbench[dir="rtl"] .part.titlebar > .titlebar-container > .titlebar-center > .window-title > .command-center'
        ' .action-item.command-center-center > .monaco-toolbar': {"min-width": "0"},
    }, r"\.command-center-center > \.monaco-toolbar$", [("media/titlebarpart.css", ".search-label {\n\toverflow: hidden;\n\ttext-overflow: ellipsis;")]),
    "بطاقةُ الجولة الضيّقة تُنزل شارتَها، وعنوانُ الجولة متوازن (القسم 69) [T848]": ({
        _CARD: {"flex-wrap": "wrap"}, _CARD + " > .category-title": {"flex": "1 1 100px"},
        _WELCOME + " .gettingStartedSlideDetails .category-title": {"text-wrap": "balance"},
    }, r"\.main-content(?: > \.category-title)?$|\.gettingStartedSlideDetails \.category-title$",
        [("gettingStarted.ts", "toggle('width-semi-constrained', size.width <= 950)")]),
    "المنتقي المنسدلُ باسمٍ طويل ينتهي بنقط، وقائمتُه لا تخرج من النافذة (القسم 70) [T914]": ({
        'html[dir="rtl"] .monaco-workbench .select-container > .monaco-select-box': {"text-overflow": "ellipsis"},
        'html[dir="rtl"] .monaco-workbench .monaco-select-box-dropdown-container': {"max-width": "calc(100vw - 16px)"},
    }, r"\.select-container > \.monaco-select-box$|\.monaco-select-box-dropdown-container$",
        [("selectBoxCustom.ts", "this.selectDropDownContainer.style.width = selectOptimalWidth;\n"),
         ("selectBoxCustom.css", ".monaco-list-row > .option-text {\n\ttext-overflow: ellipsis;")]),
}


def _look_errors(css, want, touched):
    rules = _rules(css)
    errs = [f"«{s}» = {got} لا [{w}]" for s, w in want.items()
            if (got := [d for x, d, ctx in rules if x == s and not ctx]) != [w]]
    keys = {k for w in want.values() for k in w} | {"direction", "all"}
    return errs + [f"قاعدةٌ أخرى على العنصر نفسِه: «{s}»" for s, d, ctx in rules
                   if (s not in want or ctx) and re.search(touched, s) and keys & set(d)]


@check("علامةُ الإعداد المعدَّل وترسُه، والاسمُ الطويل في مركز الأوامر، وبطاقاتُ الترحيب الضيّقة [T892 · T846 · T848]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "extensions/mihrab-welcome/package.json"])
def _small_looks():
    tours = json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json")))["contributes"]["walkthroughs"]
    loose = [t for w in tours for t in [w["title"], *(s["title"] for s in w["steps"])] if " —" in t]
    assert not loose, f"عنوانُ جولةٍ قد تبدأ سطرَه الثاني شرطة: {loose}. اكتب قبلها مسافةً لا تنكسر ‏(\\u00a0) [T848]"
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    for name, (want, touched, upstream) in _LOOKS.items():
        errs = _look_errors(css, want, touched)
        assert not errs, f"{M.CSS_PATCH}، {name}: " + " · ".join(errs)
        s, d = next(iter(want.items()))
        assert _look_errors(f"{css}\n@media print {{ {s} {{ {next(iter(d))}: initial; }} }}\n", want, touched), f"الفحصُ لا يرى قاعدةً ثانيةً: {name}"
        tag = "[" + name.split("[")[-1]
        missing = _unpinned(tag, upstream)
        assert not missing, f"لا عقدَ {tag} في UPSTREAM_CONTRACTS على {' · '.join(missing)} — يغيّره المنبعُ وقاعدتُنا باقية"


# ── [RTL-14] تسميةُ مركز الأوامر («بحث»، أو اسمُ مساحة العمل) بعيدةٌ عن حافّته (القسم 56).
_SL_SEL = ('.monaco-workbench[dir="rtl"] .part.titlebar > .titlebar-container > .titlebar-center > .window-title > .command-center'
           ' .action-item.command-center-center .action-item.command-center-quick-pick.compact-mode')
_SL_WANT = {"padding-left": "0", "padding-right": "8px"}
_SL_UPSTREAM = [("media/titlebarpart.css", ".command-center-quick-pick.compact-mode {\n\tmargin: auto auto auto 0;\n\tpadding-left: 8px;"),
                ("commandCenterControl.ts", "container.classList.toggle('compact-mode', isCompactMode);")]
# كبسولةُ الزجاج [T228]: التسميةُ على ‎11px‎ من الطرفين معًا، فلا جهةَ فيها. بمحدِّدها وقيمتها وورقتها وحدها.
_SL_CAPSULE = (M.GLASS_CSS, '.monaco-workbench.floating-panels.modern-ui-frosted-glass:is(.mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json, .mihrab-mihrab-themes-themes-mihrab-light-color-theme-json)'
               ':not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card'
               + _SL_SEL[_SL_SEL.index(" > .titlebar-container"):], {"padding": "0 11px"})
_SL_PAD = re.compile(r"padding(?:$|-right|-left|-inline)|all$")


def _touches_label(sel):
    """القاعدةُ تقع على عنصر التسمية نفسِه: آخرُ المحدِّد، بلا ما في ‎:has()‎ و‎:not()‎ (شرطٌ واستثناء)."""
    sel = re.sub(r":(?:has|not)\([^()]*(?:\([^()]*\)[^()]*)*\)", "", sel)
    last = re.split(r"[\s>+~]+", sel.strip())[-1]
    return bool(re.search(r"\.command-center-quick-pick(?![\w-])", last)
                or (re.search(r"\.compact-mode(?![\w-])", last) and re.search(r"\.command-center(?![\w-])", sel)))


def _search_label_errors(css, others=()):
    rules, errs = _rules(css), []
    got = [d for s, d, ctx in rules if s == _SL_SEL and not ctx]
    if got != [_SL_WANT]:
        errs.append(f"«…{_SL_SEL[-60:]}» = {got} لا [{_SL_WANT}] (وقاعدةٌ ثانيةٌ بالمحدِّد نفسِه تُعَدّ)")
    # ما يمسّ حشوةَ التسمية على عنصرها نفسِه (‏.command-center-quick-pick، أو ‎.compact-mode‎ تحت ‎.command-center‎): أيُّ padding
    # فيزيائيّةٍ أو مختصرةٍ أو منطقيّة، أو ‏`all`. وفي الورقتين الأخريين أيضًا: تُحمَّلان بعد هذه، فقاعدةٌ فيهما تساوي القسمَ 56
    # خصوصيّةً أو تزيد (والزجاجُ يزيد بوّابتَه وصنفَ السمة) تغلبه صامتةً.
    for name, sheet in ((M.CSS_PATCH, css),) + tuple(others):
        for s, d, ctx in _rules(sheet):
            if (name == M.CSS_PATCH and s == _SL_SEL and not ctx) or (name, s, d) == _SL_CAPSULE:
                continue
            moved = sorted(k for k in d if _SL_PAD.match(k)) if _touches_label(s) else []
            if moved:
                errs.append(f"{name}: قاعدةٌ أخرى تمسّ حشوةَ التسمية ({', '.join(moved)}): «{s[-80:]}»")
    return errs


@check("تسميةُ مركز الأوامر بعيدةٌ عن حافّته اليمنى [RTL-14]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/mihrab-glass.css", "patches/mihrab-identity.css"])
def _search_label_padded():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    others = tuple((n, _read(os.path.join(ROOT, n))) for n in (M.GLASS_CSS, M.IDENTITY_CSS))
    errs = _search_label_errors(css, others)
    assert not errs, f"{M.CSS_PATCH}، القسم 56 [RTL-14]: " + " · ".join(errs)
    for what, extra in (("تصفّر حشوتَها", _SL_SEL.replace("[dir=\"rtl\"]", "[dir=\"rtl\"].mac") + " { padding-right: 0; }"),
                        ("تصفّرها داخل @media", f"@media print {{ {_SL_SEL} {{ padding-right: 0; }} }}"),
                        ("ثانيةً بالمحدِّد نفسِه", _SL_SEL + " { flex: 1; }"),
                        ("بحشوةٍ مختصرة", _RTL + ".command-center-quick-pick { padding: 0; }"),
                        ("بحشوةٍ منطقيّة", _RTL + ".command-center-quick-pick.compact-mode { padding-inline-start: 0; }"),
                        ("تعيد حشوتَها اليسرى", _RTL + ".command-center-quick-pick.compact-mode { padding-left: 8px; }"),
                        ("تمحوها بـall", _RTL + ".command-center-quick-pick { all: unset; }"),
                        ("تبلغها بصنف الوضع وحده", '.monaco-workbench[dir="rtl"] .command-center .compact-mode { padding-right: 0; }')):
        assert _search_label_errors(css + "\n" + extra + "\n", others), f"الفحصُ لا يرى قاعدةً {what} [RTL-14]"
    for what, extra in (("تمسّ حشوتَها", ".monaco-workbench .command-center-quick-pick.compact-mode { padding: 0 4px; }"),
                        ("بمحدِّد الكبسولة وحشوةٍ أخرى", _SL_CAPSULE[1] + " { padding: 0 4px; }"),
                        ("بحشوة الكبسولة ومحدِّدٍ أوسع", ".monaco-workbench .command-center-quick-pick.compact-mode { padding: 0 11px; }")):
        glass = ((M.GLASS_CSS, others[0][1] + "\n" + extra + "\n"),) + others[1:]
        assert _search_label_errors(css, glass), f"الفحصُ لا يرى قاعدةً في ورقة الزجاج {what} [RTL-14]"
    for what, extra in (("على ما بداخلها", _RTL + ".command-center-quick-pick .search-label { padding-left: 2px; }"),
                        ("تستثنيها بـ:not", _RTL + ".command-center :not(.command-center-quick-pick) { padding: 0; }"),
                        ("على صنف الوضع خارج مركز الأوامر", _RTL + ".other .compact-mode { padding: 0; }")):
        assert not _search_label_errors(css + "\n" + extra + "\n", others), f"الفحصُ يعدّ قاعدةً {what} حشوةً للتسمية [RTL-14]"
    missing = _unpinned("[RTL-14]", _SL_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-14] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّر المنبعُ الحشوةَ أو الوضعَ بقيت القاعدةُ بلا معنى"


# حاويتا الطرفيّة يساريّتان، والشاشةُ ومحتوى كلِّ علامةٍ (ومنها تلميحُ الطرفيّة الفارغة) يمينيّان: موضعُ الشاشة والعلامات حسابٌ من اليسار في المنبع.
_TERM_LTR = ('.monaco-workbench[dir="rtl"] .xterm .xterm-scrollable-element',
             '.monaco-workbench[dir="rtl"] .xterm .xterm-decoration-container')
_TERM_RTL = ('.monaco-workbench[dir="rtl"] .xterm-screen', _TERM_LTR[1] + " > .xterm-decoration")
# القسم 63 [T589]: الهامشُ يردّ شريطَ التمرير إلى الحافّة بعد حشوةٍ بقدره، فلا تتحرّك الشاشةُ تحته. يحرس القدرين ‏_terminal_edges.
_TERM_GAP = ('.monaco-workbench[dir="rtl"]:not(.mihrab-phone) .xterm .xterm-scrollable-element', {"margin-right": "-6px"})
_TERM_BOX = re.compile(r"\.(?:xterm-scrollable-element|xterm-decoration-container|xterm-decoration|xterm-screen|xterm-scrollbar)(?![\w-])")
_TERM_UPSTREAM = [("terminalInstance.ts", "this.xterm.scrollbarWidth"), ("media/terminal.css", ".xterm-scrollable-element {"),
                  ("media/xterm.css", ".xterm-decoration-container .xterm-decoration {"), ("xterm/decorationStyles.ts", "DecorationStyles.MarginLeft")]


def _terminal_box_errors(css, others=()):
    errs = []
    for sel, want in [(s, "ltr") for s in _TERM_LTR] + [(s, "rtl") for s in _TERM_RTL]:
        got = [d for s, d, ctx in _rules(css) if s == sel and not ctx]
        if got != [{"direction": want}]:
            errs.append(f"«{sel}» = {got} لا [{{'direction': '{want}'}}]")
    for name, sheet in [(M.CSS_PATCH, css), *others]:
        for s, d, ctx in _rules(sheet):
            if name == M.CSS_PATCH and not ctx and (s in _TERM_LTR + _TERM_RTL or (s, d) == _TERM_GAP):
                continue
            moved = sorted(k for k in d if _SIDE.match(k)) if _TERM_BOX.search(re.split(r"[\s>+~]+", s)[-1]) else []
            if moved:
                errs.append(f"{name}: قاعدةٌ أخرى تنقل شاشةَ الطرفيّة أو علاماتِها ({', '.join(moved)}): «{s[-80:]}»")
    return errs


@check("شاشةُ الطرفيّة تنتهي قبل شريط التمرير، وعلامةُ الأمر في الهامش لا فوق النصّ [RTL-16]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/mihrab-glass.css", "patches/mihrab-identity.css"])
def _terminal_clear_of_scrollbar():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    others = tuple((n, _read(os.path.join(ROOT, n))) for n in (M.GLASS_CSS, M.IDENTITY_CSS))
    errs = _terminal_box_errors(css, others)
    assert not errs, f"{M.CSS_PATCH}، القسم 2 [RTL-16]: " + " · ".join(errs)
    other = "قاعدةٌ أخرى تنقل شاشةَ الطرفيّة"
    for what, extra, want in (
            ("تعيد الحاويةَ يمينيّة", _RTL + ".xterm-scrollable-element { direction: rtl; }", other),
            ("تعيد العلاماتِ يمينيّة", _RTL + ".xterm-decoration-container { direction: rtl; }", other),
            ("تزيح الحاويةَ بهامشٍ آخر", _TERM_GAP[0] + " { margin-right: 6px; }", other),
            ("تزيح الشاشةَ بهامش", _RTL + ".xterm > .xterm-screen { margin-right: 14px; }", other),
            ("تنقل الشريطَ يسارًا", _RTL + ".xterm .xterm-scrollable-element > .xterm-scrollbar.xterm-vertical { left: 0; }", other),
            ("داخل @media", f"@media print {{ {_TERM_LTR[0]} {{ direction: rtl; }} }}", other),
            ("ثانيةً بالمحدِّد نفسِه", _TERM_LTR[0] + " { direction: rtl; }", "[{'direction': 'ltr'}, {'direction': 'rtl'}]")):
        got = _terminal_box_errors(css + "\n" + extra + "\n", others)
        assert any(want in e for e in got), f"الفحصُ لا يرى قاعدةً {what}: {got} [RTL-16]"
    glass = ((M.GLASS_CSS, others[0][1] + "\n.monaco-workbench .xterm .xterm-scrollable-element { padding-right: 14px; }\n"),) + others[1:]
    got = _terminal_box_errors(css, glass)
    assert any(e.startswith(M.GLASS_CSS + ": " + other) for e in got), f"الفحصُ لا يرى قاعدةً في ورقة الزجاج تزيح الشاشة: {got} [RTL-16]"
    assert not _terminal_box_errors(css + "\n" + _RTL + ".xterm-screen .x { margin-right: 2px; }\n", others), (
        "الفحصُ يعدّ قاعدةً على ما بداخل الشاشة إزاحةً لها [RTL-16]")
    missing = _unpinned("[RTL-16]", _TERM_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-16] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّر المنبعُ الحسابَ أو الأسماءَ بقيت القاعدةُ بلا معنى"


# ── [THM-01l] فسحةُ العدّاد والأزرار في مربّع البحث المشترك (الطرفيّةُ وصفحاتُ الويب والمحادثة) في جهة البداية (القسم 59).
_FC_SEL = '.monaco-workbench[dir="rtl"] .simple-find-part '
_FC_WANT = {_FC_SEL + ".matchesCount": {"padding-left": "0", "padding-right": "5px"},
            _FC_SEL + ".button": {"margin-left": "0", "margin-right": "3px"}}
_FC_UPSTREAM = [("simpleFindWidget.css", ".matchesCount {\n\twidth: 73px;\n\tmax-width: 73px;\n\tmin-width: 73px;\n\tpadding-left: 5px;"),
                ("simpleFindWidget.css", ".simple-find-part .button {\n\tmin-width: 20px;\n\twidth: 20px;\n\theight: 20px;\n\tline-height: 20px;\n\tdisplay: flex;"
                                         "\n\tflex: initial;\n\tjustify-content: center;\n\tmargin-left: 3px;"),
                # ومقبضا العرض (السمةُ وورقةُ الهويّة): عقودُهما هنا مع عقدَي الفسحة، لئلّا يسقط أحدُها عند ترقية المنبع بصمت.
                ("simpleFindWidget.ts", ".simple-find-part .monaco-sash { background-color:"),
                ("find/browser/findWidget.css", ".find-widget .monaco-sash {"),
                ("media/browser.css", "--vscode-editorWidget-resizeBorder"),
                ("sash/sash.css", ".monaco-sash.hover:before")]
# العدّادُ (وصنفُ حالته حين لا نتائج) والأزرارُ، أو قاعدةٌ على أبناء المربّع كلِّهم.
_FC_LAST = re.compile(r"\.(?:matchesCount|no-results|button)(?![\w-])|^(?:div|\*)(?::|$)")
_FC_PROP = re.compile(r"(?:padding|margin)(?:$|-left|-right|-inline)|all$")


def _find_count_errors(css):
    got = {}
    for s, d, ctx in _rules(css):
        if ".simple-find-part" in s and _FC_LAST.search(re.split(r"[\s>+~]+", s)[-1]) and any(_FC_PROP.match(k) for k in d):
            got.setdefault(s, []).append((d, bool(ctx)))
    want = {s: [(d, False)] for s, d in _FC_WANT.items()}
    return [f"«{s}» = {got.get(s)} لا {want.get(s)}" for s in sorted({*got, *want}) if got.get(s) != want.get(s)]


@check("عدّادُ مربّع بحث الطرفيّة بعيدٌ عن حقله، والأزرارُ عن العدّاد [THM-01l]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _find_count_spaced():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _find_count_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 59 [THM-01l]: " + " · ".join(errs)
    for what, extra in (("ثانيةً بالمحدِّد نفسِه", _FC_SEL + ".matchesCount { padding: 0; }"),
                        ("أعمقَ تصفّر الفسحة", _FC_SEL + ".monaco-findInput + .matchesCount { padding-right: 0; }"),
                        ("على العدّاد بلا نتائج", _FC_SEL + ".no-results { padding-right: 0; }"),
                        ("على أبناء المربّع كلّهم", '.monaco-workbench[dir="rtl"] .simple-find-part > div { margin-right: 0; }'),
                        ("داخل @media", f"@media print {{ {_FC_SEL}.button {{ margin-right: 0; }} }}")):
        assert _find_count_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [THM-01l]"
    calm = css + "\n" + _FC_SEL + ".button.disabled { opacity: 0.5; }\n"
    assert not _find_count_errors(calm), "الفحصُ يُحمِّر على قاعدةٍ لا تمسّ الفسحة [THM-01l]"
    missing = _unpinned("[THM-01l]", _FC_UPSTREAM)
    assert not missing, f"لا عقدَ [THM-01l] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو نقل المنبعُ الفسحةَ بقيت القاعدةُ تعكس ما لم يعد"


# ── [RTL-17] شاراتُ الإعداد بعد عنوانه وبفسحته (القسم 58).
_SB_BASE = '.monaco-workbench[dir="rtl"] .settings-editor > .settings-body .settings-tree-container .setting-item-contents '
_SB_WANT = {
    _SB_BASE + ".setting-item-cat-label-container": {"float": "right"},
    _SB_BASE + ".setting-item-label": {"margin-right": "0", "margin-left": "7px"},
    _SB_BASE + ".setting-item-title > .setting-indicators-container .setting-indicator.setting-item-preview":
        {"margin-right": "0", "margin-left": "4px", "font-style": "normal", "unicode-bidi": "isolate"},
    _SB_BASE + ".setting-item-title > .setting-indicators-container": {"font-style": "normal"},
}
_SB_UPSTREAM = [("media/settingsEditor2.css", ".setting-item-cat-label-container {\n\tfloat: left;"),
                ("media/settingsEditor2.css", ".setting-item-label {\n\tmargin-right: 7px;"),
                ("media/settingsEditor2.css", ".setting-item-preview {\n\tcolor: var(--vscode-badge-foreground);\n"
                 "\tbackground: var(--vscode-badge-background);\n\tfont-style: italic;\n\tmargin-right: 4px;"),
                ("media/settingsEditor2.css", ".setting-indicators-container {\n\tfont-style: italic;"),
                ("settingsTree.ts", "DOM.append(titleElement, $('.setting-item-cat-label-container'));")]
_SB_TOUCHED = re.compile(r"\.setting-(?:item-(?:cat-label-container|label|preview)|indicators-container)(?![\w-])")
_SB_SIDE = re.compile(r"(?:float|direction|display|all)$|(?:margin|padding)(?:$|-left|-right|-inline)")
# وللشارات وحدها: ما يصل حروفَ شارتين أو يُميلهما [T581]. وعنوانُ الإعداد يعزله القسم 35.
_SB_BADGE = re.compile(r"\.setting-(?:item-preview|indicators-container)(?![\w-])")
_SB_TEXT = re.compile(r"(?:unicode-bidi|font-style|font)$")


def _setting_badge_errors(css, others=()):
    errs = []
    for want_sel, want in _SB_WANT.items():
        got = [d for s, d, ctx in _rules(css) if s == want_sel and not ctx]
        if got != [want]:
            errs.append(f"«…{want_sel[len(_SB_BASE):]}» = {got} لا [{want}] (وقاعدةٌ ثانيةٌ بالمحدِّد نفسِه تُعَدّ)")
    # وفي الورقتين الأخريين أيضًا: تُحمَّلان بعد هذه. والعنصرُ آخرُ المحدِّد بلا ما في ‎:has()‎ و‎:not()‎.
    for sheet_name, text in ((M.CSS_PATCH, css),) + tuple(others):
        for s, d, ctx in _rules(text):
            if sheet_name == M.CSS_PATCH and s in _SB_WANT and not ctx:
                continue
            last = re.split(r"[\s>+~]+", re.sub(r":(?:has|not)\([^()]*(?:\([^()]*\)[^()]*)*\)", "", s).strip())[-1]
            moved = sorted(k for k in d if _SB_SIDE.match(k)) if _SB_TOUCHED.search(last) else []
            moved += sorted(k for k in d if _SB_TEXT.match(k)) if _SB_BADGE.search(last) else []
            if moved:
                errs.append(f"{sheet_name}: قاعدةٌ أخرى تغيّر العنوانَ أو شاراتِه ({', '.join(moved)}): «{s[-80:]}»")
    return errs


@check("شاراتُ الإعداد بعد عنوانه وبفسحته [RTL-17]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/mihrab-glass.css", "patches/mihrab-identity.css"])
def _setting_badges_follow_title():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    others = tuple((n, _read(os.path.join(ROOT, n))) for n in (M.GLASS_CSS, M.IDENTITY_CSS))
    errs = _setting_badge_errors(css, others)
    assert not errs, f"{M.CSS_PATCH}، القسم 58 [RTL-17]: " + " · ".join(errs)
    label, box = _RTL + ".setting-item-label", _RTL + ".setting-item-cat-label-container"
    for what, extra in (("تعيد الطفوَ يسارًا", box + " { float: left; }"),
                        ("تعيده داخل @media", f"@media print {{ {_SB_BASE}.setting-item-cat-label-container {{ float: left; }} }}"),
                        ("بهامشٍ مختصر", label + " { margin: 0; }"),
                        ("بهامشٍ منطقيّ", label + " { margin-inline-end: 0; }"),
                        ("بحشوةٍ جانبيّة", label + " { padding-left: 4px; }"),
                        ("تجعل الحاويةَ flex", box + " { display: flex; }"),
                        ("تصل حروفَ الشارتين", _RTL + ".setting-item-preview { unicode-bidi: normal; }"),
                        ("تُميل الشارات", _RTL + ".setting-indicators-container { font-style: italic; }"),
                        ("على الشارة", _RTL + ".setting-item-preview { margin-left: 0; }"),
                        ("تمحوها بـall", label + " { all: unset; }")):
        assert _setting_badge_errors(css + "\n" + extra + "\n", others), f"الفحصُ لا يرى قاعدةً {what} [RTL-17]"
    glass = ((M.GLASS_CSS, others[0][1] + "\n.monaco-workbench .setting-item-label { margin-left: 0; }\n"),) + others[1:]
    assert _setting_badge_errors(css, glass), "الفحصُ لا يرى قاعدةً في ورقة الزجاج تنقل العنوان [RTL-17]"
    for what, extra in (("على ما بداخله", label + " .codicon { margin-left: 2px; }"),
                        ("تستثنيه بـ:not", _RTL + ".setting-item-title > :not(.setting-item-label) { margin: 0; }"),
                        ("لا تمسّ الجهة", label + " { font-weight: 600; }")):
        assert not _setting_badge_errors(css + "\n" + extra + "\n", others), f"الفحصُ يعدّ قاعدةً {what} نقلًا للعنوان [RTL-17]"
    missing = _unpinned("[RTL-17]", _SB_UPSTREAM)
    assert not missing, f"لا عقدَ [RTL-17] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — لو غيّر المنبعُ الجهةَ بقيت القاعدةُ بلا معنى"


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
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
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


# ‏منقولٌ من mac_lights.py [TST-04]: قواعدُ شريط ماك في ورقة الاتّجاه [MAC-01]، وعرضُ الحاوية على macOS 26 [MAC-04].
@check("ورقةُ الاتّجاه على ماك: شريطُ الأدوات داخل النافذة بعد إشارات المرور، والحبّةُ تنقلب حين تكون يمينًا، "
       "والحاويةُ أعرضُ على macOS 26",
       subject="patches/mihrab-rtl.css", reads=["patches/mihrab-glass.css", "patches/manifest.py"])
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
    # ‏macOS 26 [MAC-04]: إشاراتٌ أكبر، فالحاويةُ ‎78px‎ — العرضُ الوحيدُ المسموح للحاوية (انظر حارسَ الإخفاء أدناه).
    tahoe = 'html[dir="rtl"] .monaco-workbench.mac.macos-tahoe:not(.web)' + bar + " .window-controls-container"
    want[tahoe] = {"width": "78px"}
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
    missing = _unpinned("[MAC-04]", [("electron-browser/desktop.main.ts", "return ['macos-tahoe'];"),
                                     ("common/platform.ts", "parseFloat(osVersion) >= 25;")])
    assert not missing, (f"لا عقدَ [MAC-04] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — "
                         "لو كفّ المنبعُ عن صنف macOS 26 بقي عرضُ ‎78px‎ بلا عمل")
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
                    if name == "mihrab-rtl.css" and part == tahoe and dict(_css_decls(decls)) == {"width": "78px"}:
                        continue  # ‏[MAC-04] عرضُ إشارات macOS 26، ومطابقتُه بقيمته في الجدول أعلاه
                    hides = [k for k, _v in _css_decls(decls) if re.search(r"^(min-|max-)?(width|inline-size)$|^display$|^zoom$", k)]
                    assert not hides, f"قاعدةُ شريط ماك: {name} تغيّر عرضَ حاوية الإشارات أو ظهورَها ({hides}): «{part[-80:]}»"


# ‏منقولةٌ من نقطة الدخول [TST-04]: القواعدُ 20–31 وكتالوجُ الأيقونات الاتّجاهيّة [AR-03، DR-06].
@check("طباعة القشرة العربيّة [AR-03]: مكدّس :lang(ar) للمنصّات الثلاث + وحدة الوجه الأحاديّ",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _arabic_chrome_typography():
    """يحرس القاعدة 20 في mihrab-rtl.css — سدُّ ثغرة `:lang(ar)` الغائبة عن المنبع.

    المنبع (style.css:12-29) يخصّص `--monaco-font` لـzh/ja/ko × (mac/windows/linux) ولا يخصّصه
    للعربيّة. أخطر أثر على **لينكس**: مكدّسه `Ubuntu`/`Droid Sans` بلا محارف عربيّة ⇒ الاختيار
    يؤول إلى fontconfig (غير حتميّ). هذا الفحص يمنع سقوط القاعدة أو نقصان منصّة منها.
    """
    BUNDLED_FONT_FAMILY = "Kawkab Mono"  # يطابق [AR-02] — الوجه المحزوم نفسه
    # المنصّات الثلاث التي يعرّف لها المنبع مكدّسًا؛ نقص أيٍّ منها = منصّة بلا عربيّة حتميّة.
    PLATFORMS = ("windows", "mac", "linux")
    # الوجه العربيّ الصريح المتوقَّع لكلّ منصّة (السند الذي يجعل الناتج حتميًّا لا ضمنيًّا).
    ARABIC_FACE = {"windows": "Tahoma", "mac": "SF Arabic", "linux": "Noto Sans Arabic"}
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))

    for plat in PLATFORMS:
        sel = f'.monaco-workbench[dir="rtl"].{plat}:lang(ar)'
        assert sel in css, (
            f"لا قاعدة `{sel}` في {M.CSS_PATCH} — منصّة {plat} تسقط لمكدّس المنبع "
            f"اللاتينيّ بلا عربيّة معلَنة [AR-03]")
        # جسم كلّ قاعدة تخصّ هذه المنصّة (قاعدتان: المتناسب والأحاديّ).
        bodies = [css[css.index(sel, p) + len(sel):][:css[css.index(sel, p) + len(sel):].index("}")]
                  for p in _all_positions(css, sel)]
        prop = "".join(bodies)
        assert "--monaco-font:" in prop, f"قاعدة {plat}:lang(ar) بلا `--monaco-font` [AR-03]"
        assert "--monaco-monospace-font:" in prop, \
            (f"قاعدة {plat}:lang(ar) بلا `--monaco-monospace-font` — الشيفرة العربيّة داخل "
             f"القشرة (تلميحات/اختصارات/فتات) ستُعرَض بوجه مغاير للمحرّر [AR-03]")
        assert ARABIC_FACE[plat] in prop, (
            f"مكدّس {plat}:lang(ar) بلا الوجه العربيّ الصريح «{ARABIC_FACE[plat]}» — "
            f"التغطية تعود ضمنيّة/غير حتميّة [AR-03]")

    # وحدة الوجه: الأحاديّ في القشرة يبدأ بالخطّ المحزوم نفسه الذي يبدأ به editor.fontFamily
    # (‏[AR-02]) — وإلّا اختلف وجه المعرّف العربيّ بين المحرّر والتلميح.
    for m in _all_positions(css, "--monaco-monospace-font:"):
        stack = css[m + len("--monaco-monospace-font:"):]
        stack = stack[:stack.index(";")]
        first = stack.split(",")[0].strip().strip("'\"")
        assert first == BUNDLED_FONT_FAMILY, (
            f"«{BUNDLED_FONT_FAMILY}» ليس أوّل مكدّس --monaco-monospace-font (وُجد «{first}») — "
            f"وجه الشيفرة في القشرة يخالف المحرّر [AR-03]")
        assert stack.rstrip().endswith("monospace"), \
            "مكدّس --monaco-monospace-font لا ينتهي بـmonospace [AR-03]"


@check("حشوات تسمية الأيقونة [القاعدة 23]: شارة التزيين والأيقونة والوصف + استثناء التبويب",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _icon_label_margins():
    """يحرس القاعدة 23 — قيمٌ فيزيائيّة في أكثر ودجةٍ حضورًا في المحرّر.

    ‏`monaco-icon-label` تحمل أسماء الملفّات في المستكشف والتبويبات والفتات والبحث وGit
    ولوحة الأوامر. وثلاث قيمٍ فيها فيزيائيّة تنقلب دلالتها مع القشرة — **رُصدت أوّلًا في
    لقطة البناء المشحون**: شارة «‎+9‎» ملتصقة باسم العيّنة السابقة، ثمّ أُكِّدت من
    ‏`iconlabel.css:105`: `margin: auto 16px 0 5px` ⇒ في RTL ‎16px‎ تفصل الشارة عن الاسم
    و‎5px‎ عن الحافّة، أي عكس المقصود تمامًا.

    **والاستثناء جزءٌ من الحارس لا زينة:** المنبع يُصفِّر `margin-right` في التبويبات/الفتات
    بأولويّة ‎(0,6,1)‎، وهي تغلب قاعدتنا العامّة ‎(0,3,1)‎ وتُلغي فجوة الاسم في RTL. قِسنا
    ذلك حيًّا بعد تطبيق الإصلاح الأوّل (`0 0 0 5px` ⇒ `0 0 0 16px` — ما زالت ملتصقة)، فلزم
    استثناءٌ صريح. سقوطُه يُعيد العطب في التبويبات وحدها بينما يبدو المستكشف سليمًا.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    RTL = '.monaco-workbench[dir="rtl"]'
    assert f"{RTL} .monaco-icon-label::after" in css, \
        "شارة تزيين تسمية الأيقونة بلا عكس في RTL — تلتصق بالحافّة وتنفصل عن الاسم [القاعدة 23]"
    assert "margin-inline: 5px 16px" in css, (
        "قيمتا شارة التزيين ليستا معكوستين (متوقَّع `margin-inline: 5px 16px` — الداخليّة "
        "أوّلًا) [القاعدة 23]")
    assert f"{RTL} .monaco-icon-label-iconpath" in css, \
        "فجوة أيقونة التسمية (`margin-right: 6px`) بلا عكس في RTL [القاعدة 23]"
    # ‏في قاعدتها هي: ‏`0.5em` في قاعدةٍ أخرى لا تُصلح هذه الفجوة.
    assert any(sel.startswith(RTL) and sel.endswith("> .label-description")
               and {("margin-left", "0"), ("margin-inline-start", "0.5em")} <= set(_css_decls(decls))
               for sel, decls, _ctx in _css_rules_in_context(css)), \
        ("فجوة الوصف الخافت (`margin-left: 0.5em`) بلا عكس في RTL — المطلوبُ قاعدةٌ تنتهي بـ`> .label-description` "
         "وفيها `margin-left: 0` و`margin-inline-start: 0.5em` [القاعدة 23]")
    # الاستثناء: يجب أن تُصفَّر الجهة **اليسرى** في التبويبات/الفتات وتُعاد اليمنى.
    assert f"{RTL} .part.editor > .content .editor-group-container > .title.tabs .monaco-icon-label::after" in css, (
        "لا استثناء للتبويبات — تصفيرُ المنبع لـ`margin-right` بأولويّة أعلى يُلغي فجوة "
        "الشارة عن الاسم في RTL (مقيس) [القاعدة 23]")
    # أيقونةُ `::before` [T745]: صورتُها في صندوق المحتوى (لا في اليمين: ودجاتُ المحرّر يساريّة)، وحشوةُ كلّ محدِّدٍ يضعها المنبع معكوسة.
    rules = {re.sub(r"\s+", " ", sel).strip(): body for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
             for sel in sels.split(",")}
    group = f"{RTL} .part.editor > .content .editor-group-container > "
    general = f"{RTL} .monaco-icon-label:where(:not(.predefined-file-icon))::before"
    base = rules.get(general, "")
    assert "background-origin: content-box" in base and "background-position" not in base, (
        "صورةُ الأيقونة تلاصق الاسم: ليست في صندوق المحتوى فلا تتبع جهةَ الحشوة، في الواجهة أو في ودجات المحرّر اليساريّة [T745]")
    sidebar = "calc(var(--vscode-workbench-sidebar-font-size) * 0.461538)"
    tabs = "calc(var(--vscode-workbench-tabs-font-size) * 0.4615384615)"
    for where, sel, gap in (("العامّ", general, "6px"),
                       ("الشريط الجانبيّ", f"{RTL} .part.sidebar .monaco-icon-label::before", sidebar),
                       ("الشريط الثانويّ", f"{RTL} .part.auxiliarybar .monaco-icon-label::before", sidebar),
                       ("التبويبات", group + ".title.tabs .monaco-icon-label::before", tabs),
                       ("سطر المسار", group + ".title.breadcrumbs .breadcrumbs-control .monaco-icon-label::before", "2px")):
        body = rules.get(sel, "")
        assert "padding-right: 0" in body and f"padding-inline-end: {gap};" in body, (
            f"حشوةُ الأيقونة في {where} بلا عكس، أو ليست قيمةَ المنبع ({gap}): الأيقونةُ تلتصق بالاسم في RTL [T745]")


@check("الرموز الاتّجاهيّة [القاعدة 22]: مثلّث الشجرة + أدلّتها + الأسهم المعكوسة — بلا قلبٍ جملة",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _directional_glyphs():
    """يحرس القاعدة 22 — الأسهم التي لا يمسّها `dir=rtl` لأنّها مرسومة بـ`transform`.

    كلّ بند هنا **مقيس بـCDP حيًّا** قبل كتابته (لا مستنتَج من قراءة المصدر):
      • مثلّث الشجرة: قِسنا صندوق الرمز ‎[1133‥1149]‎ في العمقين ٠ و١ ⇒ لا يتدرّج مع العمق
        (‏`paddingLeft` فيزيائيّة والحافّة اليمنى مثبَّتة). و`scaleX(-1)` على الحاوية يُصلح
        التدرّج **واتّجاه الرمز معًا**؛ قِسنا بعده ‎[1125‥1141]‎ ثمّ ‎[1117‥1133]‎ (خطوة ‎8px‎).
      • أدلّة التشجير: كانت عند ‎x=868‎ بينما صفوف الشجرة عند ‎1155‎ — الحافّة المقابلة.
      • الأسهم: `view-pane-container-collapsed` قِسناه `none` ⇒ صار `matrix(-1,0,0,1,0,0)`.

    ويمنع الفحص **القلب الجملة**: `.codicon-chevron-right` صنفٌ عامّ يخدم استعمالات غير
    اتّجاهيّة، فقلبه يكسر ما لم يكن مكسورًا.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    RTL = '.monaco-workbench[dir="rtl"]'
    # (أ) المثلّث: قلبٌ على الحاوية لا دورانٌ على ::before — الأوّل يُصلح التدرّج أيضًا.
    tw = f"{RTL} .monaco-tl-twistie"
    assert tw in css, "لا قاعدة لمثلّث الشجرة في RTL [القاعدة 22]"
    body = css[css.index(tw) + len(tw):]
    body = body[:body.index("}")]
    assert "scaleX(-1)" in body, (
        "قلب مثلّث الشجرة `scaleX(-1)` غائب — الرمز يشير عكس اتّجاه التوسّع **ولا يتدرّج مع "
        "العمق** (حشوة `paddingLeft` فيزيائيّة تُثبِّت الرمز) [القاعدة 22]")
    assert "translateX(-3px)" in body, (
        "إزاحة المنبع `translateX(3px)` لم تُعكَس إلى `-3px` — قلبُ الحاوية بلا عكس الإزاحة "
        "يزحزح الرمز ‎6px‎ عن محلّه [القاعدة 22]")
    # (ب) أدلّة التشجير: إرساءٌ مقلوب + حدٌّ على الحافّة المقابلة.
    ind = f"{RTL} .monaco-tl-indent"
    assert ind in css, "لا إعادة إرساء لأدلّة التشجير في RTL [القاعدة 22]"
    ind_body = css[css.index(ind) + len(ind):]
    ind_body = ind_body[:ind_body.index("}")]
    assert "left: auto" in ind_body and "right:" in ind_body, (
        "أدلّة التشجير ما زالت مرساةً بـ`left` — تُرسَم على الحافّة المقابلة للشجرة "
        "(قِسنا فارق ‎≈230px‎) [القاعدة 22]")
    assert any(sel == f"{RTL} .monaco-tl-indent > .indent-guide" and {"border-left", "border-right"} <= {k for k, _v in _css_decls(decls)}
               for sel, decls, _ctx in _css_rules_in_context(css)), \
        (f"حدّ دليل التشجير لم يُنقَل إلى الحافّة المقابلة — المطلوبُ في `{RTL} .monaco-tl-indent > .indent-guide` "
         "أن تعلن `border-left` و`border-right` معًا [القاعدة 22]")
    # (ج) الأسهم المخصَّصة للاتّجاه — أصنافٌ سجّلها المنبع لهذا الغرض وحده.
    for icon in ("codicon-breadcrumb-separator", "codicon-view-pane-container-collapsed",
                 "codicon-search-hide-replace", "codicon-suggest-more-info"):
        assert f"{RTL} .{icon}::before" in css, \
            f"السهم الاتّجاهيّ `{icon}` غير معكوس في RTL [القاعدة 22]"
    # زرّ «رجوع» في الجولة: صنفه (`chevron-left`) عامٌّ فيُحصَر بحاويته. كان **آخر سهمٍ بلا
    # عكس في القشرة المشحونة** — أثبته مسحٌ حيّ لكلّ `codicon-chevron/arrow/triangle` الظاهرة
    # (‏3 نتائج: سهما مركز الأوامر معكوسان بالقاعدة 8، وهذا `transform: none`).
    assert f"{RTL} .gettingStartedContainer .prev-button > .codicon-chevron-left::before" in css, \
        "سهم «رجوع» في الجولة غير معكوس — يشير عكس جهة السابق في RTL [القاعدة 22]"
    # (د) لا قلب جملة: الصنف العامّ يخدم استعمالات غير اتّجاهيّة.
    assert ".codicon-chevron-right" not in css, (
        "قلبٌ جملة لـ`.codicon-chevron-right` — الصنف عامّ (زخارف «مزيد»، مؤشّرات فتح) "
        "فقلبه يكسر ما لم يكن مكسورًا؛ اقصِر القلب على الأصناف المخصَّصة [القاعدة 22]")


@check("كتالوج الأيقونات الاتّجاهيّة [DR-06]: الكتالوج ↔ الورقة في الاتّجاهين",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py", "patches/directional-icons.json"])
def _directional_icon_catalog():
    """يحرس DR-06 — نقلُ قاعدةِ القلب من الأذهان إلى الشيفرة.

    كانت القواعدُ ٨ و٢٢ تقلب أيقوناتٍ مسمّاةً واحدةً واحدة، والقرارُ «تُقلَب / لا تُقلَب» موزَّعٌ
    في محدِّدات CSS — فكلُّ أيقونةٍ جديدةٍ رهنُ انتباهِ مَن كتبها. والحارسُ **ثنائيُّ الاتّجاه**
    عمدًا، لأنّ الخطأ ممكنٌ في الجهتين: أيقونةٌ اتّجاهيّةٌ تُنسى فلا تُقلَب، أو أخرى تُقلَب بلا
    مبرّر فيقلب `scaleX(-1)` معها أيَّ نصٍّ أو تدرُّجٍ داخلها.
    """
    cat_path = os.path.join(ROOT, "patches", "directional-icons.json")
    assert os.path.isfile(cat_path), (
        "كتالوجُ الأيقونات الاتّجاهيّة مفقود (patches/directional-icons.json) — تعود القاعدةُ "
        "إلى الأذهان [DR-06]")
    with open(cat_path, encoding="utf-8") as fh:
        cat = json.load(fh)
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))

    # كلُّ قواعد القلب في الورقة: (المحدِّدات، جسمُ القاعدة). القلبُ هو ما يعنينا هنا — لا
    # وجودُ الصنف: صنفٌ في `keep` قد تكون له قاعدةُ لونٍ أو حشوةٍ مشروعةٌ تمامًا.
    FLIP_PROPS = ("scalex(-1)", "matrix(-1", "rotate(180deg)", "rotatey(180deg)",
                  "scale(-1", "scalex( -1")
    flip_rules = []
    for m in re.finditer(r"\{([^{}]*)\}", css):
        body = m.group(1).lower().replace(" ", " ")
        if not any(p in body.replace(" ", "") for p in
                   (x.replace(" ", "") for x in FLIP_PROPS)):
            continue
        start = css.rfind("}", 0, m.start()) + 1
        flip_rules.append(css[start:m.start()])

    # (١) كلُّ ما في الكتالوج **مقلوبٌ فعلًا** — والحكمُ من قواعد القلب لا من ورودِ الصنف
    #     في أيّ مكان. الصيغةُ الأولى بنت `needle` ولم تستعمله، وفحصت أنّ الصنفَ يرد في
    #     الورقة والنطاقَ يرد فيها **منفصلَين** — فمدخلٌ لصنفٍ له قاعدةُ لونٍ فقط كان يمرّ.
    for e in cat.get("flip", []):
        cls, scope = e["class"], e.get("scope")
        assert e.get("why"), f"مدخلٌ بلا مبرّرٍ مكتوب: {cls} [DR-06]"
        cls_re = re.compile(r"\." + re.escape(cls) + r"(?![\w-])")
        assert any(cls_re.search(s_) and (not scope or scope in s_) for s_ in flip_rules), (
            f"‏«{cls}» في الكتالوج ولا **قاعدةَ قلبٍ** له في {M.CSS_PATCH}"
            + (f" بنطاق «{scope}»" if scope else "") +
            " — أيقونةٌ اتّجاهيّةٌ تشير عكسَ اتّجاه القراءة [DR-06]")

    # (٢) وكلُّ ما في `keep` **لا يُقلَب**: قلبُ صنفٍ عامٍّ يكسر ما لم يكن مكسورًا.
    for e in cat.get("keep", []):
        cls = e["class"]
        assert e.get("why"), f"مدخلُ استثناءٍ بلا مبرّرٍ مكتوب: {cls} [DR-06]"
        cls_re = re.compile(r"\." + re.escape(cls) + r"(?![\w-])")
        hit = next((s_ for s_ in flip_rules if cls_re.search(s_)), None)
        assert hit is None, (
            f"‏«{cls}» مُدرَجٌ في `keep` (لا يُقلَب) ومع ذلك يقع في قاعدة قلبٍ: "
            + hit.strip().replace("\n", " ")[:120] +
            " — إمّا انتقل قرارُه فيُنقَل في الكتالوج، وإمّا قلبٌ بلا مبرّر [DR-06]")

    # (٣) **الاتّجاهُ المعاكس:** كلُّ قاعدةِ قلبٍ في الورقة يذكرها الكتالوج. بلا هذا يبقى
    #     الكتالوجُ توثيقًا يتقادم بدل أن يكون مصدرَ حقيقة.
    known = {e["class"] for e in cat.get("flip", [])}
    for selectors in flip_rules:
        classes = set(re.findall(r"\.([a-zA-Z][\w-]*)", selectors))
        # أصنافُ النطاق (`monaco-workbench`، `command-center`) ليست أيقونات؛ يكفي أن يكون
        # **أحدُ** أصناف القاعدة مذكورًا في الكتالوج.
        assert classes & known, (
            "قاعدةُ قلبٍ بلا مدخلٍ في الكتالوج: "
            + selectors.strip().replace("\n", " ")[:120] + " [DR-06]")


@check("اتّجاه التسميات المحايدة [القاعدة 21]: تغطية الأهداف المرصودة + حصر أزرار الأيقونة",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _bidi_neutrals():
    """يحرس القاعدة 21 — و**انحدارًا رصدناه حيًّا مرّة فلا يعود**.

    الخلاصة المُكلِفة: `unicode-bidi: plaintext` على `.button-link` نفسه (لا على ورقة نصّه)
    يجعل فقرة الزرّ كلَّها LTR فتنقلب الأيقونة من الحافّة القائدة إلى التابعة — أصلحنا النصّ
    وكسرنا التخطيط. فالقاعدة هنا شرطيّة لا مجرّد وجود:

      • الزرّ **ذو الأيقونة** يُستهدَف عبر ابنه النصّيّ فقط: `.button-link > span`.
      • الزرّ **بلا أيقونة** (نصُّه عقدةُ نصّ مباشرة، كـ«‎More...‎») يُستهدَف مباشرةً، لكن
        **مشروطًا بـ`:not(:has(.codicon))`** — فيسقط ذاتيًّا إن اكتسب أيقونة لاحقًا.

    ويمنع الفحص استهداف `.button-link` عاريًا (بلا `>` ولا `:not(`) — وهو الشكل المكسور نفسه.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    # الأهداف التي رُصد عطبها بالقياس الحيّ — سقوط أيٍّ منها انحدارٌ مُثبَت لا احتمال.
    REQUIRED = (
        ".monaco-icon-label .label-name",          # أسماء الملفّات (وتبويبات المحرّر: tab-label
                                                   #  صنفٌ إضافيّ على ResourceLabel ⇒ يرثها)
        ".monaco-icon-label .label-description",   # المسار بجانب الاسم
        ".gettingStartedContainer .button-link > span",
        ".gettingStartedContainer .button-link:not(:has(.codicon))",
        ".part.statusbar .statusbar-item-label",    # اسم فرع Git واللواحق المحايدة
        ".activitybar .badge-content",             # شارة العدد «3K+» — رصدها المسح الشامل
        ".gettingStartedContainer .path.detail",   # مسارات «المفتوحة مؤخّرًا»
    )
    # جسم القاعدة الحاوية لـplaintext (نتحقّق أنّ الأهداف داخلها لا في مكان آخر من الورقة).
    idx = css.find("unicode-bidi: plaintext")
    assert idx >= 0, f"لا `unicode-bidi: plaintext` في {M.CSS_PATCH} — القاعدة 21 سقطت"
    for sel in REQUIRED:
        assert sel in css, (
            f"القاعدة 21 بلا الهدف «{sel}» — نصٌّ رُصد عطبه حيًّا يعود لوراثة اتّجاه الفقرة "
            f"RTL فتقفز محايداته الطرفيّة")

    # حصر أزرار الأيقونة: أيّ `.button-link` يتلقّى plaintext يجب أن يكون إمّا ورقةَ نصّ
    # (`> span`) وإمّا مشروطًا بغياب الأيقونة. الشكل العاري = الانحدار المرصود.
    for m in _all_positions(css, ".button-link"):
        tail = css[m + len(".button-link"):]
        nxt = tail[:2].strip()
        assert nxt.startswith(">") or nxt.startswith(":"), (
            "‏`.button-link` مستهدَف عاريًا في القاعدة 21 — هذا يقلب الأيقونة من الحافّة "
            "القائدة إلى التابعة (انحدار مرصود بلقطة). استعمل `> span` أو "
            "`:not(:has(.codicon))`")


@check("محايدات bidi في اللوحات والقوائم والإشعارات والودجات [القواعد 24–31]: تغطية الأسطح + نطاق حقل الاقتراح",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _bidi_panels():
    """يحرس القواعد 24–31، وأوّلُها 24: أسطحُ اللوحات التي لم تكن مقيسةً حين كُتبت القاعدة 21.

    مسحٌ عامّ حيّ (‏`bidiPanels` في الحزام) أعاد خمسة أسطح، وكلّ هدفٍ هنا مقيسٌ لا مُفترَض:
    اسمُ الامتداد `‎.ipynb Support‎` كان يُعرَض `‎ipynb Support.‎`؛ ووصفُه اللاتينيّ كان
    يُقَصّ من **بدايته**؛ ورسالةُ البحث كانت `‎results in 194 files … 9838‎` والعدد في آخرها.

    وفحصٌ ثانٍ يحرس **نطاق** حقل الاقتراح: `plaintext` على `.view-line` نفسها لا يغلب
    سمة `dir="rtl"` التي يبصمها Monaco (‏`viewLine.ts:181`) — قِسناه: تُحسَب ولا تفعل شيئًا.
    فالهدف الصحيح هو `<span>` الداخليّة. واستهدافُ `.view-line` عاريًا خطأٌ مزدوج: قاعدةٌ
    ميّتة، **و**اتّساعٌ يبتلع محرّر الشيفرة الرئيس (شأنُ `patch_editor_rtl.py`).
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    REQUIRED = (
        ".extension-list-item .name",                    # «.ipynb Support» ⇒ «ipynb Support.»
        ".extension-list-item .description",             # قُصَّ من بدايته لا نهايته
        ".suggest-input-container .view-line > span",    # «@builtin» ⇒ «builtin@»
        ".markers-panel .marker-message",                # «error [SYN001]: <source>:19:1»
        ".markers-panel .marker-line",                   # «[Ln 1, Col 1]»
        ".search-view .monaco-list-row a.match",         # سطر المطابقة المقتطَع من الطرفين
        ".search-view .messages .message",               # «329 results…» والعدد يقفز للآخر
        ".pane-header > .title",                         # عناوين الأجزاء مختلطة اللغة
        ".monaco-count-badge",                           # «83 Results» والعدد يقفز للآخر
        ".settings-editor .setting-item-category",       # «Editor:» والنقطتان تقفزان
        ".settings-editor .setting-item-description",    # وصفٌ لاتينيّ يُقَصّ من بدايته
        ".keybindings-editor .when-label",               # تعبير when: && و== وفواصل عليا
        ".keybindings-editor .when-label *",             # النصّ في ابنٍ يعزل بنفسه (مقيس)
        ".keybindings-editor .command-label",            # «Auto Fix...»
        ".pane-body .message-container > .message",      # «No extensions found.»
        # القاعدة 25 — قوائم السياق. أربعةُ بنودٍ من ثلاثة عشر انقلبت وتسعةٌ لم تتحرّك:
        # النقاطُ الثلاث في ذيل نصٍّ لاتينيّ تقفز إلى مقدّمته «‎New File...‎» ⇒ «‎...New File‎».
        ".monaco-menu .action-label",
        ".monaco-menu .action-label *",                  # النصّ في ابنٍ يعزل بنفسه
        ".monaco-menu .keybinding",                      # «Shift+Alt+R» في الصفّ نفسه
        # القاعدة 26 — الإشعارات (المركز والفقاعات معًا). شاهدٌ موجب مقيس: ذيلُ
        # «‎ESLint: unable to resolve configuration...‎» عند ‎198‎ ورأسُه عند ‎207‎ ⇒ النقاط
        # تسبق الرأس بصريًّا؛ وبعد الإصلاح ‎315‎ مقابل ‎95‎ ⇒ تتبعه.
        ".notification-list-item-message",
        ".notification-list-item-source",                # اسم الامتداد — لاتينيٌّ في صفٍّ عربيّ
        # القاعدة 27 — تلميح التبويب. مقيس: رأسُ المسار ‎C‎ عند ‎732‎ وذيلُه عند ‎685‎ ⇒
        # المسار **مقلوبٌ كلَّه**؛ وبعد الإصلاح ‎522‎ مقابل ‎1007‎.
        ".monaco-hover .hover-contents",
        ".monaco-hover .hover-contents *",
        # القاعدة 28 — رسالة الحالة الفارغة. مقيس: رأسُ الجملة عند 800 والنقطةُ عند 797
        # ⇒ النقطة في مقدّمة الجملة بصريًّا؛ وبعد الإصلاح 320 مقابل 612.
        ".message-box-container",
        ".message-box-container *",
        # القاعدة 29 — شريط العنوان: تسميةٌ محتواها اسمُ مساحة عمل أو **عنوانُ النافذة
        # كاملًا** أو **اسمُ الملفّ** (‏commandCenterControl.ts:216-234). قِسنا
        # اسمَ العيّنة السابقة (بامتدادٍ عربيّ): بلا القاعدة ينفصل الامتدادُ ويقفز قبل الجذع (899 مقابل 918).
        ".search-label",
        ".window-title",
        # القاعدة 30 — العطبُ المعاكس: نصٌّ **عربيّ** في حاوية **LTR** (ودجات المحرّر).
        # «‏3 من 146» تُقرأ «‏3 146 من» لأنّ الرقم بعد حرفٍ عربيّ يصير `AN` فيلتحق بمقطعه.
        ".find-widget .matchesCount",
        # القاعدة 31 — بقيّةُ ودجات الحاوية LTR، وقد فُتحت أخيرًا بمحفّزاتٍ مقيسة
        # (`Ctrl+.` و`F8`). عنوانُ إجراء الكود تنقلب جملتُه كاملةً فتُرمى التسميةُ
        # العربيّة إلى أقصى اليسار؛ وترويسةُ النظرة «‏1 مشكلة من 10» قاعدةُ W2 نفسها؛
        # ومتنُ المُشخِّص عليه `isolate` من المنبع — تعزل ولا تشتقّ اتّجاهًا.
        ".action-widget .monaco-list-row .title",
        ".zone-widget .peekview-title .dirname",
        ".zone-widget .descriptioncontainer .message div",
    )
    # القاعدة 26: عزلُ أبناء الرسالة يُخفي حروفَها عن حساب اتّجاه السطر، فيُقصّ أوّلُ الرسالة العربيّة الطويلة [T657].
    assert not re.search(r"\.notification-list-item-message\s*>?\s*(?:\*|span)[^{}]*\{[^}]*unicode-bidi:\s*(?:plaintext|isolate)", css), (
        f"القاعدة 26 في {M.CSS_PATCH} تعزل أبناءَ رسالة الإشعار — يُقصّ أوّلُ الرسالة العربيّة الطويلة [T657]")
    assert re.search(r"\.notification-list-item-message a \{\s*unicode-bidi: isolate;", css), (
        f"رابطُ الإشعار بلا عزلٍ في {M.CSS_PATCH} — رسالةٌ عربيّةٌ أوّلُها رابطٌ لاتينيّ تُعرض من اليسار [T657]")
    assert "unicode-bidi: plaintext" in css, (
        f"لا `unicode-bidi: plaintext` في {M.CSS_PATCH} — القاعدة 24 سقطت")
    # ⚠️ **الاحتواءُ النصّيُّ وحده حارسٌ كاذب.** كشفه اختبارُ نفيٍ للقاعدة 29: غيّرنا
    # ‏`.search-label` إلى `.search-labelXX` — وهو **صنفٌ غير موجود إطلاقًا** فالقاعدة
    # ميّتة — ومع ذلك أعاد الفحص ‎30/30‎، لأنّ الاسم المكسور يحوي الاسمَ الصحيح جزءًا منه.
    # نشترط أن يلي المُحدِّدَ **فاصلُ مُحدِّدات** (فاصلة أو مسافة أو `{`) لا حرفَ اسم.
    for sel in REQUIRED:
        ok = any(css[p + len(sel):p + len(sel) + 1] in (",", " ", "{", "\n", "\t", ":", ">")
                 for p in _all_positions(css, sel))
        assert ok, (
            f"القاعدة 24 بلا الهدف «{sel}» — سطحٌ رُصد عطبه حيًّا يعود لوراثة اتّجاه "
            f"الفقرة RTL فتقفز محايداته أو يُقَصّ نصُّه من الطرف الخطأ")

    # حصر النطاق: كلّ `.view-line` في الورقة يجب أن يكون داخل حقل الاقتراح **وبـ`> span`**.
    for m in _all_positions(css, ".view-line"):
        # **حدُّ النظر إلى الوراء هو المُحدِّد نفسه لا نافذةٌ بعدد أحرف.** كتبناه أوّلًا
        # بنافذة ‎90‎ حرفًا فسقط الفحص في اختبار النفي: مُحدِّدٌ عارٍ مضافٌ **بعد** الصحيح
        # يرى `.suggest-input-container` في **سطر جاره** فيمرّ. المُحدِّد يبدأ بعد آخر
        # فاصلة/قوس/سطر — فهذا هو المدى الصحيح.
        head = css[max((css.rfind(c, 0, m) for c in ",{}\n"), default=-1) + 1:m]
        tail = css[m + len(".view-line"):m + len(".view-line") + 8].strip()
        # **نطاقان مسموحان لا واحد — والثاني أُضيف بقياسٍ لا بتوسيعِ استثناء.**
        # ‏[SC-01] صندوقُ رسالة الالتزام محرّرُ Monaco **آخر** (‏`.scm-editor-container`)، وليس
        # محرّرَ الشيفرة الرئيس الذي جاء هذا الحصرُ ليحميه. وهو السطحُ الوحيدُ الذي لا تبلغه
        # إعداداتُنا (قائمةُ سماحٍ مغلقة، `scmInput.ts:310`)، فورقةُ الأنماط هي مخرجُه الوحيد
        # في طبقاتنا. وقِيس حيًّا (‏`tests/runtime/scm_input.live.mjs`) أنّ حقن
        # ‏`font-feature-settings` على `.view-line` **يغيّر القيمةَ المحسوبة فعلًا** — فليست
        # قاعدةً ميّتة، بخلاف حالة `plaintext` التي رُصدت في حقل الاقتراح.
        SCM_SCOPE = ".scm-editor-container" in head
        assert ".suggest-input-container" in head or SCM_SCOPE, (
            "‏`.view-line` مستهدَف خارج `.suggest-input-container` و`.scm-editor-container` — "
            "هذا يبتلع محرّر الشيفرة الرئيس، واتّجاه أسطره شأنُ رقعة المنبع [القاعدة 24]")
        # شرطُ `> span` **خاصٌّ بحالة الاتّجاه** لا قاعدةٌ عامّة: سببُه أنّ `plaintext` على
        # ‏`.view-line` لا تغلب سمةَ `dir="rtl"` التي يبصمها Monaco. والوراثةُ الطباعيّة
        # (‏`font-feature-settings`) تسري من العنصر إلى ذرّيّته بلا معارِض — فاشتراطُه هنا
        # كان سيمنع القاعدةَ الوحيدةَ التي **قِيس** أثرُها.
        assert SCM_SCOPE or tail.startswith(">"), (
            "‏`.view-line` مستهدَف عاريًا — عليها سمة `dir=\"rtl\"` من Monaco فلا تفعل "
            "`plaintext` شيئًا (مقيس). الهدف هو `> span` الداخليّة [القاعدة 24]")


@check("ما يُعلَن لقارئ الشاشة لا يترك يسارَ الواجهة مساحةً تُمرَّر [T735]", subject=M.CSS_PATCH)
def _announcements_off_the_start_side():
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, M.CSS_PATCH)), flags=re.S))
    assert '.monaco-workbench[dir="rtl"] .monaco-aria-container { left: auto; right: -999em; }' in css, (
        "القسم 62 [T735]: حاويةُ قارئ الشاشة تعود يسارًا، فتنزاح الواجهةُ كلُّها حين يُظهر المتصفّحُ موضعَ الكتابة")
    assert any("[T735]" in why for _rel, _needle, why in M.UPSTREAM_CONTRACTS), "لا عقدَ [T735] في UPSTREAM_CONTRACTS"


@check("حوافُّ الطرفيّة: شريطُ الأمر في الهامش، والأسطرُ المثبّتة تبلغ شريطَ التمرير، وفسحةٌ قبل السطر العربيّ [T589 · T590 · T732]",
       subject=M.CSS_PATCH, reads=["patches/manifest.py"])
def _terminal_edges():
    """قِيس على xterm المشحون وورقتَي المنبع في متصفّح. والفسحةُ قاعدتان بالقدر نفسِه: الحشوةُ وحدَها تزيح شريطَ التمرير عن الحافّة."""
    rules = _rules(_read(os.path.join(ROOT, M.CSS_PATCH)))
    gap_sel, gap = _TERM_GAP
    desk = gap_sel.removesuffix(" .xterm-scrollable-element")
    for sel, want, broken in (
        ('.monaco-workbench[dir="rtl"] .xterm .terminal-scroll-highlight', {"width": "auto !important"},
         "[T732]: شريطُ الأمر المنتقَل إليه يلاصق الحرفَ الأوّل"),
        ('.monaco-workbench[dir="rtl"].modern-ui .terminal-sticky-scroll', {"right": "10px"},
         "[T590]: يُرى ما تحت الأسطر المثبّتة بينها وبين شريط التمرير"),
        (desk, {"padding-right": "6px"}, "[T589]: السطرُ العربيُّ قد يلامس شريطَ التمرير"),
        (gap_sel, gap, "[T589]: شريطُ التمرير بعيدٌ عن حافّة الطرفيّة"),
    ):
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        assert got == [want], f"القسم 63 {broken} («{sel}» = {got})"
    for tag in ("[T589]", "[T590]", "[T732]"):
        assert any(tag in why for _rel, _needle, why in M.UPSTREAM_CONTRACTS), f"لا عقدَ {tag} في UPSTREAM_CONTRACTS"


@check("المنتقي المنسدلُ من اليمين وكلُّ صفٍّ باتّجاه نصّه، ونصُّ حبّة الوكلاء يبدأ من يمينها [T241 · T230]",
       subject=M.CSS_PATCH, reads=["patches/manifest.py"])
def _drawn_select_box():
    """قِيس على المنتقي نفسِه في متصفّح: «1: bash» كان «bash :1» يسارًا. ونصُّ الحقل المغلق يأخذ اتّجاهَه من option، ومحاذاتَه من select."""
    rules = _rules(_read(os.path.join(ROOT, M.CSS_PATCH)))
    base = 'html[dir="rtl"] .monaco-workbench '
    row = base + ".monaco-select-box-dropdown-container > .select-box-dropdown-list-container .monaco-list .monaco-list-row"
    cell = {"float": "right", "padding-left": "0", "padding-right": "6px", "unicode-bidi": "plaintext"}
    for sel, want, broken in (
        (base + ".monaco-select-box", {"text-align": "right"}, "[T241]: نصُّ الحقل اللاتينيُّ بجانب السهم لا في أوّل الحقل"),
        (base + ".monaco-select-box > option", {"unicode-bidi": "plaintext"}, "[T241]: الحقلُ يعرض «bash :1»"),
        (base + ".monaco-select-box-dropdown-container.visible", {"text-align": "right"}, "[T241]: وصفُ الخيار إلى اليسار"),
        (row + ":not(.option-separator)", {"padding-left": "0", "padding-right": "2px"}, "[T241]: الصفُّ بحشوة المنبع"),
        (row + ":not(.option-separator) > .option-text", cell, "[T241]: نصُّ الصفّ في غير جهته أو «bash :1»"),
        (row + ":not(.option-separator) > .option-detail", cell, "[T241]: تفصيلُ الصفّ في غير جهته"),
        (row + " > .option-decorator-right", {"float": "left", "padding-right": "0", "padding-left": "10px", "unicode-bidi": "plaintext"},
         "[T241]: وصفُ الصفّ فوق نصّه"),
        (base + ".agent-status-pill.compact-mode .agent-status-label", {"text-align": "right"}, "[T230]: نصُّ الحبّة يبدأ من يسارها"),
    ):
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        assert got == [want], f"القسم 64 {broken} («{sel}» = {got})"
    for tag in ("[T241]", "[T230]"):
        assert any(tag in why for _rel, _needle, why in M.UPSTREAM_CONTRACTS), f"لا عقدَ {tag} في UPSTREAM_CONTRACTS"


@check("أزرارُ النظام على لينكس: المحجوزُ في الجهة التي يرسمها فيها، بأيّ تكبير، وحبّةُ الشريط تنتهي قبلها [T192]",
       subject=M.CSS_PATCH, reads=["patches/manifest.py"])
def _linux_overlay_side():
    """قِيس على لينكس: المتاحُ يبدأ عند ‎96‎ من اليسار، والحجزُ كان في ‎.titlebar-left‎ وهو الأيمنُ في القشرة اليمينيّة."""
    rules = _rules(_read(os.path.join(ROOT, M.CSS_PATCH)))
    bar = 'html[dir="rtl"] .monaco-workbench.linux:not(.web) .part.titlebar > .titlebar-container'
    box, left, rest = " > .window-controls-container.wco-enabled", "env(titlebar-area-x, 0px)", "100vw - env(titlebar-area-width, 100vw) - env(titlebar-area-x, 0px)"
    pill = ('html[dir="rtl"] .monaco-workbench[dir="rtl"].linux:not(.web):not(.fullscreen).floating-panels.modern-ui-frosted-glass:not(.modern-ui-compact)'
            ' .part.titlebar.mihrab-titlebar-card > .titlebar-container:has(> .titlebar-right' + box + ")")
    for sel, want, broken in (
        (bar + " > .titlebar-right" + box, {"width": left}, "أزرارُ النظام يسارًا فوق شريط الأدوات"),
        (bar + " > .titlebar-left" + box, {"width": f"calc({rest})"}, "الحجزُ مكرَّرٌ يمينًا"),
        (bar + ".counter-zoom > .titlebar-right" + box, {"width": f"calc({left} * var(--zoom-factor, 1))"}, "الحجزُ يكبر كلّما صُغِّرت الواجهة"),
        (bar + ".counter-zoom > .titlebar-left" + box, {"width": f"calc(({rest}) * var(--zoom-factor, 1))"}, "الحجزُ الأيمنُ يكبر كلّما صُغِّرت الواجهة"),
        (pill, {"--mihrab-titlebar-controls": f"calc({left} * var(--mihrab-titlebar-unit, 1))"}, "حبّةُ الشريط تحت أزرار النظام"),
    ):
        got = [d for s, d, ctx in rules if s == sel and not ctx]
        assert got == [want], f"القسم 65 [T192]: {broken} («{sel}» = {got})"
    missing = _unpinned("[T192]", [("media/titlebarpart.css", ".titlebar-right .window-controls-container.wco-enabled {\n\twidth: calc(100vw"),
                                   ("media/titlebarpart.css", ".titlebar-left .window-controls-container.wco-enabled {\n\twidth: env(titlebar-area-x")])
    assert not missing, f"لا عقدَ [T192] في UPSTREAM_CONTRACTS على {' · '.join(missing)}"


# ‏[T839] شارةُ عدد المحدَّد: ثلاثُ قواعدَ بنصّها، ولا قاعدةَ أخرى في الورقة تمسّ موضعَ الشارة.
_QC = '.monaco-workbench[dir="rtl"] .quick-input-widget '
_QC_WANT = {_QC + ".quick-input-count": {"right": "auto !important", "left": "10px"},
            _QC + ".quick-input-filter:has(.monaco-inputbox .action-item) > .quick-input-count": {"left": "32px"},
            _QC + '.quick-input-filter:has(> .quick-input-count:not([style*="display: none"])) .monaco-inputbox > .ibwrapper > .input':
                {"padding-left": "72px"}}


def _quick_count_errors(css):
    got = {}
    for s, d, ctx in _rules(css):
        if ".quick-input-count" in s:
            got.setdefault(s, []).append((d, bool(ctx)))
    want = {s: [(d, False)] for s, d in _QC_WANT.items()}
    return [f"«{s}» = {got.get(s)} لا {want.get(s)}" for s in sorted({*got, *want}) if got.get(s) != want.get(s)]


@check("شارةُ عدد المحدَّد في قائمة الاختيار لا تغطّي ما يُكتب في الحقل [T839]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _quick_count_off_the_text():
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    errs = _quick_count_errors(css)
    assert not errs, f"{M.CSS_PATCH}، القسم 66 [T839]: " + " · ".join(errs)
    for what, extra in (("تعيدها يمينًا", _QC + ".quick-input-filter > .quick-input-count { left: auto; right: 4px !important; }"),
                        ("داخل @media", f"@media print {{ {_QC}.quick-input-count {{ left: 0; }} }}")):
        assert _quick_count_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [T839]"
    contracts = [rel.rsplit("/", 1)[-1] for rel, _needle, why in M.UPSTREAM_CONTRACTS if "[T839]" in why]
    assert contracts == ["quickInput.css", "quickInput.ts", "quickInputController.ts"], (
        f"عقودُ [T839] في UPSTREAM_CONTRACTS = {contracts}: لو نقل المنبعُ الشارةَ بقيت القاعدةُ بلا داعٍ ولا يُعلم")


def _all_positions(hay, needle):
    """كلّ مواضع `needle` في `hay` (لا أوّلها فقط) — القاعدة مكرّرة لكلّ منصّة."""
    out, i = [], hay.find(needle)
    while i != -1:
        out.append(i)
        i = hay.find(needle, i + 1)
    return out
