# -*- coding: utf-8 -*-
"""أنواعُ الملفّات في لقطة المنبع: ما يشحنه المنبعُ من أيقوناتها، واللقطةُ بعد ترقيعها بـ`build/patch_filetype_icons.py`،
والوجهاتُ التي يُنشئها الحقنُ لا يستبدلها [L0-7] [TST-04].

مساعدٌ بلا فحوص: تستورده مرآتا `build/patch_filetype_icons.py` و`build/patch_bundle_extensions.py` (وجهاتُ الحقن في
المنبع)، ومرآةُ `tests/bundle/check_injected.py` لـ`_filetype_patched_snapshot` (اختبارُ مِجَسّ L2 لسجلّ ويندوز). منقولٌ من
نقطة الدخول كما هو.
"""
import contextlib
import os

from lint_checks._framework import BUILD, ROOT, _read


# ── أنواعُ الملفّات في لقطة المنبع (من نقطة الدخول)
def _strip_ts_comments(electron):
    """نصُّ TS بلا تعليقات: أمثلةُ JSDoc في electron.ts (‏`darwinBundleDocumentTypes({…}, 'react')`) ليست استدعاءات."""
    import re
    electron = re.sub(r"(?m)^\s*//.*$", "", re.sub(r"/\*.*?\*/", "", electron, flags=re.S))
    return electron


def _upstream_filetypes(gulpfile, electron):
    """(أيقوناتُ ويندوز، أيقوناتُ macOS) التي يشحنها المنبع، من نصّ gulpfile.vscode.ts وelectron.ts: كلُّ
    ‎'resources/win32/<اسم>.ico'‎ في قائمة التحزيم سوى code وsessions (أيقونتا التطبيق ونافذة الوكلاء)، وكلُّ أيقونةٍ
    يمرّرها ‎darwinBundleDocumentType(s)‎ بحروفٍ صغيرة (‏electron.ts: ‏`icon.toLowerCase()`). نصٌّ لا ملفّ."""
    import re
    win = set(re.findall(r"'resources/win32/([\w-]+)\.ico'", gulpfile)) - {"code", "sessions"}
    electron = _strip_ts_comments(electron)
    mac = {m.lower() for m in re.findall(r"darwinBundleDocumentType\(\s*\[[^\]]*\]\s*,\s*'([^']+)'", electron)}
    mac |= {m.lower() for m in re.findall(r"darwinBundleDocumentTypes\(\s*\{.*?\}\s*,\s*'([^']+)'\s*\)", electron, re.S)}
    return win, mac


_FT_PATCHED_CACHE = {}


def _filetype_patched_snapshot(patcher=None):
    """{المسار: النصّ} لملفّات FILES في build/patch_filetype_icons.py من لقطة المنبع بعد ترقيعها بالمرقِّع نفسِه
    (‏`_apply` على نسخةٍ مؤقّتة — كما في البناء). ‏patcher: وحدةٌ بديلة للاختبار الذاتيّ."""
    import importlib.util
    import io
    import shutil
    import tempfile
    if patcher is None and _FT_PATCHED_CACHE:
        return dict(_FT_PATCHED_CACHE)
    cache = patcher is None
    if patcher is None:
        spec = importlib.util.spec_from_file_location("_ft_icons", os.path.join(BUILD, "patch_filetype_icons.py"))
        patcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patcher)
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    tmp = tempfile.mkdtemp(prefix="mihrab-ft-")
    try:
        for rel, _m, _e in patcher.FILES:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            ok = all([patcher._apply(tmp, rel, mark, edits) for rel, mark, edits in patcher.FILES])
        assert ok, ("build/patch_filetype_icons.py لا ينطبق على لقطة المنبع: " + out.getvalue().strip()[-400:]
                    + " — حدِّث المرساةَ المذكورة في المرقِّع لتطابق اللقطة (tests/apply/snapshot/build/…)")
        got = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel, _m, _e in patcher.FILES}
        if cache:
            _FT_PATCHED_CACHE.update(got)
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _filetype_created_dests():
    """وجهاتُ حقنٍ يُنشئها البناءُ لا يستبدلها: أيقوناتُ الأنواع التي يضيفها build/patch_filetype_icons.py إلى قائمة
    التحزيم (ويندوز) وإلى Info.plist (macOS) — ما في لقطة المنبع المُرقَّعة وليس في الخام. مشتقّةٌ من المرقِّع لا مكتوبة."""
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "build")
    patched = _filetype_patched_snapshot()
    w0, m0 = _upstream_filetypes(_read(os.path.join(snap, "gulpfile.vscode.ts")), _read(os.path.join(snap, "lib", "electron.ts")))
    w1, m1 = _upstream_filetypes(patched["build/gulpfile.vscode.ts"], patched["build/lib/electron.ts"])
    return {f"resources/win32/{i}.ico" for i in w1 - w0} | {f"resources/darwin/{i}.icns" for i in m1 - m0}
