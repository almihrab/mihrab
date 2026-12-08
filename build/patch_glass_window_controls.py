#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: أزرارُ النافذة يرسمها المحرّرُ على ويندوز ولينكس ما لم يختر المستخدمُ غيرَ ذلك.

## المشكلة (قيست حيّةً على الحزمة، لا استُنتِجت)

على ويندوز ولينكس يرسم **النظامُ** أزرارَ التصغير والتكبير والإغلاق فوق النافذة (‏Window Controls Overlay،
‏`setTitleBarOverlay`): مستطيلٌ مصمتٌ بلون شريط العنوان، بجانب حبّة الشريط الزجاجيّة (‏patches/mihrab-glass.css،
القسم ٧) لا داخل تصميمها. وجرّبنا جعلَ لونه شفّافًا (‏`titleBar.activeBackground: #00000000`) فبقي مصمتًا: الطبقةُ
لا تأخذ الشفافيّة. فالأزرارُ لا تكون زجاجًا ما دام النظامُ يرسمها.

والمنبعُ نفسُه يملك البديل: ‏`window.controlsStyle: custom` يُطفئ طبقةَ النظام ويرسم الأزرارَ في المحرّر
(‏`.window-controls-container > .window-icon`)، فتبلغها ورقةُ الأنماط. وافتراضُه `native`.

## ما تغيّره

‏(١) ‏`window.ts` ← ‏`getWindowControlsStyle`: حين **لم يضبط المستخدمُ** ‏`window.controlsStyle` (لا قيمةَ له في
    إعداداته) فالنمطُ `custom`. وإلّا فكالمنبع. دالّةٌ واحدةٌ يقرؤها الطرفان: العمليّةُ الرئيسيّة حين تُنشئ النافذة
    (‏`useWindowControlsOverlay`، ‏windows.ts — تُطلب طبقةُ النظام أو لا) والمحرّرُ حين يرسم الشريط.
‏(٢) ‏`relauncher.contribution.ts`: طلبُ إعادة التشغيل يتبع **النمطَ الفعليّ** لا قيمةَ الإعداد — فكتابةُ `custom`
    وهو الفعليُّ أصلًا لا تسأل، وكتابةُ `native` تسأل.

## لماذا لا يُشترط بالواجهة الحديثة (قرارُ المالك، بعد المراجعة)

الشرطُ الأوّل كان «والواجهةُ الحديثةُ مفعّلة». لكنّ ‏`workbench.experimental.modernUI` يُسجَّل في المحرّر وحده،
**وافتراضُه يأتي من المحرّر وحده**: ‏`true` في المنبع (مع ‏`experiment: { mode: 'auto' }`)، و`false` برقعة VSCodium
(‏`00-ui-disable-modernui.patch`)، وما تضعه إضافةٌ في ‏`configurationDefaults`؛ ونطاقُه يقبل مساحةَ العمل والملفَّ الشخصيّ —
والعمليّةُ الرئيسيّة لا ترى إلّا `settings.json` الملفِّ الافتراضيّ ولا تعرف افتراضَه. فيفترق الطرفان عند من لم
يكتبه: المحرّرُ يرسم أزرارَه وطبقةُ النظام فوقه — زوجان من الأزرار. أمّا ‏`window.controlsStyle` فنطاقُه
`APPLICATION` ولا سياسةَ له: يقرؤه الطرفان من الملفّ نفسه، فلا افتراق ولا حاجةَ إلى الإصغاء لإعدادٍ آخر. والملفُّ
يظهر للعمليّة الرئيسيّة طبقةَ مستخدم (‏`userValue`). أمّا المحرّرُ في ملفٍّ شخصيٍّ غيرِ افتراضيّ فيراه طبقةَ تطبيق
(‏`applicationValue`). فـ«لم يضبطه» تعني: لا قيمةَ له في هذه ولا تلك.

## لماذا رُقعةُ نواة لا إعدادٌ افتراضيّ من إضافة

العمليّةُ الرئيسيّة تقرّر الطبقةَ قبل أن تُحمَّل أيُّ إضافة، فلا ترى افتراضاتِ الإضافات (كما قِيس لـ
`window.dialogStyle`، ‏build/patch_dialog_style.py).

## الحدود

- **لكلّ السمات والواجهات**، لا للزجاج وحده: الزجاجُ هو السبب، والقرارُ لا يُشترط به.
- **قائمةُ ترتيب النوافذ** (‏Snap Layouts) التي تظهر عند الوقوف على زرّ التكبير في ويندوز 11 لا تظهر مع الأزرار
  المرسومة: سلوكٌ لطبقة النظام وحدها. ‏`Win+Z` وسحبُ النافذة إلى الحافّة يبقيان. وقد قَبِل المالكُ ذلك صراحةً —
  ومع الواجهة الحديثة مطفأةً أيضًا.
- **لينكس**: الأزرارُ المرسومة ثلاثةٌ دائمًا في آخر السطر، لا تتبع ترتيبَ أزرار سطح المكتب.
- **الرجوع**: ‏`"window.controlsStyle": "native"` في إعدادات المستخدم يعيد أزرارَ النظام وقائمةَ ترتيب النوافذ — نغيّر
  الافتراضَ لا نُلغي الخيار.
- macOS والويب خارجها: الدالّةُ تعيد `native` قبل ذلك (إشاراتُ المرور ليست من هذا).
- **التعليقاتُ المُدرَجة في ملفّات المنبع ASCII وحدَها** (فحصُ hygiene في المنبع).

idempotent عبر الوسم mihrab-glass-window-controls. كتابةٌ تُسترجَع إن فشلت في المنتصف. Python 3.12-آمن.
الاستعمال: python patch_glass_window_controls.py <جذر شجرة vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-glass-window-controls"

WINDOW_REL = "src/vs/platform/window/common/window.ts"
RELAUNCHER_REL = "src/vs/workbench/contrib/relauncher/browser/relauncher.contribution.ts"


def _edits():
    window = [(
        "\tconst configuration = configurationService.getValue<IWindowSettings | undefined>('window');\n"
        "\tconst style = configuration?.controlsStyle;\n"
        "\tif (style === WindowControlsStyle.CUSTOM || style === WindowControlsStyle.HIDDEN) {\n"
        "\t\treturn style;\n"
        "\t}\n"
        "\n"
        "\treturn WindowControlsStyle.NATIVE; // default to native on all OS\n",
        "\tconst configuration = configurationService.getValue<IWindowSettings | undefined>('window');\n"
        "\tconst style = configuration?.controlsStyle;\n"
        "\tif (style === WindowControlsStyle.CUSTOM || style === WindowControlsStyle.HIDDEN) {\n"
        "\t\treturn style;\n"
        "\t}\n"
        "\n"
        "\t// " + MARK + ": the window controls are drawn by the workbench (any theme), so the glass title bar\n"
        "\t// can style them (the OS overlay is opaque). Only when the user has not set window.controlsStyle,\n"
        "\t// an application setting the main process reads from the same file when it creates the window\n"
        "\t// (in a non-default profile the workbench sees that file as the application layer).\n"
        "\tconst userChoice = configurationService.inspect<string>('window.controlsStyle');\n"
        "\tif (userChoice.userValue === undefined && userChoice.applicationValue === undefined) {\n"
        "\t\treturn WindowControlsStyle.CUSTOM;\n"
        "\t}\n"
        "\n"
        "\treturn WindowControlsStyle.NATIVE; // default to native on all OS\n", 1)]

    relauncher = [
        ("import { IWindowsConfiguration, IWindowSettings, MenuSettings, MenuStyleConfiguration, TitleBarSetting, TitlebarStyle } from '../../../../platform/window/common/window.js';\n",
         "import { IWindowsConfiguration, IWindowSettings, MenuSettings, MenuStyleConfiguration, TitleBarSetting, TitlebarStyle, getWindowControlsStyle } from '../../../../platform/window/common/window.js'; // " + MARK + "\n", 1),
        ("\t\t\tprocessChanged(!isMacintosh && this.controlsStyle.handleChange(config.window?.controlsStyle));\n",
         "\t\t\tprocessChanged(!isMacintosh && this.controlsStyle.handleChange(getWindowControlsStyle(this.configurationService))); // " + MARK + ": the effective style\n", 1),
    ]
    return [(WINDOW_REL, window), (RELAUNCHER_REL, relauncher)]


# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [(rel, MARK, edits) for rel, edits in _edits()]


def fail(msg):
    print("⚠️ " + msg, file=sys.stderr)
    return 1


def main(tree):
    pending = []
    for rel, mark, edits in FILES:
        path = os.path.join(tree, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return fail("تعذّر فتح " + path + ": " + str(e))
        if mark in text:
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
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(orig)
                except OSError:
                    pass
            return fail("تعذّر كتابة " + path + ": " + str(e) + " — استُرجع ما كُتب قبله.")

    if not pending:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    print("✅ أزرارُ النافذة يرسمها المحرّرُ ما لم يختر المستخدمُ أزرارَ النظام.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_glass_window_controls.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
