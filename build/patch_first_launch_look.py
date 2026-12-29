#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: أوّلُ تشغيلٍ بألوان محراب وتخطيطه من أوّل لحظة [T187 · T756 · T849 · T915] — الطبقة 3.

## المشكلة

السمةُ امتدادٌ يُقرأ بعد أن تُرسم الواجهة. وفي كلّ تشغيلٍ بعد الأوّل يُرسم ما قبلها بألوانٍ حُفظت من الجلسة السابقة. أمّا أوّلُ تشغيلٍ على
الإطلاق فلا محفوظَ له، فيرسم المنبعُ بألوانه هو:

- النافذةُ قبل الواجهة رماديّةٌ داكنة (‏`#1F1F1F`)، ولو كتب المستخدمُ السمةَ الفاتحة في إعداداته قبل التشغيل [T756].
- ثمّ الواجهةُ بألوان «Dark 2026» حتّى تصل سمةُ محراب وزجاجُها [T187].
- وبتخطيط المنبع: المستكشفُ يسارًا وبلا بطاقات، ثمّ ينتقل يمينًا بعد نحو ثانية [T849]. فموضعُ الشريط الجانبيّ والواجهةُ الحديثةُ
  افتراضان يضعهما امتدادُ قشرة محراب، ويحفظهما المنبعُ في ذاكرةٍ يقرؤها التشغيلُ التالي، ولا ذاكرةَ للأوّل. (قِيس على Windows Server 2025.)

## ما يتغيّر

- لونا النافذة الافتراضيّان، الداكنُ والفاتح، خلفيّتا محرّر سمتَي محراب.
- وحين لا سمةَ محفوظة تُقرأ العائلةُ من ‏`workbench.colorTheme` في إعدادات المستخدم: «محراب الفاتحة» وكلُّ سمةٍ في اسمها ‏Light
  فاتحة، وما عداها داكنٌ كافتراض محراب.
- والواجهةُ قبل وصول السمة بألوان سمة محراب حين يكون الإعدادُ إحدى سمتَي محراب أو الافتراضَ الداكن. وما في اسمه ‏Light بفاتحة
  المنبع ما لم يُطلب مظهرُ النظام، وما سواها كالمنبع.

- ومعها صنفُ السمة على القشرة، فتُرسم الفجوةُ بين البطاقات ‎10‎ من أوّل لحظة، ولا تتحرّك الألواحُ حين تصل السمة [T915].
- وحين تكون ذاكرةُ الافتراضات فارغةً (أوّلُ تشغيل، أو أوّلُ فتحٍ لملفٍّ شخصيٍّ جديد) تُملأ بافتراضات ‏`workbench.*` في امتداد القشرة، حتّى
  تُقرأ الامتدادات فتحلّ افتراضاتُها محلَّها. ويشمل المتصفّح.

الألوانُ تُقرأ من ملفَّي السمتين في ‏extensions/mihrab-themes، والافتراضاتُ من ‏extensions/mihrab-shell، فلا نسخةَ ثانيةً تنجرف عنهما. ومن له سمةٌ محفوظةٌ يُرسم بها كما كان.

## الحدود

- الزجاجُ يُرسَم حين يجتمع صنفُه وصنفُ السمة، ويصلان متقاربين بأيّ ترتيب (قِيس على macOS 15 و26، التشغيلة 52251546261). فأوّلُ لحظةٍ بألوان محراب بلا زجاج.
- أيقوناتُ الملفّات والخطوطُ وما سواها من افتراضات الامتدادات تصل بعد أن تُقرأ، كما كانت.
- المتصفّحُ في الألوان على حاله: سمتُه الأولى يختارها المُستضيف (‏`initialColorTheme`).

كلُّ موضعٍ يقع مرّةً واحدةً بنصّه، وإلّا يفشل البناء. idempotent عبر الوسم mihrab-first-launch. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_first_launch_look.py <جذر شجرة VS Code>
"""
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-first-launch"
EXTENSIONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "extensions")
THEMES = os.path.join(EXTENSIONS, "mihrab-themes")
MAIN = "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts"
DEFAULTS = "src/vs/workbench/services/themes/common/workbenchThemeService.ts"
SERVICE = "src/vs/workbench/services/themes/browser/workbenchThemeService.ts"
CONFIGURATION = "src/vs/workbench/services/configuration/browser/configuration.ts"
FILES = (MAIN, DEFAULTS, SERVICE, CONFIGURATION)


def read_theme(kind):
    """(اسمُ السمة كما يُكتب في الإعداد، ألوانُها) لسمة محراب ‏dark أو ‏light."""
    path = "./themes/mihrab-" + kind + "-color-theme.json"
    with open(os.path.join(THEMES, "package.json"), encoding="utf-8") as f:
        themes = json.load(f)["contributes"]["themes"]
    label = next(t["label"] for t in themes if t["path"] == path)
    with open(os.path.join(THEMES, path), encoding="utf-8") as f:
        colors = json.load(f)["colors"]
    bad = [k for k, v in colors.items() if not re.fullmatch(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?", str(v)) or not re.fullmatch(r"[\w.\-]+", k)]
    if bad or not re.fullmatch(r"#[0-9A-Fa-f]{6}", colors.get("editor.background", "")):
        raise ValueError(f"ألوانُ سمة محراب ({kind}) ليست كلُّها ست عشريّة، أو بلا editor.background: {bad[:3]}")
    return label, colors


def theme_class(kind):
    """صنفُ السمة على القشرة كما يشتقّه المنبع (‏colorThemeData.ts: toCSSSelector): به تُعرف فجوةُ البطاقات وزجاجُها [T915]."""
    with open(os.path.join(THEMES, "package.json"), encoding="utf-8") as f:
        pkg = json.load(f)
    path = next(t["path"] for t in pkg["contributes"]["themes"] if t["path"].endswith("/mihrab-" + kind + "-color-theme.json"))
    return re.sub(r"[^_a-zA-Z0-9-]", "-", pkg["publisher"] + "." + pkg["name"] + "-" + path.removeprefix("./"))


def read_layout():
    """افتراضاتُ ‏`workbench.*` في امتداد القشرة: ما يغيّر التخطيطَ قبل أن تُقرأ الامتدادات [T849]."""
    with open(os.path.join(EXTENSIONS, "mihrab-shell", "package.json"), encoding="utf-8") as f:
        defaults = json.load(f)["contributes"]["configurationDefaults"]
    layout = {k: v for k, v in defaults.items() if k.startswith("workbench.")}
    if "workbench.sideBar.location" not in layout:
        raise ValueError("لا workbench.sideBar.location في افتراضات mihrab-shell")
    return layout


def ascii_literal(text):
    """نصٌّ عربيٌّ حرفيّةً في TypeScript بلا محارفَ خارج ASCII (فحصُ hygiene في المنبع)."""
    return "'" + "".join(c if c.isascii() else f"\\u{ord(c):04x}" for c in text) + "'"


def edits():
    """{الملفّ: ((نصُّ المنبع، بديلُه)، …)}."""
    dark_name, dark = read_theme("dark")
    light_name, light = read_theme("light")
    seed = "".join(f"\t'{k}': {ascii_literal(v) if isinstance(v, str) else json.dumps(v)},\n" for k, v in sorted(read_layout().items()))
    table = lambda colors: "".join(f"\t'{k}': '{v}',\n" for k, v in sorted(colors.items()))
    return {
        MAIN: (
            ("const DEFAULT_BG_LIGHT = '#FFFFFF';\n", f"const DEFAULT_BG_LIGHT = '{light['editor.background']}'; // {MARK}: the Mihrab themes\n"),
            ("const DEFAULT_BG_DARK = '#1F1F1F';\n", f"const DEFAULT_BG_DARK = '{dark['editor.background']}';\n"),
            ("\t\tconst baseTheme = this.stateService.getItem<ThemeTypeSelector>(THEME_STORAGE_KEY, ThemeTypeSelector.VS_DARK).split(' ')[0];\n",
             f"\t\t// {MARK}: nothing is stored before the first launch, but the user may have written a light theme in the settings.\n"
             "\t\tconst mihrabConfigured = this.configurationService.getValue<string>('workbench.colorTheme');\n"
             f"\t\tconst mihrabFirst = mihrabConfigured === {ascii_literal(light_name)} || /\\bLight\\b/.test(mihrabConfigured ?? '') ? ThemeTypeSelector.VS : ThemeTypeSelector.VS_DARK;\n"
             "\t\tconst baseTheme = this.stateService.getItem<ThemeTypeSelector>(THEME_STORAGE_KEY, mihrabFirst).split(' ')[0];\n"),
        ),
        DEFAULTS: (
            ("export const COLOR_THEME_DARK_INITIAL_COLORS = {\n",
             f"// {MARK}: painted until the theme extension is read, when nothing is stored yet. Taken from extensions/mihrab-themes.\n"
             f"export const MIHRAB_THEME_DARK = {ascii_literal(dark_name)};\n"
             f"export const MIHRAB_THEME_LIGHT = {ascii_literal(light_name)};\n"
             "export const MIHRAB_DARK_INITIAL_COLORS = {\n" + table(dark) + "};\n"
             "export const MIHRAB_LIGHT_INITIAL_COLORS = {\n" + table(light) + "};\n\n"
             "export const COLOR_THEME_DARK_INITIAL_COLORS = {\n"),
        ),
        SERVICE: (
            ("COLOR_THEME_DARK_INITIAL_COLORS, COLOR_THEME_LIGHT_INITIAL_COLORS",
             "COLOR_THEME_DARK_INITIAL_COLORS, COLOR_THEME_LIGHT_INITIAL_COLORS, MIHRAB_THEME_DARK, MIHRAB_THEME_LIGHT, MIHRAB_DARK_INITIAL_COLORS, MIHRAB_LIGHT_INITIAL_COLORS"),
            ("\t\tconst defaultColorMap = colorThemeSetting === ThemeSettingDefaults.COLOR_THEME_LIGHT ?",
             f"\t\t// {MARK}: the default theme comes from an extension, so before the first launch the setting still names the built-in one.\n"
             "\t\tconst mihrabLight = !isWeb && colorThemeSetting === MIHRAB_THEME_LIGHT;\n"
             "\t\tconst mihrabDark = !isWeb && (colorThemeSetting === MIHRAB_THEME_DARK || colorThemeSetting === ThemeSettingDefaults.COLOR_THEME_DARK);\n"
             "\t\tconst mihrabOtherLight = !isWeb && !this.settings.getPreferredColorScheme() && /\\bLight\\b/.test(colorThemeSetting);\n"
             "\t\tconst defaultColorMap = mihrabLight ? MIHRAB_LIGHT_INITIAL_COLORS : mihrabDark ? MIHRAB_DARK_INITIAL_COLORS : mihrabOtherLight || colorThemeSetting === ThemeSettingDefaults.COLOR_THEME_LIGHT ?"),
            ("this.settings.getPreferredColorScheme() ?? (isWeb ? ColorScheme.LIGHT : ColorScheme.DARK);\n",
             "this.settings.getPreferredColorScheme() ?? (isWeb || mihrabLight || mihrabOtherLight ? ColorScheme.LIGHT : ColorScheme.DARK);\n"),
            ("\t\t\tthemeData = ColorThemeData.createUnloadedThemeForThemeType(colorScheme, defaultColorMap);\n",
             f"\t\t\t// {MARK}: with the class of the theme that is about to load, so that the gap between the cards does not change when it does.\n"
             f"\t\t\tconst mihrabClass = mihrabLight && colorScheme === ColorScheme.LIGHT ? '{theme_class('light')}' : mihrabDark && colorScheme === ColorScheme.DARK ? '{theme_class('dark')}' : undefined;\n"
             "\t\t\tthemeData = mihrabClass ? ColorThemeData.createUnloadedTheme(`${colorScheme === ColorScheme.LIGHT ? ThemeTypeSelector.VS : ThemeTypeSelector.VS_DARK} ${mihrabClass}`, defaultColorMap) : ColorThemeData.createUnloadedThemeForThemeType(colorScheme, defaultColorMap);\n"),
        ),
        CONFIGURATION: (
            ("export class DefaultConfiguration extends BaseDefaultConfiguration {\n",
             f"// {MARK}: the layout defaults of extensions/mihrab-shell, used until extensions are read when nothing is cached yet.\n"
             "const MIHRAB_FIRST_DEFAULTS: IStringDictionary<unknown> = {\n" + seed + "};\n\n"
             "export class DefaultConfiguration extends BaseDefaultConfiguration {\n"),
            ("\t\t\t\tthis.cachedConfigurationDefaultsOverrides = isObject(this.cachedConfigurationDefaultsOverrides) ? this.cachedConfigurationDefaultsOverrides : {};\n",
             "\t\t\t\tthis.cachedConfigurationDefaultsOverrides = isObject(this.cachedConfigurationDefaultsOverrides) ? this.cachedConfigurationDefaultsOverrides : {};\n"
             "\t\t\t\tif (isEmptyObject(this.cachedConfigurationDefaultsOverrides)) {\n"
             "\t\t\t\t\tthis.cachedConfigurationDefaultsOverrides = { ...MIHRAB_FIRST_DEFAULTS };\n"
             "\t\t\t\t}\n"),
        ),
    }


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_first_launch_look.py <جذر شجرة VS Code>", file=sys.stderr)
        return 2
    try:
        plan = edits()
    except (OSError, ValueError, KeyError, StopIteration) as e:
        print(f"⚠️ تعذّرت قراءةُ سمتَي محراب أو قشرته: {e!r}", file=sys.stderr)
        return 1
    out = {}
    for rel, pairs in plan.items():
        path = os.path.join(sys.argv[1], *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
            return 1
        if MARK in text:
            print(f"{rel}: مُرقَّع مسبقًا — تخطٍّ.")
            continue
        nl = "\r\n" if "\r\n" in text else "\n"
        for old, new in pairs:
            old, new = old.replace("\n", nl), new.replace("\n", nl)
            n = text.count(old)
            if n != 1:
                print(f"⚠️ «{old.strip()[:80]}» وقع {n} مرّةً لا مرّةً واحدة في {rel} — تغيّر المنبع.", file=sys.stderr)
                return 1
            text = text.replace(old, new, 1)
        out[path] = text
    # لا يُكتب ملفٌّ حتّى تُطابق كلُّها: نصفُ رقعةٍ لا يُبنى.
    for path, text in out.items():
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
    if out:
        print(f"✅ أوّلُ تشغيلٍ بألوان محراب وتخطيطه ({len(out)} ملفّات).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
