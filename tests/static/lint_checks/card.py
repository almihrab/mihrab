# -*- coding: utf-8 -*-
"""L0-بطاقة/قوائم: ما يكتبه مُرقِّعا القسم 3 على لقطة L1 — بطاقةُ شريط الأنشطة، وشريطا العنوان والحالة
وحبّتاهما، وأزرارُ النافذة وأسماؤها لقارئ الشاشة، وقواعدُ الزجاج للأنشطة والصفوف ولوحة الأوامر والإشعارات،
ومتغيّراتُ القوائم. (وترتيبُ الحقن بعد المتطلَّبات يقيسه ‏_apply_plan_shape لا هنا.)

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._css import (
    _SHAPE_GATE, _SHAPE_TAILS, _css_decls, _css_rules_any_depth, _css_rules_in_context, _glass_body,
    _glass_theme_classes, _is_shape_rule, _split_selector_list, _strip_css_comments)
from lint_checks.core import M, ROOT, _read, check


def _load_build_module(fname, modname):
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(ROOT, "build", fname))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


def _diff_lines(before, after):
    import difflib
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=""))
    return ([d[1:] for d in diff if d.startswith("-") and not d.startswith("---")],
            [d[1:] for d in diff if d.startswith("+") and not d.startswith("+++")])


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


# بوّابةُ السمتين كما في الورقة — ما بعدها من المحدِّد يُقارَن بعينه.
_GLASS_GATE = (".monaco-workbench.floating-panels.modern-ui-frosted-glass:is(.mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json, "
               ".mihrab-mihrab-themes-themes-mihrab-light-color-theme-json)")


# ‏٧أ: شريطُ النافذة غير النشطة والمؤشّرُ على زرٍّ من أزرارها — التعتيمُ فيه ينتقل من الحاوية إلى ما فيها.
_INACTIVE_BUTTON_HOVER = (".part.titlebar.mihrab-titlebar-card.inactive:not(.menubar-focused)"
                          ":has(> .titlebar-container > .titlebar-right > .window-controls-container > .window-icon:hover)")
# وحاويتُها بمحدِّدها كاملًا (البوّابةُ وشروطُ أزرار النافذة المرسومة)، لحارس سياق التكديس.
_INACTIVE_BUTTON_HOVER_TC = (_GLASS_GATE + ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web) "
                             + _INACTIVE_BUTTON_HOVER + " > .titlebar-container")


def _gated_rules(body):
    """قواعدُ الورقة المبوَّبة بالسمتين: ‏[(ذيلُ المحدِّد بعد البوّابة، التصريحات)] لكلّ محدِّدٍ في القائمة."""
    out = []
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            if part.startswith(_GLASS_GATE):
                out.append((part[len(_GLASS_GATE):], dict(_css_decls(decls))))
    return out


def _window_controls_patched():
    """يُطبَّق مُرقِّعُ أزرار النافذة على نسخةٍ من اللقطة، ويعاد (الوحدة، {المسار: النصّ المرقَّع})."""
    import shutil
    import tempfile
    wc = _load_build_module("patch_glass_window_controls.py", "_mihrab_window_controls")
    want = sorted([wc.WINDOW_REL, wc.RELAUNCHER_REL, wc.DESKTOP_REL, wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL])
    have = sorted(rel for rel, _m, _e in wc.FILES)
    assert have == want, (f"مُرقِّعُ أزرار النافذة يمسّ {have} لا {want} — نافذةُ الوكلاء تبني الأزرارَ نفسَها، "
                          "والافتراضُ المعلَن والقرارُ وطلبُ إعادة التشغيل ملفّاتٌ لا تفترق")
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    tmp = tempfile.mkdtemp(prefix="mihrab-wco-")
    try:
        for rel, _m, _e in wc.FILES:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_glass_window_controls.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ أزرار النافذة خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        return wc, {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel, _m, _e in wc.FILES}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("أزرارُ النافذة: ‏getWindowControlsStyle المرقَّعةُ تُشغَّل بجدول حالات — custom ما لم يضبطها المستخدم، بقرارٍ واحدٍ في العمليّة الرئيسيّة والمحرّر، وطلبُ إعادة التشغيل يتبع النمطَ الفعليّ",
       subject="build/patch_glass_window_controls.py", reads=["tests/apply/snapshot", "site/content/interface.md"])
def _glass_window_controls_output():
    """يُشغَّل المُرقِّعُ على نسخةٍ من اللقطة، ثمّ **تُنفَّذ** الدالّةُ المرقَّعة نفسُها في node (بعد نزع أنواعها) بإعداداتٍ
    مزيّفةٍ بطبقاتٍ (افتراض/تطبيق/مستخدم) يُشتقّ منها ‏`getValue` و‏`inspect` معًا: فالحارسُ يقيس السلوكَ لا نصًّا يُقرأ.

    والقرارُ يُقرأ في طرفين يجب ألّا يفترقا (وإلّا رُسمت الأزرارُ مرّتين أو لم تُرسم): العمليّةُ الرئيسيّة ترى
    ‏`settings.json` الافتراضيَّ طبقةَ مستخدم، والمحرّرُ في ملفٍّ شخصيٍّ غيرِ افتراضيّ يرى الملفَّ نفسَه طبقةَ تطبيق
    (‏`window.controlsStyle` بنطاق APPLICATION). فكلُّ قيمةٍ في الملفّ تُجرَّب بالرؤيتين وتُطلب منهما نتيجةٌ واحدة — وبقيمٍ
    مختلفةٍ لـ‏`workbench.experimental.modernUI` التي لا تراها العمليّةُ الرئيسيّة (افتراضُها في المحرّر وحده)."""
    import shutil
    wc, patched = _window_controls_patched()
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    win, rel_src = patched[wc.WINDOW_REL], patched[wc.RELAUNCHER_REL]
    for rel, text in patched.items():
        before = set(_read(os.path.join(snap, *rel.split("/"))).splitlines())
        added = [ln for ln in text.splitlines() if ln not in before]  # كلُّ سطرٍ مُضاف، لا ما فيه الوسمُ وحده
        assert added, f"{rel}: لم يُضِف المُرقِّعُ سطرًا"
        bad = [ln for ln in added if not ln.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    # القرارُ يقرأ طبقتين من ‏IConfigurationValue: اسمٌ يتغيّر في المنبع لا يُصرَّف — يُكتشَف هنا لا بعد ساعاتٍ من البناء.
    cfg = _read(os.path.join(snap, "src", "vs", "platform", "configuration", "common", "configuration.ts"))
    iface = re.search(r"export interface IConfigurationValue<T> \{(.*?)\n\}", cfg.replace("\r\n", "\n"), re.S)
    assert iface, "IConfigurationValue غيرُ موجودةٍ في configuration.ts (اللقطة)"
    for field in ("userValue", "applicationValue"):
        assert re.search(rf"\breadonly {field}\?: T;", iface.group(1)), (
            f"IConfigurationValue بلا {field}: الرقعةُ تقرؤها ولا تُصرَّف")

    m = re.search(r"export function getWindowControlsStyle\(configurationService: IConfigurationService\): WindowControlsStyle \{\n(.*?)\n\}\n",
                  win.replace("\r\n", "\n"), re.S)
    assert m, "لم تُعثَر getWindowControlsStyle في window.ts المرقَّع"
    assert wc.MARK in m.group(1), "getWindowControlsStyle المستخرَجةُ بلا وسم الرقعة — يُختبَر جسمُ المنبع لا المرقَّع"
    body = re.sub(r"\b(getValue|inspect)<[^>()]*>\(", r"\1(", m.group(1))
    assert "<" not in re.sub(r"//.*", "", body), f"بقي نوعٌ لم يُنزَع من الدالّة: {body[:200]}"
    script = r"""
const [body, cases, defExpr] = [process.argv[1], JSON.parse(process.argv[2]), process.argv[3]];
const WindowControlsStyle = { NATIVE: 'native', CUSTOM: 'custom', HIDDEN: 'hidden' };
const TitlebarStyle = { NATIVE: 'native', CUSTOM: 'custom' };
const KEY = 'window.controlsStyle';
// the registered default (desktop.contribution) exists in the workbench only: the main process has no registry entry
const registered = mac => new Function('isMacintosh', 'return (' + defExpr + ');')(mac);
const out = cases.map(c => {
  // layers of window.controlsStyle: application (non-default profile), user; default only in the workbench
  const dflt = c.renderer ? registered(!!c.mac) : (c.mainDefault ?? undefined);  // main: no registry, or a default it may gain
  const layers = { defaultValue: dflt, applicationValue: c.application ?? undefined, userValue: c.user ?? undefined };  // JSON null = not set
  const value = c.user ?? c.application ?? dflt;
  const svc = {
    getValue: k => k === 'window' ? { controlsStyle: value } : k === KEY ? value : (k in c.settings ? c.settings[k] : undefined),
    inspect: k => k === KEY ? { ...layers, value } : { value: k in c.settings ? c.settings[k] : undefined },
  };
  const f = new Function('configurationService', 'isWeb', 'isMacintosh', 'getTitleBarStyle', 'WindowControlsStyle', 'TitlebarStyle', body);
  return f(svc, !!c.web, !!c.mac, () => c.titleBar ?? TitlebarStyle.CUSTOM, WindowControlsStyle, TitlebarStyle);
});
console.log(JSON.stringify({ out, declared: [registered(false), registered(true)] }));
"""
    # الافتراضُ المعلَن في محرّر الإعدادات (‏desktop.contribution) — يراه المحرّرُ وحده.
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    dm = re.search(r"^\t+'default': (.+?),(?:\s*//.*)?$", blk.group(1), re.M)
    assert dm, "كتلةُ window.controlsStyle بلا 'default'"
    MUI = "workbench.experimental.modernUI"
    cases = []  # (الوصف، الحالة، المتوقَّع)
    for in_file, want in ((None, "custom"), ("native", "native"), ("custom", "custom"), ("hidden", "hidden")):
        for mui in (None, True, False):  # الرئيسيّةُ لا ترى افتراضَ المحرّر؛ والتجاربُ تغيّره فيه
            st = {} if mui is None else {MUI: mui}
            label = f"الملفّ {in_file or 'بلا قيمة'}، الواجهةُ الحديثة {mui}"
            cases.append((f"{label} — كما تراه العمليّةُ الرئيسيّة", {"settings": st, "user": in_file}, want))
            # ولا يرتبط الحارسُ بأنّ الرئيسيّة بلا افتراض: لو عرفت افتراضَ المنبع ‏native لبقي القرارُ واحدًا.
            cases.append((f"{label} — كما تراها الرئيسيّةُ بافتراض native", {"settings": st, "user": in_file, "mainDefault": "native"}, want))
            cases.append((f"{label} — كما يراه المحرّر", {"settings": st, "user": in_file, "renderer": True}, want))
            cases.append((f"{label} — كما يراه محرّرُ ملفٍّ شخصيٍّ آخر",
                          {"settings": st, "application": in_file, "renderer": True}, want))
    cases += [
        ("macOS بلا قيمة", {"settings": {}, "mac": True}, "native"),
        ("macOS بلا قيمة في المحرّر", {"settings": {}, "mac": True, "renderer": True}, "native"),
        ("الويب بلا قيمة", {"settings": {}, "web": True}, "native"),
        ("شريطُ عنوان النظام بلا قيمة", {"settings": {}, "titleBar": "native"}, "native"),
    ]
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ الدالّةَ المرقَّعة ولا يكتفي بقراءتها"
    res = subprocess.run([node, "-e", script, body, json.dumps([c for _d, c, _w in cases]), dm.group(1)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, f"تنفيذُ getWindowControlsStyle فشل: {res.stderr.strip()[:300]}"
    result = json.loads(res.stdout)
    wrong = [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(cases, result["out"]) if g != w]
    assert not wrong, "getWindowControlsStyle المرقَّعة: " + " · ".join(wrong[:4])
    # الافتراضُ المعلَن = ما تعيده الدالّةُ بلا قيمة. وإلّا فاختيارُ native في محرّر الإعدادات «يُعاد إلى الافتراض»
    # (‏settingsEditor2: القيمةُ المساوية للافتراض تُحذف) فلا يُكتب، وتبقى الأزرارُ مرسومةً والواجهةُ تقول native.
    assert result["declared"] == ["custom", "native"], (
        f"الافتراضُ المعلَن لـwindow.controlsStyle ‏{dm.group(1)} يعطي {result['declared']} (ويندوز/لينكس، macOS) "
        "لا [custom, native]: محرّرُ الإعدادات يكذب، واختيارُ native منه لا يُكتب")
    # والرجوعُ موثَّقٌ حيث يقرؤه المستخدم ما دام الافتراضُ custom: ملاحظاتُ الإصدار تُكتب يومَ صدوره، فقسمُ الموقع هو
    # ما يبقى قابلًا للفحص (مراجعةُ التجربة).
    ui = _read(os.path.join(ROOT, "site", "content", "interface.md"))
    sec = re.search(r"^## أزرار النافذة[^\n]*\n(.*?)(?=^## |\Z)", ui, re.M | re.S)
    assert sec and "`window.controlsStyle`" in sec.group(1) and "`native`" in sec.group(1), (
        "site/content/interface.md بلا قسم «أزرار النافذة» يقول كيف يعود المستخدمُ إلى أزرار النظام (‏window.controlsStyle ← native)")

    rl = rel_src.replace("\r\n", "\n")
    imp = re.search(r"import \{([^}]*)\} from '\.\./\.\./\.\./\.\./platform/window/common/window\.js';", rl)
    assert imp and re.search(r"\bgetWindowControlsStyle\b", imp.group(1)), (
        "relauncher يستدعي getWindowControlsStyle ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
    settings = re.search(r"private static SETTINGS = \[(.*?)\];", rl, re.S)
    assert settings and "'window.controlsStyle'" in settings.group(1), "لم تُعثَر SETTINGS في relauncher"
    assert "modernUI" not in settings.group(1), (
        "طلبُ إعادة التشغيل يُصغي إلى الواجهة الحديثة: تبديلُها يسأل عن إعادة تشغيلٍ لا تغيّر الأزرار")
    obs = re.findall(r"this\.controlsStyle\.handleChange\(([^;]*)\)\);", rl)
    assert obs == ["getWindowControlsStyle(this.configurationService)"], (
        f"طلبُ إعادة التشغيل يراقب {obs} لا النمطَ الفعليّ (‏getWindowControlsStyle): كتابةُ custom وهو الفعليُّ تسأل بلا داعٍ")


@check("أسماءُ أزرار النافذة: تلميحٌ واسمٌ لقارئ الشاشة لكلّ زرٍّ في نافذتَي المحرّر والوكلاء، يتبع التكبيرَ، وعربيّتُه في حزمة اللغة",
       subject="build/patch_glass_window_controls.py", reads=["tests/apply/snapshot", "build/mihrab_ar_supplement.json", "extensions/language-pack-ar/translations/main.i18n.json"])
def _window_controls_labels():
    """الأزرارُ المرسومة يبنيها المنبعُ ‏`div` بلا اسم، وأزرارُ النظام كانت مسمّاة: فقدُ الاسم تراجعٌ في الإتاحة لكلّ
    مستخدم. يُقاس في الملفّين المرقَّعين: كلُّ زرٍّ له ‏title و‏role و‏aria-label مترجَمة، و‏onDidChangeWindowMaximized
    **تُنفَّذ** فيُطلب «استعادة» مكبَّرةً و«تكبير» غيرَ مكبَّرة. والعربيّةُ في الملفّ التكميليّ بنصّ الإنجليزيّة، ومفاتيحُنا
    غائبةٌ عن حزمة اللغة (المفتاحُ يفوز على النصّ)، ووصفُ الإعداد العربيّ يذكر الافتراضَ وطريقَ الرجوع."""
    import shutil
    wc, patched = _window_controls_patched()
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ onDidChangeWindowMaximized المرقَّعة"
    script = r"""
const body = process.argv[1];
const el = () => { const a = {}; return { classList: { add() {}, remove() {} }, title: '', setAttribute(k, v) { a[k] = v; }, attrs: a }; };
const ThemeIcon = { asClassNameArray: () => [] };
const Codicon = { chromeMaximize: 1, chromeRestore: 2 };
const localize = (key, msg) => key + '|' + msg;
const run = (self, maximized, calls) => new Function('maximized', 'ThemeIcon', 'Codicon', 'localize', 'hide', 'show', body)
  .call(self, maximized, ThemeIcon, Codicon, localize, () => calls.push('hide'), () => calls.push('show'));
// one element through the real sequence: restored, maximized, restored again
const self = { maxRestoreControl: el(), resizer: undefined };
const seq = [false, true, false].map(m => { run(self, m, []); return { title: self.maxRestoreControl.title, aria: self.maxRestoreControl.attrs['aria-label'] }; });
// a window whose controls are not drawn (native title bar, macOS): no control, a resizer may still exist
const calls = []; let threw = null;
try { run({ maxRestoreControl: undefined, resizer: {} }, true, calls); } catch (e) { threw = String(e); }
console.log(JSON.stringify({ seq, threw, calls }));
"""
    line = lambda t, text: re.search(r"^\t+" + re.escape(text), t, re.M)  # سطرٌ حيّ، لا داخل تعليق
    lab = lambda key: f"{key}|{wc.LABELS[key][0]}"
    for rel in (wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL):
        t = patched[rel].replace("\r\n", "\n")
        assert re.search(r"^import \{[^}]*\blocalize\b[^}]*\} from '[./]+nls\.js';", t, re.M), (
            f"{rel}: يستدعي localize ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
        for var, key in (("minimizeIcon", wc.KEY_MINIMIZE), ("closeIcon", wc.KEY_CLOSE), ("this.maxRestoreControl", wc.KEY_MAXIMIZE)):
            named = (f"{var}.title = localize('{key}', \"{wc.LABELS[key][0]}\"); {var}.setAttribute('role', 'button'); "
                     f"{var}.setAttribute('aria-label', {var}.title);")
            # وزرُّ التكبير اسمُه الابتدائيّ عند الإنشاء: لا يتّكل على أنّ المنبعَ يستدعي المعالجَ أوّلَ مرّة.
            assert line(t, named), f"{rel}: الزرُّ {var} بلا اسمٍ كامل عند إنشائه (title وrole وaria-label بـ{key})، أو السطرُ معطَّلٌ بتعليق"
        m = re.search(r"\n\tprivate onDidChangeWindowMaximized\(maximized: boolean\): void \{\n(.*?)\n\t\}\n", t, re.S)
        assert m, f"{rel}: لم تُعثَر onDidChangeWindowMaximized"
        r = subprocess.run([node, "-e", script, m.group(1)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"{rel}: تنفيذُ onDidChangeWindowMaximized فشل: {r.stderr.strip()[:300]}"
        got = json.loads(r.stdout)
        mx, rs = lab(wc.KEY_MAXIMIZE), lab(wc.KEY_RESTORE)
        want = [{"title": mx, "aria": mx}, {"title": rs, "aria": rs}, {"title": mx, "aria": mx}]
        assert got["seq"] == want, f"{rel}: اسمُ زرّ التكبير لا يتبع الحال: {got['seq']} لا {want} (مستعادةً ثمّ مكبَّرةً ثمّ مستعادة)"
        # الاسمُ داخل حارس الزرّ: نافذةٌ أزرارُها من النظام بلا maxRestoreControl، والمعالجُ يجري لها أيضًا (والمقبضُ معه).
        assert got["threw"] is None and got["calls"] == ["hide"], (
            f"{rel}: onDidChangeWindowMaximized بلا زرٍّ مرسوم {got['threw'] or got['calls']} — الاسمُ خارج حارس maxRestoreControl "
            "يرمي في كلّ نافذةٍ بأزرار النظام ويُسقط معه المقبض")
    # العربيّة: مفاتيحُنا ليست في حزمة اللغة، فالخَبزُ يأخذها من الملفّ التكميليّ بنصّ الإنجليزيّة حرفًا [NLS-01].
    supplement = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    pack = json.loads(_read(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))["contents"]
    pack_keys = {k for d in pack.values() if isinstance(d, dict) for k in d}
    strings = [(key, en, ar) for key, (en, ar) in wc.LABELS.items()]
    strings.append((wc.KEY_CONTROLS_STYLE, wc.CONTROLS_STYLE_TEXT, wc.CONTROLS_STYLE_AR))
    strings += list(wc.CONTROLS_STYLE_ENUM)
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    assert line(blk.group(1), f"'description': localize('{wc.KEY_CONTROLS_STYLE}', \"{wc.CONTROLS_STYLE_TEXT}\")"), (
        "وصفُ window.controlsStyle المرقَّع ليس النصَّ ذا المفتاح الجديد")
    enum = re.search(r"^\t+'enum': \[(.*?)\],", blk.group(1), re.M)
    descs = re.search(r"^\t+'enumDescriptions': \[[^\n]*\n(.*?)\n\t+\],", blk.group(1), re.M | re.S)
    assert enum and descs, "كتلةُ window.controlsStyle بلا enum أو enumDescriptions حيّة"
    # مفتاحُ شروحٍ واحد: لو أضافها المنبعُ يومًا لألحقت رقعتُنا ثانيًا باسمه — خطأُ تصريف (TS1117) لا يراه regex الأوّل.
    dup = re.findall(r"'(?:markdownE|e)numDescriptions':", blk.group(1))
    assert len(dup) == 1, f"كتلةُ window.controlsStyle فيها {len(dup)} مفتاحَ شروح — المنبعُ أضاف شروحَه فتكرّر المفتاح"
    values = re.findall(r"'([a-z]+)'", enum.group(1))
    got_desc = re.findall(r"^\t+localize\('([^']+)', \"([^\"]+)\"\),$", descs.group(1), re.M)
    want_desc = [(k, en) for k, en, _ar in wc.CONTROLS_STYLE_ENUM]
    assert got_desc == want_desc and [k.rsplit(".", 1)[1] for k, _en in got_desc] == values, (
        f"شروحُ القيم {[k for k, _ in got_desc]} لا تقابل enum {values} بترتيبه — يُشرح native بشرح custom")
    for key, en, ar in strings:
        # مفتاحٌ موجودٌ في الحزمة يفوز على النصّ (‏bake_nls_arabic): فيورّث ترجمةً لمعنًى آخر.
        assert key not in pack_keys, f"المفتاحُ {key} في حزمة اللغة: يفوز على الملفّ التكميليّ فيُترجَم بغير «{ar}»"
        assert supplement.get(en) == ar, (
            f"build/mihrab_ar_supplement.json: «{en[:50]}» ← {supplement.get(en)!r} لا «{ar[:40]}» — يظهر بالإنجليزيّة أو بمعنًى آخر")
    for must in ("«native»", "لتعود", "افتراضيًّا", "ويندوز 11"):
        assert must in wc.CONTROLS_STYLE_AR, f"وصفُ window.controlsStyle العربيّ لا يذكر «{must}» — لا يعرف المستخدمُ الافتراضَ ولا طريقَ الرجوع"


@check("أزرارُ النافذة المرسومة بإطارٍ منقَّطٍ عند المرور في التباين العالي وحده [HC-01]",
       subject="patches/core/037-window-controls-hover-outline.patch", reads=["patches/manifest.py", "extensions/mihrab-themes/package.json", "extensions/mihrab-themes/themes", "patches/mihrab-glass.css", "patches/mihrab-rtl.css", "patches/mihrab-identity.css"])
def _window_controls_hc_outline():
    """مرورُ المنبع على أزرار النافذة خلفيّةٌ ‎10%‎ (بيضاءُ، وسوداءُ في الفاتحة) لا تكاد تُرى في التباين العالي، وكلُّ شريط
    أدواتٍ غيرُها يُرسَم بإطارٍ منقَّط. فرقعةُ ‎037‎ تضيف الإطارَ نفسَه بلون ‏`toolbar.hoverOutline`: غيرُ معرَّفٍ في السمات العاديّة
    (عقدُ L1) فيبطل التصريحُ وقتَ الحساب ولا إطار، ولونُ حدّ التباين في العالية. يُقاس هنا:
    - الرقعةُ في الخطّة، ملفٌّ واحدٌ وكتلةٌ واحدة (كتلةٌ ثانيةٌ تلغي الإطارَ في قاعدةٍ أخرى كانت تمرّ — مراجعتا الشيفرة
      والاختبارات)، تضيف الإطارَ بذلك اللون إلى قاعدة المرور على أزرار النافذة وحدها ولا تحذف شيئًا؛
    - سمتا محراب العاديّتان لا تعطيان ‏`toolbar.hoverOutline` لونًا — وإلّا رُسم الإطارُ فوق حبّة الزجاج؛
    - سمتا التباين العالي (من ‏`uiTheme` في حزمة السمات): أوّلُ لونٍ معرَّفٍ في سلسلة الإطار (‏`toolbar.hoverOutline` ثمّ
      ‏`contrastActiveBorder` ثمّ ‏`focusBorder` كما يرث المنبع) غيرُ شفّاف — لونٌ شفّافٌ يخفي الإطارَ ولا يمسّه فحصٌ آخر؛
    - ولا قاعدةَ في أوراقنا الثلاث تمسّ ‏`outline` الأزرار (تُحمَّل بعد المنبع فتغلبه)."""
    rel = "patches/core/037-window-controls-hover-outline.patch"
    assert ("diff", rel, None) in M.APPLY_STEPS, f"{rel} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    patch = _read(os.path.join(ROOT, rel))
    assert patch.count("diff --git ") == 1 and len(re.findall(r"^@@ ", patch, re.M)) == 1, (
        f"{rel} ليست ملفًّا واحدًا بكتلةٍ واحدة — ما زاد عليها لا يقيسه هذا الفحص")
    body = patch[re.search(r"^@@[^\n]*\n", patch, re.M).end():]
    lines = body.splitlines()
    added = [l[1:].strip() for l in lines if l.startswith("+")]
    assert added == ["outline: 1px dashed var(--vscode-toolbar-hoverOutline);", "outline-offset: -1px;"], (
        f"{rel} لا تضيف الإطارَ المنقَّط بلون toolbar.hoverOutline وحده: {added}")
    assert not [l for l in lines if l.startswith("-")], f"{rel} تحذف من المنبع ما لا يلزم"
    first = next(i for i, l in enumerate(lines) if l.startswith("+"))
    sel = [l[1:].strip() for l in lines[:first] if l[1:].strip().endswith("{")]
    assert sel and sel[-1] == ".monaco-workbench .part.titlebar .window-controls-container > .window-icon:hover {", (
        f"{rel}: الإطارُ في قاعدة «{sel[-1] if sel else None}» لا قاعدةِ المرور على أزرار النافذة")
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    for fn in M.GLASS_THEME_FILES:
        td = json.load(open(os.path.join(ext, "themes", fn), encoding="utf-8"))
        assert "toolbar.hoverOutline" not in td.get("colors", {}), (
            f"{fn} تعطي toolbar.hoverOutline لونًا — يُرسَم إطارٌ منقَّطٌ فوق حبّة أزرار النافذة الزجاجيّة")
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    hc = [t["path"] for t in pkg["contributes"]["themes"] if t.get("uiTheme") in ("hc-black", "hc-light")]
    assert hc, "لا سمةَ تباينٍ عالٍ في حزمة سمات محراب"
    def clear(v):  # شفّافٌ: ‏transparent، أو ‏#rgba/#rrggbbaa بألفا صفر
        v = v.strip().lower()
        return v == "transparent" or (re.fullmatch(r"#[0-9a-f]{4}", v) and v[4] == "0") or (re.fullmatch(r"#[0-9a-f]{8}", v) and v[7:] == "00")
    for p in hc:
        c = json.load(open(os.path.join(ext, p), encoding="utf-8")).get("colors", {})
        key = next((k for k in ("toolbar.hoverOutline", "contrastActiveBorder", "focusBorder") if c.get(k)), None)
        assert key and not clear(c[key]), (
            f"{p}: لونُ إطار المرور ({key}={c.get(key) if key else None}) غائبٌ أو شفّاف — لا يُرى الإطارُ في التباين العالي")
    sheets = {M.GLASS_CSS: _glass_body(), M.CSS_PATCH: _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH))),
              M.IDENTITY_CSS: _strip_css_comments(_read(os.path.join(ROOT, M.IDENTITY_CSS)))}
    touch = [(n, sel[-60:]) for n, body in sheets.items() for sel, d in _css_rules_any_depth(body)
             if "window-icon" in sel and re.search(r"(^|;)\s*outline", d)]
    assert not touch, f"قاعدةٌ في أوراقنا تمسّ إطارَ أزرار النافذة (تُحمَّل بعد المنبع فتغلبه): {touch[:1]}"


@check("حبّتا شريط العنوان وشريط الحالة: بحوافّ البطاقات، خارجَ المضغوطة، وجهةُ أزرار النافذة في ورقة الاتّجاه",
       subject="patches/mihrab-glass.css", reads=["patches/mihrab-rtl.css"])
def _titlebar_statusbar_pills():
    """القسم ٧ و٨، كلُّ قاعدةٍ بمحدِّدها **كاملًا** (مُصابٌ يغيّر صنفًا في المحدِّد فيُميت القاعدة لا يمرّ — مراجعةُ الاختبارات):
    - الحبّةُ متماثلةٌ في ورقة الزجاج (فجوةٌ فوقها وتحتها، والهامشُ الخارجيّ من الجهتين)، كبسولةٌ مموَّهة، لا تلتقط الفأرة.
    - وحدتُها ‎1‎، و‏`--zoom-factor` في الحاوية «مضادّة التكبير» وحدَها — دائمًا كانت تضاعف التكبير (مراجعةُ الشيفرة).
    - عرضُ أزرار النافذة لكلّ منصّةٍ من المنبع (‎138‎ ويندوز، و‏env على لينكس، و‎70‎ macOS)، ولا حجزَ في الشاشة الكاملة؛
      والأزرارُ المرسومة حبّةٌ ‎112‎ (القسم ٧أ) حجزُها عرضُها والهامش، وأزرارُها كبسولات، والإغلاقُ أحمر.
    - المناطقُ الثلاث مموضَعةٌ بلا ‏z-index (عنوانُ النافذة النصّيُّ فوق الطبقة)، ومركزُ الأوامر كبسولة.
    - شريطُ الحالة حدٌّ شفّافٌ على الطرفين **والأسفل** (فجوةُ الحافّة)، كبسولةٌ بحشوةٍ تتوسّط بها البنود، ولا قاعدةَ غيرُها
      تمسّ حدوده.
    - كلُّها بالصنف الذي تضعه الشيفرة (لا النوافذ المساعدة) وخارجَ الكثافة المضغوطة.
    - وفي ورقة الاتّجاه: جهةُ الحبّة قبل الأزرار (القاعدة 40)، وحشوةُ المحتوى عن طرفيها (القاعدة 41)، والإغلاقُ يبلغ زاويةَ
      الشاشة في المكبَّرة (القاعدة 47)، وهامشُ حبّة الأزرار الخارجيّ (القاعدة 48)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    rules = _gated_rules(body)
    TB = ":not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card > .titlebar-container"
    SB = ":not(.modern-ui-compact) .part.statusbar.mihrab-statusbar-card"
    has_ctl = ":has(> .titlebar-right > .window-controls-container)"
    has_icons = ":has(> .titlebar-right > .window-controls-container > .window-icon)"
    want_vars = {
        TB: {"--mihrab-titlebar-unit": "1", "--mihrab-titlebar-controls": "0px"},
        TB + ".counter-zoom": {"--mihrab-titlebar-unit": "var(--zoom-factor, 1)"},
        # الأزرارُ المرسومة ‎138‎ على ويندوز ولينكس، وطبقةُ النظام ‏.wco-enabled على لينكس من البيئة — كالمنبع بشروطه؛ كانت
        # ‏env للينكس كلّه فيصير الحجزُ ‎0‎ بأزرارٍ مرسومة (مراجعتا الشيفرة والاختبارات).
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_ctl:
            {"--mihrab-titlebar-controls": "calc(138px / var(--zoom-factor, 1))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_ctl:
            {"--mihrab-titlebar-controls": "138px"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).linux:not(.web)")
        + ":has(> .titlebar-right > .window-controls-container.wco-enabled)":
            {"--mihrab-titlebar-controls": "calc(100vw - env(titlebar-area-width, 100vw) - env(titlebar-area-x, 0px))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).mac:not(.web)") + ":has(.window-controls-container)":
            {"--mihrab-titlebar-controls": "70px"},
        # ‏٧أ: الأزرارُ المرسومة حبّةٌ ‎112px‎ بهامشٍ خارجيّ — الحجزُ عرضُها والهامش؛ ومع أزرار النظام (الحاويةُ فارغة) ‎138‎ كالمنبع.
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px / var(--zoom-factor, 1) + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
    }
    got_vars = {}
    for tail, d in rules:
        v = {k: flat(x) for k, x in d.items() if k in ("--mihrab-titlebar-unit", "--mihrab-titlebar-controls")}
        if v:
            got_vars.setdefault(tail, {}).update(v)
    assert got_vars == want_vars, (
        "وحدةُ الحبّة وعرضُ أزرار النافذة (بمحدِّداتها كاملةً): "
        f"زائدٌ {[(k[-70:], got_vars[k]) for k in got_vars if got_vars[k] != want_vars.get(k)][:2]} · "
        f"ناقصٌ {[(k[-70:], want_vars[k]) for k in want_vars if got_vars.get(k) != want_vars[k]][:2]}")
    # كلُّ قاعدةٍ تمسّ الشريطَ أو شريطَ الحالة في الورقة بالصنف وخارجَ المضغوطة — بلا الصنف تُرسم في النوافذ المساعدة.
    for sel, _d in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = flat(part)
            if (".part.titlebar" in part and ".titlebar-container" in part and "mihrab-glass" not in part) or ".part.statusbar" in part:
                if ".part.titlebar.inactive" in part or "workbench.parts.statusbar" in part:
                    continue
                assert ":not(.modern-ui-compact)" in part, f"حبّةٌ تبلغ الكثافةَ المضغوطة: «{part[-90:]}»"
                assert ".mihrab-titlebar-card" in part or ".mihrab-statusbar-card" in part, (
                    f"قاعدةُ حبّةٍ بلا الصنف الذي تضعه الشيفرة — تُرسم في النوافذ المساعدة: «{part[-90:]}»")
    layer = [d for tail, d in rules if tail == TB + "::before"]
    assert len(layer) == 1, f"{len(layer)} طبقةً لحبّة شريط العنوان"
    L = {k: flat(x) for k, x in layer[0].items()}
    want = ("calc(var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit)) "
            "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))")
    assert L.get("inset") == want, f"حبّةُ شريط العنوان ليست بحوافّ البطاقات: inset {L.get('inset')}"
    assert L.get("border-radius") == "999px", "حبّةُ شريط العنوان ليست كبسولة"
    assert L.get("backdrop-filter") == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
        f"حبّةُ شريط العنوان بلا تمويه الزجاج: backdrop-filter {L.get('backdrop-filter')}")
    assert L.get("pointer-events") == "none" and L.get("position") == "absolute" and L.get("content") in ("''", '""'), (
        f"طبقةُ الحبّة ليست زخرفةً مطلقةً لا تلتقط الفأرة: {L}")
    regions = [d for tail, d in rules if tail == TB + " > :is(.titlebar-left, .titlebar-center, .titlebar-right)"]
    assert len(regions) == 1 and flat(regions[0].get("position", "")) == "relative" and "z-index" not in regions[0], (
        "المناطقُ الثلاث ليست مموضَعةً بلا z-index — عنوانُ النافذة النصّيُّ (مركزُ الأوامر مطفأ) يقع تحت طبقة الحبّة")
    # ‏٧أ: حبّةُ الأزرار المرسومة — كلُّ قاعدةٍ بتصريحاتها كلِّها (تصريحٌ زائدٌ كـ‏margin يغلب هامشَ القاعدة 41؛ مراجعةُ الشيفرة).
    WP = TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)")
    WC = WP + " > .titlebar-right > .window-controls-container"
    one = lambda tail: [{k: flat(x) for k, x in d.items()} for t, d in rules if t == tail]
    pill = one(WC + ":has(> .window-icon)")
    want_pill = {"box-sizing": "border-box", "width": "calc(112px / var(--zoom-factor, 1))",
                 "height": "calc(100% - 2 * var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit))",
                 "padding": "0 calc(2px / var(--zoom-factor, 1))",
                 "position": "relative", "align-self": "center", "align-items": "center"}
    assert pill == [want_pill], f"حبّةُ الأزرار المرسومة ليست ‎112‎ بحوافّ حبّة الشريط: {pill}"
    assert one(WC.replace(".titlebar-container >", ".titlebar-container.counter-zoom >", 1)
               + ":has(> .window-icon)") == [{"width": "112px", "padding": "0 2px"}], "حبّةُ الأزرار في الحاوية المضادّة للتكبير ليست ‎112px‎"
    glass = one(WC + ":has(> .window-icon)::before")
    assert len(glass) == 1 and glass[0].get("backdrop-filter") == L.get("backdrop-filter") and glass[0].get("background") == L.get("background") and glass[0].get("inset") == "0" and glass[0].get("border-radius") == "999px" and glass[0].get("pointer-events") == "none", (
        f"حبّةُ الأزرار ليست طبقةَ زجاجٍ كحبّة الشريط: {glass}")
    assert one(WC + " > .window-icon") == [{"position": "relative", "width": "36px", "height": "24px", "border-radius": "999px"}], (
        "الأزرارُ ليست كبسولاتٍ ‎36×24‎ مموضَعةً فوق طبقة الزجاج")
    assert one(WC + " > .window-icon:hover") == [{"background-color": "color-mix(in srgb, currentColor 14%, transparent)"}], (
        "مرورُ الفأرة على زرٍّ لا يتبع لونَ النصّ في السمة")
    assert one(WC + " > .window-icon.window-close:hover") == [{"background-color": "#c42b1c", "color": "#fff"}], (
        "الإغلاقُ ليس أحمرَ ويندوز بعلامةٍ بيضاء عند مرور الفأرة")
    assert one(WC + " > .window-icon:active") == [{"background-color": "color-mix(in srgb, currentColor 22%, transparent)"}] \
        and one(WC + " > .window-icon.window-close:active") == [{"background-color": "color-mix(in srgb, #c42b1c 85%, transparent)"}], (
        "لا حالةَ ضغطٍ للأزرار (‎22%‎، والإغلاقُ أخفُّ حمرة)")
    # في المكبَّرة (حالُ هذه النافذة من زرّها، لا ‏.maximized على القشرة) تبلغ الأزرارُ أعلى الشاشة: ‎200px‎ تُقصّ بلا وحدات تكبير.
    corner = one(WC + ":has(> .window-max-restore.codicon-chrome-restore) > .window-icon::after")
    assert corner == [{"content": "''", "position": "absolute", "-webkit-app-region": "no-drag", "inset": "-200px 0 0"}], (
        f"الأزرارُ في المكبَّرة لا تبلغ أعلى الشاشة (طبقةٌ بلا رسمٍ ‎200px‎ لا تُسحَب، بحال هذه النافذة): {corner}")
    assert not [t for t, _d in rules if ".maximized" in t], "قاعدةٌ بـ‏.maximized على القشرة — يتبع آخرَ نافذةٍ كُبِّرت لا هذه"
    # والزرُّ تحت المؤشّر كاملٌ في النافذة غير النشطة: الحاويةُ ‏1 ما دام المؤشّرُ على زرّ، والتعتيمُ ‏0.6 على كلّ ما فيها غيرَه،
    # وتمويهُ الطبقتين مطفأٌ تلك اللحظة (الحاويةُ المعتَّمة جذرُ خلفيّة، فبلا إطفاءٍ يتغيّر لونُ الزجاج لحظةَ المرور). كلُّ قاعدةٍ
    # بتصريحها وحدَه، **وفي كتلة الزجاج نفسِها** (‏@media أخرى كانت تقصرها على الشاشات القصيرة — مراجعةُ الاختبارات). ولا قاعدةَ
    # أخرى في الورقة كلِّها — مبوَّبةً أو لا، بـ‏.part أو بدونه، على عنصرٍ أو طبقة — تمسّ تعتيمَ شيءٍ في الشريط.
    IN = _INACTIVE_BUTTON_HOVER_TC
    want_op = {(IN, "opacity", "1")} | {(IN + t, "opacity", "0.6") for t in (
        "::before", " > :not(.titlebar-right)", " > .titlebar-right > :not(.window-controls-container)",
        " > .titlebar-right > .window-controls-container::before",
        " > .titlebar-right > .window-controls-container > .window-icon:not(:hover)")} | {
        (IN + t, "backdrop-filter", "none") for t in ("::before", " > .titlebar-right > .window-controls-container::before")}
    home = [at for sel, _d, at in _css_rules_in_context(body) if flat(sel).endswith(WC + ":has(> .window-icon)")]
    assert len(home) == 1, f"{len(home)} قاعدةً لحبّة الأزرار المرسومة"
    got_op, where = [], set()
    for sel, d, at in _css_rules_in_context(body):
        for part in _split_selector_list(sel):
            part = flat(part)
            # المحدِّدُ نفسُه لا ما بين الأقواس: ‏:has(.mihrab-titlebar-card) على قاعدةٍ لغير الشريط لا يُحسَب عليه.
            bare = part
            while re.search(r"\([^()]*\)", bare):
                bare = re.sub(r"\([^()]*\)", "", bare)
            if not re.search(r"titlebar|window-controls|window-icon", bare):
                continue
            ds = {k: flat(x) for k, x in _css_decls(d)}
            if "opacity" in ds or (part.startswith(IN) and ds):
                got_op += [(part, k, x) for k, x in ds.items()]
                where.add(tuple(at))
    assert sorted(got_op) == sorted(want_op), (
        "الزرُّ تحت المؤشّر ليس كاملًا في النافذة غير النشطة (الحاويةُ ‏1، والتعتيمُ ‏0.6 على ما فيها غيرَه، وتمويهُ الطبقتين مطفأ): "
        f"زائدٌ {[(t[-70:], k, x) for t, k, x in set(got_op) - want_op][:2]} · ناقصٌ {[(t[-70:], k, x) for t, k, x in want_op - set(got_op)][:2]}")
    assert where == {tuple(home[0])}, f"قواعدُ النافذة غير النشطة في {sorted(where)} لا في كتلة الزجاج {home[0]}"
    cc = [d for tail, d in rules
          if tail == TB + " > .titlebar-center > .window-title > .command-center .action-item.command-center-center"]
    assert len(cc) == 1 and cc[0].get("border-radius") == "999px", "مركزُ الأوامر ليس كبسولةً داخل الكبسولة"
    # خارج بوّابة الزجاج (ارتفاعُه من الشيفرة يقوم بلا زجاج — مراجعةُ الشيفرة)، وتحت «لا ألوانَ مفروضة» وحدها.
    # قائمةٌ لا قاموس، وقاعدةٌ واحدةٌ بالضبط لكلّ ذيل: نسخةٌ بالمحدِّد نفسِه **قبل** الأصليّة (لونُ حدٍّ، زوايا ‎0‎) كانت تُطوى
    # فيبقى الأخيرُ وحده (مراجعةُ الاختبارات).
    shape = [(" ".join(part.split())[len(_SHAPE_GATE):], d, at) for sel, d, at in _css_rules_in_context(body)
             for part in _split_selector_list(sel) if " ".join(part.split()).startswith(_SHAPE_GATE)]
    dup = [t for t in set(t for t, _d, _a in shape) if sum(1 for x, _d, _a in shape if x == t) != 1]
    assert not dup, f"قاعدةُ شكلٍ خارج البوّابة مكرَّرةٌ بمحدِّدها: {dup}"
    ctx = {(_SHAPE_GATE, t): (d, at) for t, d, at in shape}
    sbr = ctx.get((_SHAPE_GATE, " .part.statusbar.mihrab-statusbar-card"))
    assert sbr, "حبّةُ شريط الحالة ليست خارج بوّابة الزجاج بمحدِّدها — بلا زجاجٍ تصير كتلةً ‎38px‎ بنودُها في أعلاها"
    assert sbr[1] == ["@media (forced-colors: none)"], (
        f"حبّةُ شريط الحالة داخل {sbr[1]} لا «@media (forced-colors: none)» وحدها — داخل بوّابة الزجاج تسقط بلا زجاج")
    # ولا قاعدةَ داخل البوّابة على الحبّة أو ما فيها (هامشٌ على البنود يُزيحها عن الوسط — مراجعةُ الاختبارات).
    inside = [t[-70:] for t, _d in rules if "mihrab-statusbar-card" in t]
    assert not inside, f"قاعدةٌ لحبّة شريط الحالة أو ما فيها داخل بوّابة الزجاج: {inside[:2]}"
    # ولا ‏bottom على الإشعارات في الورقة إلّا قاعدتا الشكل (‏.visible داخل البوّابة كان يعيدها فوق الحبّة).
    nb = [flat(sel)[-70:] for sel, d in _css_rules_any_depth(body) if "notifications-" in sel and re.search(r"(^|;)\s*bottom\s*:", d)
          and not all(_is_shape_rule(x) for x in _split_selector_list(sel))]
    assert not nb, f"قاعدةٌ أخرى تُزيح الإشعاراتِ رأسيًّا: {nb[:2]}"
    sb = {k: flat(x) for k, x in _css_decls(sbr[0])}
    FS = "var(--vscode-workbench-statusbar-font-size, 12px)"
    RR = "var(--mihrab-statusbar-r)"
    want_sb = {"border-style": "solid", "border-color": "transparent",
               "border-width": "0 var(--modern-ui-floating-card-outer-margin) var(--modern-ui-floating-card-margin)",
               "background-clip": "padding-box",
               # نصفُ قطر الحبّة من ارتفاعها كما في الشيفرة: ‏max(28, HEIGHT) و‏HEIGHT = خطُّ الشريط × ‎22/12‎.
               "--mihrab-statusbar-r": f"calc(max(28px, {FS} * 11 / 6) / 2)",
               # إهليلجيٌّ يعوّض الحدَّ لكلّ محور: ‏999px كان يرسم زوايا ‎9×19‎ أعلى و‎9×9‎ أسفل (مراجعةُ الاختبارات).
               "border-radius": f"calc(var(--modern-ui-floating-card-outer-margin) + {RR}) / {RR} {RR} "
                                f"calc(var(--modern-ui-floating-card-margin) + {RR}) calc(var(--modern-ui-floating-card-margin) + {RR})",
               # البنودُ ‏HEIGHT تتوسّط الحبّة: ‏(حبّة − HEIGHT) / 2 — بخطٍّ أكبر لا تُضغط (مراجعةُ الشيفرة).
               "padding": f"calc({RR} - {FS} * 11 / 12) 10px",
               # ظلُّ المنبع المكتوبُ على العنصر يتبع الحافّةَ المقوَّسة فيُرسم قوسًا خارج الحبّة (مراجعةُ التجربة).
               "box-shadow": "none !important"}
    # المفاتيحُ كلُّها بعينها لا احتواؤها: تصريحٌ زائدٌ (‏border-top-width، ‏padding-bottom) يكسر الحبّة (مراجعةُ الاختبارات).
    assert sb == want_sb, (
        f"حبّةُ شريط الحالة ليست كبسولةً بحدٍّ شفّافٍ على الطرفين والأسفل وحشوةٍ تتوسّط بها البنود: "
        f"{ {k: v for k, v in sb.items() if want_sb.get(k) != v} } · ناقص {[k for k in want_sb if k not in sb]}")
    # الإشعاراتُ فوقها بفجوة البطاقات: ‏38 + 10 للمركز، والمنبثقاتُ أدنى بـ4 كالمنبع — كانت تغطّي الحبّة (مراجعةُ الشيفرة).
    for tail, val in ((_SHAPE_TAILS[1], "44px"), (_SHAPE_TAILS[2], "48px")):
        r = ctx.get((_SHAPE_GATE, tail))
        assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"bottom": val}, (
            f"إزاحةُ «{tail[-40:]}» فوق حبّة شريط الحالة: {r and (r[1], r[0].strip())} لا bottom {val} في أعلى الورقة")
    assert {t for (g, t) in ctx} == set(_SHAPE_TAILS), f"قواعدُ شكلٍ خارج البوّابة غيرُ المكتوبة: {sorted(ctx)}"
    r = ctx.get((_SHAPE_GATE, _SHAPE_TAILS[3]))
    assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"display": "none"}, (
        f"منقارُ بند الحالة فوق الحبّة: {r and (r[1], r[0].strip())} لا display none في أعلى الورقة")
    # ولا قاعدةَ أخرى في الورقة تمسّ حدودَ شريط الحالة أو قصَّ خلفيّته (قاعدةٌ لاحقةٌ تُلغي الحبّة — مراجعةُ الاختبارات).
    others = [(flat(sel)[-60:], k) for sel, d in _css_rules_any_depth(body) for k, _x in _css_decls(d)
              if ".part.statusbar" in sel and not flat(sel).endswith(SB) and re.match(r"border|background-clip|padding", k)]
    assert not others, f"قاعدةٌ أخرى تمسّ حدودَ حبّة شريط الحالة: {others[:2]}"
    rtl = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    pre = 'html[dir="rtl"] .monaco-workbench[dir="rtl"].floating-panels.modern-ui-frosted-glass' + TB
    R47 = (pre.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):not(.web)")
           + " > .titlebar-right > .window-controls-container:has(> .window-max-restore.codicon-chrome-restore)"
           + " > .window-icon.window-close.codicon-chrome-close::after")
    want_rtl = {
        pre + "::before": ("left", "calc(var(--mihrab-titlebar-controls, 0px) + var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-left": ("padding-right", "calc((var(--modern-ui-floating-card-outer-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-right > .window-controls-container": ("margin-right", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 43: في الشاشة الكاملة لا أزرارَ ولا هامشَها — حشوةٌ بقدره وإلّا وقع شريطُ الأدوات خارج الحبّة.
        pre.replace('[dir="rtl"].floating-panels', '[dir="rtl"].fullscreen.floating-panels') + " > .titlebar-right":
            ("padding-left", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 47: في المكبَّرة يبلغ الإغلاقُ حافّةَ النافذة (يسارًا في القشرة اليمينيّة)، والقاعدة 48: هامشُ حبّة الأزرار الخارجيّ.
        R47: ("left", "-200px"),
        pre + " > .titlebar-right > .window-controls-container:has(> .window-icon)":
            ("margin-left", "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit, 1))"),
    }
    # كلُّ تصريحات المحدِّد لا آخرُها: ‏right:0 قبل ‏left، أو هامشٌ سالبٌ قبل الحشوة، كان ينجو (مراجعةُ الاختبارات).
    rtl_rules = [(flat(sel), [(k, flat(x)) for k, x in _css_decls(decls)]) for sel, decls in re.findall(r"([^{}]*)\{([^{}]*)\}", rtl)]
    # وقاعدةٌ واحدةٌ لكلّ محدِّد: كتلةٌ ثانيةٌ قبلها بالمحدِّد نفسِه (هامشٌ سالب) كانت تُطوى في القاموس (مراجعةُ الاختبارات).
    mine = lambda sel: ".part.titlebar" in sel or sel.endswith(".part.activitybar > .content") or "mihrab-statusbar-card" in sel
    many = [sel[-60:] for sel in set(s for s, _d in rtl_rules if mine(s)) if sum(1 for x, _d in rtl_rules if x == sel) != 1]
    assert not many, f"ورقةُ الاتّجاه: محدِّدٌ في أكثرَ من قاعدة: {many[:2]}"
    r47 = [ds for sel, ds in rtl_rules if sel.endswith(".window-close.codicon-chrome-close::after")]
    assert r47 == [[("left", "-200px")]], (
        f"القاعدة 47: الإغلاقُ في المكبَّرة لا يبلغ حافّةَ النافذة (‏left: -200px بمحدِّدٍ يغلب طبقةَ الزجاج): {r47}")
    got_rtl = {}
    for sel, ds in rtl_rules:
        # قواعدُ ماك (القاعدة 50) بقيمها كلِّها في lint_checks/mac_lights.py [MAC-01].
        if all(".mac:not(.web)" in part for part in _split_selector_list(sel)):
            continue
        if ".titlebar-container" in sel and "mihrab-titlebar" in sel:
            got_rtl[sel] = ds[0] if len(ds) == 1 else tuple(ds)
    assert got_rtl == want_rtl, (
        f"ورقةُ الاتّجاه (القواعد 40 و41 و47 و48): جهةُ الحبّة قبل أزرار النافذة وحشوةُ المحتوى عن طرفيها والإغلاقُ إلى الحافّة وهامشُ الحبّة — "
        f"{[(k[-60:], v) for k, v in got_rtl.items() if want_rtl.get(k) != v][:2] or 'ناقصة'}")
    # القاعدة 42: هوامشُ ‏.titlebar-right التلقائيّة معكوسة — وإلّا دُفع شريطُ أدوات التخطيط بعيدًا عن أزرار النافذة (فراغٌ بعرضها).
    tr = ".monaco-workbench[dir=\"rtl\"] .part.titlebar > .titlebar-container > .titlebar-right > "
    want_42 = {tr + ".center-adjacent-toolbar-container": {"margin-right": "0", "margin-left": "auto"},
               tr + ".update-toolbar-container": {"margin-left": "var(--vscode-spacing-size40)", "margin-right": "auto"},
               tr + ".action-toolbar-container": {"margin-left": "0", "margin-right": "auto"},
               # وقاعدتا الأخوّة معكوستين: يظهر شريطُ التحديث فلا يقتسم هامشان تلقائيّان الفراغ (مراجعةُ الشيفرة).
               tr + ".center-adjacent-toolbar-container:not(.has-no-actions):not(.overflowing) + .update-toolbar-container":
                   {"margin-right": "0", "margin-left": "var(--vscode-spacing-size40)"},
               tr + ".update-toolbar-container:not(.has-no-actions):not(.overflowing) + .action-toolbar-container":
                   {"margin-right": "0", "margin-left": "0"}}
    got_42 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_42}
    assert got_42 == want_42, f"القاعدة 42 (هوامشُ ‏.titlebar-right التلقائيّة معكوسة): {got_42}"
    # القاعدة 44: توسيطُ محتوى شريط الأنشطة معكوس — بإزاحة المنبع اليسرى يخرج من الشريط فتُقصّ الأزرارُ وإطارُ التركيز.
    s44 = '.monaco-workbench[dir="rtl"].floating-panels .part.activitybar > .content'
    # ولا قاعدةَ أخرى تمسّ جهةَ محتوى الشريط (أخصُّ منها تعيد إزاحةَ المنبع — مراجعةُ الاختبارات).
    other44 = [sel[-70:] for sel, ds in rtl_rules if sel.endswith(".part.activitybar > .content") and sel != s44
               and any(re.match(r"left|right|inset|margin", k) for k, _x in ds)]
    assert not other44, f"قاعدةٌ أخرى تمسّ جهةَ محتوى شريط الأنشطة: {other44}"
    got_44 = [dict(ds) for sel, ds in rtl_rules if sel == s44]
    assert got_44 == [{"left": "auto", "right": "calc((var(--modern-ui-activitybar-lane) - 2px) / 2)"}], (
        f"القاعدة 44 (توسيطُ محتوى شريط الأنشطة معكوس): {got_44}")
    # القاعدة 45: الإشعاراتُ فوق الحبّة بحافّة البطاقات (كان المركزُ يبرز ‎3px‎ عنها).
    n45 = '.monaco-workbench[dir="rtl"]:not(.nostatusbar):has(.part.statusbar.mihrab-statusbar-card) > '
    want_45 = {n45 + ".notifications-center:not(.bottom-left):not(.top-right)": {"left": "var(--modern-ui-floating-card-outer-margin)"},
               n45 + ".notifications-toasts:not(.bottom-left):not(.top-right)": {"left": "calc(var(--modern-ui-floating-card-outer-margin) - 4px)"}}
    got_45 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_45}
    assert got_45 == want_45, f"القاعدة 45 (الإشعاراتُ بحافّة البطاقات): {got_45}"
    # القاعدة 46: حشوةُ رأس المركز معكوسة — وإلّا التصق العنوانُ بانحناء الزاوية (مراجعةُ التجربة).
    h46 = '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header'
    # وبزجاج محراب بقدر زاوية المركز (متغيّرُه لا يُعرَّف إلّا بسمتَي محراب خلف البوّابة، وإلّا ‎8px‎ المنبع).
    pr = "var(--mihrab-glass-menu-radius, 8px)"
    want_46 = {h46: {"padding-left": "5px", "padding-right": pr},
               ".modern-ui-notifications-dialogs" + h46: {"padding-left": "var(--vscode-spacing-size20)", "padding-right": pr}}
    got_46 = [(sel, dict(ds)) for sel, ds in rtl_rules if sel.endswith(".notifications-center-header")]
    assert sorted(got_46) == sorted(want_46.items()), f"القاعدة 46 (حشوةُ رأس مركز الإشعارات معكوسة): {got_46}"
    # وهوامشُ أزرار الرأس والبنود معكوسة — وإلّا وقع آخرُ زرٍّ على ‎2.8px‎ من الحافّة تحت الانحناء (مراجعةُ الشيفرة).
    t46 = ('.monaco-workbench[dir="rtl"] .notifications-list-container .notification-list-item .notification-list-item-toolbar-container .action-item{0}, '
           '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header > .notifications-center-header-toolbar .action-item{0}')
    want_46b = [(t46.format(""), {"margin-right": "0", "margin-left": "4px"}),
                (t46.format(":first-child"), {"margin-right": "4px", "margin-left": "4px"})]
    got_46b = [(sel, dict(ds)) for sel, ds in rtl_rules if "toolbar .action-item" in sel and "notifications-center-header" in sel]
    assert got_46b == want_46b, f"القاعدة 46 (هوامشُ أزرار الإشعارات معكوسة): {got_46b}"


@check("mihrab-glass.css: شريطُ الأنشطة والصفوف ولوحةُ الأوامر والإشعارات (القسمان ٩ و١٠) بقيمها، والإشعاراتُ تُحسم على القشرة",
       subject="patches/mihrab-glass.css")
def _glass_activity_popups():
    """القسمان ٩ و١٠ كانا بلا حارس (مراجعةُ الاختبارات). والإشعاراتُ: المنبعُ يُصفّر ‏`--vscode-notifications-background` على
    العنصر نفسِه، فمتغيّرُ زجاجها يُعرَّف على القشرة **وحدها** — على العنصر كان شفّافًا كلَّه (مراجعتا الشيفرة والاختبارات)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    for var, val in (("--mihrab-glass-item-radius", "12px"), ("--mihrab-glass-row-radius", "8px"), ("--mihrab-glass-menu-radius", "14px")):
        got = re.findall(re.escape(var) + r"\s*:\s*([^;]+);", body)
        assert [flat(g) for g in got] == [val], f"{var} = {got} لا [{val}]"
    rules, seen = {}, {}
    for tail, d in _gated_rules(body):
        rules.setdefault(tail, {}).update({k: flat(x) for k, x in d.items()})
        seen[tail] = seen.get(tail, 0) + 1
    AB = " .part.activitybar .action-item"
    want = {
        AB + " :is(.action-label, .active-item-indicator)": {"border-radius": "var(--mihrab-glass-item-radius)"},
        AB + ".checked .active-item-indicator": {"box-shadow": "inset 0 0 0 1px var(--mihrab-glass-accent-edge)"},
        # النشطُ تحت التركيز: الإطارُ وحده — حافّتُه بلونه نفسِه تحته (مراجعتا الشيفرة والتجربة).
        AB + ".checked:focus-visible .active-item-indicator": {"box-shadow": "none"},
        AB + ":focus-visible .action-label": {"outline": "2px solid var(--vscode-focusBorder) !important",
                                              "outline-offset": "-2px !important", "border-radius": "var(--mihrab-glass-item-radius)"},
        " .part:is(.sidebar, .auxiliarybar, .panel) .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget:not(.quick-input-widget-overlay)": {
            "--modern-ui-glass-quick-input-background": "color-mix(in srgb, var(--modern-ui-solid-quick-input-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)",
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px var(--vscode-menu-border, var(--mihrab-glass-accent-edge)), 0 18px 48px var(--vscode-widget-shadow)"},
        " :is(.notification-toast, .notifications-center)": {
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px color-mix(in srgb, var(--vscode-focusBorder) 40%, transparent), 0 18px 48px var(--vscode-widget-shadow)"},
    }
    # بالمساواة الكاملة وقاعدةٍ واحدةٍ لكلّ ذيل: ‏outline-color: transparent في قاعدة التركيز نفسِها كان ينجو فيصير الإطارُ
    # غيرَ مرئيّ (مراجعةُ الاختبارات).
    for tail, decls in want.items():
        got = rules.get(tail, {})
        assert seen.get(tail) == 1 and got == decls, (
            f"«{tail.strip()[:60]}» ({seen.get(tail, 0)} قاعدة): {got} لا {decls}")
    # ولا قاعدةَ أخرى (بذيلٍ غير المكتوب) تمسّ زوايا هذه العناصر أو إطارَها أو متغيّرَ زجاجها — قاعدةٌ لاحقةٌ بذيلٍ آخر كانت
    # تُلغيها ولا تُرى (مراجعةُ الاختبارات).
    stray = [(tail.strip()[-60:], k) for tail, d in _gated_rules(body) if tail not in want and tail != ""
             and re.search(r"\.part\.activitybar \.action-item|\.quick-input-widget|notification", tail)
             for k in d if re.match(r"border-radius|outline|padding|--modern-ui-glass-", k)]
    assert not stray, f"قاعدةٌ أخرى تمسّ قيمَ القسمين ٩ و١٠: {stray[:3]}"
    notif = "color-mix(in srgb, var(--vscode-notifications-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)"
    assert rules.get("", {}).get("--modern-ui-glass-notifications-background") == notif, (
        "متغيّرُ زجاج الإشعارات ليس على القشرة بصيغته (لون الإشعارات بكثافة الإعداد ناقصَ عشر)")
    where = [flat(sel)[-60:] for sel, d in _css_rules_any_depth(body)
             if "--modern-ui-glass-notifications-background" in d and re.search(r"notification", sel)]
    assert not where, f"متغيّرُ زجاج الإشعارات معرَّفٌ على العنصر حيث يصفّر المنبعُ لونَه — شفّافٌ كلُّه: {where}"


@check("متغيّراتُ القوائم: المُرقِّعُ يبدّل الأرقامَ الأربعة في menu.ts بمتغيّراتٍ قيمتُها الافتراضيّةُ قيمةُ المنبع",
       subject="build/patch_menu_tokens.py", reads=["tests/apply/snapshot/src/vs/base/browser/ui/menu/menu.ts"])
def _menu_tokens_output():
    """بلا ورقة الزجاج لا يتغيّر بكسل: ‏`24px` في موضعَي ارتفاع البند و`blur(12px)` يصيران متغيّراتٍ **افتراضُها هو
    نفسُه** — فلا أثرَ للرقعة في أيّ سمة. حارسٌ يقرأ ما كتبه المرقِّعُ لا أين وقعت مراسيه (درسُ القسم 2)."""
    import shutil
    import tempfile
    rel = "src/vs/base/browser/ui/menu/menu.ts"
    tmp = tempfile.mkdtemp(prefix="mihrab-menu-")
    try:
        dst = os.path.join(tmp, "menu.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *rel.split("/")), dst)
        before = _read(dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_menu_tokens.py"), dst],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"المُرقِّعُ خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
        after = _read(dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    dels, adds = _diff_lines(before, after)
    code = [re.sub(r"\s*/\* mihrab-menu-tokens \*/", "", a) for a in adds]
    assert sorted(dels) == sorted(["\theight: 24px;", "\theight: 24px;", "\t\t\tbackdrop-filter: blur(12px);",
                                   "\topacity: 0.7;"]), f"حُذف {dels}"
    assert sorted(code) == sorted(["\theight: var(--mihrab-menu-item-height, 24px);", "\theight: var(--mihrab-menu-item-height, 24px);",
                                   "\t\t\tbackdrop-filter: blur(var(--mihrab-menu-blur, 12px));",
                                   "\topacity: var(--mihrab-menu-keybinding-opacity, 0.7);"]), f"أُضيف {code}"
    assert all(a.isascii() for a in adds), "سطرٌ مُضافٌ غيرُ ASCII"


# ترتيبُ المرقِّعات بعد متطلَّباتها (‏PATCHER_PREREQUISITES) يقيسه `_apply_plan_shape` على APPLY_STEPS — وهي ما
# يطبّقه البناءُ والتشغيلُ الحيّ وL1 معًا، فلا نسخةَ ثانيةً للترتيب تُقاس هنا.
