#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: لغةُ التطبيق على ماك عربيّة، فيرسم ماك ما يرسمه لمحراب من اليمين [T313] — الطبقة 3.

## المشكلة

على ماك بنظامٍ غيرِ عربيّ يرسم النظامُ من اليسار ما يرسمه هو لمحراب: نافذتَي الفتح والحفظ (وبلغة النظام)، ورسائلَ
العمليّة الرئيسة (توقّفُ النافذة، تعذّرُ الإقلاع). وحواراتُ المنضدة نفسِها من اليمين (‏patch_dialog_style.py).

## الحلّ

ماك يقرأ لغةَ كلّ تطبيقٍ من ‏`AppleLanguages` في مجاله، وهو ما تكتبه إعداداتُ ماك حين تُختار لغةٌ لتطبيقٍ بعينه.
فيكتب محرابٌ ‏`[ar، ثمّ لغات النظام]` في مجاله وحدَه، ويسري من التشغيل التالي. قيس على ماك 15 (إنتل وARM) و26
(تشغيلةُ 51999453020): الرسائلُ والنافذتان من اليمين، ومعها أزرارُ النافذة وشريطُ القوائم، والأرقامُ لاتينيّةٌ كما كانت.

وتتبع لغةُ التدقيق الإملائيّ لغةَ التطبيق، فتغيب اقتراحاتُ التصحيح بالإنجليزيّة في المتصفّح المدمج (ونوافذُ محراب بلا
تدقيق). فتُكتب معها ‏`NSPreferredSpellServerLanguage` بلغة النظام الأولى، إلّا أن تكون مكتوبة، ويُعلَّم أنّها منّا
(‏`MihrabAppliedSpelling`). وماك لا يقبل كلَّ رمز:
قُبلت ‏en وen-US وfr-FR، وأُهمل ‏zh-Hans-CN فيبقى بلا اقتراحاتٍ كما لو لم يُكتب.

وما لم ينفع: كتابةُ مفتاحَي الاتّجاه وقتَ العرض (لا أثر)، والمفتاحان وحدَهما عند الإقلاع (تخرج أزرارُ النافذة عن
حافتها)، و‏`CFBundleDevelopmentRegion=ar` في ‏Info.plist (لا أثر).

## متى

- يُكتب ما دام ‏`window.nativeRightToLeft` غيرَ مطفأ، وواجهةُ محراب عربيّة، ولغةُ النظام الأولى غيرَ العربيّة.
- من اختار لغةً لمحراب في إعدادات ماك فاختيارُه باقٍ: يُعرف بأنّه غيرُ ما كتبه محراب (‏`MihrabAppliedLanguages`).
- الإطفاءُ يزيل ما كتبه محرابٌ وحدَه، ويُطلب معه إعادةُ التشغيل كإعدادات النافذة الأخرى.

## الحدود

- أوّلُ تشغيلٍ بعد التثبيت كما كان: اللغةُ تُقرأ قبل أن يعمل محراب.
- ومن بدّل لغةَ واجهة محراب فتشغيلٌ واحدٌ بعد التبديل يرسم فيه ماك نوافذَه على اللغة السابقة. ومثلُه تشغيلٌ واحدٌ بـ‎--locale=en‎.
- تنسيقُ التاريخ يتبع لغةَ التطبيق أيضًا («1/1/1970، 12:00:00 ص»)، والأرقامُ لاتينيّة.
- من اختار لغةً لمحراب قبلنا يُشغَّل له ‏`defaults` في كلّ إقلاع، بلا انتظارٍ من الواجهة.
- بعد الكتابة لا تتبع بقيّةُ القائمة تغيُّرَ لغات النظام، حتّى يُطفأ الإعدادُ ويُشغَّل.

المنطقُ في ‏patches/core/mihrabMacLanguage.ts، ويشغّله ‏tests/apply/mac_language.test.mjs.

الاستعمال: python patch_mac_app_language.py <جذر شجرة vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(os.path.dirname(HERE), "patches", "core")
MARK = "mihrab-mac-app-language"

NEW_FILES = [
    ("mihrabMacLanguage.ts", "src/vs/code/electron-main/mihrabMacLanguage.ts"),
    ("mihrabMacLanguageMain.ts", "src/vs/code/electron-main/mihrabMacLanguageMain.ts"),
]

SETTING = "window.nativeRightToLeft"
KEY_TEXT = "mihrab.nativeRightToLeft"
# العربيّةُ في build/mihrab_ar_supplement.json بمفتاحٍ هو نصُّ الإنجليزيّة حرفًا، يقيسها L0.
TEXT = ("Shows the parts that macOS draws for Mihrab from the right and in Arabic: the open and save dialogs, the "
        "messages that macOS shows for Mihrab, the menu bar and the window buttons. It only applies when Mihrab's display "
        "language is Arabic and your system language is not. Turn it off to follow your system language, like your other apps. "
        "If you chose a language for Mihrab in the macOS settings, your choice is kept. Changing it requires a full restart.")
TEXT_AR = ("يعرض ما يرسمه ماك لمحراب من اليمين وبالعربيّة: نافذتَي الفتح والحفظ ورسائل محراب التي يعرضها النظام وشريط القوائم "
           "وأزرار النافذة. ولا أثر له إلّا حين تكون واجهة محراب عربيّةً ولغة نظامك غيرها. أطفئه لتتبع لغة نظامك كبقيّة تطبيقاتك. وإن اخترت لغةً لمحراب من إعدادات ماك بقي اختيارك. "
           "ويتطلّب تغييره إعادة تشغيلٍ كاملة.")

_RELAUNCH = "src/vs/workbench/contrib/relauncher/browser/relauncher.contribution.ts"

# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [
    ("src/vs/code/electron-main/app.ts", MARK, [
        ("import { getPathLabel } from '../../base/common/labels.js';\n",
         "import { getPathLabel } from '../../base/common/labels.js';\n"
         "import { registerMacLanguage } from './mihrabMacLanguageMain.js'; // " + MARK + "\n", 1),
        ("\t\t// Main process server (electron IPC based)\n",
         "\t\t// " + MARK + ": the app language on macOS, so the system draws its dialogs from the right\n"
         "\t\tthis._register(registerMacLanguage(this.environmentMainService.isBuilt ? this.productService.darwinBundleIdentifier : undefined, "
         "this.configurationService, this.logService));\n\n"
         "\t\t// Main process server (electron IPC based)\n", 1),
    ]),
    ("src/vs/workbench/electron-browser/desktop.contribution.ts", MARK, [
        ("\t\t\t'window.nativeFullScreen': {\n",
         "\t\t\t'" + SETTING + "': { // " + MARK + "\n"
         "\t\t\t\t'type': 'boolean',\n"
         "\t\t\t\t'default': true,\n"
         "\t\t\t\t'scope': ConfigurationScope.APPLICATION,\n"
         "\t\t\t\t'description': localize('" + KEY_TEXT + "', \"" + TEXT + "\"),\n"
         "\t\t\t\t'included': isMacintosh\n"
         "\t\t\t},\n"
         "\t\t\t'window.nativeFullScreen': {\n", 1),
    ]),
    (_RELAUNCH, MARK, [
        ("\t\t'window.nativeTabs',\n",
         "\t\t'window.nativeTabs',\n\t\t'" + SETTING + "', // " + MARK + "\n", 1),
        ("\tprivate readonly nativeTabs = new ChangeObserver('boolean');\n",
         "\tprivate readonly nativeTabs = new ChangeObserver('boolean');\n"
         "\tprivate readonly nativeRightToLeft = new ChangeObserver('boolean'); // " + MARK + "\n", 1),
        ("\t\t\t// macOS: Native fullscreen\n",
         "\t\t\t// macOS: Native right to left (" + MARK + ")\n"
         "\t\t\tprocessChanged(isMacintosh && this.nativeRightToLeft.handleChange(this.configurationService.getValue<boolean>('" + SETTING + "')));\n\n"
         "\t\t\t// macOS: Native fullscreen\n", 1),
    ]),
]


def fail(msg):
    print("⚠️ " + msg, file=sys.stderr)
    return 1


def main(tree):
    pending = []
    for name, rel in NEW_FILES:
        try:
            with open(os.path.join(CORE, name), "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return fail("تعذّر فتح " + name + ": " + str(e))
        path = os.path.join(tree, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                same = f.read() == text
        except FileNotFoundError:
            same = False
        if not same:
            pending.append((path, text))
    for rel, mark, edits in FILES:
        path = os.path.join(tree, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return fail("تعذّر فتح " + path + ": " + str(e))
        if mark in text:
            # ‏يُطبَع ولا يُتخطّى صامتًا: وسمٌ أدرجته خطوةٌ قبله في الخطّة يُرى في سلسلة L1 لا في الحزمة.
            print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
            continue
        nl = "\r\n" if "\r\n" in text else "\n"
        for anchor, replacement, count in edits:
            a = anchor.replace("\n", nl)
            n = text.count(a)
            if n != count:
                return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا " + str(count) + " في "
                            + rel + " — تغيّر المنبع.")
            text = text.replace(a, replacement.replace("\n", nl), count)
        pending.append((path, text))

    # المراسي كلُّها تحقّقت قبل أيّ كتابة؛ وكتابةٌ تفشل في المنتصف تُسترجَع معها ما كُتب: دالّةٌ تُستورَد ولا تُعرَّف
    # لا تُصرَّف.
    written = []
    for path, text in pending:
        tmp = path + ".tmp"
        try:
            original = None  # ملفٌّ جديد
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8", newline="") as f:
                    original = f.read()
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
            written.append((path, original))
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            for p, orig in written:
                try:
                    if orig is None:
                        os.remove(p)
                        continue
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(orig)
                except OSError:
                    pass
            return fail("تعذّر كتابة " + path + ": " + str(e) + " — استُرجع ما كُتب قبله.")

    if not pending:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    print("✅ لغةُ التطبيق على ماك عربيّة، وإعدادُها window.nativeRightToLeft.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_mac_app_language.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
