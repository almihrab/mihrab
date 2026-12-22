# -*- coding: utf-8 -*-
"""فحصُ `build/patch_aux_window_dir.py` [T168]: المُرقِّعُ يضيف `'dir'` إلى ما يُنسخ من حاوية المنضدة إلى النافذة
المنفصلة، على لقطة L1، ولا يمسّ سطرَي `<html>` و`<body>` قبله.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_aux_window_dir` (نحو ثانية)،
و`--where build/patch_aux_window_dir.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, check

_REL = "src/vs/workbench/services/auxiliaryWindow/browser/auxiliaryWindowService.ts"
_UPSTREAM = ("\t\tdisposables.add(trackAttributes(this.layoutService.mainContainer, container, ['class']));"
             " // only class attribute")
_WANT = "\t\tdisposables.add(trackAttributes(this.layoutService.mainContainer, container, ['class', 'dir']));"
_TAG = " /* mihrab-aux-dir */"
_COMMENT = "\t\t// Mihrab [T168]: copy dir too, so rules keyed on .monaco-workbench[dir=\"rtl\"] reach detached windows."


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_aux_window_dir.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _aux_dir_errors(before, after):
    """ما يخالف العقدَ في فرق المُرقِّع: يُحذف سطرُ المنبع وحده، ويُضاف تعليقٌ وسطرُ النسخ بـ`['class', 'dir']` موسومًا.
    يقرأ ما كتبه المرقِّع لا أين وقعت مرساته — فيمسك سطرَ `<html>` أو `<body>` مبدَّلًا، أو `dir` وحده بلا `class`،
    أو وسمًا بلا تبديل."""
    errs = []
    dels, adds = _diff_lines(before, after)
    if dels != [_UPSTREAM]:
        errs.append(f"حُذف {dels[:3]} لا سطرُ نسخ أصناف المنضدة وحده")
    # المضافُ قائمةٌ دقيقة: التعليقُ ثمّ السطرُ الموسوم — لا يمرّ تعليقٌ زائدٌ في موضعٍ آخر.
    if adds != [_COMMENT, _WANT + _TAG]:
        errs.append(f"السطرُ بعد الرقعة {adds[:3]} لا نسخُ ['class', 'dir'] موسومًا بتعليقه")
    if after.count("['class', 'dir']") != 1:
        errs.append("['class', 'dir'] ليس مرّةً واحدة")
    return errs


@check("النافذةُ المنفصلة تأخذ اتّجاهَ المنضدة: المُرقِّعُ يضيف 'dir' إلى ما يُنسخ من حاويتها، ويُعيد التشغيلَ بلا أثر [T168]",
       subject="build/patch_aux_window_dir.py", reads=["tests/apply/snapshot/" + _REL])
def _aux_dir_output():
    """حاويةُ المنضدة في النافذة المنفصلة تُنسخ إليها الأصنافُ وحدها، فلا تبلغها قواعدُ `.monaco-workbench[dir="rtl"]`
    (قِيس: شريطُ أدوات عنوانها عند 223 إلى 230 ملاصقًا لمركز الأوامر). والفحصُ يُشغِّل المرقِّعَ على اللقطة مرّتين ويقرأ الفرق، ثمّ
    على CRLF، ثمّ على ملفٍّ بالسطر مكرَّرًا ثمّ بلا السطر فيجب أن يفشل صراحةً والملفُّ كما هو."""
    tmp = tempfile.mkdtemp(prefix="mihrab-aux-dir-")
    try:
        dst = os.path.join(tmp, "auxiliaryWindowService.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        assert before.count(_UPSTREAM + "\n") == 1, "سطرُ نسخ أصناف المنضدة في اللقطة ليس كما يفترضه الفحص (تغيّر المنبع؟)"
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        errs = _aux_dir_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        dup = before + _UPSTREAM + "\n"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(dup)
        rc, msg = _run(dst)
        assert rc != 0 and _read(dst) == dup, f"المُرقِّعُ مرّ والسطرُ مكرَّر ({rc}): {msg[:200]}"
        gone = before.replace(_UPSTREAM, _UPSTREAM.replace("['class']", "['clas']"))
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(gone)
        rc, msg = _run(dst)
        assert rc != 0 and _read(dst) == gone, f"المُرقِّعُ مرّ بلا مرساة ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # اختبارُ الحكم: سلبيّاتٌ تُبنى من اللقطة نفسِها، ولكلٍّ الحكمُ الذي يجب أن يمسكها — فإن سقط حكمٌ احمرّت سلبيّتُه.
    body = "\t\tdisposables.add(trackAttributes(mainWindow.document.body, auxiliaryWindow.document.body));"
    for label, bad, want in [
        ("dir وحده بلا class", before.replace(_UPSTREAM, _WANT.replace("['class', 'dir']", "['dir']") + _TAG),
         "لا نسخُ ['class', 'dir'] موسومًا"),
        ("وسمٌ بلا تبديل", before.replace(_UPSTREAM, _UPSTREAM + _TAG), "لا نسخُ ['class', 'dir'] موسومًا"),
        ("سطرُ body بُدِّل لا سطرُ الحاوية", before.replace(body, body.replace("));", ", ['class', 'dir']));") + _TAG),
         "لا سطرُ نسخ أصناف المنضدة وحده"),
        ("سطرٌ آخرُ حُذف", after.replace(body + "\n", "", 1), "لا سطرُ نسخ أصناف المنضدة وحده"),
        ("تعليقٌ زائدٌ في موضعٍ آخر", after.replace(body + "\n", body + "\n\t\t// extra\n", 1),
         "لا نسخُ ['class', 'dir'] موسومًا"),
        ("['class', 'dir'] مرّةً ثانيةً في تعليق", after.replace(body + "\n", body + "\n\t\t// ['class', 'dir']\n", 1),
         "['class', 'dir'] ليس مرّةً واحدة"),
    ]:
        assert bad != before and bad != after, f"اختبارُ الحكم «{label}» لم يغيّر شيئًا"
        errs = _aux_dir_errors(before, bad)
        assert any(want in e for e in errs), f"الفحصُ لم يمسك «{label}» بحكم «{want}» (أحكامُه: {errs})"


_DOM = "src/vs/base/browser/dom.ts"
_COPY_FIRST = ("export function trackAttributes(from: Element, to: Element, filter?: string[]): IDisposable {\n"
               "\tcopyAttributes(from, to, filter);")


@check("trackAttributes تنسخ القيمةَ أوّلَ مرّة، والرئيسيّةُ تضع dir قبل أيّ نافذة: معنى الرقعة مثبَّتٌ بعقدٍ وبمرساة patch_workbench_rtl [T168]",
       subject="build/patch_aux_window_dir.py",
       reads=["patches/manifest.py", "tests/apply/snapshot/" + _DOM, "build/patch_workbench_rtl.py"])
def _aux_dir_meaning():
    """الرقعةُ تضيف اسمًا إلى المرشِّح، فمعناها قائمٌ على شيئين خارجها: أنّ `trackAttributes` تنسخ القيمةَ الحاليّةَ أوّلًا
    (لو تابعت التغيّرَ وحده لما بلغ النافذةَ `dir` وُضع قبل فتحها)، وأنّ patch_workbench_rtl.py يضع `dir` على حاوية المنضدة
    نفسِها (‏`this.mainContainer`) لا على عنصرٍ آخر. الأوّلُ عقدٌ على dom.ts، والثاني يُقرأ من المرقِّع."""
    errs = []
    pinned = [n for rel, n, why in M.UPSTREAM_CONTRACTS if rel == _DOM and "[T168]" in why]
    if not any(_COPY_FIRST in n for n in pinned):
        errs.append("لا عقدَ [T168] في UPSTREAM_CONTRACTS على dom.ts يثبت أنّ trackAttributes تنسخ أوّلًا")
    src = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_DOM.split("/")))
    if src.count(_COPY_FIRST) != 1:
        errs.append(f"trackAttributes في dom.ts وقعت {src.count(_COPY_FIRST)} مرّةً بهذا الشكل لا مرّةً واحدة — تغيّر المنبع")
    rtl = _read(os.path.join(ROOT, "build", "patch_workbench_rtl.py"))
    if not re.search(r"this\.mainContainer\.setAttribute\('dir', 'rtl'\)", rtl):
        errs.append("patch_workbench_rtl.py لم يعد يضع dir على this.mainContainer — فلا شيءَ يُنسخ إلى النافذة المنفصلة")
    assert not errs, "؛ ".join(errs)
