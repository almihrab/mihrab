#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: «زيادة التباين» على ماك تبدّل السمةَ مرّةً واحدة لا مرّتين [T171] — الطبقة 3.

## المشكلة (قيست، لا استُنتِجت)

افتراضُ محراب على ويندوز وماك ‏`window.systemColorTheme: auto` (‏build/patch_window_backdrop.py: زجاجُ النظام بوضع السمة).
و`auto` في ‏`updateSystemColorTheme` يجعل ‏`nativeTheme.themeSource` ‏`dark` للسمة الداكنة و`light` للفاتحة، وما سواهما ‏`system`.
وعلى ماك يقرأ ‏`getColorScheme` الداكنَ من ‏`shouldUseDarkColors`، وهو تابعٌ لـ`themeSource` نفسِه. فحين تُفعَّل «زيادة التباين»
والسمةُ داكنةٌ والنظامُ فاتح: الحدثُ الأوّل يقرأ «داكن» فتصير السمةُ «عالية التباين الداكنة»؛ ثمّ يحفظها المنبعُ فيعيد حسابَ
‏`themeSource`، والسمةُ العالية تقع في ‏`system`، فينقلب الوضعُ إلى وضع النظام الفاتح ويأتي حدثٌ ثانٍ يختار «عالية التباين الفاتحة».
قِسناه على ماك 15.8.3 و26 (التشغيل 51010626891، بمحاكاة الخيار من مفتّش العمليّة الرئيسيّة): العاليةُ الداكنة ثمّ الفاتحة بعد
‎250ms‎ (‎550ms‎ على 26). والسمةُ الفاتحة (والنظامُ فاتح)، و`default` كالمنبع، تبدّلان مرّةً واحدة.

## ما يتغيّر

في ‏`auto` وحده: العاليةُ الداكنة ‏`dark` والعاليةُ الفاتحة ‏`light`، كما يصف المنبعُ ‏`auto` نفسَه («ألوانُ أدوات النظام فاتحةٌ للسمات
الفاتحة وداكنةٌ للداكنة»). فـ`themeSource` بعد الحفظ هو ما كان قبله، ولا حدثَ ثانٍ: الداكنةُ تصير العاليةَ الداكنة، والفاتحةُ
العاليةَ الفاتحة، مرّةً واحدة، وحواراتُ النظام بلون السمة العالية. و`default` و`light` و`dark` الصريحةُ كالمنبع. وعلى ويندوز يُقرأ
داكنُ التباين العالي من ‏`shouldUseInvertedColorScheme` لا من ‏`themeSource`، فلا حلقة (قِيس محلّيًّا قبل الرقعة بالمحاكاة نفسها:
تبديلٌ واحد)؛ وتتغيّر هناك ألوانُ أدوات النظام وحدها، من ‏`system` إلى لون السمة العالية (من الشيفرة، لم يُقَس).
وفي ‏`auto` لا يتبع نوعُ السمة العالية مظهرَ النظام ما دامت «زيادة التباين» مفعَّلة: المرجعُ عائلةُ التباين العالي التي اختيرت عند
تفعيلها (الداكنةُ أو الفاتحة). ومن أراد مظهرَ النظام فـ`default` أو ‏`window.autoDetectColorScheme`.

## الحدود

من اختار، و«زيادةُ التباين» مفعَّلة، سمةً من خارج عائلة التباين العالي، بقي مظهرُ أدوات النظام على العائلة العالية حتّى يُطفئ
الخيارَ أو يعيد التشغيل [T337، مؤجَّل].

idempotent عبر الوسم mihrab-hc-system-theme. كتابة ذرّيّة. Python 3.12-آمن.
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

# المرساةُ في فرع ‏auto من ‏updateSystemColorTheme: حالةُ الداكنة ثمّ ‏default، وكلتاهما مرّةً واحدةً في الملفّ معًا.
ANCHOR = (
    "\t\t\t\t\t\tcase ThemeTypeSelector.VS_DARK: electron.nativeTheme.themeSource = 'dark'; break;\n"
    "\t\t\t\t\t\tdefault: electron.nativeTheme.themeSource = 'system';\n"
)

# تعليقُ الملفّ المنبعيّ ASCII كأخواته: يبقى صالحًا إن رُفع الإصلاحُ إلى المنبع.
REPLACEMENT = (
    "\t\t\t\t\t\tcase ThemeTypeSelector.VS_DARK: electron.nativeTheme.themeSource = 'dark'; break;\n"
    "\t\t\t\t\t\t// Mihrab [T171]: a high contrast theme keeps its own base, so saving it does not flip themeSource and switch the theme again.\n"
    "\t\t\t\t\t\tcase ThemeTypeSelector.HC_BLACK: electron.nativeTheme.themeSource = 'dark'; break; /* " + MARK + " */\n"
    "\t\t\t\t\t\tcase ThemeTypeSelector.HC_LIGHT: electron.nativeTheme.themeSource = 'light'; break; /* " + MARK + " */\n"
    "\t\t\t\t\t\tdefault: electron.nativeTheme.themeSource = 'system';\n"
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
    anchor = ANCHOR.replace("\n", nl)
    n = text.count(anchor)
    if n != 1:
        print(f"⚠️ حالتا VS_DARK وdefault في فرع auto وقعتا {n} مرّةً لا مرّةً واحدة في themeMainServiceImpl.ts"
              " — تغيّر المنبع.", file=sys.stderr)
        return 1

    text = text.replace(anchor, REPLACEMENT.replace("\n", nl), 1)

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

    print("✅ رُقِّع themeMainServiceImpl.ts (السمةُ العالية تُبقي وضعَ النظام، فلا تبديلَ ثانٍ).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
