# -*- coding: utf-8 -*-
"""فحصُ `build/patch_activitybar_card.py`: المُرقِّعُ (بعد رقعة الفجوة) يبوّب التصاقَ شريط الأنشطة بسمتَي محراب
في المواضع الثمانية ولا يمسّ غيرها، على لقطة L1.

منقولٌ من card.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_activitybar_card` (ثانية)،
و`--where build/patch_activitybar_card.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._css import _glass_theme_classes
from lint_checks._patchers import _diff_lines, _load_build_module
from lint_checks._framework import ROOT, _read, check


@check("بطاقةُ شريط الأنشطة: المُرقِّعُ (بعد رقعة الفجوة) يبوّب الالتصاقَ بسمتَي محراب في المواضع الثمانية ولا يمسّ غيرها",
       subject="build/patch_activitybar_card.py", reads=["build/patch_floating_gap.py", "tests/apply/snapshot", "extensions/mihrab-themes/package.json"])
def _activitybar_card_output():
    """يُشغَّل مُرقِّعُ الفجوة ثمّ مُرقِّعُ البطاقة على نسخةٍ من اللقطة — كما في البناء — ويُقرأ ما كتبه الثاني سطرًا سطرًا
    مقابلَ التصميم المكتوب هنا: شرطُ «مضغوطةٌ أو غيرُ محراب» في موضعَي الالتصاق في الشيفرة، وشرطُ «الشريطُ الجانبيّ
    غائبٌ أو سمةُ محراب» في فجوة الشريط الأيمن، والأصنافُ نفسُها في الورقة. ويُرفَض بلا رقعة الفجوة قبله.
    """
    import shutil
    import tempfile
    card = _load_build_module("patch_activitybar_card.py", "_mihrab_card")
    gap = _load_build_module("patch_floating_gap.py", "_mihrab_gap_for_card")
    # البطاقةُ تتبدّل مع الشرط نفسِه الذي يغيّر الفجوة، وإعادةُ الرسم عند تبديل السمة تُطلقها تغيّرُ الفجوة: لو تساوت
    # فجوتا محراب والمنبع لتبدّلت البطاقةُ بلا إعادة رسم (مراجعةُ الشيفرة).
    assert gap.GAP_PX != gap.UPSTREAM_GAP_PX, "GAP_PX = UPSTREAM_GAP_PX: البطاقةُ تتبدّل مع السمة بلا إعادة رسم"
    classes = sorted(_glass_theme_classes().values())
    rels = [rel for rel, _m, _e in card.FILES]
    assert sorted(r.rsplit("/", 1)[1] for r in rels) == ["activitybarPart.ts", "floatingPanels.css", "layoutService.ts"], rels
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    union = sorted(set(rels) | {rel for rel, _m, _e in gap.FILES})

    def tree(apply_gap):
        tmp = tempfile.mkdtemp(prefix="mihrab-card-")
        for rel in union:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        if apply_gap:
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_floating_gap.py"), tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"رقعةُ الفجوة خرجت {r.returncode}: {r.stderr.strip()[:200]}"
        return tmp

    # بلا رقعة الفجوة: رفضٌ صريح (‏isMihrabFloatingGap غائبة فلا تُصرَّف الشيفرة).
    tmp = tree(False)
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_activitybar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode != 0 and "patch_floating_gap" in (r.stderr + r.stdout), (
            "مُرقِّعُ البطاقة طبّق بلا رقعة الفجوة — يستعمل isMihrabFloatingGap فلا تُصرَّف الشيفرة")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tree(True)
    try:
        before = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_activitybar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ البطاقة خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        after = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    mihrab = ", ".join("." + c for c in classes)
    joined = ":is(.modern-ui-compact, :not(:is(" + mihrab + ")))"
    cardsel = ":is(.nosidebar, " + mihrab + ")"
    cond = "\t\t&& (layoutService.isModernUICompact() || !isMihrabFloatingGap(layoutService))"
    imp = "isFloatingTopEdgeExposed{} }} from '../../../services/layout/browser/layoutService.js';"
    expect = {
        "layoutService.ts": ([], [cond, cond]),
        "activitybarPart.ts": (
            ["\t\t\t&& !this.layoutService.isVisible(Parts.SIDEBAR_PART);"],
            ["\t\t\t&& (!this.layoutService.isVisible(Parts.SIDEBAR_PART) || isMihrabFloatingGap(this.layoutService));"]),
        "floatingPanels.css": (
            [".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.left {",
             ".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.right {",
             ".monaco-workbench.floating-panels:not(.nosidebar):is(.panel-alignment-justify, .panel-alignment-right) .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar.right {"],
            [".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.left {",
             ".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.right {",
             ".monaco-workbench.floating-panels:not(.nosidebar)" + joined + ":is(.panel-alignment-justify, .panel-alignment-right) .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + cardsel + " .part.activitybar {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + cardsel + " .part.activitybar.right {"]),
    }
    for rel in rels:
        dels, adds = _diff_lines(before[rel], after[rel])
        code = [re.sub(r"\s*// " + re.escape(card.MARK) + r".*$", "", a) for a in adds
                if not a.strip().startswith(("//", "/*"))]
        name = rel.rsplit("/", 1)[1]
        want_del, want_add = expect[name]
        if name == "activitybarPart.ts":
            # سطرُ الاستيراد يُضاف إليه isMihrabFloatingGap (قد يُحاذى معه سطرُ المرساة فيُعَدّ محذوفًا ومضافًا).
            want_del = [d for d in dels if d.endswith(imp.format(""))] + want_del
            want_add = [a for a in code if a.endswith(imp.format(", isMihrabFloatingGap"))] + want_add
            assert any(a.endswith(imp.format(", isMihrabFloatingGap")) for a in code), f"{rel}: لا استيرادَ لـisMihrabFloatingGap"
        assert sorted(dels) == sorted(want_del), f"{rel}: حُذف {dels} لا {want_del}"
        assert sorted(code) == sorted(want_add), f"{rel}: أُضيف {code} لا {want_add}"
        bad = [a for a in adds if not a.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
