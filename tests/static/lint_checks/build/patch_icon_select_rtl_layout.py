# -*- coding: utf-8 -*-
"""فحصُ `build/patch_icon_select_rtl_layout.py` [RTL-5]: تباعدُ شبكة منتقي الأيقونات منطقيّ، والمرقِّعُ في الخطّة ومرّتين
كمرّة وعلى CRLF، ولا خاصّيّةَ أفقيّةً فيزيائيّة في الملفّ، ويتركّب مع مرقِّع الاسم [BR-11].

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_icon_select_rtl_layout` (ثوانٍ)،
و`--where build/patch_icon_select_rtl_layout.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._framework import M, ROOT, _read, check
from lint_checks._icon_select import _ICON_RTL_CORE
from lint_checks._patchers import _patcher_module


# ── تباعدُ شبكة منتقي الأيقونات [RTL-5] (من نقطة الدخول)
_ICON_LAYOUT_PATCHER = "build/patch_icon_select_rtl_layout.py"


_ICON_LAYOUT_MARK = "/* mihrab-rtl-icon-layout */"


# خاصّيّةُ تباعدٍ أفقيّةٌ فيزيائيّة تُضبط من JS في أيّ موضعٍ من الملفّ (لا في layout() وحدها: ما يضيفه المنبعُ غدًا يُرى).
_ICON_LAYOUT_PHYSICAL = re.compile(r"\.style\.(?:margin|padding)(?:Left|Right)\s*=")


def _icon_layout_errors(text):
    """ما يجعل تباعدَ الشبكة غيرَ منطقيّ في الملفّ المرقَّع: خاصّيّةٌ فيزيائيّةٌ أفقيّة باقية، أو منطقيّةٌ غائبةٌ أو مكرّرة."""
    errs = [f"خاصّيّةٌ فيزيائيّة باقية: «{m.group(0)}»" for m in _ICON_LAYOUT_PHYSICAL.finditer(text)]
    for prop in ("marginInlineEnd", "paddingInlineStart", "paddingInlineEnd"):
        n = len(re.findall(r"\.style\." + prop + r"\s*=", text))
        if n != 1:
            errs.append(f"‏{prop} وقع {n} مرّةً لا مرّةً واحدة")
    return errs


@check("تباعدُ شبكة منتقي الأيقونات منطقيّ [RTL-5]: المرقِّعُ في الخطّة ومرّتين كمرّة وعلى CRLF، ولا خاصّيّةَ أفقيّةً "
       "فيزيائيّة في الملفّ، ويتركّب مع مرقِّع الاسم [BR-11]",
       subject="build/patch_icon_select_rtl_layout.py", reads=["patches/manifest.py", "assets/branding/manifest.py", "build/patch_icon_select_label.py", "tests/bundle/check_injected.py", "tests/apply/snapshot/src/vs/base/browser/ui/icons/iconSelectBox.ts"])
def _icon_select_rtl_layout_wired():
    import tempfile
    step = ("patcher", _ICON_LAYOUT_PATCHER, _ICON_RTL_CORE)
    steps = list(M.APPLY_STEPS)
    assert step in steps, f"لا خطوةَ {step} في APPLY_STEPS — الصفُّ مزاحٌ عن حافّته الأولى في RTL [RTL-5]"
    label_step = ("patcher", "build/patch_icon_select_label.py", _ICON_RTL_CORE)
    assert label_step in steps, f"لا خطوةَ {label_step} — يُقاس التركيبُ على الخطّة كما هي"
    mod = _patcher_module(_ICON_LAYOUT_PATCHER, "_mihrab_patch_icon_select_rtl_layout")
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_ICON_RTL_CORE.split("/")))
    assert _ICON_LAYOUT_MARK not in snap, "اللقطةُ مرقَّعةٌ سلفًا — تُؤخذ من المنبع لا من شجرةٍ مرقَّعة"
    # المنبعُ فيزيائيّ: لو صار منطقيًّا لسقط المرقِّعُ كلُّه (م-٥٤)، فيُراجَع لا يُرقَّع ما لا يحتاج.
    assert _ICON_LAYOUT_PHYSICAL.search(snap), "لا خاصّيّةَ فيزيائيّةً في اللقطة — صار المنبعُ منطقيًّا؟ أسقِط المرقِّع (م-٥٤)"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "iconSelectBox.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        # بترتيب الخطّة: المرقِّعان على الملفّ نفسِه، ثمّ تشغيلٌ ثانٍ للاثنين.
        order = sorted((_ICON_LAYOUT_PATCHER, label_step[1]), key=lambda p: steps.index(("patcher", p, _ICON_RTL_CORE)))
        for _ in range(2):
            for p in order:
                r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, p), path], capture_output=True)
                assert r.returncode == 0, f"{p} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}"
            texts.append(_read(path))
    assert texts[0] == texts[1], "المرقِّعان غيّرا الملفَّ في تشغيلهما الثاني — ليسا idempotent"
    out = texts[0]
    assert out.count(_ICON_LAYOUT_MARK) == 1, "وسمُ التباعد ليس مرّةً واحدة في الملفّ المرقَّع [RTL-5]"
    errs = _icon_layout_errors(out)
    assert not errs, "تباعدُ الشبكة [RTL-5]: " + " · ".join(errs)
    assert _icon_layout_errors(out + "\n\t\tx.style.marginLeft = '1px';\n"), "فحصُ التباعد لا يرى خاصّيّةً فيزيائيّةً مضافة"
    # نهاياتُ الملفّ [CRLF-01].
    crlf, err = mod.patch(snap.replace("\r\n", "\n").replace("\n", "\r\n"))
    assert not err and _ICON_LAYOUT_MARK in crlf and "\n" not in crlf.replace("\r\n", ""), \
        f"{_ICON_LAYOUT_PATCHER} يكتب ‏LF في ملفٍّ بـCRLF [CRLF-01]"
    # ما لم يُقرأ لا يُرقَّع: سطرٌ تغيّر أو تكرّر، أو مرساةٌ غائبة، يُفشل المرقِّعَ لا يُرقِّع بعضَه.
    margin = mod.REPLACE[0][0]
    for case, broken in (
            ("الهامشُ بصيغةٍ أخرى", snap.replace(margin, margin.replace("iconElementMargin", "gap"), 1)),
            ("الحشوُ مكرّر", snap.replace(mod.REPLACE[1][0] + "\n", (mod.REPLACE[1][0] + "\n") * 2, 1)),
            ("بلا مرساة", snap.replace(mod.ANCHOR, mod.ANCHOR.replace("extraSpace", "spare"), 1))):
        assert broken != snap, f"حالةُ «{case}» لم تغيّر اللقطة — تغيّر الملفُّ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"المرقِّعُ يرقّع ملفًّا فيه «{case}» بدل أن يفشل [RTL-5]"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _icon_select_layout_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لتباعد المنتقي في tests/bundle/check_injected.py [RTL-5]"
