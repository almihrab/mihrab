# -*- coding: utf-8 -*-
"""مطابِقُ أنماط `pattern=` وقياسُ المسارات بحالة أحرفها: ما تحتاجه نقطةُ الدخول للتحقّق من التصريحات ولـ`--where`،
وما تحتاجه قاعدةٌ تمشي ملفّاتِ نمطها (‏`rules/ci_workflows.py`).

مساعدٌ بلا فحوص، منقولٌ من نقطة الدخول كما هو [TST-04]. ويختبره tests/static/test_lint_framework.py عبر نقطة الدخول
(‏`lp._glob_re` و`lp._pattern_files`) لأنّها تستورده وتستعمله.
"""
import os
import re


# ‏حروفُ البدل في `pattern=`: ‏`*` و`?`، و`**` جزءًا كاملًا. الأقواسُ `[]` مرفوضةٌ في النمط: يفهمها `glob`
# ولا يفهمها مطابِقُ `--where`، فنمطٌ بها يجتاز التحقّقَ ثمّ لا يجده أحد.
_WILD = re.compile(r"[*?]")


def _glob_re(pattern):
    """نمطُ `pattern=` تعبيرًا نمطيًّا على مسارٍ بشرطةٍ مائلة: ‏`*` و`?` لا يعبران `/`، و`**` جزءًا كاملًا أيُّ عددٍ
    من المجلّدات (‏`a/**/b.md` صفرٌ منها أو أكثر، و`a/**` ما تحت `a` كلُّه) — و`**` داخل جزءٍ (‏`a/**.md`) يرفضه
    التحقّق. المطابِقُ الواحد للتحقّق (‏`_pattern_files`) ولـ`--where`."""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out))


def _exact_path(root, rel):
    """⇒ (النوع، المسار): ‏("file" أو "dir"، `rel`) إن وُجد **بحالة أحرفه**؛ و(None، المسارُ كما على القرص) إن وُجد
    بحالة أحرفٍ أخرى — ويندوز وماك لا يميّزانها، ولينكس في CI يميّز؛ و(None، None) إن غاب."""
    cur, real, exact = root, [], True
    for part in rel.split("/"):
        try:
            names = os.listdir(cur)
        except OSError:
            return None, None
        if part in names:
            hit = part
        else:
            other = [x for x in names if x.lower() == part.lower()]
            if len(other) != 1:
                return None, None
            hit, exact = other[0], False
        real.append(hit)
        cur = os.path.join(cur, hit)
    if not exact:
        return None, "/".join(real)
    return ("dir" if os.path.isdir(cur) else "file"), rel


def _missing(what, real):
    """سببُ غياب مسارٍ مصرَّحٍ به: بحالة أحرفٍ أخرى، أو غائبٌ حقًّا."""
    if real:
        return f"{what} موجودٌ باسم «{real}» — حالةُ الأحرف تختلف، ولينكس في CI يميّزها"
    return f"{what} غيرُ موجودٍ في المستودع — نُقل أو أُعيدت تسميتُه؟"


def _pattern_files(root, pattern):
    """⇒ (ملفّاتُ المستودع التي يطابقها `pattern` بحالة أحرفها، سببُ الرفض أو None). يُمشى من المجلّد الثابت قبل
    أوّل حرفِ بدل، وهو نفسُه يُقاس بحالة أحرفه، بلا `.git` و`.upstream` و`node_modules`. ويُمشى القرص لا ما أودعه
    git: ملفٌّ مولَّدٌ محلّيًّا يُحسب هنا ويغيب في CI، فالنمطُ يُكتب لملفّاتٍ مودَعة."""
    head = _WILD.split(pattern, 1)[0]
    fixed = head.rsplit("/", 1)[0] if "/" in head else ""
    if fixed:
        kind, real = _exact_path(root, fixed)
        if kind == "file":
            return [], f"مجلّدُه «{fixed}» ملفٌّ لا مجلّد"
        if kind != "dir":
            return [], _missing(f"مجلّدُه «{fixed}»", real)
    rx, out = _glob_re(pattern), []
    for d, dirs, files in os.walk(os.path.join(root, *fixed.split("/")) if fixed else root):
        dirs[:] = sorted(x for x in dirs if x not in (".git", ".upstream", "node_modules"))
        for f in files:
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
            if rx.fullmatch(rel):
                out.append(rel)
    return sorted(out), None
