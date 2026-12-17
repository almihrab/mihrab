# -*- coding: utf-8 -*-
"""فحصُ `build/dev_sync.py`: مزامنةُ التطوير تطبّق الطبقةَ الثالثة بمنفِّذ البناء بوضع dev، وتتوقّف إن فشل [L3-03].

منقولٌ من apply_plan.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.dev_sync` (ثانية)،
و`--where build/dev_sync.py` يسرده.
"""
import contextlib
import importlib.util
import io
import os
import re
import shutil
import sys
import tempfile
import types

from lint_checks._apply import _Fake, _GIT_ISOLATED, _apply_mod, _diff_repo, _env, _rmtree
from lint_checks._framework import BUILD, check


def _dev_sync_mod():
    """‏`build/dev_sync.py` محمَّلًا بلا `__pycache__`، ومسارُ الاستيراد كما كان بعده (يُدرج build/lib)."""
    saved_path, saved_dwb = list(sys.path), sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_dev_sync_l3", os.path.join(BUILD, "dev_sync.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path[:] = saved_path
        sys.dont_write_bytecode = saved_dwb


@check("مزامنةُ التطوير (‏dev_sync.py) تطبّق الطبقةَ الثالثة بمنفِّذ البناء بوضع dev، وتتوقّف إن فشل [L3-03]",
       subject="build/dev_sync.py", reads=["patches/apply.py"])
def _dev_sync_uses_executor():
    # سلوكيّ لا نصّيّ: dev_sync نفسُه على شجرةٍ وهميّة، بخطّةٍ فيها مرقِّعان ورقعةٌ مطبَّقةٌ سلفًا وأصولُ القشرة.
    # الرقعةُ المطبَّقة تفرّق الوضعين (‏build يفشل بها)، والخطُّ المقدَّم إلى الورقة لا يكتبه إلّا المنفِّذ.
    # والترتيبُ (مرقِّعٌ، رقعةٌ، مرقِّعٌ، قشرة) لا يحفظه فرزٌ بالنوع، ومرقِّعُ xterm فيه كي لا يُرشَّح بمساره.
    DS = _dev_sync_mod()
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-devsync-")
    saved = {k: getattr(DS, k) for k in ("M", "ROOT", "apply_layer3", "sync_assets", "sync_extensions", "sync_product")}
    saved_argv = list(sys.argv)
    try:
        f = _Fake(tmp)
        patch = _diff_repo(f)
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"تهيئةُ الفحص: الرقعةُ لم تُطبَّق على الشجرة الوهميّة:\n{out}"
        shutil.copyfile(os.path.join(f.root, "build", "patch_b.py"), os.path.join(f.root, "build", "patch_xterm_bidi.py"))
        xterm_pkg = os.path.join(f.tree, "node_modules", "@xterm", "xterm", "package.json")
        os.makedirs(os.path.dirname(xterm_pkg))
        with open(xterm_pkg, "w", encoding="utf-8") as h:
            h.write("{}")
        plan = [("patcher", "build/patch_a.py", "."), ("diff", patch, None),
                ("patcher", "build/patch_xterm_bidi.py", "."), ("shell", "shell_assets", None)]
        DS.M = types.SimpleNamespace(**vars(f.m), APPLY_STEPS=list(plan))
        DS.ROOT = f.root
        buf = io.StringIO()
        with _env(FAKE_LOG=f.log, MIHRAB_ARABIC_FONT=None, **_GIT_ISOLATED), contextlib.redirect_stdout(buf), \
                contextlib.redirect_stderr(buf):
            rc = DS.apply_layer3(f.tree)
        out = buf.getvalue()
        assert rc == 0, (f"dev_sync لم يطبّق الطبقةَ الثالثة بوضع dev على شجرةٍ مُزامَنةٍ سلفًا (rc={rc}) — "
                         f"apply_layer3 يستدعي ‏apply.run(list(M.APPLY_STEPS), M, ROOT, up, \"dev\"):\n{out}")
        ran = re.findall(r"^محراب: \d\d/(\d\d) [^:]+: (\S+)", out, re.M)
        assert ran == [(f"{len(plan):02d}", path) for _k, path, _a in plan], (
            f"dev_sync لم يطبّق خطّةَ APPLY_STEPS كما هي، بترتيبها وعددها: {ran}")
        assert f.logged() == ["patch_a.py", ".", "vscode", "patch_xterm_bidi.py", ".", "vscode"], (
            f"dev_sync لم يشغّل مرقِّعَي الخطّة من جذر الشجرة: {f.logged()}")
        media = os.path.join(f.tree, "src", "vs", "workbench", "browser", "media")
        with open(os.path.join(media, "mihrab-rtl.css"), "rb") as h:
            assert h.read().startswith(b"@font-face"), "dev_sync لم يقدّم الخطَّ العربيّ إلى mihrab-rtl.css كما يفعل البناء"
        for name in ("mihrab-identity.css", "mihrab-glass.css"):
            assert os.path.isfile(os.path.join(media, name)), f"dev_sync لم ينسخ {name} إلى media/"

        # ‏main: يمرّر الشجرةَ إلى الطبقة الثالثة، ولا يتابع إلى الامتدادات والهويّة إن فشلت.
        calls = []
        DS.sync_assets = lambda up: calls.append("assets")
        DS.sync_extensions = lambda up: calls.append("extensions")
        DS.sync_product = lambda up: calls.append("product")
        for l3_rc in (2, 1, 0):
            calls.clear()
            DS.apply_layer3 = lambda up, _rc=l3_rc: (calls.append(("l3", up)), _rc)[1]
            sys.argv = ["dev_sync.py", "--upstream", f.tree]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = DS.main()
            want = ["assets", ("l3", f.tree)] + ([] if l3_rc else ["extensions", "product"])
            assert rc == l3_rc and calls == want, (
                f"dev_sync.main والطبقةُ الثالثة تخرج بـ{l3_rc}: أعاد {rc} وسار {calls} بدل {want} — "
                "فشلُها يوقف المزامنة، ونجاحُها يكملها")
    finally:
        for k, v in saved.items():
            setattr(DS, k, v)
        sys.argv = saved_argv
        _rmtree(tmp)
