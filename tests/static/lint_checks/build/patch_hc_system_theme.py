# -*- coding: utf-8 -*-
"""فحصُ `build/patch_hc_system_theme.py` [T171 · T336 · T337] نصًّا: كلُّ مرساةٍ مرّةً واحدة أو يفشل، والمُخرَجُ على CRLF كما على LF،
والمحذوفُ سطران بعينهما. وسلوكُه (مَن يختار العائلةَ ومتى) يقيسه ‏`tests/apply/theme_main_service.test.mjs` بتشغيل الخدمة.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_hc_system_theme` (نحو ثانية)،
و`--where build/patch_hc_system_theme.py` يسرده.
"""
import os
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines, _patcher_module
from lint_checks._framework import M, ROOT, _read, check

_REL = "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts"
# السطران اللذان تبدّلهما الرقعة، وما عداهما إضافة.
_WANT_DELS = [
    "\t\t\t\tif (e.affectsConfiguration(Setting.SYSTEM_COLOR_THEME.key) || e.affectsConfiguration(Setting.DETECT_COLOR_SCHEME.key)) {",
    "\t\t\t\t\tswitch (this.getPreferredBaseTheme() ?? this.getStoredBaseTheme()) {",
    "\t\t\t\treturn { dark: electron.nativeTheme.shouldUseDarkColors, highContrast: true };",
]


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_hc_system_theme.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


@check("«زيادة التباين» على ماك: المُرقِّعُ يبدّل سطرين بعينهما، ويفشل على مرساةٍ مكرَّرةٍ أو غائبة، ويُعيد التشغيلَ بلا أثر [T171 · T336 · T337]",
       subject="build/patch_hc_system_theme.py", reads=["tests/apply/snapshot/" + _REL])
def _hc_output():
    """يُشغِّل المرقِّعَ على اللقطة مرّتين ويقرأ الفرقَ، ثمّ على CRLF، ثمّ بكلّ مرساةٍ مكرَّرةً ثمّ غائبةً فيجب أن يفشل صراحةً
    والملفُّ كما هو."""
    edits = _patcher_module("build/patch_hc_system_theme.py", "_patch_hc_system_theme").EDITS
    tmp = tempfile.mkdtemp(prefix="mihrab-hc-theme-")
    try:
        dst = os.path.join(tmp, "themeMainServiceImpl.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        dels, adds = _diff_lines(before, after)
        assert dels == _WANT_DELS, f"المحذوفُ من المنبع {[d.strip()[:60] for d in dels[:4]]} لا الأسطرُ الثلاثةُ المقصودةُ وحدها"
        assert any("mihrab-hc-system-theme" in a for a in adds), "لا وسمَ في الملفّ المرقَّع: لا يُعرف أنّه رُقِّع"
        bad = [a.strip()[:60] for a in adds if not a.isascii()]
        assert not bad, f"محارفُ خارج ASCII في سطورٍ تدخل المنبع: {bad[:2]}"
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        for what, old, _new in edits:
            for label, text in [("مكرَّرة", before + old), ("غائبة", before.replace(old, ""))]:
                with open(dst, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
                rc, msg = _run(dst)
                assert rc == 1 and what in msg and _read(dst) == text, f"«{what}»: المُرقِّعُ مرّ والمرساةُ {label} ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("«زيادة التباين» على ماك: الخطوةُ بعد رقعة الزجاج التي تجعل auto افتراضًا، وعقدا [T171] على سبب التبديل الثاني قائمان",
       subject="build/patch_hc_system_theme.py", reads=["patches/manifest.py", "build/patch_window_backdrop.py"])
def _hc_wiring():
    """الرقعةُ لا معنى لها إلّا في ‏auto، و‏auto افتراضُ رقعة الزجاج على ويندوز وماك: فإن سقط ذلك الافتراضُ صارت الرقعةُ لمن
    يختار auto وحده، ويُقال ذلك. ومعناها قائمٌ على أنّ حفظَ السمة يعيد حسابَ themeSource وأنّ ماك يقرأ داكنَ التباين العالي
    من shouldUseDarkColors: عقدان في UPSTREAM_CONTRACTS."""
    steps = [s[1] for s in M.APPLY_STEPS]
    assert "build/patch_hc_system_theme.py" in steps, "المُرقِّعُ ليس في APPLY_STEPS"
    errs = []
    if steps.index("build/patch_hc_system_theme.py") < steps.index("build/patch_window_backdrop.py"):
        errs.append("الخطوةُ قبل patch_window_backdrop الذي يجعل auto افتراضًا")
    backdrop = _read(os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    if "('window.systemColorTheme', isWindows || isMacintosh ? 'auto' : 'default');" not in backdrop:
        errs.append("patch_window_backdrop لم يعد يجعل auto افتراضَ ويندوز وماك: راجع نصَّ الرقعة ونصَّ الطلب")
    pinned = sorted(n.split("\n")[0] for rel, n, why in M.UPSTREAM_CONTRACTS if "[T171]" in why and rel == _REL)
    want = ["\t\t// Update system theme",
            "\t\t\tif (electron.nativeTheme.shouldUseInvertedColorScheme || electron.nativeTheme.shouldUseHighContrastColors) {"]
    if pinned != sorted(want):
        errs.append(f"عقودُ [T171] على {_REL} {[p.strip()[:50] for p in pinned]} لا سطرُ حفظ السمة وسطرُ داكن التباين العالي على ماك")
    assert not errs, " · ".join(errs)
