# -*- coding: utf-8 -*-
"""فحصُ `build/patch_phone_mode.py` [PHN-01 · T391]: المُرقِّعُ على لقطة L1.
والوصلُ بالمنضدة في `patches/core/mihrabPhoneMode_ts.py` و`mihrabPhoneShell_ts.py`، والمنطقُ نفسُه يقيسه
`tests/apply/phone_mode.test.mjs` و`phone_shell.test.mjs`.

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
_HTML = "src/vs/code/browser/workbench/workbench.html"
_MENU = "src/vs/base/browser/ui/contextview/contextview.ts"
_PART = "src/vs/workbench/browser/parts/editor/editorPart.ts"
_SNAP = "tests/apply/snapshot/"
_NEW = ("mihrabPhone.ts", "mihrabPhoneMode.ts", "mihrabShell.ts", "mihrabPhoneShell.ts")
# صنفُ الهاتف من ‏mihrabPhone.ts: يحلّ محلّ ‎@CLASS@‎ أدناه [T364].
_PHONE_CLASS = re.compile(r"^export const PHONE_CLASS = '([^']+)';$", re.M)
# الملفّ ← المرساة، ثمّ ما يضيفه المرقِّعُ (نمطًا) وما كان مكانَه، ثمّ ما يفسد إن غاب. وما سوى ذلك في الملفّ لا يتغيّر.
_EDITS = {
    _MAIN: ("//#region --- workbench contributions", (
        (r"\n// mihrab-phone-mode: .*\nimport '\./browser/mihrabPhoneMode\.js';\n", "", "مدخلُ المتصفّح لا يستورد وضعَ الهاتف مرّةً واحدة"),)),
    _PART: ("mainWindow.vscodeWindowId, instantiationService, themeService", (
        (r"\n\t// mihrab-phone-mode: .*\n\toverride get minimumWidth\(\): number \{ return this\.layoutService\.mainContainer\.classList\.contains\('@CLASS@'\) \? 0 : super\.minimumWidth; \}\n",
         "", "أقلُّ عرض المحرّر ليس صفرًا بصنف الهاتف وحدَه [T364]"),)),
    _HTML: ("user-scalable=no", (
        (r'(?<=user-scalable=no), interactive-widget=resizes-content(?=">)', "", "لوحةُ المفاتيح تغطّي آخرَ الصفحة [T345]"),)),
    _MENU: ("this.delegate!.canRelayout === false", (
        (r"(?<=canRelayout === false && !\()\(platform\.isIOS \|\| platform\.isMobile\)(?= && )", "platform.isIOS", "القائمةُ تُغلق حين تُغلق لوحةُ المفاتيح [T394]"),)),
}


def _run(tree):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_phone_mode.py"), tree],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _put(tree, texts):
    for rel, text in texts.items():
        path = os.path.join(tree, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _write(path, text)


def _raw(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


@check("وضعُ الهاتف: المُرقِّعُ يضيف ما قُصد وحدَه مرّةً في كلّ ملفٍّ يمسّه، ويُعيد التشغيلَ بلا أثر، وعلى CRLF، ويفشل إن غابت مرساةٌ أيًّا كانت [T391، T345، T394]؛ "
       "وأقلُّ عرض المحرّر الرئيس صفرٌ بصنف الهاتف وحدَه [T364]",
       subject="build/patch_phone_mode.py", reads=[*(_SNAP + f for f in _EDITS), "patches/manifest.py", *("patches/core/" + n for n in _NEW)])
def _phone_mode_patcher():
    assert ("patcher", "build/patch_phone_mode.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "ليست خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-phone-mode-")
    read = lambda: {f: _raw(os.path.join(tmp, *f.split("/"))) for f in _EDITS}  # noqa: E731
    try:
        before = {f: _raw(os.path.join(ROOT, *(_SNAP + f).split("/"))) for f in _EDITS}
        _put(tmp, before)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = read()
        cls = _PHONE_CLASS.search(_raw(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts"))).group(1)
        for f, (_anchor, edits) in _EDITS.items():
            text = after[f]
            for added, old, broken in edits:
                text, count = re.subn(added.replace("@CLASS@", re.escape(cls)), lambda _m, old=old: old, text)
                assert count == 1, f"{os.path.basename(f)}: {broken}"
            assert text == before[f], f"المُرقِّعُ غيّر في {os.path.basename(f)} غيرَ المقصود"
        owner = re.findall(r"^export class (\w+)", after[_PART].split("override get minimumWidth(): number { return this.layoutService.mainContainer")[0], re.M)[-1]
        assert owner == "MainEditorPart", f"أقلُّ العرض في غير المحرّر الرئيس: {owner} [T364]"
        placed = sorted(os.path.relpath(os.path.join(b, f), tmp).replace(os.sep, "/") for b, _d, fs in os.walk(tmp) for f in fs)
        assert placed == sorted([*_EDITS] + ["src/vs/workbench/browser/" + n for n in _NEW]), f"ملفّاتٌ غيرُ المقصودة: {placed}"
        for n in _NEW:
            assert _raw(os.path.join(tmp, "src", "vs", "workbench", "browser", n)) == _raw(os.path.join(ROOT, "patches", "core", n)), (
                f"{n} في الشجرة ليس نسخةَ patches/core")
        code, out = _run(tmp)
        assert code == 0 and read() == after, f"التشغيلُ الثاني غيّر ملفًّا أو فشل: {out}"
        crlf = lambda texts: {f: t.replace("\n", "\r\n") for f, t in texts.items()}  # noqa: E731
        _put(tmp, crlf(before))
        code, out = _run(tmp)
        assert code == 0 and read() == crlf(after), f"المُرقِّعُ على CRLF ليس كما على LF: {out}"
        for f, (anchor, _edits) in _EDITS.items():
            moved = before[f].replace(anchor, "x")
            assert moved != before[f], f"مرساةُ {os.path.basename(f)} ليست في اللقطة كما يفترضها الفحص"
            _put(tmp, {**before, f: moved})
            code, _ = _run(tmp)
            assert code != 0 and read()[f] == moved, f"المُرقِّعُ مرّ بلا مرساةٍ في {os.path.basename(f)}، أو كتب الملفَّ وهو يفشل"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
