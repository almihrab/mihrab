# -*- coding: utf-8 -*-
"""فحصُ `build/patch_menu_style.py` [MAC-05]: المُرقِّعُ يبدّل فرعَ ماك وحده في افتراض `window.menuStyle`
من `'native'` إلى `'custom'`، على لقطة L1، ويُبقي فرعَ غير المستقرّة وفرعَ ويندوز ولينكس كما في المنبع.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_menu_style` (ثانية)،
و`--where build/patch_menu_style.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, check

_REL = "src/vs/workbench/electron-browser/desktop.contribution.ts"
_UPSTREAM = ("\t\t\t\t'default': product.quality !== 'stable' ? 'inherit' : (isMacintosh ? 'native' : 'inherit'),"
             " // TODO@bpasero figure out the default")
_WANT = ("\t\t\t\t'default': product.quality !== 'stable' ? 'inherit' : (isMacintosh ? 'custom' : 'inherit'),"
         " // TODO@bpasero figure out the default")


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_menu_style.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _menu_style_errors(before, after):
    """ما يخالف العقدَ في فرق المُرقِّع: سطرٌ واحدٌ يُحذف هو سطرُ المنبع، وما يُضاف تعليقٌ وسطرُ الافتراض بفرع ماك
    وحده مبدَّلًا. يقرأ ما كتبه المرقِّع لا أين وقعت مرساته — فيمسك فرعًا آخرَ بُدِّل، أو سطرًا آخرَ حُذف
    (‏agentsWindow مثلًا)، أو وسمًا بلا تبديل."""
    errs = []
    dels, adds = _diff_lines(before, after)
    if dels != [_UPSTREAM]:
        errs.append(f"حُذف {dels[:3]} لا سطرُ افتراض menuStyle وحده")
    code = [re.sub(r"\s*/\* mihrab-menu-style \*/", "", a) for a in adds if not a.lstrip().startswith("//")]
    if code != [_WANT]:
        errs.append(f"سطرُ الافتراض بعد الرقعة {code[:3]} لا فرعُ ماك وحده 'custom'")
    if not any("/* mihrab-menu-style */" in a for a in adds):
        errs.append("الوسمُ mihrab-menu-style غائبٌ عن السطر المبدَّل (فإعادةُ التشغيل لا تُعرف)")
    if after.count("isMacintosh ? 'custom' : 'inherit'") != 1:
        errs.append("فرعُ ماك المبدَّل ليس مرّةً واحدة")
    return errs


@check("قوائمُ السياق على ماك: المُرقِّعُ يبدّل فرعَ ماك وحده في افتراض menuStyle إلى custom، ويُعيد التشغيلَ بلا أثر [MAC-05]",
       subject="build/patch_menu_style.py", reads=["tests/apply/snapshot/" + _REL])
def _menu_style_output():
    """افتراضُ المنبع على ماك المستقرّ `native`: قائمةُ النظام لا تبلغها أوراقُنا (LTR، واختصارٌ ‎1.9:1‎). والفحصُ
    يُشغِّل المرقِّعَ على اللقطة مرّتين ويقرأ الفرق؛ ثمّ يُشغِّله على ملفٍّ بلا السطر فيجب أن يفشل صراحةً."""
    tmp = tempfile.mkdtemp(prefix="mihrab-menu-style-")
    try:
        dst = os.path.join(tmp, "desktop.contribution.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        assert before.count(_UPSTREAM + "\n") == 1, "سطرُ افتراض menuStyle في اللقطة ليس كما يفترضه الفحص (تغيّر المنبع؟)"
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        errs = _menu_style_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        # نهاياتُ CRLF (شجرةُ منبعٍ على ويندوز): الفرقُ نفسُه، والملفُّ يبقى CRLF كلُّه بلا سطرٍ مختلط.
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        # السطرُ مكرَّرًا: المرساةُ لم تعد تميّز موضعًا واحدًا — فشلٌ صريحٌ والملفُّ كما هو.
        dup = before + _UPSTREAM + "\n"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(dup)
        rc, msg = _run(dst)
        assert rc != 0 and _read(dst) == dup, f"المُرقِّعُ مرّ والسطرُ مكرَّر ({rc}): {msg[:200]}"
        # بلا السطر: فشلٌ صريحٌ والملفُّ كما هو — لا مرورٌ صامت.
        gone = before.replace(_UPSTREAM, _UPSTREAM.replace("'native'", "'nativ'"))
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(gone)
        rc, msg = _run(dst)
        assert rc != 0 and _read(dst) == gone, f"المُرقِّعُ مرّ بلا مرساة ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # اختبارُ الحكم: سلبيّاتٌ تُبنى من اللقطة نفسِها فيجب أن يمسكها.
    for label, bad in [
        ("فرعُ غير ماك بُدِّل", before.replace(_UPSTREAM, _WANT.replace(": 'inherit'),", ": 'custom'),") + " /* mihrab-menu-style */")),
        ("التعبيرُ كلُّه custom", before.replace(_UPSTREAM, "\t\t\t\t'default': 'custom', /* mihrab-menu-style */")),
        ("وسمٌ بلا تبديل", before.replace(_UPSTREAM, _UPSTREAM.replace(" //", " /* mihrab-menu-style */ //"))),
        ("سطرٌ آخرُ حُذف", after.replace("\t\t\t\tagentsWindow: { default: 'custom' },\n", "", 1)),
    ]:
        assert bad != before and bad != after, f"اختبارُ الحكم «{label}» لم يغيّر شيئًا"
        assert _menu_style_errors(before, bad), f"الفحصُ لم يمسك «{label}»"


# ما يقرؤه الإعدادُ في المنبع: بلا هذه الفروع الثلاثة يتغيّر معنى الرقعة دون أن يتغيّر سطرُها.
_WINDOW_TS = "src/vs/platform/window/common/window.ts"
_MEANING = [
    ("native صريحةً قائمةُ النظام على ماك",
     "\tif (windowConfigurations?.menuStyle === MenuStyleConfiguration.NATIVE) {\n"
     "\t\t// Do not support native menu with custom title bar\n"
     "\t\tif (!isMacintosh && !nativeTitle) {\n\t\t\treturn false;\n\t\t}\n\t\treturn true;\n\t}"),
    ("custom قائمةُ محراب", "\tif (windowConfigurations?.menuStyle === MenuStyleConfiguration.CUSTOM) {\n\t\treturn false;\n\t}"),
    ("شريطُ ماك العلويّ أصليٌّ لا يقرأ الإعداد", "\tif (isMacintosh) {\n\t\treturn true;\n\t}"),
]


@check("قيمةٌ صريحةٌ native تبقى قوائمَ النظام على ماك: الرقعةُ تغيّر الافتراضَ لا الخيار، ومعناه مثبَّتٌ بعقودٍ على window.ts [MAC-05]",
       subject="build/patch_menu_style.py", reads=["patches/manifest.py", "tests/apply/snapshot/" + _WINDOW_TS])
def _menu_style_choice_kept():
    """الإعدادُ الصريحُ يغلب الافتراضَ في خدمة الإعدادات، و`hasNativeContextMenu` تقرأ القيمةَ لا الافتراض: native ⇒ true على
    ماك أيًّا كان شريطُ العنوان. فإن غيّر المنبعُ هذا الفرعَ صار اختيارُ المستخدم بلا أثر — ولا يتغيّر سطرُ الافتراض الذي
    تحرسه مرساةُ المرقِّع. فالفروعُ الثلاثةُ عقودٌ [MAC-05]، وكلٌّ منها في اللقطة مرّةً واحدة."""
    pinned = [n for rel, n, why in M.UPSTREAM_CONTRACTS if rel == _WINDOW_TS and "[MAC-05]" in why]
    src = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_WINDOW_TS.split("/")))
    errs = []
    for label, part in _MEANING:
        if not any(part in n for n in pinned):
            errs.append(f"لا عقدَ [MAC-05] في UPSTREAM_CONTRACTS على window.ts «{label}»")
        if src.count(part) != 1:
            errs.append(f"فرعُ «{label}» في window.ts وقع {src.count(part)} مرّةً لا مرّةً واحدة — تغيّر المنبع")
    assert not errs, "؛ ".join(errs)
