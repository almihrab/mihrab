# -*- coding: utf-8 -*-
"""مساعدُ فحوص المنفِّذ (‏`patches/apply.py`): يحمّله بلا `__pycache__`، ويبني له مستودعًا وهميًّا وشجرةَ vscode
بجانبه، ويشغّل git معزولًا عن إعداد من يشغّل الطقم. لا يسجّل فحصًا.

تستورده فحوصُ المنفِّذ (‏patches/apply.py)، وسلامةُ الخطّة (‏patches/manifest.py)، وفحوصُ build.sh وكتلةِ الحقن
ومزامنةِ التطوير في مرايا build/ (‏build_sh.py وpatch_bundle_extensions.py وdev_sync.py). منقولٌ من apply_plan.py
كما هو [TST-04].
"""
import contextlib
import importlib.util
import io
import os
import shutil
import stat
import subprocess
import sys
import types

from lint_checks._framework import ROOT


def _apply_mod():
    """‏`patches/apply.py` محمَّلًا بلا `__pycache__`."""
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_apply_exec", os.path.join(ROOT, "patches", "apply.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


_FAKE_PATCHER = (
    "import os, sys\n"
    "with open(os.environ['FAKE_LOG'], 'a', encoding='utf-8') as f:\n"
    "    f.write(os.path.basename(sys.argv[0]) + ' ' + sys.argv[1] + ' ' + os.path.basename(os.getcwd()) + '\\n')\n"
    "sys.exit(int(os.environ.get('FAKE_RC_' + os.path.basename(sys.argv[0])[:-3], '0')))\n")


# ‏git معزولٌ عن إعداد من يشغّل الطقم: لا autocrlf ولا توقيعَ ولا خطّافاتٍ ولا GIT_DIR موروثٌ من خطّاف.
_GIT_ISOLATED = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_DIR": None, "GIT_WORK_TREE": None,
                 "GIT_INDEX_FILE": None, "GIT_OBJECT_DIRECTORY": None, "GIT_COMMON_DIR": None}


def _git(cwd, *args, check_rc=True):
    env = {k: v for k, v in os.environ.items() if _GIT_ISOLATED.get(k, "") is not None}
    env.update({k: v for k, v in _GIT_ISOLATED.items() if v is not None})
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "user.name=l0", "-c", "user.email=l0@localhost",
                           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, *args],
                          cwd=cwd, check=check_rc, capture_output=True, env=env)


def _rmtree(path):
    """‏rmtree يتجاوز ملفّاتِ `.git/objects` للقراءة فقط على ويندوز — وإلّا تتراكم المجلّداتُ المؤقّتة."""
    def _retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    kw = {"onexc": _retry} if sys.version_info >= (3, 12) else {"onerror": _retry}
    try:
        shutil.rmtree(path, **kw)
    except OSError:
        pass


class _Fake:
    """جذرُ مستودعٍ وهميّ وشجرةُ vscode بجانبه، وفيه مرقِّعاتٌ تكتب اسمَها ووسيطَها في `log.txt`."""

    def __init__(self, tmp):
        self.root = os.path.join(tmp, "repo")
        self.tree = os.path.join(tmp, "work", "vscode")
        self.log = os.path.join(tmp, "work", "log.txt")
        for d in ("build", "patches/core", "patches/fonts"):
            os.makedirs(os.path.join(self.root, *d.split("/")))
        os.makedirs(os.path.join(self.tree, "src", "vs", "workbench", "browser", "media"))
        for name in ("a", "b", "c"):
            with open(os.path.join(self.root, "build", f"patch_{name}.py"), "w", encoding="utf-8") as f:
                f.write(_FAKE_PATCHER)
        for name in ("mihrab-rtl", "mihrab-identity", "mihrab-glass"):
            with open(os.path.join(self.root, "patches", name + ".css"), "wb") as f:
                f.write(f"/* {name} */\r\n.x{{}}\n".encode("ascii"))
        with open(os.path.join(self.root, "patches", "fonts", "f.woff2"), "wb") as f:
            f.write(bytes(range(256)) * 3)
        self.m = types.SimpleNamespace(CSS_PATCH="patches/mihrab-rtl.css", IDENTITY_CSS="patches/mihrab-identity.css",
                                       GLASS_CSS="patches/mihrab-glass.css", ARABIC_FONT="patches/fonts/f.woff2")

    def logged(self):
        if not os.path.isfile(self.log):
            return []
        with open(self.log, encoding="utf-8") as f:
            return f.read().split()

    def run(self, ap, steps, mode="build"):
        out, err = io.StringIO(), io.StringIO()
        with _env(FAKE_LOG=self.log, **_GIT_ISOLATED), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            rc = ap.run(steps, self.m, self.root, self.tree, mode)
        return rc, out.getvalue() + err.getvalue()


@contextlib.contextmanager
def _env(**kv):
    old = {k: os.environ.get(k) for k in kv}
    try:
        for k, v in kv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _diff_repo(f):
    """الشجرةُ مستودعٌ فيه `x.txt` بعشرين سطرًا، ورقعةٌ تغيّر السطرَ العاشر. ⇒ مسارُ الرقعة النسبيّ."""
    lines = [f"line {i}\n" for i in range(1, 21)]
    with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
        h.writelines(lines)
    _git(f.tree, "init", "-q")
    _git(f.tree, "add", "-A")
    _git(f.tree, "commit", "-q", "--no-verify", "-m", "base")
    lines[9] = "line 10 — محراب\n"
    with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
        h.writelines(lines)
    patch = _git(f.tree, "diff").stdout
    _git(f.tree, "checkout", "--", "x.txt")
    with open(os.path.join(f.root, "patches", "core", "010-x.patch"), "wb") as h:
        h.write(patch)
    return "patches/core/010-x.patch"
