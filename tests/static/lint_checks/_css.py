# -*- coding: utf-8 -*-
"""قراءةُ CSS ومحدِّداتُ الزجاج المشتركة بين L0-6 (طبقة CSS) وفجوة وبطاقة وL0-8 (سمتا محراب) [TST-04].
ومعها ورقةُ الزجاج مقسومةً عن كتلة النافذة الشفّافة (‏_glass_backdrop_split و_glass_body) لـL0-6 وبطاقة،
ويقرؤه حارسُ ورقة الزجاج (‏patches/mihrab_glass_css.py) ومساعدُه _glass.py، وحارسا ورقتَي الاتّجاه والهويّة.

مساعدٌ بلا فحوص: تستورده نقطةُ الدخول ما دام فيها قسمٌ يستعمله، ثمّ وحداتُ الموضوع حين تُنقَل.
منقولٌ من lint_patchers.py كما هو.
"""

import json
import os
import re

from lint_checks._framework import M, ROOT, _read


def _strip_css_comments(text):
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i:i + 2] == "/*":
            j = text.find("*/", i + 2)
            i = (j + 2) if j != -1 else n
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _glass_theme_classes():
    """أصنافُ سمتَي الزجاج كما يضعها VS Code على القشرة — **مشتقّةٌ لا منسوخة**.

    المنبعُ يبنيها في `colorThemeData.ts: toCSSSelector`: مُعرِّفُ الإضافة (`publisher.name`)
    ثمّ مسارُ ملفّ السمة بلا `./`، وكلُّ محرفٍ خارج `[_a-zA-Z0-9-]` يصير `-`. فاسمُ ملفٍّ
    يتغيّر، أو ناشرٌ يتغيّر، يغيّر الصنفَ — والمحدِّدُ القديم يبقى صالحًا نحويًّا ولا يطابق شيئًا.
    """
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    ext_id = pkg["publisher"] + "." + pkg["name"]
    out = {}
    for t in pkg["contributes"]["themes"]:
        path = t["path"][2:] if t["path"].startswith("./") else t["path"]
        if os.path.basename(path) in M.GLASS_THEME_FILES:
            cls = re.sub(r"[^_a-zA-Z0-9-]", "-", ext_id + "-" + path)
            # وفرعُ البادئة: صنفٌ يبدأ برقمٍ أو `-` يُسبَق بـ`_` (‏toCSSSelector) — لا يقع لنا اليوم.
            out[os.path.basename(path)] = "_" + cls if re.match(r"[0-9-]", cls) else cls
    missing = set(M.GLASS_THEME_FILES) - set(out)
    assert not missing, f"سمةُ زجاجٍ معلَنةٌ في المانيفست وغائبةٌ عن package.json: {sorted(missing)}"
    return out


def _css_rules_any_depth(body):
    """(محدّد، متن) لكلّ قاعدةٍ عاديّةٍ في أيّ عمق — قواعدُ الزجاج داخل `@supports`/`@media`."""
    rules, stack, buf = [], [], []
    for ch in body:
        if ch == "{":
            stack.append(("".join(buf).strip(), len(rules)))
            buf = []
        elif ch == "}":
            sel, _ = stack.pop()
            if sel and not sel.startswith("@"):
                rules.append((sel, "".join(buf)))
            buf = []
        else:
            buf.append(ch)
    return rules


def _css_rules_in_context(body):
    """(محدّد، متن، [مقدّماتُ الكتل المحيطة من الخارج]) لكلّ قاعدةٍ عاديّة — ليُعرف أهي داخل بوّابة الزجاج أم خارجها."""
    rules, stack, buf = [], [], []
    for ch in body:
        if ch == "{":
            stack.append(" ".join("".join(buf).split()))
            buf = []
        elif ch == "}":
            sel = stack.pop()
            if sel and not sel.startswith("@"):
                rules.append((sel, "".join(buf), [x for x in stack if x.startswith("@")]))
            buf = []
        else:
            buf.append(ch)
    return rules


# ما يقوم بلا زجاج: ارتفاعُ شريط الحالة من الشيفرة (‏.mihrab-statusbar-card) لا من الزجاج، فشكلُه وإزاحةُ الإشعارات فوقه
# خارج البوّابة (مراجعةُ الشيفرة: بلا زجاجٍ كان كتلةً ‎38px‎). بادئتُها السمتان والفجوة بلا صنف الزجاج، وذيولُها هذه بعينها.
_SHAPE_GATE = (".monaco-workbench.floating-panels:is(.mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json, "
               ".mihrab-mihrab-themes-themes-mihrab-light-color-theme-json):not(.modern-ui-compact)")
_SHAPE_TAILS = (" .part.statusbar.mihrab-statusbar-card",
                ":not(.nostatusbar):has(.part.statusbar.mihrab-statusbar-card) > .notifications-toasts:not(.top-right)",
                ":not(.nostatusbar):has(.part.statusbar.mihrab-statusbar-card) > .notifications-center:not(.top-right)",
                # ولا منقارَ فوق بند الحالة: المركزُ فوق الحبّة بفجوة فيبقى نتوءًا معلَّقًا (مراجعةُ التجربة).
                " .part.statusbar.mihrab-statusbar-card > .items-container > .statusbar-item.has-beak > .status-bar-item-beak-container")


def _is_shape_rule(part):
    part = " ".join(part.split())
    return part.startswith(_SHAPE_GATE) and part[len(_SHAPE_GATE):] in _SHAPE_TAILS


def _split_selector_list(sel):
    """فاصلةٌ في المستوى الأعلى وحده: `:is(a, b)` جزءٌ واحدٌ لا جزءان."""
    parts, depth, cur = [], 0, []
    for ch in sel:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return [p for p in parts if p]


def _css_decls(decls):
    """(خاصّيّة، قيمة) لكلّ إعلانٍ في متنٍ واحد (القيمُ قد تحمل `;` داخل `url()`… لا عندنا)."""
    out = []
    for d in decls.split(";"):
        if ":" in d:
            k, v = d.split(":", 1)
            out.append((k.strip().lower(), " ".join(v.split()).strip()))
    return out


BACKDROP_QUERY = "@container style(--mihrab-window-backdrop: clear) or style(--mihrab-window-backdrop: blur)"


def _glass_backdrop_split():
    """ورقةُ الزجاج بلا تعليقاتٍ قسمين [AC-05]: النافذةُ المُصمَتة (كلُّ شيءٍ إلّا كتلةَ ‏`@container style(--mihrab-window-backdrop…)`)،
    وجسمُ تلك الكتلة. حرّاسُ التباين تقيس المُصمَتةَ كما كانت، وحارسُ النافذة الشفّافة (‏_glass_window_backdrop) يقيس
    الكتلةَ بأرضيّاتها فوق الأسود والأبيض — وإلّا عدّت الحرّاسُ تعريفَي الكثافة اثنين فلم تدرِ أيَّهما تقيس."""
    body = _strip_css_comments(_read(os.path.join(ROOT, M.GLASS_CSS)))
    i = body.find(BACKDROP_QUERY)
    if i < 0:
        return body, None
    assert body.count(BACKDROP_QUERY) == 1, f"كتلةُ النافذة الشفّافة مكرَّرة في {M.GLASS_CSS}"
    open_ = body.index("{", i)
    depth, j = 0, open_
    while True:
        depth += {"{": 1, "}": -1}.get(body[j], 0)
        if depth == 0:
            break
        j += 1
    return body[:i] + body[j + 1:], body[open_ + 1:j]


def _glass_body():
    """ورقةُ الزجاج بلا تعليقاتٍ كما تُرسَم في نافذةٍ مُصمَتة (بلا كتلة النافذة الشفّافة)."""
    return _glass_backdrop_split()[0]


# ‏منقولان من css_layer.py [TST-04]: يقرؤهما حارسُ الزجاج وقيمُه.
def _strip_not(selector):
    """يحذف `:not(…)` بما فيها: صنفٌ داخلها **نفيٌ** لا شرط — `.x:not(.gate)` خارج البوّابة."""
    out, i = [], 0
    while i < len(selector):
        if selector.startswith(":not(", i):
            depth, i = 1, i + 5
            while i < len(selector) and depth:
                depth += {"(": 1, ")": -1}.get(selector[i], 0)
                i += 1
            continue
        out.append(selector[i])
        i += 1
    return "".join(out)


def _has_class(selector, cls):
    """الصنفُ نفسُه لا بادئتُه: `.modern-ui-frosted-glass-x` ليس `.modern-ui-frosted-glass`."""
    return re.search(r"\." + re.escape(cls) + r"(?![\w-])", selector) is not None


# ‏منقولٌ من css_layer.py [TST-04]: يقرؤه حارسا ورقتَي الهويّة والاتّجاه (‏patches/) وحارسُ الحقن (‏build/patch_workbench_rtl.py).
# أصنافُ الهويّة المحقونة — من المانيفست لا نسخةً محلّيّة [VA-05].
IDENTITY_CLASSES = M.IDENTITY_CLASSES
