# -*- coding: utf-8 -*-
"""L0-فجوة: ما يكتبه مُرقِّعُ فجوة البطاقات على لقطة L1 — التصميمُ في المواضع السبعة ولا غيرها،
وخلف سمتَي محراب، ورفضُ الصيغة القديمة.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ تستورده نقطةُ الدخول في موضع قسمه فيبقى ترتيبُ الفحوص.
"""
import os
import re
import subprocess
import sys

from lint_checks._css import _glass_theme_classes
from lint_checks.core import ROOT, _read, check


# الفجوةُ المصمَّمة **مكتوبةٌ هنا لا مقروءةً من المُرقِّع**: حارسٌ يقرأ `GAP_PX` يقبل أيَّ رقمٍ
# يُكتَب هناك (طفرةُ مراجعة الاختبارات M03: ‏`GAP_PX = 12` مرّت خضراء في كلّ الطبقات). وتغييرُ التصميم
# يغيّر الموضعين معًا عن قصد.
FLOATING_GAP_DESIGN_PX = 10


@check("فجوةُ البطاقات: المُرقِّعُ على اللقطة يكتب التصميمَ في المواضع السبعة ولا يمسّ غيرها، ويرفض الصيغةَ القديمة",
       subject="build/patch_floating_gap.py",
       reads=["tests/apply/snapshot", "extensions/mihrab-themes/package.json"])
def _floating_gap_output():
    """يُشغَّل المُرقِّعُ على نسخةٍ من لقطة L1 ويُقرأ **ما كتبه** سطرًا سطرًا.

    ‏L1 يشهد أنّ المراسي وقعت وأنّ كلَّ ملفٍّ تغيّر، لا **بماذا** تغيّر: عشرُ طفراتٍ من إحدى
    وعشرين مرّت خضراء فيه وفي L0 (مراجعةُ الاختبارات) — رقمٌ خاطئ، أو موضعٌ واحدٌ من اثنين، أو مرساةٌ
    على سطر الكثافة المضغوطة، أو هامشٌ داخليٌّ يضاعف الفجوة. فهنا: السطورُ المحذوفةُ هي سطورُ
    الرقم ‎4‎ وحدَها، والمُضافةُ (غيرُ التعليق) هي نفسُها بالرقم المصمَّم، وكلُّ مُضافٍ ASCII
    (فحصُ hygiene في المنبع — مراجعةُ الشيفرة).
    """
    import difflib
    import importlib.util
    import shutil
    import tempfile
    patcher = os.path.join(ROOT, "build", "patch_floating_gap.py")
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_floating_gap", patcher)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    gap = FLOATING_GAP_DESIGN_PX
    assert mod.GAP_PX == gap, f"GAP_PX = {mod.GAP_PX} والتصميمُ {gap}px"

    classes = sorted(_glass_theme_classes().values())
    up = 4
    lsvc = "\treturn layoutService.isModernUICompact() ? COMPACT_FLOATING_PANEL_{}MARGIN : {}FLOATING_PANEL_MARGIN;"
    imp_layout = ("import { Position, Parts, PartOpensMaximizedOptions, IWorkbenchLayoutService, positionFromString, "
                  "positionToString, partOpensMaximizedFromString, PanelAlignment, ActivityBarPosition, LayoutSettings, "
                  "MULTI_WINDOW_PARTS, SINGLE_WINDOW_PARTS, ZenModeSettings, EditorTabsMode, EditorActionsLocation, "
                  "shouldShowCustomTitleBar, isHorizontal, isMultiWindowPart, IPartVisibilityChangeEvent, "
                  "isFloatingTopEdgeExposed, ModernUIDensity")
    imp_splash = "import { {}IWorkbenchLayoutService, Parts, Position } from '../../../services/layout/browser/layoutService.js';"
    mihrab = "isMihrabFloatingGap(layoutService) ? MIHRAB_FLOATING_PANEL_MARGIN : "
    # لكلّ ملفّ: (السطورُ المحذوفة، سطورُ الشيفرة المضافة — بلا التعليقات). مكتوبةٌ هنا من التصميم لا من المُرقِّع.
    expect = {
        "layoutService.ts": (
            [lsvc.format("", ""), lsvc.format("OUTER_", "")],
            [f"export const MIHRAB_FLOATING_PANEL_MARGIN = {gap};",
             "export const MIHRAB_FLOATING_GAP_THEME_CLASSES: readonly string[] = [<classes>];",
             "export function isMihrabFloatingGap(layoutService: IWorkbenchLayoutService): boolean {",
             "\tconst classList = layoutService.mainContainer.classList;",
             "\treturn MIHRAB_FLOATING_GAP_THEME_CLASSES.some(c => classList.contains(c));",
             "}", "",
             lsvc.format("", mihrab),
             lsvc.format("OUTER_", mihrab)]),
        "floatingPanels.css": (
            [],
            ["",
             ".monaco-workbench.floating-panels:is(<css-classes>):not(.modern-ui-compact) {",
             f"\t--modern-ui-floating-card-margin: {gap}px;",
             f"\t--modern-ui-floating-card-outer-margin: {gap}px;",
             f"\t--modern-ui-floating-card-statusbar-margin: {gap}px;",
             "}"]),
        "layout.ts": (
            [imp_layout + " } from '../services/layout/browser/layoutService.js';"],
            [imp_layout + ", getFloatingPanelMargin } from '../services/layout/browser/layoutService.js';",
             "",
             "\t\tlet floatingGap = getFloatingPanelMargin(this);",
             "\t\tthis._register(this.themeService.onDidColorThemeChange(() => {",
             "\t\t\tconst gap = getFloatingPanelMargin(this);",
             "\t\t\tif (gap !== floatingGap) {",
             "\t\t\t\tfloatingGap = gap;",
             "\t\t\t\tif (this.initialized && this.isFloatingPanelsEnabled()) {",
             "\t\t\t\t\tqueueMicrotask(() => {",
             "\t\t\t\t\t\tif (!this.disposed) {",
             "\t\t\t\t\t\t\tthis.workbenchGrid.layout(this._mainContainerDimension.width, this._mainContainerDimension.height, 1, 1);",
             "\t\t\t\t\t\t\tthis.layout();",
             "\t\t\t\t\t\t}", "\t\t\t\t\t});",
             "\t\t\t\t}", "\t\t\t}", "\t\t}));"]),
        "activitybarPart.ts": (
            [],
            ["\tprivate floatingGap = getFloatingPanelMargin(this.layoutService);",
             "\tprotected override onThemeChange(theme: IColorTheme): void {",
             "\t\tsuper.onThemeChange(theme);",
             "\t\tconst gap = getFloatingPanelMargin(this.layoutService);",
             "\t\tif (gap !== this.floatingGap) {",
             "\t\t\tthis.floatingGap = gap;",
             "\t\t\tif (this.layoutService.isFloatingPanelsEnabled()) {",
             "\t\t\t\tthis._onDidChange.fire(undefined);",
             "\t\t\t}",
             "\t\t}", "\t}", ""]),
        "themeService.ts": ([], ["\t\tfloatingGap?: number;"]),
        "contrib/splash/browser/partsSplash.ts": (
            [imp_splash.replace("{}", "")],
            [imp_splash.replace("{}", "getFloatingPanelMargin, "),
             "\t\t\t\tfloatingGap: getFloatingPanelMargin(this._layoutService),"]),
        "electron-browser/workbench/partsSplash.ts": (
            [f"\t\tfloatingMargin: compact ? 0 : {up},", f"\t\tfloatingOuterMargin: compact ? 0 : {up},"],
            [f"\tconst gap = typeof layoutInfo.floatingGap === 'number' ? layoutInfo.floatingGap : {up};",
             "\t\tfloatingMargin: compact ? 0 : gap,", "\t\tfloatingOuterMargin: compact ? 0 : gap,"]),
    }

    def key(rel):
        hits = [k for k in expect if rel.endswith("/" + k)]
        assert len(hits) == 1, f"هدفُ المُرقِّع {rel} لا يقابل موضعًا واحدًا من التصميم ({hits})"
        return hits[0]
    rels = [rel for rel, _m, _e in mod.FILES]
    assert sorted(key(r) for r in rels) == sorted(expect), f"أهدافُ المُرقِّع {rels} لا المواضعُ السبعة"
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")

    def run(tree, rels_):
        before_ = {}
        for rel in rels_:
            src, dst = os.path.join(snap, *rel.split("/")), os.path.join(tree, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            before_[rel] = _read(src)
        return before_, subprocess.run([sys.executable, "-B", patcher, tree], capture_output=True,
                                       text=True, encoding="utf-8", errors="replace")
    tmp = tempfile.mkdtemp(prefix="mihrab-gap-")
    try:
        before, r = run(tmp, rels)
        assert r.returncode == 0, f"المُرقِّعُ خرج {r.returncode} على اللقطة: {(r.stderr or r.stdout).strip()[:300]}"
        after = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # الأصنافُ التي كتبها المُرقِّع = ما تشتقّه الاختباراتُ من package.json (لا قائمتان تتباعدان).
    m = re.search(r"MIHRAB_FLOATING_GAP_THEME_CLASSES: readonly string\[\] = \[([^\]]*)\];",
                  after[next(r_ for r_ in rels if r_.endswith("layoutService.ts"))])
    assert m, "قائمةُ أصناف السمات غائبةٌ من layoutService.ts"
    written = re.findall(r"'([^']+)'", m.group(1))
    assert sorted(written) == classes, f"أصنافُ المُرقِّع {written} لا أصنافُ سمتَي الزجاج {classes}"
    subst = {"<classes>": m.group(1), "<css-classes>": ", ".join("." + c for c in written)}

    for rel in rels:
        want_del, want_add = expect[key(rel)]
        want_add = [a.replace("<classes>", subst["<classes>"]).replace("<css-classes>", subst["<css-classes>"])
                    for a in want_add]
        diff = list(difflib.unified_diff(before[rel].splitlines(), after[rel].splitlines(), n=0, lineterm=""))
        dels = [d[1:] for d in diff if d.startswith("-") and not d.startswith("---")]
        adds = [d[1:] for d in diff if d.startswith("+") and not d.startswith("+++")]
        # التعليقُ سطرٌ يبدأ بـ`//` أو `/*` (كلُّ تعليقٍ مُدرَجٍ سطرٌ واحدٌ أو سطورُ `//`)، أو ذيلٌ `// mihrab-theme-gap…`
        # بعد شيفرة يُقصّ قبل المقارنة. والأقواسُ تُقارَن كسائر السطور (مراجعةُ الشيفرة: كان إسقاطُها يُرخي الحارس).
        code = [re.sub(r"\s*// " + re.escape(mod.MARK) + r".*$", "", a) for a in adds
                if not a.strip().startswith(("//", "/*"))]
        # والسطرُ الفارغُ لا يُقارَن، والقوسُ الوحيدُ يُقارَن **عددًا ونوعًا** لا موضعًا: موضعُهما في الفرق يتبع محاذاةَ
        # difflib بين أقواسٍ متطابقة لا الرقعة (قِيس: قوسُ كتلة CSS المضافة يُحاذى قبلها). فقوسٌ ناقصٌ أو زائدٌ يُمسَك.
        def norm(xs):
            braces = ("}", "}));", "});")
            return ([x for x in xs if x.strip() and x.strip() not in braces],
                    sorted(x.strip() for x in xs if x.strip() in braces))
        assert norm(dels) == norm(want_del), f"{rel}: حُذف {dels} لا {want_del}"
        assert norm(code) == norm(want_add), f"{rel}: أُضيف {code} لا {want_add}"
        bad = [a for a in adds if not a.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"

    # شجرةٌ مُرقَّعةٌ بالصيغة القديمة (القسم 2: ثابتٌ ‎10‎ لكلّ السمات) تُرفَض لا تُتخطّى (مراجعةُ الشيفرة).
    tmp = tempfile.mkdtemp(prefix="mihrab-gap-old-")
    try:
        lsvc_rel = next(r_ for r_ in rels if r_.endswith("layoutService.ts"))
        _b, _r = run(tmp, rels)
        path = os.path.join(tmp, *lsvc_rel.split("/"))
        shutil.copyfile(os.path.join(snap, *lsvc_rel.split("/")), path)
        with open(path, "a", encoding="utf-8", newline="") as f:
            f.write("\n// " + mod.OLD_MARK + ": old\n")
        for rel in rels:  # البقيّةُ نظيفة
            if rel != lsvc_rel:
                shutil.copyfile(os.path.join(snap, *rel.split("/")), os.path.join(tmp, *rel.split("/")))
        r = subprocess.run([sys.executable, "-B", patcher, tmp], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        assert r.returncode != 0 and "الصيغة القديمة" in (r.stderr + r.stdout), (
            "شجرةٌ بوسم الرقعة القديمة لم تُرفَض — تبقى الفجوةُ ‎10‎ في كلّ السمات صامتةً")
        untouched = [rel for rel in rels if rel != lsvc_rel
                     and mod.MARK in _read(os.path.join(tmp, *rel.split("/")))]
        assert not untouched, f"رُفضت الشجرةُ بعد أن كُتب في {untouched} — نصفُ رقعة"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
