# -*- coding: utf-8 -*-
"""فحصُ `build/patch_menu_rtl.py`: قواعدُ القوائم اليمينيّة تعمل في كلّ متصفّح [T426].

المُرقِّعُ يُشغَّل على لقطة L1 ويُقرأ ما كتبه: محدِّدٌ لا يعرفه سفاري أو فايرفوكس يُسقط القاعدةَ كلَّها فيهما، بلا خطأ.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_menu_rtl` (ثانية)،
و`--where build/patch_menu_rtl.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import ROOT, _read, check

_MENU = ".monaco-menu.monaco-menu:dir(rtl) .monaco-action-bar.vertical"
_WANT = {
    _MENU: "direction: rtl; text-align: right;",
    f"{_MENU} .keybinding, {_MENU} .submenu-indicator": "text-align: left;",
    f"{_MENU} .submenu-indicator.codicon::before": "margin-left: -20px; margin-right: auto; transform: scaleX(-1);",
    f"{_MENU} .menu-item-check": "left: auto; right: 0;",
}


@check("قواعدُ القوائم اليمينيّة بمحدِّدٍ يعرفه سفاري وفايرفوكس، في الظلّ والضوء [T426]",
       subject="build/patch_menu_rtl.py", reads=["tests/apply/snapshot/src/vs/base/browser/ui/menu/menu.ts"])
def _menu_rtl_rules():
    tmp = tempfile.mkdtemp(prefix="mihrab-menu-")
    try:
        dst = os.path.join(tmp, "menu.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "base", "browser", "ui", "menu", "menu.ts"), dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_menu_rtl.py"), dst],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"المُرقِّعُ خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
        after = _read(dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert "? { horizontal: HorizontalDirection.Left," in after, "القائمةُ الفرعيّة لا تُفتح يسارًا في الواجهة اليمينيّة، والسهمُ يشير يسارًا [T426]"
    # من وسم المُرقِّع إلى إغلاق قالب النصّ: ما كتبه هو وحدَه.
    css = after[after.index("/* mihrab-rtl-menu-css"):]
    css = re.sub(r"/\*.*?\*/", "", css[:css.index("}`") + 1], flags=re.S)
    assert ":host-context" not in css, "قاعدةٌ فيها ‎:host-context‎: يُسقطها سفاري وفايرفوكس كلَّها [T426]"
    got = {" ".join(s.split()): " ".join(d.split()) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", css)}
    assert got == _WANT, f"قواعدُ القوائم {got} لا {_WANT} [T426]"
