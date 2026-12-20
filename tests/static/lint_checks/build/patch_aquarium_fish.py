# -*- coding: utf-8 -*-
"""فحصُ `build/patch_aquarium_fish.py` ومعه `build/patch_aquarium_water.py` [BR-10]: المرقِّعان في الخطّة، ولونا شعار
التطبيق فوق ‎3:1‎ على خلفيّتَي سمتَي محراب، ويُلوِّنان لقطتَي السمك والماء، وتشغيلُهما الثاني لا يغيّر شيئًا.
الموضوعُ مرقِّعُ السمك، ومرقِّعُ الماء مرجعٌ يُعلَن في `reads`.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_aquarium_fish` (ثوانٍ)،
و`--where build/patch_aquarium_fish.py` يسرده.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._aquarium import _aquarium_colours, _rgb3
from lint_checks._contrast import _contrast
from lint_checks._framework import B, M, ROOT, _read, check
from lint_checks._patchers import _patcher_module


# ── سمكُ الحوض وماؤه [BR-10] (من نقطة الدخول)
_AQUARIUM_FISH_PATCHER = "build/patch_aquarium_fish.py"


_AQUARIUM_FISH_TARGET = "src/vs/sessions/contrib/aquarium/browser/fish.ts"


_AQUARIUM_WATER_PATCHER = "build/patch_aquarium_water.py"


_AQUARIUM_WATER_TARGET = "src/vs/sessions/contrib/aquarium/browser/media/aquarium.css"


# شعارُ التطبيق الذي يُؤخذ منه لونا السمك: خطُّ القوس ومِلءُ المؤشّر.
_AQUARIUM_LOGO = "assets/branding/workbench/mihrab-appicon.svg"


_AQUARIUM_THEMES = ("extensions/mihrab-themes/themes/mihrab-dark-color-theme.json",
                    "extensions/mihrab-themes/themes/mihrab-light-color-theme.json")


# ألوانُ قنوات VS Code في الحوض (أزرق Stable، وأخضر Insiders، وبرتقاليّ Exploration، وبنفسجيُّ الماء) بأيّ صيغة.
_AQUARIUM_VSCODE = ((0, 122, 204), (36, 191, 165), (224, 79, 0), (188, 63, 188))


def _aquarium_errors(fish, water):
    """أخطاءُ ملفَّين مرقَّعين: أنواعُ السمك الثلاثة بلونَي الشعار، والماءُ ووهجاه بهما، ولا لونَ من ألوان القنوات باقٍ."""
    errs = []
    teal, gold = B.BRANDING_AQUARIUM_TEAL, B.BRANDING_AQUARIUM_GOLD
    for sp, c in (("Stable", teal), ("Insiders", gold), ("Exploration", teal)):
        n = len(re.findall(rf"\[FishSpecies\.{sp}\]: '{re.escape(c)}',", fish, re.I))
        if n != 1:
            errs.append(f"‏FishSpecies.{sp} بـ{c}: {n} لا 1")
    t, g = (", ".join(map(str, _rgb3(c))) for c in (teal, gold))
    css = re.sub(r"\s+", " ", water)
    for want in (f"rgba({t}, 0.06) 0%", f"rgba({t}, 0.05) 55%", f"rgba({g}, 0.04) 100%",
                 f"rgba({t}, 0.10), rgba({t}, 0.05) 35%", f"rgba({g}, 0.08), rgba({g}, 0.04) 35%"):
        if css.count(want) != 1:
            errs.append(f"«{want}» في الماء: {css.count(want)} لا 1")
    for label, text in (("السمك", fish), ("الماء", water)):
        left = sorted(set(_aquarium_colours(text)) & set(_AQUARIUM_VSCODE))
        if left:
            errs.append(f"لونُ قنوات VS Code باقٍ في {label}: {left}")
    return errs


@check("سمكُ «الحوض» في نافذة الوكلاء وماؤه [BR-10]: المرقِّعان في الخطّة، ولونا شعار التطبيق فوق ‎3:1‎، ويُلوِّنان اللقطة، ومرّتين كمرّة",
       subject="build/patch_aquarium_fish.py", reads=["patches/manifest.py", "assets/branding/manifest.py", "build/patch_aquarium_water.py", "tests/bundle/check_injected.py", "assets/branding/workbench/mihrab-appicon.svg", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "tests/apply/snapshot/src/vs/sessions/contrib/aquarium/browser/fish.ts", "tests/apply/snapshot/src/vs/sessions/contrib/aquarium/browser/media/aquarium.css"])
def _aquarium_wired():
    import tempfile
    for step in (("patcher", _AQUARIUM_FISH_PATCHER, _AQUARIUM_FISH_TARGET),
                 ("patcher", _AQUARIUM_WATER_PATCHER, _AQUARIUM_WATER_TARGET)):
        assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — سمكُ الحوض بألوان VS Code [BR-10]"
    teal, gold = B.BRANDING_AQUARIUM_TEAL, B.BRANDING_AQUARIUM_GOLD
    # لونا الشعار نفسِه: خطُّ القوس ومِلءُ المؤشّر، لا لونان قريبان منهما.
    logo = _read(os.path.join(ROOT, *_AQUARIUM_LOGO.split("/")))
    strokes = {c.upper() for c in re.findall(r'stroke="(#[0-9A-Fa-f]{6})"', logo)}
    fills = {c.upper() for c in re.findall(r'fill="(#[0-9A-Fa-f]{6})"', logo)}
    assert teal.upper() in strokes and gold.upper() in fills, (
        f"BRANDING_AQUARIUM_TEAL/GOLD ({teal}, {gold}) ليسا خطَّ القوس {sorted(strokes)} ومِلءَ المؤشّر {sorted(fills)} في "
        f"{_AQUARIUM_LOGO} [BR-10]")
    # فوق ‎3:1‎ على خلفيّتَي المحرّر والشريط الجانبيّ في سمتَي محراب: لونان ثابتان لا يتبعان السمة، والحوضُ قد يقع فوق
    # أيٍّ منهما، فيُقاسان على الأربع (أضيقُها اليوم الذهبيُّ على شريط الفاتحة ‎3.14:1‎) [WCAG 1.4.11].
    for theme in _AQUARIUM_THEMES:
        theme_colors = json.loads(_read(os.path.join(ROOT, *theme.split("/"))))["colors"]
        for key in ("editor.background", "sideBar.background"):
            bg = theme_colors[key]
            for c in (teal, gold):
                assert _contrast(c, bg) >= 3, (
                    f"{c} على {key} {bg} ({theme.rsplit('/', 1)[-1]}): ‎{_contrast(c, bg):.2f}:1‎ دون ‎3:1‎ [BR-10]")
    fish_mod = _patcher_module(_AQUARIUM_FISH_PATCHER, "_mihrab_patch_aquarium_fish")
    water_mod = _patcher_module(_AQUARIUM_WATER_PATCHER, "_mihrab_patch_aquarium_water")
    for mod in (fish_mod, water_mod):
        assert mod.colors() == (teal, gold), f"المرقِّعُ لا يقرأ اللونين من BRANDING_AQUARIUM_TEAL/GOLD ({mod.colors()})"
    snap = {t: _read(os.path.join(ROOT, "tests", "apply", "snapshot", *t.split("/")))
            for t in (_AQUARIUM_FISH_TARGET, _AQUARIUM_WATER_TARGET)}
    assert _aquarium_errors(snap[_AQUARIUM_FISH_TARGET], snap[_AQUARIUM_WATER_TARGET]), \
        "اللقطةُ نفسُها تجتاز فحصَ الحوض المرقَّع — الفحصُ لا يعضّ"
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for patcher, target in ((_AQUARIUM_FISH_PATCHER, _AQUARIUM_FISH_TARGET),
                                (_AQUARIUM_WATER_PATCHER, _AQUARIUM_WATER_TARGET)):
            path = os.path.join(tmp, target.rsplit("/", 1)[-1])
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(snap[target])
            texts = []
            for _ in range(2):
                r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, patcher), path], capture_output=True)
                assert r.returncode == 0, f"{patcher} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}"
                texts.append(_read(path))
            assert texts[0] == texts[1], f"{patcher} غيّر الملفَّ في تشغيله الثاني — ليس idempotent"
            out[target] = texts[0]
    errs = _aquarium_errors(out[_AQUARIUM_FISH_TARGET], out[_AQUARIUM_WATER_TARGET])
    assert not errs, "الحوضُ المرقَّع [BR-10]: " + " · ".join(errs)
    # ما لم يُقرأ لا يُرقَّع: سطرٌ غائبٌ أو مكرّر، أو لونُ قناةٍ في موضعٍ آخر، يُفشل المرقِّعَ لا يُرقِّع نصفَه.
    fish, water = snap[_AQUARIUM_FISH_TARGET], snap[_AQUARIUM_WATER_TARGET]
    stable = "\t[FishSpecies.Stable]: '#007ACC',\n"
    glow = re.search(r"\tbackground: radial-gradient\(closest-side, rgba\(0, 122, 204[^\n]*\n", water).group(0)
    for label, mod, broken in (
            ("سطرُ نوعٍ غائب", fish_mod, fish.replace(stable, "", 1)),
            ("سطرُ نوعٍ مكرّر", fish_mod, fish.replace(stable, stable + stable, 1)),
            ("بلا SPECIES_COLOR", fish_mod, fish.replace("const SPECIES_COLOR", "const FISH_COLOR", 1)),
            ("لونُ قناةٍ في موضعٍ آخر من السمك", fish_mod, fish + "\nconst GLOW = 'rgba(0, 122, 204, 0.4)';\n"),
            ("لونُ قناةٍ سداسيٌّ بشفافيّة في السمك", fish_mod, fish + "\nconst GLOW = '#007ACC80';\n"),
            ("وهجٌ غائب", water_mod, water.replace(glow, "", 1)),
            ("وهجٌ مكرّر", water_mod, water.replace(glow, glow + glow, 1)),
            ("لونُ قناةٍ في قاعدةٍ أخرى من الماء", water_mod, water + "\n.x { color: #007acc80; }\n"),
            ("بنفسجيُّ الماء في قاعدةٍ أخرى", water_mod, water + "\n.x { color: rgb(188 63 188); }\n")):
        assert broken != (fish if mod is fish_mod else water), f"حالةُ «{label}» لم تغيّر اللقطة — تغيّر الملفُّ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"المرقِّعُ يرقّع ملفًّا فيه «{label}» بدل أن يفشل [BR-10]"
    # اللونان من colors() لا ثابتان في المرقِّعين: لونان آخران صالحان يبلغان مواضعَهما، وقيمةٌ ليست ‎#RRGGBB‎ تُفشلهما.
    for mod, text, reach in ((fish_mod, fish, lambda o: (o.count("'#123456'"), o.count("'#654321'")) == (2, 1)),
                             (water_mod, water, lambda o: (o.count("rgba(18, 52, 86,"), o.count("rgba(101, 67, 33,"))
                              == (4, 3))):
        saved = mod.colors
        try:
            mod.colors = lambda: ("#123456", "#654321")
            other, err = mod.patch(text)
            mod.colors = lambda: ("#123456", "gold")
            _t, bad = mod.patch(text)
        finally:
            mod.colors = saved
        assert not err and reach(other), f"{mod.__name__} لا يقرأ اللونين من colors() بمواضعهما ({err})"
        assert bad, f"{mod.__name__} يقبل لونًا ليس ‎#RRGGBB‎ بدل أن يفشل"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _aquarium_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لسمك الحوض في tests/bundle/check_injected.py [BR-10]"
