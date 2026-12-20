# -*- coding: utf-8 -*-
"""محلِّلُ عمق الكتل في سكربت bash، المشترك بين L0-7 وL0-15 [SRC-01]، و`_posix` لمسارات PATH في bash، و`_sh_block`
و`_sh_expand` لكتلةٍ بين علامتين ومتغيّرِ حلقتها [TST-04].

مساعدٌ بلا فحوص: تستورده نقطةُ الدخول ما دام فيها قسمٌ يستعمله، ثمّ وحداتُ الموضوع حين تُنقَل. و`_posix` تستورده
مرآتا build.sh وprepare.sh، و`_sh_block` مرآتا build.sh وpatch_bundle_extensions.py، و`_sh_expand` المساعدُ
`_brand_stage.py` ومرآةُ الحقن. منقولٌ من نقطة الدخول كما هو، وأخذ `_sh_block` وسيطَي `src` و`fix` لرسالته.
"""

import re


# ── عمقُ الكتل في سكربت bash [SRC-01] ──
# سطرُ نسخٍ داخلَ `if false; then … fi` أو داخلَ دالّةٍ لا تُنادى نصُّه سليمٌ وأثرُه غائب، وكلُّ
# فحصٍ يقرأ سطرًا سطرًا يراه أخضر. فيُحسَب لكلّ سطرٍ عمقُه في الكتل: `if`/`for`/`while`/`until`/
# `case`/`select`/`{` و`(` القوقعة الفرعيّة في موضع الأمر تفتح، و`fi`/`done`/`esac`/`}`/`)`
# تُغلق، ولكلّ سطرٍ «صاحبُه»: الكتلةُ الأعمق المفتوحة عنده. وما بين علامات الاقتباس (ومنه
# `$'…'` و`$(…)` و`${…}` متداخلةً) والتعليقاتُ يُطمَس على الملفّ كلِّه — الاقتباسُ يعبر الأسطر:
# `"$(…\` ثمّ `…)" || {` — وأجسامُ الـheredoc تُتخطّى، والمصفوفاتُ و`[[ ( ) ]]` سياقٌ بلا أوامر.
# والمحلِّلُ تقريبٌ لا bash: **شاهدُه أن ينتهي الملفُّ على عمقِ صفرٍ لا يهبط تحته** — وإلّا
# فهو أعمى ويقول ذلك. قِيس: ‏build.sh والقالبُ المحقون وأربعةٌ وخمسون سكربتًا (لنا ولـVSCodium)
# تنتهي كلُّها على صفر، وtest_sh_blocks.py يقيسه على كلّ صيغةٍ أخطأ فيها.
# **حدّان معلَنان**، ولا يمرّ أيٌّ منهما صامتًا (يختلّ التوازنُ فيحمرّ الحارسُ «أعمى»): ‏`case`
# داخل `$( … )`، على سطرٍ واحدٍ أو أكثر (`$(case $x in a) …;; esac)`)، يُغلق `$(` عند أوّل `)` من
# أنماطه، والنمطُ المقوَّس `(a)` يسلم؛ والتنفيذُ بعلامة `` ` `` لا يُقرأ سياقًا: ‏`)` فيه يُعدّ كودًا.
_SH_OPENERS = {"if", "for", "while", "until", "case", "select", "{"}
_SH_CLOSERS = {"fi", "done", "esac", "}"}
# كلماتٌ يليها موضعُ أمر — **إن وقعت هي في موضع أمر**: ‏`echo then fi` وسيطان لا كلمتان محجوزتان.
# و`if`/`while`/`until` منها: ما بعدها قائمةُ أوامر (‏`if { …; }; then`). أمّا `(` والفواصلُ
# (`;` و`&&` و`||` و`|` و`&`) فتُعيد موضعَ الأمر في المعالجة نفسِها قبل أن تُسأل هذه المجموعة، فلا
# تُكتَب فيها — وكلُّ كلمةٍ هنا لها حالةٌ في test_sh_blocks.py تحمرّ إن حُذفت.
_SH_LEADERS = {"{", "if", "while", "until", "then", "do", "else", "elif", "!", "time"}
_SH_HEREDOC_AT = re.compile(r'<<(-?)[ \t]*(?:([\'"])([A-Za-z_][A-Za-z0-9_]*)\2|\\?([A-Za-z_][A-Za-z0-9_]*))')
_SH_HEREDOC_BODY = "\x01"   # علامةُ سطرٍ من جسم heredoc (أو سطرِ ختامه) في الناتج المطموس


def _sh_blank(text):
    """يُبقي كودَ المستوى الأعلى ويطمس ما سواه، ويحفظ الأسطر. سطرُ جسمِ heredoc يصير `\\x01`.

    سياقاتٌ في مكدّس: `'` و`$'` و`"` و`$(` و`${` و`(` داخل `$(`. والـheredoc يُكشَف في الكود
    وحده (المستوى الأعلى أو داخل `$(…)`)، وجسمُه يُتخطّى سطرًا سطرًا فلا يمسّ المكدّس.
    """
    out, stack, i, n = [], [], 0, len(text)
    pending = []                       # [(الخاتمة، أبشرطة)] لِما فُتح في السطر الجاري
    while i < n:
        ch = text[i]
        top = stack[-1] if stack else None
        if ch == "\n":
            out.append("\n")
            i += 1
            for term, dash in pending:  # أجسامُ الـheredoc بالترتيب
                while i < n:
                    j = text.find("\n", i)
                    j = n if j < 0 else j
                    line = text[i:j]
                    line = line[:-1] if line.endswith("\r") else line
                    out.append(_SH_HEREDOC_BODY + ("\n" if j < n else ""))
                    i = j + 1
                    if (line.lstrip("\t") if dash else line) == term:
                        break
            pending = []
            continue
        if top == "'":
            if ch == "'":
                stack.pop()
            out.append("x")
            i += 1
            continue
        if top == "$'":
            if ch == "\\" and i + 1 < n and text[i + 1] != "\n":
                out.append("xx")
                i += 2
                continue
            if ch == "'":
                stack.pop()
            out.append("x")
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            out.append(("x" if stack else " ") + ("\n" if text[i + 1] == "\n" else ("x" if stack else " ")))
            i += 2
            continue
        if top == '"':
            if ch == '"':
                stack.pop()
                out.append("x")
            elif text.startswith("$(", i) or text.startswith("${", i):
                stack.append(text[i:i + 2])
                out.append("xx")
                i += 2
                continue
            else:
                out.append("x")
            i += 1
            continue
        if top == "${":
            if ch == "}":
                stack.pop()
                out.append("x")
            elif ch in "'\"":
                stack.append(ch)
                out.append("x")
            elif text.startswith("$(", i) or text.startswith("${", i):
                stack.append(text[i:i + 2])
                out.append("xx")
                i += 2
                continue
            else:
                out.append("x")
            i += 1
            continue
        # كود: المستوى الأعلى (يُبقى) أو داخل `$(…)` (يُطمَس)
        keep = not stack
        if text.startswith("$((", i):                 # حسابٌ: `<<` فيه إزاحةٌ لا heredoc
            stack += ["$((", "("]
            out.append("xxx")
            i += 3
            continue
        if text.startswith("<<", i) and not text.startswith("<<<", i) and "$((" not in stack:
            m = _SH_HEREDOC_AT.match(text, i)
            if m:
                pending.append((m.group(3) or m.group(4), bool(m.group(1))))
                out.append((m.group(0) if keep else "x" * len(m.group(0))).replace("'", "x").replace('"', "x"))
                i = m.end()
                continue
            out.append("<<" if keep else "xx")
            i += 2
            continue
        if text.startswith("$'", i):
            stack.append("$'")
            out.append("$'" if keep else "xx")
            i += 2
            continue
        if ch in "'\"":
            stack.append(ch)
            out.append(ch if keep else "x")
        elif text.startswith("$(", i) or text.startswith("${", i):
            stack.append(text[i:i + 2])
            out.append("xx")
            i += 2
            continue
        elif ch == "(" and top in ("$(", "(", "$(("):
            stack.append("(")
            out.append("x")
        elif ch == ")" and top in ("$(", "(", "$(("):
            stack.pop()
            out.append("x")
        elif ch == "#" and (i == 0 or text[i - 1] in " \t;\n(|&"):
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
            continue
        else:
            out.append(ch if keep else "x")
        i += 1
    return "".join(out)


def _sh_block_info(text):
    """⇒ (عمقُ النهاية، [عمقُ كلّ سطرٍ أو None في heredoc]، أوّلُ سطرٍ هبط تحت الصفر،
    [صاحبُ كلّ سطر: فهرسُ سطرِ الكتلة الأعمق المفتوحة عند بدايته، أو None]).

    المكدّسُ عناصرُه (النوع، فهرسُ السطر). النوعُ `arr` سياقُ أقواسٍ لا أوامرَ فيه (مصفوفة،
    `[[ ( … ) ]]`، `<(…)`)، فلا تُعدّ كلماتُه فاتحةً ولا خاتمة.
    """
    raw_lines = text.split(chr(10))
    code_lines = _sh_blank(text).split(chr(10))
    stack, depths, owners, first_neg = [], [], [], None
    cont, cmdpos = False, True
    tok = re.compile(r';;&?|;&|;|&&|\|\||\||&|\(|\)|[^\s;&|()]+')
    for n, (raw, code) in enumerate(zip(raw_lines, code_lines)):
        if code.startswith(_SH_HEREDOC_BODY):
            depths.append(None)
            owners.append(None)
            continue
        depths.append(len(stack))
        owners.append(stack[-1][1] if stack else None)
        if not cont:
            cmdpos = not (stack and stack[-1][0] == "arr")
        expect_fname = False
        toks = tok.findall(code)
        for k, w in enumerate(toks):
            top = stack[-1][0] if stack else None
            in_arr = top == "arr"
            if expect_fname:                       # `function NAME` ثمّ `()` اختياريّ ثمّ الجسم
                expect_fname = False
                cmdpos = True
                continue
            if w in (";", ";;", ";;&", ";&", "&&", "||", "|", "&"):
                cmdpos = not in_arr
                continue
            if w == "(":
                if k + 1 < len(toks) and toks[k + 1] == ")":      # `name() {`
                    continue
                if top == "case":                                  # `(pat)` في case
                    stack.append(("pat", n))
                else:
                    stack.append(("(" if (cmdpos and not in_arr) else "arr", n))
                continue
            if w == ")":
                if k > 0 and toks[k - 1] == "(":
                    cmdpos = True
                    continue
                if top in ("(", "arr", "pat"):
                    stack.pop()
                    cmdpos = top == "pat"                          # بعد `(pat)` يبدأ أمر
                elif top == "case":                                # `pat)`
                    cmdpos = True
                elif first_neg is None:
                    first_neg = n + 1
                continue
            if cmdpos and not in_arr:
                if w == "function":
                    expect_fname = True
                    continue
                if w in _SH_OPENERS:
                    stack.append((w, n))
                elif w in _SH_CLOSERS:
                    if stack and stack[-1][0] not in ("(", "arr", "pat"):
                        stack.pop()
                    elif first_neg is None:
                        first_neg = n + 1
            cmdpos = cmdpos and (w in _SH_LEADERS) and not in_arr
        # سطرٌ ينتهي بشرطةٍ مائلةٍ في الكود (لا في اقتباس) يكمل الأمرَ في التالي: لا موضعَ أمرٍ جديد.
        r = raw.rstrip(chr(13))
        cont = (r.endswith("\\") and (len(r) - len(r.rstrip("\\"))) % 2 == 1
                and code.rstrip(chr(13))[-1:] == " ")
    end = len(stack) if first_neg is None else -1
    return end, depths, first_neg, owners


def _sh_block_depths(text):
    """⇒ (عمقُ النهاية، [عمقُ كلّ سطرٍ أو None]، أوّلُ سطرٍ هبط تحت الصفر) — كما كان."""
    end, depths, neg, _owners = _sh_block_info(text)
    return end, depths, neg


# ── مسارٌ لـPATH في bash، يستعمله حارسا prepare.sh وكتلة رقم الإصدار (من نقطة الدخول) [TST-04]
def _posix(p):
    """مسارٌ لـPATH في bash: على ويندوز ‏`C:/x` ⇒ ‏`/c/x` (فاصلُ PATH هناك `:` لا يحتمل حرفَ القرص)."""
    p = p.replace("\\", "/")
    return ("/" + p[0].lower() + p[2:]) if len(p) > 1 and p[1] == ":" else p


# ── كتلةٌ بين علامتين، وتوسيعُ متغيّر الحلقة (من نقطة الدخول) [TST-04]
def _sh_block(text, start, end, src, fix):
    """أسطرُ كتلة صدفةٍ بين علامتين، بلا أسطر التعليق، وأسطرُ الاستمرار (‎\\‎) مضمومة. ‏`src` الملفُّ المقروء
    و`fix` موضعُ العلامتين في الفحوص، لتقول الرسالةُ أين يُصلَح غيابُ علامة."""
    assert start in text, f"علامةُ بداية الكتلة «{start}» غائبة من {src} — أعِد السطر، أو حدِّث العلامةَ في {fix}"
    a = text.index(start)
    assert end in text[a:], f"علامةُ نهاية الكتلة «{end}» غائبة بعد «{start}» في {src} — أعِد السطر، أو حدِّث العلامةَ في {fix}"
    raw = text[a:text.index(end, a)].replace("\\\n", " ")
    return [ln for ln in raw.splitlines() if not ln.lstrip().startswith("#")]


def _sh_expand(loops, *parts):
    """يوسّع متغيّرَ الحلقة نفسَه في الأجزاء معًا (المصدرُ والوجهةُ من التكرار نفسِه)."""
    import re
    joined = "\x00".join(parts)
    m = re.search(r"\$\{?(\w+)\}?", joined)
    if not m:
        return [tuple(parts)]
    var = m.group(1)
    assert var in loops, f"المتغيّر ${var} في {parts} بلا حلقة for معروفة"
    pat = re.compile(r"\$\{?" + var + r"\}?(?!\w)")
    return [x for v in loops[var] for x in _sh_expand(loops, *pat.sub(v, joined).split("\x00"))]
