# -*- coding: utf-8 -*-
"""مساعدُ حرّاس الزجاج: بوّابةُ السمتين في الورقة، وحاويةُ الشريط غير النشط والمؤشّرُ على زرّ، والقيمُ التي يقيسها
حارسُ التباين مقروءةً من `patches/mihrab-glass.css`. يقرؤها حارسُ الورقة (‏`patches/mihrab_glass_css.py`)،
ويقرأ `_glass_values` و`_MENU_FG_DEFAULT` منها حارسا لون التطبيق ومظهر الزجاج (‏`extensions/mihrab_welcome/accent_color_js.py`).

منقولٌ من card.py وcss_layer.py كما هو [TST-04]. و`patched(_glass_values=…)` يبدّل الاسمَ في كلِّ وحدةٍ تحمله.
"""
import re

from lint_checks._css import (
    _css_decls, _css_rules_any_depth, _glass_body, _glass_theme_classes, _has_class, _split_selector_list, _strip_not)
from lint_checks._framework import M


# بوّابةُ السمتين كما في الورقة — ما بعدها من المحدِّد يُقارَن بعينه.
_GLASS_GATE = (".monaco-workbench.floating-panels.modern-ui-frosted-glass:is(.mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json, "
               ".mihrab-mihrab-themes-themes-mihrab-light-color-theme-json)")


# ‏٧أ: شريطُ النافذة غير النشطة والمؤشّرُ على زرٍّ من أزرارها — التعتيمُ فيه ينتقل من الحاوية إلى ما فيها.
_INACTIVE_BUTTON_HOVER = (".part.titlebar.mihrab-titlebar-card.inactive:not(.menubar-focused)"
                          ":has(> .titlebar-container > .titlebar-right > .window-controls-container > .window-icon:hover)")


# وحاويتُها بمحدِّدها كاملًا (البوّابةُ وشروطُ أزرار النافذة المرسومة)، لحارس سياق التكديس.
_INACTIVE_BUTTON_HOVER_TC = (_GLASS_GATE + ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web) "
                             + _INACTIVE_BUTTON_HOVER + " > .titlebar-container")


def _glow_inactive(body):
    """توهّجُ النافذة غير النشطة: ما تضبطه قاعدةُ ‏`:has(.part.titlebar.inactive)` (أخفضُ من النشط — يحرسه فحصُ الورقة)."""
    for sel, decls in _css_rules_any_depth(body):
        if ".part.titlebar.inactive" in sel and "--mihrab-glow-teal" in decls:
            pct = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", decls).group(1)) / 100
            return {"teal_inactive": pct("--mihrab-glow-teal"), "bottom_inactive": pct("--mihrab-glow-bottom")}
    raise AssertionError("لا قاعدةَ لتوهّج النافذة غير النشطة في الورقة — الحارسُ لا يدري ما يقيس")


def _glass_values():
    """القيمُ التي يقيسها حارسُ التباين، مقروءةً من الورقة: الكثافةُ الدنيا، والتوهّجان، وكثافةُ الرأس،
    واللمعةُ لكلّ سمة (تعريفُها العامّ، وما تتجاوزه قاعدةٌ تخصّ سمةً بعينها)."""
    body = _glass_body()

    def pct(var, text=body):
        return float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", text).group(1)) / 100

    classes = _glass_theme_classes()
    sheen = {}
    for fn, cls in classes.items():
        # القواعدُ التي تعرّف اللمعةَ متساويةُ التخصيص (‏`:is()` يأخذ تخصيصَ أخصِّ أعضائه = صنفٌ واحد)،
        # فيغلب **آخرُها في المصدر** كما في المتصفّح — لا «الخاصّةُ بالسمة» أينما كانت (مراجعةُ الاختبارات: نقلُ
        # قاعدة الداكنة قبل العامّة كان يمرّ والمرسومُ ‎16%‎). وتُقاس ذروتا اللمعة معًا: العلويّةُ والسفليّة.
        vals = {}
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if not _has_class(positive, cls):
                continue
            # على القشرة نفسِها وحدَها: هناك يُحسَب المتغيّرُ المرسومُ ويُورَث، وتعريفٌ على عنصرٍ سليلٍ لا
            # يغيّره (مراجعةُ الاختبارات: قاعدةٌ على ‏`.part` كانت تُقرَأ قيمةً للسمة).
            if re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                continue
            for edge in ("top", "bottom"):
                var = "--mihrab-glass-sheen-" + edge
                if var in decls:
                    vals[edge] = pct(var, decls)
        assert set(vals) == {"top", "bottom"}, f"لا لمعةَ كاملةً معرَّفةً لـ{fn} في {M.GLASS_CSS}: {vals}"
        sheen[fn] = max(vals.values())
    # التشبيعُ لكلّ سمة (أخفُّ في الفاتحة — مراجعةُ التجربة)، من متغيّره، وكلُّ ‏backdrop-filter يشبّع به وحده.
    sat = {}
    for fn, cls in classes.items():
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()) \
                    and "--mihrab-glass-saturate" in decls:
                sat[fn] = pct("--mihrab-glass-saturate", decls)
        assert fn in sat, f"لا ‏--mihrab-glass-saturate لـ{fn} في {M.GLASS_CSS}"
    # والفاتحةُ لا تتشبّع أكثرَ من الداكنة: التشبيعُ فوق قشرةٍ فاتحةٍ يلوّن البطاقةَ أضعافَ ما يفعل فوق داكنة،
    # فتصير شجرةُ الملفّات لوحةً ملوّنةً بجوار الكود والسمتان لا تبدوان عائلةً واحدة (مراجعةُ التجربة).
    # (التباينُ وحدَه لا يمسك هذا: النصُّ الداكنُ يبقى مقروءًا فوق زجاجٍ أشدَّ لونًا.)
    light = [fn for fn in sat if "light" in fn]
    dark = [fn for fn in sat if "dark" in fn]
    assert all(sat[l] <= min(sat[d] for d in dark) for l in light), (
        f"تشبيعُ الفاتحة أشدُّ من الداكنة في {M.GLASS_CSS}: {sat}")
    for f in re.findall(r"backdrop-filter\s*:([^;]+);", body):
        assert "saturate(" not in f or "saturate(var(--mihrab-glass-saturate))" in f, (
            f"تمويهٌ يشبّع بغير --mihrab-glass-saturate: {f.strip()} — حارسُ التباين يقيس المتغيّرَ وحده")
    # وطبقاتُ البطاقات تموِّه بمتغيّرها وحدَه، وهو ‎≥20px‎: نموذجُ التباين «متشائمٌ» على افتراض أنّ التمويهَ يمحو
    # تفاصيلَ ما خلف البطاقة (حدودَ التوهّج وما يُرسَم خلفها)، وتمويهٌ ضعيفٌ (‏2px) أو صفريٌّ لا يكشفه حارسٌ ولا بكسلُ الفاتحة الخافت
    # (مراجعةُ الاختبارات Lh/Lg).
    blur = re.search(r"--mihrab-glass-blur\s*:\s*(\d+(?:\.\d+)?)px", body)
    assert blur and float(blur.group(1)) >= 20, f"--mihrab-glass-blur دون ‎20px‎ أو غيرُ معرَّف: {blur and blur.group(0)}"
    # المستثنى قاعدةُ القسم ٧أ وحدها: تطفئ التمويهَ في النافذة غير النشطة والمؤشّرُ على زرّ، وهناك لا يموّه أصلًا — الحاويةُ
    # المعتَّمة جذرُ خلفيّة، فيرى التمويهُ لا شيء (قِيس: الشريطُ بالتمويه وبلا تمويهٍ متطابق)؛ فإطفاؤه يُبقي ما يُرى لا يغيّره.
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            only_hover = all(" ".join(x.split()).startswith(_INACTIVE_BUTTON_HOVER_TC) for x in _split_selector_list(sel))
            if only_hover and dict(_css_decls(decls)) == {"backdrop-filter": "none"}:
                continue
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter":
                    assert value == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
                        f"طبقةُ بطاقةٍ تموِّه بغير متغيّرَي الورقة («{sel[-50:]}»): {value}")
    # وحبّةُ شريط العنوان (القسم ٧) أخفُّ من البطاقات بنسبةٍ مكتوبة: معادلتُها بنصّها، ويُقاس نصُّ الشريط فوقها.
    tb = " ".join(re.search(r"--mihrab-glass-titlebar\s*:\s*([^;]+);", body).group(1).split())
    assert tb == "color-mix(in srgb, var(--vscode-sideBar-background) var(--mihrab-glass-titlebar-tint), transparent)", (
        f"--mihrab-glass-titlebar ليس بالصيغة المقيسة: «{tb}»")
    tb_tint = re.fullmatch(r"calc\(var\(--mihrab-glass-tint\) - (\d+(?:\.\d+)?)%\)",
                           " ".join(re.search(r"--mihrab-glass-titlebar-tint\s*:\s*([^;]+);", body).group(1).split()))
    assert tb_tint, "--mihrab-glass-titlebar-tint ليس «كثافةَ البطاقات ناقصَ نسبة» — الحارسُ لا يدري ما يقيس"
    return {"tint": pct("--mihrab-glass-tint-base"), "teal": pct("--mihrab-glow-teal"),
            "titlebar_off": float(tb_tint.group(1)) / 100, **_glow_inactive(body),
            "bottom": pct("--mihrab-glow-bottom"), "header": pct("--mihrab-glass-header-tint"), "sheen": sheen,
            "saturate": sat}


# ألوانُ القائمة الافتراضيّة في المنبع حين لا تكتبها السمة (‏colors/menuColors.ts ← inputColors.ts):
# ‏menu.background ← dropdown.background، و‏menu.foreground ← dropdown.foreground (‏#F0F0F0 داكنًا، و`foreground` فاتحًا).
_MENU_FG_DEFAULT = {"vs-dark": "#F0F0F0"}
