# -*- coding: utf-8 -*-
"""‏`build/patch_undo_telemetry.py`، مرقِّعُ `undo_telemetry.sh` من VSCodium: يرقّع ويحفظ بتَّ التنفيذ، فـ`prepare_vscode.sh`
يُنفّذ السكربتَ مباشرةً [UNDO-01].

منقولٌ من نقطة الدخول، ويحبس خرجَ المرقِّع (‏stdout وstderr) فلا يُقرأ سطرُه فحصًا ثانيًا في خرج L0، ويُظهره في رسالة
الفشل [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_undo_telemetry` (ثانية)،
و`--where build/patch_undo_telemetry.py` يسرده.
"""
import contextlib
import io
import os

from lint_checks._framework import ROOT, check


# ── بتُّ التنفيذ يبقى [UNDO-01] (من نقطة الدخول)
@check("مرقِّعُ undo_telemetry يحفظ بتَّ التنفيذ [UNDO-01]",
       subject="build/patch_undo_telemetry.py")
def _undo_telemetry_patcher_keeps_exec_bit():
    """‏`prepare_vscode.sh` **يُنفِّذ** `../undo_telemetry.sh` مباشرةً لا يُلقِّمه (`.`) — فهو
    وحدَه بين السكربتات التي نرقّعها يحتاج بتَّ التنفيذ. والمرقِّعُ يكتب ملفًّا مؤقّتًا
    ثمّ `os.replace`، فيولد الجديدُ بأذونات umask (‏644) ⇒ `Permission denied` على macOS
    arm64 في `c1183ec`، وويندوز لا يرى البتَّ أصلًا فمرّ أخضر. يُقاس هنا على لينكس (CI).
    """
    import importlib.util as _ilu
    import stat as _st
    import tempfile as _tf
    spec = _ilu.spec_from_file_location(
        "_pu", os.path.join(ROOT, "build", "patch_undo_telemetry.py"))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with _tf.TemporaryDirectory() as d:
        p = os.path.join(d, "undo_telemetry.sh")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write('#!/usr/bin/env bash\nset -ex\n'
                     'if [[ "${OS_NAME}" == "linux" ]]; then\n  :\nfi\n')
        os.chmod(p, 0o755)
        before = _st.S_IMODE(os.stat(p).st_mode)
        # ‏المرقِّعُ يطبع ✅ سطرَه في stdout و❌ سببَ فشله في stderr، فيُحبَسان معًا: لا يُقرأ أيٌّ منهما فحصًا
        # ثانيًا في خرج L0، ويظهر السببُ في رسالة الفشل وحدَها.
        _out = io.StringIO()
        with contextlib.redirect_stdout(_out), contextlib.redirect_stderr(_out):
            _rc = mod.main(p)
        assert _rc == 0, "المرقِّعُ فشل على مِرساته [UNDO-01]: " + _out.getvalue()[-300:]
        with open(p, encoding="utf-8") as fh:
            assert "[UNDO-01]" in fh.read(), "المرقِّعُ لم يرقّع — الفحصُ يقيس صفرًا"
        after = _st.S_IMODE(os.stat(p).st_mode)
        assert after == before, (
            f"أذوناتُ undo_telemetry.sh صارت {after:o} وكانت {before:o} — "
            "`prepare_vscode.sh` يُنفّذه فيسقط بـPermission denied [UNDO-01]")
