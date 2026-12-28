#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: «زيادة التباين» على ماك تختار سمةً عاليةً من عائلة سمة المستخدم، مرّةً واحدة، وأدواتُ النظام بلون السمة
الظاهرة [T171 · T336 · T337] — الطبقة 3.

## المشكلة (قيست، لا استُنتِجت)

افتراضُ محراب على ويندوز وماك ‏`window.systemColorTheme: auto` (‏build/patch_window_backdrop.py: زجاجُ النظام بوضع السمة).
وعلى ماك يقرأ المنبعُ ‏`getColorScheme` الداكنَ من ‏`shouldUseDarkColors`، وهو تابعٌ لـ`themeSource` الذي يكتبه ‏`auto` من السمة. فالمقروءُ
هو المكتوب، ومنه ثلاثةُ أعطال:

- **تبديلان [T171].** ‏`auto` في المنبع يضع السماتِ العاليةَ في ‏`system`: السمةُ داكنةٌ والنظامُ فاتح، فتصير السمةُ «عالية التباين
  الداكنة»، وحفظُها يقلب الوضعَ إلى وضع النظام، فتصير الفاتحة. قِيس على ماك 15.8.3 و26 (التشغيل 51010626891): بعد ‎250ms‎
  (‎550ms‎ على 26).
- **أدواتُ النظام بلون عائلةٍ أخرى [T337].** مَن اختار سمةً عاديّةً فاتحة و«زيادةُ التباين» مفعَّلة، بقيت الحواراتُ والقوائمُ داكنة:
  ‏`auto` يقدّم السمةَ التي يقترحها النظام على المحفوظة. وتقديمُ المحفوظة وحدَه يقلب المقروء، فيعيد المنبعُ سمةً عاليةً ويُلغى الاختيار.
- **الإقلاعُ و«زيادةُ التباين» مفعَّلة [T336].** لم يُكتب ‏`themeSource` من السمة بعد، فيُقرأ مظهرُ النظام، وتُختار العاليةُ
  به لا بعائلة سمة المستخدم.

## ما يتغيّر

في ‏`auto` وحده، وبلا ‏`window.autoDetectColorScheme`، وما دام ‏`window.autoDetectHighContrast` مفعَّلًا (الافتراض):

- عائلةُ التباين العالي على ماك تُحفظ حين يُفعَّل الخيار (من السمة المحفوظة)، ويقرؤها ‏`getColorScheme` بدل ‏`themeSource`، ما دام مفعَّلًا.
  وتُحفظ مع السمة في الحالة، فيقرؤها الإقلاعُ التالي. وأوّلُ تشغيلٍ بلا سمةٍ محفوظة يتبع مظهرَ النظام كالمنبع.
- ‏`themeSource` من السمة المحفوظة أوّلًا، والعاليةُ الداكنة ‏`dark` والفاتحةُ ‏`light`. فأدواتُ النظام بلون السمة الظاهرة، ولا حلقةَ لأنّ
  المقروءَ لم يعد المكتوب.

و`default` و`light` و`dark` الصريحةُ كالمنبع. وعلى ويندوز يُقرأ داكنُ التباين العالي من ‏`shouldUseInvertedColorScheme`، فلا حلقةَ أصلًا
(قِيس محلّيًّا بالمحاكاة نفسها: تبديلٌ واحد)؛ وتتغيّر هناك ألوانُ أدوات النظام وحدها،
وتتبع السمةَ المحفوظة (من الشيفرة، لم يُقَس).

## الحدود

في ‏`auto` لا تتبع العائلةُ مظهرَ النظام ما دام الخيارُ مفعَّلًا: مَن قلب النظامَ من داكنٍ إلى فاتحٍ بقيت سمتُه. ومن أراد مظهرَ النظام
فـ`default` أو ‏`window.autoDetectColorScheme`.

ومَن اختار سمةً عاديّةً والخيارُ مفعَّل رأى عند كلّ إقلاعٍ خلفيّةَ التباين العالي لحظةً قبل الواجهة، كالمنبع: شاشةُ البداية (‏workbench.ts) لا ترسم
بسمةٍ محفوظةٍ من خارج العائلة التي يقترحها النظام (من الشيفرة).

كلُّ موضعٍ يقع مرّةً واحدةً بنصّه، وإلّا يفشل البناء. idempotent عبر الوسم mihrab-hc-system-theme. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_hc_system_theme.py <مسار themeMainServiceImpl.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-hc-system-theme"

# (وصفُ الموضع، نصُّه في المنبع، بديلُه). كلُّ بديلٍ يحوي نصَّ المنبع كلَّه إلّا ما يُذكر. وتعليقاتُ الملفّ ASCII كأخواتها: تبقى صالحةً إن
# رُفع الإصلاحُ إلى المنبع.
_FAMILY = "this.mihrabUpdateHighContrastFamily();\n"
EDITS = (
    ("مفتاحُ الحالة",
     "const THEME_BG_STORAGE_KEY = 'themeBackground';\n",
     "const THEME_BG_STORAGE_KEY = 'themeBackground';\n"
     "const THEME_HC_DARK_STORAGE_KEY = 'themeHighContrastDark'; /* " + MARK + " */\n"),
    ("حقلُ العائلة",
     "\treadonly onDidChangeColorScheme = this._onDidChangeColorScheme.event;\n",
     "\treadonly onDidChangeColorScheme = this._onDidChangeColorScheme.event;\n"
     "\n"
     "\t// Mihrab [T171, T336, T337]: on macOS `dark` is read back from themeSource, which `auto` writes from the theme. While Increase\n"
     "\t// Contrast is on, the family it selected is kept here: themeSource can then follow the theme without switching it again.\n"
     "\tprivate mihrabHighContrastDark: boolean | undefined;\n"),
    ("إعداداتُ المظهر",  # يبدّل السطر: يضيف اكتشافَ التباين
     "e.affectsConfiguration(Setting.DETECT_COLOR_SCHEME.key)) {\n",
     "e.affectsConfiguration(Setting.DETECT_COLOR_SCHEME.key) || e.affectsConfiguration(Setting.DETECT_HC.key)) {\n"),
    ("تغيّرُ الإعداد",
     "\t\t\t\t\tthis.updateSystemColorTheme();\n",
     "\t\t\t\t\t" + _FAMILY + "\t\t\t\t\tthis.updateSystemColorTheme();\n"),
    ("الإقلاع",
     "\t\t}\n\t\tthis.updateSystemColorTheme();\n",
     "\t\t}\n\t\t" + _FAMILY + "\t\tthis.updateSystemColorTheme();\n"),
    ("تغيّرُ مظهر النظام",
     "(electron.nativeTheme, 'updated')(() => {\n",
     "(electron.nativeTheme, 'updated')(() => {\n\t\t\t" + _FAMILY),
    ("الدالّة",
     "\tprivate updateSystemColorTheme(): void {\n",
     "\tprivate mihrabUpdateHighContrastFamily(): void {\n"
     "\t\tconst highContrast = isMacintosh && (electron.nativeTheme.shouldUseInvertedColorScheme || electron.nativeTheme.shouldUseHighContrastColors);\n"
     "\t\tif (!highContrast || !Setting.DETECT_HC.getValue(this.configurationService) || this.isAutoDetectColorScheme() || Setting.SYSTEM_COLOR_THEME.getValue(this.configurationService) !== 'auto') {\n"
     "\t\t\tthis.mihrabHighContrastDark = undefined;\n"
     "\t\t} else if (this.mihrabHighContrastDark === undefined) {\n"
     "\t\t\tconst stored = this.stateService.getItem<string>(THEME_STORAGE_KEY) ? this.getStoredBaseTheme() : undefined;\n"
     "\t\t\tthis.mihrabHighContrastDark = this.stateService.getItem<boolean>(THEME_HC_DARK_STORAGE_KEY)\n"
     "\t\t\t\t?? (stored ? stored === ThemeTypeSelector.VS_DARK || stored === ThemeTypeSelector.HC_BLACK : electron.nativeTheme.shouldUseDarkColors);\n"
     "\t\t}\n"
     "\t}\n"
     "\n"
     "\tprivate updateSystemColorTheme(): void {\n"),
    ("السمةُ التي يتبعها auto",  # يبدّل السطر: المحفوظةُ قبل المقترحة
     "\t\t\t\t\tswitch (this.getPreferredBaseTheme() ?? this.getStoredBaseTheme()) {\n",
     "\t\t\t\t\t// Mihrab [T337]: the theme in use, not the one the system prefers.\n"
     "\t\t\t\t\tswitch (this.stateService.getItem<string>(THEME_STORAGE_KEY) ? this.getStoredBaseTheme() : this.getPreferredBaseTheme() ?? this.getStoredBaseTheme()) {\n"),
    ("السماتُ العالية في auto",
     "\t\t\t\t\t\tcase ThemeTypeSelector.VS_DARK: electron.nativeTheme.themeSource = 'dark'; break;\n"
     "\t\t\t\t\t\tdefault: electron.nativeTheme.themeSource = 'system';\n",
     "\t\t\t\t\t\tcase ThemeTypeSelector.VS_DARK: electron.nativeTheme.themeSource = 'dark'; break;\n"
     "\t\t\t\t\t\tcase ThemeTypeSelector.HC_BLACK: electron.nativeTheme.themeSource = 'dark'; break;\n"
     "\t\t\t\t\t\tcase ThemeTypeSelector.HC_LIGHT: electron.nativeTheme.themeSource = 'light'; break;\n"
     "\t\t\t\t\t\tdefault: electron.nativeTheme.themeSource = 'system';\n"),
    ("داكنُ التباين العالي على ماك",  # يبدّل السطر: العائلةُ المحفوظةُ قبل المقروء من themeSource
     "\t\t\t\treturn { dark: electron.nativeTheme.shouldUseDarkColors, highContrast: true };\n",
     "\t\t\t\treturn { dark: this.mihrabHighContrastDark ?? electron.nativeTheme.shouldUseDarkColors, highContrast: true };\n"),
    ("حفظُ السمة",
     "\t\t\t{ key: THEME_BG_STORAGE_KEY, data: splash.colorInfo.background },\n",
     "\t\t\t{ key: THEME_BG_STORAGE_KEY, data: splash.colorInfo.background },\n"
     "\t\t\t{ key: THEME_HC_DARK_STORAGE_KEY, data: this.mihrabHighContrastDark }, // undefined removes it\n"),
)


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_hc_system_theme.py <مسار themeMainServiceImpl.ts>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1

    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0

    nl = "\r\n" if "\r\n" in text else "\n"
    for what, old, new in EDITS:
        old, new = old.replace("\n", nl), new.replace("\n", nl)
        n = text.count(old)
        if n != 1:
            print(f"⚠️ {what}: «{old.strip()[:70]}» وقع {n} مرّةً لا مرّةً واحدة في themeMainServiceImpl.ts — تغيّر المنبع.", file=sys.stderr)
            return 1
        text = text.replace(old, new, 1)

    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1

    print("✅ رُقِّع themeMainServiceImpl.ts (عائلةُ التباين العالي محفوظة، وأدواتُ النظام بلون السمة الظاهرة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
