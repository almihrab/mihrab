# -*- coding: utf-8 -*-
"""فحوصُ `build/patch_filetype_icons.py`، بترتيبها: أنواعُ الملفّات التي نستبدل أيقوناتِها = ما يشحنه المنبعُ مُرقَّعًا
به (قائمةُ التحزيم في gulpfile، وأنواعُ Info.plist في electron.ts، وسجلُّ code.iss)؛ وكلُّ امتدادٍ بأيقونةٍ واحدة على
المنصّتين في اللقطة المُرقَّعة [L0-7].

منقولةٌ كما هي من نقطة الدخول [TST-04]، ومعها مساعداتُها؛ وقراءةُ اللقطة المُرقَّعة في المساعد `_filetypes.py`.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_filetype_icons` (ثوانٍ)،
و`--where build/patch_filetype_icons.py` يسردها.
"""
import os

from lint_checks._brand_stage import _diff_msg
from lint_checks._filetypes import _filetype_created_dests, _filetype_patched_snapshot, _strip_ts_comments, _upstream_filetypes
from lint_checks._framework import B, BUILD, ROOT, _read, check


# ── أيقوناتُ أنواع الملفّات في المنبع المُرقَّع [L0-7] (من نقطة الدخول)
def _filetypes_upstream_errors(win, mac, iss=None):
    """أخطاءُ (أيقوناتِ ويندوز وmacOS في المنبع المُرقَّع) مقابلَ الجدولين؛ و‏iss (إن مُرِّر): أيقوناتُ سجلّ ويندوز
    في code.iss = المشحونةُ في قائمة التحزيم (سوى code.ico): أيقونةٌ يشير إليها ولا تُشحن ترسم الملفَّ بلا أيقونةٍ
    أصلًا، وأيقونةٌ تُشحن ولا يشير إليها ملفٌّ ميّتٌ في الحزمة (امتدادٌ أُعيد إلى default مثلًا)."""
    errs = []
    for label, got, want in (("ويندوز", win, set(B.BRANDING_FILETYPES_WIN)), ("macOS", mac, set(B.BRANDING_FILETYPES_MAC))):
        if got != want:
            errs.append(_diff_msg(f"أيقوناتُ أنواع الملفّات في {label}: المنبعُ المُرقَّع ≠ BRANDING_FILETYPES_{'WIN' if label == 'ويندوز' else 'MAC'}", [
                ("يشحنها المنبع ولا نستبدلها (تُشحن أيقونةُ VSCodium بجوار أيقوناتنا)", got - want),
                ("نستبدلها ولا يشحنها المنبع (حقنٌ ميّت أو وجهةٌ غائبة)", want - got)],
                " (اللقطة: tests/apply/snapshot/build/{gulpfile.vscode.ts,lib/electron.ts} بعد build/patch_filetype_icons.py"
                " · الجدول: assets/branding/manifest.py)"))
    if iss is not None and iss - win - {"code"}:
        errs.append("سجلُّ ويندوز (‏code.iss) يقرن امتداداتٍ بأيقوناتٍ لا تُشحن في قائمة التحزيم: "
                    + ", ".join(sorted(iss - win - {"code"})) + " — يظهر الملفُّ في المستكشف بلا أيقونة"
                    " (أضِفها إلى GULP_ICONS في build/patch_filetype_icons.py)")
    if iss is not None and win - iss:
        errs.append("أيقوناتٌ تُشحن في قائمة التحزيم ولا يقرنها سجلُّ ويندوز (‏code.iss) بامتداد: "
                    + ", ".join(sorted(win - iss)) + " — ملفٌّ ميّتٌ في الحزمة، وملفّاتُ لغتها بأيقونةٍ أخرى"
                    " — أضِف امتدادَها إلى WIN_ICONS في build/patch_filetype_icons.py، أو أزِلها من GULP_ICONS"
                    " وBRANDING_FILETYPES_WIN")
    return errs


def _iss_icons(iss):
    """أيقوناتُ ‎resources\\win32\\<اسم>.ico‎ التي يقرنها سجلُّ ويندوز (‏DefaultIcon) في code.iss. نصٌّ لا ملفّ."""
    import re
    return set(re.findall(r'resources\\win32\\([\w-]+)\.ico"; Tasks: associatewithfiles', iss))


@check("أنواعُ الملفّات التي نستبدل أيقوناتِها = ما يشحنه المنبعُ مُرقَّعًا بـpatch_filetype_icons.py (قائمةُ التحزيم في gulpfile، وأنواعُ Info.plist في electron.ts، وسجلُّ code.iss)",
       subject="build/patch_filetype_icons.py", reads=["assets/branding/manifest.py", "tests/apply/snapshot/build/gulpfile.vscode.ts", "tests/apply/snapshot/build/lib/electron.ts", "tests/apply/snapshot/build/win32/code.iss"])
def _filetypes_match_upstream():
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "build")
    gulp0 = _read(os.path.join(snap, "gulpfile.vscode.ts"))
    patched = _filetype_patched_snapshot()
    gulp, elec = patched["build/gulpfile.vscode.ts"], patched["build/lib/electron.ts"]
    iss = _iss_icons(patched["build/win32/code.iss"])
    win, mac = _upstream_filetypes(gulp, elec)
    assert win and mac and iss, "لا أيقونةَ نوعٍ في لقطة المنبع — تغيّر شكلُ gulpfile.vscode.ts أو electron.ts أو code.iss؟"
    errs = _filetypes_upstream_errors(win, mac, iss)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: أيقونةٌ زائدةٌ في كلٍّ من اللقطتين، وصفٌّ ناقص، تُحمِّر.
    gulp2 = gulp.replace("'resources/win32/c.ico',", "'resources/win32/c.ico',\n\t\t\t\t'resources/win32/zig.ico',", 1)
    elec2 = elec.replace("darwinBundleDocumentType(['bat', 'cmd'], 'bat', 'Windows command script'),",
                         "darwinBundleDocumentType(['bat', 'cmd'], 'bat', 'Windows command script'),\n\t\tdarwinBundleDocumentType(['zig'], 'Zig', 'Zig source code'),", 1)
    assert gulp2 != gulp and elec2 != elec, "مرساتا الاختبار الذاتيّ تغيّرتا في اللقطة — حدِّثهما"
    w2, m2 = _upstream_filetypes(gulp2, elec2)
    assert "zig" in w2 and "zig" in m2, "المحلّلُ لا يرى أيقونةً مضافة"
    assert len(_filetypes_upstream_errors(w2, m2)) == 2, "أيقونةُ نوعٍ جديدةٌ في المنبع تمرّ بلا إنذار"
    assert _filetypes_upstream_errors(win - {"yaml"}, mac), "نوعٌ يسقط من قائمة المنبع يمرّ بلا إنذار"
    # والسجلُّ: امتدادٌ يشير إلى أيقونةٍ لم تُضمّ إلى قائمة التحزيم يُحمِّر — وهو ما تمنعه GULP_ICONS.
    assert _filetypes_upstream_errors(win - {"rust"}, mac, iss) and any(
        "code.iss" in e for e in _filetypes_upstream_errors(win - {"rust"}, mac, iss)), (
        "سجلُّ ويندوز يشير إلى أيقونةٍ لا تُشحن ويمرّ بلا إنذار")
    assert any("ميّت" in e for e in _filetypes_upstream_errors(win, mac, iss - {"rust"})), (
        "أيقونةٌ تُشحن ولا يقرنها السجلُّ بامتدادٍ تمرّ بلا إنذار")
    # والمرقِّعُ مقيسٌ لا مفترَض: لقطةٌ غيرُ مُرقَّعة تُحمِّر بأنواعها التي يرسمها المنبع بـdefault.
    w0, m0 = _upstream_filetypes(gulp0, _read(os.path.join(snap, "lib", "electron.ts")))
    assert _filetypes_upstream_errors(w0, m0), "الجدولان يطابقان المنبعَ غيرَ المُرقَّع — المرقِّعُ لا يُقاس"
    react = "darwinBundleDocumentType(['tsx', 'jsx'], 'React', 'source code'),"
    assert react in elec, "مرساةُ React في لقطة electron.ts تغيّرت — حدِّث الاختبارَ الذاتيّ"
    _w3, m3 = _upstream_filetypes(gulp, elec.replace(react, "", 1))
    assert "react" not in m3, "المحلّلُ يقرأ مثالَ JSDoc في electron.ts استدعاءً: نوعٌ يسقط من المنبع يمرّ بلا إنذار"
    created = _filetype_created_dests()
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ft_icons_cd", os.path.join(BUILD, "patch_filetype_icons.py"))
    ft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ft)
    want = {f"resources/win32/{i}.ico" for i in ft.GULP_ICONS} | {f"resources/darwin/{i}.icns" for i in mac - m0}
    assert created == want and len(created) == len(ft.GULP_ICONS) + len(mac - m0), (
        f"الوجهاتُ التي يُنشئها الحقنُ ≠ ما يضيفه المرقِّع: {sorted(created ^ want)[:6]}")
    dests = {d for _n, d, _f in B.BRANDING_INJECT}
    assert created <= dests, f"وجهاتٌ «يُنشئها» الحقنُ ولا يحقنها: {sorted(created - dests)[:6]}"
    print(f"  ↳ {len(win)} أيقونةً في ويندوز و{len(mac)} في macOS = الجدولان؛ {len(created)} وجهةً يُنشئها الحقن")


def _mac_ext_icons(electron):
    """{امتداد: {أيقونات}} من استدعاءات ‎darwinBundleDocumentType(s)‎ في electron.ts (بعد نزع التعليقات). نصٌّ لا ملفّ."""
    import re
    electron = _strip_ts_comments(electron)
    out = {}
    for exts, icon in re.findall(r"darwinBundleDocumentType\(\s*\[([^\]]*)\]\s*,\s*'([^']+)'", electron):
        for x in re.findall(r"'([^']+)'", exts):
            out.setdefault(x.lower(), set()).add(icon.lower())
    for body, icon in re.findall(r"darwinBundleDocumentTypes\(\s*\{(.*?)\}\s*,\s*'([^']+)'\s*\)", electron, re.S):
        for v in re.findall(r"'[^']+'\s*:\s*(\[[^\]]*\]|'[^']+')", body):
            for x in re.findall(r"'([^']+)'", v):
                out.setdefault(x.lower(), set()).add(icon.lower())
    return out


def _iss_ext_icons(iss):
    """{امتداد بلا نقطة: أيقونة} من أسطر DefaultIcon في code.iss. نصٌّ لا ملفّ."""
    import re
    return {e.lower(): i for e, i in re.findall(
        r'Software\\Classes\\\{#RegValueName\}\.([\w.+-]+)\\DefaultIcon"; ValueType: string; '
        r'ValueName: ""; ValueData: "[^"]*\\resources\\win32\\([\w-]+)\.ico"', iss)}


# فروقٌ من المنبع نفسِه بين المنصّتين، بزوجها بالضبط (أيُّ تغيّرٍ فيها يُحمِّر): ملفُّ مساحة العمل بشعار التطبيق في
# ويندوز، و‎.ipynb‎ بأيقونة Python في ويندوز لأنّ المنبعَ لا يشحن ipynb.ico (‏BRANDING_FILETYPES_MAC وحدَه فيه ipynb).
_EXT_ICON_PLATFORM_DIFF = {"code-workspace": ("code", "default"), "ipynb": ("python", "ipynb")}


def _ext_icon_errors(iss_map, mac_map, allow=_EXT_ICON_PLATFORM_DIFF):
    """امتدادٌ في نوعين على macOS (يختار LaunchServices أحدَهما اعتباطًا)، وامتدادٌ يقرنه ويندوز بأيقونةٍ وmacOS بأخرى
    (جدولان كُتبا مستقلَّين في build/patch_filetype_icons.py: ‏WIN_ICONS و_DARWIN_ADD — كلٌّ رقيبُ الآخر)."""
    errs = [f"‎.{e}‎ في macOS بأيقونتين: {'/'.join(sorted(i))}" for e, i in sorted(mac_map.items()) if len(i) > 1]
    errs += [f"‎.{e}‎ ⇐ ويندوز {w} وmacOS {next(iter(mac_map[e]))}" for e, w in sorted(iss_map.items())
             if len(mac_map.get(e, ())) == 1 and w not in mac_map[e] and allow.get(e) != (w, next(iter(mac_map[e])))]
    errs += [f"استثناءٌ لم يعد قائمًا: ‎.{e}‎ ⇐ ويندوز {iss_map.get(e)} وmacOS {'/'.join(sorted(mac_map.get(e, ())))} "
             f"(المتوقَّع {w}/{m}) — حدِّث _EXT_ICON_PLATFORM_DIFF في tests/static/lint_checks/build/patch_filetype_icons.py" for e, (w, m) in sorted(allow.items())
             if (iss_map.get(e), mac_map.get(e)) != (w, {m})]
    return errs


@check("كلُّ امتدادٍ بأيقونةٍ واحدة: لا امتدادَ في نوعين على macOS، ولا امتدادَ يقرنه ويندوز بأيقونةٍ وmacOS بأخرى (اللقطة المُرقَّعة)",
       subject="build/patch_filetype_icons.py", reads=["tests/apply/snapshot/build/gulpfile.vscode.ts", "tests/apply/snapshot/build/lib/electron.ts",
                                                  "tests/apply/snapshot/build/win32/code.iss"])
def _filetype_ext_icons_agree():
    patched = _filetype_patched_snapshot()
    iss_map = _iss_ext_icons(patched["build/win32/code.iss"])
    mac_map = _mac_ext_icons(patched["build/lib/electron.ts"])
    shared = set(iss_map) & set(mac_map)
    assert len(shared) > 100, f"المحلّلان لا يريان إلّا {len(shared)} امتدادًا مشتركًا — تغيّر شكلُ code.iss أو electron.ts؟"
    errs = _ext_icon_errors(iss_map, mac_map)
    assert not errs, ("أيقونةُ امتدادٍ متناقضة: " + " · ".join(errs[:6])
                      + (f" …و{len(errs) - 6} غيرُها" if len(errs) > 6 else "")
                      + " — صحِّح WIN_ICONS أو _DARWIN_ADD أو تعديلاتِ مصفوفة default في build/patch_filetype_icons.py")
    # اختبارٌ ذاتيّ: أيقونةٌ مشحونةٌ لكنّها خطأ (‏.pm ⇐ php) تُحمِّر، وامتدادٌ بقي في مصفوفة default يُحمِّر.
    assert iss_map.get("pm") == "perl", "مرساةُ ‎.pm‎ في الاختبار الذاتيّ تغيّرت — حدِّثها"
    assert any(".pm" in e for e in _ext_icon_errors({**iss_map, "pm": "php"}, mac_map)), (
        "امتدادٌ بأيقونةٍ مشحونةٍ خاطئة (‏.pm ⇐ php) يمرّ بلا إنذار")
    dup = {**mac_map, "hbs": mac_map["hbs"] | {"default"}}
    assert any("بأيقونتين" in e for e in _ext_icon_errors(iss_map, dup)), "امتدادٌ في نوعين على macOS يمرّ بلا إنذار"
    raw = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "lib", "electron.ts"))
    before = set(_mac_ext_icons(raw))
    assert before == set(mac_map), (
        "امتداداتُ Info.plist بعد الترقيع غيرُ امتداداتِه قبله: أسقط " + (", ".join(sorted(before - set(mac_map))) or "—")
        + " · أضاف " + (", ".join(sorted(set(mac_map) - before)) or "—")
        + " — راجِع _DARWIN_MOVE و_DARWIN_ADD في build/patch_filetype_icons.py (خطأٌ إملائيٌّ في امتداد؟)")
    typo = _mac_ext_icons(patched["build/lib/electron.ts"].replace("['fsx', 'fsscript'], 'fsharp'", "['fsx', 'fscript'], 'fsharp'", 1))
    assert set(typo) != set(mac_map) and len(typo) == len(mac_map), (
        "مرساةُ F# script في الاختبار الذاتيّ تغيّرت — حدِّثها (امتدادٌ مُصحَّفٌ يُبقي العددَ ويُسقط اقترانًا)")
    print(f"  ↳ {len(shared)} امتدادًا مشتركًا بأيقونةٍ واحدة")
