# -*- coding: utf-8 -*-
"""فحصُ `build/patch_phone_mode.py` [PHN-01 · T391]: المُرقِّعُ على لقطة L1.
والوصلُ بالمنضدة في `patches/core/mihrabPhoneMode_ts.py`، والقرارُ نفسُه يقيسه `tests/apply/phone_mode.test.mjs`.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_phone_mode` (نحو ثانية).
"""
import os
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import M, ROOT, _read, check

_MAIN = "src/vs/workbench/workbench.web.main.ts"
_SNAP = "tests/apply/snapshot/" + _MAIN
_NEW = ("mihrabPhone.ts", "mihrabPhoneMode.ts")
_IMPORT = "import './browser/mihrabPhoneMode.js';"


def _run(tree):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_phone_mode.py"), tree],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _raw(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


@check("وضعُ الهاتف: المُرقِّعُ يستورده في مدخل المتصفّح وحدَه مرّةً، ويُعيد التشغيلَ بلا أثر، وعلى CRLF، ويفشل إن غابت مرساتُه [T391]",
       subject="build/patch_phone_mode.py", reads=[_SNAP, "patches/manifest.py", *("patches/core/" + n for n in _NEW)])
def _phone_mode_patcher():
    assert ("patcher", "build/patch_phone_mode.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "ليست خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-phone-mode-")
    try:
        dst = os.path.join(tmp, *_MAIN.split("/"))
        os.makedirs(os.path.dirname(dst))
        before = _raw(os.path.join(ROOT, *_SNAP.split("/")))
        _write(dst, before)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = _raw(dst)
        assert after.splitlines().count(_IMPORT) == 1, "مدخلُ المتصفّح لا يستورد وضعَ الهاتف مرّةً واحدة"
        added = [l for l in after.splitlines() if l not in before.splitlines()]
        assert [l for l in added if not l.startswith("//")] == [_IMPORT], f"المُرقِّعُ أضاف غيرَ الاستيراد: {added}"
        placed = sorted(os.path.relpath(os.path.join(b, f), tmp).replace(os.sep, "/") for b, _d, fs in os.walk(tmp) for f in fs)
        assert placed == sorted([_MAIN] + ["src/vs/workbench/browser/" + n for n in _NEW]), f"ملفّاتٌ غيرُ المقصودة: {placed}"
        for n in _NEW:
            assert _raw(os.path.join(tmp, "src", "vs", "workbench", "browser", n)) == _raw(os.path.join(ROOT, "patches", "core", n)), (
                f"{n} في الشجرة ليس نسخةَ patches/core")
        code, out = _run(tmp)
        assert code == 0 and _raw(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل: {out}"
        _write(dst, before.replace("\n", "\r\n"))
        code, out = _run(tmp)
        assert code == 0 and _raw(dst) == after.replace("\n", "\r\n"), f"المُرقِّعُ على CRLF ليس كما على LF: {out}"
        moved = before.replace("//#region --- workbench contributions", "//#region --- contributions")
        assert moved != before, "مرساةُ المُرقِّع ليست في اللقطة كما يفترضها الفحص"
        _write(dst, moved)
        code, _ = _run(tmp)
        assert code != 0 and _raw(dst) == moved, "المُرقِّعُ مرّ بلا مرساة، أو كتب الملفَّ وهو يفشل"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
