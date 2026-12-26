# -*- coding: utf-8 -*-
"""فحصُ `build/patch_phone_mode.py` [PHN-01 · T391]: المُرقِّعُ على لقطة L1.
والوصلُ بالمنضدة في `patches/core/mihrabPhoneMode_ts.py`، والقرارُ نفسُه يقيسه `tests/apply/phone_mode.test.mjs`.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_phone_mode` (نحو ثانية).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import M, ROOT, _read, check

_MAIN = "src/vs/workbench/workbench.web.main.ts"
_SNAP = "tests/apply/snapshot/" + _MAIN
_NEW = ("mihrabPhone.ts", "mihrabPhoneMode.ts")
_IMPORT = "import './browser/mihrabPhoneMode.js';"
# ‏T364: أقلُّ عرض المحرّر صفرٌ على الهاتف، والصنفُ صنفُ ‏mihrabPhone.ts.
_PART = "src/vs/workbench/browser/parts/editor/editorPart.ts"
_PART_SNAP = "tests/apply/snapshot/" + _PART
_PHONE_CLASS = re.compile(r"^export const PHONE_CLASS = '([^']+)';$", re.M)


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


@check("وضعُ الهاتف: المُرقِّعُ يستورده في مدخل المتصفّح وحدَه مرّةً، ويُعيد التشغيلَ بلا أثر، وعلى CRLF، ويفشل إن غابت مرساتُه [T391]؛ "
       "وأقلُّ عرض المحرّر صفرٌ بصنف الهاتف وحدَه [T364]",
       subject="build/patch_phone_mode.py", reads=[_SNAP, _PART_SNAP, "patches/manifest.py", *("patches/core/" + n for n in _NEW)])
def _phone_mode_patcher():
    assert ("patcher", "build/patch_phone_mode.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "ليست خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-phone-mode-")
    try:
        dst = os.path.join(tmp, *_MAIN.split("/"))
        os.makedirs(os.path.dirname(dst))
        before = _raw(os.path.join(ROOT, *_SNAP.split("/")))
        _write(dst, before)
        part = os.path.join(tmp, *_PART.split("/"))
        os.makedirs(os.path.dirname(part))
        part_before = _raw(os.path.join(ROOT, *_PART_SNAP.split("/")))
        _write(part, part_before)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = _raw(dst)
        assert after.splitlines().count(_IMPORT) == 1, "مدخلُ المتصفّح لا يستورد وضعَ الهاتف مرّةً واحدة"
        added = [l for l in after.splitlines() if l not in before.splitlines()]
        assert [l for l in added if not l.startswith("//")] == [_IMPORT], f"المُرقِّعُ أضاف غيرَ الاستيراد: {added}"
        placed = sorted(os.path.relpath(os.path.join(b, f), tmp).replace(os.sep, "/") for b, _d, fs in os.walk(tmp) for f in fs)
        assert placed == sorted([_MAIN, _PART] + ["src/vs/workbench/browser/" + n for n in _NEW]), f"ملفّاتٌ غيرُ المقصودة: {placed}"
        cls = _PHONE_CLASS.search(_raw(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts"))).group(1)
        part_after = _raw(part)
        gone = [l for l in part_before.splitlines() if l not in part_after.splitlines()]
        came = [l for l in part_after.splitlines() if l not in part_before.splitlines()]
        assert gone == [], f"المُرقِّعُ حذف من المحرّر أو غيّر: {gone}"
        code_came = [l for l in came if not l.lstrip().startswith("//")]
        assert code_came == ["\toverride get minimumWidth(): number { return this.layoutService.mainContainer.classList.contains('"
                             + cls + "') ? 0 : super.minimumWidth; }"], (
            f"أقلُّ عرض المحرّر ليس صفرًا بصنف الهاتف «{cls}» وحدَه: {code_came}")
        lines = part_after.splitlines()
        at = lines.index(code_came[0])
        owner = next(l for l in reversed(lines[:at]) if l.startswith("export class "))
        assert owner.startswith("export class MainEditorPart "), f"أقلُّ العرض في غير المحرّر الرئيس: {owner}"
        code, out = _run(tmp)
        assert code == 0 and _raw(dst) == after and _raw(part) == part_after, f"التشغيلُ الثاني غيّر الملفّ أو فشل: {out}"
        _write(dst, before.replace("\n", "\r\n"))
        _write(part, part_before.replace("\n", "\r\n"))
        code, out = _run(tmp)
        assert code == 0 and _raw(dst) == after.replace("\n", "\r\n"), f"المُرقِّعُ على CRLF ليس كما على LF: {out}"
        assert _raw(part) == part_after.replace("\n", "\r\n"), f"المحرّرُ على CRLF ليس كما على LF: {out}"
        _write(part, part_before)
        moved = before.replace("//#region --- workbench contributions", "//#region --- contributions")
        assert moved != before, "مرساةُ المُرقِّع ليست في اللقطة كما يفترضها الفحص"
        _write(dst, moved)
        code, _ = _run(tmp)
        assert code != 0 and _raw(dst) == moved, "المُرقِّعُ مرّ بلا مرساة، أو كتب الملفَّ وهو يفشل"
        _write(dst, before)
        part_moved = part_before.replace("mainWindow.vscodeWindowId, instantiationService, themeService", "mainWindow.vscodeWindowId, instantiationService, this.themeService")
        assert part_moved != part_before, "مرساةُ المحرّر ليست في اللقطة كما يفترضها الفحص"
        _write(part, part_moved)
        code, _ = _run(tmp)
        assert code != 0 and _raw(part) == part_moved, "المُرقِّعُ مرّ بلا مرساة المحرّر، أو كتبه وهو يفشل"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
