# -*- coding: utf-8 -*-
"""فحصُ `build/patch_hc_system_theme.py` [T171]: في فرع ‏`auto` من ‏updateSystemColorTheme تُبقي السمةُ العاليةُ وضعَ النظام الذي
اختار تباينَها (الداكنةُ ‏dark والفاتحةُ ‏light)، فلا يقلبه حفظُها إلى ‏system فتتبدّل السمةُ مرّةً ثانية.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_hc_system_theme` (نحو ثانية)،
و`--where build/patch_hc_system_theme.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, check

_REL = "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts"
_T = "\t\t\t\t\t\t"
_DARK = _T + "case ThemeTypeSelector.VS_DARK: electron.nativeTheme.themeSource = 'dark'; break;"
_DEFAULT = _T + "default: electron.nativeTheme.themeSource = 'system';"
_WANT_ADDS = [
    _T + "// Mihrab [T171]: a high contrast theme keeps its own base, so saving it does not flip themeSource and switch the theme"
         " again.",
    _T + "case ThemeTypeSelector.HC_BLACK: electron.nativeTheme.themeSource = 'dark'; break; /* mihrab-hc-system-theme */",
    _T + "case ThemeTypeSelector.HC_LIGHT: electron.nativeTheme.themeSource = 'light'; break; /* mihrab-hc-system-theme */",
]


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_hc_system_theme.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _auto_branch(text):
    """أسطرُ فرع ‏`case 'auto':` في ‏updateSystemColorTheme حتّى ‏`break;` الذي يُغلقه، أو None."""
    m = re.search(r"\n\t\t\t\tcase 'auto':\n(.*?)\n\t\t\t\t\tbreak;\n", text, re.S)
    return m.group(1).split("\n") if m else None


def _hc_errors(before, after):
    """ما يخالف العقدَ: لا يُحذف شيء، والمضافُ التعليقُ ثمّ الحالتان بترتيبهما، وكلُّ ذلك داخل فرع auto بين حالة الداكنة
    و‏default — فحالةٌ بعد ‏default لا تُبلَغ أبدًا، وحالةٌ في فرعٍ آخر تغيّر ‏light أو ‏dark الصريحين."""
    errs = []
    dels, adds = _diff_lines(before, after)
    if dels:
        errs.append(f"حُذف {[d.strip()[:60] for d in dels[:2]]}: الرقعةُ إضافةٌ لا تبديل")
    if adds != _WANT_ADDS:
        errs.append(f"المضافُ {[a.strip()[:70] for a in adds[:4]]} لا التعليقُ ثمّ HC_BLACK ‏dark ثمّ HC_LIGHT ‏light موسومتين")
        return errs
    branch = _auto_branch(after)
    if branch is None:
        return errs + ["لا فرعَ case 'auto' في updateSystemColorTheme"]
    i = branch.index(_DARK) if _DARK in branch else -1
    if i < 0 or branch[i + 1:i + 5] != _WANT_ADDS + [_DEFAULT]:
        errs.append("الحالتان ليستا في فرع auto بين حالة VS_DARK وdefault")
    return errs


@check("«زيادة التباين» على ماك: في auto تُبقي السمةُ العاليةُ وضعَ النظام الذي اختار تباينَها، فلا تبديلَ ثانٍ، والمُرقِّعُ يُعيد التشغيلَ بلا أثر [T171]",
       subject="build/patch_hc_system_theme.py", reads=["tests/apply/snapshot/" + _REL])
def _hc_output():
    """قِيس على ماك 15 و26 (التشغيل 51010626891): الداكنةُ صارت العاليةَ الداكنة ثمّ الفاتحةَ بعد ‎250–550ms‎. والفحصُ يُشغِّل
    المرقِّعَ على اللقطة مرّتين ويقرأ الفرقَ، ثمّ على CRLF، ثمّ بالمرساة مكرَّرةً ثمّ غائبةً فيجب أن يفشل صراحةً والملفُّ كما هو؛
    ويحكم على أشكالٍ خاطئةٍ للمخرَج بسلبيّات."""
    tmp = tempfile.mkdtemp(prefix="mihrab-hc-theme-")
    try:
        dst = os.path.join(tmp, "themeMainServiceImpl.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        assert (before.count(_DARK + "\n" + _DEFAULT + "\n") == 1 and _auto_branch(before) is not None
                and _DARK in _auto_branch(before)), "حالتا VS_DARK وdefault في فرع auto باللقطة ليستا كما يفترضه الفحص (تغيّر المنبع؟)"
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        errs = _hc_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        for label, bad in [("مكرَّرة", before + _DARK + "\n" + _DEFAULT + "\n"),
                           ("غائبة", before.replace(_DARK + "\n" + _DEFAULT, _DARK + "\n" + _T + "// x\n" + _DEFAULT))]:
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(bad)
            rc, msg = _run(dst)
            assert rc != 0 and _read(dst) == bad, f"المُرقِّعُ مرّ والمرساةُ {label} ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    block = "\n".join(_WANT_ADDS) + "\n"
    for label, bad, want in [
        ("العاليتان معكوستان", after.replace("HC_BLACK: electron.nativeTheme.themeSource = 'dark'", "HC_BLACK: electron.nativeTheme.themeSource = 'light'"),
         "لا التعليقُ ثمّ HC_BLACK"),
        ("بلا وسم", after.replace(" /* mihrab-hc-system-theme */", ""), "لا التعليقُ ثمّ HC_BLACK"),
        ("الفاتحةُ وحدها", after.replace(_WANT_ADDS[1] + "\n", ""), "لا التعليقُ ثمّ HC_BLACK"),
        ("بعد default", after.replace(block + _DEFAULT + "\n", _DEFAULT + "\n" + block), "بين حالة VS_DARK وdefault"),
        ("سطرٌ حُذف", after.replace(_DEFAULT + "\n", "", 1), "حُذف"),
    ]:
        assert bad != after, f"اختبارُ الحكم «{label}» لم يغيّر شيئًا"
        errs = _hc_errors(before, bad)
        assert any(want in e for e in errs), f"الفحصُ لم يمسك «{label}» بحكم «{want}» (أحكامُه: {errs})"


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
