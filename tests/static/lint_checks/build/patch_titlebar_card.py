# -*- coding: utf-8 -*-
"""فحصُ `build/patch_titlebar_card.py`: المُرقِّعُ (بعد رقعة الفجوة) يطيل شريطَي العنوان والحالة للشريط الرئيسيّ
وحدَه مع سمتَي محراب، ويضع صنفَيهما ويُبلغ الشبكة، على لقطة L1.

منقولٌ من card.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_titlebar_card` (ثانية)،
و`--where build/patch_titlebar_card.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._patchers import _diff_lines, _load_build_module
from lint_checks._framework import ROOT, _read, check


@check("شريطا العنوان والحالة: المُرقِّعُ (بعد رقعة الفجوة) يطيلهما للشريط الرئيسيّ وحدَه مع سمتَي محراب ويضع صنفَيهما ويُبلغ الشبكة",
       subject="build/patch_titlebar_card.py", reads=["build/patch_floating_gap.py", "tests/apply/snapshot"])
def _titlebar_card_output():
    """يُشغَّل مُرقِّعُ الفجوة ثمّ مُرقِّعُ شريط العنوان على نسخةٍ من اللقطة — كما في البناء — ويُقرأ ما كتبه الثاني سطرًا سطرًا
    مقابلَ التصميم المكتوب هنا: الارتفاعُ ‏`2 × فجوة + 28` بشرط الواجهة الحديثة بغير المضغوطة وسمةِ محراب، للشريط الرئيسيّ
    وحده (لا النوافذ المساعدة، ولا مستمعاتٍ فيها)، والشبكةُ تُبلَّغ مع السمة **والإعدادات**، والصنفُ الذي تتعلّق به الورقة؛
    وشريطُ الحالة حبّةً بارتفاع حبّة العنوان وفجوةٍ تحتها. ولا كتلةَ لإشارات المرور (المنبعُ يتوسّطها — مراجعةُ الشيفرة).
    ويُرفَض بلا رقعة الفجوة قبله."""
    import shutil
    import tempfile
    tb = _load_build_module("patch_titlebar_card.py", "_mihrab_titlebar")
    gap = _load_build_module("patch_floating_gap.py", "_mihrab_gap_for_titlebar")
    assert tb.CARD_PX == 28, f"ارتفاعُ الحبّة {tb.CARD_PX} لا 28 (ارتفاعُ حبّة شريط الحالة — L3 يقيس الاثنين)"
    assert (tb.TITLEBAR_CLASS, tb.STATUSBAR_CLASS) == ("mihrab-titlebar-card", "mihrab-statusbar-card"), (
        "صنفا الحبّتين في المُرقِّع غيرُ ما تتعلّق به الورقة")
    rels = [rel for rel, _m, _e in tb.FILES]
    assert sorted(rels) == sorted([tb.LAYOUT_REL, tb.BROWSER_REL, tb.NATIVE_REL, tb.STATUSBAR_REL]), rels
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    union = sorted(set(rels) | {rel for rel, _m, _e in gap.FILES})

    def tree(apply_gap):
        tmp = tempfile.mkdtemp(prefix="mihrab-titlebar-")
        for rel in union:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        if apply_gap:
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_floating_gap.py"), tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"رقعةُ الفجوة خرجت {r.returncode}: {r.stderr.strip()[:200]}"
        return tmp

    tmp = tree(False)
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_titlebar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode != 0 and "patch_floating_gap" in (r.stderr + r.stdout), (
            "مُرقِّعُ شريط العنوان طبّق بلا رقعة الفجوة — يستعمل isMihrabFloatingGap فلا تُصرَّف الشيفرة")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tree(True)
    try:
        before = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_titlebar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ شريط العنوان خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        after = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    imp = ("import { Parts, IWorkbenchLayoutService, ActivityBarPosition, LayoutSettings, EditorActionsLocation, "
           "EditorTabsMode@@ } from '../../../services/layout/browser/layoutService.js';")
    sb_imp = "import { Parts, IWorkbenchLayoutService, LayoutSettings@@ } from '../../../services/layout/browser/layoutService.js';"
    mac_ret = ("\t\treturn @@ / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);")
    expect = {
        tb.LAYOUT_REL: ([], [
            "export const MIHRAB_TITLEBAR_CARD_HEIGHT = 28;",
            "export function getMihrabTitlebarHeight(layoutService: IWorkbenchLayoutService): number | undefined {",
            "\treturn layoutService.isFloatingPanelsEnabled() && !layoutService.isModernUICompact() && isMihrabFloatingGap(layoutService)",
            "\t\t? 2 * MIHRAB_FLOATING_PANEL_MARGIN + MIHRAB_TITLEBAR_CARD_HEIGHT",
            "\t\t: undefined;",
            "}", ""]),
        tb.BROWSER_REL: ([imp.replace("@@", "")], [
            imp.replace("@@", ", getMihrabTitlebarHeight"),
            "\t\tvalue = Math.max(value, this.mihrabTitlebarHeight ?? 0);",
            "", "\tprotected get mihrabTitlebarHeight(): number | undefined {",
            "\t\treturn this.isAuxiliary ? undefined : getMihrabTitlebarHeight(this.layoutService);",
            "\t}",
            "", "\t\tif (!this.isAuxiliary) {",
            "\t\t\tlet mihrabTitlebarHeight = this.mihrabTitlebarHeight;",
            "\t\t\tconst onMihrabTitlebarHeight = () => {",
            "\t\t\t\tconst height = this.mihrabTitlebarHeight;",
            "\t\t\t\tthis.element?.classList.toggle('mihrab-titlebar-card', height !== undefined);",
            "\t\t\t\tif (height !== mihrabTitlebarHeight) {",
            "\t\t\t\t\tmihrabTitlebarHeight = height;",
            "\t\t\t\t\tthis._onDidChange.fire(undefined);",
            "\t\t\t\t}",
            "\t\t\t};",
            "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabTitlebarHeight));",
            "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabTitlebarHeight));",
            "\t\t}",
            "\t\t\tthis.element.classList.toggle('mihrab-titlebar-card', this.mihrabTitlebarHeight !== undefined);"]),
        tb.NATIVE_REL: ([mac_ret.replace("@@", "(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize)")], [
            mac_ret.replace("@@", "Math.max(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize, this.mihrabTitlebarHeight ?? 0)")]),
        tb.STATUSBAR_REL: ([sb_imp.replace("@@", "")], [
            sb_imp.replace("@@", ", getMihrabTitlebarHeight, MIHRAB_TITLEBAR_CARD_HEIGHT, MIHRAB_FLOATING_PANEL_MARGIN"),
            "\tprivate get mihrabStatusbarCard(): boolean {",
            "\t\treturn this.getId() === Parts.STATUSBAR_PART && getMihrabTitlebarHeight(this.layoutService) !== undefined;",
            "\t}",
            "",
            "\t\tif (this.mihrabStatusbarCard) {",
            "\t\t\treturn Math.max(MIHRAB_TITLEBAR_CARD_HEIGHT - StatusbarPart.HEIGHT, 0) + MIHRAB_FLOATING_PANEL_MARGIN;",
            "\t\t}",
            "",
            "\t\tif (this.getId() === Parts.STATUSBAR_PART) {",
            "\t\t\tlet mihrabStatusbarCard = this.mihrabStatusbarCard;",
            # المستمعان كلاهما يحدّثان الحالةَ المحفوظة — بالسمة وحدها كان تغييرُ الكثافة يتركها قديمةً (مراجعةُ الاختبارات).
            "\t\t\tconst onMihrabStatusbarCard = () => {",
            "\t\t\t\tconst card = this.mihrabStatusbarCard;",
            "\t\t\t\tthis.element?.classList.toggle('mihrab-statusbar-card', card);",
            "\t\t\t\tif (card !== mihrabStatusbarCard) {",
            "\t\t\t\t\tmihrabStatusbarCard = card;",
            "\t\t\t\t\tthis._onDidChange.fire(undefined);",
            "\t\t\t\t}",
            "\t\t\t};",
            "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabStatusbarCard));",
            "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabStatusbarCard));",
            "\t\t}",
            "\t\tcontainer.classList.toggle('mihrab-statusbar-card', this.mihrabStatusbarCard);"]),
    }
    for rel in rels:
        dels, adds = _diff_lines(before[rel], after[rel])
        code = [re.sub(r"\s*// " + re.escape(tb.MARK) + r".*$", "", a) for a in adds
                if not a.strip().startswith(("//", "/*"))]
        want_del, want_add = expect[rel]
        assert sorted(dels) == sorted(want_del), f"{rel}: حُذف {dels} لا {want_del}"
        assert sorted(code) == sorted(want_add), (
            f"{rel}: الفرقُ عمّا يجب أن يُضاف: زائدٌ {sorted(set(code) - set(want_add))[:3]} · ناقصٌ {sorted(set(want_add) - set(code))[:3]}")
        bad = [a for a in adds if not a.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
