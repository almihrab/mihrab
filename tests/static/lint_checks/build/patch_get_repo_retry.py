# -*- coding: utf-8 -*-
"""فحوصُ ‏`build/patch_get_repo_retry.py`، مرقِّعِ ‏`get_repo.sh` في VSCodium: يلفّ جلبَ vscode في حلقةٍ مرّةً واحدة
على النهايتَين، والناتجُ يُعيد الجلبَ بعد فشلٍ عابر ويُسقط بعد الأخير [NET-01].

منقولةٌ من نقطة الدخول كما هي [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_get_repo_retry` (ثانية)،
و`--where build/patch_get_repo_retry.py` يسردها.
"""
import contextlib
import io
import os

from lint_checks._framework import ROOT, _bash, check


def _net_patched(text):
    """⇒ نصُّ `get_repo.sh` بعد المرقِّع، أو يرفع إن فشل."""
    import importlib.util as _ilu
    import tempfile as _tf
    spec = _ilu.spec_from_file_location("_pgr", os.path.join(ROOT, "build", "patch_get_repo_retry.py"))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with _tf.TemporaryDirectory() as d:
        p = os.path.join(d, "get_repo.sh")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        # ‏المرقِّعُ يطبع ❌ على المدخلات المزروعة التي يُقاس رفضُه لها: لا تُخلَط بنتائج L0.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main(p)
        with open(p, encoding="utf-8", newline="") as fh:
            return rc, fh.read()


_GET_REPO = 'git init -q\ngit fetch --depth 1 origin "${MS_COMMIT}"\ngit checkout FETCH_HEAD\n'


@check("مرقِّعُ get_repo يلفّ الجلبَ في حلقةٍ مرّةً واحدة، على النهايتَين [NET-01]",
       subject="build/patch_get_repo_retry.py")
def _get_repo_retry_patcher_shape():
    """المِرساةُ سطرُ الجلب وحدَه؛ والمرقِّعُ يُطبَّق مرّةً (الثانيةُ تخطٍّ)، ويحفظ نهايةَ السطر
    [CRLF-02]، ويرفض بنيةً لم تُقَس (المِرساةُ غائبةٌ أو مكرَّرة) بدل أن يرقّع موضعًا لم يُقرأ."""
    for nl in ("\n", "\r\n"):
        rc, out = _net_patched(_GET_REPO.replace("\n", nl))
        assert rc == 0, "المرقِّعُ فشل على مِرساته [NET-01]"
        assert "# [NET-01] محراب" in out and out.count('git fetch --depth 1 origin "${MS_COMMIT}"') == 1, (
            "المرقِّعُ لم يلفّ سطرَ الجلب [NET-01]")
        if nl == "\r\n":
            assert out.count("\r\n") == out.count("\n"), "ملفٌّ CRLF خرج مختلطَ النهايات [CRLF-02]"
        rc2, out2 = _net_patched(out)
        assert rc2 == 0 and out2 == out, "التطبيقُ الثاني غيّر الملفّ — المرقِّعُ ليس متساويَ القوى [NET-01]"
    for bad in ('git init -q\n', _GET_REPO + 'git fetch --depth 1 origin "${MS_COMMIT}"\n'):
        rc, _ = _net_patched(bad)
        assert rc == 1, "مِرساةٌ غائبةٌ أو مكرَّرة رُقِّعت بدل أن تُرفض [NET-01]"


def _net_get_repo_run(fails):
    """⇒ (رمزُ الخروج، عددُ استدعاءات git) لـ`get_repo.sh` المرقَّع تحت `set -e` كما يُلقَّم من
    `dev/build.sh`، و`git` يفشل أوّلَ `fails` مرّة، و`sleep` لا ينتظر."""
    import re as _re
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل get_repo.sh المرقَّع [NET-01]"
    rc, out = _net_patched(_GET_REPO)
    assert rc == 0
    head = ("set -e\nn=0\ns=0\ntrap 'echo calls=$n slept=$s' EXIT\n"
            "git() { [ \"$1\" = fetch ] || return 0; n=$((n+1)); [ \"$n\" -gt %d ]; }\n"
            "sleep() { s=$((s+$1)); }\nMS_COMMIT=abc\n" % fails)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "s.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(head + out)
        r = subprocess.run([bash, sp.replace("\\", "/")], capture_output=True, timeout=60)
    m = _re.search(rb"calls=(\d+) slept=(\d+)", r.stdout)
    # محاولاتُ الجلب وحدَها، وثواني الانتظار التي طُلبت بينها
    return (r.returncode,) + ((int(m.group(1)), int(m.group(2))) if m else (-1, -1))


@check("جلبُ vscode يُعاد بعد فشلٍ عابر، والفشلُ الأخيرُ يُسقط [NET-01]",
       subject="build/patch_get_repo_retry.py")
def _get_repo_retry_behaviour():
    """يُشغَّل الناتجُ نفسُه في bash: فشلان ثمّ نجاحٌ ⇒ خروجٌ بصفرٍ بعد ثلاث محاولات؛ وفشلٌ دائمٌ
    ⇒ خروجٌ غيرُ صفريٍّ بعد أربع — لا حلقةٌ تنتهي فيمضي السكربتُ بلا شجرة."""
    rc, calls, slept = _net_get_repo_run(2)
    assert rc == 0 and calls == 3, "فشلان عابران ثمّ نجاح ⇒ خروجٌ %d بعد %d محاولة، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 90, "get_repo.sh: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % slept
    rc, calls, slept = _net_get_repo_run(99)
    assert rc != 0 and calls == 4, "فشلٌ دائم ⇒ خروجٌ %d بعد %d محاولة، والمطلوب غيرُ صفريٍّ بعد 4 [NET-01]" % (rc, calls)
    assert slept == 180, "get_repo.sh: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % slept
