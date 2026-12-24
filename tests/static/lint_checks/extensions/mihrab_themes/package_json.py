# -*- coding: utf-8 -*-
"""فحوصُ بيان سمات محراب `extensions/mihrab-themes/package.json`: السماتُ الأربعُ مُسهَمةٌ بعقدٍ تامّ وملفٍّ صالح،
والسمةُ الافتراضيّةُ والسماتُ المفضَّلةُ لكلّ وضعِ نظامٍ تُطابق labels السمات حرفًا [L0-8].

منقولٌ كما هو من نقطة الدخول [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_themes.package_json` (ثانية)،
و`--where extensions/mihrab-themes/package.json` يسرده.
"""
import json
import os

from lint_checks._framework import ROOT, check


# ───────────── L0-8: سماتُ محراب ─────────────
@check("سماتُ محراب: JSON صالح، ومُسهَمة، وإحداها الافتراضيّة",
       subject="extensions/mihrab-themes/package.json", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-light-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json"])
def _themes():
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    if not os.path.isdir(ext):
        return  # لا إضافة سمات في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    contrib = pkg.get("contributes", {})
    themes = contrib.get("themes", [])
    assert len(themes) >= 2, f"متوقّع سمتان فأكثر (داكنة وفاتحة على الأقلّ)، وُجد {len(themes)}"
    # الافتراضيّة يجب أن تساوي أحد الـlabels فعلًا (خطأ مطبعيّ ⇒ VS Code يسقط للأساس صامتًا).
    default = contrib.get("configurationDefaults", {}).get("workbench.colorTheme")
    labels = {t.get("label") for t in themes}
    assert default in labels, f"السمة الافتراضيّة «{default}» ليست من labels السمات {labels}"
    # ── السمات المفضَّلة لكلّ وضع نظام — **الوصلة التي بدونها تصير سمتا التباين العالي حبرًا
    # على ورق.** ‏`window.autoDetectHighContrast` مفعَّل افتراضًا؛ فحين يكون نظام التشغيل في
    # وضع التباين العالي، يبدّل VS Code إلى `workbench.preferredHighContrastColorTheme`
    # لا إلى `workbench.colorTheme`. وافتراض ذلك المفتاح هو ثابت المنبع
    # ‏`ThemeSettingDefaults.COLOR_THEME_HC_DARK = 'Default High Contrast'`. أي أنّ **أحوج
    # المستخدمين إلى تصميم مقصود كان يُنقَل تلقائيًّا خارج سمات محراب** — وهو عين الفجوة
    # التي بُنيت سمتا hcDark/hcLight لسدّها. والأمر نفسه لـautoDetectColorScheme (داكن/فاتح).
    # كلّ قيمة تُطابَق بالـlabel: خطأ مطبعيّ ⇒ VS Code يسقط للأساس **صامتًا** بلا خطأ.
    UI_THEME_OF = {"vs-dark": "workbench.preferredDarkColorTheme",
                   "vs": "workbench.preferredLightColorTheme",
                   "hc-black": "workbench.preferredHighContrastColorTheme",
                   "hc-light": "workbench.preferredHighContrastLightColorTheme"}
    defaults = contrib.get("configurationDefaults", {})
    for t in themes:
        key = UI_THEME_OF.get(t.get("uiTheme"))
        if not key:
            continue
        assert defaults.get(key) == t["label"], (
            f"‏`{key}` = «{defaults.get(key)}» لا «{t['label']}» — عند تبديل النظام إلى هذا "
            f"الوضع يخرج المستخدم من سمات محراب إلى سمة المنبع العامّة")
    for t in themes:
        assert t.get("label") and t.get("uiTheme") and t.get("path"), f"عقد سمة ناقص: {t}"
        tp = os.path.join(ext, *t["path"].lstrip("./").split("/"))
        assert os.path.isfile(tp), f"ملفّ سمة مفقود: {t['path']}"
        td = json.load(open(tp, encoding="utf-8"))
        assert td.get("name"), f"سمة بلا name: {t['path']}"
        # أنواع سمات VS Code الأربعة (dark/light + نظيراهما عاليا التباين).
        assert td.get("type") in ("dark", "light", "hcDark", "hcLight"),             f"type غير صالح في {t['path']}"
        assert td.get("colors") and td.get("tokenColors"), f"بلا colors/tokenColors: {t['path']}"
