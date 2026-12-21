# -*- coding: utf-8 -*-
"""بايثون يطبع نصًّا غيرَ ASCII يحوّل خرجَه إلى UTF-8، فلا يسقط على ويندوز بـUnicodeEncodeError [ENC-01].

الفحصُ يمشي `build/**/*.py` و`tests/bundle/**/*.py` و`patches/*.py` و`tests/apply/*.py`، والنمطُ يسمّي أوّلَها لأنّ
التصريحَ نمطٌ واحد، فـ`--where patches/apply.py` لا يسرده وإن مشاه (مؤجَّل: أن يقبل `pattern=` أنماطًا عدّة [TST-04]).

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.scripts_print_utf8` (ثانية).
"""
import glob
import os

from lint_checks._framework import ROOT, _read, check

PATTERN = "build/**/*.py"


# ── خرجُ UTF-8 [ENC-01] (من نقطة الدخول)
@check("سكربتاتُ البناء تطبع العربيّةَ بـUTF-8 لا بترميز الطرفيّة [ENC-01]",
       pattern=PATTERN)
def _scripts_print_utf8():
    """كلُّ بايثون في `build/` و`tests/bundle/` و`patches/` و`tests/apply/` يطبع نصًّا غيرَ ASCII يحوّل خرجَه إلى UTF-8.

    على ويندوز في CI خرجُ بايثون أنبوبٌ بترميز النظام (cp1252) لا يحمل العربيّة: سقط
    `build/lib/help_data.py` بعد أن كتب بياناته، فأسقط بناءَي ويندوز (#51) وماك ولينكس خضراء.
    والإصلاحُ في كلّ سكربت: ‏`reconfigure(encoding="utf-8")` — استدعاءً في الشيفرة لا كلمةً في تعليق.
    و`tests/bundle/` معها لأنّ L2 يُشغَّل على المنصّات الخمس. وما يرث التحويلَ باستيراد وحدةٍ
    (‏`tests/docs/`) لا يُفحَص ساكنًا هنا، بل تشغيلًا في `quick-windows`. و`patches/` (المنفِّذ) و`tests/apply/`
    (‏L1) يُشغَّلان من البناء والطرفيّة كذلك — ويُحلَّلان هنا، فخطأُ صياغةٍ فيهما يُحمِّر الفحص."""
    import ast as _ast

    def _reconfigures(tree):
        return any(isinstance(n, _ast.Call) and isinstance(n.func, _ast.Attribute)
                   and n.func.attr == "reconfigure"
                   and any(k.arg == "encoding" and isinstance(k.value, _ast.Constant)
                           and str(k.value.value).lower().replace("-", "") == "utf8" for k in n.keywords)
                   for n in _ast.walk(tree))
    files = sorted(glob.glob(os.path.join(ROOT, "build", "**", "*.py"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "tests", "bundle", "**", "*.py"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "patches", "*.py"))
                   + glob.glob(os.path.join(ROOT, "tests", "apply", "*.py")))
    assert files, "لا بايثون في build/ ولا tests/bundle/ — الفحصُ يقيس الهواء [ENC-01]"
    bad = []
    for f in files:
        src = _read(f)
        tree = _ast.parse(src)
        prints = any(isinstance(n, _ast.Call) and (
            (isinstance(n.func, _ast.Name) and n.func.id == "print")
            or (isinstance(n.func, _ast.Attribute) and n.func.attr == "write"))
            for n in _ast.walk(tree))
        arabic_text = any(isinstance(n, _ast.Constant) and isinstance(n.value, str)
                          and any(ord(ch) > 127 for ch in n.value) for n in _ast.walk(tree))
        if prints and arabic_text and not _reconfigures(tree):
            bad.append(os.path.relpath(f, ROOT).replace(os.sep, "/"))
    assert not bad, (
        "يطبع نصًّا غيرَ ASCII ولا يحوّل خرجَه إلى UTF-8: %s — على ويندوز يسقط بـUnicodeEncodeError. "
        "أضِف `for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding=\"utf-8\")` [ENC-01]" % "، ".join(bad))
