# -*- coding: utf-8 -*-
"""L0-3ب: خطّةُ التطبيق (‏`APPLY_STEPS`) ومنفِّذُها (‏`patches/apply.py`) [L3-03].

الجدولُ هو ما يطبّقه البناء، فيُقاس هنا من ثلاث جهات:
  - **أنّ البناء يطبّقه بالمنفِّذ**: كتلةُ الحقن تستدعيه بوضع build، وbuild.sh يهيّئه ولا ينسخ شيئًا.
  - **أنّه سليم**: كلُّ ملفٍّ فيه موجود، وكلُّ متطلَّبٍ يسبق تابعَه.
  - **أنّ المنفِّذ يفعل ما يقول**: على شجرةٍ وهميّة — يتوقّف عند الغياب والفشل، ويحتاط بـ`--3way`، ويتخطّى في
    ‏dev رقعةً مطبَّقةً باسمها، ويكتب بايتاتِ الخطّ المثبَّتة.
"""
import base64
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
from lint_checks._sh import _sh_block_depths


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


def _inject_template():
    return _pbe_mod()._INJECT_TEMPLATE


# سطرُ البداية الذي تبدأ به الطبقةُ الثالثة في كتلة الحقن، وآخرُ ما قبله: أصولُ الهويّة.
_INJECT_L3_HEAD = "  # محراب: الطبقةُ الثالثة — منفِّذُ `patches/apply.py`"
_INJECT_BRANDING_LAST = 'echo "محراب: طُبِّقت هويّةُ صفحة الدخول بحساب GitHub"'
# بقايا الطريق القديم: نسخٌ بجوار الشجرة يشغّلها الحقن. أيٌّ منها في القالب يعني طريقًا ثانيًا للطبقة الثالثة.
_INJECT_RESIDUE = (".mihrab-patch-", "_mihrab_apply", ".mihrab-core", ".mihrab-kawkab-mono", "for _sheet in")

_FAKE_EXECUTOR = (
    "import os, sys\n"
    "with open(os.environ['FAKE_LOG'], 'w', encoding='utf-8') as f:\n"
    "    f.write(repr((sys.argv[1:], os.path.basename(os.getcwd()))))\n"
    "sys.exit(int(os.environ.get('FAKE_RC', '0')))\n")


@check("كتلةُ الحقن تطبّق الطبقةَ الثالثة بالمنفِّذ: بوضع build على الشجرة بعد أصول الهويّة، وتفشل إن غاب أو فشل [L3-03]",
       subject="build/patch_bundle_extensions.py")
def _inject_runs_executor():
    """البناءُ يطبّق الطبقةَ الثالثة من كتلة الحقن (داخل build.sh المنبع بعد `cd vscode`). يُشغَّل نصُّها نفسُه في
    bash بمنفِّذٍ وهميٍّ يسجّل ما استُدعي به: الوسائط، ومن أيّ مجلّد. وMIHRAB_ROOT غائبًا أو فشلُ المنفِّذ يوقفان
    الكتلةَ برسالتها — لا تُكمل إلى التصريف بشجرةٍ نصفِ مرقَّعة."""
    text = _inject_template()
    left = [r for r in _INJECT_RESIDUE if r in text]
    assert not left, (f"في كتلة الحقن بقايا الطريق القديم {left} — الطبقةُ الثالثة تُطبَّق بالمنفِّذ وحده، "
                      f"فصفُّ المرقِّع في APPLY_STEPS (patches/manifest.py) لا سطرٌ في الحقن")
    assert text.count(_INJECT_L3_HEAD) == 1, "لا سطرَ بدايةٍ واحدًا للطبقة الثالثة في كتلة الحقن"
    a = text.index(_INJECT_L3_HEAD)
    assert text.count(_INJECT_BRANDING_LAST) == 1, (
        f"آخرُ سطرٍ في كتلة الهويّة ({_INJECT_BRANDING_LAST}) ليس في القالب مرّةً واحدة — تغيّر؟ "
        "حدِّث _INJECT_BRANDING_LAST في lint_checks/apply_plan.py وإلّا لم يُقَس ترتيبُ الطبقة الثالثة بعدها")
    assert text.index(_INJECT_BRANDING_LAST) < a, (
        "الطبقةُ الثالثة تسبق أصولَ الهويّة في كتلة الحقن — مرقِّعاتٌ ترقّع ما تنسخه الهويّة (code-icon.svg …)")
    snippet = text[a:]
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الحقن — ثبّت Git for Windows"
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-inject-")
    try:
        root = os.path.join(tmp, "repo")
        os.makedirs(os.path.join(root, "patches"))
        with open(os.path.join(root, "patches", "apply.py"), "w", encoding="utf-8") as f:
            f.write(_FAKE_EXECUTOR)
        tree = os.path.join(tmp, "up", "vscode")
        os.makedirs(tree)
        script = os.path.join(tmp, "up", "inject.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write('set -e\ncd "$(dirname "$0")/vscode" || exit 97\n_MIHRAB_PY="$L0_PY"\n' + snippet + "\nexit 0\n")
        logf = os.path.join(tmp, "log")
        py = sys.executable.replace("\\", "/")

        def run(**kv):
            env = {k: v for k, v in os.environ.items() if k not in ("MIHRAB_ROOT", "FAKE_RC")}
            env.update(L0_PY=py, FAKE_LOG=logf, PYTHONDONTWRITEBYTECODE="1")
            env.update({k: v for k, v in kv.items() if v is not None})
            if os.path.exists(logf):
                os.remove(logf)
            r = subprocess.run([bash, script.replace("\\", "/")], capture_output=True, env=env)
            called = None
            if os.path.exists(logf):
                with open(logf, encoding="utf-8") as f:
                    called = f.read()
            return r.returncode, r.stderr.decode("utf-8", "replace"), called

        rc, err, called = run(MIHRAB_ROOT=root.replace("\\", "/"))
        assert rc == 0, f"كتلةُ الحقن لم تنجح بمنفِّذٍ ناجح (rc={rc}): {err[-300:]}"
        assert called == repr((["--mode", "build", "--tree", "."], "vscode")), (
            f"كتلةُ الحقن استدعت المنفِّذَ بغير «--mode build --tree .» من جذر الشجرة: {called}")
        rc, err, called = run(MIHRAB_ROOT=root.replace("\\", "/"), FAKE_RC="1")
        assert rc == 1 and "فشلت الطبقةُ الثالثة" in err, (
            f"فشلُ المنفِّذ لم يوقف كتلةَ الحقن برسالتها (rc={rc}): {err[-300:]}")
        rc, err, called = run()
        assert rc == 1 and called is None and "MIHRAB_ROOT" in err, (
            f"كتلةُ الحقن بلا MIHRAB_ROOT لم تتوقّف قبل أيّ تطبيق برسالةٍ تسمّيه (rc={rc}): {err[-300:]}")
        rc, err, called = run(MIHRAB_ROOT=os.path.join(tmp, "nowhere").replace("\\", "/"))
        assert rc == 1 and called is None and "MIHRAB_ROOT" in err and "فشلت الطبقةُ الثالثة" not in err, (
            f"MIHRAB_ROOT بلا patches/apply.py لم يوقفه حارسُ الجذر برسالته (rc={rc}): {err[-300:]}")
    finally:
        _rmtree(tmp)


@check("خطّةُ التطبيق سليمة: ملفّاتُها موجودة، ولا تكرار، وكلُّ متطلَّبٍ يسبق تابعَه، والمشتقّاتُ منها، ولكلّ رقعةِ منبعٍ وجهةُ اقتراح [L3-03 · L1-01]",
       subject="patches/manifest.py", reads=["patches/apply.py", "build/lib/manifests.py", "patches/core", "patches/mihrab-rtl.css", "patches/mihrab-identity.css", "patches/mihrab-glass.css", "patches/fonts/kawkab-mono.woff2"])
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
                f"{dependent} يُطبَّق قبل متطلَّبه {pre} — يسقط البناءُ عنده. انقل صفَّه بعد {pre} في APPLY_STEPS")
    # المشتقّان يقرؤهما L0: كلُّ مرقِّعِ مصدرٍ في PATCHERS إلّا مرقِّعاتِ المخرَج، وكلُّ رقعةٍ في CORE_DIFFS.
    assert [n for n, _m, _t in M.PATCHERS] == [n for n in order if n not in M.L3_BUILD_PATCHERS], (
        "PATCHERS ليس مشتقًّا من APPLY_STEPS — لا يُحرَّر PATCHERS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    assert list(M.CORE_DIFFS) == [p for k, p, _a in M.APPLY_STEPS if k == "diff"] and M.CORE_DIFFS, (
        "CORE_DIFFS ليس مشتقًّا من APPLY_STEPS (أو فارغ) — لا يُحرَّر CORE_DIFFS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    # ‏[L1-01] كلُّ رقعةِ منبعٍ تعلن أين تُقترَح، ومنه يعرف L1 أعلى النقيِّ يقيسها: رقعةٌ بلا مدخلٍ لا تُقاس عليه
    # ولو كانت لمايكروسوفت، ومدخلٌ بلا رقعةٍ بقيّةُ حذفٍ تُضلِّل قارئَ الجدول.
    proposed = getattr(M, "DIFF_PROPOSED_TO", None)
    assert isinstance(proposed, dict), "DIFF_PROPOSED_TO غاب عن patches/manifest.py — أين تُقترَح كلُّ رقعةِ منبع [L1-01]"
    lost = [p for p in M.CORE_DIFFS if p not in proposed]
    stale = [p for p in proposed if p not in M.CORE_DIFFS]
    assert not lost and not stale, (
        "DIFF_PROPOSED_TO لا يطابق رُقَعَ المنبع في APPLY_STEPS"
        + (" · بلا مدخل: " + " · ".join(lost) if lost else "") + (" · مدخلٌ بلا رقعة: " + " · ".join(stale) if stale else ""))
    allowed = {M.PROPOSED_MICROSOFT, M.PROPOSED_VSCODIUM}
    bad = {p: t for p, t in proposed.items() if t not in allowed}
    assert not bad, f"وجهةُ اقتراحٍ مجهولة في DIFF_PROPOSED_TO: {bad} — المسموح: {sorted(allowed)}"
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


def _build_sh_live():
    with open(os.path.join(BUILD, "build.sh"), encoding="utf-8") as f:
        return [ln for ln in f.read().split("\n") if not ln.lstrip().startswith("#")]


def _font_export_block(lines):
    """كتلةُ تصدير MIHRAB_ARABIC_FONT من build.sh: من شرطها إلى `fi` الذي يغلقها."""
    a = lines.index('if [[ -n "${MIHRAB_ARABIC_FONT:-}" ]]; then')
    b = lines.index("fi", a)
    return "\n".join(lines[a:b + 1])


@check("build.sh يهيّئ المنفِّذ: يصدّر MIHRAB_ROOT، ويفحص الخطّةَ قبل المنبع، والخطُّ البديلُ مطلقٌ وغيابُه قاتل، ولا نسخ [L3-03]",
       subject="build/build.sh", reads=["patches/manifest.py"])
def _build_sh_prepares_executor():
    """الحقنُ يجد المنفِّذَ بـMIHRAB_ROOT، ويشغّله في شجرة المنبع: مسارُ خطٍّ نسبيٌّ إلى مجلّد التشغيل يُحَلّ هناك
    إلى غيره، فيُصدَّر مطلقًا. والخطّةُ المعطوبة تُكتشف في ثانية التهيئة لا بعد جلب المنبع. وسطرُ نسخٍ إلى جوار
    الشجرة طريقٌ ثانٍ لا يقرؤه أحد — يُظَنّ أنّه المطبَّق."""
    lines = _build_sh_live()
    live = "\n".join(lines)
    assert 'export MIHRAB_ROOT="$ROOT"' in lines, "build.sh لا يصدّر MIHRAB_ROOT — كتلةُ الحقن لا تجد المنفِّذ"
    # السطرُ يبدأ بالأمر نفسِه (لا `: ` ولا `true &&` قبله)، وتاليه فرعُ فشلٍ قاتلٌ وحده (لا `|| true ||`).
    dry = [i for i, ln in enumerate(lines) if re.match(r'"\$PY_BIN" "\$ROOT/patches/apply\.py" --dry-run\b', ln)]
    assert len(dry) == 1, f"build.sh لا يفحص الخطّةَ بـapply.py --dry-run مرّةً واحدة في مطلع سطر ({len(dry)})"
    assert lines[dry[0]].rstrip().endswith("\\") and re.match(r"\s*\|\| \{[^{}]*exit 1; \}\s*$", lines[dry[0] + 1]), (
        "فشلُ --dry-run في build.sh لا يوقف البناء — المنتظَر سطرُه ثمّ `|| { …; exit 1; }` وحده")
    upstream = next((i for i, ln in enumerate(lines) if "patch_bundle_extensions.py" in ln and "$PY_BIN" in ln), None)
    assert upstream is not None and dry[0] < upstream, (
        "فحصُ الخطّة في build.sh يأتي بعد ترقيع build.sh المنبع — يُكتشف العطبُ بعد جلب المنبع لا قبله")
    # ‏وكلاهما والتصديرُ في عمق صفر قبل ترقيع build.sh المنبع: داخلَ `if false` أو دالّةٍ لا تُستدعى
    # يبقى السطرُ ولا يعمل، فيُكتشف الغيابُ في كتلة الحقن بعد جلب المنبع.
    with open(os.path.join(BUILD, "build.sh"), encoding="utf-8") as f:
        full = f.read().split("\n")
    _end, depths, _neg = _sh_block_depths("\n".join(full))
    up_full = next(i for i, ln in enumerate(full) if "patch_bundle_extensions.py" in ln and "$PY_BIN" in ln)
    for label, pred in (("export MIHRAB_ROOT", lambda ln: ln == 'export MIHRAB_ROOT="$ROOT"'),
                        ("apply.py --dry-run", lambda ln: ln.startswith('"$PY_BIN" "$ROOT/patches/apply.py" --dry-run'))):
        at = [i for i, ln in enumerate(full) if pred(ln)]
        assert len(at) == 1 and depths[at[0]] == 0 and at[0] < up_full, (
            f"‏{label} في build.sh ليس سطرًا واحدًا في عمق صفر قبل ترقيع build.sh المنبع "
            f"(مواضع {at}، أعماق {[depths[i] for i in at]}) — داخلَ شرطٍ أو دالّة لا يعمل")
    copies = [ln.strip() for ln in lines if re.search(r'cp -[a-z]*f? "\$ROOT/(build/patch_|patches/core|patches/mihrab-)', ln)
              and '"$UP/.mihrab-' in ln]
    assert not copies, ("build.sh ما زال ينسخ الطبقةَ الثالثة إلى جوار الشجرة — لا يقرؤها أحد بعد المنفِّذ:\n   "
                        + "\n   ".join(copies[:5]))
    font = '"${MIHRAB_ARABIC_FONT:-$ROOT/' + M.ARABIC_FONT + '}"'
    assert font in live, f"خطُّ build.sh الافتراضيّ (للترحيب) ليس ARABIC_FONT ({M.ARABIC_FONT}) — وحِّدهما: ‏{font}"

    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الخطّ من build.sh"
    block = _font_export_block(lines)
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-font-")
    try:
        os.makedirs(os.path.join(tmp, "fonts"))
        with open(os.path.join(tmp, "fonts", "alt.woff2"), "wb") as f:
            f.write(b"ALT")
        script = os.path.join(tmp, "font.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write("set -e\nwinpath() { printf '%s' \"$1\"; }\n" + block + '\nprintf "%s" "${MIHRAB_ARABIC_FONT:-}"\n')

        def run(val):
            env = {k: v for k, v in os.environ.items() if k != "MIHRAB_ARABIC_FONT"}
            if val is not None:
                env["MIHRAB_ARABIC_FONT"] = val
            r = subprocess.run([bash, script.replace("\\", "/")], capture_output=True, cwd=tmp, env=env)
            return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")

        rc, out, err = run("fonts/alt.woff2")
        assert rc == 0 and out.endswith("/fonts/alt.woff2") and out != "fonts/alt.woff2", (
            f"خطٌّ بديلٌ بمسارٍ نسبيّ لم يُصدَّر مطلقًا (rc={rc}): «{out}» {err[-200:]}")
        rc, out, err = run("fonts/none.woff2")
        assert rc != 0 and "MIHRAB_ARABIC_FONT" in err, f"خطٌّ بديلٌ غائب لم يوقف build.sh (rc={rc})"
        rc, out, err = run(None)
        assert rc == 0 and out == "", f"بلا MIHRAB_ARABIC_FONT صدّرت الكتلةُ شيئًا: «{out}»"
    finally:
        _rmtree(tmp)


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


@check("المنفِّذ (patches/apply.py): ترتيبٌ، وتوقّفٌ عند الغياب والفشل، و--3way احتياطًا، وتخطٍّ مُعلَن في dev [L3-03]",
       subject="patches/apply.py")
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
        # ‏check (شجرةُ L1 من ملفّات المنبع، بلا حزم): الخطوةُ نفسُها تُتخطّى **باسمها**، وما سواها يعمل كالبناء.
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", "."),
                             ("patcher", "build/patch_b.py", ".")], mode="check")
        skipped = [ln for ln in out.splitlines() if "⏭️" in ln]
        assert rc == 0 and [x for x in f.logged() if x.endswith(".py")] == ["patch_a.py", "patch_b.py"], (
            f"وضعُ check لم يشغّل إلّا ما لا يحتاج الشجرة (rc={rc}، سُجِّل {f.logged()}):\n{out}")
        assert len(skipped) == 1 and "patch_xterm_bidi.py" in skipped[0] and "02/03" in skipped[0], (
            f"وضعُ check تخطّى مرقِّعَ xterm بلا سطرٍ يسمّيه برقمه في الخطّة:\n{out}")
        assert "03/03" in out, f"وضعُ check أعاد ترقيمَ ما بعد المتخطّى، فلا يطابق --dry-run:\n{out}"
        # و dev يبقى كالبناء: ‏dev_sync بلا npm ci يُشغِّل محرّرًا بلا اتّجاه xterm إن تُخطّي فيه.
        open(f.log, "w").close()
        rc, out = f.run(ap, [("patcher", "build/patch_a.py", "."), ("patcher", "build/patch_xterm_bidi.py", ".")],
                        mode="dev")
        assert rc == 2 and f.logged() == [], (
            f"وضعُ dev تخطّى مرقِّعَ xterm بلا node_modules بدل أن يتوقّف (rc={rc}، سُجِّل {f.logged()})")

        # (10) سطرُ الأوامر: ‏--mode افتراضُه build ويُمرَّر، و--tree بلا src/vs يُرفض قبل أيّ تطبيق.
        calls = []
        real_run = ap.run
        ap.run = lambda steps, m, root, tree, mode: calls.append((root, tree, mode)) or 0
        try:
            sink = io.StringIO()
            with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                rc_build = ap.main(["--tree", f.tree])
                rc_dev = ap.main(["--tree", f.tree, "--mode", "dev"])
                rc_check = ap.main(["--tree", f.tree, "--mode", "check"])
                rc_bad = ap.main(["--tree", os.path.join(tmp, "needs")])
        finally:
            ap.run = real_run
        assert rc_build == 0 and rc_dev == 0 and rc_check == 0 and [c[2] for c in calls] == ["build", "dev", "check"], (
            f"سطرُ الأوامر لا يمرّر الوضع كما طُلب، أو افتراضُه ليس build: {calls}")
        assert calls[0][0] == ap.ROOT and calls[0][1] == os.path.abspath(f.tree), f"سطرُ الأوامر يمرّر جذرًا خاطئًا: {calls}"
        assert rc_bad == 2 and len(calls) == 3, f"‏--tree بلا src/vs لم يُرفَض قبل التطبيق (rc={rc_bad})"
    finally:
        _rmtree(tmp)


@check("رُقَعُ النواة تُطبَّق عاديًّا قبل --3way: ملفٌّ عدّله VSCodium بلا تسجيل لا يُسقطها [APPLY-01]",
       subject="patches/apply.py")
def _core_patches_apply_plain_first():
    """‏`git apply --3way` وحدَه يرفض ملفًّا عدّلته رقعُ VSCodium بلا تهيئة.

    الرقعةُ ‎036‎ (مصدرُ ملاحظات الإصدار) سقطت على CI في ثلاثَ عشرةَ دفعةً متتاليةً
    بـ«does not match index» — لا لأنّ سياقَها انجرف، بل لأنّ `--3way` يشترط مطابقةَ
    شجرةِ العمل للفهرس، ورقعُ VSCodium (‏`00-brand-remove-branding`، `12-update-add-cooldown`)
    تمسّ `product.ts` و`update.config.contribution.ts` قبلها **بلا `git add`**. والحارسُ
    المحلّيّ `check_anchors` لم يره: يقيس الرقعةَ على منبعٍ **نظيف**.

    فيُعاد المشهدُ على المنفِّذ: سطرٌ **بعيدٌ عن سياق الرقعة** في الملفّ نفسِه تغيّر بلا تسجيل. الشاهدُ أنّ
    ‏`--3way --check` يرفضها هنا فعلًا؛ والمنفِّذُ يطبّقها عاديًّا بلا احتياط، ويبقى التعديلان. (والاحتياطُ حين
    يُرَدّ العاديّ — سياقٌ تغيّر — يقيسه `_apply_executor_behaviour` (5).)
    """
    ap = _apply_mod()
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-plain-")
    try:
        f = _Fake(os.path.join(tmp, "plain"))
        patch = _diff_repo(f)
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            lines = h.readlines()
        lines[19] = "line 20 — VSCodium\n"
        with open(os.path.join(f.tree, "x.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.writelines(lines)
        pf = os.path.join(f.root, *patch.split("/"))
        assert _git(f.tree, "apply", "--3way", "--check", pf, check_rc=False).returncode, (
            "المِجَسُّ أعمى: ‏--3way يقبل الرقعةَ هنا، فلا يُقاس أنّ العاديَّ أوّلًا")
        rc, out = f.run(ap, [("diff", patch, None)])
        assert rc == 0, f"رقعةٌ ملفُّها عدّله VSCodium بلا تسجيل سقطت — ‏--3way قبل العاديّ؟ [APPLY-01]:\n{out}"
        assert "--3way" not in out, f"المنفِّذ احتاط بـ--3way والعاديُّ ينطبق — العاديُّ أوّلًا [APPLY-01]:\n{out}"
        with open(os.path.join(f.tree, "x.txt"), encoding="utf-8") as h:
            body = h.read()
        assert "line 10 — محراب" in body and "line 20 — VSCodium" in body, "سقط أحدُ التعديلين"
    finally:
        _rmtree(tmp)


@check("أصولُ القشرة في المنفِّذ: الأوراقُ الثلاث، وبايتاتُ الخطّ كما ثُبِّتت، وغيابُ الخطّ قاتل [L3-03 · AR-02]",
       subject="patches/apply.py")
def _apply_shell_assets():
    ap = _apply_mod()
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

            # الشاهد: القاعدةُ التي كانت تكتبها كتلةُ الحقن قبل المنفِّذ، مكتوبةً هنا حرفًا بحرف لا مستورَدةً منه —
            # ‏printf بلا مسافة، ثمّ `\n`، ثمّ الورقةُ كما هي. تغييرُها تغييرٌ في المشحون يُقرَّر هنا عمدًا.
            with open(os.path.join(f.root, "patches", "fonts", "f.woff2"), "rb") as h:
                b64 = base64.b64encode(h.read())
            with open(os.path.join(f.root, "patches", "mihrab-rtl.css"), "rb") as h:
                want = (b'@font-face{font-family:"Kawkab Mono";font-style:normal;font-weight:400;font-display:swap;'
                        b'src:url("data:font/woff2;base64,' + b64 + b'") format("woff2");}\n' + h.read())
            at = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
            assert got == want, (f"بايتاتُ ورقة الاتّجاه تختلف عن القاعدة المثبَّتة ({len(got)} · {len(want)} بايت) — "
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
