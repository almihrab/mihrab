# -*- coding: utf-8 -*-
"""L0-3ب: خطّةُ التطبيق (‏`APPLY_STEPS`) ومنفِّذُها (‏`patches/apply.py`) [L3-03].

الجدولُ هو ما سيقرؤه البناء، فيُقاس هنا من ثلاث جهات:
  - **أنّه يطابق كتلةَ الحقن** التي ما زالت تُطبِّق اليوم، خطوةً بخطوة وبالترتيب والوسائط.
  - **أنّه سليم**: كلُّ ملفٍّ فيه موجود، وكلُّ متطلَّبٍ يسبق تابعَه.
  - **أنّ المنفِّذ يفعل ما يقول**: على شجرةٍ وهميّة — يتوقّف عند الغياب والفشل، ويحتاط بـ`--3way`، ويتخطّى في
    ‏dev رقعةً مطبَّقةً باسمها، ويكتب بايتاتِ الخطّ التي تكتبها كتلةُ الحقن.
"""
import contextlib
import importlib.util
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import types

from lint_checks.core import BUILD, M, ROOT, _bash, check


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


def _load_path(path, name):
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


def _pbe_mod():
    return _load_path(os.path.join(BUILD, "patch_bundle_extensions.py"), "_pbe_plan")


def _load_tool(name):
    """أداةٌ من tests/apply/ محمَّلةً وحدةً (لا تُشغَّل: ‏main خلف `__name__`)."""
    return _load_path(os.path.join(ROOT, "tests", "apply", name + ".py"), "_mihrab_" + name)


def _inject_template():
    return _pbe_mod()._INJECT_TEMPLATE


_INJECT_PATCHER = re.compile(r'"\$\{_MIHRAB_PY\}" \.\./\.mihrab-patch-([a-z0-9-]+)\.py (\S+) \|\|')
_INJECT_DIFF = re.compile(r'_mihrab_apply \.\./\.mihrab-([a-z0-9-]+)\.patch \|\|')
_INJECT_SHELL = "for _sheet in mihrab-rtl mihrab-identity mihrab-glass; do"
# عدّادا عمى المحلِّل: كلُّ استدعاءٍ في الكتلة يجب أن يلتقطه تعبيرُه — سطرٌ تغيّرت صيغتُه فلم يُلتقط يُسقِط
# خطوةً من المقارنة بلا كلمة، فيتطابق الطرفان وكلاهما ناقص.
_INJECT_PATCHER_CALLS = '"${_MIHRAB_PY}" ../.mihrab-patch-'
_INJECT_DIFF_CALLS = "_mihrab_apply ../"


def _inject_steps(text):
    """خطواتُ الطبقة الثالثة كما تُطبِّقها كتلةُ الحقن، بترتيب ظهورها، بصيغة APPLY_STEPS."""
    diffs = {p.rsplit("/", 1)[-1].split("-", 1)[1][:-len(".patch")]: p for p in M.CORE_DIFFS}
    found = []
    for mt in _INJECT_PATCHER.finditer(text):
        found.append((mt.start(), ("patcher", "build/patch_" + mt.group(1).replace("-", "_") + ".py", mt.group(2))))
    for mt in _INJECT_DIFF.finditer(text):
        stem = mt.group(1)
        found.append((mt.start(), ("diff", diffs.get(stem, "<رقعةٌ ليست في CORE_DIFFS: " + stem + ">"), None)))
    pos = text.find(_INJECT_SHELL)
    if pos >= 0:
        found.append((pos, ("shell", "shell_assets", None)))
    return [s for _p, s in sorted(found)]


@check("خطّةُ التطبيق (APPLY_STEPS) تطابق كتلةَ الحقن خطوةً بخطوة: النوعُ والملفُّ والوسيطُ والترتيب [L3-03]")
def _apply_plan_matches_inject():
    """ما دام البناءُ يُطبِّق من كتلة الحقن والمنفِّذُ ينتظر دورَه، فالجدولُ نسخةٌ ثانية — وهذا الحارسُ يمنعها أن
    تنجرف. يُحذف مع كتلة الحقن حين ينتقل البناءُ إلى المنفِّذ: يومَها يصير الجدولُ هو ما يُطبَّق."""
    text = _inject_template()
    got = _inject_steps(text)
    want = [tuple(s) for s in M.APPLY_STEPS]
    assert len(got) >= 30, f"قرأتُ من كتلة الحقن {len(got)} خطوة فقط — تغيّرت صيغةُ سطورها فعمِيَ الفحص"
    for calls, rx, what in ((_INJECT_PATCHER_CALLS, _INJECT_PATCHER, "مرقِّع"), (_INJECT_DIFF_CALLS, _INJECT_DIFF, "رقعة")):
        assert text.count(calls) == len(rx.findall(text)), (
            f"في كتلة الحقن {text.count(calls)} استدعاءَ {what} ويلتقط المحلِّلُ {len(rx.findall(text))} — "
            f"سطرٌ بصيغةٍ أخرى يغيب عن المقارنة؛ وسِّع التعبيرَ في lint_checks/apply_plan.py")
    if got != want:
        lines = []
        for i in range(max(len(got), len(want))):
            g = got[i] if i < len(got) else None
            w = want[i] if i < len(want) else None
            if g != w:
                lines.append(f"   {i + 1:02d}: الحقن {g} · الجدول {w}")
        raise AssertionError("APPLY_STEPS لا يطابق كتلةَ الحقن — ما دام البناءُ يطبّق من الكتلة، فكلُّ خطوةٍ "
                             "تُضاف أو تُنقَل في الاثنين معًا، بالموضع نفسِه (patches/README.md «أضفتَ مرقِّعًا؟»):\n"
                             + "\n".join(lines[:8]))


@check("خطّةُ التطبيق سليمة: ملفّاتُها موجودة، ولا تكرار، وكلُّ متطلَّبٍ يسبق تابعَه، والمشتقّاتُ منها [L3-03]")
def _apply_plan_shape():
    ap = _apply_mod()
    with _env(MIHRAB_ARABIC_FONT=None):   # الخطُّ المحزوم نفسُه، لا ما في بيئة من يشغّل الطقم
        errs = ap.preflight(list(M.APPLY_STEPS), M, ROOT)
    assert not errs, "خطّةُ التطبيق معطوبة:\n   " + "\n   ".join(errs)
    keys = [(k, p, a) for k, p, a in M.APPLY_STEPS]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    assert not dup, f"خطوةٌ مكرّرة في APPLY_STEPS: {dup}"
    order = [p.rsplit("/", 1)[-1] for k, p, _a in M.APPLY_STEPS if k == "patcher"]
    for dependent, prereqs in M.PATCHER_PREREQUISITES.items():
        assert dependent in order, (f"{dependent} في PATCHER_PREREQUISITES وليس في APPLY_STEPS — أضِف صفَّه إلى "
                                    f"الجدول أو احذفه من PATCHER_PREREQUISITES")
        for pre in prereqs:
            assert pre in order and order.index(pre) < order.index(dependent), (
                f"{dependent} يُطبَّق قبل متطلَّبه {pre} — يسقط البناءُ عنده. انقل صفَّه بعد {pre} في APPLY_STEPS "
                f"وفي كتلة الحقن معًا")
    # المشتقّان يقرؤهما L0 وL1: كلُّ مرقِّعِ مصدرٍ في PATCHERS إلّا مرقِّعاتِ المخرَج، وكلُّ رقعةٍ في CORE_DIFFS.
    assert [n for n, _m, _t in M.PATCHERS] == [n for n in order if n not in M.L3_BUILD_PATCHERS], (
        "PATCHERS ليس مشتقًّا من APPLY_STEPS — لا يُحرَّر PATCHERS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    assert list(M.CORE_DIFFS) == [p for k, p, _a in M.APPLY_STEPS if k == "diff"] and M.CORE_DIFFS, (
        "CORE_DIFFS ليس مشتقًّا من APPLY_STEPS (أو فارغ) — لا يُحرَّر CORE_DIFFS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    assert any(p.endswith("/patch_xterm_bidi.py") for k, p, _a in M.APPLY_STEPS if k == "patcher"), (
        "xterm_bidi غاب عن APPLY_STEPS — يُرقَّع في شجرة المصدر قبل التحزيم [DR-08]")
    # ‏`--dry-run` كما يشغّله المطوّر: عمليّةٌ مستقلّة، تحمّل المانيفستَ بنفسها وتطبع الخطّةَ كلَّها.
    env = {k: v for k, v in os.environ.items() if k != "MIHRAB_ARABIC_FONT"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "patches", "apply.py"), "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    n = len(M.APPLY_STEPS)
    assert r.returncode == 0 and f"الخطّة: {n} خطوة" in r.stdout and f"{n:02d}/{n:02d}" in r.stdout, (
        f"‏apply.py --dry-run لم يطبع الخطّةَ سليمة (rc={r.returncode}):\n{(r.stdout + r.stderr)[-600:]}")


def _staged_name(kind, path):
    """اسمُ النسخة التي يضعها build.sh بجوار الشجرة ويقرؤها الحقن."""
    base = path.rsplit("/", 1)[-1]
    if kind == "patcher":
        return ".mihrab-patch-" + base[len("patch_"):-len(".py")].replace("_", "-") + ".py"
    return ".mihrab-" + base.split("-", 1)[1]


@check("كلُّ خطوةٍ في APPLY_STEPS ينسخها build.sh من مسارها الحرفيّ، وخطُّه الافتراضيّ هو ARABIC_FONT [L3-03]")
def _apply_plan_staged_by_build():
    """مطابقةُ الجدول للحقن تقرأ الرقعةَ باسمها بلا رقمها، والحقنُ يتخطّى ما لم يُنسخ (‏`[ -f ]`): رقعةٌ أُعيد ترقيمُها
    في الجدول وفي patches/core/ ونُسي سطرُ نسخها كانت تخرج من البناء بلا كلمة وL0 أخضر. وخطُّ build.sh الافتراضيّ
    نسخةٌ ثانية من ARABIC_FONT: إن افترقا حقن الطريقان خطَّين مختلفين."""
    with open(os.path.join(BUILD, "build.sh"), encoding="utf-8") as f:
        live = "".join(ln for ln in f if not ln.lstrip().startswith("#"))
    missing = []
    for kind, path, _arg in M.APPLY_STEPS:
        if kind in ("patcher", "diff"):
            line = f'cp -f "$ROOT/{path}" "$UP/{_staged_name(kind, path)}"'
            if line not in live:
                missing.append(line)
    assert len(M.APPLY_STEPS) >= 30, "APPLY_STEPS أقصرُ من أن يُقاس"
    assert not missing, ("build.sh لا ينسخ هذه الخطواتِ من مسارها في APPLY_STEPS — فيتخطّاها الحقنُ صامتًا. أضِف "
                         "سطرَ النسخ (patches/README.md «أضفتَ مرقِّعًا؟»):\n   " + "\n   ".join(missing))
    font = '"${MIHRAB_ARABIC_FONT:-$ROOT/' + M.ARABIC_FONT + '}"'
    assert font in live, f"خطُّ build.sh الافتراضيّ ليس ARABIC_FONT ({M.ARABIC_FONT}) — وحِّدهما: ‏{font}"
    # وأداةُ التكافؤ تستخرج نصَّ الحقن بمراسٍ فيه: إن انجرفت عمِيت الأداةُ يومَ يحتاجها 2ب-3.
    eq = _load_tool("executor_equivalence")
    text = eq.inject_script(_pbe_mod())
    assert "_mihrab_apply() {" in text and "main-locale" in text, "أداةُ التكافؤ لم تعد تجد كتلةَ الحقن"


# ── المنفِّذ على شجرةٍ وهميّة ──────────────────────────────────────────────────────────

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


@check("المنفِّذ (patches/apply.py): ترتيبٌ، وتوقّفٌ عند الغياب والفشل، و--3way احتياطًا، وتخطٍّ مُعلَن في dev [L3-03]")
def _apply_executor_behaviour():
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-apply-")
    try:
        # (1) الترتيبُ والوسائط: كما في الجدول، من جذر الشجرة.
        f = _Fake(os.path.join(tmp, "order"))
        steps = [("patcher", "build/patch_b.py", "src/one.ts"), ("patcher", "build/patch_a.py", "."),
                 ("patcher", "build/patch_c.py", "src/two.ts")]
        rc, out = f.run(ap, steps)
        assert rc == 0, f"خطّةٌ سليمة فشلت ({rc}):\n{out}"
        assert f.logged() == ["patch_b.py", "src/one.ts", "vscode", "patch_a.py", ".", "vscode",
                              "patch_c.py", "src/two.ts", "vscode"], (
            f"المنفِّذ لم يشغّل المرقِّعات بترتيب الجدول ووسائطه، من جذر الشجرة: {f.logged()}")

        # (2) ملفٌّ مفقودٌ في الخطّة: لا خطوةَ تعمل، والرسالةُ تذكر رقمَها.
        f = _Fake(os.path.join(tmp, "missing"))
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_gone.py", ".")])
        assert rc == 2 and f.logged() == [], f"مرقِّعٌ مفقود لم يوقف التطبيقَ قبل أيّ خطوة (rc={rc}، سُجِّل {f.logged()})"
        assert "02/02" in out and "patch_gone.py" in out, f"رسالةُ الغياب لا تذكر الخطوةَ ورقمَها:\n{out}"
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("magic", "build/patch_a.py", None)])
        assert rc == 2 and f.logged() == [], f"نوعُ خطوةٍ مجهول لم يوقف التطبيق (rc={rc})"
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", None)])
        assert rc == 2 and f.logged() == [] and "بلا هدف" in out, f"مرقِّعٌ بلا هدف لم يوقف التطبيق (rc={rc})"
        rc, out = f.run(ap, [("diff", "build/patch_a.py", "x.ts")])
        assert rc == 2 and "لا تأخذ هدفًا" in out, f"رقعةُ منبعٍ بهدفٍ لم توقف التطبيق (rc={rc})"

        # (3) فشلُ خطوة: يتوقّف عندها، ولا تعمل التي بعدها.
        f = _Fake(os.path.join(tmp, "fail"))
        with _env(FAKE_RC_patch_b="3"):
            rc, out = f.run(ap, steps)
        assert rc == 1, f"مرقِّعٌ خرج بـ3 ولم يُفشِل التطبيق (rc={rc})"
        assert f.logged() == ["patch_b.py", "src/one.ts", "vscode"], f"خطوةٌ عملت بعد فشل سابقتها: {f.logged()}"
        assert "01/03" in out, f"رسالةُ الفشل لا تذكر رقمَ الخطوة:\n{out}"

        # (4) رُقعةُ منبع: عاديًّا على شجرةٍ مطابقة.
        f = _Fake(os.path.join(tmp, "diff"))
        patch = _diff_repo(f)
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"رقعةٌ نظيفة لم تُطبَّق:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            assert "line 10 — محراب" in h.read(), "الرقعةُ «طُبِّقت» والملفُّ لم يتغيّر"
        # ‏build صارم: الرقعةُ نفسُها مرّةً ثانية فشلٌ لا تخطٍّ.
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 1, f"وضعُ build تخطّى رقعةً مطبَّقةً سلفًا بدل أن يفشل (rc={rc})"
        # ‏dev: تخطٍّ مُعلَنٌ باسمها.
        rc, out = f.run(ap, [("diff", patch, None)], mode="dev")
        skip = [ln for ln in out.splitlines() if "تُخطّيت" in ln]
        assert rc == 0 and skip and "010-x.patch" in skip[0], f"وضعُ dev لم يُعلِن تخطّي الرقعة المطبَّقة باسمها:\n{out}"

        # (5) ‏--3way احتياطًا: سطرٌ في سياق الرقعة تغيّر **بلا تسجيل** (كما تفعل رُقَعُ VSCodium) ⇒ التطبيقُ
        # العاديّ يُرَدّ، والاحتياطُ يمرّ لأنّ المسارَ يُسجَّل في الفهرس قبله.
        f = _Fake(os.path.join(tmp, "3way"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[7] = "line 8 — VSCodium\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        assert _git(f.tree, "apply", "--check", os.path.join(f.root, *patch.split("/")), check_rc=False).returncode, (
            "المِجَسُّ أعمى: التطبيقُ العاديّ يمرّ فلا يُقاس الاحتياط")
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"احتياطُ --3way لم يُنقذ رقعةً تغيّر سياقُها بلا تسجيل:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            body = h.read()
        assert "line 10 — محراب" in body and "line 8 — VSCodium" in body, "الدمجُ الثلاثيّ أسقط أحدَ التعديلين"

        # (6) رقعةٌ لا تنطبق بأيّ طريق: السطرُ الذي تغيّره تغيّر في المنبع ⇒ فشلٌ يذكرها، لا مرورٌ صامت.
        f = _Fake(os.path.join(tmp, "drift"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[9] = "line 10 — المنبع تغيّر\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        _git(f.tree, "commit", "-q", "--no-verify", "-am", "upstream moved")
        rc, out = f.run(ap, [("diff", patch, None), ("patcher", "build/patch_a.py", ".")])
        assert rc == 1 and "لم تُطبَّق 010-x.patch" in out and f.logged() == [], (
            f"رقعةٌ لا تنطبق لم تُفشِل التطبيق باسمها (rc={rc}، بعدها سُجِّل {f.logged()}):\n{out}")
        assert "علاماتُ تعارضٍ في: x.txt" in out, f"‏--3way الفاشل ترك تعارضًا ولم يُسمِّ ملفَّه:\n{out}"
        # و dev لا يتسامح إلّا مع المطبَّقة سلفًا: رقعةٌ انجرفت فشلٌ فيه كما في build.
        _git(f.tree, "reset", "-q", "--hard")
        rc, out = f.run(ap, [("diff", patch, None)], mode="dev")
        assert rc == 1 and "لم تُطبَّق 010-x.patch" in out, (
            f"وضعُ dev تخطّى رقعةً لا تنطبق بدل أن يفشل (rc={rc}):\n{out}")

        # (6ب) ‏GIT_DIR موروثٌ (المنفِّذ من خطّاف git): يُهمَل، فتُرقَّع الشجرةُ لا المستودعُ الذي يشير إليه.
        f = _Fake(os.path.join(tmp, "gitdir"))
        patch = _diff_repo(f)
        decoy = os.path.join(tmp, "decoy")
        os.makedirs(decoy)
        _git(decoy, "init", "-q")
        with _env(**_GIT_ISOLATED), _env(GIT_DIR=os.path.join(decoy, ".git"), GIT_WORK_TREE=decoy):
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with _env(FAKE_LOG=f.log), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = ap.run([("diff", patch, None)], f.m, f.root, f.tree, "build")
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            hit = "line 10 — محراب" in h.read()
        assert rc == 0 and hit and not os.path.exists(os.path.join(decoy, "x.txt")), (
            f"‏GIT_DIR الموروث وجّه git apply إلى مستودعٍ آخر (rc={rc}):\n{out_buf.getvalue()}{err_buf.getvalue()}")

        # (7) الشجرةُ مجلّدٌ داخل مستودعٍ أكبر: ‏`git apply` سيرقّع نسبةً إلى جذرٍ آخر ⇒ رفضٌ قبل أيّ خطوة.
        f = _Fake(os.path.join(tmp, "nested"))
        with open(os.path.join(f.root, "patches", "core", "010-x.patch"), "w", encoding="utf-8") as h:
            h.write("")
        _git(os.path.dirname(f.tree), "init", "-q")
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("diff", "patches/core/010-x.patch", None)])
        assert rc == 2 and f.logged() == [] and "ليست جذرَ مستودع" in out, (
            f"شجرةٌ ليست جذرَ مستودعها لم توقف التطبيق (rc={rc}):\n{out}")

        # (8) مساراتُ الرقعة لاحتياط --3way: بنهايات CRLF، وبلاحقةِ تاريخٍ بعد tab كما يكتبها diff -u.
        crlf = os.path.join(tmp, "crlf.patch")
        with open(crlf, "wb") as h:
            h.write(b"--- a/src/a.ts\r\n+++ b/src/a.ts\r\n@@ -1 +1 @@\r\n"
                    b"--- a/b.ts\t2026-01-01\n+++ b/b.ts\t2026-01-01\n")
        assert ap.diff_paths(crlf) == ["src/a.ts", "b.ts"], (
            f"مساراتُ الرقعة تحمل \\r أو لاحقةَ التاريخ فلا يُسجَّل في الفهرس شيء: {ap.diff_paths(crlf)}")
        quoted = os.path.join(tmp, "quoted.patch")
        with open(quoted, "wb") as h:
            h.write(b'--- "a/src/\\331\\205.ts"\n+++ "b/src/\\331\\205.ts"\n')
        try:
            ap.diff_paths(quoted)
            raise AssertionError("مسارٌ مقتبَس في الرقعة تُجوهِل بلا كلمة — يسقط احتياطُ --3way بلا سببٍ ظاهر")
        except ap.StepError:
            pass

        # (9) ما يحتاجه مرقِّعٌ في الشجرة (‏TREE_NEEDS): غيابُه يوقف التطبيقَ قبل أيّ خطوة.
        f = _Fake(os.path.join(tmp, "needs"))
        shutil.copyfile(os.path.join(f.root, "build", "patch_a.py"), os.path.join(f.root, "build", "patch_xterm_bidi.py"))
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", ".")])
        assert rc == 2 and f.logged() == [] and "node_modules/@xterm/xterm" in out, (
            f"مرقِّعُ xterm بلا node_modules في الشجرة لم يوقف التطبيقَ قبل أن تُمسّ (rc={rc}، سُجِّل {f.logged()})")

        # (10) سطرُ الأوامر: ‏--mode افتراضُه build ويُمرَّر، و--tree بلا src/vs يُرفض قبل أيّ تطبيق.
        calls = []
        real_run = ap.run
        ap.run = lambda steps, m, root, tree, mode: calls.append((root, tree, mode)) or 0
        try:
            sink = io.StringIO()
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                rc_build = ap.main(["--tree", f.tree])
                rc_dev = ap.main(["--tree", f.tree, "--mode", "dev"])
                rc_bad = ap.main(["--tree", os.path.join(tmp, "needs")])
        finally:
            ap.run = real_run
        assert rc_build == 0 and rc_dev == 0 and [c[2] for c in calls] == ["build", "dev"], (
            f"سطرُ الأوامر لا يمرّر الوضع كما طُلب، أو افتراضُه ليس build: {calls}")
        assert calls[0][0] == ap.ROOT and calls[0][1] == os.path.abspath(f.tree), f"سطرُ الأوامر يمرّر جذرًا خاطئًا: {calls}"
        assert rc_bad == 2 and len(calls) == 2, f"‏--tree بلا src/vs لم يُرفَض قبل التطبيق (rc={rc_bad})"
    finally:
        _rmtree(tmp)


def _inject_font_block(text):
    """كتلةُ الخطّ من الحقن: من شرط وجود الملفّ إلى `fi` الذي يسبق استدعاءَ مرقِّع الاتّجاه."""
    a = text.index("    if [ -f ../.mihrab-kawkab-mono.woff2 ]; then")
    b = text.index('    "${_MIHRAB_PY}" ../.mihrab-patch-workbench-rtl.py', a)
    return text[a:b]


@check("أصولُ القشرة في المنفِّذ: الأوراقُ الثلاث، وبايتاتُ الخطّ كما تكتبها كتلةُ الحقن، وغيابُ الخطّ قاتل [L3-03 · AR-02]")
def _apply_shell_assets():
    ap = _apply_mod()
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الخطّ من الحقن — ثبّت Git for Windows"
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-shell-")
    try:
        with _env(MIHRAB_ARABIC_FONT=None):
            f = _Fake(os.path.join(tmp, "ok"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 0, f"أصولُ القشرة فشلت:\n{out}"
            media = os.path.join(f.tree, "src", "vs", "workbench", "browser", "media")
            for name in ("mihrab-identity", "mihrab-glass"):
                with open(os.path.join(media, name + ".css"), "rb") as h, \
                        open(os.path.join(f.root, "patches", name + ".css"), "rb") as s:
                    assert h.read() == s.read(), f"{name}.css لم تُنسَخ كما هي"
            with open(os.path.join(media, "mihrab-rtl.css"), "rb") as h:
                got = h.read()

            # الشاهد: كتلةُ الخطّ من الحقن نفسِها في bash، على الورقة والخطّ أنفسِهما.
            side = os.path.join(tmp, "inject")
            os.makedirs(os.path.join(side, "vscode", "src", "vs", "workbench", "browser", "media"))
            shutil.copyfile(os.path.join(f.root, "patches", "mihrab-rtl.css"),
                            os.path.join(side, "vscode", "src", "vs", "workbench", "browser", "media", "mihrab-rtl.css"))
            shutil.copyfile(os.path.join(f.root, "patches", "fonts", "f.woff2"),
                            os.path.join(side, ".mihrab-kawkab-mono.woff2"))
            script = os.path.join(side, "font.sh")
            with open(script, "w", encoding="utf-8", newline="\n") as h:
                h.write('cd "$(dirname "$0")/vscode" || exit 97\n' + _inject_font_block(_inject_template()) + "\nexit 0\n")
            r = subprocess.run([bash, script.replace("\\", "/")], capture_output=True)
            assert r.returncode == 0, f"كتلةُ الخطّ من الحقن فشلت: {r.stderr[-300:]!r}"
            with open(os.path.join(side, "vscode", "src", "vs", "workbench", "browser", "media", "mihrab-rtl.css"),
                      "rb") as h:
                want = h.read()
            assert want.startswith(b"@font-face"), "الشاهدُ أعمى: كتلةُ الحقن لم تحقن الخطّ"
            at = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
            assert got == want, (f"بايتاتُ ورقة الاتّجاه تختلف عن كتلة الحقن ({len(got)} · {len(want)} بايت) — "
                                 f"أوّلُ فرقٍ عند البايت {at}")

            # خطٌّ فارغ (تنزيلٌ مبتور) قاتلٌ كذلك، قبل أن تُمسّ الشجرة.
            f = _Fake(os.path.join(tmp, "emptyfont"))
            open(os.path.join(f.root, "patches", "fonts", "f.woff2"), "wb").close()
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "فارغ" in out, f"خطٌّ فارغ لم يوقف التطبيقَ قبل أن تُمسّ الشجرة (rc={rc}):\n{out}"
            # شجرةٌ بلا media/: رسالةٌ تقول أين الخلل، لا استثناءُ نسخٍ خام.
            f = _Fake(os.path.join(tmp, "nomedia"))
            os.rmdir(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 1 and "لا مجلّد src/vs/workbench/browser/media" in out, (
                f"شجرةٌ بلا مجلّد media لم تُسمِّه (rc={rc}):\n{out}")
            # غيابُ الخطّ قاتلٌ قبل أن تُمسّ الشجرة [قرارُ المالك].
            f = _Fake(os.path.join(tmp, "nofont"))
            os.remove(os.path.join(f.root, "patches", "fonts", "f.woff2"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "f.woff2" in out, f"غيابُ الخطّ لم يوقف التطبيق (rc={rc}):\n{out}"
            assert not os.listdir(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media")), (
                "مُسّت الشجرةُ قبل أن يُكتشف غيابُ الخطّ")
            # ورقةٌ مفقودة كذلك.
            f = _Fake(os.path.join(tmp, "nosheet"))
            os.remove(os.path.join(f.root, "patches", "mihrab-glass.css"))
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
            assert rc == 2 and "mihrab-glass.css" in out, f"ورقةٌ مفقودة لم توقف التطبيق (rc={rc})"

        # ‏MIHRAB_ARABIC_FONT يُبدِّل الخطّ، ومسارٌ لا ملفَّ فيه قاتل.
        f = _Fake(os.path.join(tmp, "override"))
        alt = os.path.join(tmp, "alt.woff2")
        with open(alt, "wb") as h:
            h.write(b"ALT-FONT")
        with _env(MIHRAB_ARABIC_FONT=alt):
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
        assert rc == 0, f"خطٌّ بديلٌ موجود رُفض:\n{out}"
        with open(os.path.join(f.tree, "src", "vs", "workbench", "browser", "media", "mihrab-rtl.css"), "rb") as h:
            assert b"base64,QUxULUZPTlQ=" in h.read(), "MIHRAB_ARABIC_FONT لم يُبدِّل الخطّ المحقون"
        with _env(MIHRAB_ARABIC_FONT=os.path.join(tmp, "none.woff2")):
            rc, out = f.run(ap, [("shell", "shell_assets", None)])
        assert rc == 2 and "none.woff2" in out, f"MIHRAB_ARABIC_FONT إلى ملفٍّ غائب لم يوقف التطبيق (rc={rc})"
    finally:
        _rmtree(tmp)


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


@check("مزامنةُ التطوير (‏dev_sync.py) تطبّق الطبقةَ الثالثة بمنفِّذ البناء بوضع dev، وتتوقّف إن فشل [L3-03]")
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
