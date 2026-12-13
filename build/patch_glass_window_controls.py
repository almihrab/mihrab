#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: أزرارُ النافذة يرسمها المحرّرُ على ويندوز ولينكس ما لم يختر المستخدمُ غيرَ ذلك.

## المشكلة (قيست حيّةً على الحزمة، لا استُنتِجت)

على ويندوز ولينكس يرسم **النظامُ** أزرارَ التصغير والتكبير والإغلاق فوق النافذة (‏Window Controls Overlay،
‏`setTitleBarOverlay`): مستطيلٌ مصمتٌ بلون شريط العنوان، بجانب حبّة الشريط الزجاجيّة (‏patches/mihrab-glass.css،
القسم ٧) لا داخل تصميمها. وجرّبنا جعلَ لونه شفّافًا (‏`titleBar.activeBackground: #00000000`) فبقي مصمتًا — لأنّ
الصفحةَ تجعل اللونَ مُصمَتًا قبل أن ترسله (‏`makeOpaque`)، لا لأنّ الطبقةَ لا تأخذ الشفافيّة: هي تأخذها، فصارت أزرارُ
النظام على الزجاج برقعة build/patch_window_backdrop.py (‏«أزرارُ النظام على الزجاج»). ويبقى الافتراضُ المرسوم: الحبّةُ
وتظليلُها من تصميم محراب، وشكلُ تظليل النظام لا يتغيّر.

والمنبعُ نفسُه يملك البديل: ‏`window.controlsStyle: custom` يُطفئ طبقةَ النظام ويرسم الأزرارَ في المحرّر
(‏`.window-controls-container > .window-icon`)، فتبلغها ورقةُ الأنماط. وافتراضُه `native`.

## ما تغيّره

‏(١) ‏`window.ts` ← ‏`getWindowControlsStyle`: حين **لم يضبط المستخدمُ** ‏`window.controlsStyle` (لا قيمةَ له في
    إعداداته) فالنمطُ `custom`. وإلّا فكالمنبع. دالّةٌ واحدةٌ يقرؤها الطرفان: العمليّةُ الرئيسيّة حين تُنشئ النافذة
    (‏`useWindowControlsOverlay`، ‏windows.ts — تُطلب طبقةُ النظام أو لا) والمحرّرُ حين يرسم الشريط.
‏(٢) ‏`relauncher.contribution.ts`: طلبُ إعادة التشغيل يتبع **النمطَ الفعليّ** لا قيمةَ الإعداد — فكتابةُ `custom`
    وهو الفعليُّ أصلًا لا تسأل، وكتابةُ `native` تسأل.
‏(٣) ‏`desktop.contribution.ts`: **الافتراضُ المعلَن** `custom` على ويندوز ولينكس (`native` على macOS) — ما تعيده
    الدالّةُ بلا قيمة. فمحرّرُ الإعدادات لا يكذب، واختيارُ `native` منه **يُكتب**: المحرّرُ يحذف القيمةَ المساويةَ
    للافتراض المعلَن بدل أن يكتبها (‏settingsEditor2.ts، «reset instead»)، فلو بقي المعلَنُ `native` لما كُتب الرجوعُ
    أبدًا. والعمليّةُ الرئيسيّة لا ترى هذا السجلّ، فالدالّةُ في (١) باقية. ووصفُ الإعداد يقول صراحةً «اختر native
    لتعود»، ولكلّ قيمةٍ شرحٌ في القائمة (‏`enumDescriptions`، والمنبعُ بلا شرح) — **بمفاتيحَ جديدة**
    (‏`mihrab.controlsStyle*`) لأنّ المعنى تغيّر [NLS-01].
‏(٤) ‏`titlebarPart.ts` في نافذتَي المحرّر والوكلاء (والنافذةُ المساعدة ترث الأولى): **أسماءُ الأزرار**. المنبعُ
    يبنيها `div` بلا ‏`title` ولا ‏`aria-label`، وأزرارُ النظام كانت مسمّاة: تلميحٌ واسمٌ لقارئ الشاشة و‏`role="button"`
    لكلّ زرّ. واسمُ زرّ التكبير يُضبط عند الإنشاء ثمّ يتبع الحال (تكبير/استعادة) داخل حارس ‏`maxRestoreControl`.
    **ولا ‏`tabindex`**: أزرارُ النافذة ليست في ترتيب Tab في المنبع (‏«Focus Title Bar» يبلغ ما يحمل ‏`tabindex` فيه)،
    ولا كانت أزرارُ النظام فيه — فهذا يساوي ما كان. وبدائلُها ‏Alt+F4 و‏Alt+Space و‏Win+الأسهم، وقارئُ الشاشة يبلغها
    بالتنقّل بين الكائنات. وإن أُريد التركيزُ يومًا فـ‏`tabindex=0` مع ‏Enter و‏Space معًا، لا وحده.
    والعربيّةُ في build/mihrab_ar_supplement.json.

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
- **قائمةُ تخطيطات المحاذاة** (‏Snap Layouts) التي تظهر عند الوقوف على زرّ التكبير في ويندوز 11 لا تظهر مع الأزرار
  المرسومة: سلوكٌ لطبقة النظام وحدها. ‏`Win+Z` وسحبُ النافذة إلى الحافّة يبقيان. وقد قَبِل المالكُ ذلك صراحةً —
  ومع الواجهة الحديثة مطفأةً أيضًا.
- **لينكس**: الأزرارُ المرسومة ثلاثةٌ دائمًا في آخر السطر، لا تتبع ترتيبَ أزرار سطح المكتب.
- **الرجوع**: ‏`native` من محرّر الإعدادات (أو ‏`"window.controlsStyle": "native"` في settings.json) يعيد أزرارَ النظام
  وقائمةَ تخطيطات المحاذاة — نغيّر الافتراضَ لا نُلغي الخيار. ويشرحه قسمُ «أزرار النافذة» في site/content/interface.md،
  يقيس L0 وجودَه ما دام الافتراضُ ‏`custom`.
- **مع شريط عنوان النظام** (‏`window.titleBarStyle: native`) الإعدادُ بلا أثرٍ كالمنبع (الدالّةُ تعيد `native` قبله)، ووصفُه
  يقول «حين يكون شريط العنوان مخصّصًا».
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
DESKTOP_REL = "src/vs/workbench/electron-browser/desktop.contribution.ts"
TITLEBAR_REL = "src/vs/workbench/electron-browser/parts/titlebar/titlebarPart.ts"
SESSIONS_TITLEBAR_REL = "src/vs/sessions/electron-browser/parts/titlebarPart.ts"

# وصفُ الإعداد: نصُّ المنبع (المرساة) ونصُّنا **بمفتاحٍ جديد** — المفتاحُ يفوز على النصّ في الخَبز
# (‏build/bake_nls_arabic.py)، فمفتاحُ المنبع ‏`controlsStyle` يورّث المعنى الجديدَ ترجمةَ القديم [NLS-01].
CONTROLS_STYLE_UPSTREAM = ("Adjust the appearance of the window controls to be native by the OS, custom drawn or hidden. "
                           "Changes require a full restart to apply.")
KEY_CONTROLS_STYLE = "mihrab.controlsStyle"
CONTROLS_STYLE_TEXT = ("Adjust the appearance of the window controls when the title bar is custom. Mihrab draws them on "
                       "Windows and Linux by default; choose native to return to the operating system's controls and the "
                       "Windows 11 snap layouts menu. Changing it requires a full restart.")
CONTROLS_STYLE_AR = ("مظهر أزرار النافذة حين يكون شريط العنوان مخصّصًا. يرسمها محراب افتراضيًّا على ويندوز ولينكس؛ "
                     "اختر «native» لتعود إلى أزرار نظام التشغيل وقائمة تخطيطات المحاذاة في ويندوز 11. "
                     "ويتطلّب تغييره إعادة تشغيلٍ كاملة.")
# شرحٌ لكلّ قيمةٍ في القائمة المنسدلة (المنبعُ بلا ‏enumDescriptions لهذا الإعداد)، بترتيب ‏enum: ‏native، ‏custom، ‏hidden.
CONTROLS_STYLE_ENUM = (
    ("mihrab.controlsStyle.native", "Drawn by the operating system over the title bar. On Windows 11, hovering the maximize button opens the snap layouts menu.",
     "يرسمها نظام التشغيل فوق شريط العنوان. وفي ويندوز 11 تظهر قائمة تخطيطات المحاذاة (Snap layouts) عند التحويم على زرّ التكبير."),
    ("mihrab.controlsStyle.custom", "Drawn by Mihrab in the title bar so the theme can style them. The default on Windows and Linux.",
     "يرسمها محراب في شريط العنوان فتأخذ ألوانها من السمة. الافتراضيّ على ويندوز ولينكس."),
    ("mihrab.controlsStyle.hidden", "Hides the window controls. Alt+F4 still closes the window.",
     "تُخفى أزرار النافذة، ويبقى Alt+F4 للإغلاق."),
)

# أسماءُ الأزرار: المفتاح ← (الإنجليزيّة في الشيفرة، العربيّة). والعربيّةُ في build/mihrab_ar_supplement.json بمفتاحٍ
# هو نصُّ الإنجليزيّة حرفًا (مفاتيحُنا ليست في حزمة اللغة)، يقيسها L0. "Close" فيه قبلنا، وأضفنا "Minimize" و"Maximize"
# و"Restore Down" (لا "Restore": نصٌّ آخر بمفتاحٍ آخر).
KEY_MINIMIZE = "mihrab.windowControls.minimize"
KEY_MAXIMIZE = "mihrab.windowControls.maximize"
KEY_RESTORE = "mihrab.windowControls.restore"
KEY_CLOSE = "mihrab.windowControls.close"
LABELS = {
    KEY_MINIMIZE: ("Minimize", "تصغير"),
    KEY_MAXIMIZE: ("Maximize", "تكبير"),
    KEY_RESTORE: ("Restore Down", "استعادة"),
    KEY_CLOSE: ("Close", "إغلاق"),
}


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
    # الافتراضُ المعلَن يطابق الفعليّ: محرّرُ الإعدادات يحذف القيمةَ المساوية للافتراض بدل أن يكتبها
    # (‏settingsEditor2.ts، «reset instead»)، فاختيارُ native وهو الافتراضُ المعلَن لا يُكتب ويبقى الحكمُ custom.
    desktop = [(
        "\t\t\t\t'enum': ['native', 'custom', 'hidden'],\n"
        "\t\t\t\t'default': 'native',\n"
        "\t\t\t\t'included': !isMacintosh,\n"
        "\t\t\t\t'scope': ConfigurationScope.APPLICATION,\n"
        "\t\t\t\t'description': localize('controlsStyle', \"" + CONTROLS_STYLE_UPSTREAM + "\"),\n",
        "\t\t\t\t'enum': ['native', 'custom', 'hidden'],\n"
        "\t\t\t\t'default': isMacintosh ? 'native' : 'custom', // " + MARK + ": what getWindowControlsStyle returns when unset\n"
        "\t\t\t\t'included': !isMacintosh,\n"
        "\t\t\t\t'scope': ConfigurationScope.APPLICATION,\n"
        "\t\t\t\t'description': localize('" + KEY_CONTROLS_STYLE + "', \"" + CONTROLS_STYLE_TEXT + "\"), // " + MARK + "\n"
        "\t\t\t\t'enumDescriptions': [ // " + MARK + "\n"
        + "".join("\t\t\t\t\tlocalize('" + k + "', \"" + en + "\"),\n" for k, en, _ar in CONTROLS_STYLE_ENUM)
        + "\t\t\t\t],\n", 1)]

    # شريطُ المحرّر لا يستورد localize (شريطُ الوكلاء يستورده).
    nls = ("import { Event } from '../../../../base/common/event.js';\n",
           "import { Event } from '../../../../base/common/event.js';\n"
           "import { localize } from '../../../../nls.js'; // " + MARK + "\n", 1)
    return [(WINDOW_REL, window), (RELAUNCHER_REL, relauncher), (DESKTOP_REL, desktop),
            (TITLEBAR_REL, [nls] + _labels()), (SESSIONS_TITLEBAR_REL, _labels())]


def _labels():
    """أسماءُ الأزرار المرسومة: المنبعُ يبنيها ‏`div` بلا ‏`title` ولا ‏`aria-label`، وأزرارُ النظام كانت مسمّاة. الكتلةُ
    نفسُها في نافذتَي المحرّر والوكلاء، فالتعديلاتُ واحدة. والعربيّةُ في الملفّ التكميليّ (‏LABELS)."""
    def named(var, key):
        return ("\t\t\t" + var + ".title = localize('" + key + "', \"" + LABELS[key][0] + "\"); " + var
                + ".setAttribute('role', 'button'); " + var + ".setAttribute('aria-label', " + var + ".title); // " + MARK + "\n")
    minimize = "\t\t\tconst minimizeIcon = append(this.windowControlsContainer, $('div.window-icon.window-minimize' + ThemeIcon.asCSSSelector(Codicon.chromeMinimize)));\n"
    close = "\t\t\tconst closeIcon = append(this.windowControlsContainer, $('div.window-icon.window-close' + ThemeIcon.asCSSSelector(Codicon.chromeClose)));\n"
    restore = "\t\t\tthis.maxRestoreControl = append(this.windowControlsContainer, $('div.window-icon.window-max-restore'));\n"
    toggled = ("\t\t\t\tthis.maxRestoreControl.classList.add(...ThemeIcon.asClassNameArray(Codicon.chromeMaximize));\n"
               "\t\t\t}\n")
    return [
        (minimize, minimize + named("minimizeIcon", KEY_MINIMIZE), 1),
        # اسمٌ ابتدائيّ عند الإنشاء: لا يتّكل على أنّ المنبعَ يستدعي onDidChangeWindowMaximized أوّلَ مرّة.
        (restore, restore + "\t\t\tthis.maxRestoreControl.title = localize('" + KEY_MAXIMIZE + "', \"" + LABELS[KEY_MAXIMIZE][0]
         + "\"); this.maxRestoreControl.setAttribute('role', 'button'); this.maxRestoreControl.setAttribute('aria-label', "
         "this.maxRestoreControl.title); // " + MARK + "\n", 1),
        (close, close + named("closeIcon", KEY_CLOSE), 1),
        # الاسمُ يتبع الحال: يُستدعى أوّلَ مرّةٍ عند الإنشاء (‏runAndSubscribe) ثمّ مع كلّ تكبيرٍ واستعادة.
        (toggled, toggled
         + "\t\t\tthis.maxRestoreControl.title = maximized ? localize('" + KEY_RESTORE + "', \"" + LABELS[KEY_RESTORE][0]
         + "\") : localize('" + KEY_MAXIMIZE + "', \"" + LABELS[KEY_MAXIMIZE][0] + "\"); // " + MARK + "\n"
         + "\t\t\tthis.maxRestoreControl.setAttribute('aria-label', this.maxRestoreControl.title); // " + MARK + "\n", 1),
    ]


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
