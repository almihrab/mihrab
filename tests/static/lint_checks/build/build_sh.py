# -*- coding: utf-8 -*-
"""فحوصُ `build/build.sh`، بترتيبها: كلُّ مرقِّعٍ في L3_BUILD_PATCHERS يُستدعى منه لا للتحقّق وحدَه؛ ويهيّئ
المنفِّذ: يصدّر MIHRAB_ROOT، ويفحص الخطّةَ قبل المنبع، والخطُّ البديلُ مطلقٌ وغيابُه قاتل، ولا ينسخ شيئًا [L3-03]؛
ويرقّع get_repo.sh قبل أن يبدأ dev/build.sh [NET-01]؛ ورقمُ الإصدار من ساعة الإيداع ويصل إلى dev/build.sh، ويبقى
لختم المنبع حيث لا يصحّ ختمُ الإيداع [VER-01]؛ ويجهّز كلَّ أصلٍ معلَن سطرًا سطرًا من مسارٍ موجود في المجلّد الذي يقرؤه
الحقن، ومساعدُه يعضّ على كتلةٍ فاسدة (اختبارٌ ذاتيّ) [L0-7]؛ وخطُّ صفحة الترحيب تصحبه رخصتُه، وغيابُها يوقف
البناء [LIC-02]؛ ولا وجهةَ منبعٍ مضروبةً في رُقَع البناء (‏GH_REPO_PATH وORG_NAME وبوّابةُ الحزمة) [BR-05].

منقولةٌ كما هي [TST-04]: الأوّلُ من manifest.py، والثاني من apply_plan.py، والبقيّةُ من نقطة الدخول إلّا فحصَ
[LIC-02] فقد كُتب هنا، ومعها مُشغِّلُ كتلة الإصدار `_ver_block_run` وثوابتُه (والاختبارُ الذاتيّ جزءُ التجهيز من اختبار الهويّة الذاتيّ). وشكلُ الكتلة في
المساعد `_brand_stage.py`، ومسحُ ملفّات السياسة الذي يقرؤه فحصُ [BR-05] في `_policy.py`.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.build_sh` (ثوانٍ)،
و`--where build/build.sh` يسردها.
"""
import os
import re
import subprocess
import sys
import tempfile

from lint_checks._apply import _rmtree
from lint_checks._brand_stage import (_STAGE_END, _STAGE_FIX, _STAGE_FIXED, _STAGE_SRC, _STAGE_START, _STAGE_WHERE,
                                       _diff_msg, _stage_errors)
from lint_checks._sh import _posix, _sh_block, _sh_block_depths
from lint_checks._framework import B, BUILD, M, ROOT, _bash, _read, _upstream, _urls_mod, check
from lint_checks._policy import _policy_tree_problems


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


# ── تجهيزُ أصول الهويّة [L0-7] (من نقطة الدخول)
def _stage_lines():
    return _sh_block(_read(os.path.join(BUILD, "build.sh")), _STAGE_START, _STAGE_END, _STAGE_SRC, _STAGE_FIX)


def _stage_outside():
    """أسطرُ build.sh خارج كتلة التجهيز، بلا التعليق."""
    text = _read(os.path.join(BUILD, "build.sh"))
    _sh_block(text, _STAGE_START, _STAGE_END, _STAGE_SRC, _STAGE_FIX)  # يرفع برسالةٍ إن غابت علامة
    a = text.index(_STAGE_START)
    b = text.index(_STAGE_END, a)
    return [ln for ln in (text[:a] + text[b:]).splitlines() if not ln.lstrip().startswith("#")]


def _stage_all_errors(lines, outside=()):
    """كلُّ أخطاء التجهيز: الشكلُ السطريّ (‏_stage_errors)، ووجودُ المصادر، ومطابقةُ BRANDING_STAGE، وألّا
    يمسّ build.sh خارج الكتلة مجلّدَ التجهيز (‏`rm -rf "$UP"/.mihrab-b*` بعدها يمحوه قبل الحقن)."""
    import re
    errs, tested, pairs = _stage_errors(lines)
    for ln in outside:
        t = ln.strip()
        if re.search(r"\.mihrab-branding|\bBRAND_(SRC|STAGE)\b|\.m[\w-]*[*{]|\bgit\b.*\bclean\b", t) or (
                re.search(r"\bfind\b.*-(delete|exec)\b", t) and re.search(r'\$\{?UP\b|\.mihrab', t)):
            errs.append(f"سطرٌ خارج كتلة التجهيز يمسّ مجلّدَها أو متغيّراتها: {t} (build/build.sh خارج الكتلة "
                        f"من BRAND_SRC= إلى BSH=: انقله داخلها أو أزِل ذكرَ المجلّد)")
    if not pairs:
        errs.append("build.sh: لا سطر cp من $BRAND_SRC إلى $BRAND_STAGE (تغيّر شكلُ كتلة التجهيز؟)")
    for rel in sorted(tested | {s for s, _n in pairs}):
        if not os.path.isfile(os.path.join(ROOT, "assets", "branding", rel)):
            errs.append(f"build.sh يجهّز assets/branding/{rel} وهو غير موجود — يتخطّاه [[ -f ]] بصمت")
    want = {(s[len("assets/branding/"):], n) for s, n in B.BRANDING_STAGE}
    if pairs != want:
        errs.append(_diff_msg("build.sh ≠ BRANDING_STAGE", [
            ("في BRANDING_STAGE ولا سطرَ تجهيزٍ له", want - pairs),
            ("سطرُ تجهيزٍ بلا صفٍّ في BRANDING_STAGE", pairs - want)], _STAGE_WHERE))
    return errs


@check("build.sh يجهّز كلَّ أصلٍ معلَن (مصدر ← اسمُ التجهيز) سطرًا سطرًا من مسارٍ موجود، في المجلّد الذي يقرؤه الحقن",
       subject="build/build.sh",
       reads=["assets/branding/manifest.py"] + sorted({s for s, _n in B.BRANDING_STAGE}))
def _branding_stage_sources():
    # كلُّ سطر تجهيز ‎[[ -f "$BRAND_SRC/<مسار>" ]] && cp‎ يتخطّى النسخَ **بصمت** إن أخطأ المسار أو
    # الاسم؛ وcode.png/code.icns يتخطّاهما الحقنُ أيضًا إن غابا، فيُشحن شعارُ VSCodium والفحوصُ خضراء.
    # واتّساقُ الجداول (أسماءُ التجهيز = أسماءُ الحقن …) في _branding_inject_table.
    errs = _stage_all_errors(_stage_lines(), _stage_outside())
    assert not errs, " · ".join(errs)


# ‏وأجزاءُ الحقن والسلوك والجداول في مرآة patch_bundle_extensions.py [TST-04].
@check("مساعدُ L0 لتجهيز الهويّة في build.sh يعضّ على كتلةٍ فاسدة (اختبارٌ ذاتيّ)",
       subject="build/build.sh", reads=["assets/branding/manifest.py"])
def _stage_helper_selftest():
    # التجهيزُ في build.sh: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر بخطئها المقصود.
    try:
        st = _stage_lines()
        st_ok = not _stage_all_errors(st, _stage_outside())
    except AssertionError:  # علامةٌ غائبة: يقولها حارسُ التجهيز مرّةً واحدة
        st, st_ok = [], False
    if st_ok:  # معطوب ⇒ يُحمِّر حارسُه؛ لا يُختبر المساعدُ عليه هنا
        def at(pred, label):
            k = next((i for i, ln in enumerate(st) if pred(ln.strip())), None)
            assert k is not None, f"لا سطرَ «{label}» في كتلة التجهيز (تغيّر شكلُها؟)"
            return k

        def edit_line(k, new):
            out = list(st)
            out[k] = new
            return out
        # فرعُ ‎`if [[ -f ]]; then … fi`‎ في المحلّل (لا يستعمله build.sh اليوم، وقد يعود):
        # يُركَّب في آخر الكتلة، فتُختبر به طفراتُه.
        st = st + ['if [[ -f "$BRAND_SRC/logo/mihrab-mark-color-256.png" ]]; then',
                   '  cp -f "$BRAND_SRC/logo/mihrab-mark-color-256.png" "$BRAND_STAGE/x.png"',
                   'fi']
        assert not _stage_errors(st)[0], "الكتلةُ الاصطناعيّة (‏if) مرفوضةٌ شكلًا"
        ones = [i for i, ln in enumerate(st)
                if re.match(r'\[\[ -f "\$BRAND_SRC/[^"$]+" \]\] && cp -f', ln.strip())]
        assert len(ones) >= 2, "أقلُّ من سطرَي تجهيزٍ ثابتَين في build.sh (تغيّر شكلُ الكتلة؟)"
        src2 = re.search(r'cp -f "\$BRAND_SRC/([^"]+)"', st[ones[1]]).group(1)
        k_cp = at(lambda t: t.startswith('cp -f "$BRAND_SRC/'), "cp تحت شرط")
        k_if = at(lambda t: t.startswith('if [[ -f "$BRAND_SRC/'), "if [[ -f ]]")
        k_dir = at(lambda t: t == _STAGE_FIXED[1], "BRAND_STAGE=")
        UNK = "سطرُ تجهيزٍ بشكلٍ غير معروف"
        sbad = {
            "نسخٌ معطَّل بـ:": (edit_line(ones[0], ": " + st[ones[0]].lstrip()), UNK),
            "echo cp": (edit_line(k_cp, "echo " + st[k_cp].lstrip()), UNK),
            "نسخٌ بـ|| true": (edit_line(k_cp, st[k_cp] + " || true"), UNK),
            "مجلّدٌ محرَّف": (edit_line(k_dir, 'BRAND_STAGE="$UP/.mihrab-brandng"'), "BRAND_STAGE يجب أن يكون"),
            "rm بعد التجهيز": (st + ['rm -rf "$BRAND_STAGE"'], UNK),
            "BRAND_SRC ثانٍ": (st + ['BRAND_SRC="$ROOT/assets/brandingX"'], UNK),
            "سطرُ rm/mkdir مكرَّر": (st + [_STAGE_FIXED[2]], "يرد 2 مرّة"),
            "rm/mkdir قبل الإسناد": ([x for x in st if x.strip() != _STAGE_FIXED[2]][:k_dir] + [_STAGE_FIXED[2]]
                                     + [x for x in st if x.strip() != _STAGE_FIXED[2]][k_dir:], "قبل إسناد"),
            "سطرٌ ثابت داخل شرط": (st[:k_if + 1] + [_STAGE_FIXED[2]] + st[k_if + 1:], "داخل حلقةٍ أو شرط"),
            "يفحص شيئًا وينسخ غيره": (edit_line(ones[0], re.sub(r'(cp -f "\$BRAND_SRC/)[^"]+"',
                                                                 r"\g<1>" + src2 + '"', st[ones[0]])), "وينسخ"),
            "نسخٌ تحت شرطٍ آخر": (edit_line(k_if, re.sub(r'(\$BRAND_SRC/[^"]+)"', r'\1x"', st[k_if], count=1)),
                                  "مصدرِه وحده"),
            "تجهيزٌ تحت ‎false && {‎": (st[:ones[0]] + ["false && {", st[ones[0]], "}"] + st[ones[0] + 1:], UNK),
            "سطرُ ‎[[ -f ]] && cp‎ داخل شرط": (st[:k_if + 1] + [st[ones[0]]] + st[k_if + 1:], "تحت شرطٍ آخر"),
        }
        for label, (lines, want) in sbad.items():
            assert lines != st, f"طفرةُ التجهيز «{label}» لم تغيّر شيئًا"
            e = _stage_errors(lines)[0]
            assert any(want in x for x in e), f"_stage_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"
        for extra in ('rm -rf "$UP/.mihrab-branding"', 'rm -rf "$UP"/.mihrab-b*', 'BRAND_STAGE="$UP/x"',
                      'rm -rf "$UP"/.mihrab*', 'rm -rf "$UP"/.m*', 'git -C "$UP" clean -fdx',
                      'find "$UP" -name ".mihrab*" -delete', 'rm -rf "$UP"/.mihrab-{branding,x}',
                      """find "$UP" -name '.mihrab*' -exec rm -rf {} +""", 'find "$UP" -mindepth 1 -delete',
                      'find "${UP}" -maxdepth 1 -exec rm -rf {} +'):
            e = _stage_all_errors(st, _stage_outside() + [extra])
            assert any("خارج كتلة التجهيز" in x for x in e), f"_stage_all_errors لا يرى خارجَ الكتلة: {extra}"


# ── خطُّ الترحيب تصحبه رخصتُه [LIC-02]
_WELCOME_FONT_START = 'ARABIC_FONT_SRC="'
_WELCOME_FONT_END = "# ── الطبقةُ الثالثة [L3-03]"


@check("خطُّ صفحة الترحيب تصحبه رخصتُه، وغيابُها بجانب الخطّ يوقف build.sh [LIC-02]", subject="build/build.sh")
def _welcome_font_license():
    """‏OFL-1.1 (البندُ ٢) يشترط أن تصحب الرخصةُ كلَّ نسخةٍ من الخطّ تُشحن، والخطُّ لا يحمل إلّا رابطَها.
    وقِيس الإصدارُ 1.143.18359 فإذا نسخةُ الترحيب بلا رخصتها. فتُشغَّل كتلةُ الخطّ من build.sh على مجلّدٍ مؤقّت
    مرّتين: بلا رخصةٍ بجانب الخطّ يتوقّف البناء قبل أن يُكتب شيءٌ في media/، وبها تُنسخ إليها بالبايت."""
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة خطّ الترحيب من build.sh"
    block = _sh_block(_read(os.path.join(BUILD, "build.sh")), _WELCOME_FONT_START, _WELCOME_FONT_END,
                      "build/build.sh", "tests/static/lint_checks/build/build_sh.py (_WELCOME_FONT_*)")
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-lic02-")
    try:
        fonts = os.path.join(tmp, "fonts")
        os.makedirs(fonts)
        os.makedirs(os.path.join(tmp, "ext", "mihrab-welcome"))
        with open(os.path.join(fonts, "k.woff2"), "wb") as f:
            f.write(b"wOF2")
        script = os.path.join(tmp, "welcome.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write('set -e\nlog() { :; }\nSTAGE_EXT="$PWD/ext"\n' + "\n".join(block) + "\n")
        env = dict(os.environ, MIHRAB_ARABIC_FONT=_posix(os.path.join(fonts, "k.woff2")))
        media = os.path.join(tmp, "ext", "mihrab-welcome", "media")

        def run():
            r = subprocess.run([bash, _posix(script)], capture_output=True, cwd=tmp, env=env)
            return r.returncode, r.stderr.decode("utf-8", "replace")

        rc, err = run()
        assert rc != 0 and "LIC-02" in err and "MIHRAB_ARABIC_FONT" in err and not os.path.exists(media), (
            f"خطٌّ بلا رخصةٍ بجانبه لم يوقف كتلةَ الترحيب في build.sh قبل أن يُكتب شيءٌ في media/، "
            f"برسالةٍ تقول ما يُفعل (rc={rc}): {err[-300:]}")
        lic = b"Copyright x\nSIL Open Font License, Version 1.1\n"
        with open(os.path.join(fonts, "OFL.txt"), "wb") as f:
            f.write(lic)
        rc, err = run()
        assert rc == 0, f"كتلةُ الترحيب فشلت والرخصةُ بجانب الخطّ (rc={rc}): {err[-300:]}"
        shipped = os.path.join(media, "kawkab-mono.OFL.txt")
        assert os.path.isfile(shipped) and open(shipped, "rb").read() == lic, (
            "رخصةُ الخطّ لم تُنسخ بالبايت إلى media/kawkab-mono.OFL.txt في امتداد الترحيب")
    finally:
        _rmtree(tmp)


# ── لا وجهةَ منبعٍ مضروبةً في رُقَع البناء [BR-05] (من نقطة الدخول)
@check("لا وجهةَ منبعٍ مضروبةً في رُقَع البناء [BR-05]",
       subject="build/build.sh", reads=["urls.json", "build/patch_win_metadata.py", "build/patch_dev_build_env.py"])
def _no_upstream_repo_in_generated_patches():
    """‏`!!GH_REPO_PATH!!` افتراضُه `VSCodium/vscodium`، ولم نضبطه فورثنا وجهتَه.

    والأثرُ ليس نظريًّا: لوحُ الترحيب كان يجلب `announcements-extra.json` من مستودع
    المنبع في كلّ فتحةٍ أولى — يُخبِره بكلّ زائرٍ جديد، ويعرض إعلاناتِه داخل لوحِنا
    لو نُشرت. قِيس حيًّا على الموقع المنشور عبر CDP.

    ولم تمسكه طبقةٌ واحدة: عنوانٌ مضروبٌ في الحزمة المصغَّرة لا مفتاحٌ في
    ‏`product.json` — وبوّاباتُنا تفحص `product.json` والنصَّ المخبوز.
    """
    sh = _read(os.path.join(BUILD, "build.sh"))
    # يُقاس الإسنادُ الوحيد: الأوّلُ وحده كان يُقرأ، فإسنادٌ ثانٍ بعده (بـ`export` أو بلا) يغيّر ما
    # يُضرَب في الرُّقَع ولا يُرى، وسطرٌ معلَّقٌ قبله يُطابَق مكانَه فيحجبه. فالتعليقُ يُفرَّغ أوّلًا.
    _sh_code = "\n".join("" if ln.lstrip().startswith("#") else ln for ln in sh.splitlines())
    # والبادئاتُ كلُّها كما في حارس هدف النفق: المتغيّرُ مُصدَّرٌ من قبل، فـ`readonly` و`declare -g` يغيّرانه أيضًا.
    _gh_sets = re.findall(r'^[ \t]*(?:(?:export|local|readonly|declare|typeset)(?:[ \t]+-\w+)*[ \t]+)?'
                          r'GH_REPO_PATH\+?=.*$',
                          _sh_code, re.M)
    assert len(_gh_sets) <= 1 and not re.search(r'\bunset[ \t]+(?:-v[ \t]+)?GH_REPO_PATH\b|\bprintf[ \t]+-v[ \t]*GH_REPO_PATH\b', _sh_code), (
        "‏GH_REPO_PATH يُعاد إسنادُه أو يُلغى في build.sh: " + " · ".join(s.strip() for s in _gh_sets)
        + " — الإسنادُ الوحيدُ يُقاس [BR-05]")
    m = re.search(r'^[ \t]*export[ \t]+GH_REPO_PATH="([^"]+)"[ \t]*$', _sh_code, re.M)
    assert m, ("‏build.sh لا يضبط GH_REPO_PATH — يُورَث `VSCodium/vscodium` "
               "فيجلب لوحُ الترحيب إعلاناتِ المنبع ويُخبِره بزائرِنا")
    val = m.group(1)
    # والمسارُ يُشتقّ من `repo` في urls.json [URL-01]: المشتقُّ يُقاس بقيمته المحلولة، والحرفيُّ بنصّه.
    # وصيغةٌ أخرى فيها `$` (‏`${_REPO#https://github.com}` بلا الشرطة) تُخرج `/<منظّمة>/<اسم>`
    # فتُضرَب في رُقَع المنبع والحارسُ يراها نصًّا بلا «vscodium» فيمرّ: فلا يُقبَل إلّا الصيغةُ المعروفة.
    _repo_path = _urls_mod().load()["repo"].replace("https://github.com/", "", 1)
    if val == "${_REPO#https://github.com/}":
        assert re.search(r'^_REPO="\$\(url_get repo\)" \|\| exit 1$', _sh_code[:m.start()], re.M), (
            "‏GH_REPO_PATH يُشتقّ من `$_REPO` و`_REPO` لا يُقرأ من urls.json قبله (‏`url_get repo`) [BR-05]")
        val = _repo_path
    assert "$" not in val, (
        "‏GH_REPO_PATH بصيغةِ اشتقاقٍ غيرِ معروفة: " + val + " — المقبولةُ `${_REPO#https://github.com/}` [BR-05]")
    assert "vscodium" not in val.lower() and "microsoft" not in val.lower(), \
        "‏GH_REPO_PATH يشير إلى المنبع: " + val
    assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", val) and val == _repo_path, (
        "‏GH_REPO_PATH ليس `<منظّمة>/<اسم>` من `repo` في urls.json: " + repr(val) + " لا " + repr(_repo_path)
        + " [BR-05]")

    # و`!!ORG_NAME!!` كذلك: افتراضُه `VSCodium`، فكان مفتاحُ سجلّ السياسات الذي يضبطه مديرُ
    # التقنية `Software\Policies\VSCodium\Mihrab`، وناشرُ `rcedit` في الثنائيّات المرافقة باسم
    # المنبع. وقيمتُه **الناشرُ نفسُه** في `patch_win_metadata.py`: اسمان لجهةٍ واحدة يتباعدان
    # صامتَين، فيقول التوقيعُ شيئًا والسجلُّ شيئًا. ويُصدَّر قبل `dev/build.sh` الذي يقرؤه.
    org = re.search(r'^export\s+ORG_NAME="([^"]+)"', sh, re.M)
    assert org, ("‏build.sh لا يضبط ORG_NAME — يُورَث `VSCodium` في مفتاح سجلّ السياسات "
                 "وفي ناشرِ الثنائيّات [BR-05]")
    company = re.search(r'^COMPANY = "([^"]+)"', _read(os.path.join(BUILD, "patch_win_metadata.py")), re.M)
    # وعنوانُ الناشر في المثبِّت هو `site` من urls.json — متوقَّعٌ لا يُقرأ من المرقِّع: قراءةُ مفتاحٍ
    # آخرَ (‏`app`) لا تضيف نطاقًا حرفيًّا فلا يراها [URL-01].
    import importlib.util as _ilu
    _ws = _ilu.spec_from_file_location("_win_metadata", os.path.join(BUILD, "patch_win_metadata.py"))
    _wm = _ilu.module_from_spec(_ws)
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        _ws.loader.exec_module(_wm)
    finally:
        sys.dont_write_bytecode = _dwb
    _want = "AppPublisherURL=" + _urls_mod().load()["site"]
    _pub = [r[1] for _f, _m, reps in _wm.FILES for r in reps if str(r[1]).startswith("AppPublisherURL=")]
    assert _pub == [_want], (
        "‏AppPublisherURL ليس `site` من urls.json: " + repr(_pub) + " لا " + repr(_want) + " [BR-05]")
    # ورابطا الدعم والتحديثات تحت `repo`: يُطبَعان في ثنائيٍّ موقَّعٍ لا يُستردّ.
    _repo = _urls_mod().load()["repo"]
    for _k, _tail in (("AppSupportURL=", "/issues"), ("AppUpdatesURL=", "/releases")):
        _got = [r[1] for _f, _m, reps in _wm.FILES for r in reps if str(r[1]).startswith(_k)]
        assert _got == [_k + _repo + _tail], (
            "‏" + _k[:-1] + " ليس تحت `repo` من urls.json: " + repr(_got) + " [BR-05]")
    assert company and org.group(1) == company.group(1), (
        "‏ORG_NAME في build.sh (" + org.group(1) + ") غيرُ `COMPANY` في patch_win_metadata.py ("
        + (company.group(1) if company else "؟") + ") — الناشرُ اسمان [BR-05]")
    # والأوّلُ وحده كان يُقرأ: تصديرٌ ثانٍ بقيمةٍ أخرى أو `unset` قبل النداء يمرّان.
    assert len(re.findall(r'^[ \t]*(?:export[ \t]+)?ORG_NAME=', sh, re.M)) == 1 \
        and not re.search(r'\bunset[ \t]+(?:-v[ \t]+)?ORG_NAME\b', sh), (
        "‏ORG_NAME يُسنَد في build.sh أكثرَ من مرّةٍ أو يُلغى — الأوّلُ وحده يُقاس [BR-05]")
    run_dev = sh.find('\nbash dev/build.sh ')
    # وغيابُ النداء غيرُ تأخّر التصدير: ‏`-1` كان يُقرأ «يُصدَّر بعده» فيدلّ على غير العطب.
    assert run_dev >= 0, "‏build.sh لا ينادي `bash dev/build.sh ` — تغيّرت نقطةُ الدخول؟ [BR-05]"
    assert org.start() < run_dev, "‏ORG_NAME يُصدَّر بعد `bash dev/build.sh` — لا يبلغ الرُقَع [BR-05]"
    # و`dev/build.sh` يدهسه بلا شرطٍ كما كان يدهس GH_REPO_PATH: المرقِّعُ يُعيد له الأدب.
    dev_env = _read(os.path.join(BUILD, "patch_dev_build_env.py"))
    vars_m = re.search(r'^VARS = \(([^)]*)\)', dev_env, re.M)
    assert vars_m and '"ORG_NAME"' in vars_m.group(1) and '"GH_REPO_PATH"' in vars_m.group(1), (
        "‏patch_dev_build_env.py لا يُعيد أدبَ `${VAR:-…}` إلى ORG_NAME وGH_REPO_PATH معًا — "
        "‏`dev/build.sh` يدهس ما صدّره build.sh [BR-05]")

    # مرسًى موجب: الرُقَعُ التي تستهلك العنصرَ النائبَ ما زالت موجودة. لو زالت، صار
    # الحارسُ يفرض متغيّرًا بلا أثر — وذلك يوهم بحمايةٍ لم تعد قائمة.
    pdir = _upstream("patches", "مرسى !!GH_REPO_PATH!! ووجهةُ المنبع الحرفيّة في رُقَعه [BR-05]")
    if pdir:
        users = [n for n in sorted(os.listdir(pdir))
                 if n.endswith(".patch") and "!!GH_REPO_PATH!!" in _read(os.path.join(pdir, n))]
        assert users, ("لا رقعةَ تستعمل !!GH_REPO_PATH!! — إمّا زالت الرُقَعُ فالمتغيّرُ "
                       "بلا أثر، وإمّا صارت تكتب وجهةً حرفيّةً فالحارسُ أعمى")
        # ومرسًى موجبٌ على **مفتاح السجلّ** لا على أيّ وقوعٍ للعنصر النائب: يرد في رقعة السياسة
        # ستَّ مرّات، فسطرٌ واحدٌ صار حرفيًّا يمرّ من «أيّ وقوع». والمفتاحُ هو ما يضبطه المدير.
        reg_key = "Software" + "\\" * 2 + "Policies" + "\\" * 2 + "!!ORG_NAME!!"
        assert any(reg_key in _read(os.path.join(pdir, n))
                   for n in os.listdir(pdir) if n.endswith(".patch")), (
            "مفتاحُ السجلّ في رقعة السياسة لا يُبنى من !!ORG_NAME!! — صار اسمًا حرفيًّا، فـORG_NAME "
            "لا يبلغه، ومسحُ ملفّات السياسة أدناه هو ما يبقى [BR-05]")
        # وسطرٌ مُضافٌ يكتب وجهةَ المنبع حرفيًّا يتجاوز العنصرَ النائبَ كلَّه. وكلُّ رقعةٍ
        # تُقاس: كان `21-policy-use-custom-lib` مستثنًى لأنّه كتب `github.com/VSCodium/vscodium`
        # حرفيًّا في `renderProfileManifest`، ثمّ صار يكتب `!!GH_REPO_PATH!!` فبطل سببُ الاستثناء
        # وبقي الاستثناءُ نفسُه — كشفه بناءُ ماك يومَ صار الشاهدُ يمسح كلَّ الأشجار.
        for n in sorted(os.listdir(pdir)):
            if not n.endswith(".patch"):
                continue
            for i, line in enumerate(_read(os.path.join(pdir, n)).splitlines(), 1):
                if line.startswith("+") and "VSCodium/vscodium" in line:
                    raise AssertionError(
                        "وجهةُ المنبع حرفيّةً في سطرٍ مُضافٍ — "
                        ".upstream/patches/" + n + ":" + str(i)
                        + " — `GH_REPO_PATH` لا يبلغها")

        # **وملفّاتُ السياسة المؤسّسيّة تُشحَن** — قِيس: ‏`policies/*.admx|adml` على ويندوز،
        # و`dev.mihrab.ide.plist` في تطبيق ماك (والبناءُ يولّدها للمنصّات الثلاث: انظر
        # ‏`_policy_files`). فالشاهدُ يقيس الضررَ نفسَه فيها: لا اسمَ للمنبع (`VSCodium`) ولا
        # ‏`code.visualstudio.com` ولا `aka.ms` في ما يقرؤه مديرُ تقنيةٍ يضبط محرابًا — ومنه مفتاحُ
        # السجلّ الذي يبنيه `!!ORG_NAME!!` (مضبوطًا أعلاه)، ووصفُ `AllowedExtensions` الذي كان يحيل
        # إلى توثيق مايكروسوفت (‏`patch_policy_links.py`).
        # **وعلى كلّ شجرةٍ مبنيّة** لا على `VSCode-win32-x64` حرفيًّا: كانت لينكس وماك
        # وويندوز arm64 لا تُقاس. والمسحُ على الشجرة كلِّها، فبنيةُ ماك ليست بنيةَ غيرها.
        problems, measured = _policy_tree_problems(os.path.join(ROOT, ".upstream"))
        if not measured:
            _upstream("VSCode-<منصّة>", "ملفّاتُ السياسة المشحونة في الشجرة المبنيّة [BR-05]")
        assert not problems, " ؛ ".join(problems)

    # وبوّابةُ الأثر في `build.sh`: المتغيّرُ نيّةٌ، والحزمةُ هي ما يُشحَن. ويُقاس
    # **جسمُ البوّابة** لا وسمُها: أوّلُ صياغةٍ قبلت `"[BR-05]" in sh`، والوسمُ يرد
    # في التعليق أعلاه — فحذفُ البوّابة كلِّها كان يمرّ. كشفه مُصابُ PF-03.
    assert 'grep -q "VSCodium/vscodium" "$_bundle"' in sh, \
        "لا بوّابةَ تقيس الحزمةَ المصغَّرة — ضبطُ المتغيّر وحدَه لا يُثبِت أنّه وصل الترقيع"
    # ‏والحزمُ الثلاث من موضعٍ واحدٍ في build.sh [SIGN-04]: حزمةُ `vscode-reh-web` ليست في موضع حزمة `vscode-web`،
    # وكانت البوّابةُ تقرأ الثانيةَ في الشجرتين وتتخطّى الغائبةَ بصمت. والمساراتُ نفسُها يقيسها
    # ‏`test_welcome_announcements.py` على جدولٍ مقيسٍ على بناءٍ حقيقيّ.
    for _t in ('"$APP_DIR/$_DESKTOP_BUNDLE"', '${WEB_DIR:+"$WEB_DIR/$_REH_WEB_BUNDLE"}',
               '${STATIC_DIR:+"$STATIC_DIR/$_STATIC_BUNDLE"}'):
        assert _t in sh, "بوّابةُ [BR-05] لا تشمل " + _t
