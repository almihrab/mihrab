# -*- coding: utf-8 -*-
"""فحصُ `build/patch_menu_tokens.py`: المُرقِّعُ يبدّل الأرقامَ الأربعة في menu.ts بمتغيّراتٍ قيمتُها الافتراضيّةُ قيمةُ
المنبع، على لقطة L1.

منقولٌ من card.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_menu_tokens` (ثانية)،
و`--where build/patch_menu_tokens.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._patchers import _diff_lines
from lint_checks._framework import ROOT, _read, check


@check("متغيّراتُ القوائم: المُرقِّعُ يبدّل الأرقامَ الأربعة في menu.ts بمتغيّراتٍ قيمتُها الافتراضيّةُ قيمةُ المنبع",
       subject="build/patch_menu_tokens.py", reads=["tests/apply/snapshot/src/vs/base/browser/ui/menu/menu.ts"])
def _menu_tokens_output():
    """بلا ورقة الزجاج لا يتغيّر بكسل: ‏`24px` في موضعَي ارتفاع البند و`blur(12px)` يصيران متغيّراتٍ **افتراضُها هو
    نفسُه** — فلا أثرَ للرقعة في أيّ سمة. حارسٌ يقرأ ما كتبه المرقِّعُ لا أين وقعت مراسيه (درسُ القسم 2)."""
    import shutil
    import tempfile
    rel = "src/vs/base/browser/ui/menu/menu.ts"
    tmp = tempfile.mkdtemp(prefix="mihrab-menu-")
    try:
        dst = os.path.join(tmp, "menu.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *rel.split("/")), dst)
        before = _read(dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_menu_tokens.py"), dst],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"المُرقِّعُ خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
        after = _read(dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    dels, adds = _diff_lines(before, after)
    code = [re.sub(r"\s*/\* mihrab-menu-tokens \*/", "", a) for a in adds]
    assert sorted(dels) == sorted(["\theight: 24px;", "\theight: 24px;", "\t\t\tbackdrop-filter: blur(12px);",
                                   "\topacity: 0.7;"]), f"حُذف {dels}"
    assert sorted(code) == sorted(["\theight: var(--mihrab-menu-item-height, 24px);", "\theight: var(--mihrab-menu-item-height, 24px);",
                                   "\t\t\tbackdrop-filter: blur(var(--mihrab-menu-blur, 12px));",
                                   "\topacity: var(--mihrab-menu-keybinding-opacity, 0.7);",
                                   # ‏وقاعدةُ ظهور الاختصار وحده [T401]، بقيمة المنبع افتراضًا.
                                   ".monaco-menu .monaco-action-bar.vertical .keybinding {",
                                   "\tdisplay: var(--mihrab-menu-keybinding-display, inline-block);", "}", ""]), f"أُضيف {code}"
    assert all(a.isascii() for a in adds), "سطرٌ مُضافٌ غيرُ ASCII"
