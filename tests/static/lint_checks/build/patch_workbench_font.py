# -*- coding: utf-8 -*-
"""فحصُ `build/patch_workbench_font.py` [AR-02]: وصلُ الخطّ بملفٍّ مجاور بعد البناء — ورقةٌ محزومةٌ بلا قاعدة Kawkab
تُفشِله لا تُتخطّى.

منقولٌ من css_layer.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_workbench_font` (ثانية)،
و`--where build/patch_workbench_font.py` يسرده.
"""
import os
import subprocess
import sys

from lint_checks._framework import BUILD, check


@check("وصلُ الخطّ بملفٍّ مجاور بعد البناء: ورقةٌ بلا قاعدة Kawkab تُفشِله لا تُتخطّى [AR-02]",
       subject="build/patch_workbench_font.py")
def _workbench_font_missing_rule_fatal():
    """‏patch_workbench_font.py يعمل على ناتج البناء: ورقةٌ محزومةٌ بلا قاعدة @font-face تعني أنّ خطوةَ
    shell_assets في المنفِّذ لم تحقنها. كان هذا «سقوطًا رشيقًا» يمرّ بخروجٍ صفر، فيُشحَن محرّرٌ بلا خطٍّ عربيّ
    أحاديّ العرض صامتًا (تنكسر المسطراتُ والتحديدُ الكتليّ). يُشغَّل المرقِّعُ على شجرةٍ مؤقّتةٍ بالحالتين."""
    import tempfile
    script = os.path.join(BUILD, "patch_workbench_font.py")
    sheet = os.path.join("out", "vs", "workbench", "workbench.desktop.main.css")
    with tempfile.TemporaryDirectory() as tmp:
        css = os.path.join(tmp, sheet)
        os.makedirs(os.path.dirname(css))
        with open(css, "w", encoding="utf-8") as f:
            f.write(".monaco-workbench{color:red}\n")
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "Kawkab Mono" in r.stderr and "shell_assets" in r.stderr, (
            f"ورقةٌ بلا قاعدة الخطّ لم توقف patch_workbench_font.py برسالةٍ تسمّي shell_assets "
            f"(rc={r.returncode}): {(r.stdout + r.stderr)[-300:]}")
        with open(css, encoding="utf-8") as f:
            assert f.read() == ".monaco-workbench{color:red}\n", "الورقةُ تغيّرت مع أنّ المرقِّع فشل"
        # ولا ورقةَ أصلًا: الرسالةُ الأخرى، لا خروجٌ صفر.
        os.remove(css)
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "لا ورقةَ أنماطٍ محزومة" in r.stderr, (
            f"شجرةٌ بلا ورقةٍ محزومة لم توقف المرقِّع برسالتها (rc={r.returncode}): {r.stderr[-300:]}")
