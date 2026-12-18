# -*- coding: utf-8 -*-
"""فحوصُ `build/patch_bundle_extensions.py`، بترتيبها: وسمُ إصدار رُقَع النواة مشتقٌّ من قالب الحقن وحاضرٌ فيه،
و`build.sh` يسأل الوحدةَ عنه لا يقرأ نصَّها (L0-2أ)؛ وكتلةُ الحقن تطبّق الطبقةَ الثالثة بالمنفِّذ (‏`patches/apply.py`)
بوضع build على الشجرة بعد أصول الهويّة، وتفشل إن غاب أو فشل [L3-03].

منقولةٌ كما هي [TST-04]: الأوّلُ من inject.py، والثاني من apply_plan.py (وحُذفت الوحدتان، إذ لم يبقَ فيهما فحص).
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_bundle_extensions` (ثانية)،
و`--where build/patch_bundle_extensions.py` يسردها.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile

from lint_checks._apply import _rmtree
from lint_checks._framework import BUILD, _bash, _read, check


@check("إصدار رُقَع النواة: VERSION_MARK حاضر في INJECT (لا حقنٌ بائت)",
       subject="build/patch_bundle_extensions.py", reads=["build/build.sh"])
def _core_patch_version_embedded():
    """رفعُ CORE_PATCH_VERSION دون تحديث التعليق داخل INJECT خطأٌ **حدث فعلًا**.

    ‏patch_bundle_extensions يتحقّق منه وقت التشغيل ويُجهض — لكنّ ذلك يقع داخل `build.sh`
    بعد دقائق من التجهيز. هنا يصير الفشلُ ثانيتين. (ولو غاب الحارسان معًا لبقي البناءُ
    يستعمل حقنًا بائتًا بلا الرُقَع الجديدة — نجاحٌ كاذب، أسوأ من إخفاق.)
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.VERSION_MARK in mod.INJECT, (
        f"«{mod.VERSION_MARK}» غير موجود في INJECT — حدّث التعليق داخل الكتلة مع رفع الإصدار.")

    # **والاتّجاهُ المعاكس — وهو الذي وقع.** الفحصُ أعلاه يمسك «رُفِع الإصدارُ ونُسِي
    # التعليق». أمّا «وُسِّعت الكتلةُ ونُسِي الإصدارُ» فكان يمرّ صامتًا: يرى المرقِّعُ
    # وسمَه الحاليَّ في `build.sh` المُرقَّع من بناءٍ سابق فيتخطّى، ولا يُستعاد الملفُّ
    # نظيفًا، ولا تُحقَن الرقعةُ الجديدة. البناءُ ينجح والرقعةُ غائبة.
    #
    # قِيس يوم 2026-09-04: أُضيفت رقعةُ بيانات نسخةِ ويندوز إلى INJECT بلا رفعِ الإصدار،
    # فبُني ‎1.126.05942‎ كاملًا والثنائيّاتُ ما زالت تقول «VSCodium» و«Microsoft
    # Corporation». وما كشفه إلّا حارسُ L2 الذي كُتب للرقعة نفسِها.
    # **لا بصمةَ مكتوبةً بيد بعد اليوم.** حُرِس هذا الموضعُ ببصمةٍ ثابتةٍ ثمّ بسجلٍّ
    # بالإصدارات، وكلاهما يسأل «هل حدّثتَ الثابت؟» لا «هل تغيّر المحتوى؟» — وجُرِّب
    # المسارُ الذي يُبطلهما (تغييرُ الحقن ثمّ نسخُ البصمة الجديدة من رسالة الخطأ)
    # فمرّ أخضرَ والوسمُ لم يتحرّك. فصار الوسمُ **مشتقًّا من المحتوى**، والخطوةُ
    # اليدويّةُ التي كانت تُنسى لم تعد موجودة.
    #
    # فما يبقى للحارس شيئان: أنّ الاشتقاق يعمل، وأنّ الوسمَ فعلًا داخلَ الحقن.
    import hashlib
    expect = mod._derive_mark(mod._INJECT_TEMPLATE)
    assert mod.VERSION_MARK == expect, (
        f"الوسمُ ليس مشتقًّا من القالب ({mod.VERSION_MARK} ≠ {expect}) — "
        f"أُعيد إلى الكتابة اليدويّة، فعاد بابُ «حقنٍ يُتخطّى صامتًا».")
    assert "{MARK}" not in mod.INJECT, "موضعُ الوسم لم يُستبدَل — سيُحقَن `{MARK}` حرفيًّا"
    assert mod._INJECT_TEMPLATE.count("{MARK}") == 1,         "موضعُ الوسم ليس واحدًا في القالب — الاشتقاقُ يفترض موضعًا واحدًا"
    # وحسّاسيّةٌ فعليّة: حرفٌ واحدٌ يغيّر الوسم.
    mutated = mod._INJECT_TEMPLATE.replace("محراب:", "محراب :", 1)
    assert mod._derive_mark(mutated) != mod.VERSION_MARK,         "الاشتقاقُ لا يتأثّر بتغيّر المحتوى — دالّةٌ ميّتة"
    del hashlib

    # **وما يقرؤه `build.sh` فعلًا.** الطبقةُ تستورد الوحدةَ، و`build.sh` كان يقرأ
    # نصَّها بـ`sed` بحثًا عن `CORE_PATCH_VERSION = "…"`. فلمّا صار الوسمُ مشتقًّا
    # اختفى الثابتُ من النصّ وسقط البناءُ بـ«تعذّر الاشتقاق» — والطبقاتُ الأربعُ
    # خضراء. صار `build.sh` **يسأل الوحدةَ** لا يقرأ نصَّها؛ وهذا يشترط بقاءَ ذلك.
    sh = _read(os.path.join(BUILD, "build.sh"))
    assert "sed -n 's/.*CORE_PATCH_VERSION" not in sh, (
        "‏build.sh يقرأ CORE_PATCH_VERSION من نصّ الملفّ — والثابتُ مشتقٌّ لا مكتوب. "
        "اسأل الوحدةَ باستيرادها.")
    assert "m.CORE_PATCH_VERSION" in sh, (
        "‏build.sh لا يشتقّ CORE_PATCH_VERSION من الوحدة — مصدرُ الحقيقة انفصل، "
        "فيحرس البناءُ وسمًا غيرَ الذي يُحقَن.")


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
        "حدِّث _INJECT_BRANDING_LAST في lint_checks/build/patch_bundle_extensions.py وإلّا لم يُقَس ترتيبُ الطبقة الثالثة بعدها")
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
