# -*- coding: utf-8 -*-
"""كلُّ جزءٍ بعد `:has()` في ورقاتنا يسمّي صنفًا أو وسمًا، فلا يعيد المتصفّحُ حسابَ أنماط الشجرة كلِّها [T612].

المحدِّدُ `A:has(B) > :not(.c)` يصيب ما ليس له اسم، فلا يعرف Chromium أيَّ عنصرٍ يعيد حسابَه حين يتغيّر شيءٌ تحت القشرة،
فيعيدها كلَّها. قِيس في تطبيق أندرويد على محاكٍ وبرنامجٌ يطبع: ‏591 عنصرًا كلَّ مرّةٍ بقاعدتين كهذه في شريط العنوان، و130 بعد
تسمية الأجزاء. ويستوي أن تصيب القاعدةُ شيئًا أو لا: كانت لويندوز ولينكس، وأبطأت تطبيقَ أندرويد.

يقرأ `patches/**/*.css` كلَّها، ولا يرى ما في ملفّات `.patch` ولا أوراقَ الموقع في `site/` (مؤجَّل).
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.css_has_named_subject` (ثانية).
"""
import glob
import os
import re

from lint_checks._css import _css_rules_any_depth, _split_selector_list, _strip_css_comments
from lint_checks._framework import ROOT, _read, check

PATTERN = "patches/**/*.css"


def _parts(sel):
    """أجزاءُ المحدِّد بين روابطه (المسافة و`>` و`+` و`~`)، وما بين الأقواس لا يُقسَم."""
    out, depth, cur = [], 0, ""
    for ch in sel:
        depth += (ch in "([") - (ch in ")]")
        if depth == 0 and ch in " \t\n>+~":
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + ([cur] if cur else [])


def _args(part, name):
    """[ما بين قوسَي `name(…)`] في الجزء نفسِه لا في ما بين أقواس غيرِه، والباقي بلاها."""
    found, rest, i, depth = [], "", 0, 0
    while i < len(part):
        if depth == 0 and part.startswith(name + "(", i):
            j, inner = i + len(name) + 1, 1
            while inner and j < len(part):
                inner += (part[j] == "(") - (part[j] == ")")
                j += 1
            found.append(part[i + len(name) + 1:j - 1])
            i = j
        else:
            depth += (part[i] == "(") - (part[i] == ")")
            rest += part[i]
            i += 1
    return found, rest


def _named(part):
    """يسمّي الجزءُ صنفًا أو معرِّفًا أو وسمًا أو خاصّيّة، خارج `:not()` و`:has()`. و`:is()` بفروعها كلِّها."""
    for name in (":is", ":where"):
        found, part = _args(part, name)
        if any(all(_named(_parts(x)[-1]) for x in _split_selector_list(a)) for a in found):
            return True
    for name in (":not", ":has"):
        part = _args(part, name)[1]
    return bool(re.search(r"[.#\[]|^[a-zA-Z]", re.sub(r"::?[\w-]+(\([^()]*\))?", "", part)))


def _nameless_after_has(css):
    """[المحدِّد] لكلّ محدِّدٍ فيه جزءٌ بلا اسمٍ بعد جزءٍ فيه `:has()`."""
    bad = []
    for sel, _decls in _css_rules_any_depth(_strip_css_comments(css)):
        for one in _split_selector_list(sel):
            parts = _parts(one.strip())
            first = next((i for i, p in enumerate(parts) if ":has(" in p), None)
            if first is not None and not all(_named(p) for p in parts[first + 1:]):
                bad.append(" ".join(one.split()))
    return bad


@check("بعد ‏:has() يسمّي كلُّ جزءٍ صنفًا أو وسمًا: وإلّا أُعيد حسابُ أنماط الشجرة كلِّها [T612]",
       pattern=PATTERN)
def _css_has_named_subject():
    for sel, want in ((".a:has(.b) > :not(.c) { x: y }", 1), (".a:has(.b) > * { x: y }", 1), (".a:has(.b) > :hover > .c { x: y }", 1),
                      (".a:has(.b) > :is(.c, :not(.d)) { x: y }", 1), (".a:has(.b) > :has(.d :is(.c)) { x: y }", 1), ("@media (m) { .z, .a:has(.b) :not(.c)::before { x: y } }", 1),
                      (".a:has(> .b > :not(.c)) > .d:not(.e) { x: y }", 0), (".a > :not(.b) > .c:has(.d) { x: y }", 0),
                      (".a:has(.b) > :is(.c, .d)::before, .a:has(.b) li { x: y }", 0), ("/* .a:has(.b) > * { } */ .c { x: y }", 0)):
        got = len(_nameless_after_has(sel))
        assert got == want, f"الفحصُ نفسُه أخطأ في «{sel}»: {got} والمنتظر {want}"
    files = sorted(glob.glob(os.path.join(ROOT, "patches", "**", "*.css"), recursive=True))
    assert any(":has(" in _strip_css_comments(_read(f)) for f in files), "لا ‏:has() في أيّ ورقة: الفحصُ يقيس الهواء"
    bad = [os.path.relpath(f, ROOT).replace(os.sep, "/") + ": …" + s[-150:] for f in files for s in _nameless_after_has(_read(f))]
    assert not bad, "جزءٌ بلا صنفٍ بعد ‏:has()، فكلُّ تغيّرٍ تحت القشرة يعيد حسابَ أنماطها كلِّها — سمِّ ما تقصده بـ‏:is(.a, .b):\n       " + "\n       ".join(bad)
