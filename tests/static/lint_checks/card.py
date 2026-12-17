# -*- coding: utf-8 -*-
"""L0-بطاقة/قوائم: ما يكتبه مُرقِّعا القسم 3 على لقطة L1 — بطاقةُ شريط الأنشطة، وشريطا العنوان والحالة
وحبّتاهما، وأزرارُ النافذة وأسماؤها لقارئ الشاشة، ومتغيّراتُ القوائم. (وترتيبُ الحقن بعد المتطلَّبات
يقيسه ‏_apply_plan_shape في patches/manifest.py لا هنا.)

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
وقواعدُ الزجاج لحبّتَي شريطَي العنوان والحالة وللأنشطة والصفوف ولوحة الأوامر والإشعارات موضوعُها ورقةُ الزجاج،
فانتقلت إلى patches/mihrab_glass_css.py.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._css import _css_rules_any_depth, _glass_body, _glass_theme_classes, _strip_css_comments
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


# ترتيبُ المرقِّعات بعد متطلَّباتها (‏PATCHER_PREREQUISITES) يقيسه `_apply_plan_shape` (‏patches/manifest.py) على APPLY_STEPS — وهي ما
# يطبّقه البناءُ والتشغيلُ الحيّ وL1 معًا، فلا نسخةَ ثانيةً للترتيب تُقاس هنا.
