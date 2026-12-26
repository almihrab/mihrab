# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhone.ts` [PHN-01 · T362]: كلُّ افتراضٍ لوضع الهاتف إعدادٌ يسجّله المنبع.
الافتراضُ المسجَّل (‏registerDefaultConfigurations) لا يُطبَّق على مفتاحٍ ليس في سجلّ الإعدادات، ولا يحمرّ شيء:
‏`editor.lineDecorationsWidth` و`editor.lineNumbersMinChars` خياران للمحرّر بلا schema، فبقي عمودُ الأرقام 37 لا 31 على
بناء الطلب، والقياسُ الأوّل بكتابتهما في إعدادات المستخدم (وهناك يمرّ المفتاحُ غيرُ المسجّل) لم يكشف ذلك.

وخياراتُ المحرّر تُقرأ كما يجمعها المنبع (‏editorConfigurationSchema.ts): خيارٌ بلا schema ليس إعدادًا؛ وschema فيه
‏`type` أو `anyOf` إعدادٌ واحد ‏`editor.<الاسم>`؛ وغيرُه كائنٌ مفاتيحُه هي الإعدادات (‏'editor.minimap.enabled')، لا الاسمُ نفسُه.
والأصنافُ العامّة (‏EditorBooleanOption وأخواتها) تضع `type` في schema بنفسها.
والسلوكُ نفسُه يشغّله `tests/apply/phone_mode.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhone_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_SNAP = "tests/apply/snapshot/"
_EDITOR_OPTIONS = _SNAP + "src/vs/editor/common/config/editorOptions.ts"
# ملفّاتُ التسجيل في اللقطة لما ليس خيارًا في editorOptions.ts، ومعها ما تُعرَّف فيه ثوابتُ أسمائها.
_REGISTRIES = (
    _SNAP + "src/vs/workbench/browser/workbench.contribution.ts",
    _SNAP + "src/vs/workbench/contrib/terminal/common/terminalConfiguration.ts",
)
_CONSTANTS = (
    _SNAP + "src/vs/workbench/services/layout/browser/layoutService.ts",
    _SNAP + "src/vs/platform/terminal/common/terminal.ts",
)


def _text(rel):
    return _read(os.path.join(ROOT, *rel.split("/")))


def blank(src):
    """نسخةٌ بطول الأصل: محتوى النصوص المقتبسة والتعليقات مسافات، فتُعدّ الأقواسُ ويُبحث عن `{` و`type:` بلا أن يخدع نصٌّ."""
    out, i, n = list(src), 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out[i:j] = " " * (j - i)
            i = j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out[i:j] = [ch if ch == "\n" else " " for ch in src[i:j]]
            i = j
        elif c in "'\"`":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out[i + 1:j] = [ch if ch == "\n" else " " for ch in src[i + 1:j]]
            i = j + 1
        else:
            i += 1
    return "".join(out)


def _args(src, blanked, open_paren):
    """ما بين القوس المفتوح عند open_paren وقوسِه المُغلق: (النصُّ الأصليّ، والمُفرَّغ)."""
    depth = 0
    for j in range(open_paren, len(blanked)):
        if blanked[j] == "(":
            depth += 1
        elif blanked[j] == ")":
            depth -= 1
            if depth == 0:
                return src[open_paren + 1:j], blanked[open_paren + 1:j]
    raise AssertionError("قوسٌ بلا إغلاقٍ في editorOptions.ts")


def _top_level(src, blanked, start, end):
    """أجزاءُ src[start:end] المفصولةُ بفواصلَ على عمق صفر: [(النصُّ الأصليّ، والمُفرَّغ، وموضعُه)]، بلا مسافاتٍ وتعليقاتٍ حولها."""
    parts, depth, s = [], 0, start
    for j in range(start, end + 1):
        c = blanked[j] if j < end else ","
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            lead = len(blanked[s:j]) - len(blanked[s:j].lstrip())
            tail = len(blanked[s:j].rstrip())
            if tail > lead:
                parts.append((src[s + lead:s + tail], blanked[s + lead:s + tail], s + lead))
            s = j + 1
    return parts


def _constants(src):
    """ثوابتُ الأسماء في الملفّ: ‏{'unicodeHighlightConfigKeys.nonBasicASCII': 'editor.unicodeHighlight.nonBasicASCII', …}."""
    found = {}
    for m in re.finditer(r"^(?:export )?const (\w+) = \{\n(.*?)^\};", src, re.S | re.M):
        for k, v in re.findall(r"^\t(\w+): '([^']+)',?$", m.group(2), re.M):
            found[m.group(1) + "." + k] = v
    return found


def editor_settings(src):
    """إعداداتُ المحرّر التي يسجّلها editorOptions.ts، كما يجمعها editorConfigurationSchema.ts.
    schema هو آخرُ وسيطٍ كائن، ويُنظر في مفاتيح مستواه الأعلى وحدها: ‏`type` أو `anyOf` فيه (أو صنفٌ يضع type) إعدادٌ واحد،
    وإلّا فمفاتيحُه، نصًّا (‏'editor.minimap.enabled') أو ثابتًا (‏[unicodeHighlightConfigKeys.nonBasicASCII])، هي الإعدادات."""
    blanked = blank(src)
    consts = _constants(src)
    parent, typed = {}, set()
    for m in re.finditer(r"^(?:export )?(?:abstract )?class (\w+)\b([^{\n]*)\{", blanked, re.M):
        head = m.group(2)
        while re.search(r"<[^<>]*>", head):  # بلا معاملات النوع: ‏<K extends EditorOption>
            head = re.sub(r"<[^<>]*>", "", head)
        ext = re.search(r"\bextends (\w+)", head)
        parent[m.group(1)] = ext and ext.group(1)
        if re.search(r"\bschema\.type = ", blanked[m.end():blanked.find("\n}\n", m.end())]):
            typed.add(m.group(1))
    grew = True
    while grew:  # صنفٌ يرث صنفًا يضع type يضعه كذلك
        more = {c for c, p in parent.items() if p in typed} - typed
        typed |= more
        grew = bool(more)
    settings = set()
    for m in re.finditer(r"^\t\w+: register\(new (\w+)\(", blanked, re.M):
        cls = m.group(1)
        open_paren = m.end() - 1
        raw, flat = _args(src, blanked, open_paren)
        if not flat.strip():  # صنفٌ خاصّ: ما يمرّره إلى super
            body = re.search(r"^(?:export )?class " + re.escape(cls) + r"\b", blanked, re.M)
            assert body, f"صنفُ الخيار {cls} ليس في editorOptions.ts"
            sup = blanked.find("super(", body.end(), blanked.find("\n}\n", body.end()))
            if sup < 0:
                continue
            open_paren = sup + len("super")
            raw, flat = _args(src, blanked, open_paren)
        name = re.match(r"\s*EditorOption\.\w+,\s*'(\w+)'", raw)
        args = _top_level(src, blanked, open_paren + 1, open_paren + 1 + len(raw))
        objs = [(r, at) for r, f, at in args if f.startswith("{")]
        if not name or not objs:
            continue  # بلا schema: خيارٌ للواجهة البرمجيّة وحدها
        r, at = objs[-1]
        start = at + 1
        keys = []
        for kr, _, _ in _top_level(src, blanked, start, start + len(r) - 2):
            k = re.match(r"(?:'([\w.]+)'|\[([\w.]+)\]|(\w+))\s*:", kr)
            assert k, f"مدخلٌ في schema الخيار {name.group(1)} لا يُقرأ: {kr[:60]}"
            quoted, const, bare = k.groups()
            keys.append(quoted or bare or consts.get(const, "[" + const + "]"))
        if cls in typed or "type" in keys or "anyOf" in keys:
            settings.add("editor." + name.group(1))
        else:
            unresolved = [k for k in keys if k.startswith("[")]
            assert not unresolved, f"ثابتُ مفتاحٍ في schema الخيار {name.group(1)} لا يُحلّ: {unresolved}"
            settings.update(k for k in keys if k.startswith("editor."))
    return settings


def phone_defaults(src=None):
    """مفاتيحُ PHONE_DEFAULTS كما في mihrabPhone.ts، ولا يُسقَط مدخلٌ بصمت:
    كلُّ جزءٍ على عمق صفر، أيًّا كانت إزاحتُه وكم في سطره، مدخلٌ «'مفتاح': قيمة»."""
    src = src if src is not None else _text("patches/core/mihrabPhone.ts")
    m = re.search(r"export const PHONE_DEFAULTS[^=]*= \{\n(.*?)^\};", src, re.S | re.M)
    parts = _top_level(src, blank(src), m.start(1), m.end(1))
    keys = [re.match(r"(['\"])([^'\"]+)\1\s*:", r) for r, _, _ in parts]
    odd = [r for (r, _, _), k in zip(parts, keys) if not k]
    assert not odd, f"أجزاءٌ في المستوى الأعلى من PHONE_DEFAULTS ليست مدخلًا «'مفتاح': قيمة»: {odd}"
    return [k.group(2) for k in keys]


def setting_registered(registries, constants, key):
    """أيسجّل أحدُ ملفّات التسجيل المفتاحَ (‏'key': {) أو ثابتًا يساويه (‏[Ns.NAME]: {)؟"""
    names = [n for c in constants for n in re.findall(r"^\s*(\w+) = '" + re.escape(key) + r"',?$", c, re.M)]
    for r in registries:
        if re.search(r"^\s*'" + re.escape(key) + r"': \{", r, re.M):
            return True
        if any(re.search(r"^\s*\[\w+\." + re.escape(n) + r"\]: \{", r, re.M) for n in names):
            return True
    return False


@check("وضعُ الهاتف: كلُّ افتراضٍ في PHONE_DEFAULTS إعدادٌ يسجّله المنبع، وإلّا فلا أثرَ له [T362]",
       subject="patches/core/mihrabPhone.ts", reads=sorted({_EDITOR_OPTIONS, *_REGISTRIES, *_CONSTANTS}))
def _phone_defaults_registered():
    keys = phone_defaults()
    assert keys, "لم يُقرأ شيءٌ من PHONE_DEFAULTS: تغيّر شكلُه"
    editor = editor_settings(_text(_EDITOR_OPTIONS))
    registries = [_text(r) for r in _REGISTRIES]
    constants = [_text(c) for c in _CONSTANTS]
    unknown = sorted(k for k in keys if k not in editor and not setting_registered(registries, constants, k))
    assert not unknown, (
        f"مفاتيحُ في PHONE_DEFAULTS لا يسجّلها المنبعُ إعداداتٍ، فافتراضُها لا يُطبَّق: {unknown}. "
        "خيارُ محرّرٍ بلا schema، أو كائنٌ مثل editor.minimap مفاتيحُه هي الإعدادات، لا يُصلحه ملفّ: احذفه أو اكتب مفتاحَه الفرعيّ. "
        "ومفتاحٌ مسجَّلٌ في ملفٍّ آخر (editorConfigurationSchema.ts مثلًا): أضف ملفَّه إلى REFERENCE_FILES في "
        "patches/manifest.py وإلى _REGISTRIES هنا")


@check("وضعُ الهاتف: قراءةُ خيارات المحرّر تطابق المنبع على خياراتٍ معروفة [T362]",
       subject="patches/core/mihrabPhone.ts", reads=[_EDITOR_OPTIONS])
def _editor_settings_table():
    settings = editor_settings(_text(_EDITOR_OPTIONS))
    expected = {
        "editor.fontSize": True,           # صنفٌ خاصّ، وschema فيه type
        "editor.glyphMargin": True,        # صنفٌ عامّ، وschema فيه وصفٌ وحده
        "editor.lineHeight": True,         # markdownDescription
        "editor.cursorWidth": True,        # markdownDescription
        "editor.wordWrap": True,
        "editor.wrappingIndent": True,
        "editor.minimap.enabled": True,    # مفتاحٌ فرعيٌّ لكائن
        "editor.minimap": False,           # الكائنُ نفسُه ليس إعدادًا
        "editor.padding": False,
        "editor.stickyScroll": False,
        "editor.lineDecorationsWidth": False,  # بلا schema
        "editor.lineNumbersMinChars": False,   # بلا schema
        "editor.suggest.showClasss": False,    # نصٌّ مقتبسٌ ليس مفتاحًا
        "editor.unicodeHighlight": False,      # كائنٌ مفاتيحُه ثوابت، وفي schema الفرعيّ type
        "editor.unicodeHighlight.nonBasicASCII": True,  # ‏[unicodeHighlightConfigKeys.nonBasicASCII]
    }
    wrong = {k: v for k, v in expected.items() if (k in settings) != v}
    assert not wrong, f"قراءةُ editorOptions.ts تخالف المنبع (المتوقَّع): {wrong}"
