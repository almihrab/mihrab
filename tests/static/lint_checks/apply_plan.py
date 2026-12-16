# -*- coding: utf-8 -*-
"""L0-3ب: البناءُ يطبّق خطّةَ التطبيق (‏`APPLY_STEPS`) بمنفِّذها (‏`patches/apply.py`) [L3-03]: كتلةُ الحقن
تستدعيه بوضع build، وbuild.sh يهيّئه ولا ينسخ شيئًا، ومزامنةُ التطوير (‏dev_sync.py) تستدعيه بوضع dev.

وفحوصُ الخطّة والمنفِّذ نفسَيهما انتقلت إلى مرآتيهما [TST-04]: سلامةُ الخطّة إلى patches/manifest.py، وسلوكُ
المنفِّذ إلى patches/apply.py، والشجرةُ الوهميّة التي يُشغَّل عليها إلى المساعد `_apply.py`.
"""
import contextlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types

from lint_checks._apply import _Fake, _GIT_ISOLATED, _apply_mod, _diff_repo, _env, _rmtree
from lint_checks._sh import _sh_block_depths
from lint_checks.core import BUILD, M, _bash, check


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
