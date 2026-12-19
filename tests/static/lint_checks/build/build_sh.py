# -*- coding: utf-8 -*-
"""فحوصُ `build/build.sh`، بترتيبها: كلُّ مرقِّعٍ في L3_BUILD_PATCHERS يُستدعى منه لا للتحقّق وحدَه؛ ويهيّئ
المنفِّذ: يصدّر MIHRAB_ROOT، ويفحص الخطّةَ قبل المنبع، والخطُّ البديلُ مطلقٌ وغيابُه قاتل، ولا ينسخ شيئًا [L3-03]؛
ويرقّع get_repo.sh قبل أن يبدأ dev/build.sh [NET-01]؛ ورقمُ الإصدار من ساعة الإيداع ويصل إلى dev/build.sh، ويبقى
لختم المنبع حيث لا يصحّ ختمُ الإيداع [VER-01].

منقولةٌ كما هي [TST-04]: الأوّلُ من manifest.py، والثاني من apply_plan.py، والثلاثةُ الأخيرة من نقطة الدخول ومعها
مُشغِّلُ كتلة الإصدار `_ver_block_run` وثوابتُه. يكتشفها L0 (‏`_discover`) بلا سطرِ
استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.build_sh` (ثانية)،
و`--where build/build.sh` يسردها.
"""
import os
import re
import subprocess
import sys
import tempfile

from lint_checks._apply import _rmtree
from lint_checks._sh import _posix, _sh_block_depths
from lint_checks._framework import BUILD, M, ROOT, _bash, _read, check


@check("كلُّ مرقِّعٍ في L3_BUILD_PATCHERS يُستدعى من build.sh لا للتحقّق وحدَه",
       subject="build/build.sh", reads=["patches/manifest.py"])
def _l3_build_patchers_called():
    """مرقِّعُ المخرَج لا يُنسَخ ولا يُحقَن: يُستدعى من `build.sh` بعد البناء، وهذا وحدَه ما يجعله يعمل.

    والفحوصُ القائمة خاصّةٌ بمرقِّعٍ واحدٍ كلٌّ منها، فمرقِّعٌ جديدٌ يُسجَّل في المانيفست ولا يُستدعى
    كان يبقى أخضرَ ويُشحَن المنتجُ بلا أثره. ويُطلَب استدعاءٌ **يعدّل** بالمفسِّر
    (‏`"$PY_BIN" "$ROOT/build/<name>" "…`): لا استدعاءُ `--verify` وحدَه — التحقّقُ من ترقيعٍ لم يقع
    يفشل لكنّه لا يُثبت أنّ أحدًا يرقّع — ولا سطرُ `cp` الذي ينسخ مرقِّعًا ذا مرحلتين إلى المنبع.

    وحدٌّ معروف: يكفي استدعاءٌ واحد، فلا يُشترَط لكلّ مجلّد هدف (سطحُ المكتب · الويب · الثابت) —
    ذاك يحتاج أن يعرف المانيفستُ أهدافَ كلّ مرقِّع، وموضعُه المانيفستُ الكامل.
    """
    build_sh = _read(os.path.join(ROOT, "build/build.sh"))
    live = [ln for ln in build_sh.splitlines() if not ln.lstrip().startswith("#")]
    names = list(M.L3_BUILD_PATCHERS)
    assert names, "L3_BUILD_PATCHERS فارغة — عمِيَ الفحص"
    uncalled = [n for n in names
                if not any(f'"$PY_BIN" "$ROOT/build/{n}" "' in ln for ln in live)]
    assert not uncalled, (
        f"مرقِّعاتُ L3_BUILD_PATCHERS لا يستدعيها build.sh للترقيع: {uncalled} — تُسجَّل ولا تعمل")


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


# ── يرقّع get_repo.sh قبل dev/build.sh [NET-01]، ورقمُ الإصدار من ساعة الإيداع [VER-01] (من نقطة الدخول)
@check("build.sh يرقّع get_repo.sh قبل أن يبدأ dev/build.sh [NET-01]",
       subject="build/build.sh")
def _build_sh_runs_get_repo_retry():
    """مرقِّعٌ لا يُستدعى لا يحمي شيئًا، ومرقِّعٌ يُستدعى بعد `dev/build.sh` يرقّع ملفًّا قد لُقِّم."""
    b = _read(os.path.join(BUILD, "build.sh"))
    call = b.find('"$ROOT/build/patch_get_repo_retry.py" "$UP/get_repo.sh"')
    start = b.find("bash dev/build.sh")
    assert call != -1, "build.sh لا يستدعي patch_get_repo_retry.py [NET-01]"
    assert start != -1 and call < start, "build.sh يرقّع get_repo.sh بعد أن يبدأ dev/build.sh [NET-01]"


# إيداعٌ ساعتُه معروفة: 2026-12-07 ‏20:51 UTC، يومُ السنة 341 ⇒ ‏341×24+20 = 8204 (‏0989e19 بُني بـ1.143.18204).
_VER_AT = "2026-12-07T20:51:36Z"


# ‏ساعةُ المؤلّف يومًا قبلها: الدمجُ بـrebase وcherry-pick يُبقيانها قديمة، والرقمُ من ساعة الإيداع وحدها.
_VER_AUTHOR_AT = "2026-12-06T09:10:00Z"


# ‏منطقةٌ غيرُ UTC (‏UTC+3، صيغةٌ يفهمها POSIX وويندوز): عدّاءاتُ CI على UTC فلا يظهر عليها ختمٌ بالساعة المحلّيّة.
_VER_TZ = "AST-3"


def _ver_block_run(tag="1.143.1", git=True, at=_VER_AT, **env):
    """⇒ (رمزُ الخروج، الرقمُ كما يراه أمرٌ ابنٌ كـ`dev/build.sh`، السجلّ) لكتلة [VER-01] من build.sh
    مستخرَجةً، تحت `set -euo pipefail`، في جذرٍ مؤقّت: `jq` مزيَّفٌ يعيد `tag`، و`ROOT` مستودعٌ بإيداعٍ
    ساعتُه `at` وساعةُ مؤلّفه `_VER_AUTHOR_AT` (أو مجلّدٌ بلا git)، و`TZ` منطقةٌ غيرُ UTC."""
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الإصدار [VER-01]"
    b = _read(os.path.join(BUILD, "build.sh"))
    i = b.find("# ── [VER-01]")
    j = b.find('log "الإصدار: ${RELEASE_VERSION', i)
    assert i != -1 and j != -1, "كتلةُ [VER-01] غائبةٌ من build.sh"
    block = b[i:b.index("\n", j) + 1]
    with _tf.TemporaryDirectory() as d:
        up, tools, root = (os.path.join(d, x) for x in ("up", "bin", "root"))
        for x in (os.path.join(up, "upstream"), tools, root):
            os.makedirs(x)
        with open(os.path.join(up, "upstream", "stable.json"), "w", encoding="utf-8") as fh:
            fh.write('{"tag": "%s"}\n' % tag)
        with open(os.path.join(tools, "jq"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("#!/bin/sh\necho %s\n" % tag)
        os.chmod(os.path.join(tools, "jq"), 0o755)
        genv = dict(os.environ, GIT_CEILING_DIRECTORIES=d.replace("\\", "/"), TZ=_VER_TZ)
        for k in ("RELEASE_VERSION", "SKIP_SOURCE"):
            genv.pop(k, None)
        if git:
            ge = dict(genv, GIT_COMMITTER_DATE=at, GIT_AUTHOR_DATE=_VER_AUTHOR_AT)
            # ‏بلا توقيع: إعدادُ git العامّ قد يوقّع بمفتاح المطوّر وينتظر كلمةَ سرّه
            for cmd in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                         "commit", "-q", "--allow-empty", "-m", "t"]):
                subprocess.run(["git", "-C", root] + cmd, env=ge, check=True, capture_output=True, timeout=60)
        sp = os.path.join(d, "s.sh")
        # ‏PATH يُمدّ داخل bash: على ويندوز فاصلُ PATH الخارجيّ `;` لا يحتمل `/c/…`
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("set -euo pipefail\nPATH=\"$2:$PATH\"\nlog() { echo \"$*\"; }\ncd \"$1\"\n" + block
                     + "bash -c 'echo \"RV=${RELEASE_VERSION:-}\"'\n")
        e = dict(genv, ROOT=root.replace("\\", "/"), PY_BIN=sys.executable.replace("\\", "/"), **env)
        r = subprocess.run([bash, sp.replace("\\", "/"), up.replace("\\", "/"), _posix(tools)], env=e, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
    m = re.search(r"^RV=(.*)$", r.stdout, re.M)
    return r.returncode, (m.group(1) if m else None), r.stdout + r.stderr


@check("رقمُ الإصدار من ساعة الإيداع، ويصل إلى dev/build.sh [VER-01]",
       subject="build/build.sh")
def _release_version_from_commit():
    """المنصّاتُ الخمس تبني الإيداعَ نفسَه في ساعاتٍ مختلفة: رقمٌ من ساعة البناء يفترق (‏0989e19:
    ‏macOS arm64 ‏18205 والبقيّةُ 18204). والرقمُ يُصدَّر، فيراه `dev/build.sh` ثمّ `get_repo.sh`."""
    rc, rv, log = _ver_block_run()
    assert rc == 0 and rv == "1.143.18204", (
        "إيداعٌ في %s ⇒ الرقمُ %r (خروج %d)، والمطلوب 1.143.18204 — الرقمُ من ساعة الإيداع لا ساعةِ البناء "
        "[VER-01]\n%s" % (_VER_AT, rv, rc, log[-300:]))
    # ‏2027-01-01 ‏03:00 UTC: يومُ السنة 1 ⇒ ‏1×24+3 = 27، يُحشى إلى 0027 كما يحشو المنبع.
    rc, rv, _ = _ver_block_run(at="2027-01-01T03:00:00Z")
    assert rc == 0 and rv == "1.143.10027", (
        "إيداعٌ في 2027-01-01T03:00Z ⇒ الرقمُ %r، والمطلوب 1.143.10027 — الساعةُ أربعُ خاناتٍ محشوّةٌ بالأصفار "
        "[VER-01]" % rv)
    rc, rv, _ = _ver_block_run(RELEASE_VERSION="1.143.10001")
    assert rc == 0 and rv == "1.143.10001", "رقمٌ مضبوطٌ سلفًا صار %r — يُحترم ولا يُكتب فوقه [VER-01]" % rv
    b = _read(os.path.join(BUILD, "build.sh"))
    assert -1 < b.find("# ── [VER-01]") < b.find("bash dev/build.sh"), "كتلةُ [VER-01] بعد dev/build.sh — لا تصله [VER-01]"


@check("رقمُ الإصدار يبقى لختم المنبع حيث لا يصحّ ختمُ الإيداع [VER-01]",
       subject="build/build.sh")
def _release_version_fallbacks():
    """بلا git لا ساعةَ إيداع؛ ووسمٌ رقمُه الثالث غيرُ خانةٍ من 0–5 يرفضه تعبيرُ `get_repo.sh` من رقمٍ
    جاهز فيُسقط البناء؛ ومع SKIP_SOURCE=yes الرقمُ من dev/build.env والسجلُّ يقول ذلك."""
    rc, rv, _ = _ver_block_run(git=False)
    assert rc == 0 and rv == "", "بلا git ⇒ الرقمُ %r (خروج %d)، والمطلوب ألّا يُضبط [VER-01]" % (rv, rc)
    for tag in ("1.143.6", "1.143.10"):
        rc, rv, _ = _ver_block_run(tag=tag)
        assert rc == 0 and rv == "", (
            "الوسم %s ⇒ الرقمُ %r — يرفضه get_repo.sh فيسقط البناء، والمطلوب ألّا يُضبط [VER-01]" % (tag, rv))
    rc, rv, log = _ver_block_run(SKIP_SOURCE="yes")
    assert rc == 0 and rv == "" and "dev/build.env" in log and "1.143.1" not in log, (
        "SKIP_SOURCE=yes ⇒ الرقمُ %r والسجلّ %r — dev/build.env هو المصدر، ولا يُطبع رقمٌ لا يُبنى به "
        "[VER-01]" % (rv, log[-200:]))
